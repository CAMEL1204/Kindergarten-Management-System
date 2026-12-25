"""L2 - Xác thực: đăng nhập, token, đăng xuất, đổi mật khẩu, quên mật khẩu và OTP."""
import re

import pytest

from harness import ACCOUNT_OF, TEST_PASSWORD, USER_OF

PROTECTED_GET = ["/api/inbox", "/api/inbox/export", "/api/screens/04", "/api/screens/04/export?panel=children",
                 "/api/screens/08/pickup/1/cccd", "/api/screens/04/imports/intake/template"]


def hash_of(db, username):
    return db.scalar("SELECT mat_khau_bam FROM TAI_KHOAN WHERE ten_dang_nhap=?", username)


# ---------- không token ở chế độ bắt buộc đăng nhập ----------
@pytest.mark.parametrize("path", PROTECTED_GET)
@pytest.mark.parametrize("role", [None, "bgh", "vp", "gv"])
def test_protected_get_without_token_is_401(strict, path, role):
    r = strict.client.get(path, role=role)
    assert r.status == 401, f"{path} role={role} -> {r.status}"


def test_action_without_token_is_401_and_changes_nothing(strict):
    before = strict.db.snapshot()
    r = strict.client.act("12", "period_add", "kt", {"ma": "2027-03", "tu_ngay": "2027-03-01",
                                                      "den_ngay": "2027-03-31", "han_nop": "2027-03-10"})
    assert r.status == 401
    assert strict.db.snapshot() == before


@pytest.mark.parametrize("path", ["/api/screens/04/imports/intake/preview", "/api/screens/04/imports/intake/commit"])
def test_import_without_token_is_401(strict, path):
    r = strict.client.post(path, {"name": "a.csv", "file": "YQ=="}, role="vp")
    assert r.status == 401


@pytest.mark.parametrize("token", ["x", "0" * 43, "A" * 5000, "../../etc", "null", "Bearer abc", "%00"])
def test_garbage_token_is_401(strict, token):
    for path in ("/api/screens/04", "/api/inbox", "/api/demo"):
        assert strict.client.get(path, role="vp", token=token).status == 401, path


def test_public_endpoints_work_without_token_in_strict_mode(strict):
    assert strict.client.get("/api/health").status == 200
    r = strict.client.get("/api/demo")
    assert r.status == 200 and r.json["roles"] == {} and r.json["allowRoleHeader"] is False


def test_demo_with_token_lists_only_own_roles(strict):
    token = strict.client.token("gv.an")
    r = strict.client.get("/api/demo", token=token)
    assert r.status == 200 and r.json["username"] == "gv.an"
    assert "gv" in r.json["roles"] and "bgh" not in r.json["roles"] and "kt" not in r.json["roles"]


def test_demo_with_bad_token_is_401(strict):
    assert strict.client.get("/api/demo", token="zzz").status == 401


def test_role_header_alone_never_grants_access_in_strict_mode(strict):
    for role in ("bgh", "deputy", "kt", "vp"):
        assert strict.client.get("/api/screens/01", role=role).status == 401


def test_demo_role_header_mode_works_without_token(h):
    """Chế độ demo: ai cũng giả được vai trò. Ghi nhận hành vi, không phải lỗi khi cấu hình tắt mặc định."""
    assert h.client.get("/api/screens/01", role="bgh").status == 200


def test_default_config_disables_role_header():
    from harness import ROOT
    import json
    config = json.loads((ROOT / "config" / "appsettings.json").read_text(encoding="utf-8"))
    assert config["demo"]["allow_role_header"] is False


# ---------- token + vai trò ----------
def test_token_works_with_own_default_role(strict):
    token = strict.client.token("vp.ngoc")
    assert strict.client.screen("04", token=token).status == 200


@pytest.mark.parametrize("user,other", [("gv.an", "bgh"), ("gv.an", "kt"), ("kt.minh", "bgh"), ("vp.ngoc", "deputy"),
                                        ("bep.thu", "kt"), ("gv.ha", "gv"), ("bgh.huong", "bgh")])
