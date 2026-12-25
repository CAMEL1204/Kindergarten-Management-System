"""Dữ liệu cá nhân: số định danh, liên hệ, lưu ý chăm sóc và ủy quyền chỉ lộ cho đúng vai (QT-HS-05, QT-NS-04, UC-16).

Mỗi loại dữ liệu nhạy cảm được gieo một giá trị riêng biệt (không thể trùng ngẫu nhiên), rồi đọc mọi màn hình,
mọi bảng xuất và hộp việc của từng vai để tìm giá trị đó.
"""
import csv
import io
import urllib.parse

import pytest

from cases import (INTAKE, STAFF, WED, arrive, child, children_of, group, guardian, new_authorization, new_care,
                   new_intake, new_recipient, new_staff, pickup)
from harness import ROLES

SCREENS = [f"{number:02}" for number in range(1, 15)]
SECRET = {
    "định danh trẻ": "001322777001", "định danh trẻ cũ": "001322777002", "định danh giám hộ": "001080777003",
    "định danh giám hộ cũ": "001080777004", "định danh người được ủy quyền": "001050777005",
    "căn cước nhân sự": "NS-CCCD-777006", "căn cước nhân sự cũ": "NS-CCCD-777007", "số hiệu văn bằng": "VB-777008",
    "số hiệu văn bằng cũ": "VB-777009", "CCCD người nhận hộ": "001085777010"}


@pytest.fixture()
def seeded(api):
    """Gieo dữ liệu nhạy cảm qua API, kể cả giá trị trước khi sửa (để kiểm bảng lịch sử)."""
    tre = child(api)
    person = api.value("SELECT nguoi FROM GIAM_HO WHERE tre=?", tre)
    contact = {"id": person, "ho_ten": "Phan Thị Giám Hộ Chính", "quan_he": "Mẹ", "sdt": "0987654321", "can_cu": "Đối chiếu"}
    for key in ("định danh trẻ cũ", "định danh trẻ"):
        api.ok("vp", "04", "child_edit", {"id": tre, "ho_ten": api.get("TRE", tre)["ho_ten"], "dinh_danh": SECRET[key],
                                          "can_cu": "Khai sinh"})
    for key in ("định danh giám hộ cũ", "định danh giám hộ"):
        api.ok("vp", "04", "contact_edit", {**contact, "dinh_danh": SECRET[key]})
    receiver = new_recipient(api, ho_ten="Vũ Được Ủy Quyền", dinh_danh=SECRET["định danh người được ủy quyền"], sdt="0976543210")
    new_authorization(api, tre, person=receiver)
    new_care(api, tre, confirm=True, noi_dung="Dị ứng hạt điều mã 777")
    member = new_staff(api, number=77, so_giay=SECRET["căn cước nhân sự cũ"])
    api.ok("vp", "06", "staff_edit", {**{k: v for k, v in STAFF.items() if k not in ("ma", "so_giay")}, "id": member,
                                      "so_giay": SECRET["căn cước nhân sự"], "can_cu": "Đổi căn cước"})
    degree = {"loai": "Đại học sư phạm mầm non", "ngay_cap": "2018-06-01", "doi_chieu": "Đã đối chiếu"}
    paper = api.ok("vp", "06", "credential", {**degree, "nhanSu": member, "so_hieu": SECRET["số hiệu văn bằng cũ"]})["id"]
    api.ok("vp", "06", "credential_edit", {**degree, "id": paper, "so_hieu": SECRET["số hiệu văn bằng"], "can_cu": "Cấp lại"})
    trip = arrive(api, tre)
    api.at(WED, "15:00")
    api.ok("gv", "08", "pickup_request", {"luotDon": trip, "ho_ten": "Đinh Nhận Hộ", "quan_he": "Chú", "sdt": "0965432109",
                                          "cccd": SECRET["CCCD người nhận hộ"]})
    return tre


def everything(api, role):
    """{nguồn: nội dung} mọi thứ một vai đọc được: màn hình, tệp xuất CSV, hộp việc."""
    texts = {}
    for number in SCREENS:
        reply = api.screen(role, number)
        if reply.status != 200:
            assert reply.status == 403, reply
            continue
        texts[f"MH-{number}"] = reply.raw.decode()
        for panel in reply.json["panels"]:
            query = urllib.parse.urlencode({"panel": panel["key"], "format": "csv"})
            export = api.http("GET", f"/api/screens/{number}/export?{query}", headers=api.headers(role))
            assert export.status in (200, 403), f"MH-{number}/{panel['key']}: {export}"
            if export.status == 200:
                texts[f"Tệp MH-{number}/{panel['key']}"] = export.raw.decode("utf-8-sig")
    inbox = api.http("GET", "/api/inbox", headers=api.headers(role))
    assert inbox.status == 200, inbox
    texts["Hộp việc"] = inbox.raw.decode()
    return texts


