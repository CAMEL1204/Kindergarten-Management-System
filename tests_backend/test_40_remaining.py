"""Hồi quy và ca biên quanh L21, L25, L30, L35, L36, L37, L38, L39.

Ca tái hiện gốc nằm ở test_26 (L21), test_22 (L25), test_23 (L30), test_25 (L35, L36), test_29 (L37), test_30 (L38)
và test_10 (L39).
"""
import unicodedata

import pytest

from cases import (APPROVE, CONFIG, PAPERS, REJECT, STAFF, WED, arrive, attendance_of, bill, child, group, guardian, line_of,
                   move, new_class, new_guardian, new_intake, new_line, new_plan, new_staff, paper, receive, report, staff, substitute_body)

START = "2026-11-02"


# ---------------------------------------------------------------- L21: mốc đến muộn
@pytest.mark.parametrize("handover, hour, late", [
    ("08:15", "08:14", 0), ("08:15", "08:15", 1), ("08:15", "08:30", 1),
    ("08:59", "08:30", 0), ("08:59", "08:58", 0), ("08:59", "08:59", 1)])
def test_den_muon_theo_moc_ban_giao_da_cau_hinh(api, handover, hour, late):
    """QT-DT-06, UC-03 bước 2: hết khung đón mà chưa tới mốc bàn giao thì chưa muộn."""
    api.ok("bgh", "03", "config", {**CONFIG, "tu_ngay": WED, "don_den": "08:00", "ban_giao": handover, "xac_nhan": "Đã đối chiếu"})
    tre = child(api)
    arrive(api, tre, hour)
    assert attendance_of(api, tre)["den_muon"] == late


# ---------------------------------------------------------------- L25: giám hộ chính cho kế toán
def payer(api, tre, screen="13", role="kt"):
    return [(r["ho_ten"], r["quan_he"], r["sdt"]) for r in api.panel(role, screen, "guardians") if r["tre"] == tre]


def main_guardian(api, tre):
    row = api.row("""SELECT n.ho_ten,h.quan_he,n.sdt FROM GIAM_HO h JOIN NGUOI_LIEN_HE n ON n.id=h.nguoi
                     WHERE h.id=?""", guardian(api, tre))
    return tuple(row.values())


@pytest.mark.parametrize("screen", ["12", "13"])
def test_ke_toan_thay_dung_giam_ho_chinh(api, screen):
    """UC-16: đủ họ tên, quan hệ, điện thoại; không có giám hộ phụ."""
    tre = child(api)
    expected = main_guardian(api, tre)
    new_guardian(api, tre)
    assert payer(api, tre, screen) == [expected]


@pytest.mark.parametrize("start, end, shown", [
    ("2026-10-12", None, True), ("2026-10-13", None, False), ("2026-10-01", "2026-10-12", False),
    ("2026-10-01", "2026-10-13", True)])
def test_giam_ho_chinh_theo_ngay_hieu_luc(api, start, end, shown):
    """Ngày bắt đầu tính cả, ngày kết thúc là ngày đầu tiên hết hiệu lực; hôm nay là 12/10."""
    tre = child(api)
    expected = main_guardian(api, tre)
    api.execute("UPDATE GIAM_HO SET tu_ngay=?, den_ngay=? WHERE id=?", start, end, guardian(api, tre))
    assert payer(api, tre) == ([expected] if shown else [])


def test_doi_giam_ho_chinh_thi_ke_toan_thay_nguoi_moi(api):
    tre = child(api)
    request = api.ok("vp", "04", "guardian_main_request", {"id": new_guardian(api, tre), "can_cu": "Đơn"})["id"]
    before = payer(api, tre)
    assert before and before[0][0] != "Trần Văn Phụ"
    api.ok("bgh", "04", "guardian_main_decide", {"id": request, "quyet_dinh": APPROVE})
    seen = {name for day in ("2026-10-12", "2026-10-13") for name, *_ in payer(api.at(day), tre)}
    assert "Trần Văn Phụ" in seen and len(payer(api, tre)) == 1


def test_bang_giam_ho_khong_lo_thong_tin_khac(api):
    """Kế toán chỉ cần liên hệ báo phí: không có định danh, địa chỉ hay lưu ý chăm sóc."""
    assert all(set(row) == {"tre", "ma", "ho_ten", "quan_he", "sdt"} for row in api.panel("kt", "13", "guardians"))


