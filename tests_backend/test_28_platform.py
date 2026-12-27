"""F1.0 – Tài khoản, phân quyền, danh mục, lớp, cấu hình mốc giờ (UC-01, UC-02, UC-03)."""
import pytest

from cases import (CLASS_BODY, CONFIG, OCT, WED, account, arrive, assign, attendance_of, bill, child, group, lock, move,
                   new_class, new_entry, new_leave, new_line, new_opening, new_plan, new_staff, staff, staff_change)
from harness import DAY, PASSWORD


def login_status(api, username, password=PASSWORD):
    return api.http("POST", "/api/login", {"ten_dang_nhap": username, "mat_khau": password}).status


def new_account(person, username="nv.moi", role="gv"):
    return {"nhanSu": person, "ten_dang_nhap": username, "password": PASSWORD, "vai_tro_co_ban": role}


# ---------------------------------------------------------------- tài khoản
@pytest.mark.parametrize("role, screen", [("gv", "09"), ("vp", "04"), ("kt", "13"), ("bep", "11"), ("bgh", "01"), ("deputy", "03")])
def test_tao_tai_khoan_cho_nhan_su_da_xac_nhan(api, role, screen):
    person = new_staff(api, teaching=True)
    key = api.ok("bgh", "01", "account", new_account(person, role=role))["id"]
    assert (api.get("TAI_KHOAN", key)["nhanSu"], api.get("TAI_KHOAN", key)["trang_thai"]) == (person, "Hoạt động")
    token = api.login("nv.moi")
    assert api.screen(role, screen, token=token).status == 200


def test_khong_tao_tai_khoan_cho_nhan_su_chua_xac_nhan(api):
    """UC-01 'Nhân sự chưa xác nhận': chặn tạo tài khoản."""
    api.blocked("bgh", "01", "account", new_account(new_staff(api)))


@pytest.mark.parametrize("operation", ["tạo", "mở lại"])
def test_khong_kich_hoat_tai_khoan_cua_nguoi_da_nghi_viec(api, operation):
    """UC-01 bước 1: nhân sự đã nghỉ việc thì không tạo, không kích hoạt tài khoản."""
    if operation == "tạo":
        person = new_staff(api, teaching=True)
        staff_change(api, person, "Nghỉ", "2026-10-13")
        api.at("2026-10-14", "08:00")
        api.blocked("bgh", "01", "account", new_account(person))
    else:
        staff_change(api, staff(api, "KT01"), "Nghỉ", "2026-10-13")
        api.at("2026-10-14", "08:00")
        body = {"id": account(api, "kt.minh"), "trang_thai": "Khóa", "ly_do": "Nghỉ việc"}
        api.ok("bgh", "01", "account_state", body)
        api.blocked("bgh", "01", "account_state", {**body, "trang_thai": "Hoạt động"})


def test_ten_dang_nhap_duy_nhat(api):
    api.refused(409, "bgh", "01", "account", new_account(new_staff(api, teaching=True), "gv.an"))


def test_kiem_nhiem_hai_he_thong_con(api):
    """UC-01 bước 2, ca 'Kiêm nhiệm': nhân viên văn phòng kiêm kế toán được cấp cả hai hệ thống con."""
    key = account(api, "vp.ngoc")
    assert api.get("TAI_KHOAN", key)["nhanSu"] == staff(api, "VP01")
    api.ok("bgh", "01", "subsystem_grant", {"taiKhoan": key, "vai_tro": "kt", "ly_do": "Văn phòng kiêm kế toán"})
    token = api.login("vp.ngoc")
    # Mỗi hệ thống con giữ đúng chức năng của mình: Văn phòng không thu tiền, Kế toán không xem hồ sơ trẻ.
    for role, screen, status in (("vp", "04", 200), ("kt", "13", 200), ("vp", "13", 403), ("kt", "04", 403)):
        assert api.screen(role, screen, token=token).status == status, (role, screen)


