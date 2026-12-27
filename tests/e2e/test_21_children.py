"""MH-04 hồ sơ trẻ, MH-05 xếp lớp (UC-11, UC-12, UC-16, UC-17, UAT HS01–HS05, XL01–XL05)."""
import pytest
from cases import (INTAKE, PAPERS, child, children_of, group, intake_body, move, new_authorization, new_care, new_class,
                   new_intake, new_opening, paper)
from playwright.sync_api import expect

pytestmark = pytest.mark.p1


# ---- tiếp nhận ----
def test_draft_can_be_incomplete_then_completed_and_submitted(web, api):
    """HS01: lưu nháp khi còn thiếu, mở lại bổ sung rồi trình duyệt."""
    screen = web.screen("vp", "04")
    screen.start_intake()
    # Biểu mẫu bắt buộc phần Thông tin trẻ; giám hộ và giấy tờ được để trống khi lưu nháp.
    screen.fill_intake(intake_body(giay_to=[], ho_ten_giam_ho=None, quan_he=None, sdt=None, dinh_danh_giam_ho=None))
    assert screen.drawer.submit().status == 200
    screen.drawer.expect_closed()
    key = api.value("SELECT max(id) FROM DOT_TIEP_NHAN")
    assert api.get("DOT_TIEP_NHAN", key)["trang_thai"] == "Nháp"

    drawer = screen.reopen_intake(key)
    expect(drawer.field("ho_ten")).to_have_value("Phan Gia Bảo Ngọc")
    drawer.save_alt.click()
    drawer.expect_error()  # Còn thiếu giám hộ và giấy tờ thì chưa trình được.
    assert api.get("DOT_TIEP_NHAN", key)["trang_thai"] == "Nháp"
    screen.fill_intake({k: v for k, v in intake_body().items() if k != "ma_tre"})
    assert drawer.submit(drawer.save_alt).status == 200
    drawer.expect_closed()
    assert api.get("DOT_TIEP_NHAN", key)["trang_thai"] == "Chờ duyệt"


@pytest.mark.parametrize("missing", PAPERS)
def test_each_required_paper_blocks_the_submission(web, api, missing):
    """QT-HS-01, UC-11 bước 3: thiếu một trong ba giấy của mốc duyệt thì không trình được."""
    body = intake_body(giay_to=[paper(kind) for kind in PAPERS if kind != missing])
    screen = web.screen("vp", "04")
    screen.start_intake()
    drawer = screen.fill_intake(body)
    drawer.save_alt.click()
    assert missing.lower() in drawer.expect_error().lower()
    assert not api.count("DOT_TIEP_NHAN", "ma='TN-TM-01'")


def test_same_identity_number_is_refused(web, api):
    new_intake(api)
    screen = web.screen("vp", "04")
    screen.start_intake()
    screen.fill_intake(intake_body(ma_tre="TM-02", ma="TN-TM-02", ho_ten="Lê Văn Khác", ngay_sinh="2021-01-02"))
    before = api.snapshot()
    assert screen.drawer.submit(screen.drawer.save_alt).status in (400, 409)
    screen.drawer.expect_error()
    assert api.snapshot() == before


@pytest.mark.parametrize("name", [INTAKE["ho_ten"], INTAKE["ho_ten"].upper(), f"  {INTAKE['ho_ten']}  "],
                         ids=["đúng tên", "chữ hoa", "thừa khoảng trắng"])
def test_same_name_and_birthdate_needs_a_basis(web, api, name):
    """UC-11, ca Trùng tên và ngày sinh: cảnh báo nghi trùng, ghi căn cứ hai trẻ khác nhau rồi mới lưu."""
    new_intake(api, dinh_danh=None)
    screen = web.screen("vp", "04")
    screen.start_intake()
    screen.fill_intake(intake_body(ma_tre="TM-02", ma="TN-TM-02", ho_ten=name, dinh_danh=None))
    drawer = screen.drawer
    assert drawer.submit(drawer.save_alt).status in (400, 409)
    drawer.expect_error()
    expect(drawer.field("khac_tre")).to_be_visible()
    drawer.fill({"khac_tre": "Khai sinh khác nhau, đã đối chiếu bản chính"})
    assert drawer.submit(drawer.save_alt).status == 200
    drawer.expect_closed()


