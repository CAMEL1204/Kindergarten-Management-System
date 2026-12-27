"""NV09 – Báo cáo bộ phận và tổng hợp toàn trường (UC-10, QT-BC-01..06)."""
import pytest

from cases import (APPROVE, WED, arrive, batch, child, children_of, group, lock, move, receive, report)

REVISE = "Yêu cầu bổ sung"
BODY = {"loai": "SS", "hinh_thuc": "Định kỳ", "ky": "2026-10", "pham_vi": "Toàn trường"}
LATER = ("2026-11-03", "08:00")


def snapshot_value(api, version):
    return api.value("SELECT gia_tri FROM ANH_CHUP WHERE phien=?", version)


def state(api, version):
    """Trạng thái phiên báo cáo ban giám hiệu nhìn thấy; None khi không thấy."""
    return next((r["trang_thai"] for r in api.panel("bgh", "14", "inbox") if r["id"] == version), None)


def plan(api, kind="CC", department="Giáo viên", scope="A", deadline="2026-11-05", period="2026-10"):
    """Kế hoạch báo cáo đã duyệt (dựng nền; lập qua màn hình được kiểm ở test_30)."""
    return api.insert("DANH_MUC", loai="Loại báo cáo", ma=f"{kind}-{scope}", phien=1, gia_tri="x", tu_ngay="2026-09-01",
                      trang_thai="Đã duyệt", chi_tieu=kind, bo_phan=department, pham_vi=scope, ky=period, han_gui=deadline)


# ---------------------------------------------------------------- phạm vi
@pytest.mark.parametrize("role, own", [("vp", ("SS",)), ("kt", ("THU", "CONGNO")), ("bep", ("SUAT",)), ("gv", ("CC",))])
@pytest.mark.parametrize("kind", ["SS", "CC", "THU", "SUAT", "CONGNO"])
def test_bo_phan_chi_lap_loai_cua_minh(api, role, own, kind):
    """QT-BC-02: kế toán không có báo cáo suất ăn hay chuyên cần."""
    scope = "A" if role == "gv" else "Toàn trường"
    assert api.do(role, "14", "report", {**BODY, "loai": kind, "pham_vi": scope}).status == (200 if kind in own else 403)


@pytest.mark.parametrize("scope, status", [("A", 200), ("B", 403), ("C", 403), ("Toàn trường", 403), ("KHONG-CO", 409)])
def test_giao_vien_chi_bao_cao_lop_minh(api, scope, status):
    assert api.do("gv", "14", "report", {**BODY, "loai": "CC", "pham_vi": scope}).status == status


# ---------------------------------------------------------------- nháp, gửi
def test_nhap_khong_hien_voi_ban_giam_hieu(api):
    """QT-BC-01."""
    key = report(api, "gv")
    assert state(api, key) is None and key in {r["id"] for r in api.panel("gv", "14", "mine")}
    api.ok("gv", "14", "report_send", {"id": key})
    assert state(api, key) == "Đã gửi"


def test_bo_phan_khong_thay_bao_cao_cua_nhau(api):
    key = report(api, "kt", step=1)
    for role in ("vp", "gv", "bep"):
        assert key not in {r["id"] for r in api.panel(role, "14", "mine")}


def test_gui_luu_nguoi_luc_va_anh_chup(api):
    key = report(api, "vp", ghi_chu="Bản đầu")
    api.ok("vp", "14", "report_send", {"id": key})
    row = api.get("PHIEN_BAN_BAO_CAO", key)
    assert (row["trang_thai"], row["nguoiLap"], row["luc_gui"], row["so_phien"], row["ghi_chu"]) == (
        "Đã gửi", 7, "2026-10-12 16:15", 1, "Bản đầu")
    assert api.count("NGUON_ANH_CHUP", "dong=(SELECT id FROM ANH_CHUP WHERE phien=?) AND khoa_nguon IS NOT NULL", key) == snapshot_value(api, key)


@pytest.mark.parametrize("scope", ["Toàn trường", "A", "B", "C"])
def test_so_lieu_si_so_cuoi_ky(api, scope):
    """YC-XL-04: sĩ số cuối kỳ bằng số trẻ thuộc diện đi học ngày 31/10/2026."""
    codes = ["A", "B", "C"] if scope == "Toàn trường" else [scope]
    key = report(api, "vp", step=1, **({"hinh_thuc": "Đột xuất", "ma_su_viec": "S1", "su_viec": "x"}), pham_vi=scope)
    assert snapshot_value(api, key) == sum(len(children_of(api, code, "2026-10-31")) for code in codes)


