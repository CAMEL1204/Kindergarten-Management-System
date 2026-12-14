"""TV1 - Unit test NV03 chuyên cần và NV07 suất ăn, mock hợp đồng TV2 (TripQuery)."""
import unittest
from unittest.mock import Mock, create_autospec

from tests.unit.fakes import make_actor
from src.shared.contracts import TripQuery
from src.shared.errors import BusinessRuleViolation
from src.shared.events import EventBus, SourceDataChanged
from src.tv1.domain.attendance import AdjustmentReview, AttendanceEvaluator, DailyAttendance
from src.tv1.domain.meals import AdjustmentConfirmation, MealCount, MealHandover
from src.tv1.services.attendance import AttendanceService

CONFIG = {"id": 1, "don_den": "08:30", "chot_sang": "08:30", "ban_giao": "08:45", "khoa_ngay": "09:00",
          "chot_trua": "09:30", "chot_xe": "14:00", "nguon_sang": "Có mặt tại mốc chốt", "nguon_trua": "Bản bàn giao",
          "nguon_xe": "Bản bàn giao"}
DAY = "2026-10-14"


def trip(at, recorded=None, cancelled=None):
    return {"id": 9, "luc_thuc_te": f"{DAY} {at}", "luc_ghi": f"{DAY} {recorded or at}", "luc_huy": cancelled}


class Evaluation(unittest.TestCase):
    def test_present_late_and_morning_flag_boundaries(self):
        on_time = AttendanceEvaluator.evaluate(DAY, trip("08:30"), None, CONFIG)
        self.assertEqual((on_time["ket_qua"], on_time["den_muon"], on_time["co_mat_moc_sang"]), ("Có mặt", 0, 1))
        late = AttendanceEvaluator.evaluate(DAY, trip("08:31"), None, CONFIG)
        self.assertEqual((late["den_muon"], late["co_mat_moc_sang"]), (1, 0))
        recorded_late = AttendanceEvaluator.evaluate(DAY, trip("08:10", "08:31"), None, CONFIG)
        self.assertEqual((recorded_late["den_muon"], recorded_late["co_mat_moc_sang"]), (0, 0))

    def test_notice_and_unknown(self):
        excused = AttendanceEvaluator.evaluate(DAY, None, 4, CONFIG)
        self.assertEqual((excused["ket_qua"], excused["baoNghi"], excused["luotDon"]), ("Vắng có phép", 4, None))
        both = AttendanceEvaluator.evaluate(DAY, trip("07:50"), 4, CONFIG)
        self.assertEqual((both["ket_qua"], both["baoNghi"]), ("Có mặt", None))  # lượt đón thắng báo nghỉ
        self.assertEqual(AttendanceEvaluator.evaluate(DAY, None, None, CONFIG)["ket_qua"], "Chờ xác minh")


class LockRules(unittest.TestCase):
    def test_editable_until_lock_minute(self):
        open_day = {"trang_thai": "Mở"}
        self.assertTrue(DailyAttendance(open_day, CONFIG, "08:59").editable)
        self.assertFalse(DailyAttendance(open_day, CONFIG, "09:00").editable)
        self.assertFalse(DailyAttendance({"trang_thai": "Khóa ngày"}, CONFIG, "08:00").editable)

    def test_handover_copy_before_handover_time(self):
        values = {"ket_qua": "Có mặt", "luotDon": 9, "baoNghi": None, "den_muon": 0, "co_mat_moc_sang": 1}
        self.assertEqual(DailyAttendance({"trang_thai": "Mở"}, CONFIG, "08:44").direct_update(values)["ban_giao"], "Có mặt")
        self.assertNotIn("ban_giao", DailyAttendance({"trang_thai": "Mở"}, CONFIG, "08:45").direct_update(values))
        self.assertEqual(DailyAttendance({"trang_thai": "Mở"}, CONFIG, "09:00").initial(values)["ket_qua"], "Chờ xác minh")

    def test_lock_only_at_or_after_lock_time_and_once(self):
        DailyAttendance({"trang_thai": "Mở"}, CONFIG, "09:00").ensure_lockable()
        for status, hour in (("Mở", "08:59"), ("Khóa ngày", "09:30")):
            with self.subTest(status=status, hour=hour), self.assertRaises(BusinessRuleViolation):
                DailyAttendance({"trang_thai": status}, CONFIG, hour).ensure_lockable()

    def test_adjustment_review_guards(self):
        record = {"trang_thai_dong": "Hiệu lực", "phien": 2}
        AdjustmentReview.ensure_applicable(record, {"phien_goc": 2, "loai": "Đổi kết quả"}, {"trang_thai": "Khóa ngày"})
        AdjustmentReview.ensure_applicable(record, {"phien_goc": None, "loai": "Ghi đúng lớp"}, {"trang_thai": "Mở"})
        for request, day in (({"phien_goc": 1, "loai": "Đổi kết quả"}, "Khóa ngày"),
                             ({"phien_goc": 2, "loai": "Đổi kết quả"}, "Mở")):
            with self.subTest(request=request), self.assertRaises(BusinessRuleViolation):
                AdjustmentReview.ensure_applicable(record, request, {"trang_thai": day})
        self.assertEqual(AdjustmentReview.keep_morning_flag({"ket_qua": "Vắng có phép"}, {"co_mat_moc_sang": 1}),
                         {"ket_qua": "Vắng có phép", "co_mat_moc_sang": 0})


