"""Đăng nhập, đăng xuất, đổi và quên mật khẩu, link trực tiếp (UC-01, UAT QT01 và QT09)."""
import re

import pytest
from cases import account
from harness import PASSWORD, USERS
from playwright.sync_api import expect

pytestmark = pytest.mark.p0
NEW = "Mat-khau-moi-1"
WRONG = "Sai tên đăng nhập hoặc mật khẩu."
EMAIL = "gv.an@demo.mamnon.test"
PHONE = "0901000001"


# ---- đăng nhập ----
@pytest.mark.parametrize("role,screen", [("vp", "04"), ("kt", "13"), ("bep", "11"), ("gv", "08"), ("gv2", "08"), ("gv3", "08")])
@pytest.mark.parametrize("viewport", [{"width": 1280, "height": 844}, {"width": 375, "height": 812}], ids=["máy tính", "điện thoại"])
def test_login_with_keyboard_opens_the_role_entry_screen(web, role, screen, viewport):
    entry = web.guest(viewport=viewport).open().expect_login()
    entry.page.keyboard.type(USERS[role][0])  # Con trỏ đã ở ô tên đăng nhập.
    entry.page.keyboard.press("Tab")
    entry.page.keyboard.type(PASSWORD)
    entry.page.keyboard.press("Enter")
    entry.expect_screen(screen, role)


@pytest.mark.parametrize("role", ["bgh", "deputy"])
def test_management_enters_through_the_decision_queue(web, role):
    web.guest().open().login(USERS[role][0], PASSWORD).expect_hub()


@pytest.mark.parametrize("username,password", [
    ("bgh.lan", "sai-mat-khau"), ("khong.co", PASSWORD), ("bgh.lan", PASSWORD.lower()), ("bgh.lan", PASSWORD + " "),
    ("bgh.lan", " " + PASSWORD), ("' OR 1=1 --", "x"), ("<b>bgh</b>", "x" * 5000),
], ids=["sai mật khẩu", "không có tài khoản", "sai hoa thường", "thừa khoảng trắng cuối", "thừa khoảng trắng đầu",
        "chuỗi SQL", "rất dài"])
def test_wrong_login_is_refused_with_one_same_sentence(web, username, password):
    entry = web.guest().open().login(username, password)
    expect(entry.message).to_contain_text(WRONG)
    expect(entry.login_form.locator("[name=mat_khau]")).to_have_attribute("aria-invalid", "true")
    assert entry.token() is None


@pytest.mark.parametrize("username,password,label", [
    ("", PASSWORD, "tên đăng nhập"), ("   ", PASSWORD, "tên đăng nhập"), ("bgh.lan", "", "mật khẩu"), ("", "", "tên đăng nhập")])
def test_empty_login_field_is_named_and_focused(web, username, password, label):
    entry = web.guest().open().login(username, password)
    expect(entry.message).to_have_text(f"Chưa nhập {label}. Điền ô này rồi bấm lại.")
    field = "ten_dang_nhap" if label == "tên đăng nhập" else "mat_khau"
    expect(entry.login_form.locator(f"[name={field}]")).to_be_focused()


def test_wrong_then_right_login_works(web):
    entry = web.guest().open().login("vp.ngoc", "sai")
    expect(entry.message).to_contain_text(WRONG)
    entry.login("vp.ngoc", PASSWORD).expect_screen("04", "vp")


def test_spaces_around_the_username_are_ignored(web):
    web.guest().open().login("  vp.ngoc  ", PASSWORD).expect_screen("04", "vp")


def test_password_is_masked_and_never_in_the_address(web):
    entry = web.guest().open()
    expect(entry.login_form.locator("[name=mat_khau]")).to_have_attribute("type", "password")
    entry.login("vp.ngoc", PASSWORD).expect_screen("04")
    assert PASSWORD not in entry.page.url and "vp.ngoc" not in entry.page.url


