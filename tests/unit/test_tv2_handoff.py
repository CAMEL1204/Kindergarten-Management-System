"""TV2 - Unit test NV08 đón trả, mock hợp đồng TV1 (EnrollmentQuery, CustodyQuery, AttendanceRecorder)."""
import unittest
from contextlib import nullcontext
from unittest.mock import Mock, create_autospec

from tests.unit.fakes import make_actor
from src.shared.contracts import AttendanceRecorder, CustodyQuery, EnrollmentQuery
from src.shared.errors import BusinessRuleViolation, NotFound, PermissionDenied, ValidationError
from src.tv2.domain.handoff import AbsenceNotice, TripCancellation, TripRecord, parse_child_list
from src.tv2.services.handoff import HandoffService

PLACEMENT = {"id": 5, "tre": 1, "lop": 1}


class TripRules(unittest.TestCase):
    def test_actual_time_not_after_recording_time(self):
        TripRecord("Đón", "08:15", "08:15", "2026-10-14")
        with self.assertRaises(BusinessRuleViolation):
            TripRecord("Đón", "08:16", "08:15", "2026-10-14")
        with self.assertRaises(ValidationError):
            TripRecord("Về", "08:00", "08:15", "2026-10-14")

    def test_departure_basis(self):
        record = TripRecord("Trả", "16:00", "16:05", "2026-10-14")
        arrival = {"id": 3, "luc_thuc_te": "2026-10-14 16:00"}
        with self.assertRaises(BusinessRuleViolation):  # cùng phút bị từ chối, khớp trigger CSDL
            record.ensure_basis(arrival, 1, None, None)
        record.ensure_basis({"id": 3, "luc_thuc_te": "2026-10-14 15:59"}, 1, None, None)
        with self.assertRaises(BusinessRuleViolation):
            record.ensure_basis({"id": 3, "luc_thuc_te": "2026-10-14 16:01"}, 1, None, None)
        with self.assertRaises(BusinessRuleViolation):
            record.ensure_basis(None, 1, None, None)
        for basis in ((None, None, None), (1, 2, None), (1, 2, 3)):
            with self.subTest(basis=basis), self.assertRaises(BusinessRuleViolation):
                record.ensure_basis(arrival, *basis)

    def test_arrival_only_with_guardian(self):
        record = TripRecord("Đón", "07:30", "07:31", "2026-10-14")
        record.ensure_basis(None, None, None, None)
        record.ensure_basis(None, 1, None, None)
        with self.assertRaises(BusinessRuleViolation):
            record.ensure_basis(None, None, 1, None)

    def test_guardian_validity_window_is_end_exclusive(self):
        row = {"tre": 1, "tu_ngay": "2026-10-01", "den_ngay": "2026-10-15"}
        TripRecord.ensure_guardian(row, 1, "2026-10-14")
        TripRecord.ensure_guardian(row, 1, "2026-10-01")
        for child, day in ((1, "2026-10-15"), (1, "2026-09-30"), (2, "2026-10-14")):
            with self.subTest(child=child, day=day), self.assertRaises(BusinessRuleViolation):
                TripRecord.ensure_guardian(row, child, day)

    def test_pickup_request_must_be_approved_by_departure_time(self):
        """Duyệt đúng phút trả là kịp, sau một phút là muộn."""
        record, arrival = TripRecord("Trả", "16:00", "16:05", "2026-10-14"), {"id": 3}
        request = {"luotDon": 3, "trang_thai": "Đã duyệt", "luc_duyet": "2026-10-14 16:00"}
        record.ensure_request(request, arrival)
        for change, trip in (({"luc_duyet": "2026-10-14 16:01"}, arrival), ({"trang_thai": "Chờ duyệt"}, arrival),
                             ({"luotDon": 4}, arrival), ({}, None)):
            with self.subTest(change=change), self.assertRaises(BusinessRuleViolation):
                record.ensure_request(dict(request, **change), trip)

    def test_cancellation_flow(self):
        self.assertEqual(TripCancellation.next_status({"trang_thai": "Hợp lệ", "loai": "Đón"}, None), "Đã hủy")
        self.assertEqual(TripCancellation.next_status({"trang_thai": "Hợp lệ", "loai": "Trả"}, None), "Chờ duyệt hủy")
        with self.assertRaises(BusinessRuleViolation):
            TripCancellation.next_status({"trang_thai": "Hợp lệ", "loai": "Đón"}, {"id": 9})
        with self.assertRaises(BusinessRuleViolation):
            TripCancellation.next_status({"trang_thai": "Đã hủy", "loai": "Đón"}, None)
        with self.assertRaises(PermissionDenied):
            TripCancellation.ensure_reviewable({"loai": "Trả", "nguoi_huy": 7}, 7)

    def test_absence_cannot_cross_class_change(self):
        notice = AbsenceNotice("2026-10-20", "2026-10-20", {"id": 1}, {"id": 1})
        self.assertEqual(notice.end, "2026-10-21")
        with self.assertRaises(BusinessRuleViolation):
            AbsenceNotice("2026-10-20", "2026-10-22", {"id": 1}, {"id": 2})
        with self.assertRaises(ValidationError):
            AbsenceNotice("2026-10-20", "2026-10-19", {"id": 1}, {"id": 1})


