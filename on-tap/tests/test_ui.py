"""Giao diện trên Chrome thật. Mỗi test tự đỏ nếu trang có lỗi JavaScript hoặc máy chủ trả mã 5xx."""
import random
import re
import subprocess
import sys
import threading

import pytest
from playwright.sync_api import expect

from conftest import ROOT, Desk, Fixed

from ontap.app import App
from ontap.data.content_files import ContentFiles
from ontap.data.sqlite_store import SqliteStore
from ontap.http_server import Server

PHONE = {"width": 375, "height": 812}


class Site:
    """Trang ôn tập mở trong trình duyệt, kèm người học `desk` để dựng dữ liệu trước."""

    def __init__(self, page, desk, server):
        self.page, self.desk, self.server = page, desk, server
        self.origin = f"http://127.0.0.1:{server.server_address[1]}"
        self.problems, self.expected = [], None
        page.set_default_timeout(6000)
        page.on("pageerror", lambda e: self.problems.append(f"Lỗi JavaScript: {e}"))
        page.on("console", lambda m: m.type == "error" and self.problems.append(m.text))
        page.on("response", lambda r: r.status >= 500 and self.problems.append(f"HTTP {r.status} {r.url}"))

    def go(self, path="/"):
        self.page.goto(f"{self.origin}/#{path}")
        self.page.reload()
        expect(self.page.locator("main h1")).to_be_visible()
        return self.page

    def practice(self, **scope):
        view = self.desk.start(**{"topics": ["C01"], "count": 4, **scope})
        self.go(f"/phien/{view['id']}")
        return view["id"]

    def exam(self, minutes=45, **scope):
        return self.practice(mode="thi_thu", minutes=minutes, **scope)

    def answer(self, session, order):
        return self.desk.app.store.get(session).answer(order)

    def saved(self):
        expect(self.page.locator(".trang-thai-luu")).to_have_text("Đã lưu")


def serve(desk):
    """Máy chủ mở kết nối CSDL riêng, vì test và máy chủ chạy ở hai luồng."""
    app = App(Fixed(desk.catalog), SqliteStore(desk.path), desk.clock, random.Random(11))
    server = Server(app, 0, ROOT / "web", ROOT / "content")
    threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()
    return server


def finish(site):
    """Máy chủ giả lỗi thì trình duyệt ghi lỗi tải; test nào cố ý làm vậy phải khai trong `expected`."""
    site.server.shutdown()
    site.server.stop()
    site.server.app.store.close()
    left = [p for p in site.problems if not (site.expected and re.search(site.expected, p))]
    assert left == []


@pytest.fixture
def site(page, desk):
    server = serve(desk)
    s = Site(page, desk, server)
    yield s
    finish(s)


@pytest.fixture
def real(page, tmp_path):
    """Như `site`, nhưng dùng 37 chủ đề thật."""
    d = Desk(tmp_path / "that.db", ContentFiles(ROOT / "content").load())
    server = serve(d)
    s = Site(page, d, server)
    yield s
    finish(s)
    d.app.store.close()


def overflow(page):
    return page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


def text(site, selector):
    return site.page.locator(selector)


# --- Tổng quan ---------------------------------------------------------------------


def test_first_visit_suggests_first_lesson(site):
    page = site.go()
    expect(page.locator("h1")).to_have_text("Học tiếp: Chủ đề C01")
    expect(page.locator("tbody .o")).to_have_count(32)
    expect(page.locator("tbody .o.chua_lam")).to_have_count(32)
    page.get_by_role("link", name="Đọc bài").click()
    expect(page).to_have_url(re.compile("#/ly-thuyet/C01$"))


def test_overview_shows_due_questions_and_starts_review(site):
    site.desk.drill("C01-01", False)
    site.desk.drill("C01-02", True)
    page = site.go()
    expect(page.locator("h1")).to_have_text("1 câu cần ôn")
    expect(page.get_by_role("link", name="Câu C01-01, sai")).to_have_text("✗")
    expect(page.locator(".o.da_nam[href]")).to_have_count(1)
    expect(page.locator("tfoot").first).to_contain_text("1/4")
    page.get_by_role("button", name="Ôn 1 câu cần ôn").click()
    expect(page.locator(".dau-phien")).to_contain_text("Câu 1/1")
    expect(page.locator(".ten-cau")).to_contain_text("C01-01")


def test_often_wrong_from_third_mistake(site):
    for _ in range(2):
        site.desk.drill("C01-01", False)
    expect(site.go().locator("h1")).to_have_text("1 câu cần ôn")
    site.desk.drill("C01-01", False)
    expect(site.go().locator("h1")).to_have_text("1 câu cần ôn, trong đó 1 câu hay sai")


def test_overview_resumes_open_session(site):
    session = site.practice()
    page = site.go()
    expect(page.locator("h1")).to_have_text("Bạn đang làm dở luyện tập, 0/4 câu")
    page.get_by_role("link", name="Làm tiếp").click()
    expect(page).to_have_url(re.compile(rf"#/phien/{session}(\?cau=1)?$"))