# ---- khóa và mở tài khoản ----
def test_locked_account_cannot_login_and_loses_open_session(web, api):
    teacher = web.guest("giáo viên").open().login("gv.an", PASSWORD).expect_screen("08", "gv")
    admin = web.screen("bgh", "01")
    body = {"id": account(api, "gv.an"), "trang_thai": "Khóa", "ly_do": "Tạm nghỉ"}
    assert admin.perform("account_state", body).status == 200
    admin.expect_done()
    teacher.page.reload()
    teacher.expect_login()
    teacher.login("gv.an", PASSWORD)
    expect(teacher.message).to_contain_text(re.compile("khóa", re.IGNORECASE))
    body["trang_thai"], body["ly_do"] = "Hoạt động", "Hết tạm nghỉ"
    assert admin.perform("account_state", body).status == 200
    admin.expect_done()
    teacher.login("gv.an", PASSWORD).expect_screen("08", "gv")


def test_expired_session_sends_the_user_back_to_login_then_to_the_same_screen(web, api):
    screen = web.screen("vp", "05")
    api.app.sessions.invalidate(account(api, "vp.ngoc"))
    screen.page.reload()
    from pages import EntryPage
    entry = EntryPage(screen.page, api).expect_login()
    expect(entry.message).to_contain_text("hết hạn")
    entry.login("vp.ngoc", PASSWORD).expect_screen("05", "vp")


@pytest.mark.parametrize("minutes,alive", [(479, True), (480, False)])
def test_session_lifetime_boundary(web, api, monkeypatch, minutes, alive):
    screen = web.screen("vp", "04", token=api.login("vp.ngoc"))
    clock = api.app.sessions.clock
    monkeypatch.setattr(api.app.sessions, "clock", lambda: clock() + minutes * 60 - (30 if minutes == 480 and alive else 0))
    screen.page.reload()
    expect(screen.page.locator("#api-records" if alive else "#login")).to_be_visible()


# ---- đăng xuất ----
@pytest.mark.parametrize("role,screen", [("vp", "04"), ("bgh", "01"), ("gv", "08")])
def test_logout_closes_the_session_on_the_server(web, api, role, screen):
    token = api.login(USERS[role][0])
    page = web.screen(role, screen, token=token)
    page.account.logout()
    expect(page.page.locator("#login")).to_be_visible()
    assert api.screen(role, screen, token=token).status == 401
    page.page.goto(f"/mh-{screen}/index.html?role={role}")  # Mở lại địa chỉ cũ của màn hình.
    expect(page.page.locator("#login")).to_be_visible()
    expect(page.page.locator("#api-records")).to_have_count(0)


def test_logout_from_the_hub(web):
    entry = web.guest().open().login("bgh.lan", PASSWORD).expect_hub()
    entry.account.logout()
    expect(entry.message).to_have_text("Đã đăng xuất.")
    entry.page.reload()
    entry.expect_login()


# ---- link trực tiếp ----
def test_direct_link_returns_after_login_when_the_role_may_open_it(web):
    entry = web.guest()
    entry.page.goto("/mh-05/index.html")
    entry.login("vp.ngoc", PASSWORD).expect_screen("05", "vp")


def test_direct_link_outside_the_role_explains_and_opens_the_entry_screen(web):
    entry = web.guest()
    entry.page.goto("/mh-05/index.html")
    entry.login("kt.minh", PASSWORD).expect_screen("13", "kt")
    expect(entry.page.locator("#api-message")).to_contain_text("không có quyền mở MH-05")


@pytest.mark.parametrize("target", ["https://example.com/mh-04/index.html", "//example.com/mh-04/index.html",
                                    "/api/demo", "/mh-99/index.html", "javascript:alert(1)", "/mh-04/index.html/../../server.py"])
def test_direct_link_never_leaves_the_system(web, target):
    entry = web.guest()
    entry.page.goto("/index.html?next=" + target.replace("&", "%26"))
    entry.login("vp.ngoc", PASSWORD).expect_screen("04", "vp")
    assert entry.page.url.startswith(web.origin)


