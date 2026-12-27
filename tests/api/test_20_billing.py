"""NV06 – Bảng phải thu và đối soát tiền ăn (UC-06, QT-HP-01, 02, 03, 05, 06).

Kết quả mong đợi tính từ quy tắc trong tài liệu và lịch tháng thật, không gọi mã trong `src/`.
Biểu phí mẫu: học phí HP 3.700.000 đồng/tháng, tiền ăn TA 30.000 đồng/ngày.
"""
from datetime import date, timedelta

import pytest

from cases import (APPROVE, NOV, OCT, REJECT, absence, arrive, attendance_of, bill, charges, child, enroll, lock,
                    move, new_entry, new_period, new_waiver, receive)

HP, TA = 3_700_000, 30_000


def weekdays(start, end, holidays=()):
    """Số ngày thứ hai đến thứ sáu trong [start, end], trừ ngày nghỉ."""
    day, last, total = date.fromisoformat(start), date.fromisoformat(end), 0
    while day <= last:
        total += day.weekday() < 5 and str(day) not in holidays
        day += timedelta(days=1)
    return total


def thousand(value):
    """Làm tròn đến nghìn đồng, nửa nghìn làm tròn lên."""
    return int((value + 500) // 1000 * 1000)


def total(api, key):
    return api.value("SELECT coalesce(sum(so_tien),0) FROM KHOAN_PHAI_THU WHERE bang=?", key)


def tuition(api, key):
    return api.value("SELECT so_tien FROM KHOAN_PHAI_THU WHERE bang=? AND loai='Học phí'", key)


# ---------------------------------------------------------------- lập bảng
@pytest.mark.parametrize("period, days", [(OCT, 22), (NOV, 21)])
def test_tre_hoc_ca_ky(api, period, days):
    """QT-HP-02, 06: đủ học phí, tạm thu tiền ăn theo ngày có lịch học (tháng 10 có 22, tháng 11 có 21)."""
    key = bill(api, child(api), period)
    lines = charges(api, key)
    assert set(lines) == {"Học phí", "Tạm thu tiền ăn"}
    assert (lines["Học phí"]["so_luong"], lines["Học phí"]["don_gia"], lines["Học phí"]["so_tien"]) == (1, HP, HP)
    meal = lines["Tạm thu tiền ăn"]
    assert (meal["so_luong"], meal["don_gia"], meal["so_tien"]) == (days, TA, days * TA)
    row = api.get("BANG_PHAI_THU", key)
    assert (row["trang_thai"], row["luc_phat_hanh"], row["ky"]) == ("Nháp", None, period)
    assert all(line["kyGoc"] == period and line["bieuPhi"] for line in lines.values())


STARTS = ["2026-10-01", "2026-10-02", "2026-10-05", "2026-10-06", "2026-10-15", "2026-10-16", "2026-10-29", "2026-10-30"]


@pytest.mark.parametrize("start", STARTS)
def test_vao_hoc_giua_ky_tinh_theo_ty_le(api, start):
    """QT-HP-06: đơn giá tháng × ngày thuộc diện ÷ ngày học của kỳ, làm tròn nghìn đồng."""
    api.at(start, "07:00")
    tre = enroll(api, "A", start)
    lines = charges(api, bill(api, tre))
    days = weekdays(start, "2026-10-31")
    assert lines["Tạm thu tiền ăn"]["so_tien"] == days * TA
    assert lines["Học phí"]["so_tien"] == thousand(HP * days / 22)


@pytest.mark.parametrize("start", STARTS)
def test_vao_hoc_giua_ky_tien_an_chi_tinh_ngay_thuoc_dien(api, start):
    api.at(start, "07:00")
    meal = charges(api, bill(api, enroll(api, "A", start)))["Tạm thu tiền ăn"]
    days = weekdays(start, "2026-10-31")
    assert (meal["so_luong"], meal["so_tien"]) == (days, days * TA)


@pytest.mark.parametrize("kind", ["Thôi học", "Bảo lưu"])
@pytest.mark.parametrize("last", ["2026-10-12", "2026-10-16", "2026-10-19", "2026-10-30"])
def test_roi_lop_giua_ky_tinh_theo_ty_le(api, kind, last):
    """Biến động hiệu lực từ ngày sau `last`; ngày `last` là ngày học cuối."""
    tre = child(api)
    start = str(date.fromisoformat(last) + timedelta(days=1))
    move(api, tre, kind, start)
    lines = charges(api, bill(api, tre))
    days = weekdays("2026-10-01", last)
    assert lines["Tạm thu tiền ăn"]["so_luong"] == days
    assert lines["Học phí"]["so_tien"] == thousand(HP * days / 22)


@pytest.mark.parametrize("price, days, expected", [(2_500_000, 18, 2_250_000), (300_000, 18, 270_000)])
def test_vi_du_trong_tai_lieu(api, price, days, expected):
    """UC-06: kỳ 20 ngày học, trẻ thuộc diện 18 ngày. Dựng kỳ 02/2027 (20 ngày học), trẻ vào học 03/02."""
    old = api.value("SELECT id FROM DANH_MUC WHERE ma='HP'")
    api.ok("bgh", "02", "catalog_end", {"id": old, "den_ngay": "2027-02-01"})
    new_entry(api, "Biểu phí", "HP", str(price), "2027-02-01", role="kt", steps=2)
    period = new_period(api, "2027-02", "2027-02-01", "2027-02-28", "2027-02-10")
    assert weekdays("2027-02-01", "2027-02-28") == 20 and weekdays("2027-02-03", "2027-02-28") == days
    api.at("2027-02-03", "07:00")
    assert tuition(api, bill(api, enroll(api, "A", "2027-02-03"), period)) == expected


def test_nghi_dai_ngay_van_thu_du_hoc_phi(api):
    """QT-HP-06: nghỉ dài ngày vẫn thuộc lớp nên thu đủ khoản tháng."""
    tre = child(api)
    move(api, tre, "Nghỉ dài ngày", "2026-10-19", end="2026-10-30")
    assert tuition(api, bill(api, tre)) == HP


def test_nghi_dai_ngay_tien_an_tam_thu(api):
    """QT-HP-02, QT-XL-04: nghỉ dài ngày vẫn thuộc diện đi học, tiền ăn tạm thu đủ ngày rồi đối soát sau."""
    tre = child(api)
    move(api, tre, "Nghỉ dài ngày", "2026-10-19", end="2026-10-30")
    assert charges(api, bill(api, tre))["Tạm thu tiền ăn"]["so_luong"] == 22


def test_chuyen_lop_giua_ky_van_mot_bang_du_thang(api):
    tre = child(api)
    move(api, tre, "Chuyển lớp", "2026-10-15", to="B")
    lines = charges(api, bill(api, tre))
    assert lines["Học phí"]["so_tien"] == HP and lines["Tạm thu tiền ăn"]["so_luong"] == 22


@pytest.mark.parametrize("start, end, removed", [("2026-10-20", None, 1), ("2026-10-20", "2026-10-20", 1),
                                                 ("2026-10-23", "2026-10-26", 2), ("2026-10-24", "2026-10-25", 0),
                                                 ("2026-10-30", "2026-11-02", 1)])
def test_lich_nghi_tru_khoi_tien_an(api, start, end, removed):
    """Ngày nghỉ theo lịch trường không phải ngày học. Khoảng nghỉ tính cả hai đầu, cuối tuần không trừ thêm."""
    # Hai bảng tháng 10 mẫu đã phát hành sẽ chặn lịch nghỉ, nên bỏ chúng trong CSDL riêng của test.
    new_holiday(api, start, end)
    lines = charges(api, bill(api, child(api)))
    assert lines["Tạm thu tiền ăn"]["so_luong"] == 22 - removed
    assert lines["Học phí"]["so_tien"] == HP, "Nghỉ chung của trường không làm trẻ học thiếu diện"


def new_holiday(api, start, end=None):
    return api.insert("DANH_MUC", loai="Lịch nghỉ", ma="NGHI-T", phien=1, gia_tri="Nghỉ thử", tu_ngay=start,
                      den_ngay=str(date.fromisoformat(end) + timedelta(days=1)) if end else None, trang_thai="Đã duyệt")


def test_moi_tre_mot_bang_moi_ky(api):
    """QT-HP-01."""
    tre = child(api)
    bill(api, tre)
    api.refused(409, "kt", "12", "bill", {"tre": tre, "ky": OCT})
    assert bill(api, tre, NOV)


def test_bang_bi_tra_lai_van_khong_lap_bang_thu_hai(api):
    tre = child(api)
    key = bill(api, tre, step=1)
    api.ok("bgh", "12", "bill_decide", {"id": key, "quyet_dinh": REJECT, "y_kien": "Sai số ngày"})
    assert api.get("BANG_PHAI_THU", key)["trang_thai"] == "Nháp"
    api.refused(409, "kt", "12", "bill", {"tre": tre, "ky": OCT})


@pytest.mark.parametrize("code", ["HP", "TA"])
def test_thieu_bieu_phi_hieu_luc_thi_chan(api, code):
    """UC-06 bước 3: không có biểu phí hiệu lực tại kỳ thì không lập, và phải nêu khoản còn thiếu."""
    fee = api.value("SELECT id FROM DANH_MUC WHERE loai='Biểu phí' AND ma=?", code)
    api.ok("bgh", "02", "catalog_end", {"id": fee, "den_ngay": "2026-12-01"})
    api.refused(409, "kt", "12", "bill", {"tre": child(api), "ky": new_period(api)}, text="phí")


@pytest.mark.parametrize("start, applied", [("2026-12-01", True), ("2026-12-02", False), ("2027-01-01", False)])
def test_bieu_phi_theo_ngay_dau_ky(api, start, applied):
    """Biểu phí mới có hiệu lực đúng ngày đầu kỳ được dùng; sau ngày đầu kỳ thì kỳ đó vẫn dùng giá cũ."""
    api.ok("bgh", "02", "catalog_end", {"id": 4, "den_ngay": start})
    new_entry(api, "Biểu phí", "TA", "35000", start, role="kt", steps=2)
    meal = charges(api, bill(api, child(api), new_period(api)))["Tạm thu tiền ăn"]
    assert meal["don_gia"] == (35_000 if applied else 30_000)


def test_bieu_phi_moi_khong_doi_bang_da_lap(api):
    key = bill(api, child(api), NOV)
    before = charges(api, key)
    api.ok("bgh", "02", "catalog_end", {"id": 4, "den_ngay": "2026-12-01"})
    new_entry(api, "Biểu phí", "TA", "35000", "2026-12-01", role="kt", steps=2)
    assert charges(api, key) == before


@pytest.mark.parametrize("tre", ["Mầm", None])
def test_tre_khong_thuoc_dien_khong_lap_bang(api, tre):
    """Trẻ lớp Mầm đã kết thúc năm học trước; trẻ mới tiếp nhận chưa xếp lớp."""
    from cases import new_intake
    key = (api.value("""SELECT x.tre FROM LICH_SU_XEP_LOP x JOIN LOP l ON l.id=x.lop WHERE l.nam_hoc='2025-2026'
                        AND x.tre NOT IN (SELECT tre FROM LICH_SU_XEP_LOP WHERE dien_di_hoc=1 AND
                        (den_ngay IS NULL OR den_ngay>'2026-10-01')) LIMIT 1""")
           if tre else new_intake(api, approve=True)["tre"])
    if key is None:
        key = new_intake(api)["tre"]
    api.refused(409, "kt", "12", "bill", {"tre": key, "ky": OCT})


def test_thoi_hoc_dung_ngay_dau_ky_khong_lap_bang(api):
    tre = child(api)
    move(api, tre, "Thôi học", "2026-11-01")
    api.refused(409, "kt", "12", "bill", {"tre": tre, "ky": NOV})


# ---------------------------------------------------------------- miễn giảm (QT-HP-03)
@pytest.mark.parametrize("percent", [1, 2, 33, 49, 50, 51, 99, 100])
def test_mien_giam_theo_ty_le(api, percent):
    tre = child(api)
    new_waiver(api, tre, ty_le=percent)
    key = bill(api, tre)
    assert charges(api, key)["Miễn giảm"]["so_tien"] == -HP * percent // 100
    assert total(api, key) == HP - HP * percent // 100 + 22 * TA


@pytest.mark.parametrize("amount", [1, 1000, HP - 1, HP])
def test_mien_giam_theo_so_tien(api, amount):
    tre = child(api)
    new_waiver(api, tre, ty_le=None, muc_tien=amount)
    assert total(api, bill(api, tre)) == HP - amount + 22 * TA


@pytest.mark.parametrize("amount", [HP + 1, 10 * HP])
def test_mien_giam_vuot_khoan_thi_phai_thu_bang_khong(api, amount):
    """Phải thu sau miễn giảm không âm; giảm học phí không lấn sang tiền ăn."""
    tre = child(api)
    new_waiver(api, tre, ty_le=None, muc_tien=amount)
    assert total(api, bill(api, tre)) == 22 * TA


@pytest.mark.parametrize("first, second, expected", [(50, 30, 1), (60, 60, 0), (100, 50, 0), (100, 100, 0)])
def test_hai_mien_giam_khong_am(api, first, second, expected):
    tre = child(api)
    new_waiver(api, tre, ty_le=first)
    new_waiver(api, tre, ty_le=second)
    left = total(api, bill(api, tre)) - 22 * TA
    assert left >= 0
    if not expected:
        assert left == 0
    else:
        assert left == HP * (100 - first - second) // 100


@pytest.mark.parametrize("start, end, applied", [("2026-10", None, True), ("2026-10", "2026-10", True),
                                                 ("2026-09", "2026-10", True), ("2026-11", None, False),
                                                 ("2026-08", "2026-09", False), ("2026-01", "2027-12", True)])
def test_mien_giam_theo_ky_hieu_luc(api, start, end, applied):
    """Biên kỳ: từ kỳ và đến kỳ đều được tính (hiển thị trên biểu mẫu là "đến kỳ")."""
    tre = child(api)
    new_waiver(api, tre, tu_ky=start, den_ky=end)
    assert ("Miễn giảm" in charges(api, bill(api, tre))) == applied


def test_mien_giam_chua_duyet_khong_ap_dung(api):
    tre = child(api)
    new_waiver(api, tre, approve=False)
    assert "Miễn giảm" not in charges(api, bill(api, tre))


def test_mien_giam_bi_tu_choi_hoac_thu_hoi_khong_ap_dung(api):
    tre = child(api)
    key = new_waiver(api, tre, approve=False)
    api.ok("bgh", "02", "waiver_decide", {"id": key, "quyet_dinh": REJECT})
    api.ok("bgh", "02", "waiver_revoke", {"id": new_waiver(api, tre), "ly_do": "Hết diện"})
    assert "Miễn giảm" not in charges(api, bill(api, tre))


def test_mien_giam_cua_tre_khac_khong_ap_dung(api):
    new_waiver(api, child(api, index=-2))
    assert "Miễn giảm" not in charges(api, bill(api, child(api)))


def test_mien_giam_tien_an_chi_giam_tien_an(api):
    tre = child(api)
    new_waiver(api, tre, khoan_ap_dung="Tạm thu tiền ăn", ty_le=50)
    key = bill(api, tre)
    line = charges(api, key)["Miễn giảm"]
    assert line["so_tien"] == -22 * TA // 2
    assert line["khoanApDung"] == charges(api, key)["Tạm thu tiền ăn"]["id"]


def test_mien_giam_thu_hoi_khong_doi_bang_da_lap(api):
    tre = child(api)
    waiver = new_waiver(api, tre)
    key = bill(api, tre, step=3)
    before = charges(api, key)
    api.ok("bgh", "02", "waiver_revoke", {"id": waiver, "ly_do": "Hết diện"})
    assert charges(api, key) == before


@pytest.mark.parametrize("changes, status", [({"ty_le": 0}, 400), ({"ty_le": 101}, 400),
                                             ({"ty_le": 50, "muc_tien": 1000}, 400), ({"ty_le": None}, 400)])
def test_don_mien_giam_sai_muc(api, changes, status):
    body = {"tre": child(api), "loai": 3, "ty_le": 50, "khoan_ap_dung": "Học phí", "can_cu": "x", "tu_ky": "2026-10",
            **changes}
    api.refused(status, "kt", "02", "waiver", {k: v for k, v in body.items() if v is not None})


# ---------------------------------------------------------------- vòng đời bảng
def test_vong_doi_bang(api):
    key = bill(api, child(api))
    states = [api.get("BANG_PHAI_THU", key)["trang_thai"]]
    api.ok("kt", "12", "bill_submit", {"id": key})
    states.append(api.get("BANG_PHAI_THU", key)["trang_thai"])
    api.ok("bgh", "12", "bill_decide", {"id": key, "quyet_dinh": APPROVE})
    states.append(api.get("BANG_PHAI_THU", key)["trang_thai"])
    api.ok("kt", "12", "bill_publish", {"id": key})
    row = api.get("BANG_PHAI_THU", key)
    assert states == ["Nháp", "Chờ duyệt", "Đã duyệt"]
    assert (row["trang_thai"], row["luc_phat_hanh"]) == ("Đã duyệt", "2026-10-12 16:15")


def test_tra_lai_roi_trinh_lai(api):
    key = bill(api, child(api), step=1)
    api.ok("deputy", "12", "bill_decide", {"id": key, "quyet_dinh": REJECT, "y_kien": "Sai số ngày"})
    api.ok("kt", "12", "bill_submit", {"id": key})
    api.ok("bgh", "12", "bill_decide", {"id": key, "quyet_dinh": APPROVE})
    assert api.get("BANG_PHAI_THU", key)["trang_thai"] == "Đã duyệt"



def test_bang_chua_phat_hanh_khong_nhan_tien(api):
    """Tiền chỉ phân bổ vào bảng đã phát hành; bảng mới duyệt chưa phát hành thì thành dư có."""
    tre = child(api)
    bill(api, tre, step=2)
    assert receive(api, tre, 500_000)["du_co"] == 500_000


# ---------------------------------------------------------------- kỳ thu
@pytest.mark.parametrize("start, end, status", [
    ("2026-12-01", "2026-12-31", 200), ("2026-12-01", "2026-12-01", 200), ("2026-11-30", "2026-12-31", 409),
    ("2026-10-15", "2026-10-20", 409), ("2026-12-31", "2026-12-01", 409), ("2026-08-01", "2026-08-31", 200),
    ("2026-08-01", "2026-09-01", 409), ("2026-09-01", "2027-01-31", 409)])
def test_ky_thu_khong_chong_nhau(api, start, end, status):
    body = {"ma": start[:7], "tu_ngay": start, "den_ngay": end, "han_nop": "2026-12-10"}
    if status == 200:
        key = api.ok("kt", "12", "period_add", body)["id"]
        assert api.get("KY_THU", key)["den_ngay"] == str(date.fromisoformat(end) + timedelta(days=1))
    else:
        api.refused(status, "kt", "12", "period_add", body)


@pytest.mark.parametrize("change, status", [({"han_nop": "2026-11-20"}, 200), ({"den_ngay": "2026-11-29"}, 409),
                                            ({"tu_ngay": "2026-11-02"}, 409), ({"ma": "2026-12"}, 409)])
def test_ky_da_co_bang_chi_sua_han_nop(api, change, status):
    body = {"id": NOV, "ma": "2026-11", "tu_ngay": "2026-11-01", "den_ngay": "2026-11-30", "han_nop": "2026-11-10", **change}
    if status == 200:
        api.ok("kt", "12", "period_edit", body)
        assert api.get("KY_THU", NOV)["han_nop"] == "2026-11-20"
    else:
        api.refused(409, "kt", "12", "period_edit", body)


# ---------------------------------------------------------------- đối soát tiền ăn (QT-HP-05)
def short_month(api, days=3):
    """Kỳ ngắn 12/2026 gồm `days` ngày học đầu tháng (từ thứ ba 01/12) và kỳ sau, để dựng đủ chuyên cần thật."""
    end = str(date(2026, 12, 1) + timedelta(days=days - 1))
    first = new_period(api, "2026-12", "2026-12-01", end, "2026-12-10")
    after = new_period(api, "2027-01", "2027-01-01", "2027-01-31", "2027-01-10")
    return first, after


def settle(api, present, days=3, estimate=True, publish=True):
    """Trẻ đi học `present` trong `days` ngày của kỳ gốc, mọi ngày đã khóa. Trả về (trẻ, kỳ gốc, bảng kỳ sau)."""
    tre = child(api)
    first, after = short_month(api, days)
    if estimate:
        bill(api, tre, first, step=3 if publish else 0)
    for offset in range(days):
        day = str(date(2026, 12, 1) + timedelta(days=offset))
        if offset < present:
            arrive(api, tre, day=day)
        lock(api, day=day)
    api.at("2027-01-04", "10:00")
    return tre, first, bill(api, tre, after)


def reconcile(api, target, origin):
    return api.get("DOI_SOAT_TIEN_AN", api.ok("kt", "12", "reconcile", {"id": target, "kyGoc": origin})["id"])


@pytest.mark.parametrize("present", [0, 1, 2, 3])
def test_doi_soat_chenh_lech(api, present):
    """Chênh lệch = ngày có mặt × đơn giá − tạm thu, ghi vào bảng nháp kỳ sau, tham chiếu kỳ phát sinh."""
    tre, first, target = settle(api, present)
    row = reconcile(api, target, first)
    assert (row["ngay_du_kien"], row["ngay_co_mat"], row["tien_tam_thu"], row["tien_quyet_toan"]) == (
        3, present, 3 * TA, present * TA)
    assert row["trang_thai"] == "Đã đối soát"
    line = charges(api, target).get("Quyết toán tiền ăn")
    if present == 3:
        assert line is None
    else:
        assert (line["so_tien"], line["kyGoc"]) == ((present - 3) * TA, first)


def test_doi_soat_khi_chua_tam_thu_thi_thu_bo_sung(api):
    _, first, target = settle(api, 2, estimate=False)
    reconcile(api, target, first)
    assert charges(api, target)["Quyết toán tiền ăn"]["so_tien"] == 2 * TA


def test_doi_soat_lai_cung_du_lieu_khong_ghi_them(api):
    """UC-06: chạy lại trên cùng dữ liệu không sinh thêm dòng (tài liệu không quy định mã phản hồi)."""
    _, first, target = settle(api, 2)
    reconcile(api, target, first)
    before = api.rows("SELECT * FROM KHOAN_PHAI_THU ORDER BY id")
    api.do("kt", "12", "reconcile", {"id": target, "kyGoc": first})
    assert api.rows("SELECT * FROM KHOAN_PHAI_THU ORDER BY id") == before


def test_doi_soat_lai_chi_ghi_phan_con_lai(api):
    """Căn cứ đổi sau lần đối soát đầu: lần sau chỉ ghi phần chênh lệch còn lại (QT-HP-05)."""
    tre, first, target = settle(api, 1)
    reconcile(api, target, first)
    # Một ngày vắng được duyệt lại thành Có mặt.
    record = attendance_of(api, tre, "2026-12-02")
    api.at("2026-12-02", "10:00")
    api.ok("truc", "08", "trip", {"tre": tre, "loai": "Đón", "gio": "08:00"})
    request = api.value("SELECT id FROM DE_NGHI_DIEU_CHINH WHERE chuyenCan=? AND trang_thai='Chờ duyệt'", record["id"])
    api.ok("bgh", "09", "attendance_decide", {"id": request, "quyet_dinh": APPROVE})
    api.at("2027-01-05", "10:00")
    api.ok("kt", "12", "reconcile", {"id": target, "kyGoc": first})
    settled = api.value("SELECT sum(so_tien) FROM KHOAN_PHAI_THU WHERE loai='Quyết toán tiền ăn' AND bang=?", target)
    assert settled == (2 - 3) * TA


def test_doi_soat_treo_khi_con_ngay_chua_khoa(api):
    tre = child(api)
    first, after = short_month(api)
    bill(api, tre, first, step=3)
    for day in ("2026-12-01", "2026-12-02"):
        arrive(api, tre, day=day)
        lock(api, day=day)
    api.at("2027-01-04", "10:00")
    target = bill(api, tre, after)
    row = reconcile(api, target, first)
    assert row["trang_thai"] == "Treo"
    assert "Quyết toán tiền ăn" not in charges(api, target)


def test_doi_soat_treo_khi_con_de_nghi_cho_duyet_roi_go_treo(api):
    """QT-DD-07: đề nghị đổi sang Có mặt còn chờ làm treo; duyệt xong đối soát lại được."""
    tre, first, target = settle(api, 2)
    api.at("2026-12-03", "10:00")
    api.ok("truc", "08", "trip", {"tre": tre, "loai": "Đón", "gio": "08:00"})
    request = api.value("SELECT id FROM DE_NGHI_DIEU_CHINH WHERE trang_thai='Chờ duyệt' ORDER BY id DESC")
    api.at("2027-01-04", "10:00")
    assert reconcile(api, target, first)["trang_thai"] == "Treo"
    assert "Quyết toán tiền ăn" not in charges(api, target)
    api.at("2026-12-03", "11:00")
    api.ok("bgh", "09", "attendance_decide", {"id": request, "quyet_dinh": APPROVE})
    api.at("2027-01-04", "11:00")
    row = reconcile(api, target, first)
    assert (row["trang_thai"], row["ngay_co_mat"]) == ("Đã đối soát", 3)


def test_cho_xac_minh_khong_co_luot_don_khong_lam_treo(api):
    """QT-DD-07: ngày khóa với Chờ xác minh tính 0 ngày, không treo."""
    tre, first, target = settle(api, 1)
    assert attendance_of(api, tre, "2026-12-03")["ket_qua"] == "Chờ xác minh"
    assert reconcile(api, target, first)["trang_thai"] == "Đã đối soát"


def test_doi_soat_co_mien_giam_tien_an(api):
    """Trẻ được miễn 100% tiền ăn: đã tạm thu 0 đồng và đi học đủ thì không bị giảm trừ hay thu lại."""
    tre = child(api)
    new_waiver(api, tre, khoan_ap_dung="Tạm thu tiền ăn", ty_le=100, tu_ky="2026-12")
    first, after = short_month(api)
    bill(api, tre, first, step=3)
    lock_days = ["2026-12-01", "2026-12-02", "2026-12-03"]
    for day in lock_days:
        lock(api, day=day)  # Trẻ nghỉ cả ba ngày, phụ huynh chưa nộp đồng tiền ăn nào.
    api.at("2027-01-04", "10:00")
    target = bill(api, tre, after)
    reconcile(api, target, first)
    line = charges(api, target).get("Quyết toán tiền ăn")
    assert line is None or line["so_tien"] >= 0, "Trả lại tiền ăn mà phụ huynh chưa từng nộp"


@pytest.mark.parametrize("origin, target", [(NOV, OCT), (OCT, OCT)])
def test_doi_soat_ky_goc_phai_truoc_ky_xu_ly(api, origin, target):
    api.refused(409, "kt", "12", "reconcile", {"id": bill(api, child(api), target), "kyGoc": origin})


def test_doi_soat_vao_bang_nhap_dau_tien(api):
    tre = child(api)
    december = new_period(api)
    bill(api, tre, NOV)
    api.refused(409, "kt", "12", "reconcile", {"id": bill(api, tre, december), "kyGoc": OCT})


def test_bao_nghi_khong_tinh_ngay_an(api):
    tre = child(api)
    first, after = short_month(api, 1)
    bill(api, tre, first, step=3)
    api.at("2026-12-01", "07:10")
    absence(api, tre, "2026-12-01", "2026-12-01")
    lock(api, day="2026-12-01")
    api.at("2027-01-04", "10:00")
    target = bill(api, tre, after)
    assert reconcile(api, target, first)["ngay_co_mat"] == 0
    assert charges(api, target)["Quyết toán tiền ăn"]["so_tien"] == -TA


@pytest.mark.parametrize("arrival, departure", [("07:30", None), ("08:50", None), ("07:30", "09:30")])
def test_den_muon_ve_som_van_tinh_mot_ngay(api, arrival, departure):
    """QT-HP-02: mỗi ngày có mặt tính một lần, kể cả đến muộn hoặc về sớm."""
    from cases import depart
    tre = child(api)
    first, after = short_month(api, 1)
    bill(api, tre, first, step=3)
    arrive(api, tre, arrival, day="2026-12-01")
    lock(api, day="2026-12-01")
    if departure:
        depart(api, tre, departure, day="2026-12-01")
    api.at("2027-01-04", "10:00")
    target = bill(api, tre, after)
    assert reconcile(api, target, first)["ngay_co_mat"] == 1


def test_khoan_giam_tien_an_duoc_tru_khi_thu(api):
    """UC-06: khoản bù trừ âm giảm số phải nộp của kỳ. Nộp đúng tổng trên thông báo thì hết nợ, không dư."""
    tre, first, target = settle(api, 1)
    reconcile(api, target, first)
    api.ok("kt", "12", "bill_submit", {"id": target})
    api.ok("bgh", "12", "bill_decide", {"id": target, "quyet_dinh": APPROVE})
    api.ok("kt", "12", "bill_publish", {"id": target})
    december = api.value("SELECT coalesce(sum(so_tien),0) FROM KHOAN_PHAI_THU k JOIN BANG_PHAI_THU b ON b.id=k.bang "
                         "WHERE b.tre=? AND b.ky=?", tre, first)
    owed = total(api, target)
    assert charges(api, target)["Quyết toán tiền ăn"]["so_tien"] == -2 * TA
    reply = receive(api, tre, december + owed)
    assert reply["du_co"] == 0
    extra = receive(api, tre, 100_000, "BL-T2")
    assert extra["du_co"] == 100_000, "Đã nộp đủ số trên thông báo nhưng lần nộp sau vẫn bị trừ vào nợ cũ"


def test_can_cu_ngay_ghi_theo_dong_chuyen_can(api):
    tre, first, target = settle(api, 2)
    row = reconcile(api, target, first)
    basis = api.rows("SELECT gia_tri,don_gia FROM CAN_CU_NGAY WHERE doiSoat=? ORDER BY id", row["id"])
    assert [int(b["gia_tri"]) for b in basis] == [1, 1, 0] and {b["don_gia"] for b in basis} == {TA}


def test_tre_khac_lop_khac_khong_anh_huong(api):
    """Đối soát trẻ này không ghi gì vào bảng của trẻ khác."""
    other = child(api, index=-2)
    tre, first, target = settle(api, 1)
    del tre
    foreign = bill(api, other, api.value("SELECT ky FROM BANG_PHAI_THU WHERE id=?", target))
    before = charges(api, foreign)
    reconcile(api, target, first)
    assert charges(api, foreign) == before


def test_so_du_co_tu_tru_khi_lap_bang(api):
    """QT-HP-07: dư có tự trừ vào bảng phải thu kỳ kế tiếp, kế toán không phải tự nhớ cấn trừ."""
    tre = child(api)
    bill(api, tre, step=3)
    owed = HP + 22 * TA
    assert receive(api, tre, owed + 300_000)["du_co"] == 300_000
    api.at("2026-11-02", "08:00")
    key = bill(api, tre, NOV, step=3)
    left = api.value("SELECT sum(h.con_no) FROM KHOAN_HIEU_LUC h JOIN KHOAN_PHAI_THU k ON k.id=h.id WHERE k.bang=?", key)
    assert left == HP + 21 * TA - 300_000


def test_no_ky_truoc_khong_thanh_dong_cua_bang_moi(api):
    """QT-HP-04: nợ cũ ở lại bảng kỳ cũ, bảng mới không có dòng nợ cũ."""
    tre = child(api)
    bill(api, tre, step=3)
    api.at("2026-11-02", "08:00")
    lines = charges(api, bill(api, tre, NOV))
    assert set(lines) == {"Học phí", "Tạm thu tiền ăn"}
    assert total(api, api.value("SELECT id FROM BANG_PHAI_THU WHERE tre=? AND ky=?", tre, NOV)) == HP + 21 * TA


def test_man_hinh_ke_toan_khop_csdl(api):
    """Bảng công nợ trên màn hình phải khớp từng khoản trong CSDL."""
    tre = child(api)
    key = bill(api, tre, step=3)
    receive(api, tre, 1_000_000)
    rows = {row["id"]: row for row in api.panel("kt", "12", "debts") if row["bang"] == key}
    stored = {row["id"]: row for row in api.rows(
        "SELECT h.* FROM KHOAN_HIEU_LUC h JOIN KHOAN_PHAI_THU k ON k.id=h.id WHERE k.bang=?", key)}
    assert rows.keys() == stored.keys()
    assert sum(row["con_no"] for row in rows.values()) == HP + 22 * TA - 1_000_000
    for item in rows:
        assert rows[item]["con_no"] == stored[item]["con_no"]