def test_overview_can_end_open_session(site):
    session = site.practice()
    page = site.go()
    page.get_by_role("button", name="Kết thúc phiên này").click()
    page.keyboard.press("Escape")
    assert site.desk.app.store.get(session).running
    page.get_by_role("button", name="Kết thúc phiên này").click()
    page.get_by_role("dialog").get_by_role("button", name="Kết thúc").click()
    expect(page.locator("h1")).to_have_text("Chưa kiểm tra câu nào")


# --- Lý thuyết ---------------------------------------------------------------------


def test_lesson_read_mark_toggles_and_survives_reload(site):
    page = site.go("/ly-thuyet/C01")
    page.get_by_role("button", name="Đánh dấu đã đọc").click()
    expect(page.get_by_role("button", name="Bỏ dấu đã đọc")).to_be_visible()
    site.go("/ly-thuyet")
    expect(page.locator(".dan")).to_contain_text("bạn đã đọc 1")
    site.go("/ly-thuyet/C01")
    page.get_by_role("button", name="Bỏ dấu đã đọc").click()
    expect(page.get_by_role("button", name="Đánh dấu đã đọc")).to_be_visible()


def test_lesson_starts_its_own_questions(site):
    page = site.go("/ly-thuyet/M01")
    expect(page.locator(".cau-cua-bai li")).to_have_count(8)
    page.get_by_role("button", name="Làm 8 câu của chủ đề này").click()
    expect(page.locator(".dau-phien")).to_contain_text("Câu 1/8")
    expect(page.locator(".ten-cau")).to_contain_text("M01-")


def test_lesson_neighbours_at_both_ends(site):
    page = site.go("/ly-thuyet/C01")
    expect(page.locator(".bai-ke a")).to_have_count(1)
    page.locator(".bai-ke a").click()
    expect(page.locator("h1")).to_have_text("Chủ đề C02")
    expect(page.locator(".bai-ke a")).to_have_count(2)
    site.go("/ly-thuyet/T01")
    expect(page.locator(".bai-ke a")).to_have_count(1)


@pytest.mark.parametrize("path", ["/ly-thuyet/Z99", "/phien/999", "/lich-su/C01-99", "/la", "/ly-thuyet/c01", "/phien/abc"])
def test_unknown_address_leads_back(site, path):
    site.expected = "404"
    page = site.go(path)
    expect(page.locator("h1")).to_have_text("Không tìm thấy trang này")
    page.get_by_role("link", name="Về Tổng quan").click()
    expect(page.locator("h1")).to_contain_text("Học tiếp")


# --- Chọn bài ----------------------------------------------------------------------


def test_setup_counts_and_explains_shortage(site):
    page = site.go("/bai-tap")
    expect(page.locator(".dem")).to_have_text("32 câu phù hợp.")
    expect(page.locator(".bat-dau .nut")).to_have_text("Bắt đầu luyện 20 câu")
    page.get_by_label("Nhận biết").uncheck()
    expect(page.locator(".dem")).to_have_text("24 câu phù hợp.")
    page.get_by_label("Chung").uncheck()
    expect(page.locator(".dem")).to_have_text("12 câu phù hợp. Phiên sẽ có 12 câu.")
    page.locator(".bat-dau .nut").click()
    expect(page.locator(".dau-phien")).to_contain_text("Câu 1/12")


def test_setup_needs_a_topic_and_a_level(site):
    page = site.go("/bai-tap")
    go = page.locator(".bat-dau .nut")
    for box in page.locator(".ca-nhanh input").all():
        box.uncheck()
    expect(page.get_by_role("alert")).to_have_text("Chọn ít nhất một chủ đề.")
    expect(go).to_be_disabled()
    page.locator(".ca-nhanh input").first.check()
    expect(go).to_be_enabled()
    for box in page.locator(".hang-chon input").all():
        box.uncheck()
    expect(page.get_by_role("alert")).to_have_text("Chọn ít nhất một mức độ.")
    expect(go).to_be_disabled()


def test_setup_with_no_match(site):
    page = site.go("/bai-tap")
    page.get_by_label("Tình trạng câu").select_option("sai")
    expect(page.get_by_role("alert")).to_contain_text("Không có câu nào phù hợp")
    expect(page.locator(".bat-dau .nut")).to_be_disabled()


@pytest.mark.parametrize("value, ok", [("0", False), ("1", True), ("100", True), ("101", False), ("-1", False),
                                       ("2.5", False), ("", False), ("1e2", False)])
def test_setup_question_count_bounds(site, value, ok):
    page = site.go("/bai-tap")
    expect(page.locator(".dem")).to_contain_text("phù hợp")
    page.get_by_label("Số câu").fill(value)
    expect(page.locator(".bat-dau .nut")).to_be_enabled() if ok else expect(page.locator(".bat-dau .nut")).to_be_disabled()


