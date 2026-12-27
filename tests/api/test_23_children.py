"""NV01 – Hồ sơ trẻ, tiếp nhận, giám hộ, ủy quyền, lưu ý chăm sóc (UC-11, UC-16, QT-HS-01..06)."""
import unicodedata

import pytest

from cases import (APPROVE, INTAKE, REJECT, arrive, authorization_body, child, guardian, intake_body, move,
                   new_authorization, new_care, new_guardian, new_intake, new_recipient, paper, PAPERS)


def waiting(api):
    return {row["ma_tre"] for row in api.panel("vp", "05", "unassigned")}


# ---------------------------------------------------------------- tiếp nhận
def test_luong_tiep_nhan_day_du(api):
    """UC-11: lập, trình, duyệt, chuyển danh sách chờ xếp lớp với cùng mã trẻ."""
    made = new_intake(api, submit=True)
    record = api.get("DOT_TIEP_NHAN", made["id"])
    assert (record["trang_thai"], record["ngay_dang_ky"], record["tre"]) == ("Chờ duyệt", "2026-10-12", made["tre"])
    assert "TM-01" not in waiting(api)
    api.ok("bgh", "04", "intake_decide", {"id": made["id"], "quyet_dinh": APPROVE})
    record = api.get("DOT_TIEP_NHAN", made["id"])
    assert (record["trang_thai"], record["nguoi_duyet"], record["luc_duyet"]) == ("Đã duyệt", 2, "2026-10-12 16:15")
    assert "TM-01" in waiting(api)
    move(api, made["tre"], "Xếp mới", "2026-10-19", to="A")
    assert "TM-01" not in waiting(api)


@pytest.mark.parametrize("missing", ["Phiếu đăng ký", "Khai sinh", "Thỏa thuận nhập học"])
@pytest.mark.parametrize("way", ["không khai", "khai là Thiếu"])
def test_thieu_giay_to_moc_duyet_thi_khong_trinh_duoc(api, missing, way):
    """UC-11 bước 3, QT-HS-01: thiếu phiếu đăng ký, giấy khai sinh hoặc thỏa thuận đã ký → chặn trình duyệt."""
    papers = [paper(kind) for kind in PAPERS if kind != missing]
    if way == "khai là Thiếu":
        papers.append(paper(missing, state="Thiếu", received=None))
    api.blocked("vp", "04", "intake_submit", intake_body(giay_to=papers))
    saved = api.ok("vp", "04", "intake", intake_body(giay_to=papers))
    assert missing in str(saved["con_thieu"])


@pytest.mark.parametrize("due, state, received, status", [
    ("2026-10-12", "Đã đối chiếu", "2026-10-12", 200), ("2026-10-11", "Đã đối chiếu", "2026-10-11", 200),
    ("2026-10-12", "Thiếu", None, 409), ("2026-10-11", "Thiếu", None, 409),
    ("2026-10-13", "Thiếu", None, 200), ("2026-10-19", "Thiếu", None, 200)])
def test_giay_to_theo_moc(api, due, state, received, status):
    """QT-HS-01: chỉ giấy tờ đến mốc mới bắt buộc; giấy của mốc bắt đầu học được nộp sau."""
    papers = [paper(kind) for kind in PAPERS] + [paper("Sổ tiêm chủng", due, state, received)]
    if status == 200:
        api.ok("vp", "04", "intake_submit", intake_body(giay_to=papers))
    else:
        api.refused(status, "vp", "04", "intake_submit", intake_body(giay_to=papers), text="Sổ tiêm chủng")


def test_da_duyet_con_thieu_giay_van_ban_giao(api):
    """QT-HS-03: đã duyệt, còn thiếu sổ tiêm chủng → vẫn vào danh sách chờ xếp, vẫn trong bộ lọc thiếu giấy tờ."""
    papers = [paper(kind) for kind in PAPERS] + [paper("Sổ tiêm chủng", "2026-10-19", "Thiếu", None, hen_bo_sung="2026-10-16")]
    made = new_intake(api, approve=True, giay_to=papers)
    assert "TM-01" in waiting(api)
    row = next(row for row in api.panel("vp", "04", "children") if row["id"] == made["tre"])
    assert row["con_thieu"], "Hồ sơ còn thiếu giấy tờ nhưng không nằm trong bộ lọc cần bổ sung"


