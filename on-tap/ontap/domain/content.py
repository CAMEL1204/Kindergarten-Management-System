"""Nội dung học: nhánh, chủ đề, bài lý thuyết, câu hỏi. Tất cả là đối tượng bất biến."""
from dataclasses import dataclass
from hashlib import sha256

LEVELS = {1: "Nhận biết", 2: "Thông hiểu", 3: "Vận dụng", 4: "Vận dụng cao"}
OPTION_COUNT = 4
RIGHT = 0  # Phương án đúng luôn đứng đầu trong tệp nội dung


@dataclass(frozen=True)
class Option:
    text: str
    reason: str = ""


@dataclass(frozen=True)
class Source:
    """Nơi đối chiếu câu hỏi: tệp của bài tập lớn, slide bài giảng hoặc kiến thức bổ sung."""
    file: str = ""
    contains: str = ""
    lecture: str = ""
    at: str = ""

    @property
    def outside(self):
        return not self.file and not self.lecture


@dataclass(frozen=True)
class Question:
    code: str
    topic: str
    level: int
    prompt: str
    options: tuple
    explanation: str
    key_points: tuple
    source: Source
    expect: str = ""

    def fingerprint(self):
        """Đổi đề, phương án hoặc ý chính thì dấu vân tay đổi. Sửa lời giải thích thì không."""
        parts = [self.prompt, *(o.text for o in self.options), *self.key_points]
        return sha256("\x1f".join(parts).encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class Lesson:
    text: str


@dataclass(frozen=True)
class Topic:
    code: str
    branch: str
    title: str
    lesson: Lesson
    questions: tuple


@dataclass(frozen=True)
class Branch:
    code: str
    title: str
    group: str
    topics: tuple


@dataclass(frozen=True)
class Lecture:
    code: str
    file: str
    pages: int
    unit: str


class Catalog:
    """Toàn bộ nội dung đã nạp, tra được theo mã."""

    def __init__(self, branches, lectures=()):
        self.branches = tuple(branches)
        self.lectures = {lecture.code: lecture for lecture in lectures}
        self._topics = {t.code: t for b in self.branches for t in b.topics}
        self._questions = {q.code: q for t in self._topics.values() for q in t.questions}

    def topics(self):
        return tuple(self._topics.values())

    def topic(self, code):
        return self._topics.get(code)

    def questions(self):
        return tuple(self._questions.values())

    def question(self, code):
        return self._questions.get(code)
