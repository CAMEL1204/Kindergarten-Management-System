"""L3 - Ma trận phân quyền: màn hình × vai trò và lệnh × vai trò (sinh tự động từ mã nguồn)."""
import pytest

from spec import ACTIONS, ALL_ROLES, CATALOG, SPECS, SCREENS, GRANTED_ROLES, action_id, screen_roles

SCREEN_IDS = sorted(SCREENS)


# ---------- màn hình × vai trò ----------
@pytest.mark.parametrize("screen", SCREEN_IDS)
def test_screen_access_matrix(shared, screen):
    allowed_roles = set(screen_roles(screen))
    wrong = []
    for role in ALL_ROLES:
        status = shared.client.screen(screen, role).status
        if status != (200 if role in allowed_roles else 403):
            wrong.append((role, status))
    assert not wrong, f"MH-{screen}: vai trò/mã sai {wrong}"


@pytest.mark.parametrize("screen", SCREEN_IDS)
def test_screen_denied_for_missing_or_unknown_role(shared, screen):
    for role in (None, "", "root", "BGH", "bgh ", "admin", "__proto__"):
        status = shared.client.screen(screen, role).status
        assert status == 403, f"MH-{screen} role={role!r} -> {status}"


# Bất biến độc lập với mã: quyền tối thiểu theo nghiệp vụ.
FORBIDDEN = {
    "01": ["gv", "gv2", "gv3", "kt", "bep", "vp", "deputy"],
    "03": ["gv", "kt", "bep", "vp"],
    "12": ["gv", "bep", "vp"], "13": ["gv", "bep", "vp"],
    "10": ["kt", "vp"], "11": ["kt", "vp", "bgh", "deputy"],
    "06": ["gv", "kt", "bep"], "05": ["gv", "kt", "bep"],
}


@pytest.mark.parametrize("screen,role", [(s, r) for s, roles in FORBIDDEN.items() for r in roles])
def test_business_invariant_roles_cannot_open_screen(shared, screen, role):
    assert shared.client.screen(screen, role).status == 403


@pytest.mark.parametrize("screen", SCREEN_IDS)
def test_screen_response_actions_match_catalog_for_each_role(shared, screen):
    for role in screen_roles(screen):
        data = shared.client.screen(screen, role).json
        got = {a["key"] for a in data["actions"]}
        expected = {k for (s, k), spec in SPECS.items() if s == screen and role in spec.roles}
        assert got == expected, f"MH-{screen}/{role}: {sorted(got ^ expected)}"


# ---------- quyền cấp theo thời gian ----------
GRANTED = [("truc", "08"), ("nh", "08"), ("hy", "08"), ("cc", "09"), ("td", "10")]


@pytest.mark.parametrize("role,screen", GRANTED)
def test_granted_role_denied_before_grant_starts(shared, role, screen):
    r = shared.client.screen(screen, role, date="2026-09-30")
    assert r.status == 403, r


@pytest.mark.parametrize("role,screen", GRANTED)
def test_granted_role_allowed_from_grant_start_minute(shared, role, screen):
    assert shared.client.screen(screen, role, date="2026-10-01", time="00:00").status == 200


@pytest.mark.parametrize("role,screen", GRANTED)
def test_granted_role_boundary_just_before_start(shared, role, screen):
    assert shared.client.screen(screen, role, date="2026-09-30", time="23:59").status == 403


@pytest.mark.parametrize("role", sorted(GRANTED_ROLES))
def test_demo_roles_hide_inactive_granted_roles(shared, role):
    before = shared.client.get("/api/demo", date="2026-09-30").json["roles"]
    after = shared.client.get("/api/demo", date="2026-10-12").json["roles"]
    assert role not in before and role in after


def test_revoked_grant_removes_role_immediately(h):
    assert h.client.screen("09", "cc").status == 200
    grant = h.db.scalar("SELECT id FROM CAP_QUYEN WHERE taiKhoan=3 AND quyen=6")
    assert h.client.act("01", "revoke", "bgh", {"id": grant}).status == 200
    assert h.client.screen("09", "cc").status == 403
    assert h.client.act("01", "revoke", "bgh", {"id": grant}).status == 409, "thu hồi hai lần"


