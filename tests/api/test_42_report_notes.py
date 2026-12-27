"""L34: ghi chú theo dòng số liệu và tệp đính kèm của báo cáo (UC-10 bước 3 đến 5, YC-BC-01, QT-BC-01, 03, 04)."""
import base64
import dataclasses
import io
import sqlite3
import zipfile
from contextlib import closing

import pytest

from cases import APPROVE, WED, arrive, bill, child, children_of, lock, receive, report
from harness import ROLES
from test_31_cross import TAKE_OVER, old_teacher_draft, successor  # noqa: F401 (successor là fixture)

MB = 1_048_576
REVISE = "Yêu cầu bổ sung"
PDF, PNG, JPG = b"%PDF-1.4\n", b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff\xe0"
MISSING = "Không tìm thấy tệp trong phạm vi đang xem."


def office(part, content_types="[Content_Types].xml"):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as package:
        package.writestr(content_types, "<Types/>")
        package.writestr(part, "<x/>")
    return data.getvalue()


DOCX, XLSX = office("word/document.xml"), office("xl/workbook.xml")


def attach(name="minh-chung.pdf", content=PDF):
    return {"ten": name, "noi_dung": base64.b64encode(content).decode()}


def note(line, text="Đã rà lại"):
    return {"dong": line, "ghi_chu": text}


def edit(api, key, role="vp", **body):
    return api.ok(role, "14", "report_edit", {"id": key, **body})["id"]


def files(api, key):
    return api.rows("SELECT * FROM TEP_BAO_CAO WHERE phien=? ORDER BY id", key)


def notes(api, key):
    return {row["ma_dong"]: row for row in api.rows("SELECT * FROM GHI_CHU_DONG_BAO_CAO WHERE phien=?", key)}


def download(api, role, file_id, token=None):
    return api.http("GET", f"/api/screens/14/files/{file_id}", headers=api.headers(role, token))


def lines(api, role, key):
    return {row["ma_dong"]: row for row in api.panel(role, "14", "report_lines") if row["phien"] == key}


def with_file(api, role="vp", step=0, **changes):
    """Báo cáo có đúng một tệp. Trả về (phiên, mã tệp)."""
    key = report(api, role, dinh_kem=[attach()], **changes)
    if step > 0:
        api.ok(role, "14", "report_send", {"id": key})
    if step > 1:
        api.ok("bgh", "14", "report_decide", {"id": key, "quyet_dinh": APPROVE})
    return key, files(api, key)[0]["id"]


def absent_day(api, code="A"):
    """Một ngày đã khóa: trẻ đầu tiên có mặt, các trẻ còn lại vắng."""
    children = children_of(api, code, WED)
    arrive(api, children[0])
    lock(api, code)
    return children


# ---------------------------------------------------------------- lưu và đọc lại
def test_nhap_luu_va_mo_lai_du_ghi_chu_va_tep(api):
    """UC-10 bước 3: ghi chú chung, ghi chú từng dòng và tệp cùng lưu ở bản nháp, mở lại thấy đủ."""
    key = report(api, ghi_chu="Chung", ghi_chu_dong=[note("A", "Tăng một trẻ"), note("B")], dinh_kem=[attach("Biên bản.pdf")])
    shown = {row["ma_dong"]: row for row in api.panel("vp", "14", "report_notes") if row["phien"] == key}
    assert {code: row["ghi_chu"] for code, row in shown.items()} == {"A": "Tăng một trẻ", "B": "Đã rà lại"}
    assert shown["A"]["ten_dong"] == "Lớp A" and shown["A"]["gia_tri"] == len(children_of(api, "A", "2026-10-31"))
    row, = [r for r in api.panel("vp", "14", "report_files") if r["phien"] == key]
    assert (row["ten"], row["kich_thuoc"], row["luc_tai"]) == ("Biên bản.pdf", len(PDF), "2026-10-12 16:15")
    assert "noi_dung" not in row
    reply = download(api, "vp", row["id"])
    assert (reply.status, reply.raw) == (200, PDF)


def test_khong_ghi_chu_khong_tep_van_lap_duoc(api):
    key = report(api)
    assert notes(api, key) == {} and files(api, key) == []


