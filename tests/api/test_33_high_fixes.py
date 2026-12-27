"""Hồi quy quanh các lỗi Cao đã sửa (L07, L08, L10, L11, L12, L14, L15 và phần L32 dùng chung trạng thái làm việc).

Ca tái hiện gốc nằm ở test_20, 23, 25, 26, 27 và 28. Tệp này kiểm biên ngày, giờ, trạng thái và chỗ nối giữa
các phân hệ mà bản sửa mở ra. Kỳ vọng lấy từ tài liệu nghiệp vụ, không lấy từ mã nguồn.
"""
import dataclasses
import logging
import sqlite3
from contextlib import closing

import pytest

from cases import (APPROVE, PAPERS, WED, absence, account, arrive, attendance_of, batch, bill, charges,
                   child, children_of, group, intake_body, line_of, lock, meal_on, move, new_class, new_intake, new_leave,
                   new_line, new_period, new_plan, new_staff, paper, staff, staff_change, substitute_body)
from harness import PASSWORD
from test_20_billing import TA, reconcile, settle

FRI = "2026-10-16"
EXCUSED, UNEXCUSED, UNVERIFIED = "Vắng có phép", "Vắng không phép", "Chờ xác minh"
START, LAST, BACK = "2026-10-19", "2026-10-30", "2026-10-31"  # tạm nghỉ 19/10 đến hết 30/10


def sign_in(api, username, password=PASSWORD):
    return api.http("POST", "/api/login", {"ten_dang_nhap": username, "mat_khau": password})


def login(api, username):
    return sign_in(api, username).status


def demo(api, token):
    return api.http("GET", "/api/demo", headers={"X-Session-Token": token}).status


def new_account(person, username="moi.tao"):
    return {"nhanSu": person, "ten_dang_nhap": username, "password": "Mat-khau-moi-1", "vai_tro_co_ban": "gv"}


# ---------------------------------------------------------------- L07: đăng nhập và phiên theo trạng thái làm việc
@pytest.mark.parametrize("day, status", [("2026-10-18", 200), (START, 401), ("2026-10-25", 401), (LAST, 401), (BACK, 200)])
def test_phien_da_mo_theo_tam_nghi(api, day, status):
    """Phiên mở trước kỳ tạm nghỉ ngừng dùng được trong kỳ nghỉ và dùng lại được sau ngày kết thúc."""
    token = api.token("gv3")
    staff_change(api, staff(api, "GV03"), "Tạm nghỉ", START, LAST)
    api.at(day, "08:00")
    assert demo(api, token) == status
    assert api.screen("gv3", "09", token=token).status == status


@pytest.mark.parametrize("status, end", [("Nghỉ", None), ("Tạm nghỉ", LAST)])
def test_bien_dong_chua_xac_nhan_khong_khoa_dang_nhap(api, status, end):
    staff_change(api, staff(api, "GV03"), status, START, end, confirm=False)
    api.at("2026-10-20", "08:00")
    assert login(api, "gv.mai") == 200


def test_nghi_viec_khong_tu_het_du_co_ngay_ket_thuc(api):
    """Nghỉ việc chỉ hết khi có biến động Đang làm mới được xác nhận."""
    person = staff(api, "GV03")
    staff_change(api, person, "Nghỉ", START, LAST)
    api.at("2026-12-01", "08:00")
    assert login(api, "gv.mai") == 401
    staff_change(api, person, "Đang làm", "2026-12-02")
    assert login(api, "gv.mai") == 401
    api.at("2026-12-02", "00:00")
    assert login(api, "gv.mai") == 200


def test_sai_mat_khau_khong_lo_trang_thai_nghi(api):
    staff_change(api, staff(api, "GV03"), "Nghỉ", "2026-10-13")
    api.at("2026-10-14", "08:00")
    replies = [sign_in(api, name, "Sai-mat-khau-1") for name in ("gv.mai", "gv.an", "khong.co")]
    assert {reply.status for reply in replies} == {401} and len({reply.raw for reply in replies}) == 1


@pytest.mark.parametrize("day, sent", [("2026-10-18", 1), (START, 0), (LAST, 0), (BACK, 1)])
def test_quen_mat_khau_khi_tam_nghi(api, caplog, day, sent):
    """Người đang nghỉ không nhận mã; câu trả lời giống hệt để không lộ trạng thái."""
    staff_change(api, staff(api, "GV03"), "Tạm nghỉ", START, LAST)
    phone = api.value("SELECT sdt FROM NHAN_SU WHERE ma='GV03'")
    api.at(day, "08:00")
    caplog.set_level(logging.INFO, logger="kms.auth")
    reply = api.http("POST", "/api/password/forgot", {"dinh_danh": phone})
    unknown = api.http("POST", "/api/password/forgot", {"dinh_danh": "0999999999"})
    assert (reply.status, reply.json) == (unknown.status, unknown.json)
    assert len([record for record in caplog.records if record.name == "kms.auth"]) == sent


