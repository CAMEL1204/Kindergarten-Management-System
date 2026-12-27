"""Máy chủ HTTP cục bộ: phục vụ prototype tĩnh và API JSON.

Chạy: python prototype/server.py [--port 8000] [--config đường_dẫn.json] [--day 2026-10-12] [--time 16:15]
"""
import argparse
import dataclasses
import json
import logging
import re
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import time_ns, perf_counter
from urllib.parse import parse_qs, quote, urlsplit

from ..app import Application
from ..infrastructure.importers import MAX_UPLOAD_BYTES
from ..shared.config import load_settings
from ..shared.dates import parse_day, parse_time
from ..shared.errors import AppError, NotFound, PermissionDenied, UnsupportedMedia, valid

LOG = logging.getLogger("kms.http")
# Ngày giờ nghiệp vụ là đồng hồ của máy chủ, phía gọi không được chọn.
CLOCK_PARAMS = {"date", "time"}
# Thư mục giao diện còn chứa server.py và ghi chú, nên chỉ phát đúng các loại tệp trang web dùng.
STATIC_TYPES = {".html", ".js", ".css", ".woff2"}


class ApiMetrics:
    """Số liệu tổng hợp theo tiến trình. Không thu thập URL, tên hoặc nội dung."""
    def __init__(self):
        self.lock = threading.Lock()
        self.counts = dict(requests=0, server_errors=0, client_errors=0, slow=0, max_ms=0)

    def record(self, status, elapsed):
        with self.lock:
            self.counts["requests"] += 1
            self.counts["server_errors"] += int(status >= 500)
            self.counts["client_errors"] += int(400 <= status < 500)
            self.counts["slow"] += int(elapsed >= 1000)
            self.counts["max_ms"] = max(self.counts["max_ms"], round(elapsed))
        if status >= 500 or elapsed >= 1000:
            LOG.warning("API status=%s elapsed_ms=%.0f", status, elapsed)

    def snapshot(self):
        with self.lock:
            return dict(self.counts)


LOCAL_HOST = re.compile(r"(localhost|127\.0\.0\.1)(:\d+)?")
SCREEN = re.compile(r"/api/screens/(?:MH-)?(\d{2})", re.IGNORECASE)
EXPORT = re.compile(r"/api/screens/(?:MH-)?(\d{2})/export", re.IGNORECASE)
REVEAL = re.compile(r"/api/screens/08/pickup/(\d{1,12})/cccd")
ACTION = re.compile(r"/api/screens/(?:MH-)?(\d{2})/actions/([a-z_]+)", re.IGNORECASE)
REPORT_FILE = re.compile(r"/api/screens/14/files/(\d{1,12})")
IMPORT = re.compile(r"/api/screens/(\d{2})/imports/([a-z_]+)/(template|preview|commit)")