@pytest.mark.parametrize("empty", [("ho_ten_giam_ho", "quan_he", "sdt", "dinh_danh_giam_ho")])
def test_thieu_giam_ho_thi_khong_trinh(api, empty):
    body = intake_body(**dict.fromkeys(empty))
    api.refused(409, "vp", "04", "intake_submit", body, text="giám hộ")
    assert "Giám hộ chính" in api.ok("vp", "04", "intake", body)["con_thieu"]


@pytest.mark.parametrize("missing", ["ho_ten_giam_ho", "quan_he", "sdt", "dinh_danh_giam_ho"])
def test_giam_ho_dien_do_dang(api, missing):
    api.refused(400, "vp", "04", "intake", intake_body(**{missing: None}), field=missing)


@pytest.mark.parametrize("missing", ["ma", "kenh", "ngay_du_kien"])
def test_thieu_thong_tin_dot(api, missing):
    api.refused(400, "vp", "04", "intake", intake_body(**{missing: None}), field=missing)


@pytest.mark.parametrize("missing", ["ma_tre", "ho_ten", "ngay_sinh"])
def test_thieu_thong_tin_tre_moi(api, missing):
    api.refused(409, "vp", "04", "intake", intake_body(**{missing: None}), field=missing)


@pytest.mark.parametrize("day, status", [("2026-10-11", 200), ("2026-10-12", 200), ("2026-10-13", 400), ("2030-01-01", 400)])
def test_ngay_sinh_khong_sau_hom_nay(api, day, status):
    reply = api.do("vp", "04", "intake", intake_body(ngay_sinh=day))
    assert reply.status == status and (status == 200 or reply.field == "ngay_sinh"), reply


NAME = INTAKE["ho_ten"]


@pytest.mark.parametrize("name", [NAME, NAME.upper(), NAME.lower(), f"  {NAME}  ", unicodedata.normalize("NFD", NAME)],
                         ids=["đúng", "hoa", "thường", "khoảng trắng", "dấu tổ hợp"])
def test_canh_bao_trung_ho_so(api, name):
    """YC-HS-01: trùng họ tên và ngày sinh phải được phát hiện, không phụ thuộc cách gõ."""
    new_intake(api)
    api.refused(409, "vp", "04", "intake", intake_body(ma_tre="TM-02", ma="TN-02", ho_ten=name, dinh_danh=None), text="trùng")


@pytest.mark.parametrize("changes", [{"ngay_sinh": "2022-05-21"}, {"ho_ten": NAME + " B"}])
def test_khong_canh_bao_nham(api, changes):
    new_intake(api)
    api.ok("vp", "04", "intake", intake_body(ma_tre="TM-02", ma="TN-02", dinh_danh="001322000002", **changes))


def test_hai_tre_khac_nhau_trung_ten_va_ngay_sinh(api):
    """QT-HS-02: số định danh và giám hộ chứng minh là hai trẻ khác nhau → vẫn tạo được mã trẻ mới."""
    new_intake(api)
    body = intake_body(ma_tre="TM-02", ma="TN-02", dinh_danh="001322000002", ho_ten_giam_ho="Lý Văn Khác", sdt="0912000099",
                       dinh_danh_giam_ho="001080000099")
    reply = api.do("vp", "04", "intake", body)
    assert reply.status == 200, f"Không có cách nào lập hồ sơ cho trẻ thứ hai trùng tên, ngày sinh: {reply}"


@pytest.mark.parametrize("changes, field", [({"ma_tre": "TM-01"}, "ma_tre"), ({"ma_tre": "tm-01"}, "ma_tre"),
                                            ({"ma": "TN-TM-01"}, "ma"), ({"dinh_danh": "001322000001"}, "dinh_danh")])
