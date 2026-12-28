"""TV1 - Unit test NV07 (thực đơn, dịch vụ suất ăn) và NV02 (dịch vụ mở lớp năm học).

Mọi hợp đồng sang TV2 (TripQuery, HomeroomQuery, HomeroomPlanner) được giả lập bằng create_autospec,
chạy cô lập không cần CSDL và không phụ thuộc mã thật của TV2.
"""
import unittest
from unittest.mock import Mock, create_autospec

from tests.unit.fakes import make_actor
from src.shared.contracts import EnrollmentQuery, HomeroomPlanner, HomeroomQuery, TripQuery
from src.shared.errors import BusinessRuleViolation, PermissionDenied, StaleState, ValidationError
from src.shared.events import EventBus, SourceDataChanged
from src.tv1.domain.children import CareNote
from src.tv1.domain.meals import CLOSED, DELIVERED, MealAdjustmentStatus, MealBatchState
from src.tv1.domain.menus import WeeklyMenu
from src.tv1.services.meals import MealService, MenuService
from src.tv1.services.opening import OpeningService

DAY = "2026-10-14"
MONDAY = "2026-10-12"
CONFIG = {
    "id": 1, "don_tu": "07:00", "don_den": "08:30", "tra_tu": "16:00", "tra_den": "17:30",
    "chot_sang": "08:30", "ban_giao": "08:45", "khoa_ngay": "09:00",
    "chot_trua": "09:30", "chot_xe": "14:00",
    "nguon_sang": "Có mặt tại mốc chốt", "nguon_trua": "Bản bàn giao", "nguon_xe": "Bản bàn giao",
}


class WeeklyMenuDomainTests(unittest.TestCase):
    """Kiểm tra biên ngày đầu tuần, phạm vi 7 ngày và vòng đời thực đơn tuần."""

    def test_week_start_accepts_monday_and_rejects_neighbors(self):
        WeeklyMenu.ensure_week_start(MONDAY)
        for bad_day in ("2026-10-11", "2026-10-13", "2026-10-18"):
            with self.subTest(bad_day=bad_day), self.assertRaises(BusinessRuleViolation):
                WeeklyMenu.ensure_week_start(bad_day)

    def test_in_week_boundary_days_0_to_6(self):
        menu = WeeklyMenu({"tuan": MONDAY, "trang_thai": "Nháp", "luc_thong_bao": None})
        menu.ensure_in_week("2026-10-12")  # ngày 0 (thứ hai)
        menu.ensure_in_week("2026-10-18")  # ngày 6 (chủ nhật)
        for outside in ("2026-10-11", "2026-10-19"):
            with self.subTest(outside=outside), self.assertRaises(BusinessRuleViolation):
                menu.ensure_in_week(outside)

    def test_lifecycle_guards_draft_approve_and_announce(self):
        draft = WeeklyMenu({"tuan": MONDAY, "trang_thai": "Nháp", "luc_thong_bao": None})
        draft.ensure_draft()
        with self.assertRaises(BusinessRuleViolation):
            draft.ensure_announceable()
        with self.assertRaises(BusinessRuleViolation):
            draft.ensure_announced()

        approved = WeeklyMenu({"tuan": MONDAY, "trang_thai": "Đã duyệt", "luc_thong_bao": None})
        approved.ensure_announceable()
        with self.assertRaises(BusinessRuleViolation):
            approved.ensure_draft()
        with self.assertRaises(BusinessRuleViolation):
            approved.ensure_announced()

        announced = WeeklyMenu({"tuan": MONDAY, "trang_thai": "Đã duyệt", "luc_thong_bao": "2026-10-12 07:30"})
        announced.ensure_announced()


