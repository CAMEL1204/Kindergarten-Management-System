"""NV07 – Thực đơn, phản hồi bữa ăn, chốt suất, điều chỉnh và giao nhận (UC-15, UC-18, QT-SA-01..06)."""
import pytest

from cases import (APPROVE, NEXT_WEEK, REJECT, WED, arrive, attendance_of, batch, child, children_of, group, meal_adjust, meal_on,
                   move, new_menu, staff)


def details(api, key):
    """{trẻ: (có suất, lý do loại)} của một bảng chốt."""
    return {r["tre"]: (r["co_suat"], r["ly_do_loai"]) for r in api.rows(
        "SELECT c.tre,d.co_suat,d.ly_do_loai FROM CHI_TIET_SUAT d JOIN CHUYEN_CAN_NGAY c ON c.id=d.chuyenCan WHERE d.bangChot=?", key)}


def needed(api, key, role="bep"):
    return next(r["can_giao"] for r in api.panel(role, "11", "batches") if r["id"] == key)


def count(api, kind="Trưa", hour="09:15", day=WED, role="gv", code="A"):
    api.at(day, hour)
    return api.do(role, "11", "meal_count", {"lop": group(api, code), "bua": meal_on(api, day, kind)})


def approve_menu_with(api, *kinds):
    """Thay thực đơn tuần 12/10 bằng dữ liệu đủ các bữa của ngày 14/10 (dựng nền, không qua API)."""
    menu = api.value("SELECT id FROM THUC_DON WHERE tuan='2026-10-12' AND trang_thai='Đã duyệt'")
    for kind in kinds:
        if not meal_on(api, WED, kind):
            api.insert("BUA_AN", thucDon=menu, ngay=WED, bua=kind, mon="Món thử")


# ---------------------------------------------------------------- thực đơn
@pytest.mark.parametrize("week, status", [("2026-10-19", 200), ("2026-10-18", 409), ("2026-10-20", 409), ("2026-10-25", 409)])
def test_tuan_bat_dau_thu_hai(api, week, status):
    assert api.do("bep", "10", "menu", {"tuan": week}).status == status


@pytest.mark.parametrize("day, status", [("2026-10-18", 409), ("2026-10-19", 200), ("2026-10-25", 200), ("2026-10-26", 409)])
def test_bua_nam_trong_tuan(api, day, status):
    menu = api.ok("bep", "10", "menu", {"tuan": NEXT_WEEK})["id"]
    assert api.do("bep", "10", "meal", {"thucDon": menu, "ngay": day, "bua": "Trưa", "mon": "Cơm"}).status == status


def test_mot_bua_mot_ngay(api):
    menu, _ = new_menu(api)
    api.refused(409, "bep", "10", "meal", {"thucDon": menu, "ngay": NEXT_WEEK, "bua": "Trưa", "mon": "Khác"})
    api.ok("bep", "10", "meal", {"thucDon": menu, "ngay": NEXT_WEEK, "bua": "Xế", "mon": "Sữa"})


def test_trinh_thuc_don_rong(api):
    api.refused(409, "bep", "10", "menu_submit", {"id": api.ok("bep", "10", "menu", {"tuan": NEXT_WEEK})["id"]})


@pytest.mark.parametrize("step", [1, 2])
def test_thuc_don_da_trinh_khong_sua(api, step):
    menu, (meal,) = new_menu(api, step=step)
    api.refused(409, "bep", "10", "dish_edit", {"id": meal, "mon": "Khác"})
    api.refused(409, "bep", "10", "meal", {"thucDon": menu, "ngay": NEXT_WEEK, "bua": "Xế", "mon": "Khác"})