def test_so_lieu_chuyen_can_chi_tinh_ngay_da_khoa(api):
    """QT-BC-02 'số liệu đã chốt': ngày 14/10 đã khóa được tính, ngày 15/10 còn mở thì không."""
    base = api.count("CHUYEN_CAN_NGAY", "ket_qua='Có mặt' AND trang_thai_dong='Hiệu lực' AND ngayLop IN (SELECT id FROM NGAY_LOP WHERE lop=1)")
    first, second = children_of(api, "A", WED)[-2:]
    arrive(api, first)
    arrive(api, second)
    lock(api)
    arrive(api, first, day="2026-10-15")
    assert snapshot_value(api, report(api, "gv", step=1)) == base + 2


def test_so_lieu_thu_hoc_phi(api):
    receive(api, child(api), 100000)
    total = api.value("SELECT sum(so_thu-da_hoan_chenh_lech) FROM PHIEU_HIEU_LUC h JOIN PHIEU_THU p ON p.id=h.id WHERE p.ngay_thu LIKE '2026-10-%' AND p.trang_thai='Đã phát hành'")
    assert snapshot_value(api, report(api, "kt", step=1)) == total >= 100000


def test_so_lieu_suat_an(api):
    base = snapshot_value(api, report(api, "bep", step=1, hinh_thuc="Đột xuất", ma_su_viec="S0", su_viec="x"))
    key = batch(api, present=3)
    api.ok("bep", "11", "meal_send", {"bangChot": key, "thuc_giao": 3})
    api.ok("gv", "11", "meal_receive", {"bangChot": key, "thuc_nhan": 3})
    assert snapshot_value(api, report(api, "bep", step=1)) == base + 3


def test_ghi_chu_theo_dong_va_tep_dinh_kem(api):
    """UC-10 bước 3, YC-BC-01: báo cáo cho ghi chú theo từng dòng và tệp đính kèm."""
    form = next(a for a in api.screen("vp", "14").json["actions"] if a["key"] == "report")
    labels = " ".join(f"{field['name']} {field['label']}" for field in form["fields"]).lower()
    assert "đính kèm" in labels or "dinh_kem" in labels, f"Biểu mẫu báo cáo không có tệp đính kèm: {labels}"


# ---------------------------------------------------------------- một báo cáo mỗi kỳ
def test_mot_bao_cao_dinh_ky(api):
    """QT-BC-06: tối đa một báo cáo cho mỗi loại, phạm vi, kỳ; kỳ hoặc phạm vi khác thì được."""
    report(api)
    api.refused(409, "vp", "14", "report", BODY)
    api.ok("vp", "14", "report", {**BODY, "ky": "2026-08"})
    api.ok("vp", "14", "report", {**BODY, "pham_vi": "A"})


@pytest.mark.parametrize("scope", ["a", " A ", "toàn trường", "TOÀN TRƯỜNG"])
def test_pham_vi_viet_khac_khong_tao_bao_cao_thu_hai(api, scope):
    """QT-BC-06: 'a' và 'A' là một lớp; không được có hai báo cáo cùng kỳ chỉ vì viết hoa khác nhau."""
    report(api)
    api.ok("vp", "14", "report", {**BODY, "pham_vi": "A"})
    api.blocked("vp", "14", "report", {**BODY, "pham_vi": scope})


def test_bao_cao_dot_xuat_theo_su_viec(api):
    body = {**BODY, "hinh_thuc": "Đột xuất", "ma_su_viec": "SV-1", "su_viec": "Đoàn kiểm tra"}
    api.ok("vp", "14", "report", body)
    api.ok("vp", "14", "report", {**body, "ma_su_viec": "SV-2"})
    for number in ("SV-1", "sv-1", " SV-1 "):
        api.refused(409, "vp", "14", "report", {**body, "ma_su_viec": number})


@pytest.mark.parametrize("missing", ["ma_su_viec", "su_viec"])
def test_dot_xuat_can_su_viec(api, missing):
    body = {**BODY, "hinh_thuc": "Đột xuất", "ma_su_viec": "SV-1", "su_viec": "x"}
    del body[missing]
    api.refused(409, "vp", "14", "report", body)


def test_ma_ho_so_khong_trung(api):
    keys = [report(api), report(api, "kt"), report(api, "bep"), report(api, "gv")]
    codes = [api.value("SELECT b.ma FROM BAO_CAO b JOIN PHIEN_BAN_BAO_CAO v ON v.baoCao=b.id WHERE v.id=?", key) for key in keys]
    assert len(set(codes)) == 4


