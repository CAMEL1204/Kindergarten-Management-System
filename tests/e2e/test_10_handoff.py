"""MH-08 đón, trả, nhận hộ, báo nghỉ, hủy lượt (UC-08, UC-09, UAT DT01–DT07)."""
import re

import pytest
from cases import (PICKUP, VERIFY, WED, absence, account, arrive, attendance_of, child, children_of, depart, enroll, group,
                   guardian, lock, new_authorization, new_guardian, pickup)
from playwright.sync_api import expect

pytestmark = pytest.mark.p0
THU = "2026-10-15"


def status_of(screen, key):
    return screen.child(key).locator("td.roster-status .badge").first


def trips(api, tre, kind="Đón", state="Hợp lệ"):
    return api.rows("""SELECT g.* FROM LUOT_GIAO_NHAN g JOIN LICH_SU_XEP_LOP x ON x.id=g.xepLop
        WHERE x.tre=? AND g.loai=? AND g.trang_thai=? AND date(g.luc_thuc_te)=? ORDER BY g.id""", tre, kind, state, WED)


# ---- đón từng trẻ ----
@pytest.mark.parametrize("hour,late", [("07:00", 0), ("08:29", 0), ("08:30", 1), ("08:59", 1)])
def test_arrival_around_the_handover_time(web, api, hour, late):
    tre = child(api)
    api.at(WED, hour)
    screen = web.screen("gv", "08", tab="checkin")
    assert screen.start_arrival(tre).submit().status == 200
    screen.expect_message(f"Đón lúc {hour}")
    expect(status_of(screen, tre)).to_have_text("Đã đón")
    expect(screen.child(tre).locator("[data-arrive]")).to_have_count(0)
    record = attendance_of(api, tre)
    assert (record["ket_qua"], record["den_muon"]) == ("Có mặt", late)


@pytest.mark.parametrize("hour", ["09:00", "10:30"])
def test_teacher_arrival_after_the_lock_changes_attendance_at_once(web, api, hour):
    tre = child(api)
    lock(api)
    api.at(WED, hour)
    screen = web.screen("gv", "08", tab="checkin")
    assert screen.start_arrival(tre).submit().status == 200
    expect(status_of(screen, tre)).to_have_text("Đã đón")
    assert attendance_of(api, tre)["ket_qua"] == "Có mặt"
    screen.main_tab("Trả")  # Trẻ đến muộn vẫn có trong danh sách trả.
    expect(screen.child(tre).locator("[data-depart]")).to_be_visible()


def test_guard_arrival_after_the_lock_only_makes_a_request(web, api):
    tre = child(api)
    lock(api)
    api.at(WED, "09:10")
    screen = web.screen("truc", "08", tab="checkin")
    assert screen.start_arrival(tre).submit().status == 200
    assert attendance_of(api, tre)["ket_qua"] != "Có mặt"
    assert api.count("DE_NGHI_DIEU_CHINH", "trang_thai='Chờ duyệt' AND sau='Có mặt'") >= 1


def test_saved_arrival_time_is_the_one_shown(web, api):
    tre = child(api)
    api.at(WED, "08:45")
    screen = web.screen("gv", "08", tab="checkin")
    drawer = screen.start_arrival(tre)
    expect(drawer.fact("Giờ đón thực tế")).to_have_text("08:45")
    assert drawer.submit().status == 200
    screen.drawer.expect_closed()
    assert trips(api, tre)[0]["luc_thuc_te"][11:16] == "08:45"


def test_child_with_absence_notice_needs_a_confirmation(web, api):
    tre = child(api)
    absence(api, tre)
    api.at(WED, "08:50")
    screen = web.screen("gv", "08", tab="checkin")
    expect(screen.child(tre)).to_contain_text("Báo nghỉ")
    expect(screen.page.locator(f'[data-pick="{tre}"]')).to_have_count(0)
    drawer = screen.start_arrival(tre)
    expect(drawer.root).to_contain_text("Trẻ có báo nghỉ")
    drawer.submit_blocked()
    assert not trips(api, tre)
    drawer.field("xac_nhan").check()
    assert drawer.submit().status == 200
    record = attendance_of(api, tre)
    assert (record["ket_qua"], record["den_muon"]) == ("Có mặt", 1)
    assert api.count("BAO_NGHI", "tre=? AND tu_ngay=? AND luc_huy IS NULL", tre, WED) == 1


