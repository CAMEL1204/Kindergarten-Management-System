"""NV06 – Thu tiền, phân bổ, dư có và chứng từ điều chỉnh (UC-07, QT-HP-04, QT-HP-07).

Bất biến kiểm sau mỗi thao tác tiền (`balanced`):
- mỗi biên lai: số thu hiệu lực = đã phân bổ + đã dùng dư + dư còn lại + đã hoàn chênh lệch;
- không khoản nào bị trả quá số phải thu; không số nào âm.
"""
import sqlite3

import pytest

from cases import (APPROVE, NOV, OCT, REJECT, bill, charges, child, move, new_waiver, receive, voucher)

HP, TA = 3_700_000, 30_000
OCTOBER, NOVEMBER = HP + 22 * TA, HP + 21 * TA


def owed(api, tre):
    """{ID khoản: còn nợ} của trẻ."""
    return {row["id"]: row["con_no"] for row in api.rows(
        """SELECT h.id,h.con_no FROM KHOAN_HIEU_LUC h JOIN KHOAN_PHAI_THU k ON k.id=h.id JOIN BANG_PHAI_THU b ON b.id=k.bang
           WHERE b.tre=? AND k.loai<>'Miễn giảm' ORDER BY k.id""", tre)}


def debt(api, tre):
    return sum(owed(api, tre).values())


def receipt_state(api, key):
    return api.row("SELECT * FROM PHIEU_HIEU_LUC WHERE id=?", key)


def credit_id(api, receipt):
    return api.value("SELECT id FROM SO_DU_CO WHERE phieuNguon=?", receipt)


def balanced(api):
    for row in api.rows("SELECT * FROM PHIEU_HIEU_LUC"):
        used = row["da_phan_bo"] + row["da_su_dung_du"] + row["da_hoan_chenh_lech"] + row["du_con_lai"]
        assert row["so_thu"] == used, f"Biên lai lệch tiền: {row}"
        assert min(row["so_thu"], row["da_phan_bo"], row["du_con_lai"]) >= 0, row
    for row in api.rows("SELECT h.* FROM KHOAN_HIEU_LUC h JOIN KHOAN_PHAI_THU k ON k.id=h.id "
                        "WHERE k.loai NOT IN ('Miễn giảm','Quyết toán tiền ăn')"):
        assert 0 <= row["con_no"] <= row["phai_thu"], f"Khoản lệch tiền: {row}"
    assert api.rows("PRAGMA foreign_key_check") == []


@pytest.fixture()
def owing(api):
    """Trẻ có bảng tháng 10 và tháng 11 đã phát hành, chưa nộp đồng nào. Đồng hồ ở 02/11/2026."""
    tre = child(api)
    bill(api, tre, OCT, step=3)
    api.at("2026-11-02", "08:00")
    bill(api, tre, NOV, step=3)
    return tre


# ---------------------------------------------------------------- phân bổ
AMOUNTS = [1, 999, HP - 1, HP, HP + 1, OCTOBER - 1, OCTOBER, OCTOBER + 1, OCTOBER + HP, OCTOBER + NOVEMBER - 1,
           OCTOBER + NOVEMBER, OCTOBER + NOVEMBER + 1, 50_000_000, 999_999_999_999]


@pytest.mark.parametrize("amount", AMOUNTS)
def test_phan_bo_ky_cu_truoc(api, owing, amount):
    """QT-HP-07: trả hết kỳ cũ rồi mới tới kỳ sau, phần thừa thành dư có."""
    reply = receive(api, owing, amount)
    expected, left = [], amount
    for size in (HP, 22 * TA, HP, 21 * TA):
        paid = min(size, left)
        expected.append(size - paid)
        left -= paid
    assert list(owed(api, owing).values()) == expected
    assert reply["du_co"] == left
    assert receipt_state(api, reply["id"])["du_con_lai"] == left
    assert (credit_id(api, reply["id"]) is not None) == (left > 0)
    balanced(api)