# ---------------------------------------------------------------- hạn gửi
@pytest.mark.parametrize("day, late", [("2026-11-04", 0), ("2026-11-05", 0), ("2026-11-06", 1), ("2026-11-08", 1)])
def test_tre_han_theo_ke_hoach(api, day, late):
    """QT-BC-06: hạn 05/11, gửi 08/11 vẫn được nhận nhưng đánh dấu trễ hạn."""
    plan(api)
    key = report(api, "gv")
    api.at(day, "08:00")
    api.ok("gv", "14", "report_send", {"id": key})
    assert api.get("PHIEN_BAN_BAO_CAO", key)["tre_han"] == late


@pytest.mark.parametrize("day, late", [("2026-10-20", 0), ("2026-10-21", 1)])
def test_tre_han_rieng_cua_bao_cao_dot_xuat(api, day, late):
    key = report(api, hinh_thuc="Đột xuất", ma_su_viec="SV-1", su_viec="x", han_rieng="2026-10-20")
    api.at(day, "08:00")
    api.ok("vp", "14", "report_send", {"id": key})
    assert api.get("PHIEN_BAN_BAO_CAO", key)["tre_han"] == late


@pytest.mark.parametrize("day, expected", [("2026-11-05", "Chưa gửi"), ("2026-11-06", "Quá hạn chưa gửi")])
def test_theo_doi_bo_phan_chua_gui(api, day, expected):
    key = plan(api)
    api.at(day, "08:00")
    assert next(r for r in api.panel("bgh", "14", "report_plan") if r["id"] == key)["trang_thai"] == expected


# ---------------------------------------------------------------- phản hồi, phiên bản
def test_gui_roi_thi_khoa_noi_dung(api):
    """QT-BC-03: sau khi gửi không sửa, không gửi lại cho tới khi có quyết định."""
    key = report(api, step=1)
    api.refused(409, "vp", "14", "report_edit", {"id": key, "ghi_chu": "x"})
    api.refused(409, "vp", "14", "report_send", {"id": key})


def test_yeu_cau_bo_sung_tao_phien_moi(api):
    key = report(api, step=1, ghi_chu="Bản 1")
    api.refused(409, "bgh", "14", "report_decide", {"id": key, "quyet_dinh": REVISE})
    api.ok("bgh", "14", "report_decide", {"id": key, "quyet_dinh": REVISE, "noi_dung": "Thiếu lớp C"})
    second = api.ok("vp", "14", "report_edit", {"id": key, "ghi_chu": "Bản 2"})["id"]
    api.ok("vp", "14", "report_send", {"id": second})
    old, new = api.get("PHIEN_BAN_BAO_CAO", key), api.get("PHIEN_BAN_BAO_CAO", second)
    assert second != key and (old["so_phien"], old["trang_thai"], old["ghi_chu"]) == (1, REVISE, "Bản 1")
    assert (new["so_phien"], new["trang_thai"], new["ghi_chu"], new["baoCao"]) == (2, "Đã gửi", "Bản 2", old["baoCao"])
    review = api.row("SELECT * FROM PHAN_HOI_DUYET WHERE phien=?", key)
    assert (review["noi_dung"], review["nguoiDuyet"], review["luc_ghi"]) == ("Thiếu lớp C", 2, "2026-10-12 16:15")
    assert review["noi_dung"] in {r["noi_dung"] for r in api.panel("vp", "14", "reviews")}


def test_khong_sua_phien_cu(api):
    key = report(api, step=1)
    api.ok("bgh", "14", "report_decide", {"id": key, "quyet_dinh": REVISE, "noi_dung": "x"})
    api.ok("vp", "14", "report_edit", {"id": key})
    api.refused(409, "vp", "14", "report_edit", {"id": key})


# ---------------------------------------------------------------- nguồn đổi
def test_nguon_doi_sau_khi_duyet(api):
    """QT-BC-04: ảnh chụp giữ nguyên, báo cáo đã duyệt chuyển Cần cập nhật; gửi phiên mới lấy số hiện hành."""
    key = report(api, step=2)
    before = snapshot_value(api, key)
    move(api, child(api), "Thôi học", "2026-10-26")
    assert snapshot_value(api, key) == before and state(api, key) == "Cần cập nhật"
    assert api.get("PHIEN_BAN_BAO_CAO", key)["trang_thai"] == "Cần cập nhật"
    second = api.ok("vp", "14", "report_edit", {"id": key})["id"]
    api.ok("vp", "14", "report_send", {"id": second})
    assert snapshot_value(api, second) == before - 1


def test_thay_doi_ngay_cuoi_ky(api):
    key = report(api, step=2)
    move(api, child(api), "Thôi học", "2026-10-31")
    assert state(api, key) == "Cần cập nhật"