# ---------------------------------------------------------------- L30: hồ sơ đã duyệt còn thiếu giấy
LATE_PAPER = {"kind": "Sổ tiêm chủng", "state": "Thiếu", "received": None, "hen_bo_sung": "2026-12-01"}


def papers_with(*extra):
    return [paper(kind) for kind in PAPERS] + list(extra)


def missing_of(api, made):
    """`con_thieu` ở bảng trẻ và bảng đợt tiếp nhận phải như nhau."""
    row = next(r for r in api.panel("vp", "04", "children") if r["id"] == made["tre"])
    intake = next(r for r in api.panel("vp", "04", "intakes") if r["id"] == made["id"])
    assert row["con_thieu"] == intake["con_thieu"]
    return row["con_thieu"]


@pytest.mark.parametrize("due", ["2026-10-19", "2026-10-20", "2026-12-01", "2027-05-31"])
def test_da_duyet_theo_doi_ca_giay_chua_den_moc_nop(api, due):
    """QT-HS-01, QT-HS-03: giấy hẹn bổ sung vẫn phải theo dõi sau khi duyệt."""
    made = new_intake(api, approve=True, giay_to=papers_with(paper(due=due, **LATE_PAPER)))
    assert "Sổ tiêm chủng" in missing_of(api, made)


def test_da_duyet_du_giay_thi_khong_con_thieu(api):
    assert not missing_of(api, new_intake(api, approve=True))


def test_nop_bo_sung_thi_het_canh_bao(api):
    extra = [paper(due="2026-12-01", **LATE_PAPER), paper(due="2026-12-01", **{**LATE_PAPER, "kind": "Giấy khám sức khỏe"})]
    made = new_intake(api, approve=True, giay_to=papers_with(*extra))
    text = missing_of(api, made)
    assert "Sổ tiêm chủng" in text and "Giấy khám sức khỏe" in text and "Khai sinh" not in text
    for row in api.rows("SELECT * FROM GIAY_TO_TIEP_NHAN WHERE dot=? AND doi_chieu='Thiếu' ORDER BY id", made["id"]):
        assert row["loai"] in missing_of(api, made)
        api.ok("vp", "04", "paper_edit", {"id": row["id"], "loai": row["loai"], "moc_nop": row["moc_nop"],
                                          "doi_chieu": "Đã đối chiếu", "ngay_nhan": "2026-10-12", "can_cu": "Nộp bản chính"})
        assert row["loai"] not in (missing_of(api, made) or "")
    assert not missing_of(api, made)


def test_nhap_khong_doi_quy_tac_va_tu_choi_khong_can_bo_sung(api):
    """Hồ sơ nháp vẫn chỉ đòi giấy đến mốc; hồ sơ bị từ chối không còn việc phải bổ sung."""
    late = papers_with(paper(due="2026-12-01", **LATE_PAPER))
    made = new_intake(api, giay_to=late)
    assert "Sổ tiêm chủng" not in (missing_of(api, made) or "")
    api.ok("vp", "04", "intake_submit", {"dot": made["id"]})
    api.ok("bgh", "04", "intake_decide", {"id": made["id"], "quyet_dinh": REJECT, "ly_do": "Hết chỗ"})
    assert not missing_of(api, made)


# ---------------------------------------------------------------- L35: trùng ca khi lưu
def line_body(api, plan, person, code="B", role="Phụ lớp", start=START, **changes):
    return {"lop": group(api, code), "giaoVien": person, "phuongAn": plan, "vai_tro": role, "ca": "Ngày",
            "bat_dau": "07:00", "ket_thuc": "17:30", "tu_ngay": start, **changes}


def teacher(api, number=99):
    return new_staff(api, teaching=True, degree=True, number=number)


@pytest.mark.parametrize("begin, finish, status", [
    ("06:00", "07:00", 200), ("06:00", "07:01", 409), ("17:29", "18:00", 409), ("17:30", "18:00", 200),
    ("10:00", "11:00", 409), ("06:00", "18:30", 409)])