def test_vi_du_tai_lieu_nop_thua(api):
    """UC-07: nợ tháng 9 200.000, tháng 10 3.500.000, nộp 4.000.000 → 200.000 + 3.500.000 + dư 300.000.
    Dựng tương đương: khoản cũ còn 200.000, khoản mới 3.500.000 sau miễn giảm."""
    tre = child(api)
    bill(api, tre, OCT, step=3)
    receive(api, tre, OCTOBER - 200_000, "BL-CU")
    api.at("2026-11-02", "08:00")
    new_waiver(api, tre, ty_le=None, muc_tien=NOVEMBER - 3_500_000, tu_ky="2026-11")
    bill(api, tre, NOV, step=3)
    assert debt(api, tre) == 3_700_000
    reply = receive(api, tre, 4_000_000)
    rows = [r["so_tien"] for r in api.rows("SELECT so_tien FROM PHAN_BO_THANH_TOAN WHERE phieu=? ORDER BY id", reply["id"])]
    assert rows[0] == 200_000 and sum(rows) == 3_700_000 and reply["du_co"] == 300_000
    balanced(api)


def test_nop_thieu_roi_nop_tiep(api, owing):
    receive(api, owing, 3_000_000, "BL-1")
    assert debt(api, owing) == OCTOBER + NOVEMBER - 3_000_000
    receive(api, owing, 700_000, "BL-2")
    assert list(owed(api, owing).values())[0] == 0
    balanced(api)


def test_nhieu_lan_nop_le_cong_dung(api, owing):
    for turn in range(1, 21):
        receive(api, owing, 123_457, f"BL-{turn}")
    assert debt(api, owing) == OCTOBER + NOVEMBER - 20 * 123_457
    balanced(api)


def test_nop_khi_khong_con_no_thanh_du_co(api):
    reply = receive(api, child(api), 500_000)
    assert reply["du_co"] == 500_000
    balanced(api)


@pytest.mark.parametrize("amount", [0, -1, -1_000_000, 1.5, "1000.5", 1_000_000_000_000])
def test_so_tien_khong_hop_le(api, owing, amount):
    api.refused(400, "kt", "13", "receipt", {"tre": owing, "so_bien_lai": "BL-X", "so_tien": amount,
                                             "phuong_thuc": "Tiền mặt"}, field="so_tien")


def test_so_bien_lai_duy_nhat(api, owing):
    receive(api, owing, 1000, "BL-A")
    api.refused(409, "kt", "13", "receipt", {"tre": child(api, "B"), "so_bien_lai": "BL-A", "so_tien": 5,
                                             "phuong_thuc": "Tiền mặt"})
    api.refused(409, "kt", "13", "receipt", {"tre": owing, "so_bien_lai": " BL-A ", "so_tien": 5,
                                             "phuong_thuc": "Tiền mặt"})


@pytest.mark.parametrize("body, status", [({"phuong_thuc": "Chuyển khoản"}, 409),
                                          ({"phuong_thuc": "Chuyển khoản", "doi_chieu": "Đã đối chiếu"}, 200),
                                          ({"phuong_thuc": "Tiền mặt"}, 200),
                                          ({"phuong_thuc": "Thẻ"}, 400)])
def test_hinh_thuc_thu(api, owing, body, status):
    before = api.snapshot()
    reply = api.do("kt", "13", "receipt", {"tre": owing, "so_bien_lai": "BL-B", "so_tien": 1000, **body})
    assert reply.status == status, reply
    assert (api.snapshot() == before) == (status != 200)


def test_khong_phan_bo_sang_tre_khac(api, owing):
    other = child(api, index=-2)
    bill(api, other, NOV, step=3)
    receive(api, owing, 50_000_000)
    assert debt(api, other) == NOVEMBER
    balanced(api)


def test_bien_lai_khong_xoa_khong_sua_duoc(api, owing):
    """QT-HP-04: biên lai không được xóa. Không có lệnh xóa, và CSDL cũng chặn."""
    key = receive(api, owing, 1000)["id"]
    for action in ("receipt_delete", "receipt_edit", "receipt_cancel"):
        assert api.do("bgh", "13", action, {"id": key}).status == 404
    with pytest.raises(sqlite3.DatabaseError):
        api.execute("DELETE FROM PHIEU_THU WHERE id=?", key)


