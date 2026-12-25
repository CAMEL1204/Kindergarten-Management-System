"""MH-06 nhân sự, MH-07 phân công (UC-04, UC-05, UAT NS01–NS03, PC01–PC04)."""
import pytest
from cases import (CASES, STAFF, group, line_of, new_leave, new_line, new_plan, new_staff, staff, staff_change)
from harness import PASSWORD
from playwright.sync_api import expect

pytestmark = pytest.mark.p1


# ---- hồ sơ nhân sự ----
@pytest.mark.parametrize("changes", [{"ma": "GV01"}, {"so_giay": "TRÙNG"}], ids=["trùng mã", "trùng giấy tờ"])
def test_duplicate_staff_is_refused(web, api, changes):
    """QT-NS-01: trùng mã hoặc giấy tờ tùy thân thì dùng lại hồ sơ cũ."""
    new_staff(api, number=88)
    body = {**STAFF, **({"so_giay": "NS88"} if "so_giay" in changes else changes)}
    screen = web.screen("vp", "06")
    before = api.snapshot()
    assert screen.perform("staff", body).status in (400, 409)
    screen.drawer.expect_error()
    assert api.snapshot() == before
    assert screen.drawer.fill(STAFF).submit().status == 200


def test_new_staff_can_teach_only_after_confirmation(web, api):
    """NS01: chỉ người đã được xác nhận mới vào danh sách chọn của MH-07."""
    person = new_staff(api, degree=True)
    option = f'option[value="{person}"]'
    planner = web.screen("vp", "07")
    expect(planner.start_primary("schedule").field("giaoVien").locator(option)).to_have_count(0)
    clerk = web.screen("vp", "06")
    body = {"nhanSu": person, "trang_thai": "Đang làm", "tu_ngay": "2026-10-12", "can_cu": "Quyết định tiếp nhận"}
    assert clerk.perform("staff_change", body).status == 200
    clerk.expect_done()
    head = web.screen("bgh", "06")
    assert head.perform("staff_confirm", {"id": api.value("SELECT max(id) FROM BIEN_DONG_NHAN_SU")}).status == 200
    head.expect_done()
    expect(planner.start_primary("schedule").field("giaoVien").locator(option)).to_have_count(1)


@pytest.mark.parametrize("end,status", [("2026-10-23", 409), ("2026-10-26", 200)], ids=["5 ngày làm việc", "6 ngày làm việc"])
def test_long_leave_starts_from_six_working_days(web, api, end, status):
    """UC-04, ca Nghỉ ngắn ghi nhầm vào NV04: tối đa 5 ngày làm việc thì gửi đơn nghỉ ngắn ở NV05."""
    screen = web.screen("vp", "06")
    body = {"nhanSu": staff(api, "GV03"), "trang_thai": "Tạm nghỉ", "tu_ngay": "2026-10-19", "den_ngay": end, "can_cu": "Giấy viện"}
    before = api.snapshot()
    assert screen.perform("staff_change", body).status == status
    if status == 200:
        screen.expect_done()
    else:
        screen.drawer.expect_error()
        assert api.snapshot() == before


@pytest.mark.parametrize("day,open_", [("2026-10-16", True), ("2026-10-19", False), ("2026-10-30", False), ("2026-11-02", True)])
def test_account_follows_the_long_leave(web, api, day, open_):
    """UC-01, ca Khóa khi tạm nghỉ: khóa từ ngày đầu, mở lại từ ngày trở lại."""
    staff_change(api, staff(api, "GV03"), "Tạm nghỉ", "2026-10-19", "2026-10-30")
    api.at(day, "07:30")
    username = api.value("SELECT ten_dang_nhap FROM TAI_KHOAN WHERE nhanSu=?", staff(api, "GV03"))
    entry = web.guest().open().login(username, PASSWORD)
    if open_:
        entry.expect_screen("08")
    else:
        expect(entry.message).to_be_visible()
        assert entry.token() is None


