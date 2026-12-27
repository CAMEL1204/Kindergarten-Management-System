"""MH-14 báo cáo: nháp, ghi chú dòng, tệp đính kèm, gửi, trả lại, trễ hạn (UC-10, UAT BC01–BC05)."""
import re

import pytest
from cases import report
from playwright.sync_api import expect

pytestmark = pytest.mark.p1
PDF = b"%PDF-1.4\n"
MB = 1_048_576


def pdf(name="minh-chung.pdf", content=PDF):
    return {"name": name, "mimeType": "application/pdf", "buffer": content}


def files_of(api, key):
    return [row["ten"] for row in api.rows("SELECT ten FROM TEP_BAO_CAO WHERE phien=? ORDER BY id", key)]


def editing(web, api, key, role="vp"):
    screen = web.screen(role, "14")
    return screen, screen.start("report_edit", {"id": key})


# ---- tệp đính kèm ----
@pytest.mark.parametrize("count", [1, 5])
def test_files_are_attached(web, api, count):
    key = report(api)
    screen, drawer = editing(web, api, key)
    drawer.field("dinh_kem").set_input_files([pdf(f"tep-{n}.pdf") for n in range(count)])
    assert drawer.submit().status == 200
    screen.expect_done()
    assert files_of(api, key) == [f"tep-{n}.pdf" for n in range(count)]


@pytest.mark.parametrize("files,text", [
    ([pdf(f"{n}.pdf") for n in range(6)], "5 tệp"), ([pdf("rong.pdf", b"")], "rỗng"),
    ([pdf("lon.pdf", PDF.ljust(MB + 1, b"0"))], "lớn hơn")], ids=["6 tệp", "tệp rỗng", "1 MiB + 1 byte"])
def test_wrong_files_are_stopped_before_sending(web, api, files, text):
    key = report(api)
    screen, drawer = editing(web, api, key)
    before = api.snapshot()
    drawer.field("dinh_kem").set_input_files(files)
    assert text in drawer.submit_blocked()
    assert api.snapshot() == before
    drawer.field("dinh_kem").set_input_files([pdf()])
    assert drawer.submit().status == 200


@pytest.mark.parametrize("name,content", [("cai-dat.exe", b"MZ\x90\x00"), ("gia.pdf", b"MZ\x90\x00"), ("trang.html", b"<script>")],
                         ids=["exe", "exe đổi đuôi", "html"])
def test_dangerous_files_are_refused_with_a_reason(web, api, name, content):
    key = report(api)
    screen, drawer = editing(web, api, key)
    before = api.snapshot()
    drawer.field("dinh_kem").set_input_files([pdf(name, content)])
    drawer.save.click()
    drawer.expect_error()
    assert api.snapshot() == before


def test_largest_allowed_file(web, api):
    key = report(api)
    screen, drawer = editing(web, api, key)
    drawer.field("dinh_kem").set_input_files([pdf("vua-du.pdf", PDF.ljust(MB, b"0"))])
    reply = drawer.submit()
    assert reply.status == 200, reply.text()
    assert files_of(api, key) == ["vua-du.pdf"]


def test_sixth_file_is_refused_when_five_are_saved(web, api):
    key = report(api)
    screen, drawer = editing(web, api, key)
    drawer.field("dinh_kem").set_input_files([pdf(f"{n}.pdf") for n in range(5)])
    drawer.submit()
    screen.expect_done()
    drawer = screen.start("report_edit", {"id": key})
    drawer.field("dinh_kem").set_input_files([pdf("6.pdf")])
    drawer.save.click()
    drawer.expect_error()
    drawer.form.locator("[data-file-remove]").first.check()  # Bỏ một tệp cũ thì thêm được một tệp mới.
    assert drawer.submit().status == 200
    assert files_of(api, key) == ["1.pdf", "2.pdf", "3.pdf", "4.pdf", "6.pdf"]


