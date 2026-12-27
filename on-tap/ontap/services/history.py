"""Lịch sử theo câu (UC-6) và bộ lọc câu. Các dịch vụ khác lấy tình trạng câu từ đây."""
from ..domain.content import LEVELS
from ..domain.errors import InvalidInput, NotFound
from ..domain.mastery import DUE, STATUS_NAMES, Attempt, QuestionHistory
from ..domain.modes import MODES
from .markdown import excerpt, inline, render

FILTERS = {
    "tat_ca": lambda h: True,
    "can_on": lambda h: h.status() in DUE,
    "hay_sai": lambda h: h.often_wrong(),
    **{code: (lambda h, code=code: h.status() == code) for code in STATUS_NAMES},
}
RECENT = 5


class HistoryService:
    def __init__(self, catalog, store):
        self.catalog = catalog
        self.store = store

    def histories(self):
        """Mã câu → `QuestionHistory`, đủ mọi câu trong ngân hàng."""
        attempts = self.store.attempts()
        return {q.code: QuestionHistory(Attempt(a[3], a[4]) for a in attempts.get(q.code, ()))
                for q in self.catalog.questions()}

    @staticmethod
    def status_of(history):
        status = history.status()
        return {"status": status, "status_name": STATUS_NAMES[status], "often_wrong": history.often_wrong()}

    def select(self, topics, levels, status, histories):
        """Câu khớp bộ lọc. Danh sách rỗng nghĩa là không lọc theo tiêu chí đó."""
        for code in topics:
            if self.catalog.topic(code) is None:
                raise InvalidInput(f"Không có chủ đề {code}.", "topics")
        if any(isinstance(level, bool) or level not in LEVELS for level in levels):
            raise InvalidInput("Mức độ phải từ 1 đến 4.", "levels")
        if status not in FILTERS:
            raise InvalidInput(f"Không có tình trạng {status}.", "status")
        keep = FILTERS[status]
        return [q for q in self.catalog.questions()
                if (not topics or q.topic in topics) and (not levels or q.level in levels)
                and keep(histories[q.code])]

    def pool(self, topics, levels, status):
        return {"count": len(self.select(topics, levels, status, self.histories()))}

    def questions(self, topics, levels, status):
        histories, attempts = self.histories(), self.store.attempts()
        rows = []
        for q in self.select(topics, levels, status, histories):
            history, done = histories[q.code], attempts.get(q.code, [])
            rows.append({
                "code": q.code, "topic": q.topic, "level": q.level, "level_name": LEVELS[q.level],
                "prompt": excerpt(q.prompt), **self.status_of(history),
                "right": history.right_count(), "wrong": history.wrong_count(),
                "recent": [a[3] for a in done[-RECENT:]], "last_at": done[-1][0] if done else None,
            })
        return {"questions": rows}

    def question(self, code):
        question = self.catalog.question(code)
        if question is None:
            raise NotFound(f"Không có câu {code}.")
        done = self.store.attempts().get(code, [])
        running = self.store.running()
        busy = running is not None and any(a.question == code for a in running.answers)
        reveal = bool(done) and not busy
        history = QuestionHistory(Attempt(a[3], a[4]) for a in done)
        modes = {s.id: s.mode for s in self.store.all()}
        view = {
            "code": code, "topic": question.topic, "topic_title": self.catalog.topic(code[:-3]).title,
            "level": question.level, "level_name": LEVELS[question.level], "prompt": render(question.prompt)[0],
            **self.status_of(history), "right": history.right_count(), "wrong": history.wrong_count(),
            "revealed": reveal, "in_open_session": busy, "attempts": [],
        }
        for at, session, choice, correct, complete, fingerprint in reversed(done):
            row = {"at": at, "session": session, "mode": MODES[modes[session]].name, "correct": correct,
                   "blank": choice is None, "complete": complete, "changed": fingerprint != question.fingerprint()}
            if reveal:
                row["choice"] = None if choice is None else inline(question.options[choice].text)
            view["attempts"].append(row)
        if reveal:
            view |= {
                "options": [{"html": inline(o.text), "reason": render(o.reason)[0], "correct": i == 0}
                            for i, o in enumerate(question.options)],
                "key_points": [inline(p) for p in question.key_points],
                "source": self.source(question),
            }
        return view

    def source(self, question):
        source = question.source
        if source.file:
            return {"kind": "file", "text": source.file, "find": source.contains}
        if source.lecture:
            lecture = self.catalog.lectures.get(source.lecture)
            return {"kind": "lecture", "text": f"{lecture.file}, {lecture.unit} {source.at}" if lecture else source.lecture}
        return {"kind": "outside", "text": "Ngoài bài giảng"}
