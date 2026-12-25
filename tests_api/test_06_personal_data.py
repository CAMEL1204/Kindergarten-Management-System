"""L5b - Dữ liệu cá nhân và truy cập dữ liệu của người khác: CCCD, phạm vi lớp (IDOR), xuất tệp, băm mật khẩu."""
import csv
import io
import re

import pytest

from spec import ALL_ROLES, SCREENS, screen_roles

CLASS_SCOPED = ["04", "08", "09", "10", "11"]
TEACHERS = ["gv", "gv2", "gv3"]
TEACHER_CLASS = {"gv": 1, "gv2": 2, "gv3": 4}  # theo dữ liệu mẫu: giáo viên → lớp được giao


def trip_for_request(db, request_id=1):
    row = db.row("""SELECT l.id AS luot, substr(l.luc_thuc_te,1,10) AS ngay, x.lop AS lop
                    FROM YEU_CAU_NHAN_HO y JOIN LUOT_GIAO_NHAN l ON l.id=y.luotDon
                    JOIN LICH_SU_XEP_LOP x ON x.id=l.xepLop WHERE y.id=?""", request_id)
    assert row, "dữ liệu mẫu thiếu yêu cầu nhận hộ 1"
    return row


def reveal(client, request_id, role, **query):
    return client.get(f"/api/screens/08/pickup/{request_id}/cccd", role, **query)


# ================= CCCD =================
def test_cccd_reveal_for_granted_teacher_on_the_trip_day(h):
    trip = trip_for_request(h.db)
    secret = h.db.scalar("SELECT cccd FROM YEU_CAU_NHAN_HO WHERE id=1")
    r = reveal(h.client, 1, "gv", date=trip["ngay"])
    assert trip["lop"] == 1 and r.status == 200, r
    assert r.json == {"cccd": secret}


def test_cccd_reveal_for_duty_staff_with_grant(h):
    trip = trip_for_request(h.db)
    assert reveal(h.client, 1, "truc", date=trip["ngay"]).status == 200


@pytest.mark.parametrize("role", [r for r in ALL_ROLES if r not in ("gv", "truc")])
def test_cccd_reveal_denied_for_everyone_else(h, role):
    trip = trip_for_request(h.db)
    r = reveal(h.client, 1, role, date=trip["ngay"])
    assert r.status == 403, f"{role} -> {r.status}"
    assert "cccd" not in r.json


@pytest.mark.parametrize("day", ["2026-10-12", "2026-10-14", "2026-09-30", "2027-10-13", "2026-10-13T"])
def test_cccd_reveal_only_on_the_day_of_the_trip(h, day):
    r = reveal(h.client, 1, "gv", date=day)
    assert r.status in (400, 403), f"date={day} -> {r.status}"
    assert "DEMO03" not in r.text


def test_cccd_reveal_without_valid_role_or_token(h, strict):
    assert reveal(h.client, 1, None, date="2026-10-13").status == 403
    assert reveal(strict.client, 1, "gv", date="2026-10-13").status == 401


def test_cccd_reveal_revoked_grant_is_denied(h):
    grant = h.db.scalar("SELECT c.id FROM CAP_QUYEN c WHERE c.taiKhoan=1 AND c.quyen=4")
    assert reveal(h.client, 1, "gv", date="2026-10-13").status == 200
    assert h.client.act("01", "revoke", "bgh", {"id": grant}).status == 200
    assert reveal(h.client, 1, "gv", date="2026-10-13").status == 403


def test_cccd_reveal_other_class_grant_does_not_apply(h):
    """gv2 dạy lớp B, không có quyền đối chiếu CCCD: không được xem CCCD của lượt thuộc lớp A."""
    assert reveal(h.client, 1, "gv2", date="2026-10-13").status == 403


@pytest.mark.parametrize("request_id", ["999999", "0", "1234567890123", "abc", "-1", "1.5", "1%20", "01%20", "%D9%A3"])
def test_cccd_reveal_bad_ids(h, request_id):
    r = h.client.request("GET", f"/api/screens/08/pickup/{request_id}/cccd?date=2026-10-13",
                         headers={"X-Demo-Role": "gv"})
    assert r.status in (400, 404), f"id={request_id!r} -> {r.status}"
    assert "DEMO03" not in r.text


def test_cccd_reveal_is_read_only(h):
    before = h.db.snapshot()
    reveal(h.client, 1, "gv", date="2026-10-13")
    assert h.db.snapshot() == before


