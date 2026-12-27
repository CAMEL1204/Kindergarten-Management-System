"""NV03, NV08 – Đón, trả, báo nghỉ, nhận trẻ hộ, chuyên cần và điều chỉnh sau khóa (UC-08, UC-09, UC-13, UC-14).

Ngày dùng trong test là 14/10/2026 (thứ tư), cấu hình mẫu: đón 07:00–08:30, bàn giao 08:30, khóa 09:00, trả 16:00–17:30.
Quyết định của chủ dự án: giáo viên ghi lượt đón từ mốc khóa thì chuyên cần đổi ngay; các thay đổi khác qua đề nghị.
"""
import pytest

from cases import (APPROVE, REJECT, VERIFY, WED, absence, arrive, attendance_of, child, children_of, depart, group, guardian,
                   lock, move, new_authorization, new_entry, new_guardian, new_intake, pickup, staff)


def trips(api, tre, kind="Đón", day=WED):
    return api.rows("""SELECT t.* FROM LUOT_GIAO_NHAN t JOIN LICH_SU_XEP_LOP x ON x.id=t.xepLop
                       WHERE x.tre=? AND t.loai=? AND substr(t.luc_thuc_te,1,10)=? ORDER BY t.id""", tre, kind, day)


def requests(api, tre):
    return api.rows("""SELECT d.* FROM DE_NGHI_DIEU_CHINH d JOIN CHUYEN_CAN_NGAY c ON c.id=d.chuyenCan
                       WHERE c.tre=? AND c.ngay_hoc=? ORDER BY d.id""", tre, WED)


# ---------------------------------------------------------------- lượt đón
@pytest.mark.parametrize("hour, late", [("07:00", 0), ("08:29", 0), ("08:30", 1), ("08:31", 1), ("08:59", 1)])
def test_co_den_muon_tu_moc_ban_giao(api, hour, late):
    """QT-DT-06: giờ đến thực tế từ mốc 08:30 trở đi là đến muộn."""
    tre = child(api)
    arrive(api, tre, hour)
    row = attendance_of(api, tre)
    assert (row["ket_qua"], row["den_muon"]) == ("Có mặt", late)


def test_luot_don_luu_du_thong_tin(api):
    tre = child(api)
    api.at(WED, "07:40")
    key = api.ok("gv", "08", "trip", {"tre": tre, "loai": "Đón", "gio": "07:35", "giamHo": guardian(api, tre), "ghi_chu": "Mẹ giao"})["id"]
    row = api.get("LUOT_GIAO_NHAN", key)
    assert (row["luc_thuc_te"], row["luc_ghi"], row["nguoiGhi"], row["trang_thai"], row["ghi_chu"]) == (
        "2026-10-14 07:35", "2026-10-14 07:40", 1, "Hợp lệ", "Mẹ giao")


@pytest.mark.parametrize("actual, status", [("07:39", 200), ("07:40", 200), ("07:41", 409), ("23:59", 403)])
def test_gio_thuc_te_khong_sau_gio_ghi(api, actual, status):
    api.at(WED, "07:40")
    assert api.do("gv", "08", "trip", {"tre": child(api), "loai": "Đón", "gio": actual}).status == status


def test_don_hai_lan(api):
    arrive(api, child(api))
    api.refused(409, "gv", "08", "trip", {"tre": child(api), "loai": "Đón"})


@pytest.mark.parametrize("day", ["2026-10-17", "2026-10-18"])
def test_khong_don_ngay_cuoi_tuan(api, day):
    api.at(day, "07:30")
    api.refused(409, "gv", "08", "trip", {"tre": child(api), "loai": "Đón"})


@pytest.mark.parametrize("day, status", [("2026-10-13", 200), (WED, 409), ("2026-10-15", 409), ("2026-10-16", 200)])
def test_khong_don_ngay_nghi_cua_truong(api, day, status):
    """UC-08 bước 1: ngày nghỉ theo lịch trường bị chặn; ngày trước và sau khoảng nghỉ vẫn đón được."""
    new_entry(api, "Lịch nghỉ", "NGHI-1", "Nghỉ bão", WED, "2026-10-15", steps=2)
    api.at(day, "07:30")
    assert api.do("gv", "08", "trip", {"tre": child(api), "loai": "Đón"}).status == status


def test_tre_chua_co_lop_khong_don_duoc(api):
    tre = new_intake(api, approve=True)["tre"]
    api.at(WED, "07:30")
    api.refused(409, "gv", "08", "trip", {"tre": tre, "loai": "Đón"})


def test_tre_chuyen_lop_don_o_lop_moi(api):
    tre = child(api)
    move(api, tre, "Chuyển lớp", WED, to="B")
    api.at(WED, "07:30")
    api.refused(403, "gv", "08", "trip", {"tre": tre, "loai": "Đón"})
    arrive(api, tre, role="gv2")
    assert api.get("NGAY_LOP", attendance_of(api, tre)["ngayLop"])["lop"] == group(api, "B")


def test_luot_don_khong_dung_uy_quyen(api):
    key = new_authorization(api, child(api))
    api.at(WED, "07:30")
    api.refused(409, "gv", "08", "trip", {"tre": child(api), "loai": "Đón", "uyQuyen": key})