# ---- lập và gửi ----
def test_note_and_file_reach_the_principal(web, api):
    """UC-10, ca Ghi chú theo dòng và tệp: BGH đọc được ghi chú và tải được đúng tệp."""
    key = report(api)
    screen, drawer = editing(web, api, key)
    screen.page.locator("#report-line").select_option("A")
    screen.page.locator("#report-line-add").click()
    drawer.form.locator(".report-note textarea").fill("Một trẻ <b>chuyển</b> lớp")
    drawer.field("dinh_kem").set_input_files([pdf()])
    assert drawer.submit().status == 200
    screen.expect_done()
    assert screen.perform("report_send", {"id": key}).status == 200
    screen.expect_done()
    head = web.screen("bgh", "14")
    drawer = head.open_record("inbox", key)
    expect(drawer.root).to_contain_text("Một trẻ <b>chuyển</b> lớp")  # Hiện là chữ, không thành thẻ HTML.
    with head.page.expect_download() as waiting:
        drawer.root.get_by_role("button", name="Tải tệp").click()
    assert waiting.value.suggested_filename == "minh-chung.pdf"
    assert open(waiting.value.path(), "rb").read() == PDF


def test_draft_is_private_until_it_is_sent(web, api):
    key = report(api, "gv")
    code = api.value("SELECT b.ma FROM BAO_CAO b JOIN PHIEN_BAN_BAO_CAO p ON p.baoCao=b.id WHERE p.id=?", key)
    head = web.screen("bgh", "14", tab="inbox")
    expect(head.row(code)).to_have_count(0)
    teacher = web.screen("gv", "14")
    assert teacher.perform("report_send", {"id": key}).status == 200
    teacher.expect_done()
    head.reload()
    expect(head.row(code)).to_have_count(1)


def test_sent_report_has_no_edit_or_send_button(web, api):
    key = report(api, step=1)
    screen = web.screen("vp", "14", tab="mine", record=key)
    expect(screen.selected.locator('[data-office-action="report_edit"]')).to_have_count(0)
    drawer = screen.open_record("mine", key)
    expect(drawer.action("report_send")).to_have_count(0)


def test_returned_report_becomes_a_new_version(web, api):
    """QT-BC-03: yêu cầu bổ sung phải kèm nội dung; bản cũ và phản hồi được giữ, bản mới là phiên 2."""
    key = report(api, step=1)
    head = web.screen("bgh", "14")
    drawer = head.start("report_decide", {"id": key}).fill({"quyet_dinh": "Yêu cầu bổ sung"})
    drawer.save.click()
    drawer.expect_error()
    assert drawer.fill({"noi_dung": "Bổ sung lớp B"}).submit().status == 200
    head.expect_done()
    clerk = web.screen("vp", "14")
    drawer = clerk.start("report_edit", {"id": key}).fill({"ghi_chu": "Đã bổ sung lớp B"})
    assert drawer.submit().status == 200
    clerk.expect_done()
    versions = api.rows("SELECT so_phien, trang_thai FROM PHIEN_BAN_BAO_CAO WHERE baoCao=(SELECT baoCao FROM PHIEN_BAN_BAO_CAO WHERE id=?)"
                        " ORDER BY so_phien", key)
    assert [row["so_phien"] for row in versions] == [1, 2]
    assert versions[0]["trang_thai"] == "Yêu cầu bổ sung"


def test_second_report_of_the_same_period_opens_the_existing_one(web, api):
    """UC-10 bước 1: đã có báo cáo cùng kỳ thì mở báo cáo đang có, không tạo mới."""
    report(api)
    before = api.count("BAO_CAO")
    screen = web.screen("vp", "14")
    screen.start("report", {}).fill({"loai": "SS", "hinh_thuc": "Định kỳ", "ky": "2026-10", "pham_vi": "Toàn trường"})
    screen.drawer.submit()
    assert api.count("BAO_CAO") == before


def test_incident_fields_appear_only_for_an_ad_hoc_report(web):
    screen = web.screen("vp", "14")
    drawer = screen.start("report", {})
    expect(drawer.field("su_viec")).to_be_hidden()
    drawer.fill({"hinh_thuc": "Đột xuất", "ky": "2026-10", "pham_vi": "Toàn trường"})
    expect(drawer.field("su_viec")).to_be_visible()
    drawer.submit_blocked()


