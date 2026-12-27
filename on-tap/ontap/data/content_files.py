"""Đọc `content/` thành `Catalog` và kiểm tra cấu trúc theo mục 9 của bản thiết kế."""
import re
import tomllib
from collections import Counter
from pathlib import Path

from ..domain.content import (LEVELS, OPTION_COUNT, Branch, Catalog, Lecture, Lesson, Option,
                              Question, Source, Topic)
from ..domain.errors import ContentError
from ..domain.ports import ContentSource

QUESTIONS_PER_LEVEL = 2
QUESTION_KEYS = {"code", "level", "prompt", "answer", "explanation", "key_points", "source", "wrong", "expect"}


class ContentFiles(ContentSource):
    def __init__(self, folder):
        self.folder = Path(folder)
        self.problems = []

    def load(self):
        self.problems = []
        tree = self._toml(self.folder / "tree.toml")
        lectures = [Lecture(x["code"], x["file"], x["pages"], x["unit"]) for x in tree.get("lecture", [])]
        self.lectures = {x.code: x for x in lectures}
        branches = [self._branch(raw) for raw in tree.get("branch", [])]
        codes = [q.code for b in branches for t in b.topics for q in t.questions]
        codes += [t.code for b in branches for t in b.topics]
        self.problems += [f"Mã {code} bị trùng" for code, n in Counter(codes).items() if n > 1]
        if not branches:
            self.problems.append("tree.toml không có nhánh nào")
        if self.problems:
            raise ContentError(self.problems)
        return Catalog(branches, lectures)

    def _toml(self, path):
        try:
            return tomllib.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            self.problems.append(f"Thiếu tệp {path.name}")
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
            self.problems.append(f"{path.name}: {error}")
        return {}

    def _branch(self, raw):
        topics = tuple(self._topic(raw["code"], t["code"], t["title"]) for t in raw.get("topic", []))
        return Branch(raw["code"], raw["title"], raw.get("group", ""), topics)

    def _topic(self, branch, code, title):
        lesson = self.folder / "lessons" / f"{code}.md"
        text = lesson.read_text(encoding="utf-8") if lesson.exists() else ""
        if not text.strip():
            self.problems.append(f"Thiếu bài lý thuyết {code}.md")
        for image in re.findall(r"\]\((images/[^)]+)\)", text):
            if not (self.folder / image).exists():
                self.problems.append(f"{code}.md: thiếu hình {image}")
        raw = self._toml(self.folder / "questions" / f"{code}.toml").get("question", [])
        questions = tuple(filter(None, (self._question(code, i, q) for i, q in enumerate(raw, 1))))
        per_level = Counter(q.level for q in questions)
        if any(per_level[level] != QUESTIONS_PER_LEVEL for level in LEVELS):
            found = ", ".join(f"mức {level}: {per_level[level]}" for level in LEVELS)
            self.problems.append(f"{code}: mỗi mức phải có {QUESTIONS_PER_LEVEL} câu, đang có {found}")
        return Topic(code, branch, title, Lesson(text), questions)

    def _question(self, topic, position, raw):
        name = raw.get("code", f"{topic} câu thứ {position}")
        before = len(self.problems)

        def need(ok, message):
            if not ok:
                self.problems.append(f"{name}: {message}")

        def text(value):
            return isinstance(value, str) and bool(value.strip())

        need(not raw.keys() - QUESTION_KEYS, f"trường lạ {sorted(raw.keys() - QUESTION_KEYS)}")
        need(re.fullmatch(rf"{topic}-\d\d", str(raw.get("code", ""))), f"mã phải có dạng {topic}-01")
        need(raw.get("level") in LEVELS, "mức độ phải từ 1 đến 4")
        for key, label in (("prompt", "đề bài"), ("answer", "đáp án"), ("explanation", "giải thích")):
            need(text(raw.get(key)), f"thiếu {label}")
        points = raw.get("key_points", [])
        need(2 <= len(points) <= 3 and all(map(text, points)), "cần 2 hoặc 3 ý chính")
        wrong = raw.get("wrong", [])
        need(len(wrong) == OPTION_COUNT - 1, f"cần {OPTION_COUNT - 1} phương án sai")
        need(all(text(w.get("text")) and text(w.get("reason")) for w in wrong), "phương án sai thiếu chữ hoặc lý do")
        texts = [str(raw.get("answer", "")).strip(), *(str(w.get("text", "")).strip() for w in wrong)]
        need(len({t.casefold() for t in texts}) == len(texts), "có hai phương án giống nhau")
        source = raw.get("source", {})
        problem = self._source_problem(source)
        need(problem is None, problem)
        if len(self.problems) > before:
            return None
        options = (Option(texts[0], raw["explanation"].strip()),
                   *(Option(w["text"].strip(), w["reason"].strip()) for w in wrong))
        return Question(raw["code"], topic, raw["level"], raw["prompt"].strip(), options,
                        raw["explanation"].strip(), tuple(p.strip() for p in points),
                        Source(**source), raw.get("expect", ""))

    def _source_problem(self, source):
        keys = set(source)
        if keys == {"file", "contains"}:
            return None if source["contains"].strip() else "nguồn thiếu đoạn chữ đối chiếu"
        if keys == {"lecture", "at"}:
            lecture = self.lectures.get(source["lecture"])
            if lecture is None:
                return f"không có bài giảng {source['lecture']}"
            numbers = [int(n) for n in re.findall(r"\d+", source["at"])]
            if not numbers or min(numbers) < 1 or max(numbers) > lecture.pages:
                return f"{lecture.code} chỉ có {lecture.pages} {lecture.unit}, nguồn ghi {source['at']!r}"
            return None
        if source == {"outside": True}:
            source.clear()
            return None
        return "nguồn phải là file + contains, lecture + at, hoặc outside = true"


def stale_sources(catalog, root):
    """Câu có đoạn đối chiếu không còn trong tệp nguồn (QT-OT-02). Chỉ dùng khi soạn nội dung."""
    root, cache, problems = Path(root), {}, []
    for question in catalog.questions():
        source = question.source
        if not source.file:
            continue
        if source.file not in cache:
            path = root / source.file
            cache[source.file] = path.read_text(encoding="utf-8").replace("\r\n", "\n") if path.is_file() else None
        text = cache[source.file]
        if text is None:
            problems.append(f"{question.code}: không có tệp {source.file}")
        elif source.contains not in text:
            problems.append(f"{question.code}: {source.file} không còn đoạn {source.contains!r}")
    return problems
