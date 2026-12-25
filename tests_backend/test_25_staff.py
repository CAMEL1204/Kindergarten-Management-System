"""NV04, NV05 – Nhân sự, tạm nghỉ, phân công, đơn nghỉ, dạy thay (UC-04, UC-05, QT-NS, QT-PC)."""
import pytest

from cases import (APPROVE, REJECT, STAFF, WED, arrive, assign, child, group, guardian, line_of, new_class, new_leave,
                   new_line, new_plan, new_staff, staff, staff_change, substitute_body)
from harness import PASSWORD, USERS


def account_for(api, person, username="gv.moi"):
    """Mở tài khoản giáo viên cho nhân sự; trả về token đã đăng nhập."""
    api.ok("bgh", "01", "account", {"nhanSu": person, "ten_dang_nhap": username, "password": PASSWORD, "vai_tro_co_ban": "gv"})
    return api.login(username)


def can_work(api, day, code="A", role="gv", token=None):
    """Giáo viên có ghi được lượt đón của lớp vào ngày không (200 hoặc 403)."""
    api.at(day, "07:30")
    status = api.do(role, "08", "trip", {"tre": child(api, code, day=day), "loai": "Đón"}, token=token).status
    assert status in (200, 403), status
    return status == 200


def status_of(api, person, day):
    api.at(day, "08:00")
    return next(r for r in api.panel("vp", "06", "staff") if r["id"] == person)["trang_thai"]


# ---------------------------------------------------------------- hồ sơ
def test_ho_so_trung_giay_to(api):
    """QT-NS-01, UC-04 'Nhân sự quay lại': trùng giấy tờ tùy thân → báo trùng, không cấp mã mới."""
    new_staff(api)
    api.blocked("vp", "06", "staff", {**STAFF, "ma": "GV98", "ho_ten": "Khác", "ngay_sinh": "1990-01-01"})


def test_canh_bao_trung_ten_va_ngay_sinh(api):
    """YC-NS-01: trùng họ tên và ngày sinh phải có cảnh báo để đối chiếu."""
    new_staff(api)
    reply = api.do("vp", "06", "staff", {**STAFF, "ma": "GV98", "so_giay": "NS-KHAC"})
    assert "trùng" in reply.raw.decode().lower(), f"Không có cảnh báo hồ sơ trùng: {reply}"


def test_ma_nhan_su_duy_nhat(api):
    api.refused(409, "vp", "06", "staff", {**STAFF, "ma": "GV01"})


@pytest.mark.parametrize("birth, start, status", [("2026-10-12", "2026-10-12", 200), ("2026-10-13", "2026-10-13", 409),
                                                  ("2026-10-02", "2026-10-01", 409), ("1996-05-04", "2026-10-12", 200)])
def test_ngay_sinh_nhan_su(api, birth, start, status):
    assert api.do("vp", "06", "staff", {**STAFF, "ngay_sinh": birth, "ngay_tiep_nhan": start}).status == status


@pytest.mark.parametrize("email, status", [("a@b.vn", 200), ("ab.vn", 409), ("a@@b.vn", 409), ("@b.vn", 409), ("a@", 409), ("a b@c.vn", 409)])
def test_email_nhan_su(api, email, status):
    assert api.do("vp", "06", "staff", {**STAFF, "email": email}).status == status


def test_sua_ho_so_luu_lich_su(api):
    """QT-NS-04: nội dung thay đổi, thời điểm, người cập nhật."""
    person = new_staff(api, sdt="0911000001")
    body = {k: v for k, v in STAFF.items() if k not in ("ma", "so_giay")}
    api.ok("vp", "06", "staff_edit", {**body, "id": person, "sdt": "0911000002", "can_cu": "Đơn đổi số"})
    rows = api.rows("SELECT * FROM LICH_SU_NHAN_SU WHERE nhanSu=?", person)
    assert [(r["truong"], r["gia_tri_truoc"], r["gia_tri_sau"], r["can_cu"], r["nguoi_thuc_hien"], r["luc_thuc_hien"]) for r in rows] == [
        ("sdt", "0911000001", "0911000002", "Đơn đổi số", 7, "2026-10-12 16:15")]


