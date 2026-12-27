"""Lý thuyết và trang tổng quan (UC-1, UC-7)."""
from collections import Counter

from ..domain.content import LEVELS
from ..domain.errors import InvalidInput, NotFound
from ..domain.mastery import DUE, MASTERED, NEW, STATUS_NAMES, MasteryLevel
from .markdown import render


class StudyService:
    def __init__(self, catalog, store, clock, history, practice):
        self.catalog = catalog
        self.store = store
        self.clock = clock
        self.history = history
        self.practice = practice

    def overview(self):
        running = self.practice.running()
        histories = self.history.histories()
        read = self.store.lessons_read()
        branches = [self._branch(b, histories, read) for b in self.catalog.branches]
        known = [histories[q.code] for q in self.catalog.questions()]
        due = sum(h.status() in DUE for h in known)
        return {
            "branches": branches,
            "levels": [{"level": k, "name": v} for k, v in LEVELS.items()],
            "due": due,
            "often_wrong": sum(h.often_wrong() and h.status() in DUE for h in known),
            "open_session": self.practice.brief(running) if running else None,
            "suggestion": self._suggestion(running, due, branches),
        }

    def _branch(self, branch, histories, read):
        topics = [self._topic_row(t, histories, read) for t in branch.topics]
        questions = [q for t in branch.topics for q in t.questions]
        statuses = {q.code: histories[q.code].status() for q in questions}
        levels = []
        for level in LEVELS:
            codes = [q.code for q in questions if q.level == level]
            levels.append({"level": level, "total": len(codes),
                           "mastered": sum(statuses[c] == MASTERED for c in codes)})
        return {"code": branch.code, "title": branch.title, "group": branch.group, "topics": topics,
                "levels": levels, "mastery": MasteryLevel.of(statuses.values())}

    @staticmethod
    def _topic_row(topic, histories, read):
        statuses = [histories[q.code].status() for q in topic.questions]
        counts = Counter(statuses)
        return {"code": topic.code, "title": topic.title, "read_at": read.get(topic.code),
                "total": len(statuses), "counts": {s: counts[s] for s in STATUS_NAMES},
                "mastery": MasteryLevel.of(statuses)}

    @staticmethod
    def _suggestion(running, due, branches):
        topics = [t for b in branches for t in b["topics"]]
        if running:
            return {"action": "resume", "text": "Làm tiếp phiên đang dở.", "session": running.id}
        if due:
            return {"action": "review", "text": f"Làm lại {due} câu cần ôn."}
        for topic in topics:
            if topic["read_at"] is None and topic["counts"][NEW]:
                return {"action": "read", "text": f"Đọc bài {topic['title']}.", "topic": topic["code"]}
        for topic in topics:
            if topic["counts"][NEW]:
                return {"action": "practice", "text": f"Làm bài tập {topic['title']}.", "topic": topic["code"]}
        return {"action": "exam", "text": "Bạn đã nắm hết các câu. Làm một đề thi thử."}

    def topic(self, code):
        topic = self._find(code)
        histories = self.history.histories()
        html, toc = render(topic.lesson.text)
        codes = [t.code for t in self.catalog.topics()]
        at = codes.index(code)
        return {
            **self._topic_row(topic, histories, self.store.lessons_read()),
            "branch": topic.branch, "html": html, "toc": toc,
            "questions": [{"code": q.code, "level": q.level, **self.history.status_of(histories[q.code])}
                          for q in topic.questions],
            "previous": codes[at - 1] if at else None,
            "next": codes[at + 1] if at + 1 < len(codes) else None,
        }

    def mark_read(self, code, body):
        self._find(code)
        if set(body) != {"read"} or not isinstance(body["read"], bool):
            raise InvalidInput("Cần gửi read là true hoặc false.", "read")
        self.store.set_read(code, self.clock.now() if body["read"] else None)
        return {"code": code, "read_at": self.store.lessons_read().get(code)}

    def _find(self, code):
        topic = self.catalog.topic(code)
        if topic is None:
            raise NotFound(f"Không có chủ đề {code}.")
        return topic