@pytest.mark.parametrize("value, ok", [("0", False), ("1", True), ("180", True), ("181", False), ("", False)])
def test_setup_minutes_bounds(site, value, ok):
    page = site.go("/bai-tap?che-do=thi_thu")
    expect(page.locator(".dem")).to_contain_text("phù hợp")
    page.get_by_label("Số phút").fill(value)
    expect(page.locator(".bat-dau .nut")).to_be_enabled() if ok else expect(page.locator(".bat-dau .nut")).to_be_disabled()


def test_setup_mode_swap_keeps_typed_count(site):
    page = site.go("/bai-tap")
    page.get_by_text("Thi thử", exact=True).click()
    expect(page.get_by_label("Số câu")).to_have_value("30")
    expect(page.get_by_label("Tình trạng câu")).to_be_hidden()
    page.get_by_label("Số câu").fill("7")
    page.get_by_text("Luyện tập", exact=True).click()
    expect(page.get_by_label("Số câu")).to_have_value("7")
    expect(page.get_by_label("Số phút")).to_be_hidden()


def test_starting_while_another_session_is_open(site):
    site.expected = "409"
    old = site.practice()
    page = site.go("/bai-tap")
    page.locator(".bat-dau .nut").click()
    expect(page.get_by_role("dialog")).to_contain_text("Bạn đang làm dở luyện tập, 0/4 câu")
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_have_count(0)
    assert site.desk.app.store.get(old).running
    page.locator(".bat-dau .nut").click()
    page.get_by_role("button", name="Kết thúc phiên cũ, bắt đầu phiên mới").click()
    expect(page.locator(".dau-phien")).to_contain_text("Câu 1/20")
    assert not site.desk.app.store.get(old).running


# --- Luyện tập ---------------------------------------------------------------------


def test_practice_check_reveals_and_locks(site):
    session = site.practice()
    page = site.page
    expect(page.locator("#kiem-tra")).to_be_disabled()
    assert "LYDO" not in page.content()
    right = site.desk.letter(session, 1)
    page.locator(f"input[value={right}]").check(force=True)
    page.get_by_label("Vì sao bạn chọn").fill("<b>vì</b> thế")
    page.locator("#kiem-tra").click()
    expect(page.locator(".ket-luan")).to_have_text("✓ Đúng")
    expect(page.locator(".ban-viet")).to_have_text("<b>vì</b> thế")
    expect(page.locator(".da-cham .ly-do")).to_have_count(4)
    expect(page.locator("textarea, .phuong-an input")).to_have_count(0)
    expect(page.locator("[data-cau='1']")).to_have_attribute("aria-label", "Câu 1, đúng, đang xem")
    site.go(f"/phien/{session}")
    expect(page.locator(".dau-phien")).to_contain_text("Câu 2/4")
    page.keyboard.press(right)
    assert site.answer(session, 1).is_correct()


def test_practice_wrong_answer_marks_both(site):
    session = site.practice()
    page = site.page
    page.keyboard.press(site.desk.letter(session, 1, right=False).lower())
    page.keyboard.press("Enter")
    expect(page.locator(".ket-luan")).to_have_text("✗ Sai")
    expect(page.locator(".da-cham > .dung .nhan")).to_have_text("✓ Đáp án đúng")
    expect(page.locator(".da-cham > .sai .nhan")).to_have_text("✗ Bạn chọn")


def test_practice_all_by_keyboard(site):
    session = site.practice()
    page = site.page
    for order in range(1, 5):
        expect(page.locator(".dau-phien")).to_contain_text(f"Câu {order}/4")
        page.keyboard.press(str("ABCD".index(site.desk.letter(session, order)) + 1))
        page.keyboard.press("Enter")
        expect(page.locator(".ket-luan")).to_have_text("✓ Đúng")
        page.keyboard.press("Enter")
    expect(page.locator("h1")).to_have_text("Đúng 4/4 câu")


def test_enter_without_choice_does_nothing(site):
    session = site.practice()
    site.page.keyboard.press("Enter")
    expect(site.page.locator(".dau-phien")).to_contain_text("Câu 1/4")
    assert not site.answer(session, 1).graded


def test_letters_typed_in_the_box_do_not_choose(site):
    session = site.practice()
    page = site.page
    page.get_by_label("Vì sao bạn chọn").press_sequentially("abcd f 12")
    page.keyboard.press("Enter")
    site.saved()
    answer = site.answer(session, 1)
    assert answer.choice is None and not answer.flagged and answer.explanation == "abcd f 12\n"


def test_ctrl_enter_checks_from_the_box(site):
    site.practice()
    page = site.page
    page.keyboard.press("a")
    page.get_by_label("Vì sao bạn chọn").fill("vì")
    page.keyboard.press("Control+Enter")
    expect(page.locator(".ket-luan")).to_be_visible()


