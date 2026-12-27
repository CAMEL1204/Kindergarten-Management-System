"""Một ca hợp lệ cho mỗi thao tác. Mỗi hàm dựng bối cảnh rồi trả về (vai, thân yêu cầu) phải được nhận với mã 200.

Bối cảnh dựng qua API khi có thể, để chính các bước trước cũng được kiểm.
"""
from harness import DAY

CASES = {}
APPROVE, REJECT = "Đã duyệt", "Từ chối"


def case(screen, key):
    def register(function):
        CASES[screen, key] = function
        return function
    return register


# ---------------------------------------------------------------- tra cứu dữ liệu mẫu
def group(api, code):
    return api.value("SELECT id FROM LOP WHERE ma=?", code)


def children_of(api, code, day=DAY):
    """Trẻ đang học ở lớp vào ngày, theo thứ tự mã."""
    return [row["tre"] for row in api.rows(
        """SELECT x.tre FROM LICH_SU_XEP_LOP x JOIN LOP l ON l.id=x.lop WHERE l.ma=? AND x.dien_di_hoc=1
           AND x.quyet_dinh='Đã duyệt' AND x.tu_ngay<=? AND (x.den_ngay IS NULL OR x.den_ngay>?) ORDER BY x.tre""",
        code, day, day)]


def child(api, code="A", index=-1, day=DAY):
    """Một trẻ của lớp; mặc định lấy trẻ cuối danh sách (hồ sơ mẫu chưa có giao dịch)."""
    return children_of(api, code, day)[index]


def guardian(api, tre):
    return api.value("SELECT id FROM GIAM_HO WHERE tre=? AND chinh=1", tre)


def staff(api, code):
    return api.value("SELECT id FROM NHAN_SU WHERE ma=?", code)


def account(api, username):
    return api.value("SELECT id FROM TAI_KHOAN WHERE ten_dang_nhap=?", username)


# ---------------------------------------------------------------- MH-01
@case("01", "account")
def _(api):
    return "bgh", {"nhanSu": staff(api, "GV04"), "ten_dang_nhap": "gv.linh", "password": "Mat-khau-moi-1",
                   "vai_tro_co_ban": "gv"}


@case("01", "password")
def _(api):
    return "bgh", {"id": account(api, "bep.thu"), "password": "Mat-khau-moi-1"}


@case("01", "account_state")
def _(api):
    return "bgh", {"id": account(api, "bep.thu"), "trang_thai": "Khóa", "ly_do": "Tạm nghỉ từ hôm nay"}


def new_subsystem(api, username="vp.ngoc", role="kt", reason="Kiêm nhiệm theo quyết định"):
    """Cấp thêm một hệ thống con cho tài khoản đang có. Trả về ID lần cấp."""
    return api.ok("bgh", "01", "subsystem_grant", {"taiKhoan": account(api, username), "vai_tro": role, "ly_do": reason})["id"]


@case("01", "subsystem_grant")
def _(api):
    return "bgh", {"taiKhoan": account(api, "vp.ngoc"), "vai_tro": "kt", "ly_do": "Văn phòng kiêm kế toán"}


@case("01", "subsystem_revoke")
def _(api):
    return "bgh", {"id": new_subsystem(api), "ly_do": "Đã có kế toán riêng"}


@case("01", "grant")
def _(api):
    return "bgh", {"taiKhoan": account(api, "gv.ha"), "quyen": 3, "lop": group(api, "B"), "vai_tro": "Nhân sự trực",
                   "tu_ngay": DAY, "den_ngay": "2026-10-16"}


@case("01", "revoke")
def _(api):
    return "bgh", {"id": api.value("SELECT id FROM CAP_QUYEN WHERE quyen=6")}


# ---------------------------------------------------------------- MH-02
def new_entry(api, kind="Danh mục trường", code="PHONG-01", value="Phòng thể chất", start="2026-10-12", end=None,
              role="bgh", steps=0):
    """Mục danh mục: steps=0 Nháp, 1 Chờ duyệt, 2 Đã duyệt."""
    body = {"loai": kind, "ma": code, "gia_tri": value, "tu_ngay": start}
    if end:
        body["den_ngay"] = end
    key = api.ok(role, "02", "catalog", body)["id"]
    if steps > 0:
        api.ok(role, "02", "catalog_submit", {"id": key})
    if steps > 1:
        api.ok("bgh", "02", "catalog_approve", {"id": key, "xac_nhan": "Đã đối chiếu"})
    return key


CLASS_BODY = {"ma": "D", "nam_hoc": "2026-2027", "nhom_tuoi": "4-5 tuổi", "chi_tieu": 25, "tu_ngay": DAY}


def new_class(api, approve=False, **changes):
    made = api.ok("vp", "02", "class", {**CLASS_BODY, **changes})
    if approve:
        api.ok("bgh", "02", "class_approve", {"id": made["term"], "quyet_dinh": "QĐ-LOP-D"})
    return made


@case("02", "catalog")
def _(api):
    return "bgh", {"loai": "Danh mục trường", "ma": "PHONG-01", "gia_tri": "Phòng thể chất", "tu_ngay": DAY,
                   "den_ngay": "2027-01-31"}


@case("02", "catalog_submit")
def _(api):
    return "bgh", {"id": new_entry(api)}


@case("02", "catalog_approve")
def _(api):
    return "bgh", {"id": new_entry(api, steps=1)}


@case("02", "catalog_end")
def _(api):
    return "bgh", {"id": new_entry(api, steps=2), "den_ngay": "2026-11-02"}


@case("02", "catalog_cancel")
def _(api):
    return "bgh", {"id": new_entry(api)}


@case("02", "class")
def _(api):
    return "vp", {**CLASS_BODY, "den_ngay": "2027-05-31"}


