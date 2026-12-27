"""Báo cáo CONGNO: phải thu, đã thu, còn nợ, quá hạn của một kỳ thu (UC-10, UAT BC11, YC-HP-04).

Đáp số tính từ bảng phải thu vừa lập trong từng ca, không lấy lại công thức của mã nguồn.
"""
import pytest

from cases import APPROVE, NOV, OCT, bill, charges, child, children_of, move, new_period, receive, report, voucher

PARTS = ("Phải thu", "Đã thu và cấn trừ", "Quá hạn cuối kỳ")
MONTH = {OCT: "2026-10", NOV: "2026-11"}


def total(api, key):
    return sum(row["so_tien"] for row in charges(api, key).values())


def numbers(api, version):
    """(còn nợ, phải thu, đã thu và cấn trừ, quá hạn) đã chụp của một phiên."""
    saved = {row["chi_tieu"]: row["gia_tri"] for row in api.rows("SELECT chi_tieu,gia_tri FROM ANH_CHUP WHERE phien=?", version)}
    assert set(saved) == {"CONGNO", *PARTS}
    return tuple(saved[name] for name in ("CONGNO", *PARTS))


def debt(api, step=1, period="2026-10", **changes):
    return report(api, "kt", step, loai="CONGNO", ky=period, **changes)


def event(code):
    return {"hinh_thuc": "Đột xuất", "ma_su_viec": code, "su_viec": "Đối chiếu"}


def state(api, version):
    return next(row["trang_thai"] for row in api.panel("bgh", "14", "inbox") if row["id"] == version)


@pytest.fixture
def base(api):
    """Số liệu tháng 10 có sẵn trong dữ liệu mẫu, để ca sau chỉ so phần tăng thêm."""
    return numbers(api, debt(api, **event("NEN")))


def grown(base, *added):
    return tuple(old + new for old, new in zip(base, added))


# ---------------------------------------------------------------- giá trị
def test_ky_khong_co_bang_thu_bang_khong(api):
    assert numbers(api, debt(api, period="2026-07")) == (0, 0, 0, 0)


@pytest.mark.parametrize("step, counted", [(0, False), (1, False), (2, False), (3, True)])
def test_chi_tinh_bang_da_phat_hanh(api, base, step, counted):
    owed = total(api, bill(api, child(api), step=step))
    assert numbers(api, debt(api)) == grown(base, *((owed, owed, 0, owed) if counted else (0, 0, 0, 0)))


@pytest.mark.parametrize("left", [None, 1, 0])
def test_bien_con_no(api, base, left):
    """Chưa thu, thu thiếu một đồng, thu đủ."""
    tre = child(api)
    owed = total(api, bill(api, tre, step=3))
    paid = 0 if left is None else owed - left
    if paid:
        receive(api, tre, paid)
    assert numbers(api, debt(api)) == grown(base, owed - paid, owed, paid, owed - paid)


def test_thu_thua_khong_lam_no_am(api, base):
    tre = child(api)
    owed = total(api, bill(api, tre, step=3))
    receive(api, tre, owed + 1)
    assert numbers(api, debt(api)) == grown(base, 0, owed, owed, 0)


@pytest.mark.parametrize("due, overdue", [("2026-12-30", True), ("2026-12-31", False), ("2027-01-01", False)])
def test_bien_qua_han_tai_ngay_cuoi_ky(api, due, overdue):
    """Hết ngày hạn nộp mới là quá hạn: hạn đúng ngày cuối kỳ thì chưa."""
    period = new_period(api, due=due)
    owed = total(api, bill(api, child(api), period, step=3))
    assert numbers(api, debt(api, period="2026-12")) == (owed, owed, 0, owed if overdue else 0)


def test_khong_lan_sang_ky_thu_khac(api, base):
    bill(api, child(api), NOV, step=3)
    assert numbers(api, debt(api)) == base


