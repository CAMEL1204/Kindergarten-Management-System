"""TV2 - GVCN vắng có thời hạn và quyền dạy thay hết hạn, đổi GVCN dài hạn, báo nghỉ theo kênh, chờ nhận hộ (MH-07, MH-08).

Dữ liệu mẫu: Hà (gv2) là GVCN lớp A từ 15/10/2026, nghỉ ngắn 16/10 (DN01); Mai (gv3) dạy thay lớp A đúng 16/10.
"""
import json
import threading
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

from src.shared.errors import BusinessRuleViolation, PermissionDenied, ValidationError
from tests.support import AppTestCase


class SubstituteScope(AppTestCase):
    def can_open_class_a(self, role, day):
        try:
            self.app.screen_data("08", role, {"date": day, "time": "08:00", "group": "1"})
        except PermissionDenied:
            return False
        return True

    def test_homeroom_kept_and_substitute_right_ends_with_the_leave(self):
        cases = (("gv2", "2026-10-15", True), ("gv2", "2026-10-16", False), ("gv2", "2026-10-17", True),
                 ("gv3", "2026-10-15", False), ("gv3", "2026-10-16", True), ("gv3", "2026-10-17", False))
        for role, day, expected in cases:
            with self.subTest(role=role, day=day):
                self.assertEqual(self.can_open_class_a(role, day), expected)
        with self.assertRaises(PermissionDenied):
            self.act("08", "trip", "gv3", "2026-10-17", hour="07:40", tre=1, loai="Đón", gio="07:40")
        # GVCN không đổi trong lúc vắng có thời hạn.
        rows = self.panel("08", "gv2", "my_scope", "2026-10-16")
        self.assertEqual([(row["lop"], row["vai_tro"], row["trang_thai"]) for row in rows],
                         [("A", "Chủ nhiệm", "Nghỉ phép")])

    def test_short_leave_limit_boundary(self):
        self.act("07", "leave", "gv2", "2026-10-20", tu_ngay="2026-10-26", den_ngay="2026-10-30", ly_do="Việc riêng")
        with self.assertRaises(BusinessRuleViolation):
            self.act("07", "leave", "gv2", "2026-10-20", tu_ngay="2026-10-26", den_ngay="2026-11-02", ly_do="Dài")


class LongTermHomeroomChange(AppTestCase):
    def test_change_needs_approval_and_records_handover(self):
        result = self.act("07", "homeroom_change", "vp", "2026-10-20", lop=1, giaoVien=4, tu_ngay="2026-11-02",
                          ly_do="GV Hà nghỉ việc")
        self.assertEqual(result["warning"], "")
        plan = self.panel("07", "bgh", "plans", "2026-10-20")[-1]
        self.assertEqual((plan["trang_thai"], plan["nguoi_ban_giao"], plan["ly_do"]),
                         ("Chờ duyệt", "Hà", "GV Hà nghỉ việc"))
        self.assertEqual(self.scalar("SELECT giaoVien FROM PHAN_CONG WHERE id=2"), 3)
        with self.assertRaises(PermissionDenied):
            self.act("07", "plan_decide", "vp", "2026-10-20", id=plan["id"], quyet_dinh="Đã duyệt")
        self.act("07", "plan_decide", "bgh", "2026-10-20", id=plan["id"], quyet_dinh="Đã duyệt")
        self.assertEqual(self.scalar("SELECT den_ngay FROM PHAN_CONG WHERE id=2"), "2026-11-02")
        self.assertEqual([row["lop"] for row in self.panel("08", "gv3", "my_scope", "2026-11-02")], ["A"])
        self.assertEqual(self.panel("08", "gv2", "my_scope", "2026-11-02"), [])

    def test_short_leave_hint_and_invalid_requests(self):
        hint = self.act("07", "homeroom_change", "vp", "2026-10-14", lop=1, giaoVien=4, tu_ngay="2026-10-16",
                        ly_do="Chưa rõ ngày trở lại", nguoiBanGiao=2)
        self.assertIn("dạy thay", hint["warning"])
        self.assertEqual(self.scalar("SELECT nguoi_ban_giao FROM PHUONG_AN_PHAN_CONG WHERE id=?", hint["id"]), 2)
        invalid = ((dict(giaoVien=3, tu_ngay="2026-11-02"), "trùng GVCN"),
                   (dict(giaoVien=4, tu_ngay="2026-10-19"), "từ ngày nghiệp vụ"),
                   (dict(giaoVien=4, tu_ngay="2026-10-15"), "Sai dòng"))
        for values, _ in invalid:
            with self.subTest(values=values), self.assertRaises(BusinessRuleViolation):
                self.act("07", "homeroom_change", "vp", "2026-10-20", lop=1, ly_do="x", **values)
        with self.assertRaises(BusinessRuleViolation):
            self.act("07", "homeroom_change", "vp", "2026-10-20", lop=3, giaoVien=4, tu_ngay="2026-11-02", ly_do="x")


