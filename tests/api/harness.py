"""Hạ tầng của bộ test backend.

- Máy chủ HTTP thật trên cổng ngẫu nhiên, cấu hình phát hành (bắt buộc đăng nhập).
- CSDL riêng trong thư mục tạm. Trước mỗi test, tệp CSDL được chép lại nguyên trạng từ bản mẫu.
- Ngày giờ nghiệp vụ đặt ở phía máy chủ (`at`), không gửi `?date=&time=` từ phía gọi.
- Bộ test không nhập gì từ `tests/unit` hay `tests/integration`, và không dùng mã trong `src/` để tính kết quả mong đợi.
"""
import dataclasses
import http.client
import json
import sqlite3
import sys
import threading
import urllib.parse
from contextlib import closing
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PASSWORD = "Kms-UAT-2026"
DAY, HOUR = "2026-10-12", "16:15"  # Ngày giờ mặc định của kịch bản mẫu.

# Vai -> (tên đăng nhập, ID tài khoản). Chép từ kịch bản dữ liệu mẫu.
USERS = {
    "bgh": ("bgh.lan", 2), "deputy": ("bgh.huong", 8), "vp": ("vp.ngoc", 7), "kt": ("kt.minh", 5),
    "bep": ("bep.thu", 6), "gv": ("gv.an", 1), "gv2": ("gv.ha", 3), "gv3": ("gv.mai", 4),
    # Vai được cấp thêm tại MH-01, đều gắn với một tài khoản có thật.
    "truc": ("gv.mai", 4), "nh": ("vp.ngoc", 7), "hy": ("vp.ngoc", 7), "cc": ("gv.ha", 3),
    "td": ("bgh.huong", 8),
}
ROLES = tuple(USERS)
# Vai mà từng tài khoản thật sự giữ. Hiệu trưởng còn giữ nh vì được cấp quyền DUYET toàn trường.
OWNED = {username: {role for role, (name, _) in USERS.items() if name == username} for username, _ in USERS.values()}
OWNED["bgh.lan"].add("nh")


class Reply:
    """Phản hồi HTTP: mã, header, thân thô và thân JSON (nếu có)."""

    def __init__(self, status, headers, raw):
        self.status, self.headers, self.raw = status, headers, raw
        self.json = None
        if "application/json" in (headers.get("Content-Type") or ""):
            self.json = json.loads(raw)

    @property
    def error(self):
        return (self.json or {}).get("error", "")

    @property
    def field(self):
        return (self.json or {}).get("field")

    def __repr__(self):
        body = self.json if self.json is not None else self.raw[:200]
        return f"<HTTP {self.status} {str(body)[:600]}>"