@case("02", "class_approve")
def _(api):
    return "bgh", {"id": new_class(api)["term"], "quyet_dinh": "QĐ-LOP-D"}


@case("02", "class_revise")
def _(api):
    return "vp", {"lop": group(api, "A"), "chi_tieu": 28, "tu_ngay": "2026-11-02", "den_ngay": "2027-05-31"}


@case("02", "class_end")
def _(api):
    return "bgh", {"id": new_class(api, approve=True)["term"], "den_ngay": "2026-11-02"}


@case("02", "class_cancel")
def _(api):
    return "vp", {"id": new_class(api)["term"]}


def waiver_kind(api):
    return api.value("SELECT id FROM DANH_MUC WHERE ma='MG-CS'")


def new_waiver(api, tre, approve=True, **changes):
    body = {"tre": tre, "loai": waiver_kind(api), "ty_le": 50, "khoan_ap_dung": "Học phí",
            "can_cu": "Giấy xác nhận hộ chính sách", "tu_ky": "2026-10", **changes}
    key = api.ok("kt", "02", "waiver", {k: v for k, v in body.items() if v is not None})["id"]
    if approve:
        api.ok("bgh", "02", "waiver_decide", {"id": key, "quyet_dinh": APPROVE})
    return key


@case("02", "waiver")
def _(api):
    return "kt", {"tre": child(api), "loai": waiver_kind(api), "ty_le": 50, "khoan_ap_dung": "Học phí",
                  "can_cu": "Giấy xác nhận hộ chính sách", "tu_ky": "2026-12", "den_ky": "2027-05"}


@case("02", "waiver_decide")
def _(api):
    return "bgh", {"id": new_waiver(api, child(api), approve=False), "quyet_dinh": APPROVE}


@case("02", "waiver_revoke")
def _(api):
    return "bgh", {"id": new_waiver(api, child(api)), "ly_do": "Hết diện chính sách"}


# ---------------------------------------------------------------- MH-03
CONFIG = {"tu_ngay": "2026-12-01", "xac_nhan": "Đã đối chiếu", "don_tu": "07:00", "don_den": "08:30",
          "tra_tu": "16:00", "tra_den": "17:30", "ban_giao": "08:30", "khoa_ngay": "09:00", "chot_sang": "07:30",
          "chot_trua": "09:15", "chot_xe": "14:00", "nguon_sang": "Có mặt tại mốc chốt", "nguon_trua": "Bản bàn giao",
          "nguon_xe": "Bản bàn giao", "dinh_muc_sang": "1 suất sáng", "dinh_muc_trua": "1 suất trưa",
          "dinh_muc_xe": "1 suất xế"}


@case("03", "config")
def _(api):
    return "bgh", dict(CONFIG)


# ---------------------------------------------------------------- MH-04
def paper(kind="Khai sinh", due=DAY, state="Đã đối chiếu", received=DAY, **extra):
    row = {"loai": kind, "moc_nop": due, "doi_chieu": state, **extra}
    if received:
        row["ngay_nhan"] = received
    return row


PAPERS = ("Phiếu đăng ký", "Khai sinh", "Thỏa thuận nhập học")  # Giấy bắt buộc của mốc duyệt, UC-11.
INTAKE = {"ma_tre": "TM-01", "ho_ten": "Phan Gia Bảo Ngọc", "ngay_sinh": "2022-05-20", "dinh_danh": "001322000001",
          "ma": "TN-TM-01", "kenh": "Trực tiếp", "ngay_du_kien": "2026-10-19", "ho_ten_giam_ho": "Phan Văn Tư",
          "quan_he": "Bố", "sdt": "0912000001", "dinh_danh_giam_ho": "001080000001"}


def intake_body(**changes):
    body = {**INTAKE, "giay_to": [paper(kind) for kind in PAPERS], **changes}
    return {key: value for key, value in body.items() if value is not None}


def new_intake(api, submit=False, approve=False, **changes):
    """Hồ sơ tiếp nhận qua API. Trả về {id, tre}."""
    action = "intake_submit" if submit or approve else "intake"
    made = api.ok("vp", "04", action, intake_body(**changes))
    if approve:
        api.ok("bgh", "04", "intake_decide", {"id": made["id"], "quyet_dinh": APPROVE})
    return made


def new_guardian(api, tre, main=0, **changes):
    return api.ok("vp", "04", "guardian", {"tre": tre, "ho_ten": "Trần Văn Phụ", "quan_he": "Bố", "sdt": "0912000002",
                                           "dinh_danh": "001080000002", "chinh": main, "tu_ngay": "2026-10-01",
                                           **changes})["id"]


def new_recipient(api, **changes):
    return api.ok("vp", "04", "recipient", {"ho_ten": "Lê Thị Lan", "quan_he": "Bà ngoại", "sdt": "0912000003",
                                            "dinh_danh": "001050000003", **changes})["id"]


def authorization_body(api, tre, start="2026-10-12", end="2026-10-30", number="UQ-T1", person=None):
    return {"giamHo": guardian(api, tre), "nguoiNhan": person or new_recipient(api), "so_giay": number,
            "tu_ngay": start, "den_ngay": end, "can_cu": "Giấy ủy quyền có chữ ký"}


def new_authorization(api, tre, **changes):
    body = authorization_body(api, tre, **changes)
    return api.ok("vp", "04", "authorization", body)["id"]


def new_care(api, tre, confirm=False, role="vp", **changes):
    key = api.ok(role, "04", "care", {"tre": tre, "noi_dung": "Dị ứng sữa bò", "can_cu": "Phiếu khám",
                                      "tu_ngay": DAY, **changes})["id"]
    if confirm:
        api.ok("deputy", "04", "care_confirm", {"id": key})
    return key


