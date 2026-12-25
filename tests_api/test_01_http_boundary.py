"""L1 - Biên HTTP: method, URL, Host, Origin, Content-Type, thân yêu cầu, query, tệp tĩnh."""
import json

import pytest

from harness import BUSINESS_DAY

JSON_HEADERS = {"Content-Type": "application/json"}


def assert_clean_error(r, status=None):
    assert "Traceback" not in r.text and "File \"" not in r.text, "lộ stack trace"
    if status is not None:
        assert r.status == status, r
    assert r.status < 500, r


# ---------- đường dẫn và method ----------
@pytest.mark.parametrize("path", ["/api/nope", "/api/", "/api/health/", "/api/screens", "/api/screens/",
                                  "/api/screens/4", "/api/screens/004", "/api/screens/04/", "/api/screens/04/x",
                                  "/api/screens/ab", "/api/login/", "/api/inbox/x", "/api/screens/04/actions",
                                  "/api/screens/04/actions/", "/api/screens/04/pickup/1/cccd"])
def test_unknown_get_path_is_404(c, path):
    r = c.get(path, role="bgh")
    assert r.status == 404, r
    assert "error" in r.json


@pytest.mark.parametrize("path", ["/api/nope", "/api/health", "/api/screens/04", "/api/inbox", "/api/demo",
                                  "/api/screens/04/export"])
def test_post_on_get_only_route_is_404(c, path):
    r = c.post(path, {}, role="bgh")
    assert r.status == 404, r


@pytest.mark.parametrize("path", ["/api/login", "/api/logout", "/api/password", "/api/password/forgot",
                                  "/api/password/reset", "/api/screens/04/actions/intake"])
def test_get_on_post_only_route_is_404(c, path):
    assert c.get(path, role="bgh").status == 404


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
@pytest.mark.parametrize("path", ["/api/health", "/api/screens/04", "/api/screens/12/actions/period_add"])
def test_unsupported_methods_rejected_without_change(h, method, path):
    before = h.db.snapshot()
    r = h.client.request(method, path, body={"x": 1}, headers={"X-Demo-Role": "bgh"})
    assert r.status in (404, 405), f"{method} {path} -> {r.status} (mong đợi 404/405)"
    assert h.db.snapshot() == before


@pytest.mark.parametrize("method", ["HEAD", "OPTIONS"])
def test_head_options_on_api_do_not_crash(c, method):
    r = c.request(method, "/api/health")
    assert r.status in (200, 204, 404, 405), f"{method} -> {r.status}"


def test_health_has_security_headers(c):
    r = c.get("/api/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["Content-Type"] == "application/json; charset=utf-8"
    assert r.headers["Cache-Control"] == "no-store"
    assert int(r.headers["Content-Length"]) == len(r.body)


def test_screen_id_accepts_mh_prefix_and_case(c):
    for form in ("04", "MH-04", "mh-04", "Mh-04"):
        r = c.get(f"/api/screens/{form}", role="vp")
        assert r.status == 200, (form, r)
        assert r.json["screen"] in ("04", form)  # định danh chuẩn hóa hoặc nguyên văn


@pytest.mark.parametrize("screen", ["00", "15", "99", "MH-00", "MH-99"])
def test_screen_out_of_range_is_404(c, screen):
    r = c.get(f"/api/screens/{screen}", role="bgh")
    assert r.status == 404, r


# ---------- Host và Origin ----------
@pytest.mark.parametrize("host", ["evil.com", "localhost.evil.com", "127.0.0.1.evil.com", "127.0.0.1:80:80",
                                  "127.0.0.1:abc", "[::1]", "0.0.0.0", "localhost@evil.com", "", " ", "LOCALHOST:8000"])
def test_foreign_host_header_is_403(c, host):
    r = c.request("GET", "/api/health", host=host)
    assert r.status == 403, f"Host={host!r} -> {r.status}"
    assert_clean_error(r)


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "localhost:8000", "127.0.0.1:1"])
def test_local_host_header_allowed(c, host):
    assert c.request("GET", "/api/health", host=host).status == 200


