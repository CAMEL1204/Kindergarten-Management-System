"""TV1 - Unit test F1.0: mật khẩu băm, đăng nhập, phiên, tài khoản, quyền, danh mục, cấu hình."""
import unittest
from unittest.mock import Mock, create_autospec

from tests.unit.fakes import make_actor
from src.shared.contracts import StaffDirectory, WorkStatus
from src.shared.errors import AuthenticationError, BusinessRuleViolation, PermissionDenied, ValidationError
from src.tv1.domain.accounts import Account, PasswordHasher, PermissionGrant
from src.tv1.domain.catalog import CatalogPolicy, ClassTerm, OperatingConfig, ReportKind, WaiverRequest
from src.tv1.services.accounts import AuthService, SessionStore
from src.tv1.services.catalog import CatalogService

FAST = PasswordHasher(min_length=8, n=1024)
TIMES = {"don_tu": "07:00", "don_den": "08:30", "tra_tu": "16:00", "tra_den": "17:30", "ban_giao": "08:45",
         "khoa_ngay": "09:00", "chot_sang": "08:30", "chot_trua": "09:30", "chot_xe": "14:00"}
APPROVED_KIND = {"loai": "Loại miễn giảm", "trang_thai": "Đã duyệt"}


def working(status="Đang làm"):
    staffing = create_autospec(StaffDirectory, instance=True)
    staffing.work_status.return_value = WorkStatus(status)
    return staffing


