"""Fixture chung của bộ test E2E.

- Mỗi tiến trình có một máy chủ thật (cổng ngẫu nhiên) và một CSDL tạm. CSDL được khôi phục trước mỗi test.
- Phần dựng bối cảnh dùng lại `tests_backend/harness.py` và `cases.py`; mọi thao tác cần kiểm đều làm trên trình duyệt.
- Mỗi test tự đỏ nếu trang ném lỗi JavaScript hoặc máy chủ trả mã 5xx, kể cả khi các bước khác đều đạt.
"""
import hashlib
import logging
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for folder in (HERE, ROOT / "tests_backend"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import harness  # noqa: E402
from harness import Backend  # noqa: E402
from pages import SCREEN_PAGES, EntryPage  # noqa: E402
from src.presentation.http_server import WebServer  # noqa: E402

# Máy chủ trong tiến trình test dùng đúng lớp máy chủ mà `prototype/server.py` chạy.
harness.ThreadingHTTPServer = WebServer

DESKTOP = {"width": 1280, "height": 844}
PHONE = {"width": 375, "height": 812}


def fingerprint():
    """Mã băm của mã nguồn, giao diện và dữ liệu gốc: chứng minh bộ test không sửa chúng."""
    digest = hashlib.sha256()
    for folder in ("src", "prototype", "database", "config"):
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                digest.update(path.relative_to(ROOT).as_posix().encode())
                digest.update(path.read_bytes())
    return digest.hexdigest()


def pytest_configure(config):
    # Plugin xóa thư mục này lúc bắt đầu, nên luôn trỏ vào đúng thư mục riêng của bộ test.
    config.option.output = str(HERE / "artifacts" / "playwright")


def pytest_sessionstart(session):
    session.config._e2e_fingerprint = fingerprint()


def pytest_sessionfinish(session, exitstatus):
    if fingerprint() != session.config._e2e_fingerprint:
        raise pytest.UsageError("Mã nguồn, giao diện hoặc CSDL gốc đã bị thay đổi trong lúc chạy test.")


class OtpLog(logging.Handler):
    """Đọc mã OTP ở nơi duy nhất hệ thống ghi ra: nhật ký máy chủ."""

    def __init__(self):
        super().__init__(logging.DEBUG)
        self.lines = []

    def emit(self, record):
        self.lines.append(record.getMessage())

    @property
    def codes(self):
        return [match[1] for line in self.lines if (match := re.search(r"(?<!\d)(\d{6})(?!\d)", line))]


@pytest.fixture
def otp():
    handler, logger = OtpLog(), logging.getLogger("kms.auth")
    level = logger.level
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    yield handler
    logger.removeHandler(handler)
    logger.setLevel(level)


@pytest.fixture(scope="session")
def template(tmp_path_factory):
    backend = Backend(tmp_path_factory.mktemp("template"), None)
    backend.close()
    path = tmp_path_factory.mktemp("bytes") / "template.db"
    path.write_bytes(backend.template)
    return path


@pytest.fixture(scope="session")
def _server(tmp_path_factory, template):
    backend = Backend(tmp_path_factory.mktemp("kms"), template)
    yield backend
    backend.close()


@pytest.fixture
def api(_server):
    """Máy chủ của tiến trình với CSDL nguyên trạng. Không test nào nhìn thấy dữ liệu của test khác."""
    _server.reset()
    yield _server
    _server.reset()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {**browser_context_args, "locale": "vi-VN", "timezone_id": "Asia/Ho_Chi_Minh"}


def serve_from_disk(route):
    """Tệp tĩnh dùng chung lấy thẳng từ đĩa, đúng từng byte máy chủ sẽ gửi.

    Máy chủ mở một kết nối cho mỗi tệp. Mở hàng trăm trang mỗi phút sẽ làm Windows hết cổng tạm.
    Đường tải tệp tĩnh qua máy chủ thật được kiểm ở test_00_server.py.
    """
    path = ROOT / "prototype" / urlsplit(route.request.url).path.lstrip("/")
    if path.is_file():
        route.fulfill(path=path)
    else:
        route.continue_()


class Watch:
    """Lỗi JavaScript và phản hồi 5xx của mọi trang trong test."""

    def __init__(self):
        self.problems = []

    def follow(self, context):
        context.on("page", self._page)

    def _page(self, page):
        page.on("pageerror", lambda error: self.problems.append(f"Lỗi JavaScript: {error}"))
        page.on("requestfailed", lambda request: "ERR_ABORTED" not in (request.failure or "") and
                self.problems.append(f"Tải hỏng {request.failure}: {request.url}"))
        page.on("response", lambda reply: reply.status >= 500 and self.problems.append(
            f"HTTP {reply.status} {reply.request.method} {reply.url}"))


class Browser:
    """Mở trang bằng tài khoản giữ một vai. Mỗi vai một ngữ cảnh trình duyệt riêng, như hai máy khác nhau."""

    def __init__(self, api, new_context):
        self.api, self.new_context = api, new_context
        self.watch = Watch()
        self.contexts = {}

    @property
    def origin(self):
        return f"http://127.0.0.1:{self.api.port}"

    def context(self, name="khách", token=None, **options):
        if name not in self.contexts:
            context = self.new_context(base_url=self.origin, **{"viewport": DESKTOP, **options})
            context.set_default_timeout(8000)
            context.route(re.compile(r"/shared/"), serve_from_disk)
            self.watch.follow(context)
            if token:
                # Phiên thật lấy từ /api/login. Chỉ gieo một lần để đăng xuất vẫn có tác dụng.
                context.add_init_script(
                    "if (location.protocol === 'http:' && !sessionStorage.getItem('e2e')) { sessionStorage.setItem('e2e', '1');"
                    f"sessionStorage.setItem('kindergarten-session', '{token}'); }}")
            self.contexts[name] = context
        return self.contexts[name]

    def guest(self, name="khách", **options):
        """Trang gốc, chưa đăng nhập."""
        return EntryPage(self.context(name, **options).new_page(), self.api)

    def screen(self, role, number, token=None, viewport=None, wait=True, **query):
        """Mở MH-`number` bằng vai `role` và chờ dữ liệu vẽ xong."""
        options = {"viewport": viewport} if viewport else {}
        context = self.context(role, token or self.api.token(role), **options)
        page = SCREEN_PAGES[number](context.new_page(), self.api, role)
        return page.open(wait=wait, **query)


@pytest.fixture
def web(api, new_context):
    browser = Browser(api, new_context)
    yield browser
    problems = list(browser.watch.problems)
    for context in browser.contexts.values():
        for page in context.pages:
            page.unroute_all(behavior="ignoreErrors")
    assert not problems, "Trang hoặc máy chủ gặp lỗi ngoài dự kiến:\n" + "\n".join(problems)


@pytest.fixture
def allow_offline(web):
    """Dùng cho test cố ý ngắt mạng."""
    web.watch.problems = type("Bỏ qua tải hỏng", (list,), {
        "append": lambda self, text: None if text.startswith("Tải hỏng") else list.append(self, text)})()
    return web


@pytest.fixture
def allow_5xx(web):
    """Dùng cho test cố ý giả lập máy chủ hỏng."""
    web.watch.problems = type("Bỏ qua 5xx", (list,), {
        "append": lambda self, text: None if text.startswith("HTTP 5") else list.append(self, text)})()
    return web