def test_dat_lai_mat_khau(api):
    api.ok("bgh", "01", "password", {"id": account(api, "bep.thu"), "password": "Mat-khau-moi-1"})
    assert login_status(api, "bep.thu") == 401 and login_status(api, "bep.thu", "Mat-khau-moi-1") == 200


def test_khoa_roi_mo_tai_khoan(api):
    """NFR-04: mỗi lần khóa, mở lưu người thực hiện, thời điểm, lý do."""
    key = account(api, "bep.thu")
    before = api.count("NHAT_KY_TAI_KHOAN")
    for state, status in (("Khóa", 401), ("Hoạt động", 200)):
        api.ok("bgh", "01", "account_state", {"id": key, "trang_thai": state, "ly_do": "Lý do " + state})
        api.refused(409, "bgh", "01", "account_state", {"id": key, "trang_thai": state, "ly_do": "x"})
        assert login_status(api, "bep.thu") == status
    rows = api.rows("SELECT * FROM NHAT_KY_TAI_KHOAN ORDER BY id")[before:]
    assert [r["ly_do"] for r in rows] == ["Lý do Khóa", "Lý do Hoạt động"]
    assert {r["nguoi_thuc_hien"] for r in rows} == {2} and {r["luc_ghi"] for r in rows} == {"2026-10-12 16:15"}


def test_khong_tu_khoa_minh(api):
    api.refused(409, "bgh", "01", "account_state", {"id": account(api, "bgh.lan"), "trang_thai": "Khóa", "ly_do": "x"})


# ---------------------------------------------------------------- cấp quyền
def grant_body(api, right=3, code="B", **changes):
    body = {"taiKhoan": account(api, "gv.ha"), "quyen": right, "vai_tro": "Trực", "tu_ngay": DAY, **changes}
    return {**body, "lop": group(api, code)} if code else body


@pytest.mark.parametrize("right", [1, 2, 3, 4, 5, 6])
def test_quyen_theo_lop_phai_co_lop(api, right):
    """UC-01 bước 3: quyền trực, quyền duyệt ngoại lệ gắn lớp và khoảng thời gian."""
    api.refused(409, "bgh", "01", "grant", grant_body(api, right, None))
    api.ok("bgh", "01", "grant", grant_body(api, right))


def test_quyen_duyet_thuc_don_toan_truong(api):
    api.refused(409, "bgh", "01", "grant", grant_body(api, 7))
    api.ok("bgh", "01", "grant", grant_body(api, 7, None))


@pytest.mark.parametrize("window, status", [
    ({"den_ngay": DAY}, 200), ({"den_ngay": "2026-10-11"}, 400), ({"bat_dau": "17:00", "den_ngay": DAY, "ket_thuc": "17:01"}, 200),
    ({"bat_dau": "17:00", "den_ngay": DAY, "ket_thuc": "17:00"}, 400), ({"bat_dau": "17:00", "den_ngay": DAY, "ket_thuc": "16:59"}, 400),
    ({"ket_thuc": "17:00"}, 409), ({}, 200)])
def test_khoang_thoi_gian_cap_quyen(api, window, status):
    assert api.do("bgh", "01", "grant", grant_body(api, **window)).status == status


@pytest.mark.parametrize("day, hour, status", [(WED, "16:59", 403), (WED, "17:00", 200), (WED, "17:59", 200), (WED, "18:00", 403),
                                               ("2026-10-15", "17:30", 403)])
