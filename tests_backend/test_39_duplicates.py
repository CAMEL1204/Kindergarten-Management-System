"""Hồi quy quanh L22, L27, L28: so trùng sai nên nhận bản trùng hoặc chặn nhầm trẻ khác.

Ca tái hiện gốc: test_29 `test_pham_vi_viet_khac_khong_tao_bao_cao_thu_hai`, test_23 `test_canh_bao_trung_ho_so`
và `test_hai_tre_khac_nhau_trung_ten_va_ngay_sinh`.
"""
import unicodedata

import pytest

from cases import APPROVE, INTAKE, WED, child, children_of, group, intake_body, new_class, new_intake, report
from test_29_reports import BODY, snapshot_value
from test_30_import import CATALOG, INTAKES, intake_row, load, preview, refuses

NAME = INTAKE["ho_ten"]
NFD = unicodedata.normalize("NFD", NAME)
FIRST_ID, OTHER_ID = INTAKE["dinh_danh"], "001322000002"
BASIS = "Hai giấy khai sinh khác số, khác cha mẹ"


def second_body(**changes):
    """Hồ sơ thứ hai cùng họ tên, ngày sinh; mặc định chưa có số định danh."""
    return intake_body(**{"ma_tre": "TM-02", "ma": "TN-02", "dinh_danh": None, **changes})


def second(api, status=200, **changes):
    before = api.count("TRE")
    reply = api.do("vp", "04", "intake", second_body(**changes))
    assert reply.status == status, reply
    assert api.count("TRE") == before + (status == 200)
    if status == 409:
        assert reply.field == "khac_tre" and "TM-01" in reply.error and "trùng" in reply.error, reply
    return reply.json


def comparison(api, made):
    return api.get("DOT_TIEP_NHAN", made["id"])["doi_chieu"]


def reviews(api, tre):
    """Các lần đối chiếu trùng trong lịch sử hồ sơ: (kết quả, căn cứ, người ghi, lúc ghi)."""
    return [(r["gia_tri_de_nghi"], r["can_cu"], r["nguoi_thuc_hien"], r["luc_thuc_hien"]) for r in api.rows(
        "SELECT * FROM LICH_SU_HO_SO WHERE tre=? AND truong='doi_chieu_trung' ORDER BY id", tre)]


VP, NOW = 7, "2026-10-12 16:15"


# ---------------------------------------------------------------- L27: cách gõ họ tên
SAME = [NAME, NFD, NFD.upper(), NAME.replace(" ", "  "), NAME.replace(" ", "\t"), NAME.replace(" ", "\u00a0")]
OTHER = [NAME + "h", NAME[:-1], NAME.replace("ả", "à"), "Phan Gia Bao Ngoc", NAME.replace(" ", "")]


@pytest.mark.parametrize("name", SAME, ids=ascii)
@pytest.mark.parametrize("stored", [NAME, NFD], ids=["lưu_dựng_sẵn", "lưu_tổ_hợp"])
def test_cung_ten_khac_cach_go(api, stored, name):
    new_intake(api, ho_ten=stored)
    second(api, 409, ho_ten=name)


@pytest.mark.parametrize("name", OTHER, ids=ascii)
def test_ten_gan_giong_khong_bi_chan(api, name):
    new_intake(api)
    made = second(api, ho_ten=name)
    assert comparison(api, made) == "Trẻ mới" and "warning" not in made and not reviews(api, made["tre"])


@pytest.mark.parametrize("day, status", [("2022-05-19", 200), ("2022-05-20", 409), ("2022-05-21", 200)])
def test_ngay_sinh_sat_nhau(api, day, status):
    new_intake(api)
    second(api, status, ngay_sinh=day)


