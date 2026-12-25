"""L5g - Mở lớp năm học mới (MH-05): lập hồ sơ, xử lý dòng chuyển tiếp, hai quyết định liên kết (MH-05 + MH-07) và kích hoạt."""
import pytest

DAY = "2026-10-12"
START = "2027-09-01"


def opening(h, role="vp", **changes):
    body = {"ma": "ML-1", "ma_lop": "A2", "nam_hoc": "2027-2028", "nhom_tuoi": "4-5 tuổi", "chi_tieu": 30,
            "ngay_hieu_luc": START, "lopNguon": 1}
    body.update(changes)
    return h.client.act("05", "opening", role, {k: v for k, v in body.items() if v is not None}, date=DAY)


def lines(h, oid):
    return h.db.rows("SELECT id,tre,xu_ly,lopDich,xepLop FROM DONG_MO_LOP WHERE moLop=? ORDER BY id", oid)


def settle_seed_leavers(h, oid):
    """Trẻ 1 chuyển lớp B (20/10/2026) và trẻ 2 thôi học (01/11/2026) không còn ở lớp nguồn: xử lý dòng trước khi trình."""
    by_child = {x["tre"]: x["id"] for x in lines(h, oid)}
    assert h.client.act("05", "opening_line", "vp", {"id": by_child[1], "xu_ly": "Bảo lưu", "ghi_chu": "Đã chuyển lớp B"}, date=DAY).status == 200
    assert h.client.act("05", "opening_line", "vp", {"id": by_child[2], "xu_ly": "Thôi học", "ghi_chu": "Đã thôi học"}, date=DAY).status == 200


def submit(h, oid):
    return h.client.act("05", "opening_submit", "vp", {"id": oid}, date=DAY)


def decide(h, oid, decision="Đã duyệt", number="QD-27", role="bgh", **extra):
    body = {"id": oid, "quyet_dinh": decision, **extra}
    if number:
        body["so_quyet_dinh"] = number
    return h.client.act("05", "opening_decide", role, body, date=DAY)


def prepared(h, **changes):
    oid = opening(h, **changes).json["id"]
    settle_seed_leavers(h, oid)
    return oid


def activate(h):
    """Lập, trình, duyệt cả hai quyết định. Trả về id hồ sơ."""
    oid = prepared(h)
    sub = submit(h, oid)
    assert sub.status == 200, sub
    assert decide(h, oid).status == 200
    plan = sub.json["phuongAn"]
    r = h.client.act("07", "plan_decide", "bgh", {"id": plan, "quyet_dinh": "Đã duyệt"}, date=DAY)
    assert r.status == 200, r
    return oid


# ---------- lập hồ sơ ----------
def test_create_opening_copies_roster_and_creates_class(h):
    r = opening(h)
    assert r.status == 200 and r.json["so_tre"] == 8 and r.json["gvcn"] == 1
    row = h.db.row("SELECT * FROM MO_LOP WHERE id=?", r.json["id"])
    assert (row["trang_thai"], row["lopNguon"], row["ngay_hieu_luc"], row["nguoi_lap"]) == ("Nháp", 1, START, 7)
    assert h.db.scalar("SELECT nam_hoc FROM LOP WHERE id=?", r.json["lop"]) == "2027-2028"
    assert {x["tre"] for x in lines(h, r.json["id"])} == set(range(1, 9))


@pytest.mark.parametrize("start,ok", [("2026-10-12", False), ("2026-10-11", False),
                                      ("2027-07-31", False), ("2027-08-01", True), ("2027-08-02", True)])
def test_effective_date_after_business_day_and_inside_school_year(h, start, ok):
    """Ngày hiệu lực phải sau ngày nghiệp vụ và nằm trong năm học đã duyệt (2027-2028 hiệu lực từ 2027-08-01)."""
    assert (opening(h, ngay_hieu_luc=start).status == 200) == ok


@pytest.mark.parametrize("year,ok", [("2026-2027", False), ("2025-2026", False), ("2027-2028", True)])
def test_source_class_must_be_from_an_earlier_school_year(h, year, ok):
    r = opening(h, nam_hoc=year)
    assert (r.status == 200) == ok, f"{year}: {r.status} {r.text[:80]}"


def test_create_opening_without_source_has_empty_roster(h):
    r = opening(h, lopNguon=None, gvcn=1)
    assert r.status == 200 and r.json["so_tre"] == 0


def test_other_homeroom_than_source_requires_reason(h):
    assert opening(h, gvcn=2).status == 409
    assert opening(h, gvcn=2, ly_do="Điều chuyển theo kế hoạch").status == 200


@pytest.mark.parametrize("fields", [{"lopNguon": 999999}, {"nhom_tuoi": "Không có"}, {"nam_hoc": "2099-2100"},
                                    {"chi_tieu": 0}, {"chi_tieu": 36}, {"gvcn": 999999}, {"ma_lop": "A"}])