@case("04", "child_edit")
def _(api):
    return "vp", {"id": child(api), "ho_ten": "Đỗ Bảo Khang An", "dinh_danh": "001322000009", "can_cu": "Khai sinh gốc"}


@case("04", "contact_edit")
def _(api):
    person = api.value("SELECT nguoi FROM GIAM_HO WHERE tre=?", child(api))
    return "vp", {"id": person, "ho_ten": "Nguyễn Thị Mới", "quan_he": "Mẹ", "sdt": "0987000111",
                  "dinh_danh": "001080000077", "can_cu": "Phụ huynh báo đổi số"}


@case("04", "guardian_edit")
def _(api):
    return "vp", {"id": guardian(api, child(api)), "quan_he": "Mẹ nuôi", "can_cu": "Quyết định nhận nuôi"}


@case("04", "guardian_main_request")
def _(api):
    return "vp", {"id": new_guardian(api, child(api)), "can_cu": "Đơn của gia đình"}


@case("04", "guardian_main_decide")
def _(api):
    key = api.ok("vp", "04", "guardian_main_request", {"id": new_guardian(api, child(api)), "can_cu": "Đơn"})["id"]
    return "bgh", {"id": key, "quyet_dinh": APPROVE}


@case("04", "paper_edit")
def _(api):
    return "vp", {"id": 1, "loai": "Giấy khai sinh bản sao", "moc_nop": "2026-04-06", "doi_chieu": "Đã đối chiếu",
                  "ngay_nhan": "2026-04-02", "can_cu": "Đối chiếu lại bản chính"}


@case("04", "authorization")
def _(api):
    return "vp", authorization_body(api, child(api))


@case("04", "authorization_replace")
def _(api):
    old = new_authorization(api, child(api))
    person = api.get("GIAY_UY_QUYEN", old)["nguoiNhan"]
    return "vp", {"id": old, **authorization_body(api, child(api), end="2026-12-31", number="UQ-T2", person=person)}


@case("04", "authorization_revoke")
def _(api):
    return "vp", {"id": new_authorization(api, child(api)), "can_cu": "Phụ huynh thu hồi"}


@case("04", "care")
def _(api):
    return "vp", {"tre": child(api), "noi_dung": "Dị ứng sữa bò", "can_cu": "Phiếu khám", "tu_ngay": DAY,
                  "den_ngay": "2026-12-31"}


@case("04", "care_confirm")
def _(api):
    return "deputy", {"id": new_care(api, child(api))}


@case("04", "care_reject")
def _(api):
    return "deputy", {"id": new_care(api, child(api)), "ly_do": "Thiếu giấy khám"}


@case("04", "care_end")
def _(api):
    return "vp", {"id": new_care(api, child(api), confirm=True), "den_ngay": "2026-10-20", "ly_do": "Đã khỏi"}


@case("04", "guardian")
def _(api):
    return "vp", {"tre": child(api), "ho_ten": "Trần Văn Phụ", "quan_he": "Bố", "sdt": "0912000002",
                  "dinh_danh": "001080000002", "chinh": 0, "tu_ngay": DAY}


@case("04", "recipient")
def _(api):
    return "vp", {"ho_ten": "Lê Thị Lan", "quan_he": "Bà ngoại", "sdt": "0912000003", "dinh_danh": "001050000003"}


@case("04", "birthdate_request")
def _(api):
    return "vp", {"tre": child(api), "ngay_sinh": "2022-07-18", "can_cu": "Khai sinh bản chính"}


@case("04", "birthdate_decide")
def _(api):
    key = api.ok("vp", "04", "birthdate_request", {"tre": child(api), "ngay_sinh": "2022-07-18", "can_cu": "KS"})["id"]
    return "bgh", {"id": key, "quyet_dinh": APPROVE}


@case("04", "intake")
def _(api):
    return "vp", intake_body()


@case("04", "intake_submit")
def _(api):
    return "vp", intake_body()


@case("04", "intake_decide")
def _(api):
    return "bgh", {"id": new_intake(api, submit=True)["id"], "quyet_dinh": APPROVE}


@case("04", "paper")
def _(api):
    return "vp", {"dot": new_intake(api)["id"], "loai": "Sổ tiêm chủng", "moc_nop": "2026-10-19", "doi_chieu": "Thiếu",
                  "hen_bo_sung": "2026-10-16"}


# ---------------------------------------------------------------- MH-05
def move(api, tre, kind, start, to=None, end=None, approve=True, reason="Theo đơn của gia đình"):
    """Trình (và duyệt) một biến động xếp lớp."""
    body = {"tre": tre, "loai": kind, "tu_ngay": start, "ly_do": reason}
    if to:
        body["lop"] = group(api, to)
    if end:
        body["den_ngay"] = end
    key = api.ok("vp", "05", "placement", body)["id"]
    if approve:
        api.ok("bgh", "05", "placement_decide", {"id": key, "quyet_dinh": APPROVE})
    return key


def enroll(api, code="A", start="2026-10-19", number=1):
    """Trẻ mới đi đủ luồng tiếp nhận -> duyệt -> xếp lớp. Trả về ID trẻ."""
    tre = new_intake(api, approve=True, ma_tre=f"TM-{number:02}", ma=f"TN-TM-{number:02}", ho_ten=f"Trẻ Mới Số {number}",
                     dinh_danh=f"0013220{number:05}", dinh_danh_giam_ho=f"0010800{number:05}",
                     ngay_du_kien=start, giay_to=[paper(kind, api.day, received=api.day) for kind in PAPERS])["tre"]
    move(api, tre, "Xếp mới", start, to=code)
    return tre