def test_doi_mat_khau_khi_da_nghi_viec(api):
    token = api.token("gv3")
    staff_change(api, staff(api, "GV03"), "Nghỉ", "2026-10-13")
    api.at("2026-10-13", "08:00")
    reply = api.http("POST", "/api/password", {"mat_khau_hien_tai": PASSWORD, "mat_khau_moi": "Mat-khau-moi-9"},
                     headers={"X-Session-Token": token})
    assert reply.status == 401
    api.at("2026-10-12", "08:00")
    assert login(api, "gv.mai") == 200


def test_nghi_ngan_ngay_khong_khoa_phien(api):
    """QT-PC-06: đơn nghỉ ngắn ngày không khóa tài khoản."""
    new_leave(api, "gv", START, "2026-10-20")
    api.at(START, "08:00")
    assert login(api, "gv.an") == 200


# ---------------------------------------------------------------- L11: tạo và mở tài khoản
@pytest.mark.parametrize("day, status", [("2026-10-19", 409), ("2026-10-20", 200), ("2026-10-21", 200)])
def test_tao_tai_khoan_tu_ngay_nhan_viec(api, day, status):
    person = new_staff(api)
    staff_change(api, person, "Đang làm", "2026-10-20")
    api.at(day, "08:00")
    reply = api.do("bgh", "01", "account", new_account(person))
    assert reply.status == status, reply
    assert api.count("TAI_KHOAN", "nhanSu=?", person) == int(status == 200)


def test_bien_dong_nhan_viec_chua_xac_nhan_thi_chua_tao_duoc(api):
    person = new_staff(api)
    staff_change(api, person, "Đang làm", "2026-10-12", confirm=False)
    api.refused(409, "bgh", "01", "account", new_account(person), field="nhanSu")


@pytest.mark.parametrize("day, status", [(START, 409), (LAST, 409), (BACK, 200)])
def test_mo_lai_tai_khoan_theo_tam_nghi(api, day, status):
    """Khóa luôn được phép; chỉ mở lại khi người đó đã trở lại làm việc."""
    staff_change(api, staff(api, "GV03"), "Tạm nghỉ", START, LAST)
    api.at(START, "08:00")
    body = {"id": account(api, "gv.mai"), "ly_do": "Theo quyết định"}
    api.ok("bgh", "01", "account_state", {**body, "trang_thai": "Khóa"})
    api.at(day, "09:00")
    assert api.do("bgh", "01", "account_state", {**body, "trang_thai": "Hoạt động"}).status == status


def test_tao_tai_khoan_cho_nhan_su_khong_ton_tai(api):
    assert api.do("bgh", "01", "account", new_account(9999)).status in (404, 409)
    assert api.count("TAI_KHOAN", "ten_dang_nhap='moi.tao'") == 0


# ---------------------------------------------------------------- L32: cùng một trạng thái ở MH-01 và MH-06
@pytest.mark.parametrize("day, status, locked, action", [
    ("2026-10-18", "Đang làm", False, None), (START, "Tạm nghỉ", False, "Xem xét khóa"), (START, "Tạm nghỉ", True, None),
    (LAST, "Tạm nghỉ", False, "Xem xét khóa"), (BACK, "Đang làm", True, "Xem xét mở"), (BACK, "Đang làm", False, None)])
def test_nhac_doi_chieu_tai_khoan(api, day, status, locked, action):
    person = staff(api, "GV03")
    staff_change(api, person, "Tạm nghỉ", START, LAST)
    if locked:
        api.execute("UPDATE TAI_KHOAN SET trang_thai='Khóa' WHERE nhanSu=?", person)
    api.at(day, "08:00")
    assert next(row for row in api.panel("vp", "06", "staff") if row["id"] == person)["trang_thai"] == status
    assert [row["xu_ly"] for row in api.panel("bgh", "01", "account_follow_up") if row["ma"] == "GV03"] == (
        [action] if action else [])


# ---------------------------------------------------------------- L10: điều kiện đứng lớp
def credential(api, person, kind, number="B1", state="Đã đối chiếu", issued="2018-06-01", **extra):
    return api.ok("vp", "06", "credential", {"nhanSu": person, "so_hieu": number, "loai": kind, "ngay_cap": issued,
                                             "doi_chieu": state, **extra})["id"]