@pytest.mark.parametrize("issued, expiry, status", [("2024-12-09", "2024-12-09", 200), ("2024-12-09", "2024-12-08", 409),
                                                    ("2024-12-09", None, 200)])
def test_han_chung_chi(api, issued, expiry, status):
    body = {"nhanSu": staff(api, "GV04"), "so_hieu": "C1", "loai": "Sơ cấp cứu", "ngay_cap": issued, "doi_chieu": "Đã đối chiếu"}
    assert api.do("vp", "06", "credential", {**body, **({"han_dung": expiry} if expiry else {})}).status == status


@pytest.mark.parametrize("day, listed", [("2026-11-08", False), ("2026-11-09", True), ("2026-12-09", True), ("2026-12-10", True)])
def test_chung_chi_sap_het_han(api, day, listed):
    """QT-NS-05: hết hạn 09/12/2026 thì vào danh sách cần xử lý từ 09/11/2026."""
    key = api.ok("vp", "06", "credential", {"nhanSu": staff(api, "GV04"), "so_hieu": "C1", "loai": "Sơ cấp cứu 777",
                                            "ngay_cap": "2024-12-09", "han_dung": "2026-12-09", "doi_chieu": "Đã đối chiếu"})["id"]
    api.at(day, "08:00")
    assert any(r["loai"] == "Sơ cấp cứu 777" for r in api.panel("vp", "06", "staff_follow_up")) == listed, key


@pytest.mark.parametrize("received, status", [("2026-10-12", 200), ("2026-10-13", 409), (None, 409)])
def test_giay_to_da_doi_chieu(api, received, status):
    body = {"nhanSu": staff(api, "GV04"), "loai": "Khám sức khỏe", "doi_chieu": "Đã đối chiếu"}
    assert api.do("vp", "06", "staff_paper", {**body, **({"ngay_nhan": received} if received else {})}).status == status


# ---------------------------------------------------------------- tạm nghỉ, nghỉ việc
@pytest.mark.parametrize("start, end, status", [
    ("2026-10-19", "2026-10-23", 409), ("2026-10-19", "2026-10-25", 409), ("2026-10-19", "2026-10-26", 200),
    ("2026-10-15", "2026-10-21", 409), ("2026-10-15", "2026-10-22", 200), ("2026-10-19", None, 409)])
def test_tam_nghi_tu_6_ngay_lam_viec(api, start, end, status):
    """QT-NS-03: 5 ngày làm việc (kể cả qua cuối tuần) bị chặn, 6 ngày được nhận."""
    body = {"nhanSu": staff(api, "GV03"), "trang_thai": "Tạm nghỉ", "tu_ngay": start, "can_cu": "x"}
    assert api.do("vp", "06", "staff_change", {**body, **({"den_ngay": end} if end else {})}).status == status


@pytest.mark.parametrize("day, expected", [("2026-10-18", "Đang làm"), ("2026-10-19", "Tạm nghỉ"), ("2026-10-30", "Tạm nghỉ"),
                                           ("2026-11-02", "Đang làm")])
def test_trang_thai_theo_ngay_hieu_luc(api, day, expected):
    """QT-NS-03, UC-04: tạm nghỉ 19/10–30/10; hết tạm nghỉ trạng thái trở lại đang làm việc."""
    person = staff(api, "GV03")
    staff_change(api, person, "Tạm nghỉ", "2026-10-19", "2026-10-30")
    assert status_of(api, person, day) == expected


def test_bien_dong_chua_xac_nhan_chua_co_hieu_luc(api):
    person = staff(api, "GV03")
    staff_change(api, person, "Tạm nghỉ", "2026-10-12", "2026-10-30", confirm=False)
    assert status_of(api, person, "2026-10-14") == "Đang làm"


def login_status(api, username):
    return api.http("POST", "/api/login", {"ten_dang_nhap": username, "mat_khau": PASSWORD}).status


