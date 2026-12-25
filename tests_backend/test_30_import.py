"""Nhập hàng loạt từ CSV, Excel: xem trước, xác nhận, giới hạn tệp, kiểm tra từng dòng."""
import base64
import csv
import io

import openpyxl
import pytest

from cases import WED, child, children_of, group, move, new_entry, new_intake
from harness import DAY

HOLIDAYS = ("ma", "gia_tri", "tu_ngay", "den_ngay")
CATALOG = ("loai", "ma", "gia_tri", "tu_ngay", "den_ngay", "chi_tieu", "bo_phan", "pham_vi", "ky", "han_gui")
PLACEMENTS = ("ma_tre", "ma_lop", "loai", "tu_ngay", "den_ngay", "ly_do")
INTAKES = ("che_do", "ma_tre", "ho_ten", "ngay_sinh", "dinh_danh", "ma_dot", "kenh", "ngay_du_kien", "ho_ten_giam_ho", "quan_he",
           "sdt", "dinh_danh_giam_ho", "loai_giay", "moc_nop", "doi_chieu", "ngay_nhan")
SCREENS = {"holidays": ("03", "bgh"), "catalog": ("02", "bgh"), "placements": ("05", "vp"), "intakes": ("04", "vp")}
ROW = ("N1", "Nghỉ lễ", "2026-12-24", "2026-12-25")


def to_csv(header, rows, delimiter=","):
    buffer = io.StringIO()
    csv.writer(buffer, delimiter=delimiter).writerows([header, *rows])
    return buffer.getvalue().encode("utf-8-sig")


def to_xlsx(header, rows):
    book, buffer = openpyxl.Workbook(), io.BytesIO()
    for row in (header, *rows):
        book.active.append(list(row))
    book.save(buffer)
    return buffer.getvalue()


def send(api, kind, raw, step="preview", name="tep.csv", role=None, preview=None):
    screen, owner = SCREENS[kind]
    body = {"name": name, "file": base64.b64encode(raw).decode(), **({"preview": preview} if preview else {})}
    return api.http("POST", f"/api/screens/{screen}/imports/{kind}/{step}", body, headers=api.headers(role or owner))


def preview(api, kind, header, rows):
    before = api.snapshot()
    reply = send(api, kind, to_csv(header, rows))
    assert reply.status == 200, reply
    assert api.snapshot() == before, "Xem trước không được ghi CSDL"
    return reply.json


def load(api, kind, header, rows, raw=None, name="tep.csv"):
    raw = raw or to_csv(header, rows)
    first = send(api, kind, raw, name=name).json
    assert not first["errors"], first["errors"]
    return send(api, kind, raw, "commit", name, preview=first["preview"])


def refuses(api, kind, header, rows, line, column):
    """Tệp có lỗi: báo đúng dòng, đúng cột và không cấp mã xác nhận."""
    result = preview(api, kind, header, rows)
    assert (line, column) in {(e["row"], e["column"]) for e in result["errors"]}, result["errors"]
    assert all(e["reason"] for e in result["errors"]) and "preview" not in result
    return result


# ---------------------------------------------------------------- xem trước, xác nhận
@pytest.mark.parametrize("name, raw", [("a.csv", to_csv(HOLIDAYS, [ROW])), ("a.csv", to_csv(HOLIDAYS, [ROW], ";")),
                                       ("a.CSV", to_csv(HOLIDAYS, [ROW])), ("a.xlsx", to_xlsx(HOLIDAYS, [ROW]))])
def test_nhap_lich_nghi(api, name, raw):
    reply = load(api, "holidays", None, None, raw, name)
    assert (reply.status, reply.json["saved"]) == (200, 1)
    row = api.row("SELECT * FROM DANH_MUC WHERE ma='N1'")
    assert (row["loai"], row["gia_tri"], row["tu_ngay"], row["den_ngay"], row["trang_thai"]) == (
        "Lịch nghỉ", "Nghỉ lễ", "2026-12-24", "2026-12-26", "Nháp")


