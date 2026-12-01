"""TV2 - Unit test GVCN theo khóa và đổi GVCN dài hạn (quy tắc thuần, không mở SQLite)."""
import unittest

from src.shared.errors import BusinessRuleViolation
from src.tv2.domain.handoff import ABSENCE_CHANNELS
from src.tv2.domain.scheduling import AssignmentLine, HomeroomChange

OLD = {"id": 3, "lop": 2, "giaoVien": 1, "vai_tro": "Chủ nhiệm", "tu_ngay": "2026-10-15", "den_ngay": None}


class CarryOver(unittest.TestCase):
    def test_same_teacher_open_line_is_carried(self):
        self.assertTrue(AssignmentLine.carries_over(OLD, 1, "2027-08-02"))
        self.assertTrue(AssignmentLine.carries_over(dict(OLD, den_ngay="2027-08-02"), 1, "2027-08-02"))

    def test_other_teacher_ended_line_or_other_role_is_not_carried(self):
        cases = ((OLD, 4, "2027-08-02"), (dict(OLD, den_ngay="2027-08-01"), 1, "2027-08-02"),
                 (dict(OLD, vai_tro="Phụ lớp"), 1, "2027-08-02"), (OLD, 1, "2026-10-15"), (None, 1, "2027-08-02"))
        for old, staff, start in cases:
            with self.subTest(old=old, staff=staff, start=start):
                self.assertFalse(AssignmentLine.carries_over(old, staff, start))


class LongTermChange(unittest.TestCase):
    def test_boundaries(self):
        HomeroomChange.ensure_valid(OLD, 4, "2026-10-20", "2026-10-20")
        for current, staff, start in ((OLD, 4, "2026-10-19"), (None, 4, "2026-10-20"), (OLD, 1, "2026-10-21")):
            with self.subTest(staff=staff, start=start), self.assertRaises(BusinessRuleViolation):
                HomeroomChange.ensure_valid(current, staff, start, "2026-10-20")

    def test_absence_channels(self):
        self.assertEqual(ABSENCE_CHANNELS, ("Điện thoại", "Zalo", "Đơn phụ huynh"))


if __name__ == "__main__":
    unittest.main()