OPENING = {"ma": "ML-2027-A", "ma_lop": "A-5T", "nam_hoc": "2027-2028", "nhom_tuoi": "5-6 tuổi", "chi_tieu": 35,
           "ngay_hieu_luc": "2027-08-02"}


def new_opening(api, submit=False, source="C", **changes):
    """Hồ sơ mở lớp nối lớp C (cả sáu trẻ còn học đến hết năm)."""
    body = {**OPENING, "lopNguon": group(api, source), **changes}
    made = api.ok("vp", "05", "opening", {k: v for k, v in body.items() if v is not None})
    if submit:
        made.update(api.ok("vp", "05", "opening_submit", {"id": made["id"]}))
    return made


@case("05", "placement")
def _(api):
    return "vp", {"tre": child(api), "lop": group(api, "B"), "loai": "Chuyển lớp", "tu_ngay": "2026-10-19",
                  "ly_do": "Gia đình xin chuyển"}


@case("05", "placement_decide")
def _(api):
    return "bgh", {"id": move(api, child(api), "Chuyển lớp", "2026-10-19", to="B", approve=False), "quyet_dinh": APPROVE}


@case("05", "opening")
def _(api):
    return "vp", {**OPENING, "lopNguon": group(api, "C")}


@case("05", "opening_line")
def _(api):
    made = new_opening(api)
    line = api.value("SELECT id FROM DONG_MO_LOP WHERE moLop=? ORDER BY id LIMIT 1", made["id"])
    return "vp", {"id": line, "xu_ly": "Thôi học", "ghi_chu": "Gia đình chuyển nhà"}


@case("05", "opening_submit")
def _(api):
    return "vp", {"id": new_opening(api)["id"]}


@case("05", "opening_decide")
def _(api):
    return "bgh", {"id": new_opening(api, submit=True)["id"], "quyet_dinh": APPROVE, "so_quyet_dinh": "QĐ-ML-01"}


# ---------------------------------------------------------------- MH-06
STAFF = {"ma": "GV99", "ho_ten": "Ngô Thị Tâm", "so_giay": "NS99", "ngay_sinh": "1996-05-04", "loai_giay": "CCCD",
         "chuc_danh": "Giáo viên", "loai_nhan_su": "Giáo viên", "hop_dong": "Dài hạn", "ngay_tiep_nhan": "2026-10-12"}


def new_staff(api, teaching=False, degree=False, number=99, **changes):
    """Nhân sự mới. teaching: đã xác nhận Đang làm. degree: có bằng cao đẳng sư phạm mầm non."""
    key = api.ok("vp", "06", "staff", {**STAFF, "ma": f"GV{number}", "so_giay": f"NS{number}", **changes})["id"]
    if degree:
        api.ok("vp", "06", "credential", {"nhanSu": key, "so_hieu": f"CD{number}", "loai": "Cao đẳng sư phạm mầm non",
                                          "ngay_cap": "2018-06-01", "doi_chieu": "Đã đối chiếu"})
    if teaching:
        change = api.ok("vp", "06", "staff_change", {"nhanSu": key, "trang_thai": "Đang làm",
                                                     "tu_ngay": "2026-10-12", "can_cu": "Quyết định tiếp nhận"})["id"]
        api.ok("bgh", "06", "staff_confirm", {"id": change})
    return key


@case("06", "staff")
def _(api):
    return "vp", {**STAFF, "sdt": "0911222333", "email": "tam.ngo@truong.test", "dia_chi": "Số 1 Đại Cồ Việt",
                  "gioi_tinh": "Nữ"}


@case("06", "staff_edit")
def _(api):
    body = {key: value for key, value in STAFF.items() if key not in ("ma", "so_giay")}
    return "vp", {**body, "id": staff(api, "GV04"), "sdt": "0911222333", "email": "linh.moi@truong.test",
                  "dia_chi": "Số 2", "gioi_tinh": "Nữ", "so_giay": "NS09-MOI", "can_cu": "Căn cước mới"}


@case("06", "credential")
def _(api):
    return "vp", {"nhanSu": staff(api, "GV04"), "so_hieu": "CC01", "loai": "Chứng chỉ sơ cấp cứu", "ten": "Sơ cấp cứu",
                  "chuyen_nganh": "Y tế học đường", "ngay_cap": "2024-12-09", "han_dung": "2026-12-09",
                  "doi_chieu": "Đã đối chiếu"}


@case("06", "credential_edit")
def _(api):
    return "vp", {"id": 1, "loai": "Đại học sư phạm mầm non", "ten": "Cử nhân", "chuyen_nganh": "Giáo dục mầm non",
                  "ngay_cap": "2016-06-02", "han_dung": "2036-06-02", "doi_chieu": "Đã đối chiếu", "so_hieu": "SP01-B",
                  "can_cu": "Đối chiếu lại bản chính"}


def new_staff_paper(api, **changes):
    return api.ok("vp", "06", "staff_paper", {"nhanSu": staff(api, "GV04"), "loai": "Giấy khám sức khỏe",
                                              "doi_chieu": "Thiếu", **changes})["id"]


@case("06", "staff_paper")
def _(api):
    return "vp", {"nhanSu": staff(api, "GV04"), "loai": "Giấy khám sức khỏe", "doi_chieu": "Đã đối chiếu",
                  "ngay_nhan": DAY}


@case("06", "staff_paper_edit")
def _(api):
    return "vp", {"id": new_staff_paper(api), "loai": "Giấy khám sức khỏe", "doi_chieu": "Đã đối chiếu",
                  "ngay_nhan": DAY, "can_cu": "Đã nộp bản chính"}