def test_don_voi_giam_ho_cua_tre_khac(api):
    api.at(WED, "07:30")
    api.refused(409, "gv", "08", "trip", {"tre": child(api), "loai": "Đón", "giamHo": guardian(api, child(api, index=-2))})


# ---------------------------------------------------------------- đón theo nhóm
def test_don_ca_lop_mot_lan(api):
    pupils = children_of(api, "A", WED)
    api.at(WED, "07:30")
    rows = api.ok("gv", "08", "group_arrival", {"ds_tre": ",".join(map(str, pupils))})["rows"]
    assert [r["tre"] for r in rows] == pupils and all("id" in r for r in rows)
    assert all(attendance_of(api, tre)["ket_qua"] == "Có mặt" for tre in pupils)


def test_don_nhom_bo_qua_dong_loi(api):
    """UC-08 bước 5: dòng không đạt bị loại kèm lý do, dòng hợp lệ vẫn được ghi."""
    good, already, other = child(api), child(api, index=-2), child(api, "B")
    arrive(api, already)
    before = api.count("LUOT_GIAO_NHAN")
    rows = {r["tre"]: r for r in api.ok("gv", "08", "group_arrival", {"ds_tre": f"{already},{good},{other},999"})["rows"]}
    assert "id" in rows[good] and all(rows[key].get("error") for key in (already, other, 999))
    assert api.count("LUOT_GIAO_NHAN") == before + 1 and attendance_of(api, other) is None


@pytest.mark.parametrize("text, status", [
    (",".join(map(str, range(1, 36))), 200), (",".join(map(str, range(1, 37))), 409), ("8", 200), (" 8 , 7 ", 200),
    ("8,8", 409), ("8,08", 409), ("8,", 409), (",", 409), ("0", 409), ("-1", 409), ("8;7", 409), ("tám", 409), ("8.0", 409),
    ("9999999999999", 409)])
def test_danh_sach_don_nhom(api, text, status):
    api.at(WED, "07:30")
    assert api.do("gv", "08", "group_arrival", {"ds_tre": text}).status == status


# ---------------------------------------------------------------- trả theo nhóm (UC-09)
def pay_back(api, role="gv", **rows):
    return api.ok(role, "08", "group_departure", rows)["rows"]


def test_tra_ca_lop_mot_lan(api):
    """UC-09 bước 4–6: mỗi trẻ có người nhận và giờ giao riêng, ghi trong một lần xác nhận."""
    pupils = children_of(api, "A", WED)
    for tre in pupils:
        arrive(api, tre)
    api.at(WED, "16:40")
    rows = pay_back(api, ds_tra=[{"tre": tre, "gio": f"16:{10 + i}", "giamHo": guardian(api, tre), "ghi_chu": f"Trẻ {i}"}
                                 for i, tre in enumerate(pupils)])
    assert [r["tre"] for r in rows] == pupils and all("id" in r for r in rows)
    for i, tre in enumerate(pupils):
        (trip,) = trips(api, tre, "Trả")
        assert (trip["luc_thuc_te"], trip["luc_ghi"], trip["giamHo"], trip["nguoiGhi"], trip["ghi_chu"]) == (
            f"{WED} 16:{10 + i}", f"{WED} 16:40", guardian(api, tre), 1, f"Trẻ {i}")
        assert attendance_of(api, tre)["ket_qua"] == "Có mặt", "Giờ về không làm mất Có mặt (bước 7)"


def test_tra_nhom_co_dong_bi_chan(api):
    """UC-09 'Nhóm có dòng bị chặn': ủy quyền hết hạn từ đúng ngày trả; trẻ hợp lệ vẫn trả, trẻ kia vẫn Đã đón."""
    good, blocked = child(api), child(api, index=-2)
    expired = new_authorization(api, blocked, end="2026-10-13")
    trip = arrive(api, blocked)
    arrive(api, good)
    api.at(WED, "16:35")
    before = api.count("LUOT_GIAO_NHAN")
    rows = pay_back(api, ds_tra=[{"tre": blocked, "gio": "16:35", "uyQuyen": expired},
                                 {"tre": good, "gio": "16:35", "giamHo": guardian(api, good)}])
    assert "hết hạn" in rows[0]["error"] and "id" in rows[1]
    assert api.count("LUOT_GIAO_NHAN") == before + 1
    states = {r["id"]: r["trang_thai"] for r in api.panel("gv", "08", "roster")}
    assert (states[good], states[blocked]) == ("Đã trả", "Đã đón")
    # Trẻ bị chặn đi tiếp luồng nhận trẻ hộ, rồi giám hộ chính đến nhận lúc 17:05.
    pickup(api, blocked, trip=trip, hour="16:40")
    assert depart(api, blocked, "17:05")


@pytest.mark.parametrize("last_day, ok", [("2026-10-13", False), (WED, True), ("2026-10-15", True)])
def test_tra_nhom_uy_quyen_quanh_ngay_het_han(api, last_day, ok):
    """QT-HS-05: 'Đến ngày' tính cả ngày đó."""
    tre = child(api)
    paper = new_authorization(api, tre, end=last_day)
    arrive(api, tre)
    api.at(WED, "16:30")
    (row,) = pay_back(api, ds_tra=[{"tre": tre, "gio": "16:30", "uyQuyen": paper}])
    assert ("id" in row) is ok