def test_xac_nhan_khi_chua_xem_truoc(api):
    before = api.snapshot()
    for token in (None, "x", "x.y", "é.x"):
        assert send(api, "holidays", to_csv(HOLIDAYS, [ROW]), "commit", preview=token).status == 400
    assert api.snapshot() == before


def test_xac_nhan_tep_khac_tep_da_xem(api):
    token = send(api, "holidays", to_csv(HOLIDAYS, [ROW])).json["preview"]
    other = to_csv(HOLIDAYS, [("N2", *ROW[1:])])
    assert send(api, "holidays", other, "commit", preview=token).status == 400
    assert api.count("DANH_MUC", "ma IN ('N1','N2')") == 0


def test_xac_nhan_bang_ma_cua_nguoi_khac(api):
    token = send(api, "holidays", to_csv(HOLIDAYS, [ROW])).json["preview"]
    assert send(api, "holidays", to_csv(HOLIDAYS, [ROW]), "commit", role="deputy", preview=token).status == 400


def test_du_lieu_nen_doi_giua_xem_truoc_va_xac_nhan(api):
    raw = to_csv(HOLIDAYS, [ROW])
    token = send(api, "holidays", raw).json["preview"]
    new_entry(api, code="KHAC")
    reply = send(api, "holidays", raw, "commit", preview=token)
    assert reply.json["errors"] and reply.json["saved"] == 0 and api.count("DANH_MUC", "ma='N1'") == 0


def test_xac_nhan_hai_lan(api):
    raw = to_csv(HOLIDAYS, [ROW])
    token = send(api, "holidays", raw).json["preview"]
    assert send(api, "holidays", raw, "commit", preview=token).json["saved"] == 1
    assert send(api, "holidays", raw, "commit", preview=token).json["saved"] == 0
    assert api.count("DANH_MUC", "ma='N1'") == 1


def test_mot_dong_loi_khong_ghi_dong_nao(api):
    """NFR-05: cả tệp trong một giao dịch."""
    rows = [("N1", "Nghỉ", "2026-12-24", ""), ("N2", "Nghỉ", "2026-13-01", "")]
    result = refuses(api, "holidays", HOLIDAYS, rows, 3, "tu_ngay")
    assert result["total"] == 2 and api.count("DANH_MUC", "ma='N1'") == 0


# ---------------------------------------------------------------- giới hạn tệp
@pytest.mark.parametrize("amount, status", [(0, 400), (1, 200), (500, 200), (501, 400)])
def test_so_dong_toi_da(api, amount, status):
    rows = [(f"P{i:04d}", "x", "2027-01-01", "") for i in range(amount)]
    raw = to_csv(CATALOG[:5], [("Danh mục trường", *row) for row in rows])
    reply = send(api, "catalog", raw)
    assert reply.status == status, reply
    assert status != 200 or (reply.json["total"], reply.json["errors"]) == (amount, [])


@pytest.mark.parametrize("size, status", [(1_048_576, 200), (1_048_577, 400)])
def test_kich_thuoc_tep(api, size, status):
    raw = to_csv(HOLIDAYS, [ROW])
    raw += b"\n" * (size - len(raw))
    assert len(raw) == size
    assert send(api, "holidays", raw).status == status


@pytest.mark.parametrize("name, raw", [
    ("a.csv", b""), ("a.txt", b"ma\nx"), ("a", b"ma\nx"), ("a.xls", b"ma\nx"), ("a.xlsx", b"khong phai zip"), ("a.xlsx", b"PK\x03\x04hong"),
    ("a.csv", "ma,gia_tri\nN1,Nghỉ".encode("utf-16")), ("a.csv", b"\xff\xfe\x00"), ("a.csv", b'ma,gia_tri\n"chua dong'), ("a.csv", b"\n\n\n")])
def test_tep_hong(api, name, raw):
    before = api.snapshot()
    reply = send(api, "holidays", raw, name=name)
    assert reply.status == 400 and reply.error and api.snapshot() == before


