"""L33: một tài khoản giữ nhiều hệ thống con (UC-01 bước 2, ca "Kiêm nhiệm"; khảo sát README §4, §7).

Ba điều phải giữ khi một người kiêm nhiệm: chức năng của từng hệ thống con không bị gộp, thu hồi có hiệu lực ngay,
và người lập không tự duyệt được dù đang giữ cả hai vai.
"""
import dataclasses
import sqlite3
import threading
from contextlib import closing

import pytest

from cases import (APPROVE, CASES, NEXT_WEEK, OCT, REJECT, account, assign, batch, bill, child, group, intake_body,
                   meal_adjust, new_care, new_leave, new_menu, new_staff, new_subsystem, report, staff, staff_change)
from contract import ACTIONS, SCREENS
from harness import DAY, PASSWORD

STAMP = "2026-10-12 16:15"
MAIN = {"vp.ngoc": "vp", "kt.minh": "kt", "bep.thu": "bep", "gv.an": "gv", "gv.ha": "gv2", "bgh.huong": "deputy",
        "bgh.lan": "bgh"}


def roles_of(api, token):
    reply = api.http("GET", "/api/demo", headers={"X-Session-Token": token})
    assert reply.status == 200, reply
    return reply.json["roles"]


def second_account(api, role, username="nv.hai", number=98):
    """Tài khoản của một nhân sự khác cùng bộ phận."""
    person = new_staff(api, teaching=True, number=number)
    api.ok("bgh", "01", "account", {"nhanSu": person, "ten_dang_nhap": username, "password": PASSWORD,
                                    "vai_tro_co_ban": role})
    return api.login(username)


# ---------------------------------------------------------------- cấp thêm
@pytest.mark.parametrize("username, extra", [
    ("vp.ngoc", "kt"), ("kt.minh", "vp"), ("bgh.huong", "vp"), ("bep.thu", "kt"), ("vp.ngoc", "gv"), ("gv.an", "bep"),
    ("kt.minh", "deputy"), ("bgh.huong", "bgh")])
def test_cap_them_thi_dung_duoc_ca_hai_vai(api, username, extra):
    """Phiên đang mở nhận thêm vai ngay; chỉ thêm đúng một vai, vai chính đứng đầu."""
    token = api.login(username)
    before = list(roles_of(api, token))
    assert extra not in before and before[0] == MAIN[username]
    new_subsystem(api, username, extra)
    after = list(roles_of(api, token))
    assert after[:2] == [MAIN[username], extra] and set(after) == {*before, extra}
    for role in (MAIN[username], extra):
        for screen, allowed in SCREENS.items():
            assert api.screen(role, screen, token=token).status == (200 if role in allowed.split() else 403), (role, screen)


@pytest.mark.parametrize("role", ["vp", "kt"])
def test_chuc_nang_hai_he_thong_con_khong_bi_gop(api, role):
    """Giữ cả Văn phòng và Kế toán: làm việc bằng vai nào chỉ chạy được đúng lệnh của vai đó."""
    new_subsystem(api, "vp.ngoc", "kt")
    token = api.token("vp")
    for action in ACTIONS:
        first = action.fields[0]
        reply = api.do(role, action.screen, action.key, {**action.sample(), first.name: []}, token=token)
        assert reply.status == (400 if role in action.roles else 403), (action.id, reply)
    for screen, allowed in SCREENS.items():
        if role in allowed.split():
            shown = {spec["key"] for spec in api.screen(role, screen, token=token).json["actions"]}
            assert shown == {a.key for a in ACTIONS if a.screen == screen and role in a.roles}, screen


def test_khong_neu_vai_thi_dung_he_thong_con_chinh(api):
    """Kế toán kiêm văn phòng: không chọn vai thì vẫn vào bằng Kế toán, không theo thứ tự danh sách vai."""
    new_subsystem(api, "kt.minh", "vp")
    reply = api.http("GET", "/api/screens/13", headers={"X-Session-Token": api.token("kt")})
    assert (reply.status, reply.json.get("actor")) == (200, "kt")


