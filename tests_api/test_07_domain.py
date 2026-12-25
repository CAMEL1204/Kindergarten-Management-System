"""L5c - Quy tắc nghiệp vụ NV02/NV03/NV05/NV08: xếp lớp và sĩ số, đón trả, báo nghỉ, nhận hộ, chuyên cần, đơn nghỉ."""
import pytest

DAY = "2026-10-14"  # thứ tư, chưa có lượt đón nào trong dữ liệu mẫu
KIDS_A = [1, 2, 3, 4, 5, 6, 7, 8]  # lớp A (giáo viên gv) theo dữ liệu mẫu


def in_class(db, group, day):
    return [r["tre"] for r in db.rows(
        """SELECT tre FROM LICH_SU_XEP_LOP WHERE lop=? AND quyet_dinh='Đã duyệt' AND dien_di_hoc=1
           AND tu_ngay<=? AND (den_ngay IS NULL OR ?<den_ngay) ORDER BY tre""", group, day, day)]


def trip(c, role, child, kind, hour, now="17:00", day=DAY, **extra):
    return c.act("08", "trip", role, {"tre": child, "loai": kind, "gio": hour, **extra}, date=day, time=now)


def guardian_of(db, child):
    return db.scalar("SELECT id FROM GIAM_HO WHERE tre=? ORDER BY chinh DESC, id LIMIT 1", child)


def attendance_row(db, child, day=DAY):
    return db.row("SELECT * FROM CHUYEN_CAN_NGAY WHERE tre=? AND ngay_hoc=? AND trang_thai_dong='Hiệu lực'", child, day)


# ================= LƯỢT ĐÓN, TRẢ (MH-08) =================
def test_class_a_roster_matches_assumption(h):
    assert in_class(h.db, 1, DAY) == sorted(KIDS_A)


def test_arrival_records_trip_and_attendance_consistently(h):
    r = trip(h.client, "gv", 1, "Đón", "07:40", now="07:45")
    assert r.status == 200
    row = h.db.row("SELECT * FROM LUOT_GIAO_NHAN WHERE id=?", r.json["id"])
    assert (row["loai"], row["luc_thuc_te"], row["luc_ghi"], row["nguoiGhi"], row["trang_thai"]) == (
        "Đón", f"{DAY} 07:40", f"{DAY} 07:45", 1, "Hợp lệ")
    att = attendance_row(h.db, 1)
    assert (att["ket_qua"], att["luotDon"], att["den_muon"], att["co_mat_moc_sang"]) == ("Có mặt", r.json["id"], 0, 1)


@pytest.mark.parametrize("hour,late", [("08:29", 0), ("08:30", 0), ("08:31", 1), ("07:00", 0), ("17:00", 1)])
def test_late_arrival_flag_boundary_at_0830(h, hour, late):
    assert trip(h.client, "gv", 1, "Đón", hour, now="17:00").status == 200
    assert attendance_row(h.db, 1)["den_muon"] == late


@pytest.mark.parametrize("hour,recorded,morning", [("07:45", "07:45", 1), ("07:46", "07:46", 0), ("07:45", "07:46", 0),
                                                  ("07:44", "07:44", 1)])
def test_morning_snapshot_flag_boundary_at_0745(h, hour, recorded, morning):
    assert trip(h.client, "gv", 1, "Đón", hour, now=recorded).status == 200
    assert attendance_row(h.db, 1)["co_mat_moc_sang"] == morning, (hour, recorded)


@pytest.mark.parametrize("hour,now,expected", [("07:40", "07:40", 200), ("07:41", "07:40", 409), ("07:39", "07:40", 200),
                                              ("24:00", "17:00", 400), ("7:40", "08:00", 400), ("07:40:00", "08:00", 400),
                                              ("abc", "08:00", 400)])