class SyncAfterTripMockedTv2(unittest.TestCase):
    """TV1 nhận lượt đón qua hợp đồng; TripQuery của TV2 là mock."""

    def setUp(self):
        self.repo = Mock()
        self.repo.class_day.return_value = {"id": 3, "cauHinh": 1, "trang_thai": "Mở", "ngay_hoc": DAY,
                                            "luc_tao_ban_giao": DAY + " 08:45"}
        self.repo.config.return_value = CONFIG
        self.trips = create_autospec(TripQuery, instance=True)
        self.trips.latest_trip.return_value = trip("08:10")
        self.trips.absence_notice.return_value = None
        self.events = EventBus()
        self.service = AttendanceService(self.repo, Mock(), self.trips, self.events)
        self.placement = {"id": 5, "tre": 1, "lop": 1}

    def test_before_lock_updates_record_directly(self):
        self.repo.record_for.return_value = {"id": 7, "ngayLop": 3, "phien": 1}
        self.service.sync_after_trip(make_actor("gv", DAY, "08:20"), self.placement, 9, "Ghi lượt đón")
        self.assertEqual(self.repo.update_record.call_args.kwargs["ket_qua"], "Có mặt")
        self.assertEqual(self.repo.update_record.call_args.kwargs["phien"], 2)
        self.repo.add_adjustment.assert_not_called()
        self.assertEqual(self.events.published, [SourceDataChanged("D4", "Lượt đón đổi chuyên cần")])

    def test_teacher_arrival_after_lock_updates_result_and_keeps_snapshot(self):
        self.repo.class_day.return_value["trang_thai"] = "Khóa ngày"
        self.repo.record_for.return_value = {"id": 7, "ngayLop": 3, "phien": 1, "ket_qua": "Chờ xác minh",
                                             "luotDon": None, "baoNghi": None, "den_muon": 0,
                                             "co_mat_moc_sang": 0}
        self.service.sync_after_trip(make_actor("gv", DAY, "09:05"), self.placement, 9, "Đến muộn")
        values = self.repo.update_record.call_args.kwargs
        self.assertEqual((values["ket_qua"], values["luotDon"], values["co_mat_moc_sang"]), ("Có mặt", 9, 0))
        self.assertNotIn("ban_giao", values)
        self.repo.add_adjustment.assert_not_called()

    def test_record_in_other_class_is_blocked(self):
        self.repo.record_for.return_value = {"id": 7, "ngayLop": 99, "phien": 1}
        with self.assertRaises(BusinessRuleViolation):
            self.service.sync_after_trip(make_actor("gv", DAY, "08:20"), self.placement, 9, "x")


class MealRules(unittest.TestCase):
    def test_cutoff_presence(self):
        breakfast = MealCount("Sáng", CONFIG, DAY)
        record = {"ban_giao": "Vắng có phép", "gio_ve": None}
        self.assertEqual(breakfast.line(record, trip("08:30")), (1, None))
        self.assertEqual(breakfast.line(record, trip("08:31")), (0, "Không có mặt tại mốc"))
        self.assertEqual(breakfast.line(record, trip("08:00", cancelled=f"{DAY} 08:30")), (0, "Không có mặt tại mốc"))
        self.assertEqual(breakfast.line(record, trip("08:00", cancelled=f"{DAY} 08:31")), (1, None))
        lunch = MealCount("Trưa", CONFIG, DAY)
        self.assertEqual(lunch.line({"ban_giao": "Có mặt", "gio_ve": None}, None), (1, None))

    def test_early_leave_boundary(self):
        snack = MealCount("Xế", CONFIG, DAY)
        self.assertEqual(snack.line({"ban_giao": "Có mặt", "gio_ve": "15:00"}, None), (0, "Về sớm"))
        self.assertEqual(snack.line({"ban_giao": "Có mặt", "gio_ve": "15:01"}, None), (1, None))
        snack.ensure_time("14:00")
        with self.assertRaises(BusinessRuleViolation):
            snack.ensure_time("13:59")

    def test_counts_and_confirmations(self):
        MealCount.ensure_within_roster(25, 25)
        with self.assertRaises(BusinessRuleViolation):
            MealCount.ensure_within_roster(26, 25)
        self.assertEqual([AdjustmentConfirmation.status(n, 3) for n in (0, 2, 3)],
                         ["Từ chối", "Xác nhận một phần", "Đã xác nhận"])
        self.assertEqual(AdjustmentConfirmation.needed_after(24, 1, "Tăng", 25), 25)
        self.assertEqual(AdjustmentConfirmation.needed_after(1, 1, "Giảm", 25), 0)
        for needed, units, direction in ((25, 1, "Tăng"), (0, 1, "Giảm")):
            with self.subTest(needed=needed, direction=direction), self.assertRaises(BusinessRuleViolation):
                AdjustmentConfirmation.needed_after(needed, units, direction, 25)
        with self.assertRaises(BusinessRuleViolation):
            AdjustmentConfirmation.ensure_valid(True, 4, 3)

    def test_handover(self):
        batch = {"trang_thai": "Đã chốt"}
        self.assertEqual(MealHandover.receive(batch, {"thuc_giao": 24}, 24, 24, None), "Khớp")
        self.assertEqual(MealHandover.receive(batch, {"thuc_giao": 24}, 23, 24, "Rơi 1 suất"), "Chênh lệch")
        with self.assertRaises(BusinessRuleViolation):
            MealHandover.receive(batch, {"thuc_giao": 24}, 23, 24, None)
        with self.assertRaises(BusinessRuleViolation):
            MealHandover.receive(batch, {"thuc_giao": 24}, 25, 24, "x")
        with self.assertRaises(BusinessRuleViolation):
            MealHandover.receive(batch, None, 0, 0, None)
        with self.assertRaises(BusinessRuleViolation):
            MealHandover.ensure_deliverable(batch, 24, 25, True)


if __name__ == "__main__":
    unittest.main()
