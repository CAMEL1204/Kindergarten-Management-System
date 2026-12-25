"""L5a - Tiền: biên lai, phân bổ, dư có, cấn trừ, chứng từ điều chỉnh, kỳ thu và bảng phải thu (MH-12, MH-13).

Dữ liệu mẫu: khoản 1 và 2 (kỳ 10, 3.700.000) đã trả đủ bằng biên lai BL01, BL02. Trẻ 1 còn khoản 3 (kỳ 11, phát hành
2026-11-01, đã cấn trừ 300.000, còn nợ 3.400.000) và khoản 4 (quyết toán tiền ăn 60.000). Bảng kỳ 11 chỉ tính vào công
nợ mở từ ngày D, nên các ca có công nợ chạy ở ngày D.

Bất biến sổ cái được kiểm tra sau mỗi thao tác tiền:
  * không khoản nào có công nợ còn lại < 0 hoặc phải thu < 0;
  * không biên lai nào có số dư còn lại < 0;
  * tiền của trẻ này không được phân bổ hoặc cấn trừ vào khoản của trẻ khác.
"""
import threading

import pytest

MAX = 999_999_999_999
D = "2026-11-02"
OPEN_DEBT = 3_460_000
GROSS = 3_700_000


def receipt(client, child=1, number="BL-001", amount=1_000_000, method="Tiền mặt", doi_chieu=None, **query):
    body = {"tre": child, "so_bien_lai": number, "so_tien": amount, "phuong_thuc": method}
    if doi_chieu:
        body["doi_chieu"] = doi_chieu
    return client.act("13", "receipt", "kt", body, **query)


def ledger_violations(db):
    problems = []
    problems += [("khoản âm", r) for r in db.rows("SELECT id,phai_thu,con_no FROM KHOAN_HIEU_LUC WHERE con_no<0 OR phai_thu<0")]
    problems += [("biên lai dư âm", r) for r in db.rows("SELECT id,so_thu,du_con_lai FROM PHIEU_HIEU_LUC WHERE du_con_lai<0")]
    problems += [("phân bổ chéo trẻ", r) for r in db.rows(
        """SELECT a.id FROM PHAN_BO_THANH_TOAN a JOIN PHIEU_THU p ON p.id=a.phieu JOIN KHOAN_PHAI_THU k ON k.id=a.khoan
           JOIN BANG_PHAI_THU b ON b.id=k.bang WHERE p.tre<>b.tre""")]
    problems += [("cấn trừ chéo trẻ", r) for r in db.rows(
        """SELECT u.id,p.tre AS tre_nguon,b.tre AS tre_dich FROM SU_DUNG_SO_DU_CO u JOIN SO_DU_CO s ON s.id=u.soDu
           JOIN PHIEU_THU p ON p.id=s.phieuNguon JOIN KHOAN_PHAI_THU k ON k.id=u.khoanDich
           JOIN BANG_PHAI_THU b ON b.id=k.bang WHERE p.tre<>b.tre""")]
    return problems


def charge(db, charge_id=3):
    return db.row("SELECT * FROM KHOAN_HIEU_LUC WHERE id=?", charge_id)


def test_seed_money_baseline_is_as_documented(h):
    assert charge(h.db, 1)["con_no"] == 0 and charge(h.db, 2)["con_no"] == 0
    assert charge(h.db, 3)["con_no"] == 3_400_000 and charge(h.db, 4)["con_no"] == 60_000
    assert not ledger_violations(h.db)


# ================= BIÊN LAI =================
def test_receipt_partial_payment_updates_response_and_database(h):
    r = receipt(h.client, amount=1_000_000, date=D)
    assert r.status == 200 and r.json["du_co"] == 0
    row = h.db.row("SELECT * FROM PHIEU_THU WHERE id=?", r.json["id"])
    assert (row["tre"], row["so_bien_lai"], row["so_tien"], row["phuong_thuc"], row["nguoi_thu"], row["ngay_thu"],
            row["trang_thai"]) == (1, "BL-001", 1_000_000, "Tiền mặt", 5, D, "Đã phát hành")
    assert h.db.rows("SELECT khoan,so_tien FROM PHAN_BO_THANH_TOAN WHERE phieu=?", r.json["id"]) == [
        {"khoan": 3, "so_tien": 1_000_000}]
    assert charge(h.db, 3)["con_no"] == 2_400_000
    assert not ledger_violations(h.db)


def test_receipt_exact_open_debt_leaves_no_credit(h):
    r = receipt(h.client, amount=OPEN_DEBT, date=D)
    assert r.status == 200 and r.json["du_co"] == 0
    assert charge(h.db, 3)["con_no"] == 0 and charge(h.db, 4)["con_no"] == 0
    assert h.db.scalar("SELECT count(*) FROM SO_DU_CO WHERE phieuNguon=?", r.json["id"]) == 0