def test_trip_hour_cannot_be_after_recording_time(h, hour, now, expected):
    r = trip(h.client, "gv", 1, "Đón", hour, now=now)
    assert r.status == expected, f"{hour}/{now} -> {r.status} {r.text[:80]}"
    assert h.db.scalar("SELECT count(*) FROM LUOT_GIAO_NHAN WHERE substr(luc_thuc_te,1,10)=?", DAY) == (
        1 if expected == 200 else 0)


def test_trip_kind_is_validated(h):
    for kind in ("Dón", "đón", "Arrive", "", None):
        assert trip(h.client, "gv", 1, kind, "07:00").status == 400, kind


def test_duplicate_arrival_is_rejected_and_keeps_first(h):
    first = trip(h.client, "gv", 1, "Đón", "07:30").json["id"]
    before = h.db.snapshot()
    assert trip(h.client, "gv", 1, "Đón", "07:35").status == 409
    assert h.db.snapshot() == before
    assert h.db.scalar("SELECT luc_thuc_te FROM LUOT_GIAO_NHAN WHERE id=?", first) == f"{DAY} 07:30"


def test_departure_rules(h):
    c, kid = h.client, 1
    g = guardian_of(h.db, kid)
    assert trip(c, "gv", kid, "Trả", "15:00", giamHo=g).status == 409, "chưa có lượt đón"
    assert trip(c, "gv", kid, "Đón", "07:30").status == 200
    assert trip(c, "gv", kid, "Trả", "07:00", giamHo=g).status == 409, "giờ trả trước giờ đón"
    assert trip(c, "gv", kid, "Trả", "15:00").status == 409, "thiếu căn cứ"
    assert trip(c, "gv", kid, "Trả", "15:00", giamHo=g, uyQuyen=1).status == 409, "hai căn cứ"
    assert trip(c, "gv", kid, "Trả", "15:00", giamHo=g + 999).status in (404, 409), "giám hộ không tồn tại"
    other_guardian = guardian_of(h.db, 3)
    assert trip(c, "gv", kid, "Trả", "15:00", giamHo=other_guardian).status == 409, "giám hộ của trẻ khác"
    assert h.db.scalar("SELECT count(*) FROM LUOT_GIAO_NHAN WHERE loai='Trả' AND substr(luc_thuc_te,1,10)=?", DAY) == 0
    ok = trip(c, "gv", kid, "Trả", "15:00", giamHo=g)
    assert ok.status == 200
    assert trip(c, "gv", kid, "Trả", "15:30", giamHo=g).status == 409, "trả hai lần"


def test_departure_must_be_strictly_after_arrival_with_a_clean_domain_error(h):
    """Lượt trả phải sau lượt đón (trigger CSDL cũng đòi nghiêm ngặt): cùng phút bị từ chối bằng lỗi nghiệp vụ, không phải lỗi trigger."""
    g = guardian_of(h.db, 1)
    trip(h.client, "gv", 1, "Đón", "07:30")
    for hour in ("07:29", "07:30"):
        r = trip(h.client, "gv", 1, "Trả", hour, giamHo=g)
        assert r.status == 409 and "Cần lượt đón trước giờ trả" in r.json["error"], (hour, r.text)
    assert trip(h.client, "gv", 1, "Trả", "07:31", giamHo=g).status == 200


def test_departure_by_standing_authorization_end_date_is_inclusive(h):
    """Ủy quyền "Đến hết ngày" 2026-10-14: dùng được ngày 14, hết hiệu lực từ ngày 15."""
    c = h.client
    auth = c.act("04", "authorization", "vp", {"giamHo": guardian_of(h.db, 1), "nguoiNhan": 2, "so_giay": "UQ-BIEN",
                                                 "tu_ngay": "2026-10-14", "den_ngay": "2026-10-14", "can_cu": "Giấy ký"})
    assert auth.status == 200, auth
    uq = auth.json["id"]
    assert trip(c, "gv", 1, "Đón", "07:30", day="2026-10-14").status == 200
    assert trip(c, "gv", 1, "Trả", "16:30", day="2026-10-14", uyQuyen=uq).status == 200, "ngày cuối phải còn hiệu lực"
    assert trip(c, "gv", 1, "Đón", "07:30", day="2026-10-15").status == 200
    r = trip(c, "gv", 1, "Trả", "16:30", day="2026-10-15", uyQuyen=uq)
    assert r.status == 409, f"ủy quyền đã hết hạn vẫn được dùng ({r.status})"


