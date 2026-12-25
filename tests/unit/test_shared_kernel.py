"""TV2 - Unit test lõi dùng chung: ngày giờ, trường nhập, RBAC, Template Method, Observer, cây ngoại lệ.

Mỗi ca theo AAA (Arrange - Act - Assert); ca biên ghi rõ giá trị ngay dưới, tại và trên biên.
"""
import unittest
from unittest.mock import Mock

from tests.unit.fakes import make_actor
from src.shared import dates
from src.shared.approval import ApprovalWorkflow
from src.shared.commands import ActionCatalog, ActionSpec, FieldSpec
from src.shared.contracts import WorkStatus
from src.shared.errors import (AuthenticationError, BusinessRuleViolation, InfrastructureError, NotFound,
                               PermissionDenied, ValidationError, DataIntegrityError)
from src.shared.events import DomainEvent, EventBus, SourceDataChanged
from src.shared.security import ActorFactory, require_active_child


class DateBoundaries(unittest.TestCase):
    def test_parse_day_accepts_only_exact_iso(self):
        # Arrange
        good = ["2026-10-12", "2028-02-29", "2026-12-31", "2026-01-01"]
        bad = ["2026-1-5", "2026-02-29", "2026-13-01", "2026-00-10", "", None, 20261012, "2026-10-12 ", "12/10/2026"]
        # Act + Assert
        for value in good:
            self.assertEqual(dates.parse_day(value), value)
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValidationError):
                dates.parse_day(value)

    def test_parse_time_minute_precision(self):
        for value in ("00:00", "09:00", "23:59"):
            self.assertEqual(dates.parse_time(value), value)
        for value in ("24:00", "9:00", "09:00:00", "09:60", "09:00+07:00", "", None):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                dates.parse_time(value)

    def test_month_parsing_and_rollover(self):
        self.assertEqual(dates.month_after("2026-12"), "2027-01")
        self.assertEqual(dates.month_after("2026-01"), "2026-02")
        self.assertEqual(dates.month_bounds("2028-02"), ("2028-02-01", "2028-02-29"))
        self.assertEqual(dates.month_bounds("2026-02"), ("2026-02-01", "2026-02-28"))
        for value in ("2026-00", "2026-13", "2026-1", "202610", None):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                dates.parse_month(value)

    def test_end_exclusive_helpers(self):
        self.assertEqual(dates.next_day("2026-12-31"), "2027-01-01")
        self.assertEqual(dates.previous_day("2027-03-01"), "2027-02-28")
        self.assertEqual(dates.next_day("2028-02-28"), "2028-02-29")

    def test_weekdays_between_is_end_exclusive(self):
        # Thứ hai 12/10 -> thứ hai 19/10: 5 ngày làm việc; khoảng rỗng và đảo ngược là 0.
        self.assertEqual(dates.weekdays_between("2026-10-12", "2026-10-19"), 5)
        self.assertEqual(dates.weekdays_between("2026-10-17", "2026-10-19"), 0)  # thứ bảy, chủ nhật
        self.assertEqual(dates.weekdays_between("2026-10-12", "2026-10-12"), 0)
        self.assertEqual(dates.weekdays_between("2026-10-19", "2026-10-12"), 0)
        self.assertEqual(list(dates.each_day("2026-10-12", "2026-10-12")), [])


