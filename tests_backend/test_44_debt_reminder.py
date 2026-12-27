"""NV06 – Danh sách nợ quá hạn và lịch sử nhắc nợ (F1.6.5, YC-HP-04, UC-07 luồng con theo dõi công nợ).

Quy ước lấy từ tài liệu: hạn nộp tháng 10 là 10/10/2026, nộp trong ngày hạn vẫn đúng hạn. Còn nợ ở lại bảng của
chính kỳ đó (QT-HP-04), nên danh sách gồm mọi kỳ thu.
"""
import pytest

from cases import NOV, bill, charges, child, move, overdue_bill, receive, voucher
from test_31_cross import exported

HP, TA = 3_700_000, 30_000
OCTOBER = HP + 22 * TA
BODY = {"kenh": "Điện thoại", "noi_dung": "Đã gọi, phụ huynh hẹn nộp ngày 15/10"}


def overdue(api, key, role="kt"):
    return next((row for row in api.panel(role, "13", "overdue") if row["id"] == key), None)


def remind(api, key, **changes):
    return api.do("kt", "13", "debt_reminder", {"bang": key, **BODY, **changes})


def reminders(api, key):
    return [row for row in api.panel("kt", "13", "reminders") if row["bang"] == key]


# ---------------------------------------------------------------- hạn nộp
@pytest.mark.parametrize("day, hour, late", [
    ("2026-10-12", "16:15", 2), ("2026-10-11", "00:00", 1), ("2026-10-10", "23:59", None), ("2026-10-10", "00:00", None),
    ("2026-10-09", "12:00", None), ("2026-11-01", "08:00", 22), ("2027-01-01", "08:00", 83)])
def test_qua_han_tinh_tu_ngay_sau_han_nop(api, day, hour, late):
    api.at("2026-10-01", "08:00")
    key = bill(api, child(api), step=3)
    api.at(day, hour)
    row = overdue(api, key)
    assert (row["so_ngay_qua_han"] if row else None) == late
    assert remind(api, key).status == (200 if late else 409)
    assert len(reminders(api, key)) == (1 if late else 0)


# ---------------------------------------------------------------- số còn nợ
@pytest.mark.parametrize("left", [OCTOBER, OCTOBER - 1, 1_000_000, 1, 0])
def test_so_con_no_theo_tien_da_thu(api, left):
    tre = child(api)
    key = overdue_bill(api, tre)
    if left < OCTOBER:
        receive(api, tre, OCTOBER - left)
    row = overdue(api, key)
    if left == 0:
        assert row is None and remind(api, key).status == 409
        return
    assert (row["phai_thu"], row["da_thu"], row["con_no"]) == (OCTOBER, OCTOBER - left, left)
    assert remind(api, key).status == 200
    assert reminders(api, key)[0]["so_con_no"] == left


def test_no_da_can_tru_het_khong_con_trong_danh_sach(api):
    """QT-HP-07: dư có tự trừ khi phát hành, nên bảng trả đủ bằng dư không phải nhắc."""
    tre = child(api)
    receive(api, tre, OCTOBER)
    key = overdue_bill(api, tre)
    assert overdue(api, key) is None
    assert remind(api, key).status == 409


def test_chung_tu_giam_het_no_thi_thoi_nhac(api):
    tre = child(api)
    key = overdue_bill(api, tre)
    for line in charges(api, key).values():
        voucher(api, tre, "Điều chỉnh khoản", line["so_tien"], khoanGoc=line["id"], chieu_dieu_chinh="Giảm")
    assert overdue(api, key) is None
    assert remind(api, key).status == 409


@pytest.mark.parametrize("step", [0, 1, 2])
def test_bang_chua_phat_hanh_khong_phai_no(api, step):
    key = bill(api, child(api), step=step)
    assert overdue(api, key) is None
    before = api.snapshot()
    assert remind(api, key).status == 409
    assert api.snapshot() == before


def test_danh_sach_gom_moi_ky_ky_cu_truoc(api):
    tre = child(api)
    api.at("2026-10-01", "08:00")
    old = bill(api, tre, step=3)
    api.at("2026-11-02", "08:00")
    new = bill(api, tre, NOV, step=3)
    due = api.value("SELECT han_nop FROM KY_THU WHERE id=?", NOV)
    api.at(due, "08:00")
    assert [row["id"] for row in api.panel("kt", "13", "overdue") if row["id"] in (old, new)] == [old]
    api.at("2026-11-30", "08:00")
    assert [row["id"] for row in api.panel("kt", "13", "overdue") if row["id"] in (old, new)] == [old, new]


