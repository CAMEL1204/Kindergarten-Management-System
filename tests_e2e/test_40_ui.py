"""Giao diện chung: tìm, lọc, bàn phím, màn hẹp, mất mạng, máy chủ lỗi, ký tự HTML (design-system §3, §8)."""
import re

import pytest
from cases import WED, bill, child
from contract import SCREENS
from harness import PASSWORD
from playwright.sync_api import expect

pytestmark = pytest.mark.p3
FIRST = [(roles.split()[0], number) for number, roles in SCREENS.items()]
PHONE = {"width": 375, "height": 812}
ATTACK = "<img src=x onerror=\"window.hacked=1\"><script>window.hacked=1</script>"


# ---- tìm và lọc ----
@pytest.mark.parametrize("change", [str, str.upper, str.lower, lambda text: f"  {text}  "],
                         ids=["đúng chữ", "chữ hoa", "chữ thường", "thừa khoảng trắng"])
def test_search_ignores_case_and_outer_spaces(web, api, change):
    name = api.get("TRE", child(api))["ho_ten"]
    screen = web.screen("vp", "04", tab="children").search(change(name))
    expect(screen.row(name)).to_have_count(1)


@pytest.mark.parametrize("text", ["không-có-ai-tên-này", "<b>x</b>", "' OR 1=1 --", "%", "\\", "x" * 3000],
                         ids=["không khớp", "thẻ HTML", "chuỗi SQL", "phần trăm", "gạch chéo", "rất dài"])
def test_search_without_result_explains_and_recovers(web, text):
    """design-system: phân biệt không có kết quả theo bộ lọc với chưa có dữ liệu."""
    screen = web.screen("vp", "04", tab="children")
    total = screen.table_rows.count()
    screen.search(text)
    expect(screen.empty).to_contain_text("Xóa ô tìm kiếm")
    screen.search("")
    expect(screen.table_rows).to_have_count(total)


def test_empty_list_is_not_called_a_failed_search(web, api):
    """design-system "Trạng thái dữ liệu": bảng chưa có dòng nào và không lọc thì không bảo người dùng xóa ô tìm kiếm."""
    screen = web.screen("vp", "05", tab="unassigned")
    expect(screen.empty).to_be_visible()
    expect(screen.empty).not_to_contain_text("Xóa ô tìm kiếm")


def test_status_filter_narrows_and_resets(web, api):
    bill(api, child(api))
    screen = web.screen("kt", "12", tab="bill", period="*")
    control = screen.page.locator("#api-state")
    expect(control).to_be_visible()
    total = screen.table_rows.count()
    control.select_option("Nháp")
    for row in screen.table_rows.all():
        expect(row).to_contain_text("Nháp")
    control.select_option("")
    expect(screen.table_rows).to_have_count(total)


def test_filters_can_be_cleared_with_one_button(web):
    """design-system "Tabs, bộ lọc": có Xóa bộ lọc."""
    screen = web.screen("vp", "04", tab="children").search("không khớp ai")
    expect(screen.empty).to_be_visible()
    clear = screen.clear_filters
    clear.click()
    expect(screen.search_box).to_have_value("")
    expect(screen.search_box).to_be_focused()
    expect(screen.table_rows).not_to_have_count(0)
    expect(clear).to_be_hidden()


@pytest.mark.parametrize("role,number,tab,control,value", [
    ("vp", "04", "children", "#api-profile-flag", "allergy"), ("vp", "04", "children", "#api-status", "Bảo lưu"),
    ("kt", "12", "bill", "#api-state", "Đã phát hành"), ("vp", "06", "staff", "#api-facet", "chuc_danh")],
    ids=["cảnh báo", "trạng thái hồ sơ", "trạng thái bảng thu", "lọc theo cột"])
def test_clear_button_resets_every_kind_of_filter(web, role, number, tab, control, value):
    screen = web.screen(role, number, tab=tab, period="*")
    clear = screen.clear_filters
    total = screen.table_rows.count()
    expect(clear).to_be_hidden()
    screen.page.locator(control).select_option(value)
    clear.click()
    expect(clear).to_be_hidden()
    expect(screen.page.locator(control)).to_have_value("")
    expect(screen.table_rows).to_have_count(total)


def test_period_without_bills_says_so(web, api):
    """Kỳ đang chọn chưa có bảng: không bảo người dùng xóa ô tìm kiếm."""
    from cases import new_period
    new_period(api)
    screen = web.screen("kt", "12", tab="bill", period="2026-12")
    expect(screen.empty).to_have_text("Chưa có dữ liệu trong kỳ thu đang chọn.")


