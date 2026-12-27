"""RBAC: vai trò demo, màn hình được mở và ngữ cảnh người đang thao tác (Actor).

Actor chỉ dựa vào hợp đồng (GrantQuery của TV1, TeachingScope của TV2), nên
kiểm thử được bằng lớp giả mà không cần SQLite.
"""
from .dates import parse_day, parse_time
from .errors import STAFF_AWAY, AuthenticationError, NotFound, allowed, found, rule
from .immutable import immutable
from .statuses import AccountStatus

# Vai trò demo -> (ID tài khoản, tên hiển thị). Một tài khoản có thể mang nhiều vai trò.
ROLES = {
    "bgh": (2, "Hiệu trưởng"), "deputy": (8, "Phó hiệu trưởng chuyên môn"),
    "vp": (7, "Văn phòng"), "gv": (1, "Giáo viên An"),
    "gv2": (3, "Giáo viên Hà"), "gv3": (4, "Giáo viên Mai"),
    "kt": (5, "Kế toán"), "bep": (6, "Bộ phận bếp"), "truc": (4, "Nhân sự trực"),
    "nh": (7, "Duyệt nhận trẻ hộ"), "hy": (7, "Duyệt hủy lượt trả"),
    "cc": (3, "Duyệt chuyên cần"), "td": (8, "Duyệt thực đơn"),
}
# Vai trò được trao theo lần cấp quyền: chỉ dùng được khi quyền còn hiệu lực.
GRANTED_ROLES = {"truc": "TRUC_NV08", "nh": "DUYET", "hy": "DUYET_HUY_TRA",
                 "cc": "DUYET_CHUYEN_CAN", "td": "DUYET_THUC_DON"}
TEACHERS = frozenset({"gv", "gv2", "gv3"})
MANAGEMENT = frozenset({"bgh", "deputy"})

SCREENS = {
    "01": ("Quản trị tài khoản", "bgh"),
    "02": ("Cập nhật danh mục dùng chung", "bgh deputy vp kt"),
    "03": ("Thiết lập cấu hình vận hành", "bgh deputy"),
    "04": ("Quản lý hồ sơ trẻ", "bgh deputy vp gv gv2 gv3"),
    "05": ("Quản lý xếp lớp", "bgh deputy vp"),
    "06": ("Quản lý hồ sơ nhân sự", "bgh deputy vp"),
    "07": ("Quản lý phân công giảng dạy", "bgh deputy vp gv gv2 gv3"),
    "08": ("Quản lý giao nhận trẻ", "vp gv gv2 gv3 truc nh hy"),
    "09": ("Quản lý chuyên cần", "gv gv2 gv3 cc"),
    "10": ("Quản lý thực đơn", "bgh deputy bep gv gv2 gv3 td"),
    "11": ("Quản lý suất ăn", "bep gv gv2 gv3"),
    "12": ("Lập bảng phải thu", "bgh deputy kt"),
    "13": ("Quản lý thanh toán học phí", "bgh deputy kt"),
    "14": ("Quản lý báo cáo", "bgh deputy vp kt bep gv gv2 gv3"),
}
# Nhóm và nhãn menu theo cây BFD. Quyền màn hình vẫn do SCREENS quản lý.
MENU_GROUPS = (
    ("Quản trị hệ thống", ("01", "03")),
    ("Quản lý thông tin danh mục", ("02",)),
    ("Quản lý trẻ và lớp học", ("04", "05", "08", "09")),
    ("Quản lý nhân sự", ("06", "07")),
    ("Báo cáo thống kê", ("14",)),
    ("Quản lý học phí", ("12", "13")),
    ("Quản lý bữa ăn", ("10", "11")),
)
# Màn hình mà giáo viên và vai trò được cấp quyền chỉ thấy lớp trong phạm vi.
CLASS_SCOPED_SCREENS = frozenset({"04", "08", "09", "10", "11"})
# Điểm vào sau đăng nhập theo vai: (nhãn, màn hình). None là trang Việc chờ duyệt ở trang gốc.
ENTRY_POINTS = {
    "bgh": ("Việc chờ duyệt", None), "deputy": ("Việc chờ duyệt", None), "vp": ("MH-04", "04"),
    "gv": ("MH-08", "08"), "gv2": ("MH-08", "08"), "gv3": ("MH-08", "08"),
    "kt": ("MH-13", "13"), "bep": ("MH-11", "11"),
}


def screen_roles(screen):
    return SCREENS[screen][1].split()


def _role_grant_active(grants, account_id, role, stamp):
    # Thực đơn áp dụng toàn trường nên quyền theo một lớp không mở được vai duyệt thực đơn.
    return grants.has_grant(account_id, GRANTED_ROLES[role], None, stamp, any_group=role != "td")


