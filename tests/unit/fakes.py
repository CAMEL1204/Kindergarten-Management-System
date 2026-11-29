"""Đối tượng giả dùng chung cho unit test (không mở SQLite)."""
from unittest.mock import create_autospec

from src.shared.contracts import GrantQuery, TeachingScope
from src.shared.security import ROLES, Actor


def make_actor(role="vp", day="2026-10-12", hour="16:15", *, granted=True, teaching=True, status="Hoạt động",
               account_id=None, staff=None):
    """Actor thật với GrantQuery, TeachingScope giả (mock theo đúng chữ ký hợp đồng)."""
    grants = create_autospec(GrantQuery, instance=True)
    grants.has_grant.return_value = granted
    scope = create_autospec(TeachingScope, instance=True)
    scope.is_teaching.return_value = teaching
    account_id = account_id if account_id is not None else ROLES.get(role, (1,))[0]
    account = {"id": account_id, "nhanSu": staff if staff is not None else account_id, "trang_thai": status}
    return Actor(role, account, day, hour, grants, scope)