class GroupListBoundaries(unittest.TestCase):
    def test_list_size_and_format(self):
        self.assertEqual(parse_child_list("1", 35), [1])
        self.assertEqual(parse_child_list(" 2, 1 ", 35), [2, 1])
        self.assertEqual(len(parse_child_list(",".join(map(str, range(1, 36))), 35)), 35)
        for text in (",".join(map(str, range(1, 37))), "", "0", "01", "1,,2", "a", "1,1", "-1", "1;2"):
            with self.subTest(text=text), self.assertRaises(BusinessRuleViolation):
                parse_child_list(text, 35)


class HandoffServiceCrossContract(unittest.TestCase):
    """Mock chéo: TV2 chỉ thấy kiểu cha của TV1, kiểm tra đúng số lần gọi sang chuyên cần."""

    def setUp(self):
        self.repo = Mock()
        self.repo.latest_trip.return_value = None
        self.repo.add_trip.return_value = 40
        self.repo.savepoint.side_effect = lambda: nullcontext()
        self.enrollment = create_autospec(EnrollmentQuery, instance=True)
        self.enrollment.active_placement.return_value = PLACEMENT
        self.enrollment.school_days.side_effect = lambda child, start, end: {start: 1}
        self.custody = create_autospec(CustodyQuery, instance=True)
        self.attendance = create_autospec(AttendanceRecorder, instance=True)
        self.service = HandoffService(self.repo, self.enrollment, self.custody, self.attendance, 35)

    def test_arrival_syncs_attendance_once(self):
        actor = make_actor("gv", "2026-10-14", "08:20")
        self.assertEqual(self.service.record_trip(actor, {"tre": 1, "loai": "Đón", "gio": "08:10"}), {"id": 40})
        self.attendance.ensure_class_day.assert_called_once_with(1, "2026-10-14")
        self.attendance.sync_after_trip.assert_called_once_with(actor, PLACEMENT, 40, "Ghi lượt đón")

    def test_departure_does_not_touch_attendance(self):
        self.repo.latest_trip.side_effect = lambda child, day, kind: (
            {"id": 3, "luc_thuc_te": "2026-10-14 07:50"} if kind == "Đón" else None)
        self.custody.guardian.return_value = {"tre": 1, "tu_ngay": "2026-10-01", "den_ngay": None, "nguoi": 9,
                                              "chinh": 1}
        self.service.record_trip(make_actor("gv", "2026-10-14", "16:10"),
                                 {"tre": 1, "loai": "Trả", "gio": "16:00", "giamHo": 1})
        self.attendance.sync_after_trip.assert_not_called()
        self.assertEqual(self.repo.add_trip.call_args.kwargs["nguoi"], 9)

    def test_office_role_can_only_view(self):
        with self.assertRaises(PermissionDenied):
            self.service.record_trip(make_actor("vp", "2026-10-14", "08:20"), {"tre": 1, "loai": "Đón", "gio": "08:10"})
        self.repo.add_trip.assert_not_called()

    def test_group_arrival_keeps_successes_and_reports_failures(self):
        self.enrollment.active_placement.side_effect = lambda child, day: None if child == 3 else dict(PLACEMENT, tre=child)
        rows = self.service.group_arrival(make_actor("gv", "2026-10-14", "08:20"), {"ds_tre": "1,3,2", "gio": "08:00"})["rows"]
        self.assertEqual([row["tre"] for row in rows if "id" in row], [1, 2])
        self.assertIn("lớp hiệu lực", rows[1]["error"])
        self.assertEqual(self.attendance.sync_after_trip.call_count, 2)

    def test_group_departure_gives_each_child_its_own_recipient_and_time(self):
        """UC-09 bước 4–6: trẻ 3 không có người nhận bị chặn riêng; TV1 không bị gọi đổi chuyên cần."""
        self.repo.latest_trip.side_effect = lambda child, day, kind: (
            {"id": 30 + child, "luc_thuc_te": "2026-10-14 07:50"} if kind == "Đón" else None)
        self.enrollment.active_placement.side_effect = lambda child, day: dict(PLACEMENT, tre=child)
        self.custody.guardian.side_effect = lambda key: {"tre": key - 10, "tu_ngay": "2026-10-01", "den_ngay": None,
                                                         "nguoi": key + 100, "chinh": 1}
        rows = self.service.group_departure(make_actor("gv", "2026-10-14", "16:40"), {"ds_tra": [
            {"tre": 1, "gio": "16:10", "giamHo": 11}, {"tre": 3, "gio": "16:20"},
            {"tre": 2, "gio": "16:30", "giamHo": 12}]})["rows"]
        self.assertEqual([row["tre"] for row in rows if "id" in row], [1, 2])
        self.assertIn("căn cứ", rows[1]["error"])
        self.assertEqual([(call.kwargs["nguoi"], call.kwargs["luc_thuc_te"][-5:], call.kwargs["loai"])
                          for call in self.repo.add_trip.call_args_list], [(111, "16:10", "Trả"), (112, "16:30", "Trả")])
        self.attendance.sync_after_trip.assert_not_called()

    def test_group_departure_size_and_duplicates(self):
        actor = make_actor("gv", "2026-10-14", "16:40")
        for children in ([], [1, 1], range(1, 37)):
            with self.subTest(children=children), self.assertRaises(BusinessRuleViolation):
                self.service.group_departure(actor, {"ds_tra": [{"tre": child} for child in children]})
        self.assertEqual(len(self.service.group_departure(
            actor, {"ds_tra": [{"tre": child} for child in range(1, 36)]})["rows"]), 35)
        self.repo.add_trip.assert_not_called()

    def test_reveal_identity_requires_cccd_grant(self):
        self.repo.request.return_value = {"luotDon": 3, "cccd": "001122"}
        self.repo.trip.return_value = {"xepLop": 5, "luc_thuc_te": "2026-10-14 08:00"}
        self.enrollment.placement.return_value = PLACEMENT
        self.assertEqual(self.service.reveal_identity(make_actor("gv", "2026-10-14"), 1), {"cccd": "001122"})
        with self.assertRaises(PermissionDenied):
            self.service.reveal_identity(make_actor("gv", "2026-10-14", granted=False), 1)
        with self.assertRaises(PermissionDenied):
            self.service.reveal_identity(make_actor("gv", "2026-10-15"), 1)
        with self.assertRaises(PermissionDenied):
            self.service.reveal_identity(make_actor("vp", "2026-10-14"), 1)

    def test_missing_trip_bubbles_not_found(self):
        self.repo.trip.side_effect = NotFound("Không tìm thấy bản ghi.")
        with self.assertRaises(NotFound):
            self.service.cancel(make_actor("gv", "2026-10-14"), {"id": 999, "ly_do": "x"})


if __name__ == "__main__":
    unittest.main()