def test_draft_and_flag_survive_reload(site):
    session = site.practice()
    page = site.page
    page.keyboard.press("c")
    page.keyboard.press("f")
    page.get_by_label("Vì sao bạn chọn").fill("nháp")
    site.saved()
    page.reload()
    expect(page.locator("input[value=C]")).to_be_checked()
    expect(page.get_by_label("Vì sao bạn chọn")).to_have_value("nháp")
    expect(page.locator("#danh-dau")).to_have_attribute("aria-pressed", "true")
    assert site.answer(session, 1).flagged


def test_leaving_at_once_still_saves_text(site):
    session = site.practice()
    page = site.page
    page.get_by_label("Vì sao bạn chọn").fill("chưa kịp lưu")
    page.get_by_role("link", name="Lịch sử").click()
    expect(page.locator("h1")).to_have_text("Lịch sử")
    page.wait_for_timeout(200)
    assert site.answer(session, 1).explanation == "chưa kịp lưu"


def test_text_limit(site):
    session = site.practice()
    page = site.page
    box = page.get_by_label("Vì sao bạn chọn")
    box.fill("á" * 1999)
    expect(page.locator("#con-lai")).to_have_text("Còn 1 ký tự")
    box.press_sequentially("bc")
    expect(page.locator("#con-lai")).to_have_text("Còn 0 ký tự")
    site.saved()
    assert len(site.answer(session, 1).explanation) == 2000


def test_flag_after_grading(site):
    session = site.practice()
    page = site.page
    page.keyboard.press("a")
    page.keyboard.press("Enter")
    expect(page.locator(".ket-luan")).to_be_visible()
    page.keyboard.press("f")
    site.saved()
    assert site.answer(session, 1).flagged and site.answer(session, 1).graded


def test_key_points_are_saved_and_change_status(site):
    session = site.practice()
    page = site.page
    page.keyboard.press(site.desk.letter(session, 1))
    page.keyboard.press("Enter")
    expect(page.locator(".ket-luan")).to_be_visible()
    code = site.answer(session, 1).question
    assert site.desk.status(code) == "da_nam"
    page.locator(".doi-chieu input").first.check()
    expect(page.locator(".doi-chieu [role=status]")).to_contain_text("Đã nêu 1/")
    page.wait_for_timeout(200)
    assert site.answer(session, 1).covered == (0,) and site.desk.status(code) == "dang_on"
    for box in page.locator(".doi-chieu input").all():
        box.check()
    page.wait_for_timeout(200)
    assert site.desk.status(code) == "da_nam"
    page.get_by_role("button", name="Chưa nêu được ý nào").click()
    page.wait_for_timeout(200)
    assert site.answer(session, 1).covered == () and site.desk.status(code) == "dang_on"
    page.reload()
    page.locator("[data-cau='1']").click()
    expect(page.get_by_role("button", name="Chưa nêu được ý nào")).to_have_attribute("aria-pressed", "true")


def test_ending_early_asks_and_skips_unchecked(site):
    session = site.practice()
    page = site.page
    page.keyboard.press("a")
    page.keyboard.press("Enter")
    expect(page.locator(".ket-luan")).to_be_visible()
    page.get_by_role("button", name="Kết thúc").click()
    expect(page.get_by_role("dialog")).to_contain_text("Còn 3 câu chưa kiểm tra")
    page.get_by_role("button", name="Làm tiếp").click()
    assert site.desk.app.store.get(session).running
    page.get_by_role("button", name="Kết thúc").click()
    page.get_by_role("dialog").get_by_role("button", name="Kết thúc").click()
    expect(page.locator(".mo-dau")).to_contain_text("3 câu chưa kiểm tra nên không tính")
    page.locator(".the-cau").nth(1).locator("summary").click()
    expect(page.locator(".the-cau").nth(1)).to_contain_text("đáp án chưa mở")
    assert "LYDO0 " + site.answer(session, 2).question not in page.content()


def test_double_click_on_check_grades_once(site):
    session = site.practice()
    page = site.page
    page.keyboard.press("a")
    page.locator("#kiem-tra").dblclick(force=True)
    expect(page.locator(".ket-luan")).to_be_visible()
    assert len(site.desk.app.store.attempts()[site.answer(session, 1).question]) == 1


# --- Mất kết nối, hai tab ------------------------------------------------------------


def test_lost_connection_keeps_answer_and_retries(site):
    site.expected = "ERR_FAILED"
    session = site.practice()
    page = site.page
    page.route("**/api/sessions/**", lambda r: r.abort())
    page.keyboard.press("b")
    expect(page.locator(".trang-thai-luu")).to_have_text("Chưa lưu được, đang thử lại")
    page.keyboard.press("d")
    page.unroute("**/api/sessions/**")
    site.saved()
    assert site.answer(session, 1).choice == site.answer(session, 1).option_of("D")


