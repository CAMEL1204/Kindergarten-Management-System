"""Tạo phiên, trả lời, chấm, nộp và đối chiếu (UC-2 đến UC-6)."""
from ..domain.content import LEVELS, OPTION_COUNT
from ..domain.errors import InvalidInput, NotFound, StateConflict
from ..domain.mastery import score
from ..domain.modes import MODES
from ..domain.picking import pick_exam, pick_practice
from ..domain.session import LETTERS, MAX_EXPLANATION, Answer
from .markdown import inline, render

MAX_COUNT = 100
DEFAULTS = {"mode": "luyen_tap", "topics": [], "levels": [], "status": "tat_ca", "count": 20, "minutes": None}


class PracticeService:
    def __init__(self, catalog, store, clock, history, rng):
        self.catalog = catalog
        self.store = store
        self.clock = clock
        self.history = history
        self.rng = rng

    # --- Vòng đời phiên ----------------------------------------------------------

    def running(self):
        """Phiên đang làm. Phiên quá hạn được nộp ngay tại đây (QT-OT-07)."""
        session = self.store.running()
        return self._settle(session) if session else None

    def _settle(self, session):
        mode = MODES[session.mode]
        if mode.expired(session, self.clock.now()):
            self._close(session)
            return None
        return session

    def _close(self, session):
        mode = MODES[session.mode]
        self.store.finish(session.id, mode.closing_time(session, self.clock.now()), mode.grades_blank())

    def _load(self, session_id):
        session = self.store.get(session_id)
        if session is None:
            raise NotFound(f"Không có phiên {session_id}.")
        if session.running and self._settle(session) is None:
            session = self.store.get(session_id)
        return session

    def _load_answer(self, session_id, order):
        session = self._load(session_id)
        answer = session.answer(order)
        if answer is None:
            raise NotFound(f"Phiên {session_id} không có câu {order}.")
        return session, answer, MODES[session.mode]

    def create(self, body):
        unknown = set(body) - set(DEFAULTS)
        if unknown:
            raise InvalidInput(f"Trường lạ: {', '.join(sorted(unknown))}.")
        form = {**DEFAULTS, **body}
        mode = MODES.get(form["mode"]) if isinstance(form["mode"], str) else None
        if mode is None:
            raise InvalidInput("Chế độ phải là luyen_tap hoặc thi_thu.", "mode")
        topics, levels = _list(form["topics"], str, "topics"), _list(form["levels"], int, "levels")
        if not isinstance(form["status"], str):
            raise InvalidInput("Tình trạng phải là chữ.", "status")
        count = _whole(form["count"], "count", "Số câu")
        if not 1 <= count <= MAX_COUNT:
            raise InvalidInput(f"Số câu từ 1 đến {MAX_COUNT}.", "count")
        minutes = None if form["minutes"] is None else _whole(form["minutes"], "minutes", "Số phút")
        now = self.clock.now()
        deadline = mode.deadline(now, minutes)
        histories = self.history.histories()
        pool = self.history.select(topics, levels, form["status"], histories)
        if not pool:
            raise InvalidInput("Không có câu nào phù hợp. Hãy nới bộ lọc.", "count")
        self._need_free()
        if deadline is None:
            questions = pick_practice(pool, histories, count, self.rng)
        else:
            questions = pick_exam(self._by_branch(pool), count, self.rng)
        scope = {"topics": topics, "levels": levels, "status": form["status"], "count": count, "minutes": minutes}
        return self._start(mode, scope, questions, now, deadline)

    def _by_branch(self, pool):
        groups = []
        for branch in self.catalog.branches:
            topics = [[q for q in pool if q.topic == t.code] for t in branch.topics]
            if any(topics):
                groups.append([t for t in topics if t])
        return groups

    def retry(self, session_id, body):
        if set(body) != {"only_wrong"} or not isinstance(body["only_wrong"], bool):
            raise InvalidInput("Cần gửi only_wrong là true hoặc false.", "only_wrong")
        old = self._load(session_id)
        if old.running:
            raise StateConflict("Phiên này chưa kết thúc.")
        only_wrong = body["only_wrong"]
        chosen = [a.question for a in old.answers if not only_wrong or (a.graded and not a.is_correct())]
        questions = [q for q in map(self.catalog.question, chosen) if q is not None]
        if not questions:
            raise InvalidInput("Lần đó không có câu sai." if only_wrong else "Các câu của phiên này đã bị bỏ.", "only_wrong")
        self._need_free()
        mode = MODES["luyen_tap"]
        now = self.clock.now()
        scope = {"topics": [], "levels": [], "status": "sai" if only_wrong else "tat_ca",
                 "count": len(questions), "minutes": None}
        return self._start(mode, scope, questions, now, mode.deadline(now, None), old.id)

    def _need_free(self):
        running = self.running()
        if running:
            raise StateConflict("Bạn đang có một phiên làm dở.", open_session=self.brief(running))

    def _start(self, mode, scope, questions, now, deadline, source_id=None):
        answers = [Answer(i, q.code, q.fingerprint(), tuple(self.rng.sample(range(OPTION_COUNT), OPTION_COUNT)),
                          len(q.key_points)) for i, q in enumerate(questions, 1)]
        return self.view(self.store.create(mode.code, scope, now, deadline, answers, source_id))

    def finish(self, session_id):
        session = self._load(session_id)
        if session.running:
            self._close(session)
        return self.view(session_id)

    # --- Trả lời -----------------------------------------------------------------

    def save(self, session_id, order, body):
        change = _answer_fields(body, {"choice", "explanation", "flagged"})
        if not change:
            raise InvalidInput("Không có gì để lưu.")
        session, answer, mode = self._load_answer(session_id, order)
        if not session.running:
            raise StateConflict("Phiên đã kết thúc nên không sửa được nữa.")
        flagged = change.get("flagged", answer.flagged)
        if change.keys() == {"flagged"}:
            self.store.flag(session_id, order, flagged)
        else:
            choice, explanation = _merge(answer, change)
            if not mode.can_edit(session, answer) or not self.store.save_answer(
                    session_id, order, choice, explanation, flagged):
                raise StateConflict("Câu này đã chấm nên không sửa được nữa.")
        return self._answer_view(session_id, order)

    def check(self, session_id, order, body):
        change = _answer_fields(body, {"choice", "explanation"})
        session, answer, mode = self._load_answer(session_id, order)
        if not mode.can_check(session, answer):
            raise StateConflict(
                "Phiên đã kết thúc." if not session.running
                else "Câu này đã chấm, kết quả lần đầu được giữ nguyên." if answer.graded
                else "Thi thử chỉ xem đáp án sau khi nộp bài.")
        choice, explanation = _merge(answer, change)
        if choice is None:
            raise InvalidInput("Hãy chọn một đáp án trước khi kiểm tra.", "choice")
        now = max(self.clock.now(), session.started_at)
        if not self.store.check(session_id, order, choice, explanation, now):
            raise StateConflict("Câu này đã chấm, kết quả lần đầu được giữ nguyên.")
        return self._answer_view(session_id, order)

    def cover(self, session_id, order, body):
        covered = body.get("covered")
        if set(body) != {"covered"}:
            raise InvalidInput("Cần gửi danh sách covered.", "covered")
        covered = _list(covered, int, "covered")
        _, answer, mode = self._load_answer(session_id, order)
        if not mode.can_reveal(answer):
            raise StateConflict("Chỉ đối chiếu được sau khi câu đã chấm.")
        if any(not 0 <= y < answer.point_count for y in covered):
            raise InvalidInput(f"Câu này có {answer.point_count} ý chính.", "covered")
        self.store.set_points(session_id, order, sorted(covered), self.clock.now())
        return self._answer_view(session_id, order)

    # --- Dữ liệu trả về ------------------------------------------------------------

    def sessions(self):
        self.running()
        return {"sessions": [self.brief(s) for s in self.store.all()]}

    def brief(self, session):
        graded = [a for a in session.answers if a.graded]
        correct = sum(a.is_correct() for a in graded)
        exam = session.deadline is not None
        view = {
            "id": session.id, "mode": session.mode, "mode_name": MODES[session.mode].name, "state": session.state,
            "started_at": session.started_at, "deadline": session.deadline, "finished_at": session.finished_at,
            "source_id": session.source_id, "scope": session.scope, "total": len(session.answers),
            "answered": sum(a.choice is not None for a in session.answers),
            "graded": len(graded), "correct": correct,
            "blank": sum(a.choice is None for a in graded),
            "score": score(correct, len(graded)) if exam and not session.running else None,
        }
        done = [a for a in graded if a.checked_at is not None]
        view["points"] = {"covered": sum(len(a.covered) for a in done), "total": sum(a.point_count for a in done)}
        return view

    def view(self, session_id):
        session = self._load(session_id)
        attempts = self.store.attempts()
        return {**self.brief(session), "now": self.clock.now(),
                "answers": [self._one(session, a, attempts) for a in session.answers]}

    def _answer_view(self, session_id, order):
        session = self.store.get(session_id)
        return self._one(session, session.answer(order), self.store.attempts())

    def _one(self, session, answer, attempts):
        mode, question = MODES[session.mode], self.catalog.question(answer.question)
        revealed = mode.can_reveal(answer)
        view = {
            "order": answer.order, "code": answer.question, "removed": question is None,
            "choice": answer.letter_of(answer.choice), "explanation": answer.explanation,
            "flagged": answer.flagged, "graded": revealed, "changed": False,
        }
        if question is not None:
            view |= {
                "topic": question.topic, "topic_title": self.catalog.topic(question.topic).title,
                "level": question.level, "level_name": LEVELS[question.level],
                "prompt": render(question.prompt)[0],
                "changed": answer.fingerprint != question.fingerprint(),
                "options": [{"letter": letter, "html": inline(question.options[i].text)}
                            for letter, i in zip(LETTERS, answer.option_order)],
            }
        if revealed:
            view |= {"correct": answer.is_correct(), "right_letter": answer.letter_of(0),
                     "covered": None if answer.checked_at is None else list(answer.covered),
                     "previous": [{"at": a[0], "session": a[1], "correct": a[3]}
                                  for a in attempts.get(answer.question, ()) if a[1] < session.id]}
            if question is not None:
                for option, i in zip(view["options"], answer.option_order):
                    option["reason"] = render(question.options[i].reason)[0]
                view |= {"key_points": [inline(p) for p in question.key_points],
                         "source": self.history.source(question)}
        return view


