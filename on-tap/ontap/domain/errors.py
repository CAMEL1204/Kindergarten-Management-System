"""Cây ngoại lệ. Mỗi lớp biết mã HTTP của mình nên tầng HTTP không phải hỏi từng loại."""


class AppError(Exception):
    status = 500

    def __init__(self, message, field=None, **extra):
        super().__init__(message)
        self.message = message
        self.field = field
        self.extra = extra

    def as_dict(self):
        body = {"error": self.message, **self.extra}
        if self.field:
            body["field"] = self.field
        return body


class InvalidInput(AppError):
    """Dữ liệu gửi lên sai kiểu, thiếu hoặc ngoài khoảng cho phép."""
    status = 400


class NotAllowed(AppError):
    """Yêu cầu đến từ nơi không được phép ghi."""
    status = 403


class NotFound(AppError):
    status = 404


class StateConflict(AppError):
    """Dữ liệu đúng nhưng trạng thái hiện tại không cho làm."""
    status = 409


class StoreError(AppError):
    """Không mở hoặc không ghi được tệp lịch sử. Giao diện giữ bài lại và thử lưu lần nữa."""
    status = 503


class ContentError(Exception):
    """Tệp nội dung sai cấu trúc. Máy chủ không khởi động khi gặp lỗi này."""

    def __init__(self, problems):
        super().__init__("Nội dung có lỗi:\n" + "\n".join(f"- {p}" for p in problems))
        self.problems = list(problems)