def test_giu_nhieu_hon_hai_he_thong_con(api):
    for extra in ("kt", "bep", "gv"):
        new_subsystem(api, "vp.ngoc", extra)
    assert list(roles_of(api, api.token("vp")))[:4] == ["vp", "kt", "bep", "gv"]


def test_ten_vai_giao_vien_kiem_nhiem_khong_mang_ten_nguoi_khac(api):
    new_subsystem(api, "vp.ngoc", "gv")
    assert roles_of(api, api.token("vp"))["gv"] == "Giáo viên"
    assert roles_of(api, api.token("gv"))["gv"] == "Giáo viên An"


def test_giao_vien_kiem_nhiem_chi_vao_lop_duoc_phan_cong(api):
    """Có hệ thống con Giáo viên chưa đủ: phạm vi lớp vẫn theo phân công (NV05)."""
    person = new_staff(api, teaching=True, degree=True)
    api.ok("bgh", "01", "account", {"nhanSu": person, "ten_dang_nhap": "vp.moi", "password": PASSWORD, "vai_tro_co_ban": "vp"})
    new_subsystem(api, "vp.moi", "gv")
    token = api.login("vp.moi")
    api.refused(403, "gv", "09", "lock", {"lop": group(api, "A")}, token=token)
    assign(api, person, "A")
    assert api.screen("gv", "09", token=token, group=group(api, "A")).status == 200
    assert api.screen("gv", "09", token=token, group=group(api, "B")).status == 403


# ---------------------------------------------------------------- từ chối cấp
def grant_body(api, username="vp.ngoc", role="kt"):
    return {"taiKhoan": account(api, username), "vai_tro": role, "ly_do": "Kiêm nhiệm"}


@pytest.mark.parametrize("username, role", [
    ("vp.ngoc", "vp"), ("kt.minh", "kt"), ("bgh.lan", "bgh"), ("bgh.huong", "deputy"), ("gv.an", "gv"), ("gv.ha", "gv"),
    ("gv.mai", "gv")])
def test_khong_cap_lai_he_thong_con_chinh(api, username, role):
    api.refused(409, "bgh", "01", "subsystem_grant", grant_body(api, username, role), field="vai_tro")


def test_khong_cap_trung(api):
    new_subsystem(api, "vp.ngoc", "kt")
    api.refused(409, "bgh", "01", "subsystem_grant", grant_body(api), field="vai_tro")
    new_subsystem(api, "vp.ngoc", "bep")