@pytest.mark.parametrize("hour, ok", [("15:59", True), ("16:00", False), ("16:01", False)])
def test_tra_nhom_uy_quyen_vua_bi_thu_hoi(api, hour, ok):
    tre = child(api)
    paper = new_authorization(api, tre)
    arrive(api, tre)
    api.at(WED, "16:00")
    api.ok("vp", "04", "authorization_revoke", {"id": paper, "can_cu": "Mẹ báo ngừng"})
    api.at(WED, "16:30")
    (row,) = pay_back(api, ds_tra=[{"tre": tre, "gio": hour, "uyQuyen": paper}])
    assert ("id" in row) is ok


def test_tra_nhom_moi_dong_bao_dung_ly_do(api):
    """Mỗi loại lỗi chỉ chặn dòng của trẻ đó."""
    pupils = children_of(api, "A", WED)[-6:]
    never, gone, early, nobody, no_hour, good = pupils
    for tre in (gone, early, nobody, no_hour, good):
        arrive(api, tre, "07:40")
    depart(api, gone, "16:00")
    other = child(api, "B")
    api.at(WED, "16:30")
    basis = {tre: {"tre": tre, "gio": "16:20", "giamHo": guardian(api, tre)} for tre in (*pupils, other)}
    basis[early]["gio"] = "07:40"
    del basis[nobody]["giamHo"], basis[no_hour]["gio"]
    rows = {r["tre"]: r for r in pay_back(api, ds_tra=[*basis.values(), {"tre": 777_777, "gio": "16:20", "giamHo": 1}])}
    for tre, text in ((never, "Cần lượt đón"), (gone, "đã có lượt này"), (early, "Cần lượt đón trước giờ trả"),
                      (nobody, "đúng một căn cứ"), (no_hour, "Thiếu Giờ thực tế"), (other, "Ngoài phạm vi"),
                      (777_777, "chưa có lớp")):
        assert text in rows[tre]["error"], rows[tre]
    assert "id" in rows[good]
    assert [len(trips(api, tre, "Trả")) for tre in pupils] == [0, 1, 0, 0, 0, 1]


@pytest.mark.parametrize("hour, ok", [("07:29", False), ("07:30", False), ("07:31", True), ("16:30", True), ("16:31", False)])
def test_tra_nhom_gio_giao_quanh_gio_don_va_gio_ghi(api, hour, ok):
    tre = child(api)
    arrive(api, tre, "07:30")
    api.at(WED, "16:30")
    (row,) = pay_back(api, ds_tra=[{"tre": tre, "gio": hour, "giamHo": guardian(api, tre)}])
    assert ("id" in row) is ok


def test_tra_nhom_nguoi_nhan_ho_da_duyet(api):
    waiting, approved = child(api), child(api, index=-2)
    pending, ready = pickup(api, waiting, step=1), pickup(api, approved, step=2)
    api.at(WED, "16:30")
    rows = pay_back(api, ds_tra=[{"tre": waiting, "gio": "16:30", "yeuCau": pending},
                                 {"tre": approved, "gio": "16:30", "yeuCau": ready}])
    assert "chưa duyệt" in rows[0]["error"] and "id" in rows[1]


@pytest.mark.parametrize("size, status", [(1, 200), (35, 200), (36, 409), (100, 409), (101, 400)])
def test_so_tre_moi_lan_tra_nhom(api, size, status):
    api.at(WED, "16:30")
    reply = api.do("gv", "08", "group_departure", {"ds_tra": [{"tre": i, "gio": "16:30", "giamHo": 1}
                                                             for i in range(1, size + 1)]})
    assert reply.status == status, reply


def test_tra_nhom_khong_nhan_tre_trung(api):
    tre = child(api)
    arrive(api, tre)
    api.at(WED, "16:30")
    row = {"tre": tre, "gio": "16:30", "giamHo": guardian(api, tre)}
    api.refused(409, "gv", "08", "group_departure", {"ds_tra": [row, row]}, text="trùng")
    api.refused(400, "gv", "08", "group_departure", {"ds_tra": []}, field="ds_tra", text="Thiếu")


@pytest.mark.parametrize("bad", [{"tre": 0}, {"tre": "x"}, {"tre": None}, {"gio": "24:00"}, {"gio": "8:00"}, {"giamHo": -1},
                                 {"uyQuyen": 1.5}, {"yeuCau": True}, {"ghi_chu": "a" * 2001}])
@pytest.mark.parametrize("position", [1, 2])
def test_dong_tra_nhom_sai_kieu(api, bad, position):
    """Dữ liệu sai kiểu là lỗi của cả yêu cầu, nêu đúng số dòng và không ghi gì."""
    good = {"tre": child(api), "gio": "16:30", "giamHo": guardian(api, child(api))}
    api.refused(400, "gv", "08", "group_departure", {"ds_tra": [good] * (position - 1) + [{**good, **bad}]},
                field="ds_tra", text=f"dòng {position}:")


