"""L5d - Cấu hình mốc giờ (MH-03), miễn giảm học phí (MH-02) và ảnh hưởng của chúng tới số tiền phải thu."""
import pytest

MAX = 999_999_999_999
TIMES = ("don_tu", "don_den", "tra_tu", "tra_den", "ban_giao", "khoa_ngay", "chot_sang", "chot_trua", "chot_xe")
OTHER = ("nguon_sang", "nguon_trua", "nguon_xe", "dinh_muc_sang", "dinh_muc_trua", "dinh_muc_xe")


def current_config(db):
    row = db.row("SELECT * FROM CAU_HINH ORDER BY phien DESC LIMIT 1")
    return {k: row[k] for k in TIMES + OTHER}


def configure(h, start="2026-11-02", role="bgh", **changes):
    body = {**current_config(h.db), "tu_ngay": start, **changes}
    return h.client.act("03", "config", role, {k: v for k, v in body.items() if v is not None})


# ================= CẤU HÌNH MỐC GIỜ =================
def test_configure_new_revision_closes_previous_and_records_approver(h):
    r = configure(h, don_den="08:45", ban_giao="08:45", khoa_ngay="09:05")
    assert r.status == 200, r
    rows = h.db.rows("SELECT phien,tu_ngay,den_ngay,nguoi_duyet,don_den FROM CAU_HINH ORDER BY phien")
    assert rows[0]["den_ngay"] == "2026-11-02", "phiên cũ kết thúc đúng ngày phiên mới bắt đầu"
    assert (rows[1]["phien"], rows[1]["tu_ngay"], rows[1]["den_ngay"], rows[1]["nguoi_duyet"], rows[1]["don_den"]) == (
        2, "2026-11-02", None, 2, "08:45")


@pytest.mark.parametrize("changes,ok", [
    ({}, True),
    ({"don_tu": "08:30"}, False),                                # don_tu == don_den
    ({"don_tu": "07:45"}, True), ({"don_tu": "07:46"}, False),   # đón bắt đầu không được sau chốt sáng
    ({"tra_tu": "17:30"}, False), ({"tra_tu": "17:29"}, True),
    ({"chot_sang": "06:59"}, False),                             # chốt sáng trước giờ bắt đầu đón
    ({"chot_sang": "07:00"}, True),                              # bằng giờ bắt đầu đón
    ({"chot_sang": "08:31"}, False),                             # chốt sáng sau bàn giao
    ({"chot_sang": "08:30"}, True),                              # bằng bàn giao
    ({"ban_giao": "08:29"}, False),                              # bàn giao trước giờ kết thúc đón
    ({"khoa_ngay": "08:29"}, False), ({"khoa_ngay": "08:30"}, True),   # khóa == bàn giao
    ({"chot_trua": "08:59"}, False), ({"chot_trua": "09:00"}, True),   # chốt trưa == khóa
    ({"chot_xe": "09:15"}, False), ({"chot_xe": "09:16"}, True),       # chốt xế phải sau chốt trưa
    ({"chot_xe": "17:30"}, True), ({"chot_xe": "17:31"}, False),       # chốt xế <= kết thúc trả
])
def test_configure_time_order_boundaries(h, changes, ok):
    r = configure(h, **changes)
    assert (r.status == 200) == ok, f"{changes} -> {r.status} {r.text[:100]}"
    assert h.db.scalar("SELECT count(*) FROM CAU_HINH") == (2 if ok else 1)


@pytest.mark.parametrize("field,value", [("don_tu", "24:00"), ("don_tu", "7:00"), ("chot_xe", "14:00:00"), ("tra_den", "abc"),
                                         ("nguon_sang", "Nguồn lạ"), ("dinh_muc_sang", "x" * 2001)])
def test_configure_format_errors(h, field, value):
    r = configure(h, **{field: value})
    assert r.status in (400, 409), f"{field}={value!r} -> {r.status}"
    assert h.db.scalar("SELECT count(*) FROM CAU_HINH") == 1


@pytest.mark.parametrize("start", ["2026-09-01", "2026-08-31", "2026-09-02", "2026-10-12"])
def test_configure_start_in_the_past_is_moved_after_last_recorded_school_day(h, start):
    """Dữ liệu mẫu đã ghi ngày học tới 2026-10-13: ngày hiệu lực xin trong quá khứ phải được dời, không ghi đè lịch sử."""
    r = configure(h, start=start, xac_nhan="Đã đối chiếu")
    assert r.status == 200, r
    started = h.db.scalar("SELECT tu_ngay FROM CAU_HINH WHERE phien=2")
    last_recorded = h.db.scalar("SELECT max(ngay_hoc) FROM NGAY_LOP WHERE luc_tao_ban_giao IS NOT NULL")
    assert started > last_recorded, f"phiên mới bắt đầu {started} khi ngày {last_recorded} đã ghi"
    assert r.json["warning"].startswith("Ngày hiệu lực được dời")
    assert h.db.scalar("SELECT den_ngay FROM CAU_HINH WHERE phien=1") == started


