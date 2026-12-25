"""Hồi quy quanh L16 và L26: dư có tự trừ khi phát hành bảng, hoàn dư khi phụ huynh đề nghị (QT-HP-07, UC-06, UC-07).

Ca tái hiện gốc là test_20 `test_so_du_co_tu_tru_khi_lap_bang` và test_21 `test_hoan_du_khi_phu_huynh_de_nghi`.
Tệp này kiểm biên số tiền, biên ngày thu, nhiều nguồn, nhiều kỳ, và việc giảm hoặc hoàn một khoản đã được trả bằng
dư có. Kỳ vọng lấy từ tài liệu nghiệp vụ, không lấy từ mã nguồn.
"""
import dataclasses
import sqlite3
import threading
from contextlib import closing

import pytest

from cases import APPROVE, NOV, OCT, REJECT, bill, charges, child, move, new_period, new_waiver, receive, voucher
from test_20_billing import reconcile, settle
from test_21_payments import HP, NOVEMBER, OCTOBER, TA, balanced, credit_id, debt, owed, receipt_state

MEAL = 21 * TA  # tiền ăn tháng 11


def uses(api, tre=None):
    """[(ID dư có, ID khoản, loại, số tiền)] của trẻ, theo thứ tự ghi."""
    return [tuple(row.values()) for row in api.rows(
        """SELECT u.soDu,u.khoanDich,u.loai,u.so_tien FROM SU_DUNG_SO_DU_CO u JOIN SO_DU_CO s ON s.id=u.soDu
           JOIN PHIEU_THU p ON p.id=s.phieuNguon WHERE ?1 IS NULL OR p.tre=?1 ORDER BY u.id""", tre)]


def left(api, receipt):
    return receipt_state(api, receipt)["du_con_lai"]


def approve(api, key, decision=APPROVE):
    return api.do("bgh", "13", "voucher_decide", {"id": key, "quyet_dinh": decision, "ly_do": "Đã đối chiếu"})


def prepaid(api, amount, day="2026-11-02"):
    """Trẻ nộp trước `amount` ngày 12/10 (chưa có nợ nên thành dư có), rồi phát hành bảng tháng 11."""
    tre = child(api)
    receipt = receive(api, tre, amount)["id"]
    api.at(day, "08:00")
    return tre, receipt, bill(api, tre, NOV, step=3)


# ---------------------------------------------------------------- L26: tự trừ khi phát hành
@pytest.mark.parametrize("credit", [1, 300_000, HP - 1, HP, HP + 1, HP + MEAL // 2, NOVEMBER - 1, NOVEMBER,
                                    NOVEMBER + 1, 2 * NOVEMBER, 999_999_999_999])
def test_du_co_tru_vao_bang_moi_tren_bien(api, credit):
    """Trừ tối đa bằng số phải nộp của bảng; phần chưa dùng ở lại dư có."""
    tre, receipt, _ = prepaid(api, credit)
    tuition = min(credit, HP)
    meal = min(credit - tuition, MEAL)
    assert list(owed(api, tre).values()) == [HP - tuition, MEAL - meal]
    assert left(api, receipt) == credit - tuition - meal
    assert [use[3] for use in uses(api, tre)] == [value for value in (tuition, meal) if value]
    balanced(api)


def test_khong_co_du_thi_khong_ghi_can_tru(api):
    tre = child(api)
    before = uses(api)
    bill(api, tre, NOV, step=3)
    assert debt(api, tre) == NOVEMBER and uses(api) == before