def test_bien_gio_trung_ca_khi_luu(api, begin, finish, status):
    """GV01 đang chủ nhiệm lớp A ca Ngày: hai ca chỉ chạm nhau thì không trùng."""
    body = line_body(api, new_plan(api), staff(api, "GV01"), ca="Phụ", bat_dau=begin, ket_thuc=finish)
    if status == 200:
        api.ok("vp", "07", "assignment", body)
    else:
        reply = api.refused(409, "vp", "07", "assignment", body, field="giaoVien", text="lớp A, ca Ngày")
        assert line_of(api, "A", START)["bat_dau"] in reply.error and line_of(api, "A", START)["ket_thuc"] in reply.error


def test_trung_chu_nhiem_khi_luu_neu_ten_va_lop(api):
    person = teacher(api)
    current = api.get("NHAN_SU", line_of(api, "A", START)["giaoVien"])["ho_ten"]
    body = line_body(api, new_plan(api), person, "A", "Chủ nhiệm")
    api.refused(409, "vp", "07", "assignment", body, field="lop", text=current)
    api.ok("vp", "07", "assignment", {**body, "thayThe": line_of(api, "A", START)["id"]})


@pytest.mark.parametrize("end, start, status", [("2026-11-05", "2026-11-05", 409), ("2026-11-05", "2026-11-06", 200),
                                                ("2026-11-05", "2026-11-04", 409)])
def test_bien_ngay_trung_trong_cung_phuong_an(api, end, start, status):
    """Dòng cùng phương án cũng được so; ngày kết thúc nhập vào tính cả ngày đó."""
    plan, person = new_plan(api), teacher(api)
    api.ok("vp", "07", "assignment", line_body(api, plan, person, "A", den_ngay=end))
    body = line_body(api, plan, person, "B", start=start)
    if status == 200:
        api.ok("vp", "07", "assignment", body)
    else:
        api.refused(409, "vp", "07", "assignment", body, field="giaoVien", text="lớp A")


def test_phuong_an_nhap_khac_khong_chan_nhau(api):
    """Hai phương án nháp là hai lựa chọn; phương án duyệt sau mới bị chặn khi trình."""
    person = teacher(api)
    first, second = new_plan(api, "PA-1"), new_plan(api, "PA-2")
    new_line(api, first, person, "A")
    new_line(api, second, person, "B")
    api.ok("vp", "07", "plan_submit", {"id": first})
    api.ok("bgh", "07", "plan_decide", {"id": first, "quyet_dinh": APPROVE})
    api.refused(409, "vp", "07", "plan_submit", {"id": second}, field="giaoVien", text="lớp A")


def test_trung_phat_sinh_sau_khi_trinh_van_bi_chan_luc_duyet(api):
    person = teacher(api)
    plans = [new_plan(api, f"PA-{n}") for n in (1, 2)]
    for plan, code in zip(plans, "AB"):
        new_line(api, plan, person, code)
        api.ok("vp", "07", "plan_submit", {"id": plan})
    api.ok("bgh", "07", "plan_decide", {"id": plans[0], "quyet_dinh": APPROVE})
    api.refused(409, "bgh", "07", "plan_decide", {"id": plans[1], "quyet_dinh": APPROVE}, text="lớp A")


def test_sua_dong_thanh_trung_ca_bi_chan(api):
    plan, person = new_plan(api), teacher(api)
    new_line(api, plan, person, "A", ca="Sáng", ket_thuc="12:00")
    line = new_line(api, plan, person, "B", ca="Chiều", bat_dau="12:00")
    api.refused(409, "vp", "07", "assignment_edit", {"id": line, "xu_ly": "Sửa", "bat_dau": "11:59"},
                field="giaoVien", text="lớp A, ca Sáng")
    api.ok("vp", "07", "assignment_edit", {"id": line, "xu_ly": "Sửa", "bat_dau": "12:01"})
    api.refused(409, "vp", "07", "assignment_edit", {"id": line, "xu_ly": "Sửa", "giaoVien": staff(api, "GV01")}, text="lớp A")


def test_day_thay_trung_ca_bi_chan_khi_luu(api):
    """QT-PC-02 áp dụng cả cho dạy thay: GV02 đang chủ nhiệm lớp B cùng ca."""
    api.refused(409, "vp", "07", "assignment", substitute_body(api, staff(api, "GV02")), field="giaoVien", text="lớp B")
    api.ok("vp", "07", "assignment", substitute_body(api, teacher(api), leave=api.value("SELECT max(id) FROM DON_NGHI")))


