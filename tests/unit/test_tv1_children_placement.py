"""TV1 - Unit test NV01 hồ sơ trẻ và NV02 xếp lớp, lịch đi học."""
import unittest
from unittest.mock import Mock, create_autospec

from tests.unit.fakes import make_actor
from src.shared.contracts import CatalogQuery
from src.shared.errors import BusinessRuleViolation, PermissionDenied, ValidationError
from src.tv1.domain.children import BirthdateChange, CareNote, GuardianLink, IntakeRequest, StandingAuthorization
from src.tv1.domain.placement import ClassCapacity, PlacementChange, PlacementTimeline, SchoolCalendar
from src.tv1.services.children import ChildService
from src.tv1.services.placement import EnrollmentDirectory


class ChildRecordRules(unittest.TestCase):
    def test_intake_new_child_needs_identity(self):
        self.assertEqual(IntakeRequest(None, "T99", "Bé", "2022-01-01").comparison(), "Trẻ mới")
        for missing in (("", "Bé", "2022-01-01"), ("T99", None, "2022-01-01"), ("T99", "Bé", None)):
            with self.subTest(missing=missing), self.assertRaises(BusinessRuleViolation):
                IntakeRequest(None, *missing)
        reentry = IntakeRequest(2)
        self.assertEqual((reentry.comparison("T02"), reentry.reason()), ("Trùng mã T02 đã nghỉ", "Tái nhập"))

    def test_standing_authorization_inclusive_end_stored_plus_one(self):
        same_day = StandingAuthorization("2026-10-12", "2026-10-12")
        self.assertEqual((same_day.start, same_day.end), ("2026-10-12", "2026-10-13"))
        self.assertEqual(StandingAuthorization("2026-12-01", "2026-12-31").end, "2027-01-01")
        with self.assertRaises(ValidationError):
            StandingAuthorization("2026-10-12", "2026-10-11")
        with self.assertRaises(BusinessRuleViolation):
            StandingAuthorization.ensure_not_revoked("2026-10-12 08:00")

    def test_care_note_and_guardian(self):
        self.assertIsNone(CareNote("2026-10-12").end)
        self.assertEqual(CareNote("2026-10-12", "2026-10-12").end, "2026-10-13")
        with self.assertRaises(ValidationError):
            CareNote("2026-10-12", "2026-10-11")
        self.assertEqual(GuardianLink(1, False).is_main, 1)
        self.assertEqual(GuardianLink(0, True).is_main, 0)
        for is_main, has_main in ((1, True), (2, False), (-1, False)):
            with self.subTest(is_main=is_main), self.assertRaises(BusinessRuleViolation):
                GuardianLink(is_main, has_main)

    def test_birthdate_change_review(self):
        with self.assertRaises(BusinessRuleViolation):
            BirthdateChange("2021-05-01", "2021-05-01")
        record = {"doi_tuong": "TRE", "truong": "ngay_sinh", "nguoi_de_nghi": 7}
        BirthdateChange.ensure_reviewable(record)
        for changed in ({"truong": "ho_ten"}, {"doi_tuong": "NHAN_SU"}):
            with self.subTest(changed=changed), self.assertRaises(BusinessRuleViolation):
                BirthdateChange.ensure_reviewable(dict(record, **changed))
        with self.assertRaises(BusinessRuleViolation):
            BirthdateChange.ensure_unchanged("2021-06-01", "2021-05-01")

    def test_teacher_care_note_requires_child_in_assigned_class(self):
        enrollment = Mock()
        enrollment.active_placement.return_value = {"lop": 2}
        service = ChildService(Mock(), enrollment, Mock())
        with self.assertRaises(PermissionDenied):
            service.add_care_note(make_actor("gv", teaching=False),
                                  {"tre": 1, "noi_dung": "Ho", "can_cu": "PH", "tu_ngay": "2026-10-12"})
        service.children.add_care_note.assert_not_called()


