"""MH-02 danh mục, MH-03 mốc giờ, MH-10 thực đơn, nhập và xuất tệp (UC-02, UC-03, UC-18, UAT QT03–QT08, SA01)."""
import csv
import io
import re

import openpyxl
import pytest
from cases import (CLASS_BODY, CONFIG, NEXT_WEEK, WED, arrive, batch, bill, child, group, meal_on, new_care, new_class, new_opening,
                   new_menu, receive, report)
from playwright.sync_api import expect

pytestmark = pytest.mark.p2
MIB = 1_048_576


# ---- lớp và chỉ tiêu ----
@pytest.mark.parametrize("age,cap", [("Nhà trẻ", 20), ("3-4 tuổi", 25), ("4-5 tuổi", 30), ("5-6 tuổi", 35)])
@pytest.mark.parametrize("over", [0, 1], ids=["bằng trần", "vượt 1"])
def test_class_size_limit_of_each_age_group(web, api, age, cap, over):
    """QT-XL-01, Điều 15: bằng trần thì lưu được, hơn một trẻ thì chặn lưu."""
    screen = web.screen("vp", "02")
    before = api.snapshot()
    reply = screen.perform("class", {**CLASS_BODY, "nhom_tuoi": age, "chi_tieu": cap + over})
    assert (reply.status == 200) is (not over), reply.text()
    if over:
        screen.drawer.expect_error()
        assert api.snapshot() == before
        assert screen.drawer.fill({"chi_tieu": cap}).submit().status == 200


def test_draft_class_cannot_be_chosen_until_approved(web, api):
    made = new_class(api)
    term = made["term"]
    clerk = web.screen("vp", "05")
    name = api.get("TRE", child(api))["ho_ten"]
    choice = f'option[value="{group(api, "D")}"]'
    expect(clerk.start_move(name).field("lop").locator(choice)).to_have_count(0)
    head = web.screen("bgh", "02")
    assert head.perform("class_approve", {"id": term, "quyet_dinh": "QĐ-LOP-D"}).status == 200
    head.expect_done()
    expect(clerk.start_move(name).field("lop").locator(choice)).to_have_count(1)


@pytest.mark.parametrize("day,offered", [("2026-11-01", 1), ("2026-11-02", 0)], ids=["ngày cuối còn mở", "ngày ngừng"])
def test_stopped_class_leaves_the_choices(web, api, day, offered):
    """UAT QT04: thử chọn lớp ở MH-05 và MH-07 hai ngày hai phía ngày ngừng."""
    term = new_class(api, approve=True)["term"]
    api.ok("bgh", "02", "class_end", {"id": term, "den_ngay": "2026-11-02"})
    api.at(day, "08:00")
    choice = f'option[value="{group(api, "D")}"]'
    name = api.get("TRE", child(api, day=day))["ho_ten"]
    expect(web.screen("vp", "05").start_move(name).field("lop").locator(choice)).to_have_count(offered)
    expect(web.screen("vp", "07").start_primary("schedule").field("lop").locator(choice)).to_have_count(offered)


def test_class_waiting_to_open_is_offered_only_for_teaching(web, api):
    """Lớp năm học mới chờ mở: MH-07 phân giáo viên trước được, MH-05 chưa xếp trẻ vào."""
    key = new_opening(api)["lop"]
    choice = f'option[value="{key}"]'
    name = api.get("TRE", child(api))["ho_ten"]
    expect(web.screen("vp", "05").start_move(name).field("lop").locator(choice)).to_have_count(0)
    expect(web.screen("vp", "07").start_primary("schedule").field("lop").locator(choice)).to_have_count(1)


def test_office_does_not_approve_a_class(web, api):
    term = new_class(api)["term"]
    drawer = web.screen("vp", "02").open_record("classes", term)
    expect(drawer.action("class_approve")).to_have_count(0)