def test_giam_ho_cung_can_cuoc_go_dau_to_hop(api):
    """Cùng phép so họ tên dùng cho người liên hệ: gõ dấu tổ hợp hoặc thừa khoảng trắng vẫn là một người."""
    new_intake(api)
    name = unicodedata.normalize("NFD", INTAKE["ho_ten_giam_ho"]).replace(" ", "  ")
    api.ok("vp", "04", "intake", second_body(ho_ten="Em Của Ngọc", ho_ten_giam_ho=name))
    assert api.count("NGUOI_LIEN_HE", "dinh_danh=?", INTAKE["dinh_danh_giam_ho"]) == 1


# ---------------------------------------------------------------- L28: hai trẻ khác nhau
@pytest.mark.parametrize("first_id, second_id, status", [
    (FIRST_ID, OTHER_ID, 200), (FIRST_ID, None, 409), (None, OTHER_ID, 409), (None, None, 409),
    (FIRST_ID, "001 322 000 001", 409), (FIRST_ID, "001.322.000-001", 409), (FIRST_ID, "---", 409), ("KS-a1", "ks A1", 409)])
def test_so_dinh_danh_chung_minh_khac_nguoi(api, first_id, second_id, status):
    """Chỉ hai số đều có và khác nhau mới đủ; cùng một số viết khác kiểu vẫn là nghi trùng."""
    new_intake(api, dinh_danh=first_id)
    made = second(api, status, dinh_danh=second_id)
    if status == 200:
        assert "TM-01" in comparison(api, made) and "số định danh" in comparison(api, made)
        assert "TM-01" in made["warning"], "Vẫn phải cảnh báo trùng họ tên (YC-HS-01)"
        assert reviews(api, made["tre"]) == [("Khác trẻ TM-01", "số định danh khác nhau", VP, NOW)]


@pytest.mark.parametrize("basis, status", [(BASIS, 200), ("x", 200), ("", 409), ("   ", 409), (None, 409)])
def test_van_phong_ghi_can_cu(api, basis, status):
    """UC-11 'Trùng tên và ngày sinh': Văn phòng xác nhận khác người, hệ thống lưu kết quả đối chiếu."""
    new_intake(api)
    made = second(api, status, khac_tre=basis)
    if status == 200:
        assert comparison(api, made) == "Khác trẻ TM-01: " + basis
        assert reviews(api, made["tre"]) == [("Khác trẻ TM-01", basis, VP, NOW)]
        row = next(r for r in api.panel("bgh", "04", "intakes") if r["id"] == made["id"])
        assert row["doi_chieu"] == comparison(api, made), "Người duyệt phải thấy kết quả đối chiếu"


def test_can_cu_khi_khong_trung_van_duoc_luu(api):
    """Ghi căn cứ mà không có trẻ trùng: vẫn là trẻ mới, chữ đã nhập không mất lặng lẽ."""
    made = new_intake(api, khac_tre=BASIS)
    assert comparison(api, made) == "Trẻ mới" and "warning" not in made
    assert reviews(api, made["tre"]) == [("Không trùng trẻ đã có", BASIS, VP, NOW)]


def test_tai_nhap_khong_nhan_can_cu_khac_tre(api):
    """Vừa chọn trẻ cũ vừa ghi là trẻ khác thì mâu thuẫn: báo lỗi, không bỏ qua."""
    api.refused(409, "vp", "04", "intake", {"tre": child(api), "ma": "TN-X", "kenh": "Trực tiếp", "ngay_du_kien": "2026-10-19",
                                            "khac_tre": BASIS}, field="khac_tre")


def test_can_cu_khong_vuot_duoc_ma_va_dinh_danh_trung(api):
    new_intake(api)
    for changes, field in (({"ma_tre": "TM-01"}, "ma_tre"), ({"dinh_danh": FIRST_ID}, "dinh_danh")):
        api.refused(409, "vp", "04", "intake", second_body(khac_tre=BASIS, **changes), field=field)