@pytest.mark.parametrize("role", ["vp", "bgh", "gv2"])
def test_tra_nhom_ngoai_pham_vi(api, role):
    tre = child(api)
    arrive(api, tre)
    api.at(WED, "16:30")
    reply = api.do(role, "08", "group_departure", {"ds_tra": [{"tre": tre, "gio": "16:30", "giamHo": guardian(api, tre)}]})
    assert reply.status == 403 if role != "gv2" else "Ngoài phạm vi" in reply.json["rows"][0]["error"]
    assert not trips(api, tre, "Trả")


# ---------------------------------------------------------------- báo nghỉ
@pytest.mark.parametrize("opened", [False, True], ids=["báo từ hôm trước", "báo trong buổi sáng"])
def test_bao_nghi_khong_tu_tao_ket_qua_vang(api, opened):
    """QT-DD-02, UC-08: báo nghỉ chỉ là căn cứ xác minh, kết quả vẫn là Chờ xác minh tới khi giáo viên kết luận."""
    tre = child(api)
    if opened:
        api.at(WED, "07:40")
        api.ok("gv", "08", "absence", {"tre": tre, "tu_ngay": WED, "den_ngay": WED, "ly_do": "Sốt", "kenh": "Zalo", "nguoi_bao": "Mẹ"})
    else:
        absence(api, tre)
    lock(api)
    assert attendance_of(api, tre)["ket_qua"] == "Chờ xác minh"


def test_giao_vien_ket_luan_vang_khong_phep(api):
    """UC-13 bước 3, UC-14 'Xác minh sau mốc khóa': giáo viên phải có cách kết luận Vắng không phép."""
    lock(api)
    assert "Vắng không phép" in api.screen("gv", "09").raw.decode(), "MH-09 không có thao tác kết luận Vắng không phép"


def test_bao_nghi_roi_van_den(api):
    """UC-08: báo nghỉ rồi đến 08:50 → Có mặt, đến muộn; báo nghỉ được giữ."""
    tre = child(api)
    notice = absence(api, tre)
    arrive(api, tre, "08:50")
    row = attendance_of(api, tre)
    assert (row["ket_qua"], row["den_muon"]) == ("Có mặt", 1)
    assert api.get("BAO_NGHI", notice)["luc_huy"] is None


@pytest.mark.parametrize("start, end, status", [(WED, WED, 200), (WED, "2026-10-13", 400), ("2026-10-15", "2026-10-16", 200)])
def test_khoang_ngay_bao_nghi(api, start, end, status):
    body = {"tre": child(api), "tu_ngay": start, "den_ngay": end, "ly_do": "x", "kenh": "Zalo", "nguoi_bao": "Mẹ"}
    assert api.do("gv", "08", "absence", body).status == status


@pytest.mark.parametrize("start, end, status", [("2026-10-13", WED, 409), ("2026-10-15", "2026-10-19", 409),
                                                ("2026-10-16", "2026-10-16", 200), ("2026-10-13", "2026-10-13", 200)])
def test_bao_nghi_trung_ngay(api, start, end, status):
    absence(api, child(api), WED, "2026-10-15")
    body = {"tre": child(api), "tu_ngay": start, "den_ngay": end, "ly_do": "x", "kenh": "Zalo", "nguoi_bao": "Mẹ"}
    assert api.do("vp", "08", "absence", body).status == status


def test_bao_nghi_luu_kenh_va_nguoi_ghi(api):
    row = api.get("BAO_NGHI", absence(api, child(api)))
    assert (row["kenh"], row["nguoi_bao"], row["nguoi_ghi"], row["luc_tiep_nhan"]) == ("Điện thoại", "Mẹ", 7, "2026-10-12 16:15")


@pytest.mark.parametrize("day, hour, status", [("2026-10-13", "10:00", 200), (WED, "08:59", 200), (WED, "09:00", 409),
                                               ("2026-10-15", "08:00", 409)])
def test_huy_bao_nghi_truoc_moc_khoa(api, day, hour, status):
    key = absence(api, child(api))
    if (day, hour) == (WED, "09:00"):
        lock(api)
    api.at(day, hour)
    assert api.do("vp", "08", "absence_cancel", {"id": key, "ly_do": "Trẻ đi học"}).status == status


# ---------------------------------------------------------------- bàn giao 08:30
def test_ban_giao_khong_doi_sau_moc(api):
    """UC-13 bước 4: bản bàn giao chụp lúc 08:30; đến 08:50 hay hủy lượt đón sau mốc không làm đổi."""
    early, late, cancelled = children_of(api, "A", WED)[-3:]
    arrive(api, early, "08:00")
    trip = arrive(api, cancelled, "08:10")
    api.at(WED, "08:30")
    assert api.app.capture_handover(WED, "08:30")
    labels = {tre: attendance_of(api, tre)["ban_giao"] for tre in (early, late, cancelled)}
    assert labels == {early: "Có mặt", late: "Chưa ghi nhận", cancelled: "Có mặt"}
    arrive(api, late, "08:50")
    api.ok("gv", "08", "cancel", {"id": trip, "ly_do": "Ghi nhầm"})
    assert {tre: attendance_of(api, tre)["ban_giao"] for tre in labels} == labels
    assert attendance_of(api, late)["ket_qua"] == "Có mặt" and attendance_of(api, cancelled)["ket_qua"] == "Chờ xác minh"


