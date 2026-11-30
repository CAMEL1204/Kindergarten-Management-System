"""TV2 - Test tích hợp trên CSDL demo: rollback tiêm lỗi, báo cáo khớp số tính tay, xuất Excel, HTTP biên, seed."""
import io
import json
import threading
import unittest
import zipfile
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from unittest.mock import patch

from tests.support import AppTestCase
from src.shared.errors import BusinessRuleViolation, NotFound, ValidationError


class CrossSubsystemRollback(AppTestCase):
    def test_trip_rolls_back_when_attendance_contract_fails(self):
        """TV2 ghi lượt đón, TV1 báo lỗi khi cập nhật chuyên cần: cả lượt đón cũng không được lưu."""
        trips = self.scalar("SELECT count(*) FROM LUOT_GIAO_NHAN")
        days = self.scalar("SELECT count(*) FROM NGAY_LOP")
        with patch("src.tv1.services.attendance.AttendanceService.sync_after_trip",
                   side_effect=BusinessRuleViolation("Lỗi tiêm vào chuyên cần")):
            with self.assertRaises(BusinessRuleViolation):
                self.act("08", "trip", "gv", "2026-10-14", hour="08:20", tre=1, loai="Đón", gio="08:10")
        self.assertEqual(self.scalar("SELECT count(*) FROM LUOT_GIAO_NHAN"), trips)
        self.assertEqual(self.scalar("SELECT count(*) FROM NGAY_LOP"), days)

    def test_payment_rolls_back_when_report_listener_fails(self):
        """Thu tiền (TV2) phát sự kiện; bên nhận báo cáo lỗi thì biên lai, phân bổ, dư có đều không còn."""
        before = [self.scalar(f"SELECT count(*) FROM {t}") for t in ("PHIEU_THU", "PHAN_BO_THANH_TOAN", "SO_DU_CO")]
        with patch("src.tv2.services.reports.ReportFreshness.refresh", side_effect=RuntimeError("mất kết nối")):
            with self.assertRaises(RuntimeError):
                self.act("13", "receipt", "kt", "2026-10-14", tre=1, so_bien_lai="BL90", so_tien=5_000_000,
                         phuong_thuc="Tiền mặt")
        after = [self.scalar(f"SELECT count(*) FROM {t}") for t in ("PHIEU_THU", "PHAN_BO_THANH_TOAN", "SO_DU_CO")]
        self.assertEqual(after, before)

    def test_group_arrival_failure_only_rolls_back_one_child(self):
        rows = self.act("08", "group_arrival", "gv", "2026-10-14", hour="08:00", ds_tre="1,999,2", gio="07:50")["rows"]
        self.assertEqual(["id" in row for row in rows], [True, False, True])
        self.assertEqual(self.scalar("""SELECT count(*) FROM LUOT_GIAO_NHAN WHERE substr(luc_thuc_te,1,10)='2026-10-14'
                                        AND loai='Đón'"""), 2)