def test_sua_nhap_thay_ghi_chu_va_giu_tep(api):
    """Ghi chú dòng thay cả danh sách như ghi chú chung; tệp chỉ mất khi được chọn bỏ."""
    key, file_id = with_file(api, ghi_chu_dong=[note("A"), note("B")])
    assert edit(api, key, ghi_chu_dong=[note("B", "Mới"), note("C")]) == key
    assert {code: row["ghi_chu"] for code, row in notes(api, key).items()} == {"B": "Mới", "C": "Đã rà lại"}
    assert [row["id"] for row in files(api, key)] == [file_id]
    edit(api, key, dinh_kem=[attach("hai.pdf")])
    assert notes(api, key) == {} and [row["ten"] for row in files(api, key)] == ["minh-chung.pdf", "hai.pdf"]
    edit(api, key, bo_dinh_kem=[{"id": file_id}])
    assert [row["ten"] for row in files(api, key)] == ["hai.pdf"]
    assert download(api, "vp", file_id).status == 404


def test_bo_tep_roi_them_lai_cung_ten_trong_mot_lan_luu(api):
    key, old = with_file(api)
    edit(api, key, bo_dinh_kem=[{"id": old}], dinh_kem=[attach(content=PDF + b"moi")])
    row, = files(api, key)
    assert bytes(row["noi_dung"]) == PDF + b"moi"


# ---------------------------------------------------------------- dòng số liệu
def test_dong_si_so_cong_lai_bang_so_lieu(api):
    key = report(api)
    assert sum(row["gia_tri"] for row in lines(api, "vp", key).values()) == sum(
        len(children_of(api, code, "2026-10-31")) for code in ("A", "B", "C"))
    assert {row["don_vi"] for row in lines(api, "vp", key).values()} == {"Sĩ số"}


def test_dong_chuyen_can_theo_tre_va_ngay_vang(api):
    """Ví dụ của đặc tả: vì sao một trẻ vắng nhiều."""
    key = report(api, "gv")
    before = {code: row["gia_tri"] for code, row in lines(api, "gv", key).items()}
    children = absent_day(api)
    codes = {api.get("TRE", child)["ma"]: int(child != children[0]) for child in children}
    after = {code: row["gia_tri"] for code, row in lines(api, "gv", key).items()}
    assert after == {code: before.get(code, 0) + added for code, added in codes.items()}
    absent = max(after, key=after.get)
    edit(api, key, "gv", ghi_chu_dong=[note(absent, "Sốt, gia đình báo miệng")])
    api.ok("gv", "14", "report_send", {"id": key})
    row, = [r for r in api.panel("bgh", "14", "report_notes") if r["phien"] == key]
    assert (row["ma_dong"], row["gia_tri"], row["don_vi"], row["ghi_chu"]) == (
        absent, after[absent], "Số ngày vắng", "Sốt, gia đình báo miệng")


def test_ngay_chua_khoa_khong_vao_dong_chuyen_can(api):
    key = report(api, "gv")
    before = lines(api, "gv", key)
    arrive(api, children_of(api, "A", WED)[0])
    api.app.capture_handover(WED, "08:30")
    assert api.count("CHUYEN_CAN_NGAY", "ngay_hoc=?", WED) and lines(api, "gv", key) == before