def test_receipt_one_dong_over_debt_becomes_credit_of_one(h):
    r = receipt(h.client, amount=OPEN_DEBT + 1, date=D)
    assert r.status == 200 and r.json["du_co"] == 1
    assert h.db.rows("SELECT phieuNguon,so_tien FROM SO_DU_CO WHERE phieuNguon=?", r.json["id"]) == [
        {"phieuNguon": r.json["id"], "so_tien": 1}]
    assert not ledger_violations(h.db)


def test_receipt_one_dong_under_debt_leaves_one_owed_on_last_charge(h):
    assert receipt(h.client, amount=OPEN_DEBT - 1, date=D).status == 200
    assert charge(h.db, 3)["con_no"] == 0 and charge(h.db, 4)["con_no"] == 1


@pytest.mark.parametrize("amount,expected", [(0, 400), (-1, 400), (1, 200), (MAX, 200), (MAX + 1, 400), ("1000", 200),
                                             (1.5, 400), ("1.5", 400), ("abc", 400), (None, 400), (True, 400),
                                             ("-5", 400), ("", 400)])
def test_receipt_amount_boundaries(h, amount, expected):
    before = h.db.scalar("SELECT count(*) FROM PHIEU_THU")
    r = receipt(h.client, amount=amount, date=D)
    assert r.status == expected, f"{amount!r} -> {r.status} {r.text[:100]}"
    assert h.db.scalar("SELECT count(*) FROM PHIEU_THU") - before == (1 if expected == 200 else 0)
    assert not ledger_violations(h.db)


def test_receipt_max_amount_credit_arithmetic_is_exact(h):
    r = receipt(h.client, amount=MAX, date=D)
    assert r.status == 200 and r.json["du_co"] == MAX - OPEN_DEBT
    assert h.db.scalar("SELECT so_tien FROM SO_DU_CO WHERE phieuNguon=?", r.json["id"]) == MAX - OPEN_DEBT


def test_receipt_duplicate_number_rejected_without_side_effects(h):
    assert receipt(h.client, number="BL-X", amount=100_000, date=D).status == 200
    before = h.db.snapshot()
    assert receipt(h.client, child=2, number="BL-X", amount=100_000, date=D).status == 409
    assert h.db.snapshot() == before
    assert receipt(h.client, child=2, number="  BL-X  ", amount=100_000, date=D).status == 409, \
        "khoảng trắng đầu cuối không được tạo số biên lai khác"
    assert h.db.snapshot() == before


def test_receipt_number_may_not_reuse_seed_number(h):
    before = h.db.snapshot()
    assert receipt(h.client, number="BL01", amount=1, date=D).status == 409
    assert h.db.snapshot() == before


def test_receipt_number_boundaries(h):
    assert receipt(h.client, number="N" * 2000, amount=1, date=D).status == 200
    assert receipt(h.client, number="N" * 2001, amount=1, date=D).status == 400
    assert receipt(h.client, number="bl01", amount=1, date=D).status == 200  # khác chữ hoa thường
    assert receipt(h.client, number="BL-9", amount=1, date=D).status == 200
    assert receipt(h.client, number="BL-9", amount=1, date=D).status == 409


def test_transfer_without_reconciliation_is_rejected(h):
    before = h.db.snapshot()
    assert receipt(h.client, method="Chuyển khoản", date=D).status == 409
    assert h.db.snapshot() == before
    assert receipt(h.client, method="Chuyển khoản", doi_chieu="Đã đối chiếu", date=D).status == 200
    assert receipt(h.client, number="BL-2", doi_chieu="Đã đối chiếu", date=D).status == 200


@pytest.mark.parametrize("method", ["Thẻ", "tiền mặt", "TIỀN MẶT", "Momo", "", None, 1])
def test_receipt_bad_payment_method_is_400(h, method):
    assert receipt(h.client, method=method, date=D).status == 400


@pytest.mark.parametrize("child", [999999, 0, MAX])
def test_receipt_for_unknown_child_never_creates_record(h, child):
    before = h.db.snapshot()
    r = receipt(h.client, child=child, date=D)
    assert r.status in (400, 404, 409), r
    assert h.db.snapshot() == before


def test_receipt_before_bill_is_published_goes_to_credit_not_future_bill(h):
    """Ngày 2026-10-12 bảng kỳ 11 chưa phát hành: tiền không được phân bổ vào khoản 3, 4."""
    r = receipt(h.client, amount=5_000_000)
    assert r.status == 200 and r.json["du_co"] == 5_000_000
    assert h.db.scalar("SELECT count(*) FROM PHAN_BO_THANH_TOAN WHERE phieu=?", r.json["id"]) == 0
    assert charge(h.db, 3)["con_no"] == 3_400_000


