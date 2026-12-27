"""Trạng thái: gửi lặp, gửi đồng thời, thao tác sai thứ tự, tự duyệt, và dữ liệu của lớp khác."""
import threading

import pytest

from cases import (APPROVE, CASES, NOV, REJECT, VERIFY, WED, account, adjustment, arrive, assign, attendance_of,
                   batch, bill, child, depart, group, guardian, meal_adjust, move, new_care, new_class, new_entry,
                   new_intake, new_leave, new_line, new_menu, new_opening, new_period, new_plan, new_staff, new_waiver,
                   pickup, report, staff, staff_change, voucher)

# Lệnh chỉ được có tác dụng một lần: tạo bản ghi có mã duy nhất, chuyển trạng thái, quyết định, hủy, khóa.
ONCE = """01/account 01/account_state 01/revoke 02/class 02/class_approve 02/catalog_submit 02/catalog_approve
02/catalog_end 02/class_end 02/waiver_decide 02/waiver_revoke 03/config 04/guardian_main_request
04/guardian_main_decide 04/authorization_replace 04/care_reject 04/care_end 04/intake 04/intake_submit 04/intake_decide
04/authorization 04/authorization_revoke 04/care_confirm 04/birthdate_decide 05/placement_decide 05/opening
05/opening_submit 05/opening_decide 06/staff 06/staff_paper 06/staff_confirm 07/plan 07/plan_submit 07/homeroom_change
07/plan_decide 07/leave 07/leave_decide 07/substitute_decide 08/absence_cancel 08/absence 08/trip 08/cancel
08/cancel_decide 08/pickup_verify 08/pickup_decide 09/lock 09/attendance_decide 10/meal 10/menu_submit 10/menu_decide
11/meal_count 11/meal_confirm 11/meal_send 11/meal_receive 12/period_add 12/period_close 12/bill 12/bill_submit
12/bill_decide 12/bill_publish 13/receipt 13/credit 13/voucher_decide 14/report 14/report_send 14/report_decide""".split()
# Bản nháp bị xóa hẳn nên lần hai không còn bản ghi.
GONE = ["02/catalog_cancel", "02/class_cancel"]
# Lệnh sửa: gửi lại cùng nội dung được nhận, không sinh thêm bản ghi nghiệp vụ.
EDITS = {"04/child_edit": "TRE", "04/contact_edit": "NGUOI_LIEN_HE", "04/guardian_edit": "GIAM_HO",
         "04/paper_edit": "GIAY_TO_TIEP_NHAN", "05/opening_line": "DONG_MO_LOP", "06/staff_edit": "NHAN_SU",
         "06/credential_edit": "VAN_BANG", "06/staff_paper_edit": "GIAY_TO_NHAN_SU", "07/assignment_edit": "PHAN_CONG",
         "10/dish_edit": "BUA_AN", "12/period_edit": "KY_THU", "14/report_edit": "PHIEN_BAN_BAO_CAO",
         "01/password": "TAI_KHOAN"}


def prepared(api, name):
    screen, key = name.split("/")
    role, body = CASES[screen, key](api)
    return role, screen, key, body


@pytest.mark.parametrize("name", ONCE)
def test_gui_lai_lan_hai_bi_chan(api, name):
    args = prepared(api, name)
    api.ok(*args)
    api.refused(409, *args)


@pytest.mark.parametrize("name", GONE)
def test_xoa_nhap_lan_hai_khong_con_ban_ghi(api, name):
    args = prepared(api, name)
    api.ok(*args)
    api.refused(404, *args)


@pytest.mark.parametrize("name", EDITS)
def test_sua_lai_cung_noi_dung_khong_sinh_ban_ghi(api, name):
    args = prepared(api, name)
    api.ok(*args)
    before = api.count(EDITS[name])
    api.ok(*args)
    assert api.count(EDITS[name]) == before