def test_hai_ke_toan_thu_dong_thoi_khong_phan_bo_hai_lan(api, owing):
    """Hai biên lai khác số cùng lúc, mỗi biên lai đủ trả tháng 10: tổng phân bổ không vượt nợ."""
    import threading
    token, gate, results = api.token("kt"), threading.Barrier(2), []

    def send(number):
        gate.wait()
        results.append(api.do("kt", "13", "receipt", {"tre": owing, "so_bien_lai": number, "so_tien": OCTOBER,
                                                      "phuong_thuc": "Tiền mặt"}, token=token).status)
    threads = [threading.Thread(target=send, args=(f"BL-{n}",)) for n in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert results == [200, 200]
    assert debt(api, owing) == 0 and sum(r["du_con_lai"] for r in api.rows(
        "SELECT h.du_con_lai FROM PHIEU_HIEU_LUC h JOIN PHIEU_THU p ON p.id=h.id WHERE p.tre=?", owing)) == OCTOBER - NOVEMBER
    balanced(api)


# ---------------------------------------------------------------- cấn trừ dư có
@pytest.fixture()
def credited(api):
    """Trẻ có dư có 500.000 và nợ HP đồng học phí tháng 11. Trả về (trẻ, dư có, khoản học phí, biên lai).

    Nợ phát sinh sau khi có dư (điều chỉnh tăng), nên không phụ thuộc việc tự cấn trừ lúc phát hành (QT-HP-07).
    """
    return with_credit(api, "Học phí", HP, 500_000)


def with_credit(api, kind, debt_amount, credit):
    tre = child(api)
    charge = charges(api, bill(api, tre, NOV, step=3))[kind]["id"]
    receipt = receive(api, tre, sum(owed(api, tre).values()) + credit)["id"]
    voucher(api, tre, "Điều chỉnh khoản", debt_amount, khoanGoc=charge, chieu_dieu_chinh="Tăng")
    assert owed(api, tre)[charge] == debt_amount
    return tre, credit_id(api, receipt), charge, receipt


@pytest.mark.parametrize("amount, status", [(1, 200), (250_000, 200), (499_999, 200), (500_000, 200), (500_001, 409)])
def test_can_tru_du_co_tren_bien(api, credited, amount, status):
    tre, credit, charge, receipt = credited
    body = {"soDu": credit, "khoanDich": charge, "so_tien": amount}
    if status != 200:
        api.refused(status, "kt", "13", "credit", body)
        return
    api.ok("kt", "13", "credit", body)
    assert owed(api, tre)[charge] == HP - amount
    assert receipt_state(api, receipt)["du_con_lai"] == 500_000 - amount
    balanced(api)


def test_can_tru_khong_vuot_no_cua_khoan(api):
    tre, credit, meal, _ = with_credit(api, "Tạm thu tiền ăn", 21 * TA, 5_000_000)
    api.refused(409, "kt", "13", "credit", {"soDu": credit, "khoanDich": meal, "so_tien": 21 * TA + 1})
    api.ok("kt", "13", "credit", {"soDu": credit, "khoanDich": meal, "so_tien": 21 * TA})
    assert owed(api, tre)[meal] == 0
    balanced(api)


def test_can_tru_cho_khoan_cua_tre_khac_bi_chan(api, credited):
    _, credit, _, _ = credited
    other = charges(api, bill(api, child(api, index=-2), NOV, step=3))["Học phí"]["id"]
    api.refused(409, "kt", "13", "credit", {"soDu": credit, "khoanDich": other, "so_tien": 1000})


def test_can_tru_vao_bang_chua_phat_hanh_bi_chan(api):
    tre = child(api)
    receipt = receive(api, tre, 500_000)["id"]
    charge = charges(api, bill(api, tre, NOV, step=1))["Học phí"]["id"]
    api.refused(409, "kt", "13", "credit", {"soDu": credit_id(api, receipt), "khoanDich": charge, "so_tien": 1000})


# ---------------------------------------------------------------- chứng từ điều chỉnh
@pytest.mark.parametrize("way, sign", [("Giảm", -1), ("Tăng", 1)])
@pytest.mark.parametrize("amount", [1, 200_000, HP - 1])
def test_dieu_chinh_khoan_chua_thu(api, owing, way, sign, amount):
    charge = list(owed(api, owing))[0]
    key = voucher(api, owing, "Điều chỉnh khoản", amount, approve=False, khoanGoc=charge, chieu_dieu_chinh=way)
    assert owed(api, owing)[charge] == HP, "Chứng từ chưa duyệt không được đổi công nợ"
    api.ok("bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": APPROVE})
    assert owed(api, owing)[charge] == HP + sign * amount
    assert api.get("KHOAN_PHAI_THU", charge)["so_tien"] == HP, "Khoản gốc phải giữ nguyên"
    row = api.get("CHUNG_TU_DIEU_CHINH", key)
    assert (row["trang_thai"], row["nguoi_lap"], row["nguoi_duyet"], row["ngay_hach_toan"]) == (
        "Đã duyệt", 5, 2, "2026-11-02")


