"""Máy chủ thật (`python prototype/server.py`, tiến trình riêng, CSDL tạm) khi nhiều người mở hệ thống cùng lúc."""
import json
import socket
import subprocess
import sys
import urllib.request

import pytest
from harness import PASSWORD, ROOT, USERS
from playwright.sync_api import expect

pytestmark = pytest.mark.p0


@pytest.fixture
def real_server(tmp_path):
    """Chạy đúng lệnh người dùng chạy, chỉ đổi đường dẫn CSDL và tệp đăng nhập sang thư mục tạm."""
    config = json.loads((ROOT / "config" / "appsettings.json").read_text(encoding="utf-8"))
    config["database"]["path"] = str(tmp_path / "kms.db")
    config["demo"]["login_file"] = str(tmp_path / "logins.md")
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    process = subprocess.Popen(
        [sys.executable, "-B", str(ROOT / "prototype" / "server.py"), "--config", str(path), "--port", str(port)],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    # Dòng "Mở giao diện tại" in ra khi máy chủ đã nhận kết nối.
    for line in process.stdout:
        if "Mở giao diện tại" in line:
            break
    assert process.poll() is None, "Máy chủ không khởi động được"
    yield f"http://127.0.0.1:{port}"
    process.terminate()
    process.wait(10)
    process.stdout.close()


def test_every_shared_file_is_served_unchanged(real_server):
    """Các test khác đọc tệp tĩnh từ đĩa, nên ở đây kiểm máy chủ gửi đúng từng byte của mọi tệp đó."""
    files = [path for path in (ROOT / "prototype" / "shared").rglob("*") if path.suffix in (".js", ".css", ".woff2")]
    assert files
    for path in files:
        with urllib.request.urlopen(real_server + "/" + path.relative_to(ROOT / "prototype").as_posix()) as reply:
            assert reply.read() == path.read_bytes(), path.name


def sign_in(origin, role):
    request = urllib.request.Request(
        origin + "/api/login", json.dumps({"ten_dang_nhap": USERS[role][0], "mat_khau": PASSWORD}).encode(),
        {"Content-Type": "application/json"})
    with urllib.request.urlopen(request) as reply:
        return json.load(reply)["token"]


@pytest.mark.parametrize("people", [1, 13])
def test_everyone_can_open_the_system_at_the_same_time(real_server, new_context, people):
    """Giờ đón: nhiều người mở trang cùng một lúc thì trang của ai cũng phải tải đủ và vẽ được dữ liệu.

    13 là số vai trong hệ thống, mỗi vai một máy.
    """
    token = sign_in(real_server, "bgh")
    failed, pages = [], []
    for number in range(people):
        context = new_context(base_url=real_server)
        context.add_init_script("if (location.protocol === 'http:') "
                                f"sessionStorage.setItem('kindergarten-session', '{token}');")
        page = context.new_page()
        page.on("requestfailed", lambda request, number=number: failed.append(
            f"máy {number + 1}: {request.url.removeprefix(real_server)} {request.failure}"))
        pages.append(page)
    for page in pages:  # Không chờ trang này xong mới mở trang kia.
        page.evaluate("address => { setTimeout(() => { location.href = address; }); }",
                      real_server + "/mh-04/index.html?role=bgh")
    stuck = 0
    for page in pages:
        try:
            expect(page.locator("#api-records")).to_be_visible(timeout=10000)
        except AssertionError:
            stuck += 1
    assert not failed and not stuck, f"{stuck}/{people} máy kẹt ở trang trống. Tệp không tải được:\n" + "\n".join(failed)
