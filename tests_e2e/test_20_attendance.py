"""MH-09 chuyên cần, MH-11 suất ăn (UC-13, UC-14, UC-15, UAT CC01–CC04, SA02–SA03)."""
import pytest
from cases import (WED, arrive, attendance_of, batch, child, children_of, group, lock, meal_adjust, meal_on)
from playwright.sync_api import expect

pytestmark = pytest.mark.p1


def day_row(api, code="A", day=WED):
    return api.row("SELECT * FROM NGAY_LOP WHERE lop=? AND ngay_hoc=?", group(api, code), day)


# ---- khóa ngày ----
@pytest.mark.parametrize("hour,open_", [("08:59", False), ("09:00", True), ("09:01", True)])
def test_lock_around_the_milestone(web, api, hour, open_):
    """Trước mốc chưa có nút chốt; máy chủ từ chối yêu cầu gửi thẳng ở test_26_handoff.py của tests_backend."""
    arrive(api, child(api))
    api.at(WED, hour)
    screen = web.screen("gv", "09")
    expect(screen.lock_buttons).to_have_count(int(open_))
    if open_:
        reply = screen.perform("lock", {"lop": group(api, "A")})
        assert reply.status == 200, reply.text()
        screen.expect_done("Đã chốt điểm danh lớp A.")
        assert day_row(api)["luc_khoa_ngay"]
    else:
        assert not (day_row(api) or {}).get("luc_khoa_ngay")


@pytest.mark.parametrize("hour,state", [("08:59", "Chưa khóa"), ("09:00", "Đã khóa")])
def test_period_locks_itself_on_the_last_school_day(web, api, hour, state):
    """F1.3.4, QT-DD-07: không có nút khóa kỳ; người duyệt thấy kỳ tự khóa lúc 09:00 thứ sáu 30/10."""
    api.at("2026-10-30", hour)
    screen = web.screen("cc", "09")
    screen.lookup("period_status")
    row = screen.row("A").filter(has_text="Tháng · 10/2026")
    expect(row).to_have_count(1)
    expect(row).to_contain_text(state)


def test_lock_lists_the_unverified_children_and_can_be_left(web, api):
    """CC04 bước 4: hộp xác nhận nêu trẻ cần kiểm tra. Quay lại thì chưa ghi gì, chốt xong thì hết nút."""
    api.at(WED, "09:00")
    screen = web.screen("gv", "09")
    before = api.snapshot()
    drawer = screen.start("lock", {"lop": group(api, "A")})
    for tre in children_of(api, "A", WED):
        expect(drawer.body).to_contain_text(api.get("TRE", tre)["ho_ten"])
    drawer.body.get_by_role("button", name="Quay lại kiểm tra").click()
    drawer.expect_closed()
    assert api.snapshot() == before
    assert screen.perform("lock", {"lop": group(api, "A")}).status == 200
    screen.expect_done("Đã chốt điểm danh lớp A.")
    expect(screen.lock_buttons).to_have_count(0)
    assert day_row(api)["luc_khoa_ngay"]


def test_lock_button_is_only_for_the_teacher(web, api):
    api.at(WED, "09:00")
    screen = web.screen("cc", "09")
    expect(screen.lock_buttons).to_have_count(0)
    expect(screen.page.locator("[data-notice]")).to_have_count(0)


def test_day_is_locked_only_once(web, api):
    api.at(WED, "09:00")
    drawer = web.screen("gv", "09").start("lock", {"lop": group(api, "A")})
    lock(api)  # Người khác vừa khóa trên máy khác.
    before = api.snapshot()
    assert drawer.submit().status == 409
    drawer.expect_error()
    assert api.snapshot() == before


def test_double_click_on_the_confirmation_locks_once(web, api):
    api.at(WED, "09:00")
    screen = web.screen("gv", "09")
    sent = []
    screen.page.on("request", lambda request: request.method == "POST" and sent.append(request.url))
    screen.start("lock", {"lop": group(api, "A")}).save.dblclick()
    screen.expect_done("Đã chốt điểm danh lớp A.")
    assert len(sent) == 1
    assert api.count("NGAY_LOP", "lop=? AND ngay_hoc=? AND luc_khoa_ngay IS NOT NULL", group(api, "A"), WED) == 1


# ---- kết luận vắng ----
@pytest.mark.parametrize("result", ["Vắng có phép", "Vắng không phép"])
def test_teacher_concludes_an_absence_before_the_lock(web, api, result):
    tre = child(api)
    api.at(WED, "08:40")
    screen = web.screen("gv", "09")
    assert screen.perform("absence_conclude", {"tre": tre, "ket_qua": result, "can_cu": "Đã gọi mẹ"}).status == 200
    screen.expect_done()
    assert attendance_of(api, tre)["ket_qua"] == result


