"""NV07 - Thực đơn tuần, bữa ăn, thông báo và phản hồi (UC-17)."""
from ...shared.dates import days_between, is_monday
from ...shared.errors import rule
from ...shared.immutable import immutable, read_only
from ...shared.statuses import ApprovalStatus

MEAL_KINDS = ("Sáng", "Trưa", "Xế")


@immutable
class WeeklyMenu:
    """Phiên thực đơn của một tuần bắt đầu từ thứ hai."""

    def __init__(self, row):
        self.row = read_only(row)

    @staticmethod
    def ensure_week_start(day):
        rule(is_monday(day), "Ngày đầu tuần phải là thứ hai.")

    def ensure_draft(self):
        rule(self.row["trang_thai"] == ApprovalStatus.DRAFT, "Chỉ sửa thực đơn nháp.")

    def ensure_in_week(self, day):
        rule(0 <= days_between(self.row["tuan"], day) <= 6, "Ngày nằm ngoài tuần thực đơn.")

    def ensure_announceable(self):
        rule(self.row["trang_thai"] == ApprovalStatus.APPROVED, "Thực đơn chưa duyệt.")

    def ensure_announced(self):
        rule(self.row["trang_thai"] == ApprovalStatus.APPROVED and self.row["luc_thong_bao"],
             "Thực đơn chưa được thông báo.")
