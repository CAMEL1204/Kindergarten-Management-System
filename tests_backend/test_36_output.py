"""Hồi quy quanh L18 và L19: máy chủ chỉ phát tệp giao diện, ô trong tệp CSV không chạy thành công thức.

Ca tái hiện gốc là test_12 `test_khong_tai_duoc_ma_nguon_va_du_lieu` và test_22 `test_tep_csv_khong_chua_cong_thuc`.
"""
import csv
import io
import re
import threading
import zipfile
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from types import SimpleNamespace
from urllib.parse import quote, urljoin

import pytest

from cases import child
from harness import ROOT
from test_22_privacy import export

PAGES = ["/", *(f"/mh-{number:02}/index.html" for number in range(1, 15))]
PROTOTYPE = ROOT / "prototype"


# ---------------------------------------------------------------- L18: tệp tĩnh
@pytest.fixture(scope="module")
def site(tmp_path_factory):
    """Máy chủ tĩnh trên thư mục tạm có đủ loại tệp. Trả về hàm gọi (phương thức, đường dẫn) -> (mã, thân)."""
    from src.presentation.http_server import make_handler
    root = tmp_path_factory.mktemp("web")
    for name in ("index.html", "app.js", "style.css", "font.woff2", "server.py", "server.cpython-311.pyc", "note.md",
                 "data.db", "data.db-wal", "seed.sql", "app.json", "logins.local.md", "index.html.bak", "app.js~", ".env",
                 "khong-duoi", "run.bat", "app.js.map", "co/index.html", "khong/app.js", "khong/server.py"):
        path = root / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"NOI-DUNG " + name.encode())
    app = SimpleNamespace(settings=SimpleNamespace(server=SimpleNamespace(static_root=root)))
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(app, quiet=True))
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()

    def call(path, method="GET"):
        connection = HTTPConnection("127.0.0.1", server.server_port, timeout=10)
        try:
            connection.request(method, path)
            reply = connection.getresponse()
            return reply.status, reply.read()
        finally:
            connection.close()
    yield call
    server.shutdown()
    server.server_close()
    thread.join()


@pytest.mark.parametrize("path", ["/", "/index.html", "/app.js", "/style.css", "/font.woff2", "/co/", "/co/index.html",
                                  "/khong/app.js", "/app.js?v=1", "/%61pp.js"])
def test_tep_giao_dien_van_tai_duoc(site, path):
    status, body = site(path)
    assert status == 200 and body.startswith(b"NOI-DUNG")
    assert site(path, "HEAD") == (200, b"")


BLOCKED = ["/server.py", "/server.cpython-311.pyc", "/note.md", "/data.db", "/data.db-wal", "/seed.sql", "/app.json",
           "/logins.local.md", "/index.html.bak", "/app.js~", "/.env", "/khong-duoi", "/run.bat", "/app.js.map",
           "/khong/server.py",
           # Windows mở được cùng một tệp bằng nhiều cách viết
           "/SERVER.PY", "/server.py.", "/server.py%20", "/server.py::$DATA", "/server.py%3A%3A%24DATA", "/%73erver.py",
           "/server.py?x=.js", "/server.py#.js", "/server.py/", "/co/../server.py", "/co/%2e%2e/server.py", "//server.py"]


@pytest.mark.parametrize("method", ["GET", "HEAD"])
@pytest.mark.parametrize("path", BLOCKED)
def test_tep_khac_khong_tai_duoc(site, path, method):
    status, body = site(path, method)
    assert status == 404, (status, body)
    assert b"NOI-DUNG" not in body


@pytest.mark.parametrize("path", ["/khong", "/khong/", "/khong/?C=N"])
def test_khong_liet_ke_thu_muc(site, path):
    """Thư mục không có trang chủ thì không được hiện danh sách tệp bên trong."""
    status, body = site(path)
    assert status == 404 and b"app.js" not in body


def test_thu_muc_co_trang_chu_van_chuyen_huong(site):
    assert site("/co") == (301, b"")


@pytest.mark.parametrize("page", PAGES)
def test_moi_man_hinh_tai_du_tep(api, page):
    """Mọi tệp mà trang và tệp CSS của trang gọi tới đều tải được sau khi giới hạn loại tệp."""
    reply = api.http("GET", page)
    assert reply.status == 200
    links = [urljoin(page, link) for link in re.findall(r'(?:src|href)="([^"#]+\.(?:js|css|woff2)[^"]*)"', reply.raw.decode())]
    assert links, "Trang không gọi tệp nào, kiểm lại biểu thức tìm"
    for link in list(links):
        if ".css" in link:
            text = api.http("GET", link).raw.decode()
            links += [urljoin(link, inner) for inner in re.findall(r'url\(["\']?([^)"\']+\.woff2)', text)]
    assert {link: api.http("GET", link).status for link in links} == dict.fromkeys(links, 200)


