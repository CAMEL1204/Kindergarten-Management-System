"""Nội dung thật trong `content/`: đủ câu, đúng nguồn, tên lớp và tên bảng có thật trong mã của nhóm."""
import re
import sys
from collections import Counter

import pytest

from conftest import ROOT

from ontap.data.content_files import ContentFiles, stale_sources

sys.path.insert(0, str(ROOT / "tools"))
from check_content import LONGEST_LIMIT, check_csharp, longest_share  # noqa: E402

PROJECT = ROOT.parent
# Tên chữ hoa dạng lớp (PaymentService, ReportMetric.lines) hoặc dạng bảng (PHIEU_THU).
# Không nằm trong mã của nhóm: lỗi của thư viện chuẩn và lớp ví dụ "thử thêm vào".
OUTSIDE = {"FrozenInstanceError", "PdfExporter"}
NAME = re.compile(r"`([A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)+|[A-Z]{2,}(?:_[A-Z0-9]+)+)")


@pytest.fixture(scope="module")
def catalog():
    return ContentFiles(ROOT / "content").load()


@pytest.fixture(scope="module")
def questions(catalog):
    return [q for t in catalog.topics() for q in t.questions]


@pytest.fixture(scope="module")
def project_text():
    files = [*(PROJECT / "src").rglob("*.py"), PROJECT / "database" / "schema_sqlite.sql",
             *(PROJECT / "docs" / "analysis" / "diagrams").glob("*.md")]
    return "\n".join(f.read_text(encoding="utf-8") for f in files)


def test_so_chu_de_va_so_cau(catalog, questions):
    assert Counter(t.code[0] for t in catalog.topics()) == {"C": 17, "M": 10, "T": 10}
    assert len(questions) == 296
    assert Counter(q.level for q in questions) == {1: 74, 2: 74, 3: 74, 4: 74}


def test_nguon_con_dung_doan_chu(catalog):
    assert stale_sources(catalog, PROJECT) == []


def test_dap_an_dung_khong_lo_vi_dai_nhat(questions):
    share, longest = longest_share(questions)
    assert share <= LONGEST_LIMIT, longest


def test_de_bai_khong_trung_nhau(questions):
    assert [p for p, n in Counter(" ".join(q.prompt.split()) for q in questions).items() if n > 1] == []


def test_khong_hoi_ma_kiem_thu_cua_nhom(questions):
    assert [q.code for q in questions if "test" in q.source.file.lower()] == []


def test_bai_ly_thuyet_co_muc_va_phan_de_nham(catalog):
    for t in catalog.topics():
        assert t.lesson.text.count("\n## ") >= 3, t.code
        assert "## Dễ nhầm" in t.lesson.text, t.code


def test_ten_lop_ten_bang_trong_bai_btl_co_that(catalog, project_text):
    """Phương án sai được phép bịa tên. Bài học, đáp án đúng và ý chính thì không."""
    missing = []
    for t in catalog.topics():
        if t.code[0] == "C":
            continue
        parts = [t.lesson.text]
        for q in t.questions:
            parts += [q.options[0].text, q.explanation, *q.key_points]
        names = set(NAME.findall("\n".join(parts))) - OUTSIDE
        missing += [(t.code, name) for name in sorted(names) if name not in project_text]
    assert missing == []


def test_ma_csharp_chay_dung_nhu_da_ghi(catalog):
    problems, count = check_csharp(catalog.topics())
    assert problems == []
    assert count >= 70