@pytest.mark.parametrize("name", ONCE + GONE)
def test_bam_dup_dong_thoi_chi_mot_lan_co_tac_dung(api, name):
    """Bốn yêu cầu giống nhau gửi cùng lúc: đúng một yêu cầu thành công."""
    role, screen, key, body = prepared(api, name)
    token = api.token(role)
    gate, replies = threading.Barrier(4), []

    def send():
        gate.wait()
        replies.append(api.do(role, screen, key, body, token=token).status)

    threads = [threading.Thread(target=send) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    lost = 404 if name in GONE else 409
    assert sorted(replies) == [200, lost, lost, lost]
    assert api.rows("PRAGMA foreign_key_check") == []


# ---------------------------------------------------------------- sai trạng thái
def closed_waiver(api, decision=REJECT):
    key = new_waiver(api, child(api), approve=False)
    api.ok("bgh", "02", "waiver_decide", {"id": key, "quyet_dinh": decision})
    return key


def rejected(api, role, screen, key, body):
    api.ok(role, screen, key, body)
    return body["id"]


def draft_plan(api):
    plan = new_plan(api)
    new_line(api, plan, new_staff(api, teaching=True, degree=True))
    return plan


def sent_plan(api):
    plan = draft_plan(api)
    api.ok("vp", "07", "plan_submit", {"id": plan})
    return plan


def rejected_care(api):
    return rejected(api, "deputy", "04", "care_reject", {"id": new_care(api, child(api)), "ly_do": "Thiếu giấy"})


def rejected_pickup(api):
    return rejected(api, "nh", "08", "pickup_decide", {"id": pickup(api, child(api), 1), "quyet_dinh": REJECT, "ly_do": "Sai"})


def received_batch(api):
    key = batch(api)
    api.ok("bep", "11", "meal_send", {"bangChot": key, "thuc_giao": 3})
    api.ok("gv", "11", "meal_receive", {"bangChot": key, "thuc_nhan": 3})
    return key


def sent_batch(api):
    key = batch(api)
    api.ok("bep", "11", "meal_send", {"bangChot": key, "thuc_giao": 3})
    return key


def pending_batch(api):
    key = batch(api)
    meal_adjust(api, key)
    return key


def cancelled_trip(api):
    return rejected(api, "gv", "08", "cancel", {"id": arrive(api, child(api)), "ly_do": "Nhầm"})


def departed(api):
    trip = arrive(api, child(api))
    depart(api, child(api))
    return trip


def rejected_leave(api):
    return rejected(api, "bgh", "07", "leave_decide", {"id": new_leave(api, approve=False), "quyet_dinh": REJECT})


def rejected_move(api):
    key = move(api, child(api), "Chuyển lớp", "2026-10-19", to="B", approve=False)
    return rejected(api, "bgh", "05", "placement_decide", {"id": key, "quyet_dinh": REJECT})


def rejected_voucher(api):
    key = voucher(api, child(api), "Điều chỉnh khoản", 1000, approve=False, chieu_dieu_chinh="Giảm",
                  khoanGoc=api.value("SELECT id FROM KHOAN_PHAI_THU WHERE bang=?", bill(api, child(api), step=3)))
    return rejected(api, "bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": REJECT, "ly_do": "Sai"})


