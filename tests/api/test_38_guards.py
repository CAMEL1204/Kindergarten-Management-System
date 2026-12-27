"""Hồi quy quanh L23, L24, L29, L31: bốn chỗ thiếu phép kiểm nên dữ liệu sai được ghi.

Ca tái hiện gốc: test_28 `test_lop_chi_duyet_mot_lan`, test_25 `test_hai_don_lien_nhau_qua_5_ngay`,
test_23 `test_de_nghi_ngay_sinh_tuong_lai`, test_24 `test_chuyen_lop_khi_khong_thuoc_lop_nao` và `test_chuyen_vao_chinh_lop_dang_hoc`.
Lịch tháng 10/2026: 19 và 26 là thứ hai, 23 và 30 là thứ sáu.
"""
import unicodedata

import pytest

from cases import APPROVE, DAY, REJECT, child, children_of, group, move, new_class, new_entry, new_intake, new_opening, staff
from test_24_placement import approve_opening, in_class

PENDING_NUMBERS = ["Chưa duyệt", " Chưa duyệt ", "chưa duyệt", "CHƯA DUYỆT", "Chưa  duyệt", unicodedata.normalize("NFD", "Chưa duyệt")]


# ---------------------------------------------------------------- L23: số quyết định của lớp
@pytest.mark.parametrize("number", PENDING_NUMBERS, ids=ascii)
def test_so_quyet_dinh_trung_ten_trang_thai(api, number):
    """Số quyết định viết như trạng thái chờ thì bị chặn; lớp vẫn chờ và duyệt được bằng số thật, đúng một lần."""
    term = new_class(api)["term"]
    api.refused(400, "bgh", "02", "class_approve", {"id": term, "quyet_dinh": number}, field="quyet_dinh")
    assert api.get("HIEU_LUC_LOP", term)["trang_thai"] == "Ngừng"
    api.ok("bgh", "02", "class_approve", {"id": term, "quyet_dinh": "QĐ-1"})
    api.refused(409, "bgh", "02", "class_approve", {"id": term, "quyet_dinh": "QĐ-2"})
    api.refused(409, "bgh", "02", "class_cancel", {"id": term})
    assert api.get("HIEU_LUC_LOP", term)["quyet_dinh"] == "QĐ-1"


@pytest.mark.parametrize("number", ["1", "Chưa duyệt 01", "QĐ-Chưa duyệt", "Đã duyệt", "Chua duyet"])
def test_so_quyet_dinh_khac_van_nhan(api, number):
    term = new_class(api)["term"]
    api.ok("bgh", "02", "class_approve", {"id": term, "quyet_dinh": number})
    api.refused(409, "bgh", "02", "class_approve", {"id": term, "quyet_dinh": "QĐ-2"})


def test_ky_chi_tieu_moi_cung_luat(api):
    term = api.ok("vp", "02", "class_revise", {"lop": 1, "chi_tieu": 24, "tu_ngay": "2026-11-02"})["id"]
    api.refused(400, "bgh", "02", "class_approve", {"id": term, "quyet_dinh": "Chưa duyệt"}, field="quyet_dinh")
    assert api.get("HIEU_LUC_LOP", 1)["den_ngay"] is None


@pytest.mark.parametrize("number", PENDING_NUMBERS, ids=ascii)
def test_mo_lop_cung_luat(api, number):
    made = new_opening(api, submit=True)
    api.refused(400, "bgh", "05", "opening_decide", {"id": made["id"], "quyet_dinh": APPROVE, "so_quyet_dinh": number},
                field="so_quyet_dinh")
    approve_opening(api, made)
    assert api.get("MO_LOP", made["id"])["luc_kich_hoat"]


# ---------------------------------------------------------------- L24: các đơn nghỉ nối tiếp
def leave(api, start, end, role="gv"):
    return api.do(role, "07", "leave", {"tu_ngay": f"2026-10-{start}", "den_ngay": f"2026-10-{end}", "ly_do": "x"})


def file_leaves(api, spans, decision=APPROVE, role="gv"):
    for start, end in spans:
        reply = leave(api, start, end, role)
        assert reply.status == 200, reply
        if decision:
            api.ok("bgh", "07", "leave_decide", {"id": reply.json["id"], "quyet_dinh": decision})


def check_leave(api, new, status, role="gv"):
    before = api.count("DON_NGHI")
    reply = leave(api, *new, role)
    assert reply.status == status, reply
    assert api.count("DON_NGHI") == before + (status == 200)
    if status == 409:
        assert "tạm nghỉ" in reply.error.lower() and "6 ngày" in reply.error, reply


