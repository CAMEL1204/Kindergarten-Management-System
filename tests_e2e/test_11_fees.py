"""MH-12 lập bảng phải thu, MH-13 thu tiền, dư có, chứng từ (UC-06, UC-07, UAT HP01–HP06)."""
import re

import pytest
from cases import CASES, NOV, OCT, bill, charges, child, move, overdue_bill, receive, voucher
from playwright.sync_api import expect

pytestmark = pytest.mark.p0


def total(api, key):
    return sum(row["so_tien"] for row in charges(api, key).values())


def vnd(amount):
    return f"{amount:,}".replace(",", ".") + " ₫"


def debt(api, tre):
    rows = [row for row in api.panel("kt", "13", "debts") if row["ma"] == api.get("TRE", tre)["ma"]]
    return sum(row["con_no"] for row in rows)


@pytest.fixture
def owing(api):
    """Trẻ có bảng tháng 10 đã phát hành. Trả về (ID trẻ, số tiền phải nộp)."""
    tre = child(api)
    return tre, total(api, bill(api, tre, step=3))


def pay(screen, tre, amount, number="BL-E2E", **extra):
    screen.start_primary("receipts")
    return screen.drawer.fill({"tre": tre, "so_bien_lai": number, "so_tien": amount, "phuong_thuc": "Tiền mặt", **extra})


# ---- bảng phải thu ----
def test_bill_from_draft_to_published_on_the_screen(web, api):
    """HP01: lập, trình, duyệt, phát hành bằng ba lượt thao tác của kế toán và một của hiệu trưởng."""
    tre = child(api)
    clerk = web.screen("kt", "12")
    assert clerk.perform("bill", {"tre": tre, "ky": OCT}).status == 200
    clerk.expect_done()
    key = api.value("SELECT max(id) FROM BANG_PHAI_THU")
    assert clerk.perform("bill_submit", {"id": key}).status == 200
    clerk.expect_done()
    head = web.screen("bgh", "12")
    assert head.perform("bill_decide", {"id": key, "quyet_dinh": "Đã duyệt"}).status == 200
    head.expect_done()
    assert clerk.perform("bill_publish", {"id": key}).status == 200
    clerk.expect_done()
    screen = web.screen("kt", "13", tab="debts", period="*")
    expect(screen.row(api.get("TRE", tre)["ho_ten"]).first).to_be_visible()
    assert debt(api, tre) == total(api, key) > 0


def test_child_has_one_bill_per_period(web, api, owing):
    tre, _ = owing
    screen = web.screen("kt", "12")
    before = api.snapshot()
    assert screen.perform("bill", {"tre": tre, "ky": OCT}).status == 409
    screen.drawer.expect_error()
    assert api.snapshot() == before


def test_rejected_bill_goes_back_to_draft(web, api):
    key = bill(api, child(api), step=1)
    head = web.screen("bgh", "12")
    assert head.perform("bill_decide", {"id": key, "quyet_dinh": "Từ chối", "y_kien": "Sai số ngày"}).status == 200
    head.expect_done()
    clerk = web.screen("kt", "12", tab="bill", record=key, period="*")
    expect(clerk.selected).to_contain_text("Nháp")
    expect(clerk.selected.locator('[data-office-action="bill_submit"]')).to_be_visible()


def test_returning_a_bill_asks_for_an_opinion(web, api):
    """UC-06 bước 10: Ban giám hiệu trả lại kèm ý kiến, bảng về Nháp."""
    key = bill(api, child(api), step=1)
    head = web.screen("bgh", "12")
    drawer = head.start("bill_decide", {"id": key}).fill({"quyet_dinh": "Từ chối"})
    expect(drawer.form.locator("textarea, input[type=text]"), "Biểu mẫu trả lại không có ô ghi ý kiến").not_to_have_count(0)


@pytest.mark.parametrize("opinion", ["", "   "], ids=["trống", "chỉ dấu cách"])
def test_bill_is_not_returned_without_an_opinion(web, api, opinion):
    key = bill(api, child(api), step=1)
    head = web.screen("bgh", "12")
    before = api.snapshot()
    drawer = head.start("bill_decide", {"id": key}).fill({"quyet_dinh": "Từ chối", "y_kien": opinion})
    assert drawer.submit().status == 409
    drawer.expect_error("Cần ý kiến khi trả lại bảng thu.")
    assert api.snapshot() == before


