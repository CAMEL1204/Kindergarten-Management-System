"""F1.0 - Danh mục dùng chung, hiệu lực lớp, miễn giảm và cấu hình vận hành (UC-03)."""
import unicodedata

from ...shared.dates import month_after
from ...shared.errors import allowed, rule, valid
from ...shared.immutable import immutable
from ...shared.reporting import METRIC_DEPARTMENTS
from ...shared.statuses import ApprovalStatus, StatusText

FEE_KINDS = ("Biểu phí", "Loại miễn giảm")
REPORT_KIND = "Loại báo cáo"
CATALOG_KINDS = ("Biểu phí", "Loại miễn giảm", "Lịch nghỉ", REPORT_KIND, "Danh mục trường", "Năm học", "Nhóm tuổi")
WAIVER_KINDS = ("Miễn giảm", "Loại miễn giảm")
# HIEU_LUC_LOP.quyet_dinh giữ giá trị này khi lớp còn chờ, và giữ số quyết định khi đã duyệt.
UNDECIDED = "Chưa duyệt"


class ClassStatus(StatusText):
    CLASS_ACTIVE = "Hoạt động"
    CLASS_STOPPED = "Ngừng"


CLASS_ACTIVE, CLASS_STOPPED = ClassStatus


class CatalogPolicy:
    """Ai được lập và trình mục danh mục nào."""

    @staticmethod
    def ensure_can_create(is_management, role, kind):
        allowed(is_management or (role == "kt" and kind in FEE_KINDS), "Vai trò không được lập loại danh mục này.")

    @staticmethod
    def ensure_can_submit(is_management, kind):
        allowed(is_management or kind in FEE_KINDS, "Ngoài phạm vi danh mục.")


class ReportKind:
    """Loại báo cáo phải có chỉ tiêu, bộ phận lập, phạm vi, kỳ và hạn gửi (UC-02 bước 1, YC-BC-05)."""

    FIELDS = {"chi_tieu": "chỉ tiêu báo cáo", "bo_phan": "bộ phận lập", "pham_vi": "phạm vi",
              "ky": "kỳ báo cáo", "han_gui": "hạn gửi"}

    @classmethod
    def ensure_complete(cls, data):
        for key, label in cls.FIELDS.items():
            valid(data.get(key), f"Loại báo cáo cần {label}.", key)
        valid(METRIC_DEPARTMENTS.get(data["chi_tieu"]) == data["bo_phan"],
              "Chỉ tiêu không thuộc bộ phận lập đã chọn.", "bo_phan")
        first_day = data["ky"] + "-01"
        valid(data["tu_ngay"] <= first_day <= (data.get("den_ngay") or first_day),
              "Khoảng hiệu lực phải gồm ngày đầu của kỳ báo cáo.", "tu_ngay")


@immutable
class ClassTerm:
    """Hiệu lực lớp: chỉ tiêu không vượt trần sĩ số theo nhóm tuổi (NV02 §3)."""

    def __init__(self, target, cap):
        rule(0 <= target <= cap, f"Chỉ tiêu vượt {cap} trẻ.")
        self.target = target

    @staticmethod
    def ensure_decision_number(number, field="quyet_dinh"):
        """Số quyết định gõ trùng tên trạng thái chờ sẽ làm lớp đã duyệt thành chưa duyệt."""
        plain = " ".join(unicodedata.normalize("NFC", number).split()).casefold()
        valid(plain != UNDECIDED.casefold(), "Nhập số ghi trên quyết định, không nhập trạng thái.", field)


@immutable
class WaiverRequest:
    """Đơn miễn giảm theo trẻ: đúng một trong mức tiền hoặc tỷ lệ; kỳ cuối tính cả."""

    def __init__(self, kind_row, amount, percent, first_month, last_month=None):
        rule(kind_row["loai"] in WAIVER_KINDS and kind_row["trang_thai"] == ApprovalStatus.APPROVED,
             "Chọn loại miễn giảm đã duyệt.")
        valid((amount is None) != (percent is None), "Nhập đúng một trong mức tiền hoặc tỷ lệ.")
        valid(percent is None or 1 <= percent <= 100, "Tỷ lệ miễn giảm phải từ 1 đến 100.")
        valid(last_month is None or last_month >= first_month, "Kỳ cuối phải từ kỳ đầu trở đi.")
        self.amount, self.percent = amount, percent
        self.first_month = first_month
        self.end_month = month_after(last_month) if last_month else None


class OperatingConfig:
    """Phiên cấu hình mốc giờ: thứ tự đón -> chốt sáng -> bàn giao -> khóa ngày -> chốt trưa -> chốt xế -> trả."""

    def __init__(self, times):
        rule(times["don_tu"] < times["don_den"] and times["tra_tu"] < times["tra_den"],
             "Giờ bắt đầu đón, trả phải trước giờ kết thúc.")
        rule(times["don_tu"] <= times["chot_sang"] <= times["ban_giao"] <= times["khoa_ngay"]
             <= times["chot_trua"] < times["chot_xe"] <= times["tra_den"] and times["don_den"] <= times["ban_giao"],
             "Kiểm tra thứ tự mốc đón, bàn giao, khóa và chốt suất.")

    @staticmethod
    def next_revision(start, last):
        """Phiên mới phải bắt đầu sau phiên hiện hành; trả về (số phiên, có cần đóng phiên cũ)."""
        rule(not last or start > last["tu_ngay"], "Phiên mới cần bắt đầu sau phiên hiện hành.")
        close_previous = bool(last and (not last["den_ngay"] or last["den_ngay"] > start))
        return (last["phien"] + 1 if last else 1), close_previous