# ---- biểu phí ----
def test_new_price_leaves_the_old_bill_alone(web, api):
    """QT-HP-01: giá mới có ngày hiệu lực mới, bảng đã lập giữ đơn giá cũ."""
    tre = child(api)
    key = bill(api, tre, step=3)
    old = api.rows("SELECT * FROM KHOAN_PHAI_THU WHERE bang=? ORDER BY id", key)
    code = api.value("SELECT ma FROM DANH_MUC WHERE loai='Biểu phí' AND trang_thai='Đã duyệt' ORDER BY id")
    # Giá đang dùng chưa có ngày kết thúc: kết thúc trước rồi mới duyệt được phiên giá mới, hai phiên không chồng ngày.
    head = web.screen("bgh", "02")
    current = api.value("SELECT id FROM DANH_MUC WHERE loai='Biểu phí' AND ma=?", code)
    assert head.perform("catalog_end", {"id": current, "den_ngay": "2026-12-01"}).status == 200
    head.expect_done()
    clerk = web.screen("kt", "02", tab="fees")
    clerk.primary.click()
    fee = {"loai": "Biểu phí", "ma": code, "gia_tri": 40000, "tu_ngay": "2026-12-01"}
    assert clerk.drawer.expect_open().fill(fee).submit().status == 200
    clerk.expect_done()
    entry = api.value("SELECT max(id) FROM DANH_MUC")
    assert clerk.perform("catalog_submit", {"id": entry}).status == 200
    clerk.expect_done()
    assert head.perform("catalog_approve", {"id": entry}).status == 200
    head.expect_done()
    assert api.rows("SELECT * FROM KHOAN_PHAI_THU WHERE bang=? ORDER BY id", key) == old


# ---- mốc giờ ----
@pytest.mark.parametrize("changes,ok", [
    ({}, True), ({"ban_giao": "09:10"}, False), ({"chot_sang": "08:30"}, True), ({"chot_sang": "08:31"}, False),
    ({"chot_sang": "08:30", "don_tu": "08:30"}, False), ({"chot_sang": "08:30", "don_tu": "08:29"}, True), ({"tra_tu": "17:30"}, False), ({"tra_tu": "17:29"}, True)],
    ids=["mặc định", "bàn giao sau khóa", "chốt sáng = bàn giao", "chốt sáng sau bàn giao", "khung đón rỗng",
         "khung đón 1 phút", "khung trả rỗng", "khung trả 1 phút"])
def test_order_of_the_milestones(web, api, changes, ok):
    """UC-03 bước 4: sai thứ tự mốc thì chặn lưu và nói rõ."""
    screen = web.screen("bgh", "03")
    before = api.snapshot()
    reply = screen.perform("config", {**CONFIG, **changes})
    assert (reply.status == 200) is ok, reply.text()
    if ok:
        screen.expect_done()
    else:
        screen.drawer.expect_error()
        assert api.snapshot() == before


@pytest.mark.parametrize("day,moved", [(WED, True), ("2026-10-15", False)], ids=["ngày đang chạy", "ngày học kế tiếp"])
def test_running_day_keeps_its_milestones(web, api, day, moved):
    """UC-03, ca Đổi trong ngày đang vận hành: đã có lượt đón thì hiệu lực sớm nhất là 15/10 và người lập được báo."""
    arrive(api, child(api))
    screen = web.screen("bgh", "03")
    assert screen.perform("config", {**CONFIG, "tu_ngay": day, "khoa_ngay": "09:15"}).status == 200
    screen.expect_done()
    assert api.value("SELECT tu_ngay FROM CAU_HINH ORDER BY id DESC") == "2026-10-15"
    if moved:
        screen.expect_message("dời")