def test_locked_day_has_no_conclusion_button(web, api):
    """UC-13: sau 09:00 giáo viên không sửa trực tiếp, chỉ gửi đề nghị."""
    tre = child(api)
    lock(api)
    screen = web.screen("gv", "09", tab="not_arrived")
    expect(screen.page.locator('[data-office-action="absence_conclude"]')).to_have_count(0)
    drawer = screen.open_record("attendance", attendance_of(api, tre)["id"])
    expect(drawer.action("attendance_request")).to_be_visible()


# ---- điều chỉnh sau khóa ----
@pytest.fixture
def waiting(api):
    """Người trực ghi đón lúc 09:10 sau khi khóa: hệ thống tự lập đề nghị đổi sang Có mặt."""
    tre = child(api)
    lock(api)
    trip = arrive(api, tre, "09:10", role="truc")
    api.at(WED, "09:30")
    request = api.value("SELECT max(id) FROM DE_NGHI_DIEU_CHINH")
    return tre, trip, request


def test_approved_request_changes_the_result(web, api, waiting):
    tre, _, request = waiting
    screen = web.screen("cc", "09")
    assert attendance_of(api, tre)["ket_qua"] == "Chờ xác minh"
    assert screen.perform("attendance_decide", {"id": request, "quyet_dinh": "Đã duyệt"}).status == 200
    screen.expect_done()
    record = attendance_of(api, tre)
    assert (record["ket_qua"], record["den_muon"]) == ("Có mặt", 1)


def test_rejected_request_keeps_the_result_and_the_typed_reason(web, api, waiting):
    tre, _, request = waiting
    screen = web.screen("cc", "09")
    body = {"id": request, "quyet_dinh": "Từ chối", "ly_do": "Chưa thấy trẻ ở lớp"}
    assert screen.perform("attendance_decide", body).status == 200
    screen.expect_done()
    assert attendance_of(api, tre)["ket_qua"] == "Chờ xác minh"
    assert "Chưa thấy trẻ ở lớp" in str(api.get("DE_NGHI_DIEU_CHINH", request))


def test_request_cannot_be_decided_twice_from_an_old_screen(web, api, waiting):
    _, _, request = waiting
    screen = web.screen("cc", "09")
    drawer = screen.start("attendance_decide", {"id": request}).fill({"quyet_dinh": "Từ chối", "ly_do": "Sai trẻ"})
    api.ok("cc", "09", "attendance_decide", {"id": request, "quyet_dinh": "Đã duyệt"})
    before = api.snapshot()
    assert drawer.submit().status == 409
    drawer.expect_error()
    assert api.snapshot() == before


def test_request_based_on_a_cancelled_arrival_cannot_be_approved(web, api, waiting):
    """UC-14, ca Lượt đón đã bị hủy: không duyệt được, chỉ từ chối được."""
    tre, trip, request = waiting
    api.ok("truc", "08", "cancel", {"id": trip, "ly_do": "Ghi nhầm trẻ"})
    if api.get("DE_NGHI_DIEU_CHINH", request)["trang_thai"] == "Chờ duyệt":
        screen = web.screen("cc", "09")
        drawer = screen.start("attendance_decide", {"id": request}).fill({"quyet_dinh": "Đã duyệt"})
        assert drawer.submit().status == 409
        drawer.expect_error()
    assert attendance_of(api, tre)["ket_qua"] == "Chờ xác minh"


# ---- chốt suất ----
@pytest.mark.parametrize("hour,open_", [("09:14", False), ("09:15", True)])
def test_lunch_count_around_the_milestone(web, api, hour, open_):
    """Nút chốt chỉ có từ mốc chốt và mất khi đã chốt. Máy khác còn mở biểu mẫu cũ thì bị từ chối."""
    for tre in children_of(api, "A", WED)[:3]:
        arrive(api, tre)
    api.at(WED, hour)
    screen = web.screen("gv", "11", tab="batches")
    button = screen.page.locator("#api-meal-count")
    expect(button).to_be_visible(visible=open_)
    if not open_:
        assert not api.count("CHOT_SUAT", "bua=?", meal_on(api))
        return
    body = {"lop": group(api, "A"), "bua": meal_on(api)}
    late = web.screen("gv", "11").start("meal_count", {}).fill(body)
    reply = screen.start("meal_count", {}).fill(body).submit()
    assert reply.status == 200, reply.text()
    screen.expect_done()
    expect(screen.table_rows).to_have_count(1)
    expect(button).to_be_hidden()
    assert api.value("SELECT so_ban_dau FROM CHOT_SUAT ORDER BY id DESC") == 3
    before = api.snapshot()
    assert late.submit().status == 409  # Mỗi lớp chốt một bữa đúng một lần.
    late.expect_error()
    assert api.snapshot() == before


