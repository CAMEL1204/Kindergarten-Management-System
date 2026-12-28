"""TV2 - Unit test NV04 (biến động nhân sự) và NV05 (phân công, đơn nghỉ, dạy thay)."""
import unittest
from unittest.mock import Mock, create_autospec

from tests.unit.fakes import make_actor
from src.shared.contracts import EnrollmentQuery
from src.shared.errors import BusinessRuleViolation, PermissionDenied, ValidationError
from src.tv2.domain.scheduling import AssignmentLine, AssignmentPlan, LeaveRequest
from src.tv2.domain.staff import StaffChange, TeachingQualification, status_on, teaching_obstacle
from src.tv2.services.scheduling import ScheduleService
from src.tv2.services.staff import StaffService

LINE = {"lop": 1, "giaoVien": 1, "vai_tro": "Phụ lớp", "ca": "Sáng", "bat_dau": "07:00", "ket_thuc": "11:00",
        "tu_ngay": "2026-10-20"}


class StaffChangeRules(unittest.TestCase):
    def test_temporary_leave_must_exceed_short_leave_limit(self):
        # 07/12 (thứ hai) đến hết 11/12 (thứ sáu) = 5 ngày làm việc -> phải dùng đơn nghỉ ngắn.
        with self.assertRaises(BusinessRuleViolation):
            StaffChange("Tạm nghỉ", "2026-12-07", "2026-12-11", 5)
        # Thêm thứ hai 14/12 = 6 ngày làm việc -> hợp lệ, lưu mốc kết thúc 15/12.
        change = StaffChange("Tạm nghỉ", "2026-12-07", "2026-12-14", 5)
        self.assertEqual(change.end, "2026-12-15")
        self.assertEqual(change.keeps_class, 0)

    def test_missing_or_reversed_end(self):
        with self.assertRaises(BusinessRuleViolation):
            StaffChange("Tạm nghỉ", "2026-12-07", None, 5)
        with self.assertRaises(ValidationError):
            StaffChange("Nghỉ", "2026-12-07", "2026-12-06", 5)
        with self.assertRaises(ValidationError):
            StaffChange("Bỏ việc", "2026-12-07", None, 5)
        self.assertEqual(StaffChange("Đang làm", "2026-12-07", None, 5).keeps_class, 1)

    def test_confirm_closes_previous_then_confirms(self):
        repo = Mock()
        pending = {"id": 4, "nhanSu": 3, "tu_ngay": "2026-10-19", "nguoi_xac_nhan": None}
        repo.change.return_value = dict(pending, nguoi_lap=2)
        with self.assertRaises(PermissionDenied):
            StaffService(repo, 5).confirm_change(make_actor("bgh"), {"id": 4})
        repo.confirm.assert_not_called()
        repo.change.return_value = dict(pending, nguoi_lap=7)
        StaffService(repo, 5).confirm_change(make_actor("bgh"), {"id": 4})
        repo.close_confirmed_from.assert_called_once_with(3, "2026-10-19")
        repo.confirm.assert_called_once_with(4, 2)
        repo.change.return_value = dict(pending, nguoi_lap=7, nguoi_xac_nhan=2)
        with self.assertRaises(BusinessRuleViolation):
            StaffService(repo, 5).confirm_change(make_actor("bgh"), {"id": 4})


def change(status, start, end=None):
    return {"trang_thai": status, "tu_ngay": start, "den_ngay": end}


def degree(kind="Cao đẳng sư phạm mầm non", **changes):
    return {"loai": kind, "ten": None, "chuyen_nganh": None, "ngay_cap": "2018-06-01", "doi_chieu": "Đã đối chiếu",
            **changes}