@pytest.mark.parametrize("day,listed", [("2026-11-08", 0), ("2026-11-09", 1), ("2026-12-09", 1)])
def test_certificate_is_flagged_thirty_days_before_it_expires(web, api, day, listed):
    """UC-04, ca Chứng chỉ sắp hết hạn: hết hạn 09/12/2026 thì vào danh sách từ 09/11/2026."""
    api.ok("vp", "06", "credential", {"nhanSu": staff(api, "GV01"), "so_hieu": "SCC-77", "loai": "Chứng chỉ sơ cấp cứu",
                                      "ngay_cap": "2024-12-09", "han_dung": "2026-12-09", "doi_chieu": "Đã đối chiếu"})
    api.at(day, "08:00")
    screen = web.screen("vp", "06", tab="staff_follow_up")
    expect(screen.row("sơ cấp cứu")).to_have_count(listed)


# ---- đơn nghỉ ngắn ----
@pytest.mark.parametrize("start,end,status", [
    ("2026-10-19", "2026-10-19", 200), ("2026-10-19", "2026-10-23", 200), ("2026-10-19", "2026-10-25", 200),
    ("2026-10-19", "2026-10-26", 409), ("2026-10-20", "2026-10-19", 400), ("2026-10-24", "2026-10-25", 409)],
    ids=["1 ngày", "5 ngày", "5 ngày kèm cuối tuần", "6 ngày", "ngày ngược", "chỉ cuối tuần"])
def test_short_leave_limit(web, api, start, end, status):
    """QT-PC-06: đơn nghỉ ngắn tối đa 5 ngày làm việc."""
    screen = web.screen("gv", "07")
    before = api.snapshot()
    reply = screen.perform("leave", {"tu_ngay": start, "den_ngay": end, "ly_do": "Việc gia đình"})
    assert (reply.status == 200) is (status == 200), reply.text()
    if status == 200:
        screen.expect_done()
    else:
        screen.drawer.expect_error()
        assert api.snapshot() == before


def test_touching_leaves_are_added_together(web, api):
    """Đơn 19–23/10 đã duyệt, đơn mới từ 26/10 chỉ cách cuối tuần: cộng thành 6 ngày, bị chặn."""
    new_leave(api, start="2026-10-19", end="2026-10-23")
    screen = web.screen("gv", "07")
    assert screen.perform("leave", {"tu_ngay": "2026-10-26", "den_ngay": "2026-10-26", "ly_do": "Thêm một ngày"}).status == 409
    screen.drawer.expect_error()


# ---- phân công ----
def test_clashing_shift_is_refused_and_names_the_class(web, api):
    """QT-PC-02, UC-05 ca Trùng ca: báo tên lớp và ca đang trùng."""
    teacher = line_of(api, "C")["giaoVien"]
    plan = new_plan(api)
    screen = web.screen("vp", "07")
    drawer = screen.start("assignment", {}).fill({
        "lop": group(api, "A"), "giaoVien": teacher, "phuongAn": plan, "vai_tro": "Phụ lớp", "ca": "Ngày", "bat_dau": "07:00",
        "ket_thuc": "17:30", "tu_ngay": "2026-11-02"})
    before = api.snapshot()
    assert drawer.submit().status == 409
    assert "C" in drawer.expect_error()
    assert api.snapshot() == before


@pytest.mark.parametrize("start,status", [("12:00", 200), ("11:59", 409)], ids=["nối ca", "chồng 1 phút"])
def test_shift_boundary(web, api, start, status):
    """Ca 07:00–12:00 và ca từ 12:00 không chồng nhau; sớm hơn một phút thì chồng."""
    person, plan = new_staff(api, teaching=True, degree=True), new_plan(api)
    new_line(api, plan, person, "A", bat_dau="07:00", ket_thuc="12:00", ca="Sáng")
    screen = web.screen("vp", "07")
    drawer = screen.start("assignment", {}).fill({
        "lop": group(api, "B"), "giaoVien": person, "phuongAn": plan, "vai_tro": "Phụ lớp", "ca": "Chiều", "bat_dau": start,
        "ket_thuc": "17:30", "tu_ngay": "2026-11-02"})
    assert drawer.submit().status == status