def test_accountant_reads_the_opinion_and_the_next_decision_starts_empty(web, api):
    """Kế toán thấy ý kiến ngay trên dòng và trong chi tiết. Trình lại thì ô ý kiến của người duyệt để trống."""
    key = bill(api, child(api), step=1)
    head = web.screen("bgh", "12")
    head.perform("bill_decide", {"id": key, "quyet_dinh": "Từ chối", "y_kien": "Thừa một ngày ăn"})
    head.expect_done()
    clerk = web.screen("kt", "12", tab="bill", record=key, period="*")
    expect(clerk.selected).to_contain_text("Ý kiến · Thừa một ngày ăn")
    assert clerk.perform("bill_submit", {"id": key}).status == 200
    clerk.expect_done()
    head = web.screen("bgh", "12")
    drawer = head.start("bill_decide", {"id": key})
    expect(drawer.field("y_kien")).to_have_value("")
    assert drawer.fill({"quyet_dinh": "Đã duyệt"}).submit().status == 200
    head.expect_done()
    row = api.get("BANG_PHAI_THU", key)
    assert (row["trang_thai"], row["y_kien"]) == ("Đã duyệt", None)


@pytest.mark.parametrize("step,shown", [(0, {"bill_submit", "reconcile"}), (1, set()), (2, {"bill_publish"}), (3, set())])
def test_bill_buttons_follow_its_state(web, api, step, shown):
    key = bill(api, child(api), step=step)
    screen = web.screen("kt", "12", tab="bill", record=key, period="*")
    buttons = screen.selected.locator("[data-office-action]").evaluate_all("list => list.map(b => b.dataset.officeAction)")
    assert set(buttons) == shown


def test_closed_period_is_not_offered(web, api):
    from cases import new_period
    key = new_period(api)
    screen = web.screen("kt", "12")
    options = screen.start_primary("bill", period="*").field("ky").locator(f'option[value="{key}"]')
    expect(options).to_have_count(1)
    api.ok("kt", "12", "period_close", {"id": key})
    screen.open()
    expect(screen.start_primary("bill", period="*").field("ky").locator(f'option[value="{key}"]')).to_have_count(0)


@pytest.mark.parametrize("changes,field", [
    ({"ma": "2026-10"}, "ma"), ({"den_ngay": "2026-11-30"}, "den_ngay"), ({"han_nop": ""}, "han_nop"),
    ({"ma": "13/2026"}, "ma"), ({"tu_ngay": "31/11/2026"}, "tu_ngay")],
    ids=["trùng kỳ", "ngày cuối trước ngày đầu", "thiếu hạn", "tháng 13", "31/11"])
def test_wrong_period_is_refused(web, api, changes, field):
    good = {"ma": "2026-12", "tu_ngay": "2026-12-01", "den_ngay": "2026-12-31", "han_nop": "2026-12-10"}
    screen = web.screen("kt", "12")
    before = api.snapshot()
    drawer = screen.start("period_add", good).fill({**good, **changes})
    drawer.save.click()
    drawer.expect_error()
    assert api.snapshot() == before
    assert drawer.fill(good).submit().status == 200


def test_reconcile_twice_adds_nothing(web, api):
    """UC-06, ca Chạy lại đối soát."""
    key = bill(api, child(api), NOV)
    screen = web.screen("kt", "12")
    body = {"id": key, "kyGoc": OCT}
    screen.perform("reconcile", body)
    screen.expect_done()
    first = charges(api, key)
    screen.perform("reconcile", body)
    screen.drawer.expect_closed()
    assert charges(api, key).keys() == first.keys() and total(api, key) == sum(r["so_tien"] for r in first.values())


# ---- thu tiền ----
@pytest.mark.parametrize("gap", [-1, 0, 1, 300000], ids=["thiếu 1đ", "vừa đủ", "thừa 1đ", "thừa 300.000đ"])
def test_payment_around_the_amount_due(web, api, owing, gap):
    tre, due = owing
    screen = web.screen("kt", "13")
    assert pay(screen, tre, due + gap).submit().status == 200
    screen.expect_done("Đã phát hành biên lai BL-E2E")
    assert debt(api, tre) == max(0, -gap)
    receipt = api.row("SELECT * FROM PHIEU_THU WHERE so_bien_lai='BL-E2E'")
    credit = api.value("SELECT coalesce(sum(so_tien),0) FROM SO_DU_CO WHERE phieuNguon=?", receipt["id"])
    assert (receipt["so_tien"], credit) == (due + gap, max(0, gap))
    drawer = screen.open_record("receipts", receipt["id"], period="*")
    expect(drawer.fact("Số biên lai")).to_have_text("BL-E2E")
    expect(drawer.root).to_contain_text(vnd(due + gap)[:-2])


@pytest.mark.parametrize("amount", ["", "0", "-1", "1.5", "1000000000000000000000"],
                         ids=["bỏ trống", "0", "âm", "lẻ", "quá lớn"])