def test_token_cannot_assume_another_accounts_role(strict, user, other):
    token = strict.client.token(user)
    r = strict.client.screen("01", role=other, token=token)
    assert r.status == 403, f"{user} giả {other} -> {r.status}"
    r = strict.client.act("01", "account_state", other, {"id": 3, "trang_thai": "Khóa", "ly_do": "x"}, token=token)
    assert r.status == 403
    assert strict.db.scalar("SELECT trang_thai FROM TAI_KHOAN WHERE id=3") == "Hoạt động"


def test_token_with_unknown_role_is_403(strict):
    token = strict.client.token("bgh.lan")
    assert strict.client.screen("01", role="root", token=token).status == 403
    assert strict.client.screen("01", role="", token=token).status == 200  # trống = vai trò mặc định


def test_every_account_logs_in_and_sees_its_own_role(strict):
    for role, user in USER_OF.items():
        token = strict.client.token(user)
        roles = strict.client.get("/api/demo", token=token).json["roles"]
        assert role in roles, (user, roles)


# ---------- đăng nhập ----------
def test_login_success_response_shape(c):
    r = c.login("kt.minh")
    assert r.status == 200 and set(r.json) == {"token", "account"} and r.json["account"] == 5
    assert "mat_khau" not in r.text and "scrypt" not in r.text


def test_login_tokens_are_unique_and_independent(strict):
    a, b = strict.client.token("kt.minh"), strict.client.token("kt.minh")
    assert a != b and len(a) >= 40
    assert strict.client.post("/api/logout", token=a).status == 200
    assert strict.client.get("/api/demo", token=a).status == 401
    assert strict.client.get("/api/demo", token=b).status == 200


@pytest.mark.parametrize("user,pw", [("kt.minh", "sai-mat-khau"), ("khong.ton.tai", TEST_PASSWORD), ("kt.minh", ""),
                                     ("", TEST_PASSWORD), ("", ""), ("KT.MINH", TEST_PASSWORD),
                                     ("kt.minh' OR '1'='1", "x"), ("kt.minh", "' OR '1'='1"),
                                     ("kt.minh", TEST_PASSWORD + " "), ("kt.minh", TEST_PASSWORD[:-1]),
                                     ("kt.minh;--", "x"), ("a" * 10000, "x"), ("kt.minh", "x" * 20000)])
def test_login_failure_is_401_with_generic_message(c, user, pw):
    r = c.login(user, pw)
    assert r.status == 401, f"{user[:20]!r}/{pw[:10]!r} -> {r.status}"
    assert r.error() == "Sai tên đăng nhập hoặc mật khẩu."


def test_login_does_not_reveal_whether_user_exists(c):
    a = c.login("kt.minh", "sai")
    b = c.login("khong.ton.tai", "sai")
    assert (a.status, a.text) == (b.status, b.text)


def test_login_username_is_trimmed(c):
    assert c.login("  kt.minh  ").status == 200


@pytest.mark.parametrize("body", [{}, {"ten_dang_nhap": "kt.minh"}, {"mat_khau": TEST_PASSWORD},
                                  {"ten_dang_nhap": None, "mat_khau": None}, {"ten_dang_nhap": 123, "mat_khau": 456},
                                  {"ten_dang_nhap": ["kt.minh"], "mat_khau": TEST_PASSWORD},
                                  {"ten_dang_nhap": "kt.minh", "mat_khau": {"a": 1}},
                                  {"ten_dang_nhap": True, "mat_khau": True}])
def test_login_with_missing_or_wrong_type_fields_is_400_or_401(c, body):
    r = c.post("/api/login", body)
    assert r.status in (400, 401), f"{body} -> {r.status} (mong đợi 400/401, không phải 403)"


