import json
import re
from dataclasses import replace

import pytest

from ontap.domain.content import Branch, Catalog, Topic
from ontap.domain.errors import InvalidInput, NotFound, StateConflict

from conftest import START, small_catalog


# --- Tạo phiên -------------------------------------------------------------------

def test_practice_session_shape(desk):
    view = desk.start(topics=["C01"], count=5)
    assert view["total"] == 5 and view["state"] == "dang_lam" and view["deadline"] is None and view["score"] is None
    assert [a["order"] for a in view["answers"]] == [1, 2, 3, 4, 5]
    assert all([o["letter"] for o in a["options"]] == list("ABCD") for a in view["answers"])


@pytest.mark.parametrize("body, field", [
    ({"mode": "x"}, "mode"), ({"mode": None}, "mode"), ({"mode": ["luyen_tap"]}, "mode"),
    ({"count": 0}, "count"), ({"count": 101}, "count"), ({"count": -1}, "count"), ({"count": 2.5}, "count"),
    ({"count": "5"}, "count"), ({"count": True}, "count"), ({"count": None}, "count"),
    ({"topics": ["Z99"]}, "topics"), ({"topics": "C01"}, "topics"), ({"topics": [1]}, "topics"), ({"topics": None}, "topics"),
    ({"levels": [0]}, "levels"), ({"levels": [5]}, "levels"), ({"levels": [True]}, "levels"), ({"levels": ["1"]}, "levels"),
    ({"status": "la"}, "status"), ({"status": None}, "status"), ({"status": ["sai"]}, "status"),
    ({"minutes": 10}, "minutes"), ({"mode": "thi_thu"}, "minutes"), ({"mode": "thi_thu", "minutes": 0}, "minutes"),
    ({"mode": "thi_thu", "minutes": 181}, "minutes"), ({"mode": "thi_thu", "minutes": "10"}, "minutes"),
    ({"la": 1}, None), ({"status": "can_on"}, "count"),
])
def test_create_rejects(desk, body, field):
    with pytest.raises(InvalidInput) as error:
        desk.start(**body)
    assert error.value.field == field
    assert desk.practice.sessions()["sessions"] == []


@pytest.mark.parametrize("count, got", [(1, 1), (31, 31), (32, 32), (33, 32), (100, 32)])
def test_count_is_capped_by_pool(desk, count, got):
    assert desk.start(count=count)["total"] == got


def test_filters_combine(desk):
    view = desk.start(topics=["C01", "M01", "C01"], levels=[1, 4], count=100)
    assert {(a["topic"], a["level"]) for a in view["answers"]} == {("C01", 1), ("C01", 4), ("M01", 1), ("M01", 4)}
    assert view["total"] == 8 and view["scope"]["topics"] == ["C01", "M01"]


def test_one_session_at_a_time(desk):
    first = desk.start(count=1)
    with pytest.raises(StateConflict) as error:
        desk.start(count=1)
    assert error.value.extra["open_session"]["id"] == first["id"]
    desk.practice.finish(first["id"])
    assert desk.start(count=1)["id"] != first["id"]


def test_failed_create_leaves_nothing(desk):
    """Phiên thứ hai bị chặn ngay ở CSDL, kể cả khi dịch vụ không kiểm tra trước."""
    desk.start(count=1)
    with pytest.raises(StateConflict):
        desk.app.store.create("luyen_tap", {}, START, None, [])
    assert len(desk.app.store.all()) == 1


# --- Luyện tập --------------------------------------------------------------------

def test_check_right_and_wrong(desk):
    sid = desk.start(topics=["C01"], count=2)["id"]
    good, bad = desk.check(sid, 1, True, "vì thế"), desk.check(sid, 2, False)
    assert good["correct"] and good["choice"] == good["right_letter"] and good["explanation"] == "vì thế"
    assert not bad["correct"] and bad["choice"] != bad["right_letter"]
    assert all(o["reason"] for o in bad["options"]) and len(bad["key_points"]) in (2, 3)
    assert bad["source"] == {"kind": "lecture", "text": "bai.ppt, slide 3"}
    view = desk.practice.finish(sid)
    assert (view["correct"], view["graded"], view["score"]) == (1, 2, None)