def test_configure_start_date_moves_after_recorded_school_days(h):
    """Ngày 2026-10-12 đã có chuyên cần: cấu hình mới bắt đầu 2026-10-12 phải dời sang ngày học kế tiếp."""
    r = configure(h, start="2026-10-12", xac_nhan="Đã đối chiếu")
    assert r.status in (200, 409), r
    if r.status == 200:
        started = h.db.scalar("SELECT tu_ngay FROM CAU_HINH WHERE phien=2")
        assert started > "2026-10-13", f"phiên mới bắt đầu {started}, trước khi ngày đã ghi hết"
        assert r.json["warning"]


@pytest.mark.parametrize("role", ["deputy"])
def test_deputy_may_configure(h, role):
    assert configure(h, role=role).status == 200


def test_configure_confirmation_value_is_validated(h):
    assert configure(h, xac_nhan="Có").status == 400


# ================= MIỄN GIẢM =================
def waiver(h, child=3, kind=3, **fields):
    body = {"tre": child, "loai": kind, "khoan_ap_dung": "Học phí", "can_cu": "Giấy chứng nhận",
            "tu_ky": "2026-10", "ty_le": 50}
    body.update(fields)
    return h.client.act("02", "waiver", "kt", {k: v for k, v in body.items() if v is not None})


def decide_waiver(h, wid, decision="Đã duyệt", role="bgh"):
    return h.client.act("02", "waiver_decide", role, {"id": wid, "quyet_dinh": decision})


@pytest.mark.parametrize("fields,ok", [
    ({"ty_le": 1}, True), ({"ty_le": 100}, True), ({"ty_le": 0}, False), ({"ty_le": 101}, False),
    ({"ty_le": 50, "muc_tien": 1000}, False),                  # cả hai
    ({"ty_le": None}, False),                                   # không có cả hai
    ({"ty_le": None, "muc_tien": 1}, True), ({"ty_le": None, "muc_tien": 0}, False),
    ({"ty_le": None, "muc_tien": MAX}, True), ({"ty_le": None, "muc_tien": MAX + 1}, False),
    ({"tu_ky": "2026-10", "den_ky": "2026-09"}, False), ({"tu_ky": "2026-10", "den_ky": "2026-10"}, True),
    ({"kind": 1}, False),                                       # loại là biểu phí, không phải miễn giảm
    ({"kind": 999}, False),
    ({"child": 999999}, False),
    ({"khoan_ap_dung": "Học phí"}, True), ({"khoan_ap_dung": "Khác"}, False),
])
def test_waiver_submit_validation(h, fields, ok):
    fields = dict(fields)
    kind = fields.pop("kind", 3)
    child = fields.pop("child", 3)
    r = waiver(h, child=child, kind=kind, **fields)
    assert (r.status == 200) == ok, f"{fields} kind={kind} child={child} -> {r.status} {r.text[:90]}"


def test_waiver_decision_flow(h):
    w = waiver(h).json["id"]
    assert h.db.scalar("SELECT trang_thai FROM MIEN_GIAM_TRE WHERE id=?", w) == "Chờ duyệt"
    assert decide_waiver(h, w, "Từ chối").status in (200, 409)
    w2 = waiver(h, child=4).json["id"]
    assert decide_waiver(h, w2).status == 200
    assert decide_waiver(h, w2).status == 409
    assert h.db.scalar("SELECT nguoi_duyet FROM MIEN_GIAM_TRE WHERE id=?", w2) == 2
    assert decide_waiver(h, 999999).status == 404
    rev = lambda wid: h.client.act("02", "waiver_revoke", "bgh", {"id": wid, "ly_do": "Hết căn cứ"})
    assert rev(w2).status == 200 and rev(w2).status == 409
    pending = waiver(h, child=5).json["id"]
    assert rev(pending).status == 409, "chỉ thu hồi đơn đã duyệt"


def bill_total(h, child, period):
    return h.db.row("""SELECT sum(k.so_tien) AS tong,
         sum(CASE WHEN k.loai='Học phí' THEN k.so_tien END) AS hoc_phi,
         sum(CASE WHEN k.loai='Miễn giảm' THEN k.so_tien END) AS giam
       FROM KHOAN_PHAI_THU k JOIN BANG_PHAI_THU b ON b.id=k.bang WHERE b.tre=? AND b.ky=?""", child, period)


def make_bill(h, child=3, period=1):
    r = h.client.act("12", "bill", "kt", {"tre": child, "ky": period})
    assert r.status == 200, r
    return r.json["id"]


@pytest.mark.parametrize("percent,discount", [(1, 37_000), (50, 1_850_000), (100, 3_700_000)])
def test_percent_waiver_reduces_tuition_exactly(h, percent, discount):
    w = waiver(h, ty_le=percent).json["id"]
    assert decide_waiver(h, w).status == 200
    make_bill(h)
    row = bill_total(h, 3, 1)
    assert (row["hoc_phi"], row["giam"]) == (3_700_000, -discount)