def staff_change(api, person, status, start, end=None, confirm=True):
    body = {"nhanSu": person, "trang_thai": status, "tu_ngay": start, "can_cu": "Quyết định nhân sự"}
    if end:
        body["den_ngay"] = end
    key = api.ok("vp", "06", "staff_change", body)["id"]
    if confirm:
        api.ok("bgh", "06", "staff_confirm", {"id": key})
    return key


@case("06", "staff_change")
def _(api):
    return "vp", {"nhanSu": staff(api, "GV03"), "trang_thai": "Tạm nghỉ", "tu_ngay": "2026-10-19",
                  "den_ngay": "2026-10-30", "can_cu": "Giấy ra viện"}


@case("06", "staff_confirm")
def _(api):
    return "bgh", {"id": staff_change(api, staff(api, "GV03"), "Tạm nghỉ", "2026-10-19", "2026-10-30", confirm=False)}


# ---------------------------------------------------------------- MH-07
def line_of(api, code, day=DAY):
    """Dòng chủ nhiệm đang hiệu lực của lớp."""
    return api.row("""SELECT p.* FROM PHAN_CONG p JOIN LOP l ON l.id=p.lop JOIN PHUONG_AN_PHAN_CONG q ON q.id=p.phuongAn
                      WHERE l.ma=? AND p.vai_tro='Chủ nhiệm' AND q.trang_thai='Đã duyệt' AND p.tu_ngay<=?
                      AND (p.den_ngay IS NULL OR p.den_ngay>?)""", code, day, day)


def new_plan(api, code="PA-THU", start="2026-11-02", year="2026-2027"):
    return api.ok("vp", "07", "plan", {"ma": code, "nam_hoc": year, "ngay_hieu_luc": start, "ly_do": "Bổ sung"})["id"]


def new_line(api, plan, person, code="A", role="Phụ lớp", start="2026-11-02", **changes):
    return api.ok("vp", "07", "assignment", {"lop": group(api, code), "giaoVien": person, "phuongAn": plan,
                                             "vai_tro": role, "ca": "Ngày", "bat_dau": "07:00", "ket_thuc": "17:30",
                                             "tu_ngay": start, **changes})["id"]


def assign(api, person, code="A", role="Phụ lớp", start="2026-10-12", number=1, **changes):
    """Phân công đã duyệt cho một nhân sự từ ngày start."""
    plan = new_plan(api, f"PA-T{number}", start)
    line = new_line(api, plan, person, code, role, start, **changes)
    api.ok("vp", "07", "plan_submit", {"id": plan})
    api.ok("bgh", "07", "plan_decide", {"id": plan, "quyet_dinh": APPROVE})
    return line


def new_leave(api, role="gv", start="2026-10-19", end="2026-10-20", approve=True):
    key = api.ok(role, "07", "leave", {"tu_ngay": start, "den_ngay": end, "ly_do": "Việc gia đình"})["id"]
    if approve:
        api.ok("bgh", "07", "leave_decide", {"id": key, "quyet_dinh": APPROVE})
    return key


def substitute_body(api, person=None, start="2026-10-19", end="2026-10-20", leave=None):
    """Dạy thay lớp A khi giáo viên chủ nhiệm nghỉ ngắn ngày."""
    line = line_of(api, "A", start)
    return {"lop": group(api, "A"), "giaoVien": person or new_staff(api, teaching=True, degree=True),
            "thayCho": line["id"], "donNghi": leave or new_leave(api, "gv", start, end), "vai_tro": "Dạy thay",
            "ca": "Ngày", "bat_dau": "07:00", "ket_thuc": "17:30", "tu_ngay": start, "den_ngay": end}


@case("07", "plan")
def _(api):
    return "vp", {"ma": "PA-THU", "nam_hoc": "2026-2027", "ngay_hieu_luc": "2026-11-02", "ly_do": "Bổ sung giáo viên phụ"}


@case("07", "assignment")
def _(api):
    return "vp", {"lop": group(api, "A"), "giaoVien": new_staff(api, teaching=True, degree=True),
                  "phuongAn": new_plan(api), "vai_tro": "Phụ lớp", "ca": "Ngày", "bat_dau": "07:00",
                  "ket_thuc": "17:30", "tu_ngay": "2026-11-02", "den_ngay": "2027-05-31"}


@case("07", "assignment_edit")
def _(api):
    line = new_line(api, new_plan(api), new_staff(api, teaching=True, degree=True))
    return "vp", {"id": line, "xu_ly": "Sửa", "ca": "Sáng", "bat_dau": "07:00", "ket_thuc": "12:00"}


@case("07", "plan_submit")
def _(api):
    plan = new_plan(api)
    new_line(api, plan, new_staff(api, teaching=True, degree=True))
    return "vp", {"id": plan}


@case("07", "plan_decide")
def _(api):
    _, body = CASES["07", "plan_submit"](api)
    api.ok("vp", "07", "plan_submit", body)
    return "bgh", {"id": body["id"], "quyet_dinh": APPROVE}


@case("07", "homeroom_change")
def _(api):
    return "vp", {"lop": group(api, "A"), "giaoVien": new_staff(api, teaching=True, degree=True), "tu_ngay": "2026-11-02",
                  "ly_do": "Giáo viên cũ nghỉ kéo dài"}


@case("07", "leave")
def _(api):
    return "gv", {"tu_ngay": "2026-10-19", "den_ngay": "2026-10-20", "ly_do": "Việc gia đình"}


@case("07", "leave_decide")
def _(api):
    return "bgh", {"id": new_leave(api, approve=False), "quyet_dinh": APPROVE}


@case("07", "substitute_decide")
def _(api):
    return "bgh", {"id": api.ok("vp", "07", "assignment", substitute_body(api))["id"], "quyet_dinh": APPROVE}