# ---- đổi mật khẩu ----
@pytest.mark.parametrize("current,new,again,message", [
    ("sai-mat-khau", NEW, None, "Mật khẩu hiện tại không đúng."),
    (PASSWORD, NEW, NEW + "x", "Hai lần nhập mật khẩu mới chưa khớp."),
    (PASSWORD, "a" * 7, None, "8"), (PASSWORD, PASSWORD, None, "khác"),
    ("", NEW, None, "mật khẩu hiện tại"), (PASSWORD, "", None, "mật khẩu mới"),
], ids=["hiện tại sai", "nhập lại lệch", "7 ký tự", "trùng mật khẩu cũ", "bỏ trống hiện tại", "bỏ trống mới"])
def test_password_change_is_refused(web, api, current, new, again, message):
    screen = web.screen("vp", "04", token=api.login("vp.ngoc"))
    dialog = screen.account.change_password(current, new, again)
    expect(dialog.locator(".session-message")).to_contain_text(message)
    expect(dialog).to_be_visible()
    assert api.http("POST", "/api/login", {"ten_dang_nhap": "vp.ngoc", "mat_khau": PASSWORD}).status == 200


@pytest.mark.parametrize("new", ["a" * 8, "Mật khẩu có dấu và khoảng trắng"], ids=["đúng 8 ký tự", "chữ có dấu"])
def test_password_change_keeps_this_session_and_closes_the_others(web, api, new):
    other = web.guest("máy khác").open().login("vp.ngoc", PASSWORD).expect_screen("04")
    screen = web.screen("vp", "04", token=api.login("vp.ngoc"))
    dialog = screen.account.change_password(PASSWORD, new)
    expect(dialog.locator(".session-message")).to_contain_text("Đã đổi mật khẩu")
    expect(dialog).to_have_count(0)
    screen.reload()  # Phiên đang dùng vẫn còn.
    other.page.reload()
    other.expect_login()
    other.login("vp.ngoc", PASSWORD)
    expect(other.message).to_contain_text(WRONG)
    other.login("vp.ngoc", new).expect_screen("04")


# ---- quên mật khẩu ----
@pytest.mark.parametrize("identifier", [EMAIL, EMAIL.upper(), PHONE, " 0901 000 001 "],
                         ids=["email", "email hoa", "số điện thoại", "số có khoảng trắng"])
def test_forgotten_password_is_reset_with_the_code(web, otp, identifier):
    entry = web.guest().open().forgot(identifier).expect_reset()
    assert len(otp.codes) == 1
    assert otp.codes[0] not in entry.page.content(), "Mã OTP không được hiện trên trình duyệt"
    entry.reset(otp.codes[0], NEW).expect_login()
    expect(entry.message).to_have_text("Đã đặt lại mật khẩu. Đăng nhập bằng mật khẩu mới.")
    entry.login("gv.an", NEW).expect_screen("08", "gv")


@pytest.mark.parametrize("identifier", ["khong.co@demo.mamnon.test", "0999999999"])
def test_unknown_contact_gets_the_same_answer_and_no_code(web, otp, identifier):
    entry = web.guest().open()
    known = entry.forgot(EMAIL).expect_reset().reset_form.locator("header p").inner_text()
    entry.open()
    entry.forgot(identifier).expect_reset()
    assert entry.reset_form.locator("header p").inner_text() == known
    assert len(otp.codes) == 1, "Liên hệ không có trong hệ thống vẫn sinh mã"


@pytest.mark.parametrize("identifier", ["gv.an", "a@", "090"])
def test_malformed_contact_is_refused(web, otp, identifier):
    entry = web.guest().open().forgot(identifier)
    expect(entry.message).to_contain_text("không hợp lệ")
    expect(entry.forgot_form).to_be_visible()
    assert not otp.codes


def test_empty_contact_is_named(web):
    entry = web.guest().open().forgot("   ")
    expect(entry.message).to_contain_text("Chưa nhập email hoặc sđt")
    entry.forgot_form.get_by_role("button", name="Quay lại đăng nhập").click()
    entry.expect_login()