def test_receipt_allocates_older_charge_first(h):
    r = receipt(h.client, amount=3_450_000, date=D)
    rows = h.db.rows("SELECT khoan,so_tien FROM PHAN_BO_THANH_TOAN WHERE phieu=? ORDER BY khoan", r.json["id"])
    assert rows == [{"khoan": 3, "so_tien": 3_400_000}, {"khoan": 4, "so_tien": 50_000}]


def test_receipt_for_other_child_never_touches_this_childs_debt(h):
    receipt(h.client, child=2, number="B", amount=100, date=D)
    assert charge(h.db, 3)["con_no"] == 3_400_000 and charge(h.db, 4)["con_no"] == 60_000
    assert not ledger_violations(h.db)


def test_receipt_conserves_money_over_many_receipts(h):
    base_paid = h.db.scalar("SELECT sum(so_tien) FROM PHAN_BO_THANH_TOAN")
    base_ids = h.db.scalar("SELECT max(id) FROM PHIEU_THU")
    amounts = [1, 999, 1_000_000, 2_459_000, 1, 5, 123_456]
    for i, amount in enumerate(amounts):
        assert receipt(h.client, number=f"C{i}", amount=amount, date=D).status == 200
    paid = h.db.scalar("SELECT coalesce(sum(a.so_tien),0) FROM PHAN_BO_THANH_TOAN a WHERE a.phieu>?", base_ids)
    credit = h.db.scalar("SELECT coalesce(sum(so_tien),0) FROM SO_DU_CO WHERE phieuNguon>?", base_ids)
    assert paid + credit == sum(amounts)
    assert paid == OPEN_DEBT, "chỉ được phân bổ tối đa bằng công nợ mở"
    assert h.db.scalar("SELECT sum(so_tien) FROM PHAN_BO_THANH_TOAN") == base_paid + OPEN_DEBT
    assert not ledger_violations(h.db)


def test_receipt_failure_is_atomic(h):
    receipt(h.client, number="DUP", amount=1_000, date=D)
    before = h.db.snapshot()
    assert receipt(h.client, number="DUP", amount=2_000, date=D).status == 409
    assert h.db.snapshot() == before