@pytest.mark.parametrize("day,late", [("2026-11-05", False), ("2026-11-06", True)], ids=["đúng hạn", "sau hạn 1 ngày"])
def test_report_sent_after_the_deadline_is_marked_late(web, api, day, late):
    """QT-BC-06: hạn 05/11, gửi ngày 05 là đúng hạn, ngày 06 là trễ."""
    api.insert("DANH_MUC", loai="Loại báo cáo", ma="SS-TT", phien=1, gia_tri="Sĩ số", tu_ngay="2026-09-01", chi_tieu="SS",
               bo_phan="Giáo vụ", pham_vi="Toàn trường", ky="2026-10", han_gui="2026-11-05", trang_thai="Đã duyệt")
    key = report(api)
    api.at(day, "08:00")
    clerk = web.screen("vp", "14")
    assert clerk.perform("report_send", {"id": key}).status == 200
    clerk.expect_done()
    head = web.screen("bgh", "14", tab="inbox", record=key)
    text = head.selected.inner_text()
    assert bool(re.search("trễ", text, re.IGNORECASE)) is late, text


# ---- in và lưu PDF ----
def printed(screen, button):
    """Bấm nút in và trả về trang bản in; hộp thoại in của trình duyệt được thay bằng hàm rỗng."""
    screen.page.context.add_init_script("window.print = () => {}")
    with screen.page.expect_popup() as popup:
        screen.page.locator(button).click()
    return popup.value


def cells(table):
    return [row.locator("td").all_inner_texts() for row in table.locator("tbody tr").all()]


def test_school_summary_prints_the_numbers_on_the_screen(web, api):
    """YC-BC-04: bản in tổng hợp khớp bảng đối chứng docs/testing/doi-chung-bao-cao.md và khớp màn hình."""
    head = web.screen("bgh", "14", tab="school")
    head.page.locator("#api-report-period").select_option("2026-09")
    expect(head.table_rows).to_have_count(5)
    on_screen = " ".join(head.table_rows.all_inner_texts())
    paper = printed(head, "#api-print-list")
    expect(paper).to_have_title("Báo cáo tổng hợp toàn trường")
    rows = cells(paper.locator("table").first)
    values = {row[0].split(" · ")[0]: row[4] for row in rows}
    assert values == {"Sĩ số": "20 trẻ", "Chuyên cần": "111 lượt có mặt", "Suất ăn": "222 suất", "Thu học phí": "20.550.000 đồng",
                      "Công nợ học phí": "3.600.000 đồng"}
    for value in values.values():
        assert value.split(" ")[0] in on_screen
    expect(paper.locator("main")).to_contain_text("Đang lọc theo: Kỳ 09/2026.")
    raw = [text for text in paper.locator("th").all_inner_texts() if re.fullmatch(r"[a-z_ ]+", text)]
    assert not raw, f"Bản in có tiêu đề là tên cột: {raw}"


def test_summary_print_follows_the_filter_and_needs_rows(web, api):
    report(api, step=2)
    head = web.screen("bgh", "14", tab="school")
    button = head.page.locator("#api-print-list")
    total = head.table_rows.count()
    assert len(cells(printed(head, "#api-print-list").locator("table").first)) == total > 1
    head.search("thu học phí")
    expect(head.table_rows).to_have_count(1)
    assert len(cells(printed(head, "#api-print-list").locator("table").first)) == 1
    head.search("không có báo cáo này")
    expect(head.table_rows).to_have_count(0)
    expect(button).to_be_disabled()
    head.tab("inbox")  # Bảng khác xuất Excel; bản in tổng hợp chỉ dành cho phiên đã duyệt.
    expect(button).to_be_hidden()


