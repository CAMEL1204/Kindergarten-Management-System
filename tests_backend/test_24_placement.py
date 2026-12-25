"""NV02 – Xếp lớp, chuyển lớp, sĩ số, mở lớp năm học (UC-12, UC-17, QT-XL-01..05)."""
import pytest

from cases import (APPROVE, REJECT, WED, arrive, attendance_of, child, children_of, enroll, group, line_of, lock, move,
                   new_class, new_intake, new_opening, new_staff, paper)


def in_class(api, tre, day):
    """Mã các lớp mà trẻ thuộc diện đi học trong ngày, đọc từ lịch sử đã duyệt."""
    return [row["ma"] for row in api.rows(
        """SELECT l.ma FROM LICH_SU_XEP_LOP x JOIN LOP l ON l.id=x.lop WHERE x.tre=? AND x.dien_di_hoc=1 AND
           x.quyet_dinh='Đã duyệt' AND x.tu_ngay<=? AND (x.den_ngay IS NULL OR x.den_ngay>?)""", tre, day, day)]


def sizes(api, day):
    """Sĩ số theo lớp trên màn hình MH-05 vào ngày."""
    api.at(day, "08:00")
    return {row["ma"]: row["si_so"] for row in api.panel("vp", "05", "rollup")}


# ---------------------------------------------------------------- chuyển lớp
@pytest.mark.parametrize("day, code", [("2026-10-18", "A"), ("2026-10-19", "B"), ("2026-10-20", "B"), ("2027-05-31", "B")])
def test_chuyen_lop_theo_ngay_hieu_luc(api, day, code):
    """QT-XL-02: trước ngày hiệu lực thuộc lớp cũ, từ ngày hiệu lực thuộc lớp mới, không ngày nào thuộc hai lớp."""
    tre = child(api)
    move(api, tre, "Chuyển lớp", "2026-10-19", to="B")
    assert in_class(api, tre, day) == [code]


def test_chuyen_lop_chua_duyet_chua_co_hieu_luc(api):
    tre = child(api)
    key = move(api, tre, "Chuyển lớp", "2026-10-19", to="B", approve=False)
    assert in_class(api, tre, "2026-10-20") == ["A"]
    api.ok("bgh", "05", "placement_decide", {"id": key, "quyet_dinh": REJECT})
    assert in_class(api, tre, "2026-10-20") == ["A"]
    assert api.get("LICH_SU_XEP_LOP", key)["quyet_dinh"] == "Từ chối"


def test_chuyen_lop_giu_nguyen_tong_si_so(api):
    """QT-XL-04: lớp nguồn giảm một, lớp đích tăng một, toàn trường không đổi."""
    before = sizes(api, "2026-10-23")
    api.at("2026-10-12", "16:15")
    move(api, child(api), "Chuyển lớp", "2026-10-22", to="B")
    after = sizes(api, "2026-10-23")
    assert after["A"] == before["A"] - 1 and after["B"] == before["B"] + 1 and sum(after.values()) == sum(before.values())


@pytest.mark.parametrize("kind, change", [("Thôi học", -1), ("Bảo lưu", -1), ("Nghỉ dài ngày", 0)])
def test_si_so_sau_bien_dong(api, kind, change):
    """QT-XL-04: thôi học và bảo lưu ra khỏi sĩ số; nghỉ dài ngày vẫn thuộc lớp."""
    before = sizes(api, "2026-10-14")["A"]
    api.at("2026-10-12", "16:15")
    move(api, child(api), kind, "2026-10-14", end="2026-10-30" if kind == "Nghỉ dài ngày" else None)
    assert sizes(api, "2026-10-14")["A"] == before + change


@pytest.mark.parametrize("kind", ["Bảo lưu", "Thôi học"])
def test_ket_thuc_xep_lop_theo_ngay(api, kind):
    tre = child(api)
    move(api, tre, kind, "2026-10-19")
    assert in_class(api, tre, "2026-10-18") == ["A"] and in_class(api, tre, "2026-10-19") == []


def test_bao_luu_roi_quay_lai(api):
    tre = child(api)
    move(api, tre, "Bảo lưu", "2026-10-19")
    move(api, tre, "Quay lại", "2026-11-02", to="A")
    assert [in_class(api, tre, day) for day in ("2026-10-16", "2026-10-30", "2026-11-01", "2026-11-02")] == [["A"], [], [], ["A"]]


@pytest.mark.parametrize("kind", ["Xếp mới", "Tái nhập", "Chuyển lớp", "Quay lại"])
def test_bien_dong_di_hoc_can_lop_dich(api, kind):
    api.refused(409, "vp", "05", "placement", {"tre": child(api), "loai": kind, "tu_ngay": "2026-10-19", "ly_do": "x"})