def test_rejected_intake_needs_a_reason_and_never_reaches_placement(web, api):
    key = new_intake(api, submit=True)["id"]
    screen = web.screen("bgh", "04")
    drawer = screen.start("intake_decide", {"id": key}).fill({"quyet_dinh": "Từ chối"})
    drawer.save.click()
    drawer.expect_error()
    assert drawer.fill({"ly_do": "Hết chỗ"}).submit().status == 200
    screen.expect_done()
    placement = web.screen("vp", "05", tab="unassigned")
    expect(placement.row(INTAKE["ho_ten"])).to_have_count(0)


def test_approved_child_waits_for_a_class(web, api):
    new_intake(api, approve=True)
    screen = web.screen("vp", "05", tab="unassigned")
    expect(screen.row(INTAKE["ho_ten"])).to_have_count(1)


# ---- thay đổi cần duyệt ----
@pytest.mark.parametrize("decision,expected", [("Đã duyệt", "2022-01-09"), ("Từ chối", None)])
def test_birthdate_changes_only_after_approval(web, api, decision, expected):
    tre = child(api)
    old = api.get("TRE", tre)["ngay_sinh"]
    clerk = web.screen("vp", "04")
    body = {"tre": tre, "ngay_sinh": "2022-01-09", "can_cu": "Khai sinh bản chính"}
    assert clerk.perform("birthdate_request", body).status == 200
    clerk.expect_done()
    assert api.get("TRE", tre)["ngay_sinh"] == old
    head = web.screen("bgh", "04")
    drawer = head.start("birthdate_decide", {}).fill({"quyet_dinh": decision, "ly_do": "Đối chiếu bản chính"})
    assert drawer.submit().status == 200
    head.expect_done()
    assert api.get("TRE", tre)["ngay_sinh"] == (expected or old)


# ---- ủy quyền, lưu ý ----
@pytest.mark.parametrize("start,end,status", [("2026-10-20", "2026-10-20", 200), ("2026-10-20", "2026-10-19", 400)],
                         ids=["một ngày", "ngày cuối trước ngày đầu"])
def test_authorization_date_order(web, api, start, end, status):
    from cases import authorization_body
    body = authorization_body(api, child(api), start=start, end=end)
    screen = web.screen("vp", "04")
    drawer = screen.start("authorization", body).fill({k: v for k, v in body.items() if k != "giamHo"})
    before = api.snapshot()
    drawer.save.click()
    if status == 200:
        screen.expect_done()
        stored = api.row("SELECT * FROM GIAY_UY_QUYEN ORDER BY id DESC")
        assert (stored["tu_ngay"], stored["den_ngay"]) == ("2026-10-20", "2026-10-21")  # Lưu ngày đầu tiên hết hiệu lực.
    else:
        drawer.expect_error()
        assert api.snapshot() == before


def test_revoked_authorization_cannot_be_revoked_again(web, api):
    key = new_authorization(api, child(api))
    screen = web.screen("vp", "04")
    assert screen.perform("authorization_revoke", {"id": key, "can_cu": "Mẹ báo thu hồi"}).status == 200
    screen.expect_done()
    drawer = screen.open_record("authorizations", key)
    expect(drawer.action("authorization_revoke")).to_have_count(0)


@pytest.mark.parametrize("role", ["gv", "bep"])
def test_unconfirmed_allergy_is_already_visible(web, api, role):
    """QT-HS-06: lưu ý chờ xác nhận hiện ngay cho giáo viên lớp và bếp."""
    new_care(api, child(api))
    screen = web.screen(role, "11", tab="care") if role == "bep" else web.screen(role, "04", tab="care")
    row = screen.row("Dị ứng sữa bò")
    expect(row).to_have_count(1)
    expect(row).to_contain_text("Chờ xác nhận")


# ---- xếp lớp, chuyển lớp ----
def test_transfer_moves_the_child_exactly_on_the_day(web, api):
    """XL02: ngày D−1 trẻ ở lớp cũ, ngày D ở lớp mới, tổng hai lớp không đổi."""
    tre = child(api)
    name = api.get("TRE", tre)["ho_ten"]
    clerk = web.screen("vp", "05")
    clerk.start_move(name).fill({"loai": "Chuyển lớp", "lop": group(api, "B"), "tu_ngay": "2026-10-19", "ly_do": "Gần nhà"})
    assert clerk.drawer.submit().status == 200
    clerk.expect_done()
    head = web.screen("bgh", "05")
    key = api.value("SELECT max(id) FROM LICH_SU_XEP_LOP")
    assert head.perform("placement_decide", {"id": key, "quyet_dinh": "Đã duyệt"}).status == 200
    head.expect_done()
    totals = []
    for day, code in (("2026-10-18", "A"), ("2026-10-19", "B")):
        api.at(day, "08:00")
        assert tre in children_of(api, code, day)
        totals.append(len(children_of(api, "A", day)) + len(children_of(api, "B", day)))
        clerk.open(tab="roster").search(name)
        expect(clerk.row(name)).to_contain_text(code)
    assert totals[0] == totals[1]