def test_wrong_amount_is_refused_and_can_be_corrected(web, api, owing, amount):
    tre, due = owing
    screen = web.screen("kt", "13")
    before = api.snapshot()
    drawer = pay(screen, tre, amount)
    drawer.save.click()
    drawer.expect_error()
    expect(drawer.field("so_tien")).to_have_attribute("aria-invalid", "true")
    assert api.snapshot() == before
    assert drawer.fill({"so_tien": due}).submit().status == 200


@pytest.mark.parametrize("text", ["abc", "1e5", "1.000.000"])
def test_text_in_the_amount_never_becomes_another_number(web, api, owing, text):
    """Gõ bằng bàn phím: hệ thống báo lỗi, hoặc ghi đúng con số người dùng nhìn thấy trong ô."""
    tre, _ = owing
    screen = web.screen("kt", "13")
    drawer = pay(screen, tre, "")
    drawer.field("so_tien").press_sequentially(text)
    seen = drawer.field("so_tien").evaluate("el => el.validity.badInput ? 'hỏng' : el.value")
    drawer.save.click()
    expect(drawer.error.or_(screen.message).locator("visible=true").first).to_be_visible()
    if drawer.error.is_visible():
        assert not api.count("PHIEU_THU", "so_bien_lai='BL-E2E'")
    else:
        assert seen not in ("hỏng", "")
        assert api.value("SELECT so_tien FROM PHIEU_THU WHERE so_bien_lai='BL-E2E'") == int(float(seen))


def test_receipt_number_is_unique(web, api, owing):
    tre, _ = owing
    receive(api, tre, 1000, "BL-E2E")
    screen = web.screen("kt", "13")
    before = api.snapshot()
    drawer = pay(screen, tre, 1000)
    assert drawer.submit().status == 409
    drawer.expect_error()
    assert api.snapshot() == before
    assert drawer.fill({"so_bien_lai": "BL-E2F"}).submit().status == 200


def test_double_click_takes_the_money_once(web, api, owing):
    tre, due = owing
    screen = web.screen("kt", "13")
    pay(screen, tre, 1000).save.dblclick()
    screen.expect_done("Đã phát hành biên lai BL-E2E")
    assert api.count("PHIEU_THU", "tre=?", tre) == 1 and debt(api, tre) == due - 1000


def test_transfer_must_be_checked_against_the_statement(web, api, owing):
    """HP04: chuyển khoản chưa đối chiếu thì chưa có biên lai, nợ chưa giảm."""
    tre, due = owing
    screen = web.screen("kt", "13")
    drawer = pay(screen, tre, due, phuong_thuc="Chuyển khoản")
    drawer.save.click()
    drawer.expect_error()
    assert debt(api, tre) == due and not api.count("PHIEU_THU", "tre=?", tre)
    assert drawer.fill({"doi_chieu": "Đã đối chiếu"}).submit().status == 200
    screen.expect_done("Đã phát hành biên lai BL-E2E")
    assert debt(api, tre) == 0


def test_money_goes_to_the_oldest_period_first(web, api):
    """QT-HP-07: phân bổ kỳ cũ trước, phần thừa thành số dư có."""
    tre = child(api)
    october, november = bill(api, tre, OCT, step=3), bill(api, tre, NOV, step=3)
    screen = web.screen("kt", "13")
    pay(screen, tre, total(api, october) + 1000).submit()
    screen.expect_done("Đã phát hành biên lai BL-E2E")
    paid = {row["bang"]: row["tien"] for row in api.rows(
        "SELECT k.bang, sum(p.so_tien) AS tien FROM PHAN_BO_THANH_TOAN p JOIN KHOAN_PHAI_THU k ON k.id=p.khoan GROUP BY k.bang")}
    assert (paid[october], paid[november]) == (total(api, october), 1000)


def test_metrics_add_up_after_a_payment(web, api, owing):
    tre, due = owing
    screen = web.screen("kt", "13", period="2026-10")
    number = lambda label: int(re.sub(r"\D", "", screen.metric(label).inner_text()) or 0)  # noqa: E731
    before = {label: number(label) for label in ("Tổng phải thu", "Đã thu theo kỳ", "Dư nợ chưa thu")}
    assert before["Tổng phải thu"] == before["Đã thu theo kỳ"] + before["Dư nợ chưa thu"]
    pay(screen, tre, 700000).submit()
    screen.expect_done("Đã phát hành biên lai BL-E2E")
    screen.open(period="2026-10")
    assert number("Đã thu theo kỳ") == before["Đã thu theo kỳ"] + 700000
    assert number("Dư nợ chưa thu") == before["Dư nợ chưa thu"] - 700000