@pytest.mark.parametrize("amount, status", [(HP, 200), (HP + 1, 409)])
def test_dieu_chinh_giam_khong_am(api, owing, amount, status):
    charge = list(owed(api, owing))[0]
    key = voucher(api, owing, "Điều chỉnh khoản", amount, approve=False, khoanGoc=charge, chieu_dieu_chinh="Giảm")
    if status == 200:
        api.ok("bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": APPROVE})
        assert owed(api, owing)[charge] == 0
    else:
        api.refused(409, "bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": APPROVE})


@pytest.mark.parametrize("amount", [1, 200_000, HP])
def test_giam_khoan_da_thu_du_thi_thanh_du_co(api, owing, amount):
    receipt = receive(api, owing, OCTOBER)["id"]
    charge = list(owed(api, owing))[0]
    voucher(api, owing, "Điều chỉnh khoản", amount, khoanGoc=charge, chieu_dieu_chinh="Giảm")
    state = receipt_state(api, receipt)
    assert (state["so_thu"], state["du_con_lai"]) == (OCTOBER, amount)
    assert owed(api, owing)[charge] == 0
    balanced(api)


@pytest.mark.parametrize("amount", [1, 100_000, 999_999])
def test_sua_bien_lai_ghi_thua(api, owing, amount):
    """UC-07: ghi nhầm số tiền → chứng từ giảm, biên lai gốc giữ nguyên, công nợ tăng lại."""
    receipt = receive(api, owing, 1_000_000)["id"]
    voucher(api, owing, "Sửa biên lai", amount, phieuGoc=receipt, chieu_dieu_chinh="Giảm")
    assert api.get("PHIEU_THU", receipt)["so_tien"] == 1_000_000
    assert receipt_state(api, receipt)["so_thu"] == 1_000_000 - amount
    assert debt(api, owing) == OCTOBER + NOVEMBER - 1_000_000 + amount
    balanced(api)


@pytest.mark.parametrize("amount", [1_000_000, 1_000_001])
def test_sua_bien_lai_khong_ve_khong_hoac_am(api, owing, amount):
    receipt = receive(api, owing, 1_000_000)["id"]
    key = voucher(api, owing, "Sửa biên lai", amount, approve=False, phieuGoc=receipt, chieu_dieu_chinh="Giảm")
    api.refused(409, "bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": APPROVE})


@pytest.mark.parametrize("amount", [1, 500_000, OCTOBER + NOVEMBER])
def test_sua_bien_lai_ghi_thieu(api, owing, amount):
    receipt = receive(api, owing, 1_000_000)["id"]
    voucher(api, owing, "Sửa biên lai", amount, phieuGoc=receipt, chieu_dieu_chinh="Tăng")
    remaining = OCTOBER + NOVEMBER - 1_000_000 - amount
    assert debt(api, owing) == max(0, remaining)
    assert receipt_state(api, receipt)["du_con_lai"] == max(0, -remaining)
    balanced(api)


def test_dieu_chinh_nhieu_lan_lien_tiep(api, owing):
    receipt = receive(api, owing, 5_000_000)["id"]
    charge = list(owed(api, owing))[0]
    for way, amount in (("Giảm", 300_000), ("Tăng", 100_000), ("Giảm", 50_000)):
        voucher(api, owing, "Điều chỉnh khoản", amount, khoanGoc=charge, chieu_dieu_chinh=way)
        balanced(api)
    voucher(api, owing, "Sửa biên lai", 1_000_000, phieuGoc=receipt, chieu_dieu_chinh="Giảm")
    assert api.row("SELECT phai_thu FROM KHOAN_HIEU_LUC WHERE id=?", charge)["phai_thu"] == HP - 250_000
    balanced(api)


def test_chung_tu_tu_choi_khong_doi_tien(api, owing):
    receipt = receive(api, owing, 1_000_000)["id"]
    before = (debt(api, owing), receipt_state(api, receipt))
    key = voucher(api, owing, "Sửa biên lai", 1000, approve=False, phieuGoc=receipt, chieu_dieu_chinh="Giảm")
    api.ok("bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": REJECT, "ly_do": "Không đúng"})
    assert (debt(api, owing), receipt_state(api, receipt)) == before
    row = api.get("CHUNG_TU_DIEU_CHINH", key)
    assert (row["trang_thai"], row["ly_do_tu_choi"], row["nguoi_duyet"]) == ("Từ chối", "Không đúng", 2)