# ---------------------------------------------------------------- MH-08, MH-09
WED = "2026-10-14"  # Ngày học chưa có dữ liệu của cả ba lớp.


def arrive(api, tre, hour="07:30", role="gv", day=WED, **extra):
    """Ghi lượt đón đúng giờ thực tế; đồng hồ máy chủ được chuyển tới giờ đó."""
    api.at(day, hour)
    return api.ok(role, "08", "trip", {"tre": tre, "loai": "Đón", **extra})["id"]


def depart(api, tre, hour="16:30", role="gv", day=WED, **basis):
    api.at(day, hour)
    return api.ok(role, "08", "trip", {"tre": tre, "loai": "Trả", "gio": hour,
                                       **(basis or {"giamHo": guardian(api, tre)})})["id"]


def absence(api, tre, start=WED, end=WED, role="vp", **changes):
    return api.ok(role, "08", "absence", {"tre": tre, "tu_ngay": start, "den_ngay": end, "ly_do": "Về quê",
                                          "kenh": "Điện thoại", "nguoi_bao": "Mẹ", **changes})["id"]


def lock(api, code="A", role="gv", day=WED, hour="09:00"):
    api.at(day, hour)
    return api.ok(role, "09", "lock", {"lop": group(api, code)})["id"]


def attendance_of(api, tre, day=WED):
    return api.row("SELECT * FROM CHUYEN_CAN_NGAY WHERE tre=? AND ngay_hoc=? AND trang_thai_dong='Hiệu lực'", tre, day)


PICKUP = {"ho_ten": "Trần Quốc Dũng", "quan_he": "Chú", "sdt": "0912000004", "cccd": "001085000123"}
VERIFY = {"kenh_xac_nhan": "Điện thoại", "noi_dung_xac_nhan": "Mẹ xác nhận qua số đã lưu", "cccd": PICKUP["cccd"]}


def pickup(api, tre, step=0, hour="15:00", trip=None):
    """Yêu cầu nhận trẻ hộ: 0 vừa lập, 1 đã xác minh, 2 đã duyệt."""
    trip = trip or arrive(api, tre)
    api.at(WED, hour)
    key = api.ok("gv", "08", "pickup_request", {"luotDon": trip, **PICKUP})["id"]
    if step > 0:
        api.ok("gv", "08", "pickup_verify", {"id": key, **VERIFY})
    if step > 1:
        api.ok("nh", "08", "pickup_decide", {"id": key, "quyet_dinh": APPROVE})
    return key


@case("08", "trip")
def _(api):
    api.at(WED, "07:40")
    return "gv", {"tre": child(api), "loai": "Đón", "gio": "07:35", "giamHo": guardian(api, child(api)),
                  "ghi_chu": "Mẹ giao trẻ"}


@case("08", "group_arrival")
def _(api):
    api.at(WED, "07:40")
    return "gv", {"ds_tre": ",".join(map(str, children_of(api, "A", WED)[-3:])), "gio": "07:35", "ghi_chu": "Đón nhóm"}


@case("08", "group_departure")
def _(api):
    pupils = children_of(api, "A", WED)[-3:]
    for tre in pupils:
        arrive(api, tre)
    api.at(WED, "16:30")
    return "gv", {"ds_tra": [{"tre": tre, "gio": f"16:1{i}", "giamHo": guardian(api, tre)}
                             for i, tre in enumerate(pupils)]}


@case("08", "cancel")
def _(api):
    return "gv", {"id": arrive(api, child(api)), "ly_do": "Ghi nhầm trẻ"}


@case("08", "cancel_decide")
def _(api):
    arrive(api, child(api))
    trip = depart(api, child(api))
    api.ok("gv", "08", "cancel", {"id": trip, "ly_do": "Ghi nhầm trẻ"})
    return "hy", {"id": trip, "quyet_dinh": APPROVE}


@case("08", "absence")
def _(api):
    return "vp", {"tre": child(api), "tu_ngay": WED, "den_ngay": "2026-10-15", "ly_do": "Về quê", "kenh": "Zalo",
                  "nguoi_bao": "Mẹ"}


@case("08", "absence_cancel")
def _(api):
    return "vp", {"id": absence(api, child(api)), "ly_do": "Trẻ đi học lại"}


@case("08", "late_pickup_note")
def _(api):
    trip = arrive(api, child(api))
    api.at(WED, "17:30")
    return "truc", {"id": trip, "nhanSu": staff(api, "GV02"), "phuong_an": "Gọi lại mẹ lúc 17:45"}


@case("08", "pickup_request")
def _(api):
    trip = arrive(api, child(api))
    api.at(WED, "15:00")
    return "gv", {"luotDon": trip, **PICKUP}


@case("08", "pickup_verify")
def _(api):
    return "gv", {"id": pickup(api, child(api)), **VERIFY}


@case("08", "pickup_decide")
def _(api):
    return "nh", {"id": pickup(api, child(api), step=1), "quyet_dinh": APPROVE}


@case("09", "lock")
def _(api):
    arrive(api, child(api))
    api.at(WED, "09:00")
    return "gv", {"lop": group(api, "A")}


def adjustment(api, tre):
    """Trẻ có báo nghỉ, lớp đã bàn giao 08:30 và khóa ngày, giáo viên xin bỏ căn cứ báo nghỉ."""
    absence(api, tre)
    api.app.capture_handover(WED, "08:30")
    lock(api)
    api.at(WED, "09:30")
    return api.ok("gv", "09", "attendance_request", {"id": attendance_of(api, tre)["id"], "ly_do": "Báo nghỉ sai",
                                                     "chung_cu": "Phụ huynh đính chính"})["id"]