def test_receipt_can_be_printed_and_downloaded(web, api, owing):
    """HP03: bản in và bản tải khớp số trên màn hình."""
    tre, _ = owing
    key = receive(api, tre, 1234567, "BL-E2E")["id"]
    screen = web.screen("kt", "13")
    screen.open_record("receipts", key, period="*")
    with screen.page.expect_download() as waiting:
        screen.page.locator('[data-receipt="csv"]').click()
    text = open(waiting.value.path(), encoding="utf-8-sig").read()
    assert "BL-E2E" in text and "1234567" in text
    screen.page.context.add_init_script("window.print = () => {}")
    with screen.page.expect_popup() as popup:
        screen.page.locator("#api-print").click()
    paper = popup.value.locator("body")
    expect(paper).to_contain_text("BL-E2E")
    expect(paper).to_contain_text("1.234.567")
    expect(paper).to_contain_text(api.get("TRE", tre)["ho_ten"])


def test_print_shows_no_raw_column_names(web, api, owing):
    key = receive(api, owing[0], 1000, "BL-E2E")["id"]
    screen = web.screen("kt", "13")
    screen.open_record("receipts", key, period="*")
    with screen.page.expect_popup() as popup:
        screen.page.locator("#api-print").click()
    raw = [label for label in popup.value.locator("dt").all_inner_texts() if re.fullmatch(r"[a-z ]+", label)]
    assert not raw, f"Biên lai in cho phụ huynh có nhãn là tên cột: {raw}"


# ---- dư có ----
def test_credit_is_used_when_the_next_bill_is_published(web, api, owing):
    """HP05 nhánh A, QT-HP-07: dư có tự trừ vào bảng kỳ sau lúc phát hành."""
    tre, due = owing
    others = sum(row["du_con_lai"] for row in api.panel("kt", "13", "credit"))  # Dư có sẵn của trẻ khác trong dữ liệu mẫu.
    receive(api, tre, due + 300000, "BL-DU")
    key = bill(api, tre, NOV, step=2)
    screen = web.screen("kt", "12")
    assert screen.perform("bill_publish", {"id": key}).status == 200
    screen.expect_done()
    assert debt(api, tre) == total(api, key) - 300000
    payments = web.screen("kt", "13", tab="credit", period="*")
    expect(payments.metric("Số dư có thể cấn trừ")).to_have_text(vnd(others))


@pytest.mark.parametrize("extra,status", [(-1, 200), (0, 200), (1, 409)], ids=["thiếu 1đ", "vừa đủ", "vượt 1đ"])
def test_refund_never_exceeds_the_credit(web, api, owing, extra, status):
    """HP05 nhánh B: hoàn số dư có khi thôi học, tối đa bằng số dư."""
    tre, due = owing
    receipt = receive(api, tre, due + 300000, "BL-DU")["id"]
    move(api, tre, "Thôi học", "2026-10-13")
    clerk = web.screen("kt", "13")
    drawer = clerk.start("voucher", {}).fill({"tre": tre, "loai": "Hoàn số dư có", "phieuGoc": receipt,
                                             "so_tien": 300000 + extra, "ly_do": "Trẻ thôi học"})
    reply = drawer.submit()
    if reply.status == 200:  # Hệ thống có thể chặn lúc lập hoặc lúc duyệt.
        clerk.expect_done()
        head = web.screen("bgh", "13")
        reply = head.perform("voucher_decide", {"id": api.value("SELECT max(id) FROM CHUNG_TU_DIEU_CHINH"),
                                                "quyet_dinh": "Đã duyệt"})
    assert reply.status == status, reply.text()


# ---- chứng từ ----
def test_voucher_changes_nothing_until_it_is_approved(web, api, owing):
    tre, due = owing
    _, body = "kt", {"tre": tre, "loai": "Điều chỉnh khoản", "chieu_dieu_chinh": "Giảm", "so_tien": 200000, "ly_do": "Tính nhầm",
                     "khoanGoc": api.value("SELECT k.id FROM KHOAN_PHAI_THU k JOIN BANG_PHAI_THU b ON b.id=k.bang "
                                           "WHERE b.tre=? AND k.loai='Học phí'", tre)}
    clerk = web.screen("kt", "13")
    assert clerk.perform("voucher", body).status == 200
    clerk.expect_done()
    assert debt(api, tre) == due
    key = api.value("SELECT max(id) FROM CHUNG_TU_DIEU_CHINH")
    head = web.screen("bgh", "13")
    assert head.perform("voucher_decide", {"id": key, "quyet_dinh": "Đã duyệt"}).status == 200
    head.expect_done()
    assert debt(api, tre) == due - 200000