def test_ma_va_dinh_danh_duy_nhat(api, changes, field):
    new_intake(api)
    body = {"ma_tre": "TM-02", "ma": "TN-02", "ho_ten": "Người Khác", "dinh_danh": "001322000002", **changes}
    api.refused(409, "vp", "04", "intake", intake_body(**body), field=field)


def test_giam_ho_dung_chung_cho_anh_chi_em(api):
    """Cùng một phụ huynh (cùng CCCD) cho hai trẻ: dùng lại một người liên hệ, không nhân đôi."""
    new_intake(api)
    new_intake(api, ma_tre="TM-02", ma="TN-02", ho_ten="Em Của Ngọc", dinh_danh="001322000002")
    assert api.count("NGUOI_LIEN_HE", "dinh_danh=?", INTAKE["dinh_danh_giam_ho"]) == 1


def test_giam_ho_trung_can_cuoc_khac_ten(api):
    new_intake(api)
    api.refused(409, "vp", "04", "intake", intake_body(ma_tre="TM-02", ma="TN-02", ho_ten="Khác", dinh_danh=None,
                                                       ho_ten_giam_ho="Người Lạ"), field="ho_ten_giam_ho")


def test_ho_so_nhap_bo_sung_nhieu_lan(api):
    made = new_intake(api, giay_to=[paper("Khai sinh")])
    api.ok("vp", "04", "intake", {"dot": made["id"], "ho_ten": "Phan Gia Bảo Ngọc Hân", "giay_to": [paper("Phiếu đăng ký")]})
    api.ok("vp", "04", "intake", {"dot": made["id"], "giay_to": [paper("Khai sinh", state="Đã đối chiếu"),
                                                                 paper("Thỏa thuận nhập học")]})
    assert sorted(r["loai"] for r in api.rows("SELECT loai FROM GIAY_TO_TIEP_NHAN WHERE dot=?", made["id"])) == sorted(PAPERS)
    assert api.get("TRE", made["tre"])["ho_ten"] == "Phan Gia Bảo Ngọc Hân"
    api.ok("vp", "04", "intake_submit", {"dot": made["id"]})
    assert api.get("DOT_TIEP_NHAN", made["id"])["trang_thai"] == "Chờ duyệt"


@pytest.mark.parametrize("step", ["submit", "approve"])
def test_ho_so_da_trinh_khong_sua_duoc(api, step):
    made = new_intake(api, **{step: True})
    api.refused(409, "vp", "04", "intake", {"dot": made["id"], "ho_ten": "Tên Khác"}, field="dot")
    api.refused(409, "vp", "04", "intake_submit", {"dot": made["id"]}, field="dot")


def test_tu_choi_tiep_nhan(api):
    """UC-11 bước 4: từ chối kèm lý do; hồ sơ không vào danh sách chờ xếp lớp."""
    made = new_intake(api, submit=True)
    api.refused(409, "bgh", "04", "intake_decide", {"id": made["id"], "quyet_dinh": REJECT})
    api.ok("bgh", "04", "intake_decide", {"id": made["id"], "quyet_dinh": REJECT, "ly_do": "Hết chỗ"})
    record = api.get("DOT_TIEP_NHAN", made["id"])
    assert (record["trang_thai"], record["ly_do"]) == ("Từ chối", "Hết chỗ")
    assert "TM-01" not in waiting(api)


def test_giay_bi_thieu_sau_khi_trinh_thi_khong_duyet_duoc(api):
    made = new_intake(api, submit=True)
    row = api.row("SELECT * FROM GIAY_TO_TIEP_NHAN WHERE dot=? AND loai='Khai sinh'", made["id"])
    api.ok("vp", "04", "paper_edit", {"id": row["id"], "loai": "Khai sinh", "moc_nop": row["moc_nop"], "doi_chieu": "Thiếu",
                                      "can_cu": "Bản sao mờ"})
    api.refused(409, "bgh", "04", "intake_decide", {"id": made["id"], "quyet_dinh": APPROVE}, text="Khai sinh")