class MenuServiceTests(unittest.TestCase):
    """Điều phối thực đơn (MH-10): phân quyền, Template Method duyệt, phản hồi dị ứng."""

    def setUp(self):
        self.menus = Mock()
        self.children = Mock()
        self.enrollment = create_autospec(EnrollmentQuery, instance=True)
        self.service = MenuService(self.menus, self.children, self.enrollment)

    def test_create_requires_kitchen_role_and_monday(self):
        self.menus.next_revision.return_value = 1
        self.menus.add_menu.return_value = 11
        with self.assertRaises(PermissionDenied):
            self.service.create(make_actor("gv"), {"tuan": MONDAY})
        with self.assertRaises(BusinessRuleViolation):
            self.service.create(make_actor("bep"), {"tuan": "2026-10-13"})
        result = self.service.create(make_actor("bep"), {"tuan": MONDAY})
        self.assertEqual(result, {"id": 11})
        self.menus.add_menu.assert_called_once_with(MONDAY, 1, 6)

    def test_add_meal_and_edit_dish_require_draft_within_week(self):
        self.menus.menu.return_value = {"id": 11, "tuan": MONDAY, "trang_thai": "Chờ duyệt", "luc_thong_bao": None}
        with self.assertRaises(BusinessRuleViolation):
            self.service.add_meal(make_actor("bep"), {"thucDon": 11, "ngay": DAY, "bua": "Trưa", "mon": "Cơm"})
        self.menus.menu.return_value = {"id": 11, "tuan": MONDAY, "trang_thai": "Nháp", "luc_thong_bao": None}
        with self.assertRaises(BusinessRuleViolation):
            self.service.add_meal(make_actor("bep"), {"thucDon": 11, "ngay": "2026-10-19", "bua": "Trưa", "mon": "Cơm"})
        self.menus.meal.return_value = {"id": 21, "thucDon": 11}
        self.assertEqual(self.service.edit_dish(make_actor("bep"), {"id": 21, "mon": "Cháo gà"}), {"id": 21})
        self.menus.update_dish.assert_called_once_with(21, "Cháo gà")

    def test_submit_rejects_empty_menu_and_stale_state(self):
        self.menus.menu.return_value = {"id": 11, "trang_thai": "Nháp"}
        self.menus.has_meals.return_value = False
        with self.assertRaises(BusinessRuleViolation):
            self.service.submit(make_actor("bep"), {"id": 11})
        self.menus.has_meals.return_value = True
        self.menus.menu.return_value = {"id": 11, "trang_thai": "Chờ duyệt"}
        with self.assertRaises(StaleState):
            self.service.submit(make_actor("bep"), {"id": 11})
        self.menus.menu.return_value = {"id": 11, "trang_thai": "Nháp"}
        self.service.submit(make_actor("bep"), {"id": 11})
        self.assertEqual(self.menus.update_menu.call_args.kwargs["trang_thai"], "Chờ duyệt")

    def test_menu_approval_enforces_no_self_approval_grant_and_reject_reason(self):
        pending = {"id": 11, "trang_thai": "Chờ duyệt", "nguoi_lap": 6, "nguoi_trinh": 6}
        self.menus.menu.return_value = pending
        with self.assertRaises(PermissionDenied):
            self.service.decide(make_actor("bep"), {"id": 11, "quyet_dinh": "Đã duyệt"})
        # Vai trò td nhưng thiếu mã quyền DUYET_THUC_DON bị chặn.
        with self.assertRaises(PermissionDenied):
            self.service.decide(make_actor("td", granted=()), {"id": 11, "quyet_dinh": "Đã duyệt"})
        # Từ chối không có ghi chú bị chặn; có ghi chú thì trả về Nháp.
        with self.assertRaises(BusinessRuleViolation):
            self.service.decide(make_actor("bgh"), {"id": 11, "quyet_dinh": "Từ chối"})
        self.service.decide(make_actor("td", granted=("DUYET_THUC_DON",)),
                            {"id": 11, "quyet_dinh": "Từ chối", "ghi_chu": "Bổ sung rau xanh"})
        self.assertEqual(self.menus.update_menu.call_args.kwargs["trang_thai"], "Nháp")
        self.assertEqual(self.menus.update_menu.call_args.kwargs["ghi_chu_duyet"], "Bổ sung rau xanh")

    def test_feedback_with_allergy_creates_pending_care_note(self):
        self.menus.meal.return_value = {"id": 21, "thucDon": 11, "ngay": DAY}
        self.menus.menu.return_value = {"id": 11, "tuan": MONDAY, "trang_thai": "Đã duyệt",
                                        "luc_thong_bao": "2026-10-12 07:30"}
        self.enrollment.active_placement.return_value = {"id": 5, "tre": 1, "lop": 1}
        self.menus.add_feedback.return_value = 31
        self.menus.batch_for.return_value = 41
        result = self.service.feedback(
            make_actor("gv", DAY, "08:00"),
            {"tre": 1, "bua": 21, "noi_dung": "Dị ứng tôm", "di_ung": "Có"},
        )
        self.assertEqual(result, {"id": 31, "bang_chot": 41})
        self.children.add_care_note.assert_called_once()
        self.assertEqual(self.children.add_care_note.call_args.kwargs["trang_thai"], CareNote.PENDING)
        self.assertEqual(self.children.add_care_note.call_args.kwargs["tu_ngay"], DAY)


