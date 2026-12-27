"""F1.3.4 – Khóa kỳ chuyên cần (QT-DD-07, YC-DD-04, YC-DD-05, UC-13 bước 6).

Kỳ tự khóa khi qua mốc khóa ngày của ngày học cuối kỳ. Tháng 10/2026 kết thúc vào thứ bảy nên ngày học cuối là
thứ sáu 30/10; ngày học đầu tháng 11 là thứ hai 02/11.
"""
import pytest

from cases import APPROVE, WED, arrive, child, lock, new_entry


def status(api, role="gv", month="2026-10", code="A"):
    return next(r for r in api.panel(role, "09", "period_status") if (r["ky"], r["lop"]) == (month, code))


def late_request(api, day=WED):
    """Nhân sự trực ghi đón sau khóa: sinh đề nghị chờ duyệt có thể đổi Có mặt."""
    lock(api, day=day)
    arrive(api, child(api), "09:30", role="truc", day=day)


@pytest.mark.parametrize("day, hour, state", [
    ("2026-10-01", "09:00", "Chưa khóa"), ("2026-10-29", "23:59", "Chưa khóa"), ("2026-10-30", "08:59", "Chưa khóa"),
    ("2026-10-30", "09:00", "Đã khóa"), ("2026-10-30", "09:01", "Đã khóa"), ("2026-10-31", "00:00", "Đã khóa")])
def test_ky_khoa_dung_moc_ngay_hoc_cuoi(api, day, hour, state):
    api.at(day, hour)
    row = status(api, role="cc")  # Người duyệt xem được cả ngoài ca dạy và cuối tuần.
    assert (row["trang_thai"], row["luc_khoa_ky"]) == (state, "2026-10-30 09:00")


@pytest.mark.parametrize("day, hour, state", [("2026-10-29", "08:59", "Chưa khóa"), ("2026-10-29", "09:00", "Đã khóa"),
                                              ("2026-10-30", "08:00", "Đã khóa")])
def test_ngay_cuoi_ky_la_ngay_nghi(api, day, hour, state):
    """Nghỉ 30/10 thì ngày học cuối kỳ lùi về 29/10."""
    new_entry(api, "Lịch nghỉ", "NGHI-CK", "Nghỉ cuối tháng", "2026-10-30", "2026-10-30", steps=2)
    api.at(day, hour)
    row = status(api)
    assert (row["trang_thai"], row["luc_khoa_ky"]) == (state, "2026-10-29 09:00")


def test_ky_khong_co_ngay_hoc(api):
    """Nghỉ trọn tháng 11: kỳ không có gì để khóa, hạn duyệt của tháng 10 dời tới ngày học đầu tháng 12."""
    new_entry(api, "Lịch nghỉ", "NGHI-T11", "Nghỉ trọn tháng", "2026-11-01", "2026-11-30", steps=2)
    api.at("2026-11-10", "10:00")
    row = status(api, month="2026-11")
    assert (row["trang_thai"], row["luc_khoa_ky"], row["ngay_chua_chot"]) == ("Không có ngày học", None, 0)
    assert status(api)["han_duyet"] == "2026-12-01"


def test_ky_truoc_van_xem_duoc_o_thang_sau(api):
    api.at("2026-11-02", "08:00")
    assert status(api)["trang_thai"] == "Đã khóa"
    assert status(api, month="2026-11")["trang_thai"] == "Chưa khóa"
    assert {r["ky"] for r in api.panel("gv", "09", "period_status")} == {"2026-10", "2026-11"}


@pytest.mark.parametrize("hour, unlocked", [("08:59", 0), ("09:00", 1)])
def test_ngay_chua_chot_chi_dem_ngay_da_toi_moc(api, hour, unlocked):
    before = (api.at(WED, "08:59"), status(api)["ngay_chua_chot"])[1]
    api.at(WED, hour)
    assert status(api)["ngay_chua_chot"] == before + unlocked


def test_chot_ngay_giam_so_ngay_chua_chot(api):
    api.at(WED, "09:00")
    before = status(api)["ngay_chua_chot"]
    lock(api)
    assert status(api)["ngay_chua_chot"] == before - 1


def test_ky_da_khoa_van_neu_viec_con_lai(api):
    """Kỳ khóa theo giờ; lượt chờ xác minh và đề nghị chờ duyệt được báo riêng, không chặn việc khóa kỳ."""
    before = status(api)["cho_xac_minh"]
    late_request(api)
    api.at("2026-10-30", "09:00")
    row = status(api)
    assert (row["trang_thai"], row["de_nghi_cho"], row["han_duyet"]) == ("Đã khóa", 1, "2026-11-02")
    assert row["cho_xac_minh"] > before
    summary = next(r for r in api.panel("gv", "09", "period") if r["id"] == child(api))
    assert (summary["de_nghi_cho"], summary["cho_xac_minh"]) == (1, 1)


@pytest.mark.parametrize("day, text, tone", [("2026-10-30", "trước ngày 02/11/2026", "info"),
                                             ("2026-11-01", "trước ngày 02/11/2026", "info"),
                                             ("2026-11-02", "Đã tới hạn 02/11/2026", "warning"),
                                             ("2026-11-03", "Đã tới hạn 02/11/2026", "warning")])
def test_nhac_nguoi_duyet_truoc_ngay_hoc_dau_ky_sau(api, day, text, tone):
    late_request(api)
    api.at(day, "10:00")
    (notice,) = [n for n in api.screen("cc", "09").json["notices"] if "chờ duyệt" in n["text"]]
    assert text in notice["text"] and "còn 1 đề nghị" in notice["text"] and notice["tone"] == tone
    (item,) = api.http("GET", "/api/inbox", headers=api.headers("cc")).json["items"]
    assert (item["tab"], item["count"], item["due"]) == ("adjustments", 1, "2026-11-02")


def test_het_de_nghi_cho_thi_khong_nhac(api):
    late_request(api)
    key = api.value("SELECT max(id) FROM DE_NGHI_DIEU_CHINH")
    api.ok("cc", "09", "attendance_decide", {"id": key, "quyet_dinh": APPROVE})
    assert not [n for n in api.screen("cc", "09").json["notices"] if "chờ duyệt" in n["text"]]
    assert status(api, role="cc")["de_nghi_cho"] == 0
    assert next(r for r in api.panel("cc", "09", "adjustments") if r["id"] == key)["han_duyet"] is None


@pytest.mark.parametrize("role, codes", [("gv", {"A"}), ("gv2", {"B"}), ("gv3", {"C"})])
def test_chi_thay_lop_cua_minh(api, role, codes):
    api.at("2026-10-12", "10:00")
    assert {r["lop"] for r in api.panel(role, "09", "period_status")} == codes


def test_khong_co_lenh_khoa_ky(api):
    """Khóa kỳ là hệ quả của lịch và đồng hồ, không phải thao tác của người dùng."""
    assert {a["key"] for a in api.screen("gv", "09").json["actions"]} == {"lock", "absence_conclude", "attendance_request"}
