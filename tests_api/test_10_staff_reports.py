"""L5f - Nhân sự và biến động (MH-06), báo cáo bộ phận (MH-14)."""
import pytest

from spec import SPECS, base_body

DAY = "2026-10-12"  # thứ hai


# ================= NHÂN SỰ =================
def staff_body(**changes):
    body = base_body(SPECS[("06", "staff")])
    body.update({"ma": "NS-MOI", "ho_ten": "Nguyễn Thị Mới", "so_giay": "079000000001", "ngay_sinh": "1995-05-05",
                 "loai_giay": "CCCD", "email": "moi@demo.mamnon.test", "chuc_danh": "Giáo viên", "loai_nhan_su": "Giáo viên", "hop_dong": "Dài hạn",
                 "ngay_tiep_nhan": "2026-09-01"})
    body.update(changes)
    return {k: v for k, v in body.items() if v is not None}


def add_staff(h, **changes):
    return h.client.act("06", "staff", "vp", staff_body(**changes))


def test_add_staff_stores_record_and_no_account(h):
    r = add_staff(h)
    assert r.status == 200, r
    row = h.db.row("SELECT * FROM NHAN_SU WHERE id=?", r.json["id"])
    assert (row["ma"], row["ho_ten"], row["ngay_sinh"], row["ngay_tiep_nhan"]) == ("NS-MOI", "Nguyễn Thị Mới", "1995-05-05", "2026-09-01")
    assert h.db.scalar("SELECT count(*) FROM TAI_KHOAN WHERE nhanSu=?", r.json["id"]) == 0


def test_add_staff_duplicate_code_or_id_number_rejected(h):
    assert add_staff(h).status == 200
    before = h.db.snapshot()
    assert add_staff(h, so_giay="079000000002").status == 409, "trùng mã nhân sự"
    assert add_staff(h, ma="NS-KHAC").status == 409, "trùng số giấy tờ"
    assert h.db.snapshot() == before


@pytest.mark.parametrize("birth,joined,ok", [
    ("2026-09-01", "2026-09-01", True),    # sinh đúng ngày tiếp nhận
    ("2026-09-02", "2026-09-01", False),   # sinh sau ngày tiếp nhận
    ("2026-10-12", "2026-10-12", True),    # sinh đúng ngày nghiệp vụ
    ("2026-10-13", "2026-12-01", False),   # sinh sau ngày nghiệp vụ
    ("1900-01-01", "2026-09-01", True),
])
def test_staff_birth_date_boundaries(h, birth, joined, ok):
    r = add_staff(h, ngay_sinh=birth, ngay_tiep_nhan=joined)
    assert (r.status == 200) == ok, f"{birth}/{joined} -> {r.status} {r.text[:80]}"


@pytest.mark.parametrize("email,ok", [("a@b.vn", True), ("a@b", True), ("ab", False), ("a@@b", False), ("@b.vn", False),
                                      ("a@", False), ("a b@c.vn", False), ("a@b c", False), ("a@b@c", False), ("", True)])
def test_staff_email_validation(h, email, ok):
    r = add_staff(h, email=email)
    assert (r.status == 200) == ok, f"{email!r} -> {r.status}"


def test_staff_edit_requires_basis_and_keeps_history(h):
    ok = h.client.act("06", "staff_edit", "vp", {**staff_body(), "id": 1, "can_cu": "Đính chính họ tên"})
    assert ok.status == 200, ok
    assert h.db.scalar("SELECT ho_ten FROM NHAN_SU WHERE id=1") == "Nguyễn Thị Mới"
    assert h.db.scalar("SELECT count(*) FROM LICH_SU_NHAN_SU WHERE nhanSu=1") >= 1, "sửa hồ sơ phải để lại lịch sử"
    assert h.client.act("06", "staff_edit", "vp", {**staff_body(), "id": 1}).status == 400, "thiếu căn cứ"
    assert h.client.act("06", "staff_edit", "vp", {**staff_body(), "id": 999999, "can_cu": "x"}).status == 404