def test_receipt_concurrent_same_number_exactly_one_wins(h):
    results = []
    threads = [threading.Thread(target=lambda: results.append(receipt(h.client, number="RACE", amount=100_000,
                                                                      date=D).status)) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(results) == [200] + [409] * 5, results
    assert h.db.scalar("SELECT count(*) FROM PHIEU_THU WHERE so_bien_lai='RACE'") == 1
    assert not ledger_violations(h.db)


def test_receipt_concurrent_never_overallocates_debt(h):
    results = []
    threads = [threading.Thread(target=lambda i=i: results.append(
        receipt(h.client, number=f"P{i}", amount=1_000_000, date=D).status)) for i in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert results.count(200) == 6, results
    assert h.db.scalar("SELECT coalesce(sum(so_tien),0) FROM PHAN_BO_THANH_TOAN WHERE phieu>2") == OPEN_DEBT
    assert h.db.scalar("SELECT sum(so_tien) FROM SO_DU_CO WHERE phieuNguon>2") == 6_000_000 - OPEN_DEBT
    assert not ledger_violations(h.db)


def test_receipt_listed_on_screen_13_and_exportable(h):
    receipt(h.client, number="BL-LIST", amount=777, date=D)
    panel = next(p for p in h.client.screen("13", "kt", date=D).json["panels"] if p["key"] == "receipts")
    assert [r["so_tien"] for r in panel["rows"] if r["so_bien_lai"] == "BL-LIST"] == [777]
    csv = h.client.get("/api/screens/13/export", "kt", panel="receipts", format="csv", date=D)
    assert csv.status == 200 and "BL-LIST" in csv.text


# ================= DƯ CÓ VÀ CẤN TRỪ =================
def credit_setup(h, amount=1_000_000):
    """Thu tiền ngày 2026-10-12 khi trẻ 1 chưa có công nợ mở: toàn bộ thành dư có."""
    r = receipt(h.client, number="CR-1", amount=amount)
    assert r.status == 200 and r.json["du_co"] == amount, r
    return r.json["id"], h.db.scalar("SELECT id FROM SO_DU_CO WHERE phieuNguon=?", r.json["id"])


def use_credit(h, credit, target, amount, **query):
    return h.client.act("13", "credit", "kt", {"soDu": credit, "khoanDich": target, "so_tien": amount}, **query)


def test_credit_offsets_later_charge(h):
    _, credit = credit_setup(h)
    r = use_credit(h, credit, 3, 1_000_000, date=D)
    assert r.status == 200, r
    row = h.db.row("SELECT * FROM SU_DUNG_SO_DU_CO WHERE id=?", r.json["id"])
    assert (row["soDu"], row["khoanDich"], row["so_tien"], row["loai"]) == (credit, 3, 1_000_000, "Cấn trừ")
    assert charge(h.db, 3)["con_no"] == 2_400_000 and not ledger_violations(h.db)


@pytest.mark.parametrize("amount,expected", [(1_000_000, 200), (1_000_001, 409), (0, 400), (-1, 400), (1, 200)])
def test_credit_amount_boundary_against_balance(h, amount, expected):
    _, credit = credit_setup(h)
    r = use_credit(h, credit, 3, amount, date=D)
    assert r.status == expected, f"{amount} -> {r.status} {r.text[:100]}"
    assert not ledger_violations(h.db)


def test_credit_cannot_be_used_beyond_balance_across_two_charges(h):
    _, credit = credit_setup(h)
    assert use_credit(h, credit, 3, 600_000, date=D).status == 200
    assert use_credit(h, credit, 4, 600_000, date=D).status in (400, 409), "tổng cấn trừ vượt số dư nguồn"
    assert not ledger_violations(h.db)


def test_credit_cannot_pay_another_childs_charge(h):
    _, credit = credit_setup(h)
    bill = new_bill(h, child=3, period_id=1)  # trẻ 3 có công nợ mở thật
    for step in (("bill_submit", "kt", {}), ("bill_decide", "bgh", {"quyet_dinh": "Đã duyệt"}), ("bill_publish", "kt", {})):
        assert h.client.act("12", step[0], step[1], {"id": bill, **step[2]}).status == 200
    other = h.db.scalar("SELECT min(id) FROM KHOAN_PHAI_THU WHERE bang=?", bill)
    assert h.db.scalar("SELECT con_no FROM KHOAN_HIEU_LUC WHERE id=?", other) > 500_000, "khoản đích phải còn nợ thật"
    before = h.db.snapshot()
    r = use_credit(h, credit, other, 500_000)
    assert r.status in (400, 403, 404, 409), f"cấn trừ chéo trẻ được chấp nhận: {r.status}"
    assert h.db.snapshot() == before
    assert not ledger_violations(h.db)


def test_credit_cannot_exceed_target_charge_outstanding(h):
    _, credit = credit_setup(h)
    r = use_credit(h, credit, 4, 1_000_000, date=D)  # khoản 4 chỉ còn nợ 60.000
    assert r.status in (400, 409), f"cấn trừ 1.000.000 vào khoản còn nợ 60.000 -> {r.status}"
    assert not ledger_violations(h.db), ledger_violations(h.db)


def test_credit_cannot_pay_charge_of_unpublished_bill(h):
    _, credit = credit_setup(h)
    r = use_credit(h, credit, 3, 100_000)  # ngày 2026-10-12: bảng kỳ 11 chưa phát hành
    assert r.status in (400, 409), f"cấn trừ vào bảng chưa phát hành được chấp nhận ({r.status})"
    assert not ledger_violations(h.db)


def test_credit_cannot_pay_fully_paid_charge(h):
    _, credit = credit_setup(h)
    before = h.db.snapshot()
    r = use_credit(h, credit, 1, 100_000, date=D)  # khoản 1 đã trả đủ
    assert r.status in (400, 409), f"cấn trừ vào khoản đã trả đủ -> {r.status}"
    assert h.db.snapshot() == before


@pytest.mark.parametrize("credit,target", [(999999, 3), (1, 999999), (0, 3), (1, 0)])
def test_credit_with_unknown_references(h, credit, target):
    before = h.db.snapshot()
    r = use_credit(h, credit, target, 100, date=D)
    assert r.status in (400, 404, 409), r
    assert h.db.snapshot() == before


def test_credit_same_pair_twice_is_rejected_cleanly(h):
    _, credit = credit_setup(h)
    assert use_credit(h, credit, 3, 100_000, date=D).status == 200
    r = use_credit(h, credit, 3, 100_000, date=D)
    assert r.status == 409 and "Traceback" not in r.text


# ================= CHỨNG TỪ ĐIỀU CHỈNH =================
def voucher(h, **fields):
    body = {"tre": 1, "loai": "Điều chỉnh khoản", "khoanGoc": 1, "chieu_dieu_chinh": "Giảm", "so_tien": 500_000,
            "ly_do": "Thử"}
    body.update(fields)
    return h.client.act("13", "voucher", "kt", {k: v for k, v in body.items() if v is not None}, date=D)


def decide(h, voucher_id, decision="Đã duyệt", role="bgh", reason=None):
    body = {"id": voucher_id, "quyet_dinh": decision}
    if reason:
        body["ly_do"] = reason
    return h.client.act("13", "voucher_decide", role, body, date=D)


def test_charge_reduction_on_paid_charge_releases_money_to_receipt_balance(h):
    v = voucher(h, khoanGoc=1, so_tien=500_000)
    assert v.status == 200
    row = h.db.row("SELECT * FROM CHUNG_TU_DIEU_CHINH WHERE id=?", v.json["id"])
    assert (row["trang_thai"], row["nguoi_lap"], row["chieu_dieu_chinh"]) == ("Chờ duyệt", 5, "Giảm")
    assert charge(h.db, 1)["phai_thu"] == GROSS, "chứng từ chưa duyệt chưa được đổi công nợ"
    assert decide(h, v.json["id"]).status == 200
    row = h.db.row("SELECT * FROM CHUNG_TU_DIEU_CHINH WHERE id=?", v.json["id"])
    assert (row["trang_thai"], row["nguoi_duyet"], row["ngay_hach_toan"]) == ("Đã duyệt", 2, D)
    assert charge(h.db, 1)["phai_thu"] == GROSS - 500_000 and charge(h.db, 1)["con_no"] == 0
    assert h.db.scalar("SELECT du_con_lai FROM PHIEU_HIEU_LUC WHERE id=1") == 500_000
    assert h.db.rows("SELECT phieu,khoan,so_tien FROM BUT_TOAN_PHAN_BO") == [{"phieu": 1, "khoan": 1, "so_tien": -500_000}]
    assert not ledger_violations(h.db)


@pytest.mark.parametrize("amount,ok", [(3_400_000, True), (3_400_001, False), (1, True)])
def test_charge_reduction_boundary_against_amount_after_offset(h, amount, ok):
    """Khoản 3: phải thu 3.700.000, đã cấn trừ 300.000 → được giảm tối đa 3.400.000."""
    v = voucher(h, khoanGoc=3, so_tien=amount)
    status = v.status if v.status != 200 else decide(h, v.json["id"]).status
    assert (status == 200) == ok, f"giảm {amount} -> {status}"
    assert not ledger_violations(h.db), ledger_violations(h.db)


def test_charge_increase_voucher_raises_receivable(h):
    v = voucher(h, khoanGoc=3, chieu_dieu_chinh="Tăng", so_tien=100_000)
    assert decide(h, v.json["id"]).status == 200
    assert charge(h.db, 3)["phai_thu"] == GROSS + 100_000 and charge(h.db, 3)["con_no"] == 3_500_000


def test_two_reductions_together_cannot_exceed_charge(h):
    a = voucher(h, khoanGoc=3, so_tien=3_400_000)
    b = voucher(h, khoanGoc=3, so_tien=1)
    assert decide(h, a.json["id"]).status == 200
    assert decide(h, b.json["id"]).status == 409, "tổng giảm vượt khoản sau cấn trừ"
    assert not ledger_violations(h.db), ledger_violations(h.db)


def test_voucher_for_another_childs_charge_is_rejected(h):
    v = voucher(h, tre=2, khoanGoc=3, so_tien=100_000)
    if v.status == 200:
        decide(h, v.json["id"])
    assert charge(h.db, 3)["phai_thu"] == GROSS, "chứng từ của trẻ 2 đã sửa công nợ của trẻ 1"
    assert v.status in (400, 403, 404, 409), f"chứng từ chéo trẻ được lập ({v.status})"


def test_voucher_decide_twice_and_reject_rules(h):
    v = voucher(h, khoanGoc=3)
    assert decide(h, v.json["id"], "Từ chối").status == 409, "từ chối bắt buộc có lý do"
    assert decide(h, v.json["id"], "Từ chối", reason="Sai khoản").status == 200
    row = h.db.row("SELECT * FROM CHUNG_TU_DIEU_CHINH WHERE id=?", v.json["id"])
    assert (row["trang_thai"], row["ly_do_tu_choi"], row["nguoi_duyet"]) == ("Từ chối", "Sai khoản", 2)
    assert decide(h, v.json["id"]).status == 409, "đã từ chối không được duyệt lại"
    assert charge(h.db, 3)["phai_thu"] == GROSS


def test_voucher_approved_twice_applies_once(h):
    v = voucher(h, khoanGoc=1, so_tien=200_000)
    assert decide(h, v.json["id"]).status == 200
    assert decide(h, v.json["id"]).status == 409
    assert decide(h, v.json["id"], role="deputy").status == 409
    assert charge(h.db, 1)["phai_thu"] == GROSS - 200_000
    assert h.db.scalar("SELECT count(*) FROM BUT_TOAN_PHAN_BO WHERE chungTu=?", v.json["id"]) == 1


def test_voucher_decide_unknown_id_is_404(h):
    assert decide(h, 999999).status == 404


def test_voucher_decision_by_deputy_allowed_and_recorded(h):
    v = voucher(h, khoanGoc=3)
    assert decide(h, v.json["id"], role="deputy").status == 200
    assert h.db.scalar("SELECT nguoi_duyet FROM CHUNG_TU_DIEU_CHINH WHERE id=?", v.json["id"]) == 8


@pytest.mark.parametrize("fields", [
    {"chieu_dieu_chinh": None}, {"phieuGoc": 1}, {"khoanGoc": None}, {"giam_chua_thu": 5},
    {"loai": "Sửa biên lai"}, {"loai": "Hoàn số dư có"}, {"loai": "Hoàn chênh lệch thôi học"},
    {"loai": "Không có loại"}, {"so_tien": 0}, {"so_tien": -5}, {"so_tien": MAX + 1},
])
def test_voucher_submit_invalid_combinations_rejected_without_record(h, fields):
    before = h.db.scalar("SELECT count(*) FROM CHUNG_TU_DIEU_CHINH")
    r = voucher(h, **fields)
    assert r.status in (400, 409), f"{fields} -> {r.status}"
    assert h.db.scalar("SELECT count(*) FROM CHUNG_TU_DIEU_CHINH") == before


def test_receipt_correction_down_releases_allocation(h):
    v = voucher(h, loai="Sửa biên lai", khoanGoc=None, phieuGoc=1, chieu_dieu_chinh="Giảm", so_tien=700_000)
    assert v.status == 200, v
    assert h.db.scalar("SELECT chenh_lech_thu FROM CHUNG_TU_DIEU_CHINH WHERE id=?", v.json["id"]) == -700_000
    assert decide(h, v.json["id"]).status == 200
    assert h.db.row("SELECT so_thu,du_con_lai FROM PHIEU_HIEU_LUC WHERE id=1") == {"so_thu": 3_300_000, "du_con_lai": 0}
    assert charge(h.db, 1)["con_no"] == 700_000
    assert not ledger_violations(h.db)


@pytest.mark.parametrize("amount,ok", [(3_700_000, True), (3_700_001, False), (4_000_000, False), (4_000_001, False)])
def test_receipt_correction_cannot_release_more_than_allocated(h, amount, ok):
    """Biên lai 1: 4.000.000 gồm 3.700.000 phân bổ + 300.000 đã cấn trừ sang khoản khác."""
    v = voucher(h, loai="Sửa biên lai", khoanGoc=None, phieuGoc=1, chieu_dieu_chinh="Giảm", so_tien=amount)
    status = decide(h, v.json["id"]).status if v.status == 200 else v.status
    assert (status == 200) == ok, f"sửa giảm {amount} -> {status}"
    assert not ledger_violations(h.db), ledger_violations(h.db)


def test_receipt_correction_up_allocates_to_open_debt(h):
    v = voucher(h, loai="Sửa biên lai", khoanGoc=None, phieuGoc=1, chieu_dieu_chinh="Tăng", so_tien=500_000)
    assert decide(h, v.json["id"]).status == 200
    assert charge(h.db, 3)["con_no"] == 3_400_000 - 500_000
    assert not ledger_violations(h.db)


def test_credit_refund_requires_withdrawal_decision(h):
    rid, _ = credit_setup(h)
    v = voucher(h, loai="Hoàn số dư có", khoanGoc=None, phieuGoc=rid, chieu_dieu_chinh=None, so_tien=1_000_000)
    assert v.status == 200
    assert decide(h, v.json["id"]).status == 409, "trẻ chưa thôi học thì không được hoàn dư"
    assert h.db.scalar("SELECT count(*) FROM SU_DUNG_SO_DU_CO WHERE loai='Hoàn' AND soDu IN "
                       "(SELECT id FROM SO_DU_CO WHERE phieuNguon=?)", rid) == 0
    assert h.db.scalar("SELECT trang_thai FROM CHUNG_TU_DIEU_CHINH WHERE id=?", v.json["id"]) == "Chờ duyệt"


def test_credit_refund_for_withdrawn_child_and_balance_boundary(h):
    """Trẻ 2 đã có quyết định thôi học (dữ liệu mẫu có chứng từ hoàn dư đã duyệt)."""
    r = receipt(h.client, child=2, number="CR-2", amount=1_000_000)
    assert r.status == 200 and r.json["du_co"] == 1_000_000
    too_much = voucher(h, tre=2, loai="Hoàn số dư có", khoanGoc=None, phieuGoc=r.json["id"], chieu_dieu_chinh=None,
                       so_tien=1_000_001)
    assert decide(h, too_much.json["id"]).status in (400, 409), "hoàn vượt số dư"
    exact = voucher(h, tre=2, loai="Hoàn số dư có", khoanGoc=None, phieuGoc=r.json["id"], chieu_dieu_chinh=None,
                    so_tien=1_000_000)
    assert decide(h, exact.json["id"]).status == 200
    assert h.db.scalar("SELECT du_con_lai FROM PHIEU_HIEU_LUC WHERE id=?", r.json["id"]) == 0
    assert decide(h, exact.json["id"]).status == 409
    assert not ledger_violations(h.db)


def test_voucher_on_unpublished_charge_cannot_be_approved(h):
    v = h.client.act("13", "voucher", "kt", {"tre": 1, "loai": "Điều chỉnh khoản", "khoanGoc": 3,
                                              "chieu_dieu_chinh": "Giảm", "so_tien": 10_000, "ly_do": "Thử"})
    status = v.status if v.status != 200 else h.client.act(
        "13", "voucher_decide", "bgh", {"id": v.json["id"], "quyet_dinh": "Đã duyệt"}).status
    assert status in (400, 409), f"điều chỉnh khoản chưa phát hành -> {status}"
    assert charge(h.db, 3)["phai_thu"] == GROSS


# ================= KỲ THU =================
def period(h, code, start, end, due="2027-01-10", **query):
    return h.client.act("12", "period_add", "kt", {"ma": code, "tu_ngay": start, "den_ngay": end, "han_nop": due}, **query)


def test_period_create_and_end_date_is_stored_exclusive(h):
    r = period(h, "2026-12", "2026-12-01", "2026-12-31")
    assert r.status == 200
    row = h.db.row("SELECT * FROM KY_THU WHERE id=?", r.json["id"])
    assert (row["ma"], row["tu_ngay"], row["den_ngay"], row["dang_mo"]) == ("2026-12", "2026-12-01", "2027-01-01", 1)


@pytest.mark.parametrize("code,start,end,ok", [
    ("2026-12", "2026-12-01", "2026-12-31", True),
    ("2027-01", "2026-11-30", "2026-12-15", False),
    ("2026-09", "2026-09-01", "2026-09-30", True),
    ("2027-02", "2026-09-01", "2026-10-01", False),
    ("2027-03", "2026-10-15", "2026-10-20", False),
    ("2027-04", "2026-09-01", "2026-12-31", False),
    ("2027-05", "2027-01-05", "2027-01-05", True),
    ("2027-06", "2027-01-06", "2027-01-05", False),
])
def test_period_overlap_boundaries(h, code, start, end, ok):
    r = period(h, code, start, end)
    assert (r.status == 200) == ok, f"{start}..{end} -> {r.status} {r.text[:80]}"
    assert h.db.scalar("SELECT count(*) FROM KY_THU") == (3 if ok else 2)


def test_period_duplicate_code_rejected(h):
    assert period(h, "2026-10", "2027-05-01", "2027-05-31").status == 409
    assert h.db.scalar("SELECT count(*) FROM KY_THU") == 2


def test_period_edit_used_period_only_allows_due_date(h):
    body = {"id": 1, "ma": "2026-10", "tu_ngay": "2026-10-01", "den_ngay": "2026-10-31", "han_nop": "2026-10-20"}
    assert h.client.act("12", "period_edit", "kt", body).status == 200
    assert h.db.scalar("SELECT han_nop FROM KY_THU WHERE id=1") == "2026-10-20"
    assert h.db.scalar("SELECT den_ngay FROM KY_THU WHERE id=1") == "2026-11-01"
    body["den_ngay"] = "2026-10-30"
    assert h.client.act("12", "period_edit", "kt", body).status == 409
    assert h.db.scalar("SELECT den_ngay FROM KY_THU WHERE id=1") == "2026-11-01"


def test_period_close_rules(h):
    assert h.client.act("12", "period_close", "kt", {"id": 1}).status == 200
    assert h.db.scalar("SELECT dang_mo FROM KY_THU WHERE id=1") == 0
    assert h.client.act("12", "period_close", "kt", {"id": 1}).status == 409, "đóng hai lần"
    edit = h.client.act("12", "period_edit", "kt", {"id": 1, "ma": "2026-10", "tu_ngay": "2026-10-01",
                                                      "den_ngay": "2026-10-31", "han_nop": "2026-10-25"})
    assert edit.status == 409, "kỳ đã đóng không được sửa"
    assert h.client.act("12", "period_close", "kt", {"id": 999}).status == 404


# ================= BẢNG PHẢI THU =================
def test_bill_create_unknown_child_and_unknown_period(h):
    before = h.db.snapshot()
    assert h.client.act("12", "bill", "kt", {"tre": 999999, "ky": 1}).status == 404
    assert h.client.act("12", "bill", "kt", {"tre": 1, "ky": 999999}).status == 404
    assert h.db.snapshot() == before


def test_bill_duplicate_for_same_child_and_period_rejected(h):
    before = h.db.snapshot()
    r = h.client.act("12", "bill", "kt", {"tre": 1, "ky": 1})
    assert r.status == 409 and "Traceback" not in r.text
    assert h.db.snapshot() == before


def test_bill_in_closed_period_rejected(h):
    assert h.client.act("12", "period_close", "kt", {"id": 2}).status == 200
    assert h.db.scalar("SELECT dang_mo FROM KY_THU WHERE id=2") == 0
    r = h.client.act("12", "bill", "kt", {"tre": 3, "ky": 2})
    assert r.status == 409
    assert h.db.scalar("SELECT count(*) FROM BANG_PHAI_THU WHERE tre=3 AND ky=2") == 0


def new_bill(h, child=3, period_id=1):
    r = h.client.act("12", "bill", "kt", {"tre": child, "ky": period_id})
    assert r.status == 200, f"không lập được bảng nháp cho trẻ {child} kỳ {period_id}: {r.status} {r.text[:120]}"
    return r.json["id"]


def test_bill_lifecycle_and_wrong_order(h):
    c = h.client
    bill = new_bill(h)
    assert h.db.scalar("SELECT trang_thai FROM BANG_PHAI_THU WHERE id=?", bill) == "Nháp"
    assert h.db.scalar("SELECT count(*) FROM KHOAN_PHAI_THU WHERE bang=?", bill) >= 2
    assert c.act("12", "bill_publish", "kt", {"id": bill}).status == 409, "phát hành khi chưa duyệt"
    assert c.act("12", "bill_decide", "bgh", {"id": bill, "quyet_dinh": "Đã duyệt"}).status == 409, "duyệt bảng nháp"
    assert c.act("12", "bill_submit", "kt", {"id": bill}).status == 200
    assert c.act("12", "bill_submit", "kt", {"id": bill}).status == 409, "trình hai lần"
    assert c.act("12", "bill_decide", "bgh", {"id": bill, "quyet_dinh": "Từ chối", "y_kien": "Sai số ngày"}).status == 200
    assert h.db.scalar("SELECT trang_thai FROM BANG_PHAI_THU WHERE id=?", bill) == "Nháp", "trả lại về nháp"
    assert c.act("12", "bill_submit", "kt", {"id": bill}).status == 200
    assert c.act("12", "bill_decide", "deputy", {"id": bill, "quyet_dinh": "Đã duyệt"}).status == 200
    assert c.act("12", "bill_decide", "bgh", {"id": bill, "quyet_dinh": "Đã duyệt"}).status == 409
    assert c.act("12", "bill_publish", "kt", {"id": bill}).status == 200
    assert h.db.scalar("SELECT luc_phat_hanh FROM BANG_PHAI_THU WHERE id=?", bill) == "2026-10-12 16:15"
    assert c.act("12", "bill_publish", "kt", {"id": bill}).status == 409, "phát hành hai lần"
    assert not ledger_violations(h.db)


def test_published_bill_lets_receipt_allocate_exact_amounts(h):
    """Từ bảng nháp tới thu tiền: tiền thu bằng đúng tổng phải thu thì công nợ về 0, không dư."""
    c = h.client
    bill = new_bill(h)
    c.act("12", "bill_submit", "kt", {"id": bill})
    c.act("12", "bill_decide", "bgh", {"id": bill, "quyet_dinh": "Đã duyệt"})
    c.act("12", "bill_publish", "kt", {"id": bill})
    total = h.db.scalar("SELECT sum(h.phai_thu) FROM KHOAN_HIEU_LUC h JOIN KHOAN_PHAI_THU k ON k.id=h.id WHERE k.bang=?", bill)
    assert total > 0
    r = receipt(c, child=3, number="NEW-1", amount=total)
    assert r.status == 200 and r.json["du_co"] == 0
    assert h.db.scalar("SELECT sum(h.con_no) FROM KHOAN_HIEU_LUC h JOIN KHOAN_PHAI_THU k ON k.id=h.id WHERE k.bang=?", bill) == 0
    r = receipt(c, child=3, number="NEW-2", amount=1)
    assert r.status == 200 and r.json["du_co"] == 1
    assert not ledger_violations(h.db)


@pytest.mark.parametrize("action", ["bill_submit", "bill_publish"])
def test_bill_actions_on_unknown_bill_are_404(h, action):
    assert h.client.act("12", action, "kt", {"id": 999999}).status == 404
    assert h.client.act("12", "bill_decide", "bgh", {"id": 999999, "quyet_dinh": "Đã duyệt"}).status == 404


def test_approved_bill_cannot_be_submitted_again(h):
    assert h.client.act("12", "bill_submit", "kt", {"id": 1}).status == 409
    assert h.db.scalar("SELECT trang_thai FROM BANG_PHAI_THU WHERE id=1") == "Đã duyệt"


def test_period_with_draft_bill_cannot_be_closed(h):
    new_bill(h, child=3, period_id=1)
    r = h.client.act("12", "period_close", "kt", {"id": 1})
    assert r.status == 409 and h.db.scalar("SELECT dang_mo FROM KY_THU WHERE id=1") == 1


def test_reconcile_requires_draft_bill_of_later_period(h):
    assert h.client.act("12", "reconcile", "kt", {"id": 1, "kyGoc": 1}).status == 409
    assert h.client.act("12", "reconcile", "kt", {"id": 999999, "kyGoc": 1}).status == 404
    assert h.client.act("12", "reconcile", "kt", {"id": 1, "kyGoc": 999999}).status == 404