class AbsenceAndPickup(AppTestCase):
    def test_absence_channels(self):
        for channel in ("Điện thoại", "Zalo", "Đơn phụ huynh"):
            day = {"Điện thoại": "2026-10-14", "Zalo": "2026-10-15", "Đơn phụ huynh": "2026-10-20"}[channel]
            role = "gv" if day == "2026-10-14" else "gv2"
            self.act("08", "absence", role, day, tre=2, tu_ngay=day, den_ngay=day, ly_do="Sốt", kenh=channel,
                     nguoi_bao="Mẹ")
        with self.assertRaises(ValidationError):
            self.act("08", "absence", "vp", "2026-10-21", tre=2, tu_ngay="2026-10-21", den_ngay="2026-10-21",
                     ly_do="x", kenh="Tin nhắn", nguoi_bao="Mẹ")
        rows = self.panel("08", "vp", "absences", "2026-10-20")
        self.assertEqual((rows[-1]["kenh"], rows[-1]["nguoi_bao"]), ("Đơn phụ huynh", "Mẹ"))

    def test_child_stays_arrived_while_pickup_request_waits(self):
        day = "2026-10-20"
        arrival = self.act("08", "trip", "gv", day, hour="07:40", tre=1, loai="Đón", gio="07:40")["id"]
        self.act("08", "pickup_request", "gv", day, hour="16:05", luotDon=arrival, ho_ten="Bác Tư", quan_he="Bác",
                 sdt="0900000099", cccd="DEMO99")
        roster = {row["id"]: row for row in self.panel("08", "gv", "roster", day, time="16:05")}
        self.assertEqual((roster[1]["trang_thai"], roster[1]["nhan_ho_cho"]), ("Đã đón", "Chờ xác minh"))
        with self.assertRaises(BusinessRuleViolation):
            self.act("08", "trip", "gv", day, hour="16:10", tre=1, loai="Trả", gio="16:10")


class PasswordAndInboxRoutes(AppTestCase):
    def setUp(self):
        super().setUp()
        from src.presentation.http_server import make_handler
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.app, quiet=True))
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, headers=None):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        data = response.read()
        connection.close()
        return response.status, data

    def post(self, path, body, headers=None):
        status, data = self.request("POST", path, json.dumps(body).encode(),
                                    {"Content-Type": "application/json", **(headers or {})})
        return status, json.loads(data)

    def test_routes(self):
        with self.assertLogs("kms.auth", "INFO") as log:
            status, body = self.post("/api/password/forgot", {"dinh_danh": "vp.ngoc@demo.mamnon.test"})
        code = log.records[-1].args[-1]
        self.assertEqual(status, 200)
        self.assertNotIn(code, json.dumps(body))
        status, reset = self.post("/api/password/reset", {"dinh_danh": "0901000007", "otp": code,
                                                          "mat_khau_moi": "Van-phong-moi-1"})
        self.assertEqual((status, reset["ten_dang_nhap"]), (200, "vp.ngoc"))
        status, login = self.post("/api/login", {"ten_dang_nhap": "vp.ngoc", "mat_khau": "Van-phong-moi-1"})
        self.assertEqual(status, 200)
        self.assertEqual(self.post("/api/password", {"mat_khau_hien_tai": "x", "mat_khau_moi": "y"})[0], 401)
        status, changed = self.post("/api/password", {"mat_khau_hien_tai": "Van-phong-moi-1",
                                                      "mat_khau_moi": "Van-phong-moi-2"},
                                    {"X-Session-Token": login["token"]})
        self.assertEqual(status, 200)
        from src.presentation.http_server import with_clock
        self.app.settings = with_clock(self.app.settings, "2026-10-20")
        status, data = self.request("GET", "/api/inbox", headers={"X-Demo-Role": "bgh"})
        self.assertEqual(status, 200)
        self.assertGreaterEqual(json.loads(data)["total"], 1)
        status, demo = self.request("GET", "/api/demo", headers={"X-Session-Token": changed["token"]})
        demo = json.loads(demo)
        self.assertEqual((demo["entries"]["vp"], demo["screens"]["09"]["menu"]), ("04", "Quản lý chuyên cần"))
