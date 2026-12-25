"""TV1 - Unit test quy tắc thuần: chuẩn hóa Email/SĐT, OTP, bản bàn giao theo mốc, hồ sơ mở lớp."""
import unittest

from src.shared.errors import BusinessRuleViolation, ValidationError
from src.tv1.domain.accounts import OneTimeCode, normalize_contact
from src.tv1.domain.attendance import HandoverSnapshot, handover_label
from src.tv1.domain.opening import ClassOpening
from src.tv1.services.accounts import OneTimeCodes

CONFIG = {"ban_giao": "08:30"}


class Contacts(unittest.TestCase):
    def test_normalized_forms(self):
        cases = {" GV.An@Demo.Mamnon.TEST ": "gv.an@demo.mamnon.test", "0901 000 001": "0901000001",
                 "+84901000001": "0901000001", "0901.000-001": "0901000001", "090100000": "090100000"}
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(normalize_contact(raw), expected)

    def test_rejected_forms(self):
        for raw in (None, "", "   ", "a@b", "12345678", "090100000123", "abc@", "1901000001"):
            with self.subTest(raw=raw), self.assertRaises(ValidationError):
                normalize_contact(raw)


class Codes(unittest.TestCase):
    def test_attempts_count_down_and_code_is_not_stored_plain(self):
        code = OneTimeCode(1, "123456", expires=10, attempts=2)
        self.assertNotIn(b"123456", code._digest)
        self.assertFalse(code.matches("000000"))
        self.assertEqual(code.attempts_left, 1)
        self.assertTrue(code.matches("123456"))
        self.assertFalse(code.expired(9.999))
        self.assertTrue(code.expired(10))

    def test_format_is_checked_before_lookup(self):
        codes = OneTimeCodes(minutes=5, max_attempts=5, digits=6, clock=lambda: 0)
        for bad in ("12345", "1234567", "12a456", "١٢٣٤٥٦", None):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                codes.verify(1, bad)
        with self.assertRaises(BusinessRuleViolation):
            codes.verify(1, "123456")  # chưa có mã
        self.assertEqual(len(codes.issue(1)), 6)


class Handover(unittest.TestCase):
    def test_due_and_late_boundaries(self):
        snapshot = HandoverSnapshot("2026-10-14", CONFIG)
        self.assertFalse(snapshot.due("2026-10-14 08:29"))
        self.assertTrue(snapshot.due("2026-10-14 08:30"))
        self.assertFalse(snapshot.is_late("2026-10-14 08:30"))
        self.assertFalse(snapshot.is_late("2026-10-14 08:31"))  # trong một phút vẫn là đúng mốc
        self.assertTrue(snapshot.is_late("2026-10-14 08:32"))
        self.assertTrue(snapshot.is_late("2026-10-15 07:00"))

    def test_labels_and_hour_of_other_days(self):
        self.assertEqual(HandoverSnapshot.label({"id": 1}, 3), "Có mặt")
        self.assertEqual(HandoverSnapshot.label(None, 3), "Báo nghỉ")
        self.assertEqual(HandoverSnapshot.label(None, None), "Chưa ghi nhận")
        self.assertEqual([handover_label(r) for r in ("Có mặt", "Vắng có phép", "Chờ xác minh", "Vắng không phép")],
                         ["Có mặt", "Báo nghỉ", "Chưa ghi nhận", "Chưa ghi nhận"])
        self.assertEqual([handover_label(r, 4) for r in ("Có mặt", "Vắng có phép", "Chờ xác minh", "Vắng không phép")],
                         ["Có mặt", "Báo nghỉ", "Báo nghỉ", "Chưa ghi nhận"])
        self.assertEqual(HandoverSnapshot.hour_on("2026-10-14", "2026-10-15 07:00"), "24:00")
        self.assertEqual(HandoverSnapshot.hour_on("2026-10-14", "2026-10-13 23:00"), "00:00")


class Opening(unittest.TestCase):
    def test_line_rules(self):
        ClassOpening.line("Chuyển tiếp", None, None)
        ClassOpening.line("Chuyển lớp", 2, "Gia đình đề nghị")
        ClassOpening.line("Thôi học", None, "Quyết định 01/11")
        for kind, target, note in (("Chuyển lớp", None, "x"), ("Bảo lưu", 2, "x"), ("Thôi học", None, "  "),
                                   ("Chuyển tiếp", 2, None)):
            with self.subTest(kind=kind, target=target, note=note), self.assertRaises(BusinessRuleViolation):
                ClassOpening.line(kind, target, note)
        with self.assertRaises(ValidationError):
            ClassOpening.line("Lên lớp", None, None)

    def test_capacity_dates_and_homeroom(self):
        ClassOpening.ensure_capacity(30, 30)
        with self.assertRaises(BusinessRuleViolation):
            ClassOpening.ensure_capacity(31, 30)
        ClassOpening.ensure_new("2027-08-02", "2027-08-01", {"nam_hoc": "2026-2027"}, "2027-2028")
        with self.assertRaises(BusinessRuleViolation):
            ClassOpening.ensure_new("2027-08-01", "2027-08-01", None, "2027-2028")
        with self.assertRaises(BusinessRuleViolation):
            ClassOpening.ensure_new("2027-08-02", "2027-08-01", {"nam_hoc": "2027-2028"}, "2027-2028")
        ClassOpening.ensure_homeroom_reason(1, 1, None)
        ClassOpening.ensure_homeroom_reason(4, None, None)
        ClassOpening.ensure_homeroom_reason(4, 1, "Nhận khóa mới")
        with self.assertRaises(BusinessRuleViolation):
            ClassOpening.ensure_homeroom_reason(4, 1, None)


if __name__ == "__main__":
    unittest.main()