class WorkStatusRules(unittest.TestCase):
    def test_leave_ends_on_its_end_date(self):
        # Danh sách truyền vào chỉ gồm biến động đã xác nhận, bắt đầu không sau ngày xét, mới nhất trước.
        rows = [change("Tạm nghỉ", "2026-10-19", "2026-10-31"), change("Đang làm", "2025-08-01", "2026-10-19")]
        for day, expected in (("2026-10-19", "Tạm nghỉ"), ("2026-10-30", "Tạm nghỉ"), ("2026-10-31", "Đang làm")):
            with self.subTest(day=day):
                self.assertEqual(status_on(rows, day).status, expected)
        self.assertTrue(status_on(rows, "2026-10-31").returned)
        self.assertEqual(status_on(rows, "2026-10-31").since, "2026-10-31")

    def test_other_states(self):
        self.assertIsNone(status_on([], "2026-10-12").status)
        self.assertEqual(status_on([change("Nghỉ", "2026-10-19", "2026-10-31")], "2026-12-01").status, "Nghỉ")
        contract = [change("Đang làm", "2026-10-01", "2026-11-01")]
        self.assertTrue(status_on(contract, "2026-10-31").working)
        self.assertFalse(status_on(contract, "2026-11-01").working)
        rehired = status_on([change("Đang làm", "2026-10-19"), change("Nghỉ", "2026-09-01")], "2026-10-19")
        self.assertTrue(rehired.working and rehired.returned)

    def test_teaching_degree(self):
        for row, accepted in ((degree(), True), (degree("Đại học", chuyen_nganh="Giáo dục mầm non"), True),
                              (degree("BẰNG CAO ĐẲNG", ten="Cử nhân", chuyen_nganh="SƯ PHẠM  MẦM NON"), True),
                              (degree("Trung cấp sư phạm mầm non"), False), (degree("Sư phạm mầm non"), False),
                              (degree("Đại học sư phạm Toán"), False), (degree("Đại học kế toán"), False),
                              (degree("Chứng chỉ sư phạm mầm non", ten="Đại học Sư phạm Hà Nội"), False),
                              (degree(doi_chieu="Thiếu"), False), (degree(ngay_cap="2026-10-12"), True),
                              (degree(ngay_cap="2026-10-13"), False)):
            with self.subTest(row=row):
                self.assertEqual(TeachingQualification.accepts(row, "2026-10-12"), accepted)

    def test_obstacle_reason(self):
        day = "2026-10-12"
        self.assertIsNone(teaching_obstacle(status_on([change("Đang làm", day)], day), [degree()], day))
        for rows, credentials, text in (([], [degree()], "xác nhận"), ([change("Nghỉ", day)], [degree()], "nghỉ việc"),
                                        ([change("Tạm nghỉ", day, "2026-10-30")], [degree()], "tạm nghỉ"),
                                        ([change("Đang làm", day)], [], "bằng")):
            with self.subTest(text=text):
                self.assertIn(text, teaching_obstacle(status_on(rows, day), credentials, day))


class LeaveRequestBoundaries(unittest.TestCase):
    def test_working_day_limits(self):
        self.assertEqual(LeaveRequest("2026-12-07", "2026-12-07", 5).working_days, 1)
        self.assertEqual(LeaveRequest("2026-12-07", "2026-12-11", 5).end, "2026-12-12")
        # Thứ bảy 05/12 đến chủ nhật 13/12: 9 ngày lịch nhưng đúng 5 ngày làm việc.
        self.assertEqual(LeaveRequest("2026-12-05", "2026-12-13", 5).working_days, 5)
        for start, end in (("2026-12-07", "2026-12-14"),   # 6 ngày làm việc
                           ("2026-12-05", "2026-12-06"),   # chỉ cuối tuần: 0 ngày
                           ("2026-12-08", "2026-12-07")):  # đảo ngược
            with self.subTest(start=start, end=end), self.assertRaises(BusinessRuleViolation):
                LeaveRequest(start, end, 5)

    def test_limit_comes_from_configuration(self):
        self.assertEqual(LeaveRequest("2026-12-07", "2026-12-14", 6).working_days, 6)


class AssignmentRules(unittest.TestCase):
    def test_time_order_boundary(self):
        with self.assertRaises(BusinessRuleViolation):
            AssignmentLine(dict(LINE, ket_thuc="07:00"))
        self.assertEqual(AssignmentLine(dict(LINE, ket_thuc="07:01")).values["ket_thuc"], "07:01")
        self.assertEqual(AssignmentLine(dict(LINE, den_ngay="2026-10-20")).values["den_ngay"], "2026-10-21")
        with self.assertRaises(ValidationError):
            AssignmentLine(dict(LINE, den_ngay="2026-10-19"))

    def test_substitute_needs_exactly_one_absence_basis(self):
        base = dict(LINE, vai_tro="Dạy thay", thayCho=3, den_ngay="2026-10-21")
        AssignmentLine(dict(base, donNghi=1)).ensure_substitute_basis()
        AssignmentLine(dict(base, bienDong=1)).ensure_substitute_basis()
        for extra in ({}, {"donNghi": 1, "bienDong": 1}, {"donNghi": 1, "phuongAn": 2}):
            with self.subTest(extra=extra), self.assertRaises(BusinessRuleViolation):
                AssignmentLine(dict(base, **extra)).ensure_substitute_basis()

    def test_plan_line_and_replacement_rules(self):
        line = AssignmentLine(dict(LINE, phuongAn=5))
        line.ensure_plan_line({"trang_thai": "Nháp", "nguoi_lap": 7, "ngay_hieu_luc": "2026-10-20"}, 7)
        with self.assertRaises(BusinessRuleViolation):
            line.ensure_plan_line({"trang_thai": "Chờ duyệt", "nguoi_lap": 7, "ngay_hieu_luc": "2026-10-20"}, 7)
        with self.assertRaises(BusinessRuleViolation):
            line.ensure_plan_line({"trang_thai": "Nháp", "nguoi_lap": 7, "ngay_hieu_luc": "2026-10-21"}, 7)
        line.ensure_replaces({"lop": 1, "tu_ngay": "2026-10-01", "den_ngay": "2026-10-20"})
        with self.assertRaises(BusinessRuleViolation):
            line.ensure_replaces({"lop": 1, "tu_ngay": "2026-10-20", "den_ngay": None})

    def test_plan_submission_guards(self):
        with self.assertRaises(PermissionDenied):
            AssignmentPlan.ensure_submittable({"nguoi_lap": 2}, 7, True)
        with self.assertRaises(BusinessRuleViolation):
            AssignmentPlan.ensure_submittable({"nguoi_lap": 7}, 7, False)