WRONG = {
    "danh_mục_nháp_duyệt": lambda a: ("bgh", "02", "catalog_approve", {"id": new_entry(a)}),
    "danh_mục_đã_duyệt_trình_lại": lambda a: ("bgh", "02", "catalog_submit", {"id": new_entry(a, steps=2)}),
    "danh_mục_đã_duyệt_xóa": lambda a: ("bgh", "02", "catalog_cancel", {"id": new_entry(a, steps=2)}),
    "danh_mục_chờ_duyệt_ngừng": lambda a: ("bgh", "02", "catalog_end",
                                           {"id": new_entry(a, steps=1), "den_ngay": "2026-11-02"}),
    "danh_mục_nháp_ngừng": lambda a: ("bgh", "02", "catalog_end", {"id": new_entry(a), "den_ngay": "2026-11-02"}),
    "lớp_đã_duyệt_xóa": lambda a: ("vp", "02", "class_cancel", {"id": new_class(a, approve=True)["term"]}),
    "lớp_chưa_duyệt_ngừng": lambda a: ("bgh", "02", "class_end",
                                       {"id": new_class(a)["term"], "den_ngay": "2026-11-02"}),
    "miễn_giảm_đã_từ_chối_duyệt": lambda a: ("bgh", "02", "waiver_decide", {"id": closed_waiver(a), "quyet_dinh": APPROVE}),
    "miễn_giảm_đã_từ_chối_thu_hồi": lambda a: ("bgh", "02", "waiver_revoke", {"id": closed_waiver(a), "ly_do": "x"}),
    "miễn_giảm_chờ_duyệt_thu_hồi": lambda a: ("bgh", "02", "waiver_revoke",
                                              {"id": new_waiver(a, child(a), approve=False), "ly_do": "x"}),
    "miễn_giảm_đã_duyệt_từ_chối": lambda a: ("bgh", "02", "waiver_decide",
                                             {"id": closed_waiver(a, APPROVE), "quyet_dinh": REJECT}),
    "hồ_sơ_nháp_duyệt": lambda a: ("bgh", "04", "intake_decide", {"id": new_intake(a)["id"], "quyet_dinh": APPROVE}),
    "hồ_sơ_đã_duyệt_từ_chối": lambda a: ("bgh", "04", "intake_decide",
                                         {"id": new_intake(a, approve=True)["id"], "quyet_dinh": REJECT, "ly_do": "x"}),
    "lưu_ý_từ_chối_xác_nhận": lambda a: ("deputy", "04", "care_confirm", {"id": rejected_care(a)}),
    "lưu_ý_từ_chối_kết_thúc": lambda a: ("vp", "04", "care_end",
                                         {"id": rejected_care(a), "den_ngay": "2026-10-20", "ly_do": "x"}),
    "lưu_ý_xác_nhận_từ_chối": lambda a: ("deputy", "04", "care_reject",
                                         {"id": new_care(a, child(a), confirm=True), "ly_do": "x"}),
    "lưu_ý_chờ_kết_thúc": lambda a: ("vp", "04", "care_end",
                                     {"id": new_care(a, child(a)), "den_ngay": "2026-10-20", "ly_do": "x"}),
    "chuyển_lớp_từ_chối_duyệt": lambda a: ("bgh", "05", "placement_decide", {"id": rejected_move(a), "quyet_dinh": APPROVE}),
    "chuyển_lớp_đã_duyệt_từ_chối": lambda a: (
        "bgh", "05", "placement_decide",
        {"id": move(a, child(a), "Chuyển lớp", "2026-10-19", to="B"), "quyet_dinh": REJECT}),
    "mở_lớp_nháp_duyệt": lambda a: ("bgh", "05", "opening_decide",
                                    {"id": new_opening(a)["id"], "quyet_dinh": APPROVE, "so_quyet_dinh": "Q1"}),
    "mở_lớp_chờ_duyệt_sửa_dòng": lambda a: (
        "vp", "05", "opening_line",
        {"id": a.value("SELECT id FROM DONG_MO_LOP WHERE moLop=? LIMIT 1", new_opening(a, submit=True)["id"]),
         "xu_ly": "Thôi học", "ghi_chu": "x"}),
    "phương_án_nháp_duyệt": lambda a: ("bgh", "07", "plan_decide", {"id": draft_plan(a), "quyet_dinh": APPROVE}),
    "phương_án_chờ_thêm_dòng": lambda a: (
        "vp", "07", "assignment", {"lop": group(a, "B"), "giaoVien": 1, "phuongAn": sent_plan(a), "vai_tro": "Phụ lớp",
                                   "ca": "Ngày", "bat_dau": "07:00", "ket_thuc": "17:30", "tu_ngay": "2026-11-02"}),
    "phương_án_chờ_sửa_dòng": lambda a: (
        "vp", "07", "assignment_edit", {"id": a.value("SELECT id FROM PHAN_CONG WHERE phuongAn=?", sent_plan(a)),
                                        "xu_ly": "Sửa", "ca": "Sáng", "bat_dau": "07:00", "ket_thuc": "12:00"}),
    "phương_án_rỗng_trình": lambda a: ("vp", "07", "plan_submit", {"id": new_plan(a)}),
    "đơn_nghỉ_từ_chối_duyệt": lambda a: ("bgh", "07", "leave_decide", {"id": rejected_leave(a), "quyet_dinh": APPROVE}),
    "đơn_nghỉ_đã_duyệt_từ_chối": lambda a: ("bgh", "07", "leave_decide", {"id": new_leave(a), "quyet_dinh": REJECT}),
    "trả_khi_chưa_đón": lambda a: (a.at(WED, "16:30"), "gv", "08", "trip",
                                   {"tre": child(a), "loai": "Trả", "gio": "16:30", "giamHo": guardian(a, child(a))})[1:],
    "hủy_lượt_đã_hủy": lambda a: ("gv", "08", "cancel", {"id": cancelled_trip(a), "ly_do": "x"}),
    "hủy_lượt_đón_khi_đã_trả": lambda a: ("gv", "08", "cancel", {"id": departed(a), "ly_do": "x"}),
    "duyệt_hủy_lượt_trả_chưa_xin": lambda a: (
        "hy", "08", "cancel_decide", {"id": (arrive(a, child(a)), depart(a, child(a)))[1], "quyet_dinh": APPROVE}),
    "nhận_hộ_sau_khi_trả": lambda a: (
        "gv", "08", "pickup_request",
        {"luotDon": departed(a), "ho_ten": "A", "quan_he": "B", "sdt": "1", "cccd": "2"}),
    "nhận_hộ_trên_lượt_đã_hủy": lambda a: (
        "gv", "08", "pickup_request",
        {"luotDon": cancelled_trip(a), "ho_ten": "A", "quan_he": "B", "sdt": "1", "cccd": "2"}),
    "nhận_hộ_duyệt_khi_chưa_xác_minh": lambda a: ("nh", "08", "pickup_decide",
                                                  {"id": pickup(a, child(a)), "quyet_dinh": APPROVE}),
    "nhận_hộ_đã_từ_chối_duyệt": lambda a: ("nh", "08", "pickup_decide", {"id": rejected_pickup(a), "quyet_dinh": APPROVE}),
    "nhận_hộ_đã_từ_chối_xác_minh": lambda a: ("gv", "08", "pickup_verify", {"id": rejected_pickup(a), **VERIFY}),
    "trả_bằng_yêu_cầu_chưa_duyệt": lambda a: (
        "gv", "08", "trip", {"tre": child(a), "loai": "Trả", "gio": "15:00", "yeuCau": pickup(a, child(a), 1)}),
    "trả_bằng_yêu_cầu_bị_từ_chối": lambda a: (
        "gv", "08", "trip", {"tre": child(a), "loai": "Trả", "gio": "15:00", "yeuCau": rejected_pickup(a)}),
    "điều_chỉnh_khi_chưa_khóa": lambda a: (
        "gv", "09", "attendance_request",
        {"id": (arrive(a, child(a)), attendance_of(a, child(a))["id"])[1], "ly_do": "x", "chung_cu": "y"}),
    "thực_đơn_nháp_duyệt": lambda a: ("bgh", "10", "menu_decide", {"id": new_menu(a)[0], "quyet_dinh": APPROVE}),
    "thực_đơn_rỗng_trình": lambda a: ("bep", "10", "menu_submit", {"id": new_menu(a, meals=())[0]}),
    "thực_đơn_nháp_thông_báo": lambda a: ("gv", "10", "announce", {"id": new_menu(a)[0], "lop": group(a, "A")}),
    "thực_đơn_chờ_sửa_món": lambda a: ("bep", "10", "dish_edit", {"id": new_menu(a, step=1)[1][0], "mon": "x"}),
    "thực_đơn_đã_duyệt_sửa_món": lambda a: ("bep", "10", "dish_edit", {"id": new_menu(a, step=2)[1][0], "mon": "x"}),
    "thực_đơn_đã_duyệt_thêm_bữa": lambda a: (
        "bep", "10", "meal", {"thucDon": new_menu(a, step=2)[0], "ngay": "2026-10-20", "bua": "Xế", "mon": "x"}),
    "phản_hồi_bữa_chưa_thông_báo": lambda a: (
        "gv", "10", "meal_feedback", {"tre": child(a), "bua": new_menu(a, step=2)[1][0], "noi_dung": "x"}),
    "nhận_suất_khi_bếp_chưa_giao": lambda a: ("gv", "11", "meal_receive", {"bangChot": batch(a), "thuc_nhan": 3}),
    "giao_suất_khi_còn_đề_nghị": lambda a: ("bep", "11", "meal_send", {"bangChot": pending_batch(a), "thuc_giao": 3}),
    "điều_chỉnh_suất_đã_giao": lambda a: (
        "gv", "11", "meal_adjust", {"bangChot": sent_batch(a), "chieu": "Tăng", "so_de_nghi": 1, "ly_do": "x"}),
    "giao_suất_đã_bàn_giao": lambda a: ("bep", "11", "meal_send", {"bangChot": received_batch(a), "thuc_giao": 3}),
    "bảng_thu_nháp_duyệt": lambda a: ("bgh", "12", "bill_decide", {"id": bill(a, child(a)), "quyet_dinh": APPROVE}),
    "bảng_thu_nháp_phát_hành": lambda a: ("kt", "12", "bill_publish", {"id": bill(a, child(a))}),
    "bảng_thu_chờ_phát_hành": lambda a: ("kt", "12", "bill_publish", {"id": bill(a, child(a), step=1)}),
    "bảng_thu_đã_duyệt_trình": lambda a: ("kt", "12", "bill_submit", {"id": bill(a, child(a), step=2)}),
    "bảng_thu_phát_hành_trả_lại": lambda a: ("bgh", "12", "bill_decide",
                                             {"id": bill(a, child(a), step=3), "quyet_dinh": REJECT}),
    "đối_soát_vào_bảng_đã_trình": lambda a: ("kt", "12", "reconcile", {"id": bill(a, child(a), NOV, step=1), "kyGoc": 1}),
    "đóng_kỳ_còn_bảng_nháp": lambda a: ("kt", "12", "period_close", {"id": (bill(a, child(a), NOV), NOV)[1]}),
    "chứng_từ_đã_từ_chối_duyệt": lambda a: ("bgh", "13", "voucher_decide",
                                            {"id": rejected_voucher(a), "quyet_dinh": APPROVE}),
    "báo_cáo_nháp_duyệt": lambda a: ("bgh", "14", "report_decide", {"id": report(a), "quyet_dinh": APPROVE}),
    "báo_cáo_đã_duyệt_gửi_lại": lambda a: ("vp", "14", "report_send", {"id": report(a, step=2)}),
    "báo_cáo_đã_gửi_sửa": lambda a: ("vp", "14", "report_edit", {"id": report(a, step=1), "ghi_chu": "x"}),
}


