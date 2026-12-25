"""Phân quyền trên giao diện: ma trận vai × màn hình, thao tác được mời, thu hồi giữa chừng, tự duyệt (Phụ lục A, B)."""
import re

import pytest
from cases import APPROVE, CASES, account, child, new_care, new_subsystem
from contract import ACTIONS, SCREENS, TITLES
from harness import PASSWORD, USERS
from pages import SCREEN_PAGES
from playwright.sync_api import expect

pytestmark = pytest.mark.p0
ALLOWED = {number: roles.split() for number, roles in SCREENS.items()}
PAIRS = [(role, number) for number in ALLOWED for role in USERS]
SEEN = [pair for pair in PAIRS if pair[0] in ALLOWED[pair[1]]]
DENIED = [pair for pair in PAIRS if pair[0] not in ALLOWED[pair[1]]]


def ids(pairs):
    return [f"{role}-MH{number}" for role, number in pairs]


@pytest.mark.parametrize("role,number", SEEN, ids=ids(SEEN))
def test_allowed_screen_opens_with_its_data(web, role, number):
    screen = web.screen(role, number)
    expect(screen.page.locator("aside#sidebar a[aria-current=page]")).to_have_count(1)
    expect(screen.message).to_be_hidden()
    assert screen.page.locator("body").inner_text().count("undefined") == 0
    assert "[object Object]" not in screen.page.locator("body").inner_text()


@pytest.mark.parametrize("role,number", DENIED, ids=ids(DENIED))
def test_denied_screen_redirects_with_a_reason(web, role, number):
    screen = web.screen(role, number, wait=False)
    screen.page.wait_for_url(lambda url: f"/mh-{number}/" not in url)
    expect(screen.page.locator("#api-records")).to_be_visible()
    expect(screen.message).to_contain_text(f"không có quyền mở MH-{number}")
    landed = re.search(r"/mh-(\d\d)/", screen.page.url)[1]
    assert role in ALLOWED[landed]


@pytest.mark.parametrize("role", list(USERS))
def test_menu_lists_exactly_the_screens_of_the_role(web, role):
    first = next(number for number in ALLOWED if role in ALLOWED[number])
    screen = web.screen(role, first)
    links = screen.page.locator("aside#sidebar a[href*='mh-']").evaluate_all("list => list.map(a => a.getAttribute('href'))")
    listed = {re.search(r"mh-(\d\d)", link)[1] for link in links}
    assert listed == {number for number in ALLOWED if role in ALLOWED[number]}


@pytest.mark.parametrize("role,number", SEEN, ids=ids(SEEN))
def test_screen_offers_only_the_actions_of_the_role(web, api, role, number):
    """Danh sách thao tác giao diện nhận về phải đúng Phụ lục A, không thừa thao tác của vai khác."""
    offered = {action["key"] for action in api.screen(role, number).json["actions"]}
    assert offered == {a.key for a in ACTIONS if a.screen == number and role in a.roles}
    screen = web.screen(role, number)
    shown = screen.page.locator("#api-actions option").evaluate_all("list => list.map(o => o.value).filter(Boolean)")
    assert set(shown) <= offered


def walk(screen):
    """Đi hết các bảng của màn hình, mở chi tiết dòng đầu tiên. Trả về các nhãn còn là tên cột thô."""
    page = screen.page
    keys = page.locator("#api-tabs [data-panel]").evaluate_all("list => list.map(b => b.dataset.panel)")
    lookups = page.locator("#api-office-lookup option").evaluate_all("list => list.map(o => o.value).filter(Boolean)")
    raw = set()
    for key in [*keys, *lookups]:
        screen.open(tab=key)
        expect(page.locator("#api-title")).not_to_have_text("")
        details = page.locator("#api-rows").get_by_role("button", name=re.compile("^(Mở chi tiết|Xem và quyết định|Xem)"))
        if details.count():
            details.first.click()
            screen.drawer.expect_open()
            labels = screen.drawer.body.locator("dt").all_inner_texts()
            raw |= {f"{key}: {label}" for label in labels if re.fullmatch(r"[a-z][a-z0-9_ ]*", label.strip())}
            text = screen.drawer.root.inner_text()
            assert "undefined" not in text and "[object Object]" not in text, key
            screen.drawer.close()
    return raw