@pytest.mark.parametrize("body", [{}, {"name": "a.csv"}, {"file": "eA=="}, {"name": 1, "file": "eA=="}, {"name": "a.csv", "file": "###"},
                                  {"name": "a.csv", "file": None}, {"name": "a.csv", "file": ["eA=="]}])
def test_than_yeu_cau_hong(api, body):
    assert api.http("POST", "/api/screens/03/imports/holidays/preview", body, headers=api.headers("bgh")).status == 400


# ---------------------------------------------------------------- tiêu đề, ô
@pytest.mark.parametrize("header, column", [(("ma", "gia_tri"), "tu_ngay"), (("ma", "gia_tri", "tu_ngay", "la"), "la"),
                                            (("ma", "gia_tri", "tu_ngay", "ma"), "ma")])
def test_tieu_de_sai(api, header, column):
    refuses(api, "holidays", header, [ROW[:len(header)]], 1, column)


def test_thua_o_ngoai_tieu_de(api):
    refuses(api, "holidays", HOLIDAYS, [(*ROW, "thừa")], 2, "Cột thừa")


@pytest.mark.parametrize("value", ["=1+1", "=HYPERLINK(\"http://x\")"])
def test_o_cong_thuc_excel(api, value):
    raw = to_xlsx(HOLIDAYS, [("N1", value, *ROW[2:])])
    result = send(api, "holidays", raw, name="a.xlsx").json
    assert [(e["row"], e["column"]) for e in result["errors"]] == [(2, "gia_tri")]


def test_ngay_kieu_excel(api):
    """Ô ngày thật của Excel đọc đúng ngày, không lệch một ngày."""
    from datetime import date
    raw = to_xlsx(HOLIDAYS, [("N1", "Nghỉ", date(2026, 12, 24), date(2026, 12, 25))])
    load(api, "holidays", None, None, raw, "a.xlsx")
    assert api.value("SELECT tu_ngay FROM DANH_MUC WHERE ma='N1'") == "2026-12-24"


@pytest.mark.parametrize("start", ["2026-02-29", "24/12/2026", "2026-12", "abc", "", "2026-00-10"])
def test_ngay_sai_trong_tep(api, start):
    refuses(api, "holidays", HOLIDAYS, [("N1", "Nghỉ", start, "")], 2, "tu_ngay")


# ---------------------------------------------------------------- quyền
@pytest.mark.parametrize("kind", list(SCREENS))
@pytest.mark.parametrize("role", ["bgh", "deputy", "vp", "kt", "gv", "bep"])
def test_vai_duoc_nhap_tep(api, kind, role):
    allowed = {"holidays": ("bgh", "deputy"), "catalog": ("bgh", "deputy", "kt"), "placements": ("vp",), "intakes": ("vp",)}[kind]
    screen = SCREENS[kind][0]
    status = api.http("GET", f"/api/screens/{screen}/imports/{kind}/template?format=csv", headers=api.headers(role)).status
    assert status == (200 if role in allowed else 403)
    assert role in allowed or send(api, kind, to_csv(HOLIDAYS, [ROW]), role=role).status == 403


@pytest.mark.parametrize("path", ["03/imports/catalog", "02/imports/holidays", "02/imports/khongco", "99/imports/catalog"])
def test_mau_khong_thuoc_man_hinh(api, path):
    assert api.http("GET", f"/api/screens/{path}/template?format=csv", headers=api.headers("bgh")).status == 404


@pytest.mark.parametrize("kind", list(SCREENS))
def test_mau_csv_va_xlsx_cung_cot(api, kind):
    screen, role = SCREENS[kind]
    replies = [api.http("GET", f"/api/screens/{screen}/imports/{kind}/template?format={f}", headers=api.headers(role)) for f in ("csv", "xlsx")]
    text = next(csv.reader(io.StringIO(replies[0].raw.decode("utf-8-sig"))))
    sheet = openpyxl.load_workbook(io.BytesIO(replies[1].raw)).active
    assert text == [cell.value for cell in sheet[1]] and text


