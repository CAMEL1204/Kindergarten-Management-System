"""Enum trạng thái khớp ràng buộc CSDL và đóng gói bất biến của mọi lớp miền (tiêu chí 3.2, 4.4)."""
import ast
import importlib
import json
import re
import unittest
from pathlib import Path

from src.shared.immutable import immutable, read_only
from src.shared.statuses import (AccountStatus, ApprovalStatus, AttendanceResult, ConfirmationStatus, StaffStatus,
                                 StatusText)
from src.tv1.domain.accounts import Account, OneTimeCode
from src.tv1.domain.attendance import DailyAttendance, DayStatus
from src.tv1.domain.catalog import ClassStatus
from src.tv1.domain.children import IntakeChecklist
from src.tv1.domain.meals import MealAdjustmentStatus, MealBatchStatus
from src.tv1.domain.placement import ClassCapacity, PlacementChange, SchoolCalendar
from src.tv2.domain.handoff import TripRecord, TripStatus
from src.tv2.domain.reports import ReportStatus
from src.tv2.domain.scheduling import AssignmentLine

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = (ROOT / "database/schema_sqlite.sql").read_text(encoding="utf-8")
COLUMNS = (
    (ApprovalStatus, "DOT_TIEP_NHAN", "trang_thai"), (AccountStatus, "TAI_KHOAN", "trang_thai"),
    (StaffStatus, "BIEN_DONG_NHAN_SU", "trang_thai"), (AttendanceResult, "CHUYEN_CAN_NGAY", "ket_qua"),
    (ClassStatus, "HIEU_LUC_LOP", "trang_thai"),
    (ConfirmationStatus, "LUU_Y", "trang_thai"), (MealBatchStatus, "CHOT_SUAT", "trang_thai"),
    (MealAdjustmentStatus, "DIEU_CHINH_SUAT", "trang_thai"), (TripStatus, "LUOT_GIAO_NHAN", "trang_thai"),
    (ReportStatus, "PHIEN_BAN_BAO_CAO", "trang_thai"),
)


def allowed_values(table, column):
    body = re.search(rf"CREATE TABLE {table} \((.*?)\n\);?", SCHEMA, re.DOTALL).group(1)
    return set(re.findall(r"'([^']+)'", re.search(rf"\b{column} IN \(([^)]*)\)", body).group(1)))


def domain_modules():
    return [importlib.import_module(".".join(path.relative_to(ROOT).with_suffix("").parts))
            for side in ("tv1", "tv2") for path in sorted((ROOT / "src" / side / "domain").glob("*.py"))
            if path.stem != "__init__"]


class Statuses(unittest.TestCase):
    def test_enum_values_equal_the_database_check(self):
        for status, table, column in COLUMNS:
            with self.subTest(enum=status.__name__):
                self.assertEqual(set(status), allowed_values(table, column))
        # Kỳ chuyên cần tự suy ra từ lịch, nên mã không ghi "Khóa kỳ" vào ngày lớp.
        self.assertEqual(allowed_values("NGAY_LOP", "trang_thai") - set(DayStatus), {"Khóa kỳ"})

    def test_short_names_point_to_the_member_of_the_same_name(self):
        """APPROVED, SENT, OPEN... lấy bằng cách mở gói Enum, đổi thứ tự thành viên là ca này đỏ."""
        checked = 0
        for module in [importlib.import_module("src.shared.commands"), *domain_modules()]:
            for name, value in vars(module).items():
                if isinstance(value, StatusText):
                    checked += 1
                    with self.subTest(module=module.__name__, name=name):
                        self.assertEqual(name, value.name)
        self.assertGreaterEqual(checked, 25)

    def test_member_behaves_as_its_vietnamese_text(self):
        approved = ApprovalStatus.APPROVED
        self.assertEqual((str(approved), f"{approved}", "Bảng " + approved), ("Đã duyệt", "Đã duyệt", "Bảng Đã duyệt"))
        self.assertEqual(json.loads(json.dumps({"trang_thai": approved})), {"trang_thai": "Đã duyệt"})
        self.assertIn("Đã duyệt", {approved})
        with self.assertRaises(ValueError):
            ApprovalStatus("Đã Duyệt")


class Encapsulation(unittest.TestCase):
    def test_no_domain_class_leaves_a_public_attribute_open(self):
        """Quét mọi lớp miền: lớp nào gán thuộc tính công khai trong __init__ thì phải chặn gán lại."""
        guarded = 0
        for module in domain_modules():
            for node in ast.parse(Path(module.__file__).read_text(encoding="utf-8")).body:
                if not isinstance(node, ast.ClassDef):
                    continue
                public = {item.attr for item in ast.walk(node) if isinstance(item, ast.Attribute)
                          and isinstance(item.ctx, ast.Store) and ast.unparse(item.value) == "self"
                          and not item.attr.startswith("_")}
                if public:
                    guarded += 1
                    with self.subTest(lop=node.name, thuoc_tinh=sorted(public)):
                        self.assertIsNot(getattr(module, node.name).__setattr__, object.__setattr__)
        self.assertGreaterEqual(guarded, 25)

    def test_valid_object_cannot_be_turned_invalid(self):
        samples = ((ClassCapacity(35), "cap", 99), (PlacementChange("Xếp mới", 1, "2026-10-20"), "group", None),
                   (TripRecord("Đón", "08:00", "08:05", "2026-10-14"), "stamp", "2026-10-14 23:59"),
                   (Account(6, "bep", "Hoạt động"), "status", "Khóa"), (OneTimeCode(1, "123456", 10, 2), "attempts_left", 99))
        for target, name, value in samples:
            before = getattr(target, name)
            with self.subTest(lop=type(target).__name__):
                with self.assertRaises(AttributeError):
                    setattr(target, name, value)
                with self.assertRaises(AttributeError):
                    delattr(target, name)
                self.assertEqual(getattr(target, name), before)

    def test_inner_collections_are_read_only(self):
        config = {"khoa_ngay": "09:00", "ban_giao": "08:45"}
        rules = DailyAttendance({"trang_thai": "Mở"}, config, "08:59")
        with self.assertRaises(TypeError):
            rules.config["khoa_ngay"] = "23:00"
        config["khoa_ngay"] = "07:00"  # Sửa dòng gốc bên ngoài cũng không đổi đối tượng đã tạo.
        self.assertTrue(rules.editable)
        line = AssignmentLine({"bat_dau": "07:00", "ket_thuc": "11:00", "tu_ngay": "2026-10-20", "vai_tro": "Phụ lớp"})
        with self.assertRaises(TypeError):
            line.values["ket_thuc"] = "06:00"
        self.assertIsInstance(SchoolCalendar([("2026-10-19", None)]).holidays, tuple)
        self.assertEqual(IntakeChecklist(True, False, [], "2026-10-20").items, ())
        self.assertEqual(IntakeChecklist(False, False, [], "2026-10-20").items,
                         ("Giám hộ chính", "Phiếu đăng ký", "Khai sinh", "Thỏa thuận nhập học"))

    def test_decorator_allows_first_assignment_only(self):
        @immutable
        class Sample:
            LIMIT = 5

            def __init__(self):
                self.value = None

        sample = Sample()
        for name in ("value", "LIMIT", "__init__"):
            with self.subTest(name=name), self.assertRaises(AttributeError):
                setattr(sample, name, 1)
        self.assertEqual(dict(read_only({})), {})


if __name__ == "__main__":
    unittest.main()