def test_tre_thu_ba_doi_chieu_voi_moi_tre(api):
    """Khác số với trẻ đầu nhưng trẻ thứ hai chưa có số thì chưa đủ chứng minh."""
    new_intake(api)
    second(api, khac_tre=BASIS)
    third = {"ma_tre": "TM-03", "ma": "TN-03", "dinh_danh": "001322000003"}
    reply = api.refused(409, "vp", "04", "intake", second_body(**third), field="khac_tre")
    assert "TM-02" in reply.error
    made = api.ok("vp", "04", "intake", second_body(khac_tre="Sinh ba khác họ", **third))
    assert comparison(api, made).startswith("Khác trẻ TM-01, TM-02:")


def test_trinh_va_duyet_tre_trung_ten(api):
    new_intake(api, submit=True)
    body = second_body(khac_tre=BASIS)
    made = api.ok("vp", "04", "intake_submit", body)
    assert "TM-01" in made["warning"]
    api.ok("bgh", "04", "intake_decide", {"id": made["id"], "quyet_dinh": APPROVE})
    assert "TM-02" in {row["ma_tre"] for row in api.panel("vp", "05", "unassigned")}


def test_mo_lai_nhap_khong_hoi_lai(api):
    """Nháp đã đối chiếu: bổ sung phần khác, đổi hoa thường hoặc thêm số định danh thì giữ kết quả cũ."""
    new_intake(api)
    made = second(api, khac_tre=BASIS)
    for changes in ({"kenh": "Trực tuyến"}, {"ho_ten": NAME.upper()}, {"dinh_danh": OTHER_ID}, {"ho_ten": NFD}):
        api.ok("vp", "04", "intake", {"dot": made["id"], **changes})
        assert comparison(api, made) == "Khác trẻ TM-01: " + BASIS
    assert len(reviews(api, made["tre"])) == 1
    api.ok("vp", "04", "intake", {"dot": made["id"], "khac_tre": "Bổ sung: khác giám hộ"})
    assert comparison(api, made) == "Khác trẻ TM-01: Bổ sung: khác giám hộ" and len(reviews(api, made["tre"])) == 2
    api.ok("vp", "04", "intake_submit", {"dot": made["id"]})


@pytest.mark.parametrize("start, change", [({"ho_ten": "Tên Khác Hẳn"}, {"ho_ten": NFD}),
                                           ({"ngay_sinh": "2022-05-21"}, {"ngay_sinh": "2022-05-20"})], ids=["tên", "ngày sinh"])
def test_sua_nhap_thanh_trung(api, start, change):
    new_intake(api)
    made = second(api, **start)
    api.refused(409, "vp", "04", "intake", {"dot": made["id"], **change}, field="khac_tre")
    saved = api.ok("vp", "04", "intake", {"dot": made["id"], "khac_tre": BASIS, **change})
    assert comparison(api, made) == "Khác trẻ TM-01: " + BASIS and "TM-01" in saved["warning"]
    api.ok("vp", "04", "intake", {"dot": made["id"], **start})
    assert comparison(api, made) == "Trẻ mới", "Hết trùng thì không giữ kết quả đối chiếu cũ"


def twins(api):
    """Trẻ đầu đổi tên sẽ trùng trẻ thứ hai."""
    first, other = child(api, index=-1), child(api, index=-2)
    row = api.get("TRE", other)
    api.execute("UPDATE TRE SET ngay_sinh=? WHERE id=?", row["ngay_sinh"], first)
    return first, row


@pytest.mark.parametrize("ids, basis, status", [((None, None), None, 409), ((None, None), BASIS, 200), (("001", None), None, 409),
                                                (("001", "002"), None, 200)])