def test_two_devices_cannot_record_the_same_arrival_twice(web, api):
    tre = child(api)
    api.at(WED, "07:40")
    first, second = web.screen("gv", "08", tab="checkin"), web.screen("truc", "08", tab="checkin")
    second.start_arrival(tre)
    assert first.start_arrival(tre).submit().status == 200
    assert second.drawer.submit().status == 409
    second.drawer.expect_error()
    assert len(trips(api, tre)) == 1


def test_double_click_records_one_arrival(web, api):
    tre = child(api)
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    screen.start_arrival(tre).save.dblclick()
    screen.expect_message("Đón lúc 07:40")
    assert len(trips(api, tre)) == 1 and not trips(api, tre, state="Đã hủy")


@pytest.mark.parametrize("day", ["2026-10-17", "2026-10-18"])
def test_weekend_has_no_arrival(web, api, day):
    api.at(day, "07:40")
    screen = web.screen("vp", "08")
    expect(screen.page.locator("[data-arrive]")).to_have_count(0)
    teacher = web.screen("gv", "08", tab="checkin")
    before = api.snapshot()
    if teacher.page.locator("[data-arrive]").count():
        teacher.page.locator("[data-arrive]").first.click()
        assert teacher.drawer.expect_open().submit().status == 409
        teacher.drawer.expect_error()
    assert api.snapshot() == before


@pytest.mark.parametrize("role,code", [("gv", "A"), ("gv2", "B"), ("gv3", "C")])
def test_teacher_sees_only_their_class(web, api, role, code):
    api.at(WED, "07:40")
    screen = web.screen(role, "08", tab="checkin")
    expect(screen.table_rows).to_have_count(len(children_of(api, code, WED)))
    for text in screen.page.locator("#api-rows td.child small").all_inner_texts():
        assert re.search(rf"Lớp {code}\b", text) or not text.startswith(("T0", "DEMO"))


# ---- đón nhóm ----
def test_empty_group_cannot_be_saved(web, api):
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    expect(screen.group_save).to_be_disabled()
    screen.pick(child(api))
    expect(screen.group_save).to_have_text("Ghi đón 1 trẻ")
    screen.page.locator("#api-unpick").click()
    expect(screen.group_save).to_be_disabled()


@pytest.mark.parametrize("size", [1, 8])
def test_group_arrival(web, api, size):
    keys = children_of(api, "A", WED)[:size]
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    if size == 8:
        screen.page.locator("#api-pick-all").check()
    else:
        screen.pick(*keys)
    assert screen.save_group().status == 200
    screen.expect_message(f"Đã ghi đón {size}/{size} trẻ")
    assert all(len(trips(api, key)) == 1 for key in keys)


def test_group_keeps_the_good_rows_and_explains_the_bad_one(web, api):
    """UC-08 bước 5, 8: dòng không đạt bị loại, báo lý do, các dòng khác vẫn được ghi."""
    keys = children_of(api, "A", WED)[:3]
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    screen.pick(*keys)
    arrive(api, keys[1], "07:40", role="truc")
    screen.save_group()
    screen.expect_message("Đã ghi đón 2/3 trẻ")
    expect(screen.child(keys[1])).to_contain_text("Chưa ghi")
    assert all(len(trips(api, key)) == 1 for key in keys)


def two_classes(web, api, size):
    """Người trực được giao lớp A (đủ chỉ tiêu 25) và lớp B, tổng cộng `size` trẻ chưa đón."""
    in_a, in_b = len(children_of(api, "A", WED)), len(children_of(api, "B", WED))
    for number in range(1, size - in_a - in_b + 1):
        enroll(api, "A" if number <= 25 - in_a else "B", WED, number)
    for code in ("A", "B"):
        api.ok("bgh", "01", "grant", {"taiKhoan": account(api, "gv.mai"), "quyen": 3, "lop": group(api, code),
                                      "vai_tro": "truc", "tu_ngay": WED, "bat_dau": "06:00", "den_ngay": WED,
                                      "ket_thuc": "18:00"})
    api.at(WED, "07:40")
    screen = web.screen("truc", "08", tab="checkin")
    codes = {api.get("TRE", key)["ma"] for code in ("A", "B") for key in children_of(api, code, WED)}
    assert len(codes) == size
    return screen