def test_hai_yeu_cau_cap_cung_luc_chi_mot_duoc_ghi(api):
    api.token("bgh")
    before = api.count("CAP_HE_THONG_CON")
    results, gate = [], threading.Barrier(4)

    def send():
        gate.wait()
        results.append(api.do("bgh", "01", "subsystem_grant", grant_body(api)).status)

    threads = [threading.Thread(target=send) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(results) == [200, 409, 409, 409] and api.count("CAP_HE_THONG_CON") == before + 1


@pytest.mark.parametrize("role", ["gv2", "gv3", "truc", "nh", "td", "VP", "", "vp,kt", None])
def test_he_thong_con_khong_hop_le(api, role):
    """Chỉ năm bộ phận của khảo sát §5; quyền chuyên trách cấp bằng thao tác riêng."""
    api.refused(400, "bgh", "01", "subsystem_grant", grant_body(api, role=role), field="vai_tro")


def test_tai_khoan_khong_ton_tai(api):
    api.refused(404, "bgh", "01", "subsystem_grant", {**grant_body(api), "taiKhoan": 999})
    api.refused(404, "bgh", "01", "subsystem_revoke", {"id": 999, "ly_do": "x"})


def test_khong_mo_tai_khoan_thu_hai_cho_mot_nguoi(api):
    """ERD: mỗi nhân sự có tối đa một tài khoản, nên kiêm nhiệm không đi đường mở thêm tài khoản."""
    api.refused(409, "bgh", "01", "account", {"nhanSu": staff(api, "VP01"), "ten_dang_nhap": "vp.ketoan",
                                              "password": PASSWORD, "vai_tro_co_ban": "kt"})


@pytest.mark.parametrize("status, start, expected", [("Nghỉ", DAY, 409), ("Nghỉ", "2026-10-13", 200),
                                                     ("Tạm nghỉ", DAY, 409), ("Tạm nghỉ", "2026-10-13", 200)])
def test_chi_cap_cho_nguoi_dang_lam_viec(api, status, start, expected):
    """UC-01 bước 1, ranh giới đúng ngày hiệu lực của biến động."""
    staff_change(api, staff(api, "VP01"), status, start, "2026-11-01" if status == "Tạm nghỉ" else None)
    assert api.do("bgh", "01", "subsystem_grant", grant_body(api)).status == expected


# ---------------------------------------------------------------- thu hồi
def test_thu_hoi_co_hieu_luc_ngay_voi_phien_dang_mo(api):
    key = new_subsystem(api, "vp.ngoc", "kt")
    token = api.token("vp")
    assert api.screen("kt", "13", token=token).status == 200
    api.ok("bgh", "01", "subsystem_revoke", {"id": key, "ly_do": "Hết kiêm nhiệm"})
    assert api.screen("kt", "13", token=token).status == 403
    api.refused(403, "kt", "12", "bill", {"tre": child(api), "ky": OCT}, token=token)
    assert api.http("GET", "/api/inbox", headers=api.headers("kt", token)).status == 403
    assert "kt" not in roles_of(api, token)
    assert api.screen("vp", "04", token=token).status == 200


def test_lich_su_cap_va_thu_hoi(api):
    """NFR-04: giữ người, thời điểm, lý do của từng lần; cấp lại là dòng mới."""
    first = new_subsystem(api, "vp.ngoc", "kt", "Kế toán nghỉ sinh")
    api.at("2026-10-13", "09:30").ok("bgh", "01", "subsystem_revoke", {"id": first, "ly_do": "Kế toán đi làm lại"})
    api.refused(409, "bgh", "01", "subsystem_revoke", {"id": first, "ly_do": "Lần hai"})
    second = new_subsystem(api, "vp.ngoc", "kt", "Kiêm nhiệm lại")
    assert api.rows("SELECT * FROM CAP_HE_THONG_CON WHERE id>=? ORDER BY id", first) == [
        {"id": first, "taiKhoan": 7, "vai_tro": "kt", "ly_do": "Kế toán nghỉ sinh", "nguoi_cap": 2, "luc_cap": STAMP,
         "nguoi_thu_hoi": 2, "luc_thu_hoi": "2026-10-13 09:30", "ly_do_thu_hoi": "Kế toán đi làm lại"},
        {"id": second, "taiKhoan": 7, "vai_tro": "kt", "ly_do": "Kiêm nhiệm lại", "nguoi_cap": 2,
         "luc_cap": "2026-10-13 09:30", "nguoi_thu_hoi": None, "luc_thu_hoi": None, "ly_do_thu_hoi": None}]
    assert "kt" in roles_of(api, api.token("vp"))


def test_thu_hoi_mot_vai_khong_dong_vai_khac(api):
    keys = {role: new_subsystem(api, "vp.ngoc", role) for role in ("kt", "bep")}
    api.ok("bgh", "01", "subsystem_revoke", {"id": keys["kt"], "ly_do": "x"})
    roles = roles_of(api, api.token("vp"))
    assert "bep" in roles and "nh" in roles and "kt" not in roles


def test_khong_tu_thu_hoi_quyen_quan_tri_dang_dung(api):
    """Như quy tắc không tự khóa tài khoản: người khác thu hồi thì được."""
    key = new_subsystem(api, "bgh.huong", "bgh")
    token = api.token("deputy")
    api.refused(409, "bgh", "01", "subsystem_revoke", {"id": key, "ly_do": "x"}, token=token)
    other = new_subsystem(api, "bgh.huong", "vp")
    api.ok("bgh", "01", "subsystem_revoke", {"id": other, "ly_do": "x"}, token=token)
    api.ok("bgh", "01", "subsystem_revoke", {"id": key, "ly_do": "x"})
    api.refused(403, "bgh", "01", "subsystem_grant", grant_body(api), token=token)


@pytest.mark.parametrize("way", ["khóa", "nghỉ việc"])
def test_khoa_hoac_nghi_viec_dong_moi_vai(api, way):
    new_subsystem(api, "vp.ngoc", "kt")
    token = api.token("vp")
    if way == "khóa":
        api.ok("bgh", "01", "account_state", {"id": account(api, "vp.ngoc"), "trang_thai": "Khóa", "ly_do": "x"})
    else:
        staff_change(api, staff(api, "VP01"), "Nghỉ", DAY)
    for role, screen in (("vp", "04"), ("kt", "13")):
        assert api.screen(role, screen, token=token).status == 401


# ---------------------------------------------------------------- người lập không tự duyệt
# Quyết định -> (tài khoản lập hồ sơ trong ca mẫu, hệ thống con duyệt được cấp thêm cho chính người đó).
DECISIONS = {
    ("02", "waiver_decide"): ("kt.minh", "deputy"), ("04", "intake_decide"): ("vp.ngoc", "bgh"),
    ("04", "birthdate_decide"): ("vp.ngoc", "bgh"), ("04", "guardian_main_decide"): ("vp.ngoc", "bgh"),
    ("04", "care_confirm"): ("vp.ngoc", "deputy"), ("04", "care_reject"): ("vp.ngoc", "deputy"),
    ("05", "placement_decide"): ("vp.ngoc", "deputy"), ("05", "opening_decide"): ("vp.ngoc", "deputy"),
    ("06", "staff_confirm"): ("vp.ngoc", "deputy"), ("07", "plan_decide"): ("vp.ngoc", "deputy"),
    ("07", "leave_decide"): ("gv.an", "deputy"), ("07", "substitute_decide"): ("vp.ngoc", "deputy"),
    ("08", "cancel_decide"): ("gv.an", "deputy"), ("08", "pickup_decide"): ("gv.an", "deputy"),
    ("09", "attendance_decide"): ("gv.an", "deputy"), ("10", "menu_decide"): ("bep.thu", "deputy"),
    ("11", "meal_confirm"): ("gv.an", "bep"), ("12", "bill_decide"): ("kt.minh", "deputy"),
    ("13", "voucher_decide"): ("kt.minh", "deputy"), ("14", "report_decide"): ("vp.ngoc", "deputy"),
}
# Ban giám hiệu tự duyệt danh mục và lớp do mình lập: câu hỏi H7 còn chờ nhóm chốt, kiêm nhiệm không mở thêm gì mới.
OPEN_QUESTION = {("02", "catalog_approve"), ("02", "class_approve")}


def test_khong_bo_sot_luong_duyet_nao():
    words = ("_decide", "_confirm", "_approve", "_reject")
    assert {(a.screen, a.key) for a in ACTIONS if a.key.endswith(words)} == set(DECISIONS) | OPEN_QUESTION


@pytest.mark.parametrize("decision", DECISIONS, ids="-".join)
def test_kiem_nhiem_khong_tu_duyet_ho_so_cua_minh(api, decision):
    """Cùng một yêu cầu: chính người lập bị 403, người khác duyệt được."""
    username, extra = DECISIONS[decision]
    role, body = CASES[decision](api)
    new_subsystem(api, username, extra)
    api.refused(403, extra, *decision, body, token=api.token(MAIN[username]))
    api.ok(role, *decision, body)


@pytest.mark.parametrize("decision", [d for d in DECISIONS if d not in {("04", "care_confirm"), ("04", "care_reject"),
                                                                       ("06", "staff_confirm"), ("11", "meal_confirm")}],
                         ids="-".join)
def test_kiem_nhiem_khong_tu_tu_choi_ho_so_cua_minh(api, decision):
    username, extra = DECISIONS[decision]
    _, body = CASES[decision](api)
    reject = "Yêu cầu bổ sung" if decision == ("14", "report_decide") else REJECT
    new_subsystem(api, username, extra)
    api.refused(403, extra, *decision, {**body, "quyet_dinh": reject}, token=api.token(MAIN[username]))


@pytest.mark.parametrize("kind", ["bảng thu", "thực đơn", "tiếp nhận"])
@pytest.mark.parametrize("part", ["người lập", "người trình"])
def test_nguoi_lap_va_nguoi_trinh_deu_khong_duyet(api, kind, part):
    """Hai người cùng bộ phận: một người lập, một người trình. Cả hai đều không được duyệt."""
    main = {"bảng thu": "kt", "thực đơn": "bep", "tiếp nhận": "vp"}[kind]
    other = second_account(api, main)
    if kind == "bảng thu":
        key = bill(api, child(api))
        submit, decide = ("12", "bill_submit", {"id": key}), ("12", "bill_decide")
    elif kind == "thực đơn":
        key = new_menu(api)[0]
        submit, decide = ("10", "menu_submit", {"id": key}), ("10", "menu_decide")
    else:
        key = api.ok("vp", "04", "intake", intake_body())["id"]
        submit, decide = ("04", "intake_submit", {"dot": key}), ("04", "intake_decide")
    api.ok(main, *submit, token=other)
    username = {"kt": "kt.minh", "bep": "bep.thu", "vp": "vp.ngoc"}[main]
    blocked, token = (username, api.token(main)) if part == "người lập" else ("nv.hai", other)
    new_subsystem(api, blocked, "bgh")
    api.refused(403, "bgh", *decide, {"id": key, "quyet_dinh": APPROVE}, token=token)
    api.ok("bgh", *decide, {"id": key, "quyet_dinh": APPROVE})


def test_bep_duoc_giao_duyet_thuc_don_khong_tu_duyet(api):
    """Quyền chuyên trách cũng là vai thứ hai: bếp có quyền Duyệt thực đơn vẫn cần người khác duyệt bản của mình."""
    menu = new_menu(api, step=1)[0]
    api.ok("bgh", "01", "grant", {"taiKhoan": account(api, "bep.thu"), "quyen": 7, "vai_tro": "Duyệt", "tu_ngay": DAY})
    body = {"id": menu, "quyet_dinh": APPROVE}
    api.refused(403, "td", "10", "menu_decide", body, token=api.token("bep"))
    api.ok("td", "10", "menu_decide", body)


def test_thu_hoi_vai_lap_roi_van_khong_tu_duyet(api):
    """Lập lúc còn kiêm nhiệm, thu hồi vai lập rồi duyệt: vẫn là cùng một người."""
    key = new_subsystem(api, "bgh.huong", "vp")
    care = api.ok("vp", "04", "care", {"tre": child(api), "noi_dung": "Dị ứng sữa", "can_cu": "Phiếu", "tu_ngay": DAY},
                  token=api.token("deputy"))["id"]
    api.ok("bgh", "01", "subsystem_revoke", {"id": key, "ly_do": "x"})
    api.refused(403, "deputy", "04", "care_confirm", {"id": care})


def test_kiem_nhiem_van_duyet_ho_so_nguoi_khac(api):
    """Phó hiệu trưởng kiêm Văn phòng (khảo sát §7): chỉ bị chặn ở hồ sơ của mình."""
    new_subsystem(api, "bgh.huong", "vp")
    api.ok("deputy", "04", "care_confirm", {"id": new_care(api, child(api))})
    api.ok("deputy", "07", "leave_decide", {"id": new_leave(api, approve=False), "quyet_dinh": APPROVE})


def test_duyet_don_nghi_cua_nguoi_khac_khi_kiem_giao_vien(api):
    new_subsystem(api, "gv.an", "deputy")
    mine, other = new_leave(api, "gv", approve=False), new_leave(api, "gv2", approve=False)
    token = api.token("gv")
    api.refused(403, "deputy", "07", "leave_decide", {"id": mine, "quyet_dinh": APPROVE}, token=token)
    api.ok("deputy", "07", "leave_decide", {"id": other, "quyet_dinh": APPROVE}, token=token)


def test_ben_giao_va_ben_nhan_suat_la_hai_nguoi(api):
    """UC-15 bước 5: phiếu giao nhận cần xác nhận của hai bên."""
    key = batch(api)
    new_subsystem(api, "gv.an", "bep")
    api.ok("bep", "11", "meal_send", {"bangChot": key, "thuc_giao": 3}, token=api.token("gv"))
    api.refused(403, "gv", "11", "meal_receive", {"bangChot": key, "thuc_nhan": 3})


def test_bep_kiem_giao_vien_van_xac_nhan_de_nghi_cua_nguoi_khac(api):
    new_subsystem(api, "bep.thu", "gv")
    api.ok("bep", "11", "meal_confirm", {"id": meal_adjust(api, batch(api)), "so_xac_nhan": 1})


def test_ho_so_cu_khong_co_nguoi_lap_van_duyet_duoc(api):
    """CSDL đã phát chưa lưu người lập: không được khóa cứng các hồ sơ đang chờ."""
    key = bill(api, child(api), step=1)
    api.execute("UPDATE BANG_PHAI_THU SET nguoi_lap=NULL, nguoi_trinh=NULL WHERE id=?", key)
    api.ok("deputy", "12", "bill_decide", {"id": key, "quyet_dinh": APPROVE})


@pytest.mark.parametrize("table, make, submitted", [
    ("BANG_PHAI_THU", lambda api: bill(api, child(api), step=1), True), ("THUC_DON", lambda api: new_menu(api, NEXT_WEEK, 1)[0], True),
    ("DOT_TIEP_NHAN", lambda api: api.ok("vp", "04", "intake_submit", intake_body())["id"], True),
    ("LUU_Y", lambda api: new_care(api, child(api)), False),
    ("BIEN_DONG_NHAN_SU", lambda api: staff_change(api, staff(api, "GV03"), "Nghỉ", "2026-10-19", confirm=False), False)])
def test_luu_nguoi_lap_va_nguoi_trinh(api, table, make, submitted):
    row = api.get(table, make(api))
    author = {"BANG_PHAI_THU": 5, "THUC_DON": 6}.get(table, 7)
    assert row["nguoi_lap"] == author
    if submitted:
        assert row["nguoi_trinh"] == author


# ---------------------------------------------------------------- báo cáo không lẫn bộ phận
def test_bao_cao_cua_hai_bo_phan_khong_lan_nhau(api):
    """Khảo sát §4: người kiêm Văn phòng và Kế toán chỉ thấy báo cáo của bộ phận đang làm việc."""
    new_subsystem(api, "vp.ngoc", "kt")
    token = api.token("vp")
    office = report(api, "vp")
    money = api.ok("kt", "14", "report", {"loai": "THU", "hinh_thuc": "Định kỳ", "ky": "2026-10", "pham_vi": "Toàn trường"},
                   token=token)["id"]
    for role, own, foreign, department in (("vp", office, money, "Giáo vụ"), ("kt", money, office, "Kế toán")):
        reply = api.screen(role, "14", token=token)
        rows = next(p for p in reply.json["panels"] if p["key"] == "mine")["rows"]
        assert own in {row["id"] for row in rows} and {row["bo_phan"] for row in rows} == {department}
        api.refused(403, role, "14", "report_edit", {"id": foreign, "ghi_chu": "x"}, token=token)
        api.refused(403, role, "14", "report_send", {"id": foreign}, token=token)


# ---------------------------------------------------------------- màn hình MH-01
def test_man_hinh_hien_he_thong_con_kiem_nhiem(api):
    kept = new_subsystem(api, "vp.ngoc", "kt", "Văn phòng kiêm kế toán")
    gone = new_subsystem(api, "bep.thu", "vp")
    api.ok("bgh", "01", "subsystem_revoke", {"id": gone, "ly_do": "Hết việc"})
    rows = {row["id"]: row for row in api.panel("bgh", "01", "subsystems")}
    assert (rows[kept]["ho_ten"], rows[kept]["ten_dang_nhap"], rows[kept]["vai_tro_kiem_nhiem"], rows[kept]["trang_thai"],
            rows[kept]["ly_do"], rows[kept]["luc_thu_hoi"]) == (
        api.value("SELECT ho_ten FROM NHAN_SU WHERE ma='VP01'"), "vp.ngoc", "kt", "Có hiệu lực", "Văn phòng kiêm kế toán", None)
    assert (rows[gone]["trang_thai"], rows[gone]["ly_do_thu_hoi"]) == ("Thu hồi", "Hết việc")
    extras = {row["ten_dang_nhap"]: row["he_thong_con_kiem_nhiem"] for row in api.panel("bgh", "01", "accounts")}
    assert extras["vp.ngoc"] == "kt" and extras["bep.thu"] is None
    reply = api.http("GET", "/api/screens/01/export?panel=subsystems", headers=api.headers("bgh"))
    assert reply.status == 200 and reply.raw[:2] == b"PK"


# ---------------------------------------------------------------- CSDL
def test_csdl_tu_chan_cap_trung_va_thu_hoi_thieu_thong_tin(api):
    key = new_subsystem(api, "vp.ngoc", "kt")
    for sql in ("INSERT INTO CAP_HE_THONG_CON(taiKhoan,vai_tro,ly_do,nguoi_cap,luc_cap) VALUES (7,'kt','x',2,'2026-10-12 16:15')",
                "INSERT INTO CAP_HE_THONG_CON(taiKhoan,vai_tro,ly_do,nguoi_cap,luc_cap) VALUES (7,'gv2','x',2,'2026-10-12 16:15')",
                f"UPDATE CAP_HE_THONG_CON SET luc_thu_hoi='2026-10-12 16:15' WHERE id={key}"):
        with pytest.raises(sqlite3.IntegrityError):
            api.execute(sql)


def test_nang_cap_csdl_da_phat(api, tmp_path):
    """CSDL đã phát chưa có bảng và cột mới: mở lại thì được thêm, dữ liệu cũ giữ nguyên, chạy lần hai không đổi."""
    from src.infrastructure.schema import prepare_database
    old = tmp_path / "cu.db"
    old.write_bytes(api.template)
    added = {"DOT_TIEP_NHAN": ("nguoi_lap", "nguoi_trinh"), "LUU_Y": ("nguoi_lap",), "BIEN_DONG_NHAN_SU": ("nguoi_lap",),
             "BANG_PHAI_THU": ("nguoi_lap", "nguoi_trinh"), "THUC_DON": ("nguoi_lap", "nguoi_trinh")}

    def columns(db, table):
        return [row[1] for row in db.execute(f"PRAGMA table_info({table})")]

    with closing(sqlite3.connect(old)) as db, db:
        current = {row[0] for row in db.execute("SELECT name FROM sqlite_schema WHERE sql IS NOT NULL")}
        db.execute("DROP TABLE CAP_HE_THONG_CON")
        for table, names in added.items():
            for name in names:
                db.execute(f"ALTER TABLE {table} DROP COLUMN {name}")
            assert not set(names) & set(columns(db, table))
        before = {table: db.execute(f"SELECT count(*) FROM {table}").fetchone() for table in added}
    settings = dataclasses.replace(api.settings.database, path=old)
    for _ in range(2):
        assert prepare_database(settings) == "upgraded"
        with closing(sqlite3.connect(old)) as db:
            assert {row[0] for row in db.execute("SELECT name FROM sqlite_schema WHERE sql IS NOT NULL")} == current
            for table, names in added.items():
                assert set(names) <= set(columns(db, table))
                assert db.execute(f"SELECT count(*) FROM {table}").fetchone() == before[table]
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert db.execute("PRAGMA foreign_key_check").fetchall() == []