class PlacementRules(unittest.TestCase):
    def test_attending_kinds_need_target_class(self):
        self.assertTrue(PlacementChange("Xếp mới", 1, "2026-10-20").needs_intake)
        self.assertFalse(PlacementChange("Chuyển lớp", 1, "2026-10-20").needs_intake)
        self.assertFalse(PlacementChange("Thôi học", None, "2026-10-20").attending)
        for kind, group in (("Xếp mới", None), ("Thôi học", 1), ("Bảo lưu", 2)):
            with self.subTest(kind=kind), self.assertRaises(BusinessRuleViolation):
                PlacementChange(kind, group, "2026-10-20")

    def test_end_rules(self):
        self.assertEqual(PlacementChange("Nghỉ dài ngày", None, "2026-10-20", "2026-10-20").end, "2026-10-21")
        with self.assertRaises(BusinessRuleViolation):
            PlacementChange("Chuyển lớp", 1, "2026-10-20", "2026-10-30")
        with self.assertRaises(ValidationError):
            PlacementChange("Xếp mới", 1, "2026-10-20", "2026-10-19")
        with self.assertRaises(ValidationError):
            PlacementChange("Đi du học", None, "2026-10-20")

    def test_class_capacity_boundary(self):
        ClassCapacity(35).ensure_room(34)
        for others in (35, 36):
            with self.subTest(others=others), self.assertRaises(BusinessRuleViolation):
                ClassCapacity(35).ensure_room(others)
        ClassCapacity(20).ensure_room(19)  # Nhà trẻ 1: trần 20

    def test_timeline(self):
        self.assertEqual(PlacementTimeline.end_before_next("2026-10-20", "2026-11-01", None), "2026-11-01")
        self.assertEqual(PlacementTimeline.end_before_next("2026-10-20", "2026-11-01", "2026-12-01"), "2026-11-01")
        self.assertIsNone(PlacementTimeline.end_before_next("2026-10-20", "2026-11-01", "2026-10-25"))
        self.assertIsNone(PlacementTimeline.end_before_next("2026-10-20", "2026-11-01", "2026-11-01"))
        self.assertIsNone(PlacementTimeline.end_before_next("2026-10-20", None, None))
        with self.assertRaises(BusinessRuleViolation):
            PlacementTimeline.end_before_next("2026-10-20", "2026-10-20", None)
        PlacementTimeline.ensure_retro_target([], None)
        with self.assertRaises(BusinessRuleViolation):
            PlacementTimeline.ensure_retro_target([{"lop": 1}], None)
        with self.assertRaises(BusinessRuleViolation):
            PlacementTimeline.ensure_retro_target([{"lop": 2}], 2)


class Calendar(unittest.TestCase):
    def test_weekends_and_holidays_are_skipped(self):
        # 16/10 thứ sáu, 17-18 cuối tuần, 19/10 thứ hai là ngày nghỉ một ngày (không có ngày cuối).
        calendar = SchoolCalendar([("2026-10-19", None)])
        days = calendar.school_days([(1, "2026-10-16", "2026-10-21")])
        self.assertEqual(days, {"2026-10-16": 1, "2026-10-20": 1})

    def test_holiday_range_is_end_exclusive_and_class_change(self):
        calendar = SchoolCalendar([("2026-10-12", "2026-10-14")])
        days = calendar.school_days([(1, "2026-10-12", "2026-10-15"), (2, "2026-10-15", "2026-10-17")])
        self.assertEqual(days, {"2026-10-14": 1, "2026-10-15": 2, "2026-10-16": 2})
        self.assertEqual(calendar.school_days([]), {})
        self.assertEqual(calendar.school_days([(1, "2026-10-15", "2026-10-15")]), {})

    def test_enrollment_adapter_combines_repository_and_catalog(self):
        placements = Mock()
        placements.attending_ranges.return_value = [(1, "2026-10-01", "2026-10-03")]
        catalog = create_autospec(CatalogQuery, instance=True)
        catalog.holidays.return_value = [("2026-10-02", None)]
        directory = EnrollmentDirectory(placements, catalog)
        self.assertEqual(directory.school_days(1, "2026-10-01", "2026-11-01"), {"2026-10-01": 1})
        placements.attending_ranges.assert_called_once_with(1, "2026-10-01", "2026-11-01")


if __name__ == "__main__":
    unittest.main()