def test_nguon_doi_khi_dang_cho_duyet(api):
    """QT-BC-04: báo cáo Đã gửi không tự đổi trạng thái nhưng người lập thấy thay đổi nguồn."""
    key = report(api, step=1)
    before = snapshot_value(api, key)
    move(api, child(api), "Thôi học", "2026-10-26")
    assert state(api, key) == "Đã gửi"
    row = next(r for r in api.panel("vp", "14", "snapshots") if r["phien"] == key)
    assert (row["gia_tri_cu"], row["gia_tri_hien_tai"]) == (before, before - 1)


def test_dieu_chinh_chuyen_can_lam_bao_cao_can_cap_nhat(api):
    """UC-10 'Nguồn đổi sau khi duyệt': điều chỉnh tại UC-14 được duyệt → Cần cập nhật."""
    tre = child(api)
    lock(api)
    key = report(api, "gv", step=2)
    arrive(api, tre, "09:30", role="truc")
    assert state(api, key) == "Đã duyệt"
    api.at(WED, "10:00")
    request = api.value("SELECT max(id) FROM DE_NGHI_DIEU_CHINH")
    api.ok("cc", "09", "attendance_decide", {"id": request, "quyet_dinh": APPROVE})
    assert state(api, key) == "Cần cập nhật"


# ---------------------------------------------------------------- tổng hợp toàn trường
def school(api):
    return {(r["loai"], r["pham_vi"]): (r["so_phien"], r["trang_thai"]) for r in api.panel("bgh", "14", "school") if r["ky"] == "2026-10"}


def test_tong_hop_chi_dung_phien_da_duyet_moi_nhat(api):
    """QT-BC-05."""
    key = report(api, step=1)
    assert ("SS", "Toàn trường") not in school(api)
    api.ok("bgh", "14", "report_decide", {"id": key, "quyet_dinh": APPROVE})
    assert school(api)["SS", "Toàn trường"] == (1, "Đã duyệt")
    move(api, child(api), "Thôi học", "2026-10-26")
    second = api.ok("vp", "14", "report_edit", {"id": key})["id"]
    api.ok("vp", "14", "report_send", {"id": second})
    assert school(api)["SS", "Toàn trường"] == (1, "Cần cập nhật"), "Phiên đã duyệt vẫn dùng tới khi phiên mới được duyệt"
    api.ok("bgh", "14", "report_decide", {"id": second, "quyet_dinh": APPROVE})
    assert school(api)["SS", "Toàn trường"] == (2, "Đã duyệt")


def period_state(api):
    return next(r for r in api.panel("bgh", "14", "report_periods") if r["ky"] == "2026-10")


def test_ky_chua_day_du(api):
    """QT-BC-05: còn bộ phận chưa duyệt thì kỳ chưa đầy đủ."""
    api.execute("UPDATE PHIEN_BAN_BAO_CAO SET trang_thai='Yêu cầu bổ sung' WHERE id=4")
    plan(api)
    seeded = api.ok("vp", "14", "report_edit", {"id": 4})["id"]
    api.ok("vp", "14", "report_send", {"id": seeded})
    api.ok("bgh", "14", "report_decide", {"id": seeded, "quyet_dinh": APPROVE})
    row = period_state(api)
    assert (row["bat_buoc"], row["da_duyet"], row["trang_thai"]) == (2, 1, "Chưa đủ")
    report(api, "gv", step=2)
    row = period_state(api)
    assert (row["bat_buoc"], row["da_duyet"], row["trang_thai"]) == (2, 2, "Đã đủ")


def test_ky_co_bao_cao_can_cap_nhat_duoc_danh_dau(api):
    """QT-BC-05: kỳ có báo cáo Cần cập nhật phải đánh dấu số liệu đang cập nhật.

    Kỳ có thể vừa thiếu báo cáo vừa có số liệu đang cập nhật, nên dấu này được phép nằm ở cột bất kỳ của dòng kỳ.
    """
    report(api, step=2)
    move(api, child(api), "Thôi học", "2026-10-26")
    row = period_state(api)
    assert any("cập nhật" in str(value).lower() for value in row.values()), row


def test_ban_giam_hieu_xuat_tong_hop(api):
    """YC-BC-04."""
    report(api, step=2)
    reply = api.http("GET", "/api/screens/14/export?panel=school&format=xlsx", headers=api.headers("bgh"))
    assert reply.status == 200 and reply.raw[:2] == b"PK"


# ---------------------------------------------------------------- bàn giao người lập
def test_giao_vien_ke_tiep_tiep_nhan_bao_cao(api):
    """Giáo viên khác không có phân công lớp A không tiếp nhận được báo cáo lớp A."""
    report(api, "gv")
    body = {**BODY, "loai": "CC", "pham_vi": "A", "tiep_nhan": "Tiếp nhận bàn giao"}
    api.refused(403, "gv2", "14", "report", body)
    api.refused(409, "gv", "14", "report", body)