class ScheduleServiceWithMocks(unittest.TestCase):
    def setUp(self):
        self.repo = Mock()
        self.repo.leave_overlap.return_value = False
        self.repo.leaves_of.return_value = []
        self.staff = Mock()
        self.enrollment = create_autospec(EnrollmentQuery, instance=True)
        self.staff.teaching_obstacle.return_value = None
        self.service = ScheduleService(self.repo, 5, self.staff, self.enrollment)

    def test_ineligible_line_is_neither_saved_nor_approved(self):
        self.repo.plan.return_value = {"id": 9, "nguoi_lap": 7, "trang_thai": "Nháp", "ngay_hieu_luc": "2026-10-20"}
        self.repo.plan_lines.return_value = [dict(LINE, id=1)]
        self.repo.conflicts.return_value = []
        for obstacle, class_open in (("đang tạm nghỉ", True), (None, False)):
            self.staff.teaching_obstacle.return_value = obstacle
            self.enrollment.class_active.return_value = class_open
            with self.subTest(obstacle=obstacle, class_open=class_open):
                with self.assertRaises(BusinessRuleViolation):
                    self.service.add_line(make_actor("vp"), dict(LINE, phuongAn=9))
                self.repo.plan.return_value = {"id": 9, "nguoi_lap": 7, "trang_thai": "Chờ duyệt"}
                with self.assertRaises(BusinessRuleViolation):
                    self.service.decide_plan(make_actor("bgh"), {"id": 9, "quyet_dinh": "Đã duyệt"})
                self.repo.plan.return_value = {"id": 9, "nguoi_lap": 7, "trang_thai": "Nháp", "ngay_hieu_luc": "2026-10-20"}
        self.repo.add_line.assert_not_called()
        self.repo.update_plan.assert_not_called()

    def test_plan_with_conflict_is_not_approved(self):
        self.repo.plan.return_value = {"id": 9, "nguoi_lap": 7, "trang_thai": "Chờ duyệt"}
        self.repo.plan_lines.return_value = [dict(LINE, id=1)]
        self.repo.conflicts.return_value = [dict(LINE, id=2, ma_lop="B", ho_ten="Mai")]
        with self.assertRaises(BusinessRuleViolation):
            self.service.decide_plan(make_actor("bgh"), {"id": 9, "quyet_dinh": "Đã duyệt"})
        self.repo.update_plan.assert_not_called()

    def test_plan_return_needs_comment_and_goes_back_to_draft(self):
        self.repo.plan.return_value = {"id": 9, "nguoi_lap": 7, "trang_thai": "Chờ duyệt"}
        with self.assertRaises(BusinessRuleViolation):
            self.service.decide_plan(make_actor("bgh"), {"id": 9, "quyet_dinh": "Từ chối"})
        self.service.decide_plan(make_actor("bgh"), {"id": 9, "quyet_dinh": "Từ chối", "y_kien": "Thiếu ca chiều"})
        self.assertEqual(self.repo.update_plan.call_args.kwargs["trang_thai"], "Nháp")

    def test_creator_cannot_approve_own_plan(self):
        self.repo.plan.return_value = {"id": 9, "nguoi_lap": 2, "trang_thai": "Chờ duyệt"}
        with self.assertRaises(PermissionDenied):
            self.service.decide_plan(make_actor("bgh"), {"id": 9, "quyet_dinh": "Đã duyệt"})

    def test_substitute_from_unconfirmed_staff_change_is_rejected(self):
        self.repo.staff_change.return_value = {"nguoi_xac_nhan": None}
        data = dict(LINE, vai_tro="Dạy thay", thayCho=3, den_ngay="2026-10-21", bienDong=1)
        with self.assertRaises(BusinessRuleViolation):
            self.service.add_line(make_actor("vp"), data)
        self.repo.add_line.assert_not_called()

    def test_leave_is_filed_for_actor_staff(self):
        self.repo.add_leave.return_value = 11
        result = self.service.submit_leave(make_actor("gv"), {"tu_ngay": "2026-12-07", "den_ngay": "2026-12-07",
                                                              "ly_do": "Ốm"})
        self.assertEqual(result, {"id": 11})
        self.assertEqual(self.repo.add_leave.call_args.kwargs["nhanSu"], 1)
        self.assertEqual(self.repo.add_leave.call_args.kwargs["den_ngay"], "2026-12-08")


if __name__ == "__main__":
    unittest.main()