class MealServiceMockedTv2Tests(unittest.TestCase):
    """Dịch vụ suất ăn (MH-11): giả lập TripQuery (TV2) bằng create_autospec."""

    def setUp(self):
        self.meals = Mock()
        self.menus = Mock()
        self.attendance = Mock()
        self.enrollment = create_autospec(EnrollmentQuery, instance=True)
        self.trips = create_autospec(TripQuery, instance=True)
        self.events = EventBus()
        self.service = MealService(self.meals, self.menus, self.attendance, self.enrollment, self.trips, self.events)

    def test_close_breakfast_uses_trip_query_and_excludes_early_leave(self):
        self.menus.meal.return_value = {"id": 21, "thucDon": 11, "ngay": DAY, "bua": "Sáng"}
        self.menus.menu.return_value = {"id": 11, "trang_thai": "Đã duyệt"}
        self.attendance.ensure_class_day.return_value = {"id": 3, "cauHinh": 1, "lop": 1, "ngay_hoc": DAY}
        self.attendance.config.return_value = CONFIG
        self.meals.batch_of.return_value = None
        self.meals.day_records_with_feedback.return_value = [
            {"id": 101, "luotDon": 501, "ban_giao": "Chưa ghi nhận", "gio_ve": None, "feedback": None},
            {"id": 102, "luotDon": 502, "ban_giao": "Chưa ghi nhận", "gio_ve": "08:00", "feedback": 7},
            {"id": 103, "luotDon": None, "ban_giao": "Chưa ghi nhận", "gio_ve": None, "feedback": None},
        ]
        self.trips.trip.side_effect = [
            {"id": 501, "luc_thuc_te": f"{DAY} 08:20", "luc_ghi": f"{DAY} 08:20", "luc_huy": None},
            {"id": 502, "luc_thuc_te": f"{DAY} 07:50", "luc_ghi": f"{DAY} 07:50", "luc_huy": None},
        ]
        self.enrollment.roster_size.return_value = 3
        self.meals.add_batch.return_value = 77

        result = self.service.close(make_actor("gv", DAY, "08:30"), {"lop": 1, "bua": 21})

        self.assertEqual(result, {"id": 77})
        self.assertEqual(self.meals.add_batch.call_args.kwargs["so_ban_dau"], 1)
        self.assertEqual(self.meals.add_batch.call_args.kwargs["trang_thai"], CLOSED)
        self.assertEqual(self.trips.trip.call_count, 2)
        reasons = [call.kwargs["ly_do_loai"] for call in self.meals.add_line.call_args_list]
        self.assertEqual(reasons, [None, "Về sớm", "Không có mặt tại mốc"])

    def test_close_rejects_unapproved_menu_and_duplicate_batch(self):
        self.menus.meal.return_value = {"id": 21, "thucDon": 11, "ngay": DAY, "bua": "Trưa"}
        self.menus.menu.return_value = {"id": 11, "trang_thai": "Nháp"}
        with self.assertRaises(BusinessRuleViolation):
            self.service.close(make_actor("gv", DAY, "09:30"), {"lop": 1, "bua": 21})

        self.menus.menu.return_value = {"id": 11, "trang_thai": "Đã duyệt"}
        self.attendance.ensure_class_day.return_value = {"id": 3, "cauHinh": 1, "lop": 1, "ngay_hoc": DAY}
        self.attendance.config.return_value = CONFIG
        self.meals.batch_of.return_value = {"id": 77}
        with self.assertRaises(BusinessRuleViolation):
            self.service.close(make_actor("gv", DAY, "09:30"), {"lop": 1, "bua": 21})

    def test_batch_state_and_receive_handover_publishes_d8_event(self):
        self.assertFalse(MealBatchState({"trang_thai": DELIVERED}, False).open)
        self.assertFalse(MealBatchState({"trang_thai": CLOSED}, True).open)
        self.assertTrue(MealBatchState({"trang_thai": CLOSED}, False).open)

        self.meals.batch.return_value = {"id": 77, "ngayLop": 3, "trang_thai": CLOSED}
        self.attendance.class_day.return_value = {"id": 3, "lop": 1, "ngay_hoc": DAY}
        self.meals.pending_delivery.return_value = {"ben_giao": 6, "thuc_giao": 10}
        self.meals.needed.return_value = 10
        self.meals.add_receipt.return_value = 88

        # Bên giao không được tự nhận suất của chính mình.
        with self.assertRaises(PermissionDenied):
            self.service.receive(make_actor("gv", DAY, "11:20", account_id=6), {"bangChot": 77, "thuc_nhan": 10})

        result = self.service.receive(make_actor("gv", DAY, "11:20", account_id=1), {"bangChot": 77, "thuc_nhan": 10})
        self.assertEqual(result, {"id": 88})
        self.meals.set_batch_status.assert_called_once_with(77, DELIVERED)
        self.assertEqual(self.events.published, [SourceDataChanged("D8", "Bàn giao suất")])

    def test_confirm_adjustment_blocks_self_confirmation_and_stale_row(self):
        self.meals.adjustment.return_value = {
            "id": 9, "bangChot": 77, "nguoi_de_nghi": 6, "so_de_nghi": 2,
            "chieu": "Tăng", "trang_thai": MealAdjustmentStatus.PENDING,
        }
        with self.assertRaises(PermissionDenied):
            self.service.confirm_adjustment(make_actor("bep", DAY, "10:00", account_id=6), {"id": 9, "so_xac_nhan": 1})

        self.meals.adjustment.return_value["nguoi_de_nghi"] = 1
        self.meals.adjustment.return_value["trang_thai"] = MealAdjustmentStatus.CONFIRMED
        self.meals.batch.return_value = {"id": 77, "ngayLop": 3, "trang_thai": CLOSED}
        self.attendance.class_day.return_value = {"id": 3, "lop": 1, "ngay_hoc": DAY}
        self.meals.pending_delivery.return_value = None
        self.meals.needed.return_value = 10
        self.enrollment.roster_size.return_value = 15
        with self.assertRaises(StaleState):
            self.service.confirm_adjustment(make_actor("bep", DAY, "10:00", account_id=6), {"id": 9, "so_xac_nhan": 1})