class HandoffRowData(AppTestCase):
    """MH-08 ghi trên dòng của trẻ: danh sách có giờ đón/trả, người nhận theo tên, phân công trong ngày."""

    def test_roster_shows_times_and_absence_for_row_actions(self):
        self.act("08", "trip", "gv", "2026-10-14", hour="16:40", tre=1, loai="Đón", gio="07:50")
        self.act("08", "trip", "gv", "2026-10-14", hour="16:40", tre=1, loai="Trả", gio="16:30", giamHo=1)
        rows = {row["ma"]: row for row in self.panel("08", "gv", "roster", "2026-10-14", time="16:40")}
        self.assertEqual((rows["T01"]["trang_thai"], rows["T01"]["gio_don"], rows["T01"]["gio_tra"]),
                         ("Đã trả", "07:50", "16:30"))
        self.assertEqual((rows["T02"]["trang_thai"], rows["T02"]["luot_don"]), ("Chưa đón", None))
        # Báo nghỉ seed 12/10–13/10 (lưu den_ngay 14/10): có ở 13/10, không còn ở 14/10.
        self.assertIsNone(rows["T02"]["bao_nghi"])
        on_leave = {row["ma"]: row for row in self.panel("08", "gv", "roster", "2026-10-13", time="08:00")}
        self.assertIsNotNone(on_leave["T02"]["bao_nghi"])

    def test_pickup_people_follow_authorization_end_and_approved_request(self):
        def people(day):
            return {(row["ma"], row["loai"], row["ho_ten"]) for row in self.panel("08", "gv", "pickup_people", day,
                                                                                 time="16:40")}
        # UQ01 đến hết 12/10 (lưu 13/10); NH-01 duyệt 13/10 cho lượt đón cùng ngày, đã dùng ở lượt trả GN-05.
        self.assertIn(("T01", "Ủy quyền", "Vân"), people("2026-10-12"))
        self.assertNotIn(("T01", "Ủy quyền", "Vân"), people("2026-10-13"))
        self.assertIn(("T01", "Giám hộ", "Linh"), people("2026-10-13"))
        self.assertFalse(any(kind == "Nhận hộ" for _, kind, _ in people("2026-10-13")))

    def test_teacher_scope_names_class_and_shift_for_the_day(self):
        def scope(role, day):
            return [(row["lop"], row["trang_thai"], row["bat_dau"], row["ket_thuc"])
                    for row in self.panel("08", role, "my_scope", day, time="08:00")]
        self.assertEqual(scope("gv", "2026-10-14"), [("A", "Phụ trách", "07:00", "17:30")])
        self.assertEqual(scope("gv", "2026-10-15"), [("B", "Phụ trách", "07:00", "17:30")])
        self.assertEqual(scope("gv2", "2026-10-16"), [("A", "Nghỉ phép", "07:00", "17:30")])
        self.assertNotIn("my_scope", [panel["key"] for panel in self.screen("08", "vp", "2026-10-15")["panels"]])


class ReportsMatchHandCount(AppTestCase):
    def send(self, role, code, metric, scope, day="2026-11-06"):
        draft = self.act("14", "report", role, day, ma=code, hinh_thuc="Đột xuất", loai=metric, ky="2026-10",
                         pham_vi=scope)
        self.act("14", "report_send", role, day, id=draft["id"])
        return self.scalar("SELECT gia_tri FROM ANH_CHUP WHERE phien=?", draft["id"])

    def test_class_size_report_equals_direct_count(self):
        expected = self.scalar("""SELECT count(*) FROM LICH_SU_XEP_LOP x JOIN LOP l ON l.id=x.lop
            WHERE l.ma='A' AND x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt' AND x.tu_ngay<='2026-10-31'
            AND (x.den_ngay IS NULL OR x.den_ngay>'2026-10-31')""")
        self.assertEqual(self.send("vp", "BC81", "SS", "A"), expected)

    def test_revenue_report_equals_sum_of_effective_receipts(self):
        self.act("13", "receipt", "kt", "2026-10-20", tre=1, so_bien_lai="BL91", so_tien=1_234_567, phuong_thuc="Tiền mặt")
        expected = self.scalar("""SELECT coalesce(sum(h.so_thu-h.da_hoan_chenh_lech),0) FROM PHIEU_THU p
            JOIN PHIEU_HIEU_LUC h ON h.id=p.id WHERE p.ngay_thu BETWEEN '2026-10-01' AND '2026-10-31'
            AND p.trang_thai='Đã phát hành'""")
        self.assertEqual(self.send("kt", "BC82", "THU", "Toàn trường"), expected)
        self.assertGreaterEqual(expected, 1_234_567)

    def test_school_summary_shows_only_latest_approved_version(self):
        school = self.panel("14", "bgh", "school")
        codes = [row["ma"] for row in school]
        self.assertEqual(len(codes), len(set(codes)))
        self.assertTrue(all(row["luc_duyet"] for row in school))

    def test_report_cannot_be_sent_twice_or_by_other_department(self):
        draft = self.act("14", "report", "kt", "2026-11-06", ma="BC83", hinh_thuc="Đột xuất", loai="THU", ky="2026-10",
                         pham_vi="Toàn trường")
        self.act("14", "report_send", "kt", "2026-11-06", id=draft["id"])
        with self.assertRaises(BusinessRuleViolation):
            self.act("14", "report_send", "kt", "2026-11-06", id=draft["id"])
        with self.assertRaises(BusinessRuleViolation):
            self.act("14", "report", "kt", "2026-11-06", ma="BC83", hinh_thuc="Đột xuất", loai="THU", ky="2026-10",
                     pham_vi="Toàn trường")


