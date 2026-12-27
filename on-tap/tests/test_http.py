import http.client
import json
import socket
import sqlite3
import struct
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest


def call(web, method, path, body=None, headers=None, raw=None):
    connection = http.client.HTTPConnection("127.0.0.1", web.server_address[1], timeout=10)
    data = raw if raw is not None else None if body is None else json.dumps(body).encode()
    head = {"Content-Type": "application/json"} if data is not None else {}
    connection.request(method, path, data, {**head, **(headers or {})})
    response = connection.getresponse()
    text = response.read()
    connection.close()
    kind = response.headers["Content-Type"]
    return response.status, json.loads(text) if "json" in kind else text


def test_full_round_trip(web, desk):
    assert call(web, "GET", "/api/overview")[1]["due"] == 0
    assert call(web, "GET", "/api/pool?topics=C01,M01&levels=1,2&status=tat_ca") == (200, {"count": 8})
    status, view = call(web, "POST", "/api/sessions", {"topics": ["C01"], "count": 2})
    assert status == 200
    base = f"/api/sessions/{view['id']}"
    assert call(web, "PUT", f"{base}/answers/1", {"choice": "A", "explanation": "chữ Việt"})[1]["explanation"] == "chữ Việt"
    assert call(web, "POST", f"{base}/answers/1/check", {})[1]["graded"]
    assert call(web, "PUT", f"{base}/answers/1/points", {"covered": [0]})[1]["covered"] == [0]
    assert call(web, "POST", f"{base}/finish", {})[1]["state"] == "da_xong"
    assert call(web, "GET", "/api/sessions")[1]["sessions"][0]["graded"] == 1
    code = view["answers"][0]["code"]
    assert call(web, "GET", f"/api/questions/{code}")[1]["revealed"]
    assert len(call(web, "GET", "/api/questions?topics=C01")[1]["questions"]) == 8
    assert call(web, "POST", f"{base}/retry", {"only_wrong": False})[0] == 200
    status, body = call(web, "POST", "/api/sessions", {"count": 1})
    assert status == 409 and body["open_session"]["source_id"] == view["id"]
    assert call(web, "PUT", "/api/topics/C01/read", {"read": True})[1]["read_at"]
    assert call(web, "GET", "/api/topics/C01")[1]["html"].startswith("<h2")


@pytest.mark.parametrize("method, path, status", [
    ("GET", "/api/la", 404), ("GET", "/api/", 404), ("GET", "/api/topics/Z99", 404), ("GET", "/api/topics/c01", 404),
    ("GET", "/api/sessions/0", 404), ("GET", "/api/sessions/-1", 404), ("GET", "/api/sessions/9999999999999999999", 404),
    ("GET", "/api/questions/C01-99", 404), ("DELETE", "/api/sessions/1", 405), ("POST", "/api/overview", 405),
    ("GET", "/api/sessions/1/finish", 405), ("PATCH", "/api/overview", 405), ("POST", "/", 404),
    ("GET", "/api/pool?levels=9", 400), ("GET", "/api/pool?levels=x", 400), ("GET", "/api/pool?levels=%C2%B2", 400),
    ("GET", "/api/pool?status=la", 400), ("GET", "/api/pool?topics=Z", 400), ("GET", "/api/pool?la=1", 400),
])
def test_status_codes(web, method, path, status):
    got, body = call(web, method, path, {} if method != "GET" else None)
    assert got == status and body["error"]


@pytest.mark.parametrize("raw", [b"", b"{", b"[]", b"null", b'"x"', b"\xff\xfe", b"[" * 60000, b"1" * 60000,
                                 b'{"count": ' + b"9" * 5000 + b"}"])
def test_bad_json(web, raw):
    assert call(web, "POST", "/api/sessions", raw=raw)[0] == 400


def test_unpaired_surrogate_in_error_message(web):
    status, body = call(web, "POST", "/api/sessions", raw=b'{"topics": ["\\ud800"]}')
    assert status == 400 and body["field"] == "topics"


@pytest.mark.parametrize("size, status", [(64 * 1024, 400), (64 * 1024 + 1, 413), (3 * 1024 * 1024, 413)])
def test_body_limit(web, size, status):
    assert call(web, "POST", "/api/sessions", raw=b" " * size)[0] == status


@pytest.mark.parametrize("headers, status", [
    ({"Content-Type": "text/plain"}, 415), ({"Content-Type": "application/x-www-form-urlencoded"}, 415),
    ({"Host": "la.example"}, 403), ({"Host": "127.0.0.1:1"}, 403), ({"Origin": "https://la.example"}, 403),
    ({"Origin": "null"}, 403), ({"Content-Type": "application/json; charset=utf-8"}, 200),
])
def test_other_sites_cannot_write(web, desk, headers, status):
    assert call(web, "POST", "/api/sessions", {"count": 1}, headers)[0] == status
    assert len(desk.app.store.all()) == (status == 200)


def test_own_origin_is_accepted(web):
    port = web.server_address[1]
    for host in (f"127.0.0.1:{port}", f"localhost:{port}"):
        assert call(web, "GET", "/api/overview", headers={"Host": host, "Origin": f"http://{host}"})[0] == 200


