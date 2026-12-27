"""TV2 - Unit test NV09 báo cáo (Strategy, Observer) và xuất Excel/CSV."""
import csv
import io
import unittest
import zipfile
from unittest.mock import Mock

from tests.unit.fakes import make_actor
from src.infrastructure.exporters import CsvExporter, ExporterFactory, XlsxExporter, display_value
from src.shared.contracts import MetricResult, ReportMetric
from src.shared.errors import BusinessRuleViolation, PermissionDenied, ValidationError
from src.shared.events import EventBus, SourceDataChanged
from src.tv2.domain.reports import Attachment, ReportScope, ReportVersioning, SnapshotDiff
from src.tv2.services.reports import ReportFreshness, ReportService


class FixedMetric(ReportMetric):
    """Chỉ tiêu giả: chứng minh khung báo cáo nhận mọi lớp con ReportMetric (LSP, OCP)."""

    code, store, source_table = "SS", "D3", "LICH_SU_XEP_LOP"

    def __init__(self, value, sources, parts=None):
        self.value, self.sources, self.parts, self.calls = value, sources, parts or {}, []

    def calculate(self, start, end, class_code):
        self.calls.append((start, end, class_code))
        return MetricResult(f"Đang học tại ngày {end}", self.value, dict(self.sources), dict(self.parts))


SNAPSHOT = {"id": 1, "phien": 4, "loai": "SS", "chi_tieu": "SS", "ky": "2026-10", "pham_vi": "B", "gia_tri": 1,
            "trang_thai": "Đã duyệt"}


class SnapshotComparison(unittest.TestCase):
    def test_diff_lists_changes(self):
        diff = SnapshotDiff.compare("c", 2, 2, {1: 1, 2: 1, 3: 1}, {1: 1, 2: 2, 4: 1})
        self.assertEqual((diff["moi_khop"], diff["khong_con_khop"], diff["doi_phien"]), ([4], [3], [2]))
        self.assertTrue(SnapshotDiff.is_stale(diff))

    def test_unchanged_and_empty(self):
        self.assertFalse(SnapshotDiff.is_stale(SnapshotDiff.compare("c", 0, 0, {}, {})))
        self.assertTrue(SnapshotDiff.is_stale(SnapshotDiff.compare("c", 1, 2, {}, {})))
        self.assertFalse(SnapshotDiff.is_stale(None))


class Versioning(unittest.TestCase):
    def test_next_step_by_last_status(self):
        self.assertEqual(ReportVersioning.next_step(None, 7), "new")
        self.assertEqual(ReportVersioning.next_step({"nguoiLap": 7, "trang_thai": "Nháp"}, 7), "edit")
        for status in ("Đã duyệt", "Yêu cầu bổ sung", "Cần cập nhật"):
            self.assertEqual(ReportVersioning.next_step({"nguoiLap": 7, "trang_thai": status}, 7), "new")
        with self.assertRaises(BusinessRuleViolation):
            ReportVersioning.next_step({"nguoiLap": 7, "trang_thai": "Đã gửi"}, 7)
        with self.assertRaises(PermissionDenied):
            ReportVersioning.next_step({"nguoiLap": 2, "trang_thai": "Nháp"}, 7)

    def test_late_flag_boundary(self):
        self.assertEqual(ReportVersioning.is_late("2026-11-05", "2026-11-05"), 0)
        self.assertEqual(ReportVersioning.is_late("2026-11-06", "2026-11-05"), 1)
        self.assertEqual(ReportVersioning.is_late("2026-11-06", None), 0)

    def test_scope_by_department(self):
        ReportScope("vp", False).ensure_matches({"bo_phan": "Giáo vụ", "loai": "SS", "pham_vi": "Toàn trường"})
        with self.assertRaises(PermissionDenied):
            ReportScope("vp", False).ensure_matches({"bo_phan": "Giáo vụ", "loai": "THU", "pham_vi": "A"})
        for metric in ("THU", "CONGNO"):  # Kế toán lập cả hai, bộ phận khác không lập được chỉ tiêu nào của Kế toán.
            ReportScope("kt", False).ensure_matches({"bo_phan": "Kế toán", "loai": metric, "pham_vi": "Toàn trường"})
        for department, metric in (("Kế toán", "SUAT"), ("Bếp", "CONGNO"), ("Kế toán", "XYZ")):
            with self.subTest(department=department, metric=metric), self.assertRaises(PermissionDenied):
                ReportScope("kt", False).ensure_matches({"bo_phan": department, "loai": metric, "pham_vi": "A"})
        with self.assertRaises(PermissionDenied):
            ReportScope("gv", True).ensure_matches({"bo_phan": "Giáo viên", "loai": "CC", "pham_vi": "Toàn trường"})