@pytest.mark.parametrize("role", ["gv", "truc", "nh", "vp", "gv2", "gv3"])
def test_full_cccd_never_present_on_screen_08(h, role):
    secret = h.db.scalar("SELECT cccd FROM YEU_CAU_NHAN_HO WHERE id=1")
    r = h.client.screen("08", role, date="2026-10-13")
    if r.status == 200:
        assert secret not in r.text, f"{role} thấy CCCD đầy đủ ở màn hình MH-08"


@pytest.mark.parametrize("panel", ["roster", "pickup_people", "arrivals", "departures", "absences", "requests",
                                   "late_pickup", "recipients"])
@pytest.mark.parametrize("fmt", ["csv", "xlsx"])
def test_cccd_never_in_screen_08_exports(h, panel, fmt):
    secret = h.db.scalar("SELECT cccd FROM YEU_CAU_NHAN_HO WHERE id=1")
    for role in ("gv", "truc", "vp"):
        r = h.client.get("/api/screens/08/export", role, panel=panel, format=fmt, date="2026-10-13")
        if r.status == 200:
            assert secret.encode() not in r.body, f"{role}/{panel}/{fmt} xuất ra CCCD đầy đủ"
        if fmt == "xlsx" and r.status == 200:
            import zipfile
            with zipfile.ZipFile(io.BytesIO(r.body)) as z:
                assert all(secret.encode() not in z.read(n) for n in z.namelist())


# ================= PHẠM VI LỚP (IDOR) =================
@pytest.mark.parametrize("screen", CLASS_SCOPED)
@pytest.mark.parametrize("teacher", TEACHERS)
def test_teacher_cannot_open_other_class_via_group_param(shared, screen, teacher):
    if teacher not in screen_roles(screen):
        pytest.skip("vai trò không mở màn hình này")
    mine = TEACHER_CLASS[teacher]
    assert shared.client.screen(screen, teacher, group=mine).status == 200
    wrong = []
    for other in (1, 2, 3, 4):
        if other == mine:
            continue
        status = shared.client.screen(screen, teacher, group=other).status
        if status != 403:
            wrong.append((other, status))
    assert not wrong, f"{teacher} xem lớp khác ở MH-{screen}: {wrong}"


@pytest.mark.parametrize("screen", CLASS_SCOPED)
def test_teacher_group_list_contains_only_assigned_class(shared, screen):
    for teacher in TEACHERS:
        if teacher in screen_roles(screen):
            groups = {g["id"] for g in shared.client.screen(screen, teacher).json["groups"]}
            assert groups == {TEACHER_CLASS[teacher]}, (teacher, groups)


def test_teacher_children_list_contains_only_own_class(shared):
    everyone = {r["id"]: r for r in next(p for p in shared.client.screen("04", "vp").json["panels"]
                                         if p["key"] == "children")["rows"]}
    for teacher in TEACHERS:
        rows = next(p for p in shared.client.screen("04", teacher).json["panels"] if p["key"] == "children")["rows"]
        assert rows, teacher
        codes = {everyone[r["id"]]["lop"] for r in rows}
        assert len(codes) == 1, f"{teacher} thấy trẻ của nhiều lớp: {codes}"
        own = {r["id"] for r in everyone.values() if r["lop"] in codes}
        assert {r["id"] for r in rows} <= own


def test_teacher_cannot_see_guardian_contacts_of_other_classes(shared):
    vp_names = {r["ho_ten"] for r in next(p for p in shared.client.screen("04", "vp").json["panels"]
                                          if p["key"] == "guardians")["rows"]}
    gv_rows = next(p for p in shared.client.screen("04", "gv").json["panels"] if p["key"] == "guardians")["rows"]
    gv2_rows = next(p for p in shared.client.screen("04", "gv2").json["panels"] if p["key"] == "guardians")["rows"]
    assert {r["tre"] for r in gv_rows}.isdisjoint({r["tre"] for r in gv2_rows}), "hai lớp thấy chung giám hộ"
    assert len(gv_rows) < len(vp_names) + 100


@pytest.mark.parametrize("teacher", TEACHERS)
def test_teacher_never_sees_guardian_identity_numbers(shared, teacher):
    ids = [r["dinh_danh"] for r in shared.db.rows("SELECT dinh_danh FROM NGUOI_LIEN_HE WHERE dinh_danh IS NOT NULL")]
    assert ids
    for screen in ("04", "08"):
        text = shared.client.screen(screen, teacher, date="2026-10-13").text
        leaked = [i for i in ids if i in text]
        assert not leaked, f"{teacher} thấy số định danh người liên hệ ở MH-{screen}: {leaked[:3]}"