def line_body(api, plan, person, start="2026-11-02", code="A"):
    return {"lop": group(api, code), "giaoVien": person, "phuongAn": plan, "vai_tro": "Phụ lớp", "ca": "Ngày",
            "bat_dau": "07:00", "ket_thuc": "17:30", "tu_ngay": start}


@pytest.mark.parametrize("kind, state, status", [
    ("Cao đẳng sư phạm mầm non", "Đã đối chiếu", 200), ("Cử nhân giáo dục mầm non", "Đã đối chiếu", 200),
    ("Thạc sĩ Giáo dục mầm non", "Đã đối chiếu", 200), ("Trung cấp sư phạm mầm non", "Đã đối chiếu", 409),
    ("Đại học sư phạm Toán", "Đã đối chiếu", 409), ("Chứng chỉ sư phạm mầm non trình độ cao đẳng", "Đã đối chiếu", 409),
    ("Cao đẳng sư phạm mầm non", "Thiếu", 409)])
def test_trinh_do_dung_lop(api, kind, state, status):
    """QT-NS-02: cao đẳng sư phạm mầm non trở lên, đã đối chiếu."""
    person = new_staff(api, teaching=True)
    credential(api, person, kind, state=state)
    reply = api.do("vp", "07", "assignment", line_body(api, new_plan(api), person))
    assert reply.status == status, reply
    assert (person in {row["id"] for row in api.panel("vp", "07", "teachers")}) == (status == 200)


@pytest.mark.parametrize("start, status", [("2026-10-30", 409), ("2026-10-31", 200), ("2026-11-02", 200)])
def test_phan_cong_tu_ngay_het_tam_nghi(api, start, status):
    """Xét trạng thái tại ngày bắt đầu của dòng phân công, không xét ngày lập."""
    person = new_staff(api, teaching=True, degree=True)
    staff_change(api, person, "Tạm nghỉ", START, LAST)
    assert api.do("vp", "07", "assignment", line_body(api, new_plan(api, start=start), person, start)).status == status


@pytest.mark.parametrize("change", ["nghỉ việc", "đóng lớp", "bằng bị trả lại"])
def test_kiem_lai_dieu_kien_khi_duyet(api, change):
    """Hồ sơ đổi giữa lúc lập và lúc duyệt: phương án không được duyệt và giữ nguyên trạng thái."""
    person = new_staff(api, teaching=True, degree=True)
    plan = new_plan(api)
    new_line(api, plan, person)
    api.ok("vp", "07", "plan_submit", {"id": plan})
    if change == "nghỉ việc":
        staff_change(api, person, "Nghỉ", "2026-11-01")
    elif change == "đóng lớp":
        api.execute("UPDATE HIEU_LUC_LOP SET den_ngay='2026-11-02' WHERE lop=?", group(api, "A"))
    else:
        api.execute("UPDATE VAN_BANG SET doi_chieu='Thiếu' WHERE nhanSu=?", person)
    api.refused(409, "bgh", "07", "plan_decide", {"id": plan, "quyet_dinh": APPROVE})
    assert api.get("PHUONG_AN_PHAN_CONG", plan)["trang_thai"] == "Chờ duyệt"


def test_doi_gvcn_sang_nguoi_chua_du_dieu_kien(api):
    old = line_of(api, "A")["giaoVien"]
    body = {"lop": group(api, "A"), "nguoiBanGiao": old, "tu_ngay": "2026-11-02", "ly_do": "Luân chuyển"}
    fields = {spec["name"] for action in api.screen("vp", "07").json["actions"] if action["key"] == "homeroom_change"
              for spec in action["fields"]}
    target = next(name for name in ("gvcn", "giaoVien") if name in fields)
    start = next(name for name in ("tu_ngay", "ngay_hieu_luc") if name in fields)
    body = {name: value for name, value in {**body, start: "2026-11-02"}.items() if name in fields}
    for name in fields - set(body) - {target}:
        body[name] = "PA-GVCN" if name == "ma" else "Bàn giao đủ sổ sách"
    before = api.count("PHAN_CONG")
    api.blocked("vp", "07", "homeroom_change", {**body, target: new_staff(api, teaching=True)})
    assert api.count("PHAN_CONG") == before


def test_nguoi_day_thay_phai_co_bang(api):
    body = substitute_body(api, person=new_staff(api, teaching=True))
    api.refused(409, "vp", "07", "assignment", body, field="giaoVien")


