"""Mẫu Command: mỗi thao tác trên màn hình là một ActionSpec.

ActionSpec biết tiêu đề, vai trò được phép, các trường nhập và đích xử lý
("dịch vụ.phương thức"). Tầng giao diện chỉ gọi ActionCatalog, không biết lớp
dịch vụ cụ thể nào xử lý.
"""
import re

from .dates import parse_day, parse_month, parse_time
from .errors import NotFound, valid

MAX_NUMBER = 999_999_999_999
_DIGITS = re.compile(r"[0-9]{1,12}")
KINDS = {"text", "number", "count", "date", "time", "month", "password", "select"}


class FieldSpec:
    """Một trường nhập. Tên kết thúc bằng '?' là không bắt buộc."""

    def __init__(self, key, label, kind="text", text_limit=2000):
        options = None
        if isinstance(kind, (tuple, list)):
            options, kind = tuple(kind), "select"
        if kind not in KINDS:
            raise ValueError(f"Kiểu trường không hỗ trợ: {kind}")
        self.name = key.rstrip("?")
        self.label = label
        self.required = not key.endswith("?")
        self.kind = kind
        self.options = options
        self.text_limit = text_limit

    def describe(self):
        spec = {"name": self.name, "label": self.label, "required": self.required, "type": self.kind}
        if self.options is not None:
            spec["options"] = list(self.options)
        return spec

    def clean(self, value):
        """Trả về giá trị đã chuẩn hóa, None nếu trống mà không bắt buộc."""
        if isinstance(value, str):
            value = value.strip()
        if value is None or value == "":
            valid(not self.required, f"Thiếu {self.label}.")
            return None
        if self.kind in ("number", "count"):
            if isinstance(value, str) and _DIGITS.fullmatch(value):
                value = int(value)
            lowest = 1 if self.kind == "number" else 0
            valid(type(value) is int and lowest <= value <= MAX_NUMBER, f"{self.label} phải là số nguyên hợp lệ.")
            return value
        valid(isinstance(value, str) and len(value) <= self.text_limit, f"{self.label} không hợp lệ.")
        if self.kind == "select":
            valid(value in self.options, f"{self.label} không hợp lệ.")
        elif self.kind == "date":
            parse_day(value)
        elif self.kind == "time":
            parse_time(value)
        elif self.kind == "month":
            parse_month(value)
        return value


class ActionSpec:
    """Mô tả một lệnh: màn hình, khóa, tiêu đề, vai trò, trường nhập, đích xử lý."""

    def __init__(self, screen, key, title, roles, fields, target):
        self.screen, self.key, self.title = screen, key, title
        self.roles = frozenset(roles.split()) if isinstance(roles, str) else frozenset(roles)
        self.fields = [f if isinstance(f, FieldSpec) else FieldSpec(*f) for f in fields]
        service, _, method = target.partition(".")
        if not service or not method:
            raise ValueError("Đích xử lý phải có dạng dịch_vụ.phương_thức.")
        self.service, self.method = service, method

    def clean(self, values):
        valid(isinstance(values, dict), "Dữ liệu yêu cầu không hợp lệ.")
        result = {}
        for spec in self.fields:
            value = spec.clean(values.get(spec.name))
            if value is not None:
                result[spec.name] = value
        return result

    def describe(self):
        return {"key": self.key, "title": self.title, "fields": [f.describe() for f in self.fields]}


class ActionCatalog:
    """Sổ đăng ký lệnh. Hai lệnh không được trùng (màn hình, khóa)."""

    def __init__(self, text_limit=2000):
        self._specs = {}
        self.text_limit = text_limit

    def register(self, *specs):
        for spec in specs:
            key = (spec.screen, spec.key)
            if key in self._specs:
                raise ValueError(f"Lệnh trùng: MH-{spec.screen} {spec.key}")
            for field in spec.fields:
                field.text_limit = self.text_limit
            self._specs[key] = spec
        return self

    def find(self, screen, key):
        spec = self._specs.get((screen, key))
        if spec is None:
            raise NotFound("Thao tác không tồn tại.")
        return spec

    def visible(self, screen, role):
        return [spec.describe() for (s, _), spec in self._specs.items() if s == screen and role in spec.roles]

    def __iter__(self):
        return iter(self._specs.values())

    def __len__(self):
        return len(self._specs)


def action(screen, key, title, roles, target, *fields):
    """Viết tắt khi khai báo lệnh trong từng dịch vụ."""
    return ActionSpec(screen, key, title, roles, fields, target)


def id_field(label):
    return ("id", label, "number")


# Trường dùng lại nhiều lần.
APPROVED, REJECTED, PENDING, DRAFT = "Đã duyệt", "Từ chối", "Chờ duyệt", "Nháp"
DECISION = ("quyet_dinh", "Quyết định", (APPROVED, REJECTED))
START = ("tu_ngay", "Từ ngày", "date")
END = ("den_ngay?", "Đến hết ngày", "date")
END_REQUIRED = ("den_ngay", "Đến hết ngày", "date")
REASON = ("ly_do", "Lý do")
CHILD = ("tre", "ID trẻ", "number")
CLASS = ("lop", "ID lớp", "number")
BGH = "bgh deputy"
GV = "gv gv2 gv3"
