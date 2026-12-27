"""Dữ liệu dùng chung: nội dung nhỏ trong bộ nhớ, đồng hồ giả, kho SQLite tạm."""
import random
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ontap.app import App  # noqa: E402
from ontap.data.sqlite_store import SqliteStore  # noqa: E402
from ontap.domain.content import (Branch, Catalog, Lecture, Lesson, Option, Question, Source, Topic)  # noqa: E402
from ontap.domain.ports import Clock, ContentSource  # noqa: E402

START = 1_000_000


class FakeClock(Clock):
    def __init__(self, at=START):
        self.at = at

    def now(self):
        return self.at


def question(code, level, points=2):
    return Question(code, code[:-3], level, f"Đề {code} `x`", tuple(
        Option(f"PA{i} {code}", f"LYDO{i} {code}") for i in range(4)), f"LYDO0 {code}",
        tuple(f"Ý{i} {code}" for i in range(points)), Source(lecture="BG01", at="3"))


def topic(code, branch, prompt_change=""):
    questions = [question(f"{code}-{n:02}", (n + 1) // 2, 2 + n % 2) for n in range(1, 9)]
    return Topic(code, branch, f"Chủ đề {code}", Lesson("## Mục\n\nChữ"), tuple(questions))


def small_catalog():
    return Catalog([
        Branch("chung", "Chung", "", (topic("C01", "chung"), topic("C02", "chung"))),
        Branch("ma-nguon", "Mã nguồn", "BTL nhóm", (topic("M01", "ma-nguon"),)),
        Branch("phan-tich", "Phân tích", "BTL nhóm", (topic("T01", "phan-tich"),)),
    ], [Lecture("BG01", "bai.ppt", 58, "slide")])


class Fixed(ContentSource):
    def __init__(self, catalog):
        self.catalog = catalog

    def load(self):
        return self.catalog


class Desk:
    """Một người học: thao tác ngắn gọn trên các dịch vụ."""

    def __init__(self, path, catalog=None):
        self.path, self.clock = path, FakeClock()
        self.open(catalog or small_catalog())

    def open(self, catalog=None):
        if hasattr(self, "app"):
            self.app.store.close()
        self.catalog = catalog or self.catalog
        self.app = App(Fixed(self.catalog), SqliteStore(self.path), self.clock, random.Random(7))
        self.practice, self.history, self.study = self.app.practice, self.app.history, self.app.study

    def start(self, **body):
        self.clock.at += 1
        return self.practice.create(body)

    def letter(self, session, order, right=True):
        answer = self.app.store.get(session).answer(order)
        return answer.letter_of(0 if right else 1)

    def check(self, session, order, right=True, text=""):
        self.clock.at += 1
        return self.practice.check(session, order, {"choice": self.letter(session, order, right), "explanation": text})

    def drill(self, code, right):
        """Làm riêng một câu qua một phiên luyện tập của chủ đề, chỉ chấm câu đó."""
        view = self.start(topics=[code[:-3]], count=100)
        order = next(a["order"] for a in view["answers"] if a["code"] == code)
        result = self.check(view["id"], order, right)
        self.practice.finish(view["id"])
        return view["id"], order, result

    def status(self, code):
        return self.history.question(code)["status"]


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    """Dùng Chrome có sẵn trên máy, không cần tải trình duyệt riêng."""
    return {**browser_type_launch_args, "channel": "chrome"}


@pytest.fixture
def desk(tmp_path):
    d = Desk(tmp_path / "t.db")
    yield d
    d.app.store.close()


@pytest.fixture
def web(desk, tmp_path):
    """Máy chủ thật trên cổng trống."""
    from ontap.http_server import Server
    site, content = tmp_path / "web", tmp_path / "content"
    (content / "images").mkdir(parents=True)
    site.mkdir()
    (site / "index.html").write_text("<p>trang</p>", encoding="utf-8")
    (site / "ghi-chu.txt").write_text("x", encoding="utf-8")
    (content / "images" / "a.svg").write_text("<svg/>", encoding="utf-8")
    (content / "tree.toml").write_text("bi mat", encoding="utf-8")
    (tmp_path / "ngoai.html").write_text("bi mat", encoding="utf-8")
    server = Server(desk.app, 0, site, content)
    thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.stop()