CHAINS = [
    # nối sau, qua cuối tuần
    ([(19, 23)], (26, 26), 409), ([(20, 23)], (26, 26), 200), ([(20, 23)], (26, 27), 409), ([(23, 23)], (26, 29), 200),
    ([(23, 23)], (26, 30), 409),
    # nối sau trong tuần
    ([(19, 21)], (22, 23), 200), ([(19, 20)], (21, 26), 409),
    # có một ngày làm việc xen giữa thì không liên tục
    ([(19, 23)], (27, 30), 200), ([(19, 22)], (26, 30), 200), ([(19, 21)], (23, 28), 200),
    # nối trước
    ([(26, 30)], (23, 23), 409), ([(26, 29)], (23, 23), 200), ([(26, 29)], (22, 23), 409), ([(27, 30)], (22, 23), 200),
    # lấp vào giữa hai đơn
    ([(19, 20), (22, 23)], (21, 21), 200), ([(19, 20), (22, 26)], (21, 21), 409),
    # chuỗi ba đơn, mỗi cặp liền nhau đều chưa quá 5 ngày
    ([(19, 20), (21, 23)], (26, 26), 409), ([(20, 21), (22, 23)], (26, 26), 200), ([(26, 27), (28, 30)], (23, 23), 409),
    # đơn chứa sẵn ngày cuối tuần
    ([(23, 25)], (26, 29), 200), ([(23, 25)], (26, 30), 409), ([(19, 25)], (26, 26), 409),
]


@pytest.mark.parametrize("decision", [APPROVE, None], ids=["đã_duyệt", "chờ_duyệt"])
@pytest.mark.parametrize("spans, new, status", CHAINS)
def test_cac_don_noi_tiep(api, spans, new, status, decision):
    """QT-PC-06, QT-NS-03: cộng các đơn liền nhau; đúng 5 ngày làm việc được, 6 ngày bị chặn."""
    file_leaves(api, spans, decision)
    check_leave(api, new, status)


def test_don_bi_tu_choi_khong_tinh(api):
    file_leaves(api, [(19, 23)], REJECT)
    check_leave(api, (26, 30), 200)


def test_don_cua_nguoi_khac_khong_tinh(api):
    file_leaves(api, [(19, 22)], role="gv2")
    check_leave(api, (23, 28), 200)


@pytest.mark.parametrize("end, status", [(22, 200), (23, 409)])
def test_noi_voi_don_co_san_tuan_truoc(api, end, status):
    """Dữ liệu mẫu: GV03 đã nghỉ thứ sáu 16/10."""
    check_leave(api, (19, end), status, role="gv2")


@pytest.mark.parametrize("steps, spans, new, status", [
    (2, [(19, 23)], (27, 27), 409), (2, [(19, 22)], (27, 27), 200), (2, [(27, 30)], (22, 23), 409), (2, [(27, 30)], (23, 23), 200),
    (1, [(19, 23)], (27, 27), 200), (0, [(19, 23)], (27, 27), 200)])
def test_noi_qua_ngay_nghi_cua_truong(api, steps, spans, new, status):
    """Thứ hai 26/10 là ngày nghỉ của trường: chỉ lịch nghỉ đã duyệt mới nối hai đơn."""
    api.execute("DELETE FROM NGAY_LOP WHERE ngay_hoc>='2026-10-26'")
    new_entry(api, "Lịch nghỉ", "NGHI-26", "Nghỉ trường", "2026-10-26", "2026-10-26", steps=steps)
    file_leaves(api, spans)
    check_leave(api, new, status)


def test_noi_qua_nam_moi(api):
    body = {"tu_ngay": "2026-12-28", "den_ngay": "2027-01-01", "ly_do": "x"}
    api.ok("gv", "07", "leave", body)
    api.refused(409, "gv", "07", "leave", {**body, "tu_ngay": "2027-01-04", "den_ngay": "2027-01-04"}, text="tạm nghỉ")
    api.ok("gv", "07", "leave", {**body, "tu_ngay": "2027-01-05", "den_ngay": "2027-01-05"})


def old_leaves(api, *statuses):
    """Hai đơn liền nhau 19-23 và 26-30/10 gửi từ trước khi có phép kiểm."""
    return [api.insert("DON_NGHI", nhanSu=staff(api, "GV01"), tu_ngay=start, den_ngay=end, ly_do="cũ", quyet_dinh=status)
            for (start, end), status in zip((("2026-10-19", "2026-10-24"), ("2026-10-26", "2026-10-31")), statuses)]