@pytest.mark.parametrize("name", WRONG)
def test_sai_trang_thai_hoac_sai_thu_tu(api, name):
    api.refused(409, *WRONG[name](api))


def closed_period(api):
    key = new_period(api)
    api.ok("kt", "12", "period_close", {"id": key})
    return key


def test_ky_da_dong_khong_lap_bang(api):
    api.refused(409, "kt", "12", "bill", {"tre": child(api, "C"), "ky": closed_period(api)})


def test_ky_da_dong_khong_sua(api):
    api.refused(409, "kt", "12", "period_edit", {"id": closed_period(api), "ma": "2026-12", "tu_ngay": "2026-12-01",
                                                 "den_ngay": "2026-12-30", "han_nop": "2026-12-15"})


# ---------------------------------------------------------------- từ chối phải có lý do (NFR nhật ký, UC tương ứng)
REASONS = {
    "giám_hộ_chính": lambda a: ("bgh", *CASE_ID(a, "04", "guardian_main_decide")),
    "ngày_sinh": lambda a: ("bgh", *CASE_ID(a, "04", "birthdate_decide")),
    "hồ_sơ_tiếp_nhận": lambda a: ("bgh", *CASE_ID(a, "04", "intake_decide")),
    "nhận_trẻ_hộ": lambda a: ("nh", *CASE_ID(a, "08", "pickup_decide")),
    "điều_chỉnh_chuyên_cần": lambda a: ("cc", *CASE_ID(a, "09", "attendance_decide")),
    "chứng_từ": lambda a: ("bgh", *CASE_ID(a, "13", "voucher_decide")),
}