# ---------------------------------------------------------------- trẻ quay lại
@pytest.fixture()
def returning(api):
    """Trẻ đã thôi học từ 19/10, đồng hồ ở 02/11/2026."""
    tre = child(api)
    move(api, tre, "Thôi học", "2026-10-19")
    api.at("2026-11-02", "08:00")
    return tre


def test_tre_quay_lai_dung_ma_cu(api, returning):
    """QT-HS-02: đợt mới trên cùng mã trẻ, giữ lịch sử cũ; tái nhập vào lớp được."""
    count = api.count("TRE")
    body = {"tre": returning, "ma": "TN-TAI", "kenh": "Trực tuyến", "ngay_du_kien": "2026-11-09",
            "giay_to": [paper(kind, "2026-11-02", received="2026-11-02") for kind in PAPERS]}
    made = api.ok("vp", "04", "intake_submit", body)
    assert made["tre"] == returning and api.count("TRE") == count
    api.ok("bgh", "04", "intake_decide", {"id": made["id"], "quyet_dinh": APPROVE})
    move(api, returning, "Tái nhập", "2026-11-09", to="A")
    kinds = [r["loai"] for r in api.rows("SELECT loai FROM LICH_SU_XEP_LOP WHERE tre=? ORDER BY tu_ngay", returning)]
    assert kinds[-2:] == ["Thôi học", "Tái nhập"]


def test_tre_dang_hoc_khong_mo_dot_moi(api):
    api.refused(409, "vp", "04", "intake", {"tre": child(api), "ma": "TN-X", "kenh": "Trực tiếp", "ngay_du_kien": "2026-10-19"},
                field="ngay_du_kien")


def test_tre_quay_lai_chi_mot_dot_mo(api, returning):
    body = {"tre": returning, "kenh": "Trực tiếp", "ngay_du_kien": "2026-11-09"}
    api.ok("vp", "04", "intake", {**body, "ma": "TN-1"})
    api.refused(409, "vp", "04", "intake", {**body, "ma": "TN-2"}, field="tre")


@pytest.mark.parametrize("changes, field", [({"ma_tre": "KHAC"}, "ma_tre"), ({"ho_ten": "Khác"}, "ho_ten"),
                                            ({"ngay_sinh": "2020-01-01"}, "ngay_sinh")])
def test_tre_quay_lai_phai_khop_ho_so_goc(api, returning, changes, field):
    api.refused(409, "vp", "04", "intake", {"tre": returning, "ma": "TN-1", "kenh": "Trực tiếp", "ngay_du_kien": "2026-11-09",
                                            **changes}, field=field)


# ---------------------------------------------------------------- sửa hồ sơ, giấy tờ, lịch sử
def test_sua_ho_so_ghi_lich_su(api):
    """QT-HS-04: giá trị trước, sau, căn cứ, người thực hiện, thời điểm."""
    tre = child(api)
    old = api.get("TRE", tre)["ho_ten"]
    api.ok("vp", "04", "child_edit", {"id": tre, "ho_ten": "Tên Đã Sửa", "can_cu": "Khai sinh gốc"})
    row = api.rows("SELECT * FROM LICH_SU_HO_SO WHERE tre=? AND truong='ho_ten'", tre)[-1]
    assert (row["gia_tri_truoc"], row["gia_tri_de_nghi"], row["can_cu"], row["nguoi_thuc_hien"], row["luc_thuc_hien"]) == (
        old, "Tên Đã Sửa", "Khai sinh gốc", 7, "2026-10-12 16:15")


def test_luu_lai_khong_doi_thi_khong_them_lich_su(api):
    tre = child(api)
    before = api.count("LICH_SU_HO_SO")
    api.ok("vp", "04", "child_edit", {"id": tre, "ho_ten": api.get("TRE", tre)["ho_ten"], "can_cu": "Rà soát"})
    assert api.count("LICH_SU_HO_SO") == before