def test_ban_giao_chi_ghi_mot_lan(api):
    arrive(api, child(api))
    api.app.capture_handover(WED, "08:30")
    before = api.snapshot()
    api.app.capture_handover(WED, "08:45")
    assert api.snapshot() == before


# ---------------------------------------------------------------- khóa ngày
@pytest.mark.parametrize("hour, status", [("07:00", 409), ("08:59", 409), ("09:00", 200), ("09:01", 200), ("17:29", 200)])
def test_khoa_tu_09_00(api, hour, status):
    api.at(WED, hour)
    assert api.do("gv", "09", "lock", {"lop": group(api, "A")}).status == status


def test_khoa_ngay_co_du_moi_tre(api):
    """QT-DD-01, UC-13 bước 5: mỗi trẻ đúng một kết quả; trẻ chưa đón khóa với Chờ xác minh."""
    pupils = children_of(api, "A", WED)
    arrive(api, pupils[0])
    day = lock(api)
    rows = api.rows("SELECT tre,ket_qua FROM CHUYEN_CAN_NGAY WHERE ngayLop=?", day)
    assert sorted(r["tre"] for r in rows) == pupils
    assert {r["tre"] for r in rows if r["ket_qua"] == "Có mặt"} == {pupils[0]}
    assert {r["ket_qua"] for r in rows} == {"Có mặt", "Chờ xác minh"}
    assert api.get("NGAY_LOP", day)["trang_thai"] == "Khóa ngày"


# ---------------------------------------------------------------- lượt đón từ mốc khóa
@pytest.mark.parametrize("locked", [True, False])
@pytest.mark.parametrize("hour", ["09:00", "10:30"])
def test_giao_vien_don_sau_khoa_doi_ngay(api, locked, hour):
    """Quyết định H1: giáo viên ghi đón từ 09:00 → Có mặt ngay, đến muộn, bản bàn giao giữ nguyên, không có đề nghị."""
    tre = child(api)
    if locked:
        lock(api)
    arrive(api, tre, hour)
    row = attendance_of(api, tre)
    assert (row["ket_qua"], row["den_muon"], row["ban_giao"], row["co_mat_moc_sang"]) == ("Có mặt", 1, "Chưa ghi nhận", 0)
    assert requests(api, tre) == []


def test_truc_don_truoc_khoa_doi_ngay(api):
    arrive(api, child(api), "08:59", role="truc")
    assert attendance_of(api, child(api))["ket_qua"] == "Có mặt" and requests(api, child(api)) == []


def test_truc_don_sau_khoa_tao_de_nghi(api):
    """UC-08 bước 7: nhân sự trực ghi đón từ 09:00 → kết quả khóa giữ nguyên tới khi đề nghị được duyệt."""
    tre = child(api)
    lock(api)
    arrive(api, tre, "09:00", role="truc")
    assert attendance_of(api, tre)["ket_qua"] == "Chờ xác minh"
    (request,) = requests(api, tre)
    assert (request["truoc"], request["sau"], request["trang_thai"], request["nguoi_de_nghi"]) == ("Chờ xác minh", "Có mặt", "Chờ duyệt", 4)
    assert depart(api, tre, "16:30"), "Trẻ vẫn trả được khi đề nghị còn chờ (QT-DT-02)"
    assert requests(api, tre)[0]["trang_thai"] == "Chờ duyệt"
    api.at(WED, "16:45")
    api.ok("cc", "09", "attendance_decide", {"id": request["id"], "quyet_dinh": APPROVE})
    row = attendance_of(api, tre)
    assert (row["ket_qua"], row["den_muon"]) == ("Có mặt", 1)
    done = requests(api, tre)[0]
    assert (done["trang_thai"], done["nguoi_duyet"], done["luc_duyet"]) == ("Đã duyệt", 3, "2026-10-14 16:45")


def test_tu_choi_de_nghi_giu_ket_qua(api):
    tre = child(api)
    lock(api)
    arrive(api, tre, "09:30", role="truc")
    key = requests(api, tre)[0]["id"]
    api.refused(409, "cc", "09", "attendance_decide", {"id": key, "quyet_dinh": REJECT})
    api.ok("cc", "09", "attendance_decide", {"id": key, "quyet_dinh": REJECT, "ly_do": "Sai trẻ"})
    assert attendance_of(api, tre)["ket_qua"] == "Chờ xác minh" and requests(api, tre)[0]["ly_do_tu_choi"] == "Sai trẻ"


def test_khong_duyet_khi_luot_don_da_huy(api):
    """UC-14 'Lượt đón đã bị hủy': đề nghị sang Có mặt không duyệt được nữa."""
    tre = child(api)
    lock(api)
    trip = arrive(api, tre, "09:30", role="truc")
    key = requests(api, tre)[0]["id"]
    api.ok("truc", "08", "cancel", {"id": trip, "ly_do": "Ghi nhầm"})
    api.refused(409, "cc", "09", "attendance_decide", {"id": key, "quyet_dinh": APPROVE})
    assert attendance_of(api, tre)["ket_qua"] == "Chờ xác minh"


