"""Ma trận đầu vào: mọi trường của mọi thao tác, phân lớp tương đương và giá trị biên.

Mỗi ca gửi thân yêu cầu đúng kiểu ở mọi trường, chỉ làm sai đúng một trường.
Từ chối phải là 400, chỉ đúng tên trường, có thông báo, và CSDL không đổi một byte.
"""
import pytest

from cases import CASES
from contract import ACTIONS, PAPER_ROW, parse_fields

MAX = 999_999_999_999
WRONG_TYPE = [("đúng_sai", True), ("danh_sách", []), ("đối_tượng", {}), ("danh_sách_số", [1])]
BAD = {
    "n": [("không", 0), ("âm_1", -1), ("âm_lớn", -MAX), ("trên_biên", MAX + 1), ("rất_lớn", 10 ** 30), ("lẻ", 1.5),
          ("lẻ_nguyên", 1.0), ("chữ", "abc"), ("chuỗi_âm", "-1"), ("chuỗi_lẻ", "1.0"), ("chuỗi_mũ", "1e3"),
          ("chuỗi_13_số", "1000000000000"), ("số_ả_rập", "١٢"), *WRONG_TYPE],
    "c": [("âm_1", -1), ("trên_biên", MAX + 1), ("lẻ", 0.5), ("chữ", "abc"), ("chuỗi_âm", "-1"), ("chuỗi_mũ", "1e3"),
          *WRONG_TYPE],
    "t": [("dài_2001", "a" * 2001), ("có_dấu_2001", "ệ" * 2001), ("số", 5), ("số_lẻ", 1.5), *WRONG_TYPE],
    "p": [("ngắn_7", "Mk-1234"), ("một_ký_tự", "x"), ("số", 12345678), *WRONG_TYPE],
    "d": [("tháng_13", "2026-13-01"), ("tháng_0", "2026-00-10"), ("ngày_0", "2026-10-00"), ("ngày_32", "2026-10-32"),
          ("30_tháng_2", "2026-02-30"), ("29_2_không_nhuận", "2026-02-29"), ("31_tháng_4", "2026-04-31"),
          ("kiểu_việt", "12/10/2026"), ("thiếu_số_0", "2026-1-5"), ("liền", "20261012"),
          ("có_giờ", "2026-10-12T00:00"), ("theo_tuần", "2026-W42-1"), ("năm_0", "0000-01-01"), ("chữ", "hôm nay"),
          ("số", 20261012), *WRONG_TYPE],
    "h": [("24_giờ", "24:00"), ("phút_60", "07:60"), ("âm", "-1:00"), ("thiếu_số_0", "7:5"), ("giờ_một_số", "7:05"),
          ("liền", "0730"), ("có_giây", "07:30:00"), ("chỉ_giờ", "07"), ("múi_giờ", "07:30+07:00"), ("chữ", "sáng"),
          ("số", 730), *WRONG_TYPE],
    "m": [("tháng_13", "2026-13"), ("tháng_0", "2026-00"), ("thiếu_số_0", "2026-1"), ("kiểu_việt", "10/2026"),
          ("có_ngày", "2026-10-01"), ("liền", "202610"), ("năm_0", "0000-10"), ("chữ", "tháng 10"), ("số", 202610),
          *WRONG_TYPE],
    "s": [("ngoài_danh_sách", "Giá trị lạ"), ("số", 1), *WRONG_TYPE],
    "r": [("chữ", "Khai sinh"), ("số", 1), ("đối_tượng", {}), ("đúng_sai", True), ("dòng_là_chữ", ["Khai sinh"]),
          ("dòng_là_số", [1]), ("dòng_rỗng", [None])],
}
EMPTY = [("thiếu", "__bỏ__"), ("null", None), ("rỗng", ""), ("khoảng_trắng", " \t\n ")]


def body_with(action, field, value):
    body = action.sample()
    if value == "__bỏ__":
        body.pop(field.name, None)
    else:
        body[field.name] = value
    return body


def bad_cases():
    for action in ACTIONS:
        for field in action.fields:
            values = list(BAD[field.kind])
            if field.kind == "s":
                values += [("khác_hoa_thường", field.options[0].swapcase()), ("thêm_chữ", field.options[0] + "x")]
            if field.kind == "r":
                row = field.sample[0]
                values.append((f"quá_{field.max_rows}_dòng", [row] * (field.max_rows + 1)))
            for name, value in values:
                yield pytest.param(action, field, value, id=f"{action.id}-{field.name}-{name}")