def test_quyen_truc_dung_gio_dung_lop(api, day, hour, status):
    """UC-01 'Quyền trực có thời hạn': 17:00–18:00 ngày 14/10, lớp B; hết khoảng thì tự hết hiệu lực."""
    api.ok("bgh", "01", "grant", {"taiKhoan": account(api, "gv.mai"), "quyen": 3, "lop": group(api, "B"), "vai_tro": "Trực",
                                  "tu_ngay": WED, "bat_dau": "17:00", "den_ngay": WED, "ket_thuc": "18:00"})
    api.at(day, hour)
    assert api.do("truc", "08", "trip", {"tre": child(api, "B", day=day), "loai": "Đón"}).status == status
    if status == 200:
        api.refused(403, "truc", "08", "trip", {"tre": child(api, "C", day=day), "loai": "Đón"})


def test_thu_hoi_hai_lan(api):
    key = api.ok("bgh", "01", "grant", grant_body(api))["id"]
    api.ok("bgh", "01", "revoke", {"id": key})
    assert api.get("CAP_QUYEN", key)["luc_thu_hoi"] == "2026-10-12 16:15"
    api.refused(409, "bgh", "01", "revoke", {"id": key})


# ---------------------------------------------------------------- danh sách lớp để chọn
@pytest.mark.parametrize("day, state", [("2026-10-12", "Đang mở"), ("2026-11-01", "Đang mở"), ("2026-11-02", "Đã ngừng")])
def test_tinh_trang_lop_theo_ngay(api, day, state):
    """UAT QT03, QT04: nháp, đang mở, đã ngừng tách rõ; ngày ngừng là ngày đầu không còn dùng."""
    def states():
        return {row["ma"]: row["tinh_trang"] for row in api.screen("vp", "05").json["groups"]}
    made = new_class(api)
    assert states()["D"] == "Nháp"
    api.ok("bgh", "02", "class_approve", {"id": made["term"], "quyet_dinh": "QĐ-LOP-D"})
    api.ok("bgh", "02", "class_end", {"id": made["term"], "den_ngay": "2026-11-02"})
    api.at(day, "08:00")
    assert states()["D"] == state
    assert states()["A"] == "Đang mở"


def test_lop_nam_hoc_moi_cho_mo(api):
    made = new_opening(api)
    code = api.get("LOP", made["lop"])["ma"]
    assert {row["ma"]: row["tinh_trang"] for row in api.screen("vp", "05").json["groups"]}[code] == "Chờ mở"


# ---------------------------------------------------------------- danh mục
KINDS = ["Biểu phí", "Loại miễn giảm", "Lịch nghỉ", "Loại báo cáo", "Danh mục trường", "Năm học", "Nhóm tuổi"]


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("role", ["bgh", "kt"])
def test_chu_so_huu_danh_muc(api, role, kind):
    """UC-02 bước 1–3: kế toán chỉ lập biểu phí và miễn giảm; ban giám hiệu lập các danh mục còn lại."""
    body = {"loai": kind, "ma": "MOI-1", "gia_tri": "20", "tu_ngay": "2027-09-01"}
    if kind == "Loại báo cáo":  # UC-02 bước 1: gồm bộ phận lập, kỳ, hạn gửi, chỉ tiêu.
        body |= {"chi_tieu": "SS", "bo_phan": "Giáo vụ", "pham_vi": "Toàn trường", "ky": "2027-09", "han_gui": "2027-10-05"}
    reply = api.do(role, "02", "catalog", body)
    if role == "kt":
        assert reply.status == (200 if kind in ("Biểu phí", "Loại miễn giảm") else 403), reply
    elif kind not in ("Biểu phí", "Loại miễn giảm"):
        assert reply.status == 200, reply


@pytest.mark.parametrize("value, status", [("0", 200), ("1", 200), ("3700000", 200), ("-1", 400), ("1.5", 400), ("1e6", 400),
                                           ("ba triệu", 400), ("3.700.000", 400), ("٣", 400)])
def test_don_gia_bieu_phi(api, value, status):
    assert api.do("kt", "02", "catalog", {"loai": "Biểu phí", "ma": "BT", "gia_tri": value, "tu_ngay": "2026-12-01"}).status == status