class AttachmentRules(unittest.TestCase):
    def test_name_length_boundary(self):
        self.assertEqual(len(Attachment("a" * 116 + ".pdf", b"%PDF-").name), 120)
        for name in ("a" * 117 + ".pdf", ".pdf", " .pdf", "a/b.pdf"):
            with self.subTest(name=name[-10:]), self.assertRaises(ValidationError):
                Attachment(name, b"%PDF-")

    def test_office_file_needs_its_main_part(self):
        def package(*parts):
            content = io.BytesIO()
            with zipfile.ZipFile(content, "w") as archive:
                for part in parts:
                    archive.writestr(part, "")
            return content.getvalue()

        self.assertIn("spreadsheetml", Attachment("a.xlsx", package("[Content_Types].xml", "xl/workbook.xml")).content_type)
        for parts in (("[Content_Types].xml",), ("xl/workbook.xml",), ("[Content_Types].xml", "word/document.xml")):
            with self.subTest(parts=parts), self.assertRaises(ValidationError):
                Attachment("a.xlsx", package(*parts))


class FreshnessObserver(unittest.TestCase):
    def setUp(self):
        self.repo = Mock()
        self.repo.snapshots.return_value = [SNAPSHOT]
        self.repo.saved_sources.return_value = {10: 1}

    def test_event_marks_changed_approved_report(self):
        metric = FixedMetric(0, {})
        freshness = ReportFreshness(self.repo, {"SS": metric})
        bus = EventBus()
        freshness.subscribe(bus)
        bus.publish(SourceDataChanged("D3"))
        self.repo.update_version.assert_called_once_with(4, trang_thai="Cần cập nhật")
        self.assertEqual(metric.calls, [("2026-10-01", "2026-10-31", "B")])

    def test_unchanged_or_unapproved_or_unknown_metric_is_left_alone(self):
        ReportFreshness(self.repo, {"SS": FixedMetric(1, {10: 1})}).refresh()
        self.repo.snapshots.return_value = [dict(SNAPSHOT, trang_thai="Đã gửi")]
        ReportFreshness(self.repo, {"SS": FixedMetric(0, {})}).refresh()
        self.repo.snapshots.return_value = [dict(SNAPSHOT, loai="XYZ", chi_tieu="XYZ")]
        ReportFreshness(self.repo, {"SS": FixedMetric(0, {})}).refresh()
        self.repo.update_version.assert_not_called()

    def test_part_is_compared_by_value_only(self):
        """Số thành phần đổi thì báo cáo cũ đi, dù giá trị chính và nguồn chưa đổi (ví dụ dời hạn nộp)."""
        part = dict(SNAPSHOT, id=2, chi_tieu="Quá hạn", gia_tri=5)
        for current, stale in (({"Quá hạn": 5}, False), ({"Quá hạn": 4}, True), ({"Quá hạn": 0}, True), ({}, False)):
            with self.subTest(current=current):
                freshness = ReportFreshness(self.repo, {"SS": FixedMetric(1, {10: 1}, current)})
                self.assertEqual(SnapshotDiff.is_stale(freshness.diff(part)), stale)

    def test_send_snapshots_metric_and_sources(self):
        reports = Mock()
        reports.version.return_value = {"id": 4, "baoCao": 1, "nguoiLap": 7, "trang_thai": "Nháp", "ghi_chu_nhap": None}
        reports.report.return_value = {"loai": "SS", "ky": "2026-10", "pham_vi": "Toàn trường", "bo_phan": "Giáo vụ",
                                       "hinh_thuc": "Định kỳ"}
        reports.add_snapshot.return_value = 9
        reports.line_notes.return_value = [{"id": 3, "ma_dong": "A"}]
        catalog = Mock()
        catalog.report_deadline.return_value = "2026-11-05"
        metric = FixedMetric(2, {10: 1, 11: 3}, {"Vắng": 0})
        service = ReportService(reports, {"SS": metric}, Mock(), catalog, Mock(), Mock())
        service.send(make_actor("vp", "2026-11-06"), {"id": 4})
        self.assertEqual(metric.calls, [("2026-10-01", "2026-10-31", None)])
        self.assertEqual([(call.kwargs["chi_tieu"], call.kwargs["gia_tri"]) for call in reports.add_snapshot.call_args_list],
                         [("SS", 2), ("Vắng", 0)])
        self.assertEqual(reports.add_source.call_count, 3)  # 1 dòng điều kiện + 2 dòng nguồn
        self.assertEqual(reports.update_version.call_args.kwargs["tre_han"], 1)
        reports.update_line_value.assert_called_once_with(3, None)  # dòng không còn khớp thì để trống giá trị