# ---------------------------------------------------------------- hủy lượt đón
def test_huy_luot_don_truoc_khoa(api):
    """QT-DT-07: lượt không bị xóa, lưu lý do, người và lúc hủy; kết quả tính lại ngay; đón lại được."""
    tre = child(api)
    trip = arrive(api, tre, "07:40")
    api.at(WED, "08:05")
    api.ok("gv", "08", "cancel", {"id": trip, "ly_do": "Ghi nhầm trẻ"})
    row = api.get("LUOT_GIAO_NHAN", trip)
    assert (row["trang_thai"], row["ly_do_huy"], row["nguoi_huy"], row["luc_huy"]) == ("Đã hủy", "Ghi nhầm trẻ", 1, "2026-10-14 08:05")
    assert attendance_of(api, tre)["ket_qua"] == "Chờ xác minh"
    arrive(api, tre, "08:10")
    assert attendance_of(api, tre)["ket_qua"] == "Có mặt"


def test_huy_truoc_khoa_khi_da_bao_nghi(api):
    """UC-08 'Hủy trước mốc khóa': trẻ đã báo nghỉ về Chờ xác minh (báo nghỉ chỉ là căn cứ)."""
    tre = child(api)
    absence(api, tre)
    trip = arrive(api, tre, "07:40")
    api.at(WED, "08:05")
    api.ok("gv", "08", "cancel", {"id": trip, "ly_do": "Ghi nhầm"})
    assert attendance_of(api, tre)["ket_qua"] == "Chờ xác minh"


@pytest.mark.parametrize("hour, direct", [("08:59", True), ("09:00", False), ("09:20", False)])
def test_huy_luot_don_quanh_moc_khoa(api, hour, direct):
    """QT-DT-07: từ mốc khóa hủy tạo đề nghị, Có mặt giữ nguyên tới khi duyệt."""
    tre = child(api)
    trip = arrive(api, tre, "07:40")
    if not direct:
        lock(api)
    api.at(WED, hour)
    api.ok("gv", "08", "cancel", {"id": trip, "ly_do": "Ghi nhầm"})
    assert api.get("LUOT_GIAO_NHAN", trip)["trang_thai"] == "Đã hủy"
    assert attendance_of(api, tre)["ket_qua"] == ("Chờ xác minh" if direct else "Có mặt")
    assert len(requests(api, tre)) == (0 if direct else 1)
    if not direct:
        api.ok("cc", "09", "attendance_decide", {"id": requests(api, tre)[0]["id"], "quyet_dinh": APPROVE})
        assert attendance_of(api, tre)["ket_qua"] == "Chờ xác minh"


def test_khong_huy_luot_don_khi_con_luot_tra(api):
    trip = arrive(api, child(api))
    depart(api, child(api))
    api.refused(409, "gv", "08", "cancel", {"id": trip, "ly_do": "x"})


# ---------------------------------------------------------------- nghỉ dài ngày
@pytest.fixture()
def long_leave(api):
    move(api, child(api), "Nghỉ dài ngày", "2026-10-13", end="2026-10-16")
    return child(api, day="2026-10-12")


def test_nghi_dai_ngay_tu_ghi_vang_co_phep(api, long_leave):
    """QT-DD-06, YC-DD-05: ngày học trong khoảng nghỉ dài ngày đã duyệt ghi Vắng có phép."""
    lock(api)
    row = attendance_of(api, long_leave)
    assert row is not None, "Trẻ nghỉ dài ngày biến mất khỏi bảng chuyên cần"
    assert row["ket_qua"] == "Vắng có phép"


def test_nghi_dai_ngay_van_don_duoc(api, long_leave):
    """QT-DD-06: trẻ thực tế đến trường trong khoảng nghỉ dài ngày thì vẫn ghi đón, kết quả Có mặt."""
    api.at(WED, "08:10")
    reply = api.do("gv", "08", "trip", {"tre": long_leave, "loai": "Đón"})
    assert reply.status == 200, reply
    assert attendance_of(api, long_leave)["ket_qua"] == "Có mặt"


@pytest.mark.parametrize("day", ["2026-10-19", "2026-10-20"])
def test_het_nghi_dai_ngay_tro_lai_lop(api, long_leave, day):
    """QT-XL-04: trẻ nghỉ dài ngày vẫn thuộc lớp, hết khoảng nghỉ đi học lại bình thường."""
    assert long_leave in children_of(api, "A", day)


# ---------------------------------------------------------------- tỷ lệ chuyên cần
def test_ty_le_chuyen_can(api):
    """QT-DD-04: có mặt / phải điểm danh × 100%; ngày chưa khóa không tính. Tài liệu không quy định số chữ số thập phân."""
    tre = child(api)
    for day, present in ((WED, True), ("2026-10-15", False), ("2026-10-16", False)):
        if present:
            arrive(api, tre, day=day)
        lock(api, day=day)
    api.at("2026-10-19", "08:00")
    row = next(r for r in api.panel("gv", "09", "period") if r["ma"] == api.get("TRE", tre)["ma"])
    assert (row["ngay_da_khoa"], row["ngay_co_mat"]) == (3, 1)
    assert abs(float(str(row["ty_le"]).rstrip("%").replace(",", ".")) - 100 / 3) < 0.5, row