@pytest.mark.parametrize("role", ROLES)
def test_so_dinh_danh_luon_duoc_che(api, seeded, role):
    """QT-HS-05: danh sách, lịch sử và tệp xuất không chứa đủ số CCCD, số giấy, số hiệu văn bằng."""
    leaks = [(place, name) for place, text in everything(api, role).items()
             for name, value in SECRET.items() if value in text]
    assert leaks == []


@pytest.mark.parametrize("role", ROLES)
def test_khong_lo_mat_khau_bam(api, seeded, role):
    hashes = [row["mat_khau_bam"] for row in api.rows("SELECT mat_khau_bam FROM TAI_KHOAN")]
    for place, text in everything(api, role).items():
        assert "mat_khau" not in text, place
        assert not any(value in text for value in hashes), place


@pytest.mark.parametrize("secret", ["Vũ Được Ủy Quyền", "0976543210", "hạt điều mã 777", "Đinh Nhận Hộ", "0965432109"])
def test_ke_toan_khong_thay_uy_quyen_va_luu_y(api, seeded, secret):
    """UC-16 'Phạm vi xem của Kế toán': không thấy lưu ý chăm sóc và danh sách ủy quyền."""
    assert [place for place, text in everything(api, "kt").items() if secret in text] == []


def test_ke_toan_thay_giam_ho_chinh(api, seeded):
    """UC-16: NV01 → NV06 cung cấp định danh trẻ và người giám hộ chính (họ tên, quan hệ, điện thoại)."""
    texts = everything(api, "kt")
    assert any("Phan Thị Giám Hộ Chính" in text for text in texts.values()), "Kế toán không thấy người giám hộ chính"


@pytest.mark.parametrize("role", ["bep", "td"])
def test_vai_khong_lien_quan_khong_thay_dien_thoai_phu_huynh(api, seeded, role):
    """Kế toán được xem người giám hộ chính theo UC-16, kiểm ở test riêng."""
    assert [place for place, text in everything(api, role).items() if "0987654321" in text] == []


@pytest.mark.parametrize("role", ["gv", "bep"])
def test_giao_vien_va_bep_thay_luu_y(api, seeded, role):
    """QT-HS-06: lưu ý còn hiệu lực hiện cho giáo viên lớp và bếp."""
    assert any("hạt điều mã 777" in text for text in everything(api, role).values())


CLASS_ROLES = {"gv": "A", "gv2": "B", "gv3": "C", "truc": "A", "cc": "A", "nh": "A", "hy": "A"}


@pytest.mark.parametrize("role", CLASS_ROLES)
def test_vai_theo_lop_chi_thay_tre_trong_pham_vi(api, role):
    """YC-DD, YC-DT: giáo viên và vai được cấp theo lớp chỉ thấy trẻ thuộc lớp trong phạm vi."""
    visible = {api.get("TRE", tre)["ma"] for tre in children_of(api, CLASS_ROLES[role])}
    others = {row["ma"] for row in api.rows("SELECT ma FROM TRE")} - visible
    for place, text in everything(api, role).items():
        assert [code for code in others if f'"{code}"' in text or f",{code}," in text] == [], place


# ---------------------------------------------------------------- mở đủ số CCCD người nhận hộ
def reveal(api, role, key, token=None):
    return api.http("GET", f"/api/screens/08/pickup/{key}/cccd", headers=api.headers(role, token))


@pytest.mark.parametrize("role", ROLES)
def test_chi_nguoi_duoc_cap_quyen_xem_du_cccd(api, role):
    """UC-16: chỉ người có quyền đối chiếu tại NV08 (kịch bản mẫu: gv.an, gv.mai cho lớp A) xem được đủ số."""
    key = pickup(api, child(api))
    reply = reveal(api, role, key)
    if role in ("gv", "truc"):
        assert reply.status == 200 and "001085000123" in reply.raw.decode(), reply
    else:
        assert reply.status == 403 and "001085000123" not in reply.raw.decode(), reply


def test_mo_cccd_can_dang_nhap(api):
    key = pickup(api, child(api))
    assert reveal(api, "gv", key, token=False).status == 401
    assert reveal(api, "gv", key, token="x" * 43).status == 401