def _whole(value, field, label):
    if isinstance(value, bool) or not isinstance(value, int):
        raise InvalidInput(f"{label} phải là số nguyên.", field)
    return value


def _list(value, kind, field):
    if not isinstance(value, list) or any(isinstance(v, bool) or not isinstance(v, kind) for v in value):
        raise InvalidInput(f"{field} phải là một danh sách.", field)
    return list(dict.fromkeys(value))


def _answer_fields(body, allowed):
    """Kiểm tra kiểu của phần trả lời. Trường không gửi thì giữ giá trị cũ."""
    unknown = set(body) - allowed
    if unknown:
        raise InvalidInput(f"Trường lạ: {', '.join(sorted(unknown))}.")
    if body.get("choice") is not None and body["choice"] not in tuple(LETTERS):
        raise InvalidInput("Đáp án phải là A, B, C hoặc D.", "choice")
    if "explanation" in body:
        text = body["explanation"]
        if not isinstance(text, str):
            raise InvalidInput("Phần giải thích phải là chữ.", "explanation")
        if len(text) > MAX_EXPLANATION:
            raise InvalidInput(f"Phần giải thích dài tối đa {MAX_EXPLANATION} ký tự, đang có {len(text)}.", "explanation")
        if "\x00" in text or any("\ud800" <= c <= "\udfff" for c in text):
            raise InvalidInput("Phần giải thích có ký tự không lưu được.", "explanation")
    if "flagged" in body and not isinstance(body["flagged"], bool):
        raise InvalidInput("Đánh dấu phải là true hoặc false.", "flagged")
    return dict(body)


def _merge(answer, change):
    choice = answer.choice
    if "choice" in change:
        choice = None if change["choice"] is None else answer.option_of(change["choice"])
    return choice, change.get("explanation", answer.explanation)