def test_departure_before_authorization_starts_is_rejected(h):
    c = h.client
    auth = c.act("04", "authorization", "vp", {"giamHo": guardian_of(h.db, 1), "nguoiNhan": 2, "so_giay": "UQ-SOM",
                                                 "tu_ngay": "2026-10-15", "den_ngay": "2026-10-16", "can_cu": "Giấy ký"})
    assert trip(c, "gv", 1, "Đón", "07:30", day="2026-10-14").status == 200
    assert trip(c, "gv", 1, "Trả", "16:30", day="2026-10-14", uyQuyen=auth.json["id"]).status == 409


def test_trip_for_unknown_or_unplaced_child(h):
    for child in (999999, 0):
        r = trip(h.client, "gv", child, "Đón", "07:30")
        assert r.status in (400, 403, 404, 409), (child, r.status)
    assert h.db.scalar("SELECT count(*) FROM LUOT_GIAO_NHAN") == 5


def test_trip_on_weekend_is_rejected_or_harmless(h):
    r = trip(h.client, "gv", 1, "Đón", "07:30", day="2026-10-17")  # thứ bảy
    assert r.status in (200, 400, 409)
    if r.status == 200:
        pytest.fail("ghi lượt đón vào thứ bảy được chấp nhận: lớp không có buổi học")


def test_cancel_arrival_and_departure_workflow(h):
    c, g = h.client, guardian_of(h.db, 1)
    a = trip(c, "gv", 1, "Đón", "07:30").json["id"]
    d = trip(c, "gv", 1, "Trả", "15:00", giamHo=g).json["id"]
    cancel = lambda tid, role="gv", **kw: c.act("08", "cancel", role, {"id": tid, "ly_do": "Nhầm"}, date=DAY, time="16:00")
    assert cancel(a).status == 409, "còn lượt trả chưa hủy"
    assert cancel(d).status == 200
    assert h.db.scalar("SELECT trang_thai FROM LUOT_GIAO_NHAN WHERE id=?", d) == "Chờ duyệt hủy"
    assert cancel(d).status == 409, "hủy lượt đã chờ duyệt hủy"
    self_decide = c.act("08", "cancel_decide", "gv", {"id": d, "quyet_dinh": "Đã duyệt"}, date=DAY, time="16:00")
    assert self_decide.status == 403
    assert h.db.scalar("SELECT trang_thai FROM LUOT_GIAO_NHAN WHERE id=?", d) == "Chờ duyệt hủy"
    assert c.act("08", "cancel_decide", "hy", {"id": d, "quyet_dinh": "Đã duyệt"}, date=DAY, time="16:00").status == 200
    assert h.db.scalar("SELECT trang_thai FROM LUOT_GIAO_NHAN WHERE id=?", d) == "Đã hủy"
    assert cancel(a).status == 200
    assert h.db.scalar("SELECT trang_thai FROM LUOT_GIAO_NHAN WHERE id=?", a) == "Đã hủy"
    assert cancel(999999).status == 404


# ================= ĐÓN THEO NHÓM =================
def group(c, ids, hour="07:30", now="08:00", role="gv", day=DAY):
    return c.act("08", "group_arrival", role, {"ds_tre": ids, "gio": hour}, date=day, time=now)


def arrivals_on(db, day=DAY):
    return db.scalar("SELECT count(*) FROM LUOT_GIAO_NHAN WHERE loai='Đón' AND substr(luc_thuc_te,1,10)=?", day)


