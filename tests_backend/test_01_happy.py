"""Mỗi thao tác có ít nhất một ca hợp lệ chạy được thật."""
import pytest

from cases import CASES
from contract import ACTIONS


def test_moi_thao_tac_deu_co_ca_hop_le():
    assert set(CASES) == {(a.screen, a.key) for a in ACTIONS}


@pytest.mark.parametrize("action", ACTIONS, ids=lambda a: a.id)
def test_ca_hop_le_duoc_nhan(api, action):
    role, body = CASES[action.screen, action.key](api)
    assert role in action.roles
    before = api.snapshot()
    reply = api.do(role, action.screen, action.key, body)
    assert reply.status == 200, reply
    assert api.snapshot() != before, "Thao tác báo thành công nhưng không ghi gì"
    assert api.rows("PRAGMA foreign_key_check") == []
    assert api.value("PRAGMA integrity_check") == "ok"