def test_dieu_chinh_tang_giam_doi_phai_thu(api, base):
    tre = child(api)
    key = bill(api, tre, step=3)
    owed, charge = total(api, key), charges(api, key)["Học phí"]["id"]
    voucher(api, tre, "Điều chỉnh khoản", 200_000, khoanGoc=charge, chieu_dieu_chinh="Giảm")
    voucher(api, tre, "Điều chỉnh khoản", 50_000, khoanGoc=charge, chieu_dieu_chinh="Tăng")
    voucher(api, tre, "Điều chỉnh khoản", 70_000, approve=False, khoanGoc=charge, chieu_dieu_chinh="Tăng")  # Chờ duyệt.
    now = owed - 150_000
    assert numbers(api, debt(api)) == grown(base, now, now, 0, now)


# ---------------------------------------------------------------- phạm vi
def test_tong_cac_lop_bang_toan_truong(api):
    for code in ("A", "B"):
        bill(api, children_of(api, code, "2026-10-14")[-1], step=3)
    whole = numbers(api, debt(api))
    each = [numbers(api, debt(api, pham_vi=code)) for code in ("A", "B", "C")]
    assert tuple(map(sum, zip(*each))) == whole and whole[0] > 0


def test_tre_chuyen_lop_chi_tinh_o_lop_cuoi_ky(api):
    tre = child(api)
    before = {code: numbers(api, debt(api, pham_vi=code, **event("T"))) for code in ("A", "B")}
    owed = total(api, bill(api, tre, step=3))
    move(api, tre, "Chuyển lớp", "2026-10-26", to="B")
    assert numbers(api, debt(api, pham_vi="A")) == before["A"]
    assert numbers(api, debt(api, pham_vi="B")) == grown(before["B"], owed, owed, 0, owed)


def test_tre_thoi_hoc_con_no_van_thuoc_lop_cu(api):
    """Thôi học giữa kỳ không xóa nợ: khoản nợ vẫn nằm ở lớp cuối cùng trẻ học trong kỳ."""
    tre = child(api)
    before = numbers(api, debt(api, pham_vi="A", **event("T")))
    owed = total(api, bill(api, tre, step=3))
    move(api, tre, "Thôi học", "2026-10-26")
    assert numbers(api, debt(api, pham_vi="A")) == grown(before, owed, owed, 0, owed)


# ---------------------------------------------------------------- nguồn đổi (QT-BC-04)
def test_duyet_xong_khong_doi_thi_van_da_duyet(api):
    bill(api, child(api), step=3)
    version = debt(api, step=2)
    api.at("2026-10-20", "08:00")
    assert state(api, version) == "Đã duyệt"


@pytest.mark.parametrize("change", ["thu tiền", "phát hành thêm bảng", "điều chỉnh khoản", "dời hạn nộp"])
def test_nguon_doi_thi_can_cap_nhat(api, change):
    first, second = children_of(api, "A", "2026-10-14")[-2:]
    key = bill(api, first, step=3)
    waiting = bill(api, second, step=2)
    version = debt(api, step=2)
    if change == "thu tiền":
        receive(api, first, 1)
    elif change == "phát hành thêm bảng":
        api.ok("kt", "12", "bill_publish", {"id": waiting})
    elif change == "điều chỉnh khoản":
        voucher(api, first, "Điều chỉnh khoản", 1000, khoanGoc=charges(api, key)["Học phí"]["id"], chieu_dieu_chinh="Giảm")
    else:
        period = api.get("KY_THU", OCT)
        api.ok("kt", "12", "period_edit", {"id": OCT, "ma": period["ma"], "tu_ngay": "2026-10-01", "den_ngay": "2026-10-31",
                                           "han_nop": "2026-10-31"})
    assert state(api, version) == "Cần cập nhật"
    assert api.value("SELECT trang_thai FROM PHIEN_BAN_BAO_CAO WHERE id=?", version) == "Cần cập nhật"  # Đã ghi, không chỉ hiện.