@pytest.mark.parametrize("index", [0, 1])
def test_duyet_kiem_lai_don_cu(api, index):
    """Đơn cũ còn chờ: duyệt được một trong hai, đơn còn lại bị chặn duyệt nhưng vẫn từ chối được."""
    keys = old_leaves(api, "Chờ duyệt", "Chờ duyệt")
    first, second = keys[index], keys[1 - index]
    api.ok("bgh", "07", "leave_decide", {"id": first, "quyet_dinh": APPROVE})
    api.refused(409, "bgh", "07", "leave_decide", {"id": second, "quyet_dinh": APPROVE}, text="tạm nghỉ")
    api.ok("bgh", "07", "leave_decide", {"id": second, "quyet_dinh": REJECT})


# ---------------------------------------------------------------- L29: đề nghị sửa ngày sinh
def birthdate_body(api, day):
    return {"tre": child(api), "ngay_sinh": day, "can_cu": "Giấy khai sinh"}


@pytest.mark.parametrize("today, day, status", [
    (DAY, "2026-10-11", 200), (DAY, DAY, 200), (DAY, "2026-10-13", 400), ("2026-10-13", "2026-10-13", 200),
    ("2026-10-13", "2026-10-14", 400), (DAY, "2027-10-12", 400), (DAY, "9999-12-31", 400)])
def test_ngay_sinh_de_nghi_so_voi_hom_nay(api, today, day, status):
    api.at(today)
    if status == 200:
        api.ok("vp", "04", "birthdate_request", birthdate_body(api, day))
    else:
        api.refused(status, "vp", "04", "birthdate_request", birthdate_body(api, day), field="ngay_sinh")


def test_duyet_kiem_lai_ngay_sinh_cu(api):
    """Đề nghị ngày tương lai gửi từ trước khi có phép kiểm: không duyệt được, từ chối được."""
    keys = [api.ok("vp", "04", "birthdate_request", birthdate_body(api, "2022-07-18"))["id"] for _ in range(2)]
    tre = child(api)
    old = api.get("TRE", tre)["ngay_sinh"]
    api.execute("UPDATE LICH_SU_HO_SO SET gia_tri_de_nghi='2026-10-13'")
    api.refused(409, "bgh", "04", "birthdate_decide", {"id": keys[0], "quyet_dinh": APPROVE})
    api.ok("bgh", "04", "birthdate_decide", {"id": keys[0], "quyet_dinh": REJECT, "ly_do": "Sai ngày"})
    assert api.get("TRE", tre)["ngay_sinh"] == old
    api.at("2026-10-13")
    api.ok("bgh", "04", "birthdate_decide", {"id": keys[1], "quyet_dinh": APPROVE})


# ---------------------------------------------------------------- L31: chuyển lớp cần lớp nguồn khác lớp đích
def transfer(api, tre, start, to="B"):
    return {"tre": tre, "loai": "Chuyển lớp", "tu_ngay": start, "lop": group(api, to), "ly_do": "x"}


@pytest.mark.parametrize("kind", ["Thôi học", "Bảo lưu"])
@pytest.mark.parametrize("start", ["2026-10-14", "2026-10-15", "2026-10-19", "2027-05-03"])
def test_khong_con_lop_nguon(api, kind, start):
    """UC-12: trẻ Bảo lưu hoặc Thôi học không thuộc lớp nguồn từ đúng ngày hiệu lực trở đi."""
    tre = child(api)
    move(api, tre, kind, "2026-10-14")
    api.refused(409, "vp", "05", "placement", transfer(api, tre, start), field="lop")


@pytest.mark.parametrize("kind", ["Thôi học", "Bảo lưu"])
def test_chuyen_truoc_ngay_roi_lop(api, kind):
    tre = child(api)
    move(api, tre, kind, "2026-10-14")
    move(api, tre, "Chuyển lớp", "2026-10-13", to="B")
    assert [in_class(api, tre, day) for day in ("2026-10-12", "2026-10-13", "2026-10-14")] == [["A"], ["B"], []]


def test_nghi_dai_ngay_van_chuyen_duoc(api):
    tre = child(api)
    move(api, tre, "Nghỉ dài ngày", "2026-10-14", end="2026-10-30")
    move(api, tre, "Chuyển lớp", "2026-10-19", to="B")
    assert in_class(api, tre, "2026-10-19") == ["B"]


def test_chuyen_sau_khi_quay_lai(api):
    tre = child(api)
    move(api, tre, "Bảo lưu", "2026-10-14")
    move(api, tre, "Quay lại", "2026-10-21", to="A")
    api.refused(409, "vp", "05", "placement", transfer(api, tre, "2026-10-20"), field="lop")
    move(api, tre, "Chuyển lớp", "2026-10-22", to="B")
    assert [in_class(api, tre, day) for day in ("2026-10-20", "2026-10-21", "2026-10-22")] == [[], ["A"], ["B"]]


def test_tre_chua_xep_lop_lan_nao(api):
    tre = new_intake(api, approve=True)["tre"]
    api.refused(409, "vp", "05", "placement", transfer(api, tre, "2026-10-19"), field="lop")