def test_ty_le_mau_so_khong(api):
    """QT-DD-04: mẫu số bằng 0 thì không áp dụng, không báo 0% hay lỗi."""
    api.execute("DELETE FROM CHUYEN_CAN_NGAY WHERE tre=?", child(api))
    rows = [r for r in api.panel("gv", "09", "period") if r["ma"] == api.get("TRE", child(api))["ma"]]
    assert all(r["ty_le"] in (None, "Không áp dụng") for r in rows)


# ---------------------------------------------------------------- lượt trả
def test_tra_tre_luu_nguoi_nhan(api):
    tre = child(api)
    arrive(api, tre)
    row = api.get("LUOT_GIAO_NHAN", depart(api, tre))
    assert (row["luc_thuc_te"], row["giamHo"], row["nguoi"]) == (
        "2026-10-14 16:30", guardian(api, tre), api.get("GIAM_HO", guardian(api, tre))["nguoi"])
    assert attendance_of(api, tre)["ket_qua"] == "Có mặt", "Lượt trả không được làm mất Có mặt"


def leave(api, tre, hour="16:30", role="gv", now=None, **basis):
    api.at(WED, now or hour)
    return api.do(role, "08", "trip", {"tre": tre, "loai": "Trả", "gio": hour, **basis})


def test_tra_can_dung_mot_can_cu(api):
    """QT-DT-04: thiếu người nhận hoặc chọn nhiều căn cứ đều bị chặn."""
    tre = child(api)
    paper = new_authorization(api, tre)
    arrive(api, tre)
    before = trips(api, tre, "Trả")
    for basis in ({}, {"giamHo": guardian(api, tre), "uyQuyen": paper}):
        assert leave(api, tre, **basis).status == 409
    assert trips(api, tre, "Trả") == before == []


@pytest.mark.parametrize("arrived, left, now, status", [
    ("07:30", "07:31", "07:31", 200), ("07:30", "07:30", "07:30", 409), ("08:00", "07:59", "08:00", 409),
    ("07:30", "16:31", "16:30", 409), ("07:30", "16:00", "16:30", 200)])
def test_gio_tra(api, arrived, left, now, status):
    tre = child(api)
    arrive(api, tre, arrived)
    assert leave(api, tre, left, now=now, giamHo=guardian(api, tre)).status == status


def test_chua_don_khong_tra_duoc(api):
    tre = child(api)
    api.at(WED, "16:30")
    api.refused(409, "gv", "08", "trip", {"tre": tre, "loai": "Trả", "gio": "16:30", "giamHo": guardian(api, tre)})


def test_tra_hai_lan(api):
    tre = child(api)
    arrive(api, tre)
    depart(api, tre)
    assert leave(api, tre, "16:40", giamHo=guardian(api, tre)).status == 409


@pytest.mark.parametrize("kind", ["giám hộ trẻ khác", "giám hộ hết hiệu lực", "ủy quyền trẻ khác"])
def test_nguoi_nhan_khong_du_dieu_kien(api, kind):
    tre, other = child(api), child(api, index=-2)
    basis = {"giamHo": guardian(api, other if kind == "giám hộ trẻ khác" else tre)}
    if kind == "ủy quyền trẻ khác":
        basis = {"uyQuyen": new_authorization(api, other)}
    if kind == "giám hộ hết hiệu lực":
        api.execute("UPDATE GIAM_HO SET den_ngay=? WHERE tre=?", WED, tre)
    arrive(api, tre)
    assert leave(api, tre, **basis).status == 409


def test_giam_ho_phu_khong_duoc_nhan(api):
    """QT-HS-05, QT-DT-04: chỉ người giám hộ chính, người có ủy quyền hoặc yêu cầu đã duyệt được nhận trẻ."""
    tre = child(api)
    second = new_guardian(api, tre)
    arrive(api, tre)
    assert leave(api, tre, giamHo=second).status == 409


def test_truc_tra_sau_khung_gio(api):
    """QT-DT-05: hết ca giáo viên (17:30) nhân sự trực vẫn ghi trả được."""
    tre = child(api)
    arrive(api, tre)
    assert leave(api, tre, "17:45", role="truc", giamHo=guardian(api, tre)).status == 200


# ---------------------------------------------------------------- nhận trẻ hộ
def test_nhan_tre_ho_du_luong(api):
    """UC-09: lập, xác minh, duyệt, trả; lượt trả gắn yêu cầu đã duyệt."""
    tre = child(api)
    key = pickup(api, tre, step=2)
    row = api.get("YEU_CAU_NHAN_HO", key)
    assert (row["trang_thai"], row["nguoiLap"], row["nguoi_xac_minh"], row["nguoi_duyet"]) == ("Đã duyệt", 1, 1, 7) and row["ma_duyet"]
    trip = depart(api, tre, "15:10", yeuCau=key)
    assert api.get("LUOT_GIAO_NHAN", trip)["yeuCau"] == key


@pytest.mark.parametrize("step", [0, 1])
def test_yeu_cau_chua_duyet_khong_dung_duoc(api, step):
    tre = child(api)
    key = pickup(api, tre, step=step)
    assert leave(api, tre, "15:10", yeuCau=key).status == 409