def test_staff_credential_and_paper_date_rules(h):
    base = {"nhanSu": 1, "so_hieu": "VB-1", "loai": "Đại học", "ngay_cap": "2020-06-01", "doi_chieu": "Đã đối chiếu"}
    assert h.client.act("06", "credential", "vp", base).status == 200
    assert h.client.act("06", "credential", "vp", {**base, "so_hieu": "VB-2", "han_dung": "2020-05-31"}).status == 409
    assert h.client.act("06", "credential", "vp", {**base, "so_hieu": "VB-3", "han_dung": "2020-06-01"}).status == 200
    paper = {"nhanSu": 1, "loai": "Hợp đồng", "doi_chieu": "Đã đối chiếu", "ngay_nhan": DAY}
    assert h.client.act("06", "staff_paper", "vp", paper, date=DAY).status == 200
    assert h.client.act("06", "staff_paper", "vp", {**paper, "loai": "Bằng", "ngay_nhan": "2026-10-13"}).status == 409
    assert h.client.act("06", "staff_paper", "vp", {**paper, "loai": "Sổ", "ngay_nhan": None}).status == 409
    assert h.client.act("06", "staff_paper", "vp", {**paper, "nhanSu": 999999, "loai": "Khác"}).status in (404, 409)


def change(h, staff, status, start, end=None, role="vp"):
    body = {"nhanSu": staff, "trang_thai": status, "tu_ngay": start, "can_cu": "Đơn xin nghỉ"}
    if end:
        body["den_ngay"] = end
    return h.client.act("06", "staff_change", role, body)


@pytest.mark.parametrize("start,end,ok", [
    ("2026-10-12", "2026-10-16", False),   # đúng 5 ngày làm việc: phải dùng đơn nghỉ MH-07
    ("2026-10-12", "2026-10-19", True),    # 6 ngày làm việc
    ("2026-10-12", "2026-10-18", False),   # tới chủ nhật vẫn 5 ngày làm việc
    ("2026-10-12", "2026-10-11", False),   # đảo ngày
    ("2026-10-12", None, False),           # tạm nghỉ phải có ngày kết thúc
])
def test_temporary_leave_vs_short_leave_boundary(h, start, end, ok):
    r = change(h, 2, "Tạm nghỉ", start, end)
    assert (r.status == 200) == ok, f"{start}..{end} -> {r.status} {r.text[:90]}"


def test_staff_change_statuses_and_unknown_staff(h):
    assert change(h, 2, "Đang làm", "2026-10-12").status == 200
    assert change(h, 2, "Nghỉ", "2026-10-12").status == 200
    assert change(h, 2, "Bay", "2026-10-12").status == 400
    assert change(h, 999999, "Nghỉ", "2026-10-12").status in (404, 409)


def test_staff_change_confirmation_flow(h):
    cid = change(h, 3, "Tạm nghỉ", "2026-10-12", "2026-10-30").json["id"]
    assert h.db.scalar("SELECT nguoi_xac_nhan FROM BIEN_DONG_NHAN_SU WHERE id=?", cid) is None
    assert h.client.act("06", "staff_confirm", "deputy", {"id": cid}).status == 200
    assert h.db.scalar("SELECT nguoi_xac_nhan FROM BIEN_DONG_NHAN_SU WHERE id=?", cid) == 8
    assert h.client.act("06", "staff_confirm", "bgh", {"id": cid}).status == 409
    assert h.client.act("06", "staff_confirm", "bgh", {"id": 999999}).status == 404


def test_confirmed_leave_removes_teaching_scope_of_that_teacher(h):
    """Giáo viên tạm nghỉ đã xác nhận không còn quyền thao tác lớp trong thời gian nghỉ."""
    staff = h.db.scalar("SELECT nhanSu FROM TAI_KHOAN WHERE id=1")
    cid = change(h, staff, "Tạm nghỉ", "2026-10-12", "2026-10-30").json["id"]
    assert h.client.screen("08", "gv").status == 200
    h.client.act("06", "staff_confirm", "bgh", {"id": cid})
    r = h.client.act("08", "trip", "gv", {"tre": 1, "loai": "Đón", "gio": "07:30"}, date=DAY, time="07:45")
    assert r.status == 403, f"giáo viên đang tạm nghỉ vẫn ghi được lượt đón ({r.status})"


def test_confirmed_long_leave_is_flagged_for_account_follow_up(h):
    """Tạm nghỉ dài đã xác nhận chỉ nhắc Ban giám hiệu xem xét khóa (không tự khóa); chưa xác nhận thì không nhắc."""
    c = h.client
    staff = h.db.scalar("SELECT nhanSu FROM TAI_KHOAN WHERE id=1")
    cid = change(h, staff, "Tạm nghỉ", "2026-10-12", "2026-10-30").json["id"]
    follow = lambda: [r["id"] for r in c.screen("01", "bgh", date=DAY).json["panels_by_key"]["account_follow_up"]["rows"]] \
        if "panels_by_key" in c.screen("01", "bgh").json else [
        r["id"] for p in c.screen("01", "bgh", date=DAY).json["panels"] if p["key"] == "account_follow_up" for r in p["rows"]]
    assert 1 not in follow(), "biến động chưa xác nhận không được nhắc"
    assert c.act("06", "staff_confirm", "bgh", {"id": cid}).status == 200
    assert 1 in follow(), "biến động đã xác nhận phải đưa tài khoản vào danh sách cần đối chiếu"
    assert h.db.scalar("SELECT trang_thai FROM TAI_KHOAN WHERE id=1") == "Hoạt động", "hệ thống không tự khóa"
    ending = c.screen("01", "bgh", date="2026-10-31")
    assert 1 not in [r["id"] for p in ending.json["panels"] if p["key"] == "account_follow_up" for r in p["rows"]], \
        "ngày kết thúc (mốc không tính) không còn tạm nghỉ"


