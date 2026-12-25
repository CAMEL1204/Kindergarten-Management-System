"""TV1 - Đăng nhập, đổi mật khẩu, quên mật khẩu bằng OTP giả lập và tài khoản demo theo vai."""
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from src.shared.errors import AppError, AuthenticationError, BusinessRuleViolation, ValidationError
from tests.support import ROOT, AppTestCase

PASSWORD = "Kms-UAT-2026"


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class ChangePassword(AppTestCase):
    def test_change_requires_session_and_current_password(self):
        with self.assertRaises(AuthenticationError):
            self.app.change_password(None, PASSWORD, "Mat-khau-moi-1")
        token = self.app.login("gv.an", PASSWORD)["token"]
        cases = (("sai-mat-khau", "Mat-khau-moi-1", "mat_khau_hien_tai"), (PASSWORD, PASSWORD, "mat_khau_moi"),
                 (PASSWORD, "ngan", None))
        for current, new, field in cases:
            with self.subTest(new=new), self.assertRaises(ValidationError) as error:
                self.app.change_password(token, current, new)
            self.assertEqual(error.exception.field, field)
        result = self.app.change_password(token, PASSWORD, "Mat-khau-moi-1")
        with self.assertRaises(AuthenticationError):
            self.app.demo(token)  # phiên cũ đã đóng
        self.assertEqual(self.app.demo(result["token"])["username"], "gv.an")
        with self.assertRaises(AuthenticationError):
            self.app.login("gv.an", PASSWORD)
        self.assertTrue(self.app.login("gv.an", "Mat-khau-moi-1")["token"])