def test_doi_ten_thanh_trung_tre_khac(api):
    first, second = child(api, index=-1), child(api, index=-2)
    other = api.get("TRE", second)
    api.execute("UPDATE TRE SET ngay_sinh=? WHERE id=?", other["ngay_sinh"], first)
    api.refused(409, "vp", "04", "child_edit", {"id": first, "ho_ten": other["ho_ten"], "can_cu": "x"}, text="trùng")


def test_sua_lien_he_luu_lich_su(api):
    person = api.value("SELECT nguoi FROM GIAM_HO WHERE tre=?", child(api))
    old = api.get("NGUOI_LIEN_HE", person)
    api.ok("vp", "04", "contact_edit", {"id": person, "ho_ten": old["ho_ten"], "quan_he": old["quan_he"], "sdt": "0999000111",
                                        "can_cu": "Phụ huynh báo"})
    assert api.get("NGUOI_LIEN_HE", person)["sdt"] == "0999000111"
    assert api.get("NGUOI_LIEN_HE", person)["dinh_danh"] == old["dinh_danh"], "Không nhập định danh mới thì giữ số cũ"
    rows = [r for r in api.panel("vp", "04", "contact_history") if r["nguoi"] == person]
    assert [(r["truong"], r["gia_tri_truoc"], r["gia_tri_sau"]) for r in rows] == [("sdt", old["sdt"], "0999000111")]


@pytest.mark.parametrize("received, status", [(None, 409), ("2026-04-02", 200)])
def test_giay_da_doi_chieu_can_ngay_nhan(api, received, status):
    body = {"id": 1, "loai": "Khai sinh", "moc_nop": "2026-04-06", "doi_chieu": "Đã đối chiếu", "can_cu": "x"}
    reply = api.do("vp", "04", "paper_edit", {**body, **({"ngay_nhan": received} if received else {})})
    assert reply.status == status, reply


# ---------------------------------------------------------------- ngày sinh, giám hộ chính cần duyệt
def birthdate(api, tre, day="2022-07-18"):
    return api.ok("vp", "04", "birthdate_request", {"tre": tre, "ngay_sinh": day, "can_cu": "Khai sinh"})["id"]


def test_sua_ngay_sinh_chi_ap_dung_khi_duyet(api):
    tre = child(api)
    old = api.get("TRE", tre)["ngay_sinh"]
    key = birthdate(api, tre)
    assert api.get("TRE", tre)["ngay_sinh"] == old
    assert next(r for r in api.panel("vp", "04", "children") if r["id"] == tre)["ngay_sinh"] == old
    api.ok("bgh", "04", "birthdate_decide", {"id": key, "quyet_dinh": APPROVE})
    assert api.get("TRE", tre)["ngay_sinh"] == "2022-07-18"
    row = api.get("LICH_SU_HO_SO", key)
    assert (row["gia_tri_truoc"], row["ket_qua"], row["nguoi_de_nghi"], row["nguoi_duyet"]) == (old, "Đã duyệt", 7, 2)


def test_tu_choi_sua_ngay_sinh(api):
    tre = child(api)
    old, key = api.get("TRE", tre)["ngay_sinh"], birthdate(api, tre)
    api.refused(409, "bgh", "04", "birthdate_decide", {"id": key, "quyet_dinh": REJECT})
    api.ok("bgh", "04", "birthdate_decide", {"id": key, "quyet_dinh": REJECT, "ly_do": "Giấy mờ"})
    assert api.get("TRE", tre)["ngay_sinh"] == old
    assert api.get("LICH_SU_HO_SO", key)["ly_do"] == "Giấy mờ"