def test_missing_host_header_is_rejected(c):
    raw = c.raw_socket(b"GET /api/health HTTP/1.0\r\n\r\n")
    assert raw.startswith(b"HTTP/1.") and b" 403 " in raw.split(b"\r\n")[0], raw[:120]


@pytest.mark.parametrize("origin", ["http://evil.com", "null", "https://127.0.0.1", "http://localhost:9999",
                                    "http://127.0.0.1", "HTTP://127.0.0.1:1"])
def test_foreign_origin_rejected_on_get_and_post(c, origin):
    assert c.get("/api/health", headers={"Origin": origin}).status == 403
    before = c.get("/api/health").json
    r = c.post("/api/logout", {}, headers={"Origin": origin})
    assert r.status == 403 and before["ok"]


def test_same_origin_allowed(c):
    assert c.get("/api/health", headers={"Origin": f"http://{c.host}"}).status == 200
    assert c.post("/api/logout", {}, headers={"Origin": f"http://{c.host}"}).status == 200


def test_origin_forged_request_does_not_change_data(h):
    before = h.db.snapshot()
    r = h.client.post(
        "/api/screens/12/actions/period_add",
        {"ma": "2027-02", "tu_ngay": "2027-02-01", "den_ngay": "2027-02-28", "han_nop": "2027-02-10"},
        role="kt", headers={"Origin": "http://evil.example"})
    assert r.status == 403
    assert h.db.snapshot() == before


# ---------- Content-Type và thân yêu cầu ----------
@pytest.mark.parametrize("ctype", ["text/plain", "application/xml", "text/html", "application/x-www-form-urlencoded",
                                   "multipart/form-data", "application/jsonx", "json", ""])
def test_wrong_content_type_is_415(c, ctype):
    headers = {"Content-Type": ctype} if ctype else {}
    body = json.dumps({"ten_dang_nhap": "kt.minh", "mat_khau": "x"}).encode()
    r = c.request("POST", "/api/login", raw=body, headers=headers)
    assert r.status == 415, f"Content-Type={ctype!r} -> {r.status}"


@pytest.mark.parametrize("ctype", ["application/json", "application/json; charset=utf-8", "APPLICATION/JSON",
                                   "application/json;charset=UTF-8"])
def test_json_content_type_variants_accepted(c, ctype):
    body = json.dumps({"ten_dang_nhap": "kt.minh", "mat_khau": "sai"}).encode()
    assert c.request("POST", "/api/login", raw=body, headers={"Content-Type": ctype}).status == 401


@pytest.mark.parametrize("raw", [b"", b"{", b"{'a':1}", b"nul", b"{\"a\":}", b"\xff\xfe\x00",
                                 b"{\"a\":1}{\"b\":2}", b"NaN", b"[1,2"])
def test_malformed_json_is_400(c, raw):
    r = c.request("POST", "/api/login", raw=raw, headers=JSON_HEADERS)
    assert r.status == 400, f"{raw!r} -> {r.status} {r.text[:100]}"
    assert_clean_error(r)


@pytest.mark.parametrize("payload", ["[]", "[1]", "null", "1", "\"text\"", "true", "0"])
@pytest.mark.parametrize("path", ["/api/login", "/api/password", "/api/password/forgot", "/api/password/reset",
                                  "/api/screens/12/actions/period_add"])
def test_non_object_json_body_is_400(c, path, payload):
    r = c.request("POST", path, raw=payload.encode(), headers={**JSON_HEADERS, "X-Demo-Role": "kt"})
    assert r.status in (400, 401), f"{path} {payload} -> {r.status}"
    assert_clean_error(r)


def test_deeply_nested_json_does_not_crash_server(c):
    """32 KB toàn dấu '[' làm json.loads tràn đệ quy; máy chủ phải trả 400 chứ không bỏ kết nối."""
    raw = b"[" * 32000
    r = c.request("POST", "/api/login", raw=raw, headers=JSON_HEADERS)
    assert r.status == 400, r
    assert c.get("/api/health").status == 200


