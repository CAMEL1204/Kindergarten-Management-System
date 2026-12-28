"""TV1 - Test tích hợp: ma trận RBAC, đăng nhập bằng mật khẩu băm, rollback qua Observer, phạm vi giáo viên."""
import unittest
from contextlib import closing
from unittest.mock import patch

from tests.support import AppTestCase
from src.shared.errors import AppError, AuthenticationError, BusinessRuleViolation, PermissionDenied
from src.shared.security import ROLES, SCREENS, screen_roles
from src.tv2.data.scheduling import ScheduleRepository


class RbacMatrix(AppTestCase):
    def test_every_role_on_every_screen(self):
        """Vai trò ngoài danh sách màn hình nhận 403; vai trò trong danh sách mở được (13 vai trò x 14 màn hình)."""
        for screen in SCREENS:
            for role in ROLES:
                with self.subTest(screen=screen, role=role):
                    if role in screen_roles(screen):
                        self.assertEqual(self.app.screen_data(screen, role, {"date": "2026-10-12"})["screen"], screen)
                    else:
                        with self.assertRaises(PermissionDenied):
                            self.app.screen_data(screen, role, {"date": "2026-10-12"})

    def test_action_role_and_class_scope(self):
        with self.assertRaises(PermissionDenied):
            self.act("13", "receipt", "vp", tre=1, so_bien_lai="X", so_tien=1, phuong_thuc="Tiền mặt")
        with self.assertRaises(PermissionDenied):  # giáo viên An không dạy lớp B
            self.act("09", "lock", "gv", "2026-10-14", hour="09:05", lop=2)
        with self.assertRaises(PermissionDenied):  # kế toán mở được MH-02 nhưng không lập lịch nghỉ
            self.act("02", "catalog", "kt", loai="Lịch nghỉ", ma="L9", gia_tri="Nghỉ", tu_ngay="2026-12-24")

    def test_revoked_grant_disables_granted_role(self):
        context = {"date": "2026-10-12", "time": "16:15"}
        token = self.app.sessions.open(8)
        self.assertIn("td", self.app.demo(token, context)["roles"])
        self.app.screen_data("10", "td", context)
        self.act("01", "revoke", "bgh", id=9)
        self.assertNotIn("td", self.app.demo(token, context)["roles"])
        self.assertNotIn("td", self.app.demo(context=context)["roles"])
        with self.assertRaises(PermissionDenied):
            self.app.screen_data("10", "td", context)
        with self.assertRaises(PermissionDenied):
            self.app.inbox("td", context)

    def test_menu_approval_requires_school_wide_grant(self):
        context = {"date": "2026-10-12", "time": "16:15"}
        token = self.app.sessions.open(8)
        with self.assertRaises(BusinessRuleViolation):
            self.act("01", "grant", "bgh", taiKhoan=8, quyen=7, lop=1, vai_tro="Duyệt thực đơn", tu_ngay="2026-10-12")
        # Dữ liệu cũ có thể chứa một quyền duyệt thực đơn theo lớp.
        with self.app.database.transaction() as sql:
            sql.update("CAP_QUYEN", 9, lop=1, pham_vi="A")
        self.assertEqual(set(self.app.demo(token, context)["roles"]), {"deputy"})
        with self.assertRaises(PermissionDenied):
            self.app.run_action("10", "menu_decide", "td", context, {"id": 1, "quyet_dinh": "Đã duyệt"})

    def test_granted_role_is_visible_only_during_its_time_window(self):
        token = self.app.sessions.open(7)
        with self.app.database.transaction() as sql:
            sql.update("CAP_QUYEN", 6, tu_luc="2026-10-12 16:00", den_luc="2026-10-12 16:30")
        for time, visible in (("15:59", False), ("16:00", True), ("16:29", True), ("16:30", False)):
            context = {"date": "2026-10-12", "time": time}
            with self.subTest(time=time):
                self.assertEqual("nh" in self.app.demo(context=context)["roles"], visible)
                self.assertEqual("nh" in self.app.demo(token, context)["roles"], visible)

    def test_locked_account_loses_access(self):
        self.act("01", "account_state", "bgh", id=6, trang_thai="Khóa", ly_do="Nghỉ việc")
        self.assertNotIn("bep", self.app.demo()["roles"])
        with self.assertRaises(PermissionDenied):
            self.app.screen_data("11", "bep", {"date": "2026-10-12"})


class PasswordLogin(AppTestCase):
    def test_login_with_hashed_password_and_session_role(self):
        self.act("01", "password", "bgh", id=7, password="vanphong-2026")
        stored = self.scalar("SELECT mat_khau_bam FROM TAI_KHOAN WHERE id=7")
        self.assertTrue(stored.startswith("scrypt$"))
        self.assertNotIn("vanphong-2026", stored)
        session = self.app.login("vp.ngoc", "vanphong-2026")
        self.assertEqual(self.app.screen_data("05", "vp", {"date": "2026-10-12"}, session["token"])["actor"], "vp")
        self.assertEqual(self.app.screen_data("08", "nh", {"date": "2026-10-12"}, session["token"])["actor"], "nh")
        with self.assertRaises(PermissionDenied):  # vai trò của tài khoản khác
            self.app.screen_data("13", "kt", {"date": "2026-10-12"}, session["token"])
        self.app.logout(session["token"])
        with self.assertRaises(AuthenticationError):
            self.app.screen_data("05", "vp", {"date": "2026-10-12"}, session["token"])

    def test_wrong_or_unset_password(self):
        with self.assertRaises(AuthenticationError):
            self.app.login("vp.ngoc", "!chua-dat")
        self.act("01", "password", "bgh", id=7, password="vanphong-2026")
        with self.assertRaises(AuthenticationError):
            self.app.login("vp.ngoc", "vanphong-2025")
        with self.assertRaises(AppError):
            self.act("01", "password", "bgh", id=7, password="1234567")