def CASE_ID(api, screen, key):
    return screen, key, CASES[screen, key](api)[1]["id"]


@pytest.mark.parametrize("name", REASONS)
def test_tu_choi_phai_co_ly_do(api, name):
    role, screen, key, record = REASONS[name](api)
    api.refused(409, role, screen, key, {"id": record, "quyet_dinh": REJECT})
    api.refused(409, role, screen, key, {"id": record, "quyet_dinh": REJECT, "ly_do": "   "})
    api.ok(role, screen, key, {"id": record, "quyet_dinh": REJECT, "ly_do": "Thiếu căn cứ"})


def test_bang_thu_tra_lai_phai_co_y_kien(api):
    """UC-06 bước 10: trả lại kèm ý kiến; ý kiến giữ tới lần quyết định sau, duyệt không kèm ý kiến thì xóa."""
    role, body = CASES["12", "bill_decide"](api)
    key = body["id"]
    for empty in ({}, {"y_kien": ""}, {"y_kien": "   "}, {"y_kien": None}):
        api.refused(409, role, "12", "bill_decide", {"id": key, "quyet_dinh": REJECT, **empty})
    api.ok(role, "12", "bill_decide", {"id": key, "quyet_dinh": REJECT, "y_kien": "Thừa một ngày ăn"})
    row = api.get("BANG_PHAI_THU", key)
    assert (row["trang_thai"], row["y_kien"]) == ("Nháp", "Thừa một ngày ăn")
    assert {item["id"]: item["y_kien"] for item in api.panel("kt", "12", "bill")}[key] == "Thừa một ngày ăn"
    api.ok("kt", "12", "bill_submit", {"id": key})
    assert api.get("BANG_PHAI_THU", key)["y_kien"] == "Thừa một ngày ăn"
    api.ok(role, "12", "bill_decide", {"id": key, "quyet_dinh": APPROVE})
    assert api.get("BANG_PHAI_THU", key)["y_kien"] is None