def test_check_fails_offline_then_works(site):
    site.expected = "ERR_FAILED"
    site.practice()
    page = site.page
    page.keyboard.press("b")
    site.saved()
    page.route("**/check", lambda r: r.abort())
    page.locator("#kiem-tra").click()
    expect(page.locator("#thong-bao")).to_contain_text("Không kết nối được máy chủ")
    page.unroute("**/check")
    expect(page.locator("#kiem-tra")).to_be_enabled()
    page.locator("#kiem-tra").click()
    expect(page.locator(".ket-luan")).to_be_visible()


def test_page_load_error_can_be_retried(site):
    site.expected = "ERR_FAILED"
    page = site.page
    page.route("**/api/overview", lambda r: r.abort())
    site.go()
    expect(page.locator("h1")).to_have_text("Chưa tải được trang")
    page.unroute("**/api/overview")
    page.get_by_role("button", name="Tải lại").click()
    expect(page.locator("h1")).to_contain_text("Học tiếp")


def test_question_graded_in_another_tab(site):
    site.expected = "409"
    session = site.practice()
    site.desk.check(session, 1, right=True)
    page = site.page
    page.keyboard.press("a")
    expect(page.locator("#thong-bao")).to_contain_text("đã chấm")
    expect(page.locator(".dau-phien")).to_contain_text("Câu 1/4")
    expect(page.locator(".ket-luan")).to_have_text("✓ Đúng")


def test_session_finished_in_another_tab(site):
    site.expected = "409"
    session = site.practice()
    site.desk.practice.finish(session)
    site.page.keyboard.press("a")
    expect(site.page.locator("h1")).to_have_text("Chưa kiểm tra câu nào")


# --- Thi thử -----------------------------------------------------------------------


def test_exam_hides_answers_and_topic_until_submit(site):
    session = site.exam()
    page = site.page
    expect(page.locator(".dong-ho")).to_contain_text("Còn 4")
    expect(page.locator(".ten-cau a")).to_have_count(0)
    page.keyboard.press(site.desk.letter(session, 1))
    page.keyboard.press("Enter")
    page.keyboard.press(site.desk.letter(session, 2, right=False))
    site.saved()
    assert "LYDO" not in page.content()
    page.locator("[data-cau='2']").click()
    page.keyboard.press(site.desk.letter(session, 2))
    site.saved()
    page.get_by_role("button", name="Nộp bài").click()
    expect(page.get_by_role("dialog")).to_contain_text("Còn 2 câu bỏ trống")
    page.get_by_role("dialog").get_by_role("button", name="Nộp bài").click()
    expect(page.locator("h1")).to_have_text("5 điểm")
    expect(page.locator(".mo-dau")).to_contain_text("Đúng 2 trong 4 câu, bỏ trống 2 câu.")
    expect(page.locator(".the-cau").nth(3)).to_contain_text("✗ Bỏ trống")


def test_exam_submits_text_typed_just_before(site):
    session = site.exam()
    page = site.page
    page.get_by_label("Vì sao bạn chọn").fill("vừa gõ")
    page.get_by_role("button", name="Nộp bài").click()
    page.get_by_role("dialog").get_by_role("button", name="Nộp bài").click()
    expect(page.locator("h1")).to_have_text("0 điểm")
    assert site.answer(session, 1).explanation == "vừa gõ"


def test_exam_not_submitted_while_answer_is_unsaved(site):
    site.expected = "ERR_FAILED"
    session = site.exam()
    page = site.page
    page.route("**/answers/**", lambda r: r.abort())
    page.keyboard.press("a")
    page.get_by_role("button", name="Nộp bài").click()
    page.get_by_role("dialog").get_by_role("button", name="Nộp bài").click()
    expect(page.locator("#thong-bao")).to_contain_text("chưa lưu được")
    assert site.desk.app.store.get(session).running


def test_exam_clock_follows_server_not_this_computer(site):
    view = site.desk.start(mode="thi_thu", minutes=10, count=4)
    site.desk.clock.at = view["deadline"] - 301
    page = site.go(f"/phien/{view['id']}")
    expect(page.locator(".dong-ho")).to_have_text(re.compile(r"Còn 05:0[01]"))
    expect(page.locator(".dong-ho")).to_have_class(re.compile("sap-het"))


def test_exam_time_runs_out(site):
    view = site.desk.start(mode="thi_thu", minutes=1, count=4)
    site.desk.clock.at = view["deadline"] - 3
    page = site.go(f"/phien/{view['id']}")
    page.keyboard.press(site.desk.letter(view["id"], 1))
    site.saved()
    page.get_by_role("button", name="Nộp bài").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    site.desk.clock.at = view["deadline"]
    expect(page.locator("h1")).to_have_text("2,5 điểm")
    expect(page.get_by_role("dialog")).to_have_count(0)


def test_exam_reopened_after_deadline_is_submitted(site):
    view = site.desk.start(mode="thi_thu", minutes=1, count=4)
    site.desk.clock.at = view["deadline"]
    page = site.go(f"/phien/{view['id']}")
    expect(page.locator("h1")).to_have_text("0 điểm")