@pytest.mark.parametrize("way", ["cấn trừ dư có", "sửa biên lai"])
def test_doi_so_da_thu_sau_khi_duyet(api, base, way):
    """Nợ mới 1.000 đồng cấn từ số dư thì hết nợ; biên lai sửa giảm 1.000 đồng thì nợ lại 1.000 đồng."""
    tre = child(api)
    key = bill(api, tre, step=3)
    owed, charge = total(api, key), charges(api, key)["Học phí"]["id"]
    credit = way == "cấn trừ dư có"
    receipt = receive(api, tre, owed + 1000 if credit else owed)["id"]
    if credit:
        voucher(api, tre, "Điều chỉnh khoản", 1000, khoanGoc=charge, chieu_dieu_chinh="Tăng")
    version = debt(api, step=2)
    assert numbers(api, version)[0] == base[0] + (1000 if credit else 0)
    if credit:
        api.ok("kt", "13", "credit", {"soDu": api.value("SELECT id FROM SO_DU_CO WHERE phieuNguon=?", receipt),
                                      "khoanDich": charge, "so_tien": 1000})
    else:
        voucher(api, tre, "Sửa biên lai", 1000, phieuGoc=receipt, chieu_dieu_chinh="Giảm")
    assert state(api, version) == "Cần cập nhật"
    row = next(r for r in api.panel("bgh", "14", "snapshots") if r["phien"] == version and r["chi_tieu"] == "CONGNO")
    assert row["gia_tri_hien_tai"] == base[0] + (0 if credit else 1000)


def test_hai_thay_doi_bu_nhau_truoc_khi_duyet_van_bi_phat_hien(api):
    """Một trẻ nộp 1.000 đồng, trẻ khác tăng 1.000 đồng: tổng nợ như cũ nhưng số từng trẻ đã khác lúc gửi."""
    first, second = children_of(api, "A", "2026-10-14")[-2:]
    bill(api, first, step=3)
    charge = charges(api, bill(api, second, step=3))["Học phí"]["id"]
    version = debt(api)
    receive(api, first, 1000)
    voucher(api, second, "Điều chỉnh khoản", 1000, khoanGoc=charge, chieu_dieu_chinh="Tăng")
    api.ok("bgh", "14", "report_decide", {"id": version, "quyet_dinh": APPROVE})
    row = next(r for r in api.panel("bgh", "14", "snapshots") if r["phien"] == version and r["chi_tieu"] == "CONGNO")
    assert row["gia_tri_cu"] == row["gia_tri_hien_tai"] and len(row["doi_phien"]) == 2
    assert state(api, version) == "Cần cập nhật"


# ---------------------------------------------------------------- dòng để ghi chú, danh mục
def test_moi_tre_con_no_mot_dong(api):
    paid, owing = children_of(api, "A", "2026-10-14")[-2:]
    receive(api, paid, total(api, bill(api, paid, step=3)))
    owed = total(api, bill(api, owing, step=3))
    version = debt(api, step=0)
    lines = {row["ma_dong"]: row for row in api.panel("kt", "14", "report_lines") if row["phien"] == version}
    codes = {tre: api.value("SELECT ma FROM TRE WHERE id=?", tre) for tre in (paid, owing)}
    assert codes[paid] not in lines
    assert (lines[codes[owing]]["gia_tri"], lines[codes[owing]]["don_vi"]) == (owed, "Còn nợ (đồng)")
    api.ok("kt", "14", "report_edit", {"id": version, "ghi_chu_dong": [{"dong": codes[owing], "ghi_chu": "Hẹn nộp cuối tháng"}]})
    api.refused(409, "kt", "14", "report_edit", {"id": version, "ghi_chu_dong": [{"dong": codes[paid], "ghi_chu": "x"}]})


def test_ke_toan_co_hai_bao_cao_dinh_ky_cung_ky(api):
    """QT-BC-06 tính theo từng chỉ tiêu: THU và CONGNO cùng kỳ không chặn nhau, CONGNO lần hai thì bị chặn."""
    report(api, "kt")
    debt(api, step=0)
    api.refused(409, "kt", "14", "report", {"loai": "CONGNO", "hinh_thuc": "Định kỳ", "ky": "2026-10", "pham_vi": "Toàn trường"})


def test_nguoi_lap_khong_tu_duyet(api):
    version = debt(api)
    for role in ("kt", "vp", "gv", "bep"):
        api.refused(403, role, "14", "report_decide", {"id": version, "quyet_dinh": APPROVE})
