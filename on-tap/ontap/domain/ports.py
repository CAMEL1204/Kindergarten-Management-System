"""Hợp đồng mà tầng nghiệp vụ cần. Tầng dữ liệu cài đặt, `app.py` ghép vào."""
from abc import ABC, abstractmethod


class Clock(ABC):
    @abstractmethod
    def now(self):
        """Số giây Unix hiện tại."""


class ContentSource(ABC):
    @abstractmethod
    def load(self):
        """Trả về `Catalog`, hoặc báo `ContentError`."""


class SessionStore(ABC):
    @abstractmethod
    def create(self, mode, scope, started_at, deadline, answers, source_id=None):
        """Tạo phiên và các câu trong một giao dịch. Báo `StateConflict` khi đã có phiên dở."""

    @abstractmethod
    def get(self, session_id):
        """`Session` kèm các câu, hoặc None."""

    @abstractmethod
    def running(self):
        """Phiên đang làm, hoặc None."""

    @abstractmethod
    def all(self):
        """Mọi phiên, mới trước, kèm các câu."""

    @abstractmethod
    def save_answer(self, session_id, order, choice, explanation, flagged):
        """Lưu câu chưa chấm. Trả về False nếu câu đã bị chấm trong lúc đó."""

    @abstractmethod
    def flag(self, session_id, order, flagged):
        """Đánh dấu hoặc bỏ dấu một câu."""

    @abstractmethod
    def check(self, session_id, order, choice, explanation, at):
        """Lưu và chấm một câu trong một giao dịch. Trả về False nếu câu đã chấm rồi."""

    @abstractmethod
    def finish(self, session_id, at, grade_rest):
        """Đóng phiên. `grade_rest` thì chấm luôn các câu còn lại, kể cả câu trống."""

    @abstractmethod
    def set_points(self, session_id, order, covered, at):
        """Ghi các ý chính người học đã nêu được, thay cho lần ghi trước."""

    @abstractmethod
    def attempts(self):
        """Mã câu → các lần đã chấm, cũ trước: `(lúc, mã phiên, số phương án, đúng, đủ ý, dấu vân tay)`."""

    @abstractmethod
    def lessons_read(self):
        """Mã chủ đề → lúc đọc."""

    @abstractmethod
    def set_read(self, topic, at):
        """Ghi lúc đọc, hoặc bỏ dấu khi `at` là None."""