@pytest.mark.parametrize("action, field, value", bad_cases())
def test_gia_tri_sai_bi_tu_choi(api, action, field, value):
    api.refused(400, action.role, action.screen, action.key, body_with(action, field, value),
                field=None if field.kind == "p" else field.name)


@pytest.mark.parametrize("action, field, value", [
    pytest.param(action, field, value, id=f"{action.id}-{field.name}-{name}")
    for action in ACTIONS for field in action.fields if field.required for name, value in EMPTY])
def test_truong_bat_buoc_khong_duoc_trong(api, action, field, value):
    api.refused(400, action.role, action.screen, action.key, body_with(action, field, value), field=field.name,
                text="Thiếu")


# ---- Giá trị ở ngay trên biên và ở giữa phải qua được bước kiểm tra kiểu ----
GOOD = {
    "n": [("biên_dưới", 1), ("kề_dưới", 2), ("giữa", 500_000_000_000), ("kề_trên", MAX - 1), ("biên_trên", MAX),
          ("chuỗi_số", "7"), ("chuỗi_có_khoảng_trắng", " 7 ")],
    "c": [("biên_dưới", 0), ("kề_dưới", 1), ("giữa", 500_000_000_000), ("biên_trên", MAX), ("chuỗi_số", "0")],
    "d": [("nhuận", "2028-02-29"), ("đầu_năm", "2026-01-01"), ("cuối_năm", "2026-12-31"), ("rất_sớm", "1900-01-01"),
          ("có_khoảng_trắng", " 2026-10-20 ")],
    "h": [("đầu_ngày", "00:00"), ("cuối_ngày", "23:59"), ("giữa_ngày", "12:00")],
    "m": [("tháng_1", "2026-01"), ("tháng_12", "2026-12"), ("giữa_năm", "2026-06")],
    "t": [("1_ký_tự", "a"), ("1999_ký_tự", "a" * 1999), ("2000_ký_tự", "a" * 2000), ("2000_có_dấu", "ệ" * 2000)],
    "p": [("8_ký_tự", "Mk-12345"), ("9_ký_tự", "Mk-123456"), ("dài_200", "M" * 200), ("có_dấu", "mật khẩu ệ")],
}


@pytest.mark.parametrize("action, field, value", [
    pytest.param(action, field, value, id=f"{action.id}-{field.name}-{name}") for action in ACTIONS
    for field in action.fields for name, value in GOOD.get(field.kind, ())])
def test_gia_tri_dung_kieu_khong_bi_bao_sai_dinh_dang(api, action, field, value):
    """Có thể bị quy tắc nghiệp vụ từ chối, nhưng không được bị báo sai định dạng và không được hỏng máy chủ."""
    before = api.snapshot()
    reply = api.do(action.role, action.screen, action.key, body_with(action, field, value))
    assert reply.status in (200, 400, 403, 404, 409), reply
    for phrase in ("số nguyên hợp lệ", "phải có dạng", "ít nhất 8 ký tự"):
        assert phrase not in reply.error, reply
    if reply.status == 400:
        assert not (reply.field == field.name and (reply.error.startswith("Thiếu") or
                                                   reply.error.endswith("không hợp lệ."))), reply
    if reply.status != 200:
        assert api.snapshot() == before


@pytest.mark.parametrize("action", [a for a in ACTIONS if a.fields[0].name == "id"], ids=lambda a: a.id)
@pytest.mark.parametrize("key", [777_777, MAX], ids=["không_có", "biên_trên"])
def test_id_khong_ton_tai(api, action, key):
    api.refused(404, action.role, action.screen, action.key, {**action.sample(), "id": key},
                text="Không tìm thấy bản ghi.")


# Trường tham chiếu tới bản ghi khác. Tài liệu không ấn định 404 hay 409, nhưng phải là một lời từ chối rõ ràng.
REFERENCES = {"nhanSu", "taiKhoan", "quyen", "lop", "tre", "loai", "nguoiNhan", "giamHo", "dot", "lopNguon", "gvcn",
              "lopDich", "giaoVien", "phuongAn", "thayThe", "thayCho", "donNghi", "bienDong", "nguoiBanGiao", "uyQuyen",
              "yeuCau", "luotDon", "thucDon", "bua", "bangChot", "chiTiet", "ky", "kyGoc", "soDu", "khoanDich",
              "khoanGoc", "phieuGoc"}