# ---------------------------------------------------------------- danh mục, lịch nghỉ
def test_ke_toan_khong_nhap_danh_muc_cua_ban_giam_hieu(api):
    raw = to_csv(CATALOG[:5], [("Biểu phí", "BT", "100000", "2026-12-01", ""), ("Năm học", "2030-2031", "x", "2030-08-01", "")])
    result = send(api, "catalog", raw, role="kt").json
    assert [(e["row"], e["column"]) for e in result["errors"]] == [(3, "loai")]


def test_nhap_loai_bao_cao_co_han_gui(api):
    """UC-02, YC-BC-05: danh mục loại báo cáo có bộ phận lập, kỳ, hạn gửi, chỉ tiêu."""
    row = ("Loại báo cáo", "CC-A", "Chuyên cần lớp A", "2026-10-01", "", "CC", "Giáo viên", "A", "2026-10", "2026-11-05")
    load(api, "catalog", CATALOG, [row])
    key = api.value("SELECT id FROM DANH_MUC WHERE ma='CC-A'")
    api.ok("bgh", "02", "catalog_submit", {"id": key})
    api.ok("bgh", "02", "catalog_approve", {"id": key})
    assert next(r for r in api.panel("bgh", "14", "report_plan") if r["id"] == key)["han_gui"] == "2026-11-05"


def test_lap_loai_bao_cao_tren_man_hinh_co_han_gui(api):
    """YC-BC-05: ban giám hiệu quản lý loại báo cáo trên màn hình cũng phải nhập được hạn gửi."""
    form = next(a for a in api.screen("bgh", "02").json["actions"] if a["key"] == "catalog")
    assert "han_gui" in {field["name"] for field in form["fields"]}, "Biểu mẫu danh mục không có hạn gửi báo cáo"


@pytest.mark.parametrize("missing", range(5, 10))
def test_loai_bao_cao_thieu_truong(api, missing):
    row = ["Loại báo cáo", "CC-A", "x", "2026-10-01", "", "CC", "Giáo viên", "A", "2026-10", "2026-11-05"]
    row[missing] = ""
    refuses(api, "catalog", CATALOG, [row], 2, CATALOG[missing])


@pytest.mark.parametrize("second, ok", [(("N2", "x", "2026-12-25", ""), False), (("N2", "x", "2026-12-26", ""), True)])
def test_hai_dong_lich_nghi_chong_nhau(api, second, ok):
    result = preview(api, "holidays", HOLIDAYS, [ROW, second])
    assert bool(result["errors"]) != ok


def test_trung_ma_trong_tep(api):
    rows = [("Biểu phí", "BT", "1", "2026-12-01", ""), ("Biểu phí", "bt", "2", "2026-12-01", "")]
    refuses(api, "catalog", CATALOG[:5], rows, 3, "ma")


# ---------------------------------------------------------------- xếp lớp
def code_of(api, tre):
    return api.get("TRE", tre)["ma"]


def test_xep_lop_hang_loat(api):
    pupils = children_of(api, "A")[-2:]
    rows = [(code_of(api, tre), "B", "Chuyển lớp", "2026-10-19", "", "Theo đơn") for tre in pupils]
    assert load(api, "placements", PLACEMENTS, rows).json["saved"] == 2
    saved = api.rows("SELECT * FROM LICH_SU_XEP_LOP ORDER BY id DESC LIMIT 2")
    assert {r["tre"] for r in saved} == set(pupils) and {r["quyet_dinh"] for r in saved} == {"Chờ duyệt"}


@pytest.mark.parametrize("change, column", [({0: "KHONG-CO"}, "ma_tre"), ({1: "KHONG-CO"}, "ma_lop"), ({1: "A"}, "ma_lop"),
                                            ({1: "Mầm"}, "ma_lop"), ({2: "Xếp mới"}, "ma_tre"), ({2: "Bay"}, "loai"),
                                            ({4: "2026-10-30"}, "den_ngay"), ({5: ""}, "ly_do")])
