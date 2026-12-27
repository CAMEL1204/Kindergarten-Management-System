"""Tình trạng từng câu (QT-OT-09, 10) và mức thành thạo của một nhóm câu (QT-OT-11)."""
from dataclasses import dataclass

NEW, WRONG, REVIEW, MASTERED = "chua_lam", "sai", "dang_on", "da_nam"
STATUS_NAMES = {NEW: "Chưa làm", WRONG: "Sai", REVIEW: "Đang ôn", MASTERED: "Đã nắm"}
DUE = (WRONG, REVIEW)

OFTEN_WRONG_FROM = 3
STREAK_AFTER_WRONG = 2


@dataclass(frozen=True)
class Attempt:
    """Một lần câu được chấm. `complete` là None khi chưa tự đối chiếu ý chính."""
    correct: bool
    complete: bool | None = None


class QuestionHistory:
    """Các lần làm của một câu, xếp từ cũ đến mới."""

    def __init__(self, attempts=()):
        self.attempts = tuple(attempts)

    def wrong_count(self):
        return sum(not a.correct for a in self.attempts)

    def right_count(self):
        return len(self.attempts) - self.wrong_count()

    def often_wrong(self):
        return self.wrong_count() >= OFTEN_WRONG_FROM

    def _streak(self):
        count = 0
        for attempt in reversed(self.attempts):
            if not attempt.correct:
                break
            count += 1
        return count

    def status(self):
        if not self.attempts:
            return NEW
        last = self.attempts[-1]
        if not last.correct:
            return WRONG
        just_recovered = self.wrong_count() > 0 and self._streak() < STREAK_AFTER_WRONG
        if just_recovered or last.complete is False:
            return REVIEW
        return MASTERED


class MasteryLevel:
    """Đổi tỷ lệ câu đã nắm thành mức. So sánh bằng số nguyên để không sai ở đúng 50% và 80%."""
    NONE, STARTED, FAIR, SOLID = "Chưa học", "Mới học", "Khá", "Vững"

    @classmethod
    def of(cls, statuses):
        statuses = tuple(statuses)
        total = len(statuses)
        if all(s == NEW for s in statuses):
            return cls.NONE
        mastered = statuses.count(MASTERED)
        if mastered * 100 >= total * 80:
            return cls.SOLID
        if mastered * 100 >= total * 50:
            return cls.FAIR
        return cls.STARTED


def score(correct, total):
    """Điểm thang 10, làm tròn 2 chữ số, nửa thì làm tròn lên (QT-OT-08)."""
    if total == 0:
        return 0.0
    return (correct * 2000 + total) // (2 * total) / 100