class Backend:
    """Một máy chủ + một CSDL. `reset` đưa cả hai về trạng thái ban đầu."""

    def __init__(self, folder, template):
        from src.app import Application
        from src.presentation.http_server import make_handler
        from src.shared.config import load_settings

        self.path = Path(folder) / "kms.db"
        self.template = Path(template).read_bytes() if template else None
        settings = load_settings()
        self.settings = dataclasses.replace(
            settings, database=dataclasses.replace(settings.database, path=self.path),
            demo=dataclasses.replace(settings.demo, login_file=Path(folder) / "logins.md",
                                     business_day=DAY, business_time=HOUR))
        if self.template:
            self.path.write_bytes(self.template)
        self.app = Application(self.settings)
        if not self.template:
            self.app.prepare()
            self.template = self.path.read_bytes()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.app, quiet=True))
        self.server.daemon_threads = True
        self.port = self.server.server_port
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        self.thread.start()
        self.tokens = {}
        self.clean_state = self.template

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(5)

    # ---- trạng thái ----
    def reset(self):
        """CSDL về đúng bản mẫu; giờ về mặc định; phiên đăng nhập dư bị bỏ."""
        if self.path.read_bytes() != self.template:
            self.path.write_bytes(self.template)
        self.app.settings = self.settings
        self.at(DAY, HOUR)

    def at(self, day=None, hour=None):
        """Đặt đồng hồ nghiệp vụ phía máy chủ."""
        demo = self.app.settings.demo
        self.app.settings = dataclasses.replace(self.app.settings, demo=dataclasses.replace(
            demo, business_day=day or demo.business_day, business_time=hour or demo.business_time))
        return self

    @property
    def day(self):
        return self.app.settings.demo.business_day

    @property
    def hour(self):
        return self.app.settings.demo.business_time

    def snapshot(self):
        return self.path.read_bytes()

    # ---- CSDL (chỉ dùng để dựng dữ liệu và kiểm kết quả) ----
    def rows(self, sql, *params):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute(sql, params)]

    def row(self, sql, *params):
        rows = self.rows(sql, *params)
        return rows[0] if rows else None

    def value(self, sql, *params):
        row = self.row(sql, *params)
        return None if row is None else next(iter(row.values()))

    def get(self, table, key):
        return self.row(f"SELECT * FROM {table} WHERE id=?", key)

    def count(self, table, where="1=1", *params):
        return self.value(f"SELECT count(*) FROM {table} WHERE {where}", *params)

    def execute(self, sql, *params):
        """Dựng dữ liệu nền. Trả về ID dòng vừa thêm."""
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("PRAGMA foreign_keys = ON")
            return db.execute(sql, params).lastrowid

    def insert(self, table, **values):
        names, marks = ", ".join(values), ", ".join("?" for _ in values)
        return self.execute(f"INSERT INTO {table} ({names}) VALUES ({marks})", *values.values())

    # ---- HTTP ----
    def http(self, method, path, body=None, headers=None, raw=None):
        headers = dict(headers or {})
        data = raw
        if data is None and body is not None:
            data = json.dumps(body).encode()
        if data is not None:
            headers.setdefault("Content-Type", "application/json")
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            connection.request(method, path, body=data, headers=headers)
            response = connection.getresponse()
            return Reply(response.status, response.headers, response.read())
        finally:
            connection.close()

    def login(self, username, password=PASSWORD):
        reply = self.http("POST", "/api/login", {"ten_dang_nhap": username, "mat_khau": password})
        assert reply.status == 200, f"Không đăng nhập được {username}: {reply}"
        return reply.json["token"]

    def token(self, role):
        """Token của tài khoản giữ vai này (đăng nhập thật bằng mật khẩu, dùng lại trong phiên chạy)."""
        username = USERS[role][0]
        token = self.tokens.get(username)
        if token is None or not self.alive(token):
            token = self.tokens[username] = self.login(username)
        return token

    def alive(self, token):
        """Phiên còn dùng được không (đổi mật khẩu, khóa tài khoản làm phiên cũ hết hiệu lực)."""
        try:
            self.app.sessions.account_for(token)
        except Exception:
            return False
        return True

    def forget(self):
        self.tokens.clear()

    def headers(self, role, token=None):
        headers = {"X-Demo-Role": role}
        if token is not False:
            headers["X-Session-Token"] = token or self.token(role)
        return headers

    def do(self, role, screen, action, body, token=None, query=""):
        """Gửi một thao tác bằng tài khoản giữ vai `role`."""
        return self.http("POST", f"/api/screens/{screen}/actions/{action}{query}", body, self.headers(role, token))

    def ok(self, role, screen, action, body, **extra):
        """Thao tác phải thành công; trả về thân JSON. Dùng để dựng bối cảnh qua API."""
        reply = self.do(role, screen, action, body, **extra)
        assert reply.status == 200, f"{screen}/{action} {body}: {reply}"
        return reply.json

    def screen(self, role, screen, token=None, **query):
        query = "?" + urllib.parse.urlencode(query) if query else ""
        return self.http("GET", f"/api/screens/{screen}{query}", headers=self.headers(role, token))

    def panel(self, role, screen, key, **query):
        """Các dòng của một bảng trên màn hình, đọc qua API."""
        reply = self.screen(role, screen, **query)
        assert reply.status == 200, reply
        panels = {panel["key"]: panel for panel in reply.json["panels"]}
        assert key in panels, f"MH-{screen} không có bảng {key}: {sorted(panels)}"
        return panels[key]["rows"]

    def blocked(self, role, screen, action, body, **extra):
        """Bị chặn vì nghiệp vụ, CSDL giữ nguyên. Dùng khi tài liệu yêu cầu chặn nhưng không quy định mã lỗi."""
        before = self.snapshot()
        reply = self.do(role, screen, action, body, **extra)
        assert 400 <= reply.status < 500, f"{screen}/{action}: phải bị chặn, nhận {reply}"
        assert reply.error.strip() and self.snapshot() == before
        return reply

    def refused(self, status, role, screen, action, body, field=None, text=None, **extra):
        """Thao tác phải bị từ chối đúng mã, có thông báo, và CSDL không đổi một byte nào."""
        before = self.snapshot()
        reply = self.do(role, screen, action, body, **extra)
        assert reply.status == status, f"{screen}/{action} {str(body)[:300]}: mong đợi {status}, nhận {reply}"
        assert reply.error.strip(), f"Thiếu thông báo lỗi: {reply}"
        if field is not None:
            assert reply.field == field, f"Mong đợi lỗi ở trường {field}, nhận {reply}"
        if text is not None:
            assert text.lower() in reply.error.lower(), f"Mong đợi thông báo chứa '{text}', nhận {reply}"
        assert self.snapshot() == before, f"{screen}/{action} bị từ chối nhưng CSDL đã đổi"
        return reply