def test_tra_lai_thuc_don(api):
    """UC-18 bước 2: trả lại kèm ghi chú → Nháp, sửa rồi trình lại được."""
    menu, (meal,) = new_menu(api, step=1)
    api.refused(409, "bgh", "10", "menu_decide", {"id": menu, "quyet_dinh": REJECT})
    api.ok("bgh", "10", "menu_decide", {"id": menu, "quyet_dinh": REJECT, "ghi_chu": "Thiếu rau"})
    row = api.get("THUC_DON", menu)
    assert (row["trang_thai"], row["ghi_chu_duyet"], row["luc_duyet"]) == ("Nháp", "Thiếu rau", None)
    api.ok("bep", "10", "dish_edit", {"id": meal, "mon": "Cơm, rau"})
    api.ok("bep", "10", "menu_submit", {"id": menu})
    api.ok("td", "10", "menu_decide", {"id": menu, "quyet_dinh": APPROVE})


def test_giao_vien_chi_thay_thuc_don_da_duyet(api):
    menu, _ = new_menu(api, step=1)
    assert menu not in {r["id"] for r in api.panel("gv", "10", "menu")}
    api.ok("bgh", "10", "menu_decide", {"id": menu, "quyet_dinh": APPROVE})
    assert menu in {r["id"] for r in api.panel("gv", "10", "menu")}


@pytest.mark.parametrize("step", [0, 1])
def test_khong_thong_bao_thuc_don_chua_duyet(api, step):
    api.refused(409, "gv", "10", "announce", {"id": new_menu(api, step=step)[0], "lop": group(api, "A")})


def test_bao_giao_vien_khi_doi_mon_sau_thong_bao(api):
    """QT-SA-06: thực đơn đổi sau thông báo đầu tuần thì có cảnh báo món cũ, món mới."""
    menu, _ = new_menu(api, step=2)
    api.ok("gv", "10", "announce", {"id": menu, "lop": group(api, "A")})
    second = api.ok("bep", "10", "menu", {"tuan": NEXT_WEEK})["id"]
    api.ok("bep", "10", "meal", {"thucDon": second, "ngay": NEXT_WEEK, "bua": "Trưa", "mon": "Tôm rang"})
    api.ok("bep", "10", "menu_submit", {"id": second})
    api.ok("bgh", "10", "menu_decide", {"id": second, "quyet_dinh": APPROVE})
    rows = [r for r in api.panel("gv", "10", "changed_meals") if r["tuan"] == NEXT_WEEK]
    assert [(r["mon_cu"], r["mon_moi"]) for r in rows] == [("Cơm, thịt kho, canh rau", "Tôm rang")]


# ---------------------------------------------------------------- phản hồi, về sớm
def feedback(api, tre, leave_at="11:00", kind="Trưa", hour="08:00", **extra):
    api.at(WED, hour)
    return api.do("gv", "10", "meal_feedback", {"tre": tre, "bua": meal_on(api, WED, kind), "noi_dung": "Về sớm", "gio_ve": leave_at, **extra})


@pytest.mark.parametrize("leave_at, served", [("11:00", 0), ("12:30", 1)])
def test_ve_som_truoc_bua_khong_tinh_suat(api, leave_at, served):
    """QT-SA-03: về trước bữa thì không ăn bữa đó; chuyên cần trong ngày vẫn Có mặt."""
    tre = child(api)
    arrive(api, tre)
    assert feedback(api, tre, leave_at).status == 200
    key = count(api).json["id"]
    assert details(api, key)[tre][0] == served
    assert attendance_of(api, tre)["ket_qua"] == "Có mặt"


def test_ve_som_chi_anh_huong_bua_da_bao(api):
    approve_menu_with(api, "Xế")
    tre = child(api)
    arrive(api, tre)
    feedback(api, tre)
    lunch, snack = count(api).json["id"], count(api, "Xế", "14:00").json["id"]
    assert (details(api, lunch)[tre][0], details(api, snack)[tre][0]) == (0, 1)


def test_phan_hoi_moi_thay_phan_hoi_cu(api):
    tre = child(api)
    arrive(api, tre)
    feedback(api, tre, "11:00")
    feedback(api, tre, "16:30")
    rows = api.rows("SELECT * FROM PHAN_HOI_BUA_AN WHERE tre=? ORDER BY id", tre)
    assert [bool(r["luc_thay_the"]) for r in rows] == [True, False]
    assert details(api, count(api).json["id"])[tre][0] == 1