@case("09", "absence_conclude")
def _(api):
    api.at(WED, "08:00")
    return "gv", {"tre": child(api), "ket_qua": "Vắng không phép", "can_cu": "Gọi mẹ lúc 07:55, trẻ ngủ quên"}


@case("09", "attendance_request")
def _(api):
    absence(api, child(api))
    lock(api)
    api.at(WED, "09:30")
    return "gv", {"id": attendance_of(api, child(api))["id"], "ly_do": "Báo nghỉ sai", "chung_cu": "Phụ huynh đính chính",
                  "ket_qua": "Vắng không phép"}


@case("09", "attendance_decide")
def _(api):
    return "cc", {"id": adjustment(api, child(api)), "quyet_dinh": APPROVE}


# ---------------------------------------------------------------- MH-10, MH-11
NEXT_WEEK = "2026-10-19"


def new_menu(api, week=NEXT_WEEK, step=0, meals=(("Trưa", 0),)):
    """Thực đơn tuần: 0 Nháp có bữa, 1 Chờ duyệt, 2 Đã duyệt. Trả về (thực đơn, [bữa])."""
    from datetime import date, timedelta
    menu = api.ok("bep", "10", "menu", {"tuan": week})["id"]
    keys = [api.ok("bep", "10", "meal", {"thucDon": menu, "ngay": str(date.fromisoformat(week) + timedelta(days=offset)),
                                         "bua": kind, "mon": "Cơm, thịt kho, canh rau"})["id"] for kind, offset in meals]
    if step > 0:
        api.ok("bep", "10", "menu_submit", {"id": menu})
    if step > 1:
        api.ok("bgh", "10", "menu_decide", {"id": menu, "quyet_dinh": APPROVE})
    return menu, keys


def meal_on(api, day=WED, kind="Trưa"):
    return api.value("""SELECT b.id FROM BUA_AN b JOIN THUC_DON t ON t.id=b.thucDon
                        WHERE b.ngay=? AND b.bua=? AND t.trang_thai='Đã duyệt'""", day, kind)


def batch(api, present=3, day=WED, kind="Trưa", hour="09:15"):
    """Bảng chốt suất của lớp A với `present` trẻ có mặt."""
    for tre in children_of(api, "A", day)[-present:] if present else ():
        arrive(api, tre, day=day)
    api.at(day, hour)
    return api.ok("gv", "11", "meal_count", {"lop": group(api, "A"), "bua": meal_on(api, day, kind)})["id"]


@case("10", "menu")
def _(api):
    return "bep", {"tuan": NEXT_WEEK}


@case("10", "meal")
def _(api):
    menu, _ = new_menu(api)
    return "bep", {"thucDon": menu, "ngay": "2026-10-20", "bua": "Xế", "mon": "Sữa chua"}


@case("10", "dish_edit")
def _(api):
    return "bep", {"id": new_menu(api)[1][0], "mon": "Cháo gà"}


@case("10", "menu_submit")
def _(api):
    return "bep", {"id": new_menu(api)[0]}


@case("10", "menu_decide")
def _(api):
    return "td", {"id": new_menu(api, step=1)[0], "quyet_dinh": APPROVE}


@case("10", "announce")
def _(api):
    return "gv", {"id": new_menu(api, step=2)[0], "lop": group(api, "A")}


@case("10", "meal_feedback")
def _(api):
    api.at(WED, "08:00")
    return "gv", {"tre": child(api), "bua": meal_on(api), "noi_dung": "Về sớm khám răng", "gio_ve": "11:00", "di_ung": "Có"}


@case("11", "meal_count")
def _(api):
    arrive(api, child(api))
    api.at(WED, "09:15")
    return "gv", {"lop": group(api, "A"), "bua": meal_on(api)}


def meal_adjust(api, key, amount=1, way="Tăng"):
    return api.ok("gv", "11", "meal_adjust", {"bangChot": key, "chieu": way, "so_de_nghi": amount, "ly_do": "Phát sinh"})["id"]


@case("11", "meal_adjust")
def _(api):
    return "gv", {"bangChot": batch(api), "chieu": "Tăng", "so_de_nghi": 1, "ly_do": "Trẻ đến muộn"}


@case("11", "meal_confirm")
def _(api):
    return "bep", {"id": meal_adjust(api, batch(api)), "so_xac_nhan": 1}


@case("11", "meal_send")
def _(api):
    return "bep", {"bangChot": batch(api), "thuc_giao": 3}


@case("11", "meal_receive")
def _(api):
    key = batch(api)
    api.ok("bep", "11", "meal_send", {"bangChot": key, "thuc_giao": 3})
    return "gv", {"bangChot": key, "thuc_nhan": 3}


# ---------------------------------------------------------------- MH-12, MH-13
OCT, NOV = 1, 2  # ID kỳ thu có sẵn trong dữ liệu mẫu.


def period_id(api, code):
    return api.value("SELECT id FROM KY_THU WHERE ma=?", code)


def new_period(api, code="2026-12", start="2026-12-01", end="2026-12-31", due="2026-12-10"):
    return api.ok("kt", "12", "period_add", {"ma": code, "tu_ngay": start, "den_ngay": end, "han_nop": due})["id"]


def bill(api, tre, period=OCT, step=0):
    """Bảng phải thu: 0 Nháp, 1 Chờ duyệt, 2 Đã duyệt, 3 Đã phát hành."""
    key = api.ok("kt", "12", "bill", {"tre": tre, "ky": period})["id"]
    if step > 0:
        api.ok("kt", "12", "bill_submit", {"id": key})
    if step > 1:
        api.ok("bgh", "12", "bill_decide", {"id": key, "quyet_dinh": APPROVE})
    if step > 2:
        api.ok("kt", "12", "bill_publish", {"id": key})
    return key