def test_short_leave_approval_does_not_lock_account(strict):
    c = strict.client
    gv = c.token("gv.an")
    lid = c.act("07", "leave", "gv", {"tu_ngay": "2026-10-19", "den_ngay": "2026-10-21", "ly_do": "Ốm"}, token=gv).json["id"]
    assert c.act("07", "leave_decide", "bgh", {"id": lid, "quyet_dinh": "Đã duyệt"}, token=c.token("bgh.lan")).status == 200
    assert c.login("gv.an").status == 200
    assert strict.db.scalar("SELECT trang_thai FROM TAI_KHOAN WHERE id=1") == "Hoạt động"


# ================= BÁO CÁO =================
def report(h, role="vp", **fields):
    body = {"loai": "SS", "hinh_thuc": "Định kỳ", "ky": "2026-10", "pham_vi": "Toàn trường"}
    body.update(fields)
    return h.client.act("14", "report", role, body)


def metric(role):
    return {"vp": "SS", "kt": "THU", "bep": "SUAT", "gv": "CC", "gv2": "CC", "gv3": "CC"}[role]


def test_periodic_report_full_lifecycle(h):
    c = h.client
    r = report(h)
    assert r.status == 200, r
    vid = r.json["id"]
    ver = h.db.row("SELECT * FROM PHIEN_BAN_BAO_CAO WHERE id=?", vid)
    assert (ver["trang_thai"], ver["so_phien"], ver["nguoiLap"]) == ("Nháp", 1, 7)
    assert c.act("14", "report_decide", "bgh", {"id": vid, "quyet_dinh": "Đã duyệt"}).status == 409, "duyệt bản nháp"
    sent = c.act("14", "report_send", "vp", {"id": vid})
    assert sent.status == 200
    assert c.act("14", "report_send", "vp", {"id": vid}).status == 409, "gửi hai lần"
    assert c.act("14", "report_edit", "vp", {"id": vid}).status == 409, "đang chờ duyệt không sửa được"
    assert c.act("14", "report_decide", "bgh", {"id": vid, "quyet_dinh": "Yêu cầu bổ sung"}).status == 409, "cần nội dung"
    assert c.act("14", "report_decide", "bgh", {"id": vid, "quyet_dinh": "Yêu cầu bổ sung", "noi_dung": "Thiếu lớp C"}).status == 200
    assert h.db.scalar("SELECT trang_thai FROM PHIEN_BAN_BAO_CAO WHERE id=?", vid) == "Yêu cầu bổ sung"
    assert c.act("14", "report_decide", "bgh", {"id": vid, "quyet_dinh": "Đã duyệt"}).status == 409, "đã yêu cầu bổ sung"
    new = c.act("14", "report_edit", "vp", {"id": vid, "ghi_chu": "Bổ sung"})
    assert new.status == 200 and new.json["id"] != vid, "sau yêu cầu bổ sung phải sinh phiên mới"
    assert c.act("14", "report_send", "vp", {"id": new.json["id"]}).status == 200
    assert c.act("14", "report_decide", "deputy", {"id": new.json["id"], "quyet_dinh": "Đã duyệt"}).status == 200
    assert h.db.scalar("SELECT trang_thai FROM PHIEN_BAN_BAO_CAO WHERE id=?", new.json["id"]) == "Đã duyệt"


def test_report_duplicate_periodic_for_same_scope_is_rejected(h):
    assert report(h).status == 200
    before = h.db.snapshot()
    assert report(h).status == 409
    assert h.db.snapshot() == before
    assert report(h, ky="2026-11").status == 200