@pytest.mark.parametrize("cap, status", [("1", 200), ("35", 200), ("36", 409), ("0", 400), ("x", 400)])
def test_tran_nhom_tuoi(api, cap, status):
    """Điều 15: trần cao nhất của các nhóm tuổi là 35 trẻ."""
    assert api.do("bgh", "02", "catalog", {"loai": "Nhóm tuổi", "ma": "Khác", "gia_tri": cap, "tu_ngay": "2026-12-01"}).status == status


@pytest.mark.parametrize("start, status", [("2026-11-30", 409), ("2026-12-01", 200), ("2026-12-02", 200)])
def test_hai_bieu_phi_cung_ma_khong_chong_ngay(api, start, status):
    """QT-HP-01: ban hành phiên mới khi phiên cũ đã có ngày kết thúc; mã viết thường cũng là một mã."""
    new_entry(api, "Biểu phí", "BT", "100", "2026-11-01", "2026-11-30", role="kt", steps=2)
    key = new_entry(api, "Biểu phí", "bt", "200", start, role="kt", steps=1)
    assert api.do("bgh", "02", "catalog_approve", {"id": key, "xac_nhan": "Đã đối chiếu"}).status == status


def test_khong_ngung_bieu_phi_dang_dung(api):
    """UC-02: biểu phí đã dùng cho bảng phải thu thì không ngừng lùi trước kỳ đã lập, không xóa."""
    bill(api, child(api), OCT + 1)
    fee = api.value("SELECT id FROM DANH_MUC WHERE ma='HP'")
    api.refused(409, "bgh", "02", "catalog_end", {"id": fee, "den_ngay": "2026-11-01"})
    api.refused(409, "kt", "02", "catalog_cancel", {"id": fee})


@pytest.mark.parametrize("start, end, status", [(DAY, "2026-10-11", 409), (DAY, DAY, 409), (DAY, "2026-10-13", 200),
                                                ("2026-10-01", "2026-10-11", 409), ("2026-10-01", DAY, 200)])
def test_ngay_ngung_danh_muc(api, start, end, status):
    key = new_entry(api, start=start, steps=2)
    assert api.do("bgh", "02", "catalog_end", {"id": key, "den_ngay": end}).status == status


@pytest.mark.parametrize("start, end, status", [(DAY, "2026-10-11", 409), (DAY, DAY, 200)])
def test_khoang_ngay_danh_muc(api, start, end, status):
    assert api.do("bgh", "02", "catalog", {"loai": "Danh mục trường", "ma": "X", "gia_tri": "x", "tu_ngay": start, "den_ngay": end}).status == status


@pytest.mark.parametrize("start, end, status", [("2026-12-23", "2026-12-24", 200), ("2026-12-24", "2026-12-25", 409),
                                                ("2026-12-26", "2026-12-26", 409), ("2026-12-27", "2026-12-28", 200)])
def test_lich_nghi_khong_chong(api, start, end, status):
    new_entry(api, "Lịch nghỉ", "N1", "Nghỉ 1", "2026-12-25", "2026-12-26", steps=2)
    key = new_entry(api, "Lịch nghỉ", "N2", "Nghỉ 2", start, end, steps=1)
    assert api.do("bgh", "02", "catalog_approve", {"id": key, "xac_nhan": "Đã đối chiếu"}).status == status


def test_lich_nghi_dung_ngay_da_khoa_can_doi_chieu(api):
    """UC-02 'đổi lịch nghỉ': ảnh hưởng ngày đã khóa thì cảnh báo để đối chiếu."""
    key = new_entry(api, "Lịch nghỉ", "N1", "Nghỉ", DAY, DAY, steps=1)
    api.refused(409, "bgh", "02", "catalog_approve", {"id": key})
    api.ok("bgh", "02", "catalog_approve", {"id": key, "xac_nhan": "Đã đối chiếu"})