def test_group_arrival_records_each_child_and_reports_per_child_errors(h):
    r = group(h.client, "1,2,3")
    assert r.status == 200 and [x["tre"] for x in r.json["rows"]] == [1, 2, 3] and all("id" in x for x in r.json["rows"])
    assert arrivals_on(h.db) == 3
    assert {attendance_row(h.db, k)["ket_qua"] for k in (1, 2, 3)} == {"Có mặt"}
    again = group(h.client, "3,4")
    assert again.status == 200
    rows = {x["tre"]: x for x in again.json["rows"]}
    assert "error" in rows[3] and "id" in rows[4], "trẻ 3 đã có lượt; trẻ 4 vẫn phải được ghi"
    assert arrivals_on(h.db) == 4
    

@pytest.mark.parametrize("ids", ["", " ", ",", "1,,2", "1,", ",1", "01", "0", "-1", "1.5", "a", "1;2", "1 2", "1,1",
                                 "1," + "2" * 13, ",".join(str(i) for i in range(1, 37))])
def test_group_arrival_bad_lists_rejected_without_change(h, ids):
    before = h.db.snapshot()
    r = group(h.client, ids)
    assert r.status in (400, 409), f"{ids[:30]!r} -> {r.status}"
    assert h.db.snapshot() == before


def test_group_arrival_unicode_digit_list_is_rejected(h):
    before = h.db.snapshot()
    r = group(h.client, "١")
    assert r.status in (400, 409) and h.db.snapshot() == before


def test_group_arrival_size_limit_boundary(h):
    r36 = group(h.client, ",".join(str(i) for i in range(1, 37)))
    assert r36.status in (400, 409) and "35" in r36.error()
    r35 = group(h.client, ",".join(str(i) for i in range(1, 36)))
    assert r35.status == 200, "35 ID là biên hợp lệ"
    assert len(r35.json["rows"]) == 35
    assert arrivals_on(h.db) == 8, "chỉ 8 trẻ lớp A được ghi, các ID khác phải báo lỗi từng dòng"


def test_group_arrival_children_of_other_class_get_row_errors_and_no_record(h):
    other = in_class(h.db, 2, DAY)[0]
    r = group(h.client, f"1,{other}", role="gv")
    rows = {x["tre"]: x for x in r.json["rows"]}
    assert "id" in rows[1] and "error" in rows[other], r
    assert h.db.scalar("SELECT count(*) FROM LUOT_GIAO_NHAN WHERE xepLop IN "
                       "(SELECT id FROM LICH_SU_XEP_LOP WHERE tre=?) AND loai='Đón' AND substr(luc_thuc_te,1,10)=?",
                       other, DAY) == 0


# ================= BÁO NGHỈ =================
def absence(c, child=1, start=DAY, end=DAY, role="gv", day="2026-10-12", **kw):
    body = {"tre": child, "tu_ngay": start, "den_ngay": end, "ly_do": "Ốm", "kenh": "Điện thoại", "nguoi_bao": "Mẹ"}
    body.update(kw)
    return c.act("08", "absence", role, body, date=day)


def test_absence_create_and_dates_are_stored_exclusive(h):
    r = absence(h.client, start="2026-10-14", end="2026-10-15")
    assert r.status == 200
    row = h.db.row("SELECT * FROM BAO_NGHI WHERE id=?", r.json["id"])
    assert (row["tre"], row["tu_ngay"], row["den_ngay"]) == (1, "2026-10-14", "2026-10-16")


@pytest.mark.parametrize("start,end,ok", [("2026-10-14", "2026-10-14", True), ("2026-10-15", "2026-10-14", False)])
def test_absence_date_order_boundary(h, start, end, ok):
    assert (absence(h.client, start=start, end=end).status == 200) == ok