@pytest.mark.parametrize("day", ["2026-10-13", "2099-12-31"])
def test_de_nghi_ngay_sinh_tuong_lai(api, day):
    """Ngày sinh sau ngày nghiệp vụ bị chặn khi lập hồ sơ, nên đề nghị sửa cũng phải bị chặn."""
    api.blocked("vp", "04", "birthdate_request", {"tre": child(api), "ngay_sinh": day, "can_cu": "x"})


def test_de_nghi_ngay_sinh_khong_doi(api):
    tre = child(api)
    api.refused(409, "vp", "04", "birthdate_request", {"tre": tre, "ngay_sinh": api.get("TRE", tre)["ngay_sinh"], "can_cu": "x"})


def test_hai_de_nghi_ngay_sinh_duyet_mot(api):
    """Đề nghị thứ hai lập trên giá trị cũ không được ghi đè giá trị vừa duyệt."""
    tre = child(api)
    first, second = birthdate(api, tre), birthdate(api, tre, "2022-08-01")
    api.ok("bgh", "04", "birthdate_decide", {"id": first, "quyet_dinh": APPROVE})
    api.refused(409, "bgh", "04", "birthdate_decide", {"id": second, "quyet_dinh": APPROVE})


def mains(api, tre, day="2026-10-12"):
    return [r["id"] for r in api.rows("SELECT id FROM GIAM_HO WHERE tre=? AND chinh=1 AND tu_ngay<=? AND "
                                      "(den_ngay IS NULL OR den_ngay>?)", tre, day, day)]


def test_doi_giam_ho_chinh(api):
    tre = child(api)
    old, new = guardian(api, tre), new_guardian(api, tre)
    key = api.ok("vp", "04", "guardian_main_request", {"id": new, "can_cu": "Đơn"})["id"]
    assert mains(api, tre) == [old]
    api.refused(409, "vp", "04", "guardian_main_request", {"id": new, "can_cu": "Đơn"})
    api.ok("bgh", "04", "guardian_main_decide", {"id": key, "quyet_dinh": APPROVE})
    current = mains(api, tre)
    assert len(current) == 1 and api.get("GIAM_HO", current[0])["nguoi"] == api.get("GIAM_HO", new)["nguoi"]


def test_tu_choi_doi_giam_ho_chinh(api):
    tre = child(api)
    old = guardian(api, tre)
    key = api.ok("vp", "04", "guardian_main_request", {"id": new_guardian(api, tre), "can_cu": "Đơn"})["id"]
    api.refused(409, "bgh", "04", "guardian_main_decide", {"id": key, "quyet_dinh": REJECT})
    api.ok("bgh", "04", "guardian_main_decide", {"id": key, "quyet_dinh": REJECT, "ly_do": "Chưa đủ giấy"})
    assert mains(api, tre) == [old]


@pytest.mark.parametrize("main", [1, 2, 999])
def test_khong_them_giam_ho_chinh_thu_hai(api, main):
    api.refused(409, "vp", "04", "guardian", {"tre": child(api), "ho_ten": "X", "quan_he": "Bố", "sdt": "0912", "chinh": main,
                                              "dinh_danh": "001", "tu_ngay": "2026-10-12"})


def test_giam_ho_dang_la_chinh_khong_de_nghi_lai(api):
    api.refused(409, "vp", "04", "guardian_main_request", {"id": guardian(api, child(api)), "can_cu": "x"})


# ---------------------------------------------------------------- ủy quyền cố định
@pytest.mark.parametrize("start, end, status", [("2026-10-12", "2026-10-12", 200), ("2026-10-12", "2026-10-13", 200),
                                                ("2026-10-12", "2026-10-11", 400), ("2026-12-01", "2026-11-30", 400)])
def test_khoang_ngay_uy_quyen(api, start, end, status):
    """UC-16: 'Từ ngày' không sau 'Đến ngày'; ngày cuối lưu cộng một ngày."""
    body = authorization_body(api, child(api), start, end)
    reply = api.do("vp", "04", "authorization", body)
    assert reply.status == status, reply
    if status == 200:
        from datetime import date, timedelta
        assert api.get("GIAY_UY_QUYEN", reply.json["id"])["den_ngay"] == str(date.fromisoformat(end) + timedelta(days=1))
        shown = next(r for r in api.panel("vp", "04", "authorizations") if r["id"] == reply.json["id"])
        assert shown["den_ngay"] == end, "Màn hình phải hiện ngày cuối tính cả"