@pytest.mark.parametrize("steps", [1, 2])
def test_chi_huy_danh_muc_nhap(api, steps):
    """NFR-04: mục đã trình hoặc đã duyệt không xóa được."""
    api.refused(409, "bgh", "02", "catalog_cancel", {"id": new_entry(api, steps=steps)})


def test_nam_hoc_dang_dung_khong_ngung(api):
    for code in ("2026-2027", "4-5 tuổi"):
        key = api.value("SELECT id FROM DANH_MUC WHERE ma=?", code)
        api.refused(409, "bgh", "02", "catalog_end", {"id": key, "den_ngay": "2026-12-01"})


# ---------------------------------------------------------------- lớp
@pytest.mark.parametrize("age, cap", [("Nhà trẻ", 20), ("3-4 tuổi", 25), ("4-5 tuổi", 30), ("5-6 tuổi", 35)])
@pytest.mark.parametrize("extra, status", [(-1, 200), (0, 200), (1, 409)])
def test_chi_tieu_theo_dieu_15(api, age, cap, extra, status):
    """QT-XL-01, UC-02 'Chỉ tiêu vượt trần': 4–5 tuổi 31 trẻ bị chặn lưu."""
    assert api.do("vp", "02", "class", {**CLASS_BODY, "nhom_tuoi": age, "chi_tieu": cap + extra}).status == status


@pytest.mark.parametrize("start, end, status", [("2026-07-31", None, 409), ("2026-08-01", None, 200), ("2026-10-12", "2027-07-31", 200),
                                                ("2026-10-12", "2027-08-01", 409), ("2026-10-12", "2026-10-11", 409),
                                                ("2026-10-12", "2026-10-12", 200)])
def test_hieu_luc_lop_trong_nam_hoc(api, start, end, status):
    body = {**CLASS_BODY, "tu_ngay": start, **({"den_ngay": end} if end else {})}
    assert api.do("vp", "02", "class", body).status == status


@pytest.mark.parametrize("field, value", [("nam_hoc", "2030-2031"), ("nhom_tuoi", "9-10 tuổi"), ("ma", "A")])
def test_lop_sai_tham_chieu(api, field, value):
    api.refused(409, "vp", "02", "class", {**CLASS_BODY, field: value})


@pytest.mark.parametrize("target, status", [(7, 409), (8, 200)])
def test_chi_tieu_moi_khong_thap_hon_si_so(api, target, status):
    """Lớp A đang có 8 trẻ."""
    term = api.ok("vp", "02", "class_revise", {"lop": group(api, "A"), "chi_tieu": target, "tu_ngay": "2026-10-13"})["id"]
    assert api.do("bgh", "02", "class_approve", {"id": term, "quyet_dinh": "QĐ-2"}).status == status


def targets(api, day):
    return [r["chi_tieu"] for r in api.rows("""SELECT chi_tieu FROM HIEU_LUC_LOP WHERE lop=1 AND trang_thai='Hoạt động' AND tu_ngay<=?
                                               AND (den_ngay IS NULL OR den_ngay>?)""", day, day)]


def test_chi_tieu_tam_thoi_roi_tro_lai(api):
    """Mỗi ngày lớp có đúng một chỉ tiêu: 25, rồi 28 từ 02/11 đến hết 30/11, rồi trở lại 25."""
    term = api.ok("vp", "02", "class_revise", {"lop": 1, "chi_tieu": 28, "tu_ngay": "2026-11-02", "den_ngay": "2026-11-30"})["id"]
    api.ok("bgh", "02", "class_approve", {"id": term, "quyet_dinh": "QĐ-2"})
    assert [targets(api, day) for day in ("2026-11-01", "2026-11-02", "2026-11-30", "2026-12-01")] == [[25], [28], [28], [25]]


@pytest.mark.parametrize("start, status", [("2026-10-11", 409), ("2026-10-12", 200)])
def test_chi_tieu_moi_khong_hoi_to(api, start, status):
    assert api.do("vp", "02", "class_revise", {"lop": 1, "chi_tieu": 28, "tu_ngay": start}).status == status