@pytest.mark.parametrize("day, allowed", [("2026-10-18", True), ("2026-10-19", False), ("2026-10-30", False), ("2026-11-02", True)])
def test_tam_nghi_khong_dang_nhap_duoc(api, day, allowed):
    """YC-NS-05, NFR-02: không cho tài khoản đăng nhập từ ngày tạm nghỉ có hiệu lực."""
    staff_change(api, staff(api, "GV03"), "Tạm nghỉ", "2026-10-19", "2026-10-30")
    api.at(day, "08:00")
    assert (login_status(api, "gv.mai") == 200) == allowed


@pytest.mark.parametrize("code, username", [("GV03", "gv.mai"), ("KT01", "kt.minh"), ("VP01", "vp.ngoc")])
def test_nghi_viec_khong_dang_nhap_duoc(api, code, username):
    staff_change(api, staff(api, code), "Nghỉ", "2026-10-19")
    api.at("2026-10-19", "08:00")
    assert login_status(api, username) != 200


def test_phien_dang_mo_het_hieu_luc_khi_nghi_viec(api):
    """Phiên mở trước ngày nghỉ việc không được dùng tiếp từ ngày hiệu lực."""
    token = api.login("kt.minh")
    staff_change(api, staff(api, "KT01"), "Nghỉ", "2026-10-19")
    api.at("2026-10-19", "08:00")
    assert api.screen("kt", "13", token=token).status in (401, 403)


@pytest.mark.parametrize("day, action", [("2026-10-19", "Khóa"), ("2026-11-02", "Mở")])
def test_nhac_khoa_va_mo_tai_khoan(api, day, action):
    """YC-NS-05: nhắc ban giám hiệu khóa từ ngày hiệu lực, mở lại từ ngày kết thúc."""
    staff_change(api, staff(api, "GV03"), "Tạm nghỉ", "2026-10-19", "2026-10-30")
    if action == "Mở":
        api.at("2026-10-19", "08:00")
        api.ok("bgh", "01", "account_state", {"id": 4, "trang_thai": "Khóa", "ly_do": "Tạm nghỉ"})
    api.at(day, "08:00")
    rows = [r for r in api.panel("bgh", "01", "account_follow_up") if r["ma"] == "GV03"]
    assert len(rows) == 1 and action.lower() in rows[0]["xu_ly"].lower(), rows


def test_don_nghi_ngan_khong_khoa_tai_khoan(api):
    new_leave(api, "gv", "2026-10-19", "2026-10-20")
    api.at("2026-10-19", "08:00")
    assert login_status(api, "gv.an") == 200


# ---------------------------------------------------------------- đủ điều kiện đứng lớp
def try_assign(api, person, code="A", start="2026-11-02"):
    """Phân công phải bị chặn lúc thêm dòng, trình hoặc duyệt. Trả về mã của bước cuối cùng chạy tới."""
    plan = new_plan(api, start=start)
    body = {"lop": group(api, code), "giaoVien": person, "phuongAn": plan, "vai_tro": "Phụ lớp", "ca": "Ngày", "bat_dau": "07:00",
            "ket_thuc": "17:30", "tu_ngay": start}
    steps = [("vp", "assignment", body), ("vp", "plan_submit", {"id": plan}), ("bgh", "plan_decide", {"id": plan, "quyet_dinh": APPROVE})]
    for role, action, data in steps:
        reply = api.do(role, "07", action, data)
        if reply.status != 200:
            return reply.status
    return 200


def test_phan_cong_nguoi_du_dieu_kien(api):
    assert try_assign(api, new_staff(api, teaching=True, degree=True)) == 200


def test_phan_cong_nguoi_khong_co_bang_su_pham(api):
    """QT-NS-02, QT-PC-01: phải có bằng cao đẳng sư phạm mầm non trở lên."""
    assert try_assign(api, new_staff(api, teaching=True)) == 409