class Exporters(unittest.TestCase):
    COLUMNS = [("ma", "Mã"), ("so_tien", "Số tiền"), ("ngay", "Ngày")]
    ROWS = [{"ma": "T01", "so_tien": 3_700_000, "ngay": "2026-10-12"},
            {"ma": "=1+1", "so_tien": None, "ngay": "2026-10-12 08:15"}]

    def test_display_values(self):
        self.assertEqual(display_value("2026-10-12"), "12/10/2026")
        self.assertEqual(display_value("2026-10-12 08:15"), "12/10/2026 08:15")
        self.assertEqual(display_value("2026-10"), "2026-10")
        self.assertEqual(display_value([4, 5]), "4, 5")

    def test_column_and_sheet_names(self):
        names = [XlsxExporter.column_name(i) for i in (0, 25, 26, 51, 52, 701, 702)]
        self.assertEqual(names, ["A", "Z", "AA", "AZ", "BA", "ZZ", "AAA"])
        self.assertEqual(XlsxExporter.sheet_name("Khoản [phải] thu: kỳ 10/2026"), "Khoản  phải  thu  kỳ 10 2026")
        self.assertEqual(len(XlsxExporter.sheet_name("x" * 40)), 31)
        self.assertEqual(XlsxExporter.sheet_name("///"), "Bang")

    def test_csv_bom_formula_guard_and_dates(self):
        content = CsvExporter().export("Bảng", self.COLUMNS, self.ROWS)
        self.assertTrue(content.startswith("﻿".encode("utf-8")))
        rows = list(csv.reader(io.StringIO(content.decode("utf-8-sig"))))
        self.assertEqual(rows[0], ["Mã", "Số tiền", "Ngày"])
        self.assertEqual(rows[1], ["T01", "3700000", "12/10/2026"])
        self.assertEqual(rows[2][0], "'=1+1")

    def test_xlsx_package_is_valid(self):
        content = XlsxExporter().export("Công nợ", self.COLUMNS, self.ROWS)
        with zipfile.ZipFile(io.BytesIO(content)) as package:
            self.assertIsNone(package.testzip())
            sheet = package.read("xl/worksheets/sheet1.xml").decode("utf-8")
        self.assertIn('<c r="B2" s="1"><v>3700000</v></c>', sheet)
        self.assertIn("=1+1", sheet)
        self.assertNotIn("<f>", sheet)
        try:
            import openpyxl
        except ImportError:  # openpyxl chỉ dùng để kiểm tra chéo nếu máy có cài
            return
        sheet = openpyxl.load_workbook(io.BytesIO(content)).active
        self.assertEqual(sheet["A1"].value, "Mã")
        self.assertEqual(sheet["B2"].value, 3_700_000)
        self.assertEqual(sheet["B2"].number_format, "#,##0")

    def test_empty_inputs_and_factory(self):
        with zipfile.ZipFile(io.BytesIO(XlsxExporter().export("x", self.COLUMNS, []))) as package:
            sheet = package.read("xl/worksheets/sheet1.xml").decode("utf-8")
        self.assertEqual(sheet.count("<row "), 1)  # chỉ có dòng tiêu đề
        with self.assertRaises(ValidationError):
            CsvExporter().export("x", [], [])
        self.assertIsInstance(ExporterFactory.create("csv"), CsvExporter)
        with self.assertRaises(ValidationError):
            ExporterFactory.create("pdf")


if __name__ == "__main__":
    unittest.main()
