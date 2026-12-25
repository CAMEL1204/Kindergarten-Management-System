"""H3: ngày giờ nghiệp vụ do máy chủ quyết định. `?date=` và `?time=` do phía gọi gửi không được có tác dụng khi ghi."""
import pytest

from cases import CASES, WED, arrive, attendance_of, child, group, guardian, lock, meal_on, report
from contract import ACTIONS

FAKE = "?date=2030-01-01&time=00:01"


@pytest.mark.parametrize("action", ACTIONS, ids=lambda a: a.id)
def test_tham_so_ngay_gio_khong_doi_ket_qua(api, action):
    role, body = CASES[action.screen, action.key](api)
    expected = api.do(role, action.screen, action.key, body)
    api.reset()
    role, body = CASES[action.screen, action.key](api)
    reply = api.do(role, action.screen, action.key, body, query=FAKE)
    assert (reply.status, reply.json) == (expected.status, expected.json)
    assert b"2030-01-01" not in api.snapshot(), "Mốc ngày do phía gọi bịa ra đã được ghi vào CSDL"


def test_khong_ghi_lui_gio_de_ne_moc_khoa(api):
    """Đồng hồ máy chủ 10:00 (đã qua khóa 09:00). Người trực gửi time=08:00: vẫn phải thành đề nghị chờ duyệt."""
    tre = child(api)
    lock(api)
    api.at(WED, "10:00")
    api.ok("truc", "08", "trip", {"tre": tre, "loai": "Đón", "gio": "08:00"}, query="?time=08:00")
    trip = api.row("SELECT * FROM LUOT_GIAO_NHAN ORDER BY id DESC LIMIT 1")
    assert trip["luc_ghi"] == f"{WED} 10:00"
    assert attendance_of(api, tre)["ket_qua"] == "Chờ xác minh"
    assert api.count("DE_NGHI_DIEU_CHINH", "trang_thai='Chờ duyệt' AND chuyenCan=?", attendance_of(api, tre)["id"]) == 1


def test_khong_khoa_ngay_truoc_gio(api):
    api.at(WED, "08:59")
    api.refused(409, "gv", "09", "lock", {"lop": group(api, "A")}, query="?time=09:00")


def test_khong_chot_suat_truoc_gio(api):
    api.at(WED, "09:14")
    api.refused(409, "gv", "11", "meal_count", {"lop": group(api, "A"), "bua": meal_on(api)}, query="?time=09:15")


def test_khong_ghi_luot_don_cho_ngay_mai(api):
    api.at(WED, "08:00")
    api.do("gv", "08", "trip", {"tre": child(api), "loai": "Đón", "gio": "07:30"}, query="?date=2026-10-15&time=08:00")
    assert api.count("LUOT_GIAO_NHAN", "luc_thuc_te LIKE '2026-10-15%'") == 0


def test_khong_ghi_lui_ngay_da_qua(api):
    api.at("2026-10-16", "08:00")
    api.do("gv", "08", "trip", {"tre": child(api), "loai": "Đón", "gio": "07:30"}, query=f"?date={WED}&time=08:00")
    assert api.count("LUOT_GIAO_NHAN", "luc_thuc_te LIKE ?", WED + "%") == 0


@pytest.mark.parametrize("role, key, screen", [("truc", 3, "08"), ("nh", 6, "08"), ("hy", 7, "08"), ("cc", 8, "09"),
                                               ("td", 9, "10")])
def test_quyen_het_han_khong_song_lai_nho_doi_ngay(api, role, key, screen):
    """Quyền cấp đã hết hạn hôm qua. Gửi date cũ không được mở lại màn hình hay lệnh."""
    api.execute("UPDATE CAP_QUYEN SET den_luc='2026-10-12' WHERE id=?", key)
    assert api.screen(role, screen).status == 403
    assert api.screen(role, screen, date="2026-10-05", time="08:00").status == 403


def test_giao_vien_het_ca_khong_mo_lai_bang_time(api):
    """QT-DT-05: ngoài thời gian được giao giáo viên không ghi được lượt; gửi time trong ca không được qua mặt."""
    tre = child(api)
    arrive(api, tre)
    api.at(WED, "20:00")
    api.refused(403, "gv", "08", "trip", {"tre": tre, "loai": "Trả", "gio": "17:00", "giamHo": guardian(api, tre)},
                query="?time=17:00")


def test_ngay_thu_tien_theo_may_chu(api):
    api.ok("kt", "13", "receipt", {"tre": child(api), "so_bien_lai": "BL-LUI", "so_tien": 1000,
                                   "phuong_thuc": "Tiền mặt"}, query="?date=2026-09-30")
    assert api.value("SELECT ngay_thu FROM PHIEU_THU WHERE so_bien_lai='BL-LUI'") == "2026-10-12"


def test_co_tre_han_bao_cao_theo_may_chu(api):
    """UC-10: gửi sau hạn thì có cờ trễ; lùi date không được xóa cờ."""
    api.insert("DANH_MUC", loai="Loại báo cáo", ma="SS-TT", phien=1, gia_tri="x", tu_ngay="2026-09-01", trang_thai="Đã duyệt",
               chi_tieu="SS", bo_phan="Giáo vụ", pham_vi="Toàn trường", ky="2026-10", han_gui="2026-11-05")
    key = report(api)
    api.at("2026-12-20", "08:00")
    api.ok("vp", "14", "report_send", {"id": key}, query="?date=2026-10-12")
    row = api.get("PHIEN_BAN_BAO_CAO", key)
    assert (row["luc_gui"], row["tre_han"]) == ("2026-12-20 08:00", 1)