@pytest.mark.parametrize("role,number", FIRST, ids=[f"MH{number}" for _, number in FIRST])
def test_link_to_a_tab_opens_that_tab(web, role, number):
    """design-system "liên kết chéo": địa chỉ có `?tab=` mở đúng tab đó."""
    screen = web.screen(role, number)
    keys = screen.page.locator("#api-tabs [data-panel]").evaluate_all("list => list.map(b => b.dataset.panel)")
    wrong = {}
    for key in keys:
        screen.open(tab=key)
        opened = screen.page.locator('#api-tabs [data-panel][aria-pressed="true"]').get_attribute("data-panel")
        if opened != key:
            wrong[key] = opened
    assert not wrong, f"Liên kết mở nhầm tab: {wrong}"


def test_filter_is_kept_after_saving(web, api):
    """design-system: đóng ngăn kéo thì giữ tab và bộ lọc."""
    api.at(WED, "07:40")
    tre = child(api)
    name = api.get("TRE", tre)["ho_ten"]
    screen = web.screen("gv", "08", tab="checkin").search(name)
    assert screen.start_arrival(tre).submit().status == 200
    screen.drawer.expect_closed()
    expect(screen.search_box).to_have_value(name)


# ---- bàn phím ----
def test_drawer_works_with_the_keyboard_only(web, api):
    screen = web.screen("vp", "04", tab="children")
    button = screen.table_rows.first.get_by_role("button", name="Mở chi tiết")
    button.focus()
    screen.page.keyboard.press("Enter")
    screen.drawer.expect_open()
    for _ in range(40):  # Đi hết một vòng Tab, con trỏ không lọt ra trang bên dưới ngăn kéo.
        screen.page.keyboard.press("Tab")
        assert screen.page.evaluate("!document.activeElement || document.activeElement === document.body || "
                                    "document.getElementById('api-drawer').contains(document.activeElement)")
    screen.page.keyboard.press("Escape")
    screen.drawer.expect_closed()
    expect(button).to_be_focused()


def test_first_wrong_field_gets_the_focus(web):
    screen = web.screen("vp", "04")
    drawer = screen.start_primary("contacts")
    drawer.submit_blocked()
    assert drawer.form.locator(":focus").get_attribute("name") == drawer.form.locator("[aria-invalid=true]").first.get_attribute("name")


def test_escape_asks_before_dropping_the_input_and_saves_nothing(web, api):
    """Đóng khi đã nhập thì hỏi lại: Hủy giữ nguyên chữ đã gõ, đồng ý thì đóng. Cả hai không ghi gì."""
    screen = web.screen("vp", "04")
    before = api.snapshot()
    drawer = screen.start_primary("contacts").fill({"ho_ten": "Bỏ dở"})
    asked = []
    screen.page.once("dialog", lambda dialog: (asked.append(dialog.message), dialog.dismiss()))
    screen.page.keyboard.press("Escape")
    drawer.expect_open()
    expect(drawer.field("ho_ten")).to_have_value("Bỏ dở")
    screen.page.once("dialog", lambda dialog: (asked.append(dialog.message), dialog.accept()))
    screen.page.keyboard.press("Escape")
    drawer.expect_closed()
    assert len(asked) == 2 and all("chưa lưu" in text for text in asked)
    assert api.snapshot() == before


# ---- màn hẹp ----
@pytest.mark.parametrize("width", [375, 768, 1023, 1024, 1440])
@pytest.mark.parametrize("role,number", FIRST, ids=[f"MH{number}" for _, number in FIRST])
def test_page_never_scrolls_sideways(web, role, number, width):
    """design-system §3: bảng rộng cuộn trong vùng bảng, trang không cuộn ngang."""
    screen = web.screen(role, number, viewport={"width": width, "height": 812})
    over = screen.page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert over <= 0, f"Trang tràn ngang {over} px"


@pytest.mark.parametrize("width,collapsed", [(768, True), (769, True), (1023, True), (1024, False)])
def test_sidebar_becomes_a_menu_button_below_1024(web, width, collapsed):
    """design-system §3: dưới 1024 px, sidebar mở từ nút Menu."""
    screen = web.screen("vp", "04", viewport={"width": width, "height": 812})
    expect(screen.page.locator("#menu-open")).to_be_visible(visible=collapsed)
    expect(screen.page.locator("aside#sidebar")).to_be_visible(visible=not collapsed)