def test_pending_or_rejected_waiver_does_not_apply(h):
    waiver(h)  # chưa duyệt
    rejected = waiver(h, child=3, ty_le=20).json["id"]
    decide_waiver(h, rejected, "Từ chối")
    make_bill(h)
    assert bill_total(h, 3, 1)["giam"] is None


def test_fixed_amount_waiver_larger_than_charge_is_capped_at_charge(h):
    w = waiver(h, ty_le=None, muc_tien=5_000_000).json["id"]
    assert decide_waiver(h, w).status == 200
    make_bill(h)
    assert bill_total(h, 3, 1)["giam"] == -3_700_000, "miễn giảm không được vượt khoản gốc"


def test_stacked_waivers_never_make_charge_negative(h):
    for pct in (60, 60):
        assert decide_waiver(h, waiver(h, ty_le=pct).json["id"]).status in (200, 409)
    make_bill(h)
    row = bill_total(h, 3, 1)
    assert row["hoc_phi"] + (row["giam"] or 0) >= 0, f"phải thu học phí âm: {row}"


def test_waiver_outside_period_range_does_not_apply(h):
    w = waiver(h, tu_ky="2026-11", ty_le=50).json["id"]
    decide_waiver(h, w)
    make_bill(h, child=3, period=1)  # kỳ 2026-10
    assert bill_total(h, 3, 1)["giam"] is None


def test_waiver_end_period_is_inclusive(h):
    w = waiver(h, tu_ky="2026-09", den_ky="2026-10", ty_le=50).json["id"]
    decide_waiver(h, w)
    make_bill(h, child=3, period=1)
    assert bill_total(h, 3, 1)["giam"] == -1_850_000


def test_waiver_only_applies_to_its_child_and_charge_type(h):
    w = waiver(h, child=3, ty_le=50, khoan_ap_dung="Tạm thu tiền ăn").json["id"]
    decide_waiver(h, w)
    make_bill(h, child=3, period=1)
    lines = h.db.rows("""SELECT k.id,k.loai,k.so_tien,k.khoanApDung FROM KHOAN_PHAI_THU k JOIN BANG_PHAI_THU b ON b.id=k.bang
                         WHERE b.tre=3 AND b.ky=1 ORDER BY k.id""")
    tuition = next(r for r in lines if r["loai"] == "Học phí")
    meal = next(r for r in lines if r["loai"] == "Tạm thu tiền ăn")
    discounts = [r for r in lines if r["loai"] == "Miễn giảm"]
    assert all(r["khoanApDung"] != tuition["id"] for r in discounts), "miễn giảm tiền ăn không được giảm học phí"
    assert sum(r["so_tien"] for r in discounts if r["khoanApDung"] == meal["id"]) == -((meal["so_tien"] * 50 + 50) // 100)
    make_bill(h, child=4, period=1)
    assert bill_total(h, 4, 1)["giam"] is None, "miễn giảm của trẻ 3 không được áp cho trẻ 4"


def test_revoked_waiver_stops_applying_to_new_bills(h):
    w = waiver(h).json["id"]
    decide_waiver(h, w)
    assert h.client.act("02", "waiver_revoke", "bgh", {"id": w, "ly_do": "Hết căn cứ"}).status == 200
    make_bill(h)
    assert bill_total(h, 3, 1)["giam"] is None


# ================= DANH MỤC =================
def entry(h, role="bgh", **fields):
    body = {"loai": "Danh mục trường", "ma": "DM-T", "gia_tri": "Giá trị", "tu_ngay": "2026-10-12"}
    body.update(fields)
    return h.client.act("02", "catalog", role, body)


def test_catalog_entry_creation_permissions_by_kind(h):
    assert entry(h, role="kt", loai="Biểu phí", ma="BP-X", gia_tri="100").status == 200
    assert entry(h, role="kt", loai="Danh mục trường").status == 403, "kế toán chỉ lập biểu phí và miễn giảm"
    assert entry(h, role="vp", loai="Biểu phí", ma="BP-Y", gia_tri="1").status == 403


def test_catalog_duplicate_code_and_end_before_start(h):
    first = entry(h, ma="DUP-1")
    assert first.status == 200
    assert entry(h, ma="END-1", den_ngay="2026-10-11").status in (400, 409), "ngày kết thúc trước ngày bắt đầu"
    assert entry(h, ma="END-2", den_ngay="2026-10-12").status == 200, "ngày cuối bằng ngày đầu"


def test_fee_gia_tri_must_be_number_like(h):
    for value in ("abc", "-5", "1.5", "", "9" * 30):
        r = entry(h, role="kt", loai="Biểu phí", ma="BP-N", gia_tri=value)
        assert r.status in (400, 409), f"biểu phí giá trị {value!r} -> {r.status}"
