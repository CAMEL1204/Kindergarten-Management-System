"""F1.0 - Tài khoản, mật khẩu băm và lần cấp quyền (UC-01, UC-02)."""
import hmac
import secrets
from hashlib import scrypt

from ...shared.dates import next_day
from ...shared.errors import AuthenticationError, ValidationError, rule, valid

ACTIVE, LOCKED = "Hoạt động", "Khóa"
SCHOOL_WIDE_PERMISSION = "DUYET_THUC_DON"


class PasswordHasher:
    """Băm mật khẩu bằng scrypt có muối ngẫu nhiên. Chuỗi lưu: scrypt$muối$băm."""

    PREFIX = "scrypt"

    def __init__(self, min_length=8, n=16384, r=8, p=1):
        if min_length < 1 or n < 2 or n & (n - 1):
            raise ValueError("Tham số băm không hợp lệ.")
        self.min_length, self.n, self.r, self.p = min_length, n, r, p

    def hash(self, password):
        valid(isinstance(password, str) and len(password) >= self.min_length,
              f"Mật khẩu cần ít nhất {self.min_length} ký tự.")
        salt = secrets.token_bytes(16)
        digest = self._digest(password, salt)
        return f"{self.PREFIX}${salt.hex()}${digest.hex()}"

    def verify(self, password, stored):
        """So khớp thời gian hằng. Chuỗi bắt đầu bằng '!' là chưa đặt mật khẩu."""
        if not isinstance(password, str) or not isinstance(stored, str) or stored.startswith("!"):
            return False
        parts = stored.split("$")
        if len(parts) != 3 or parts[0] != self.PREFIX:
            return False
        try:
            salt, expected = bytes.fromhex(parts[1]), bytes.fromhex(parts[2])
        except ValueError:
            return False
        return hmac.compare_digest(self._digest(password, salt), expected)

    def _digest(self, password, salt):
        return scrypt(password.encode(), salt=salt, n=self.n, r=self.r, p=self.p)


class Account:
    """Tài khoản: chỉ có hai trạng thái, không tự khóa chính mình."""

    def __init__(self, account_id, username, status):
        valid(status in (ACTIVE, LOCKED), "Trạng thái tài khoản không hợp lệ.")
        self.id, self.username, self.status = account_id, username, status

    def change_status(self, actor_id, new_status):
        valid(new_status in (ACTIVE, LOCKED), "Trạng thái tài khoản không hợp lệ.")
        rule(self.id != actor_id, "Không được tự khóa tài khoản đang dùng.")
        rule(self.status != new_status, "Tài khoản đã ở trạng thái này.")
        self.status = new_status
        return "Khóa" if new_status == LOCKED else "Mở"

    def ensure_can_login(self):
        if self.status != ACTIVE:
            raise AuthenticationError("Tài khoản đã khóa.")


class PermissionGrant:
    """Một lần cấp quyền theo lớp và khoảng thời gian [tu_luc, den_luc)."""

    def __init__(self, permission_code, group, group_code, start_day, start_time=None,
                 end_day=None, end_time=None):
        rule(group or permission_code == SCHOOL_WIDE_PERMISSION, "Quyền này cần xác định lớp.")
        rule(not end_time or end_day, "Chọn ngày kết thúc khi nhập giờ kết thúc.")
        self.group = group
        self.scope = group_code if group else "Toàn trường"
        self.starts = start_day + " " + (start_time or "00:00")
        if end_day:
            self.ends = end_day + " " + end_time if end_time else next_day(end_day)
        else:
            self.ends = None
        if self.ends is not None and self.ends <= self.starts:
            raise ValidationError("Thời điểm kết thúc phải sau thời điểm bắt đầu.")

    @staticmethod
    def ensure_not_revoked(revoked_at):
        rule(revoked_at is None, "Quyền đã thu hồi.")
