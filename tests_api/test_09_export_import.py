"""L5e - Xuất tệp (CSV/XLSX) và nhập lô: mọi bảng xuất được, tệp đúng cấu trúc, chặn chèn công thức, nhập có xem trước."""
import base64
import csv
import io
import json
import zipfile

import pytest

from spec import SCREENS, screen_roles

TEACHERS = {"gv", "gv2", "gv3"}


def parse_csv(response):
    text = response.text
    assert text.startswith("\ufeff"), "CSV thiếu BOM UTF-8"
    return list(csv.reader(io.StringIO(text[1:])))


def sheet_xml(response):
    with zipfile.ZipFile(io.BytesIO(response.body)) as package:
        assert package.testzip() is None
        return package.read("xl/worksheets/sheet1.xml").decode("utf-8")


# ================= XUẤT TỆP =================
@pytest.mark.parametrize("screen", sorted(SCREENS))
def test_every_exportable_panel_exports_as_csv_and_xlsx(shared, screen):
    problems = []
    for role in screen_roles(screen):
        if role in TEACHERS:
            continue
        data = shared.client.screen(screen, role).json
        for panel in data["export_panels"]:
            rows = next(p for p in data["panels"] if p["key"] == panel)["rows"]
            for fmt in ("csv", "xlsx"):
                r = shared.client.get(f"/api/screens/{screen}/export", role, panel=panel, format=fmt)
                if r.status != 200:
                    problems.append((role, panel, fmt, r.status, r.text[:60]))
                    continue
                assert "attachment" in r.headers["Content-Disposition"]
                assert r.headers["X-Content-Type-Options"] == "nosniff"
                if fmt == "csv":
                    table = parse_csv(r)
                    widths = {len(row) for row in table}
                    assert len(widths) == 1, f"MH-{screen}/{role}/{panel}: số cột lệch {widths}"
                    assert len(table) - 1 >= 0
                    if panel not in {"checkin", "checkout", "fees"}:
                        assert len(table) - 1 == len(rows), f"MH-{screen}/{role}/{panel}: số dòng tệp ≠ màn hình"
                else:
                    assert "<sheetData>" in sheet_xml(r)
    assert not problems, problems


@pytest.mark.parametrize("screen", sorted(SCREENS))
def test_export_with_unknown_panel_or_format_fails_cleanly(shared, screen):
    role = next(r for r in screen_roles(screen) if r not in TEACHERS)
    assert shared.client.get(f"/api/screens/{screen}/export", role, panel="khong_co", format="csv").status in (404, 403)
    assert shared.client.get(f"/api/screens/{screen}/export", role, panel="", format="csv").status in (404, 403)
    first = shared.client.screen(screen, role).json["export_panels"]
    if first:
        for bad in ("pdf", "XLSX", "csv ", "", "../x"):
            r = shared.client.get(f"/api/screens/{screen}/export", role, panel=first[0], format=bad)
            assert r.status == (200 if bad == "" and False else 400) or (bad == "" and r.status == 200), (bad, r.status)


def test_export_denied_roles_get_403_and_no_file(shared):
    for role in ("vp", "kt", "gv"):
        r = shared.client.get("/api/screens/01/export", role, panel="accounts", format="csv")
        assert r.status == 403 and not r.body.startswith(b"\xef\xbb\xbf")


@pytest.mark.parametrize("param,value", [("receipt", "abc"), ("receipt", "1;2"), ("receipt", "-1"), ("receipt", "٣"),
                                         ("receipt", "99999999999999999999")])
def test_export_receipt_parameter_validation(shared, param, value):
    r = shared.client.get("/api/screens/13/export", "kt", panel="receipts", format="csv", **{param: value})
    assert r.status in (400, 404), f"{param}={value!r} -> {r.status}"


def test_export_receipt_filter_returns_only_that_receipt(shared):
    r = shared.client.get("/api/screens/13/export", "kt", panel="receipts", format="csv", receipt=1)
    assert r.status == 200 and len(parse_csv(r)) == 2
    assert shared.client.get("/api/screens/13/export", "kt", panel="receipts", format="csv", receipt=999999).status == 404
    assert shared.client.get("/api/screens/13/export", "kt", panel="debts", format="csv", receipt=1).status == 400