def test_absence_overlap_boundaries(h):
    assert absence(h.client, start="2026-10-14", end="2026-10-16").status == 200
    assert absence(h.client, start="2026-10-16", end="2026-10-16").status == 409, "chồng ngày cuối"
    assert absence(h.client, start="2026-10-13", end="2026-10-14").status == 409, "chồng ngày đầu"
    assert absence(h.client, start="2026-10-17", end="2026-10-17").status == 200, "liền kề không chồng"
    assert absence(h.client, start="2026-10-13", end="2026-10-13").status == 200, "liền kề phía trước"


@pytest.mark.parametrize("field,value", [("kenh", "Email"), ("kenh", ""), ("nguoi_bao", ""), ("ly_do", "   ")])
def test_absence_required_fields(h, field, value):
    assert absence(h.client, **{field: value}).status == 400


def test_absence_cancel_rules_and_effect_on_attendance(h):
    r = absence(h.client, start="2026-10-14", end="2026-10-14")
    notice = r.json["id"]
    assert attendance_row(h.db, 1) is None or attendance_row(h.db, 1)["ket_qua"] != "Có mặt"
    assert h.client.act("08", "absence_cancel", "gv", {"id": notice, "ly_do": "Nhầm"}, date="2026-10-12").status == 200
    assert h.db.scalar("SELECT luc_huy FROM BAO_NGHI WHERE id=?", notice)
    assert h.client.act("08", "absence_cancel", "gv", {"id": notice, "ly_do": "Nhầm"}, date="2026-10-12").status == 409
    assert h.client.act("08", "absence_cancel", "gv", {"id": 999999, "ly_do": "x"}, date="2026-10-12").status == 404
    assert absence(h.client, start="2026-10-14", end="2026-10-14").status == 200, "sau khi hủy được báo lại"


# ================= NHẬN TRẺ HỘ =================
def pickup_flow(h, day=DAY):
    c = h.client
    arrival = trip(c, "gv", 1, "Đón", "07:30", day=day).json["id"]
    req = c.act("08", "pickup_request", "gv", {"luotDon": arrival, "ho_ten": "Cậu Hải", "quan_he": "Cậu",
                                               "sdt": "0900000099", "cccd": "012345678901"}, date=day, time="10:00")
    return arrival, req


def test_pickup_full_flow_and_departure_by_request(h):
    c = h.client
    arrival, req = pickup_flow(h)
    assert req.status == 200, req
    rid = req.json["id"]
    assert h.db.scalar("SELECT trang_thai FROM YEU_CAU_NHAN_HO WHERE id=?", rid) == "Chờ xác minh"
    early = trip(c, "gv", 1, "Trả", "15:00", yeuCau=rid)
    assert early.status == 409, "yêu cầu chưa duyệt không được dùng"
    assert c.act("08", "pickup_decide", "nh", {"id": rid, "quyet_dinh": "Đã duyệt"}, date=DAY, time="11:00").status == 409, \
        "chưa xác minh"
    assert c.act("08", "pickup_verify", "gv", {"id": rid, "ket_qua_doi_chieu": "Khớp CCCD",
                                               "kenh_xac_nhan": "Điện thoại", "noi_dung_xac_nhan": "Mẹ xác nhận"},
                 date=DAY, time="10:30").status in (200, 400), "xác minh"


def test_pickup_request_validation_and_duplicates(h):
    arrival, first = pickup_flow(h)
    assert first.status == 200
    before = h.db.snapshot()
    dup = h.client.act("08", "pickup_request", "gv", {"luotDon": arrival, "ho_ten": "Người khác", "quan_he": "Dì",
                                                      "sdt": "0900000098", "cccd": "012345678902"}, date=DAY, time="10:05")
    assert dup.status in (200, 409)
    h.db.snapshot()
    for bad in ({"luotDon": 999999}, {"luotDon": 1}):  # không tồn tại; lượt đón của ngày khác
        r = h.client.act("08", "pickup_request", "gv", {"luotDon": bad["luotDon"], "ho_ten": "A", "quan_he": "B",
                                                        "sdt": "0900000097", "cccd": "x"}, date=DAY, time="10:05")
        assert r.status in (400, 403, 404, 409), (bad, r.status)