@pytest.mark.parametrize("size", [34, 35])
def test_largest_group(web, api, size):
    """NFR-07, UC-08: đón 35 trẻ trong một lần xác nhận."""
    screen = two_classes(web, api, size)
    expect(screen.table_rows).to_have_count(size)
    screen.page.locator("#api-pick-all").check()
    expect(screen.group_save).to_have_text(f"Ghi đón {size} trẻ")
    assert screen.save_group().status == 200
    screen.expect_message(f"Đã ghi đón {size}/{size} trẻ")
    assert api.value("SELECT count(*) FROM LUOT_GIAO_NHAN WHERE loai='Đón' AND date(luc_thuc_te)=?", WED) == size


def test_pick_all_stops_at_35(web, api):
    screen = two_classes(web, api, 36)
    screen.page.locator("#api-pick-all").click()
    expect(screen.group_save).to_have_text("Ghi đón 35 trẻ")
    expect(screen.page.locator("#api-selection")).to_contain_text("35/35")


def test_36th_child_is_refused_with_a_reason(web, api):
    screen = two_classes(web, api, 36)
    boxes = screen.page.locator("[data-pick]")
    for index in range(35):
        boxes.nth(index).check()
    boxes.nth(35).click()
    expect(boxes.nth(35)).not_to_be_checked()
    screen.expect_message("tối đa 35 trẻ")
    assert screen.save_group().status == 200
    screen.expect_message("Đã ghi đón 35/35 trẻ")


def test_group_arrival_asks_for_confirmation_with_the_list(web, api):
    """UC-08 bước 4 và screen-map MH-08: hộp xác nhận liệt kê trẻ đã chọn trước khi ghi."""
    keys = children_of(api, "A", WED)[:2]
    names = [api.get("TRE", key)["ho_ten"] for key in keys]
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    screen.pick(*keys)
    screen.group_save.click()
    dialog = screen.page.locator("dialog[open]")
    expect(dialog).to_be_visible()
    for name in names:
        expect(dialog).to_contain_text(name)
    assert not trips(api, keys[0])


def test_group_dialog_can_be_left_without_saving(web, api):
    """Quay lại hoặc phím Esc: không ghi lượt nào, trẻ vẫn được chọn."""
    keys = children_of(api, "A", WED)[:2]
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    screen.pick(*keys)
    before = api.snapshot()
    screen.open_group().get_by_role("button", name="Quay lại").click()
    expect(screen.group_dialog).to_have_count(0)
    screen.open_group()
    screen.page.keyboard.press("Escape")
    expect(screen.group_dialog).to_have_count(0)
    expect(screen.group_save).to_have_text("Ghi đón 2 trẻ")
    assert api.snapshot() == before


def test_group_note_is_kept_on_every_trip(web, api):
    """UC-08 bước 4: ghi người đưa trẻ và ghi chú chung cho cả nhóm."""
    keys = children_of(api, "A", WED)[:3]
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    screen.pick(*keys)
    assert screen.save_group("Bà ngoại đưa <b>3</b> cháu").status == 200
    screen.expect_message("Đã ghi đón 3/3 trẻ")
    assert [trips(api, key)[0]["ghi_chu"] for key in keys] == ["Bà ngoại đưa <b>3</b> cháu"] * 3


def test_group_dialog_shows_names_as_text(web, api):
    key = children_of(api, "A", WED)[0]
    api.execute("UPDATE TRE SET ho_ten=? WHERE id=?", "<img src=x onerror='window.hacked=1'>", key)
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    screen.pick(key)
    expect(screen.open_group()).to_contain_text("<img src=x")
    assert screen.page.evaluate("window.hacked") is None


def test_group_dialog_keeps_the_list_when_the_connection_drops(web, api, allow_offline):
    keys = children_of(api, "A", WED)[:2]
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    screen.pick(*keys)
    dialog = screen.open_group()
    dialog.locator('[name="ghi_chu"]').fill("Mẹ đưa")
    screen.page.context.set_offline(True)
    dialog.get_by_role("button", name="Xác nhận đón").click()
    expect(dialog.get_by_role("alert")).to_contain_text("Không kết nối được máy chủ")
    expect(dialog.locator('[name="ghi_chu"]')).to_have_value("Mẹ đưa")
    screen.page.context.set_offline(False)
    assert screen.confirm_group().status == 200
    screen.expect_message("Đã ghi đón 2/2 trẻ")
    assert [len(trips(api, key)) for key in keys] == [1, 1]