@pytest.mark.parametrize("number", ["QĐ-1", "Chưa duyệt"])
def test_lop_chi_duyet_mot_lan(api, number):
    """Số quyết định do người dùng gõ không được làm lớp đã duyệt quay lại trạng thái chờ duyệt."""
    term = new_class(api)["term"]
    first = api.do("bgh", "02", "class_approve", {"id": term, "quyet_dinh": number})
    if first.status == 200:
        api.refused(409, "bgh", "02", "class_approve", {"id": term, "quyet_dinh": "QĐ-2"})
    assert first.status in (200, 400, 409) and (number != "QĐ-1" or first.status == 200)


def test_khong_ngung_lop_con_tre(api):
    api.refused(409, "bgh", "02", "class_end", {"id": 1, "den_ngay": "2026-11-02"})


@pytest.mark.parametrize("end, status", [("2026-10-11", 409), (DAY, 409), ("2026-10-13", 200)])
def test_ngay_ngung_lop(api, end, status):
    assert api.do("bgh", "02", "class_end", {"id": new_class(api, approve=True)["term"], "den_ngay": end}).status == status


@pytest.mark.parametrize("end, status", [("2026-11-12", 409), ("2026-11-13", 409), ("2026-11-14", 200)])
def test_khong_ngung_lop_con_phan_cong(api, end, status):
    """QT-PC-01: giáo viên chỉ dạy lớp đang hoạt động. Phân công đến hết 13/11 thì lớp ngừng sớm nhất từ 14/11."""
    term = new_class(api, approve=True)["term"]
    assign(api, new_staff(api, teaching=True, degree=True), "D", den_ngay="2026-11-13")
    assert api.do("bgh", "02", "class_end", {"id": term, "den_ngay": end}).status == status


@pytest.mark.parametrize("submitted, status", [(False, 200), (True, 409)])
def test_phuong_an_cho_duyet_giu_lop_ban_nhap_thi_khong(api, submitted, status):
    term, person = new_class(api, approve=True)["term"], new_staff(api, teaching=True, degree=True)
    plan = new_plan(api, "PA-GIU", "2026-10-12")
    new_line(api, plan, person, "D", "Phụ lớp", "2026-10-12")
    if submitted:
        api.ok("vp", "07", "plan_submit", {"id": plan})
    assert api.do("bgh", "02", "class_end", {"id": term, "den_ngay": "2026-11-14"}).status == status


def test_khong_xoa_lop_da_duyet(api):
    api.refused(409, "bgh", "02", "class_cancel", {"id": new_class(api, approve=True)["term"]})


# ---------------------------------------------------------------- cấu hình mốc giờ
def configure(api, **changes):
    return api.do("bgh", "03", "config", {**CONFIG, **changes})


@pytest.mark.parametrize("changes, status", [
    ({}, 200), ({"chot_sang": "08:30"}, 200), ({"chot_sang": "08:31"}, 409), ({"ban_giao": "09:10"}, 409), ({"ban_giao": "09:01"}, 409),
    ({"ban_giao": "08:59"}, 200), ({"don_tu": "08:30"}, 409), ({"don_tu": "08:31"}, 409), ({"tra_tu": "17:30"}, 409),
    ({"tra_tu": "17:31"}, 409), ({"tra_tu": "17:29"}, 200), ({"khoa_ngay": "08:29"}, 409)])
def test_thu_tu_moc_gio(api, changes, status):
    """UC-03 bước 4: chốt sáng ≤ bàn giao < khóa; bắt đầu khung đón, khung trả trước giờ kết thúc."""
    before = api.count("CAU_HINH")
    assert configure(api, **changes).status == status
    assert api.count("CAU_HINH") == before + (status == 200)