@pytest.mark.parametrize("code", ["12345", "1234567", "abcdef", "12345a", "１２３４５６"])
def test_malformed_code_is_refused_without_using_an_attempt(web, otp, code):
    entry = web.guest().open().forgot(EMAIL).expect_reset().reset(code, NEW)
    expect(entry.message).to_contain_text("Mã OTP gồm 6 chữ số.")
    entry.reset(otp.codes[0], NEW).expect_login()


def wrong(code):
    return f"{(int(code) + 1) % 1_000_000:06d}"


@pytest.mark.parametrize("mistakes,usable", [(1, True), (4, True), (5, False)])
def test_wrong_code_limit(web, otp, mistakes, usable):
    """Sai 4 lần vẫn dùng được mã đúng, sai lần thứ 5 thì phải xin mã mới."""
    entry = web.guest().open().forgot(EMAIL).expect_reset()
    code = otp.codes[0]
    for attempt in range(1, mistakes + 1):
        entry.reset(wrong(code), NEW)
        expect(entry.message).to_contain_text(f"Còn {5 - attempt} lần thử" if attempt < 5 else "đã hết lượt thử")
    entry.reset(code, NEW)
    if usable:
        entry.expect_login()
    else:
        expect(entry.message).to_contain_text("Bấm Gửi lại mã")
        entry.reset_form.get_by_role("button", name="Gửi lại mã").click()
        expect(entry.message).to_have_text("")
        entry.reset(otp.codes[-1], NEW).expect_login()


@pytest.mark.parametrize("seconds,usable", [(299, True), (300, False)])
def test_code_expires_after_five_minutes(web, api, otp, monkeypatch, seconds, usable):
    codes = api.app.codes
    start = codes.clock()
    monkeypatch.setattr(codes, "clock", lambda: start)
    entry = web.guest().open().forgot(EMAIL).expect_reset()
    monkeypatch.setattr(codes, "clock", lambda: start + seconds)
    entry.reset(otp.codes[0], NEW)
    if usable:
        entry.expect_login()
    else:
        expect(entry.message).to_contain_text("Mã OTP đã hết hạn")


def test_code_works_once_and_a_new_code_cancels_the_old_one(web, otp):
    entry = web.guest().open().forgot(EMAIL).expect_reset()
    resend = entry.reset_form.get_by_role("button", name="Gửi lại mã")
    resend.click()
    expect(entry.reset_form.locator("[name=otp]")).to_be_enabled()
    first, second = otp.codes
    if first != second:
        entry.reset(first, NEW)
        expect(entry.message).to_contain_text("Mã OTP không đúng")
    entry.reset(second, NEW).expect_login()
    entry.forgot(EMAIL).expect_reset()  # Mã thứ ba thay chỗ, mã thứ hai đã dùng.
    if second != otp.codes[-1]:
        entry.reset(second, NEW + "2")
        expect(entry.message).to_contain_text("Mã OTP không đúng")


@pytest.mark.parametrize("password,again,message", [
    ("a" * 7, None, "8"), (NEW, NEW + "x", "Hai lần nhập mật khẩu mới chưa khớp."), ("", "", "Chưa nhập mật khẩu mới")])
def test_bad_new_password_keeps_the_code_usable(web, otp, password, again, message):
    entry = web.guest().open().forgot(EMAIL).expect_reset().reset(otp.codes[0], password, again)
    expect(entry.message).to_contain_text(message)
    entry.reset(otp.codes[0], "a" * 8).expect_login()
    entry.login("gv.an", "a" * 8).expect_screen("08")


def test_reset_closes_every_open_session(web, api, otp):
    screen = web.screen("gv", "08", token=api.login("gv.an"))
    web.guest().open().forgot(EMAIL).expect_reset().reset(otp.codes[0], NEW).expect_login()
    screen.page.reload()
    expect(screen.page.locator("#login")).to_be_visible()
