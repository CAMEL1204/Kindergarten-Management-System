"""Biên của từng ô nhập trên biểu mẫu: giá trị sai bị chặn, lỗi hiện rõ, dữ liệu không đổi, sửa lại thì lưu được.

Mỗi ca mở biểu mẫu của một thao tác bằng dữ liệu đúng, rồi lần lượt phá từng ô bằng các lớp giá trị sai và giá trị
ngay ngoài biên. Kiểu và tính bắt buộc của ô lấy từ `tests_backend/contract.py` (Phụ lục A của tài liệu).
"""
import pytest
from cases import CASES
from contract import ACTIONS
from playwright.sync_api import expect

LONG = "ệ" * 2001
BAD = {
    "t": ["   ", LONG], "n": ["0", "-1", "1.5", "1000000000000"], "c": ["-1", "1.5"], "s": [], "p": ["1234567"],
    "d": ["31/02/2026", "2026-10-1", "00/10/2026", "chữ"], "h": ["24:00", "08:60", "8:00", "chữ"],
    "m": ["13/2026", "00/2026", "2026", "chữ"],
}
IDENTITY = {"id", "tre", "dot", "taiKhoan", "nhanSu", "bangChot", "thucDon", "giamHo", "lop", "luotDon"}
# Biểu mẫu đi đường riêng, được kiểm biên ở tệp của phân hệ. Chốt điểm danh là hộp xác nhận, không có ô nhập.
SPECIAL = {("08", "trip"), ("08", "group_arrival"), ("08", "group_departure"), ("09", "lock")}
TARGETS = [a for a in ACTIONS if (a.screen, a.key) not in SPECIAL and any(f.name != "id" for f in a.fields)]
SETTLED = """() => !document.querySelector('#api-save').disabled &&
    (!document.querySelector('#api-drawer').open || !document.querySelector('#api-error').hidden)"""


class Form:
    """Một biểu mẫu đang mở với dữ liệu đúng."""

    def __init__(self, web, api, action):
        self.web, self.api, self.action = web, api, action
        self.intake = action.key in ("intake", "intake_submit")
        self.open()

    def open(self):
        self.api.reset()
        self.role, self.body = CASES[self.action.screen, self.action.key](self.api)
        self.screen = self.web.screen(self.role, self.action.screen, token=self.api.token(self.role))
        self.drawer = self.screen.drawer
        if self.intake:
            self.screen.start_intake()
            self.screen.fill_intake(self.body)
        else:
            self.screen.start(self.action.key, self.body)
            self.drawer.fill({name: value for name, value in self.body.items() if not isinstance(value, list) and
                              not (self.action.key == "absence" and self.role != "vp" and name == "tre")})
        self.before = self.api.snapshot()

    @property
    def button(self):
        return self.drawer.save_alt if self.action.key == "intake_submit" else self.drawer.save

    def usable(self, name):
        control = self.drawer.field(name)
        return control.count() == 1 and control.is_visible() and control.is_enabled()

    def kind(self, field):
        control = self.drawer.field(field.name)
        return "s" if control.evaluate("el => el.tagName") == "SELECT" else field.kind

    def press(self):
        """Bấm lưu. True nếu hệ thống nhận, False nếu biểu mẫu còn mở và có lỗi."""
        self.button.click()
        self.screen.page.wait_for_function(SETTLED)
        return not self.drawer.root.is_visible()


@pytest.mark.p1
@pytest.mark.parametrize("action", [pytest.param(a, id=a.id) for a in TARGETS])
def test_every_field_stops_bad_values(web, api, action, record_property):
    form = Form(web, api, action)
    problems, tried, absent = [], 0, []
    for field in action.fields:
        if field.name == "id" or field.kind == "r":
            continue
        if not form.usable(field.name):
            absent.append(field.name)
            continue
        kind = form.kind(field)
        good = form.drawer.field(field.name).input_value()
        for bad in ([""] if field.required and good else []) + (BAD[kind] if kind != "t" or field.required else [LONG]):
            if kind == "s" and form.drawer.field(field.name).locator('option[value=""]').count() == 0:
                continue  # Danh sách không có mục trống nên không thể bỏ chọn.
            tried += 1
            shown = "để trống" if bad == "" else "2001 ký tự" if bad == LONG else repr(bad)
            control = form.drawer.field(field.name)
            if kind in ("n", "c") and control.get_attribute("type") != "number":
                control.fill(bad)
            elif kind == "s":
                control.select_option(value=bad)
            else:
                control.fill(bad)
            if form.press():
                problems.append(f"{field.name}: {shown} vẫn được lưu")
                form.open()
                continue
            if not form.drawer.error.inner_text().strip():
                problems.append(f"{field.name}: {shown} bị chặn nhưng không có lý do")
            if bad == "" and control.get_attribute("aria-invalid") != "true":
                problems.append(f"{field.name}: {shown} bị chặn nhưng ô không được đánh dấu")
            if api.snapshot() != form.before:
                problems.append(f"{field.name}: {shown} bị chặn nhưng CSDL đã đổi")
                form.open()
            if kind == "s":
                control.select_option(value=good)
            else:
                control.fill(good)
    record_property("số giá trị sai đã thử", tried)
    record_property("ô không có trên biểu mẫu", ",".join(absent))
    assert not problems, "\n".join(problems)
    # Sau mọi lần bị chặn, dữ liệu đúng vẫn lưu được từ chính biểu mẫu đó.
    assert form.press(), form.drawer.error.inner_text()
    assert api.snapshot() != form.before


REASONS = [a for a in ACTIONS if any(f.name in ("ly_do", "y_kien", "ghi_chu", "noi_dung") for f in a.fields)
           and a.key.endswith(("_decide", "_reject", "_revoke", "_cancel", "_end", "cancel", "_state"))]


@pytest.mark.p0
@pytest.mark.parametrize("action", [pytest.param(a, id=a.id) for a in REASONS])
def test_reason_of_a_decision_is_typed_by_the_decider(web, api, action):
    """Lý do của quyết định phải do người quyết định nhập, không lấy sẵn chữ của người lập đề nghị."""
    role, body = CASES[action.screen, action.key](api)
    screen = web.screen(role, action.screen)
    drawer = screen.start(action.key, body)
    name = next(f.name for f in action.fields if f.name in ("ly_do", "y_kien", "ghi_chu", "noi_dung"))
    expect(drawer.field(name)).to_have_value("")