class ExportFromScreens(AppTestCase):
    def test_xlsx_export_contains_scoped_rows(self):
        name, content_type, data = self.app.export("13", "kt", {"date": "2026-10-12"}, "debts", "xlsx")
        self.assertEqual(name, "MH-13-debts.xlsx")
        self.assertIn("spreadsheetml", content_type)
        with zipfile.ZipFile(io.BytesIO(data)) as package:
            sheet = package.read("xl/worksheets/sheet1.xml").decode("utf-8")
        debts = self.panel("13", "kt", "debts")
        self.assertEqual(sheet.count("<row "), len(debts) + 1)

    def test_csv_export_masks_identity_numbers(self):
        _, _, data = self.app.export("04", "vp", {"date": "2026-10-12"}, "contacts", "csv")
        text = data.decode("utf-8-sig")
        self.assertIn("••••", text)

    def test_export_errors(self):
        with self.assertRaises(NotFound):
            self.app.export("13", "kt", {}, "khong_co", "xlsx")
        with self.assertRaises(ValidationError):
            self.app.export("13", "kt", {}, "debts", "pdf")


class HttpBoundaries(AppTestCase):
    def setUp(self):
        super().setUp()  # bỏ qua cả lớp nếu chưa có mã TV1
        from src.presentation.http_server import make_handler
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.app, quiet=True))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, headers=None):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        data = response.read()
        connection.close()
        return response.status, data

    def test_host_origin_and_routes(self):
        self.assertEqual(self.request("GET", "/api/health", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.request("GET", "/api/demo", headers={"Origin": "http://evil.example"})[0], 403)
        self.assertEqual(self.request("GET", "/api/nothing")[0], 404)
        self.assertEqual(self.request("GET", "/api/screens/99", headers={"X-Demo-Role": "bgh"})[0], 404)

    def test_body_limits_and_types(self):
        role = {"X-Demo-Role": "kt"}
        path = "/api/screens/13/actions/receipt"
        status, _ = self.request("POST", path, b"{}", {**role, "Content-Type": "text/plain"})
        self.assertEqual(status, 415)
        status, _ = self.request("POST", path, b"", {**role, "Content-Type": "application/json"})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", path, b"{bad json", {**role, "Content-Type": "application/json"})
        self.assertEqual(status, 400)
        big = json.dumps({"ly_do": "x" * 40_000}).encode()
        status, _ = self.request("POST", path, big, {**role, "Content-Type": "application/json"})
        self.assertEqual(status, 400)
        status, body = self.request("POST", path, b"[1,2]", {**role, "Content-Type": "application/json"})
        self.assertEqual(status, 400)

    def test_export_endpoint_sends_attachment(self):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        connection.request("GET", "/api/screens/13/export?panel=debts&format=csv", headers={"X-Demo-Role": "kt"})
        response = connection.getresponse()
        response.read()
        connection.close()
        self.assertEqual(response.status, 200)
        self.assertIn("attachment", response.getheader("Content-Disposition"))


class SeedVolume(AppTestCase):
    def test_seed_meets_checklist_volume(self):
        from contextlib import closing
        import sqlite3
        with closing(sqlite3.connect(self.db_path)) as db:
            tables = [row[0] for row in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")]
            counts = {table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in tables}
            months = db.execute("SELECT count(DISTINCT substr(ngay_hoc,1,7)) FROM CHUYEN_CAN_NGAY").fetchone()[0]
        self.assertGreaterEqual(sum(counts.values()), 120)
        self.assertGreaterEqual(sum(1 for count in counts.values() if count), 11)
        self.assertGreaterEqual(counts["TAI_KHOAN"], 3)
        self.assertGreaterEqual(months, 1)


if __name__ == "__main__":
    unittest.main()