def test_cau_hinh_khong_ap_dung_ngay_da_van_hanh(api):
    """UC-03 'Đổi trong ngày đang vận hành': 14/10 đã có lượt đón → hiệu lực sớm nhất 15/10; 14/10 giữ mốc 09:00."""
    arrive(api, child(api))
    api.at(WED, "08:00")
    key = configure(api, tu_ngay=WED, khoa_ngay="09:15").json["id"]
    assert api.get("CAU_HINH", key)["tu_ngay"] == "2026-10-15"
    lock(api, hour="09:00")
    api.at("2026-10-15", "09:14")
    api.refused(409, "gv", "09", "lock", {"lop": group(api, "A")})
    lock(api, day="2026-10-15", hour="09:15")
    used = [api.value("SELECT cauHinh FROM NGAY_LOP WHERE lop=1 AND ngay_hoc=?", day) for day in (WED, "2026-10-15")]
    assert used == [1, key]


@pytest.mark.parametrize("holiday, expected", [(False, "2026-10-19"), (True, "2026-10-20")])
def test_ngay_hieu_luc_la_ngay_hoc_ke_tiep(api, holiday, expected):
    """Thứ sáu 16/10 đã vận hành → ngày học kế tiếp, bỏ qua cuối tuần và lịch nghỉ."""
    if holiday:
        new_entry(api, "Lịch nghỉ", "N1", "Nghỉ", "2026-10-19", "2026-10-19", steps=2)
    arrive(api, child(api), day="2026-10-16")
    key = configure(api, tu_ngay="2026-10-16").json["id"]
    assert api.get("CAU_HINH", key)["tu_ngay"] == expected


def test_cau_hinh_giu_lich_su(api):
    key = configure(api).json["id"]
    old, new = api.get("CAU_HINH", 1), api.get("CAU_HINH", key)
    assert (old["khoa_ngay"], old["den_ngay"], new["tu_ngay"], new["phien"], new["nguoi_duyet"]) == ("09:00", "2026-12-01", "2026-12-01", 2, 2)


def test_hai_cau_hinh_cung_ngay(api):
    configure(api)
    assert configure(api).status == 409


@pytest.mark.parametrize("handover, hour, late", [("08:00", "07:59", 0), ("08:00", "08:00", 1), ("08:00", "08:01", 1),
                                                  ("08:40", "08:01", 0), ("08:40", "08:39", 0), ("08:40", "08:40", 1)])
def test_moc_den_muon_theo_cau_hinh(api, handover, hour, late):
    """QT-DT-06, NFR-08, UC-03 bước 2: mốc bàn giao của cấu hình ngày đó là mốc đến muộn, không phải giờ hết khung đón."""
    configure(api, tu_ngay=WED, don_den="08:00", ban_giao=handover)
    arrive(api, child(api), hour)
    assert attendance_of(api, child(api))["den_muon"] == late


# ---------------------------------------------------------------- hộp việc chờ duyệt
def inbox(api, role):
    reply = api.http("GET", "/api/inbox", headers=api.headers(role))
    assert reply.status == 200, reply
    return {item["tab"]: item["count"] for item in reply.json["items"]}


def test_hop_viec_cho_duyet_dem_dung(api):
    before = inbox(api, "bgh")
    new_leave(api, "gv", approve=False)
    new_class(api)
    move(api, child(api), "Chuyển lớp", "2026-10-19", to="B", approve=False)
    after = inbox(api, "bgh")
    assert {tab: after[tab] - before.get(tab, 0) for tab in after if after[tab] != before.get(tab, 0)} == {"leave": 1, "classes": 1, "moves": 1}


@pytest.mark.parametrize("role", ["gv", "vp", "kt", "bep"])
def test_nguoi_khong_co_quyen_duyet_khong_thay_viec_cua_ban_giam_hieu(api, role):
    assert not {"leave", "classes", "moves", "waivers", "bill"} & set(inbox(api, role))