def test_group_confirm_is_sent_once(web, api):
    """Bấm xác nhận rồi Enter trong lúc chờ: chỉ một yêu cầu được gửi."""
    key = children_of(api, "A", WED)[0]
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    screen.pick(key)
    held, sent = [], []
    screen.page.on("request", lambda request: request.method == "POST" and sent.append(request.url))
    screen.page.route("**/actions/**", held.append)
    button = screen.open_group().get_by_role("button", name="Xác nhận đón")
    button.click()
    expect(button).to_be_disabled()
    screen.group_dialog.locator('[name="ghi_chu"]').press("Enter")
    assert len(sent) == 1 and len(held) == 1
    held[0].continue_()
    screen.expect_message("Đã ghi đón 1/1 trẻ")
    assert len(trips(api, key)) == 1


# ---- trả nhóm (UC-09) ----
def ready_to_leave(web, api, count, hour="16:35"):
    keys = children_of(api, "A", WED)[-count:]
    for key in keys:
        arrive(api, key, "07:35")
    api.at(WED, hour)
    return keys, web.screen("gv", "08", tab="checkout")


def test_group_departure_starts_without_a_recipient(web, api):
    """UC-09 bước 3: hộp xác nhận liệt kê người đủ điều kiện của từng trẻ, ô người nhận ban đầu để trống."""
    keys, screen = ready_to_leave(web, api, 2)
    expect(screen.group_save).to_be_disabled()
    screen.page.locator("#api-pick-all").check()
    expect(screen.group_save).to_have_text("Ghi trả 2 trẻ")
    before = api.snapshot()
    dialog = screen.open_group()
    for key in keys:
        row = screen.departure_row(key)
        expect(row).to_contain_text(api.get("TRE", key)["ho_ten"])
        expect(row).to_contain_text("Đón lúc 07:35")
        expect(row.locator('[name="nguoi"]')).to_have_value("")
        expect(row.locator('[name="gio"]')).to_have_value("16:35")
    expect(dialog.get_by_role("button", name="Xác nhận trả")).to_be_disabled()
    dialog.get_by_role("button", name="Quay lại").click()
    expect(screen.group_dialog).to_have_count(0)
    assert api.snapshot() == before


def test_group_departure_keeps_the_blocked_child_at_school(web, api):
    """UC-09 'Nhóm có dòng bị chặn': ghi trả trẻ hợp lệ, trẻ còn lại vẫn Đã đón và vẫn được chọn kèm lý do."""
    keys, screen = ready_to_leave(web, api, 2)
    screen.pick(*keys)
    dialog = screen.open_group()
    screen.fill_departure({"tre": keys[1], "gio": "16:20", "giamHo": guardian(api, keys[1])})
    expect(dialog.locator("[data-missing]")).to_contain_text("1 trẻ chưa đủ người nhận")
    expect(dialog.get_by_role("button", name="Xác nhận trả 1 trẻ")).to_be_enabled()
    assert screen.confirm_departure().status == 200
    screen.expect_message("Đã ghi trả 1/2 trẻ")
    expect(screen.child(keys[1])).to_contain_text("lúc 16:20")
    expect(screen.child(keys[0])).to_contain_text("Chưa ghi")
    expect(screen.child(keys[0])).to_contain_text("Đã đón")
    expect(screen.group_save).to_have_text("Ghi trả 1 trẻ")
    assert [len(trips(api, key, "Trả")) for key in keys] == [0, 1]