@pytest.mark.parametrize("kind", ["Thôi học", "Nghỉ dài ngày", "Bảo lưu"])
def test_bien_dong_roi_lop_khong_co_lop_dich(api, kind):
    api.refused(409, "vp", "05", "placement", {"tre": child(api), "loai": kind, "tu_ngay": "2026-10-19", "ly_do": "x",
                                               "lop": group(api, "A")})


def rejected_somewhere(api, tre, kind, start, to=None):
    """Biến động sai phải bị chặn lúc trình hoặc lúc duyệt; lịch sử đã duyệt không đổi."""
    before = api.rows("SELECT * FROM LICH_SU_XEP_LOP WHERE quyet_dinh='Đã duyệt' ORDER BY id")
    body = {"tre": tre, "loai": kind, "tu_ngay": start, "ly_do": "x", **({"lop": group(api, to)} if to else {})}
    reply = api.do("vp", "05", "placement", body)
    if reply.status == 200:
        reply = api.do("bgh", "05", "placement_decide", {"id": reply.json["id"], "quyet_dinh": APPROVE})
    assert reply.status == 409, f"Biến động sai vẫn được nhận: {reply}"
    assert api.rows("SELECT * FROM LICH_SU_XEP_LOP WHERE quyet_dinh='Đã duyệt' ORDER BY id") == before


def test_chuyen_lop_khi_khong_thuoc_lop_nao(api):
    """QT-XL-03: chuyển lớp phải kết thúc ở lớp nguồn; trẻ đã thôi học không có lớp nguồn."""
    tre = child(api)
    move(api, tre, "Thôi học", "2026-10-14")
    rejected_somewhere(api, tre, "Chuyển lớp", "2026-10-19", "B")


def test_chuyen_vao_chinh_lop_dang_hoc(api):
    rejected_somewhere(api, child(api), "Chuyển lớp", "2026-10-19", "A")


def test_hai_bien_dong_cung_ngay(api):
    tre = child(api)
    move(api, tre, "Chuyển lớp", "2026-10-19", to="B")
    rejected_somewhere(api, tre, "Thôi học", "2026-10-19")


@pytest.mark.parametrize("code, start", [("C", "2026-10-19"), ("A", "2026-10-19")])
def test_xep_moi_khi_chua_tiep_nhan(api, code, start):
    """QT-XL-01: chỉ xếp trẻ đã đủ điều kiện (hồ sơ đã duyệt)."""
    made = new_intake(api)
    rejected_somewhere(api, made["tre"], "Xếp mới", start, code)


def test_xep_moi_khi_giay_bat_dau_hoc_con_thieu(api):
    """QT-HS-01: giấy của mốc bắt đầu học chưa nộp thì chưa bắt đầu học được."""
    from cases import PAPERS
    papers = [paper(kind) for kind in PAPERS] + [paper("Sổ tiêm chủng", "2026-10-19", "Thiếu", None)]
    made = new_intake(api, approve=True, giay_to=papers)
    rejected_somewhere(api, made["tre"], "Xếp mới", "2026-10-19", "A")


# ---------------------------------------------------------------- chỉ tiêu và lớp hoạt động
@pytest.mark.parametrize("target, accepted", [(1, 1), (2, 2), (3, 3)])
def test_chi_tieu_lop(api, target, accepted):
    """QT-XL-01: nhận đủ chỉ tiêu, trẻ kế tiếp bị chặn và vẫn thuộc lớp nguồn (QT-XL-03)."""
    new_class(api, approve=True, chi_tieu=target)
    pupils = children_of(api, "A")[-(target + 1):]
    for tre in pupils[:accepted]:
        move(api, tre, "Chuyển lớp", "2026-10-19", to="D")
    rejected_somewhere(api, pupils[-1], "Chuyển lớp", "2026-10-19", "D")
    assert in_class(api, pupils[-1], "2026-10-19") == ["A"]


def test_cho_trong_tinh_tai_ngay_hieu_luc(api):
    """Lớp còn chỗ hôm nay nhưng đã đủ chỉ tiêu vào ngày trẻ vào lớp."""
    new_class(api, approve=True, chi_tieu=1)
    first, second = children_of(api, "A")[-2:]
    move(api, first, "Chuyển lớp", "2026-11-02", to="D")
    rejected_somewhere(api, second, "Chuyển lớp", "2026-11-02", "D")
    rejected_somewhere(api, second, "Chuyển lớp", "2026-10-19", "D")


def test_cho_trong_sau_khi_co_tre_roi_lop(api):
    new_class(api, approve=True, chi_tieu=1)
    first, second = children_of(api, "A")[-2:]
    move(api, first, "Chuyển lớp", "2026-10-19", to="D")
    move(api, first, "Thôi học", "2026-10-26")
    rejected_somewhere(api, second, "Chuyển lớp", "2026-10-23", "D")
    move(api, second, "Chuyển lớp", "2026-10-26", to="D")
    assert in_class(api, second, "2026-10-26") == ["D"]


