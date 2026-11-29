"""NV04 - Hồ sơ nhân sự và biến động (UC-04).

Nghỉ ngắn ngày (≤ 5 ngày làm việc) là đơn nghỉ NV05 (QT-PC-06), không khóa tài
khoản. Tạm nghỉ dài hơn là biến động NV04 (QT-NS-03).
"""
from ...shared.dates import next_day, weekdays_between
from ...shared.errors import rule, valid

STAFF_STATUSES = ("Đang làm", "Tạm nghỉ", "Nghỉ")
WORKING, TEMPORARY_LEAVE = "Đang làm", "Tạm nghỉ"


class StaffChange:
    """Một biến động nhân sự: ngày cuối nhập tính cả, lưu mốc không tính."""

    def __init__(self, status, start, last_day, short_leave_limit):
        valid(status in STAFF_STATUSES, "Biến động nhân sự không hợp lệ.")
        valid(last_day is None or last_day >= start, "Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        self.status, self.start = status, start
        self.end = next_day(last_day) if last_day else None
        rule(status != TEMPORARY_LEAVE or self.end, "Nhập ngày kết thúc tạm nghỉ.")
        if status == TEMPORARY_LEAVE:
            rule(weekdays_between(start, self.end) > short_leave_limit,
                 f"Nghỉ tối đa {short_leave_limit} ngày làm việc dùng đơn nghỉ tại MH-07.")

    @property
    def keeps_class(self):
        """Đang làm thì giữ lớp và được dạy thay; tạm nghỉ hoặc nghỉ thì không."""
        return int(self.status == WORKING)

    @staticmethod
    def ensure_unconfirmed(row):
        rule(row["nguoi_xac_nhan"] is None, "Biến động đã xác nhận.")