class LoginRequired(AppTestCase):
    settings_overrides = {"demo": {"allow_role_header": False}}

    def test_role_header_alone_is_refused(self):
        with self.assertRaises(AuthenticationError):
            self.app.screen_data("05", "vp", {"date": "2026-10-12"})


class ObserverRollback(AppTestCase):
    def test_placement_decision_rolls_back_when_report_listener_fails(self):
        """TV1 duyệt xếp lớp, sự kiện D3 tới bên nhận báo cáo của TV2; bên nhận lỗi thì quyết định bị hoàn tác."""
        movement = self.act("05", "placement", "vp", "2026-11-05", tre=1, lop=1, loai="Chuyển lớp",
                            tu_ngay="2026-10-30", ly_do="Hồi tố")["id"]
        ends = self.scalar("SELECT group_concat(coalesce(den_ngay,'-')) FROM LICH_SU_XEP_LOP WHERE tre=1")
        with patch("src.tv2.services.reports.ReportFreshness.refresh", side_effect=RuntimeError("lỗi tiêm")):
            with self.assertRaises(RuntimeError):
                self.act("05", "placement_decide", "bgh", "2026-11-05", id=movement, quyet_dinh="Đã duyệt")
        self.assertEqual(self.scalar("SELECT quyet_dinh FROM LICH_SU_XEP_LOP WHERE id=?", movement), "Chờ duyệt")
        self.assertEqual(self.scalar("SELECT group_concat(coalesce(den_ngay,'-')) FROM LICH_SU_XEP_LOP WHERE tre=1"), ends)

    def test_attendance_adjustment_marks_approved_report_version_stale(self):
        """Duyệt điều chỉnh chuyên cần (TV1) phải phát sự kiện D4 để cột trang_thai của PHIEN_BAN_BAO_CAO (TV2) chuyển Cần cập nhật."""
        self.act("09", "lock", "gv", "2026-10-14", hour="09:05", lop=1)
        draft = self.act("14", "report", "gv", "2026-11-06", ma_su_viec="SV-CC-ADJ", su_viec="Kiểm tra sự kiện",
                         hinh_thuc="Đột xuất", loai="CC", ky="2026-10", pham_vi="A")
        self.act("14", "report_send", "gv", "2026-11-06", id=draft["id"])
        self.act("14", "report_decide", "bgh", "2026-11-06", id=draft["id"], quyet_dinh="Đã duyệt")
        self.assertEqual(self.scalar("SELECT trang_thai FROM PHIEN_BAN_BAO_CAO WHERE id=?", draft["id"]), "Đã duyệt")
        self.act("08", "trip", "truc", "2026-10-14", hour="09:15", tre=1, loai="Đón", gio="09:10",
                 ly_do="Bổ sung lượt đón sau mốc khóa")
        adj_id = self.scalar("""SELECT d.id FROM DE_NGHI_DIEU_CHINH d JOIN CHUYEN_CAN_NGAY c ON c.id=d.chuyenCan
                                WHERE c.tre=1 AND c.ngay_hoc='2026-10-14' AND d.trang_thai='Chờ duyệt'""")
        self.assertIsNotNone(adj_id)
        self.assertEqual(self.scalar("SELECT trang_thai FROM PHIEN_BAN_BAO_CAO WHERE id=?", draft["id"]), "Đã duyệt")
        self.act("09", "attendance_decide", "bgh", "2026-10-14", hour="09:30", id=adj_id, quyet_dinh="Đã duyệt")
        self.assertEqual(self.scalar("SELECT trang_thai FROM PHIEN_BAN_BAO_CAO WHERE id=?", draft["id"]), "Cần cập nhật")


class TeachingScopeFromSeed(AppTestCase):
    def test_pa02_substitute_and_leave(self):
        """GV An chủ nhiệm B từ 15/10 (PA02); GV Hà nghỉ ngắn 16/10; GV Mai dạy thay lớp A."""
        with self.app.database.transaction(write=False) as sql:
            scope = ScheduleRepository(sql)
            self.assertTrue(scope.is_teaching(1, 2, "2026-10-15", "08:00"))
            self.assertFalse(scope.is_teaching(3, 1, "2026-10-16", "08:00"))
            self.assertTrue(scope.is_teaching(4, 1, "2026-10-16", "08:00"))
            self.assertFalse(scope.is_teaching(1, 1, "2026-10-12", "23:59"))


class ClassSizeCap(AppTestCase):
    def test_class_target_boundary_through_action(self):
        self.act("02", "class", "vp", ma="L35", nam_hoc="2026-2027", nhom_tuoi="Lá", chi_tieu=35, tu_ngay="2026-12-01")
        with self.assertRaises(AppError):
            self.act("02", "class", "vp", ma="L36", nam_hoc="2026-2027", nhom_tuoi="Lá", chi_tieu=36,
                     tu_ngay="2026-12-01")
        with closing(__import__("sqlite3").connect(self.db_path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM LOP WHERE ma='L36'").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