@pytest.mark.parametrize("role,number", SEEN, ids=ids(SEEN))
def test_every_table_and_detail_opens(web, role, number):
    walk(web.screen(role, number))


@pytest.mark.parametrize("number", list(ALLOWED))
def test_detail_labels_are_vietnamese(web, number):
    """design-system §4: nhãn là tiếng Việt, không phải tên cột CSDL ("dinh danh", "luc phat hanh")."""
    raw = walk(web.screen(ALLOWED[number][0], number))
    assert not raw, f"Nhãn là tên cột CSDL: {sorted(raw)}"


# ---- hàng đợi ----
@pytest.mark.parametrize("role", ["bgh", "deputy"])
def test_every_queue_link_opens_the_waiting_items(web, api, role):
    """Mỗi dòng ở Hàng đợi mở đúng danh sách có việc đang chờ."""
    for key in ("guardian_main_decide", "birthdate_decide", "intake_decide", "care_confirm"):
        CASES["04", key](api)
    CASES["02", "catalog_approve"](api)
    CASES["07", "plan_decide"](api)
    CASES["12", "bill_decide"](api)
    CASES["14", "report_decide"](api)
    context = web.context(role, api.token(role))
    page = context.new_page()
    page.goto(f"/index.html?hub=1&role={role}")
    links = page.locator(".entry-queue-group a")
    expect(links.first).to_be_visible()
    targets = links.evaluate_all("list => list.map(a => [a.getAttribute('href'), a.innerText])")
    assert len(targets) >= 4
    for href, text in targets:
        page.goto("/" + href)
        expect(page.locator("#api-records")).to_be_visible()
        expect(page.locator("#api-rows tr:not(:has(td.empty))"), text).not_to_have_count(0)


@pytest.mark.parametrize("role", ["bgh", "deputy"])
def test_queue_count_matches_the_open_list(web, api, role):
    for key in ("guardian_main_decide", "birthdate_decide", "intake_decide"):
        CASES["04", key](api)
    items = {}
    for item in api.http("GET", "/api/inbox", headers=api.headers(role)).json["items"]:
        items[item["screen"]] = items.get(item["screen"], 0) + item["count"]
    for number, total in items.items():
        screen = web.screen(role, number, tab="decision_queue", pending=1)
        if screen.page.locator('#api-tabs [data-panel="decision_queue"]').count():
            expect(screen.page.locator("#api-rows [data-queue-row]"), f"MH-{number}").to_have_count(total)


# ---- quyền đổi trong lúc màn hình đang mở ----
def test_revoked_subsystem_blocks_the_next_action_and_keeps_the_other_role(web, api):
    """UC-01, ca Thu hồi kiêm nhiệm: vai Kế toán mất ngay, vai Văn phòng vẫn dùng được."""
    grant = new_subsystem(api)
    screen = web.screen("vp", "04")
    screen.page.goto("/mh-13/index.html?role=kt&tab=receipts")
    screen.ready()
    api.ok("bgh", "01", "subsystem_revoke", {"id": grant, "ly_do": "Hết kiêm nhiệm"})
    screen.primary.click()
    before = api.snapshot()
    drawer = screen.drawer.expect_open()
    drawer.fill({"tre": child(api), "so_bien_lai": "BL-E2E", "so_tien": 100000, "phuong_thuc": "Tiền mặt"})
    reply = drawer.submit()
    assert reply.status == 403, reply.text()
    drawer.expect_error()
    assert api.snapshot() == before
    screen.page.goto("/mh-04/index.html?role=vp")
    screen.ready()


