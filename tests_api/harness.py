"""Hạ tầng test API độc lập: máy chủ HTTP thật, CSDL tạm riêng, client và công cụ đọc CSDL.

Không dùng bất kỳ tệp nào trong tests/. Mỗi test nhận một bản sao CSDL sạch,
một máy chủ trên cổng ngẫu nhiên và tự dọn khi kết thúc.
"""
import dataclasses
import hashlib
import http.client
import json
import shutil
import socket
import sqlite3
import sys
import threading
from contextlib import closing
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from src.app import Application  # noqa: E402
from src.presentation.http_server import make_handler  # noqa: E402
from src.shared.config import load_settings  # noqa: E402
from src.tv1.domain.accounts import PasswordHasher  # noqa: E402

TEST_PASSWORD = "Test-Pass-2026!"
BUSINESS_DAY = "2026-10-12"
# Vai trò cơ bản -> tên đăng nhập trong dữ liệu mẫu (tài khoản 1..8).
USER_OF = {"gv": "gv.an", "bgh": "bgh.lan", "gv2": "gv.ha", "gv3": "gv.mai",
           "kt": "kt.minh", "bep": "bep.thu", "vp": "vp.ngoc", "deputy": "bgh.huong"}
ACCOUNT_OF = {"gv": 1, "bgh": 2, "gv2": 3, "gv3": 4, "kt": 5, "bep": 6, "vp": 7, "deputy": 8}


def build_template(folder):
    """Dựng CSDL mẫu một lần (schema + seed + danh sách lớp) rồi trả đường dẫn."""
    path = Path(folder) / "template.db"
    settings = _settings(path, allow_header=True)
    Application(settings).prepare()
    return path


def with_known_passwords(template, target):
    """Sao chép mẫu sang target và đặt mọi tài khoản về mật khẩu thử đã biết."""
    shutil.copyfile(template, target)
    stored = PasswordHasher(8, 16384).hash(TEST_PASSWORD)
    with closing(sqlite3.connect(target)) as db, db:
        db.execute("UPDATE TAI_KHOAN SET mat_khau_bam=?", (stored,))
    return target


def _settings(path, allow_header, **overrides):
    settings = load_settings(ROOT / "config" / "appsettings.json")
    settings = dataclasses.replace(
        settings,
        database=dataclasses.replace(settings.database, path=Path(path), demo_history=None),
        demo=dataclasses.replace(settings.demo, allow_role_header=allow_header,
                                 login_file=Path(path).with_suffix(".logins.md")))
    for section, values in overrides.items():
        settings = dataclasses.replace(settings, **{section: dataclasses.replace(getattr(settings, section), **values)})
    return settings


class Resp:
    def __init__(self, status, headers, body):
        self.status, self.headers, self.body = status, headers, body

    @property
    def json(self):
        return json.loads(self.body.decode("utf-8"))

    @property
    def text(self):
        return self.body.decode("utf-8", "replace")

    def error(self):
        return self.json.get("error")

    def __repr__(self):
        return f"<Resp {self.status} {self.text[:200]!r}>"


class Db:
    """Đọc trực tiếp CSDL test để đối chiếu với response."""

    def __init__(self, path):
        self.path = Path(path)

    def _connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def rows(self, sql, *params):
        with closing(self._connect()) as db:
            return [dict(row) for row in db.execute(sql, params)]

    def row(self, sql, *params):
        found = self.rows(sql, *params)
        return found[0] if found else None

    def scalar(self, sql, *params):
        with closing(self._connect()) as db:
            row = db.execute(sql, params).fetchone()
            return None if row is None else row[0]

    def snapshot(self, tables=None):
        """Băm nội dung từng bảng; so hai ảnh chụp để biết bảng nào đã đổi."""
        with closing(self._connect()) as db:
            names = tables or [r[0] for r in db.execute(
                "SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
            result = {}
            for name in names:
                digest = hashlib.sha1()
                for row in db.execute(f'SELECT * FROM "{name}" ORDER BY rowid'):
                    digest.update(repr(tuple(row)).encode())
                result[name] = digest.hexdigest()
            return result

    @staticmethod
    def changed(before, after):
        return sorted(name for name in after if before.get(name) != after[name])


class Client:
    def __init__(self, port):
        self.port = port
        self.host = f"127.0.0.1:{port}"

    def request(self, method, path, body=None, headers=None, raw=None, host=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        sent = {"Host": self.host if host is None else host}
        payload = raw
        if body is not None:
            payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
            sent["Content-Type"] = "application/json"
        sent.update(headers or {})
        try:
            connection.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            if payload is not None and not any(k.lower() == "content-length" for k in sent):
                sent["Content-Length"] = str(len(payload))
            for key, value in sent.items():
                if value is not None:
                    connection.putheader(key, value)
            connection.endheaders(payload)
            response = connection.getresponse()
            return Resp(response.status, dict(response.getheaders()), response.read())
        finally:
            connection.close()

    @staticmethod
    def _auth(role, token):
        headers = {}
        if role is not None:
            headers["X-Demo-Role"] = role
        if token is not None:
            headers["X-Session-Token"] = token
        return headers

    def get(self, path, role=None, token=None, headers=None, **query):
        query = {k: v for k, v in query.items() if v is not None}
        url = path + ("?" + urlencode(query) if query else "")
        return self.request("GET", url, headers={**self._auth(role, token), **(headers or {})})

    def post(self, path, body=None, role=None, token=None, headers=None, **query):
        query = {k: v for k, v in query.items() if v is not None}
        url = path + ("?" + urlencode(query) if query else "")
        return self.request("POST", url, body=body if body is not None else {},
                            headers={**self._auth(role, token), **(headers or {})})

    def screen(self, screen, role=None, token=None, **query):
        return self.get(f"/api/screens/{screen}", role, token, **query)

    def act(self, screen, name, role=None, data=None, token=None, date=None, time=None, **query):
        return self.post(f"/api/screens/{screen}/actions/{name}", data or {}, role, token, date=date, time=time, **query)

    def login(self, username, password=TEST_PASSWORD):
        return self.post("/api/login", {"ten_dang_nhap": username, "mat_khau": password})

    def token(self, username, password=TEST_PASSWORD):
        response = self.login(username, password)
        assert response.status == 200, response
        return response.json["token"]

    def raw_socket(self, data):
        """Gửi byte thô; trả về byte nhận được (để thử yêu cầu méo)."""
        with socket.create_connection(("127.0.0.1", self.port), timeout=10) as sock:
            sock.sendall(data)
            chunks = []
            try:
                while True:
                    chunk = sock.recv(65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
            except (socket.timeout, ConnectionError):
                pass
            return b"".join(chunks)


class Harness:
    """Một Application + máy chủ HTTP + CSDL riêng cho một test."""

    def __init__(self, template, folder, allow_header=True, **overrides):
        self.db_path = with_known_passwords(template, Path(folder) / "test.db")
        self.settings = _settings(self.db_path, allow_header, **overrides)
        self.app = Application(self.settings)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.app, quiet=True))
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        self.thread.start()
        self.client = Client(self.server.server_port)
        self.db = Db(self.db_path)

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