def test_xep_lop_hang_loat_dong_sai(api, change, column):
    row = [code_of(api, child(api)), "B", "Chuyển lớp", "2026-10-19", "", "Theo đơn"]
    for index, value in change.items():
        row[index] = value
    refuses(api, "placements", PLACEMENTS, [row], 2, column)


def test_xep_lop_hang_loat_khong_vuot_chi_tieu(api):
    """QT-XL-01: chỗ trống tính cả các dòng đứng trước trong tệp."""
    from cases import new_class
    new_class(api, approve=True, chi_tieu=1)
    rows = [(code_of(api, tre), "D", "Chuyển lớp", "2026-10-19", "", "x") for tre in children_of(api, "A")[-2:]]
    refuses(api, "placements", PLACEMENTS, rows, 3, "ma_lop")


def test_xep_lop_hang_loat_trung_tre(api):
    row = (code_of(api, child(api)), "B", "Chuyển lớp", "2026-10-19", "", "x")
    refuses(api, "placements", PLACEMENTS, [row, row], 3, "ma_tre")


# ---------------------------------------------------------------- hồ sơ tiếp nhận
INTAKE = ("Mới", "TM-01", "Phan Gia Bảo", "2022-05-20", "001322000001", "TN-01", "Trực tiếp", "2026-10-19", "Phan Văn Tư", "Bố",
          "0912000001", "001080000001", "Khai sinh", DAY, "Đã đối chiếu", DAY)


def intake_row(**changes):
    return [changes.get(name, value) for name, value in zip(INTAKES, INTAKE)]


def test_nhap_ho_so_nhieu_giay(api):
    """Các dòng cùng mã đợt bổ sung giấy tờ cho một hồ sơ nháp."""
    load(api, "intakes", INTAKES, [intake_row(), intake_row(loai_giay="Phiếu đăng ký")])
    made = api.row("SELECT * FROM DOT_TIEP_NHAN WHERE ma='TN-01'")
    assert made["trang_thai"] == "Nháp" and api.count("GIAY_TO_TIEP_NHAN", "dot=?", made["id"]) == 2
    assert (api.get("TRE", made["tre"])["ho_ten"], api.count("TRE", "ma='TM-01'")) == ("Phan Gia Bảo", 1)


def test_so_dien_thoai_dang_so_trong_excel(api):
    """Số điện thoại lưu dạng số sẽ mất số 0 đầu nên phải bị báo lỗi, không nhập sai."""
    result = send(api, "intakes", to_xlsx(INTAKES, [intake_row(sdt=912000001)]), name="a.xlsx").json
    assert (2, "sdt") in {(e["row"], e["column"]) for e in result["errors"]}


@pytest.mark.parametrize("second, column", [({"ma_tre": "TM-02", "ma_dot": "TN-02", "dinh_danh": "001322000002"}, "ho_ten"),
                                            ({"ma_dot": "TN-02"}, "ma_tre"), ({"ho_ten": "Tên khác"}, "ho_ten"),
                                            ({"ma_tre": "TM-02", "ma_dot": "TN-02", "ho_ten": "Trẻ khác"}, "dinh_danh")])
def test_ho_so_mau_thuan_trong_tep(api, second, column):
    refuses(api, "intakes", INTAKES, [intake_row(), intake_row(**second)], 3, column)


@pytest.mark.parametrize("change, column", [({"che_do": "Tái nhập"}, "ma_tre"), ({"ngay_sinh": "2026-10-13"}, "ngay_sinh"),
                                            ({"ma_tre": "T01"}, "ma_tre")])
def test_ho_so_sai(api, change, column):
    refuses(api, "intakes", INTAKES, [intake_row(**change)], 2, column)


def test_khong_bo_sung_vao_ho_so_da_trinh(api):
    made = new_intake(api, submit=True)
    child_row = api.get("TRE", made["tre"])
    code = api.value("SELECT ma FROM DOT_TIEP_NHAN WHERE tre=?", made["tre"])
    refuses(api, "intakes", INTAKES, [intake_row(ma_tre=child_row["ma"], ma_dot=code)], 2, "ma_dot")