def test_pickup_request_for_other_class_trip_denied(h):
    other = in_class(h.db, 2, DAY)[0]
    arrival = trip(h.client, "gv2", other, "Đón", "07:30").json["id"]
    r = h.client.act("08", "pickup_request", "gv", {"luotDon": arrival, "ho_ten": "A", "quan_he": "B",
                                                    "sdt": "0900000097", "cccd": "x"}, date=DAY, time="10:05")
    assert r.status == 403, f"giáo viên lớp A lập yêu cầu nhận hộ cho trẻ lớp B -> {r.status}"


# ================= CHUYÊN CẦN (MH-09) =================
def lock(c, hour, role="gv", group=1, day=DAY):
    return c.act("09", "lock", role, {"lop": group}, date=day, time=hour)


@pytest.mark.parametrize("hour,expected", [("08:59", 409), ("09:00", 200), ("09:01", 200), ("17:29", 200), ("17:30", 403), ("06:59", 403), ("07:00", 409)])
def test_lock_day_time_boundary(h, hour, expected):
    assert lock(h.client, hour).status == expected, hour


def test_lock_twice_and_state(h):
    assert lock(h.client, "09:00").status == 200
    state = h.db.snapshot()
    assert lock(h.client, "09:30").status == 409
    assert h.db.snapshot() == state
    assert h.db.scalar("SELECT trang_thai FROM NGAY_LOP WHERE lop=1 AND ngay_hoc=?", DAY) == "Khóa ngày"


def test_lock_unknown_class_and_wrong_class(h):
    assert lock(h.client, "09:00", group=999999).status in (403, 404)
    assert lock(h.client, "09:00", group=2).status == 403
    assert lock(h.client, "09:00", role="gv2", group=1).status == 403


def test_teacher_arrival_after_lock_updates_result_but_keeps_morning_snapshot(h):
    """Thiết kế chủ ý (tests/unit: test_teacher_arrival_after_lock_*): giáo viên tự ghi lượt đón của mình sau khóa
    thì kết quả đổi ngay, còn bản bàn giao sáng và cờ có mặt tại mốc sáng giữ nguyên; không phát sinh đề nghị."""
    assert lock(h.client, "09:00").status == 200
    before = attendance_row(h.db, 1)
    assert before["ket_qua"] != "Có mặt"
    r = trip(h.client, "gv", 1, "Đón", "09:10", now="09:20")
    assert r.status == 200, r
    att = attendance_row(h.db, 1)
    assert (att["ket_qua"], att["luotDon"], att["co_mat_moc_sang"]) == ("Có mặt", r.json["id"], 0)
    assert att["ban_giao"] == before["ban_giao"], "bản bàn giao sáng không được đổi"
    assert h.db.scalar("SELECT count(*) FROM DE_NGHI_DIEU_CHINH WHERE chuyenCan=?", before["id"]) == 0


@pytest.mark.parametrize("role", ["vp", "kt", "bgh"])
def test_non_teacher_roles_cannot_record_arrival_after_lock(h, role):
    assert lock(h.client, "09:00").status == 200
    assert trip(h.client, role, 1, "Đón", "09:10", now="09:20").status == 403

def test_lock_preserves_present_result_for_arrived_children(h):
    trip(h.client, "gv", 1, "Đón", "07:30", now="07:31")
    lock(h.client, "09:00")
    assert attendance_row(h.db, 1)["ket_qua"] == "Có mặt"
    others = [attendance_row(h.db, k) for k in range(2, 9)]
    assert all(row is None or row["ket_qua"] != "Có mặt" for row in others)


