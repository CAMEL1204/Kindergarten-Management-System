"""F1.0 - Tài khoản, mật khẩu băm, OTP giả lập và lần cấp quyền (UC-01, UC-02)."""
import hmac
import re
import secrets
from hashlib import scrypt, sha256

from ...shared.dates import next_day
from ...shared.errors import AuthenticationError, ValidationError, rule, valid
from ...shared.immutable import immutable
from ...shared.security import TEACHERS
from ...shared.statuses import AccountStatus

ACTIVE, LOCKED = AccountStatus
SUBSYSTEMS = ("bgh", "deputy", "vp", "gv", "kt", "bep")
SCHOOL_WIDE_PERMISSION = "DUYET_THUC_DON"
_EMAIL = re.compile(r"[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,20}")
_PHONE = re.compile(r"0\d{8,10}")


def normalize_contact(value):
    """Email viết thường; SĐT bỏ khoảng trắng, dấu chấm, gạch và đổi +84 thành 0."""
    valid(isinstance(value, str) and value.strip(), "Nhập Email hoặc SĐT đã gắn với tài khoản.", "dinh_danh")
    text = value.strip()
    if "@" in text:
        text = text.lower()
        valid(_EMAIL.fullmatch(text), "Email không hợp lệ.", "dinh_danh")
        return text
    text = re.sub(r"[\s.\-]", "", text)
    if text.startswith("+84"):
        text = "0" + text[3:]
    valid(_PHONE.fullmatch(text), "SĐT không hợp lệ.", "dinh_danh")
    return text


class OneTimeCode:
    """Một mã OTP: lưu băm có muối, có hạn dùng và số lần thử còn lại."""

    def __init__(self, account_id, code, expires, attempts):
        self._account_id, self._expires, self._attempts_left = account_id, expires, attempts
        self._salt = secrets.token_bytes(16)
        self._digest = self._hash(code)

    def _hash(self, code):
        return sha256(self._salt + f"{self._account_id}:{code}".encode()).digest()

    @property
    def attempts_left(self):
        return self._attempts_left

    def expired(self, now):
        return now >= self._expires

    def matches(self, code):
        """So khớp thời gian hằng; sai thì trừ một lần thử."""
        if hmac.compare_digest(self._hash(code), self._digest):
            return True
        self._attempts_left -= 1
        return False


@immutable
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
        self._id, self._username, self._status = account_id, username, AccountStatus(status)

    @property
    def id(self):
        return self._id

    @property
    def username(self):
        return self._username

    @property
    def status(self):
        """Chỉ đổi qua change_status."""
        return self._status

    def change_status(self, actor_id, new_status):
        valid(new_status in (ACTIVE, LOCKED), "Trạng thái tài khoản không hợp lệ.")
        rule(self.id != actor_id, "Không được tự khóa tài khoản đang dùng.")
        rule(self.status != new_status, "Tài khoản đã ở trạng thái này.")
        self._status = AccountStatus(new_status)
        return "Khóa" if new_status == LOCKED else "Mở"

    def ensure_can_login(self):
        if self.status != ACTIVE:
            raise AuthenticationError("Tài khoản đã khóa.")

    @staticmethod
    def ensure_new_password(current, new):
        valid(isinstance(new, str) and new != current, "Mật khẩu mới phải khác mật khẩu hiện tại.", "mat_khau_moi")


class SubsystemGrant:
    """Hệ thống con cấp thêm cho người kiêm nhiệm (UC-01 bước 2): cấp và thu hồi có hiệu lực ngay."""

    @staticmethod
    def ensure_new(role, main_role, extra_roles):
        """gv2, gv3 là tên mẫu của cùng hệ thống con Giáo viên."""
        held = {"gv" if item in TEACHERS else item for item in (main_role, *extra_roles)}
        rule(role not in held, "Tài khoản đã có hệ thống con này.", "vai_tro")

    @staticmethod
    def ensure_revocable(row, actor_id):
        rule(row["luc_thu_hoi"] is None, "Hệ thống con đã thu hồi.")
        rule(row["taiKhoan"] != actor_id or row["vai_tro"] != "bgh",
             "Không được tự thu hồi hệ thống con Ban giám hiệu đang dùng.")


@immutable
class PermissionGrant:
    """Một lần cấp quyền theo lớp và khoảng thời gian [tu_luc, den_luc)."""

    def __init__(self, permission_code, group, group_code, start_day, start_time=None,
                 end_day=None, end_time=None):
        if permission_code == SCHOOL_WIDE_PERMISSION:
            rule(not group, "Quyền duyệt thực đơn áp dụng toàn trường.")
        else:
            rule(group, "Quyền này cần xác định lớp.")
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
