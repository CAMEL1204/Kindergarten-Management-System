"""Khởi động `server.py` như người dùng gõ lệnh: tham số lạ và tệp hỏng phải báo bằng câu dễ hiểu."""
import re
import socket
import sqlite3
import subprocess
import sys

import pytest

from conftest import ROOT


def refuse(*args):
    """Chạy tới khi thoát. Lệnh không thoát thì test đỏ vì hết giờ."""
    done = subprocess.run([sys.executable, "-B", str(ROOT / "server.py"), *map(str, args)], capture_output=True,
                          text=True, encoding="utf-8", timeout=30)
    assert done.returncode != 0 and done.stdout == ""
    assert "Traceback" not in done.stderr
    return done.stderr


@pytest.mark.parametrize("port", ["65536", "-1", "abc", "", "1.5", "²"])
def test_bad_port(tmp_path, port):
    assert "cổng phải là số từ 0 đến 65535" in refuse(f"--port={port}", "--db", tmp_path / "a.db")
    assert not (tmp_path / "a.db").exists()


def test_busy_port(tmp_path):
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        port = taken.getsockname()[1]
        assert f"Cổng {port} đang có chương trình khác dùng" in refuse("--port", port, "--db", tmp_path / "a.db")


def test_database_that_cannot_be_opened(tmp_path):
    (tmp_path / "thu-muc").mkdir()
    (tmp_path / "rac.db").write_text("không phải CSDL " * 100, encoding="utf-8")
    for path in (tmp_path / "thu-muc", tmp_path / "rac.db", tmp_path / "rac.db" / "con" / "a.db"):
        assert f"Không mở được tệp lịch sử {path}" in refuse("--port", 0, "--db", path)


def test_database_of_another_program_is_left_alone(tmp_path):
    path = tmp_path / "khac.db"
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE TRE (ma)")
    db.commit()
    db.close()
    before = path.read_bytes()
    assert "không phải tệp lịch sử của trang ôn tập" in refuse("--port", 0, "--db", path)
    assert path.read_bytes() == before


@pytest.mark.parametrize("empty_file", [True, False])
def test_new_database_starts(tmp_path, empty_file):
    path = tmp_path / "có dấu" / "a.db"
    if empty_file:
        path.parent.mkdir()
        path.touch()
    run = subprocess.Popen([sys.executable, "-B", str(ROOT / "server.py"), "--port", "0", "--db", str(path)],
                           stdout=subprocess.PIPE, text=True, encoding="utf-8", cwd=tmp_path)
    try:
        assert re.match(r"Trang ôn tập: http://127\.0\.0\.1:\d+/", run.stdout.readline())
    finally:
        run.kill()
        run.communicate()
    assert path.stat().st_size > 0