def test_invalid_opening_fields_rejected_atomically(h, fields):
    before = h.db.snapshot()
    r = opening(h, **fields)
    assert r.status in (400, 404, 409), f"{fields} -> {r.status}"
    assert h.db.snapshot() == before, "hồ sơ lỗi không được để lại lớp hoặc dòng dở dang"


def test_duplicate_opening_code_rejected(h):
    assert opening(h).status == 200
    before = h.db.snapshot()
    assert opening(h, ma_lop="A3").status == 409
    assert h.db.snapshot() == before


# ---------- xử lý dòng ----------
def edit_line(h, line, **body):
    return h.client.act("05", "opening_line", "vp", {"id": line, **body}, date=DAY)


def test_line_handling_rules(h):
    oid = opening(h).json["id"]
    line = lines(h, oid)[0]["id"]
    assert edit_line(h, line, xu_ly="Bảo lưu").status == 409, "không chuyển tiếp phải có căn cứ"
    assert edit_line(h, line, xu_ly="Bảo lưu", ghi_chu="  ").status == 409
    assert edit_line(h, line, xu_ly="Bảo lưu", ghi_chu="Gia đình xin bảo lưu").status == 200
    assert edit_line(h, line, xu_ly="Chuyển lớp").status == 409, "chuyển lớp cần lớp đích"
    assert edit_line(h, line, xu_ly="Chuyển tiếp", lopDich=2).status == 409, "chuyển tiếp không có lớp đích"
    own_class = lines(h, oid) and h.db.scalar("SELECT lop FROM MO_LOP WHERE id=?", oid)
    assert edit_line(h, line, xu_ly="Chuyển lớp", lopDich=own_class, ghi_chu="Tự chuyển").status == 409, "lớp đích không được là lớp mới"
    assert edit_line(h, line, xu_ly="Chuyển lớp", lopDich=999999, ghi_chu="x").status in (404, 409)
    assert edit_line(h, line, xu_ly="Chuyển lớp", lopDich=2, ghi_chu="Đổi sang lớp B").status == 200
    assert edit_line(h, line, xu_ly="Bảo lưu", ghi_chu="Gia đình xin bảo lưu").status == 200
    assert edit_line(h, line, xu_ly="Khác").status == 400
    assert edit_line(h, 999999, xu_ly="Chuyển tiếp").status == 404
    assert h.db.scalar("SELECT xu_ly FROM DONG_MO_LOP WHERE id=?", line) == "Bảo lưu"


def test_only_office_can_edit_lines_and_only_in_draft(h):
    oid = prepared(h)
    line = lines(h, oid)[0]["id"]
    for role in ("bgh", "kt", "gv"):
        assert h.client.act("05", "opening_line", role, {"id": line, "xu_ly": "Chuyển tiếp"}, date=DAY).status == 403
    assert submit(h, oid).status == 200
    assert edit_line(h, line, xu_ly="Chuyển tiếp").status == 409, "hồ sơ chờ duyệt không được sửa"


# ---------- trình và duyệt ----------
def test_submit_twice_and_capacity_boundary(h):
    oid = prepared(h, chi_tieu=6)
    ok = submit(h, oid)
    assert ok.status == 200 and ok.json["phuongAn"]
    assert submit(h, oid).status == 409, "đã trình"
    small = opening(h, ma="ML-2", ma_lop="A3", chi_tieu=5)
    assert small.status == 200
    settle_seed_leavers(h, small.json["id"])
    over = submit(h, small.json["id"])
    assert over.status == 409, "6 trẻ chuyển tiếp vượt chỉ tiêu 5"
    assert h.db.scalar("SELECT trang_thai FROM MO_LOP WHERE id=?", small.json["id"]) == "Nháp"
    assert h.db.scalar("SELECT count(*) FROM LICH_SU_XEP_LOP WHERE tu_ngay=?", START) == 0


def test_child_no_longer_in_source_class_blocks_submission(h):
    """Seed: trẻ T01 chuyển lớp B và T02 thôi học trước ngày hiệu lực. Để nguyên 'Chuyển tiếp' thì không được trình."""
    oid = opening(h).json["id"]
    r = submit(h, oid)
    assert r.status == 409 and "T01" in r.json["error"] and "T02" in r.json["error"]
    assert h.db.scalar("SELECT trang_thai FROM MO_LOP WHERE id=?", oid) == "Nháp"
    assert h.db.scalar("SELECT phuongAn FROM MO_LOP WHERE id=?", oid) is None, "lỗi trình không được tạo phương án GVCN"


@pytest.mark.parametrize("fields,status", [
    ({"number": None}, 400), ({"number": ""}, 400), ({"decision": "Từ chối"}, 400), ({"decision": "Khác"}, 400),
])
def test_decision_validation(h, fields, status):
    oid = prepared(h)
    submit(h, oid)
    r = decide(h, oid, fields.get("decision", "Đã duyệt"), fields.get("number", "QD-1") if "number" in fields else "QD-1")
    assert r.status in (status, 409), f"{fields} -> {r.status} {r.text[:80]}"
    assert h.db.scalar("SELECT trang_thai FROM MO_LOP WHERE id=?", oid) == "Chờ duyệt"