def test_new_lock_time_reaches_the_teacher_on_the_right_day(web, api):
    """QT06: mốc khóa 09:15 từ 15/10. Ngày 14 vẫn khóa 09:00, ngày 15 lúc 09:14 chưa khóa được."""
    api.at(WED, "07:00")
    head = web.screen("bgh", "03")
    assert head.perform("config", {**CONFIG, "tu_ngay": "2026-10-15", "khoa_ngay": "09:15"}).status == 200
    head.expect_done()
    teacher = web.screen("gv", "09")
    for day, hour, open_ in ((WED, "09:00", True), ("2026-10-15", "09:14", False), ("2026-10-15", "09:15", True)):
        api.at(day, hour)
        teacher.open()
        expect(teacher.lock_buttons, f"{day} {hour}").to_have_count(int(open_))
        if open_:
            assert teacher.perform("lock", {"lop": group(api, "A")}).status == 200, (day, hour)


# ---- thực đơn ----
def test_returned_menu_shows_the_note_to_the_kitchen(web, api):
    """UC-18, ca Trả lại thực đơn: bắt buộc có ghi chú, thực đơn về Nháp và sửa, trình lại được."""
    menu, _ = new_menu(api, step=1)
    head = web.screen("bgh", "10")
    drawer = head.start("menu_decide", {"id": menu}).fill({"quyet_dinh": "Từ chối"})
    drawer.save.click()
    drawer.expect_error()
    assert drawer.fill({"ghi_chu": "Trùng món hai ngày liền"}).submit().status == 200
    head.expect_done()
    kitchen = web.screen("bep", "10")
    drawer = kitchen.open_record("menu", menu)
    expect(drawer.root).to_contain_text("Trùng món hai ngày liền")
    expect(drawer.root).to_contain_text("Nháp")
    assert drawer.start("menu_submit").submit().status == 200
    kitchen.expect_done()


@pytest.mark.parametrize("day,ok", [("2026-10-18", False), ("2026-10-19", True), ("2026-10-23", True), ("2026-10-26", False)],
                         ids=["trước tuần", "ngày đầu", "thứ sáu", "sau tuần"])
def test_meal_belongs_to_the_week_of_the_menu(web, api, day, ok):
    menu, _ = new_menu(api, meals=(("Trưa", 1),))
    screen = web.screen("bep", "10")
    reply = screen.perform("meal", {"thucDon": menu, "ngay": day, "bua": "Xế", "mon": "Sữa chua"})
    assert (reply.status == 200) is ok, reply.text()


def test_allergy_is_shown_next_to_the_menu(web, api):
    """UC-18 bước 3: giáo viên thấy lưu ý dị ứng, kể cả lưu ý chờ xác nhận, ở màn thực đơn."""
    new_care(api, child(api))
    new_menu(api, step=2)
    screen = web.screen("gv", "10", tab="care")
    expect(screen.row("Dị ứng sữa bò")).to_contain_text("Chờ xác nhận")


def test_unapproved_menu_gives_no_meal_to_count(web, api):
    """UC-18: thực đơn chưa duyệt không được dùng để chốt suất ở MH-11."""
    _, meals = new_menu(api, step=1)
    api.at(NEXT_WEEK, "09:15")
    teacher = web.screen("gv", "11", tab="batches")
    button = teacher.page.locator("#api-meal-count")
    if button.count() and button.is_visible() and button.is_enabled():
        button.click()
        expect(teacher.drawer.field("bua").locator(f'option[value="{meals[0]}"]')).to_have_count(0)
    assert meal_on(api, WED)


# ---- nhập hàng loạt ----
HEADER = ("ma", "gia_tri", "tu_ngay", "den_ngay")
GOOD = ("NL-E2E", "Nghỉ lễ", "2026-12-24", "2026-12-25")


def table(rows, name="lich-nghi.csv", pad=0):
    buffer = io.StringIO()
    csv.writer(buffer).writerows([HEADER, *rows])
    raw = buffer.getvalue().encode("utf-8-sig")
    return {"name": name, "mimeType": "text/csv", "buffer": raw + b"\n" * max(0, pad - len(raw))}


@pytest.fixture
def importer(web):
    screen = web.screen("bgh", "03", tab="holidays")
    screen.page.locator('[data-import="holidays"]').click()
    screen.drawer.expect_open()
    return screen


def choose(screen, file):
    screen.page.locator("#api-import-file").set_input_files(file)


