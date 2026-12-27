"""Mẫu Command: mỗi thao tác trên màn hình là một ActionSpec.

ActionSpec biết tiêu đề, vai trò được phép, các trường nhập và đích xử lý
("dịch vụ.phương thức"). Tầng giao diện chỉ gọi ActionCatalog, không biết lớp
dịch vụ cụ thể nào xử lý.
"""
import base64
import re

from .dates import parse_day, parse_month, parse_time
from .errors import NotFound, ValidationError, valid
from .statuses import ApprovalStatus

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

    @property
    def upload_bytes(self):
        """Phần thân yêu cầu trường này cần thêm để chở tệp; 0 nếu không có tệp."""
        return 0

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
            valid(not self.required, f"Thiếu {self.label}.", self.name)
            return None
        if self.kind in ("number", "count"):
            if isinstance(value, str) and _DIGITS.fullmatch(value):
                value = int(value)
            lowest = 1 if self.kind == "number" else 0
            valid(type(value) is int and lowest <= value <= MAX_NUMBER, f"{self.label} phải là số nguyên hợp lệ.",
                  self.name)
            return value
        valid(isinstance(value, str) and len(value) <= self.text_limit, f"{self.label} không hợp lệ.", self.name)
        if self.kind == "select":
            valid(value in self.options, f"{self.label} không hợp lệ.", self.name)
        else:
            parse = {"date": parse_day, "time": parse_time, "month": parse_month}.get(self.kind)
            try:
                if parse:
                    parse(value)
            except ValidationError as error:
                raise ValidationError(str(error), field=self.name) from error
        return value


class FileField(FieldSpec):
    """Nội dung một tệp gửi dạng base64; làm sạch xong trả về bytes trong giới hạn kích thước."""

    def __init__(self, key, label, max_bytes):
        super().__init__(key, label)
        self.kind, self.max_bytes = "file", max_bytes

    @property
    def upload_bytes(self):
        return (self.max_bytes + 2) // 3 * 4

    def describe(self):
        return {**super().describe(), "max_bytes": self.max_bytes}

    def clean(self, value):
        if value is None or value == "":
            valid(not self.required, f"Thiếu {self.label} hoặc tệp rỗng.", self.name)
            return None
        too_large = f"{self.label} vượt {self.max_bytes // 1024} KB."
        valid(isinstance(value, str), f"{self.label} không hợp lệ.", self.name)
        valid(len(value) <= self.upload_bytes, too_large, self.name)
        try:
            content = base64.b64decode(value, validate=True)
        except ValueError as error:
            raise ValidationError(f"{self.label} không hợp lệ.", field=self.name) from error
        valid(content, f"Thiếu {self.label} hoặc tệp rỗng.", self.name)
        valid(len(content) <= self.max_bytes, too_large, self.name)
        return content


class RowsField(FieldSpec):
    """Danh sách dòng con nhập cùng một lệnh (ví dụ các giấy tờ của một hồ sơ).

    Mỗi dòng là một đối tượng JSON, làm sạch theo các trường con; lỗi nêu số dòng.
    """

    def __init__(self, key, label, fields, max_rows=20):
        super().__init__(key, label)
        self.kind = "rows"
        self.fields = [field if isinstance(field, FieldSpec) else FieldSpec(*field) for field in fields]
        self.text_limit = self._text_limit
        self.max_rows = max_rows

    @property
    def text_limit(self):
        return self._text_limit

    @text_limit.setter
    def text_limit(self, value):
        self._text_limit = value
        for field in getattr(self, "fields", ()):
            field.text_limit = value

    @property
    def upload_bytes(self):
        return self.max_rows * sum(field.upload_bytes for field in self.fields)

    def describe(self):
        return {**super().describe(), "max_rows": self.max_rows, "fields": [field.describe() for field in self.fields]}

    def clean(self, value):
        if value is None or value == [] or isinstance(value, str) and not value.strip():
            valid(not self.required, f"Thiếu {self.label}.", self.name)
            return None
        valid(isinstance(value, list) and len(value) <= self.max_rows,
              f"{self.label} tối đa {self.max_rows} dòng.", self.name)
        rows = []
        for number, row in enumerate(value, 1):
            valid(isinstance(row, dict), f"{self.label} dòng {number} không hợp lệ.", self.name)
            cleaned = {}
            for field in self.fields:
                try:
                    item = field.clean(row.get(field.name))
                except ValidationError as error:
                    raise ValidationError(f"{self.label} dòng {number}: {error}", field=self.name) from error
                if item is not None:
                    cleaned[field.name] = item
            rows.append(cleaned)
        return rows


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

    @property
    def upload_bytes(self):
        return sum(field.upload_bytes for field in self.fields)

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

    def upload_bytes(self, screen, key):
        spec = self._specs.get((screen, key))
        return spec.upload_bytes if spec else 0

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
DRAFT, PENDING, APPROVED, REJECTED = ApprovalStatus
DECISION = ("quyet_dinh", "Quyết định", (APPROVED, REJECTED))
START = ("tu_ngay", "Từ ngày", "date")
END = ("den_ngay?", "Đến hết ngày", "date")
END_REQUIRED = ("den_ngay", "Đến hết ngày", "date")
REASON = ("ly_do", "Lý do")
CHILD = ("tre", "ID trẻ", "number")
CLASS = ("lop", "ID lớp", "number")
BGH = "bgh deputy"
GV = "gv gv2 gv3"