class ApiHandler(SimpleHTTPRequestHandler):
    """Một lớp con được tạo cho mỗi Application (xem make_handler)."""

    app = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(self.app.settings.server.static_root), **kwargs)

    def end_headers(self):
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        if not getattr(self, "path", "").startswith("/api/"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_head(self):
        # Phục vụ trực tiếp các tệp demo. Mốc sửa tệp không xác nhận được nội dung bản lưu.
        for header in ("If-Modified-Since", "If-None-Match"):
            del self.headers[header]
        if not self.is_public(Path(self.translate_path(self.path))):
            self.send_error(404, "File not found")
            return None
        return super().send_head()

    @staticmethod
    def is_public(path):
        """Tệp thuộc loại được phát, hoặc thư mục có trang chủ (không liệt kê tệp trong thư mục)."""
        if path.is_dir():
            return (path / "index.html").is_file()
        return path.suffix.lower() in STATIC_TYPES

    def send_body(self, data, content_type, code=200, filename=None):
        self.api_status = code
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if filename:
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(filename)}")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            # Trình duyệt đã rời trang khi máy chủ trả dữ liệu.
            self.close_connection = True

    def json_response(self, body, code=200):
        self.send_body(json.dumps(body, ensure_ascii=False).encode(), "application/json; charset=utf-8", code)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        elif path.startswith("/api/"):
            self.api("GET")
        else:
            self.serve_static(super().do_GET)

    def do_HEAD(self):
        self.serve_static(super().do_HEAD)

    def serve_static(self, serve):
        """Đường dẫn tĩnh chứa ký tự NUL hoặc không giải mã được là yêu cầu sai, không phải lỗi máy chủ."""
        try:
            serve()
        except ValueError:
            self.send_error(404, "File not found")

    def do_POST(self):
        self.api("POST")

    def method_not_allowed(self):
        self.drain_body()
        data = json.dumps({"error": "Phương thức không được hỗ trợ."}, ensure_ascii=False).encode()
        self.send_response(405)
        self.send_header("Allow", "GET, HEAD, POST")
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    do_PUT = do_PATCH = do_DELETE = do_OPTIONS = method_not_allowed

    def read_json(self, limit=None):
        if self.headers.get_content_type() != "application/json":
            raise UnsupportedMedia("Cần gửi JSON.")
        size = int(self.headers.get("Content-Length", 0))
        valid(0 < size <= (limit or self.app.settings.server.max_body_bytes), "Dữ liệu yêu cầu quá lớn hoặc rỗng.")
        self._body_read = True
        return json.loads(self.rfile.read(size))

    def drain_body(self):
        """Đọc bỏ phần thân chưa đọc trước khi trả lỗi.

        Trả lỗi khi còn byte chưa đọc làm Windows đóng kết nối bằng RST (WinError 10053 ở phía client).
        Thân quá lớn thì không đọc mà đóng kết nối sau khi trả lời.
        """
        if getattr(self, "_body_read", False):
            return
        self._body_read = True
        try:
            size = int(self.headers.get("Content-Length", 0))
        except ValueError:
            size = -1
        if 0 < size <= MAX_UPLOAD_BYTES:
            self.rfile.read(size)
        elif size:
            self.close_connection = True

    def api(self, method):
        self._body_read = False
        self.api_status = 500
        start = perf_counter()
        try:
            host = self.headers.get("Host", "")
            if not LOCAL_HOST.fullmatch(host):
                raise PermissionDenied("Máy chủ chỉ nhận yêu cầu cục bộ.")
            origin = self.headers.get("Origin")
            if origin and origin != "http://" + host:
                raise PermissionDenied("Nguồn yêu cầu không hợp lệ.")
            self.route(method)
        except AppError as error:
            if error.__cause__ is not None and not self.app.settings.production:
                LOG.warning("%s: %s", type(error).__name__, error.__cause__)
            body = {"error": str(error)}
            if error.field:
                body["field"] = error.field
            self.drain_body()
            self.json_response(body, error.status)
        except (ValueError, OverflowError, RecursionError):
            # JSON lồng quá sâu làm json.loads ném RecursionError: coi là dữ liệu sai.
            self.drain_body()
            self.json_response({"error": "Dữ liệu yêu cầu không hợp lệ."}, 400)
        finally:
            self.metrics.record(self.api_status, (perf_counter() - start) * 1000)

    def route(self, method):
        parsed = urlsplit(self.path)
        context = {key: values[-1] for key, values in parse_qs(parsed.query, max_num_fields=20).items()
                   if key not in CLOCK_PARAMS}
        if self.app.settings.production:
            context["date"], context["time"] = self.app.business_clock()
        path, role, token = parsed.path, self.headers.get("X-Demo-Role"), self.headers.get("X-Session-Token")
        if method == "GET" and path == "/api/health":
            return self.json_response(self.app.health())
        if method == "GET" and path == "/api/metrics":
            return self.json_response(self.metrics.snapshot())
        if method == "GET" and path == "/api/demo":
            return self.json_response(self.app.demo(token, context))
        if method == "POST" and path == "/api/login":
            body = self.read_json()
            valid(isinstance(body, dict), "Dữ liệu yêu cầu không hợp lệ.")
            return self.json_response(self.app.login(body.get("ten_dang_nhap"), body.get("mat_khau")))
        if method == "POST" and path == "/api/logout":
            self.app.logout(token)
            return self.json_response({"ok": True})
        if method == "POST" and path == "/api/password":
            body = self.read_json()
            valid(isinstance(body, dict), "Dữ liệu yêu cầu không hợp lệ.")
            return self.json_response(self.app.change_password(token, body.get("mat_khau_hien_tai"),
                                                               body.get("mat_khau_moi")))
        if method == "POST" and path == "/api/password/forgot":
            body = self.read_json()
            valid(isinstance(body, dict), "Dữ liệu yêu cầu không hợp lệ.")
            return self.json_response(self.app.request_password_reset(body.get("dinh_danh")))
        if method == "POST" and path == "/api/password/reset":
            body = self.read_json()
            valid(isinstance(body, dict), "Dữ liệu yêu cầu không hợp lệ.")
            return self.json_response(self.app.reset_password(body.get("dinh_danh"), body.get("otp"),
                                                              body.get("mat_khau_moi")))
        if method == "GET" and path == "/api/inbox":
            return self.json_response(self.app.inbox(role, context, token))
        if method == "GET" and path == "/api/inbox/export":
            name, content_type, data = self.app.export_inbox(role, context, context.get("format", "xlsx"), token)
            return self.send_body(data, content_type, filename=name)
        if method == "GET" and (match := SCREEN.fullmatch(path)):
            return self.json_response(self.app.screen_data(match[1], role, context, token))
        if method == "GET" and (match := EXPORT.fullmatch(path)):
            name, content_type, data = self.app.export(match[1], role, context, context.get("panel", ""),
                                                      context.get("format", "xlsx"), token)
            return self.send_body(data, content_type, filename=name)
        if method == "GET" and (match := REVEAL.fullmatch(path)):
            return self.json_response(self.app.reveal_pickup(role, context, int(match[1]), token))
        if method == "GET" and (match := REPORT_FILE.fullmatch(path)):
            name, content_type, data = self.app.report_file(role, context, int(match[1]), token)
            return self.send_body(data, content_type, filename=name)
        if match := IMPORT.fullmatch(path):
            screen, kind, step = match.groups()
            if method == "GET" and step == "template":
                name, content_type, data = self.app.import_template(screen, kind, role, context,
                                                                  context.get("format", "csv"), token)
                return self.send_body(data, content_type, filename=name)
            if method == "POST" and step in ("preview", "commit"):
                return self.json_response(self.app.import_batch(screen, kind, role, context,
                    self.read_json(MAX_UPLOAD_BYTES), commit=step == "commit", token=token))
        if method == "POST" and (match := ACTION.fullmatch(path)):
            # Lệnh có trường tệp được nhận thân lớn hơn đúng bằng phần tệp nó cho phép.
            limit = self.app.settings.server.max_body_bytes + self.app.actions.upload_bytes(match[1], match[2])
            return self.json_response(self.app.run_action(match[1], match[2], role, context, self.read_json(limit), token))
        raise NotFound("API không tồn tại.")