def test_dong_thu_la_khoan_con_no(api):
    """Ví dụ của đặc tả: vì sao một khoản còn nợ. Khoản đã thu đủ không còn là dòng cần ghi chú."""
    tre = child(api)
    published = bill(api, tre, step=3)
    owed = {f"KHOAN-{row['id']}": row["con_no"] for row in api.rows(
        """SELECT k.id,h.con_no FROM KHOAN_PHAI_THU k JOIN KHOAN_HIEU_LUC h ON h.id=k.id JOIN BANG_PHAI_THU b ON b.id=k.bang
           WHERE b.luc_phat_hanh IS NOT NULL AND k.loai<>'Miễn giảm' AND h.con_no>0
             AND substr(b.luc_phat_hanh,1,10)<='2026-10-31'""")}
    assert owed and api.count("BANG_PHAI_THU", "id=? AND luc_phat_hanh IS NOT NULL", published)
    key = report(api, "kt")
    assert {code: row["gia_tri"] for code, row in lines(api, "kt", key).items()} == owed
    own = {f"KHOAN-{row['id']}" for row in api.rows("SELECT id FROM KHOAN_PHAI_THU WHERE bang=?", published)} & owed.keys()
    code = min(own)
    edit(api, key, "kt", ghi_chu_dong=[note(code, "Hẹn nộp ngày 20")])
    assert notes(api, key)[code]["gia_tri"] == owed[code]
    receive(api, tre, sum(owed[line] for line in own))
    assert lines(api, "kt", key).keys() == owed.keys() - own
    api.ok("kt", "14", "report_send", {"id": key})
    assert (notes(api, key)[code]["gia_tri"], notes(api, key)[code]["ghi_chu"]) == (None, "Hẹn nộp ngày 20")


def test_dong_thu_theo_lop(api):
    """Báo cáo thu của một lớp chỉ có khoản nợ của trẻ lớp đó; bảng chưa phát hành chưa phải khoản nợ."""
    bill(api, child(api, "A"), step=3)
    bill(api, child(api, "B"), step=2)
    counts = {code: len(lines(api, "kt", report(api, "kt", pham_vi=code))) for code in ("A", "B")}
    assert counts["A"] > 0 and counts["B"] == 0


def test_dong_ngoai_pham_vi_hoac_khong_co_bi_tu_choi(api):
    """Giáo viên lớp A không ghi chú được cho trẻ lớp khác; mã bịa cũng bị từ chối."""
    absent_day(api)
    other = api.get("TRE", children_of(api, "B", api.day)[0])["ma"]
    key = report(api, "gv")
    for code in (other, "KHONG-CO", "A", "' OR 1=1 --"):
        api.refused(409, "gv", "14", "report_edit", {"id": key, "ghi_chu_dong": [note(code)]}, field="ghi_chu_dong")
    body = {"loai": "SS", "hinh_thuc": "Định kỳ", "ky": "2026-10", "pham_vi": "A"}
    api.refused(409, "vp", "14", "report", {**body, "ghi_chu_dong": [note("B")]}, field="ghi_chu_dong")
    assert api.do("vp", "14", "report", {**body, "ghi_chu_dong": [note("A")]}).status == 200


def test_mot_dong_chi_ghi_chu_mot_lan(api):
    key = report(api)
    api.refused(400, "vp", "14", "report_edit", {"id": key, "ghi_chu_dong": [note("A"), note("A", "Khác")]},
                field="ghi_chu_dong")


@pytest.mark.parametrize("row", [{"dong": "A"}, {"ghi_chu": "x"}, {"dong": "A", "ghi_chu": " "}, {"dong": "", "ghi_chu": "x"},
                                 {"dong": "A", "ghi_chu": "a" * 2001}, {"dong": 1, "ghi_chu": "x"}])
def test_dong_ghi_chu_thieu_hoac_sai(api, row):
    key = report(api)
    api.refused(400, "vp", "14", "report_edit", {"id": key, "ghi_chu_dong": [note("B"), row]}, field="ghi_chu_dong",
                text="dòng 2:")


def test_ghi_chu_dong_dai_2000_ky_tu(api):
    key = report(api, ghi_chu_dong=[note("A", "ệ" * 2000)])
    assert notes(api, key)["A"]["ghi_chu"] == "ệ" * 2000


@pytest.mark.parametrize("count, status", [(100, 200), (101, 400)])
def test_so_dong_ghi_chu_toi_da(api, count, status):
    """Gửi 100 dòng được nhận, 101 dòng bị từ chối. Dựng nền 101 dòng đã ghi chú."""
    key = report(api)
    for number in range(101):
        code = f"KHOAN-T{number}"
        api.insert("GHI_CHU_DONG_BAO_CAO", phien=key, ma_dong=code, ten_dong=code, don_vi="Sĩ số", ghi_chu="x")
    reply = api.do("vp", "14", "report_edit", {"id": key, "ghi_chu_dong": [note(f"KHOAN-T{n}") for n in range(count)]})
    assert reply.status == status, reply
    assert len(notes(api, key)) == (count if status == 200 else 101)