class Passwords(unittest.TestCase):
    def test_length_boundary_and_round_trip(self):
        with self.assertRaises(ValidationError):
            FAST.hash("1234567")
        stored = FAST.hash("12345678")
        self.assertTrue(stored.startswith("scrypt$"))
        self.assertNotIn("12345678", stored)
        self.assertTrue(FAST.verify("12345678", stored))
        self.assertFalse(FAST.verify("12345679", stored))

    def test_same_password_gets_different_salt(self):
        self.assertNotEqual(FAST.hash("matkhau-demo"), FAST.hash("matkhau-demo"))

    def test_unset_or_malformed_hash_never_verifies(self):
        for stored in ("!chua-dat", "", "scrypt$zz$11", "md5$00$00", "scrypt$00", None):
            with self.subTest(stored=stored):
                self.assertFalse(FAST.verify("12345678", stored))
        self.assertFalse(FAST.verify(None, FAST.hash("12345678")))

    def test_bad_parameters(self):
        for kwargs in ({"min_length": 0}, {"n": 1000}, {"n": 1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                PasswordHasher(**kwargs)
        smallest = PasswordHasher(min_length=1, n=2)
        self.assertTrue(smallest.verify("a", smallest.hash("a")))


class Sessions(unittest.TestCase):
    def test_expiry_boundary(self):
        clock = Mock(return_value=1000.0)
        store = SessionStore(minutes=1, clock=clock)
        token = store.open(7)
        clock.return_value = 1059.9
        self.assertEqual(store.account_for(token), 7)
        clock.return_value = 1060.0
        with self.assertRaises(AuthenticationError):
            store.account_for(token)
        with self.assertRaises(AuthenticationError):
            store.account_for("khong-co")
        store.close("khong-co")

    def test_login_same_message_for_user_and_password_errors(self):
        repo = Mock()
        repo.by_username.return_value = {"id": 7, "nhanSu": 7, "ten_dang_nhap": "vp.ngoc", "trang_thai": "Hoạt động",
                                         "mat_khau_bam": FAST.hash("dung-mat-khau")}
        auth = AuthService(repo, FAST, SessionStore(5), working(), "2026-10-12")
        self.assertEqual(auth.login(" vp.ngoc ", "dung-mat-khau")["account"], 7)
        with self.assertRaises(AuthenticationError) as wrong:
            auth.login("vp.ngoc", "sai-mat-khau")
        repo.by_username.return_value = None
        with self.assertRaises(AuthenticationError) as missing:
            auth.login("khong.co", "dung-mat-khau")
        self.assertEqual(str(wrong.exception), str(missing.exception))
        with self.assertRaises(ValidationError):
            auth.login(None, "x")

    def test_locked_account_cannot_log_in(self):
        repo = Mock()
        repo.by_username.return_value = {"id": 7, "ten_dang_nhap": "vp", "trang_thai": "Khóa",
                                         "mat_khau_bam": FAST.hash("dung-mat-khau")}
        with self.assertRaises(AuthenticationError):
            AuthService(repo, FAST, SessionStore(5), working(), "2026-10-12").login("vp", "dung-mat-khau")

    def test_staff_on_leave_cannot_log_in(self):
        repo = Mock()
        repo.by_username.return_value = {"id": 7, "nhanSu": 9, "ten_dang_nhap": "vp", "trang_thai": "Hoạt động",
                                         "mat_khau_bam": FAST.hash("dung-mat-khau")}
        for status, allowed in (("Đang làm", True), (None, True), ("Tạm nghỉ", False), ("Nghỉ", False)):
            staffing = working(status)
            auth = AuthService(repo, FAST, SessionStore(5), staffing, "2026-10-12")
            with self.subTest(status=status):
                if allowed:
                    self.assertEqual(auth.login("vp", "dung-mat-khau")["account"], 7)
                else:
                    with self.assertRaises(AuthenticationError):
                        auth.login("vp", "dung-mat-khau")
                staffing.work_status.assert_called_with(9, "2026-10-12")


class AccountsAndGrants(unittest.TestCase):
    def test_account_state_transitions(self):
        account = Account(6, "bep", "Hoạt động")
        self.assertEqual(account.change_status(2, "Khóa"), "Khóa")
        self.assertEqual(account.change_status(2, "Hoạt động"), "Mở")
        with self.assertRaises(BusinessRuleViolation):
            account.change_status(2, "Hoạt động")
        with self.assertRaises(BusinessRuleViolation):
            Account(2, "bgh", "Hoạt động").change_status(2, "Khóa")
        with self.assertRaises(ValidationError):
            Account(6, "bep", "Treo")

    def test_grant_window(self):
        whole_day = PermissionGrant("TRUC_NV08", 1, "A", "2026-10-12", None, "2026-10-12")
        self.assertEqual((whole_day.starts, whole_day.ends, whole_day.scope), ("2026-10-12 00:00", "2026-10-13", "A"))
        timed = PermissionGrant("TRUC_NV08", 1, "A", "2026-10-12", "07:00", "2026-10-12", "07:01")
        self.assertEqual(timed.ends, "2026-10-12 07:01")
        school = PermissionGrant("DUYET_THUC_DON", None, None, "2026-10-12")
        self.assertEqual((school.scope, school.ends), ("Toàn trường", None))

    def test_grant_invalid_windows(self):
        with self.assertRaises(BusinessRuleViolation):
            PermissionGrant("TRUC_NV08", None, None, "2026-10-12")
        with self.assertRaises(BusinessRuleViolation):
            PermissionGrant("TRUC_NV08", 1, "A", "2026-10-12", end_time="10:00")
        with self.assertRaises(ValidationError):
            PermissionGrant("TRUC_NV08", 1, "A", "2026-10-12", "07:00", "2026-10-12", "07:00")
        with self.assertRaises(ValidationError):
            PermissionGrant("TRUC_NV08", 1, "A", "2026-10-12", None, "2026-10-11")
        with self.assertRaises(BusinessRuleViolation):
            PermissionGrant.ensure_not_revoked("2026-10-12 08:00")


class CatalogRules(unittest.TestCase):
    def test_who_may_create_catalog_entries(self):
        CatalogPolicy.ensure_can_create(True, "bgh", "Lịch nghỉ")
        CatalogPolicy.ensure_can_create(False, "kt", "Biểu phí")
        for role, kind in (("kt", "Lịch nghỉ"), ("vp", "Biểu phí")):
            with self.subTest(role=role, kind=kind), self.assertRaises(PermissionDenied):
                CatalogPolicy.ensure_can_create(False, role, kind)

    def test_class_target_cap(self):
        self.assertEqual(ClassTerm(35, 35).target, 35)
        self.assertEqual(ClassTerm(0, 35).target, 0)
        for target in (36, -1):
            with self.subTest(target=target), self.assertRaises(BusinessRuleViolation):
                ClassTerm(target, 35)

    def test_waiver_amount_or_percent(self):
        self.assertEqual(WaiverRequest(APPROVED_KIND, None, 100, "2026-10").percent, 100)
        self.assertEqual(WaiverRequest(APPROVED_KIND, None, 1, "2026-12", "2026-12").end_month, "2027-01")
        self.assertIsNone(WaiverRequest(APPROVED_KIND, 300_000, None, "2026-10").end_month)
        for amount, percent in ((None, None), (1, 50), (None, 101), (None, 0)):
            with self.subTest(amount=amount, percent=percent), self.assertRaises(ValidationError):
                WaiverRequest(APPROVED_KIND, amount, percent, "2026-10")
        with self.assertRaises(ValidationError):
            WaiverRequest(APPROVED_KIND, None, 50, "2026-10", "2026-09")
        with self.assertRaises(BusinessRuleViolation):
            WaiverRequest({"loai": "Biểu phí", "trang_thai": "Đã duyệt"}, None, 50, "2026-10")
        with self.assertRaises(BusinessRuleViolation):
            WaiverRequest({"loai": "Loại miễn giảm", "trang_thai": "Nháp"}, None, 50, "2026-10")

    def test_operating_config_time_order(self):
        OperatingConfig(TIMES)
        OperatingConfig(dict(TIMES, ban_giao="09:00"))  # bàn giao trùng mốc khóa vẫn hợp lệ
        for change in ({"chot_xe": "09:30"}, {"don_den": "07:00"}, {"khoa_ngay": "08:40"}, {"tra_den": "16:00"}):
            with self.subTest(change=change), self.assertRaises(BusinessRuleViolation):
                OperatingConfig(dict(TIMES, **change))

    def test_operating_config_equal_marks(self):
        """Hai mốc trùng nhau: hợp lệ, trừ đón, trả và chốt trưa - chốt xế phải cách nhau."""
        for change in ({"chot_sang": "07:00"}, {"chot_sang": "08:45"}, {"chot_trua": "09:00"}, {"chot_xe": "17:30"},
                       {"don_den": "08:45"}):
            with self.subTest(change=change):
                OperatingConfig(dict(TIMES, **change))
        for change in ({"chot_sang": "06:59"}, {"chot_sang": "08:46"}, {"chot_trua": "08:59"}, {"chot_xe": "17:31"},
                       {"don_den": "08:46"}, {"chot_trua": "14:00"}):
            with self.subTest(change=change), self.assertRaises(BusinessRuleViolation):
                OperatingConfig(dict(TIMES, **change))

    def test_report_kind_must_cover_the_first_day_of_its_period(self):
        kind = {"chi_tieu": "SS", "bo_phan": "Giáo vụ", "pham_vi": "Toàn trường", "ky": "2026-11", "han_gui": "2026-12-05"}
        for start, end in (("2026-11-01", None), ("2026-11-01", "2026-11-01"), ("2026-10-31", "2026-11-30")):
            with self.subTest(start=start, end=end):
                ReportKind.ensure_complete(dict(kind, tu_ngay=start, den_ngay=end))
        for start, end in (("2026-11-02", None), ("2026-10-01", "2026-10-31")):
            with self.subTest(start=start, end=end), self.assertRaises(ValidationError):
                ReportKind.ensure_complete(dict(kind, tu_ngay=start, den_ngay=end))

    def test_config_revision_sequence(self):
        self.assertEqual(OperatingConfig.next_revision("2026-12-01", None), (1, False))
        last = {"tu_ngay": "2026-09-01", "den_ngay": None, "phien": 1}
        self.assertEqual(OperatingConfig.next_revision("2026-12-01", last), (2, True))
        self.assertEqual(OperatingConfig.next_revision("2026-12-01", dict(last, den_ngay="2026-11-01")), (2, False))
        with self.assertRaises(BusinessRuleViolation):
            OperatingConfig.next_revision("2026-09-01", last)

    def test_catalog_service_with_mock_repository(self):
        repo = Mock()
        repo.next_revision.return_value = 3
        repo.add_entry.return_value = 40
        service = CatalogService(repo, 35, Mock(), Mock(), Mock())
        service.create_entry(make_actor("kt"), {"loai": "Biểu phí", "ma": "HP", "gia_tri": "3800000",
                                                "tu_ngay": "2026-12-01", "den_ngay": "2026-12-31"})
        self.assertEqual(repo.add_entry.call_args.kwargs["den_ngay"], "2027-01-01")
        self.assertEqual(repo.add_entry.call_args.kwargs["phien"], 3)
        repo.entry.return_value = {"id": 40, "loai": "Biểu phí", "trang_thai": "Đã duyệt"}
        with self.assertRaises(BusinessRuleViolation):
            service.submit_entry(make_actor("kt"), {"id": 40})
        repo.waiver.return_value = {"id": 5, "nguoi_lap": 5, "trang_thai": "Chờ duyệt"}
        service.decide_waiver(make_actor("bgh"), {"id": 5, "quyet_dinh": "Từ chối"})  # không bắt buộc lý do
        repo.decide_waiver.assert_called_once_with(5, "Từ chối", 2, "2026-10-12 16:15")


if __name__ == "__main__":
    unittest.main()