@pytest.mark.parametrize("path, status", [
    ("/", 200), ("/index.html", 200), ("/content/images/a.svg", 200), ("/ghi-chu.txt", 404), ("/khong-co.js", 404),
    ("/../ngoai.html", 404), ("/%2e%2e/ngoai.html", 404), ("/..%5cngoai.html", 404), ("/content/tree.toml", 404),
    ("/content/images/../tree.toml", 404), ("/content/images/", 404), ("/C:/Windows/win.ini", 404), ("/index.html%00.js", 404),
    ("//ngoai.html", 404), ("/index.html::$DATA", 404), ("/content/images/..%2f..%2fngoai.html", 404),
])
def test_static_files(web, path, status):
    got, body = call(web, "GET", path)
    assert got == status and b"bi mat" not in (body if isinstance(body, bytes) else b"")


def test_head_has_no_body(web):
    assert call(web, "HEAD", "/")[0] == 200


def test_missing_or_bad_length(web):
    for line in ("Transfer-Encoding: chunked", "Content-Length: -5", "Content-Length: x"):
        with socket.create_connection(web.server_address, timeout=5) as s:
            s.sendall(f"POST /api/sessions HTTP/1.1\r\nHost: 127.0.0.1\r\n{line}\r\n\r\n".encode())
            assert b" 400 " in s.recv(200)


def test_two_starts_at_once(web, desk):
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda _: call(web, "POST", "/api/sessions", {"count": 3})[0], range(16)))
    assert sorted(codes) == [200] + [409] * 15 and len(desk.app.store.all()) == 1


def test_two_checks_at_once(web, desk):
    sid = desk.start(count=1)["id"]
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda n: call(web, "POST", f"/api/sessions/{sid}/answers/1/check", {"choice": "ABCD"[n % 4]})[0], range(16)))
    assert sorted(codes) == [200] + [409] * 15


def test_internal_error_is_hidden(web, desk, monkeypatch, capsys):
    monkeypatch.setattr(desk.app.store, "all", lambda: 1 / 0)
    status, body = call(web, "GET", "/api/sessions")
    assert status == 500 and "division" not in body["error"]
    monkeypatch.undo()
    assert call(web, "GET", "/api/sessions")[0] == 200


def test_client_reset_is_quiet_and_server_keeps_running(web, capfd):
    """Cắt ngang kết nối (RST) khi máy chủ đang đọc hoặc đang trả lời."""
    for sent in (b"GET /api/overview HTTP/1.1\r\nHost: 127.0.0.1:%d\r\n\r\n" % web.server_address[1], b"GET /api"):
        for _ in range(10):
            s = socket.create_connection(web.server_address, timeout=5)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("hh", 1, 0))
            s.sendall(sent)
            s.close()
    time.sleep(0.3)
    assert call(web, "GET", "/api/overview")[0] == 200
    assert capfd.readouterr().err == ""


@pytest.mark.parametrize("error, quiet", [(ConnectionResetError(), True), (BrokenPipeError(), True), (ValueError("x"), False)])
def test_only_connection_errors_are_hidden(web, capfd, error, quiet):
    try:
        raise error
    except Exception:
        web.handle_error(None, ("127.0.0.1", 1))
    assert (capfd.readouterr().err == "") == quiet


def test_stop_waits_for_running_request_then_refuses(web):
    """Đóng CSDL khi còn luồng đang đọc sẽ làm sập Python, nên `stop` phải chờ và chặn yêu cầu đến sau."""
    port = web.server_address[1]
    kept = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    kept.request("GET", "/api/overview")
    assert kept.getresponse().read()
    web.shutdown()
    web.lock.acquire()
    stopping = threading.Thread(target=web.stop)
    stopping.start()
    stopping.join(0.2)
    assert stopping.is_alive() and not web.stopping
    web.lock.release()
    stopping.join(5)
    assert web.stopping
    kept.request("GET", "/api/overview")
    reply = kept.getresponse()
    assert reply.getheader("Connection") == "close"
    assert reply.status == 503 and json.loads(reply.read()) == {"error": "Máy chủ đang tắt."}
    kept.close()


def test_locked_history_file_is_503_and_not_logged(web, desk, capsys):
    """Mã 503 để giao diện giữ bài và thử lại."""
    desk.app.store.db.execute("PRAGMA busy_timeout = 50")
    other = sqlite3.connect(desk.path, isolation_level=None)
    other.execute("BEGIN IMMEDIATE")
    client = http.client.HTTPConnection("127.0.0.1", web.server_address[1], timeout=10)
    for status in (503, 200):
        client.request("PUT", "/api/topics/C01/read", '{"read": true}', {"Content-Type": "application/json"})
        reply = client.getresponse()
        body = json.loads(reply.read())
        assert reply.status == status, body
        if status == 503:
            assert "Chưa ghi được tệp lịch sử" in body["error"]
            other.execute("ROLLBACK")
    client.close()
    other.close()
    assert "Traceback" not in capsys.readouterr().err