class OpeningServiceMockedTv2Tests(unittest.TestCase):
    """Dịch vụ mở lớp năm học (MH-05): giả lập HomeroomQuery và HomeroomPlanner của TV2."""

    def setUp(self):
        self.openings = Mock()
        self.placements = Mock()
        self.catalog_repo = Mock()
        self.catalog = Mock()
        self.placement_service = Mock()
        self.homerooms = create_autospec(HomeroomQuery, instance=True)
        self.planner = create_autospec(HomeroomPlanner, instance=True)
        self.events = EventBus()
        self.service = OpeningService(
            self.openings, self.placements, self.catalog_repo, self.catalog,
            self.placement_service, self.homerooms, self.planner, self.events, class_cap=35,
        )

    def test_create_inherits_source_homeroom_and_roster(self):
        self.catalog_repo.class_record.return_value = {"id": 1, "nam_hoc": "2026-2027"}
        self.homerooms.homeroom_line.return_value = {"id": 40, "giaoVien": 3}
        self.catalog.create_class.return_value = {"id": 10, "term": 20}
        self.openings.add.return_value = 50
        self.placements.roster.return_value = [{"id": 1, "tre": 101}, {"id": 2, "tre": 102}]
        self.openings.has_child.return_value = False

        res = self.service.create(
            make_actor("vp", "2027-07-01"),
            {"ma": "ML-27", "ma_lop": "L2", "nam_hoc": "2027-2028", "nhom_tuoi": "Lá",
             "chi_tieu": 30, "ngay_hieu_luc": "2027-08-01", "lopNguon": 1},
        )
        self.assertEqual(res, {"id": 50, "lop": 10, "so_tre": 2, "gvcn": 3})
        self.homerooms.homeroom_line.assert_called_once_with(1, "2027-07-01")
        self.assertEqual(self.openings.add_line.call_count, 2)

    def test_submit_proposes_homeroom_via_tv2_contract_and_checks_enrollment(self):
        record = {"id": 50, "ma": "ML-27", "lop": 10, "lopNguon": 1, "hieuLuc": 20,
                  "ngay_hieu_luc": "2027-08-01", "gvcn": 3, "trang_thai": "Nháp", "phuongAn": None}
        self.openings.get.return_value = record
        self.placements.roster.return_value = []
        self.openings.lines.return_value = [{"id": 1, "tre": 101, "ma": "T01", "xu_ly": "Chuyển tiếp", "lopDich": None}]
        self.catalog_repo.class_term.return_value = {"chi_tieu": 30}
        # Trẻ 101 không còn học ở lớp nguồn ngày 31/07 -> bị chặn trước khi trình.
        self.placements.active_placement.return_value = None
        with self.assertRaises(BusinessRuleViolation):
            self.service.submit(make_actor("vp", "2027-07-15"), {"id": 50})

        # Trẻ còn học đúng lớp nguồn -> gọi HomeroomPlanner.propose_homeroom của TV2.
        self.placements.active_placement.return_value = {"id": 1, "lop": 1}
        self.catalog_repo.class_record.return_value = {"id": 10, "nam_hoc": "2027-2028"}
        self.homerooms.homeroom_line.return_value = {"id": 40, "ca": "Ngày", "bat_dau": "07:00", "ket_thuc": "17:30"}
        self.planner.propose_homeroom.return_value = {"id": 60, "warning": ""}
        res = self.service.submit(make_actor("vp", "2027-07-15"), {"id": 50})
        self.assertEqual(res, {"id": 50, "phuongAn": 60, "warning": ""})
        self.planner.propose_homeroom.assert_called_once()
        self.assertEqual(self.openings.update.call_args.kwargs["trang_thai"], "Chờ duyệt")

    def test_decide_validates_decision_number_and_activates_only_when_homeroom_ready(self):
        pending = {"id": 50, "ma": "ML-27", "lop": 10, "lopNguon": 1, "hieuLuc": 20, "nguoi_lap": 7,
                   "ngay_hieu_luc": "2027-08-01", "gvcn": 3, "trang_thai": "Chờ duyệt", "luc_kich_hoat": None}
        approved_waiting = dict(pending, trang_thai="Đã duyệt")
        self.openings.get.side_effect = [pending, pending, approved_waiting, approved_waiting]
        self.openings.lines.return_value = []
        self.catalog_repo.class_term.return_value = {"chi_tieu": 30, "quyet_dinh": "Chưa duyệt"}
        self.homerooms.homeroom_line.return_value = None  # MH-07 chưa duyệt GVCN

        with self.assertRaises(ValidationError):
            self.service.decide(make_actor("bgh", "2027-07-20"), {"id": 50, "quyet_dinh": "Đã duyệt"})

        res = self.service.decide(make_actor("bgh", "2027-07-20"),
                                  {"id": 50, "quyet_dinh": "Đã duyệt", "so_quyet_dinh": "QD-2027/01"})
        self.assertFalse(res["van_hanh"])
        self.assertIn("MH-07", res["warning"])
        self.assertEqual(self.events.published, [])

    def test_homeroom_decided_triggers_activation_and_publishes_d3_event(self):
        record = {"id": 50, "ma": "ML-27", "lop": 10, "lopNguon": 1, "hieuLuc": 20, "nguoi_lap": 7,
                  "ngay_hieu_luc": "2027-08-01", "trang_thai": "Đã duyệt", "luc_kich_hoat": None}
        self.openings.waiting_for_homeroom.return_value = [record]
        self.homerooms.homeroom_line.return_value = {"id": 99, "giaoVien": 3}
        self.openings.lines.return_value = [
            {"id": 1, "tre": 101, "ma": "T01", "xu_ly": "Chuyển tiếp", "lopDich": None, "ghi_chu": None},
            {"id": 2, "tre": 102, "ma": "T02", "xu_ly": "Thôi học", "lopDich": None, "ghi_chu": "Chuyển trường"},
        ]
        self.catalog_repo.class_term.return_value = {"chi_tieu": 30}
        self.placements.active_placement.side_effect = [
            {"id": 1, "lop": 1},  # check_lines cho T01
            None,                 # T02 đã nghỉ trước ngày hiệu lực -> bỏ qua không tạo biến động thừa
        ]
        self.placements.add.return_value = 301

        self.service.homeroom_decided(make_actor("bgh", "2027-07-21"), [10])

        self.placements.add.assert_called_once()
        self.assertEqual(self.placements.add.call_args.kwargs["lop"], 10)
        self.placement_service.approval.decide.assert_called_once()
        self.openings.update_line.assert_called_once_with(1, xepLop=301)
        self.assertEqual(self.events.published, [SourceDataChanged("D3", "Mở lớp năm học")])


if __name__ == "__main__":
    unittest.main()