@pytest.mark.parametrize("role,fields,expected", [
    ("vp", {"loai": "CC"}, 403), ("vp", {"loai": "THU"}, 403), ("kt", {"loai": "SS"}, 403), ("bep", {"loai": "THU"}, 403),
    ("gv", {"loai": "CC", "pham_vi": "Toàn trường"}, 403),   # giáo viên chỉ lập theo lớp
    ("gv", {"loai": "CC", "pham_vi": "B"}, 403),             # lớp không được giao
    ("gv2", {"loai": "CC", "pham_vi": "A"}, 403),
    ("gv", {"loai": "CC", "pham_vi": "A"}, 200),
    ("gv", {"loai": "CC", "pham_vi": "ZZ"}, 409),            # lớp không tồn tại
    ("vp", {"ky": "2026-13"}, 400), ("vp", {"ky": "26-10"}, 400), ("vp", {"loai": "XX"}, 400),
    ("vp", {"hinh_thuc": "Hàng năm"}, 400),
])
def test_report_scope_by_department_and_class(h, role, fields, expected):
    r = report(h, role, **fields)
    assert r.status == expected, f"{role} {fields} -> {r.status} {r.text[:90]}"


def test_adhoc_report_requires_event_and_is_unique_per_event(h):
    assert report(h, hinh_thuc="Đột xuất").status == 409, "thiếu mã và nội dung sự việc"
    ok = report(h, hinh_thuc="Đột xuất", ma_su_viec="sv01", su_viec="Dịch bệnh")
    assert ok.status == 200
    assert h.db.scalar("SELECT ma_su_viec FROM BAO_CAO ORDER BY id DESC LIMIT 1") == "SV01", "mã sự việc chuẩn hóa chữ hoa"
    assert report(h, hinh_thuc="Đột xuất", ma_su_viec="SV01", su_viec="Khác").status == 409
    assert report(h, hinh_thuc="Đột xuất", ma_su_viec="SV02", su_viec="Khác", han_rieng="2026-13-01").status == 400


def test_report_belongs_to_creator_and_unknown_ids(h):
    vid = report(h).json["id"]
    other = h.client.act("14", "report_send", "kt", {"id": vid})
    assert other.status == 403, f"người khác bộ phận gửi báo cáo của giáo vụ ({other.status})"
    assert h.client.act("14", "report_edit", "kt", {"id": vid}).status == 403
    assert h.client.act("14", "report_send", "vp", {"id": 999999}).status == 404
    assert h.client.act("14", "report_edit", "vp", {"id": 999999}).status == 404
    assert h.client.act("14", "report_decide", "bgh", {"id": 999999, "quyet_dinh": "Đã duyệt"}).status == 404


def test_report_send_flags_late_submission_after_deadline(h):
    vid = report(h, hinh_thuc="Đột xuất", ma_su_viec="TRE", su_viec="Nộp muộn", han_rieng="2026-10-11").json["id"]
    h.client.act("14", "report_send", "vp", {"id": vid})
    assert h.db.scalar("SELECT tre_han FROM PHIEN_BAN_BAO_CAO WHERE id=?", vid) == 1
    vid2 = report(h, hinh_thuc="Đột xuất", ma_su_viec="DUNG", su_viec="Đúng hạn", han_rieng="2026-10-12").json["id"]
    h.client.act("14", "report_send", "vp", {"id": vid2})
    assert h.db.scalar("SELECT tre_han FROM PHIEN_BAN_BAO_CAO WHERE id=?", vid2) == 0, "gửi đúng ngày hạn không bị trễ"


def test_report_snapshot_value_matches_source_and_flags_stale_after_change(h):
    c = h.client
    vid = report(h, "kt", loai="THU").json["id"]
    assert c.act("14", "report_send", "kt", {"id": vid}).status == 200
    assert c.act("14", "report_decide", "bgh", {"id": vid, "quyet_dinh": "Đã duyệt"}).status == 200
    value = h.db.scalar("SELECT gia_tri FROM ANH_CHUP WHERE phien=?", vid)
    assert c.act("13", "receipt", "kt", {"tre": 1, "so_bien_lai": "BC-1", "so_tien": 1_000, "phuong_thuc": "Tiền mặt"}).status == 200
    assert h.db.scalar("SELECT trang_thai FROM PHIEN_BAN_BAO_CAO WHERE id=?", vid) == "Cần cập nhật", \
        f"nguồn đổi (giá trị đã chụp {value}) nhưng báo cáo đã duyệt không bị đánh dấu"


def test_report_cannot_be_approved_by_its_author(h):
    """Người lập và duyệt phải khác nhau: vp không có quyền duyệt (403); bgh lập thay sẽ không có vai trò lập."""
    vid = report(h).json["id"]
    h.client.act("14", "report_send", "vp", {"id": vid})
    assert h.client.act("14", "report_decide", "vp", {"id": vid, "quyet_dinh": "Đã duyệt"}).status == 403
    assert h.client.act("14", "report_decide", "bgh", {"id": vid, "quyet_dinh": "Khác"}).status == 400