def test_chi_tru_luc_phat_hanh(api):
    """ERD: dòng sử dụng ghi trong cùng giao dịch phát hành; lập, trình, trả lại, duyệt chưa động tới dư có."""
    tre = child(api)
    receipt = receive(api, tre, 300_000)["id"]
    api.at("2026-11-02", "08:00")
    key = bill(api, tre, NOV, step=1)
    api.ok("bgh", "12", "bill_decide", {"id": key, "quyet_dinh": REJECT, "y_kien": "Sai số ngày"})
    api.ok("kt", "12", "bill_submit", {"id": key})
    api.ok("bgh", "12", "bill_decide", {"id": key, "quyet_dinh": APPROVE})
    assert uses(api, tre) == [] and left(api, receipt) == 300_000
    api.at("2026-11-03", "09:15")
    api.ok("kt", "12", "bill_publish", {"id": key})
    row = api.row("SELECT * FROM SU_DUNG_SO_DU_CO WHERE soDu=?", credit_id(api, receipt))
    assert (row["loai"], row["so_tien"], row["luc_hach_toan"]) == ("Cấn trừ", 300_000, "2026-11-03 09:15")
    assert api.count("PHIEU_THU", "tre=?", tre) == 1, "Cấn trừ không phải là một lần thu mới"


def test_phat_hanh_lai_khong_tru_hai_lan(api):
    """ERD: mỗi lần phát hành chỉ ghi một lần, kể cả khi xử lý lại."""
    tre, receipt, key = prepaid(api, 2 * NOVEMBER)
    before = uses(api, tre)
    api.refused(409, "kt", "12", "bill_publish", {"id": key})
    assert uses(api, tre) == before and left(api, receipt) == NOVEMBER