def test_report_version_prints_notes_and_decision_as_text(web, api):
    """Bản in một phiên giữ ghi chú, tệp, phản hồi; chữ người dùng nhập không thành thẻ HTML."""
    key = report(api)
    api.ok("vp", "14", "report_edit", {"id": key, "ghi_chu": "Tháng này <b>đủ</b> lớp",
                                       "ghi_chu_dong": [{"dong": "A", "ghi_chu": "Một trẻ <i>chuyển</i> lớp"}]})
    api.ok("vp", "14", "report_send", {"id": key})
    api.ok("bgh", "14", "report_decide", {"id": key, "quyet_dinh": "Đã duyệt"})
    head = web.screen("bgh", "14")
    head.open_record("inbox", key)
    paper = printed(head, "#api-print-report")
    main = paper.locator("main")
    expect(main).to_contain_text("Tháng này <b>đủ</b> lớp")
    expect(main).to_contain_text("Một trẻ <i>chuyển</i> lớp")
    expect(main).to_contain_text("Đã duyệt")
    assert paper.locator("main b, main i").count() == 0
    value = api.value("SELECT gia_tri FROM ANH_CHUP WHERE phien=?", key)
    expect(main).to_contain_text(f"{value} trẻ")
    raw = [text for text in paper.locator("dt, th").all_inner_texts() if re.fullmatch(r"[a-z_ ]+", text)]
    assert not raw, f"Bản in có nhãn là tên cột: {raw}"


def test_accountant_sends_the_debt_report_and_prints_its_parts(web, api):
    """Kế toán chọn được hai chỉ tiêu của mình; bản in có đủ phải thu, đã thu và quá hạn theo bảng tính tay mục 5."""
    screen = web.screen("kt", "14")
    drawer = screen.start("report", {})
    assert drawer.field("loai").locator("option").evaluate_all("items => items.map(item => item.value)") == ["THU", "CONGNO"]
    drawer.fill({"loai": "CONGNO", "hinh_thuc": "Đột xuất", "ky": "2026-09", "pham_vi": "Toàn trường",
                 "ma_su_viec": "SV-NO", "su_viec": "Đối chiếu công nợ"})
    assert drawer.submit().status == 200
    screen.expect_done()
    key = api.value("SELECT max(id) FROM PHIEN_BAN_BAO_CAO")
    api.ok("kt", "14", "report_send", {"id": key})
    screen = web.screen("kt", "14")
    screen.open_record("mine", key)
    paper = printed(screen, "#api-print-report")
    expect(paper.locator("main")).to_contain_text("3.600.000 đồng")
    assert cells(paper.locator("table").first) == [["Phải thu", "23.950.000 đồng"], ["Đã thu và cấn trừ", "20.350.000 đồng"],
                                                   ["Quá hạn cuối kỳ", "3.600.000 đồng"]]


def test_draft_report_prints_without_empty_sections(web, api):
    key = report(api)
    screen = web.screen("vp", "14")
    screen.open_record("mine", key)
    paper = printed(screen, "#api-print-report")
    expect(paper.locator("main")).to_contain_text("Chưa gửi")
    expect(paper.locator("main")).to_contain_text("Chưa duyệt")
    expect(paper.locator("h2")).to_have_count(0)


def test_print_falls_back_to_a_hidden_frame_when_popups_are_blocked(web, api):
    head = web.screen("bgh", "14", tab="school")
    head.page.evaluate("window.open = () => null")
    head.page.locator("#api-print-list").click()
    expect(head.page.frame_locator('iframe[title="Bản in"]').locator("h1")).to_have_text("Báo cáo tổng hợp toàn trường")


@pytest.mark.parametrize("panel", ["school", "record"])
def test_browser_saves_the_print_page_as_pdf(web, api, panel):
    """Việc lưu PDF do trình duyệt làm: bản in phải dựng được thành tệp PDF khổ A4."""
    head = web.screen("bgh", "14", tab="school")
    if panel == "record":
        head.table_rows.first.get_by_role("button", name="Mở chi tiết").click()
        head.drawer.expect_open()
    paper = printed(head, "#api-print-list" if panel == "school" else "#api-print-report")
    content = paper.pdf(prefer_css_page_size=True)
    assert content.startswith(b"%PDF-") and content.rstrip().endswith(b"%%EOF")
    box = re.search(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]", content)
    width, height = float(box[1]), float(box[2])
    assert (width > height) is (panel == "school"), (width, height)