def swap(api, plan, first=True, second=True):
    """GV01 (lớp A) và GV02 (lớp B) đổi lớp chủ nhiệm cho nhau."""
    old = {code: line_of(api, code, START) for code in "AB"}
    replies = []
    for wanted, code, other in ((first, "B", "A"), (second, "A", "B")):
        if wanted:
            replies.append(api.do("vp", "07", "assignment", line_body(
                api, plan, old[other]["giaoVien"], code, "Chủ nhiệm", thayThe=old[code]["id"])))
    return replies


def test_doi_cheo_hai_chu_nhiem(api):
    """Đổi chéo làm được trong một phương án: dòng đầu cảnh báo, đủ hai dòng thì trình và duyệt được."""
    teachers = {code: line_of(api, code, START)["giaoVien"] for code in "AB"}
    plan = new_plan(api)
    one, two = swap(api, plan)
    assert one.status == two.status == 200, (one, two)
    assert "lớp A" in one.json["warning"] and not two.json.get("warning")
    api.ok("vp", "07", "plan_submit", {"id": plan})
    api.ok("bgh", "07", "plan_decide", {"id": plan, "quyet_dinh": APPROVE})
    assert {code: line_of(api, code, START)["giaoVien"] for code in "AB"} == {"A": teachers["B"], "B": teachers["A"]}
    assert {code: line_of(api, code, "2026-11-01")["giaoVien"] for code in "AB"} == teachers


def test_doi_cheo_thieu_mot_dong_thi_khong_trinh_duoc(api):
    plan = new_plan(api)
    assert swap(api, plan, second=False)[0].status == 200
    api.refused(409, "vp", "07", "plan_submit", {"id": plan}, field="giaoVien", text="lớp A")


@pytest.mark.parametrize("changes", [{"vai_tro": "Phụ lớp"}, {"thayThe": None}])
def test_ngoai_le_doi_cheo_chi_cho_dong_thay_chu_nhiem(api, changes):
    body = line_body(api, new_plan(api), staff(api, "GV01"), "B", "Chủ nhiệm", thayThe=line_of(api, "B", START)["id"])
    body = {key: value for key, value in {**body, **changes}.items() if value is not None}
    api.blocked("vp", "07", "assignment", body)


def test_them_chu_nhiem_cho_lop_moi_khong_duoc_mien(api):
    """Lớp chưa có chủ nhiệm thì không phải đổi chéo: người đang chủ nhiệm lớp khác bị chặn ngay."""
    new_class(api, approve=True)
    body = line_body(api, new_plan(api), line_of(api, "A", START)["giaoVien"], "D", "Chủ nhiệm")
    api.refused(409, "vp", "07", "assignment", body, field="giaoVien", text="lớp A")


# ---------------------------------------------------------------- L36: nhân sự nghi trùng
NAME = STAFF["ho_ten"]


def second_staff(api, **changes):
    return api.ok("vp", "06", "staff", {**STAFF, "ma": "GV98", "so_giay": "NS98", **changes})


@pytest.mark.parametrize("name", [NAME, NAME.upper(), NAME.replace(" ", "  "), unicodedata.normalize("NFD", NAME)], ids=ascii)
def test_canh_bao_nhan_su_trung_khong_phu_thuoc_cach_go(api, name):
    """YC-NS-01: vẫn lưu được, cảnh báo nêu mã hồ sơ đã có."""
    new_staff(api)
    before = api.count("NHAN_SU")
    assert "GV99" in second_staff(api, ho_ten=name)["warning"]
    assert api.count("NHAN_SU") == before + 1


@pytest.mark.parametrize("changes", [{"ho_ten": NAME + "h"}, {"ho_ten": NAME.replace("â", "a")}, {"ngay_sinh": "1996-05-05"},
                                     {"ngay_sinh": "1996-05-03"}], ids=ascii)
def test_khac_ten_hoac_ngay_sinh_thi_khong_canh_bao(api, changes):
    new_staff(api)
    assert not second_staff(api, **changes).get("warning")