@pytest.mark.parametrize("day, status", [("2026-11-27", 200), ("2026-11-30", 200), ("2026-12-01", 409)])
def test_uy_quyen_het_30_11(api, day, status):
    """QT-HS-05: ủy quyền đến hết 30/11 còn dùng được ngày 30/11, hết hạn ngày 01/12."""
    tre = child(api)
    key = new_authorization(api, tre, end="2026-11-30")
    arrive(api, tre, day=day)
    api.at(day, "16:30")
    assert api.do("gv", "08", "trip", {"tre": tre, "loai": "Trả", "gio": api.hour, "uyQuyen": key}).status == status


@pytest.mark.parametrize("day, status", [("2026-10-14", 409), ("2026-10-15", 200)])
def test_uy_quyen_chua_den_ngay(api, day, status):
    tre = child(api)
    key = new_authorization(api, tre, start="2026-10-15")
    arrive(api, tre, day=day)
    api.at(day, "16:30")
    assert api.do("gv", "08", "trip", {"tre": tre, "loai": "Trả", "gio": api.hour, "uyQuyen": key}).status == status


def test_thu_hoi_uy_quyen_co_hieu_luc_ngay(api):
    """UC-16 nhánh B: từ lúc thu hồi, NV08 không dùng được giấy này nữa."""
    tre = child(api)
    key = new_authorization(api, tre)
    arrive(api, tre)
    api.at(hour="16:20")
    api.ok("vp", "04", "authorization_revoke", {"id": key, "can_cu": "Phụ huynh gọi"})
    for minute in ("16:20", "16:21"):
        api.at(hour=minute)
        api.refused(409, "gv", "08", "trip", {"tre": tre, "loai": "Trả", "gio": api.hour, "uyQuyen": key})
    assert not any(r["uyQuyen"] == key for r in api.panel("gv", "08", "recipients") if not r["luc_thu_hoi"])


@pytest.mark.parametrize("start, status", [("2026-10-30", 409), ("2026-10-31", 200)])
def test_uy_quyen_chong_ngay_cung_nguoi(api, start, status):
    tre, person = child(api), new_recipient(api)
    new_authorization(api, tre, person=person)
    reply = api.do("vp", "04", "authorization", authorization_body(api, tre, start, "2026-11-30", "UQ-2", person))
    assert reply.status == status, reply


def test_uy_quyen_hai_nguoi_cung_luc(api):
    tre = child(api)
    new_authorization(api, tre)
    new_authorization(api, tre, number="UQ-2", person=new_recipient(api, dinh_danh="001050000009"))


def test_uy_quyen_ngoai_hieu_luc_giam_ho(api):
    tre = child(api)
    api.execute("UPDATE GIAM_HO SET den_ngay='2026-10-31' WHERE tre=?", tre)
    api.ok("vp", "04", "authorization", authorization_body(api, tre, end="2026-10-30"))
    api.blocked("vp", "04", "authorization", authorization_body(api, tre, end="2026-10-31", number="U2",
                                                                 person=new_recipient(api, dinh_danh="0010")))


def test_thay_uy_quyen_khong_hoi_to(api):
    tre = child(api)
    old = new_authorization(api, tre)
    person = api.get("GIAY_UY_QUYEN", old)["nguoiNhan"]
    api.refused(409, "vp", "04", "authorization_replace", {"id": old, **authorization_body(api, tre, "2026-10-11", "2026-12-31",
                                                                                           "U2", person)})
    new = api.ok("vp", "04", "authorization_replace", {"id": old, **authorization_body(api, tre, "2026-10-12", "2026-12-31", "U2",
                                                                                       person)})["id"]
    assert api.get("GIAY_UY_QUYEN", old)["luc_thu_hoi"] == "2026-10-12 16:15"
    assert api.get("GIAY_UY_QUYEN", new)["den_ngay"] == "2027-01-01"


