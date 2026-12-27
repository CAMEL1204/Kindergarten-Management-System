"""Hồi quy quanh các lỗi nghiêm trọng đã sửa (L01–L06, L09, L13): biên và chỗ nối mà bản sửa mở ra.

Ca tái hiện gốc của từng lỗi nằm ở test_13, 14, 20, 24, 26 và 31. Tệp này kiểm các trường hợp lân cận: miễn giảm
một phần, bù trừ lớn hơn tiền ăn, chuyển lớp trong khoảng nghỉ dài ngày, đề nghị còn chờ của ngày trước,
tham số đồng hồ của máy chủ và nâng cấp CSDL cũ.
"""
import dataclasses
import logging
import sqlite3
from contextlib import closing
from datetime import date, timedelta

import pytest

from cases import (APPROVE, WED, arrive, attendance_of, bill, charges, child, depart, guardian, lock, move,
                   new_authorization, new_entry, new_guardian, new_waiver, receive)
from test_20_billing import HP, TA, reconcile, settle, thousand, tuition, weekdays
from test_21_payments import balanced, debt, owed
from test_24_placement import in_class
from test_30_import import PLACEMENTS, load

LEAVE = "Nghỉ dài ngày"


def publish(api, key):
    api.ok("kt", "12", "bill_submit", {"id": key})
    api.ok("bgh", "12", "bill_decide", {"id": key, "quyet_dinh": APPROVE})
    api.ok("kt", "12", "bill_publish", {"id": key})


# ---------------------------------------------------------------- L01: mã OTP
@pytest.mark.parametrize("shown", [True, False])
def test_ma_otp_chi_nam_trong_nhat_ky_may_chu(api, caplog, shown):
    """Phía gọi chưa đăng nhập không nhận mã. Mã chỉ ra nhật ký máy chủ, và chỉ khi cấu hình bật."""
    api.app.settings = dataclasses.replace(
        api.app.settings, demo=dataclasses.replace(api.app.settings.demo, show_demo_otp=shown))
    caplog.set_level(logging.INFO, logger="kms.auth")
    reply = api.http("POST", "/api/password/forgot", {"dinh_danh": "0901000007"})
    codes = [record.args[-1] for record in caplog.records if record.name == "kms.auth"]
    assert reply.status == 200 and set(reply.json) == {"message", "han_phut"}
    assert len(codes) == int(shown)
    assert all(code not in reply.raw.decode() for code in codes)


# ---------------------------------------------------------------- L02: đồng hồ máy chủ
def test_dong_ho_dong_lenh_ghi_de_cau_hinh(api):
    from src.presentation.http_server import with_clock
    moved = with_clock(api.settings, "2026-11-02", "08:05").demo
    assert (moved.business_day, moved.business_time) == ("2026-11-02", "08:05")
    assert with_clock(api.settings).demo == api.settings.demo
    assert with_clock(api.settings, hour="00:00").demo.business_day == api.settings.demo.business_day


@pytest.mark.parametrize("arguments", [["--day", "2026-02-30"], ["--day", "12/10/2026"], ["--day", ""], ["--time", "24:00"],
                                       ["--time", "8:5"], ["--time", ""]])
def test_dong_ho_dong_lenh_sai_thi_khong_chay(arguments, capsys):
    from src.presentation.http_server import main
    with pytest.raises(SystemExit) as stopped:
        main(arguments)
    assert stopped.value.code == 2 and arguments[0] in capsys.readouterr().err


# ---------------------------------------------------------------- L03: người nhận trẻ
def test_danh_sach_nguoi_nhan_khong_co_giam_ho_phu(api):
    tre = child(api)
    second = new_guardian(api, tre)
    paper = new_authorization(api, tre, start=WED, end=WED)
    arrive(api, tre)
    options = {(row["truong"], row["can_cu"]) for row in api.panel("gv", "08", "pickup_people") if row["tre"] == tre}
    assert options == {("giamHo", guardian(api, tre)), ("uyQuyen", paper)}
    assert ("giamHo", second) not in options