def test_check_needs_choice(desk):
    sid = desk.start(count=1)["id"]
    for body in ({}, {"choice": None}, {"explanation": "chữ"}):
        with pytest.raises(InvalidInput):
            desk.practice.check(sid, 1, body)
    desk.practice.save(sid, 1, {"choice": "A"})
    assert desk.practice.check(sid, 1, {})["graded"]


def test_checked_answer_is_locked(desk):
    sid = desk.start(count=1)["id"]
    first = desk.check(sid, 1, False)
    with pytest.raises(StateConflict):
        desk.check(sid, 1, True)
    for body in ({"choice": first["right_letter"]}, {"explanation": "sửa"}, {"choice": "A", "flagged": True}):
        with pytest.raises(StateConflict):
            desk.practice.save(sid, 1, body)
    now = desk.practice.save(sid, 1, {"flagged": True})
    assert now["flagged"] and now["choice"] == first["choice"] and not now["correct"]


def test_unchecked_answers_do_not_count(desk):
    sid = desk.start(topics=["C01"], count=3)["id"]
    desk.practice.save(sid, 1, {"choice": "A", "explanation": "x"})
    view = desk.practice.finish(sid)
    assert view["graded"] == 0 and view["answered"] == 1
    assert desk.study.overview()["due"] == 0
    assert not any(a["graded"] for a in view["answers"])


def test_nothing_changes_after_finish(desk):
    sid = desk.start(count=2)["id"]
    desk.check(sid, 1, True)
    done = desk.practice.finish(sid)
    desk.clock.at += 100
    assert desk.practice.finish(sid)["finished_at"] == done["finished_at"]
    for body in ({"choice": "A"}, {"flagged": True}, {"explanation": "x"}):
        with pytest.raises(StateConflict):
            desk.practice.save(sid, 2, body)
    with pytest.raises(StateConflict):
        desk.check(sid, 2)


@pytest.mark.parametrize("body", [
    {}, {"choice": "E"}, {"choice": "a"}, {"choice": 1}, {"choice": ""}, {"choice": ["A"]}, {"choice": "AB"},
    {"explanation": None}, {"explanation": 5}, {"explanation": "x" * 2001}, {"explanation": "a\x00b"},
    {"explanation": "\ud800"}, {"flagged": 1}, {"flagged": None}, {"graded": True},
])
def test_save_rejects(desk, body):
    sid = desk.start(count=1)["id"]
    with pytest.raises(InvalidInput):
        desk.practice.save(sid, 1, body)


@pytest.mark.parametrize("text", ["", "x" * 2000, "😀" * 2000, "Dòng 1\nDòng 2\t'\"; DROP TABLE PHIEN_LAM;--", "<b>x</b>"])
def test_explanation_is_kept_exactly(desk, text):
    sid = desk.start(count=1)["id"]
    desk.practice.save(sid, 1, {"explanation": text})
    assert desk.practice.view(sid)["answers"][0]["explanation"] == text


def test_choice_can_be_cleared_and_partial_save_keeps_the_rest(desk):
    sid = desk.start(count=1)["id"]
    desk.practice.save(sid, 1, {"choice": "C", "explanation": "x"})
    assert desk.practice.save(sid, 1, {"flagged": True})["choice"] == "C"
    now = desk.practice.save(sid, 1, {"choice": None})
    assert now["choice"] is None and now["explanation"] == "x" and now["flagged"]


@pytest.mark.parametrize("sid, order", [(1, 0), (1, 2), (99, 1), (0, 1)])
def test_unknown_session_or_answer(desk, sid, order):
    desk.start(count=1)
    for call in (desk.practice.save, desk.practice.check):
        with pytest.raises(NotFound):
            call(sid, order, {"choice": "A"})
    with pytest.raises(NotFound):
        desk.practice.cover(sid, order, {"covered": []})


# --- Che đáp án -------------------------------------------------------------------

def leaks(value):
    text = json.dumps(value, ensure_ascii=False)
    return bool(re.search(r"LYDO|Ý\d|right_letter|key_points|\"correct\": (true|false)|source\"", text))


@pytest.mark.parametrize("body", [{"count": 6}, {"mode": "thi_thu", "minutes": 5, "count": 6}])
def test_ungraded_answers_never_leak(desk, body):
    view = desk.start(**body)
    sid = view["id"]
    assert not leaks(view["answers"])
    assert not leaks(desk.practice.save(sid, 1, {"choice": desk.letter(sid, 1), "explanation": "x"}))
    assert not leaks(desk.practice.view(sid)["answers"])
    assert not leaks(desk.history.questions([], [], "tat_ca"))
    detail = desk.history.question(view["answers"][0]["code"])
    assert not detail["revealed"] and "LYDO" not in json.dumps(detail, ensure_ascii=False)


