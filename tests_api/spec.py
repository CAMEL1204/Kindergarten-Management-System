"""Danh mục lệnh và màn hình đọc từ mã nguồn để sinh test ma trận tự động."""
import harness  # noqa: F401  (đưa ROOT vào sys.path)
from src.app import ACTION_MODULES
from src.shared.commands import ActionCatalog, RowsField
from src.shared.security import GRANTED_ROLES, ROLES, SCREENS, screen_roles

CATALOG = ActionCatalog(2000)
for _module in ACTION_MODULES:
    CATALOG.register(*_module.ACTIONS)

ALL_ROLES = list(ROLES)
ACTIONS = sorted(((spec.screen, spec.key) for spec in CATALOG))
SPECS = {(spec.screen, spec.key): spec for spec in CATALOG}


def action_id(pair):
    return f"MH{pair[0]}.{pair[1]}"


def placeholder(field):
    """Giá trị hợp lệ về kiểu cho một trường (chưa chắc hợp lệ về nghiệp vụ)."""
    if isinstance(field, RowsField):
        return [{sub.name: placeholder(sub) for sub in field.fields if sub.required}]
    return {"number": 1, "count": 0, "date": "2026-10-12", "time": "08:00", "month": "2026-10",
            "select": field.options[0] if field.options else None}.get(field.kind, "mau")


def base_body(spec):
    return {field.name: placeholder(field) for field in spec.fields}


def pick_role(spec):
    """Một vai trò được phép, ưu tiên vai trò cơ bản (không cần quyền cấp riêng)."""
    for role in ALL_ROLES:
        if role in spec.roles and role not in GRANTED_ROLES:
            return role
    return sorted(spec.roles)[0]