# --- Kết quả và làm lại --------------------------------------------------------------


def finished(site, rights):
    view = site.desk.start(topics=["C01"], count=len(rights))
    for order, right in enumerate(rights, 1):
        site.desk.check(view["id"], order, right)
    site.desk.practice.finish(view["id"])
    return view["id"]


def test_retry_only_wrong_and_compare(site):
    session = finished(site, [True, False, False, True])
    page = site.go(f"/phien/{session}")
    page.get_by_role("button", name="Câu sai (2)").click()
    expect(page.locator(".the-cau:visible")).to_have_count(2)
    page.get_by_role("button", name="Làm lại 2 câu sai").click()
    expect(page.locator(".dau-phien")).to_contain_text("Câu 1/2")
    new = site.desk.app.store.running().id
    for order in (1, 2):
        page.keyboard.press(site.desk.letter(new, order))
        page.keyboard.press("Enter")
        expect(page.locator(".ket-luan")).to_be_visible()
        page.keyboard.press("Enter")
    expect(page.locator("h1")).to_have_text("Đúng 2/2 câu")
    expect(page.locator(".mo-dau")).to_contain_text("Lần trước cùng các câu này: đúng 0/2 câu.")
    expect(page.get_by_role("button", name=re.compile("câu sai"))).to_have_count(0)
    expect(page.get_by_role("button", name="Câu sai (0)")).to_be_disabled()


def test_result_sheet_opens_filtered_out_question(site):
    session = finished(site, [True, False, True, True])
    page = site.go(f"/phien/{session}")
    page.get_by_role("button", name="Câu sai (1)").click()
    page.locator("[data-cau='3']").click()
    expect(page.locator(".the-cau[open]")).to_contain_text("✓ Đáp án đúng")
    expect(page.locator(".the-cau:visible")).to_have_count(4)


# --- Lịch sử -----------------------------------------------------------------------


def test_history_empty_then_filled(site):
    page = site.go("/lich-su")
    expect(page.locator(".trong")).to_contain_text("Bạn chưa làm bài nào")
    finished(site, [True, False])
    open_one = site.practice()
    site.go("/lich-su")
    rows = page.locator("tbody tr")
    expect(rows).to_have_count(2)
    expect(rows.nth(0)).to_contain_text("Đang làm, 0/4 câu")
    expect(rows.nth(1)).to_contain_text("Đúng 1/2")
    expect(rows.nth(1)).to_contain_text("Chủ đề C01")
    rows.nth(0).get_by_role("link", name="Làm tiếp").click()
    expect(page).to_have_url(re.compile(f"#/phien/{open_one}"))


def test_history_by_question_filters(site):
    site.desk.drill("C01-01", False)
    site.desk.drill("C01-01", True)
    site.desk.drill("M01-03", False)
    page = site.go("/lich-su?xem=cau")
    expect(page.locator(".dem")).to_have_text("32 câu")
    page.get_by_label("Tình trạng").select_option("can_on")
    expect(page.locator(".dem")).to_have_text("2 câu")
    expect(page.locator("#loc-tinh-trang")).to_be_focused()
    expect(page.locator("tbody tr").first.locator(".cot-lan")).to_have_text("✗sai ✓đúng ")
    page.get_by_label("Nhánh").select_option("ma-nguon")
    expect(page.locator(".dem")).to_have_text("1 câu")
    expect(page.locator("#loc-chu-de option")).to_have_count(2)
    page.get_by_label("Mức độ").select_option("4")
    expect(page.locator(".trong")).to_contain_text("Không có câu nào khớp bộ lọc")
    page.go_back()
    expect(page.locator(".dem")).to_have_text("1 câu")


def test_question_page_hides_answer_until_done(site):
    page = site.go("/lich-su/C01-01")
    expect(page.locator(".luu-y")).to_contain_text("Đáp án mở sau khi bạn làm câu này")
    site.desk.drill("C01-01", False)
    site.go("/lich-su/C01-01")
    expect(page.locator(".da-cham li")).to_have_count(4)
    expect(page.locator(".cac-lan li")).to_have_count(1)
    expect(page.locator(".cac-lan")).to_contain_text("✗ Sai")
    site.desk.start(topics=["C01"], count=8)
    site.go("/lich-su/C01-01")
    expect(page.locator(".luu-y")).to_contain_text("nằm trong phiên bạn đang làm")
    expect(page.locator(".da-cham")).to_have_count(0)


# --- Bàn phím, màn hình hẹp, nội dung thật -------------------------------------------------


def test_focus_moves_to_content_and_skip_link(site):
    page = site.go()
    page.get_by_role("link", name="Lịch sử").click()
    expect(page.locator("h1")).to_have_text("Lịch sử")
    expect(page.locator("#noi-dung")).to_be_focused()
    expect(page).to_have_title("Lịch sử | Ôn tập OOP")
    page.reload()
    expect(page.locator("h1")).to_have_text("Lịch sử")
    page.keyboard.press("Tab")
    expect(page.locator("#nhay-noi-dung")).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("#noi-dung")).to_be_focused()
    expect(page).to_have_url(re.compile("#/lich-su$"))