def test_login_locked_account_is_rejected_and_no_token(strict):
    bgh = strict.client.token("bgh.lan")
    assert strict.client.act("01", "account_state", "bgh", {"id": 5, "trang_thai": "Khóa", "ly_do": "thử"},
                             token=bgh).status == 200
    r = strict.client.login("kt.minh")
    assert r.status == 401 and "token" not in r.json
    assert strict.db.scalar("SELECT trang_thai FROM TAI_KHOAN WHERE id=5") == "Khóa"


def test_locking_account_kills_existing_sessions(strict):
    kt, bgh = strict.client.token("kt.minh"), strict.client.token("bgh.lan")
    assert strict.client.get("/api/demo", token=kt).status == 200
    strict.client.act("01", "account_state", "bgh", {"id": 5, "trang_thai": "Khóa", "ly_do": "thử"}, token=bgh)
    assert strict.client.get("/api/demo", token=kt).status == 401
    assert strict.client.screen("13", role="kt", token=kt).status == 401


def test_unlocked_account_can_login_again(strict):
    bgh = strict.client.token("bgh.lan")
    strict.client.act("01", "account_state", "bgh", {"id": 5, "trang_thai": "Khóa", "ly_do": "thử"}, token=bgh)
    strict.client.act("01", "account_state", "bgh", {"id": 5, "trang_thai": "Hoạt động", "ly_do": "mở"}, token=bgh)
    assert strict.client.login("kt.minh").status == 200


def test_login_does_not_write_database(h):
    before = h.db.snapshot()
    h.client.login("kt.minh")
    h.client.login("kt.minh", "sai")
    assert h.db.snapshot() == before


def test_password_stored_as_scrypt_hash_not_plaintext(h):
    for user in USER_OF.values():
        stored = hash_of(h.db, user)
        assert re.fullmatch(r"scrypt\$[0-9a-f]{32}\$[0-9a-f]{128}", stored), user
        assert TEST_PASSWORD not in stored


def test_same_password_has_different_salts(h):
    first = h.client.token("gv.an")
    assert h.client.post("/api/password", {"mat_khau_hien_tai": TEST_PASSWORD, "mat_khau_moi": "Mat-Khau-Moi-1"},
                         token=first).status == 200
    h2 = h.client.token("gv.ha")
    assert h.client.post("/api/password", {"mat_khau_hien_tai": TEST_PASSWORD, "mat_khau_moi": "Mat-Khau-Moi-1"},
                         token=h2).status == 200
    assert hash_of(h.db, "gv.an") != hash_of(h.db, "gv.ha")


# ---------- hạn phiên ----------
def test_session_expires_exactly_at_lifetime(strict):
    now = [1000.0]
    strict.app.sessions.clock = lambda: now[0]
    token = strict.client.token("kt.minh")
    lifetime = strict.settings.security.session_minutes * 60
    now[0] = 1000.0 + lifetime - 0.001
    assert strict.client.get("/api/demo", token=token).status == 200
    now[0] = 1000.0 + lifetime
    assert strict.client.get("/api/demo", token=token).status == 401
    now[0] = 1000.0
    assert strict.client.get("/api/demo", token=token).status == 401, "phiên hết hạn không được sống lại"


# ---------- đổi mật khẩu ----------
def change(client, token, current=TEST_PASSWORD, new="Mat-Khau-Moi-1"):
    return client.post("/api/password", {"mat_khau_hien_tai": current, "mat_khau_moi": new}, token=token)


def test_change_password_requires_token(strict):
    assert change(strict.client, None).status == 401
    assert change(strict.client, "xxx").status == 401


def test_change_password_role_header_is_not_enough(h):
    r = h.client.post("/api/password", {"mat_khau_hien_tai": TEST_PASSWORD, "mat_khau_moi": "Mat-Khau-Moi-1"}, role="bgh")
    assert r.status == 401