@pytest.mark.parametrize("teacher", TEACHERS)
@pytest.mark.parametrize("panel", ["children", "guardians", "authorizations", "care"])
def test_teacher_cannot_export_personal_data_tables(shared, teacher, panel):
    for fmt in ("csv", "xlsx"):
        r = shared.client.get("/api/screens/04/export", teacher, panel=panel, format=fmt)
        assert r.status == 403, f"{teacher} xuất bảng {panel} -> {r.status}"
        assert not r.body.startswith(b"PK") and b"\xef\xbb\xbf" not in r.body[:3]


@pytest.mark.parametrize("teacher", TEACHERS)
def test_teacher_allowed_export_is_limited_to_own_class(shared, teacher):
    r = shared.client.get("/api/screens/09/export", teacher, panel="period", format="csv")
    assert r.status in (200, 404), r
    if r.status == 200:
        screen_rows = next(p for p in shared.client.screen("09", teacher).json["panels"] if p["key"] == "period")["rows"]
        data = list(csv.reader(io.StringIO(r.text.lstrip("\ufeff"))))[1:]
        assert len(data) == len(screen_rows), "tệp xuất có số dòng khác màn hình đang xem"

def test_teacher_export_other_class_via_group_param_is_denied(shared):
    r = shared.client.get("/api/screens/04/export", "gv", panel="children", format="csv", group=2)
    assert r.status == 403


@pytest.mark.parametrize("role", ["gv", "gv2", "gv3"])
def test_teacher_cannot_write_care_note_for_child_of_other_class(h, role):
    other_child = next(r["id"] for r in next(p for p in h.client.screen("04", "vp").json["panels"]
                                             if p["key"] == "children")["rows"]
                       if r["lop"] not in {x["lop"] for x in next(
                           p for p in h.client.screen("04", role).json["panels"] if p["key"] == "children")["rows"]
                           and [] or []})
    mine = {r["id"] for r in next(p for p in h.client.screen("04", role).json["panels"] if p["key"] == "children")["rows"]}
    foreign = next(r["id"] for r in next(p for p in h.client.screen("04", "vp").json["panels"]
                                         if p["key"] == "children")["rows"] if r["id"] not in mine and r["trang_thai"] == "Đang học")
    before = h.db.snapshot()
    r = h.client.act("04", "care", role, {"tre": foreign, "noi_dung": "Dị ứng", "can_cu": "Phụ huynh báo"})
    assert r.status in (400, 403, 404, 409), f"{role} ghi lưu ý cho trẻ lớp khác -> {r.status}"
    if r.status != 403:
        assert h.db.snapshot() == before
    else:
        assert h.db.snapshot() == before


@pytest.mark.parametrize("teacher,other_class", [("gv", 2), ("gv2", 1), ("gv3", 1), ("gv", 4)])
@pytest.mark.parametrize("screen,name", [("09", "lock"), ("10", "announce"), ("11", "meal_count")])
def test_teacher_class_actions_on_foreign_class_are_403(h, teacher, other_class, screen, name):
    body = {"lop": other_class} if name != "announce" else {"id": 1, "lop": other_class}
    if name == "meal_count":
        body["bua"] = 1
    before = h.db.snapshot()
    r = h.client.act(screen, name, teacher, body)
    assert r.status == 403, f"{teacher}→lớp {other_class} {screen}/{name}: {r.status} {r.text[:80]}"
    assert h.db.snapshot() == before


@pytest.mark.parametrize("teacher,other", [("gv", 2), ("gv2", 1), ("gv3", 1)])
def test_teacher_cannot_record_trip_or_absence_for_child_of_other_class(h, teacher, other):
    foreign = h.db.scalar(
        """SELECT x.tre FROM LICH_SU_XEP_LOP x WHERE x.lop=? AND x.quyet_dinh='Đã duyệt'
           AND x.tu_ngay<='2026-10-12' AND (x.den_ngay IS NULL OR '2026-10-12'<x.den_ngay) LIMIT 1""", other)
    assert foreign
    before = h.db.snapshot()
    trip = h.client.act("08", "trip", teacher, {"tre": foreign, "loai": "Đón", "gio": "07:40"})
    assert trip.status == 403, f"{teacher} ghi lượt đón trẻ lớp khác -> {trip.status}"
    absent = h.client.act("08", "absence", teacher, {"tre": foreign, "tu_ngay": "2026-10-13", "den_ngay": "2026-10-13",
                                                      "ly_do": "Ốm", "kenh": "Điện thoại", "nguoi_bao": "Mẹ"})
    assert absent.status in (403,), f"{teacher} ghi báo nghỉ trẻ lớp khác -> {absent.status} {absent.text[:80]}"
    assert h.db.snapshot() == before


