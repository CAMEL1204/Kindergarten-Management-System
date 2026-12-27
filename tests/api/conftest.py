"""Fixture chung: mỗi test nhận một CSDL nguyên trạng, tự dọn khi xong."""
import hashlib
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from harness import ROOT, Backend  # noqa: E402


def _fingerprint():
    """Mã băm của mã nguồn và dữ liệu gốc: chứng minh bộ test không sửa chúng."""
    digest = hashlib.sha256()
    for folder in ("src", "database", "config"):
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                digest.update(path.relative_to(ROOT).as_posix().encode())
                digest.update(path.read_bytes())
    return digest.hexdigest()


def pytest_sessionstart(session):
    session.config._kms_fingerprint = _fingerprint()


def pytest_sessionfinish(session, exitstatus):
    if _fingerprint() != session.config._kms_fingerprint:
        raise pytest.UsageError("Mã nguồn hoặc CSDL gốc đã bị thay đổi trong lúc chạy test.")


def pytest_collection_modifyitems(config, items):
    """Khi chạy qua run.py, mỗi tiến trình chỉ giữ phần test của mình."""
    shard = os.environ.get("KMS_SHARD")
    if shard:
        index, total = map(int, shard.split("/"))
        items[:] = items[index::total]


@pytest.fixture(scope="session")
def template(tmp_path_factory):
    """CSDL mẫu dựng một lần từ schema và seed của dự án, trong thư mục tạm."""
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
    """Máy chủ dùng lại giữa các test, nhưng CSDL được khôi phục nguyên trạng trước và sau từng test."""
    _server.reset()
    yield _server
    _server.reset()


@pytest.fixture
def fresh(tmp_path, template):
    """Máy chủ riêng cho test đụng vào phiên đăng nhập, OTP hoặc đồng hồ phiên."""
    backend = Backend(tmp_path, template)
    yield backend
    backend.close()