def test_options_are_not_sent_in_file_order(desk):
    view = desk.start(count=32)
    rights = {desk.letter(view["id"], a["order"]) for a in view["answers"]}
    assert rights == set("ABCD")
    again = desk.practice.view(view["id"])
    assert [a["options"] for a in again["answers"]] == [a["options"] for a in view["answers"]]


def test_question_page_hides_answer_while_in_open_session(desk):
    desk.drill("C01-01", True)
    assert desk.history.question("C01-01")["revealed"]
    desk.start(topics=["C01"], count=8)
    detail = desk.history.question("C01-01")
    assert detail["in_open_session"] and not detail["revealed"] and "choice" not in detail["attempts"][0]


# --- Thi thử ----------------------------------------------------------------------

def test_exam_flow_and_score(desk):
    view = desk.start(mode="thi_thu", minutes=10, count=3)
    sid = view["id"]
    assert {a["code"][0] for a in view["answers"]} == set("CMT")
    desk.practice.save(sid, 1, {"choice": desk.letter(sid, 1, False)})
    desk.practice.save(sid, 1, {"choice": desk.letter(sid, 1, True)})
    desk.practice.save(sid, 2, {"choice": desk.letter(sid, 2, False)})
    with pytest.raises(StateConflict):
        desk.check(sid, 1)
    with pytest.raises(StateConflict):
        desk.practice.cover(sid, 1, {"covered": []})
    done = desk.practice.finish(sid)
    assert (done["correct"], done["graded"], done["blank"], done["score"]) == (1, 3, 1, 3.33)
    assert done["answers"][2]["choice"] is None and done["answers"][2]["correct"] is False


@pytest.mark.parametrize("late", [0, 1, 10**6])
def test_exam_closes_itself_at_deadline(desk, late):
    view = desk.start(mode="thi_thu", minutes=1, count=2)
    sid, deadline = view["id"], view["deadline"]
    desk.clock.at = deadline - 1
    desk.practice.save(sid, 1, {"choice": desk.letter(sid, 1)})
    desk.clock.at = deadline + late
    with pytest.raises(StateConflict):
        desk.practice.save(sid, 2, {"choice": "A"})
    now = desk.practice.view(sid)
    assert now["state"] == "da_xong" and now["finished_at"] == deadline and now["score"] == 5
    assert now["answers"][1]["choice"] is None


@pytest.mark.parametrize("look", ["overview", "sessions", "create"])
def test_expired_exam_is_closed_by_any_page(desk, look):
    sid = desk.start(mode="thi_thu", minutes=1, count=2)["id"]
    desk.clock.at += 60
    if look == "overview":
        assert desk.study.overview()["open_session"] is None
        assert desk.study.overview()["due"] == 2
    elif look == "sessions":
        assert desk.practice.sessions()["sessions"][0]["state"] == "da_xong"
    else:
        assert desk.start(count=1)["id"] == sid + 1


def test_exam_survives_restart(desk):
    view = desk.start(mode="thi_thu", minutes=5, count=4)
    desk.practice.save(view["id"], 3, {"choice": "B", "explanation": "nhớ", "flagged": True})
    desk.open()
    again = desk.practice.view(view["id"])
    assert again["state"] == "dang_lam" and again["answers"][2]["choice"] == "B" and again["answers"][2]["flagged"]
    assert [a["options"] for a in again["answers"]] == [a["options"] for a in view["answers"]]


def test_clock_moving_backwards_does_not_break(desk):
    sid = desk.start(count=1)["id"]
    desk.clock.at = START - 5000
    desk.practice.check(sid, 1, {"choice": "A"})
    done = desk.practice.finish(sid)
    assert done["finished_at"] == done["started_at"]


# --- Đối chiếu ý chính và tình trạng câu ------------------------------------------------

def test_check_is_never_earlier_than_start(desk):
    """Đồng hồ máy bị chỉnh lùi giữa phiên thì giờ chấm vẫn không sớm hơn giờ bắt đầu."""
    view = desk.start(count=1)
    started = desk.clock.at
    desk.clock.at -= 5000
    desk.check(view["id"], 1)
    assert desk.app.store.get(view["id"]).answer(1).graded_at == started