def test_thay_uy_quyen_sang_tre_khac(api):
    old = new_authorization(api, child(api))
    api.refused(409, "vp", "04", "authorization_replace", {"id": old, **authorization_body(api, child(api, index=-2), number="U2",
                                                                                           person=2)})


# ---------------------------------------------------------------- lưu ý chăm sóc
def notes(api, role, screen="11"):
    return {r["id"]: r["trang_thai"] for r in api.panel(role, screen, "care")}


def test_luu_y_cho_xac_nhan_hien_ngay(api):
    """QT-HS-06: chờ xác nhận vẫn hiện cho giáo viên và bếp; xác nhận thì đổi trạng thái; từ chối thì gỡ."""
    first, second = new_care(api, child(api)), new_care(api, child(api), noi_dung="Dị ứng tôm")
    for role in ("gv", "bep"):
        assert notes(api, role)[first] == "Chờ xác nhận"
    assert notes(api, "gv", "04")[first] == "Chờ xác nhận"
    api.ok("deputy", "04", "care_confirm", {"id": first})
    api.ok("deputy", "04", "care_reject", {"id": second, "ly_do": "Không có giấy khám"})
    for role in ("gv", "bep"):
        shown = notes(api, role)
        assert shown[first] == "Đã xác nhận" and second not in shown
    kept = next(r for r in api.panel("vp", "04", "care") if r["id"] == second)
    assert (kept["trang_thai"], kept["ly_do_tu_choi"]) == ("Từ chối", "Không có giấy khám")


@pytest.mark.parametrize("day, visible", [("2026-10-13", False), ("2026-10-14", True), ("2026-10-16", True), ("2026-10-17", False)])
def test_luu_y_theo_khoang_ngay(api, day, visible):
    key = new_care(api, child(api), confirm=True, tu_ngay="2026-10-14", den_ngay="2026-10-16")
    api.at(day, "08:00")
    assert (key in notes(api, "bep")) == visible


@pytest.mark.parametrize("start, end, status", [("2026-10-12", "2026-10-12", 200), ("2026-10-12", "2026-10-11", 400)])
def test_khoang_ngay_luu_y(api, start, end, status):
    reply = api.do("vp", "04", "care", {"tre": child(api), "noi_dung": "x", "can_cu": "x", "tu_ngay": start, "den_ngay": end})
    assert reply.status == status, reply


@pytest.mark.parametrize("day, status", [("2026-10-11", 409), ("2026-10-12", 200), ("2026-10-30", 200), ("2026-10-31", 409)])
def test_ket_thuc_som_luu_y(api, day, status):
    key = new_care(api, child(api), confirm=True, den_ngay="2026-10-31")
    reply = api.do("vp", "04", "care_end", {"id": key, "den_ngay": day, "ly_do": "Đã khỏi"})
    assert reply.status == status, reply


def test_giao_vien_chi_de_nghi_cho_lop_minh(api):
    """QT-HS-04: đề nghị của giáo viên ở trạng thái chờ; ngoài lớp thì bị chặn."""
    key = new_care(api, child(api), role="gv")
    assert api.get("LUU_Y", key)["trang_thai"] == "Chờ xác nhận"
    api.refused(403, "gv", "04", "care", {"tre": child(api, "B"), "noi_dung": "x", "can_cu": "x", "tu_ngay": "2026-10-12"})


@pytest.mark.parametrize("action, extra", [("care_confirm", {}), ("care_reject", {"ly_do": "x"}),
                                           ("care_end", {"den_ngay": "2026-10-20", "ly_do": "x"})])
def test_giao_vien_khong_sua_truc_tiep_luu_y(api, action, extra):
    api.refused(403, "gv", "04", action, {"id": new_care(api, child(api)), **extra})