class ForgotPassword(AppTestCase):
    def setUp(self):
        super().setUp()
        self.clock = FakeClock()
        self.app.codes.clock = self.clock

    def code(self, identifier="gv.an@demo.mamnon.test"):
        """Mã chỉ có trong nhật ký máy chủ, không có trong câu trả lời."""
        with self.assertLogs("kms.auth", "INFO") as log:
            result = self.app.request_password_reset(identifier)
        code = log.records[-1].args[-1]
        self.assertNotIn(code, str(result))
        return code

    def test_correct_code_resets_once(self):
        code = self.code("  GV.AN@demo.mamnon.TEST ")
        self.assertEqual(len(code), 6)
        self.assertEqual(self.app.reset_password("0901 000 001", code, "Quen-mat-khau-1")["ten_dang_nhap"], "gv.an")
        self.assertTrue(self.app.login("gv.an", "Quen-mat-khau-1"))
        with self.assertRaises(BusinessRuleViolation) as used:
            self.app.reset_password("0901000001", code, "Quen-mat-khau-2")
        self.assertIn("Chưa có mã OTP", str(used.exception))

    def test_wrong_code_counts_attempts_until_locked_out(self):
        code = self.code()
        wrong = "000000" if code != "000000" else "111111"
        for left in (4, 3, 2, 1):
            with self.assertRaises(ValidationError) as error:
                self.app.reset_password("gv.an@demo.mamnon.test", wrong, "Quen-mat-khau-1")
            self.assertIn(f"Còn {left} lần thử", str(error.exception))
        with self.assertRaises(ValidationError) as last:
            self.app.reset_password("gv.an@demo.mamnon.test", wrong, "Quen-mat-khau-1")
        self.assertIn("hết lượt thử", str(last.exception))
        with self.assertRaises(BusinessRuleViolation):
            self.app.reset_password("gv.an@demo.mamnon.test", code, "Quen-mat-khau-1")

    def test_expiry_boundary(self):
        code = self.code()
        self.clock.now += 5 * 60 - 1
        self.app.reset_password("gv.an@demo.mamnon.test", code, "Quen-mat-khau-1")
        code = self.code()
        self.clock.now += 5 * 60
        with self.assertRaises(BusinessRuleViolation) as error:
            self.app.reset_password("gv.an@demo.mamnon.test", code, "Quen-mat-khau-2")
        self.assertIn("hết hạn", str(error.exception))

    def test_new_code_invalidates_previous(self):
        first = self.code()
        second = self.code()
        if first != second:
            with self.assertRaises(ValidationError):
                self.app.reset_password("gv.an@demo.mamnon.test", first, "Quen-mat-khau-1")
        self.app.reset_password("gv.an@demo.mamnon.test", second, "Quen-mat-khau-1")

    def test_short_new_password_keeps_code(self):
        code = self.code()
        with self.assertRaises(ValidationError):
            self.app.reset_password("gv.an@demo.mamnon.test", code, "ngan")
        self.app.reset_password("gv.an@demo.mamnon.test", code, "Quen-mat-khau-1")

    def test_unknown_locked_or_malformed_contact(self):
        unknown = self.app.request_password_reset("khong.co@demo.mamnon.test")
        self.assertNotIn("otp_demo", unknown)
        self.assertEqual(unknown["message"], self.app.request_password_reset("gv.an@demo.mamnon.test")["message"])
        self.act("01", "account_state", "bgh", id=1, trang_thai="Khóa", ly_do="Nghỉ việc")
        self.assertNotIn("otp_demo", self.app.request_password_reset("gv.an@demo.mamnon.test"))
        for value in ("", "abc", "12345", "a@b"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                self.app.request_password_reset(value)

    def test_principal_reset_at_mh01_drops_pending_code(self):
        code = self.code()
        self.act("01", "password", "bgh", id=1, password="Hieu-truong-dat")
        with self.assertRaises(BusinessRuleViolation):
            self.app.reset_password("gv.an@demo.mamnon.test", code, "Quen-mat-khau-1")
        self.assertTrue(self.app.login("gv.an", "Hieu-truong-dat"))


class HiddenDemoCode(AppTestCase):
    settings_overrides = {"demo": {"show_demo_otp": False}}

    def test_code_is_not_returned(self):
        with self.assertNoLogs("kms.auth", "INFO"):
            result = self.app.request_password_reset("gv.an@demo.mamnon.test")
        self.assertNotIn("otp_demo", result)
        self.assertEqual(result["han_phut"], 5)


class DemoAccounts(AppTestCase):
    def db(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return closing(connection)

    def test_every_role_has_unique_contacts_and_rerun_keeps_changed_password(self):
        with self.db() as db:
            rows = db.execute("""SELECT t.vai_tro_co_ban,n.email,n.sdt FROM TAI_KHOAN t
                                 JOIN NHAN_SU n ON n.id=t.nhanSu""").fetchall()
        self.assertEqual(sorted(row[0] for row in rows), sorted(["bgh", "deputy", "vp", "gv", "gv2", "gv3", "kt", "bep"]))
        self.assertEqual(len({row[1] for row in rows}), len(rows))
        self.assertEqual(len({row[2] for row in rows}), len(rows))
        token = self.app.login("kt.minh", PASSWORD)["token"]
        self.app.change_password(token, PASSWORD, "Ke-toan-moi-1")
        with self.db() as db, db:
            db.execute("UPDATE TAI_KHOAN SET mat_khau_bam='!chua-dat' WHERE ten_dang_nhap='bep.thu'")
            db.execute("UPDATE NHAN_SU SET email=NULL,sdt=NULL WHERE id=6")
        self.app.prepare()
        self.app.prepare()
        self.assertEqual(self.scalar("SELECT count(*) FROM TAI_KHOAN"), 8)
        self.assertTrue(self.app.login("kt.minh", "Ke-toan-moi-1"))
        self.assertTrue(self.app.login("bep.thu", PASSWORD))
        self.assertEqual(self.scalar("SELECT email FROM NHAN_SU WHERE id=6"), "bep.thu@demo.mamnon.test")
        with tempfile.TemporaryDirectory() as folder:
            target = self.app.write_demo_logins(Path(folder) / "logins.md")
            text = target.read_text(encoding="utf-8")
        self.assertIn("| Kế toán | kt.minh |", text)
        self.assertIn("Đã đổi", text)
        self.assertIn("vp.ngoc@demo.mamnon.test", text)
        self.assertNotIn("scrypt$", text)

    def test_login_file_path_is_git_ignored(self):
        relative = self.app.settings.demo.login_file.relative_to(ROOT).as_posix()
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("/" + relative, ignored)


class Inbox(AppTestCase):
    def test_pending_items_follow_role_and_scope(self):
        principal = self.app.inbox("bgh", {"date": "2026-10-20"})
        waivers = [item for item in principal["items"] if item["tab"] == "waivers"]
        self.assertEqual(waivers[0]["count"], 1)
        self.assertEqual(self.app.inbox("gv", {"date": "2026-10-20"})["total"], 0)
        self.act("05", "opening", "vp", "2026-10-20", ma="ML-X", ma_lop="Lá X", nam_hoc="2027-2028",
                 nhom_tuoi="5-6 tuổi", chi_tieu=30, ngay_hieu_luc="2027-08-02", lopNguon=2)
        self.act("05", "opening_submit", "vp", "2026-10-20", id=1)
        tabs = {item["tab"]: item["count"] for item in self.app.inbox("bgh", {"date": "2026-10-20"})["items"]}
        self.assertEqual((tabs["openings"], tabs["plans"]), (1, 1))
        with self.assertRaises(AppError):
            self.app.inbox("bgh", [])
