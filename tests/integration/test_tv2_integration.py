"""TV2 - Test tích hợp trên CSDL demo: rollback tiêm lỗi, báo cáo khớp số tính tay, xuất Excel, HTTP biên, seed."""
import csv
import io
import json
import threading
import unittest
import zipfile
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from unittest.mock import patch

from tests.support import AppTestCase
from src.shared.errors import BusinessRuleViolation, NotFound, PermissionDenied, ValidationError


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
        draft = self.act("14", "report", role, day, ma_su_viec=code, su_viec="Kiểm tra số liệu",
                         hinh_thuc="Đột xuất", loai=metric, ky="2026-10", pham_vi=scope)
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
        fields = dict(ma_su_viec="SV-THU", su_viec="Đối chiếu", hinh_thuc="Đột xuất", loai="THU",
                      ky="2026-10", pham_vi="Toàn trường")
        draft = self.act("14", "report", "kt", "2026-11-06", **fields)
        self.act("14", "report_send", "kt", "2026-11-06", id=draft["id"])
        with self.assertRaises(BusinessRuleViolation):
            self.act("14", "report_send", "kt", "2026-11-06", id=draft["id"])
        with self.assertRaises(PermissionDenied):
            self.act("14", "report_edit", "vp", "2026-11-06", id=draft["id"])
        with self.assertRaises(BusinessRuleViolation):
            self.act("14", "report", "kt", "2026-11-06", **fields)

    def test_generated_code_legacy_notes_and_ad_hoc_deadlines(self):
        existing = {r["ma"]: r for r in self.panel("14", "vp", "mine") if r["trang_thai"] == "Nháp"}
        self.assertEqual(existing["BC02"]["ghi_chu_nhap"], "Kiểm tra phòng học")
        self.assertEqual(existing["BC03"]["ghi_chu_nhap"], "Rà soát nhân lực")
        self.act("14", "report_edit", "vp", id=existing["BC02"]["id"], ghi_chu="Đã kiểm tra")
        self.act("14", "report_send", "vp", "2026-11-06", id=existing["BC02"]["id"])
        fields = dict(hinh_thuc="Đột xuất", loai="SS", ky="2026-10", pham_vi="B",
                      ma_su_viec="sv-04", su_viec="Kiểm tra", han_rieng="2026-11-05")
        draft = self.act("14", "report", "vp", "2026-11-06", **fields)
        self.act("14", "report_send", "vp", "2026-11-06", id=draft["id"])
        inbox = {r["ma"]: r for r in self.panel("14", "bgh", "inbox")}
        self.assertEqual((inbox["BC02"]["ghi_chu"], inbox["BC02"]["tre_han"]), ("Đã kiểm tra", 0))
        new = inbox["BC-SS-202610-0004"]
        self.assertEqual((new["ten_bao_cao"], new["loai"], new["ma_su_viec"], new["tre_han"]),
                         ("Sĩ số · Lớp B", "SS", "SV-04", 1))

    def test_handover_preserves_one_periodic_report_and_checks_assignment_in_period(self):
        fields = dict(hinh_thuc="Định kỳ", loai="CC", ky="2026-10", pham_vi="A")
        draft = self.act("14", "report", "gv", "2026-10-12", ghi_chu="Bàn giao số liệu", **fields)
        with self.assertRaises(PermissionDenied):
            self.act("14", "report", "gv3", "2026-10-14", tiep_nhan="Tiếp nhận bàn giao", **fields)
        with self.assertRaises(BusinessRuleViolation):
            self.act("14", "report", "gv3", "2026-10-20", **fields)
        takeover = self.act("14", "report", "gv3", "2026-10-20", tiep_nhan="Tiếp nhận bàn giao", **fields)
        self.assertEqual(takeover, draft)
        self.assertEqual(self.panel("14", "gv", "mine"), [])
        self.assertEqual(self.panel("14", "gv3", "mine")[0]["ghi_chu_nhap"], "Bàn giao số liệu")
        with self.assertRaises(PermissionDenied):
            self.act("14", "report_send", "gv", "2026-11-02", id=draft["id"])
        self.act("14", "report_send", "gv3", "2026-11-02", id=draft["id"])
        self.assertEqual(self.scalar("SELECT gia_tri FROM ANH_CHUP WHERE phien=?", draft["id"]), 2)

    def test_period_needs_current_approved_plans_and_exports_snapshot_with_filters(self):
        def readiness():
            return {r["ky"]: r["trang_thai"] for r in self.panel("14", "deputy", "report_periods", "2026-11-06")}

        self.assertEqual(readiness(), {"2026-11": "Chưa có kế hoạch", "2026-10": "Chưa đủ"})
        self.act("14", "report_decide", "deputy", "2026-11-06", id=4, quyet_dinh="Đã duyệt")
        self.assertEqual(readiness()["2026-10"], "Đã đủ")
        self.act("14", "report_send", "vp", "2026-11-06", id=2)
        self.act("14", "report_decide", "deputy", "2026-11-06", id=2, quyet_dinh="Đã duyệt")
        context = {"report_period":"2026-10", "report_department":"Giáo vụ", "report_form":"Định kỳ",
                   "report_status":"Đã duyệt"}
        _, _, data = self.app.export("14", "deputy", context, "school", "csv")
        rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
        self.assertEqual([(r["Mã hồ sơ"], r["Giá trị lúc gửi"]) for r in rows], [("BC01", "1")])
        self.app.export("14", "deputy", {**context, "report_version":"4"}, "school", "xlsx")
        with self.assertRaises(NotFound):
            self.app.export("14", "deputy", {**context, "report_version":"4", "report_form":"Đột xuất"}, "school", "csv")
        movement = self.act("05", "placement", "vp", "2026-11-07", tre=1, lop=1, loai="Chuyển lớp",
                            tu_ngay="2026-10-30", ly_do="Điều chỉnh hồi tố")
        self.act("05", "placement_decide", "bgh", "2026-11-07", id=movement["id"], quyet_dinh="Đã duyệt")
        self.assertEqual(readiness()["2026-10"], "Chưa đủ")
        self.assertEqual(self.panel("14", "bgh", "school")[0]["gia_tri"], 1)


