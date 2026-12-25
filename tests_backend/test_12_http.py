"""Giao thức HTTP: đường dẫn, phương thức, kiểu nội dung, kích thước, nguồn yêu cầu, tệp tĩnh."""
import http.client
import json

import pytest

from harness import PASSWORD, ROOT

ACTION = "/api/screens/02/actions/catalog"
BODY = {"loai": "Danh mục trường", "ma": "PHONG-01", "gia_tri": "Phòng", "tu_ngay": "2026-10-12"}
POSTS = ["/api/login", "/api/password", "/api/password/forgot", "/api/password/reset", ACTION,
         "/api/screens/02/imports/catalog/preview", "/api/screens/02/imports/catalog/commit"]
GETS = ["/api/health", "/api/demo", "/api/inbox", "/api/inbox/export", "/api/screens/02", "/api/screens/02/export",
        "/api/screens/02/imports/catalog/template", "/api/screens/08/pickup/1/cccd", "/api/screens/14/files/1"]


def post(api, path=ACTION, body=None, raw=None, **headers):
    return api.http("POST", path, body, {**api.headers("bgh"), **headers}, raw=raw)


def test_health(api):
    reply = api.http("GET", "/api/health")
    assert (reply.status, reply.json) == (200, {"ok": True, "foreign_keys": True})


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE", "OPTIONS"])
@pytest.mark.parametrize("path", [*POSTS, *GETS, "/", "/api/khong-co"])
def test_phuong_thuc_khong_ho_tro(api, method, path):
    before = api.snapshot()
    reply = api.http(method, path, {"id": 1}, api.headers("bgh"))
    assert reply.status == 405, reply
    assert reply.headers["Allow"] == "GET, HEAD, POST"
    assert reply.error and api.snapshot() == before


@pytest.mark.parametrize("path", ["/api/", "/api/khong-co", "/api/screens", "/api/screens/1", "/api/screens/002",
                                  "/api/screens/ab", "/api/screens/02/", "/api/screens/02/actions",
                                  "/api/screens/02/actions/", "/api/screens/02/actions/catalog/1",
                                  "/api/screens/02/actions/cat-alog", "/api/screens/02/actions/a.b",
                                  "/api/screens/02/imports/catalog", "/api/screens/02/imports/catalog/xoa",
                                  "/api/screens/08/pickup//cccd", "/api/screens/08/pickup/abc/cccd",
                                  "/api/screens/08/pickup/1234567890123/cccd"])
@pytest.mark.parametrize("method", ["GET", "POST"])
def test_duong_dan_khong_ton_tai(api, method, path):
    reply = api.http(method, path, {"id": 1} if method == "POST" else None, api.headers("bgh"))
    assert reply.status == 404, reply


BROKEN = {"dở_dang": b"{", "nháy_đơn": b"{'a': 1}", "không_utf8": b"\xff\xfe", "mảng_dở": b"[1,", "từ_khóa_sai": b"nul",
          "thừa_đuôi": b"{\"a\":1}x", "lồng_sâu": b"[" * 5000, "chuỗi_hở": "{\"a\": \"thiếu".encode()}


@pytest.mark.parametrize("path", POSTS)
@pytest.mark.parametrize("name", BROKEN)
def test_json_hong(api, path, name):
    before = api.snapshot()
    reply = post(api, path, raw=BROKEN[name])
    assert reply.status == 400, reply
    assert reply.error.strip() and api.snapshot() == before


@pytest.mark.parametrize("path", POSTS)
@pytest.mark.parametrize("raw", [b"[]", b"[1]", b"\"a\"", b"5", b"null", b"true"])
def test_json_khong_phai_doi_tuong(api, path, raw):
    reply = post(api, path, raw=raw)
    assert reply.status == 400, reply


@pytest.mark.parametrize("path", POSTS)
@pytest.mark.parametrize("kind", ["text/plain", "application/x-www-form-urlencoded", "multipart/form-data; boundary=x",
                                  "application/xml", "text/json", ""])
def test_sai_kieu_noi_dung(api, path, kind):
    before = api.snapshot()
    reply = post(api, path, raw=json.dumps(BODY).encode(), **{"Content-Type": kind})
    assert reply.status == 415, reply
    assert api.snapshot() == before


@pytest.mark.parametrize("kind", ["application/json", "application/json; charset=utf-8", "Application/JSON"])
def test_dung_kieu_noi_dung(api, kind):
    assert post(api, raw=json.dumps(BODY).encode(), **{"Content-Type": kind}).status == 200


def padded(size):
    """Thân JSON hợp lệ dài đúng `size` byte (đệm khoảng trắng)."""
    raw = json.dumps(BODY).encode()
    return raw + b" " * (size - len(raw))


@pytest.mark.parametrize("size, status", [(32_767, 200), (32_768, 200), (32_769, 400), (65_536, 400), (1_400_000, 400)])
def test_gioi_han_kich_thuoc_than(api, size, status):
    before = api.snapshot()
    reply = post(api, raw=padded(size))
    assert reply.status == status, reply
    assert (api.snapshot() == before) == (status != 200)


def raw_request(api, headers, body=b""):
    connection = http.client.HTTPConnection("127.0.0.1", api.port, timeout=10)
    try:
        connection.putrequest("POST", ACTION, skip_host=True, skip_accept_encoding=True)
        for name, value in headers.items():
            connection.putheader(name, value)
        connection.endheaders(body)
        reply = connection.getresponse()
        return reply.status, json.loads(reply.read())
    finally:
        connection.close()