def test_hai_ke_toan_cung_phat_hanh(api):
    tre = child(api)
    receipt = receive(api, tre, 300_000)["id"]
    api.at("2026-11-02", "08:00")
    key = bill(api, tre, NOV, step=2)
    token, gate, results = api.token("kt"), threading.Barrier(2), []

    def send():
        gate.wait()
        results.append(api.do("kt", "12", "bill_publish", {"id": key}, token=token).status)
    threads = [threading.Thread(target=send) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(results) == [200, 409]
    assert debt(api, tre) == NOVEMBER - 300_000 and left(api, receipt) == 0
    balanced(api)


@pytest.mark.parametrize("first, second", [(300_000, 200_000), (HP, 1), (HP - 1, 2), (NOVEMBER, 500_000)])
def test_nhieu_bien_lai_du_dung_phieu_cu_truoc(api, first, second):
    tre = child(api)
    old = receive(api, tre, first, "BL-1")["id"]
    api.at("2026-10-20", "08:00")
    new = receive(api, tre, second, "BL-2")["id"]
    api.at("2026-11-02", "08:00")
    bill(api, tre, NOV, step=3)
    spent = min(first + second, NOVEMBER)
    assert debt(api, tre) == NOVEMBER - spent
    assert left(api, old) == 0 and left(api, new) == first + second - spent
    balanced(api)


def test_phan_du_chuyen_tiep_qua_nhieu_ky(api):
    tre, receipt, _ = prepaid(api, NOVEMBER + 300_000)
    december = new_period(api)
    api.at("2026-12-01", "08:00")
    bill(api, tre, december, step=3)
    assert left(api, receipt) == 0
    assert list(owed(api, tre).values())[:3] == [0, 0, HP - 300_000]
    balanced(api)


def test_khong_dung_du_cua_tre_khac(api):
    other = child(api, index=-2)
    receipt = receive(api, other, 5_000_000)["id"]
    api.at("2026-11-02", "08:00")
    tre = child(api)
    bill(api, tre, NOV, step=3)
    assert debt(api, tre) == NOVEMBER and left(api, receipt) == 5_000_000


def test_no_ky_cu_giu_nguyen_du_tru_vao_bang_moi(api):
    """UC-06 bước 7: số dư trừ vào bảng mới; nợ kỳ trước vẫn thuộc bảng của kỳ đó."""
    tre = child(api)
    october = charges(api, bill(api, tre, OCT, step=3))["Học phí"]["id"]
    receive(api, tre, OCTOBER + 300_000)
    voucher(api, tre, "Điều chỉnh khoản", 100_000, khoanGoc=october, chieu_dieu_chinh="Tăng")
    api.at("2026-11-02", "08:00")
    november = charges(api, bill(api, tre, NOV, step=3))["Học phí"]["id"]
    assert owed(api, tre)[october] == 100_000 and owed(api, tre)[november] == HP - 300_000
    balanced(api)


@pytest.mark.parametrize("day", ["2026-10-31", "2026-11-01", "2026-11-02"])
def test_ngay_thu_quanh_dau_ky(api, day):
    """QT-HP-07: nộp thừa khi trả bảng tháng 10 thì tự trừ vào bảng kế tiếp, kể cả khi nộp sau ngày đầu tháng 11
    nhưng trước lúc phát hành bảng tháng 11."""
    tre = child(api)
    bill(api, tre, OCT, step=3)
    api.at(day, "08:00")
    receipt = receive(api, tre, OCTOBER + 300_000)["id"]
    api.at("2026-11-02", "10:00")
    bill(api, tre, NOV, step=3)
    assert debt(api, tre) == NOVEMBER - 300_000 and left(api, receipt) == 0
    balanced(api)


@pytest.mark.parametrize("percent, credit, remaining", [(50, 300_000, 0), (50, HP, HP // 2 - MEAL), (100, 300_000, 0),
                                                         (100, MEAL + 1, 1)])
def test_chi_tru_so_phai_nop_sau_mien_giam(api, percent, credit, remaining):
    tre = child(api)
    new_waiver(api, tre, ty_le=percent, tu_ky="2026-11")
    receipt = receive(api, tre, credit)["id"]
    api.at("2026-11-02", "08:00")
    bill(api, tre, NOV, step=3)
    due = HP * (100 - percent) // 100 + MEAL
    assert left(api, receipt) == remaining and debt(api, tre) == due - (credit - remaining)
    balanced(api)


def test_bang_mien_het_giu_nguyen_du(api):
    tre = child(api)
    new_waiver(api, tre, ty_le=100, tu_ky="2026-11")
    new_waiver(api, tre, ty_le=100, tu_ky="2026-11", khoan_ap_dung="Tạm thu tiền ăn")
    receipt = receive(api, tre, 300_000)["id"]
    api.at("2026-11-02", "08:00")
    bill(api, tre, NOV, step=3)
    assert debt(api, tre) == 0 and left(api, receipt) == 300_000 and uses(api, tre) == []


@pytest.mark.parametrize("present, estimate", [(1, True), (2, False)])
def test_tru_sau_quyet_toan_tien_an(api, present, estimate):
    """Khoản bù trừ tiền ăn (giảm hoặc thu bổ sung) tính xong rồi mới trừ dư có; dư đủ lớn thì bảng hết nợ."""
    tre, first, target = settle(api, present, estimate=estimate)
    reconcile(api, target, first)
    before = debt(api, tre)
    december = before - sum(value for key, value in owed(api, tre).items()
                            if key in {row["id"] for row in charges(api, target).values()})
    receipt = receive(api, tre, 20_000_000)["id"]
    api.ok("kt", "12", "bill_submit", {"id": target})
    api.ok("bgh", "12", "bill_decide", {"id": target, "quyet_dinh": APPROVE})
    api.ok("kt", "12", "bill_publish", {"id": target})
    due = api.value("SELECT sum(so_tien) FROM KHOAN_PHAI_THU WHERE bang=?", target)
    assert left(api, receipt) == 20_000_000 - december - due
    assert debt(api, tre) == 0
    balanced(api)


# ---------------------------------------------------------------- khoản đã trả bằng dư có vẫn điều chỉnh được
@pytest.mark.parametrize("amount, status", [(1, 200), (200_000, 200), (HP, 200), (HP + 1, 409)])
def test_giam_khoan_da_tra_bang_du_co(api, amount, status):
    """QT-HP-04: sai sót sửa bằng chứng từ. Khoản được giảm thì phần đã trừ trở lại dư có của biên lai nguồn."""
    tre, receipt, key = prepaid(api, NOVEMBER)
    charge = charges(api, key)["Học phí"]["id"]
    paper = voucher(api, tre, "Điều chỉnh khoản", amount, approve=False, khoanGoc=charge, chieu_dieu_chinh="Giảm")
    if status != 200:
        api.refused(409, "bgh", "13", "voucher_decide", {"id": paper, "quyet_dinh": APPROVE})
        return
    assert approve(api, paper).status == 200
    row = api.row("SELECT * FROM KHOAN_HIEU_LUC WHERE id=?", charge)
    assert (row["phai_thu"], row["da_phan_bo"], row["da_can_tru"], row["con_no"]) == (HP - amount, 0, HP - amount, 0)
    state = receipt_state(api, receipt)
    assert (state["du_con_lai"], state["da_su_dung_du"], state["da_phan_bo"]) == (amount, NOVEMBER - amount, 0)
    balanced(api)


@pytest.mark.parametrize("cut", [HP - 300_000, HP - 300_000 + 1, HP])
def test_giam_khoan_tra_mot_phan_bang_du_co(api, cut):
    """Dư có trả 300.000, phần còn lại nộp tiền: giảm quá phần nộp tiền thì mới lấy lại phần đã trừ."""
    tre, receipt, key = prepaid(api, 300_000)
    cash = receive(api, tre, NOVEMBER - 300_000, "BL-2")["id"]
    charge = charges(api, key)["Học phí"]["id"]
    voucher(api, tre, "Điều chỉnh khoản", cut, khoanGoc=charge, chieu_dieu_chinh="Giảm")
    assert debt(api, tre) == 0
    assert left(api, cash) == min(cut, HP - 300_000)
    assert left(api, receipt) == max(cut - (HP - 300_000), 0)
    balanced(api)


def test_du_tra_lai_duoc_dung_tiep_o_ky_sau(api):
    tre, receipt, key = prepaid(api, NOVEMBER)
    voucher(api, tre, "Điều chỉnh khoản", 200_000, khoanGoc=charges(api, key)["Học phí"]["id"], chieu_dieu_chinh="Giảm")
    december = new_period(api)
    api.at("2026-12-01", "08:00")
    bill(api, tre, december, step=3)
    assert left(api, receipt) == 0 and list(owed(api, tre).values())[2] == HP - 200_000
    balanced(api)


@pytest.mark.parametrize("amount, status", [(1, 200), (1_000_000, 200), (HP, 200), (HP + 1, 409)])
def test_hoan_chenh_lech_thoi_hoc_khoan_tra_bang_du_co(api, amount, status):
    """QT-HP-05: trẻ thôi học được hoàn cả phần học phí đã trả bằng dư có, không vượt phần đã trả."""
    tre, receipt, key = prepaid(api, NOVEMBER)
    charge = charges(api, key)["Học phí"]["id"]
    move(api, tre, "Thôi học", "2026-11-09")
    api.at("2026-11-09", "08:00")
    paper = voucher(api, tre, "Hoàn chênh lệch thôi học", amount, approve=False, khoanGoc=charge, phieuGoc=receipt)
    if status != 200:
        api.refused(409, "bgh", "13", "voucher_decide", {"id": paper, "quyet_dinh": APPROVE})
        return
    assert approve(api, paper).status == 200
    state = receipt_state(api, receipt)
    assert (state["da_hoan_chenh_lech"], state["da_su_dung_du"], state["du_con_lai"]) == (amount, NOVEMBER - amount, 0)
    assert owed(api, tre)[charge] == 0, "Hoàn tiền do thôi học không được tạo nợ mới"
    balanced(api)


def test_sua_bien_lai_ghi_thua_sau_khi_da_tru(api):
    """Biên lai ghi thừa 300.000 đã tự trừ sang tháng 11: sửa giảm thì nợ hiện lại ở tháng 11, không ở tháng 10."""
    tre = child(api)
    bill(api, tre, OCT, step=3)
    receipt = receive(api, tre, OCTOBER + 300_000)["id"]
    api.at("2026-11-02", "08:00")
    bill(api, tre, NOV, step=3)
    voucher(api, tre, "Sửa biên lai", 300_000, phieuGoc=receipt, chieu_dieu_chinh="Giảm")
    assert list(owed(api, tre).values()) == [0, 0, HP, MEAL]
    assert (receipt_state(api, receipt)["so_thu"], left(api, receipt)) == (OCTOBER, 0)
    balanced(api)


# ---------------------------------------------------------------- L16: hoàn khi phụ huynh đề nghị
@pytest.mark.parametrize("amount, status", [(1, 200), (299_999, 200), (300_000, 200), (300_001, 409)])
def test_hoan_du_cho_tre_dang_hoc_tren_bien(api, amount, status):
    tre = child(api)
    receipt = receive(api, tre, 300_000)["id"]
    paper = voucher(api, tre, "Hoàn số dư có", amount, approve=False, phieuGoc=receipt)
    assert left(api, receipt) == 300_000, "Chứng từ chưa duyệt chưa được đổi số dư"
    if status != 200:
        api.refused(409, "bgh", "13", "voucher_decide", {"id": paper, "quyet_dinh": APPROVE})
        return
    assert approve(api, paper).status == 200
    assert left(api, receipt) == 300_000 - amount
    row = api.get("CHUNG_TU_DIEU_CHINH", paper)
    assert row["nguoi_duyet"] and row["nguoi_duyet"] != row["nguoi_lap"]
    assert api.get("PHIEU_THU", receipt)["so_tien"] == 300_000, "Biên lai gốc giữ nguyên"
    balanced(api)


@pytest.mark.parametrize("reason", [None, "", "   "])
def test_hoan_du_phai_ghi_ly_do(api, reason):
    """Đề nghị của phụ huynh là căn cứ hoàn, nên chứng từ phải ghi lý do."""
    tre = child(api)
    body = {"tre": tre, "loai": "Hoàn số dư có", "so_tien": 1000, "phieuGoc": receive(api, tre, 300_000)["id"]}
    api.refused(400, "kt", "13", "voucher", body if reason is None else {**body, "ly_do": reason}, field="ly_do")


def test_tu_choi_hoan_du_giu_nguyen_so_du(api):
    tre = child(api)
    receipt = receive(api, tre, 300_000)["id"]
    paper = voucher(api, tre, "Hoàn số dư có", 300_000, approve=False, phieuGoc=receipt)
    assert approve(api, paper, REJECT).status == 200
    assert left(api, receipt) == 300_000 and uses(api, tre) == []


def test_hoan_du_nhieu_lan_khong_vuot(api):
    tre = child(api)
    receipt = receive(api, tre, 300_000)["id"]
    papers = [voucher(api, tre, "Hoàn số dư có", 200_000, approve=False, phieuGoc=receipt) for _ in range(2)]
    assert [approve(api, paper).status for paper in papers] == [200, 409]
    assert left(api, receipt) == 100_000
    balanced(api)


def test_bien_lai_khong_du_thi_khong_hoan(api):
    tre = child(api)
    bill(api, tre, OCT, step=3)
    receipt = receive(api, tre, OCTOBER)["id"]
    paper = voucher(api, tre, "Hoàn số dư có", 1, approve=False, phieuGoc=receipt)
    api.refused(409, "bgh", "13", "voucher_decide", {"id": paper, "quyet_dinh": APPROVE})


def test_hoan_chenh_lech_van_can_quyet_dinh_thoi_hoc(api):
    """Chỉ số dư có mới hoàn theo đề nghị; hoàn học phí của khoản vẫn cần trẻ thôi học."""
    tre = child(api)
    charge = charges(api, bill(api, tre, OCT, step=3))["Học phí"]["id"]
    receipt = receive(api, tre, OCTOBER)["id"]
    paper = voucher(api, tre, "Hoàn chênh lệch thôi học", 1000, approve=False, khoanGoc=charge, phieuGoc=receipt)
    api.refused(409, "bgh", "13", "voucher_decide", {"id": paper, "quyet_dinh": APPROVE})


# ---------------------------------------------------------------- L16 và L26 gặp nhau
def test_hoan_truoc_roi_phat_hanh(api):
    tre = child(api)
    receipt = receive(api, tre, 300_000)["id"]
    voucher(api, tre, "Hoàn số dư có", 100_000, phieuGoc=receipt)
    api.at("2026-11-02", "08:00")
    bill(api, tre, NOV, step=3)
    assert debt(api, tre) == NOVEMBER - 200_000 and left(api, receipt) == 0
    balanced(api)


def test_phat_hanh_khi_phieu_hoan_con_cho_duyet(api):
    """ERD: hoàn không vượt số dư còn lại tại lúc duyệt. Dư đã trừ vào bảng mới thì phiếu chờ bị chặn, từ chối được."""
    tre = child(api)
    receipt = receive(api, tre, 300_000)["id"]
    paper = voucher(api, tre, "Hoàn số dư có", 300_000, approve=False, phieuGoc=receipt)
    api.at("2026-11-02", "08:00")
    bill(api, tre, NOV, step=3)
    api.refused(409, "bgh", "13", "voucher_decide", {"id": paper, "quyet_dinh": APPROVE})
    assert approve(api, paper, REJECT).status == 200
    assert debt(api, tre) == NOVEMBER - 300_000
    balanced(api)


def test_hoan_phan_du_con_lai_sau_khi_tru(api):
    tre, receipt, _ = prepaid(api, NOVEMBER + 300_000)
    voucher(api, tre, "Hoàn số dư có", 300_000, phieuGoc=receipt)
    assert left(api, receipt) == 0 and debt(api, tre) == 0
    balanced(api)


# ---------------------------------------------------------------- màn hình và nâng cấp CSDL
def test_man_hinh_ke_toan_thay_phan_da_tru(api):
    tre, receipt, key = prepaid(api, 300_000)
    tuition = charges(api, key)["Học phí"]["id"]
    row = next(row for row in api.panel("kt", "12", "debts") if row["id"] == tuition)
    assert (row["da_can_tru"], row["con_no"]) == (300_000, HP - 300_000)
    row = next(row for row in api.panel("kt", "13", "credit") if row["phieuNguon"] == receipt)
    assert (row["da_su_dung_du"], row["du_con_lai"]) == (300_000, 0)


def test_man_hinh_khong_hien_phan_bo_am(api):
    tre, _, key = prepaid(api, NOVEMBER)
    voucher(api, tre, "Điều chỉnh khoản", 200_000, khoanGoc=charges(api, key)["Học phí"]["id"], chieu_dieu_chinh="Giảm")
    assert all(row["so_tien"] >= 0 for row in api.panel("kt", "13", "allocations"))


def test_nang_cap_csdl_cu_thay_luat_du_co(api, tmp_path):
    """CSDL đã phát còn view và trigger cũ: mở lại thì được thay, chạy lần hai không đổi gì."""
    from src.infrastructure.schema import prepare_database
    old = tmp_path / "cu.db"
    old.write_bytes(api.template)
    read = "SELECT name,sql FROM sqlite_schema WHERE type IN ('view','trigger')"
    with closing(sqlite3.connect(old)) as db, db:
        current = dict(db.execute(read))
        db.execute("DROP VIEW PHIEU_HIEU_LUC")
        db.execute("CREATE VIEW PHIEU_HIEU_LUC AS SELECT id,so_tien AS so_thu,0 AS du_con_lai FROM PHIEU_THU")
        for name, table in (("kiem_tra_su_dung", "SU_DUNG_SO_DU_CO"), ("kiem_tra_but_toan_phan_bo", "BUT_TOAN_PHAN_BO")):
            db.execute(f"DROP TRIGGER {name}")
            db.execute(f"CREATE TRIGGER {name} BEFORE INSERT ON {table} BEGIN SELECT RAISE(ABORT, 'Luật cũ'); END")
    settings = dataclasses.replace(api.settings.database, path=old)
    for _ in range(2):
        assert prepare_database(settings) == "upgraded"
        with closing(sqlite3.connect(old)) as db:
            assert dict(db.execute(read)) == current
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