def test_deeply_nested_object_json(c):
    raw = b'{"a":' * 5000 + b"1" + b"}" * 5000
    r = c.request("POST", "/api/login", raw=raw, headers=JSON_HEADERS)
    assert r.status in (400, 401), r


def test_body_size_limit_boundary(c):
    """max_body_bytes = 32768: đúng 32768 được đọc, 32769 bị từ chối."""
    def body_of(size):
        pad = size - len('{"ten_dang_nhap":"","mat_khau":"x"}')
        return ('{"ten_dang_nhap":"' + "a" * pad + '","mat_khau":"x"}').encode()
    ok = body_of(32768)
    assert len(ok) == 32768
    assert c.request("POST", "/api/login", raw=ok, headers=JSON_HEADERS).status == 401
    over = body_of(32769)
    assert len(over) == 32769
    r = c.request("POST", "/api/login", raw=over, headers=JSON_HEADERS)
    assert r.status in (400, 413), r
    assert c.get("/api/health").status == 200


def test_zero_content_length_is_400(c):
    assert c.request("POST", "/api/login", raw=b"", headers=JSON_HEADERS).status == 400


@pytest.mark.parametrize("length", ["-1", "abc", "1e3", "", " ", "99999999999999999999", "+5", "0x10"])
def test_bad_content_length_never_500(c, length):
    raw = c.raw_socket(
        f"POST /api/login HTTP/1.0\r\nHost: {c.host}\r\nContent-Type: application/json\r\n"
        f"Content-Length: {length}\r\n\r\n".encode() + b'{"a":1}')
    first = raw.split(b"\r\n")[0] if raw else b""
    assert first.startswith(b"HTTP/1."), f"Content-Length={length!r}: không có phản hồi ({raw[:80]!r})"
    status = int(first.split()[1])
    assert status < 500, f"Content-Length={length!r} -> {status}"


def test_content_length_shorter_than_body_is_400_or_401(c):
    r = c.request("POST", "/api/login", raw=b'{"ten_dang_nhap":"kt.minh","mat_khau":"x"}',
                  headers={**JSON_HEADERS, "Content-Length": "10"})
    assert r.status == 400, r


def test_duplicate_json_keys_last_wins_and_no_crash(c):
    raw = b'{"ten_dang_nhap":"kt.minh","mat_khau":"sai","mat_khau":"sai2"}'
    assert c.request("POST", "/api/login", raw=raw, headers=JSON_HEADERS).status == 401


def test_unicode_and_emoji_payload(c):
    r = c.post("/api/login", {"ten_dang_nhap": "kế toán 😀", "mat_khau": "mật khẩu 🔑"})
    assert r.status == 401


def test_extra_unknown_json_fields_ignored(c):
    r = c.post("/api/login", {"ten_dang_nhap": "kt.minh", "mat_khau": "Test-Pass-2026!", "role": "bgh", "x": [1]})
    assert r.status == 200 and set(r.json) == {"token", "account"}


# ---------- query ----------
@pytest.mark.parametrize("name,value", [("date", "2026-02-29"), ("date", "2026-13-01"), ("date", "26-10-12"),
                                        ("date", "2026-10-12 "), ("date", "abc"), ("date", "2026-1-1"),
                                        ("date", "0000-00-00"), ("date", "99999-01-01"),
                                        ("time", "24:00"), ("time", "12:60"), ("time", "7:5"), ("time", "16:15:00"),
                                        ("time", "abc")])
def test_invalid_business_date_or_time_rejected(c, name, value):
    r = c.get("/api/screens/04", role="vp", **{name: value})
    assert r.status == 400, f"{name}={value!r} -> {r.status} {r.text[:100]}"


def test_blank_query_values_fall_back_to_business_defaults(c):
    r = c.request("GET", "/api/screens/04?date=&time=", headers={"X-Demo-Role": "vp"})
    assert r.status == 200


