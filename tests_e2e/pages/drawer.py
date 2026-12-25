"""Ngăn kéo bên phải: xem chi tiết một bản ghi hoặc điền biểu mẫu của một thao tác."""
import re

from playwright.sync_api import expect


def local(value):
    """Đổi ngày/kỳ ISO sang dạng người dùng gõ: dd/mm/yyyy, mm/yyyy."""
    return "/".join(reversed(value.split("-")))


class Drawer:
    def __init__(self, page):
        self.page = page
        self.root = page.locator("#api-drawer")
        self.form = page.locator("#api-form")
        self.title = page.locator("#api-drawer-title")
        self.body = page.locator("#api-fields")
        self.error = page.locator("#api-error")
        self.field_error = page.locator("#api-error-field")
        self.save = page.locator("#api-save")
        self.save_alt = page.locator("#api-save-alt")

    def expect_open(self):
        expect(self.root).to_be_visible()
        return self

    def expect_closed(self):
        expect(self.root).to_be_hidden()
        return self

    def close(self):
        self.page.locator("#api-close").click()
        return self.expect_closed()

    def field(self, name):
        return self.form.locator(f'[name="{name}"]')

    def fill(self, values):
        """Điền từng ô như người dùng: gõ chữ, chọn mục, tích ô."""
        for name, value in values.items():
            self.fill_one(self.field(name), value)
        return self

    @staticmethod
    def fill_one(control, value):
        expect(control).to_have_count(1)
        kind = control.evaluate("el => el.tagName === 'SELECT' ? 'select' : el.type === 'file' ? 'file' : "
                                "el.type === 'checkbox' ? 'checkbox' : el.type === 'hidden' ? 'hidden' : "
                                "el.dataset.localKind || 'text'")
        if kind == "select":
            control.select_option(value=str(value))
        elif kind == "checkbox":
            control.set_checked(bool(value))
        elif kind == "file":
            control.set_input_files(value)
        elif kind == "hidden":
            assert control.input_value() == str(value), "Ô ẩn phải mang đúng bản ghi đang mở"
        elif kind in ("date", "month") and re.fullmatch(r"\d{4}-\d\d(-\d\d)?", str(value)):
            control.fill(local(str(value)))
        else:
            control.fill(str(value))

    def submit(self, button=None):
        """Bấm nút lưu và chờ đúng phản hồi của thao tác vừa gửi. Trả về phản hồi."""
        with self.page.expect_response(lambda reply: reply.request.method == "POST" and
                                       re.search(r"/(actions|imports)/", reply.url)) as waiting:
            (button or self.save).click()
        return waiting.value

    def submit_blocked(self, button=None):
        """Bấm nút lưu khi biểu mẫu còn sai: không yêu cầu nào được gửi đi, lỗi hiện ra trên biểu mẫu."""
        sent = []
        listener = lambda request: request.method == "POST" and sent.append(request.url)  # noqa: E731
        self.page.on("request", listener)
        (button or self.save).click()
        expect(self.error).to_be_visible()
        self.page.remove_listener("request", listener)
        assert not sent, f"Biểu mẫu sai vẫn gửi yêu cầu: {sent}"
        self.expect_open()
        return self.error.inner_text()

    def expect_error(self, text=None, field=None):
        """Thao tác bị từ chối: ngăn kéo còn mở, lý do hiện rõ, đúng ô được đánh dấu."""
        self.expect_open()
        expect(self.error).to_be_visible()
        if text:
            expect(self.error).to_contain_text(re.compile(re.escape(text), re.IGNORECASE))
        if field:
            expect(self.field(field)).to_have_attribute("aria-invalid", "true")
        return self.error.inner_text()

    def action(self, key):
        """Nút của một thao tác trong phần chi tiết."""
        return self.body.locator(f'[data-op="{key}"], [data-office-detail="{key}"]')

    def start(self, key):
        self.action(key).click()
        expect(self.save).to_be_visible()
        return self

    def fact(self, label):
        """Giá trị đứng sau nhãn `label` trong danh sách thông tin."""
        return self.body.locator("dt", has_text=re.compile(f"^{re.escape(label)}$")).first.locator("xpath=following-sibling::dd[1]")