def test_sua_ten_thanh_trung(api, ids, basis, status):
    first, other = twins(api)
    for key, number in zip((first, other["id"]), ids):
        api.execute("UPDATE TRE SET dinh_danh=? WHERE id=?", number, key)
    body = {"id": first, "ho_ten": unicodedata.normalize("NFD", other["ho_ten"]), "can_cu": "Khai sinh gốc",
            **({"khac_tre": basis} if basis else {})}
    if status == 409:
        api.refused(409, "vp", "04", "child_edit", body, field="khac_tre", text=other["ma"])
        return
    assert other["ma"] in api.ok("vp", "04", "child_edit", body)["warning"]
    saved = api.rows("SELECT can_cu FROM LICH_SU_HO_SO WHERE tre=? AND truong='ho_ten'", first)[-1]["can_cu"]
    assert saved == "Khai sinh gốc"
    assert reviews(api, first) == [("Khác trẻ " + other["ma"], basis or "số định danh khác nhau", VP, NOW)]


def test_sua_ten_kem_dinh_danh_moi(api):
    first, other = twins(api)
    api.execute("UPDATE TRE SET dinh_danh='001' WHERE id=?", other["id"])
    api.ok("vp", "04", "child_edit", {"id": first, "ho_ten": other["ho_ten"], "dinh_danh": "002", "can_cu": "x"})


def test_sua_truong_khac_cua_tre_da_trung(api):
    """Hai trẻ trùng tên đã được chấp nhận: sửa số định danh hoặc cách viết tên không bị chặn lại."""
    first, other = twins(api)
    api.execute("UPDATE TRE SET ho_ten=? WHERE id=?", other["ho_ten"], first)
    api.ok("vp", "04", "child_edit", {"id": first, "ho_ten": other["ho_ten"].upper(), "dinh_danh": "001", "can_cu": "x"})


# ---------------------------------------------------------------- nhập theo tệp: không tự cho qua
@pytest.mark.parametrize("name", ["Phan Gia Bảo", unicodedata.normalize("NFD", "Phan Gia Bảo"), "phan  gia bảo"], ids=ascii)
@pytest.mark.parametrize("identity", ["001322000002", ""])
def test_tep_trung_tre_da_co(api, name, identity):
    new_intake(api, ho_ten="Phan Gia Bảo")
    row = intake_row(ma_tre="TM-02", ma_dot="TN-02", dinh_danh=identity, ho_ten=name)
    result = refuses(api, "intakes", INTAKES, [row], 2, "ho_ten")
    assert "TM-01" in result["errors"][0]["reason"]


@pytest.mark.parametrize("name", [unicodedata.normalize("NFD", "Phan Gia Bảo"), "Phan  Gia  Bảo"], ids=ascii)
def test_tep_trung_trong_tep(api, name):
    rows = [intake_row(), intake_row(ma_tre="TM-02", ma_dot="TN-02", dinh_danh="001322000002", ho_ten=name)]
    refuses(api, "intakes", INTAKES, rows, 3, "ho_ten")


def test_tep_bo_sung_nhap_da_doi_chieu(api):
    """Nháp đã được Văn phòng xác nhận khác trẻ thì vẫn bổ sung giấy tờ bằng tệp được."""
    new_intake(api, ho_ten="Phan Gia Bảo")
    second(api, ho_ten="Phan Gia Bảo", khac_tre=BASIS, giay_to=None)
    load(api, "intakes", INTAKES, [intake_row(ma_tre="TM-02", ma_dot="TN-02", dinh_danh="")])
    key = api.value("SELECT id FROM DOT_TIEP_NHAN WHERE ma='TN-02'")
    assert api.count("GIAY_TO_TIEP_NHAN", "dot=?", key) == 1
    assert api.get("DOT_TIEP_NHAN", key)["doi_chieu"] == "Khác trẻ TM-01: " + BASIS


# ---------------------------------------------------------------- L22: phạm vi báo cáo
def saved_scope(api, version):
    return api.value("SELECT b.pham_vi FROM BAO_CAO b JOIN PHIEN_BAN_BAO_CAO v ON v.baoCao=b.id WHERE v.id=?", version)


