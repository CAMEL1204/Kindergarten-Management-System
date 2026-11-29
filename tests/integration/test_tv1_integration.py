"""TV1 - Test tích hợp: ma trận RBAC, đăng nhập bằng mật khẩu băm, rollback qua Observer, phạm vi giáo viên."""
import unittest
from contextlib import closing
from unittest.mock import patch

from tests.support import AppTestCase
from src.shared.errors import AppError, AuthenticationError, PermissionDenied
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
        self.app.screen_data("10", "td", {"date": "2026-10-12"})
        self.act("01", "revoke", "bgh", id=9)
        with self.assertRaises(PermissionDenied):
            self.app.screen_data("10", "td", {"date": "2026-10-12"})

    def test_locked_account_loses_access(self):
        self.act("01", "account_state", "bgh", id=6, trang_thai="Khóa", ly_do="Nghỉ việc")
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
