"""Định tuyến HTTP, JSON và tệp tĩnh. Không chứa quy tắc nghiệp vụ."""
import json
import re
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from .domain.errors import AppError, InvalidInput, NotAllowed, NotFound

MAX_BODY = 64 * 1024
MAX_DRAIN = 8 * 1024 * 1024
STATIC_TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".woff2": "font/woff2",
                ".png": "image/png", ".ico": "image/x-icon"}
ID = r"(\d{1,9})"
CODE = r"([A-Z]\d\d(?:-\d\d)?)"


def _filters(query):
    unknown = set(query) - {"topics", "levels", "status"}
    if unknown:
        raise InvalidInput(f"Tham số lạ: {', '.join(sorted(unknown))}.")

    def items(name):
        return [part for value in query.get(name, []) for part in value.split(",") if part]

    levels = items("levels")
    if not all(re.fullmatch("[0-9]", level) for level in levels):
        raise InvalidInput("Mức độ phải từ 1 đến 4.", "levels")
    return items("topics"), [int(level) for level in levels], query.get("status", ["tat_ca"])[-1]


def routes(app):
    """`(phương thức, mẫu đường dẫn, hàm)`. Hàm nhận tham số đường dẫn, rồi `query` hoặc `body`."""
    study, practice, history = app.study, app.practice, app.history
    return [(method, re.compile(pattern), call) for method, pattern, call in (
        ("GET", "/api/overview", lambda q: study.overview()),
        ("GET", f"/api/topics/{CODE}", lambda code, q: study.topic(code)),
        ("PUT", f"/api/topics/{CODE}/read", lambda code, b: study.mark_read(code, b)),
        ("GET", "/api/pool", lambda q: history.pool(*_filters(q))),
        ("GET", "/api/questions", lambda q: history.questions(*_filters(q))),
        ("GET", f"/api/questions/{CODE}", lambda code, q: history.question(code)),
        ("GET", "/api/sessions", lambda q: practice.sessions()),
        ("POST", "/api/sessions", lambda b: practice.create(b)),
        ("GET", f"/api/sessions/{ID}", lambda i, q: practice.view(int(i))),
        ("PUT", f"/api/sessions/{ID}/answers/{ID}", lambda i, n, b: practice.save(int(i), int(n), b)),
        ("POST", f"/api/sessions/{ID}/answers/{ID}/check", lambda i, n, b: practice.check(int(i), int(n), b)),
        ("PUT", f"/api/sessions/{ID}/answers/{ID}/points", lambda i, n, b: practice.cover(int(i), int(n), b)),
        ("POST", f"/api/sessions/{ID}/finish", lambda i, b: practice.finish(int(i))),
        ("POST", f"/api/sessions/{ID}/retry", lambda i, b: practice.retry(int(i), b)),
    )]