def test_cover_points(desk):
    sid, order, result = desk.drill("C01-01", True)   # C01-01 có 3 ý
    assert result["covered"] is None and desk.status("C01-01") == "da_nam"
    assert desk.practice.cover(sid, order, {"covered": [2, 0, 2]})["covered"] == [0, 2]
    assert desk.status("C01-01") == "dang_on"
    assert desk.practice.cover(sid, order, {"covered": [0, 1, 2]})["covered"] == [0, 1, 2]
    assert desk.status("C01-01") == "da_nam"
    assert desk.practice.cover(sid, order, {"covered": []})["covered"] == []
    assert desk.status("C01-01") == "dang_on"
    assert desk.practice.view(sid)["points"] == {"covered": 0, "total": 3}


@pytest.mark.parametrize("body", [{}, {"covered": None}, {"covered": [3]}, {"covered": [-1]}, {"covered": ["0"]},
                                  {"covered": [True]}, {"covered": [0], "x": 1}, {"covered": 0}])
def test_cover_rejects(desk, body):
    sid, order, _ = desk.drill("C01-01", True)
    with pytest.raises(InvalidInput):
        desk.practice.cover(sid, order, body)


def test_cover_needs_grading(desk):
    sid = desk.start(topics=["C01"], count=2)["id"]
    desk.check(sid, 1)
    desk.practice.finish(sid)
    with pytest.raises(StateConflict):
        desk.practice.cover(sid, 2, {"covered": []})


def test_status_over_many_attempts(desk):
    seen = []
    for right in (False, True, True, False, False, True, True):
        desk.drill("C01-01", right)
        detail = desk.history.question("C01-01")
        seen.append((detail["status"], detail["often_wrong"]))
    assert seen == [("sai", False), ("dang_on", False), ("da_nam", False), ("sai", False), ("sai", True),
                    ("dang_on", True), ("da_nam", True)]
    assert (detail["right"], detail["wrong"]) == (4, 3)
    assert [a["correct"] for a in detail["attempts"]] == [True, True, False, False, True, True, False]
    row = desk.history.questions(["C01"], [1], "hay_sai")["questions"]
    assert len(row) == 1 and row[0]["recent"] == [True, False, False, True, True]


def test_previous_attempts_shown_after_check(desk):
    desk.drill("C01-01", False)
    _, _, result = desk.drill("C01-01", True)
    assert [p["correct"] for p in result["previous"]] == [False]


# --- Làm lại ------------------------------------------------------------------------

def test_retry_only_wrong(desk):
    sid = desk.start(topics=["C01"], count=4)["id"]
    codes = {a["order"]: a["code"] for a in desk.practice.view(sid)["answers"]}
    for order, right in ((1, True), (2, False), (3, False)):
        desk.check(sid, order, right)
    with pytest.raises(StateConflict):
        desk.practice.retry(sid, {"only_wrong": True})
    desk.practice.finish(sid)
    again = desk.practice.retry(sid, {"only_wrong": True})
    assert [a["code"] for a in again["answers"]] == [codes[2], codes[3]] and again["source_id"] == sid
    assert again["mode"] == "luyen_tap"
    desk.practice.finish(again["id"])
    assert desk.practice.retry(sid, {"only_wrong": False})["total"] == 4


def test_retry_exam_includes_blank(desk):
    sid = desk.start(mode="thi_thu", minutes=1, count=3)["id"]
    desk.practice.save(sid, 1, {"choice": desk.letter(sid, 1)})
    desk.practice.finish(sid)
    assert desk.practice.retry(sid, {"only_wrong": True})["total"] == 2


def test_retry_rejects(desk):
    sid, _, _ = desk.drill("C01-01", True)
    for body in ({"only_wrong": True}, {}, {"only_wrong": 1}, {"only_wrong": True, "x": 1}):
        with pytest.raises(InvalidInput):
            desk.practice.retry(sid, body)
    desk.start(count=1)
    with pytest.raises(StateConflict):
        desk.practice.retry(sid, {"only_wrong": False})
    with pytest.raises(NotFound):
        desk.practice.retry(999, {"only_wrong": False})


def test_due_filter_puts_most_wrong_first(desk):
    for code, times in (("C01-08", 2), ("C01-01", 1)):
        for _ in range(times):
            desk.drill(code, False)
    assert desk.history.pool([], [], "can_on") == {"count": 2}
    assert desk.start(status="can_on", count=1)["answers"][0]["code"] == "C01-08"