def test_revoked_guard_duty_blocks_the_open_screen(web, api):
    """QT02: thu hồi quyền trực, thao tác trên màn hình đang mở bị chặn."""
    from cases import WED
    api.at(WED, "07:40")
    grants = api.rows("SELECT id FROM CAP_QUYEN c WHERE taiKhoan=? AND luc_thu_hoi IS NULL", account(api, "gv.mai"))
    screen = web.screen("truc", "08", tab="checkin")
    for grant in grants:
        api.ok("bgh", "01", "revoke", {"id": grant["id"]})
    before = api.snapshot()
    screen.page.locator("[data-arrive]").first.click()
    reply = screen.drawer.expect_open().submit()
    assert reply.status in (401, 403), reply.text()
    screen.drawer.expect_error()
    assert api.snapshot() == before


def test_locked_account_cannot_save_from_an_open_form(web, api):
    screen = web.screen("vp", "04", token=api.login("vp.ngoc"))
    drawer = screen.start_primary("contacts")
    drawer.fill({"ho_ten": "Người lạ", "quan_he": "Cô", "sdt": "0912345678", "dinh_danh": "001050000099"})
    api.ok("bgh", "01", "account_state", {"id": account(api, "vp.ngoc"), "trang_thai": "Khóa", "ly_do": "Nghỉ"})
    before = api.snapshot()
    assert drawer.submit().status == 401
    drawer.expect_error()
    assert api.snapshot() == before
    screen.page.reload()
    expect(screen.page.locator("#login")).to_be_visible()


# ---- không ai duyệt hồ sơ của mình ----
def test_nobody_confirms_a_record_they_wrote(web, api):
    """UC-01, ca Kiêm nhiệm tự duyệt: Phó hiệu trưởng giữ thêm Văn phòng tự ghi lưu ý rồi tự xác nhận."""
    new_subsystem(api, username="bgh.huong", role="vp", reason="Kiêm văn phòng")
    token = api.token("deputy")
    reply = api.http("POST", "/api/screens/04/actions/care", CASES["04", "care"](api)[1],
                     {"X-Demo-Role": "vp", "X-Session-Token": token})
    assert reply.status == 200, reply
    screen = web.screen("deputy", "04")
    before = api.snapshot()
    drawer = screen.open_record("care", reply.json["id"]).start("care_confirm")
    answer = drawer.submit()
    assert answer.status == 403, answer.text()
    drawer.expect_error()
    assert api.snapshot() == before


def test_colleague_can_confirm_that_record(web, api):
    key = new_care(api, child(api))
    screen = web.screen("deputy", "04")
    assert screen.open_record("care", key).start("care_confirm").submit().status == 200
    screen.expect_done()


# ---- đổi vai ----
def test_person_with_two_roles_switches_and_sees_only_the_chosen_one(web, api):
    new_subsystem(api)
    entry = web.guest().open().login("vp.ngoc", PASSWORD).expect_screen("04", "vp")
    entry.page.goto("/index.html?hub=1&role=kt")
    entry.expect_hub()
    listed = entry.page.locator("#sidebar a[href*='mh-']").evaluate_all("list => list.map(a => a.getAttribute('href'))")
    assert {re.search(r"mh-(\d\d)", link)[1] for link in listed} == {n for n in ALLOWED if "kt" in ALLOWED[n]}


def test_unknown_role_in_the_address_falls_back_with_a_reason(web):
    screen = web.screen("vp", "04", wait=False)
    screen.page.goto("/mh-04/index.html?role=bgh")
    screen.ready()
    expect(screen.message).to_contain_text("Vai trò đã chọn không còn hiệu lực.")
    assert screen.page.evaluate("sessionStorage.getItem('kindergarten-api-role')") == "vp"


@pytest.mark.parametrize("number", list(ALLOWED))
def test_screen_name_matches_the_matrix(web, number):
    screen = web.screen(ALLOWED[number][0], number)
    expect(screen.page.locator("aside#sidebar a[aria-current=page]")).to_have_text(TITLES[number])


assert set(SCREEN_PAGES) == set(ALLOWED) and APPROVE
