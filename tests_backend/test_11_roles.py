"""Phân quyền: 13 vai × 107 thao tác, chưa đăng nhập, mượn vai, sai màn hình."""
import pytest

from cases import CASES
from contract import ACTIONS, BY_KEY, SCREENS
from harness import OWNED, ROLES, USERS

ACCOUNTS = {username: role for role, (username, _) in reversed(list(USERS.items()))}


@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize("action", ACTIONS, ids=lambda a: a.id)
def test_vai_va_thao_tac(api, action, role):
    """Vai ngoài Phụ lục A: 403, không ghi gì. Vai trong Phụ lục A: qua được cửa quyền và bị chặn ở trường đầu."""
    if role in action.roles:
        first = action.fields[0]
        api.refused(400, role, action.screen, action.key, {**action.sample(), first.name: []}, field=first.name)
    else:
        api.refused(403, role, action.screen, action.key, action.sample(), text="Vai trò không có quyền")


@pytest.mark.parametrize("action", ACTIONS, ids=lambda a: a.id)
def test_vai_ngoai_quyen_gui_du_lieu_hop_le_van_bi_chan(api, action):
    """Dữ liệu nghiệp vụ hoàn toàn hợp lệ, chỉ khác người gửi: mọi vai ngoài Phụ lục A đều bị 403."""
    _, body = CASES[action.screen, action.key](api)
    for role in ROLES:
        if role not in action.roles:
            api.refused(403, role, action.screen, action.key, body)


@pytest.mark.parametrize("action", ACTIONS, ids=lambda a: a.id)
@pytest.mark.parametrize("token", [False, "khong-phai-token", "0" * 43, "' OR 1=1 --"],
                         ids=["không_token", "token_rác", "token_đúng_độ_dài", "chèn_sql"])
def test_chua_dang_nhap(api, action, token):
    headers = {"X-Demo-Role": action.role}
    if token:
        headers["X-Session-Token"] = token
    before = api.snapshot()
    reply = api.http("POST", f"/api/screens/{action.screen}/actions/{action.key}",
                     dict(action.sample()), headers)
    assert reply.status == 401, reply
    assert reply.error.strip() and api.snapshot() == before


@pytest.mark.parametrize("screen", SCREENS)
@pytest.mark.parametrize("token", [None, "khong-phai-token"], ids=["không_token", "token_rác"])
def test_doc_man_hinh_khi_chua_dang_nhap(api, screen, token):
    headers = {"X-Demo-Role": SCREENS[screen].split()[0], **({"X-Session-Token": token} if token else {})}
    for path in (f"/api/screens/{screen}", f"/api/screens/{screen}/export?panel=x", "/api/inbox", "/api/inbox/export"):
        reply = api.http("GET", path, headers=headers)
        assert reply.status == 401, (path, reply)
        assert set(reply.json) <= {"error", "field"}


@pytest.mark.parametrize("claimed", ROLES)
@pytest.mark.parametrize("username", sorted(ACCOUNTS))
def test_khong_muon_duoc_vai_cua_nguoi_khac(api, username, claimed):
    """Header vai chỉ chọn trong các vai mà tài khoản thật sự giữ."""
    token = api.token(ACCOUNTS[username])
    screen = next(s for s, roles in SCREENS.items() if claimed in roles.split())
    action = next(a for a in ACTIONS if claimed in a.roles)
    read = api.http("GET", f"/api/screens/{screen}", headers={"X-Demo-Role": claimed, "X-Session-Token": token})
    first = action.fields[0]
    write = api.do(claimed, action.screen, action.key, {**action.sample(), first.name: []}, token=token)
    if claimed in OWNED[username]:
        assert (read.status, write.status) == (200, 400), (read, write)
    else:
        assert (read.status, write.status) == (403, 403), (read, write)
        assert "panels" not in read.json


@pytest.mark.parametrize("claimed", ["", "admin", "BGH", "bgh ", "bgh,vp", "1", "' OR 1=1 --"])
def test_vai_khong_ton_tai(api, claimed):
    before = api.snapshot()
    reply = api.http("POST", "/api/screens/01/actions/account", BY_KEY["01", "account"].sample(),
                     {"X-Demo-Role": claimed, "X-Session-Token": api.token("vp")})
    assert reply.status == 403, reply
    assert api.snapshot() == before


@pytest.mark.parametrize("action", ACTIONS, ids=lambda a: a.id)
def test_thao_tac_goi_qua_man_hinh_khac(api, action):
    """Lệnh chỉ tồn tại dưới màn hình của nó: gọi qua 13 màn hình còn lại phải là 404."""
    for screen in SCREENS:
        if (screen, action.key) not in BY_KEY:
            api.refused(404, action.role, screen, action.key, action.sample(), text="Thao tác không tồn tại")


@pytest.mark.parametrize("screen", ["00", "15", "99"])
def test_man_hinh_khong_ton_tai(api, screen):
    assert api.screen("bgh", screen).status == 404
    api.refused(404, "bgh", screen, "account", {"id": 1})


# ---- Vai được cấp quyền mất ngay khi quyền hết hạn, bị thu hồi hoặc tài khoản bị khóa ----
GRANTS = {"truc": (3, "08"), "nh": (6, "08"), "hy": (7, "08"), "cc": (8, "09"), "td": (9, "10")}


@pytest.mark.parametrize("role", GRANTS)
def test_thu_hoi_quyen_mat_vai_ngay(api, role):
    """UC-01: quyền thu hồi có hiệu lực ngay, kể cả với phiên đang mở."""
    key, screen = GRANTS[role]
    token = api.token(role)
    assert api.screen(role, screen, token=token).status == 200
    api.ok("bgh", "01", "revoke", {"id": key})
    assert api.get("CAP_QUYEN", key)["luc_thu_hoi"] == "2026-10-12 16:15"
    assert api.screen(role, screen, token=token).status == 403
    assert role not in api.http("GET", "/api/demo", headers={"X-Session-Token": token}).json["roles"]


@pytest.mark.parametrize("role", GRANTS)
@pytest.mark.parametrize("hour, status", [("15:58", 200), ("15:59", 200), ("16:00", 403), ("16:01", 403)])
def test_quyen_het_han_dung_phut(api, role, hour, status):
    key, screen = GRANTS[role]
    api.execute("UPDATE CAP_QUYEN SET den_luc='2026-10-12 16:00' WHERE id=?", key)
    api.at(hour=hour)
    assert api.screen(role, screen).status == status


@pytest.mark.parametrize("role", GRANTS)
@pytest.mark.parametrize("hour, status", [("06:59", 403), ("07:00", 200), ("07:01", 200)])
def test_quyen_bat_dau_dung_phut(api, role, hour, status):
    key, screen = GRANTS[role]
    api.execute("UPDATE CAP_QUYEN SET tu_luc='2026-10-12 07:00' WHERE id=?", key)
    api.at(hour=hour)
    assert api.screen(role, screen).status == status


@pytest.mark.parametrize("action", [a for a in ACTIONS if set(a.roles) & set(GRANTS)], ids=lambda a: a.id)
def test_het_quyen_thi_khong_chay_duoc_lenh(api, action):
    role = next(r for r in action.roles if r in GRANTS)
    api.execute("UPDATE CAP_QUYEN SET den_luc='2026-10-12' WHERE id=?", GRANTS[role][0])
    api.refused(403, role, action.screen, action.key, action.sample())