def test_phan_cong_nguoi_chua_xac_nhan_lam_viec(api):
    """UC-04 bước 5–7: hồ sơ chưa được xác nhận thì chưa đủ điều kiện đứng lớp."""
    assert try_assign(api, new_staff(api, degree=True)) == 409


def test_phan_cong_ke_toan(api):
    """UC-04: kế toán không nằm trong danh sách đủ điều kiện đứng lớp."""
    assert try_assign(api, staff(api, "KT01")) == 409


@pytest.mark.parametrize("kind, end", [("Nghỉ", None), ("Tạm nghỉ", "2026-11-30")])
def test_phan_cong_nguoi_dang_nghi(api, kind, end):
    person = new_staff(api, teaching=True, degree=True)
    staff_change(api, person, kind, "2026-10-26", end)
    assert try_assign(api, person) == 409


def test_phan_cong_vao_lop_da_dong(api):
    """QT-PC-01: chỉ phân công vào lớp đang hoạt động."""
    made = new_class(api, approve=True)
    api.ok("bgh", "02", "class_end", {"id": made["term"], "den_ngay": "2026-10-20"})
    assert try_assign(api, new_staff(api, teaching=True, degree=True), "D") == 409


def test_pho_hieu_truong_co_bang_duoc_day_thay(api):
    """QT-NS-02: phó hiệu trưởng chuyên môn có bằng giáo dục mầm non nằm trong danh sách để dạy thay."""
    person = staff(api, "BG02")
    staff_change(api, person, "Đang làm", "2026-10-12")
    api.ok("vp", "06", "credential", {"nhanSu": person, "so_hieu": "B1", "loai": "Đại học sư phạm mầm non", "ngay_cap": "2010-06-01",
                                      "doi_chieu": "Đã đối chiếu"})
    key = api.ok("vp", "07", "assignment", substitute_body(api, person))["id"]
    api.ok("bgh", "07", "substitute_decide", {"id": key, "quyet_dinh": APPROVE})


# ---------------------------------------------------------------- phương án phân công
def test_trung_ca_bi_chan_khi_luu(api):
    """UC-05 bước 3: chặn lưu dòng trùng ca, báo tên lớp và ca đang trùng."""
    plan = new_plan(api)
    reply = api.blocked("vp", "07", "assignment", {"lop": group(api, "B"), "giaoVien": staff(api, "GV01"), "phuongAn": plan,
                                                    "vai_tro": "Phụ lớp", "ca": "Ngày", "bat_dau": "07:00", "ket_thuc": "17:30",
                                                    "tu_ngay": "2026-11-02"})
    assert "Ngày" in reply.error


def decide_line(api, person, code, role, begin, finish, start="2026-11-02", number=2):
    """Mã trả về ở bước đầu tiên bị chặn (lưu dòng hoặc duyệt), hoặc 200. Chặn ngay khi lưu có test riêng ở trên."""
    plan = new_plan(api, f"PA-{number}", start)
    saved = api.do("vp", "07", "assignment", {"lop": group(api, code), "giaoVien": person, "phuongAn": plan, "vai_tro": role,
                                              "ca": "Ngày", "bat_dau": begin, "ket_thuc": finish, "tu_ngay": start})
    if saved.status != 200:
        return saved.status
    api.ok("vp", "07", "plan_submit", {"id": plan})
    return api.do("bgh", "07", "plan_decide", {"id": plan, "quyet_dinh": APPROVE}).status


@pytest.mark.parametrize("begin, finish, status", [("12:00", "17:30", 200), ("11:59", "17:30", 409), ("07:00", "12:00", 409),
                                                   ("06:00", "07:00", 200), ("06:00", "07:01", 409), ("08:00", "09:00", 409),
                                                   ("06:00", "18:00", 409)])
def test_bien_trung_ca(api, begin, finish, status):
    """QT-PC-02: ca đang có 07:00–12:00 ở lớp A; ca khác lớp chỉ được khi không giao nhau."""
    person = new_staff(api, teaching=True, degree=True)
    assign(api, person, "A", start="2026-10-12", bat_dau="07:00", ket_thuc="12:00")
    assert decide_line(api, person, "B", "Phụ lớp", begin, finish) == status