# ---------------------------------------------------------------- trẻ thôi học
def test_tre_thoi_hoc_con_no_van_phai_nhac(api):
    """Còn nợ ở lại bảng đã phát hành. Trẻ không còn lớp vẫn nằm trong danh sách, cột lớp để trống."""
    tre = child(api)
    key = overdue_bill(api, tre)
    assert overdue(api, key)["lop"] == "A"
    move(api, tre, "Thôi học", "2026-10-14", approve=True)
    api.at("2026-10-14", "08:00")
    row = overdue(api, key)
    assert row["lop"] is None and row["con_no"] == OCTOBER
    assert remind(api, key).status == 200


# ---------------------------------------------------------------- lịch sử
def test_moi_lan_nhac_la_mot_dong_giu_so_no_luc_do(api):
    tre = child(api)
    key = overdue_bill(api, tre)
    row = overdue(api, key)
    assert (row["trang_thai"], row["so_lan_nhac"], row["lan_nhac_gan_nhat"]) == ("Chưa nhắc", 0, None)
    assert remind(api, key).status == 200
    receive(api, tre, 1_000_000)
    api.at("2026-10-14", "09:30")
    assert remind(api, key, kenh="Tin nhắn", noi_dung="Nhắc lần hai").status == 200
    row = overdue(api, key)
    assert (row["trang_thai"], row["so_lan_nhac"], row["lan_nhac_gan_nhat"][:16]) == ("Đã nhắc", 2, "2026-10-14 09:30")
    assert [(r["kenh"], r["noi_dung"], r["so_con_no"], r["nguoi_nhac"]) for r in reminders(api, key)] == [
        ("Tin nhắn", "Nhắc lần hai", OCTOBER - 1_000_000, api.value(
            "SELECT n.ho_ten FROM TAI_KHOAN a JOIN NHAN_SU n ON n.id=a.nhanSu WHERE a.ten_dang_nhap='kt.minh'")),
        ("Điện thoại", BODY["noi_dung"], OCTOBER, reminders(api, key)[1]["nguoi_nhac"])]


def test_tra_het_no_van_giu_lich_su_nhac(api):
    tre = child(api)
    key = overdue_bill(api, tre)
    assert remind(api, key).status == 200
    receive(api, tre, OCTOBER)
    assert overdue(api, key) is None and len(reminders(api, key)) == 1


def test_nhac_no_khong_doi_cong_no(api):
    key = overdue_bill(api)
    tables = ("BANG_PHAI_THU", "KHOAN_PHAI_THU", "PHIEU_THU", "PHAN_BO_THANH_TOAN")
    before = [api.rows(f"SELECT * FROM {table}") for table in tables]
    assert remind(api, key).status == 200
    assert [api.rows(f"SELECT * FROM {table}") for table in tables] == before


def test_bang_khong_ton_tai(api):
    before = api.snapshot()
    assert remind(api, 999999).status == 404
    assert api.snapshot() == before


# ---------------------------------------------------------------- xem và xuất
@pytest.mark.parametrize("role", ["bgh", "deputy"])
def test_ban_giam_hieu_xem_khong_ghi(api, role):
    key = overdue_bill(api)
    assert overdue(api, key, role)["con_no"] == OCTOBER
    assert api.do(role, "13", "debt_reminder", {"bang": key, **BODY}).status == 403


def test_xuat_danh_sach_nhac_no(api):
    """YC-HP-04: danh sách xuất ra có đủ tên, lớp, kỳ, số còn nợ, số ngày quá hạn và liên hệ giám hộ chính."""
    tre = child(api)
    key = overdue_bill(api, tre)
    row = overdue(api, key)
    rows = exported(api, "kt", "13", "overdue", view="table", period="2026-11")  # Bộ chọn kỳ không cắt danh sách.
    values = next(line for line in rows if line["ma"] == row["ma"])
    assert values["ho ten"] == row["ho_ten"] and values["con no"] == str(OCTOBER) and values["so ngay qua han"] == "3"
    assert values["lop"] == "A" and values["ky"] == "2026-10"
    guardian = api.row("SELECT n.ho_ten,n.sdt FROM GIAM_HO g JOIN NGUOI_LIEN_HE n ON n.id=g.nguoi WHERE g.tre=? AND g.chinh=1", tre)
    assert values["giam ho chinh"] == guardian["ho_ten"] and guardian["sdt"].lstrip("0") in values["sdt"]


@pytest.mark.parametrize("status, listed", [("Chưa nhắc", True), ("Đã nhắc", False)])
def test_xuat_theo_trang_thai_nhac(api, status, listed):
    key = overdue_bill(api)
    code = overdue(api, key)["ma"]
    rows = exported(api, "kt", "13", "overdue", view="table", table_status=status)
    assert any(line["ma"] == code for line in rows) is listed