def test_change_password_full_flow(strict):
    client = strict.client
    old = client.token("kt.minh")
    r = change(client, old)
    assert r.status == 200 and set(r.json) == {"token", "account"}
    assert client.get("/api/demo", token=old).status == 401, "phiên cũ phải bị đóng"
    assert client.get("/api/demo", token=r.json["token"]).status == 200
    assert client.login("kt.minh").status == 401
    assert client.login("kt.minh", "Mat-Khau-Moi-1").status == 200
    stored = hash_of(strict.db, "kt.minh")
    assert stored.startswith("scrypt$") and "Mat-Khau-Moi-1" not in stored


def test_change_password_wrong_current_is_400_and_no_change(strict):
    token = strict.client.token("kt.minh")
    before = hash_of(strict.db, "kt.minh")
    r = change(strict.client, token, current="sai")
    assert r.status == 400 and r.json.get("field") == "mat_khau_hien_tai"
    assert hash_of(strict.db, "kt.minh") == before
    assert strict.client.get("/api/demo", token=token).status == 200, "đổi thất bại không được đóng phiên"


@pytest.mark.parametrize("new,expected", [("a" * 7, 400), ("a" * 8, 200), ("a" * 9, 200), ("", 400), (None, 400),
                                          (12345678, 400), (["abcdefgh"], 400), ("        ", 200), ("mật khẩu mới", 200),
                                          ("a" * 1000, 200)])
def test_change_password_length_boundary(strict, new, expected):
    token = strict.client.token("kt.minh")
    r = change(strict.client, token, new=new)
    assert r.status == expected, f"len={len(new) if isinstance(new, str) else new!r} -> {r.status} {r.text[:80]}"


def test_change_password_same_as_current_rejected(strict):
    token = strict.client.token("kt.minh")
    r = change(strict.client, token, new=TEST_PASSWORD)
    assert r.status == 400 and r.json.get("field") == "mat_khau_moi"


@pytest.mark.parametrize("current", [None, 5, ["x"], {"a": 1}])
def test_change_password_current_wrong_type(strict, current):
    token = strict.client.token("kt.minh")
    assert change(strict.client, token, current=current).status == 400


def test_change_password_missing_fields(strict):
    token = strict.client.token("kt.minh")
    assert strict.client.post("/api/password", {}, token=token).status == 400
    assert strict.client.post("/api/password", {"mat_khau_hien_tai": TEST_PASSWORD}, token=token).status == 400


def test_very_long_password_is_handled_quickly(strict):
    import time
    token = strict.client.token("kt.minh")
    began = time.time()
    r = change(strict.client, token, new="p" * 30000)
    assert r.status in (200, 400), r
    assert time.time() - began < 5, "mật khẩu rất dài làm chậm máy chủ"


def test_change_password_of_one_user_does_not_affect_another(strict):
    a = strict.client.token("kt.minh")
    b = strict.client.token("gv.an")
    change(strict.client, a)
    assert strict.client.get("/api/demo", token=b).status == 200
    assert strict.client.login("gv.an").status == 200


def test_old_password_rejected_after_change_and_locked_account_cannot_change(strict):
    kt = strict.client.token("kt.minh")
    bgh = strict.client.token("bgh.lan")
    strict.client.act("01", "account_state", "bgh", {"id": 5, "trang_thai": "Khóa", "ly_do": "x"}, token=bgh)
    assert change(strict.client, kt).status == 401
    assert hash_of(strict.db, "kt.minh").startswith("scrypt$")


# ---------- quên mật khẩu và OTP ----------
def forgot(client, who):
    return client.post("/api/password/forgot", {"dinh_danh": who})


def reset(client, who, otp, new="Mat-Khau-Moi-1"):
    return client.post("/api/password/reset", {"dinh_danh": who, "otp": otp, "mat_khau_moi": new})


EMAIL = "gv.an@demo.mamnon.test"
PHONE = "0901000001"