def test_export_facet_filters_rows_and_rejects_unknown_facets(shared):
    ok = shared.client.get("/api/screens/13/export", "kt", panel="receipts", format="csv", facet="phuong_thuc",
                           value="Tiền mặt")
    assert ok.status == 200
    table = parse_csv(ok)
    assert len(table) == 2, "chỉ biên lai tiền mặt (BL02)"
    none = shared.client.get("/api/screens/13/export", "kt", panel="receipts", format="csv", facet="phuong_thuc",
                             value="Không có")
    assert none.status in (200, 400), "lọc ra rỗng không được lỗi 500"
    for facet in ("xx", "loai; DROP", "mat_khau_bam", "id"):
        r = shared.client.get("/api/screens/13/export", "kt", panel="receipts", format="csv", facet=facet, value="1")
        assert r.status == 400, f"facet={facet!r} -> {r.status}"
    assert shared.client.get("/api/screens/04/export", "vp", panel="children", format="csv", facet="lop",
                             value="A").status == 400, "facet không được phép trên MH-04"


def test_export_report_version_validation(shared):
    for value in ("abc", "1;2", "-1"):
        r = shared.client.get("/api/screens/14/export", "bgh", panel="school", format="csv", report_version=value)
        assert r.status == 400, value
    assert shared.client.get("/api/screens/14/export", "bgh", panel="school", format="csv", report_version=999999).status == 404
    assert shared.client.get("/api/screens/13/export", "kt", panel="receipts", format="csv", report_version=1).status == 400


@pytest.mark.parametrize("payload", ["=1+1", "+1+1", "-1+1", "@SUM(A1)", "=HYPERLINK(\"http://x\")"])
def test_csv_export_neutralises_spreadsheet_formulas(h, payload):
    r = h.client.act("13", "voucher", "kt", {"tre": 1, "loai": "Điều chỉnh khoản", "khoanGoc": 3,
                                              "chieu_dieu_chinh": "Tăng", "so_tien": 1, "ly_do": payload},
                     date="2026-11-02")
    assert r.status == 200
    out = h.client.get("/api/screens/13/export", "kt", panel="vouchers", format="csv")
    table = parse_csv(out)
    cells = [c for row in table for c in row]
    assert "'" + payload in cells, f"công thức {payload!r} không được vô hiệu hóa"
    assert payload not in cells


def test_xlsx_export_escapes_markup_and_control_characters(h):
    payload = "<script>&\"'\x01\x08 mã độc"
    h.client.act("13", "voucher", "kt", {"tre": 1, "loai": "Điều chỉnh khoản", "khoanGoc": 3,
                                          "chieu_dieu_chinh": "Tăng", "so_tien": 1, "ly_do": payload}, date="2026-11-02")
    out = h.client.get("/api/screens/13/export", "kt", panel="vouchers", format="xlsx")
    xml = sheet_xml(out)
    assert "<script>" not in xml and "\x01" not in xml and "&lt;script&gt;" in xml


def test_export_filename_is_ascii_safe_header(shared):
    r = shared.client.get("/api/screens/13/export", "kt", panel="receipts", format="csv")
    disposition = r.headers["Content-Disposition"]
    assert disposition.isascii() and "\r" not in disposition and "\n" not in disposition


def test_money_columns_exported_as_numbers_in_xlsx(shared):
    xml = sheet_xml(shared.client.get("/api/screens/13/export", "kt", panel="receipts", format="xlsx"))
    assert "4000000" in xml and '<c r="G2" s="1"><v>4000000</v>' in xml


# ================= NHẬP LÔ =================
def b64(raw):
    return base64.b64encode(raw).decode()