def make_handler(app, quiet=False):
    """Tạo lớp xử lý gắn với một Application (không dùng biến toàn cục)."""
    attributes = {"app": app, "metrics": ApiMetrics()}
    if quiet:
        attributes["log_message"] = lambda self, *args: None
    return type("BoundApiHandler", (ApiHandler,), attributes)


def clock_argument(parse):
    """Kiểu tham số dòng lệnh dùng lại phép kiểm ngày giờ của hệ thống."""
    def check(value):
        try:
            return parse(value)
        except AppError as error:
            raise argparse.ArgumentTypeError(str(error)) from error
    return check


def with_clock(settings, day=None, hour=None):
    """Cấu hình với ngày giờ nghiệp vụ do người chạy máy chủ chọn; bỏ trống thì giữ tệp cấu hình."""
    return dataclasses.replace(settings, demo=dataclasses.replace(
        settings.demo, business_day=day or settings.demo.business_day, business_time=hour or settings.demo.business_time))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, help="Ghi đè cổng trong tệp cấu hình")
    parser.add_argument("--config", type=Path, help="Tệp cấu hình khác config/appsettings.json")
    parser.add_argument("--day", type=clock_argument(parse_day), help="Ngày nghiệp vụ YYYY-MM-DD, ghi đè tệp cấu hình")
    parser.add_argument("--time", type=clock_argument(parse_time), help="Giờ nghiệp vụ HH:MM, ghi đè tệp cấu hình")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        # Console Windows mặc định cp1252 không in được tiếng Việt; thay ký tự lỗi thay vì dừng máy chủ.
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    settings = with_clock(load_settings(args.config), args.day, args.time)
    app = Application(settings)
    app.prepare()
    if not settings.production:
        logins = app.write_demo_logins()
        print(f"Tài khoản demo: {logins}", flush=True)
    print("Ngày giờ nghiệp vụ:", *app.business_clock(), flush=True)
    # Mở lại sau mốc bàn giao: tạo bù một lần từ dữ liệu có tại mốc, rồi kiểm tra định kỳ.
    ticker = HandoverTicker(app, settings.server.handover_check_seconds)
    ticker.tick()
    ticker.start()
    port = args.port if args.port is not None else settings.server.port
    with WebServer((settings.server.host, port), make_handler(app, quiet=settings.production)) as server:
        print(f"Thư mục giao diện: {settings.server.static_root}", flush=True)
        print(f"Mở giao diện tại http://{settings.server.host}:{server.server_port}/?ui={time_ns()}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Đã dừng máy chủ.", flush=True)
        finally:
            ticker.stop()
    return 0


class WebServer(ThreadingHTTPServer):
    """Mỗi trang mở nhiều kết nối một lúc, nên hàng chờ mặc định (5) đầy ngay khi vài người cùng vào."""

    request_queue_size = 128


class HandoverTicker:
    """Luồng nền gọi Application.capture_handover theo chu kỳ cấu hình."""

    def __init__(self, app, seconds):
        self.app, self.seconds = app, seconds
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="handover", daemon=True)

    def tick(self):
        try:
            created = self.app.capture_handover()
        except AppError as error:
            LOG.warning("Không ghi được bản bàn giao sáng: %s", error)
            return []
        for item in created:
            LOG.info("Bản bàn giao lớp %s ngày %s%s", item["lop"], item["ngay"],
                     " (tạo bù lúc " + item["luc_tao"] + ")" if item["tao_bu"] else "")
        return created

    def _run(self):
        while not self._stop.wait(self.seconds):
            self.tick()

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop.set()