def test_doi_giam_ho_chinh_thi_nguoi_moi_duoc_nhan(api):
    """Biên của luật: xét theo giám hộ chính hiện hành, không theo người đầu tiên."""
    tre = child(api)
    first, second = guardian(api, tre), new_guardian(api, tre)
    api.execute("UPDATE GIAM_HO SET chinh=0 WHERE id=?", first)
    api.execute("UPDATE GIAM_HO SET chinh=1 WHERE id=?", second)
    arrive(api, tre)
    api.at(WED, "16:30")
    assert api.do("gv", "08", "trip", {"tre": tre, "loai": "Trả", "gio": "16:30", "giamHo": first}).status == 409
    depart(api, tre, giamHo=second)


# ---------------------------------------------------------------- L04: học phí theo tỷ lệ
@pytest.mark.parametrize("last", ["2026-10-01", "2026-10-29"])
def test_hoc_phi_ty_le_tru_ngay_nghi_le(api, last):
    """QT-HP-06: mẫu số là ngày có lịch học của kỳ, đã trừ lịch nghỉ; biên 1 ngày và thiếu 1 ngày."""
    new_entry(api, "Lịch nghỉ", "NGHI-T10", "Nghỉ trường", "2026-10-21", end="2026-10-22", steps=2)
    tre = child(api)
    move(api, tre, "Bảo lưu", str(date.fromisoformat(last) + timedelta(days=1)))
    closed = {row["ngay"] for row in api.rows(
        """WITH RECURSIVE d(ngay,het) AS (SELECT tu_ngay,coalesce(den_ngay,date(tu_ngay,'+1 day')) FROM DANH_MUC
             WHERE loai='Lịch nghỉ' AND trang_thai='Đã duyệt'
           UNION ALL SELECT date(ngay,'+1 day'),het FROM d WHERE date(ngay,'+1 day')<het) SELECT ngay FROM d""")}
    period, days = weekdays("2026-10-01", "2026-10-31", closed), weekdays("2026-10-01", last, closed)
    assert "2026-10-21" in closed and days < period < 22
    assert tuition(api, bill(api, tre)) == thousand(HP * days / period)


# ---------------------------------------------------------------- L05: đối soát có miễn giảm
def settle_with(api, present, **waiver):
    tre = child(api)
    new_waiver(api, tre, khoan_ap_dung="Tạm thu tiền ăn", tu_ky="2026-12", den_ky="2026-12", **waiver)
    return settle(api, present)


@pytest.mark.parametrize("present", [0, 1, 2, 3])
@pytest.mark.parametrize("percent", [1, 50, 99, 100])
def test_doi_soat_mien_giam_theo_ty_le(api, percent, present):
    """QT-HP-03, 05: phụ huynh trả đúng tiền ngày có mặt sau miễn giảm, dù tạm thu trước bao nhiêu."""
    _, first, target = settle_with(api, present, ty_le=percent)
    reconcile(api, target, first)
    net = lambda days: days * TA * (100 - percent) // 100
    line = charges(api, target).get("Quyết toán tiền ăn")
    assert (line["so_tien"] if line else 0) == net(present) - net(3)


@pytest.mark.parametrize("present, paid", [(3, 40_000), (2, 10_000), (1, 0), (0, 0)])
def test_doi_soat_mien_giam_theo_so_tien(api, present, paid):
    """Giảm 50.000 đồng trên 90.000 đồng tạm thu: tiền theo ngày thực tế trừ 50.000, không âm."""
    _, first, target = settle_with(api, present, ty_le=None, muc_tien=50_000)
    reconcile(api, target, first)
    line = charges(api, target).get("Quyết toán tiền ăn")
    assert (line["so_tien"] if line else 0) == paid - 40_000