@pytest.mark.parametrize("day", ["0001-01-01", "2026-02-28", "2028-02-29", "2026-12-31", "9999-12-31"])
def test_valid_extreme_business_dates_accepted(c, day):
    r = c.get("/api/screens/04", role="vp", date=day)
    assert r.status == 200, r


@pytest.mark.parametrize("time", ["00:00", "23:59", "08:30", "09:00"])
def test_valid_business_time_boundaries(c, time):
    assert c.get("/api/screens/04", role="vp", time=time).status == 200


@pytest.mark.parametrize("group", ["abc", "-1", "1.5", "1e2", "0x1", " 1", "1 ", "+1", "٣", "1;DROP TABLE LOP"])
def test_invalid_group_param_is_400(c, group):
    r = c.get("/api/screens/04", role="vp", group=group)
    assert r.status == 400, f"group={group!r} -> {r.status}"


@pytest.mark.parametrize("group", ["0", "999999", "99999999999999999999"])
def test_unknown_or_huge_group_not_500(c, group):
    r = c.get("/api/screens/04", role="vp", group=group)
    assert r.status < 500, r


def test_too_many_query_fields_is_400(c):
    query = "&".join(f"k{i}=1" for i in range(21))
    r = c.request("GET", f"/api/screens/04?{query}", headers={"X-Demo-Role": "vp"})
    assert r.status == 400, r
    r = c.request("GET", "/api/screens/04?" + "&".join(f"k{i}=1" for i in range(20)), headers={"X-Demo-Role": "vp"})
    assert r.status == 200, r


def test_duplicate_query_param_last_wins(c):
    r = c.request("GET", "/api/screens/04?date=2026-13-45&date=2026-10-12", headers={"X-Demo-Role": "vp"})
    assert r.status == 200


def test_invalid_status_filter_on_screen_04(c):
    assert c.get("/api/screens/04", role="vp", status="Đang học").status == 200
    for bad in ("x", "đang học", "'; --", "Đang học "):
        assert c.get("/api/screens/04", role="vp", status=bad).status == 400, bad


# ---------- tệp tĩnh: không lộ dữ liệu ngoài prototype ----------
@pytest.mark.parametrize("path", ["/../config/appsettings.json", "/%2e%2e/config/appsettings.json",
                                  "/..%2fconfig%2fappsettings.json", "/../database/schema_sqlite.sql",
                                  "/%2e%2e%2f%2e%2e%2fsrc/app.py", "/..\\config\\appsettings.json",
                                  "/shared/../../config/appsettings.json", "/%00", "/api/../config/appsettings.json"])
def test_static_path_traversal_does_not_leak(c, path):
    r = c.request("GET", path)
    leaked = b"initial_password" in r.body or b"CREATE TABLE" in r.body or b"class Application" in r.body
    assert not leaked, f"{path} lộ nội dung ({r.status})"
    assert r.status in (301, 302, 400, 403, 404), (path, r.status)


def test_favicon_is_204(c):
    assert c.get("/favicon.ico").status == 204


def test_static_root_serves_index(c):
    r = c.get("/")
    assert r.status in (200, 404)
    if r.status == 200:
        assert r.headers.get("Cache-Control") == "no-store"


# ---------- không lộ chi tiết nội bộ ----------
@pytest.mark.parametrize("path", ["/api/screens/04?group=1'", "/api/screens/04?date=%00", "/api/nope?x=%ff"])
def test_error_responses_hide_internals(c, path):
    r = c.request("GET", path, headers={"X-Demo-Role": "vp"})
    assert_clean_error(r)
    assert "sqlite" not in r.text.lower() and "src\\" not in r.text and "src/" not in r.text


def test_all_error_bodies_are_json_with_error_key(c):
    for r in (c.get("/api/nope"), c.get("/api/screens/04"), c.get("/api/screens/04", role="zzz"),
              c.get("/api/screens/04", role="gv", group="999")):
        assert r.status >= 400
        assert isinstance(r.json.get("error"), str) and r.json["error"]


def test_business_date_param_defaults_to_config_day(c):
    r = c.get("/api/demo", role="bgh")
    assert r.json["businessDate"] == BUSINESS_DAY