@immutable
class Actor:
    """Người đang thao tác: vai trò, tài khoản, ngày và giờ nghiệp vụ."""

    def __init__(self, role, account, day, hour, grants, teaching):
        allowed(isinstance(role, str) and role in ROLES, "Chọn vai trò demo hợp lệ.")
        self.role = role
        self.day, self.hour = parse_day(day), parse_time(hour)
        self.stamp = self.day + " " + self.hour
        self.id = account["id"]
        allowed(account["trang_thai"] == AccountStatus.ACTIVE, "Tài khoản đã khóa.")
        self.staff = account["nhanSu"]
        self._grants, self._teaching = grants, teaching

    @property
    def is_teacher(self):
        return self.role in TEACHERS

    @property
    def is_management(self):
        return self.role in MANAGEMENT

    def allow_screen(self, screen):
        if screen not in SCREENS:
            raise NotFound("Màn hình không tồn tại.")
        allowed(self.role in screen_roles(screen), "Vai trò không có quyền mở màn hình.")
        self.require_active_role()

    def require_active_role(self):
        if self.role in GRANTED_ROLES:
            allowed(_role_grant_active(self._grants, self.id, self.role, self.stamp),
                    "Quyền đã hết hiệu lực hoặc không đúng phạm vi.")

    def require_role(self, roles, message="Vai trò không có quyền thực hiện."):
        allowed(self.role in roles, message)

    def has_grant(self, code, group=None, day=None, hour=None, any_group=False):
        stamp = (day or self.day) + " " + (hour or self.hour)
        return self._grants.has_grant(self.id, code, group, stamp, any_group)

    def group_allowed(self, group, day=None, hour=None):
        day = day or self.day
        if self.is_teacher:
            return self._teaching.is_teaching(self.staff, group, day, hour)
        if self.role in GRANTED_ROLES:
            return self.has_grant(GRANTED_ROLES[self.role], group, day, hour)
        return True

    def require_group(self, group, day=None, hour=None):
        allowed(group and self.group_allowed(group, day, hour), "Ngoài phạm vi lớp, ngày hoặc ca được giao.")


def require_active_child(actor, enrollment, child, day=None):
    """Trẻ phải có lớp hiệu lực tại ngày và lớp đó trong phạm vi của người thao tác."""
    day = day or actor.day
    placement = enrollment.active_placement(child, day)
    rule(placement, "Trẻ chưa có lớp hiệu lực trong ngày.")
    actor.require_group(placement["lop"], day)
    return placement


class ActorFactory:
    """Dựng Actor cho mỗi yêu cầu từ vai trò demo hoặc phiên đăng nhập."""

    def __init__(self, accounts, grants, teaching, staffing):
        self._accounts, self._grants, self._teaching, self._staffing = accounts, grants, teaching, staffing

    def _away(self, account, day):
        """Nhân sự của tài khoản đang tạm nghỉ hoặc đã nghỉ việc tại ngày (YC-NS-05)."""
        return self._staffing.work_status(account["nhanSu"], day).away

    def demo_roles(self, day, hour):
        stamp = parse_day(day) + " " + parse_time(hour)
        roles = {}
        accounts = {account_id: self._accounts.account(account_id) for account_id in {pair[0] for pair in ROLES.values()}}
        for role, (account_id, label) in ROLES.items():
            account = accounts[account_id]
            if account and account["trang_thai"] == AccountStatus.ACTIVE and not self._away(account, day) and (
                    role not in GRANTED_ROLES or _role_grant_active(self._grants, account_id, role, stamp)):
                roles[role] = label
        return roles

    def session_roles(self, account_id, day, hour):
        account = found(self._accounts.account(account_id))
        allowed(account["trang_thai"] == AccountStatus.ACTIVE, "Tài khoản đang bị khóa.")
        stamp = parse_day(day) + " " + parse_time(hour)
        if self._away(account, day):
            raise AuthenticationError(STAFF_AWAY)
        # Hệ thống con chính đứng đầu, rồi các hệ thống con kiêm nhiệm, cuối cùng là quyền chuyên trách.
        # Mỗi yêu cầu vẫn chạy bằng đúng một vai, nên chức năng của các hệ thống con không bị gộp (UC-01 bước 2).
        held = (account["vai_tro_co_ban"], *account["he_thong_con"])
        roles = [role for role in dict.fromkeys(held) if role in ROLES]
        roles += [role for role in GRANTED_ROLES if _role_grant_active(self._grants, account_id, role, stamp)]
        return {role: self._label(role, account_id) for role in roles}

    @staticmethod
    def _label(role, account_id):
        """Tên hiển thị của vai; "Giáo viên An" chỉ dành cho chính tài khoản mẫu đó."""
        owner, label = ROLES[role]
        return "Giáo viên" if role in TEACHERS and owner != account_id else label

    def build(self, role, day, hour, session_account=None):
        if session_account is not None:
            roles = self.session_roles(session_account, day, hour)
            role = role or next(iter(roles), None)
            allowed(role in roles, "Vai trò không thuộc tài khoản hoặc quyền đã hết hiệu lực.")
            account_id = session_account
        else:
            allowed(isinstance(role, str) and role in ROLES, "Chọn vai trò demo hợp lệ.")
            account_id = ROLES[role][0]
        account = found(self._accounts.account(account_id))
        return Actor(role, account, day, hour, self._grants, self._teaching)