def test_danh_sach_chon_giao_vien(api):
    """YC-NS-05: chỉ nhân sự đủ điều kiện; phó hiệu trưởng có bằng nằm trong danh sách, kế toán thì không."""
    ready = new_staff(api, teaching=True, degree=True)
    waiting = new_staff(api, degree=True, number=98)
    shown = {row["id"] for row in api.panel("vp", "07", "teachers")}
    deputy = api.value("SELECT nhanSu FROM TAI_KHOAN WHERE vai_tro_co_ban='deputy'")
    assert {ready, deputy, staff(api, "GV01"), staff(api, "GV02"), staff(api, "GV03")} <= shown
    assert not shown & {waiting, staff(api, "KT01"), staff(api, "VP01")}


def test_nang_cap_csdl_cu_bo_sung_ho_so_nhan_su_mau(api, tmp_path):
    """Bản demo cũ thiếu xác nhận làm việc và bằng: nâng cấp thêm đúng một lần, không đè dòng người dùng đã sửa."""
    from src.infrastructure.schema import prepare_database
    settings = dataclasses.replace(api.settings.database, path=tmp_path / "cu.db")
    settings.path.write_bytes(api.template)
    with closing(sqlite3.connect(settings.path)) as db, db:
        db.execute("DELETE FROM BIEN_DONG_NHAN_SU WHERE nhanSu IN (2,5,6,7,8,9)")
        db.execute("DELETE FROM VAN_BANG WHERE nhanSu IN (3,4,8,9)")
        db.execute("INSERT INTO VAN_BANG(nhanSu,loai,so_hieu,ngay_cap,doi_chieu) VALUES (3,'Trung cấp','TC1','2010-01-01','Thiếu')")
    counts = []
    for _ in range(2):
        prepare_database(settings)
        with closing(sqlite3.connect(settings.path)) as db:
            counts.append((dict(db.execute("SELECT nhanSu,count(*) FROM BIEN_DONG_NHAN_SU GROUP BY 1")),
                           dict(db.execute("SELECT nhanSu,group_concat(loai) FROM VAN_BANG GROUP BY 1"))))
    assert counts[0] == counts[1]
    assert counts[0][0] == dict.fromkeys(range(1, 10), 1)
    assert counts[0][1][3] == "Trung cấp" and "mầm non" in counts[0][1][4]


# ---------------------------------------------------------------- L08: đối soát nhiều lần
def settlements(api, target):
    return [row["so_tien"] for row in api.rows(
        "SELECT so_tien FROM KHOAN_PHAI_THU WHERE loai='Quyết toán tiền ăn' AND bang=? ORDER BY id", target)]


def correct_to_present(api, tre, day):
    """Bổ sung lượt đón của ngày đã khóa rồi được duyệt thành Có mặt."""
    record = attendance_of(api, tre, day)
    api.at(day, "10:00")
    api.ok("truc", "08", "trip", {"tre": tre, "loai": "Đón", "gio": "08:00"})
    request = api.value("SELECT id FROM DE_NGHI_DIEU_CHINH WHERE chuyenCan=? AND trang_thai='Chờ duyệt'", record["id"])
    api.ok("bgh", "09", "attendance_decide", {"id": request, "quyet_dinh": APPROVE})
    api.at("2027-01-05", "10:00")


def follow_up(api, tre):
    return [row for row in api.panel("kt", "12", "finance_follow_up") if row["tre"] == tre and "đối soát" in row["can_cu"]]


def test_doi_soat_ba_lan_ve_dung_tong(api):
    """0 → 1 → 3 ngày có mặt: tổng các dòng luôn bằng thực tế trừ tạm thu, lần cuối về đúng 0 đồng."""
    tre, first, target = settle(api, 0)
    reconcile(api, target, first)
    assert settlements(api, target) == [-3 * TA] and not follow_up(api, tre)
    correct_to_present(api, tre, "2026-12-01")
    assert len(follow_up(api, tre)) == 1
    reconcile(api, target, first)
    assert settlements(api, target) == [-3 * TA, TA] and not follow_up(api, tre)
    correct_to_present(api, tre, "2026-12-02")
    correct_to_present(api, tre, "2026-12-03")
    row = reconcile(api, target, first)
    assert settlements(api, target) == [-3 * TA, TA, 2 * TA]
    assert (row["lan_tinh"], row["ngay_co_mat"], row["tien_quyet_toan"]) == (3, 3, 3 * TA)
    reconcile(api, target, first)
    assert len(settlements(api, target)) == 3