def saved(api):
    return api.count("DANH_MUC", "ma LIKE 'NL-E2E%'")


def test_import_previews_then_saves(api, importer):
    choose(importer, table([GOOD]))
    assert importer.drawer.submit().status == 200
    expect(importer.page.locator("#api-preview")).to_contain_text("1 / 1 dòng hợp lệ")
    assert saved(api) == 0  # Xem trước chưa ghi gì.
    expect(importer.drawer.save).to_have_text("Xác nhận lưu cả lô")
    assert importer.drawer.submit().status == 200
    importer.expect_message("Đã nhập 1 dòng từ tệp.")
    assert saved(api) == 1
    expect(importer.row("NL-E2E")).to_have_count(1)


def test_one_bad_last_row_saves_nothing(api, importer):
    """QT08: tệp có dòng lỗi ở cuối không lưu dở dang; sửa rồi nhập lại được."""
    choose(importer, table([GOOD, ("NL-E2E-2", "Nghỉ", "2026-13-01", "")]))
    importer.drawer.submit()
    preview = importer.page.locator("#api-preview")
    expect(preview).to_contain_text("Lỗi cần sửa")
    expect(preview).to_contain_text("tu_ngay")
    expect(importer.drawer.save).to_have_text("Xem trước")  # Chưa cho xác nhận.
    assert saved(api) == 0
    choose(importer, table([GOOD, ("NL-E2E-2", "Nghỉ", "2026-12-28", "")]))
    expect(preview).to_be_empty()
    importer.drawer.submit()
    expect(importer.drawer.save).to_have_text("Xác nhận lưu cả lô")
    importer.drawer.submit()
    importer.expect_message("Đã nhập 2 dòng từ tệp.")
    assert saved(api) == 2


def test_reference_changed_after_preview_needs_a_new_preview(api, importer):
    choose(importer, table([GOOD]))
    importer.drawer.submit()
    expect(importer.drawer.save).to_have_text("Xác nhận lưu cả lô")
    api.ok("deputy", "02", "catalog", {"loai": "Danh mục trường", "ma": "KHAC", "gia_tri": "Khác", "tu_ngay": "2026-12-01"})
    importer.drawer.submit()
    expect(importer.drawer.save).to_have_text("Xem trước")
    importer.drawer.expect_open()
    assert saved(api) == 0


@pytest.mark.parametrize("size,ok", [(MIB, True), (MIB + 1, False)], ids=["1 MiB", "1 MiB + 1 byte"])
def test_import_size_limit(importer, size, ok):
    choose(importer, table([GOOD], pad=size))
    if ok:
        assert importer.drawer.submit().status == 200
        expect(importer.drawer.save).to_have_text("Xác nhận lưu cả lô")
    else:
        assert "1 MiB" in importer.drawer.submit_blocked()


@pytest.mark.parametrize("file", [
    {"name": "rong.csv", "mimeType": "text/csv", "buffer": b""},
    {"name": "gia.xlsx", "mimeType": "application/octet-stream", "buffer": b"khong phai excel"},
    {"name": "tep.txt", "mimeType": "text/plain", "buffer": b"ma,gia_tri\n"},
    table([])], ids=["tệp rỗng", "excel giả", "đuôi txt", "chỉ có tiêu đề"])
def test_unreadable_file_is_refused_with_a_reason(api, importer, file):
    choose(importer, file)
    importer.drawer.save.click()
    importer.drawer.expect_error()
    assert saved(api) == 0