def test_group_departure_locks_an_authorization_revoked_before_the_hour(web, api):
    """Giấy bị thu hồi lúc 16:00: chọn được khi giờ giao trước đó, không chọn được từ 16:00."""
    key = children_of(api, "A", WED)[-1]
    paper = new_authorization(api, key)
    arrive(api, key, "07:35")
    api.at(WED, "16:00")
    api.ok("vp", "04", "authorization_revoke", {"id": paper, "can_cu": "Mẹ báo ngừng"})
    api.at(WED, "16:35")
    screen = web.screen("gv", "08", tab="checkout")
    screen.pick(key)
    screen.open_group()
    row = screen.departure_row(key)
    option = row.locator(f'option[value="uyQuyen:{paper}"]')
    expect(option).to_be_disabled()
    expect(row.locator("[data-hint]")).to_contain_text("không hợp lệ lúc 16:35")
    screen.fill_departure({"tre": key, "gio": "15:59", "uyQuyen": paper})
    assert screen.confirm_departure().status == 200
    screen.expect_message("Đã ghi trả 1/1 trẻ")


def test_group_departure_explains_a_malformed_hour(web, api):
    (key,), screen = ready_to_leave(web, api, 1)
    screen.pick(key)
    dialog = screen.open_group()
    screen.fill_departure({"tre": key, "gio": "8:00", "giamHo": guardian(api, key)})
    dialog.get_by_role("button", name="Xác nhận trả").click()
    expect(dialog.get_by_role("alert")).to_contain_text("HH:mm")
    expect(screen.departure_row(key).locator('[name="gio"]')).to_be_focused()
    assert not trips(api, key, "Trả")


def test_arrival_list_starts_with_the_children_not_yet_arrived(web, api):
    """UC-08 bước 2: bộ lọc mặc định là Chưa đón."""
    keys = children_of(api, "A", WED)
    arrive(api, keys[0], "07:35")
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    expect(screen.table_rows).to_have_count(len(keys) - 1)
    expect(screen.page.locator("#api-state")).to_have_value("Chưa đón")
    screen.clear_filters.click()
    expect(screen.table_rows).to_have_count(len(keys))
    screen.main_tab("Trả")
    expect(screen.table_rows).to_have_count(len(keys))


def test_child_just_recorded_stays_until_the_next_one(web, api):
    """Lọc Chưa đón: dòng vừa ghi còn hiện kết quả, ghi trẻ tiếp theo thì dòng cũ rời danh sách."""
    keys = children_of(api, "A", WED)
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    for done, key in enumerate(keys[:2]):
        assert screen.start_arrival(key).submit().status == 200
        expect(screen.child(key)).to_contain_text("Đã ghi")
        expect(screen.table_rows).to_have_count(len(keys) - done)


def test_arrival_list_says_when_everyone_is_here(web, api):
    for key in children_of(api, "A", WED):
        arrive(api, key, "07:35")
    api.at(WED, "07:40")
    screen = web.screen("gv", "08", tab="checkin")
    expect(screen.empty).to_have_text("Không còn trẻ nào chưa đón.")


# ---- trả trẻ ----
@pytest.fixture
def present(api):
    """Một trẻ lớp A đã đến lúc 07:30, đồng hồ đang là 16:30."""
    tre = child(api)
    arrive(api, tre, "07:30")
    api.at(WED, "16:30")
    return tre


def test_departure_starts_without_a_recipient(web, api, present):
    """UC-09 bước 3, 5: ô người nhận để trống, chưa chọn thì không ghi được."""
    screen = web.screen("gv", "08", tab="checkout")
    drawer = screen.start_departure(present)
    expect(drawer.field("nguoi")).to_have_value("")
    drawer.submit_blocked()
    assert not trips(api, present, "Trả")
    drawer.fill({"nguoi": f"giamHo:{guardian(api, present)}"})
    assert drawer.submit().status == 200
    expect(status_of(screen, present)).to_have_text("Đã trả")
    expect(screen.child(present).locator("[data-depart]")).to_have_count(0)


@pytest.mark.parametrize("hour,problem", [
    ("07:29", "sớm nhất"), ("7:30", "HH:mm"), ("24:00", "HH:mm"), ("16:60", "HH:mm"), ("abc", "HH:mm"), ("", "Chưa nhập")])
def test_wrong_departure_time_is_stopped_on_the_form(web, api, present, hour, problem):
    screen = web.screen("gv", "08", tab="checkout")
    drawer = screen.start_departure(present).fill({"nguoi": f"giamHo:{guardian(api, present)}", "gio": hour})
    assert problem.lower() in drawer.submit_blocked().lower()
    expect(drawer.field("gio")).to_have_attribute("aria-invalid", "true")
    drawer.fill({"gio": "16:30"})
    assert drawer.submit().status == 200


