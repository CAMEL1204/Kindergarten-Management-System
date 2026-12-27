"""Hai chế độ làm bài. Đây là chỗ duy nhất chúng khác nhau (mẫu Strategy).

Service chỉ gọi qua `SessionMode`, nên thêm chế độ mới là thêm một lớp con và ghi vào `MODES`.
"""
from abc import ABC, abstractmethod

from .errors import InvalidInput

MAX_MINUTES = 180


class SessionMode(ABC):
    code = ""
    name = ""

    @abstractmethod
    def deadline(self, start, minutes):
        """Hạn nộp tính bằng giây, hoặc None nếu không giới hạn."""

    @abstractmethod
    def can_edit(self, session, answer):
        """Còn được đổi đáp án và phần viết không."""

    @abstractmethod
    def can_check(self, session, answer):
        """Được chấm riêng câu này ngay không."""

    @abstractmethod
    def grades_blank(self):
        """Khi đóng phiên, câu chưa chấm có được tính không."""

    def can_reveal(self, answer):
        """QT-OT-06: chỉ mở đáp án của câu đã chấm."""
        return answer.graded

    def closing_time(self, session, now):
        """Lúc kết thúc ghi vào phiên. Không sớm hơn lúc bắt đầu, không muộn hơn hạn nộp."""
        end = max(now, session.started_at)
        return end if session.deadline is None else min(end, session.deadline)

    def expired(self, session, now):
        return session.running and session.deadline is not None and now >= session.deadline


class PracticeMode(SessionMode):
    code = "luyen_tap"
    name = "Luyện tập"

    def deadline(self, start, minutes):
        if minutes is not None:
            raise InvalidInput("Luyện tập không giới hạn thời gian.", "minutes")
        return None

    def can_edit(self, session, answer):
        return session.running and not answer.graded

    def can_check(self, session, answer):
        return session.running and not answer.graded

    def grades_blank(self):
        return False


class ExamMode(SessionMode):
    code = "thi_thu"
    name = "Thi thử"

    def deadline(self, start, minutes):
        if minutes is None or not 1 <= minutes <= MAX_MINUTES:
            raise InvalidInput(f"Thời gian thi thử từ 1 đến {MAX_MINUTES} phút.", "minutes")
        return start + minutes * 60

    def can_edit(self, session, answer):
        return session.running

    def can_check(self, session, answer):
        return False

    def grades_blank(self):
        return True


MODES = {mode.code: mode for mode in (PracticeMode(), ExamMode())}