@pytest.mark.parametrize("role, status", [("Chủ nhiệm", 409), ("Phụ lớp", 200)])
def test_mot_chu_nhiem_moi_lop(api, role, status):
    assert decide_line(api, new_staff(api, teaching=True, degree=True), "A", role, "07:00", "17:30") == status


@pytest.mark.parametrize("begin, finish", [("08:00", "08:00"), ("08:01", "08:00")])
def test_gio_ca_nguoc(api, begin, finish):
    api.refused(409, "vp", "07", "assignment", {"lop": group(api, "A"), "giaoVien": 9, "phuongAn": new_plan(api), "vai_tro": "Phụ lớp",
                                                "ca": "x", "bat_dau": begin, "ket_thuc": finish, "tu_ngay": "2026-11-02"})


@pytest.mark.parametrize("start, status", [("2026-11-01", 409), ("2026-11-02", 200), ("2026-11-03", 200)])
def test_dong_phuong_an_tu_ngay_hieu_luc(api, start, status):
    person = new_staff(api, teaching=True, degree=True)
    assert api.do("vp", "07", "assignment", {"lop": group(api, "A"), "giaoVien": person, "phuongAn": new_plan(api), "vai_tro": "Phụ lớp",
                                             "ca": "x", "bat_dau": "07:00", "ket_thuc": "08:00", "tu_ngay": start}).status == status


def test_trinh_phuong_an_rong(api):
    api.refused(409, "vp", "07", "plan_submit", {"id": new_plan(api)})


def test_tra_lai_phuong_an(api):
    """UC-05 bước 5: trả lại kèm ý kiến, phương án về Nháp và trình lại được."""
    plan = new_plan(api)
    line = new_line(api, plan, new_staff(api, teaching=True, degree=True))
    api.ok("vp", "07", "plan_submit", {"id": plan})
    api.refused(409, "vp", "07", "assignment_edit", {"id": line, "xu_ly": "Bỏ dòng"})
    api.refused(409, "bgh", "07", "plan_decide", {"id": plan, "quyet_dinh": REJECT})
    api.ok("bgh", "07", "plan_decide", {"id": plan, "quyet_dinh": REJECT, "y_kien": "Thiếu phụ lớp B"})
    row = api.get("PHUONG_AN_PHAN_CONG", plan)
    assert (row["trang_thai"], row["y_kien"]) == ("Nháp", "Thiếu phụ lớp B")
    api.ok("vp", "07", "assignment_edit", {"id": line, "xu_ly": "Sửa", "ket_thuc": "12:00"})
    api.ok("vp", "07", "plan_submit", {"id": plan})
    api.ok("bgh", "07", "plan_decide", {"id": plan, "quyet_dinh": APPROVE})


def test_canh_bao_lop_thieu_giao_vien(api):
    """QT-PC-03: mỗi lớp mẫu giáo cần đủ định mức; lớp một giáo viên nằm trong danh sách cảnh báo."""
    api.at(WED, "08:00")
    assert "A" in {r["ma"] for r in api.panel("bgh", "07", "staffing_warnings")}
    assign(api, new_staff(api, teaching=True, degree=True), "A", start=WED)
    assert "A" not in {r["ma"] for r in api.panel("bgh", "07", "staffing_warnings")}


@pytest.mark.parametrize("day, old, new", [("2026-10-30", True, False), ("2026-11-02", False, True)])
def test_doi_gvcn_theo_ngay(api, day, old, new):
    """QT-PC-04: ngày trước hiệu lực giáo viên cũ có quyền, từ ngày hiệu lực giáo viên mới có quyền."""
    person = new_staff(api, teaching=True, degree=True)
    token = account_for(api, person)
    plan = api.ok("vp", "07", "homeroom_change", {"lop": group(api, "A"), "giaoVien": person, "tu_ngay": "2026-11-02", "ly_do": "x"})["id"]
    api.ok("bgh", "07", "plan_decide", {"id": plan, "quyet_dinh": APPROVE})
    assert (can_work(api, day), can_work(api, day, token=token) if new else False) == (old, new)
    assert line_of(api, "A", "2026-10-30")["giaoVien"] == staff(api, "GV01")
    assert line_of(api, "A", "2026-11-02")["giaoVien"] == person