class FieldCleaning(unittest.TestCase):
    def test_number_field_boundaries(self):
        field = FieldSpec("so_tien", "Số tiền", "number")
        self.assertEqual(field.clean(1), 1)
        self.assertEqual(field.clean("007"), 7)
        self.assertEqual(field.clean(999_999_999_999), 999_999_999_999)
        for value in (0, -1, 10 ** 12, 1.5, True, "1e3", "-5", "1 000", [1]):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                field.clean(value)

    def test_count_field_allows_zero(self):
        field = FieldSpec("so_xac_nhan", "Số suất", "count")
        self.assertEqual(field.clean(0), 0)
        self.assertEqual(field.clean("0"), 0)
        with self.assertRaises(ValidationError):
            field.clean(-1)

    def test_text_limit_and_optional(self):
        field = FieldSpec("ghi_chu?", "Ghi chú", text_limit=5)
        self.assertIsNone(field.clean(None))
        self.assertIsNone(field.clean("   "))
        self.assertEqual(field.clean("  12345 "), "12345")
        with self.assertRaises(ValidationError):
            field.clean("123456")
        with self.assertRaises(ValidationError):
            FieldSpec("ly_do", "Lý do").clean("")

    def test_select_date_month_fields(self):
        self.assertEqual(FieldSpec("loai", "Loại", ("Đón", "Trả")).clean("Trả"), "Trả")
        with self.assertRaises(ValidationError):
            FieldSpec("loai", "Loại", ("Đón", "Trả")).clean("trả")
        with self.assertRaises(ValidationError):
            FieldSpec("tu_ngay", "Từ ngày", "date").clean("2026-02-30")
        with self.assertRaises(ValidationError):
            FieldSpec("ky", "Kỳ", "month").clean("2026-13")
        with self.assertRaises(ValueError):
            FieldSpec("x", "X", "unknown")

    def test_catalog_registration_and_lookup(self):
        catalog = ActionCatalog(text_limit=10)
        spec = ActionSpec("05", "placement", "Trình", "vp", [("ly_do", "Lý do")], "placement.submit")
        catalog.register(spec)
        self.assertIs(catalog.find("05", "placement"), spec)
        self.assertEqual(spec.fields[0].text_limit, 10)
        self.assertEqual([a["key"] for a in catalog.visible("05", "vp")], ["placement"])
        self.assertEqual(catalog.visible("05", "gv"), [])
        with self.assertRaises(ValueError):
            catalog.register(spec)
        with self.assertRaises(NotFound):
            catalog.find("05", "missing")
        with self.assertRaises(ValueError):
            ActionSpec("05", "x", "X", "vp", [], "no_method")
        with self.assertRaises(ValidationError):
            spec.clean(["not", "dict"])


class ActorRbac(unittest.TestCase):
    def test_unknown_role_and_locked_account(self):
        with self.assertRaises(PermissionDenied):
            make_actor("hacker")
        with self.assertRaises(PermissionDenied):
            make_actor("vp", status="Khóa")

    def test_screen_permissions(self):
        actor = make_actor("kt")
        actor.allow_screen("13")
        with self.assertRaises(PermissionDenied):
            actor.allow_screen("08")
        with self.assertRaises(NotFound):
            actor.allow_screen("15")

    def test_granted_role_needs_live_grant(self):
        make_actor("truc", granted=True).allow_screen("08")
        with self.assertRaises(PermissionDenied):
            make_actor("truc", granted=False).allow_screen("08")

    def test_class_scope_by_role(self):
        teacher = make_actor("gv", teaching=False)
        self.assertFalse(teacher.group_allowed(1))
        teacher._teaching.is_teaching.assert_called_once_with(1, 1, "2026-10-12", None)
        self.assertTrue(make_actor("bgh", teaching=False).group_allowed(1))
        with self.assertRaises(PermissionDenied):
            make_actor("bgh").require_group(None)

    def test_require_active_child_uses_enrollment_contract(self):
        enrollment = Mock()
        enrollment.active_placement.return_value = None
        with self.assertRaises(BusinessRuleViolation):
            require_active_child(make_actor("gv"), enrollment, 1)
        enrollment.active_placement.return_value = {"lop": 2}
        with self.assertRaises(PermissionDenied):
            require_active_child(make_actor("gv", teaching=False), enrollment, 1)

    def test_factory_checks_session_owner(self):
        accounts = Mock()
        accounts.account.return_value = {"id": 7, "nhanSu": 7, "trang_thai": "Hoạt động",
                                         "vai_tro_co_ban": "vp", "he_thong_con": ["kt"]}
        staffing = Mock()
        staffing.work_status.return_value = WorkStatus("Đang làm")
        factory = ActorFactory(accounts, Mock(), Mock(), staffing)
        for role in ("vp", "kt"):
            actor = factory.build(role, "2026-10-12", "08:00", session_account=7)
            self.assertEqual((actor.id, actor.role), (7, role))
        self.assertEqual(factory.build(None, "2026-10-12", "08:00", session_account=7).role, "vp")
        for status in ("Tạm nghỉ", "Nghỉ"):
            staffing.work_status.return_value = WorkStatus(status)
            with self.subTest(status=status), self.assertRaises(AuthenticationError):
                factory.build("vp", "2026-10-12", "08:00", session_account=7)
        staffing.work_status.return_value = WorkStatus()
        with self.assertRaises(PermissionDenied):
            factory.build("bep", "2026-10-12", "08:00", session_account=7)
        accounts.account.return_value = None
        with self.assertRaises(NotFound):
            factory.build("vp", "2026-10-12", "08:00")