@pytest.mark.parametrize("start, status", [("2026-10-18", 409), ("2026-10-19", 200), ("2026-10-30", 200), ("2026-10-31", 409)])
def test_lop_phai_hoat_dong_tai_ngay_hieu_luc(api, start, status):
    api.ok("vp", "02", "class", {"ma": "D", "nam_hoc": "2026-2027", "nhom_tuoi": "4-5 tuổi", "chi_tieu": 5,
                                 "tu_ngay": "2026-10-19", "den_ngay": "2026-10-30"})
    term = api.value("SELECT id FROM HIEU_LUC_LOP ORDER BY id DESC LIMIT 1")
    api.ok("bgh", "02", "class_approve", {"id": term, "quyet_dinh": "QĐ"})
    reply = api.do("vp", "05", "placement", {"tre": child(api), "loai": "Chuyển lớp", "lop": group(api, "D"), "tu_ngay": start,
                                             "ly_do": "x"})
    assert reply.status == status, reply


def test_lop_chua_duyet_chua_xep_duoc(api):
    new_class(api)
    rejected_somewhere(api, child(api), "Chuyển lớp", "2026-10-19", "D")


# ---------------------------------------------------------------- hồi tố
def test_hoi_to_ngay_da_khoa_tao_de_nghi_doi_chieu(api):
    """QT-XL-05, UC-14: chuyển lớp hồi tố qua ngày đã khóa → tạo đề nghị ghi đúng lớp, kết quả cũ giữ tới khi duyệt."""
    tre = child(api)
    arrive(api, tre)
    lock(api)
    api.at("2026-10-16", "10:00")
    key = move(api, tre, "Chuyển lớp", WED, to="B")
    rows = api.rows("SELECT * FROM DE_NGHI_DIEU_CHINH WHERE xepLopDich=?", key)
    assert [(r["loai"], r["trang_thai"], r["truoc"], r["sau"]) for r in rows] == [("Ghi đúng lớp", "Chờ duyệt", "Có mặt", "Có mặt")]
    assert api.count("CHUYEN_CAN_NGAY", "tre=? AND ngay_hoc=? AND trang_thai_dong='Hiệu lực'", tre, WED) == 1


def test_hoi_to_thoi_hoc_khong_mat_chuyen_can(api):
    tre = child(api)
    arrive(api, tre)
    lock(api)
    api.at("2026-10-16", "10:00")
    rejected_somewhere(api, tre, "Thôi học", WED)
    assert attendance_of(api, tre)["ket_qua"] == "Có mặt"


# ---------------------------------------------------------------- mở lớp năm học
def approve_opening(api, made, homeroom_first=False):
    plan = api.get("MO_LOP", made["id"])["phuongAn"]
    steps = [("05", "opening_decide", {"id": made["id"], "quyet_dinh": APPROVE, "so_quyet_dinh": "QĐ-1"}),
             ("07", "plan_decide", {"id": plan, "quyet_dinh": APPROVE})]
    for number, (screen, action, body) in enumerate(reversed(steps) if homeroom_first else steps):
        if number:
            assert api.get("MO_LOP", made["id"])["luc_kich_hoat"] is None, "Mới có một quyết định, lớp chưa được vận hành"
        api.ok("bgh", screen, action, body)


@pytest.mark.parametrize("homeroom_first", [False, True])
def test_mo_lop_can_hai_quyet_dinh(api, homeroom_first):
    """Lớp vào vận hành khi đủ quyết định mở lớp và GVCN, theo thứ tự bất kỳ; trẻ đổi lớp đúng ngày."""
    pupils = children_of(api, "C", "2027-08-01")
    made = new_opening(api, submit=True)
    approve_opening(api, made, homeroom_first)
    assert api.get("MO_LOP", made["id"])["luc_kich_hoat"]
    assert children_of(api, "C", "2027-08-01") == pupils and children_of(api, "C", "2027-08-02") == []
    assert children_of(api, "A-5T", "2027-08-02") == pupils
    assert line_of(api, "A-5T", "2027-08-02")["giaoVien"] == line_of(api, "C", "2027-08-01")["giaoVien"]


@pytest.mark.parametrize("target, status", [(6, 200), (5, 409)])
def test_mo_lop_khong_vuot_chi_tieu(api, target, status):
    made = new_opening(api, chi_tieu=target)
    assert made["so_tre"] == 6
    assert api.do("vp", "05", "opening_submit", {"id": made["id"]}).status == status