class ExportFromScreens(AppTestCase):
    def test_filtered_exports_for_fees_debts_and_teacher_scope(self):
        def export_rows(screen, role, panel, **context):
            _, _, data = self.app.export(screen, role, context, panel, "csv")
            return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))

        fees = export_rows("02", "kt", "fees")
        self.assertTrue(fees)
        self.assertEqual({row["loai"] for row in fees}, {"Biểu phí"})
        self.assertEqual(export_rows("02", "kt", "fees", facet="loai", value="Biểu phí"), fees)
        catalog = export_rows("02", "bgh", "catalog", view="catalog", table_status="Đang áp dụng")
        self.assertTrue(catalog)
        self.assertNotIn("Biểu phí", {row["loai"] for row in catalog})
        self.assertEqual(export_rows("13", "kt", "debts", view="table", period="2099-12"), [])
        self.assertEqual(export_rows("04", "vp", "children", q="khong_co_ma_nay"), [])
        self.app.export("09", "gv", {"date":"2026-10-12", "time":"09:00", "group":"1"}, "period", "xlsx")
        with self.assertRaises(PermissionDenied):
            self.app.export("08", "gv", {"date":"2026-10-12", "time":"09:00", "group":"1"}, "roster", "xlsx")

    def test_queue_export_uses_same_authorized_counts_as_hub(self):
        context = {"date":"2026-10-20"}
        for role in ("bgh", "gv"):
            name, _, data = self.app.export_inbox(role, context, "csv")
            self.assertEqual(name, "hang-doi.csv")
            rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
            expected = self.app.inbox(role, context)
            self.assertEqual(sum(int(row["Số hồ sơ"]) for row in rows), expected["total"])
            self.assertEqual([row["Hàng đợi"] for row in rows], [item["label"] for item in expected["items"]])

    def test_export_matches_localized_search(self):
        for query in ("hoc phi", "3.700.000", "01/10/2026"):
            with self.subTest(query=query):
                _, _, payload = self.app.export("13", "kt", {"date": "2026-10-12", "q": query}, "debts", "csv")
                records = list(csv.DictReader(io.StringIO(payload.decode("utf-8-sig"))))
                self.assertTrue(records)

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
        status, body = self.request("GET", "/api/metrics")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(json.loads(body)["client_errors"], 1)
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

    def test_role_checks_apply_to_action_export_import_and_identity_routes(self):
        cases = (
            ("POST", "/api/screens/01/actions/password", "deputy"),
            ("GET", "/api/screens/13/export?panel=debts&format=csv", "gv"),
            ("GET", "/api/screens/04/imports/intakes/template", "gv"),
            ("GET", "/api/screens/08/pickup/1/cccd", "vp"),
        )
        for method, path, role in cases:
            with self.subTest(path=path, role=role):
                status, _ = self.request(method, path, b"{}" if method == "POST" else None,
                                         {"X-Demo-Role": role, "Content-Type": "application/json"})
                self.assertEqual(status, 403)


class SeedVolume(AppTestCase):
    def test_verified_backup_and_restore(self):
        import sqlite3
        from contextlib import closing
        from database.copy_verified import copy_verified

        backup = self.db_path.with_name("backup.db")
        restored = self.db_path.with_name("restored.db")
        copy_verified(self.db_path, backup)
        with self.assertRaises(FileExistsError):
            copy_verified(self.db_path, backup)
        copy_verified(backup, restored)
        with closing(sqlite3.connect(restored)) as db:
            for table in ("TAI_KHOAN", "TRE", "PHIEU_THU", "CHUYEN_CAN_NGAY"):
                query = f"SELECT count(*) FROM {table}"
                self.assertEqual(db.execute(query).fetchone()[0], self.scalar(query))

    def test_seed_meets_checklist_volume(self):
        from contextlib import closing
        import sqlite3
        with closing(sqlite3.connect(self.db_path)) as db:
            tables = [row[0] for row in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")]
            counts = {table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in tables}
            months = db.execute("""SELECT count(DISTINCT substr(y.tu_ngay,1,7))
                                   FROM KY_THU y JOIN BANG_PHAI_THU b ON b.ky=y.id
                                   JOIN KHOAN_PHAI_THU k ON k.bang=b.id""").fetchone()[0]
            roles = db.execute("SELECT count(DISTINCT vai_tro_co_ban) FROM TAI_KHOAN").fetchone()[0]
        self.assertGreaterEqual(sum(counts.values()), 120)
        self.assertGreaterEqual(sum(1 for count in counts.values() if count), 11)
        self.assertGreaterEqual(counts["TAI_KHOAN"], 3)
        self.assertGreaterEqual(counts["CHUYEN_CAN_NGAY"], 1)
        self.assertGreaterEqual(months, 2)
        self.assertGreaterEqual(roles, 3)


if __name__ == "__main__":
    unittest.main()
