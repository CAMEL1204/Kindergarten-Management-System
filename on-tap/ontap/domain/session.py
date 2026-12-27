"""Phiên làm bài và câu trả lời trong phiên."""
from dataclasses import dataclass, field

from .content import OPTION_COUNT, RIGHT

LETTERS = "ABCD"
RUNNING, FINISHED = "dang_lam", "da_xong"
MAX_EXPLANATION = 2000


@dataclass(frozen=True)
class Answer:
    order: int
    question: str
    fingerprint: str
    option_order: tuple
    point_count: int
    choice: int | None = None
    explanation: str = ""
    flagged: bool = False
    graded_at: int | None = None
    checked_at: int | None = None
    covered: tuple = ()

    def __post_init__(self):
        if sorted(self.option_order) != list(range(OPTION_COUNT)):
            raise ValueError(f"Thứ tự phương án không hợp lệ: {self.option_order}")

    @property
    def graded(self):
        return self.graded_at is not None

    def is_correct(self):
        return self.choice == RIGHT

    def option_of(self, letter):
        """Chữ cái trên màn hình → số phương án trong tệp nội dung."""
        return self.option_order[LETTERS.index(letter)]

    def letter_of(self, option):
        return None if option is None else LETTERS[self.option_order.index(option)]


@dataclass(frozen=True)
class Session:
    id: int
    mode: str
    state: str
    started_at: int
    deadline: int | None = None
    finished_at: int | None = None
    source_id: int | None = None
    scope: dict = field(default_factory=dict)
    answers: tuple = ()

    @property
    def running(self):
        return self.state == RUNNING

    def answer(self, order):
        return next((a for a in self.answers if a.order == order), None)