@pytest.mark.parametrize("action, field", [
    pytest.param(action, field, id=f"{action.id}-{field.name}") for action in ACTIONS for field in action.fields
    if field.kind == "n" and field.name in REFERENCES])
def test_tham_chieu_khong_ton_tai_bi_tu_choi(api, action, field):
    role, body = CASES[action.screen, action.key](api)
    before = api.snapshot()
    reply = api.do(role, action.screen, action.key, {**body, field.name: 777_777})
    assert reply.status in (403, 404, 409), reply
    assert reply.error.strip()
    assert "constraint" not in reply.error.lower() and "sql" not in reply.error.lower()
    assert api.snapshot() == before


# ---- Trường không bắt buộc: để trống phải giống như không gửi ----
@pytest.mark.parametrize("action, field, value", [
    pytest.param(action, field, value, id=f"{action.id}-{field.name}-{name}") for action in ACTIONS
    for field in action.fields if not field.required for name, value in EMPTY[1:]
    if not (field.kind == "r" and name == "khoảng_trắng")])
def test_truong_tuy_chon_de_trong_nhu_khong_gui(api, action, field, value):
    role, body = CASES[action.screen, action.key](api)
    body.pop(field.name, None)
    without = api.do(role, action.screen, action.key, body)
    api.reset()
    role, body = CASES[action.screen, action.key](api)
    empty = api.do(role, action.screen, action.key, {**body, field.name: value})
    assert (empty.status, empty.json) == (without.status, without.json)


# ---- Chữ được lưu nguyên vẹn ----
# Trường có miền giá trị riêng hoặc là số định danh, điện thoại, email: kiểm ở test nghiệp vụ.
SEMANTIC = {"nam_hoc", "nhom_tuoi", "pham_vi", "ds_tre", "sdt", "cccd", "dinh_danh", "dinh_danh_giam_ho", "email"}
# Chuỗi được dùng nhưng không phải là nội dung lưu riêng (ghi chú của quyết định ngược lại, ý kiến khi đã duyệt).
NOT_STORED = {("04", "guardian_main_decide", "ly_do"), ("13", "voucher_decide", "ly_do"),
              ("05", "opening_decide", "y_kien")}
TEXTS = [("1_ký_tự", "Ω"), ("2_ký_tự", "ΩЖ"), ("1000_ký_tự", "Ệ" * 1000), ("1999_ký_tự", "Ệ" * 1999),
         ("2000_ký_tự", "Ệ" * 2000), ("chèn_sql", "X'); DROP TABLE TRE; --"), ("thẻ_html", "<SCRIPT>ALERT(1)</SCRIPT>"),
         ("biểu_tượng", "BÉ NGOAN 🌻"), ("nhiều_dòng", "DÒNG 1\nDÒNG 2\tCỘT"), ("dấu_nháy", "O\"BRIEN \\ 50% _")]


def stored_somewhere(api, value):
    for (table,) in [tuple(r.values()) for r in api.rows("SELECT name FROM sqlite_master WHERE type='table'")]:
        columns = [r["name"] for r in api.rows(f"PRAGMA table_info({table})") if r["type"].upper() == "TEXT"]
        if columns and api.value(f"SELECT 1 FROM {table} WHERE " + " OR ".join(f"{c}=?" for c in columns) + " LIMIT 1",
                                 *[value] * len(columns)):
            return True
    return False


@pytest.mark.parametrize("action, field, value", [
    pytest.param(action, field, value, id=f"{action.id}-{field.name}-{name}") for action in ACTIONS
    for field in action.fields
    if field.kind == "t" and field.name not in SEMANTIC and (action.screen, action.key, field.name) not in NOT_STORED
    for name, value in TEXTS])
def test_chu_duoc_luu_nguyen_ven(api, action, field, value):
    role, body = CASES[action.screen, action.key](api)
    children = api.count("TRE")
    reply = api.do(role, action.screen, action.key, {**body, field.name: value})
    assert reply.status == 200, reply
    assert stored_somewhere(api, value), "Báo thành công nhưng không lưu đúng nội dung đã gửi"
    assert api.count("TRE") >= children