def test_doi_soat_khi_chua_tam_thu_van_tinh_mien_giam(api):
    tre = child(api)
    new_waiver(api, tre, khoan_ap_dung="Tạm thu tiền ăn", ty_le=50, tu_ky="2026-12", den_ky="2026-12")
    _, first, target = settle(api, 2, estimate=False)
    reconcile(api, target, first)
    assert charges(api, target)["Quyết toán tiền ăn"]["so_tien"] == TA


# ---------------------------------------------------------------- L06: bù trừ
@pytest.mark.parametrize("present, credit", [(2, TA), (0, 3 * TA)])
def test_bu_tru_giam_tien_an_truoc(api, present, credit):
    tre, first, target = settle(api, present)
    reconcile(api, target, first)
    publish(api, target)
    lines = charges(api, target)
    left = owed(api, tre)
    assert left[lines["Tạm thu tiền ăn"]["id"]] == lines["Tạm thu tiền ăn"]["so_tien"] - credit
    assert left[lines["Học phí"]["id"]] == HP and left[lines["Quyết toán tiền ăn"]["id"]] == 0
    reply = receive(api, tre, debt(api, tre))
    assert reply["du_co"] == 0 and debt(api, tre) == 0
    balanced(api)


@pytest.mark.parametrize("missing", [1, 0, -1])
def test_nop_quanh_tong_thong_bao(api, missing):
    """Biên thanh toán: thiếu 1 đồng còn nợ 1 đồng, đúng thì hết nợ, thừa 1 đồng thành dư có."""
    tre, first, target = settle(api, 1)
    reconcile(api, target, first)
    publish(api, target)
    reply = receive(api, tre, debt(api, tre) - missing)
    assert (debt(api, tre), reply["du_co"]) == (max(missing, 0), max(-missing, 0))
    balanced(api)


def test_bu_tru_tran_sang_hoc_phi_khi_tien_an_duoc_mien(api):
    """Kỳ xử lý miễn 100% tiền ăn: khoản giảm trừ chuyển sang học phí, không khoản nào âm."""
    tre = child(api)
    new_waiver(api, tre, khoan_ap_dung="Tạm thu tiền ăn", ty_le=100, tu_ky="2027-01")
    tre, first, target = settle(api, 0)
    reconcile(api, target, first)
    publish(api, target)
    lines, left = charges(api, target), owed(api, tre)
    assert left[lines["Tạm thu tiền ăn"]["id"]] == 0 and left[lines["Học phí"]["id"]] == HP - 3 * TA
    assert min(left.values()) == 0
    balanced(api)


def test_bu_tru_khong_doi_tong_cua_bang(api):
    """Khi bảng không đủ khoản để trừ, phần thừa vẫn còn âm ở dòng quyết toán chứ không mất."""
    tre = child(api)
    new_waiver(api, tre, khoan_ap_dung="Tạm thu tiền ăn", ty_le=100, tu_ky="2027-01")
    new_waiver(api, tre, ty_le=100, tu_ky="2027-01")
    tre, first, target = settle(api, 0)
    reconcile(api, target, first)
    publish(api, target)
    lines, left = charges(api, target), owed(api, tre)
    assert left[lines["Học phí"]["id"]] == left[lines["Tạm thu tiền ăn"]["id"]] == 0
    assert left[lines["Quyết toán tiền ăn"]["id"]] == -3 * TA
    balanced(api)


def test_nang_cap_csdl_cu_thay_view_cong_no(api, tmp_path):
    """CSDL đã phát còn view cũ: mở lại thì được thay, chạy lần hai không đổi gì."""
    from src.infrastructure.schema import prepare_database
    old = tmp_path / "cu.db"
    old.write_bytes(api.template)
    with closing(sqlite3.connect(old)) as db, db:
        current = dict(db.execute("SELECT name,sql FROM sqlite_schema WHERE type='view'"))
        db.execute("DROP VIEW KHOAN_HIEU_LUC")
        db.execute("DROP VIEW KHOAN_GIAM_TRU")
        db.execute("""CREATE VIEW KHOAN_HIEU_LUC AS SELECT id,so_tien AS phai_thu,0 AS da_phan_bo,0 AS da_can_tru,
                      so_tien AS con_no FROM KHOAN_PHAI_THU""")
    settings = dataclasses.replace(api.settings.database, path=old)
    for _ in range(2):
        assert prepare_database(settings) == "upgraded"
        with closing(sqlite3.connect(old)) as db:
            assert dict(db.execute("SELECT name,sql FROM sqlite_schema WHERE type='view'")) == current
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


