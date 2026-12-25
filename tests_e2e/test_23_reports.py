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