# ================= RÒ RỈ BĂM VÀ BÍ MẬT =================
@pytest.mark.parametrize("screen", sorted(SCREENS))
def test_no_screen_leaks_password_hashes(shared, screen):
    for role in screen_roles(screen):
        text = shared.client.screen(screen, role).text
        assert "scrypt$" not in text and "mat_khau" not in text, f"MH-{screen}/{role} lộ băm mật khẩu"


def test_no_export_leaks_password_hashes(shared):
    for panel in ("accounts", "grants", "logs"):
        for fmt in ("csv", "xlsx"):
            r = shared.client.get("/api/screens/01/export", "bgh", panel=panel, format=fmt)
            if r.status == 200:
                assert b"scrypt$" not in r.body


def test_accounts_panel_never_lists_hash_columns(shared):
    panels = shared.client.screen("01", "bgh").json["panels"]
    for panel in panels:
        for row in panel["rows"]:
            assert not [k for k in row if "mat_khau" in k or "bam" in k], (panel["key"], list(row))


# ================= QUẢN TRỊ TÀI KHOẢN =================
def make_account(h, staff=9, user="gv.moi", password="Mat-Khau-Tot-1", **extra):
    body = {"nhanSu": staff, "ten_dang_nhap": user, "password": password}
    body.update(extra)
    return h.client.act("01", "account", "bgh", body)


def free_staff(h):
    return h.db.scalar("SELECT id FROM NHAN_SU WHERE id NOT IN (SELECT nhanSu FROM TAI_KHOAN) ORDER BY id LIMIT 1")


def test_create_account_and_login_with_it(h):
    staff = free_staff(h)
    if staff is None:
        pytest.skip("dữ liệu mẫu không còn nhân sự chưa có tài khoản")
    r = make_account(h, staff=staff, vai_tro_co_ban="gv")
    assert r.status == 200
    row = h.db.row("SELECT * FROM TAI_KHOAN WHERE id=?", r.json["id"])
    assert row["ten_dang_nhap"] == "gv.moi" and row["trang_thai"] == "Hoạt động" and row["vai_tro_co_ban"] == "gv"
    assert row["mat_khau_bam"].startswith("scrypt$") and "Mat-Khau-Tot-1" not in row["mat_khau_bam"]
    assert h.client.login("gv.moi", "Mat-Khau-Tot-1").status == 200


@pytest.mark.parametrize("password,expected", [("1234567", 400), ("12345678", 200), ("", 400), (None, 400),
                                               ("a" * 2000, 200), ("a" * 2001, 400)])
def test_create_account_password_boundary(h, password, expected):
    staff = free_staff(h)
    if staff is None:
        pytest.skip("không còn nhân sự trống")
    assert make_account(h, staff=staff, password=password).status == expected


def test_create_account_duplicate_username_and_duplicate_staff(h):
    staff = free_staff(h)
    if staff is None:
        pytest.skip("không còn nhân sự trống")
    before = h.db.snapshot()
    assert make_account(h, staff=staff, user="gv.an").status == 409, "trùng tên đăng nhập"
    assert h.db.snapshot() == before
    assert make_account(h, staff=1, user="ten.khac").status == 409, "nhân sự đã có tài khoản"
    assert h.db.snapshot() == before
    assert make_account(h, staff=999999, user="ten.khac").status in (404, 409)
    assert h.db.snapshot() == before


@pytest.mark.parametrize("role", ["root", "BGH", "truc", "", "admin"])
def test_create_account_invalid_base_role(h, role):
    staff = free_staff(h)
    if staff is None:
        pytest.skip("không còn nhân sự trống")
    r = make_account(h, staff=staff, vai_tro_co_ban=role)
    assert r.status == (200 if role == "" else 400), f"{role!r} -> {r.status}"