def test_dong_khong_con_khop_giu_ghi_chu_va_bo_trong_gia_tri(api):
    """Dòng đã ghi chú mà số liệu đổi trước khi gửi: ghi chú còn, giá trị để trống, vẫn lưu và gửi được."""
    key = report(api, ghi_chu_dong=[note("A")])
    api.execute("""UPDATE GHI_CHU_DONG_BAO_CAO SET ma_dong='LOP-CU',ten_dong='Lớp cũ' WHERE phien=?""", key)
    edit(api, key, ghi_chu_dong=[note("LOP-CU", "Lớp đã đóng")])
    api.ok("vp", "14", "report_send", {"id": key})
    row = notes(api, key)["LOP-CU"]
    assert (row["ten_dong"], row["gia_tri"], row["ghi_chu"]) == ("Lớp cũ", None, "Lớp đã đóng")


def test_gia_tri_dong_chup_lai_luc_gui(api):
    """QT-BC-04: ghi chú mang giá trị tại lúc gửi, không phải lúc lưu nháp."""
    key = report(api, ghi_chu_dong=[note("A")])
    before = notes(api, key)["A"]["gia_tri"]
    api.execute("""UPDATE LICH_SU_XEP_LOP SET den_ngay='2026-10-20' WHERE id=(SELECT x.id FROM LICH_SU_XEP_LOP x
        JOIN LOP l ON l.id=x.lop WHERE l.ma='A' AND x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt' AND x.den_ngay IS NULL LIMIT 1)""")
    api.ok("vp", "14", "report_send", {"id": key})
    assert notes(api, key)["A"]["gia_tri"] == before - 1


def test_ghi_chu_va_tep_khong_doi_so_lieu(api):
    """Cùng một kỳ: có hay không có ghi chú, tệp thì giá trị và nguồn chụp giống nhau, không bị báo Cần cập nhật."""
    extra = {"hinh_thuc": "Đột xuất", "su_viec": "x"}
    plain = report(api, step=1, ma_su_viec="S1", **extra)
    full = report(api, step=1, ma_su_viec="S2", ghi_chu_dong=[note("A")], dinh_kem=[attach()], **extra)
    taken = [api.rows("""SELECT a.gia_tri,n.loai_nguon,n.khoa_nguon,n.phien_nguon FROM ANH_CHUP a
                         JOIN NGUON_ANH_CHUP n ON n.dong=a.id WHERE a.phien=? ORDER BY n.id""", key) for key in (plain, full)]
    assert taken[0] == taken[1] and taken[0]
    api.ok("bgh", "14", "report_decide", {"id": full, "quyet_dinh": APPROVE})
    assert api.get("PHIEN_BAN_BAO_CAO", full)["trang_thai"] == APPROVE