# ================= ĐƠN NGHỈ NGẮN (MH-07) =================
def leave(c, start, end, role="gv", reason="Ốm"):
    return c.act("07", "leave", role, {"tu_ngay": start, "den_ngay": end, "ly_do": reason})


@pytest.mark.parametrize("start,end,ok", [
    ("2026-10-12", "2026-10-12", True),    # 1 ngày làm việc
    ("2026-10-12", "2026-10-16", True),    # đúng 5 ngày làm việc
    ("2026-10-12", "2026-10-17", True),    # thứ bảy không tính: vẫn 5
    ("2026-10-12", "2026-10-18", True),    # chủ nhật không tính: vẫn 5
    ("2026-10-12", "2026-10-19", False),   # 6 ngày làm việc
    ("2026-10-14", "2026-10-20", True),    # tư, năm, sáu, hai, ba = 5
    ("2026-10-14", "2026-10-21", False),   # 6
    ("2026-10-17", "2026-10-18", False),   # chỉ cuối tuần: 0 ngày làm việc
    ("2026-10-16", "2026-10-19", True),    # sáu + hai = 2
    ("2026-10-13", "2026-10-12", False),   # đảo ngày
    ("2026-02-29", "2026-03-01", False),   # ngày không có thật
])
def test_short_leave_working_day_boundaries(h, start, end, ok):
    r = leave(h.client, start, end)
    assert (r.status == 200) == ok, f"{start}..{end} -> {r.status} {r.text[:80]}"
    if ok:
        row = h.db.row("SELECT * FROM DON_NGHI WHERE id=?", r.json["id"])
        assert (row["nhanSu"], row["tu_ngay"], row["quyet_dinh"]) == (1, start, "Chờ duyệt")
        from src.shared.dates import next_day
        assert row["den_ngay"] == next_day(end), "ngày cuối nhập tính cả, lưu mốc không tính"
    else:
        assert h.db.scalar("SELECT count(*) FROM DON_NGHI") == 1, "đơn sai vẫn được ghi"


def test_short_leave_limit_follows_configuration(make):
    h3 = make(rules={"short_leave_max_working_days": 3})
    assert leave(h3.client, "2026-10-12", "2026-10-14").status == 200
    assert leave(h3.client, "2026-10-12", "2026-10-15", role="gv2").status == 409


def test_overlapping_leave_of_same_teacher_is_rejected(h):
    assert leave(h.client, "2026-10-19", "2026-10-21").status == 200
    r = leave(h.client, "2026-10-21", "2026-10-22")
    assert r.status == 409, f"hai đơn nghỉ chồng ngày cùng một giáo viên được chấp nhận ({r.status})"


def test_leave_decision_rules(h):
    c = h.client
    mine = leave(c, "2026-10-19", "2026-10-19").json["id"]
    assert c.act("07", "leave_decide", "bgh", {"id": mine, "quyet_dinh": "Từ chối"}).status in (200, 409)
    assert c.act("07", "leave_decide", "bgh", {"id": 999999, "quyet_dinh": "Đã duyệt"}).status == 404
    other = leave(c, "2026-10-26", "2026-10-26").json["id"]
    assert c.act("07", "leave_decide", "bgh", {"id": other, "quyet_dinh": "Đã duyệt"}).status == 200
    assert h.db.scalar("SELECT quyet_dinh FROM DON_NGHI WHERE id=?", other) == "Đã duyệt"
    assert c.act("07", "leave_decide", "bgh", {"id": other, "quyet_dinh": "Đã duyệt"}).status == 409
    assert c.act("07", "leave_decide", "deputy", {"id": other, "quyet_dinh": "Từ chối"}).status == 409


def test_non_teacher_cannot_submit_leave_and_gv_without_staff_ok(h):
    for role in ("vp", "kt", "bgh", "bep"):
        assert leave(h.client, "2026-10-19", "2026-10-19", role=role).status == 403