def test_phone_sheet_opens_and_jumps(site):
    site.page.set_viewport_size(PHONE)
    site.practice()
    page = site.page
    expect(page.locator("[data-cau='3']")).to_be_hidden()
    page.locator(".ben-phieu summary").click()
    page.locator("[data-cau='3']").click()
    expect(page.locator(".dau-phien")).to_contain_text("Câu 3/4")
    expect(page.locator("[data-cau='3']")).to_be_hidden()


@pytest.mark.parametrize("size", [{"width": 320, "height": 640}, PHONE, {"width": 768, "height": 1024},
                                  {"width": 992, "height": 700}, {"width": 1366, "height": 768}])
def test_real_screens_never_scroll_sideways(real, size):
    page = real.page
    page.set_viewport_size(size)
    real.desk.drill("C08-06", False)
    done = finished(real, [True, False])
    for path in ("/", "/ly-thuyet", "/bai-tap", "/bai-tap?che-do=thi_thu", "/lich-su", "/lich-su?xem=cau", "/lich-su/C08-06", f"/phien/{done}"):
        real.go(path)
        assert overflow(page) <= 0, path
    real.practice(topics=["C08"], count=8)
    assert overflow(page) <= 0


def test_real_lessons_render_on_phone(real):
    page = real.page
    page.set_viewport_size(PHONE)
    real.go("/ly-thuyet")
    for topic in real.desk.catalog.topics():
        page.evaluate(f"location.hash = '#/ly-thuyet/{topic.code}'")
        expect(page.locator("article h1")).to_have_text(topic.title)
        page.wait_for_function("[...document.images].every((i) => i.complete && i.naturalWidth > 0)")
        assert overflow(page) <= 0, topic.code
        assert "```" not in page.locator("article").inner_text(), topic.code


def test_real_questions_render_on_phone(real):
    """Mở đáp án của cả 296 câu: không câu nào làm trang tràn ngang hoặc còn dấu Markdown."""
    page = real.page
    page.set_viewport_size(PHONE)
    codes = [t.code for t in real.desk.catalog.topics()]
    for i in range(0, len(codes), 12):
        view = real.desk.start(topics=codes[i:i + 12], count=100)
        for a in view["answers"]:
            real.desk.check(view["id"], a["order"], a["order"] % 2 == 0)
        real.desk.practice.finish(view["id"])
        real.go(f"/phien/{view['id']}")
        page.evaluate("document.querySelectorAll('.the-cau').forEach((d) => { d.open = true; })")
        expect(page.locator(".the-cau .doi-chieu")).to_have_count(len(view["answers"]))
        assert overflow(page) <= 0
        wide = page.evaluate("""[...document.querySelectorAll('.the-cau .cau')].filter((c) => c.scrollWidth > c.clientWidth + 1)
            .map((c) => c.querySelector('strong').textContent)""")
        assert wide == []
        assert "```" not in page.locator(".xem-lai").inner_text()


# --- Tình huống lạ, thêm sau đợt kiểm thử ngày 25/12/2026 --------------------------------------


def test_long_text_without_spaces_fits_phone(site):
    site.page.set_viewport_size({"width": 360, "height": 700})
    session = site.practice()
    page = site.page
    page.fill("textarea", "W" * 1500 + "<img src=x onerror=alert(1)> 😀")
    page.locator("label:has(input[value=A])").click()
    page.click("#kiem-tra")
    expect(page.locator(".ban-viet")).to_contain_text("<img src=x onerror=alert(1)> 😀")
    assert page.locator(".ban-viet img").count() == 0
    assert overflow(page) == 0
    site.desk.practice.finish(session)
    site.go(f"/phien/{session}?cau=1")
    expect(page.locator(".ban-viet")).to_be_visible()
    assert overflow(page) == 0


def test_check_keeps_text_written_in_another_tab(site):
    session = site.practice()
    other = site.page.context.new_page()
    other.goto(f"{site.origin}/#/phien/{session}")
    expect(other.locator("textarea")).to_have_value("")
    site.page.fill("textarea", "viết ở thẻ một")
    site.saved()
    other.keyboard.press("a")
    other.keyboard.press("Enter")
    expect(other.locator(".ban-viet")).to_have_text("viết ở thẻ một")
    assert site.answer(session, 1).explanation == "viết ở thẻ một"


def test_check_can_clear_text(site):
    session = site.practice()
    page = site.page
    page.fill("textarea", "bỏ đi")
    site.saved()
    page.fill("textarea", "")
    page.locator("label:has(input[value=A])").click()
    page.click("#kiem-tra")
    expect(page.locator(".ket-luan")).to_be_visible()
    assert site.answer(session, 1).explanation == ""


