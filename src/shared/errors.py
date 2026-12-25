"""Cây ngoại lệ dùng chung cho cả hai phân hệ.

Mỗi lớp con gắn sẵn mã HTTP để tầng giao diện trả lỗi mà không cần biết lỗi từ đâu.
"""


class AppError(Exception):
    """Gốc của mọi lỗi nghiệp vụ hoặc hạ tầng mà hệ thống chủ động báo."""

    status = 500

    def __init__(self, message, status=None, field=None):
        super().__init__(message)
        self.message = message
        # Tên trường nhập gây lỗi (nếu biết) để biểu mẫu và tệp nhập chỉ đúng ô cần sửa.
        self.field = field
        if status is not None:
            self.status = status


class ValidationError(AppError):
    """Dữ liệu nhập sai định dạng, thiếu trường hoặc ngoài miền giá trị."""

    status = 400


class AuthenticationError(AppError):
    """Sai tên đăng nhập, mật khẩu hoặc phiên đăng nhập."""

    status = 401


# Dùng cho cả đăng nhập lẫn phiên đang mở (YC-NS-05, NFR-02).
STAFF_AWAY = "Tài khoản tạm ngừng vì nhân sự đang tạm nghỉ hoặc đã nghỉ việc. Liên hệ Ban giám hiệu."


class PermissionDenied(AppError):
    """Vai trò, phạm vi lớp hoặc thời hạn quyền không cho phép thao tác."""

    status = 403


class NotFound(AppError):
    """Bản ghi, màn hình hoặc thao tác không tồn tại."""

    status = 404


class UnsupportedMedia(AppError):
    """Yêu cầu gửi sai kiểu nội dung."""

    status = 415


class BusinessRuleViolation(AppError):
    """Vi phạm quy tắc nghiệp vụ QT-*."""

    status = 409


class StaleState(BusinessRuleViolation):
    """Bản ghi đã đổi trạng thái kể từ lúc người dùng tải danh sách."""


class DataIntegrityError(BusinessRuleViolation):
    """CSDL từ chối ghi: trùng khóa, thiếu tham chiếu hoặc trigger nghiệp vụ chặn."""

    GENERIC = "Dữ liệu trùng, thiếu tham chiếu hoặc vi phạm ràng buộc nghiệp vụ."

    @classmethod
    def from_database(cls, raw_message):
        """Trigger RAISE đã viết sẵn câu tiếng Việt thì giữ, lỗi ràng buộc kỹ thuật thì đổi câu chung."""
        return cls(cls.GENERIC if "constraint failed" in raw_message else raw_message)


class InfrastructureError(AppError):
    """Cơ sở dữ liệu hoặc tệp cấu hình không dùng được."""

    status = 503


def rule(condition, message, field=None):
    """Báo vi phạm quy tắc nghiệp vụ khi điều kiện sai."""
    if not condition:
        raise BusinessRuleViolation(message, field=field)


def valid(condition, message, field=None):
    """Báo dữ liệu nhập không hợp lệ khi điều kiện sai."""
    if not condition:
        raise ValidationError(message, field=field)


def allowed(condition, message):
    """Báo thiếu quyền khi điều kiện sai."""
    if not condition:
        raise PermissionDenied(message)


def found(value, message="Không tìm thấy bản ghi."):
    """Trả lại giá trị nếu có, ngược lại báo không tìm thấy."""
    if value is None:
        raise NotFound(message)
    return value