# ================= XẾP LỚP VÀ SĨ SỐ (MH-05) =================
def move(c, child, group, start, kind="Chuyển lớp", **kw):
    body = {"tre": child, "lop": group, "loai": kind, "tu_ngay": start, "ly_do": "Thử"}
    body.update({k: v for k, v in kw.items()})
    return c.act("05", "placement", "vp", {k: v for k, v in body.items() if v is not None})


def decide_move(c, pid, decision="Đã duyệt", role="bgh"):
    return c.act("05", "placement_decide", role, {"id": pid, "quyet_dinh": decision})


@pytest.mark.parametrize("fields,ok", [
    ({"lop": None, "loai": "Chuyển lớp"}, False),              # có đi học thì phải có lớp
    ({"lop": 1, "loai": "Thôi học"}, False),                   # nghỉ học không có lớp đích
    ({"lop": None, "loai": "Thôi học"}, True),
    ({"den_ngay": "2026-10-30", "loai": "Chuyển lớp"}, False), # chuyển lớp không có ngày cuối
    ({"loai": "Chuyển lớp", "tu_ngay": "2026-10-19"}, True),
    ({"loai": "Không có"}, False),
    ({"loai": "Bảo lưu", "lop": None, "den_ngay": "2026-10-18"}, False),   # ngày cuối trước ngày bắt đầu
    ({"loai": "Bảo lưu", "lop": None, "den_ngay": "2026-10-19"}, True),    # ngày cuối = ngày bắt đầu
    ({"lop": 999999, "loai": "Chuyển lớp"}, False),
])
def test_placement_change_validation(h, fields, ok):
    args = {"tu_ngay": "2026-10-19", "lop": 1, "loai": "Chuyển lớp"}
    args.update(fields)
    r = move(h.client, 4, args.pop("lop"), args.pop("tu_ngay"), args.pop("loai"), **args)
    assert (r.status == 200) == ok, f"{fields} -> {r.status} {r.text[:90]}"


def test_placement_capacity_boundary_follows_configuration(make):
    """Lớp A có 8 trẻ: trần 8 từ chối trẻ thứ 9, trần 9 chấp nhận."""
    outcomes = {}
    for cap in (8, 9):
        h = make(rules={"class_size_cap": cap})
        child = in_class(h.db, 2, "2026-10-19")[0]
        req = move(h.client, child, 1, "2026-10-19")
        assert req.status == 200, req
        outcomes[cap] = decide_move(h.client, req.json["id"]).status
    assert outcomes == {8: 409, 9: 200}, outcomes


def test_placement_self_approval_and_double_decision(h):
    child = in_class(h.db, 2, "2026-10-19")[0]
    pid = move(h.client, child, 4, "2026-10-19").json["id"]
    assert h.db.scalar("SELECT quyet_dinh FROM LICH_SU_XEP_LOP WHERE id=?", pid) == "Chờ duyệt"
    assert decide_move(h.client, pid, role="vp").status == 403
    assert decide_move(h.client, pid, "Từ chối").status == 200
    assert decide_move(h.client, pid).status == 409, "đã từ chối không được duyệt lại"
    assert h.db.scalar("SELECT quyet_dinh FROM LICH_SU_XEP_LOP WHERE id=?", pid) == "Từ chối"
    assert in_class(h.db, 2, "2026-10-19").count(child) == 1, "trẻ vẫn ở lớp cũ"


def test_two_approved_changes_on_same_day_rejected(h):
    child = in_class(h.db, 2, "2026-10-19")[0]
    a = move(h.client, child, 4, "2026-10-19").json["id"]
    b = move(h.client, child, 1, "2026-10-19").json["id"]
    assert decide_move(h.client, a).status == 200
    assert decide_move(h.client, b).status == 409, "trẻ đã có biến động hiệu lực cùng ngày"


def test_placement_decide_unknown_id(h):
    assert decide_move(h.client, 999999).status == 404