def test_doi_soat_lai_vao_bang_ky_sau_khi_bang_cu_da_phat_hanh(api):
    """Dòng quyết toán cũ đã phát hành ở bảng tháng 1: phần còn lại ghi vào bảng nháp đầu tiên sau đó."""
    tre, first, target = settle(api, 1)
    reconcile(api, target, first)
    api.ok("kt", "12", "bill_submit", {"id": target})
    api.ok("bgh", "12", "bill_decide", {"id": target, "quyet_dinh": APPROVE})
    api.ok("kt", "12", "bill_publish", {"id": target})
    correct_to_present(api, tre, "2026-12-02")
    later = bill(api, tre, new_period(api, "2027-02", "2027-02-01", "2027-02-28", "2027-02-10"))
    api.refused(409, "kt", "12", "reconcile", {"id": target, "kyGoc": first})
    reconcile(api, later, first)
    assert (settlements(api, target), settlements(api, later)) == ([-2 * TA], [TA])


def test_doi_soat_lai_khi_treo_khong_ghi(api):
    tre, first, target = settle(api, 1)
    reconcile(api, target, first)
    api.at("2026-12-02", "10:00")
    api.ok("truc", "08", "trip", {"tre": tre, "loai": "Đón", "gio": "08:00"})
    api.at("2027-01-05", "10:00")
    assert reconcile(api, target, first)["trang_thai"] == "Treo"
    assert settlements(api, target) == [-2 * TA]


def test_doi_soat_lan_hai_khong_lay_so_cua_tre_khac(api):
    tre, first, target = settle(api, 1)
    reconcile(api, target, first)
    other = children_of(api, "A", "2026-12-01")[0]
    assert other != tre
    period = api.get("BANG_PHAI_THU", target)["ky"]
    mine = bill(api, other, period)
    reconcile(api, mine, first)
    assert settlements(api, mine) == []  # không tạm thu, không đi học: không có gì để quyết toán


# ---------------------------------------------------------------- L12: hai phiên thực đơn cùng bữa
def second_menu(api, *kinds):
    menu = api.ok("bep", "10", "menu", {"tuan": "2026-10-12"})["id"]
    meals = [api.ok("bep", "10", "meal", {"thucDon": menu, "ngay": WED, "bua": kind, "mon": "Phở"})["id"] for kind in kinds]
    api.ok("bep", "10", "menu_submit", {"id": menu})
    api.ok("bgh", "10", "menu_decide", {"id": menu, "quyet_dinh": APPROVE})
    return meals


def test_phien_moi_khong_chan_bua_khac_lop_khac(api):
    """Khóa đúng bữa, đúng lớp, đúng ngày: bữa xế của lớp A và bữa trưa của lớp B vẫn chốt được."""
    batch(api)
    api.at(WED, "10:00")
    lunch, snack = second_menu(api, "Trưa", "Xế")
    a, b = group(api, "A"), group(api, "B")
    api.refused(409, "gv", "11", "meal_count", {"lop": a, "bua": lunch})
    api.ok("gv2", "11", "meal_count", {"lop": b, "bua": lunch})
    api.refused(409, "gv2", "11", "meal_count", {"lop": b, "bua": meal_on(api)})
    api.at(WED, "14:30")
    api.ok("gv", "11", "meal_count", {"lop": a, "bua": snack})
    assert api.count("CHOT_SUAT") - api.count("CHOT_SUAT", "ngayLop NOT IN (SELECT id FROM NGAY_LOP WHERE ngay_hoc=?)", WED) == 3


def notices(api, role, text):
    return [row["text"] for row in api.screen(role, "11").json["notices"] if text in row["text"]]


def test_loi_nhac_mot_lan_cho_moi_bua(api):
    """Hai phiên đã duyệt cùng có bữa trưa: mỗi lớp chỉ một lời nhắc, chốt rồi thì thôi nhắc."""
    api.at(WED, "10:00")
    second_menu(api, "Trưa")
    assert len(notices(api, "gv", "bữa trưa")) == 1
    batch(api, present=0, hour="10:05")
    assert not [text for text in notices(api, "gv", "bữa trưa") if "tới mốc chốt" in text]
    assert len([text for text in notices(api, "bep", "Lớp A · bữa trưa") if "cần giao" in text]) == 1


# ---------------------------------------------------------------- L14: giấy tờ bắt buộc của mốc duyệt
@pytest.mark.parametrize("names", [
    ("PHIẾU ĐĂNG KÝ NHẬP HỌC", "Giấy khai sinh (bản sao)", "Thoả thuận nhập học đã ký"),
    ("Phiếu đăng kí", "khai  sinh", "thỏa thuận nhập học"), tuple(PAPERS)])
def test_ten_giay_to_ghi_khac_cach(api, names):
    made = api.ok("vp", "04", "intake_submit", intake_body(giay_to=[paper(name) for name in names]))
    assert made["con_thieu"] == []