@pytest.mark.parametrize("allergy, notes", [("Có", 1), (None, 0)])
def test_di_ung_moi_tao_luu_y_cho_xac_nhan(api, allergy, notes):
    """UC-18: dị ứng mới từ phụ huynh → lưu ý Chờ xác nhận, bếp và giáo viên thấy ngay."""
    tre = child(api)
    reply = feedback(api, tre, noi_dung="Dị ứng sữa 777", **({"di_ung": allergy} if allergy else {}))
    assert reply.status == 200
    rows = api.rows("SELECT * FROM LUU_Y WHERE tre=?", tre)
    assert [r["trang_thai"] for r in rows] == ["Chờ xác nhận"] * notes
    assert sum("777" in r["noi_dung"] for r in api.panel("bep", "11", "care")) == notes


def test_phan_hoi_cho_tre_lop_khac(api):
    api.at(WED, "08:00")
    api.refused(403, "gv", "10", "meal_feedback", {"tre": child(api, "B"), "bua": meal_on(api), "noi_dung": "x"})


# ---------------------------------------------------------------- chốt suất
def config(api):
    return api.row("SELECT * FROM CAU_HINH ORDER BY id LIMIT 1")


@pytest.mark.parametrize("kind, before, at", [("Sáng", "07:44", "07:45"), ("Trưa", "09:14", "09:15"), ("Xế", "13:59", "14:00")])
def test_chot_tu_moc_cau_hinh(api, kind, before, at):
    """UC-15 bước 3: chỉ chốt khi đã đến mốc của bữa (cấu hình mẫu 07:45, 09:15, 14:00)."""
    approve_menu_with(api, "Sáng", "Trưa", "Xế")
    assert count(api, kind, before).status == 409
    assert count(api, kind, at).status == 200


@pytest.mark.parametrize("hour, served", [("07:44", 1), ("07:45", 1), ("07:46", 0)])
def test_bua_sang_theo_moc_chot(api, hour, served):
    """UC-13, UC-15: trẻ đến đúng mốc chốt bữa sáng được tính, sau mốc thì không."""
    approve_menu_with(api, "Sáng")
    tre = child(api)
    arrive(api, tre, hour)
    assert details(api, count(api, "Sáng", "07:50").json["id"]).get(tre, (0, None))[0] == served


@pytest.mark.parametrize("hour, served", [("08:29", 1), ("08:31", 0), ("08:50", 0)])
def test_bua_trua_theo_ban_ban_giao(api, hour, served):
    """QT-SA-01: bữa trưa lấy bản bàn giao 08:30; trẻ đến 08:50 phải bổ sung bằng điều chỉnh."""
    arrive(api, child(api, index=0), "07:30")
    api.at(WED, "08:30")
    if hour < "08:30":
        arrive(api, child(api), hour)
    api.app.capture_handover(WED, "08:30")
    if hour > "08:30":
        arrive(api, child(api), hour)
    assert details(api, count(api).json["id"])[child(api)][0] == served


def test_so_chot_bang_so_tre_an(api):
    """QT-SA-02: mỗi trẻ một dòng trong một bữa, tổng bằng số trẻ có suất."""
    key = batch(api, present=3)
    lines = details(api, key)
    assert sorted(lines) == children_of(api, "A", WED)
    assert api.get("CHOT_SUAT", key)["so_ban_dau"] == sum(served for served, _ in lines.values()) == 3


def test_chot_khi_khong_co_tre_nao(api):
    assert api.get("CHOT_SUAT", batch(api, present=0))["so_ban_dau"] == 0


def test_chot_hai_lan(api):
    batch(api)
    assert count(api, hour="09:20").status == 409