def test_moi_tep_trong_thu_muc_giao_dien(api):
    """Quét thư mục thật: tệp giao diện tải được, mọi tệp khác thì không."""
    wrong = {}
    for path in PROTOTYPE.rglob("*"):
        if path.is_file():
            address = "/" + path.relative_to(PROTOTYPE).as_posix()
            wanted = 200 if path.suffix in {".html", ".js", ".css", ".woff2"} else 404
            status = api.http("GET", quote(address)).status
            if status != wanted:
                wrong[address] = status
    assert wrong == {}


@pytest.mark.parametrize("path", ["/shared/", "/shared", "/shared/fonts/", "/PROGRESS.md"])
def test_thu_muc_that_khong_lo_danh_sach(api, path):
    assert api.http("GET", path).status == 404


# ---------------------------------------------------------------- L19: công thức trong CSV
SIGNS = ["=", "+", "-", "@"]
LEADS = ["", "\t", "\r", "\n", "\r\n", " ", "   ", "\u00a0", " \t", "\t\t"]


def cells(raw):
    return [cell for row in csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline="")) for cell in row]


def csv_cell(value):
    from src.infrastructure.exporters import CsvExporter
    return cells(CsvExporter().export("Bảng", [("a", "Cột")], [{"a": value}]))[1]


@pytest.mark.parametrize("lead", LEADS)
@pytest.mark.parametrize("sign", SIGNS)
def test_cong_thuc_sau_moi_kieu_khoang_trang(sign, lead):
    """Nội dung giữ nguyên, chỉ thêm dấu nháy đơn ở đầu để bảng tính hiểu là chữ."""
    text = lead + sign + "1+1"
    assert csv_cell(text) == "'" + text


@pytest.mark.parametrize("text", ["\t", "\r", "\n", "\tAn", "\rAn", "\nAn"])
def test_o_bat_dau_bang_tab_hoac_xuong_dong(text):
    assert csv_cell(text) == "'" + text


@pytest.mark.parametrize("value, shown", [
    ("", ""), (None, ""), (" ", " "), ("An", "An"), (" An", " An"), ("a=1", "a=1"), ("An\t=1", "An\t=1"),
    ("Dòng 1\n=1+1", "Dòng 1\n=1+1"), ("'=1", "'=1"), (0, "0"), (-70000, "-70000"), (3700000, "3700000"),
    ("0912000004", "0912000004"), ("2026-10-12", "12/10/2026")])
def test_du_lieu_thuong_giu_nguyen(value, shown):
    """Số âm kiểu số vẫn là số; chỉ chuỗi có thể thành công thức mới bị thêm dấu nháy."""
    assert csv_cell(value) == shown


def test_danh_sach_bat_dau_bang_cong_thuc():
    assert csv_cell(["\t=1+1", "An"]) == "'\t=1+1, An"


@pytest.mark.parametrize("text", ["\n=1+1", " =1+1", "\r\n@SUM(A1)"])
def test_xuat_qua_api(api, text):
    api.execute("UPDATE TRE SET ho_ten=? WHERE id=?", text, child(api))
    reply = export(api, "vp", "04", "children")
    assert reply.status == 200
    assert "'" + text in cells(reply.raw) and text not in cells(reply.raw)


@pytest.mark.parametrize("text", ["=1+1", "\t=1+1", " =1+1"])
def test_xlsx_ghi_thanh_chu(api, text):
    """Tệp Excel ghi ô kiểu chữ nên không cần dấu nháy, và không có ô công thức nào."""
    import openpyxl
    api.execute("UPDATE TRE SET ho_ten=? WHERE id=?", text, child(api))
    raw = export(api, "vp", "04", "children", "xlsx").raw
    sheet = openpyxl.load_workbook(io.BytesIO(raw)).active
    found = [cell for row in sheet.iter_rows() for cell in row if cell.value == text]
    assert found and b"<f>" not in zipfile.ZipFile(io.BytesIO(raw)).read("xl/worksheets/sheet1.xml")
