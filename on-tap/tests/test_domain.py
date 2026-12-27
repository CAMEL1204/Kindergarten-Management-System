import random

import pytest

from ontap.domain.errors import InvalidInput
from ontap.domain.mastery import Attempt, MasteryLevel, QuestionHistory, score
from ontap.domain.modes import MODES
from ontap.domain.picking import pick_exam, pick_practice, share
from ontap.domain.session import Answer, Session

from conftest import question


def history(text):
    """`Đ` đúng, `S` sai, `t` đúng nhưng thiếu ý, `d` đúng và đủ ý."""
    kinds = {"Đ": (True, None), "S": (False, None), "t": (True, False), "d": (True, True)}
    return QuestionHistory(Attempt(*kinds[c]) for c in text)


@pytest.mark.parametrize("text, status, often", [
    ("", "chua_lam", False), ("Đ", "da_nam", False), ("t", "dang_on", False), ("d", "da_nam", False),
    ("S", "sai", False), ("SĐ", "dang_on", False), ("SĐĐ", "da_nam", False), ("SĐĐS", "sai", False),
    ("SSĐĐ", "da_nam", False), ("SSSĐĐ", "da_nam", True), ("SSS", "sai", True), ("SĐt", "dang_on", False),
    ("Sdd", "da_nam", False), ("ĐĐt", "dang_on", False), ("tĐ", "da_nam", False), ("ĐSĐ", "dang_on", False),
])
def test_question_status(text, status, often):
    h = history(text)
    assert (h.status(), h.often_wrong()) == (status, often)


@pytest.mark.parametrize("mastered, total, level", [
    (0, 8, "Mới học"), (3, 8, "Mới học"), (4, 8, "Khá"), (6, 8, "Khá"), (7, 8, "Vững"), (8, 8, "Vững"),
    (4, 5, "Vững"), (79, 100, "Khá"), (80, 100, "Vững"), (49, 100, "Mới học"), (50, 100, "Khá"),
    (1, 2, "Khá"), (1, 3, "Mới học"), (1, 1, "Vững"),
])
def test_mastery_boundaries(mastered, total, level):
    assert MasteryLevel.of(["da_nam"] * mastered + ["sai"] * (total - mastered)) == level


def test_mastery_without_any_attempt():
    assert MasteryLevel.of([]) == "Chưa học"
    assert MasteryLevel.of(["chua_lam"] * 8) == "Chưa học"
    assert MasteryLevel.of(["chua_lam"] * 7 + ["sai"]) == "Mới học"


@pytest.mark.parametrize("correct, total, expected", [
    (0, 0, 0), (0, 3, 0), (3, 3, 10), (1, 3, 3.33), (2, 3, 6.67), (1, 8, 1.25), (1, 16, 0.63), (1, 32, 0.31),
    (29, 30, 9.67), (1, 100, 0.1), (99, 100, 9.9),
])
def test_score(correct, total, expected):
    assert score(correct, total) == expected


@pytest.mark.parametrize("count, capacities, expected", [
    (0, [5, 5], [0, 0]), (6, [5, 5, 5], [2, 2, 2]), (7, [5, 1, 5], [3, 1, 3]), (100, [2, 0, 3], [2, 0, 3]),
    (3, [3], [3]), (4, [0, 9], [0, 4]), (5, [], []),
])
def test_share_exact(count, capacities, expected):
    assert share(count, capacities, random.Random(1)) == expected


@pytest.mark.parametrize("seed", range(20))
def test_share_remainder_differs_by_one(seed):
    given = share(8, [9, 9, 9], random.Random(seed))
    assert sum(given) == 8 and max(given) - min(given) == 1


def test_share_remainder_is_not_always_the_same_group():
    assert len({tuple(share(1, [9, 9, 9], random.Random(s))) for s in range(30)}) == 3


def make_pool():
    pool = [question(f"C01-{n:02}", (n + 1) // 2) for n in range(1, 9)]
    texts = ["Đ", "SS", "", "S", "SĐ", "SSS", "", "Đ"]
    return pool, {q.code: history(t) for q, t in zip(pool, texts)}


@pytest.mark.parametrize("count, codes", [
    (1, {"C01-06"}), (2, {"C01-06", "C01-02"}), (3, {"C01-06", "C01-02", "C01-04"}),
    (5, {"C01-06", "C01-02", "C01-04", "C01-03", "C01-07"}), (6, {"C01-06", "C01-02", "C01-04", "C01-03", "C01-07", "C01-05"}),
])
def test_practice_priority(count, codes):
    pool, histories = make_pool()
    for seed in range(10):
        picked = pick_practice(pool, histories, count, random.Random(seed))
        assert {q.code for q in picked} == codes
        assert [q.level for q in picked] == sorted(q.level for q in picked)


def test_practice_more_than_available():
    pool, histories = make_pool()
    assert len(pick_practice(pool, histories, 100, random.Random(1))) == 8


@pytest.mark.parametrize("count", [1, 2, 3, 7, 24, 100])
def test_exam_is_even_and_unique(count):
    groups = [[[question(f"{t}-{n:02}", 1) for n in range(1, 5)] for t in topics] for topics in (("C01", "C02", "C03"), ("M01", "M02"), ("T01",))]
    picked = pick_exam(groups, count, random.Random(3))
    codes = [q.code for q in picked]
    assert len(codes) == len(set(codes)) == min(count, 24)
    if count <= 12:
        sizes = [sum(c[0] == letter for c in codes) for letter in "CMT"]
        assert max(sizes) - min(sizes) <= 1


def test_answer_letters_follow_shuffled_order():
    answer = Answer(1, "C01-01", "x", (2, 0, 3, 1), 2)
    assert [answer.option_of(c) for c in "ABCD"] == [2, 0, 3, 1]
    assert [answer.letter_of(i) for i in range(4)] == ["B", "D", "A", "C"]
    assert answer.letter_of(None) is None and not answer.is_correct()


@pytest.mark.parametrize("order", [(0, 1, 2), (0, 1, 2, 2), (0, 1, 2, 4), (0, 1, 2, 3, 3)])
def test_answer_rejects_bad_order(order):
    with pytest.raises(ValueError):
        Answer(1, "C01-01", "x", order, 2)


@pytest.mark.parametrize("minutes, ok", [(None, False), (0, False), (1, True), (180, True), (181, False), (-5, False)])
def test_exam_minutes(minutes, ok):
    if ok:
        assert MODES["thi_thu"].deadline(100, minutes) == 100 + minutes * 60
    else:
        with pytest.raises(InvalidInput):
            MODES["thi_thu"].deadline(100, minutes)


@pytest.mark.parametrize("now, expired, closing", [(159, False, 159), (160, True, 160), (500, True, 160), (50, False, 100)])
def test_exam_deadline_edges(now, expired, closing):
    session = Session(1, "thi_thu", "dang_lam", 100, 160)
    assert MODES["thi_thu"].expired(session, now) is expired
    assert MODES["thi_thu"].closing_time(session, now) == closing


def test_fingerprint_changes_only_with_what_the_learner_sees():
    from dataclasses import replace
    q = question("C01-01", 1)
    assert replace(q, explanation="khác").fingerprint() == q.fingerprint()
    assert replace(q, prompt="khác").fingerprint() != q.fingerprint()
    assert replace(q, key_points=q.key_points + ("nữa",)).fingerprint() != q.fingerprint()
    assert replace(q, options=q.options[::-1]).fingerprint() != q.fingerprint()
