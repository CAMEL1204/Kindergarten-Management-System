"""F1.0 - Dịch vụ tài khoản, phân quyền và đăng nhập (UC-01, UC-02)."""
import secrets
import time

from ...shared.commands import END, START, action, id_field
from ...shared.errors import AuthenticationError, allowed
from ..domain.accounts import Account, PermissionGrant


class AccountService:
    def __init__(self, accounts, hasher):
        self.accounts, self.hasher = accounts, hasher

    def create(self, actor, data):
        password_hash = self.hasher.hash(data["password"])
        return {"id": self.accounts.create(
            data["nhanSu"], data["ten_dang_nhap"], password_hash, data.get("vai_tro_co_ban"))}

    def set_password(self, actor, data):
        self.accounts.get(data["id"])
        self.accounts.set_password(data["id"], self.hasher.hash(data["password"]))
        return {"id": data["id"]}

    def change_status(self, actor, data):
        row = self.accounts.get(data["id"])
        account = Account(row["id"], row["ten_dang_nhap"], row["trang_thai"])
        operation = account.change_status(actor.id, data["trang_thai"])
        self.accounts.set_status(account.id, account.status)
        self.accounts.log(account.id, operation, actor.stamp, actor.id, data["ly_do"])
        return {"id": account.id}

    def grant(self, actor, data):
        group = data.get("lop")
        code = self.accounts.class_code(group) if group else None
        permission = self.accounts.permission(data["quyen"])
        grant = PermissionGrant(permission["ma"], group, code, data["tu_ngay"], data.get("bat_dau"),
                                data.get("den_ngay"), data.get("ket_thuc"))
        return {"id": self.accounts.grant(data["taiKhoan"], data["quyen"], grant, data["vai_tro"], actor.id)}

    def revoke(self, actor, data):
        row = self.accounts.grant_row(data["id"])
        PermissionGrant.ensure_not_revoked(row["luc_thu_hoi"])
        self.accounts.revoke(row["id"], actor.stamp)
        return {"id": row["id"]}


class SessionStore:
    """Phiên đăng nhập trong bộ nhớ: mã ngẫu nhiên -> (tài khoản, hạn)."""

    def __init__(self, minutes, clock=time.monotonic):
        self.lifetime, self.clock, self._sessions = minutes * 60, clock, {}

    def open(self, account_id):
        token = secrets.token_urlsafe(32)
        self._sessions[token] = (account_id, self.clock() + self.lifetime)
        return token

    def account_for(self, token):
        entry = self._sessions.get(token)
        if entry is None or entry[1] <= self.clock():
            self._sessions.pop(token, None)
            raise AuthenticationError("Phiên đăng nhập không hợp lệ hoặc đã hết hạn.")
        return entry[0]

    def invalidate(self, account_id):
        for token, entry in self._sessions.copy().items():
            if entry[0] == account_id:
                self.close(token)

    def close(self, token):
        self._sessions.pop(token, None)


class AuthService:
    """Đăng nhập bằng mật khẩu đã băm. Sai tên hay sai mật khẩu đều báo cùng một câu."""

    FAILED = "Sai tên đăng nhập hoặc mật khẩu."

    def __init__(self, accounts, hasher, sessions):
        self.accounts, self.hasher, self.sessions = accounts, hasher, sessions

    def login(self, username, password):
        allowed(isinstance(username, str) and isinstance(password, str), self.FAILED)
        row = self.accounts.by_username(username.strip())
        if row is None or not self.hasher.verify(password, row["mat_khau_bam"]):
            raise AuthenticationError(self.FAILED)
        Account(row["id"], row["ten_dang_nhap"], row["trang_thai"]).ensure_can_login()
        return {"token": self.sessions.open(row["id"]), "account": row["id"]}


ACTIONS = [
    action("01", "account", "Tạo tài khoản", "bgh", "accounts.create", ("nhanSu", "ID nhân sự", "number"),
           ("ten_dang_nhap", "Tên đăng nhập"), ("password", "Mật khẩu", "password"),
           ("vai_tro_co_ban?", "Vai trò cơ bản", ("bgh", "deputy", "vp", "gv", "kt", "bep"))),
    action("01", "password", "Đặt lại mật khẩu", "bgh", "accounts.set_password", id_field("ID tài khoản"),
           ("password", "Mật khẩu mới", "password")),
    action("01", "account_state", "Khóa hoặc mở tài khoản", "bgh", "accounts.change_status",
           id_field("ID tài khoản"), ("trang_thai", "Trạng thái", ("Hoạt động", "Khóa")), ("ly_do", "Lý do")),
    action("01", "grant", "Cấp quyền", "bgh", "accounts.grant", ("taiKhoan", "ID tài khoản", "number"),
           ("quyen", "ID quyền", "number"), ("lop?", "ID lớp", "number"), ("vai_tro", "Tên nhóm quyền"),
           START, ("bat_dau?", "Giờ hiệu lực", "time"), END, ("ket_thuc?", "Giờ kết thúc", "time")),
    action("01", "revoke", "Thu hồi quyền", "bgh", "accounts.revoke", id_field("ID lần cấp quyền")),
]
