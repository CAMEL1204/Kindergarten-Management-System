"""Trang gốc: đăng nhập, quên mật khẩu, hàng đợi việc chờ duyệt, menu tài khoản."""
import re

from playwright.sync_api import expect


class Account:
    """Thẻ tài khoản ở cuối thanh bên, có mặt trên trang gốc và mọi màn hình."""

    def __init__(self, page):
        self.page = page
        self.button = page.locator("aside .sidebar-account")
        self.panel = page.locator("aside .account-popover")

    def open(self):
        self.button.click()
        expect(self.panel).to_be_visible()
        return self

    def logout(self):
        self.open().panel.get_by_role("button", name="Đăng xuất").click()

    def change_password(self, current, new, again=None, send=True):
        self.open().panel.get_by_role("button", name="Đổi mật khẩu").click()
        dialog = self.page.locator("dialog.session-dialog")
        expect(dialog).to_be_visible()
        dialog.locator("[name=mat_khau_hien_tai]").fill(current)
        dialog.locator("[name=mat_khau_moi]").fill(new)
        dialog.locator("[name=nhap_lai]").fill(new if again is None else again)
        if send:
            dialog.get_by_role("button", name="Đổi mật khẩu").click()
        return dialog


class EntryPage:
    def __init__(self, page, api):
        self.page, self.api = page, api
        self.login_form = page.locator("#login")
        self.forgot_form = page.locator("#forgot")
        self.reset_form = page.locator("#reset")
        self.message = page.locator(".entry-message")
        self.queue = page.locator(".entry-queue")
        self.account = Account(page)

    def open(self, query=""):
        self.page.goto("/index.html" + query)
        return self

    def expect_login(self):
        expect(self.login_form).to_be_visible()
        return self

    def login(self, username, password, key=None):
        self.expect_login()
        self.login_form.locator("[name=ten_dang_nhap]").fill(username)
        self.login_form.locator("[name=mat_khau]").fill(password)
        if key:
            self.login_form.locator("[name=mat_khau]").press(key)
        else:
            self.login_form.get_by_role("button", name="Đăng nhập").click()
        return self

    def expect_screen(self, number, role=None):
        """Đã vào đúng màn hình và dữ liệu đã vẽ."""
        self.page.wait_for_url(re.compile(rf"/mh-{number}/index\.html"))
        expect(self.page.locator("#api-records")).to_be_visible()
        if role:
            assert self.page.evaluate("sessionStorage.getItem('kindergarten-api-role')") == role
        return self

    def expect_hub(self):
        expect(self.page.locator("#queue-title")).to_have_text("Việc hôm nay")
        return self

    def enter(self, number, role=None):
        """Từ Việc hôm nay, bấm lối tắt ở khung Mở nhanh để vào màn hình làm việc của vai."""
        self.expect_hub()
        self.page.locator(f'#wd-shortcuts a[href*="mh-{number}/"]').click()
        return self.expect_screen(number, role)

    def forgot(self, identifier):
        self.login_form.get_by_role("button", name="Quên mật khẩu?").click()
        self.forgot_form.locator("[name=dinh_danh]").fill(identifier)
        self.forgot_form.get_by_role("button", name="Gửi mã OTP").click()
        return self

    def expect_reset(self):
        expect(self.reset_form).to_be_visible()
        return self

    def reset(self, code, password, again=None):
        self.reset_form.locator("[name=otp]").fill(code)
        self.reset_form.locator("[name=mat_khau_moi]").fill(password)
        self.reset_form.locator("[name=nhap_lai]").fill(password if again is None else again)
        self.reset_form.get_by_role("button", name="Đặt mật khẩu").click()
        return self

    def token(self):
        return self.page.evaluate("sessionStorage.getItem('kindergarten-session')")

    def switch_role(self, name):
        self.page.locator(".hub-roles summary").click()
        self.page.locator(".hub-roles").get_by_role("link", name=name, exact=True).click()
        return self