@pytest.mark.parametrize("start, status", [("2026-10-11", 409), ("2026-10-16", 200)])
def test_doi_gvcn_khong_hoi_to(api, start, status):
    person = new_staff(api, teaching=True, degree=True)
    reply = api.do("vp", "07", "homeroom_change", {"lop": group(api, "A"), "giaoVien": person, "tu_ngay": start, "ly_do": "x"})
    assert reply.status == status, reply


def test_doi_gvcn_trung_nguoi(api):
    api.refused(409, "vp", "07", "homeroom_change", {"lop": group(api, "A"), "giaoVien": staff(api, "GV01"), "tu_ngay": "2026-11-02",
                                                     "ly_do": "x"})


# ---------------------------------------------------------------- đơn nghỉ ngắn
@pytest.mark.parametrize("start, end, status", [
    ("2026-10-19", "2026-10-19", 200), ("2026-10-19", "2026-10-23", 200), ("2026-10-19", "2026-10-26", 409),
    ("2026-10-15", "2026-10-21", 200), ("2026-10-15", "2026-10-22", 409), ("2026-10-17", "2026-10-18", 409),
    ("2026-10-20", "2026-10-19", 409)])
def test_don_nghi_toi_da_5_ngay_lam_viec(api, start, end, status):
    """QT-PC-06: 1–5 ngày làm việc được nhận; 6 ngày, chỉ cuối tuần hoặc khoảng ngược bị chặn."""
    assert api.do("gv", "07", "leave", {"tu_ngay": start, "den_ngay": end, "ly_do": "x"}).status == status


def test_hai_don_lien_nhau_qua_5_ngay(api):
    """QT-PC-06: nghỉ liên tục từ 6 ngày làm việc là tạm nghỉ, kể cả khi chia thành hai đơn liền nhau."""
    new_leave(api, "gv", "2026-10-19", "2026-10-23")
    api.blocked("gv", "07", "leave", {"tu_ngay": "2026-10-26", "den_ngay": "2026-10-30", "ly_do": "x"})


@pytest.mark.parametrize("start, end, status", [("2026-10-20", "2026-10-21", 409), ("2026-10-18", "2026-10-19", 409),
                                                ("2026-10-21", "2026-10-21", 200)])
def test_don_nghi_chong_ngay(api, start, end, status):
    new_leave(api, "gv", "2026-10-19", "2026-10-20", approve=False)
    assert api.do("gv", "07", "leave", {"tu_ngay": start, "den_ngay": end, "ly_do": "x"}).status == status


@pytest.mark.parametrize("day, allowed", [("2026-10-16", True), ("2026-10-19", False), ("2026-10-20", False), ("2026-10-21", True)])
def test_nghi_da_duyet_mat_quyen_tren_lop(api, day, allowed):
    new_leave(api, "gv", "2026-10-19", "2026-10-20")
    assert can_work(api, day) == allowed


def test_nghi_chua_duyet_hoac_bi_tu_choi_van_con_quyen(api):
    key = new_leave(api, "gv", "2026-10-19", "2026-10-20", approve=False)
    assert can_work(api, "2026-10-19")
    api.ok("bgh", "07", "leave_decide", {"id": key, "quyet_dinh": REJECT})
    assert can_work(api, "2026-10-20")


def test_giao_vien_chi_thay_don_cua_minh(api):
    new_leave(api, "gv")
    new_leave(api, "gv2")
    assert {r["ma"] for r in api.panel("gv", "07", "leave")} == {"GV01"}