def test_homeroom_swap_warns_then_submits_when_both_lines_exist(web, api):
    """UC-05 bước 3: hai lớp đổi chủ nhiệm cho nhau thì dòng đầu được lưu kèm cảnh báo, đủ hai dòng mới trình được."""
    day = "2026-11-02"
    a, b = line_of(api, "A", day)["giaoVien"], line_of(api, "B", day)["giaoVien"]
    plan = new_plan(api)
    screen = web.screen("vp", "07")
    line = {"phuongAn": plan, "vai_tro": "Chủ nhiệm", "ca": "Ngày", "bat_dau": "07:00", "ket_thuc": "17:30", "tu_ngay": day}
    old = {code: line_of(api, code, day)["id"] for code in ("A", "B")}
    drawer = screen.start("assignment", {}).fill({**line, "lop": group(api, "A"), "giaoVien": b, "thayThe": old["A"]})
    assert drawer.submit().status == 200
    screen.drawer.expect_closed()
    screen.expect_message("Trùng ca")  # Đã lưu kèm lời cảnh báo.
    drawer = screen.start("plan_submit", {"id": plan})
    assert drawer.submit().status == 409
    drawer.expect_error()
    drawer = screen.start("assignment", {}).fill({**line, "lop": group(api, "B"), "giaoVien": a, "thayThe": old["B"]})
    assert drawer.submit().status == 200
    screen.drawer.expect_closed()
    assert screen.start("plan_submit", {"id": plan}).submit().status == 200
    screen.expect_done()


def test_returned_plan_needs_an_opinion_and_goes_back_to_draft(web, api):
    plan = new_plan(api)
    new_line(api, plan, new_staff(api, teaching=True, degree=True))
    api.ok("vp", "07", "plan_submit", {"id": plan})
    head = web.screen("bgh", "07")
    drawer = head.start("plan_decide", {"id": plan}).fill({"quyet_dinh": "Từ chối"})
    drawer.save.click()
    drawer.expect_error()
    assert drawer.fill({"y_kien": "Thiếu giáo viên phụ"}).submit().status == 200
    head.expect_done()
    assert api.get("PHUONG_AN_PHAN_CONG", plan)["trang_thai"] == "Nháp"


# ---- quyền trên lớp theo phân công ----
def classes_on(web, api, role, day):
    """Các lớp giáo viên thấy trên danh sách đón của MH-08 vào ngày `day`."""
    api.at(day, "08:00")
    screen = web.screen(role, "08", tab="checkin")
    return {text.rsplit("Lớp ", 1)[1].strip() for text in screen.page.locator("#api-rows td.child small").all_inner_texts()
            if "Lớp " in text}


@pytest.mark.parametrize("day,role,classes", [
    ("2026-10-14", "gv", {"A"}), ("2026-10-15", "gv2", {"B"}), ("2026-10-16", "gv2", set()), ("2026-10-19", "gv2", {"B"}),
    ("2026-10-16", "gv3", {"C"})],
    ids=["A", "trước nghỉ", "ngày nghỉ", "sau nghỉ", "C"])
def test_teacher_sees_own_class_except_on_leave(web, api, day, role, classes):
    """QT-PC-04: GV Hà (lớp B) có đơn nghỉ đã duyệt ngày 16/10 nên riêng ngày đó không có lớp."""
    assert classes_on(web, api, role, day) == classes


@pytest.mark.parametrize("day,classes", [("2026-11-01", {"A"}), ("2026-11-02", set())], ids=["D-1", "D"])
def test_old_homeroom_loses_the_class_on_the_effective_day(web, api, day, classes):
    """PC04 bước 3: đổi chủ nhiệm lớp A từ 02/11, người cũ giữ lớp tới hết 01/11."""
    plan = new_plan(api)
    new_line(api, plan, new_staff(api, teaching=True, degree=True), role="Chủ nhiệm", start="2026-11-02",
             thayThe=line_of(api, "A", "2026-11-02")["id"])
    api.ok("vp", "07", "plan_submit", {"id": plan})
    api.ok("bgh", "07", "plan_decide", {"id": plan, "quyet_dinh": "Đã duyệt"})
    assert classes_on(web, api, "gv", day) == classes


def test_old_opinion_is_not_offered_for_the_next_decision(web, api):
    """E02: phương án bị trả lại rồi trình lại thì ý kiến lần sau phải do người duyệt nhập mới."""
    _, body = CASES["07", "plan_decide"](api)
    api.ok("bgh", "07", "plan_decide", {"id": body["id"], "quyet_dinh": "Từ chối", "y_kien": "Thiếu giáo viên lớp A"})
    api.ok("vp", "07", "plan_submit", {"id": body["id"]})
    drawer = web.screen("bgh", "07").start("plan_decide", body)
    expect(drawer.field("y_kien")).to_have_value("")
