"""Chọn câu cho phiên. `rng` được truyền vào để kiểm thử lặp lại được."""
from .mastery import MASTERED, NEW, REVIEW, WRONG

PRIORITY = {WRONG: 0, NEW: 1, REVIEW: 2, MASTERED: 3}


def pick_practice(questions, histories, count, rng):
    """Ưu tiên câu sai (sai nhiều trước), chưa làm, đang ôn, đã nắm. Hiện từ mức dễ đến khó."""
    pool = list(questions)
    rng.shuffle(pool)

    def rank(question):
        history = histories[question.code]
        status = history.status()
        return PRIORITY[status], -history.wrong_count() if status == WRONG else 0

    pool.sort(key=rank)
    return sorted(pool[:count], key=lambda q: q.level)


def share(count, capacities, rng):
    """Chia `count` cho các nhóm, chênh nhau tối đa 1. Nhóm thiếu câu thì nhường cho nhóm còn câu."""
    given = [0] * len(capacities)
    left = min(count, sum(capacities))
    while left:
        open_groups = [i for i, cap in enumerate(capacities) if given[i] < cap]
        lowest = min(given[i] for i in open_groups)
        turn = [i for i in open_groups if given[i] == lowest]
        rng.shuffle(turn)
        for i in turn[:left]:
            given[i] += 1
        left -= min(left, len(turn))
    return given


def pick_exam(groups, count, rng):
    """`groups` là danh sách nhánh, mỗi nhánh là danh sách chủ đề, mỗi chủ đề là danh sách câu."""
    sizes = share(count, [sum(len(topic) for topic in branch) for branch in groups], rng)
    picked = []
    for branch, size in zip(groups, sizes):
        per_topic = share(size, [len(topic) for topic in branch], rng)
        for topic, number in zip(branch, per_topic):
            picked += rng.sample(list(topic), number)
    rng.shuffle(picked)
    return picked