@pytest.mark.parametrize("hour,status", [("07:30", 409), ("07:31", 200), ("16:30", 200), ("16:31", 409)])
def test_departure_time_limits(web, api, present, hour, status):
    screen = web.screen("gv", "08", tab="checkout")
    drawer = screen.start_departure(present).fill({"nguoi": f"giamHo:{guardian(api, present)}", "gio": hour})
    assert drawer.submit().status == status
    if status == 200:
        screen.expect_message(f"lúc {hour}")
        assert trips(api, present, "Trả")[0]["luc_thuc_te"][11:16] == hour
    else:
        drawer.expect_error()
        assert not trips(api, present, "Trả")


def test_child_not_arrived_cannot_leave(web, api):
    api.at(WED, "16:30")
    screen = web.screen("gv", "08", tab="checkout")
    expect(screen.page.locator("[data-depart]")).to_have_count(0)


def test_second_guardian_is_not_offered(web, api, present):
    """UC-09 bước 3: chỉ giám hộ chính, người có ủy quyền còn hiệu lực và người nhận hộ đã duyệt."""
    new_guardian(api, present)
    screen = web.screen("gv", "08", tab="checkout")
    options = screen.start_departure(present).field("nguoi").locator("option").all_inner_texts()
    assert not any("Trần Văn Phụ" in text for text in options)
    assert len(options) == 2


@pytest.mark.parametrize("end,offered", [("2026-10-13", False), (WED, True), (THU, True)])
def test_standing_authorization_ends_after_its_last_day(web, api, end, offered):
    """HS04, QT-HS-05: giấy ghi đến hết ngày D thì ngày D còn dùng được, ngày D+1 hết hiệu lực."""
    tre = child(api)
    api.at("2026-10-12", "07:00")
    key = new_authorization(api, tre, end=end)
    arrive(api, tre)
    api.at(WED, "16:30")
    screen = web.screen("gv", "08", tab="checkout")
    drawer = screen.start_departure(tre)
    expect(drawer.field("nguoi").locator(f'option[value="uyQuyen:{key}"]')).to_have_count(int(offered))
    if offered:
        assert drawer.fill({"nguoi": f"uyQuyen:{key}"}).submit().status == 200
        assert trips(api, tre, "Trả")[0]["uyQuyen"] == key


def test_authorization_revoked_while_the_form_is_open(web, api):
    """HS04: thu hồi trong lúc màn trả đang mở thì không ghi được nữa."""
    tre = child(api)
    api.at("2026-10-12", "07:00")
    key = new_authorization(api, tre)
    arrive(api, tre)
    api.at(WED, "16:30")
    screen = web.screen("gv", "08", tab="checkout")
    drawer = screen.start_departure(tre).fill({"nguoi": f"uyQuyen:{key}"})
    api.ok("vp", "04", "authorization_revoke", {"id": key})
    assert drawer.submit().status == 409
    drawer.expect_error()
    assert not trips(api, tre, "Trả")
    drawer.fill({"nguoi": f"giamHo:{guardian(api, tre)}"})
    assert drawer.submit().status == 200


def test_identity_number_is_hidden_from_the_recipient_list(web, api, present):
    """NFR-03: CCCD được che ở mọi danh sách."""
    new_authorization(api, present)
    pickup(api, present, step=2, trip=trips(api, present)[0]["id"])
    api.at(WED, "16:30")
    screen = web.screen("gv", "08", tab="checkout")
    screen.start_departure(present)
    page = screen.page.content()
    assert "001050000003" not in page and PICKUP["cccd"] not in page


def test_double_click_records_one_departure(web, api, present):
    screen = web.screen("gv", "08", tab="checkout")
    screen.start_departure(present).fill({"nguoi": f"giamHo:{guardian(api, present)}"}).save.dblclick()
    screen.drawer.expect_closed()
    screen.expect_message("Trả cho")
    assert len(trips(api, present, "Trả")) == 1


