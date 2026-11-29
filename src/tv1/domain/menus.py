"""NV07 - Thực đơn tuần, bữa ăn, thông báo và phản hồi (UC-17)."""
from ...shared.dates import days_between, is_monday
from ...shared.errors import rule

MEAL_KINDS = ("Sáng", "Trưa", "Xế")
APPROVED = "Đã duyệt"
DRAFT = "Nháp"


class WeeklyMenu:
    """Phiên thực đơn của một tuần bắt đầu từ thứ hai."""

    def __init__(self, row):
        self.row = row

    @staticmethod
    def ensure_week_start(day):
        rule(is_monday(day), "Ngày đầu tuần phải là thứ hai.")

    def ensure_draft(self):
        rule(self.row["trang_thai"] == DRAFT, "Chỉ sửa thực đơn nháp.")

    def ensure_in_week(self, day):
        rule(0 <= days_between(self.row["tuan"], day) <= 6, "Ngày nằm ngoài tuần thực đơn.")

    def ensure_announceable(self):
        rule(self.row["trang_thai"] == APPROVED and not self.row["luc_thong_bao"],
             "Thực đơn chưa duyệt hoặc đã thông báo.")

    def ensure_announced(self):
        rule(self.row["trang_thai"] == APPROVED and self.row["luc_thong_bao"], "Thực đơn chưa được thông báo.")