@pytest.mark.parametrize("kind", PAPERS)
def test_hen_nop_sau_giay_bat_buoc_van_chan_trinh(api, kind):
    """Hẹn ngày nộp muộn hơn hôm nay không làm giấy của mốc duyệt thành không bắt buộc."""
    papers = [paper(other) for other in PAPERS if other != kind] + [
        paper(kind, "2026-10-30", "Thiếu", None, hen_bo_sung="2026-10-30")]
    api.refused(409, "vp", "04", "intake_submit", intake_body(giay_to=papers), text=kind)
    assert api.ok("vp", "04", "intake", intake_body(giay_to=papers))["con_thieu"] == [kind + " chưa đối chiếu"]


def test_ho_so_khong_co_giay_nao_neu_du_ba_loai(api):
    assert api.ok("vp", "04", "intake", intake_body(giay_to=[]))["con_thieu"] == list(PAPERS)


def test_giay_bi_tra_lai_sau_khi_trinh_thi_khong_duyet(api):
    made = new_intake(api, submit=True)
    api.execute("UPDATE GIAY_TO_TIEP_NHAN SET doi_chieu='Thiếu',ngay_nhan=NULL WHERE dot=? AND loai=?", made["id"], PAPERS[2])
    api.refused(409, "bgh", "04", "intake_decide", {"id": made["id"], "quyet_dinh": APPROVE}, text=PAPERS[2])
    assert api.get("DOT_TIEP_NHAN", made["id"])["trang_thai"] == "Chờ duyệt"


# ---------------------------------------------------------------- L15: kết luận vắng
def conclude(api, tre, result=UNEXCUSED, role="gv"):
    return api.do(role, "09", "absence_conclude", {"tre": tre, "ket_qua": result, "can_cu": "Đã gọi mẹ"})


@pytest.mark.parametrize("hour, status", [("00:00", 200), ("08:29", 200), ("08:30", 200), ("08:45", 200), ("08:59", 200),
                                          ("09:00", 409), ("16:00", 409)])
@pytest.mark.parametrize("result", [EXCUSED, UNEXCUSED])
def test_ket_luan_truoc_moc_khoa(api, hour, status, result):
    """QT-DD-03: trước 09:00 giáo viên kết luận trực tiếp, từ 09:00 phải qua đề nghị."""
    tre = child(api)
    api.at(WED, hour)
    reply = conclude(api, tre, result)
    assert reply.status == status, reply
    if status == 200:
        lock(api)
        row = attendance_of(api, tre)
        assert (row["ket_qua"], row["can_cu_ket_luan"], row["luc_ket_luan"]) == (result, "Đã gọi mẹ", f"{WED} {hour}")
        assert row["nguoi_ket_luan"] == account(api, "gv.an")
    else:
        assert api.count("CHUYEN_CAN_NGAY", "ket_luan_vang IS NOT NULL AND ngay_hoc=?", WED) == 0


def test_luot_don_thang_ket_luan_va_huy_thi_quay_ve(api):
    """QT-DD-05, UC-08 'Hủy trước mốc khóa': hủy lượt đón thì về kết luận giáo viên đã ghi trước đó."""
    tre = child(api)
    api.at(WED, "07:20")
    assert conclude(api, tre).status == 200
    trip = arrive(api, tre, "07:40")
    assert attendance_of(api, tre)["ket_qua"] == "Có mặt"
    assert conclude(api, tre).status == 409  # đang có lượt đón hợp lệ
    api.at(WED, "08:05")
    api.ok("gv", "08", "cancel", {"id": trip, "ly_do": "Ghi nhầm trẻ"})
    assert attendance_of(api, tre)["ket_qua"] == UNEXCUSED


def test_ket_luan_khac_bao_nghi_va_huy_bao_nghi(api):
    """Có báo nghỉ, giáo viên xác minh là không phép; hủy báo nghỉ sau đó không làm mất kết luận."""
    tre = child(api)
    notice = absence(api, tre)
    api.at(WED, "07:30")
    assert conclude(api, tre).json["ket_qua"] == UNEXCUSED
    assert attendance_of(api, tre)["baoNghi"] == notice
    api.ok("vp", "08", "absence_cancel", {"id": notice, "ly_do": "Báo nhầm ngày"})
    assert attendance_of(api, tre)["ket_qua"] == UNEXCUSED


def test_doi_va_rut_ket_luan(api):
    tre = child(api)
    api.at(WED, "07:30")
    assert conclude(api, tre, UNVERIFIED).status == 409  # chưa có gì để rút
    assert conclude(api, tre, EXCUSED).json["ket_qua"] == EXCUSED
    assert conclude(api, tre, EXCUSED).status == 409  # lặp lại
    assert conclude(api, tre, UNEXCUSED).json["ket_qua"] == UNEXCUSED
    assert conclude(api, tre, UNVERIFIED).json["ket_qua"] == UNVERIFIED
    row = attendance_of(api, tre)
    assert (row["ket_luan_vang"], row["can_cu_ket_luan"], row["nguoi_ket_luan"], row["luc_ket_luan"]) == (None,) * 4