def test_lop_dich_la_lop_dang_hoc(api):
    tre = child(api)
    api.refused(409, "vp", "05", "placement", transfer(api, tre, "2026-10-19", "A"), field="lop")
    move(api, tre, "Chuyển lớp", "2026-10-19", to="B")
    api.refused(409, "vp", "05", "placement", transfer(api, tre, "2026-10-20", "B"), field="lop")
    move(api, tre, "Chuyển lớp", "2026-10-20", to="A")
    assert [in_class(api, tre, day) for day in ("2026-10-18", "2026-10-19", "2026-10-20")] == [["A"], ["B"], ["A"]]


@pytest.mark.parametrize("start, status", [("2026-10-16", 200), ("2026-10-19", 409), ("2026-10-20", 409)])
def test_xep_lop_co_ngay_cuoi(api, start, status):
    """Dòng xếp lớp nguồn hết hiệu lực từ 19/10: chuyển từ đúng ngày đó thì không còn lớp nguồn."""
    tre = child(api)
    api.execute("UPDATE LICH_SU_XEP_LOP SET den_ngay='2026-10-19' WHERE tre=? AND den_ngay IS NULL", tre)
    assert api.do("vp", "05", "placement", transfer(api, tre, start)).status == status


@pytest.mark.parametrize("kind", ["Thôi học", "Bảo lưu"])
def test_duyet_kiem_lai_lop_nguon(api, kind):
    """Lúc trình còn học, lúc duyệt đã rời lớp: không ghi, vẫn từ chối được."""
    tre = child(api)
    key = move(api, tre, "Chuyển lớp", "2026-10-19", to="B", approve=False)
    move(api, tre, kind, "2026-10-14")
    api.refused(409, "bgh", "05", "placement_decide", {"id": key, "quyet_dinh": APPROVE})
    assert in_class(api, tre, "2026-10-19") == []
    api.ok("bgh", "05", "placement_decide", {"id": key, "quyet_dinh": REJECT})


def test_duyet_kiem_lai_lop_dich(api):
    tre = child(api)
    first, second = (move(api, tre, "Chuyển lớp", day, to="B", approve=False) for day in ("2026-10-19", "2026-10-21"))
    api.ok("bgh", "05", "placement_decide", {"id": first, "quyet_dinh": APPROVE})
    api.refused(409, "bgh", "05", "placement_decide", {"id": second, "quyet_dinh": APPROVE})
    assert in_class(api, tre, "2026-10-22") == ["B"]


def test_mo_lop_khi_lop_nguon_het_dung_ngay_hieu_luc(api):
    """Xếp lớp năm cũ kết thúc đúng ngày lớp mới bắt đầu: chuyển tiếp vẫn vận hành được."""
    pupils = children_of(api, "C", "2027-08-01")
    api.execute("UPDATE LICH_SU_XEP_LOP SET den_ngay='2027-08-02' WHERE lop=? AND den_ngay IS NULL", group(api, "C"))
    approve_opening(api, new_opening(api, submit=True))
    assert children_of(api, "A-5T", "2027-08-02") == pupils


def test_mo_lop_dong_chuyen_lop(api):
    """Dòng Chuyển lớp trong hồ sơ mở lớp: về chính lớp nguồn bị chặn ngay khi sửa dòng, sang lớp khác thì được."""
    made = new_opening(api)
    line = api.rows("SELECT * FROM DONG_MO_LOP WHERE moLop=? ORDER BY id", made["id"])[0]
    body = {"id": line["id"], "xu_ly": "Chuyển lớp", "ghi_chu": "Gia đình đề nghị"}
    api.refused(409, "vp", "05", "opening_line", {**body, "lopDich": group(api, "C")}, field="lopDich")
    api.ok("vp", "05", "opening_line", {**body, "lopDich": group(api, "B")})
    made.update(api.ok("vp", "05", "opening_submit", {"id": made["id"]}))
    approve_opening(api, made)
    assert in_class(api, line["tre"], "2027-08-02") == ["B"]


def test_mo_lop_dong_cu_ve_lop_nguon(api):
    """Dòng cũ đã trỏ về lớp nguồn: báo đúng trẻ lúc trình, không để đến lúc vận hành mới lỗi."""
    made = new_opening(api)
    line = api.rows("SELECT * FROM DONG_MO_LOP WHERE moLop=? ORDER BY id", made["id"])[0]
    api.execute("UPDATE DONG_MO_LOP SET xu_ly='Chuyển lớp',lopDich=?,ghi_chu='x' WHERE id=?", group(api, "C"), line["id"])
    api.refused(409, "vp", "05", "opening_submit", {"id": made["id"]}, text=api.get("TRE", line["tre"])["ma"])