def test_thuc_don_tra_lai_phai_co_ghi_chu(api):
    menu, _ = new_menu(api, step=1)
    api.refused(409, "bgh", "10", "menu_decide", {"id": menu, "quyet_dinh": REJECT})
    api.ok("bgh", "10", "menu_decide", {"id": menu, "quyet_dinh": REJECT, "ghi_chu": "Thiếu rau"})
    row = api.get("THUC_DON", menu)
    assert (row["trang_thai"], row["ghi_chu_duyet"]) == ("Nháp", "Thiếu rau")


# ---------------------------------------------------------------- tự duyệt
def grant(api, username, permission, code="A"):
    """Cấp thêm quyền cho một tài khoản để dựng tình huống một người giữ cả vai lập và vai duyệt."""
    names = {"nh": (2, "Người duyệt ngoại lệ"), "hy": (5, "Người duyệt hủy"), "cc": (6, "Người duyệt chuyên cần")}
    key, title = names[permission]
    return api.insert("CAP_QUYEN", taiKhoan=account(api, username), ma_quyen=api.value("SELECT ma FROM QUYEN WHERE id=?", key), lop=group(api, code), vai_tro=title, pham_vi="lớp",
                      tu_luc="2026-10-01", den_luc="2027-01-01", nguoi_cap=2)


def as_user(api, username_role, role, screen, action, body, status=403):
    before = api.snapshot()
    reply = api.do(role, screen, action, body, token=api.token(username_role))
    assert reply.status == status, reply
    assert api.snapshot() == before