class Handler(BaseHTTPRequestHandler):
    server_version = "OnTap"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self._respond("GET")

    def do_POST(self):
        self._respond("POST")

    def do_PUT(self):
        self._respond("PUT")

    def do_HEAD(self):
        self._respond("GET")

    def do_DELETE(self):
        self._respond("DELETE")

    do_PATCH = do_DELETE

    def _respond(self, method):
        try:
            status, kind, data = self._handle(method)
        except AppError as error:
            status, kind, data = error.status, "json", error.as_dict()
        except Exception:
            traceback.print_exc()
            status, kind, data = 500, "json", {"error": "Máy chủ gặp lỗi. Xem cửa sổ đang chạy máy chủ để biết chi tiết."}
        if kind == "json":
            kind, data = "application/json; charset=utf-8", json.dumps(data, ensure_ascii=False).encode("utf-8", "replace")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _handle(self, method):
        body = None
        if method != "GET":
            body = self._read_body()
        self._check_host()
        parts = urlsplit(self.path)
        if not parts.path.startswith("/api/"):
            if method != "GET":
                raise NotFound("Không có đường dẫn này.")
            return self.server.static(unquote(parts.path))
        found = False
        for verb, pattern, call in self.server.routes:
            match = pattern.fullmatch(parts.path)
            if not match:
                continue
            found = True
            if verb == method:
                last = parse_qs(parts.query, keep_blank_values=True) if method == "GET" else self._json(body)
                with self.server.lock:
                    if self.server.stopping:
                        self.close_connection = True
                        return 503, "json", {"error": "Máy chủ đang tắt."}
                    return 200, "json", call(*match.groups(), last)
        if found:
            return 405, "json", {"error": "Đường dẫn này không nhận phương thức đã gửi."}
        raise NotFound("Không có đường dẫn này.")

    def _check_host(self):
        """Chặn trang web lạ gọi vào máy: tên máy và nguồn gọi phải là chính địa chỉ này."""
        hosts = self.server.allowed_hosts
        if self.headers.get("Host", "").lower() not in hosts:
            raise NotAllowed("Chỉ nhận yêu cầu gửi đến địa chỉ của máy này.")
        origin = self.headers.get("Origin")
        if origin is not None and origin.lower() not in {f"http://{h}" for h in hosts}:
            raise NotAllowed("Yêu cầu đến từ một trang web khác.")

    def _read_body(self):
        raw = self.headers.get("Content-Length", "0")
        if not re.fullmatch(r"\d{1,12}", raw) or self.headers.get("Transfer-Encoding"):
            self.close_connection = True
            raise InvalidInput("Thiếu độ dài nội dung hợp lệ.")
        if int(raw) > MAX_BODY:
            # Đọc bỏ phần gửi thừa, nếu không kết nối bị cắt trước khi bên gửi nhận được lỗi.
            self.close_connection = True
            left = min(int(raw), MAX_DRAIN)
            while left > 0 and (chunk := self.rfile.read(min(left, MAX_BODY))):
                left -= len(chunk)
            error = InvalidInput(f"Nội dung gửi lên tối đa {MAX_BODY // 1024} KB.")
            error.status = 413
            raise error
        return self.rfile.read(int(raw))

    def _json(self, body):
        if self.headers.get_content_type() != "application/json":
            error = InvalidInput("Nội dung phải có kiểu application/json.")
            error.status = 415
            raise error
        try:
            data = json.loads(body.decode("utf-8"))
        except (ValueError, RecursionError):
            raise InvalidInput("Nội dung không phải JSON hợp lệ.") from None
        if not isinstance(data, dict):
            raise InvalidInput("Nội dung phải là một đối tượng JSON.")
        return data

    def log_message(self, format, *args):
        pass


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # Trên Windows, SO_REUSEADDR cho hai máy chủ cùng giữ một cổng, nên phải tắt.
    allow_reuse_address = sys.platform != "win32"

    def __init__(self, app, port, web_folder, content_folder):
        super().__init__(("127.0.0.1", port), Handler)
        self.app = app
        self.routes = routes(app)
        self.lock = threading.Lock()
        self.stopping = False
        port = self.server_address[1]
        self.allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        self.folders = {"/content/images/": Path(content_folder).resolve() / "images", "/": Path(web_folder).resolve()}

    def stop(self):
        """Chờ yêu cầu đang chạy xong rồi không nhận thêm. Sau lệnh này đóng CSDL mới an toàn."""
        self.server_close()
        with self.lock:
            self.stopping = True

    def handle_error(self, request, client_address):
        # Trình duyệt chuyển trang trước khi nhận xong thì kết nối bị cắt. Đây không phải lỗi của máy chủ.
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)

    def static(self, path):
        for prefix, folder in self.folders.items():
            if path.startswith(prefix):
                name = path.removeprefix(prefix) or "index.html"
                break
        else:
            raise NotFound("Không có tệp này.")
        kind = STATIC_TYPES.get(Path(name).suffix.lower())
        if kind and not re.search(r'[\\:*?"<>|\x00-\x1f]', name):
            target = (folder / name).resolve()
            if target.is_relative_to(folder) and target.is_file():
                return 200, kind, target.read_bytes()
        raise NotFound("Không có tệp này.")