def test_khong_chot_bua_chua_duyet(api):
    """QT-SA-01, UC-18: thực đơn chưa duyệt không dùng để chốt suất."""
    _, (meal,) = new_menu(api, step=1)
    api.at(NEXT_WEEK, "09:15")
    api.refused(409, "gv", "11", "meal_count", {"lop": group(api, "A"), "bua": meal})


def test_khong_chot_bua_cua_ngay_khac(api):
    api.at("2026-10-15", "09:15")
    api.refused(409, "gv", "11", "meal_count", {"lop": group(api, "A"), "bua": meal_on(api, WED)})


def test_hai_phien_thuc_don_khong_chot_hai_lan(api):
    """QT-SA-02: đổi thực đơn sau khi chốt không được sinh bảng chốt thứ hai cho cùng bữa, cùng lớp."""
    batch(api)
    api.at(WED, "10:00")
    menu = api.ok("bep", "10", "menu", {"tuan": "2026-10-12"})["id"]
    meal = api.ok("bep", "10", "meal", {"thucDon": menu, "ngay": WED, "bua": "Trưa", "mon": "Phở"})["id"]
    api.ok("bep", "10", "menu_submit", {"id": menu})
    api.ok("bgh", "10", "menu_decide", {"id": menu, "quyet_dinh": APPROVE})
    reply = api.do("gv", "11", "meal_count", {"lop": group(api, "A"), "bua": meal})
    assert reply.status == 409, f"Lớp A có hai bảng chốt bữa trưa ngày {WED}: {reply}"


def test_tre_da_thoi_hoc_khong_co_suat(api):
    move(api, child(api), "Thôi học", WED)
    assert child(api, day="2026-10-12") not in details(api, batch(api))


# ---------------------------------------------------------------- điều chỉnh
def confirm(api, key, amount, confirmed=None, way="Tăng"):
    change = meal_adjust(api, key, amount, way)
    return change, api.do("bep", "11", "meal_confirm", {"id": change, "so_xac_nhan": amount if confirmed is None else confirmed})


@pytest.mark.parametrize("way, amount, status, after", [
    ("Tăng", 1, 200, 4), ("Tăng", 5, 200, 8), ("Tăng", 6, 409, 3), ("Giảm", 1, 200, 2), ("Giảm", 3, 200, 0), ("Giảm", 4, 409, 3)])
def test_so_can_giao_trong_gioi_han(api, way, amount, status, after):
    """QT-SA-04, UC-15 'Giảm vượt số cần giao': số cần giao trong [0, sĩ số 8]; số chốt ban đầu không đổi."""
    key = batch(api, present=3)
    _, reply = confirm(api, key, amount, way=way)
    assert reply.status == status, reply
    assert needed(api, key) == after and api.get("CHOT_SUAT", key)["so_ban_dau"] == 3


def test_giam_sau_mot_lan_giam(api):
    """UC-15: chốt 3, đã giảm 2, đề nghị giảm tiếp 2 → chặn vì số cần giao hiện tại chỉ còn 1."""
    key = batch(api, present=3)
    assert confirm(api, key, 2, way="Giảm")[1].status == 200
    assert confirm(api, key, 2, way="Giảm")[1].status == 409
    assert needed(api, key) == 1


@pytest.mark.parametrize("confirmed, status, state, after", [
    (0, 200, "Từ chối", 3), (1, 200, "Xác nhận một phần", 4), (2, 200, "Đã xác nhận", 5), (3, 409, "Chờ xác nhận", 3)])
def test_bep_xac_nhan_mot_phan(api, confirmed, status, state, after):
    key = batch(api, present=3)
    change, reply = confirm(api, key, 2, confirmed)
    assert reply.status == status
    assert api.get("DIEU_CHINH_SUAT", change)["trang_thai"] == state and needed(api, key) == after


def test_dieu_chinh_luu_nguoi_va_luc(api):
    key = batch(api)
    change, _ = confirm(api, key, 1)
    row = api.get("DIEU_CHINH_SUAT", change)
    assert (row["nguoi_de_nghi"], row["xac_nhan_bep"], row["luc_phat_sinh"], row["luc_xac_nhan"], row["ly_do"]) == (
        1, 6, "2026-10-14 09:15", "2026-10-14 09:15", "Phát sinh")