@pytest.mark.parametrize("day, status", [(WED, 200), ("2026-10-15", 409), (FRI, 409)])
def test_nghi_dai_ngay_khong_sua_thanh_khong_phep(api, day, status):
    """QT-DD-06, UC-13: ngày trong khoảng nghỉ dài ngày không sửa tay sang Vắng không phép."""
    tre = child(api)
    move(api, tre, "Nghỉ dài ngày", "2026-10-15", end=FRI)
    api.at(day, "08:00")
    assert conclude(api, tre).status == status


@pytest.mark.parametrize("hour, label", [("before", "Báo nghỉ"), ("after", "Chưa ghi nhận")])
def test_ket_luan_vao_ban_ban_giao_theo_moc(api, hour, label):
    """Bản bàn giao chỉ gồm điều đã biết tại mốc: kết luận sau mốc không đổi bản đã lưu."""
    cutoff = api.panel("bgh", "03", "config")[0]["ban_giao"]
    tre = child(api)
    minute = f"{int(cutoff[:2]) * 60 + int(cutoff[3:]) + (0 if hour == 'before' else 1):d}"
    at = f"{int(minute) // 60:02d}:{int(minute) % 60:02d}"
    if hour == "before":
        api.at(WED, "07:30")
    else:
        api.at(WED, at)
    assert conclude(api, tre, EXCUSED).status == 200
    lock(api)
    row = attendance_of(api, tre)
    assert (row["ket_qua"], row["ban_giao"]) == (EXCUSED, label)


def test_ket_luan_khong_tao_suat_an(api):
    tre = child(api)
    api.at(WED, "07:30")
    conclude(api, tre, EXCUSED)
    key = batch(api, present=0)
    assert api.get("CHOT_SUAT", key)["so_ban_dau"] == 0


@pytest.mark.parametrize("role, status", [("gv2", 403), ("vp", 403), ("bgh", 403), ("cc", 403), ("truc", 403), ("gv", 200)])
def test_ai_duoc_ket_luan(api, role, status):
    api.at(WED, "08:00")
    assert conclude(api, child(api), role=role).status == status


def request(api, tre, result=UNEXCUSED, role="gv"):
    body = {"id": attendance_of(api, tre)["id"], "ly_do": "Phụ huynh phản hồi muộn", "chung_cu": "Gọi mẹ 10:05"}
    return api.do(role, "09", "attendance_request", {**body, "ket_qua": result} if result else body)


def pending(api, tre):
    return api.rows("""SELECT a.* FROM DE_NGHI_DIEU_CHINH a JOIN CHUYEN_CAN_NGAY c ON c.id=a.chuyenCan WHERE c.tre=?""", tre)


def test_xac_minh_sau_moc_khoa(api):
    """UC-14 'Xác minh sau mốc khóa': đề nghị 10:05, duyệt 10:15 → Vắng không phép; trước khi duyệt giữ nguyên."""
    tre = child(api)
    lock(api)
    api.at(WED, "10:05")
    key = request(api, tre).json["id"]
    line = pending(api, tre)[0]
    assert (line["truoc"], line["sau"], line["trang_thai"]) == (UNVERIFIED, UNEXCUSED, "Chờ duyệt")
    assert attendance_of(api, tre)["ket_qua"] == UNVERIFIED
    api.at(WED, "10:15")
    api.ok("bgh", "09", "attendance_decide", {"id": key, "quyet_dinh": APPROVE})
    row = attendance_of(api, tre)
    assert (row["ket_qua"], row["ket_luan_vang"], row["luc_ket_luan"]) == (UNEXCUSED, UNEXCUSED, f"{WED} 10:05")


def test_tu_choi_de_nghi_ket_luan(api):
    tre = child(api)
    lock(api)
    api.at(WED, "10:05")
    api.ok("bgh", "09", "attendance_decide", {"id": request(api, tre).json["id"], "quyet_dinh": "Từ chối", "ly_do": "Thiếu"})
    row = attendance_of(api, tre)
    assert (row["ket_qua"], row["ket_luan_vang"]) == (UNVERIFIED, None)


def test_de_nghi_ket_luan_khi_khong_doi_gi(api):
    tre = child(api)
    api.at(WED, "08:00")
    assert conclude(api, tre, EXCUSED).status == 200
    lock(api)
    api.at(WED, "10:05")
    assert request(api, tre, EXCUSED).status == 409
    assert request(api, tre, UNEXCUSED).status == 200


