"""RBAC: vai trò demo, màn hình được mở và ngữ cảnh người đang thao tác (Actor).

Actor chỉ dựa vào hợp đồng (GrantQuery của TV1, TeachingScope của TV2), nên
kiểm thử được bằng lớp giả mà không cần SQLite.
"""
from .dates import parse_day, parse_time
from .errors import NotFound, allowed, found, rule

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
    "01": ("Tài khoản & phân quyền", "bgh deputy"),
    "02": ("Danh mục dùng chung", "bgh deputy vp kt"),
    "03": ("Cấu hình vận hành", "bgh deputy"),
    "04": ("Hồ sơ trẻ & tiếp nhận", "bgh deputy vp gv gv2 gv3"),
    "05": ("Xếp lớp & sĩ số", "bgh deputy vp"),
    "06": ("Hồ sơ nhân sự", "bgh deputy vp"),
    "07": ("Phân công & lịch", "bgh deputy vp gv gv2 gv3"),
    "08": ("Đón trả & báo nghỉ", "bgh deputy vp gv gv2 gv3 truc nh hy"),
    "09": ("Tình hình đi học trong ngày", "bgh deputy gv gv2 gv3 cc"),
    "10": ("Thực đơn tuần", "bgh deputy bep gv gv2 gv3 td"),
    "11": ("Suất ăn theo bữa", "bep gv gv2 gv3"),
    "12": ("Bảng phải thu & đối soát tiền ăn", "bgh deputy kt"),
    "13": ("Thu tiền, biên lai & công nợ", "bgh deputy kt"),
    "14": ("Báo cáo", "bgh deputy vp kt bep gv gv2 gv3"),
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
MENU_LABELS = {"09": "Điểm danh"}
BFD_MENU_LABELS = {
    "01": "Quản trị tài khoản",
    "02": "Cập nhật danh mục dùng chung",
    "03": "Thiết lập cấu hình vận hành",
    "04": "Quản lý hồ sơ trẻ",
    "05": "Quản lý xếp lớp",
    "06": "Quản lý hồ sơ nhân sự",
    "07": "Quản lý phân công giảng dạy",
    "08": "Quản lý giao nhận trẻ",
    "09": "Quản lý chuyên cần",
    "10": "Quản lý thực đơn",
    "11": "Quản lý suất ăn",
    "12": "Lập bảng phải thu",
    "13": "Quản lý thanh toán học phí",
    "14": "Quản lý báo cáo",
}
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


class Actor:
    """Người đang thao tác: vai trò, tài khoản, ngày và giờ nghiệp vụ."""

    def __init__(self, role, account, day, hour, grants, teaching):
        allowed(isinstance(role, str) and role in ROLES, "Chọn vai trò demo hợp lệ.")
        self.role = role
        self.day, self.hour = parse_day(day), parse_time(hour)
        self.stamp = self.day + " " + self.hour
        self.id = account["id"]
        allowed(account["trang_thai"] == "Hoạt động", "Tài khoản đã khóa.")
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
        if self.role in GRANTED_ROLES:
            allowed(self.has_grant(GRANTED_ROLES[self.role], any_group=True), "Quyền đã hết hiệu lực.")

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

    def __init__(self, accounts, grants, teaching):
        self._accounts, self._grants, self._teaching = accounts, grants, teaching

    def session_roles(self, account_id, day, hour):
        account = found(self._accounts.account(account_id))
        allowed(account["trang_thai"] == "Hoạt động", "Tài khoản đang bị khóa.")
        stamp = parse_day(day) + " " + parse_time(hour)
        return {
            role: label for role, (demo_account, label) in ROLES.items()
            if (self._grants.has_grant(account_id, GRANTED_ROLES[role], None, stamp, True)
                if role in GRANTED_ROLES else account.get("vai_tro_co_ban", role if demo_account == account_id else None) == role)
        }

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