SHAPES = {
    "điều_chỉnh_khoản_thiếu_khoản": {"loai": "Điều chỉnh khoản", "chieu_dieu_chinh": "Giảm"},
    "điều_chỉnh_khoản_thiếu_chiều": {"loai": "Điều chỉnh khoản", "khoanGoc": "khoan"},
    "điều_chỉnh_khoản_thừa_phiếu": {"loai": "Điều chỉnh khoản", "khoanGoc": "khoan", "phieuGoc": "phieu",
                                    "chieu_dieu_chinh": "Giảm"},
    "sửa_biên_lai_thiếu_phiếu": {"loai": "Sửa biên lai", "chieu_dieu_chinh": "Giảm"},
    "sửa_biên_lai_thiếu_chiều": {"loai": "Sửa biên lai", "phieuGoc": "phieu"},
    "hoàn_dư_thiếu_phiếu": {"loai": "Hoàn số dư có"},
    "hoàn_dư_thừa_khoản": {"loai": "Hoàn số dư có", "khoanGoc": "khoan", "phieuGoc": "phieu"},
    "hoàn_dư_thừa_chiều": {"loai": "Hoàn số dư có", "phieuGoc": "phieu", "chieu_dieu_chinh": "Giảm"},
    "hoàn_chênh_lệch_thiếu_khoản": {"loai": "Hoàn chênh lệch thôi học", "phieuGoc": "phieu"},
    "hoàn_chênh_lệch_thiếu_phiếu": {"loai": "Hoàn chênh lệch thôi học", "khoanGoc": "khoan"},
}


@pytest.mark.parametrize("name", SHAPES)
def test_chung_tu_thieu_can_cu(api, owing, name):
    links = {"khoan": list(owed(api, owing))[0], "phieu": receive(api, owing, 1000)["id"]}
    body = {key: links.get(value, value) for key, value in SHAPES[name].items()}
    api.refused(409, "kt", "13", "voucher", {"tre": owing, "so_tien": 1000, "ly_do": "x", **body})


@pytest.mark.parametrize("link", ["khoanGoc", "phieuGoc"])
def test_chung_tu_cua_tre_khac_bi_chan(api, owing, link):
    value = list(owed(api, owing))[0] if link == "khoanGoc" else receive(api, owing, 1000)["id"]
    kind = "Điều chỉnh khoản" if link == "khoanGoc" else "Sửa biên lai"
    api.refused(409, "kt", "13", "voucher", {"tre": child(api, index=-2), "loai": kind, "so_tien": 100, "ly_do": "x",
                                             "chieu_dieu_chinh": "Giảm", link: value})


def test_dieu_chinh_khoan_chua_phat_hanh_bi_chan_khi_duyet(api):
    tre = child(api)
    charge = charges(api, bill(api, tre, step=1))["Học phí"]["id"]
    key = voucher(api, tre, "Điều chỉnh khoản", 1000, approve=False, khoanGoc=charge, chieu_dieu_chinh="Giảm")
    api.refused(409, "bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": APPROVE})


# ---------------------------------------------------------------- hoàn tiền
def test_hoan_du_khi_thoi_hoc(api):
    """UC-07: trẻ thôi học còn dư 300.000 → phiếu hoàn có duyệt, dư về 0."""
    tre = child(api)
    receipt = receive(api, tre, 300_000)["id"]
    move(api, tre, "Thôi học", "2026-10-19")
    api.at("2026-10-19", "08:00")
    voucher(api, tre, "Hoàn số dư có", 300_000, phieuGoc=receipt)
    assert receipt_state(api, receipt)["du_con_lai"] == 0
    assert api.count("SU_DUNG_SO_DU_CO", "soDu=? AND loai='Hoàn' AND so_tien=300000", credit_id(api, receipt)) == 1
    balanced(api)


@pytest.mark.parametrize("amount, status", [(1, 200), (299_999, 200), (300_001, 409)])
def test_hoan_du_tren_bien(api, amount, status):
    tre = child(api)
    receipt = receive(api, tre, 300_000)["id"]
    move(api, tre, "Thôi học", "2026-10-19")
    api.at("2026-10-19", "08:00")
    key = voucher(api, tre, "Hoàn số dư có", amount, approve=False, phieuGoc=receipt)
    if status == 200:
        api.ok("bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": APPROVE})
        assert receipt_state(api, receipt)["du_con_lai"] == 300_000 - amount
        balanced(api)
    else:
        api.refused(409, "bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": APPROVE})