def test_de_nghi_ket_luan_tre_da_co_luot_don(api):
    tre = child(api)
    arrive(api, tre)
    lock(api)
    api.at(WED, "10:05")
    assert request(api, tre).status == 409
    assert pending(api, tre) == []


def test_tre_den_sau_khi_de_nghi_ket_luan_thi_khong_duyet_duoc(api):
    """Căn cứ đổi giữa lúc đề nghị và lúc duyệt: lượt đón mới thắng, kết quả Có mặt được giữ."""
    tre = child(api)
    lock(api)
    api.at(WED, "10:05")
    key = request(api, tre).json["id"]
    api.at(WED, "10:10")
    api.ok("gv", "08", "trip", {"tre": tre, "loai": "Đón", "gio": "10:10"})
    api.refused(409, "bgh", "09", "attendance_decide", {"id": key, "quyet_dinh": APPROVE})
    row = attendance_of(api, tre)
    assert (row["ket_qua"], row["ket_luan_vang"]) == ("Có mặt", None)


def test_de_nghi_ket_luan_khong_treo_doi_soat(api):
    """QT-DD-07: chỉ đề nghị có thể đổi Có mặt mới làm treo đối soát."""
    tre, first, target = settle(api, 2)
    api.at("2026-12-03", "10:00")
    body = {"id": attendance_of(api, tre, "2026-12-03")["id"], "ly_do": "x", "chung_cu": "y", "ket_qua": UNEXCUSED}
    api.ok("gv", "09", "attendance_request", body)
    api.at("2027-01-04", "10:00")
    assert reconcile(api, target, first)["trang_thai"] == "Đã đối soát"
    assert charges(api, target)["Quyết toán tiền ăn"]["so_tien"] == -TA


def test_bo_can_cu_bao_nghi_van_nhu_cu(api):
    """Đề nghị không kèm kết luận là luồng bỏ căn cứ báo nghỉ: gỡ liên kết, kết quả vẫn Chờ xác minh (QT-DD-02)."""
    tre = child(api)
    notice = absence(api, tre)
    arrive(api, children_of(api, "A", WED)[0], "08:50")  # đã qua mốc bàn giao: lớp được lập bảng, có báo nghỉ
    row = attendance_of(api, tre)
    assert (row["ket_qua"], row["ban_giao"], row["baoNghi"]) == (UNVERIFIED, "Báo nghỉ", notice)
    lock(api)
    api.at(WED, "10:05")
    key = request(api, tre, None).json["id"]
    api.ok("bgh", "09", "attendance_decide", {"id": key, "quyet_dinh": APPROVE})
    row = attendance_of(api, tre)
    assert (row["ket_qua"], row["baoNghi"]) == (UNVERIFIED, None)


def test_ghi_dung_lop_giu_ket_luan(api):
    """QT-XL-05: chuyển lớp hồi tố mang theo kết luận và căn cứ sang lớp đúng."""
    tre = child(api)
    api.at(WED, "08:00")
    assert conclude(api, tre).status == 200
    lock(api)
    api.at("2026-10-15", "10:00")
    move(api, tre, "Chuyển lớp", WED, to="B")
    key = next(row["id"] for row in pending(api, tre) if row["loai"] == "Ghi đúng lớp")
    api.ok("deputy", "09", "attendance_decide", {"id": key, "quyet_dinh": APPROVE})
    row = attendance_of(api, tre)
    assert (row["ket_qua"], row["ket_luan_vang"], row["can_cu_ket_luan"]) == (UNEXCUSED, UNEXCUSED, "Đã gọi mẹ")


def test_bang_tre_chua_den(api):
    """Danh sách xác minh gồm trẻ của lớp mình chưa có lượt đón, không gồm trẻ nghỉ dài ngày."""
    group_a = children_of(api, "A", WED)
    came, away, noted = group_a[-1], group_a[-2], group_a[-3]
    move(api, away, "Nghỉ dài ngày", WED, end=FRI)
    absence(api, noted)
    arrive(api, came)
    rows = {row["id"]: row for row in api.panel("gv", "09", "not_arrived")}
    assert set(rows) == set(group_a) - {came, away}
    assert rows[noted]["bao_nghi"] == "Về quê"
    assert conclude(api, noted).status == 200
    assert next(row for row in api.panel("gv", "09", "not_arrived") if row["id"] == noted)["ket_qua"] == UNEXCUSED


def test_lop_moi_chua_co_ai_van_mo_duoc_man_hinh(api):
    new_class(api, approve=True)
    assert api.screen("gv", "09").status == 200