# ---------------------------------------------------------------- tệp: loại, tên, kích thước, số lượng
@pytest.mark.parametrize("name, content, mime", [
    ("a.pdf", PDF, "application/pdf"), ("a.PDF", PDF, "application/pdf"), ("a.png", PNG, "image/png"),
    ("a.jpg", JPG, "image/jpeg"), ("a.jpeg", JPG, "image/jpeg"),
    ("a.docx", DOCX, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    ("a.xlsx", XLSX, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    ("báo cáo.cũ.v2.pdf", PDF, "application/pdf"), ("a" * 116 + ".pdf", PDF, "application/pdf")])
def test_tep_hop_le_tai_ve_nguyen_ven(api, name, content, mime):
    key = report(api, dinh_kem=[attach(name, content)])
    row, = files(api, key)
    reply = download(api, "vp", row["id"])
    assert (reply.status, reply.raw, reply.headers["Content-Type"]) == (200, content, mime)
    assert reply.headers["Content-Disposition"].startswith("attachment; filename*=UTF-8''")
    assert reply.headers["X-Content-Type-Options"] == "nosniff" and reply.headers["Cache-Control"] == "no-store"
    assert row["ten"] == name


@pytest.mark.parametrize("name, content", [
    ("a.exe", b"MZ"), ("a.html", b"<script>"), ("a.svg", b"<svg/>"), ("a.txt", b"abc"), ("a.zip", DOCX), ("a.docm", DOCX),
    ("pdf", PDF), (".pdf", PDF), ("..pdf", PDF), ("a.pdf.exe", PDF), ("a.", PDF), ("a.pdf.", PDF),
    ("a.pdf", b"MZ\x90"), ("a.pdf", b" %PDF-1.4"), ("a.pdf", b"%PDF"), ("a.png", JPG), ("a.jpg", PNG), ("a.png", PNG[:-1]),
    ("a.docx", XLSX), ("a.xlsx", DOCX), ("a.docx", b"PK\x03\x04"), ("a.xlsx", XLSX[:-10]),
    ("a.xlsx", office("xl/workbook.xml", "khac.xml")), ("a.docx", PDF)])
def test_loai_tep_sai_hoac_gia_dang(api, name, content):
    """Đuôi lạ, đuôi đúng mà nội dung khác, gói zip hỏng: đều bị từ chối và không ghi gì."""
    key = report(api)
    api.refused(400, "vp", "14", "report_edit", {"id": key, "dinh_kem": [attach(name, content)]}, field="dinh_kem")


@pytest.mark.parametrize("name", ["../a.pdf", "..\\a.pdf", "C:\\a.pdf", "/etc/a.pdf", "a\x00.pdf", "a\n.pdf", "a\r\nX: 1.pdf",
                                  "a\u202efdp.pdf", "a\u200b.pdf", "a\ud800.pdf", "a<b>.pdf", 'a".pdf', "a|b.pdf", "a?.pdf",
                                  "a*.pdf", "a:b.pdf", "a" * 117 + ".pdf", "   .pdf"])
def test_ten_tep_khong_an_toan(api, name):
    key = report(api)
    api.refused(400, "vp", "14", "report_edit", {"id": key, "dinh_kem": [attach(name)]}, field="dinh_kem")


@pytest.mark.parametrize("size, status", [(MB - 1, 200), (MB, 200), (MB + 1, 400), (MB + 3, 400)])
def test_kich_thuoc_tep(api, size, status):
    key = report(api)
    reply = api.do("vp", "14", "report_edit", {"id": key, "dinh_kem": [attach(content=PDF.ljust(size, b"0"))]})
    assert reply.status == status, reply
    assert [row["kich_thuoc"] for row in files(api, key)] == ([size] if status == 200 else [])
    if status == 400:
        assert reply.field == "dinh_kem"


def test_nam_tep_lon_nhat_trong_mot_lan_gui(api):
    """Giới hạn thân yêu cầu phải đủ chỗ cho đúng mức tối đa mà biểu mẫu cho phép."""
    key = report(api)
    edit(api, key, ghi_chu="ệ" * 2000, dinh_kem=[attach(f"{n}.pdf", PDF.ljust(MB, b"0")) for n in range(5)])
    assert [row["kich_thuoc"] for row in files(api, key)] == [MB] * 5


@pytest.mark.parametrize("value", ["", "   ", "%%%", "JVBERi0", "JVBERi0xLjQ=\n=", "ệ", 5, None, [], "JVBE Ri0x"])
def test_noi_dung_tep_rong_hoac_sai_ma_hoa(api, value):
    key = report(api)
    api.refused(400, "vp", "14", "report_edit", {"id": key, "dinh_kem": [{"ten": "a.pdf", "noi_dung": value}]},
                field="dinh_kem", text="dòng 1:")


@pytest.mark.parametrize("have, add, status", [(0, 5, 200), (4, 1, 200), (4, 2, 409), (5, 1, 409), (0, 6, 400)])
def test_so_tep_toi_da_moi_phien(api, have, add, status):
    key = report(api, dinh_kem=[attach(f"cu-{n}.pdf") for n in range(have)])
    reply = api.do("vp", "14", "report_edit", {"id": key, "dinh_kem": [attach(f"moi-{n}.pdf") for n in range(add)]})
    assert reply.status == status, reply
    assert len(files(api, key)) == (have + add if status == 200 else have)


def test_du_nam_tep_bo_mot_them_mot(api):
    key = report(api, dinh_kem=[attach(f"{n}.pdf") for n in range(5)])
    edit(api, key, bo_dinh_kem=[{"id": files(api, key)[2]["id"]}], dinh_kem=[attach("5.pdf")])
    assert [row["ten"] for row in files(api, key)] == ["0.pdf", "1.pdf", "3.pdf", "4.pdf", "5.pdf"]


@pytest.mark.parametrize("first, second", [("a.pdf", "a.pdf"), ("a.pdf", "A.PDF"), ("Biên bản.pdf", "Bie\u0302n ba\u0309n.pdf")])
def test_trung_ten_tep(api, first, second):
    """So tên không phân biệt hoa thường và cách gõ dấu, cả với tệp cũ lẫn trong cùng một lần gửi."""
    key = report(api)
    api.refused(409, "vp", "14", "report_edit", {"id": key, "dinh_kem": [attach(first), attach(second)]}, field="dinh_kem")
    edit(api, key, dinh_kem=[attach(first)])
    api.refused(409, "vp", "14", "report_edit", {"id": key, "dinh_kem": [attach(second)]}, field="dinh_kem")


def test_mot_tep_sai_thi_khong_luu_gi(api):
    """Ghi chú, tệp bỏ và tệp mới là một lần lưu: sai một phần thì giữ nguyên tất cả."""
    key, old = with_file(api, ghi_chu="Cũ", ghi_chu_dong=[note("A")])
    api.refused(400, "vp", "14", "report_edit", {"id": key, "ghi_chu": "Mới", "bo_dinh_kem": [{"id": old}],
                                                 "dinh_kem": [attach("tot.pdf"), attach("xau.pdf", b"MZ")]}, field="dinh_kem")


def test_lenh_khong_co_tep_van_gioi_han_than_nho(api):
    """Chỉ lệnh có trường tệp được nhận thân lớn; gửi báo cáo vẫn theo giới hạn chung 32 KB."""
    key = report(api)
    api.refused(400, "vp", "14", "report_send", {"id": key, "x": "a" * 40_000}, text="quá lớn")


# ---------------------------------------------------------------- khóa sau khi gửi, phiên mới
def test_gui_xong_khong_doi_duoc_ghi_chu_va_tep(api):
    """QT-BC-03: phiên đã gửi, đã duyệt không ai sửa được."""
    key, file_id = with_file(api, step=1, ghi_chu_dong=[note("A")])
    for body in ({"ghi_chu_dong": [note("B")]}, {"dinh_kem": [attach("moi.pdf")]}, {"bo_dinh_kem": [{"id": file_id}]}):
        api.refused(409, "vp", "14", "report_edit", {"id": key, **body})


@pytest.mark.parametrize("sql", [
    "UPDATE GHI_CHU_DONG_BAO_CAO SET ghi_chu='x' WHERE phien={0}", "DELETE FROM GHI_CHU_DONG_BAO_CAO WHERE phien={0}",
    "INSERT INTO GHI_CHU_DONG_BAO_CAO(phien,ma_dong,ten_dong,don_vi,ghi_chu) VALUES ({0},'B','B','x','x')",
    "UPDATE TEP_BAO_CAO SET ten='x.pdf' WHERE phien={0}", "DELETE FROM TEP_BAO_CAO WHERE phien={0}",
    "UPDATE TEP_BAO_CAO SET phien={0} WHERE phien={1}", "UPDATE GHI_CHU_DONG_BAO_CAO SET phien={0},ma_dong='Z' WHERE phien={1}",
    "INSERT INTO TEP_BAO_CAO(phien,ten,loai,kich_thuoc,noi_dung,nguoi_tai,luc_tai) VALUES ({0},'b','x',1,x'00',7,'x')"])
def test_csdl_tu_khoa_phien_da_gui(api, sql):
    sent = report(api, step=1, ghi_chu_dong=[note("A")], dinh_kem=[attach()])
    draft = report(api, hinh_thuc="Đột xuất", ma_su_viec="S1", su_viec="x", ghi_chu_dong=[note("A")], dinh_kem=[attach("k.pdf")])
    with pytest.raises(sqlite3.IntegrityError, match="đã gửi"):
        api.execute(sql.format(sent, draft))


@pytest.mark.parametrize("decision", [APPROVE, REVISE])
def test_phien_moi_giu_tep_va_phien_cu_nguyen_ven(api, decision):
    """UC-10 bước 5: yêu cầu bổ sung sinh phiên mới, phiên cũ và phản hồi giữ nguyên."""
    key, old = with_file(api, step=1, ghi_chu_dong=[note("A", "Cũ")])
    api.ok("bgh", "14", "report_decide", {"id": key, "quyet_dinh": decision, "noi_dung": "Bổ sung"})
    before = (files(api, key), notes(api, key))
    new = edit(api, key, ghi_chu_dong=[note("A", "Mới")], dinh_kem=[attach("them.pdf")])
    assert new != key and (files(api, key), notes(api, key)) == before
    assert [row["ten"] for row in files(api, new)] == ["minh-chung.pdf", "them.pdf"]
    assert bytes(files(api, new)[0]["noi_dung"]) == PDF and files(api, new)[0]["id"] != old
    assert notes(api, new)["A"]["ghi_chu"] == "Mới"


def test_phien_moi_bo_tep_cua_phien_truoc(api):
    key, old = with_file(api, step=2)
    new = edit(api, key, bo_dinh_kem=[{"id": old}])
    assert files(api, new) == [] and [row["id"] for row in files(api, key)] == [old]


@pytest.mark.parametrize("file_id", [777_777, "khác"])
def test_bo_tep_khong_thuoc_phien(api, file_id):
    """Không xóa được tệp của báo cáo khác bằng cách đoán mã."""
    _, other = with_file(api, "kt")
    key = report(api)
    api.refused(404, "vp", "14", "report_edit", {"id": key, "bo_dinh_kem": [{"id": other if file_id == "khác" else file_id}]},
                field="bo_dinh_kem")


# ---------------------------------------------------------------- bàn giao giáo viên
@pytest.mark.parametrize("sent", [False, True], ids=["nháp", "yêu_cầu_bổ_sung"])
def test_nguoi_tiep_nhan_co_du_ghi_chu_va_tep(api, successor, sent):  # noqa: F811
    """QT-BC-06: người nhận bàn giao thấy đủ phần người trước đã ghi; người trước hết xem được bản nháp."""
    key = old_teacher_draft(api)
    api.insert("GHI_CHU_DONG_BAO_CAO", phien=key, ma_dong="T01", ten_dong="Bảo An", don_vi="Số ngày vắng", ghi_chu="Sốt")
    api.at("2026-11-10", "08:00")
    edit(api, key, "gv", ghi_chu_dong=[note("T01", "Sốt dài")], dinh_kem=[attach()])
    if sent:
        api.ok("gv", "14", "report_send", {"id": key})
        api.ok("bgh", "14", "report_decide", {"id": key, "quyet_dinh": REVISE, "noi_dung": "Thiếu"})
    api.at("2026-11-16", "08:00")
    taken = api.ok("gv", "14", "report", TAKE_OVER, token=successor)["id"]
    assert (taken == key) is not sent
    assert notes(api, taken)["T01"]["ghi_chu"] == "Sốt dài"
    file_id = files(api, taken)[0]["id"]
    assert download(api, "gv", file_id, token=successor).raw == PDF
    assert download(api, "gv", file_id).status == 404
    if sent:
        assert download(api, "gv", files(api, key)[0]["id"]).raw == PDF


# ---------------------------------------------------------------- phạm vi xem và tải
def test_ban_giam_hieu_chi_thay_sau_khi_gui(api):
    """QT-BC-01: nháp, ghi chú và tệp của nháp không tới ban giám hiệu."""
    key, file_id = with_file(api, ghi_chu_dong=[note("A")])
    for role in ("bgh", "deputy"):
        for panel in ("report_notes", "report_files"):
            assert key not in {row["phien"] for row in api.panel(role, "14", panel)}
        reply = download(api, role, file_id)
        assert (reply.status, reply.error) == (404, MISSING)
    api.ok("vp", "14", "report_send", {"id": key})
    for role in ("bgh", "deputy"):
        for panel in ("report_notes", "report_files"):
            assert key in {row["phien"] for row in api.panel(role, "14", panel)}
        assert download(api, role, file_id).raw == PDF


def test_nhap_bo_sung_cung_an_voi_ban_giam_hieu(api):
    key, _ = with_file(api, step=1)
    api.ok("bgh", "14", "report_decide", {"id": key, "quyet_dinh": REVISE, "noi_dung": "Thiếu"})
    new = edit(api, key)
    assert download(api, "bgh", files(api, new)[0]["id"]).status == 404


@pytest.mark.parametrize("step", [0, 2])
@pytest.mark.parametrize("role", ROLES)
def test_vai_nao_tai_duoc_tep(api, role, step):
    """Chỉ người lập, và ban giám hiệu sau khi gửi. Vai không mở được MH-14 nhận 403, vai còn lại như tệp không có."""
    _, file_id = with_file(api, "gv", step)
    reply = download(api, role, file_id)
    allowed = {"gv"} | ({"bgh", "deputy"} if step else set())
    expected = 200 if role in allowed else 404 if role in {"bgh", "deputy", "vp", "kt", "bep", "gv2", "gv3"} else 403
    assert reply.status == expected, reply
    if expected != 200:
        assert reply.error and PDF not in reply.raw


@pytest.mark.parametrize("path, status", [("0", 404), ("777777", 404), ("999999999999", 404), ("1234567890123", 404),
                                          ("-1", 404), ("abc", 404), ("", 404), ("1/x", 404)])
def test_duong_dan_tep_la(api, path, status):
    assert download(api, "vp", path).status == status


def test_tai_tep_khi_chua_dang_nhap(api):
    _, file_id = with_file(api)
    assert download(api, "vp", file_id, token=False).status == 401
    assert download(api, "vp", file_id, token="khong-phai-token").status == 401


def test_dong_so_lieu_chi_gui_cho_nguoi_lap_con_sua_duoc(api):
    """Phiên chờ duyệt không còn dòng để chọn; sau quyết định thì có lại để lập phiên mới."""
    key = report(api)
    assert lines(api, "vp", key)
    api.ok("vp", "14", "report_send", {"id": key})
    assert not lines(api, "vp", key)
    api.ok("bgh", "14", "report_decide", {"id": key, "quyet_dinh": REVISE, "noi_dung": "x"})
    assert lines(api, "vp", key)
    new = edit(api, key)
    assert lines(api, "vp", new) and not lines(api, "vp", key)
    assert "report_lines" not in {panel["key"] for panel in api.screen("bgh", "14").json["panels"]}


# ---------------------------------------------------------------- nâng cấp CSDL
def test_nang_cap_csdl_chua_co_bang_moi(api, tmp_path):
    """CSDL đã phát chưa có hai bảng: mở lại thì được thêm đủ bảng, trigger; chạy lần hai không đổi."""
    from src.infrastructure.schema import prepare_database
    old = tmp_path / "cu.db"
    old.write_bytes(api.template)

    def objects(db):
        return {row[0] for row in db.execute("SELECT name FROM sqlite_schema WHERE sql IS NOT NULL")}

    with closing(sqlite3.connect(old)) as db, db:
        current, versions = objects(db), db.execute("SELECT * FROM PHIEN_BAN_BAO_CAO").fetchall()
        db.execute("DROP TABLE GHI_CHU_DONG_BAO_CAO")
        db.execute("DROP TABLE TEP_BAO_CAO")
        db.execute("ALTER TABLE BANG_PHAI_THU DROP COLUMN y_kien")
        assert len(current - objects(db)) == 9
    settings = dataclasses.replace(api.settings.database, path=old)
    for _ in range(2):
        assert prepare_database(settings) == "upgraded"
        with closing(sqlite3.connect(old)) as db:
            assert objects(db) == current
            assert "y_kien" in {row[1] for row in db.execute("PRAGMA table_info(BANG_PHAI_THU)")}
            assert db.execute("SELECT * FROM PHIEN_BAN_BAO_CAO").fetchall() == versions
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert db.execute("PRAGMA foreign_key_check").fetchall() == []