def test_canh_bao_khi_sua_thanh_trung(api):
    """Chỉ cảnh báo khi họ tên hoặc ngày sinh đổi; bản thân hồ sơ không tính là trùng."""
    first = new_staff(api)
    other = second_staff(api, ngay_sinh="1990-01-01")["id"]
    body = {key: value for key, value in STAFF.items() if key not in ("ma", "so_giay")}
    edit = {**body, "id": other, "can_cu": "Đối chiếu căn cước"}
    assert "GV99" in api.ok("vp", "06", "staff_edit", edit)["warning"]
    assert not api.ok("vp", "06", "staff_edit", {**edit, "sdt": "0911222333"}).get("warning")
    assert not api.ok("vp", "06", "staff_edit", {**edit, "id": first, "sdt": "0911222334"}).get("warning")


# ---------------------------------------------------------------- L37: kỳ có số liệu đang cập nhật
def renew(api, version, approve=False):
    """Bộ phận lập phiên mới từ phiên cũ rồi gửi."""
    new = api.ok("vp", "14", "report_edit", {"id": version})["id"]
    api.ok("vp", "14", "report_send", {"id": new})
    if approve:
        api.ok("bgh", "14", "report_decide", {"id": new, "quyet_dinh": APPROVE})
    return new


@pytest.fixture
def settled(api):
    """Báo cáo tháng 10 của lớp B trong dữ liệu mẫu đang cần cập nhật: trả lại phiên gửi lại, lập và duyệt phiên mới."""
    assert period_row(api)["so_lieu"] == "Đang cập nhật"
    api.ok("bgh", "14", "report_decide", {"id": 4, "quyet_dinh": "Yêu cầu bổ sung", "noi_dung": "Chụp lại số liệu"})
    renew(api, 4, approve=True)
    assert period_row(api)["so_lieu"] is None


def period_row(api, period="2026-10"):
    return next(r for r in api.panel("bgh", "14", "report_periods") if r["ky"] == period)


def test_ky_chi_danh_dau_khi_co_bao_cao_can_cap_nhat(api, settled):
    """QT-BC-05: dấu bật khi nguồn đổi, giữ nguyên mức hoàn tất, tắt sau khi duyệt phiên lập lại."""
    old = report(api, step=2)
    before = period_row(api)
    assert before["so_lieu"] is None
    move(api, child(api), "Thôi học", "2026-10-26")
    after = period_row(api)
    assert after == {**before, "so_lieu": "Đang cập nhật"}
    new = renew(api, old)
    assert period_row(api)["so_lieu"] == "Đang cập nhật", "Phiên mới chưa duyệt thì tổng hợp vẫn dùng số cũ"
    api.ok("bgh", "14", "report_decide", {"id": new, "quyet_dinh": APPROVE})
    assert period_row(api)["so_lieu"] is None


def test_dau_cap_nhat_khong_lan_sang_ky_khac(api, settled):
    api.at("2026-11-03", "08:00")
    report(api, step=2)
    report(api, step=2, ky="2026-11")
    api.execute("UPDATE PHIEN_BAN_BAO_CAO SET trang_thai='Cần cập nhật' WHERE id=(SELECT max(id) FROM PHIEN_BAN_BAO_CAO)")
    assert (period_row(api, "2026-10")["so_lieu"], period_row(api, "2026-11")["so_lieu"]) == (None, "Đang cập nhật")


# ---------------------------------------------------------------- L38: loại báo cáo trên MH-02
ENTRY = {"loai": "Loại báo cáo", "ma": "SS-T11", "gia_tri": "Sĩ số tháng 11", "tu_ngay": "2026-11-01", "chi_tieu": "SS",
         "bo_phan": "Giáo vụ", "pham_vi": "Toàn trường", "ky": "2026-11", "han_gui": "2026-12-05"}


def add_entry(api, **changes):
    return api.ok("bgh", "02", "catalog", {key: value for key, value in {**ENTRY, **changes}.items() if value is not None})["id"]


@pytest.mark.parametrize("field", ["chi_tieu", "bo_phan", "pham_vi", "ky", "han_gui"])
def test_loai_bao_cao_thieu_truong_nao_bao_truong_do(api, field):
    """UC-02 bước 1, YC-BC-05."""
    api.refused(400, "bgh", "02", "catalog", {key: value for key, value in ENTRY.items() if key != field}, field=field)