def test_grant_end_date_is_inclusive_and_expires_next_day(h):
    """Quyền duyệt chuyên cần (cc) của tài khoản 3 có hiệu lực đến hết ngày kết thúc, hết từ 00:00 ngày kế tiếp."""
    assert h.client.act("01", "revoke", "bgh", {"id": h.db.scalar(
        "SELECT id FROM CAP_QUYEN WHERE taiKhoan=3 AND quyen=6")}).status == 200
    r = h.client.act("01", "grant", "bgh", {"taiKhoan": 3, "quyen": 6, "lop": 1, "vai_tro": "Thử",
                                             "tu_ngay": "2026-10-12", "den_ngay": "2026-10-13"})
    assert r.status == 200, r
    assert h.client.screen("09", "cc", date="2026-10-11").status == 403
    assert h.client.screen("09", "cc", date="2026-10-12").status == 200
    assert h.client.screen("09", "cc", date="2026-10-13", time="23:59").status == 200
    assert h.client.screen("09", "cc", date="2026-10-14", time="00:00").status == 403


# ---------- lệnh × vai trò ----------
@pytest.mark.parametrize("pair", ACTIONS, ids=action_id)
def test_action_role_matrix(h, pair):
    screen, key = pair
    spec = SPECS[pair]
    before = h.db.snapshot()
    wrong = []
    for role in ALL_ROLES:
        if role in spec.roles:
            continue
        status = h.client.act(screen, key, role, {}).status
        if status != 403:
            wrong.append((role, status))
    assert not wrong, f"vai trò không được phép nhưng không bị 403: {wrong}"
    assert h.db.snapshot() == before, "lệnh bị từ chối vẫn ghi CSDL"
    for role in sorted(spec.roles):
        status = h.client.act(screen, key, role, {}).status
        assert status not in (403, 404) and status < 500, f"{role} được phép nhưng nhận {status}"


@pytest.mark.parametrize("pair", ACTIONS, ids=action_id)
def test_action_unknown_or_missing_role_is_403(shared, pair):
    screen, key = pair
    before = shared.db.snapshot()
    for role in (None, "", "root", "BGH"):
        assert shared.client.act(screen, key, role, {}).status == 403, role
    assert shared.db.snapshot() == before


@pytest.mark.parametrize("pair", [p for p in ACTIONS if set(SPECS[p].roles) & set(GRANTED_ROLES)], ids=action_id)
def test_action_by_granted_role_denied_before_grant(shared, pair):
    spec = SPECS[pair]
    for role in sorted(set(spec.roles) & set(GRANTED_ROLES)):
        r = shared.client.act(pair[0], pair[1], role, {}, date="2026-09-30")
        assert r.status == 403, f"{role} trước ngày cấp quyền -> {r.status}"


@pytest.mark.parametrize("screen,key", [("12", "nope"), ("99", "period_add"), ("04", "period_add"), ("12", "PERIOD_ADD"),
                                        ("12", "period-add"), ("12", ""), ("MH", "x"), ("12", "period_add2")])
def test_unknown_action_is_404(shared, screen, key):
    r = shared.client.post(f"/api/screens/{screen}/actions/{key}", {}, role="bgh")
    assert r.status == 404, f"{screen}/{key} -> {r.status}"


def test_action_catalog_has_no_duplicate_and_is_nonempty():
    assert len(CATALOG) >= 90
    assert len({(s, k) for s, k in ACTIONS}) == len(ACTIONS)


# ---------- ma trận theo mã màn hình dạng MH-xx ----------
@pytest.mark.parametrize("screen", ["MH-12", "mh-12"])
def test_action_path_accepts_mh_prefix_with_same_permissions(h, screen):
    assert h.client.post(f"/api/screens/{screen}/actions/period_add", {}, role="gv").status == 403
    assert h.client.post(f"/api/screens/{screen}/actions/period_add", {}, role="kt").status == 400


# ---------- inbox và export theo vai trò ----------
@pytest.mark.parametrize("role", ALL_ROLES)
def test_inbox_only_lists_screens_role_may_open(shared, role):
    r = shared.client.get("/api/inbox", role)
    assert r.status == 200, r
    for item in r.json["items"]:
        assert role in screen_roles(item["screen"]), (role, item)
    assert r.json["total"] == sum(i["count"] for i in r.json["items"])


def test_inbox_requires_a_valid_role(shared):
    for role in (None, "root"):
        assert shared.client.get("/api/inbox", role).status == 403
        assert shared.client.get("/api/inbox/export", role).status == 403


@pytest.mark.parametrize("fmt", ["xlsx", "csv"])
def test_inbox_export_formats(shared, fmt):
    r = shared.client.get("/api/inbox/export", "bgh", format=fmt)
    assert r.status == 200 and "attachment" in r.headers["Content-Disposition"]


@pytest.mark.parametrize("fmt", ["pdf", "XLSX", "xls", "csv ", "../x", "json"])
def test_inbox_export_bad_format_is_400(shared, fmt):
    r = shared.client.get("/api/inbox/export", "bgh", format=fmt)
    assert r.status == 400, f"format={fmt!r} -> {r.status}"
