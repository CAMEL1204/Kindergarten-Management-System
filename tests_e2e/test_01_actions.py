"""Đường đúng của từng thao tác: đủ các thao tác trong Phụ lục A đều làm được bằng tay trên giao diện.

Bối cảnh và dữ liệu nhập lấy từ `tests_backend/cases.py`. Mỗi ca đi từ màn hình, mở biểu mẫu, điền, lưu,
đọc thông báo rồi đối chiếu CSDL đã đổi.
"""
import pytest
from cases import CASES, report
from contract import ACTIONS, SCREENS
from playwright.sync_api import expect

# Phần thân yêu cầu mà giao diện tự điền thay người dùng, nên không có ô để gõ.
AUTOMATIC = {("08", "group_arrival"): ("gio",), ("08", "trip"): ("gio", "giamHo", "ghi_chu")}
P0 = {"01", "08", "12", "13"}
P2 = {"02", "03", "10"}
MESSAGES = {
    ("04", "intake"): "Đã lưu nháp hồ sơ TN-TM-01", ("04", "intake_submit"): "Đã trình duyệt hồ sơ TN-TM-01",
    ("09", "lock"): "Đã chốt điểm danh lớp A.", ("13", "receipt"): "Đã phát hành biên lai BL-T1",
    ("08", "trip"): "Đón lúc 07:40", ("08", "group_arrival"): "Đã ghi đón 3/3 trẻ",
    ("08", "group_departure"): "Đã ghi trả 3/3 trẻ",
}


def level(action):
    return pytest.mark.p0 if action.screen in P0 else pytest.mark.p2 if action.screen in P2 else pytest.mark.p1


@pytest.mark.parametrize("action", [pytest.param(action, id=action.id, marks=level(action)) for action in ACTIONS])
def test_every_action_works_from_its_screen(web, api, action):
    role, body = CASES[action.screen, action.key](api)
    before = api.snapshot()
    screen = web.screen(role, action.screen)
    reply = screen.perform(action.key, body, skip=AUTOMATIC.get((action.screen, action.key), ()))
    assert reply.status == 200, reply.text()
    screen.expect_done(MESSAGES.get((action.screen, action.key), "Đã lưu."))
    assert api.snapshot() != before, "Giao diện báo đã lưu nhưng CSDL không đổi"


# Các vai khác cùng được phép theo Phụ lục A. gv2, gv3 dùng đúng giao diện của gv, chỉ khác lớp.
OTHERS = [(action, role) for action in ACTIONS for role in action.roles[1:]
          if role in SCREENS[action.screen].split() and role not in ("gv", "gv2", "gv3")]


def own_body(api, action, role, body):
    """Mục danh mục và báo cáo chỉ người lập mới trình, sửa, gửi: dựng bản của chính vai đang kiểm."""
    if (action.screen, role) == ("02", "kt") and action.key in ("catalog_submit", "catalog_cancel"):
        fee = {"loai": "Biểu phí", "ma": "BP-E2E", "gia_tri": "100000", "tu_ngay": "2026-12-01"}
        return {"id": api.ok("kt", "02", "catalog", fee)["id"]}
    if action.key in ("report_edit", "report_send"):
        return {**body, "id": report(api, role)}
    return body


@pytest.mark.parametrize("action,role", [pytest.param(a, r, id=f"{a.id}-{r}", marks=level(a)) for a, r in OTHERS])
def test_every_allowed_role_finds_the_action(web, api, action, role):
    """Vai được phép thì phải có nút để làm, không chỉ có quyền ở máy chủ."""
    usual, body = CASES[action.screen, action.key](api)
    screen = web.screen(role, action.screen)
    if action.key in ("group_arrival", "group_departure"):
        screen.open(tab="checkin" if action.key == "group_arrival" else "checkout")
        expect(screen.group_save).to_be_visible()
        return
    drawer = screen.start(action.key, own_body(api, action, role, body))
    expect(drawer.save).to_be_visible()
    if action.key not in ("intake", "intake_submit", "trip"):  # Ba biểu mẫu này có bố cục riêng, kiểm ở tệp nghiệp vụ.
        required = [field.name for field in action.fields if field.required]
        missing = [name for name in required if name not in ("id", "taiKhoan") and not drawer.field(name).count()]
        assert not missing, f"Mở nhầm biểu mẫu, thiếu ô {missing}: {drawer.title.inner_text()}"