# ---------------------------------------------------------------- dạy thay
@pytest.mark.parametrize("day, allowed", [("2026-10-16", False), ("2026-10-19", True), ("2026-10-20", True), ("2026-10-21", False)])
def test_day_thay_co_quyen_dung_khoang_ngay(api, day, allowed):
    """QT-PC-06, UC-05: người dạy thay có quyền trên lớp từ ngày bắt đầu đến hết ngày kết thúc."""
    person = new_staff(api, teaching=True, degree=True)
    token = account_for(api, person)
    key = api.ok("vp", "07", "assignment", substitute_body(api, person))["id"]
    api.ok("bgh", "07", "substitute_decide", {"id": key, "quyet_dinh": APPROVE})
    assert can_work(api, day, token=token) == allowed


def test_day_thay_chua_duyet_chua_co_quyen(api):
    person = new_staff(api, teaching=True, degree=True)
    token = account_for(api, person)
    key = api.ok("vp", "07", "assignment", substitute_body(api, person))["id"]
    assert not can_work(api, "2026-10-19", token=token)
    api.ok("bgh", "07", "substitute_decide", {"id": key, "quyet_dinh": REJECT})
    assert not can_work(api, "2026-10-20", token=token)


def test_day_thay_khi_dang_dung_lop_khac(api):
    """QT-PC-02: giao dạy thay cho giáo viên đang đứng lớp khác cùng ca bị chặn."""
    key = api.do("vp", "07", "assignment", substitute_body(api, staff(api, "GV02")))
    status = key.status if key.status != 200 else api.do("bgh", "07", "substitute_decide", {"id": key.json["id"], "quyet_dinh": APPROVE}).status
    assert status == 409


@pytest.mark.parametrize("change", ["thayCho", "donNghi", "den_ngay"])
def test_day_thay_thieu_can_cu(api, change):
    body = substitute_body(api)
    del body[change]
    api.refused(409, "vp", "07", "assignment", body)


def test_day_thay_hai_can_cu(api):
    change = staff_change(api, staff(api, "GV03"), "Tạm nghỉ", "2026-10-19", "2026-10-30")
    api.refused(409, "vp", "07", "assignment", {**substitute_body(api), "bienDong": change})


def test_day_thay_bang_don_cua_nguoi_khac(api):
    other = new_leave(api, "gv2", "2026-10-19", "2026-10-20")
    api.refused(409, "vp", "07", "assignment", substitute_body(api, new_staff(api, teaching=True, degree=True), leave=other))


def test_day_thay_ngoai_khoang_nghi(api):
    body = substitute_body(api)
    api.refused(409, "vp", "07", "assignment", {**body, "den_ngay": "2026-10-21"})


@pytest.mark.parametrize("confirmed, status", [(False, 409), (True, 200)])
def test_day_thay_theo_tam_nghi_da_xac_nhan(api, confirmed, status):
    change = staff_change(api, staff(api, "GV01"), "Tạm nghỉ", "2026-10-19", "2026-10-30", confirm=confirmed)
    body = {"lop": group(api, "A"), "giaoVien": new_staff(api, teaching=True, degree=True), "thayCho": line_of(api, "A", "2026-10-19")["id"],
            "bienDong": change, "vai_tro": "Dạy thay", "ca": "Ngày", "bat_dau": "07:00", "ket_thuc": "17:30", "tu_ngay": "2026-10-19",
            "den_ngay": "2026-10-30"}
    assert api.do("vp", "07", "assignment", body).status == status


@pytest.mark.parametrize("day, allowed", [("2026-10-16", True), ("2026-10-19", False), ("2026-11-02", True)])
def test_giao_vien_tam_nghi_khong_thao_tac_tren_lop(api, day, allowed):
    """UC-08 'Giáo viên đang tạm nghỉ'."""
    token = api.login("gv.an")
    staff_change(api, staff(api, "GV01"), "Tạm nghỉ", "2026-10-19", "2026-10-30")
    api.at(day, "07:30")
    status = api.do("gv", "08", "trip", {"tre": child(api, day=day), "loai": "Đón"}, token=token).status
    assert (status == 200) == allowed