# ---- nhận trẻ hộ ----
def test_pickup_by_an_outsider_from_request_to_departure(web, api, present):
    """DT03, UC-09: lập yêu cầu → đối chiếu → duyệt → trả, đi hết trên giao diện."""
    teacher = web.screen("gv", "08", tab="checkout")
    drawer = teacher.start_departure(present)
    teacher.page.locator("#api-other-pickup").click()
    trip = trips(api, present)[0]["id"]
    assert drawer.fill({"luotDon": trip, **PICKUP}).submit().status == 200
    teacher.drawer.expect_closed()
    expect(status_of(teacher, present)).to_have_text("Đã đón")
    expect(teacher.child(present)).to_contain_text("Chờ xác minh")
    request = api.value("SELECT max(id) FROM YEU_CAU_NHAN_HO")
    options = teacher.start_departure(present).field("nguoi")
    expect(options.locator(f'option[value="yeuCau:{request}"]')).to_have_count(0)
    teacher.drawer.close()

    drawer = teacher.start("pickup_verify", {"id": request})
    assert drawer.fill({**VERIFY, "cccd": "001085000124", "id": request}).submit().status == 409  # Sai một số CCCD.
    drawer.expect_error()
    assert drawer.fill({"cccd": VERIFY["cccd"]}).submit().status == 200
    teacher.expect_done()

    approver = web.screen("nh", "08")
    assert approver.perform("pickup_decide", {"id": request, "quyet_dinh": "Đã duyệt"}).status == 200
    approver.expect_done()

    teacher.open(tab="checkout")
    drawer = teacher.start_departure(present).fill({"nguoi": f"yeuCau:{request}"})
    assert drawer.submit().status == 200
    expect(status_of(teacher, present)).to_have_text("Đã trả")
    assert trips(api, present, "Trả")[0]["yeuCau"] == request


def test_rejected_pickup_needs_a_reason_and_keeps_the_child(web, api):
    tre = child(api)
    request = pickup(api, tre, step=1)
    screen = web.screen("nh", "08")
    drawer = screen.start("pickup_decide", {"id": request}).fill({"quyet_dinh": "Từ chối"})
    drawer.save.click()
    drawer.expect_error()
    assert api.get("YEU_CAU_NHAN_HO", request)["trang_thai"] == "Chờ duyệt"
    assert drawer.fill({"ly_do": "Không liên hệ được mẹ"}).submit().status == 200
    api.at(WED, "16:30")
    teacher = web.screen("gv", "08", tab="checkout")
    expect(status_of(teacher, tre)).to_have_text("Đã đón")
    expect(teacher.start_departure(tre).field("nguoi").locator(f'option[value="yeuCau:{request}"]')).to_have_count(0)


def test_requester_has_no_decision_button(web, api):
    request = pickup(api, child(api), step=1)
    screen = web.screen("gv", "08")
    drawer = screen.open_record("requests", request)
    expect(drawer.action("pickup_decide")).to_have_count(0)


# ---- hủy lượt ----
def test_cancel_arrival_before_the_lock(web, api):
    tre = child(api)
    absence(api, tre)
    trip = arrive(api, tre, "07:40")
    api.at(WED, "08:05")
    screen = web.screen("gv", "08")
    drawer = screen.start("cancel", {"id": trip})
    drawer.submit_blocked()  # Lý do là bắt buộc.
    assert drawer.fill({"ly_do": "Chọn nhầm trẻ"}).submit().status == 200
    screen.expect_done()
    screen.open(tab="checkin")
    expect(status_of(screen, tre)).to_have_text("Chưa đón")
    kept = api.get("LUOT_GIAO_NHAN", trip)
    assert kept["trang_thai"] == "Đã hủy" and kept["ly_do_huy"] == "Chọn nhầm trẻ"
    assert attendance_of(api, tre)["ket_qua"] == "Chờ xác minh"


def test_arrival_with_a_departure_cannot_be_cancelled(web, api):
    tre = child(api)
    trip = arrive(api, tre)
    depart(api, tre)
    screen = web.screen("gv", "08")
    drawer = screen.start("cancel", {"id": trip}).fill({"ly_do": "Nhầm"})
    assert drawer.submit().status == 409
    drawer.expect_error()
    assert api.get("LUOT_GIAO_NHAN", trip)["trang_thai"] == "Hợp lệ"