@pytest.mark.parametrize("decision", [APPROVE, REJECT])
def test_nguoi_huy_khong_tu_duyet_huy_luot_tra(api, decision):
    grant(api, "gv.an", "hy")
    arrive(api, child(api))
    trip = depart(api, child(api))
    api.ok("gv", "08", "cancel", {"id": trip, "ly_do": "Nhầm"})
    as_user(api, "gv", "hy", "08", "cancel_decide", {"id": trip, "quyet_dinh": decision})


@pytest.mark.parametrize("decision", [APPROVE, REJECT])
def test_nguoi_lap_yeu_cau_nhan_ho_khong_tu_duyet(api, decision):
    grant(api, "gv.an", "nh")
    key = pickup(api, child(api), step=1)
    as_user(api, "gv", "nh", "08", "pickup_decide", {"id": key, "quyet_dinh": decision, "ly_do": "x"})


def test_nguoi_xac_minh_khong_tu_duyet(api):
    grant(api, "gv.mai", "nh")
    key = pickup(api, child(api))
    api.ok("truc", "08", "pickup_verify", {"id": key, **VERIFY})
    as_user(api, "gv3", "nh", "08", "pickup_decide", {"id": key, "quyet_dinh": APPROVE})


@pytest.mark.parametrize("decision", [APPROVE, REJECT])
def test_nguoi_de_nghi_dieu_chinh_khong_tu_duyet(api, decision):
    grant(api, "gv.an", "cc")
    key = adjustment(api, child(api))
    as_user(api, "gv", "cc", "09", "attendance_decide", {"id": key, "quyet_dinh": decision, "ly_do": "x"})


# ---------------------------------------------------------------- dữ liệu của lớp khác
TEACHER = [name for name in """08/trip 08/cancel 08/pickup_request 08/pickup_verify 09/lock 09/absence_conclude 09/attendance_request
10/announce 10/meal_feedback 11/meal_count 11/meal_adjust 11/meal_receive""".split()]


@pytest.mark.parametrize("other", ["gv2", "gv3"])
@pytest.mark.parametrize("name", TEACHER)
def test_giao_vien_lop_khac_bi_chan(api, name, other):
    """Bản ghi thuộc lớp A. Giáo viên lớp B, C gửi đúng ID vẫn bị từ chối 403."""
    _, screen, key, body = prepared(api, name)
    api.refused(403, other, screen, key, body)


@pytest.mark.parametrize("role, code", [("gv", "B"), ("gv", "C"), ("gv2", "A"), ("gv3", "A"), ("gv3", "B")])
def test_giao_vien_ghi_cho_tre_lop_khac(api, role, code):
    api.at(WED, "07:40")
    tre = child(api, code, day=WED)
    api.refused(403, role, "08", "trip", {"tre": tre, "loai": "Đón", "gio": "07:35"})
    api.refused(403, role, "08", "absence", {"tre": tre, "tu_ngay": WED, "den_ngay": WED, "ly_do": "x",
                                             "kenh": "Zalo", "nguoi_bao": "Mẹ"})
    api.refused(403, role, "04", "care", {"tre": tre, "noi_dung": "x", "can_cu": "y", "tu_ngay": WED})


@pytest.mark.parametrize("code", ["B", "C"])
def test_nhan_su_truc_chi_trong_lop_duoc_cap(api, code):
    api.at(WED, "07:40")
    api.refused(403, "truc", "08", "trip", {"tre": child(api, code), "loai": "Đón", "gio": "07:35"})


@pytest.mark.parametrize("screen", ["04", "08", "09", "10", "11"])
@pytest.mark.parametrize("role, own", [("gv", "A"), ("gv2", "B"), ("gv3", "C")])
def test_giao_vien_khong_doc_duoc_lop_khac(api, screen, role, own):
    for code in "ABC":
        reply = api.screen(role, screen, group=group(api, code))
        assert reply.status == (200 if code == own else 403), (code, reply)