@pytest.mark.parametrize("key", [0, 999, 999999999999])
def test_mo_cccd_yeu_cau_khong_ton_tai(api, key):
    api.at(WED, "15:00")
    assert reveal(api, "gv", key).status == 404


def test_doi_chieu_sai_cccd_khong_doi_trang_thai(api):
    """QT-DT-04: CCCD không khớp thì yêu cầu vẫn chờ xác minh, không phát sinh mã duyệt."""
    from cases import VERIFY
    key = pickup(api, child(api))
    statuses = [api.do("gv", "08", "pickup_verify", {"id": key, **VERIFY, "cccd": f"{n:012}"}).status for n in range(30)]
    assert 200 not in statuses
    row = api.get("YEU_CAU_NHAN_HO", key)
    assert row["ma_duyet"] is None and row["trang_thai"] == "Chờ xác minh"


# ---------------------------------------------------------------- tệp xuất
def export(api, role, screen, panel, extension="csv", **query):
    params = urllib.parse.urlencode({"panel": panel, "format": extension, **query})
    return api.http("GET", f"/api/screens/{screen}/export?{params}", headers=api.headers(role))


INJECTIONS = ["=1+1", "+1+1", "-1+1", "@SUM(A1)", "\t=1+1", "\r=1+1", "=cmd|' /C calc'!A0", "=HYPERLINK(\"http://x\")"]


@pytest.mark.parametrize("text", INJECTIONS)
def test_tep_csv_khong_chua_cong_thuc(api, text):
    """Dữ liệu người dùng nhập xuất ra CSV không được bắt đầu bằng ký tự mà bảng tính hiểu là công thức."""
    api.execute("UPDATE TRE SET ho_ten=? WHERE id=?", text, child(api))
    reply = export(api, "vp", "04", "children")
    assert reply.status == 200
    cells = [cell for row in csv.reader(io.StringIO(reply.raw.decode("utf-8-sig"), newline="")) for cell in row]
    source = [cell for cell in cells if text.strip() in cell]
    assert source, "Không thấy ô cần kiểm trong tệp"
    assert not any(cell[0] in "=+-@\t\r" for cell in source), source


@pytest.mark.parametrize("extension, start", [("csv", b"\xef\xbb\xbf"), ("xlsx", b"PK")])
def test_dinh_dang_tep(api, extension, start):
    reply = export(api, "vp", "04", "children", extension)
    assert reply.status == 200 and reply.raw.startswith(start), reply
    assert "attachment" in reply.headers["Content-Disposition"]


@pytest.mark.parametrize("extension", ["pdf", "exe", "docx", "CSV ", "../csv"])
def test_dinh_dang_la_bi_tu_choi(api, extension):
    assert export(api, "vp", "04", "children", extension).status == 400


@pytest.mark.parametrize("panel", ["", "khong-co", "children'--", "mat_khau"])
def test_bang_khong_ton_tai(api, panel):
    assert export(api, "vp", "04", panel).status == 404


def test_xuat_dung_so_dong_man_hinh(api):
    shown = api.panel("vp", "04", "children")
    rows = list(csv.reader(io.StringIO(export(api, "vp", "04", "children").raw.decode("utf-8-sig"), newline="")))
    assert sum(any(code["ma"] in row for code in shown) for row in rows) == len(shown) == api.count("TRE")


def test_xuat_xlsx_doc_duoc(api):
    import openpyxl
    book = openpyxl.load_workbook(io.BytesIO(export(api, "vp", "04", "children", "xlsx").raw))
    values = {cell.value for row in book.active.iter_rows() for cell in row}
    assert {"T01", "T02", "DEMO-HS-24"} <= values


@pytest.mark.parametrize("role", ["gv", "gv2", "gv3"])
def test_giao_vien_khong_xuat_ho_so_tre(api, role):
    assert export(api, role, "04", "children").status == 403


@pytest.mark.parametrize("query, codes", [("DEMO-HS-08", {"DEMO-HS-08"}), ("demo-hs-08", {"DEMO-HS-08"}),
                                          ("không có ai", set())])
def test_loc_tu_khoa_khi_xuat(api, query, codes):
    rows = list(csv.reader(io.StringIO(export(api, "vp", "04", "children", q=query).raw.decode("utf-8-sig"), newline="")))
    known = {row["ma"] for row in api.rows("SELECT ma FROM TRE")}
    assert {cell for row in rows for cell in row} & known == codes