@pytest.mark.parametrize("metric, department, status", [
    (metric, department, 200 if owner == department else 400)
    for metric, owner in (("SS", "Giáo vụ"), ("CC", "Giáo viên"), ("THU", "Kế toán"), ("SUAT", "Bếp"), ("CONGNO", "Kế toán"))
    for department in ("Giáo vụ", "Giáo viên", "Kế toán", "Bếp")])
def test_chi_tieu_dung_bo_phan(api, metric, department, status):
    """QT-BC-02: mỗi chỉ tiêu một bộ phận lập."""
    body = {**ENTRY, "chi_tieu": metric, "bo_phan": department}
    if status == 200:
        api.ok("bgh", "02", "catalog", body)
    else:
        api.refused(400, "bgh", "02", "catalog", body, field="bo_phan")


@pytest.mark.parametrize("start, end, status", [
    ("2026-10-31", None, 200), ("2026-11-01", None, 200), ("2026-11-02", None, 400),
    ("2026-11-01", "2026-11-01", 200), ("2026-10-01", "2026-10-31", 400), ("2026-10-01", "2026-11-01", 200)])
def test_hieu_luc_phai_gom_ngay_dau_ky(api, start, end, status):
    """Mục không gồm ngày đầu kỳ thì không bao giờ vào kế hoạch, nên phải báo ngay."""
    body = {**ENTRY, "tu_ngay": start, **({"den_ngay": end} if end else {})}
    if status == 200:
        api.ok("bgh", "02", "catalog", body)
    else:
        api.refused(400, "bgh", "02", "catalog", body, field="tu_ngay")


@pytest.mark.parametrize("typed, stored", [("a", "A"), (" A ", "A"), ("toàn TRƯỜNG", "Toàn trường")])
def test_pham_vi_luu_theo_danh_muc(api, typed, stored):
    key = add_entry(api, chi_tieu="CC", bo_phan="Giáo viên", pham_vi=typed)
    assert api.get("DANH_MUC", key)["pham_vi"] == stored


def test_loai_bao_cao_lap_tren_man_hinh_vao_ke_hoach(api):
    """Từ nháp tới duyệt, rồi kỳ báo cáo có đúng một báo cáo bắt buộc với hạn gửi đã nhập."""
    key = add_entry(api)
    assert not [r for r in api.panel("bgh", "14", "report_plan") if r["id"] == key]
    api.ok("bgh", "02", "catalog_submit", {"id": key})
    api.ok("bgh", "02", "catalog_approve", {"id": key})
    row = next(r for r in api.panel("bgh", "14", "report_plan") if r["id"] == key)
    assert (row["han_gui"], row["bo_phan"], row["pham_vi"], row["ky"]) == ("2026-12-05", "Giáo vụ", "Toàn trường", "2026-11")


def test_loai_khac_khong_can_truong_bao_cao(api):
    api.ok("bgh", "02", "catalog", {"loai": "Danh mục trường", "ma": "P-1", "gia_tri": "Phòng múa", "tu_ngay": "2026-11-15"})


# ---------------------------------------------------------------- L39: thực đơn
def test_trinh_thuc_don_khong_ton_tai_va_thuc_don_rong(api):
    """Không tồn tại là 404; có mà chưa có bữa là lỗi nghiệp vụ 409."""
    role = next(r for r in ("bep", "vp", "bgh") if any(a["key"] == "menu_submit" for a in api.screen(r, "10").json["actions"]))
    api.refused(404, role, "10", "menu_submit", {"id": 999999})
    key = api.ok(role, "10", "menu", {"tuan": "2026-10-19"})["id"]
    api.refused(409, role, "10", "menu_submit", {"id": key}, text="bữa")


# ---------------------------------------------------------------- phối hợp: người nộp trên biên lai
def test_ke_toan_co_du_du_lieu_bao_phi_cho_tre_vua_thu(api):
    tre = child(api)
    bill(api, tre, step=3)
    receive(api, tre, 1000)
    code = api.get("TRE", tre)["ma"]
    assert any(r["ma"] == code for r in api.panel("kt", "13", "receipts"))
    assert [r["ma"] for r in api.panel("kt", "13", "guardians") if r["tre"] == tre] == [code]
