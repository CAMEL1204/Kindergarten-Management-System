"""Hợp đồng viết tay phải khớp danh mục thao tác đang chạy, và ngược lại."""
import pytest

from contract import ACTIONS, BY_KEY, SCREENS, TITLES
from harness import OWNED, ROLES, USERS

KIND = {"n": "number", "c": "count", "t": "text", "d": "date", "h": "time", "m": "month", "p": "password",
        "s": "select", "r": "rows"}


def test_moi_test_dung_csdl_tam(api):
    assert "kindergarten_demo" not in str(api.path)
    assert api.app.settings.demo.allow_role_header is False
    assert api.value("PRAGMA foreign_key_check") is None


def test_du_thao_tac_trong_phu_luc_a(api):
    assert len(ACTIONS) == len(BY_KEY) == 109
    assert {(spec.screen, spec.key) for spec in api.app.actions} == set(BY_KEY)


@pytest.mark.parametrize("action", ACTIONS, ids=lambda a: a.id)
def test_man_hinh_mo_ta_dung_truong(api, action):
    """Biểu mẫu gửi cho giao diện nêu đúng tên, kiểu, tính bắt buộc và lựa chọn của từng trường."""
    # Vai duyệt BGH của MH-08, MH-09 không mở được màn hình, nên đọc danh mục qua vai mở được.
    roles = [role for role in action.roles if role in SCREENS[action.screen].split()]
    assert roles, f"Không vai nào chạy được {action.id} mà mở được màn hình"
    reply = api.screen(roles[0], action.screen)
    assert reply.status == 200, reply
    shown = {spec["key"]: spec for spec in reply.json["actions"]}
    assert action.key in shown
    described = [(f["name"], f["type"], f["required"], tuple(f.get("options") or ()) or None)
                 for f in shown[action.key]["fields"]]
    assert described == [(f.name, KIND[f.kind], f.required, f.options) for f in action.fields]


@pytest.mark.parametrize("screen", SCREENS)
@pytest.mark.parametrize("role", ROLES)
def test_man_hinh_chi_dua_ra_thao_tac_cua_vai(api, role, screen):
    """NFR-01: nút hiện ra đúng bằng các lệnh vai đó được chạy (Phụ lục A, B)."""
    reply = api.screen(role, screen)
    if role not in SCREENS[screen].split():
        assert reply.status == 403, reply
        assert "panels" not in reply.json
        return
    assert reply.status == 200, reply
    assert reply.json["title"] == TITLES[screen]
    assert reply.json["actor"] == role
    assert {spec["key"] for spec in reply.json["actions"]} == {
        a.key for a in ACTIONS if a.screen == screen and role in a.roles}


@pytest.mark.parametrize("role", ROLES)
def test_tai_khoan_giu_dung_vai(api, role):
    reply = api.http("GET", "/api/demo", headers={"X-Session-Token": api.token(role)})
    assert reply.status == 200
    assert set(reply.json["roles"]) == OWNED[USERS[role][0]]
    assert reply.json["username"] == USERS[role][0]
