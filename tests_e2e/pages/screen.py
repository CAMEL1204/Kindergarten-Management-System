"""Khung chung của 14 màn hình: tab, tra cứu, bảng, tìm lọc, thông báo và ngăn kéo."""
from urllib.parse import urlencode

from playwright.sync_api import expect

from .drawer import Drawer
from .entry import Account


class ScreenPage:
    number = ""

    def __init__(self, page, api, role):
        self.page, self.api, self.role = page, api, role
        self.drawer = Drawer(page)
        self.account = Account(page)
        self.heading = page.locator("main h1")
        self.message = page.locator("#api-message")
        self.title = page.locator("#api-title")
        self.table_rows = page.locator("#api-rows tr:not(:has(td.empty))")
        self.empty = page.locator("#api-rows td.empty")
        self.search_box = page.locator("#api-search")
        self.clear_filters = page.locator("#api-clear-filters", has_text="Xóa bộ lọc")
        self.primary = page.locator("#api-office-primary, #api-single-action").locator("visible=true")
        self.notices = page.locator("#api-notices .notice")
        self.sidebar = page.locator("aside#sidebar nav.nav")

    # ---- mở màn hình ----
    def open(self, wait=True, **query):
        params = urlencode({"role": self.role, **{key: value for key, value in query.items() if value is not None}})
        self.page.goto(f"/mh-{self.number}/index.html?{params}")
        return self.ready() if wait else self

    def ready(self):
        expect(self.page.locator("#api-records")).to_be_visible()
        return self

    def reload(self):
        self.page.reload()
        return self.ready()

    # ---- bảng ----
    def tab(self, key):
        self.page.locator(f'#api-tabs [data-panel="{key}"]').click()
        expect(self.page.locator(f'#api-tabs [data-panel="{key}"]')).to_have_attribute("aria-pressed", "true")
        return self

    def lookup(self, key):
        self.page.locator("#api-office-lookup").select_option(key)
        return self

    def row(self, text):
        """Dòng trong bảng có chứa chữ `text`."""
        return self.table_rows.filter(has_text=text)

    @property
    def selected(self):
        """Dòng được mở bằng `?record=`."""
        return self.page.locator("#api-rows tr.api-selected")

    def search(self, text):
        self.search_box.fill(text)
        return self

    def open_record(self, panel, record, **query):
        """Mở bảng `panel` với bản ghi `record` được đưa lên đầu, rồi mở chi tiết."""
        self.open(tab=panel, record=record, **query)
        expect(self.selected).to_have_count(1)
        self.selected.get_by_role("button", name="Mở chi tiết").click()
        self.drawer.expect_open()
        return self.drawer

    def inline(self, panel, record, key, **query):
        """Bấm nút thao tác nằm ngay trên dòng của bản ghi."""
        self.open(tab=panel, record=record, **query)
        expect(self.selected).to_have_count(1)
        self.selected.locator(f'[data-office-action="{key}"]').click()
        self.drawer.expect_open()
        return self.drawer

    def open_queue(self, kind, **query):
        """Mở việc duy nhất thuộc loại `kind` ở tab Chờ quyết định."""
        self.open(tab="decision_queue", pending=1, **query)
        row = self.row(kind)
        expect(row).to_have_count(1)
        row.get_by_role("button", name="Xem và quyết định").click()
        return self.drawer.expect_open()

    def start_primary(self, panel, **query):
        """Mở biểu mẫu bằng nút chính ở đầu bảng."""
        self.open(tab=panel, **query)
        self.primary.click()
        self.drawer.expect_open()
        return self.drawer

    def metric(self, label):
        return self.page.locator(".metric").filter(
            has=self.page.locator("span", has_text=label)).first.locator("strong")

    # ---- thông báo ----
    def expect_message(self, text):
        expect(self.message).to_be_visible()
        expect(self.message).to_contain_text(text)
        return self

    def expect_done(self, text="Đã lưu."):
        self.drawer.expect_closed()
        return self.expect_message(text)