@pytest.mark.parametrize("length", [None, "0", "-1", "abc", "1.5", ""],
                         ids=["thiếu", "0", "âm", "chữ", "số_lẻ", "rỗng"])
def test_content_length_sai(api, length):
    headers = {"Host": f"127.0.0.1:{api.port}", "Content-Type": "application/json", **api.headers("bgh")}
    if length is not None:
        headers["Content-Length"] = length
    status, body = raw_request(api, headers)
    assert status == 400 and body["error"]


@pytest.mark.parametrize("host", ["evil.test", "127.0.0.1.evil.test", "localhost.evil.test", "192.168.1.5:8000",
                                  "127.0.0.1:80:80", "localhost:", "evil.test@localhost", ""])
def test_host_la_bi_chan(api, host):
    """Chặn DNS rebinding: chỉ nhận localhost hoặc 127.0.0.1."""
    status, body = raw_request(api, {"Host": host, "Content-Type": "application/json", "Content-Length": "2"}, b"{}")
    assert status == 403 and body["error"]


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "localhost:1234"])
def test_host_cuc_bo_duoc_nhan(api, host):
    status, _ = raw_request(api, {"Host": host, "Content-Type": "application/json", "Content-Length": "2"}, b"{}")
    assert status == 401


@pytest.mark.parametrize("path", [*GETS, "/api/screens/01"])
@pytest.mark.parametrize("origin", ["http://evil.test", "null", "https://127.0.0.1:{port}", "http://127.0.0.1:1",
                                    "http://localhost:{port}", "http://127.0.0.1:{port}.evil.test"])
def test_nguon_la_bi_chan(api, path, origin):
    reply = api.http("GET", path, headers={**api.headers("bgh"), "Origin": origin.format(port=api.port)})
    assert reply.status == 403, reply


@pytest.mark.parametrize("origin", ["http://evil.test", "null"])
def test_nguon_la_khong_ghi_duoc(api, origin):
    before = api.snapshot()
    assert post(api, body=BODY, Origin=origin).status == 403
    assert api.snapshot() == before


def test_cung_nguon_duoc_nhan(api):
    assert post(api, body=BODY, Origin=f"http://127.0.0.1:{api.port}").status == 200


@pytest.mark.parametrize("path", ["/api/health", "/api/demo", "/api/screens/02", "/api/screens/99", "/api/inbox"])
def test_header_an_toan(api, path):
    reply = api.http("GET", path, headers=api.headers("bgh"))
    assert reply.headers["X-Content-Type-Options"] == "nosniff"
    assert reply.headers["Cache-Control"] == "no-store"
    assert reply.headers["Content-Type"] == "application/json; charset=utf-8"
    assert "Access-Control-Allow-Origin" not in reply.headers


@pytest.mark.parametrize("fields, status", [(19, 200), (20, 200), (21, 400), (200, 400)])
def test_so_tham_so_truy_van(api, fields, status):
    query = "&".join(f"a{i}=1" for i in range(fields))
    assert api.http("GET", f"/api/screens/02?{query}", headers=api.headers("bgh")).status == status


UP, BACK = "/" + "." * 2, chr(92)
SECRETS = ["/config/appsettings.json", "/database/kindergarten_demo.db", "/database/seed_demo.sql", "/src/app.py",
           "/server.py", UP + "/config/appsettings.json", UP + "%2fconfig%2fappsettings.json", "/%2e%2e/src/app.py",
           UP + BACK + "src" + BACK + "app.py", UP + "%5csrc%5capp.py", "/shared" + UP + UP + "/src/app.py",
           "/.git/config", UP + "/.git/config", "/demo-logins.local.md", UP + "/database/demo-logins.local.md",
           "/C:/Windows/win.ini"]


@pytest.mark.parametrize("path", SECRETS)
def test_khong_tai_duoc_ma_nguon_va_du_lieu(api, path):
    """Máy chủ tĩnh chỉ được phục vụ giao diện, không phục vụ mã nguồn, cấu hình hay CSDL."""
    reply = api.http("GET", path)
    # Đường dẫn có dấu "\" bị máy chủ bỏ qua và chuyển hướng về trang gốc (301, thân rỗng): không lộ gì.
    assert reply.status != 200, f"{path} tải được: {reply.raw[:120]}"
    assert reply.status != 301 or reply.raw == b""


@pytest.mark.parametrize("path", ["/%00", "/a%00b.html", "/%ff%fe"])
def test_duong_dan_tinh_hong(api, path):
    assert api.http("GET", path).status == 404


def test_trang_goc(api):
    reply = api.http("GET", "/")
    assert reply.status == 200 and b"<html" in reply.raw.lower()


def test_loi_khong_lo_chi_tiet_ky_thuat(api):
    """Lỗi ràng buộc của CSDL phải đổi thành câu nghiệp vụ, không lộ tên bảng, câu SQL hay đường dẫn tệp."""
    reply = api.do("bgh", "01", "account", {"nhanSu": 1, "ten_dang_nhap": "gv.an", "password": PASSWORD})
    assert reply.status == 409
    for leak in ("UNIQUE", "constraint", "TAI_KHOAN", "sqlite", "Traceback", str(ROOT)):
        assert leak.lower() not in reply.raw.decode().lower()