def test_yeu_cau_bi_tu_choi_khong_dung_duoc(api):
    tre = child(api)
    key = pickup(api, tre, step=1)
    api.refused(409, "nh", "08", "pickup_decide", {"id": key, "quyet_dinh": REJECT})
    api.ok("nh", "08", "pickup_decide", {"id": key, "quyet_dinh": REJECT, "ly_do": "Chưa liên hệ được mẹ"})
    assert leave(api, tre, "15:10", yeuCau=key).status == 409
    assert leave(api, tre, "15:20", giamHo=guardian(api, tre)).status == 200


def test_yeu_cau_chi_cho_dung_tre(api):
    first, second = child(api), child(api, index=-2)
    key = pickup(api, first, step=2)
    api.at(WED, "15:05")
    api.ok("gv", "08", "trip", {"tre": second, "loai": "Đón"})
    assert leave(api, second, "15:10", yeuCau=key).status == 409


@pytest.mark.parametrize("hour, status", [("14:59", 409), ("15:00", 200)])
def test_khong_tra_truoc_luc_duyet(api, hour, status):
    tre = child(api)
    key = pickup(api, tre, step=2)
    assert leave(api, tre, hour, now="15:10", yeuCau=key).status == status


def test_yeu_cau_cu_khong_dung_cho_luot_moi(api):
    """QT-DT-04: duyệt chỉ có giá trị cho lượt đã xác minh; hủy lượt đón rồi đón lại phải xin lại."""
    tre = child(api)
    trip = arrive(api, tre)
    key = pickup(api, tre, step=2, trip=trip)
    api.ok("gv", "08", "cancel", {"id": trip, "ly_do": "Ghi nhầm"})
    api.at(WED, "15:05")
    api.ok("gv", "08", "trip", {"tre": tre, "loai": "Đón"})
    assert leave(api, tre, "15:10", yeuCau=key).status == 409


@pytest.mark.parametrize("cccd, status", [(VERIFY["cccd"], 200), ("001085000124", 409), ("0123", 409)])
def test_doi_chieu_cccd(api, cccd, status):
    key = pickup(api, child(api))
    assert api.do("gv", "08", "pickup_verify", {"id": key, **VERIFY, "cccd": cccd}).status == status


def test_lap_yeu_cau_khi_da_tra(api):
    from cases import PICKUP
    trip = arrive(api, child(api))
    back = depart(api, child(api))
    for key in (trip, back):
        api.refused(409, "gv", "08", "pickup_request", {"luotDon": key, **PICKUP})


# ---------------------------------------------------------------- hủy lượt trả, trông muộn
def test_huy_luot_tra_can_duyet(api):
    """QT-DT-07: chờ duyệt thì chưa đổi; duyệt thì trẻ quay lại danh sách chưa trả và trả lại được."""
    tre = child(api)
    arrive(api, tre)
    trip = depart(api, tre)
    api.ok("gv", "08", "cancel", {"id": trip, "ly_do": "Trẻ còn ở trường"})
    assert api.get("LUOT_GIAO_NHAN", trip)["trang_thai"] == "Chờ duyệt hủy"
    assert leave(api, tre, "16:40", giamHo=guardian(api, tre)).status == 409
    api.ok("hy", "08", "cancel_decide", {"id": trip, "quyet_dinh": APPROVE})
    assert api.get("LUOT_GIAO_NHAN", trip)["trang_thai"] == "Đã hủy"
    assert leave(api, tre, "16:45", giamHo=guardian(api, tre)).status == 200
    assert attendance_of(api, tre)["ket_qua"] == "Có mặt"


def test_tu_choi_huy_luot_tra(api):
    tre = child(api)
    arrive(api, tre)
    trip = depart(api, tre)
    api.ok("gv", "08", "cancel", {"id": trip, "ly_do": "x"})
    api.ok("hy", "08", "cancel_decide", {"id": trip, "quyet_dinh": REJECT})
    assert api.get("LUOT_GIAO_NHAN", trip)["trang_thai"] == "Hợp lệ"


@pytest.mark.parametrize("hour, status", [("17:29", 409), ("17:30", 200), ("18:00", 200)])
def test_ghi_nguoi_trong_muon(api, hour, status):
    """YC-DT-04: chỉ theo dõi khi hết khung giờ trả mà trẻ còn ở trường."""
    trip = arrive(api, child(api))
    api.at(WED, hour)
    assert api.do("truc", "08", "late_pickup_note", {"id": trip, "nhanSu": staff(api, "GV02"), "phuong_an": "Gọi mẹ"}).status == status


def test_khong_ghi_trong_muon_khi_da_tra(api):
    trip = arrive(api, child(api))
    depart(api, child(api))
    api.at(WED, "17:40")
    api.refused(409, "truc", "08", "late_pickup_note", {"id": trip, "nhanSu": 3, "phuong_an": "x"})


def test_canh_bao_tre_chua_tra_het_khung(api):
    """YC-DT-04: hết khung trả, trẻ đã đón chưa trả nằm trong danh sách cảnh báo."""
    first, second = children_of(api, "A", WED)[-2:]
    arrive(api, first)
    arrive(api, second)
    depart(api, second)
    api.at(WED, "17:35")
    codes = {r["ma"] for r in api.panel("truc", "08", "late_pickup")}
    assert codes == {api.get("TRE", first)["ma"]}
