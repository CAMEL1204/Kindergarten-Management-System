"""F1.0 - Dịch vụ tài khoản, phân quyền, đăng nhập, đổi và quên mật khẩu (UC-01, UC-02)."""
import secrets
import threading
import time

from ...shared.commands import END, START, action, id_field
from ...shared.errors import AuthenticationError, ValidationError, allowed, rule, valid
from ..domain.accounts import ACTIVE, Account, OneTimeCode, PermissionGrant, normalize_contact


class AccountService:
    def __init__(self, accounts, hasher):
        self.accounts, self.hasher = accounts, hasher

    def create(self, actor, data):
        actor.require_role({"bgh"})
        password_hash = self.hasher.hash(data["password"])
        return {"id": self.accounts.create(
            data["nhanSu"], data["ten_dang_nhap"], password_hash, data.get("vai_tro_co_ban"))}

    def set_password(self, actor, data):
        actor.require_role({"bgh"})
        self.accounts.get(data["id"])
        self.accounts.set_password(data["id"], self.hasher.hash(data["password"]))
        return {"id": data["id"]}

    def change_status(self, actor, data):
        actor.require_role({"bgh"})
        row = self.accounts.get(data["id"])
        account = Account(row["id"], row["ten_dang_nhap"], row["trang_thai"])
        operation = account.change_status(actor.id, data["trang_thai"])
        self.accounts.set_status(account.id, account.status)
        self.accounts.log(account.id, operation, actor.stamp, actor.id, data["ly_do"])
        return {"id": account.id}

    def grant(self, actor, data):
        actor.require_role({"bgh"})
        group = data.get("lop")
        code = self.accounts.class_code(group) if group else None
        permission = self.accounts.permission(data["quyen"])
        grant = PermissionGrant(permission["ma"], group, code, data["tu_ngay"], data.get("bat_dau"),
                                data.get("den_ngay"), data.get("ket_thuc"))
        return {"id": self.accounts.grant(data["taiKhoan"], data["quyen"], grant, data["vai_tro"], actor.id)}

    def revoke(self, actor, data):
        actor.require_role({"bgh"})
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


class OneTimeCodes:
    """OTP giả lập trong bộ nhớ máy chủ cục bộ, không gửi SMTP/SMS.

    Mỗi tài khoản giữ tối đa một mã: xin mã mới làm mã trước hết hiệu lực, dùng
    đúng một lần thì mã bị xóa, hết hạn hoặc sai quá số lần thì phải xin mã mới.
    """

    NO_CODE = "Chưa có mã OTP còn hiệu lực. Bấm Gửi lại mã để nhận mã mới."

    def __init__(self, minutes, max_attempts, digits, clock=time.monotonic):
        self.lifetime, self.max_attempts, self.digits = minutes * 60, max_attempts, digits
        self.minutes, self.clock = minutes, clock
        self._codes, self._lock = {}, threading.Lock()

    def issue(self, account_id):
        code = f"{secrets.randbelow(10 ** self.digits):0{self.digits}d}"
        with self._lock:
            self._codes[account_id] = OneTimeCode(account_id, code, self.clock() + self.lifetime, self.max_attempts)
        return code

    def verify(self, account_id, code):
        valid(isinstance(code, str) and code.isascii() and code.isdigit() and len(code) == self.digits,
              f"Mã OTP gồm {self.digits} chữ số.", "otp")
        with self._lock:
            entry = self._codes.get(account_id)
            rule(entry is not None, self.NO_CODE, "otp")
            if entry.expired(self.clock()):
                del self._codes[account_id]
                rule(False, "Mã OTP đã hết hạn. Bấm Gửi lại mã để nhận mã mới.", "otp")
            if entry.matches(code):
                del self._codes[account_id]
                return
            if entry.attempts_left <= 0:
                del self._codes[account_id]
                raise ValidationError("Mã OTP không đúng và đã hết lượt thử. Bấm Gửi lại mã.", field="otp")
            raise ValidationError(f"Mã OTP không đúng. Còn {entry.attempts_left} lần thử.", field="otp")

    def discard(self, account_id):
        with self._lock:
            self._codes.pop(account_id, None)


class AuthService:
    """Đăng nhập bằng mật khẩu đã băm. Sai tên hay sai mật khẩu đều báo cùng một câu."""

    FAILED = "Sai tên đăng nhập hoặc mật khẩu."
    RESET_SENT = "Nếu Email hoặc SĐT khớp một tài khoản đang hoạt động, mã OTP đã được tạo."

    def __init__(self, accounts, hasher, sessions, codes=None, show_code=False):
        self.accounts, self.hasher, self.sessions = accounts, hasher, sessions
        self.codes, self.show_code = codes, show_code

    def login(self, username, password):
        allowed(isinstance(username, str) and isinstance(password, str), self.FAILED)
        row = self.accounts.by_username(username.strip())
        if row is None or not self.hasher.verify(password, row["mat_khau_bam"]):
            raise AuthenticationError(self.FAILED)
        Account(row["id"], row["ten_dang_nhap"], row["trang_thai"]).ensure_can_login()
        return {"token": self.sessions.open(row["id"]), "account": row["id"]}

    def change_password(self, account_id, current, new):
        """Đổi mật khẩu trong phiên: xác nhận mật khẩu hiện tại, đóng mọi phiên cũ, mở phiên mới."""
        row = self.accounts.get(account_id)
        Account(row["id"], row["ten_dang_nhap"], row["trang_thai"]).ensure_can_login()
        valid(isinstance(current, str) and self.hasher.verify(current, row["mat_khau_bam"]),
              "Mật khẩu hiện tại không đúng.", "mat_khau_hien_tai")
        Account.ensure_new_password(current, new)
        self.accounts.set_password(row["id"], self.hasher.hash(new))
        self.sessions.invalidate(row["id"])
        if self.codes:
            self.codes.discard(row["id"])
        return {"token": self.sessions.open(row["id"]), "account": row["id"]}

    def _account_by_contact(self, identifier):
        rows = self.accounts.by_contact(normalize_contact(identifier))
        if len(rows) == 1 and rows[0]["trang_thai"] == ACTIVE:
            return rows[0]
        return None

    def request_reset(self, identifier):
        """Sinh OTP cho tài khoản gắn Email/SĐT; câu trả lời giống nhau dù có khớp hay không."""
        row = self._account_by_contact(identifier)
        result = {"message": self.RESET_SENT, "han_phut": self.codes.minutes}
        if row is not None:
            code = self.codes.issue(row["id"])
            if self.show_code:
                result["otp_demo"] = code
        return result

    def reset_password(self, identifier, code, new):
        row = self._account_by_contact(identifier)
        rule(row is not None, OneTimeCodes.NO_CODE, "otp")
        password_hash = self.hasher.hash(new)
        self.codes.verify(row["id"], code)
        self.accounts.set_password(row["id"], password_hash)
        self.sessions.invalidate(row["id"])
        return {"ok": True, "ten_dang_nhap": row["ten_dang_nhap"]}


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