@pytest.mark.parametrize("decision,state,shown", [("Đã duyệt", "Đã hủy", "Đã đón"), ("Từ chối", "Hợp lệ", "Đã trả")])
def test_cancelled_departure_waits_for_a_decision(web, api, decision, state, shown):
    tre = child(api)
    arrive(api, tre)
    trip = depart(api, tre)
    teacher = web.screen("gv", "08")
    assert teacher.perform("cancel", {"id": trip, "ly_do": "Trẻ còn ở trường"}).status == 200
    teacher.expect_done()
    assert api.get("LUOT_GIAO_NHAN", trip)["trang_thai"] == "Chờ duyệt hủy"
    decider = web.screen("hy", "08")
    assert decider.perform("cancel_decide", {"id": trip, "quyet_dinh": decision}).status == 200
    decider.expect_done()
    assert api.get("LUOT_GIAO_NHAN", trip)["trang_thai"] == state
    teacher.open(tab="checkout")
    expect(status_of(teacher, tre)).to_have_text(shown)


# ---- báo nghỉ ----
ABSENCE = {"kenh": "Zalo", "nguoi_bao": "Mẹ", "ly_do": "Sốt nhẹ"}


@pytest.mark.parametrize("start,end,status", [(WED, WED, 200), (WED, THU, 200), (THU, "2026-10-16", 200)])
def test_absence_range_is_saved(web, api, start, end, status):
    tre = child(api)
    api.at(WED, "07:10")
    screen = web.screen("gv", "08", tab="checkin")
    drawer = screen.start_absence(tre).fill({**ABSENCE, "tu_ngay": start, "den_ngay": end})
    assert drawer.submit().status == status
    screen.expect_message("Báo nghỉ")
    row = api.row("SELECT * FROM BAO_NGHI WHERE tre=? ORDER BY id DESC", tre)
    assert (row["tu_ngay"], row["kenh"], row["nguoi_bao"]) == (start, "Zalo", "Mẹ")
    expect(screen.child(tre).locator("td.roster-status .badge", has_text="Báo nghỉ")).to_have_count(int(start == WED))


@pytest.mark.parametrize("changes", [{"den_ngay": "2026-10-13"}, {"ly_do": ""}, {"ly_do": "   "}, {"nguoi_bao": ""},
                                     {"tu_ngay": "31/02/2026"}, {"den_ngay": ""}, {"tu_ngay": "14-10-2026"}],
                         ids=["ngày ngược", "thiếu nội dung", "nội dung trắng", "thiếu người báo", "31/02", "thiếu ngày", "sai dạng"])
def test_wrong_absence_is_refused_and_can_be_corrected(web, api, changes):
    tre = child(api)
    api.at(WED, "07:10")
    screen = web.screen("gv", "08", tab="checkin")
    good = {**ABSENCE, "tu_ngay": WED, "den_ngay": WED}
    before = api.snapshot()
    drawer = screen.start_absence(tre).fill({**good, **changes})
    drawer.save.click()
    drawer.expect_error()
    assert api.snapshot() == before
    assert drawer.fill(good).submit().status == 200


def test_absence_channels_are_the_three_in_the_document(web, api):
    api.at(WED, "07:10")
    screen = web.screen("gv", "08", tab="checkin")
    options = screen.start_absence(child(api)).field("kenh").locator("option").all_inner_texts()
    assert options == ["Điện thoại", "Zalo", "Đơn phụ huynh"]


@pytest.mark.parametrize("hour,open_", [("08:59", True), ("09:00", False)])
def test_absence_can_be_cancelled_until_the_lock(web, api, hour, open_):
    key = absence(api, child(api))
    if not open_:
        lock(api)
    api.at(WED, hour)
    screen = web.screen("vp", "08")
    drawer = screen.start("absence_cancel", {"id": key}).fill({"ly_do": "Trẻ khỏe lại"})
    assert drawer.submit().status == (200 if open_ else 409)
    assert (api.get("BAO_NGHI", key)["luc_huy"] is None) is not open_


# ---- hết khung trả ----
@pytest.mark.parametrize("hour,listed", [("17:29", 0), ("17:30", 1)])
def test_child_still_at_school_after_the_return_window(web, api, hour, listed):
    tre = child(api)
    arrive(api, tre)
    api.at(WED, hour)
    screen = web.screen("truc", "08", tab="late_pickup")
    expect(screen.table_rows).to_have_count(listed)