# ---------------------------------------------------------------- L09: nghỉ dài ngày
def test_chuyen_lop_trong_khoang_nghi_dai_ngay(api):
    """UC-12: trẻ đang nghỉ dài ngày vẫn chuyển lớp được; sang lớp mới vẫn còn trong khoảng nghỉ."""
    tre = child(api)
    move(api, tre, LEAVE, "2026-10-13", end="2026-10-23")
    move(api, tre, "Chuyển lớp", "2026-10-19", to="B")
    assert [in_class(api, tre, day) for day in ("2026-10-16", "2026-10-19", "2026-10-26")] == [["A"], ["B"], ["B"]]
    lock(api, "B", role="gv2", day="2026-10-20")
    assert attendance_of(api, tre, "2026-10-20")["ket_qua"] == "Vắng có phép"


def test_nghi_dai_ngay_duyet_sau_khi_da_hen_chuyen_lop(api):
    tre = child(api)
    move(api, tre, "Chuyển lớp", "2026-10-19", to="B")
    key = move(api, tre, LEAVE, "2026-10-13", end="2026-10-23")
    assert api.get("LICH_SU_XEP_LOP", key)["den_ngay"] == "2026-10-24"
    assert [in_class(api, tre, day) for day in ("2026-10-16", "2026-10-20")] == [["A"], ["B"]]


def test_nhap_lo_chuyen_lop_cho_tre_nghi_dai_ngay(api):
    """Nhập hàng loạt dùng cùng luật với màn hình: chuyển lớp cùng ngày bắt đầu nghỉ dài ngày vẫn nhận."""
    tre = child(api)
    move(api, tre, LEAVE, "2026-10-19", end="2026-10-23")
    rows = [(api.get("TRE", tre)["ma"], "B", "Chuyển lớp", "2026-10-19", "", "Theo đơn")]
    assert load(api, "placements", PLACEMENTS, rows).json["saved"] == 1
    move_id = api.value("SELECT max(id) FROM LICH_SU_XEP_LOP")
    api.ok("bgh", "05", "placement_decide", {"id": move_id, "quyet_dinh": APPROVE})
    assert in_class(api, tre, "2026-10-19") == ["B"]


@pytest.mark.parametrize("kind", ["Thôi học", "Bảo lưu"])
def test_roi_truong_ket_thuc_khoang_nghi_dai_ngay(api, kind):
    tre = child(api)
    leave = move(api, tre, LEAVE, "2026-10-13", end="2026-10-30")
    move(api, tre, kind, "2026-10-19")
    assert api.get("LICH_SU_XEP_LOP", leave)["den_ngay"] == "2026-10-19"
    assert in_class(api, tre, "2026-10-16") == ["A"] and in_class(api, tre, "2026-10-19") == []


@pytest.mark.parametrize("day, status", [("2026-10-12", "Đang học"), ("2026-10-13", LEAVE), ("2026-10-16", LEAVE),
                                         ("2026-10-17", "Đang học")])
def test_ho_so_hien_nghi_dai_ngay_kem_lop(api, day, status):
    """Biên khoảng nghỉ 13–16/10: hồ sơ giữ lớp, nhãn chỉ có trong khoảng."""
    tre = child(api)
    move(api, tre, LEAVE, "2026-10-13", end="2026-10-16")
    api.at(day, "10:00")
    row = next(row for row in api.panel("vp", "04", "children") if row["id"] == tre)
    assert (row["trang_thai"], row["lop"]) == (status, "A")


