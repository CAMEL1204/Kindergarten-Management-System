"""Enum trạng thái dùng chung. Trạng thái riêng của một nghiệp vụ nằm ở domain của nghiệp vụ đó.

Mỗi thành viên vừa là Enum vừa là chuỗi: ghi thẳng vào SQLite, JSON được và so sánh được với
giá trị đọc từ CSDL. Giá trị phải thuộc ràng buộc CHECK của cột, tests/unit/test_domain_guards.py kiểm tra.
"""
from enum import Enum


class StatusText(str, Enum):
    """Gốc của các Enum trạng thái: in ra và ghép chuỗi luôn cho giá trị tiếng Việt, không cho tên thành viên."""

    def __str__(self):
        return self.value

    def __format__(self, spec):
        return format(self.value, spec)


class ApprovalStatus(StatusText):
    DRAFT = "Nháp"
    PENDING = "Chờ duyệt"
    APPROVED = "Đã duyệt"
    REJECTED = "Từ chối"


class ConfirmationStatus(StatusText):
    """Việc chỉ cần một người xác nhận: lưu ý chăm sóc, biến động nhân sự."""

    PENDING = "Chờ xác nhận"
    CONFIRMED = "Đã xác nhận"


class AccountStatus(StatusText):
    ACTIVE = "Hoạt động"
    LOCKED = "Khóa"


class StaffStatus(StatusText):
    WORKING = "Đang làm"
    TEMPORARY_LEAVE = "Tạm nghỉ"
    RESIGNED = "Nghỉ"


class AttendanceResult(StatusText):
    PRESENT = "Có mặt"
    EXCUSED = "Vắng có phép"
    UNEXCUSED = "Vắng không phép"
    UNVERIFIED = "Chờ xác minh"