def test_forgot_known_and_unknown_look_identical_except_demo_otp(h):
    known = forgot(h.client, EMAIL)
    unknown = forgot(h.client, "khong.co@demo.mamnon.test")
    assert known.status == unknown.status == 200
    assert known.json["message"] == unknown.json["message"]
    assert known.json["han_phut"] == unknown.json["han_phut"] == 5
    assert "otp_demo" not in unknown.json


def test_forgot_demo_otp_is_shown_only_when_enabled(make):
    quiet = make(demo={"show_demo_otp": False})
    r = forgot(quiet.client, EMAIL)
    assert r.status == 200 and "otp_demo" not in r.json


@pytest.mark.parametrize("who", ["", "   ", "abc", "a@b", "a@@b.com", "@x.com", "0123", "12345678901234", "+8490",
                                 None, 123, ["x"], "a b@c.com"])
def test_forgot_invalid_identifier_is_400(c, who):
    r = forgot(c, who)
    assert r.status == 400, f"{who!r} -> {r.status}"


@pytest.mark.parametrize("who", [EMAIL, EMAIL.upper(), "  " + EMAIL + "  ", PHONE, "+84901000001", "090 100 0001",
                                 "090.100.0001", "090-100-0001"])
def test_forgot_accepts_equivalent_identifiers_and_issues_otp(h, who):
    r = forgot(h.client, who)
    assert r.status == 200 and re.fullmatch(r"\d{6}", r.json["otp_demo"]), (who, r)


def test_reset_full_flow_and_otp_single_use(strict):
    client = strict.client
    old_session = client.token("gv.an")
    otp = forgot(client, EMAIL).json["otp_demo"]
    r = reset(client, EMAIL, otp)
    assert r.status == 200 and r.json == {"ok": True, "ten_dang_nhap": "gv.an"}
    assert client.login("gv.an").status == 401
    assert client.login("gv.an", "Mat-Khau-Moi-1").status == 200
    assert client.get("/api/demo", token=old_session).status == 401
    again = reset(client, EMAIL, otp, new="Mat-Khau-Khac-2")
    assert again.status == 409, "OTP dùng lại phải bị từ chối"
    assert client.login("gv.an", "Mat-Khau-Khac-2").status == 401


def test_reset_by_phone_after_forgot_by_email(h):
    otp = forgot(h.client, EMAIL).json["otp_demo"]
    assert reset(h.client, PHONE, otp).status == 200


@pytest.mark.parametrize("otp", ["", "12345", "1234567", "abcdef", "12 456", "١٢٣٤٥٦", None, 123456, ["1"], "12345a"])
def test_reset_otp_format_is_400(h, otp):
    forgot(h.client, EMAIL)
    assert reset(h.client, EMAIL, otp).status == 400, repr(otp)


def test_reset_without_forgot_is_409(h):
    assert reset(h.client, EMAIL, "123456").status == 409


def test_reset_unknown_account_looks_like_no_code(h):
    a = reset(h.client, "khong.co@demo.mamnon.test", "123456")
    b = reset(h.client, EMAIL, "123456")
    assert a.status == b.status == 409 and a.json["error"] == b.json["error"]


def test_otp_attempts_boundary_four_wrong_then_correct_succeeds(h):
    otp = forgot(h.client, EMAIL).json["otp_demo"]
    wrong = "000000" if otp != "000000" else "111111"
    for left in (4, 3, 2, 1):
        r = reset(h.client, EMAIL, wrong)
        assert r.status == 400 and f"Còn {left} lần" in r.error(), r
    assert reset(h.client, EMAIL, otp).status == 200


def test_otp_burned_after_five_wrong_attempts(h):
    otp = forgot(h.client, EMAIL).json["otp_demo"]
    wrong = "000000" if otp != "000000" else "111111"
    statuses = [reset(h.client, EMAIL, wrong).status for _ in range(5)]
    assert statuses == [400] * 5
    assert reset(h.client, EMAIL, otp).status == 409, "mã đúng sau khi hết lượt vẫn phải bị từ chối"
    assert h.client.login("gv.an").status == 200, "mật khẩu cũ không được đổi"