@pytest.mark.parametrize("width", [375, 900, 1023])
def test_menu_button_opens_and_navigates(web, width):
    screen = web.screen("vp", "04", viewport={"width": width, "height": 812})
    screen.page.locator("#menu-open").click()
    menu = screen.page.locator("dialog.menu-drawer")
    expect(menu).to_be_visible()
    screen.page.keyboard.press("Escape")
    expect(menu).to_be_hidden()
    screen.page.locator("#menu-open").click()
    link = menu.locator("a[href*='mh-05']")
    if not link.is_visible():
        menu.locator("summary, button[aria-expanded=false]").filter(has_text="trẻ và lớp").first.click()
    link.click()
    screen.page.wait_for_url(re.compile("/mh-05/"))


def test_teacher_records_an_arrival_on_a_phone(web, api):
    api.at(WED, "07:40")
    tre = child(api)
    screen = web.screen("gv", "08", viewport=PHONE, tab="checkin")
    drawer = screen.start_arrival(tre)
    expect(drawer.save).to_be_in_viewport()
    assert drawer.submit().status == 200
    screen.drawer.expect_closed()
    assert api.count("LUOT_GIAO_NHAN", "loai='Đón' AND luc_thuc_te LIKE ?", WED + "%") == 1


# ---- mất mạng, máy chủ lỗi ----
CONTACT = {"ho_ten": "Người Mới", "quan_he": "Cô", "sdt": "0912345678", "dinh_danh": "001050000099"}
VIETNAMESE = re.compile(r"[ăâđêôơưáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]", re.IGNORECASE)


def test_lost_connection_keeps_the_form_and_retry_saves_once(web, api, allow_offline):
    """design-system "Form": khi lỗi, giữ phần đã nhập và cho thử lại."""
    screen = web.screen("vp", "04")
    drawer = screen.start_primary("contacts").fill(CONTACT)
    screen.page.context.set_offline(True)
    drawer.save.click()
    drawer.expect_error()
    expect(drawer.field("ho_ten")).to_have_value("Người Mới")
    expect(drawer.save).to_be_enabled()
    screen.page.context.set_offline(False)
    assert drawer.submit().status == 200
    screen.expect_done()
    assert api.count("NGUOI_LIEN_HE", "ho_ten='Người Mới'") == 1


def test_lost_connection_is_explained_in_vietnamese(web, allow_offline):
    screen = web.screen("vp", "04")
    drawer = screen.start_primary("contacts").fill(CONTACT)
    screen.page.context.set_offline(True)
    drawer.save.click()
    text = drawer.expect_error()
    reason = text.replace("Chưa lưu được.", "").strip()
    assert VIETNAMESE.search(reason), f"Người dùng thấy lời báo của trình duyệt: {text!r}"


def test_broken_server_reply_is_explained_in_vietnamese(web, api, allow_5xx):
    """Máy chủ hoặc proxy trả trang lỗi không phải JSON."""
    screen = web.screen("vp", "04")
    drawer = screen.start_primary("contacts").fill(CONTACT)
    screen.page.route("**/actions/**", lambda route: route.fulfill(status=502, content_type="text/html", body="<h1>Bad Gateway</h1>"))
    drawer.save.click()
    text = drawer.expect_error()
    expect(drawer.field("ho_ten")).to_have_value("Người Mới")
    reason = text.replace("Chưa lưu được.", "").strip()
    assert VIETNAMESE.search(reason), f"Người dùng thấy lỗi kỹ thuật: {text!r}"


def test_failed_loading_offers_a_retry_button(web, allow_5xx):
    """design-system "Trạng thái dữ liệu": lỗi tải hiện nút Thử lại."""
    screen = web.screen("vp", "04")
    screen.page.route("**/api/screens/04?*", lambda route: route.fulfill(status=500, json={"error": "Máy chủ đang bận."}))
    screen.page.reload()
    expect(screen.message).to_contain_text("Máy chủ đang bận.")
    expect(screen.page.get_by_role("button", name="Thử lại")).to_be_visible()
    screen.page.unroute("**/api/screens/04?*")
    screen.page.get_by_role("button", name="Thử lại").click()
    expect(screen.table_rows.first).to_be_visible()
    expect(screen.message).to_be_hidden()