@pytest.mark.parametrize("kind", ["csv", "xlsx"])
def test_template_can_be_filled_and_imported(api, importer, kind):
    with importer.page.expect_download() as waiting:
        importer.page.locator(f'[data-template="{kind}"]').click()
    raw = open(waiting.value.path(), "rb").read()
    if kind == "csv":
        header = next(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
        choose(importer, table([GOOD]))
    else:
        book = openpyxl.load_workbook(io.BytesIO(raw))
        header = [cell.value for cell in book.active[1]]
        book.active.append(GOOD)
        buffer = io.BytesIO()
        book.save(buffer)
        choose(importer, {"name": "mau.xlsx", "mimeType": "application/octet-stream", "buffer": buffer.getvalue()})
    assert tuple(header) == HEADER
    importer.drawer.submit()
    expect(importer.drawer.save).to_have_text("Xác nhận lưu cả lô")


@pytest.mark.parametrize("role,number,tab,key", [("vp", "04", "intakes", "intakes"), ("vp", "05", "unassigned", "placements"),
                                                 ("bgh", "03", "holidays", "holidays"), ("bgh", "02", "catalog", "catalog"),
                                                 ("kt", "02", "fees", "catalog")])
def test_import_button_is_where_the_role_needs_it(web, role, number, tab, key):
    screen = web.screen(role, number, tab=tab)
    expect(screen.page.locator(f'[data-import="{key}"]').locator("visible=true")).to_have_count(1)


def test_import_button_says_what_it_imports_and_only_where_it_applies(web):
    """Kế toán chỉ nhập biểu phí, văn phòng không nhập danh mục (UC-02)."""
    screen = web.screen("kt", "02", tab="fees")
    button = screen.page.locator('[data-import="catalog"]')
    expect(button).to_have_text("Nhập danh mục hàng loạt")
    button.click()
    screen.drawer.expect_open()
    screen.drawer.close()
    screen.open(tab="waivers")
    expect(button.locator("visible=true")).to_have_count(0)
    expect(web.screen("vp", "02").page.locator('[data-import="catalog"]')).to_have_count(0)


# ---- xuất tệp ----
@pytest.mark.parametrize("role,number,tab", [("vp", "04", "children"), ("vp", "05", "roster"), ("vp", "06", "staff"),
                                             ("kt", "12", "bill"), ("kt", "13", "receipts"), ("bep", "11", "batches"),
                                             ("bgh", "14", "inbox")])
def test_export_matches_the_filtered_list(web, api, role, number, tab):
    """Tệp Excel và CSV có đúng số dòng đang lọc, đọc được chữ có dấu, không lộ số giấy tờ đầy đủ."""
    batch(api)
    receive(api, child(api), 100000)
    report(api, step=1)
    api.at(WED, "10:00")
    screen = web.screen(role, number, tab=tab)
    buttons = screen.page.locator("[data-export]").locator("visible=true")
    if not buttons.count():
        assert tab not in api.screen(role, number).json["export_panels"], "Bảng được xuất nhưng không có nút"
        return
    if screen.table_rows.count() > 1:
        screen.search(screen.table_rows.first.locator("td").first.inner_text().split("\n")[0].split(" · ")[-1])
    expect(screen.table_rows).not_to_have_count(0)
    shown = int(re.search(r"\d+", screen.page.locator("#api-count").inner_text())[0]) if number != "05" else screen.table_rows.count()
    for kind in ("csv", "xlsx"):
        with screen.page.expect_download() as waiting:
            screen.page.locator(f'[data-export="{kind}"]').click()
        raw = open(waiting.value.path(), "rb").read()
        assert waiting.value.suggested_filename.endswith("." + kind)
        if kind == "csv":
            assert raw.startswith(b"\xef\xbb\xbf"), "Excel cần BOM để đọc đúng dấu tiếng Việt"
            rows = [row for row in csv.reader(io.StringIO(raw.decode("utf-8-sig"))) if row]
        else:
            sheet = openpyxl.load_workbook(io.BytesIO(raw)).active
            rows = [[str(cell) for cell in row if cell is not None] for row in sheet.iter_rows(values_only=True)]
        text = "\n".join("\t".join(row) for row in rows)
        assert not re.search(r"(?<!\d)0\d{11}(?!\d)", text), "Lộ số CCCD đầy đủ"
        assert len(rows) >= shown + 1, (kind, len(rows), shown)
        if kind == "csv":
            assert len(rows) == shown + 1, rows[:4]