def test_thoi_hoc_roi_van_hien_thoi_hoc(api):
    """Khoảng nghỉ dài ngày đã duyệt cho ngày sau thôi học không che trạng thái Thôi học."""
    tre = child(api)
    move(api, tre, LEAVE, "2026-10-26", end="2026-10-30")
    move(api, tre, "Thôi học", "2026-10-19")
    api.at("2026-10-27", "10:00")
    row = next(row for row in api.panel("vp", "04", "children") if row["id"] == tre)
    assert (row["trang_thai"], row["lop"]) == ("Thôi học", None)


def leave_count(api):
    return next(((row["so_tre"], row["da_ghi"]) for row in api.panel("gv", "09", "long_leave") if row["lop"] == "A"), None)


def test_dem_nghi_dai_ngay_khong_trung(api):
    """Trước khi có dòng chuyên cần: 1 trẻ, chưa ghi. Sau chốt: đã ghi. Trẻ đến trường thì không còn trong số nghỉ."""
    tre = child(api)
    move(api, tre, LEAVE, "2026-10-13", end="2026-10-16")
    api.at(WED, "07:00")
    assert leave_count(api) == (1, 0)
    lock(api)
    assert leave_count(api) == (1, 1)
    api.at(WED, "10:00")
    api.ok("gv", "08", "trip", {"tre": tre, "loai": "Đón"})
    assert attendance_of(api, tre)["ket_qua"] == "Có mặt" and leave_count(api) is None


def test_nghi_dai_ngay_vao_ban_ban_giao(api):
    """Bản bàn giao sáng ghi trẻ nghỉ dài ngày là Báo nghỉ, không phải Chưa ghi nhận."""
    tre = child(api)
    move(api, tre, LEAVE, "2026-10-13", end="2026-10-16")
    lock(api)
    assert (attendance_of(api, tre)["ban_giao"], attendance_of(api, tre)["ket_qua"]) == ("Báo nghỉ", "Vắng có phép")


# ---------------------------------------------------------------- L13: đề nghị còn chờ của ngày trước
def waiting_request(api):
    """Trẻ đến sau khóa, nhân sự trực ghi nên sinh đề nghị chờ duyệt cho ngày 14/10."""
    tre = child(api)
    lock(api)
    api.at(WED, "10:00")
    api.ok("truc", "08", "trip", {"tre": tre, "loai": "Đón", "gio": "09:30"})
    return tre, api.value("SELECT max(id) FROM DE_NGHI_DIEU_CHINH WHERE trang_thai='Chờ duyệt'")


@pytest.mark.parametrize("day", [WED, "2026-10-15", "2026-11-02"])
def test_de_nghi_con_cho_van_hien_o_cac_ngay_sau(api, day):
    """Người duyệt phải thấy đề nghị thì mới duyệt được: bảng MH-09 và hàng đợi giữ việc còn chờ của ngày cũ."""
    tre, request = waiting_request(api)
    api.at(day, "11:00")
    assert request in [row["id"] for row in api.panel("cc", "09", "adjustments")]
    queue = api.http("GET", "/api/inbox", headers=api.headers("cc")).json["items"]
    assert [item["count"] for item in queue if (item["screen"], item["tab"]) == ("09", "adjustments")] == [1]
    api.ok("cc", "09", "attendance_decide", {"id": request, "quyet_dinh": APPROVE})
    assert attendance_of(api, tre)["ket_qua"] == "Có mặt"
    if day != WED:
        assert request not in [row["id"] for row in api.panel("cc", "09", "adjustments")]


def test_de_nghi_ngay_mai_chua_duyet_duoc_hom_nay(api):
    """Đồng hồ máy chủ lùi lại trước ngày học: không duyệt trước."""
    _, request = waiting_request(api)
    api.at("2026-10-13", "11:00")
    api.refused(409, "bgh", "09", "attendance_decide", {"id": request, "quyet_dinh": APPROVE})