def test_rejected_voucher_needs_a_reason(web, api):
    """design-system MH-13: từ chối bắt buộc lý do."""
    _, body = CASES["13", "voucher_decide"](api)
    head = web.screen("bgh", "13")
    drawer = head.start("voucher_decide", body).fill({"quyet_dinh": "Từ chối"})
    before = api.snapshot()
    drawer.save.click()
    drawer.expect_error()
    assert api.snapshot() == before
    assert drawer.fill({"ly_do": "Thiếu căn cứ"}).submit().status == 200


def test_overdue_debt_is_listed_and_reminders_are_kept(web, api):
    """F1.6.5, YC-HP-04: kế toán lọc nợ quá hạn, ghi lần nhắc và xem lại lịch sử, dù bộ chọn kỳ đang ở kỳ khác."""
    tre = child(api)
    key = overdue_bill(api, tre)
    name = api.get("TRE", tre)["ho_ten"]
    screen = web.screen("kt", "13", tab="overdue", record=key, period="2026-11")
    expect(screen.page.locator("#api-period-label")).to_be_hidden()
    expect(screen.selected).to_contain_text(name)
    expect(screen.selected).to_contain_text("Chưa nhắc")
    expect(screen.selected).to_contain_text(vnd(total(api, key)))
    with screen.page.expect_download() as saved:
        screen.page.locator('#api-export-actions [data-export="xlsx"]').click()
    assert saved.value.suggested_filename == "MH-13-overdue.xlsx"
    screen.selected.locator('[data-office-action="debt_reminder"]').click()
    drawer = screen.drawer.expect_open()
    assert drawer.fill({"kenh": "Tin nhắn", "noi_dung": "Nhắc nộp học phí tháng 10"}).submit().status == 200
    screen.expect_done()
    screen.open(tab="overdue", record=key)
    expect(screen.selected).to_contain_text("Đã nhắc")
    screen.lookup("reminders")
    expect(screen.row(name)).to_contain_text("Tin nhắn")


def test_paid_bill_leaves_the_overdue_list(web, api):
    tre = child(api)
    key = overdue_bill(api, tre)
    receive(api, tre, total(api, key))
    screen = web.screen("kt", "13", tab="overdue")
    expect(screen.row(api.get("TRE", tre)["ho_ten"])).to_have_count(0)


def test_principal_sees_overdue_debt_without_the_button(web, api):
    key = overdue_bill(api)
    screen = web.screen("bgh", "13", tab="overdue", record=key)
    expect(screen.selected).to_contain_text("Chưa nhắc")
    expect(screen.page.locator('[data-office-action="debt_reminder"]')).to_have_count(0)


def test_receipt_is_kept_when_it_is_corrected(web, api, owing):
    """QT-HP-04: biên lai không sửa, không xóa; sửa bằng chứng từ."""
    tre, _ = owing
    receipt = receive(api, tre, 1000000, "BL-E2E")["id"]
    before = api.get("PHIEU_THU", receipt)
    screen = web.screen("kt", "13")
    drawer = screen.open_record("receipts", receipt, period="*")
    names = drawer.root.get_by_role("button").all_inner_texts()
    assert not any(re.search("Xóa|Sửa", name) for name in names)
    voucher(api, tre, "Sửa biên lai", 100000, phieuGoc=receipt, chieu_dieu_chinh="Giảm")
    assert api.get("PHIEU_THU", receipt) == before


def test_choosing_a_child_hides_receipts_of_other_children(web, api, owing):
    first = owing[0]
    second = child(api, index=-2)
    bill(api, second, step=3)
    mine, other = receive(api, first, 1000, "BL-1")["id"], receive(api, second, 1000, "BL-2")["id"]
    screen = web.screen("kt", "13")
    drawer = screen.start("voucher", {}).fill({"tre": first, "loai": "Sửa biên lai"})
    options = drawer.field("phieuGoc")
    assert options.locator(f'option[value="{mine}"]').evaluate("el => el.disabled") is False
    assert options.locator(f'option[value="{other}"]').evaluate("el => el.disabled") is True


@pytest.mark.parametrize("role", ["bgh", "deputy"])
@pytest.mark.parametrize("number", ["12", "13"])
def test_management_reads_but_cannot_write_money(web, api, role, number):
    screen = web.screen(role, number)
    keys = {action["key"] for action in api.screen(role, number).json["actions"]}
    assert keys == ({"bill_decide"} if number == "12" else {"voucher_decide"})
    expect(screen.primary).to_have_count(0)