# --- Nội dung thay đổi sau khi làm ---------------------------------------------------------

def rebuilt(change):
    """Nội dung mới, trong đó câu C01-01 được `change` (hoặc bỏ đi khi trả về None)."""
    old = small_catalog()
    branches = []
    for b in old.branches:
        topics = []
        for t in b.topics:
            questions = tuple(filter(None, (change(q) if q.code == "C01-01" else q for q in t.questions)))
            topics.append(Topic(t.code, t.branch, t.title, t.lesson, questions))
        branches.append(Branch(b.code, b.title, b.group, tuple(topics)))
    return Catalog(branches, old.lectures.values())


def test_edited_question_keeps_old_result(desk):
    sid, order, _ = desk.drill("C01-01", False)
    desk.open(rebuilt(lambda q: replace(q, prompt="Đề mới")))
    answer = desk.practice.view(sid)["answers"][order - 1]
    assert answer["changed"] and not answer["correct"]
    detail = desk.history.question("C01-01")
    assert detail["attempts"][0]["changed"] and detail["status"] == "sai"


def test_removed_question_stays_in_history_only(desk):
    sid, order, _ = desk.drill("C01-01", False)
    desk.open(rebuilt(lambda q: None))
    answer = desk.practice.view(sid)["answers"][order - 1]
    assert answer["removed"] and answer["correct"] is False and "prompt" not in answer
    assert desk.study.overview()["due"] == 0
    assert desk.practice.sessions()["sessions"][0]["graded"] == 1
    with pytest.raises(NotFound):
        desk.history.question("C01-01")
    with pytest.raises(InvalidInput):
        desk.practice.retry(sid, {"only_wrong": True})
    desk.practice.retry(sid, {"only_wrong": False})


# --- Lý thuyết và tổng quan ------------------------------------------------------------------

def test_topic_page_and_read_mark(desk):
    page = desk.study.topic("C02")
    assert page["previous"] == "C01" and page["next"] == "M01" and page["toc"] == [{"id": "muc-1", "title": "Mục"}]
    assert desk.study.topic("C01")["previous"] is None and desk.study.topic("T01")["next"] is None
    first = desk.study.mark_read("C02", {"read": True})["read_at"]
    desk.clock.at += 10
    assert desk.study.mark_read("C02", {"read": True})["read_at"] == first
    assert desk.study.mark_read("C02", {"read": False})["read_at"] is None
    assert desk.study.mark_read("C02", {"read": False})["read_at"] is None
    for body in ({}, {"read": 1}, {"read": None}, {"read": True, "x": 1}):
        with pytest.raises(InvalidInput):
            desk.study.mark_read("C02", body)
    for call in (lambda: desk.study.topic("C99"), lambda: desk.study.mark_read("C99", {"read": True})):
        with pytest.raises(NotFound):
            call()


def test_overview_counts(desk):
    empty = desk.study.overview()
    assert [b["mastery"] for b in empty["branches"]] == ["Chưa học"] * 3
    desk.drill("C01-01", True)
    desk.drill("C01-02", False)
    now = desk.study.overview()
    chung = now["branches"][0]
    assert chung["levels"][0] == {"level": 1, "total": 4, "mastered": 1}
    assert chung["topics"][0]["counts"] == {"chua_lam": 6, "sai": 1, "dang_on": 0, "da_nam": 1}
    assert now["due"] == 1 and chung["mastery"] == "Mới học"


def test_suggestions(desk):
    assert desk.study.overview()["suggestion"]["action"] == "read"
    for code in ("C01", "C02", "M01", "T01"):
        desk.study.mark_read(code, {"read": True})
    assert desk.study.overview()["suggestion"] | {"text": ""} == {"action": "practice", "topic": "C01", "text": ""}
    sid = desk.start(count=32)["id"]
    assert desk.study.overview()["suggestion"]["action"] == "resume"
    for n in range(1, 33):
        desk.check(sid, n, n != 32)
    desk.practice.finish(sid)
    assert desk.study.overview()["suggestion"]["action"] == "review"
    for _ in range(2):
        again = desk.start(status="can_on", count=1)
        desk.check(again["id"], 1)
        desk.practice.finish(again["id"])
    assert desk.study.overview()["suggestion"]["action"] == "exam"