def test_new_otp_invalidates_previous(h):
    first = forgot(h.client, EMAIL).json["otp_demo"]
    second = forgot(h.client, EMAIL).json["otp_demo"]
    if first != second:
        assert reset(h.client, EMAIL, first).status == 400
    assert reset(h.client, EMAIL, second).status == 200


def test_otp_expires_exactly_at_limit(h):
    now = [500.0]
    h.app.codes.clock = lambda: now[0]
    otp = forgot(h.client, EMAIL).json["otp_demo"]
    now[0] = 500.0 + 5 * 60
    r = reset(h.client, EMAIL, otp)
    assert r.status == 409 and "hết hạn" in r.error()
    otp = forgot(h.client, EMAIL).json["otp_demo"]
    now[0] += 5 * 60 - 0.001
    assert reset(h.client, EMAIL, otp).status == 200


def test_otp_of_one_account_does_not_work_for_another(h):
    otp = forgot(h.client, EMAIL).json["otp_demo"]
    assert reset(h.client, "gv.ha@demo.mamnon.test", otp).status == 409
    assert reset(h.client, EMAIL, otp).status == 200


def test_reset_short_new_password_is_400_and_keeps_otp_usable(h):
    otp = forgot(h.client, EMAIL).json["otp_demo"]
    assert reset(h.client, EMAIL, otp, new="short").status == 400
    assert reset(h.client, EMAIL, otp).status == 200


@pytest.mark.parametrize("new", [None, 12345678, "", "a" * 7])
def test_reset_invalid_new_password(h, new):
    otp = forgot(h.client, EMAIL).json["otp_demo"]
    assert reset(h.client, EMAIL, otp, new=new).status == 400


def test_locked_account_cannot_get_or_use_otp(strict):
    bgh = strict.client.token("bgh.lan")
    strict.client.act("01", "account_state", "bgh", {"id": 1, "trang_thai": "Khóa", "ly_do": "x"}, token=bgh)
    r = forgot(strict.client, EMAIL)
    assert r.status == 200 and "otp_demo" not in r.json
    assert reset(strict.client, EMAIL, "123456").status == 409


def test_locking_account_discards_pending_otp(strict):
    otp = forgot(strict.client, EMAIL).json["otp_demo"]
    bgh = strict.client.token("bgh.lan")
    strict.client.act("01", "account_state", "bgh", {"id": 1, "trang_thai": "Khóa", "ly_do": "x"}, token=bgh)
    strict.client.act("01", "account_state", "bgh", {"id": 1, "trang_thai": "Hoạt động", "ly_do": "mở"}, token=bgh)
    assert reset(strict.client, EMAIL, otp).status == 409


def test_duplicate_contact_between_accounts_gives_no_otp(h):
    """Hai tài khoản cùng Email: định danh nhập nhằng thì không được cấp OTP cho ai."""
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(h.db_path)) as db, db:
        db.execute("UPDATE NHAN_SU SET email=(SELECT email FROM NHAN_SU WHERE id=2) WHERE id=1")
    shared = h.db.scalar("SELECT email FROM NHAN_SU WHERE id=1")
    r = forgot(h.client, shared)
    assert r.status == 200 and "otp_demo" not in r.json


def test_failed_reset_never_changes_any_password(h):
    before = {u: hash_of(h.db, u) for u in USER_OF.values()}
    forgot(h.client, EMAIL)
    reset(h.client, EMAIL, "000000")
    reset(h.client, "x@y.com", "000000")
    assert {u: hash_of(h.db, u) for u in USER_OF.values()} == before


def test_account_ids_match_expected(h):
    for role, user in USER_OF.items():
        assert h.db.scalar("SELECT id FROM TAI_KHOAN WHERE ten_dang_nhap=?", user) == ACCOUNT_OF[role]