def test_cannot_decide_draft_or_unknown_or_without_permission(h):
    oid = prepared(h)
    assert decide(h, oid).status == 409, "chưa trình"
    assert decide(h, 999999).status == 404
    submit(h, oid)
    for role in ("vp", "kt", "gv", "bep"):
        assert decide(h, oid, role=role).status == 403


def test_return_for_revision_needs_reason_and_goes_back_to_draft(h):
    oid = prepared(h)
    submit(h, oid)
    assert decide(h, oid, "Từ chối", number=None).status in (400, 409)
    ok = decide(h, oid, "Từ chối", number=None, y_kien="Bổ sung căn cứ")
    assert ok.status == 200
    row = h.db.row("SELECT trang_thai,y_kien,luc_trinh FROM MO_LOP WHERE id=?", oid)
    assert (row["trang_thai"], row["y_kien"], row["luc_trinh"]) == ("Nháp", "Bổ sung căn cứ", None)
    assert edit_line(h, lines(h, oid)[0]["id"], xu_ly="Chuyển tiếp").status == 200


def test_opening_waits_for_homeroom_decision_then_activates_once(h):
    oid = prepared(h)
    sub = submit(h, oid)
    ok = decide(h, oid)
    assert ok.status == 200 and ok.json["van_hanh"] is False and "MH-07" in ok.json["warning"]
    assert h.db.scalar("SELECT luc_kich_hoat FROM MO_LOP WHERE id=?", oid) is None
    assert h.db.scalar("SELECT count(*) FROM LICH_SU_XEP_LOP WHERE tu_ngay=?", START) == 0, "chưa đủ hai quyết định"
    assert decide(h, oid).status == 409, "duyệt lần hai"
    h.client.act("07", "plan_decide", "bgh", {"id": sub.json["phuongAn"], "quyet_dinh": "Đã duyệt"}, date=DAY)
    assert h.db.scalar("SELECT luc_kich_hoat FROM MO_LOP WHERE id=?", oid) is not None
    assert h.db.scalar("SELECT count(*) FROM LICH_SU_XEP_LOP WHERE tu_ngay=? AND loai='Chuyển lớp'", START) == 6, \
        "6 trẻ chuyển tiếp; trẻ bảo lưu T01 được ghi riêng, trẻ T02 đã thôi học không ghi thêm"


def test_activation_keeps_previous_year_history_untouched(h):
    cols = "tre,lop,loai,tu_ngay,luc_ghi,ly_do,quyet_dinh"
    before = h.db.rows(f"SELECT {cols},den_ngay FROM LICH_SU_XEP_LOP WHERE tu_ngay<? ORDER BY id", START)
    activate(h)
    after = h.db.rows(f"SELECT {cols},den_ngay FROM LICH_SU_XEP_LOP WHERE tu_ngay<? ORDER BY id", START)
    assert [{k: v for k, v in r.items() if k != "den_ngay"} for r in after] == [{k: v for k, v in r.items() if k != "den_ngay"} for r in before]
    for old_row, new_row in zip(before, after):
        assert new_row["den_ngay"] == old_row["den_ngay"] or (old_row["den_ngay"] is None and new_row["den_ngay"] == START), \
            "chỉ được đóng dòng đang mở tại ngày hiệu lực, không đổi ngày kết thúc của dòng khác"
    placed = h.db.rows("SELECT tre,lop,tu_ngay FROM LICH_SU_XEP_LOP WHERE tu_ngay=?", START)
    assert {p["tre"] for p in placed} == {1} | set(range(3, 9))
    assert len({p["lop"] for p in placed if p["tre"] != 1}) == 1


def test_activation_with_mixed_line_kinds(h):
    oid = prepared(h)
    ls = [x for x in lines(h, oid) if x["tre"] not in (1, 2)]
    assert edit_line(h, ls[0]["id"], xu_ly="Bảo lưu", ghi_chu="Xin bảo lưu").status == 200
    assert edit_line(h, ls[1]["id"], xu_ly="Thôi học", ghi_chu="Chuyển trường").status == 200
    sub = submit(h, oid)
    decide(h, oid)
    h.client.act("07", "plan_decide", "bgh", {"id": sub.json["phuongAn"], "quyet_dinh": "Đã duyệt"}, date=DAY)
    kinds = {r["tre"]: r["loai"] for r in h.db.rows("SELECT tre,loai FROM LICH_SU_XEP_LOP WHERE tu_ngay=?", START)}
    assert (kinds[ls[0]["tre"]], kinds[ls[1]["tre"]]) == ("Bảo lưu", "Thôi học")
    lop = h.db.scalar("SELECT id FROM LOP WHERE ma='A2'")
    assert h.db.scalar("SELECT count(*) FROM LICH_SU_XEP_LOP WHERE tu_ngay=? AND lop=?", START, lop) == 4


def test_opening_actions_denied_for_wrong_roles(h):
    for role in ("bgh", "kt", "gv", "bep"):
        assert opening(h, role=role).status == 403