def test_saved_work_is_reported_even_if_the_list_cannot_reload(web, api, allow_5xx):
    """Ghi xong nhưng tải lại danh sách lỗi: phải nói việc đã lưu để người dùng không nhập lại lần nữa."""
    screen = web.screen("vp", "04")
    drawer = screen.start_primary("contacts").fill(CONTACT)
    screen.page.route("**/api/screens/04?*", lambda route: route.fulfill(status=502, content_type="text/html", body="<h1>Bad</h1>"))
    assert drawer.submit().status == 200
    expect(screen.message).to_contain_text("Đã lưu.")
    expect(screen.message).to_contain_text("Máy chủ đang gặp sự cố.")
    drawer.expect_closed()
    screen.page.unroute("**/api/screens/04?*")
    screen.page.get_by_role("button", name="Thử lại").click()
    expect(screen.table_rows.first).to_be_visible()
    assert api.count("NGUOI_LIEN_HE", "ho_ten='Người Mới'") == 1


def test_sign_in_without_connection_is_explained_in_vietnamese(web, allow_offline):
    entry = web.guest().open().expect_login()
    entry.page.context.set_offline(True)
    entry.login("vp.ngoc", PASSWORD)
    expect(entry.message).to_contain_text("Không kết nối được máy chủ")


@pytest.mark.parametrize("name", ["navigation.js", "excel.js", "api-ui.js"])
def test_page_whose_script_failed_says_so_and_can_retry(web, allow_offline, name):
    """E01: một tệp giao diện không tải được thì trang báo lỗi và cho thử lại, không đứng ở khung trống."""
    web.watch.problems = type("Bỏ qua lỗi do thiếu tệp", (list,), {"append": lambda self, text: None})()
    screen = web.screen("vp", "04")
    pattern = re.compile(r"/shared/" + re.escape(name))
    screen.page.route(pattern, lambda route: route.abort("connectionrefused"))
    screen.page.reload()
    expect(screen.page.get_by_role("alert")).to_contain_text("Trang chưa tải xong")
    screen.page.unroute(pattern)
    screen.page.get_by_role("button", name="Thử lại").click()
    expect(screen.page.locator("#api-records")).to_be_visible()


def test_slow_save_blocks_a_second_click(web, api):
    """Bấm lưu liên tiếp trong lúc chờ: chỉ một yêu cầu được gửi."""
    screen = web.screen("vp", "04")
    drawer = screen.start_primary("contacts").fill(CONTACT)
    held, sent = [], []
    screen.page.on("request", lambda request: request.method == "POST" and sent.append(request.url))
    screen.page.route("**/actions/**", held.append)
    drawer.save.click()
    expect(drawer.save).to_be_disabled()
    screen.page.keyboard.press("Enter")
    assert len(sent) == 1 and len(held) == 1
    held[0].continue_()
    screen.expect_done()
    assert api.count("NGUOI_LIEN_HE", "ho_ten='Người Mới'") == 1


# ---- ký tự HTML ----
def test_html_in_a_name_is_shown_as_text_everywhere(web, api):
    """Tên trẻ có thẻ HTML: mọi màn hình hiện thành chữ, không chạy mã."""
    tre = child(api)
    api.execute("UPDATE TRE SET ho_ten=? WHERE id=?", ATTACK, tre)
    bill(api, tre, step=3)
    api.at(WED, "07:40")
    for role, number, tab in (("vp", "04", "children"), ("vp", "05", "roster"), ("gv", "08", "checkin"), ("gv", "09", "attendance"),
                              ("gv", "11", "batches"), ("kt", "12", "bill"), ("kt", "13", "debts"), ("kt", "13", "receipts")):
        screen = web.screen(role, number, tab=tab, period="*")
        if tab in ("children", "roster", "checkin", "debts", "bill"):
            expect(screen.row("<img src=x").first).to_be_visible()
        if screen.primary.count() and screen.primary.first.is_visible():
            screen.primary.first.click()
            screen.drawer.expect_open()
        assert screen.page.evaluate("window.hacked") is None, f"MH-{number} chạy mã trong tên trẻ"
        screen.page.close()


def test_html_typed_into_a_form_is_stored_as_text(web, api):
    screen = web.screen("vp", "04")
    assert screen.perform("recipient", {**CONTACT, "ho_ten": ATTACK}).status in (200, 400)
    screen.open(tab="contacts")
    assert screen.page.evaluate("window.hacked") is None


# ---- liên kết sai ----
@pytest.mark.parametrize("query", [{"tab": "khong-co"}, {"record": "999999"}, {"record": "abc"}, {"tab": ATTACK}, {"note": ATTACK}],
                         ids=["tab lạ", "bản ghi không có", "mã chữ", "tab có thẻ HTML", "lời nhắn có thẻ HTML"])
def test_odd_address_still_opens_the_screen(web, query):
    screen = web.screen("vp", "04", **query)
    expect(screen.table_rows.first).to_be_visible()
    assert screen.page.evaluate("window.hacked") is None