SCOPES = [("a", "A"), (" a ", "A"), ("A", "A"), ("mầm", "Mầm"), ("toàn trường", "Toàn trường"), ("TOÀN  TRƯỜNG", "Toàn trường"),
          (unicodedata.normalize("NFD", "Toàn trường"), "Toàn trường")]


@pytest.mark.parametrize("typed, saved", SCOPES, ids=ascii)
def test_pham_vi_luu_dung_nhu_danh_muc(api, typed, saved):
    """Lưu mã đúng nên số liệu không ra 0, và báo cáo thứ hai bị chặn ở cả hai chiều."""
    key = report(api, "vp", pham_vi=typed)
    assert saved_scope(api, key) == saved
    for scope in (typed, saved):
        api.refused(409, "vp", "14", "report", {**BODY, "pham_vi": scope}, text="đã có báo cáo")
    if saved != "Mầm":
        api.ok("vp", "14", "report_send", {"id": key})
        codes = "ABC" if saved == "Toàn trường" else saved
        assert snapshot_value(api, key) == sum(len(children_of(api, code, "2026-10-31")) for code in codes) > 0


def test_dot_xuat_cung_pham_vi_viet_khac(api):
    body = {**BODY, "hinh_thuc": "Đột xuất", "ma_su_viec": "SV-1", "su_viec": "x"}
    api.ok("vp", "14", "report", {**body, "pham_vi": "a"})
    api.refused(409, "vp", "14", "report", {**body, "pham_vi": "A"})
    api.ok("vp", "14", "report", {**body, "pham_vi": "b"})


@pytest.mark.parametrize("scope, status", [("a", 200), ("b", 403), ("toàn trường", 403), ("khong-co", 409), ("Lớp A", 409)])
def test_pham_vi_giao_vien_viet_khac(api, scope, status):
    assert api.do("gv", "14", "report", {**BODY, "loai": "CC", "pham_vi": scope}).status == status


def test_hai_lop_chi_khac_hoa_thuong(api):
    """Danh mục cho phép 'D' và 'd' là hai lớp: mã gõ đúng phải ra đúng lớp đó."""
    new_class(api, approve=True)
    new_class(api, approve=True, ma="d")
    assert [saved_scope(api, report(api, "vp", pham_vi=code)) for code in ("D", "d")] == ["D", "d"]
    assert group(api, "D") != group(api, "d")


@pytest.mark.parametrize("typed", ["A", "a", " a "])
def test_ke_hoach_nhap_tep_viet_khac(api, typed):
    """Kế hoạch gõ 'a' vẫn khớp báo cáo lớp A: tính được trễ hạn và hiện đúng trạng thái."""
    row = ("Loại báo cáo", "CC-A", "Chuyên cần", "2026-10-01", "", "CC", "Giáo viên", typed, "2026-10", "2026-10-13")
    load(api, "catalog", CATALOG, [row])
    plan = api.row("SELECT * FROM DANH_MUC WHERE ma='CC-A'")
    assert plan["pham_vi"] == "A"
    api.ok("bgh", "02", "catalog_submit", {"id": plan["id"]})
    api.ok("bgh", "02", "catalog_approve", {"id": plan["id"]})
    api.at(WED)
    key = report(api, "gv", step=1, pham_vi="a")
    assert api.get("PHIEN_BAN_BAO_CAO", key)["tre_han"] == 1
    assert next(r for r in api.panel("bgh", "14", "report_plan") if r["id"] == plan["id"])["trang_thai"] == "Đã gửi"


def test_ke_hoach_pham_vi_la_giu_nguyen(api):
    row = ("Loại báo cáo", "CC-X", "x", "2026-10-01", "", "CC", "Giáo viên", "Khối Lá", "2026-10", "2026-11-05")
    assert not preview(api, "catalog", CATALOG, [row])["errors"]
    load(api, "catalog", CATALOG, [row])
    assert api.value("SELECT pham_vi FROM DANH_MUC WHERE ma='CC-X'") == "Khối Lá"