def due(api, key):
    return next(row["can_giao"] for row in api.panel("bep", "11", "batches") if row["id"] == key)


def test_zero_portions_then_one_more_until_delivery(web, api):
    """SA03 bước 1: chốt 0, xin +1, bếp xác nhận 1, giao 1, nhận 1; số chốt gốc vẫn là 0."""
    key = batch(api, present=0)
    teacher, kitchen = web.screen("gv", "11"), web.screen("bep", "11")
    body = {"bangChot": key, "chieu": "Tăng", "so_de_nghi": 1, "ly_do": "Trẻ đến muộn"}
    assert teacher.perform("meal_adjust", body).status == 200
    teacher.expect_done()
    kitchen.open(tab="batches", record=key)
    expect(kitchen.page.locator('[data-office-action="meal_send"]')).to_have_count(0)  # Còn đề nghị chờ thì chưa giao.
    request = api.value("SELECT max(id) FROM DIEU_CHINH_SUAT")
    assert kitchen.perform("meal_confirm", {"id": request, "so_xac_nhan": 1}).status == 200
    kitchen.expect_done()
    assert due(api, key) == 1
    assert kitchen.perform("meal_send", {"bangChot": key, "thuc_giao": 1}).status == 200
    kitchen.expect_done()
    assert teacher.perform("meal_receive", {"bangChot": key, "thuc_nhan": 1}).status == 200
    teacher.expect_done()
    assert api.get("CHOT_SUAT", key)["so_ban_dau"] == 0


@pytest.mark.parametrize("confirmed,status,left", [(0, 200, 3), (1, 200, 4), (2, 200, 5), (3, 409, 3)],
                         ids=["từ chối", "một phần", "toàn bộ", "quá số xin"])
def test_kitchen_confirms_part_of_a_request(web, api, confirmed, status, left):
    key = batch(api)
    request = meal_adjust(api, key, 2)
    screen = web.screen("bep", "11")
    drawer = screen.start("meal_confirm", {"id": request}).fill({"so_xac_nhan": confirmed})
    assert drawer.submit().status == status
    if status == 200:
        screen.expect_done()
    else:
        drawer.expect_error()
    assert due(api, key) == left


@pytest.mark.parametrize("second,status", [(1, 200), (2, 409)], ids=["vừa hết", "quá một suất"])
def test_reduction_never_goes_below_what_is_left(web, api, second, status):
    """UC-15, ca Giảm sau một lần giảm: chốt 3, đã giảm 2, còn 1."""
    key = batch(api)
    api.ok("bep", "11", "meal_confirm", {"id": meal_adjust(api, key, 2, "Giảm"), "so_xac_nhan": 2})
    teacher = web.screen("gv", "11")
    drawer = teacher.start("meal_adjust", {"bangChot": key})
    reply = drawer.fill({"chieu": "Giảm", "so_de_nghi": second, "ly_do": "Về sớm"}).submit()
    if reply.status == 200:  # Có thể chặn lúc xin hoặc lúc bếp xác nhận.
        teacher.expect_done()
        kitchen = web.screen("bep", "11")
        request = api.value("SELECT max(id) FROM DIEU_CHINH_SUAT")
        reply = kitchen.start("meal_confirm", {"id": request}).fill({"so_xac_nhan": second}).submit()
    assert reply.status == status, reply.text()
    assert due(api, key) == (0 if status == 200 else 1)


def test_missing_portion_needs_a_reason(web, api):
    """UC-15, ca Thiếu suất: cần giao 3, giao 2, nhận 2 thì phải ghi nguyên nhân."""
    key = batch(api)
    api.ok("bep", "11", "meal_send", {"bangChot": key, "thuc_giao": 2})
    screen = web.screen("gv", "11")
    drawer = screen.start("meal_receive", {"bangChot": key}).fill({"thuc_nhan": 2})
    drawer.save.click()
    drawer.expect_error()
    assert drawer.fill({"ly_do_lech": "Bếp thiếu một suất"}).submit().status == 200
    screen.expect_done()


def test_delivery_is_recorded_once(web, api):
    key = batch(api)
    screen = web.screen("bep", "11")
    drawer = screen.start("meal_send", {"bangChot": key}).fill({"thuc_giao": 3})
    api.ok("bep", "11", "meal_send", {"bangChot": key, "thuc_giao": 3})
    before = api.snapshot()
    assert drawer.submit().status == 409
    drawer.expect_error()
    assert api.snapshot() == before
    screen.open(tab="batches", record=key)
    expect(screen.page.locator('[data-office-action="meal_send"]')).to_have_count(0)