def charges(api, key):
    """{loại khoản: dòng} của một bảng phải thu."""
    return {row["loai"]: row for row in api.rows("SELECT * FROM KHOAN_PHAI_THU WHERE bang=? ORDER BY id", key)}


def receive(api, tre, amount, number="BL-T1", **extra):
    return api.ok("kt", "13", "receipt", {"tre": tre, "so_bien_lai": number, "so_tien": amount,
                                          "phuong_thuc": "Tiền mặt", **extra})


@case("12", "period_add")
def _(api):
    return "kt", {"ma": "2026-12", "tu_ngay": "2026-12-01", "den_ngay": "2026-12-31", "han_nop": "2026-12-10"}


@case("12", "period_edit")
def _(api):
    return "kt", {"id": new_period(api), "ma": "2026-12", "tu_ngay": "2026-12-01", "den_ngay": "2026-12-30",
                  "han_nop": "2026-12-15"}


@case("12", "period_close")
def _(api):
    return "kt", {"id": new_period(api)}


@case("12", "bill")
def _(api):
    return "kt", {"tre": child(api), "ky": NOV}


@case("12", "reconcile")
def _(api):
    return "kt", {"id": bill(api, child(api), NOV), "kyGoc": OCT}


@case("12", "bill_submit")
def _(api):
    return "kt", {"id": bill(api, child(api))}


@case("12", "bill_decide")
def _(api):
    return "bgh", {"id": bill(api, child(api), step=1), "quyet_dinh": APPROVE}


@case("12", "bill_publish")
def _(api):
    return "kt", {"id": bill(api, child(api), step=2)}


@case("13", "receipt")
def _(api):
    bill(api, child(api), step=3)
    return "kt", {"tre": child(api), "so_bien_lai": "BL-T1", "so_tien": 1000000, "phuong_thuc": "Chuyển khoản",
                  "doi_chieu": "Đã đối chiếu"}


@case("13", "credit")
def _(api):
    # Phát hành bảng thì dư có tự trừ (QT-HP-07); cấn trừ tay dành cho nợ phát sinh sau đó, ở đây là điều chỉnh tăng.
    tre = child(api)
    lines = charges(api, bill(api, tre, NOV, step=3))
    charge = lines["Học phí"]["id"]
    receipt = receive(api, tre, sum(line["so_tien"] for line in lines.values()) + 500000)["id"]
    voucher(api, tre, "Điều chỉnh khoản", 500000, khoanGoc=charge, chieu_dieu_chinh="Tăng")
    return "kt", {"soDu": api.value("SELECT id FROM SO_DU_CO WHERE phieuNguon=?", receipt), "khoanDich": charge,
                  "so_tien": 200000}


def overdue_bill(api, tre=None, day="2026-10-13"):
    """Bảng tháng 10 đã phát hành, còn nợ, đồng hồ ở sau hạn nộp 10/10/2026."""
    key = bill(api, tre or child(api), step=3)
    api.at(day, "08:00")
    return key


@case("13", "debt_reminder")
def _(api):
    return "kt", {"bang": overdue_bill(api), "kenh": "Điện thoại", "noi_dung": "Đã gọi, phụ huynh hẹn nộp ngày 15/10"}


def voucher(api, tre, kind, amount, approve=True, **links):
    key = api.ok("kt", "13", "voucher", {"tre": tre, "loai": kind, "so_tien": amount, "ly_do": "Đối chiếu lại", **links})["id"]
    if approve:
        api.ok("bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": APPROVE})
    return key


@case("13", "voucher")
def _(api):
    charge = charges(api, bill(api, child(api), step=3))["Học phí"]["id"]
    return "kt", {"tre": child(api), "loai": "Điều chỉnh khoản", "khoanGoc": charge, "chieu_dieu_chinh": "Giảm",
                  "so_tien": 200000, "ly_do": "Tính nhầm"}


@case("13", "voucher_decide")
def _(api):
    _, body = CASES["13", "voucher"](api)
    return "bgh", {"id": api.ok("kt", "13", "voucher", body)["id"], "quyet_dinh": APPROVE}


# ---------------------------------------------------------------- MH-14
def report(api, role="vp", step=0, **changes):
    """Báo cáo: 0 Nháp, 1 Đã gửi, 2 Đã duyệt. Trả về ID phiên."""
    kind = {"vp": "SS", "kt": "THU", "bep": "SUAT"}.get(role, "CC")
    scope = {"gv": "A", "gv2": "B", "gv3": "C"}.get(role, "Toàn trường")
    key = api.ok(role, "14", "report", {"loai": kind, "hinh_thuc": "Định kỳ", "ky": "2026-10", "pham_vi": scope,
                                        **changes})["id"]
    if step > 0:
        api.ok(role, "14", "report_send", {"id": key})
    if step > 1:
        api.ok("bgh", "14", "report_decide", {"id": key, "quyet_dinh": APPROVE})
    return key


@case("14", "report")
def _(api):
    return "vp", {"loai": "SS", "ten_bao_cao": "Sĩ số đột xuất", "hinh_thuc": "Đột xuất", "ky": "2026-10",
                  "pham_vi": "Toàn trường", "ma_su_viec": "SV-01", "su_viec": "Đoàn kiểm tra", "han_rieng": "2026-10-20",
                  "ghi_chu": "Bản đầu"}


@case("14", "report_edit")
def _(api):
    return "vp", {"id": report(api), "ghi_chu": "Đã rà lại"}


@case("14", "report_send")
def _(api):
    return "vp", {"id": report(api)}


@case("14", "report_decide")
def _(api):
    return "bgh", {"id": report(api, step=1), "quyet_dinh": APPROVE}