class FakeApproval(ApprovalWorkflow):
    """Lớp con tối thiểu để kiểm tra khung Template Method."""

    def __init__(self, record):
        self.record, self.saved, self.calls = record, None, []

    def load(self, record_id):
        return self.record

    def creators(self, record):
        return (record["nguoi_lap"],)

    def before_approve(self, actor, record):
        self.calls.append("before")

    def save(self, actor, record, status, reason):
        self.saved = (status, reason)

    def after_decision(self, actor, record, approved):
        self.calls.append("after")


class TemplateMethodApproval(unittest.TestCase):
    def test_approve_runs_steps_in_order(self):
        workflow = FakeApproval({"id": 1, "nguoi_lap": 7, "trang_thai": "Chờ duyệt"})
        self.assertEqual(workflow.decide(make_actor("bgh"), 1, "Đã duyệt"), {"id": 1})
        self.assertEqual(workflow.saved, ("Đã duyệt", None))
        self.assertEqual(workflow.calls, ["before", "after"])

    def test_guards(self):
        own = FakeApproval({"id": 1, "nguoi_lap": 2, "trang_thai": "Chờ duyệt"})
        with self.assertRaises(PermissionDenied):
            own.decide(make_actor("bgh"), 1, "Đã duyệt")
        no_reason = FakeApproval({"id": 1, "nguoi_lap": 7, "trang_thai": "Chờ duyệt"})
        with self.assertRaises(BusinessRuleViolation):
            no_reason.decide(make_actor("bgh"), 1, "Từ chối")
        self.assertIsNone(no_reason.saved)
        stale = FakeApproval({"id": 1, "nguoi_lap": 7, "trang_thai": "Đã duyệt"})
        with self.assertRaises(BusinessRuleViolation):
            stale.decide(make_actor("bgh"), 1, "Đã duyệt")
        rejected = FakeApproval({"id": 1, "nguoi_lap": 7, "trang_thai": "Chờ duyệt"})
        rejected.decide(make_actor("bgh"), 1, "Từ chối", "Sai số")
        self.assertEqual(rejected.saved, ("Từ chối", "Sai số"))
        self.assertEqual(rejected.calls, ["after"])


class ObserverBus(unittest.TestCase):
    def test_publish_order_and_type_filter(self):
        bus, seen = EventBus(), []
        bus.subscribe(SourceDataChanged, lambda e: seen.append(("a", e.store)))
        bus.subscribe(DomainEvent, lambda e: seen.append(("b", type(e).__name__)))
        bus.publish(SourceDataChanged("D4"))
        self.assertEqual(seen, [("a", "D4"), ("b", "SourceDataChanged")])
        self.assertEqual(bus.handler_count(SourceDataChanged), 1)

    def test_errors_propagate_and_bad_input_rejected(self):
        bus = EventBus()
        bus.subscribe(SourceDataChanged, Mock(side_effect=BusinessRuleViolation("chặn")))
        with self.assertRaises(BusinessRuleViolation):
            bus.publish(SourceDataChanged("D3"))
        with self.assertRaises(TypeError):
            bus.subscribe(str, print)
        with self.assertRaises(TypeError):
            bus.subscribe(SourceDataChanged, "not callable")
        with self.assertRaises(TypeError):
            bus.publish("D3")


class ErrorTree(unittest.TestCase):
    def test_status_codes_and_integrity_message(self):
        self.assertEqual([ValidationError("x").status, AuthenticationError("x").status, PermissionDenied("x").status,
                          NotFound("x").status, BusinessRuleViolation("x").status, InfrastructureError("x").status],
                         [400, 401, 403, 404, 409, 503])
        self.assertEqual(str(DataIntegrityError.from_database("UNIQUE constraint failed: TRE.ma")),
                         DataIntegrityError.GENERIC)
        self.assertEqual(str(DataIntegrityError.from_database("Còn lượt trả chưa hủy")), "Còn lượt trả chưa hủy")


if __name__ == "__main__":
    unittest.main()