@pytest.mark.parametrize("start, status", [("2026-10-12", 409), ("2026-10-13", 200)])
def test_mo_lop_ngay_hieu_luc_sau_hom_nay(api, start, status):
    reply = api.do("vp", "05", "opening", {"ma": "ML-1", "ma_lop": "X", "nam_hoc": "2026-2027", "nhom_tuoi": "5-6 tuổi",
                                           "chi_tieu": 30, "ngay_hieu_luc": start, "lopNguon": 3})  # 3: lớp năm 2025-2026
    assert reply.status == status and ("sau ngày nghiệp vụ" in reply.error) == (status == 409), reply


@pytest.mark.parametrize("year", ["2026-2027", "2025-2026"])
def test_mo_lop_nam_hoc_phai_sau_lop_nguon(api, year):
    api.refused(409, "vp", "05", "opening", {"ma": "ML-1", "ma_lop": "X", "nam_hoc": year, "nhom_tuoi": "5-6 tuổi", "chi_tieu": 30,
                                             "ngay_hieu_luc": "2027-08-02", "lopNguon": group(api, "C")})


def test_mo_lop_xu_ly_ngoai_le(api):
    """Trẻ Thôi học, Bảo lưu không sang lớp mới; cần ghi căn cứ."""
    made = new_opening(api)
    lines = [r["id"] for r in api.rows("SELECT id FROM DONG_MO_LOP WHERE moLop=? ORDER BY id", made["id"])]
    for line, kind in zip(lines, ("Thôi học", "Bảo lưu")):
        api.refused(409, "vp", "05", "opening_line", {"id": line, "xu_ly": kind}, field="ghi_chu")
        api.ok("vp", "05", "opening_line", {"id": line, "xu_ly": kind, "ghi_chu": "Đơn phụ huynh"})
    gone = [api.get("DONG_MO_LOP", line)["tre"] for line in lines[:2]]
    made.update(api.ok("vp", "05", "opening_submit", {"id": made["id"]}))
    approve_opening(api, made)
    assert len(children_of(api, "A-5T", "2027-08-02")) == 4
    assert all(in_class(api, tre, "2027-08-02") == [] for tre in gone)


@pytest.mark.parametrize("body", [{"xu_ly": "Chuyển lớp", "ghi_chu": "x"}, {"xu_ly": "Chuyển tiếp", "lopDich": 1}])
def test_dong_mo_lop_sai_lop_dich(api, body):
    made = new_opening(api)
    line = api.value("SELECT id FROM DONG_MO_LOP WHERE moLop=? LIMIT 1", made["id"])
    api.refused(409, "vp", "05", "opening_line", {"id": line, **body}, field="lopDich")


def test_tra_lai_ho_so_mo_lop(api):
    made = new_opening(api, submit=True)
    api.refused(409, "bgh", "05", "opening_decide", {"id": made["id"], "quyet_dinh": REJECT})
    api.ok("bgh", "05", "opening_decide", {"id": made["id"], "quyet_dinh": REJECT, "y_kien": "Rà lại danh sách"})
    record = api.get("MO_LOP", made["id"])
    assert (record["trang_thai"], record["y_kien"], record["luc_kich_hoat"]) == ("Nháp", "Rà lại danh sách", None)


def test_duyet_mo_lop_can_so_quyet_dinh(api):
    api.refused(400, "bgh", "05", "opening_decide", {"id": new_opening(api, submit=True)["id"], "quyet_dinh": APPROVE},
                field="so_quyet_dinh")


def test_mo_lop_doi_gvcn_can_ly_do(api):
    person = new_staff(api, teaching=True, degree=True)
    body = {"ma": "ML-1", "ma_lop": "X", "nam_hoc": "2027-2028", "nhom_tuoi": "5-6 tuổi", "chi_tieu": 30,
            "ngay_hieu_luc": "2027-08-02", "lopNguon": group(api, "C"), "gvcn": person}
    api.refused(409, "vp", "05", "opening", body, field="ly_do")
    api.ok("vp", "05", "opening", {**body, "ly_do": "GVCN cũ nghỉ hưu"})


def test_tre_thoi_hoc_giua_luc_trinh_va_duyet(api):
    made = new_opening(api, submit=True)
    move(api, children_of(api, "C")[0], "Thôi học", "2027-05-03")
    api.refused(409, "bgh", "05", "opening_decide", {"id": made["id"], "quyet_dinh": APPROVE, "so_quyet_dinh": "QĐ"})


def test_tre_vao_lop_nguon_sau_khi_lap_ho_so(api):
    made = new_opening(api)
    tre = enroll(api, "C")
    api.ok("vp", "05", "opening_submit", {"id": made["id"]})
    assert api.count("DONG_MO_LOP", "moLop=? AND tre=?", made["id"], tre) == 1