@pytest.mark.parametrize("screen", ["04", "05", "08", "09", "10", "11", "14"])
@pytest.mark.parametrize("role, own", [("gv", "A"), ("gv2", "B"), ("gv3", "C")])
def test_man_hinh_giao_vien_khong_chua_tre_lop_khac(api, screen, role, own):
    reply = api.screen(role, screen)
    if reply.status == 403:
        assert "panels" not in (reply.json or {})
        return
    text = reply.raw.decode()
    for code in {"A", "B", "C"} - {own}:
        for tre in children_only(api, code, own):
            assert f'"{tre["ma"]}"' not in text, f"MH-{screen} của giáo viên lớp {own} chứa trẻ {tre['ma']} lớp {code}"


def children_only(api, code, own):
    """Trẻ của lớp `code`, bỏ trẻ từng hoặc sẽ thuộc lớp `own`."""
    return api.rows("""SELECT DISTINCT t.ma FROM TRE t JOIN LICH_SU_XEP_LOP x ON x.tre=t.id JOIN LOP l ON l.id=x.lop
                       WHERE l.ma=? AND t.id NOT IN (SELECT y.tre FROM LICH_SU_XEP_LOP y JOIN LOP m ON m.id=y.lop
                       WHERE m.ma=?)""", code, own)


def test_giao_vien_khong_sua_bao_cao_nguoi_khac(api):
    key = report(api, "gv")
    for role in ("gv2", "vp", "kt", "bep"):
        api.refused(403, role, "14", "report_edit", {"id": key, "ghi_chu": "x"})
        api.refused(403, role, "14", "report_send", {"id": key})


def test_giao_vien_khong_bao_cao_lop_khac(api):
    """QT-BC-02: giáo viên lớp A không tạo được báo cáo chuyên cần lớp B."""
    api.refused(403, "gv", "14", "report", {"loai": "CC", "hinh_thuc": "Định kỳ", "ky": "2026-10", "pham_vi": "B"})


def test_van_phong_khac_khong_sua_phuong_an_khong_phai_minh(api):
    """Dòng phân công chỉ người lập phương án thêm được; giáo viên không được sửa."""
    line = new_line(api, new_plan(api), new_staff(api, teaching=True, degree=True))
    api.refused(403, "gv", "07", "assignment_edit", {"id": line, "xu_ly": "Xóa"})


def test_don_nghi_ghi_cho_chinh_nguoi_gui(api):
    key = new_leave(api, "gv2", approve=False)
    assert api.get("DON_NGHI", key)["nhanSu"] == api.value("SELECT nhanSu FROM TAI_KHOAN WHERE ten_dang_nhap='gv.ha'")


def test_phan_cong_moi_mo_quyen_lop(api):
    """Giáo viên lớp A được phân công phụ lớp B từ 14/10 buổi chiều: có quyền lớp B đúng trong ca."""
    person = new_staff(api, teaching=True, degree=True)
    api.ok("bgh", "01", "account", {"nhanSu": person, "ten_dang_nhap": "gv.tam", "password": "Mat-khau-moi-1",
                                    "vai_tro_co_ban": "gv"})
    assign(api, person, "B", start="2026-10-14", bat_dau="12:00", ket_thuc="17:30", ca="Chiều")
    token = api.login("gv.tam", "Mat-khau-moi-1")
    tre = child(api, "B", day=WED)
    arrive(api, tre, role="gv2")
    for hour, status in (("11:59", 403), ("12:00", 200)):
        api.at(WED, hour)
        reply = api.do("gv", "08", "trip", {"tre": tre, "loai": "Trả", "gio": hour, "giamHo": guardian(api, tre)}, token=token)
        assert reply.status == status, (hour, reply)


def test_nghi_dai_ngay_cua_nhan_su_khong_mat_ho_so(api):
    """QT-NS-03: nghỉ việc không xóa hồ sơ và lịch sử phân công."""
    person = staff(api, "GV03")
    lines = api.count("PHAN_CONG", "giaoVien=?", person)
    staff_change(api, person, "Nghỉ", "2026-10-19")
    api.at("2026-10-26")
    assert api.count("NHAN_SU", "id=?", person) == 1
    assert api.count("PHAN_CONG", "giaoVien=?", person) == lines