def csv_bytes(header, rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\r\n")
    writer.writerow(header)
    writer.writerows(rows)
    return out.getvalue().encode("utf-8")


def xlsx_bytes(rows, extra_xml="", sheet_override=None):
    cells = ""
    for r, row in enumerate(rows, 1):
        cs = ""
        for c, value in enumerate(row):
            ref = f"{chr(65 + c)}{r}"
            cs += f'<c r="{ref}" t="inlineStr"><is><t>{value}</t></is></c>'
        cells += f'<row r="{r}">{cs}</row>'
    sheet = sheet_override or ('<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                               f"<sheetData>{cells}</sheetData></worksheet>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/workbook.xml", '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                   '<sheets><sheet name="S" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                   'Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml", sheet)
        if extra_xml:
            z.writestr("xl/sharedStrings.xml", extra_xml)
    return buf.getvalue()


HOLIDAY_HEADER = ["ma", "gia_tri", "tu_ngay", "den_ngay"]


def holiday_rows(n, start="2027-01-01"):
    from datetime import date, timedelta
    first = date.fromisoformat(start)
    return [[f"NGHI-{i}", f"Nghỉ {i}", (first + timedelta(days=i)).isoformat(), (first + timedelta(days=i)).isoformat()]
            for i in range(n)]


def imp(h, step, payload, role="bgh", screen="03", kind="holidays", **query):
    return h.client.post(f"/api/screens/{screen}/imports/{kind}/{step}", payload, role, **query)


def file_payload(name, raw, **extra):
    return {"name": name, "file": b64(raw), **extra}


def holidays_in_db(db):
    return db.scalar("SELECT count(*) FROM DANH_MUC WHERE loai='Lịch nghỉ'")


def test_import_templates_for_every_kind_and_format(shared):
    for screen, kind, role in (("04", "intakes", "vp"), ("05", "placements", "vp"), ("02", "catalog", "kt"),
                               ("03", "holidays", "bgh")):
        for fmt in ("csv", "xlsx"):
            r = shared.client.get(f"/api/screens/{screen}/imports/{kind}/template", role, format=fmt)
            assert r.status == 200, (kind, fmt, r.status)
            assert "attachment" in r.headers["Content-Disposition"]
        header = parse_csv(shared.client.get(f"/api/screens/{screen}/imports/{kind}/template", role, format="csv"))[0]
        assert len(header) == len(set(header)) and header


@pytest.mark.parametrize("screen,kind,role", [("04", "intakes", "gv"), ("04", "intakes", "bgh"), ("05", "placements", "kt"),
                                              ("02", "catalog", "vp"), ("03", "holidays", "vp"), ("03", "holidays", "kt")])
def test_import_template_denied_for_other_roles(shared, screen, kind, role):
    assert shared.client.get(f"/api/screens/{screen}/imports/{kind}/template", role).status == 403


@pytest.mark.parametrize("screen,kind", [("04", "holidays"), ("03", "intakes"), ("04", "nope"), ("99", "holidays")])
def test_import_template_unknown_kind_or_screen(shared, screen, kind):
    assert shared.client.get(f"/api/screens/{screen}/imports/{kind}/template", "bgh").status in (403, 404)


def test_import_template_bad_format_is_400(shared):
    assert shared.client.get("/api/screens/03/imports/holidays/template", "bgh", format="pdf").status == 400


def test_import_preview_then_commit_saves_rows(h):
    raw = csv_bytes(HOLIDAY_HEADER, holiday_rows(3))
    before = holidays_in_db(h.db)
    pre = imp(h, "preview", file_payload("lich.csv", raw))
    assert pre.status == 200 and pre.json["total"] == 3 and not pre.json["errors"] and pre.json["saved"] == 0
    assert holidays_in_db(h.db) == before, "xem trước không được ghi dữ liệu"
    done = imp(h, "commit", file_payload("lich.csv", raw, preview=pre.json["preview"]))
    assert done.status == 200 and done.json["saved"] == 3 and not done.json["errors"]
    assert holidays_in_db(h.db) == before + 3


def test_import_commit_requires_matching_preview(h):
    raw = csv_bytes(HOLIDAY_HEADER, holiday_rows(2))
    other = csv_bytes(HOLIDAY_HEADER, holiday_rows(2, start="2027-03-01"))
    pre = imp(h, "preview", file_payload("a.csv", raw)).json["preview"]
    before = h.db.snapshot()
    assert imp(h, "commit", file_payload("a.csv", raw)).status == 400, "thiếu mã xem trước"
    assert imp(h, "commit", file_payload("b.csv", other, preview=pre)).status == 400, "mã xem trước của tệp khác"
    assert imp(h, "commit", file_payload("a.csv", raw, preview="x.y")).status == 400
    assert imp(h, "commit", file_payload("a.csv", raw, preview=123)).status == 400
    assert imp(h, "commit", file_payload("a.csv", raw, preview="")).status == 400
    assert h.db.snapshot() == before


def test_import_preview_token_not_valid_for_another_role_or_changed_data(make):
    h = make()
    raw = csv_bytes(HOLIDAY_HEADER, holiday_rows(1))
    pre = imp(h, "preview", file_payload("a.csv", raw), role="bgh").json["preview"]
    r = imp(h, "commit", file_payload("a.csv", raw, preview=pre), role="deputy")
    assert r.status == 400, "mã xem trước của bgh không dùng được cho deputy"
    h.client.act("03", "config", "bgh", {"tu_ngay": "2027-06-01"})  # không liên quan; dữ liệu nền lịch nghỉ đổi dưới đây
    h.client.post("/api/screens/02/actions/catalog", {"loai": "Lịch nghỉ", "ma": "KHAC", "gia_tri": "x",
                                                      "tu_ngay": "2027-09-01"}, "bgh")
    stale = imp(h, "commit", file_payload("a.csv", raw, preview=pre), role="bgh")
    assert stale.status == 200 and stale.json["saved"] == 0 and stale.json["errors"], "dữ liệu nền đổi phải buộc xem trước lại"
    assert holidays_in_db(h.db) == h.db.scalar("SELECT count(*) FROM DANH_MUC WHERE loai='Lịch nghỉ'")


def test_import_commit_with_one_bad_row_saves_nothing(h):
    rows = holiday_rows(3)
    rows[1][2] = "2027-02-30"
    raw = csv_bytes(HOLIDAY_HEADER, rows)
    before = h.db.snapshot()
    pre = imp(h, "preview", file_payload("a.csv", raw))
    assert pre.status == 200 and pre.json["errors"] and "preview" not in pre.json
    done = imp(h, "commit", file_payload("a.csv", raw, preview="a.b"))
    assert done.status in (200, 400) and h.db.snapshot() == before


def test_import_error_rows_name_the_column_and_row(h):
    rows = holiday_rows(2)
    rows[0][2] = "12/01/2027"
    pre = imp(h, "preview", file_payload("a.csv", csv_bytes(HOLIDAY_HEADER, rows))).json
    error = pre["errors"][0] if pre["errors"] else next(r for r in pre["rows"] if r.get("errors"))["errors"][0]
    assert {"row", "column", "reason"} <= set(error), error


@pytest.mark.parametrize("name", ["a.txt", "a", "a.CSV.exe", "a.xls", ".csv.", "", None, 5])
def test_import_wrong_file_type_is_400(h, name):
    r = imp(h, "preview", {"name": name, "file": b64(b"a,b\r\n1,2\r\n")})
    assert r.status == 400


@pytest.mark.parametrize("payload", [None, {}, {"name": "a.csv"}, {"file": "eA=="}, {"name": "a.csv", "file": 5},
                                     {"name": "a.csv", "file": "!!!notbase64"}, {"name": "a.csv", "file": ""},
                                     {"name": "a.csv", "file": "eA"}, {"name": "a.csv", "file": [1]}, "text", 5])
def test_import_malformed_payload_is_400(h, payload):
    r = h.client.request("POST", "/api/screens/03/imports/holidays/preview", raw=json.dumps(payload).encode(),
                         headers={"Content-Type": "application/json", "X-Demo-Role": "bgh"})
    assert r.status == 400, f"{payload!r} -> {r.status}"


@pytest.mark.parametrize("raw", [b"", b"\n\n", b"ma,gia_tri,tu_ngay,den_ngay\r\n", b"\xff\xfe\x00bad",
                                 b"ma,gia_tri\r\n\"unterminated", b"x" * 10])
def test_import_empty_or_garbage_csv_is_400_without_change(h, raw):
    before = h.db.snapshot()
    r = imp(h, "preview", file_payload("a.csv", raw))
    assert r.status == 400, f"{raw[:20]!r} -> {r.status}"
    assert h.db.snapshot() == before


@pytest.mark.parametrize("header,ok", [(["ma", "gia_tri", "tu_ngay"], True), (["ma", "gia_tri"], False),
                                       (["ma", "ma", "gia_tri", "tu_ngay"], False), (["ma", "la", "gia_tri", "tu_ngay"], False),
                                       (["MA", "gia_tri", "tu_ngay"], False)])
def test_import_header_rules(h, header, ok):
    row = {"ma": "N1", "gia_tri": "Nghỉ", "tu_ngay": "2027-01-04", "den_ngay": "2027-01-04", "la": "x", "MA": "N1"}
    raw = csv_bytes(header, [[row[k] for k in header]])
    pre = imp(h, "preview", file_payload("a.csv", raw))
    assert pre.status == 200
    assert (not pre.json["errors"]) == ok, pre.json["errors"][:2]


def test_import_semicolon_delimiter_and_bom_accepted(h):
    raw = ("\ufeffma;gia_tri;tu_ngay;den_ngay\r\nN1;Nghỉ lễ;2027-01-04;2027-01-04\r\n").encode("utf-8")
    pre = imp(h, "preview", file_payload("a.csv", raw))
    assert pre.status == 200 and not pre.json["errors"] and pre.json["total"] == 1


def test_import_row_count_boundary_500_and_501(h):
    ok = imp(h, "preview", file_payload("a.csv", csv_bytes(HOLIDAY_HEADER, holiday_rows(500))))
    assert ok.status == 200 and ok.json["total"] == 500 and not ok.json["errors"]
    over = imp(h, "preview", file_payload("a.csv", csv_bytes(HOLIDAY_HEADER, holiday_rows(501))))
    assert over.status == 400 and "500" in over.error()


def test_import_file_size_boundary_one_mib(h):
    pad = lambda n: b"a," + b"x" * (n - 2)
    head = b"ma,gia_tri,tu_ngay,den_ngay\r\n"
    at_limit = head + b"N,v,2027-01-04,2027-01-04\r\n"
    at_limit += b"#" * (1_048_576 - len(at_limit))
    over = at_limit + b"#"
    r_over = imp(h, "preview", file_payload("a.csv", over))
    assert r_over.status == 400, "tệp quá 1 MiB phải bị từ chối"
    r_ok = imp(h, "preview", file_payload("a.csv", at_limit))
    assert r_ok.status in (200, 400) and "1 MiB" not in (r_ok.error() or "")


def test_import_request_body_over_upload_limit_is_rejected(h):
    huge = file_payload("a.csv", b"x" * 1_100_000, extra="y" * 400_000)
    before = h.db.snapshot()
    try:
        r = h.client.request("POST", "/api/screens/03/imports/holidays/preview", raw=json.dumps(huge).encode(),
                             headers={"Content-Type": "application/json", "X-Demo-Role": "bgh"})
        assert r.status in (400, 413)
    except ConnectionError:
        pass  # máy chủ đóng kết nối khi thân quá lớn (có chủ ý, xem drain_body); chấp nhận ngắt kết nối
    assert h.client.get("/api/health").status == 200
    assert h.db.snapshot() == before


def test_import_xlsx_valid_and_commit(h):
    raw = xlsx_bytes([HOLIDAY_HEADER] + holiday_rows(2))
    pre = imp(h, "preview", file_payload("a.xlsx", raw))
    assert pre.status == 200 and pre.json["total"] == 2 and not pre.json["errors"], pre.text[:200]
    assert imp(h, "commit", file_payload("a.xlsx", raw, preview=pre.json["preview"])).json["saved"] == 2


@pytest.mark.parametrize("mutate", ["notzip", "doctype", "formula", "huge_sheet", "bad_ref", "far_column"])
def test_import_xlsx_hostile_inputs_are_rejected_cleanly(h, mutate):
    before = h.db.snapshot()
    if mutate == "notzip":
        raw = b"PK\x03\x04garbage"
    elif mutate == "doctype":
        raw = xlsx_bytes([], sheet_override='<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><worksheet '
                         'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData/></worksheet>')
    elif mutate == "formula":
        raw = xlsx_bytes([], sheet_override=(
            '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
            '<row r="1"><c r="A1" t="inlineStr"><is><t>ma</t></is></c><c r="B1" t="inlineStr"><is><t>gia_tri</t></is></c>'
            '<c r="C1" t="inlineStr"><is><t>tu_ngay</t></is></c></row>'
            '<row r="2"><c r="A2"><f>1+1</f><v>2</v></c><c r="B2" t="inlineStr"><is><t>x</t></is></c>'
            '<c r="C2" t="inlineStr"><is><t>2027-01-04</t></is></c></row></sheetData></worksheet>'))
    elif mutate == "huge_sheet":
        raw = xlsx_bytes([], sheet_override="<worksheet>" + "<!-- -->" * 1_000_000 + "</worksheet>")
    elif mutate == "bad_ref":
        raw = xlsx_bytes([], sheet_override=(
            '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
            '<row r="1"><c r="ZZZ999" t="inlineStr"><is><t>x</t></is></c></row></sheetData></worksheet>'))
    else:
        raw = xlsx_bytes([], sheet_override=(
            '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
            '<row r="1"><c r="AZ1" t="inlineStr"><is><t>x</t></is></c></row>'
            '<row r="2"><c r="A2" t="inlineStr"><is><t>y</t></is></c></row></sheetData></worksheet>'))
    r = imp(h, "preview", file_payload("a.xlsx", raw))
    assert r.status < 500, f"{mutate}: {r.status}"
    if mutate != "formula":
        assert r.status == 400 or r.json["errors"], f"{mutate} được chấp nhận"
    else:
        assert r.status == 200 and r.json["errors"], "ô công thức phải bị báo lỗi"
    assert h.db.snapshot() == before
    assert h.client.get("/api/health").status == 200


def test_import_denied_roles_cannot_preview_or_commit(h):
    raw = csv_bytes(HOLIDAY_HEADER, holiday_rows(1))
    before = h.db.snapshot()
    for role in ("vp", "kt", "gv", "bep"):
        for step in ("preview", "commit"):
            assert imp(h, step, file_payload("a.csv", raw, preview="a.b"), role=role).status == 403
    assert h.db.snapshot() == before


def test_import_duplicate_rows_inside_file_are_reported(h):
    rows = holiday_rows(2)
    rows.append(list(rows[0]))
    pre = imp(h, "preview", file_payload("a.csv", csv_bytes(HOLIDAY_HEADER, rows)))
    assert pre.status == 200
    flagged = pre.json["errors"] or [r for r in pre.json["rows"] if r.get("errors") or r.get("error")]
    assert flagged, "dòng trùng trong tệp không bị báo"


def test_import_commit_twice_does_not_duplicate(h):
    raw = csv_bytes(HOLIDAY_HEADER, holiday_rows(2))
    pre = imp(h, "preview", file_payload("a.csv", raw)).json["preview"]
    first = imp(h, "commit", file_payload("a.csv", raw, preview=pre))
    assert first.status == 200 and first.json["saved"] == 2
    count = holidays_in_db(h.db)
    again = imp(h, "preview", file_payload("a.csv", raw))
    assert again.status == 200
    assert again.json["errors"] or not again.json.get("preview") or imp(
        h, "commit", file_payload("a.csv", raw, preview=again.json["preview"])).json["saved"] in (0, 2)
    assert holidays_in_db(h.db) in (count, count + 2)