def test_hoan_du_khi_phu_huynh_de_nghi(api):
    """QT-HP-07: hoàn dư khi phụ huynh đề nghị HOẶC trẻ thôi học. Trẻ đang học, phụ huynh đề nghị vẫn được hoàn."""
    tre = child(api)
    receipt = receive(api, tre, 300_000)["id"]
    key = voucher(api, tre, "Hoàn số dư có", 300_000, approve=False, phieuGoc=receipt)
    api.ok("bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": APPROVE})
    assert receipt_state(api, receipt)["du_con_lai"] == 0


def test_hoan_du_hai_lan_khong_vuot(api):
    tre = child(api)
    receipt = receive(api, tre, 300_000)["id"]
    move(api, tre, "Thôi học", "2026-10-19")
    api.at("2026-10-19", "08:00")
    first = voucher(api, tre, "Hoàn số dư có", 200_000, approve=False, phieuGoc=receipt)
    second = voucher(api, tre, "Hoàn số dư có", 200_000, approve=False, phieuGoc=receipt)
    api.ok("bgh", "13", "voucher_decide", {"id": first, "quyet_dinh": APPROVE})
    api.refused(409, "bgh", "13", "voucher_decide", {"id": second, "quyet_dinh": APPROVE})
    balanced(api)


def test_hoan_chenh_lech_thoi_hoc(api):
    """Trẻ thôi học được hoàn phần học phí đã nộp của khoản, tối đa số đã phân bổ."""
    tre = child(api)
    charge = charges(api, bill(api, tre, step=3))["Học phí"]["id"]
    receipt = receive(api, tre, OCTOBER)["id"]
    move(api, tre, "Thôi học", "2026-10-19")
    api.at("2026-10-19", "08:00")
    voucher(api, tre, "Hoàn chênh lệch thôi học", 1_000_000, khoanGoc=charge, phieuGoc=receipt)
    state = receipt_state(api, receipt)
    assert state["so_thu"] == state["da_phan_bo"] + state["da_su_dung_du"] + state["da_hoan_chenh_lech"] + state["du_con_lai"]
    assert (state["da_hoan_chenh_lech"], state["da_phan_bo"]) == (1_000_000, OCTOBER - 1_000_000)
    assert owed(api, tre)[charge] == 0, "Hoàn tiền do thôi học không được tạo nợ mới"


def test_hoan_chenh_lech_vuot_phan_da_nop(api):
    tre = child(api)
    charge = charges(api, bill(api, tre, step=3))["Học phí"]["id"]
    receipt = receive(api, tre, 1_000_000)["id"]
    move(api, tre, "Thôi học", "2026-10-19")
    api.at("2026-10-19", "08:00")
    key = voucher(api, tre, "Hoàn chênh lệch thôi học", 1_000_001, approve=False, khoanGoc=charge, phieuGoc=receipt)
    api.refused(409, "bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": APPROVE})


@pytest.mark.parametrize("day, status", [("2026-10-18", 409), ("2026-10-19", 200)])
def test_hoan_chenh_lech_chi_tu_ngay_thoi_hoc(api, day, status):
    tre = child(api)
    charge = charges(api, bill(api, tre, step=3))["Học phí"]["id"]
    receipt = receive(api, tre, OCTOBER)["id"]
    move(api, tre, "Thôi học", "2026-10-19")
    api.at(day, "08:00")
    key = voucher(api, tre, "Hoàn chênh lệch thôi học", 1000, approve=False, khoanGoc=charge, phieuGoc=receipt)
    assert api.do("bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": APPROVE}).status == status


def test_nhac_ke_toan_xu_ly_du_co_khi_thoi_hoc(api):
    """UC-07: trẻ thôi học còn dư có thì xuất hiện ở mục cần đối chiếu."""
    tre = child(api)
    receive(api, tre, 300_000)
    move(api, tre, "Thôi học", "2026-10-19")
    api.at("2026-10-19", "08:00")
    rows = [row for row in api.panel("kt", "13", "finance_follow_up") if row["tre"] == tre]
    assert [row["so_tien"] for row in rows] == [300_000]


def test_tien_mau_can_bang(api):
    """Dữ liệu mẫu ban đầu cũng phải cân bằng."""
    balanced(api)
