import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness  # noqa: E402


@pytest.fixture(scope="session")
def template(tmp_path_factory):
    return harness.build_template(tmp_path_factory.mktemp("template"))


@pytest.fixture
def make(template, tmp_path):
    """Nhà máy dựng Harness; đóng tất cả khi test xong."""
    created = []

    def factory(allow_header=True, **overrides):
        folder = tmp_path / f"h{len(created)}"
        folder.mkdir()
        item = harness.Harness(template, folder, allow_header, **overrides)
        created.append(item)
        return item

    yield factory
    for item in created:
        item.close()


@pytest.fixture(scope="module")
def shared(template, tmp_path_factory):
    """Máy chủ dùng chung cho cả module: chỉ cho các test không ghi dữ liệu (chỉ đọc hoặc bị từ chối)."""
    folder = tmp_path_factory.mktemp("shared")
    item = harness.Harness(template, folder)
    yield item
    item.close()


@pytest.fixture
def h(make):
    """Máy chủ ở chế độ demo: gọi API bằng X-Demo-Role, không cần token."""
    return make(allow_header=True)


@pytest.fixture
def strict(make):
    """Máy chủ ở chế độ cấu hình mặc định: bắt buộc token đăng nhập."""
    return make(allow_header=False)


@pytest.fixture
def c(h):
    return h.client


@pytest.fixture
def db(h):
    return h.db
