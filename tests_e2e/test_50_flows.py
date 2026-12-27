"""Luồng nối nhiều màn hình, mọi bước đều làm trên trình duyệt."""
import pytest
from cases import APPROVE, INTAKE, NOV, OCT, WED, attendance_of, charges, children_of, group, intake_body, meal_on
from playwright.sync_api import expect

pytestmark = pytest.mark.p0


def test_one_school_day_from_arrival_to_the_food_refund(web, api):
    """MH-08 đón → MH-09 khóa → MH-11 chốt, giao, nhận → MH-12 đối soát tiền ăn → MH-13 thu tiền."""
    present, absent = children_of(api, "A", WED)[-2:]
    api.at(WED, "07:40")
    teacher = web.screen("gv", "08", tab="checkin")
    assert teacher.start_arrival(present).submit().status == 200
    teacher.drawer.expect_closed()

    api.at(WED, "08:30")
    assert api.app.capture_handover(WED, "08:30") is not False
    api.at(WED, "09:00")
    attendance = web.screen("gv", "09")
    assert attendance.perform("lock", {"lop": group(api, "A")}).status == 200
    attendance.expect_done("Đã chốt điểm danh lớp A.")
    assert attendance_of(api, present)["ket_qua"] == "Có mặt"
    assert attendance_of(api, absent)["ket_qua"] == "Chờ xác minh"

    api.at(WED, "09:15")
    meals, kitchen = web.screen("gv", "11"), web.screen("bep", "11")
    assert meals.perform("meal_count", {"lop": group(api, "A"), "bua": meal_on(api)}).status == 200
    meals.expect_done()
    count = api.row("SELECT * FROM CHOT_SUAT ORDER BY id DESC")
    assert count["so_ban_dau"] == 1
    assert kitchen.perform("meal_send", {"bangChot": count["id"], "thuc_giao": 1}).status == 200
    kitchen.expect_done()
    assert meals.perform("meal_receive", {"bangChot": count["id"], "thuc_nhan": 1}).status == 200
    meals.expect_done()

    cashier, head = web.screen("kt", "12"), web.screen("bgh", "12")
    keys = {}
    for tre in (present, absent):
        assert cashier.perform("bill", {"tre": tre, "ky": NOV}).status == 200
        cashier.expect_done()
        keys[tre] = api.value("SELECT max(id) FROM BANG_PHAI_THU")
        assert cashier.perform("reconcile", {"id": keys[tre], "kyGoc": OCT}).status == 200
        cashier.expect_done()
    days = {tre: api.value("SELECT ngay_co_mat FROM DOI_SOAT_TIEN_AN WHERE tre=? ORDER BY id DESC", tre) for tre in keys}
    assert days[present] == days[absent] + 1, "Ngày Có mặt vừa khóa phải vào đối soát tiền ăn"

    bill = keys[present]
    assert cashier.perform("bill_submit", {"id": bill}).status == 200
    cashier.expect_done()
    assert head.perform("bill_decide", {"id": bill, "quyet_dinh": APPROVE}).status == 200
    head.expect_done()
    assert cashier.perform("bill_publish", {"id": bill}).status == 200
    cashier.expect_done()
    due = sum(row["so_tien"] for row in charges(api, bill).values())
    payment = web.screen("kt", "13")
    body = {"tre": present, "so_bien_lai": "BL-E2E", "so_tien": due, "phuong_thuc": "Tiền mặt"}
    assert payment.perform("receipt", body).status == 200
    payment.expect_done("Đã phát hành biên lai BL-E2E")
    code = api.get("TRE", present)["ma"]
    assert sum(row["con_no"] for row in api.panel("kt", "13", "debts") if row["ma"] == code) == 0


def test_new_child_from_registration_to_the_first_arrival(web, api):
    """MH-04 tiếp nhận → duyệt → MH-05 xếp lớp → duyệt → MH-08 giáo viên thấy và ghi đón ngày đầu."""
    clerk, head = web.screen("vp", "04"), web.screen("bgh", "04")
    assert clerk.perform("intake_submit", intake_body()).status == 200
    clerk.drawer.expect_closed()
    intake = api.value("SELECT max(id) FROM DOT_TIEP_NHAN")
    assert head.perform("intake_decide", {"id": intake, "quyet_dinh": APPROVE}).status == 200
    head.expect_done()
    tre = api.value("SELECT id FROM TRE WHERE ma=?", INTAKE["ma_tre"])

    placing, placed = web.screen("vp", "05", tab="unassigned"), web.screen("bgh", "05")
    start = api.get("DOT_TIEP_NHAN", intake)["ngay_du_kien"]
    body = {"tre": tre, "loai": "Xếp mới", "lop": group(api, "B"), "tu_ngay": start, "ly_do": "Nhập học"}
    assert placing.perform("placement", body).status == 200
    placing.expect_done()
    key = api.value("SELECT max(id) FROM LICH_SU_XEP_LOP")
    assert placed.perform("placement_decide", {"id": key, "quyet_dinh": APPROVE}).status == 200
    placed.expect_done()

    api.at(start, "07:40")
    teacher = web.screen("gv2", "08", tab="checkin")
    expect(teacher.child(tre)).to_have_count(1)
    reply = teacher.start_arrival(tre).submit()
    assert reply.status == 200, reply.text()