@pytest.mark.parametrize("action", [a for a in ACTIONS if any(f.kind == "t" for f in a.fields)], ids=lambda a: a.id)
def test_ky_tu_unicode_hong_bi_tu_choi(api, action):
    """Nửa cặp surrogate không lưu được dưới dạng UTF-8: phải trả 400, không được trả lỗi máy chủ."""
    field = next(f for f in action.fields if f.kind == "t")
    role, body = CASES[action.screen, action.key](api)
    if action.key == "voucher_decide":  # Lý do chỉ được lưu khi từ chối.
        body["quyet_dinh"] = "Từ chối"
    # Danh sách ID trẻ phải là số nên chuỗi hỏng bị chặn ở quy tắc danh sách (409), trước khi tới CSDL.
    expected = 409 if action.key == "group_arrival" else 400
    api.refused(expected, role, action.screen, action.key, {**body, field.name: "\ud800"})


# ---- Dòng con: giấy tờ trong hồ sơ tiếp nhận ----
ROW_FIELDS = parse_fields(PAPER_ROW)


@pytest.mark.parametrize("key", ["intake", "intake_submit"])
@pytest.mark.parametrize("field, value", [
    pytest.param(field, value, id=f"{field.name}-{name}") for field in ROW_FIELDS
    for name, value in BAD[field.kind] + (EMPTY if field.required else [])])
@pytest.mark.parametrize("position", [1, 2, 20])
def test_dong_giay_to_sai_neu_dung_so_dong(api, key, field, value, position):
    good = {"loai": "Khai sinh", "moc_nop": "2026-10-12", "doi_chieu": "Thiếu"}
    bad = {**good, field.name: value}
    if value == "__bỏ__":
        bad.pop(field.name)
    rows = [good] * (position - 1) + [bad]
    api.refused(400, "vp", "04", key, {"giay_to": rows}, field="giay_to", text=f"dòng {position}:")


@pytest.mark.parametrize("count", [1, 2, 19, 20])
def test_so_dong_giay_to_trong_gioi_han(api, count):
    from cases import intake_body, paper
    rows = [paper(f"Giấy {i}") for i in range(count)]
    key = api.ok("vp", "04", "intake", intake_body(giay_to=rows))["id"]
    assert [r["loai"] for r in api.rows("SELECT loai FROM GIAY_TO_TIEP_NHAN WHERE dot=? ORDER BY id", key)] == [
        f"Giấy {i}" for i in range(count)]


# ---- Thân yêu cầu ----
@pytest.mark.parametrize("action", ACTIONS, ids=lambda a: a.id)
@pytest.mark.parametrize("body", [[], [1], "chữ", 5, True], ids=["danh_sách", "danh_sách_số", "chữ", "số", "đúng_sai"])
def test_than_khong_phai_doi_tuong(api, action, body):
    api.refused(400, action.role, action.screen, action.key, body)


@pytest.mark.parametrize("action", ACTIONS, ids=lambda a: a.id)
def test_truong_la_khong_duoc_ghi(api, action):
    """Trường không có trong hợp đồng (kể cả cột thật như trạng thái, người duyệt) không được có tác dụng."""
    role, body = CASES[action.screen, action.key](api)
    extra = {"nguoi_duyet": 777_777, "nguoi_lap": 777_777, "phien_ghi": 99, "luc_duyet": "1999-01-01",
             "__proto__": {"a": 1}, "truong_la": "ĐÁNH DẤU LẠ"}
    names = {field.name for field in action.fields}
    reply = api.do(role, action.screen, action.key, {**extra, **{k: v for k, v in body.items() if k in names}})
    assert reply.status == 200, reply
    assert not stored_somewhere(api, "ĐÁNH DẤU LẠ") and not stored_somewhere(api, "1999-01-01")
    for table, column in (("BIEN_DONG_NHAN_SU", "nguoi_xac_nhan"), ("MIEN_GIAM_TRE", "nguoi_lap"),
                          ("LICH_SU_XEP_LOP", "nguoi_lap"), ("DOT_TIEP_NHAN", "nguoi_duyet")):
        assert api.count(table, f"{column}=777777") == 0