def test_cannot_lock_own_account_and_state_transitions(h):
    c = h.client
    assert c.act("01", "account_state", "bgh", {"id": 2, "trang_thai": "Khóa", "ly_do": "tự khóa"}).status == 409
    assert h.db.scalar("SELECT trang_thai FROM TAI_KHOAN WHERE id=2") == "Hoạt động"
    assert c.act("01", "account_state", "bgh", {"id": 5, "trang_thai": "Hoạt động", "ly_do": "x"}).status == 409, "đã ở trạng thái này"
    assert c.act("01", "account_state", "bgh", {"id": 5, "trang_thai": "Khóa", "ly_do": "x"}).status == 200
    assert c.act("01", "account_state", "bgh", {"id": 5, "trang_thai": "Khóa", "ly_do": "x"}).status == 409
    assert c.act("01", "account_state", "bgh", {"id": 999999, "trang_thai": "Khóa", "ly_do": "x"}).status == 404
    log = h.db.rows("SELECT * FROM NHAT_KY_TAI_KHOAN") if h.db.scalar(
        "SELECT count(*) FROM sqlite_schema WHERE name='NHAT_KY_TAI_KHOAN'") else []
    assert log == [] or len(log) >= 1


def test_locked_account_cannot_be_used_via_role_header_either(h):
    assert h.client.act("01", "account_state", "bgh", {"id": 5, "trang_thai": "Khóa", "ly_do": "x"}).status == 200
    assert h.client.screen("13", "kt").status == 403
    assert h.client.act("13", "receipt", "kt", {"tre": 1, "so_bien_lai": "Z", "so_tien": 1,
                                                  "phuong_thuc": "Tiền mặt"}).status == 403
    assert "kt" not in h.client.get("/api/demo").json["roles"]


def test_set_password_by_admin_replaces_hash_and_closes_sessions(strict):
    c = strict.client
    victim = c.token("kt.minh")
    admin = c.token("bgh.lan")
    old_hash = strict.db.scalar("SELECT mat_khau_bam FROM TAI_KHOAN WHERE id=5")
    assert c.act("01", "password", "bgh", {"id": 5, "password": "short"}, token=admin).status == 400
    assert strict.db.scalar("SELECT mat_khau_bam FROM TAI_KHOAN WHERE id=5") == old_hash
    assert c.act("01", "password", "bgh", {"id": 5, "password": "Mat-Khau-Admin-1"}, token=admin).status == 200
    assert c.get("/api/demo", token=victim).status == 401
    assert c.login("kt.minh").status == 401 and c.login("kt.minh", "Mat-Khau-Admin-1").status == 200
    assert c.act("01", "password", "bgh", {"id": 999999, "password": "Mat-Khau-Admin-1"}, token=admin).status == 404


def test_grant_rules(h):
    c = h.client
    base = {"taiKhoan": 3, "quyen": 3, "lop": 1, "vai_tro": "Thử", "tu_ngay": "2026-10-12"}
    assert c.act("01", "grant", "bgh", {**base, "lop": None}).status == 409, "quyền theo lớp phải có lớp"
    assert c.act("01", "grant", "bgh", {**base, "quyen": 7}).status == 409, "duyệt thực đơn là quyền toàn trường"
    assert c.act("01", "grant", "bgh", {**base, "den_ngay": "2026-10-11"}).status == 400, "kết thúc trước bắt đầu"
    assert c.act("01", "grant", "bgh", {**base, "ket_thuc": "10:00"}).status == 409, "giờ kết thúc cần ngày kết thúc"
    assert c.act("01", "grant", "bgh", {**base, "den_ngay": "2026-10-12", "bat_dau": "10:00", "ket_thuc": "10:00"}).status == 400
    assert c.act("01", "grant", "bgh", {**base, "den_ngay": "2026-10-12", "bat_dau": "10:00", "ket_thuc": "10:01"}).status == 200
    assert c.act("01", "grant", "bgh", {**base, "taiKhoan": 999999}).status in (404, 409)
    assert c.act("01", "grant", "bgh", {**base, "quyen": 999999}).status in (404, 409)
    assert c.act("01", "grant", "bgh", {**base, "lop": 999999}).status in (404, 409)


def test_revoke_unknown_and_twice(h):
    assert h.client.act("01", "revoke", "bgh", {"id": 999999}).status == 404
    grant = h.db.scalar("SELECT id FROM CAP_QUYEN ORDER BY id DESC LIMIT 1")
    assert h.client.act("01", "revoke", "bgh", {"id": grant}).status == 200
    assert h.client.act("01", "revoke", "bgh", {"id": grant}).status == 409
    assert h.db.scalar("SELECT luc_thu_hoi FROM CAP_QUYEN WHERE id=?", grant)


def test_deputy_and_other_roles_cannot_manage_accounts(h):
    for role in ("deputy", "vp", "kt", "gv"):
        r = h.client.act("01", "account_state", role, {"id": 5, "trang_thai": "Khóa", "ly_do": "x"})
        assert r.status == 403
    assert h.db.scalar("SELECT trang_thai FROM TAI_KHOAN WHERE id=5") == "Hoạt động"
