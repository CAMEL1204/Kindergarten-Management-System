"""Trình tự nhiều bước của P1: tái nhập, dạy thay, đổi thực đơn sau thông báo, nguồn báo cáo đổi sau duyệt."""
import pytest
from cases import APPROVE, NEXT_WEEK, PAPERS, account, child, group, move, new_menu, new_staff, paper, report, substitute_body
from harness import PASSWORD
from playwright.sync_api import expect

pytestmark = pytest.mark.p1


def test_returning_child_keeps_the_old_code(web, api):
    """UC-11, ca Trẻ quay lại; HS01 bước 3: đợt tiếp nhận mới trên cùng mã trẻ, đợt cũ vẫn tra được."""
    tre = child(api)
    code, total = api.get("TRE", tre)["ma"], api.count("TRE")
    before = api.count("DOT_TIEP_NHAN", "tre=?", tre)
    move(api, tre, "Thôi học", "2026-10-19")
    api.at("2026-10-20", "08:00")
    screen = web.screen("vp", "04")
    drawer = screen.start_intake()
    screen.page.locator("#api-intake-mode").select_option("reentry")
    expect(drawer.field("ma_tre")).to_be_hidden()
    screen.fill_intake({"tre": tre, "ma": "TN-TAI-NHAP", "kenh": "Trực tiếp", "ngay_du_kien": "2026-10-26",
                        "giay_to": [paper(kind, due="2026-10-26", received="2026-10-20") for kind in PAPERS]})
    reply = drawer.submit(drawer.save_alt)
    assert reply.status == 200, reply.text()
    drawer.expect_closed()
    head = web.screen("bgh", "04")
    key = api.value("SELECT id FROM DOT_TIEP_NHAN WHERE ma='TN-TAI-NHAP'")
    assert head.perform("intake_decide", {"id": key, "quyet_dinh": APPROVE}).status == 200
    head.expect_done()
    assert (api.count("TRE"), api.get("TRE", tre)["ma"]) == (total, code)
    assert api.count("DOT_TIEP_NHAN", "tre=?", tre) == before + 1


@pytest.mark.parametrize("day,sees", [("2026-10-16", False), ("2026-10-19", True), ("2026-10-20", True), ("2026-10-21", False)],
                         ids=["trước", "ngày đầu", "ngày cuối", "sau"])
def test_substitute_has_the_class_only_on_the_leave_days(web, api, day, sees):
    """PC04, QT-PC-04: người dạy thay chỉ có quyền lớp trong các ngày giáo viên chính nghỉ."""
    person = new_staff(api, teaching=True, degree=True)
    api.ok("bgh", "01", "account", {"nhanSu": person, "ten_dang_nhap": "gv.thay", "password": PASSWORD, "vai_tro_co_ban": "gv"})
    line = api.ok("vp", "07", "assignment", substitute_body(api, person))["id"]
    head = web.screen("bgh", "07")
    assert head.perform("substitute_decide", {"id": line, "quyet_dinh": APPROVE}).status == 200
    head.expect_done()
    api.at(day, "08:00")
    entry = web.guest().open().login("gv.thay", PASSWORD)
    if sees:
        entry.expect_screen("08", "gv")
        expect(entry.page.locator("[data-arrive]")).not_to_have_count(0)
    else:
        expect(entry.page.locator("#api-records")).to_be_visible()
        expect(entry.page.locator("[data-arrive]")).to_have_count(0)
    assert account(api, "gv.thay")


def test_menu_changed_after_the_notice_warns_the_teacher(web, api):
    """QT-SA-06: đổi món sau khi đã thông báo thì giáo viên thấy món cũ và món mới."""
    menu, _ = new_menu(api, step=2)
    api.ok("gv", "10", "announce", {"id": menu, "lop": group(api, "A")})
    kitchen = web.screen("bep", "10")
    assert kitchen.perform("menu", {"tuan": NEXT_WEEK}).status == 200
    kitchen.expect_done()
    second = api.value("SELECT max(id) FROM THUC_DON")
    api.ok("bep", "10", "meal", {"thucDon": second, "ngay": NEXT_WEEK, "bua": "Trưa", "mon": "Tôm rang"})
    assert kitchen.perform("menu_submit", {"id": second}).status == 200
    kitchen.expect_done()
    head = web.screen("bgh", "10")
    assert head.perform("menu_decide", {"id": second, "quyet_dinh": APPROVE}).status == 200
    head.expect_done()
    teacher = web.screen("gv", "10", tab="changed_meals")
    row = teacher.row("19/10/2026")
    expect(row).to_have_count(1)
    row.get_by_role("button", name="Mở chi tiết").click()
    drawer = teacher.drawer.expect_open()
    expect(drawer.root).to_contain_text("Tôm rang")
    expect(drawer.root).to_contain_text("Cơm, thịt kho, canh rau")


def test_approved_report_is_flagged_when_its_source_changes(web, api):
    """UC-10, QT-BC-05: nguồn đổi sau khi duyệt thì bản tổng hợp hiện Cần cập nhật, số đã duyệt giữ nguyên."""
    key = report(api, step=2)
    code = api.value("SELECT b.ma FROM BAO_CAO b JOIN PHIEN_BAN_BAO_CAO p ON p.baoCao=b.id WHERE p.id=?", key)
    screen = web.screen("bgh", "14", tab="school")
    expect(screen.row(code)).to_have_count(1)
    expect(screen.row(code)).not_to_contain_text("Cần cập nhật")
    move(api, child(api), "Thôi học", "2026-10-19")
    screen.reload()
    expect(screen.row(code)).to_contain_text("Cần cập nhật")


@pytest.mark.parametrize("role,number,panel", [("kt", "14", "mine"), ("bep", "14", "mine"), ("gv", "14", "mine")])
def test_department_never_sees_reports_of_another(web, api, role, number, panel):
    """BC02: nháp và bản đã gửi của Văn phòng không hiện ở bộ phận khác."""
    key = report(api, step=1)
    code = api.value("SELECT b.ma FROM BAO_CAO b JOIN PHIEN_BAN_BAO_CAO p ON p.baoCao=b.id WHERE p.id=?", key)
    screen = web.screen(role, number, tab=panel)
    expect(screen.row(code)).to_have_count(0)
    assert code not in str(api.screen(role, number).json)