def test_closing_asks_only_when_saving_failed(site):
    site.expected = "ERR_FAILED"
    session = site.practice()
    page, asked = site.page, []
    page.on("dialog", lambda d: (asked.append(d.type), d.dismiss()))
    page.route("**/answers/**", lambda r: r.abort())
    page.fill("textarea", "chưa lưu")
    expect(page.locator(".trang-thai-luu")).to_have_text("Chưa lưu được, đang thử lại")
    with page.expect_event("dialog"):
        page.close(run_before_unload=True)
    assert asked == ["beforeunload"]
    page.unroute("**/answers/**")
    expect(page.locator(".trang-thai-luu")).to_have_text("Đã lưu", timeout=8000)
    assert site.answer(session, 1).explanation == "chưa lưu"
    with page.expect_event("close"):
        page.close(run_before_unload=True)
    assert asked == ["beforeunload"]


@pytest.mark.parametrize("sent_already", [False, True])
def test_newest_text_wins_when_an_older_save_fails(site, sent_already):
    """Gõ tiếp khi lần lưu trước còn treo, rồi lần đó hỏng: lần thử lại không được đè chữ cũ lên chữ mới."""
    site.expected = "ERR_FAILED"
    session = site.practice()
    page, held = site.page, []
    page.route("**/answers/**", lambda r: r.continue_() if held else held.append(r))
    with page.expect_request("**/answers/**"):
        page.fill("textarea", "cũ")
    page.fill("textarea", "mới")
    if sent_already:
        page.click("#danh-dau")  # Nút này đẩy cả phần chữ vào hàng gửi ngay, không chờ ngừng gõ.
    held[0].abort()
    expect(page.locator(".trang-thai-luu")).to_have_text("Đã lưu", timeout=8000)
    assert site.answer(session, 1).explanation == "mới"


def test_server_killed_while_answering(real):
    """Tắt hẳn tiến trình `server.py` rồi mở lại cùng cổng: bài gõ lúc máy chủ tắt vẫn được lưu."""
    real.expected = "ERR_CONNECTION"
    session = real.desk.start(topics=["C01"], count=4)["id"]
    page = real.page

    def run(port):
        process = subprocess.Popen([sys.executable, "-B", str(ROOT / "server.py"), "--port", str(port), "--db",
                                    str(real.desk.path)], stdout=subprocess.PIPE, text=True, encoding="utf-8")
        return process, re.search(r"http://127\.0\.0\.1:(\d+)/", process.stdout.readline())[1]

    process, port = run(0)
    try:
        page.goto(f"http://127.0.0.1:{port}/#/phien/{session}")
        expect(page.locator("textarea")).to_be_visible()
        process.kill()
        process.wait()
        page.keyboard.press("c")
        page.fill("textarea", "gõ lúc máy chủ tắt")
        expect(page.locator(".trang-thai-luu")).to_have_text("Chưa lưu được, đang thử lại")
        process, _ = run(port)
        expect(page.locator(".trang-thai-luu")).to_have_text("Đã lưu", timeout=12000)
    finally:
        process.kill()
        process.wait()
    saved = real.answer(session, 1)
    assert (saved.letter_of(saved.choice), saved.explanation) == ("C", "gõ lúc máy chủ tắt")


@pytest.mark.parametrize("query", ["muc=9", "tinh-trang=la", "nhanh=la", "chu-de=Z99", "muc=&tinh-trang=", "muc=toString"])
def test_history_ignores_unknown_filter(site, query):
    page = site.go(f"/lich-su?xem=cau&{query}")
    expect(page.locator(".dem")).to_have_text("32 câu")


def test_result_page_has_no_duplicate_ids(site):
    session = site.practice()
    for order in range(1, 5):
        site.desk.check(session, order)
    site.desk.practice.finish(session)
    page = site.go(f"/phien/{session}")
    for item in page.locator(".the-cau > summary").all():
        item.click()
    expect(page.locator(".ket-luan")).to_have_count(4)
    ids = page.evaluate("[...document.querySelectorAll('[id]')].map((e) => e.id)")
    assert len(ids) == len(set(ids))


def test_closing_at_once_still_saves_key_points(site):
    """Đánh dấu ý thứ hai khi lần lưu ý thứ nhất còn treo, rồi đóng thẻ ngay."""
    session = site.practice()
    page = site.page
    page.keyboard.press("a")
    page.keyboard.press("Enter")
    boxes = page.locator(".doi-chieu input")
    expect(boxes.first).to_be_visible()
    count = boxes.count()
    watcher = page.context.new_page()
    with site.server.lock:
        for box in boxes.all():
            box.check()
        with page.expect_event("close"):
            page.close(run_before_unload=True)
    for _ in range(40):
        if len(site.answer(session, 1).covered) == count:
            break
        watcher.wait_for_timeout(50)
    assert site.answer(session, 1).covered == tuple(range(count))