# ---------------------------------------------------------------- giao nhận
def deliver(api, sent, received, reason=None, present=3):
    key = batch(api, present=present)
    first = api.do("bep", "11", "meal_send", {"bangChot": key, "thuc_giao": sent})
    if first.status != 200:
        return key, first
    return key, api.do("gv", "11", "meal_receive", {"bangChot": key, "thuc_nhan": received, **({"ly_do_lech": reason} if reason else {})})


@pytest.mark.parametrize("sent, received, reason, status, state", [
    (3, 3, None, 200, "Khớp"), (2, 2, None, 409, None), (2, 2, "Bếp thiếu", 200, "Chênh lệch"), (3, 2, "Đổ một suất", 200, "Chênh lệch"),
    (3, 2, None, 409, None), (4, 4, "Dư", 200, "Chênh lệch"), (4, 4, None, 409, None), (3, 4, "x", 409, None), (8, 8, "Dư", 200, "Chênh lệch"),
    (9, 9, "x", 409, None), (0, 0, "Bếp hỏng", 200, "Chênh lệch")])
def test_giao_nhan_suat(api, sent, received, reason, status, state):
    """QT-SA-05: so thực nhận với số cần giao; thiếu hoặc thừa phải có lý do; không giao quá sĩ số 8."""
    key, reply = deliver(api, sent, received, reason)
    assert reply.status == status, reply
    row = api.row("SELECT * FROM PHIEU_GIAO_NHAN_SUAT WHERE bangChot=?", key)
    assert (row and row["trang_thai"]) == state
    if row:
        assert (row["can_giao"], row["thuc_giao"], row["thuc_nhan"], row["ben_giao"], row["ben_nhan"]) == (3, sent, received, 6, 1)


def test_giam_duoc_xac_nhan_roi_nhan_du(api):
    """UC-15 'Giảm được bếp xác nhận': chốt 3, giảm 1, giao 2, nhận 2 → đủ, không cần lý do."""
    key = batch(api)
    confirm(api, key, 1, way="Giảm")
    api.ok("bep", "11", "meal_send", {"bangChot": key, "thuc_giao": 2})
    api.ok("gv", "11", "meal_receive", {"bangChot": key, "thuc_nhan": 2})
    row = api.row("SELECT * FROM PHIEU_GIAO_NHAN_SUAT WHERE bangChot=?", key)
    assert (row["can_giao"], row["trang_thai"]) == (2, "Khớp")


def test_con_dieu_chinh_cho_thi_chua_giao(api):
    key = batch(api)
    meal_adjust(api, key)
    api.refused(409, "bep", "11", "meal_send", {"bangChot": key, "thuc_giao": 3})


def test_da_giao_thi_khong_dieu_chinh(api):
    key = batch(api)
    api.ok("bep", "11", "meal_send", {"bangChot": key, "thuc_giao": 3})
    api.refused(409, "gv", "11", "meal_adjust", {"bangChot": key, "chieu": "Tăng", "so_de_nghi": 1, "ly_do": "x"})


def test_nhan_khi_bep_chua_giao(api):
    api.refused(409, "gv", "11", "meal_receive", {"bangChot": batch(api), "thuc_nhan": 3})


def test_so_suat_khong_doi_chuyen_can(api):
    """QT-SA-05: điều chỉnh suất độc lập với chuyên cần và tiền ăn."""
    before = api.rows("SELECT * FROM CHUYEN_CAN_NGAY ORDER BY id")
    key = batch(api)
    state = api.rows("SELECT * FROM CHUYEN_CAN_NGAY ORDER BY id")
    confirm(api, key, 1)
    assert api.rows("SELECT * FROM CHUYEN_CAN_NGAY ORDER BY id") == state != before