@pytest.mark.parametrize("target,status", [(1, 200), (0, 409)], ids=["còn một chỗ", "đã đủ"])
def test_class_capacity_at_the_boundary(web, api, target, status):
    """QT-XL-01: đủ chỉ tiêu thì trẻ kế tiếp bị chặn lúc trình hoặc lúc duyệt."""
    new_class(api, approve=True, chi_tieu=2)
    first, second, third = children_of(api, "A")[-3:]
    move(api, first, "Chuyển lớp", "2026-10-19", to="D")
    if target == 0:
        move(api, second, "Chuyển lớp", "2026-10-19", to="D")
    clerk = web.screen("vp", "05")
    drawer = clerk.start_move(api.get("TRE", third)["ho_ten"])
    drawer.fill({"loai": "Chuyển lớp", "lop": group(api, "D"), "tu_ngay": "2026-10-19", "ly_do": "Xin chuyển"})
    reply = drawer.submit()
    if reply.status == 200:
        clerk.expect_done()
        head = web.screen("bgh", "05")
        key = api.value("SELECT max(id) FROM LICH_SU_XEP_LOP")
        reply = head.perform("placement_decide", {"id": key, "quyet_dinh": "Đã duyệt"})
        if reply.status != 200:
            head.drawer.expect_error()
    assert reply.status == status, reply.text()
    assert (third in children_of(api, "D", "2026-10-19")) is (status == 200)


def test_transfer_to_the_same_class_is_refused(web, api):
    tre = child(api)
    clerk = web.screen("vp", "05")
    drawer = clerk.start_move(api.get("TRE", tre)["ho_ten"])
    before = api.snapshot()
    reply = drawer.fill({"loai": "Chuyển lớp", "lop": group(api, "A"), "tu_ngay": "2026-10-19", "ly_do": "Nhầm"}).submit()
    assert reply.status in (400, 409)
    drawer.expect_error()
    assert api.snapshot() == before


def test_rejected_transfer_keeps_the_child(web, api):
    tre = child(api)
    key = move(api, tre, "Chuyển lớp", "2026-10-19", to="B", approve=False)
    head = web.screen("bgh", "05")
    assert head.perform("placement_decide", {"id": key, "quyet_dinh": "Từ chối"}).status == 200
    head.expect_done()
    assert tre in children_of(api, "A", "2026-10-19") and tre not in children_of(api, "B", "2026-10-19")


@pytest.mark.parametrize("kind,end", [("Nghỉ dài ngày", "2026-10-30"), ("Bảo lưu", "2026-10-30"), ("Thôi học", None)])
def test_leaving_kinds_and_the_class_list(web, api, kind, end):
    """XL03: nghỉ dài ngày vẫn tính sĩ số; bảo lưu và thôi học thì rời danh sách từ ngày hiệu lực."""
    tre = child(api)
    clerk = web.screen("vp", "05")
    drawer = clerk.start_move(api.get("TRE", tre)["ho_ten"])
    drawer.fill({"loai": kind, "tu_ngay": "2026-10-19", "ly_do": "Đơn gia đình", **({"den_ngay": end} if end else {})})
    reply = drawer.submit()
    assert reply.status == 200, reply.text()
    clerk.expect_done()
    head = web.screen("bgh", "05")
    key = api.value("SELECT max(id) FROM LICH_SU_XEP_LOP")
    assert head.perform("placement_decide", {"id": key, "quyet_dinh": "Đã duyệt"}).status == 200
    head.expect_done()
    api.at("2026-10-19", "08:00")
    clerk.open(tab="roster").search(api.get("TRE", tre)["ho_ten"])
    expect(clerk.table_rows).to_have_count(1 if kind == "Nghỉ dài ngày" else 0)


# ---- mở lớp năm học ----
def test_returned_opening_needs_an_opinion_and_goes_back(web, api):
    key = new_opening(api, submit=True)["id"]
    head = web.screen("bgh", "05")
    drawer = head.start("opening_decide", {"id": key}).fill({"quyet_dinh": "Từ chối"})
    drawer.save.click()
    drawer.expect_error()
    assert drawer.fill({"y_kien": "Xem lại chỉ tiêu"}).submit().status == 200
    head.expect_done()
    assert api.get("MO_LOP", key)["trang_thai"] == "Nháp"
