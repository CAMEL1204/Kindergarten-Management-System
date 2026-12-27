"""Luồng nối nhiều phân hệ và bộ lọc tệp xuất: hồi tố đi hết vòng, xác minh vắng sau khóa, đổi giáo viên giữa kỳ,
mở lớp không có lớp nguồn, bản bàn giao tạo bù (UC-10, UC-12, UC-13, UC-14, UC-17, YC-BC-04).

Nhóm ca này được thêm sau khi đo độ phủ mã nguồn, để lấp các nhánh nghiệp vụ mà các tệp trước chưa đi qua.
"""
import csv
import io
import urllib.parse

import pytest

from cases import (APPROVE, NOV, OCT, REJECT, WED, absence, account, arrive, attendance_of, batch, bill, child, children_of,
                   enroll, group, lock, move, new_care, new_entry, new_intake, new_menu, new_opening, new_staff, paper,
                   receive, report, voucher)

THU, FRI = "2026-10-15", "2026-10-16"


# ---------------------------------------------------------------- hồi tố đi hết vòng
def moved_after_lock(api, day=WED, hour="09:30"):
    """Trẻ Có mặt ở lớp A ngày 14/10 đã khóa; sau đó duyệt chuyển sang lớp B, hiệu lực từ chính ngày 14/10."""
    tre = child(api)
    arrive(api, tre)
    lock(api)
    api.at(day, hour)
    placement = move(api, tre, "Chuyển lớp", WED, to="B")
    return tre, api.value("SELECT id FROM DE_NGHI_DIEU_CHINH WHERE xepLopDich=?", placement)


def class_of_record(api, tre):
    return api.get("NGAY_LOP", attendance_of(api, tre)["ngayLop"])["lop"]


@pytest.mark.parametrize("day, hour", [(WED, "09:30"), (FRI, "10:00")], ids=["duyệt trong ngày", "duyệt hai ngày sau"])
def test_duyet_doi_chieu_hoi_to_ghi_dung_lop(api, day, hour):
    """UC-12 'Ghi hồi tố', UC-14: duyệt xong, dòng chuyên cần thuộc lớp B, kết quả giữ nguyên, không đếm trùng trẻ."""
    tre, request = moved_after_lock(api, day, hour)
    assert class_of_record(api, tre) == group(api, "A"), "Chưa duyệt thì dòng cũ phải giữ nguyên"
    api.ok("bgh", "09", "attendance_decide", {"id": request, "quyet_dinh": APPROVE})
    assert class_of_record(api, tre) == group(api, "B") and attendance_of(api, tre)["ket_qua"] == "Có mặt"
    assert api.count("CHUYEN_CAN_NGAY", "tre=? AND ngay_hoc=? AND trang_thai_dong='Hiệu lực'", tre, WED) == 1
    done = api.get("DE_NGHI_DIEU_CHINH", request)
    assert (done["trang_thai"], done["nguoi_duyet"], done["luc_duyet"]) == ("Đã duyệt", 2, f"{day} {hour}")

@pytest.mark.parametrize("day, hour", [(WED, "10:30"), ("2026-10-15", "08:00"), (FRI, "10:00"), ("2026-11-02", "08:00")],
                         ids=["trong ngày", "hôm sau", "hai ngày sau", "ngày học đầu kỳ sau"])
@pytest.mark.parametrize("decision, result", [(APPROVE, "Có mặt"), ("Từ chối", "Chờ xác minh")], ids=["duyệt", "từ chối"])
def test_quyet_dinh_de_nghi_den_het_han(api, day, hour, decision, result):
    """QT-DD-07: đề nghị của kỳ phải được duyệt hoặc từ chối trước ngày học đầu tiên của kỳ kế tiếp, không chỉ trong ngày."""
    tre = child(api)
    lock(api)
    api.at(WED, "10:00")
    api.ok("truc", "08", "trip", {"tre": tre, "loai": "Đón", "gio": "09:50"})
    request = api.value("SELECT id FROM DE_NGHI_DIEU_CHINH WHERE chuyenCan=? AND trang_thai='Chờ duyệt'",
                        attendance_of(api, tre)["id"])
    api.at(day, hour)
    api.ok("bgh", "09", "attendance_decide", {"id": request, "quyet_dinh": decision, "ly_do": "Đã đối chiếu"})
    assert attendance_of(api, tre)["ket_qua"] == result


def test_tu_choi_doi_chieu_hoi_to(api):
    tre, request = moved_after_lock(api)
    api.ok("bgh", "09", "attendance_decide", {"id": request, "quyet_dinh": REJECT, "ly_do": "Trẻ học lớp A hôm đó"})
    assert class_of_record(api, tre) == group(api, "A") and attendance_of(api, tre)["ket_qua"] == "Có mặt"


def test_nguoi_duoc_cap_mot_lop_khong_duyet_sang_lop_khac(api):
    """Vai cc chỉ có phạm vi lớp A, không được ghi dòng chuyên cần vào lớp B."""
    _, request = moved_after_lock(api)
    api.refused(403, "cc", "09", "attendance_decide", {"id": request, "quyet_dinh": APPROVE})


# ---------------------------------------------------------------- báo nghỉ và chuyên cần
def test_huy_bao_nghi_giua_ban_giao_va_khoa(api):
    """UC-13: 08:30 bàn giao, 08:40 hủy báo nghỉ → kết quả về Chờ xác minh, bản bàn giao đã chụp không đổi."""
    tre = child(api)
    notice = absence(api, tre)
    api.app.capture_handover(WED, "08:30")
    label = attendance_of(api, tre)["ban_giao"]
    api.at(WED, "08:40")
    api.ok("gv", "08", "absence_cancel", {"id": notice, "ly_do": "Trẻ đi học"})
    row = attendance_of(api, tre)
    assert (row["ket_qua"], row["ban_giao"], row["baoNghi"]) == ("Chờ xác minh", label, None)


def test_xac_minh_vang_co_phep_sau_khoa_roi_bo_can_cu(api):
    """UC-14 'Thủ công từ giáo viên': giáo viên chọn kết luận, duyệt mới đổi; bỏ căn cứ báo nghỉ thì kết luận vẫn giữ."""
    tre = child(api)
    absence(api, tre)
    lock(api)
    for minute, chosen in (("09:30", {"ket_qua": "Vắng có phép"}), ("10:00", {})):
        before = attendance_of(api, tre)["ket_qua"]
        api.at(WED, minute)
        key = api.ok("gv", "09", "attendance_request", {"id": attendance_of(api, tre)["id"], "ly_do": "Xác minh lại",
                                                         "chung_cu": "Mẹ gọi điện", **chosen})["id"]
        assert attendance_of(api, tre)["ket_qua"] == before
        api.ok("cc", "09", "attendance_decide", {"id": key, "quyet_dinh": APPROVE})
        assert attendance_of(api, tre)["ket_qua"] == "Vắng có phép"
    assert attendance_of(api, tre)["baoNghi"] is None


# ---------------------------------------------------------------- bản bàn giao sáng tự động
@pytest.mark.parametrize("hour, made", [("08:29", False), ("08:30", True), ("10:00", True)])
def test_ban_giao_tu_dong_theo_dong_ho(api, hour, made):
    """UC-13 bước 4: tới mốc bàn giao hệ thống tự chụp cho mọi lớp; mở máy muộn thì tạo bù."""
    api.at(WED, hour)
    api.app.capture_handover()
    assert api.count("NGAY_LOP", "ngay_hoc=? AND luc_tao_ban_giao IS NOT NULL", WED) == (3 if made else 0)


def test_ban_giao_tao_bu_lay_du_lieu_tai_moc(api):
    early, late = children_of(api, "A", WED)[-2:]
    arrive(api, early, "08:00")
    api.at(WED, "08:45")
    trip = api.ok("gv", "08", "trip", {"tre": late, "loai": "Đón", "gio": "08:20"})["id"]
    api.at(WED, "10:00")
    api.app.capture_handover()
    assert api.get("LUOT_GIAO_NHAN", trip)["luc_ghi"] == f"{WED} 08:45"
    assert (attendance_of(api, early)["ban_giao"], attendance_of(api, late)["ban_giao"]) == ("Có mặt", "Chưa ghi nhận")


# ---------------------------------------------------------------- đổi giáo viên giữa kỳ, một báo cáo mỗi kỳ
@pytest.fixture()
def successor(api):
    """Giáo viên mới nhận chủ nhiệm lớp A từ 16/11; trả về token của người đó."""
    person = new_staff(api, teaching=True, degree=True)
    api.ok("bgh", "01", "account", {"nhanSu": person, "ten_dang_nhap": "gv.tam", "password": "Mat-khau-moi-1",
                                     "vai_tro_co_ban": "gv"})
    plan = api.ok("vp", "07", "homeroom_change", {"lop": group(api, "A"), "giaoVien": person, "tu_ngay": "2026-11-16",
                                                   "ly_do": "Giáo viên cũ chuyển công tác"})["id"]
    api.ok("bgh", "07", "plan_decide", {"id": plan, "quyet_dinh": APPROVE})
    return api.login("gv.tam", "Mat-khau-moi-1")


NOVEMBER = {"loai": "CC", "hinh_thuc": "Định kỳ", "ky": "2026-11", "pham_vi": "A"}
TAKE_OVER = {**NOVEMBER, "tiep_nhan": "Tiếp nhận bàn giao"}


def old_teacher_draft(api):
    api.at("2026-11-10", "08:00")
    key = api.ok("gv", "14", "report", NOVEMBER)["id"]
    api.at("2026-11-16", "08:00")
    return key


def test_giao_vien_moi_tiep_nhan_bao_cao(api, successor):
    """QT-BC-06: vẫn chỉ một báo cáo trong kỳ khi giáo viên đổi; người mới tiếp nhận đúng hồ sơ cũ và gửi được."""
    draft = old_teacher_draft(api)
    api.refused(409, "gv", "14", "report", NOVEMBER, token=successor)
    taken = api.ok("gv", "14", "report", TAKE_OVER, token=successor)["id"]
    assert taken == draft and api.count("BAO_CAO", "ky='2026-11' AND pham_vi='A'") == 1
    api.ok("gv", "14", "report_send", {"id": taken}, token=successor)
    assert api.get("PHIEN_BAN_BAO_CAO", taken)["trang_thai"] == "Đã gửi"


def test_khong_tiep_nhan_ngoai_phan_cong(api, successor):
    """Giáo viên lớp B không tiếp nhận được báo cáo lớp A; không có báo cáo cũ thì không có gì để tiếp nhận."""
    api.at("2026-11-16", "08:00")
    api.refused(409, "gv", "14", "report", TAKE_OVER, token=successor)
    old_teacher_draft(api)
    api.refused(403, "gv2", "14", "report", TAKE_OVER)


def test_giao_vien_cu_het_quyen_lop_tu_ngay_doi(api, successor):
    """QT-PC: từ ngày hiệu lực, giáo viên cũ hết quyền ghi đón và khóa ngày của lớp, giáo viên mới có quyền."""
    api.at("2026-11-16", "07:30")
    body = {"tre": child(api, day="2026-11-16"), "loai": "Đón"}
    api.refused(403, "gv", "08", "trip", body)
    api.ok("gv", "08", "trip", body, token=successor)


# ---------------------------------------------------------------- mở lớp không có lớp nguồn
def test_mo_lop_khong_co_lop_nguon(api):
    """UC-17: lớp hoàn toàn mới có danh sách trống, vẫn cần giáo viên chủ nhiệm và hai quyết định."""
    person = new_staff(api, teaching=True, degree=True)
    empty = new_opening(api, source="C", lopNguon=None)
    api.refused(409, "vp", "05", "opening_submit", {"id": empty["id"]})
    made = new_opening(api, submit=True, lopNguon=None, ma="ML-2", ma_lop="M-3T", gvcn=person)
    api.ok("bgh", "05", "opening_decide", {"id": made["id"], "quyet_dinh": APPROVE, "so_quyet_dinh": "QĐ-1"})
    api.ok("bgh", "07", "plan_decide", {"id": api.get("MO_LOP", made["id"])["phuongAn"], "quyet_dinh": APPROVE})
    assert api.get("MO_LOP", made["id"])["luc_kich_hoat"] and children_of(api, "M-3T", "2027-08-02") == []


# ---------------------------------------------------------------- sửa hồ sơ nháp
def test_sua_ma_ho_so_nhap_khong_trung(api):
    from cases import PAPERS, intake_body
    first = new_intake(api)
    second = new_intake(api, ma_tre="TM-02", ma="TN-TM-02", ho_ten="Lê Văn Khác", dinh_danh="001322000002")
    papers = [paper(kind) for kind in PAPERS]
    body = intake_body(dot=second["id"], ma_tre="TM-02", ho_ten="Lê Văn Khác", dinh_danh="001322000002", giay_to=papers)
    api.refused(409, "vp", "04", "intake", {**body, "ma": "TN-TM-01"}, field="ma")
    api.ok("vp", "04", "intake", {**body, "ma": "TN-TM-03", "ho_ten": "Lê Văn Khánh"})
    assert api.get("DOT_TIEP_NHAN", second["id"])["ma"] == "TN-TM-03" and api.get("TRE", second["tre"])["ho_ten"] == "Lê Văn Khánh"
    assert api.get("DOT_TIEP_NHAN", first["id"])["ma"] == "TN-TM-01"


# ---------------------------------------------------------------- bộ lọc của tệp xuất
def exported(api, role, screen, panel, **query):
    """Các dòng của tệp CSV xuất ra, dạng {cột: giá trị}; bỏ các dòng tiêu đề trước hàng tên cột."""
    params = urllib.parse.urlencode({"panel": panel, "format": "csv", **query})
    reply = api.http("GET", f"/api/screens/{screen}/export?{params}", headers=api.headers(role))
    assert reply.status == 200, reply
    return list(csv.DictReader(io.StringIO(reply.raw.decode("utf-8-sig"), newline="")))


def export_status(api, role, screen, panel, **query):
    params = urllib.parse.urlencode({"panel": panel, "format": "csv", **query})
    return api.http("GET", f"/api/screens/{screen}/export?{params}", headers=api.headers(role)).status


def test_loc_bang_phai_thu_theo_ky(api):
    bill(api, child(api), OCT)
    bill(api, child(api), NOV)
    rows = api.panel("kt", "12", "bill")
    for period in ("2026-10", "2026-11"):
        got = exported(api, "kt", "12", "bill", period=period)
        assert {row["ky"] for row in got} == {period} and len(got) == sum(row["ky"] == period for row in rows)
    assert len(exported(api, "kt", "12", "bill", period="*")) == len(rows)
    assert exported(api, "kt", "12", "bill", period="2030-01") == []


def test_loc_cong_no_theo_tinh_trang(api):
    """Trẻ chưa nộp, nộp một phần, nộp đủ và có số dư phải nằm đúng nhóm lọc của mình."""
    pupils = children_of(api, "A")[-4:]
    for tre in pupils:
        bill(api, tre, OCT, step=3)
    due = api.value("SELECT sum(so_tien) FROM KHOAN_PHAI_THU k JOIN BANG_PHAI_THU b ON b.id=k.bang WHERE b.tre=? AND b.ky=?", pupils[0], OCT)
    for tre, amount in zip(pupils[1:], (1000, due, due + 1)):
        receive(api, tre, amount, number=f"BL-{tre}")
    code = {tre: api.get("TRE", tre)["ma"] for tre in pupils}
    for tre, status in zip(pupils, ("Chưa nộp", "Nộp một phần", "Đã hoàn thành", "Có số dư")):
        found = {row["ma"] for row in exported(api, "kt", "13", "debts", table_status=status)}
        assert found & set(code.values()) == {code[tre]}, status


@pytest.mark.parametrize("flag", ["allergy", "papers"])
def test_loc_ho_so_di_ung_va_thieu_giay(api, flag):
    first, second, ended = children_of(api, "A")[-3:]
    new_care(api, first, confirm=True, noi_dung="Dị ứng đậu phộng")
    new_care(api, second, confirm=True, noi_dung="Hay chảy máu cam")
    new_care(api, ended, confirm=True, noi_dung="Dị ứng tôm", tu_ngay="2026-10-01", den_ngay="2026-10-11")
    draft = new_intake(api, giay_to=[paper("Phiếu đăng ký"), paper("Khai sinh", state="Thiếu", received=None, hen_bo_sung="2026-10-16")])
    got = {row["ma"] for row in exported(api, "vp", "04", "children", profile_flag=flag)}
    code = {tre: api.get("TRE", tre)["ma"] for tre in (first, second, ended, draft["tre"])}
    expected = {code[first]} if flag == "allergy" else {code[draft["tre"]]}
    assert got & set(code.values()) == expected


def test_loc_bieu_phi_va_danh_muc(api):
    new_entry(api)
    fees = exported(api, "bgh", "02", "fees")
    others = exported(api, "bgh", "02", "catalog", view="catalog")
    assert fees and {row["loai"] for row in fees} == {"Biểu phí"}
    assert others and "Biểu phí" not in {row["loai"] for row in others}


@pytest.mark.parametrize("start, status", [("2026-10-12", "Đang áp dụng"), ("2026-10-13", "Sắp áp dụng")])
def test_loc_danh_muc_theo_ngay_ap_dung(api, start, status):
    """Mục đã duyệt áp dụng đúng từ ngày bắt đầu (tính cả ngày đó)."""
    new_entry(api, start=start, steps=2)
    groups = {name: {row["ma"] for row in exported(api, "bgh", "02", "catalog", view="catalog", table_status=name)}
              for name in ("Đang áp dụng", "Sắp áp dụng", "Ngừng áp dụng")}
    assert [name for name, codes in groups.items() if "PHONG-01" in codes] == [status]


def test_loc_thuc_don_theo_tuan(api):
    menu, _ = new_menu(api, meals=(("Trưa", 0), ("Xế", 1)))
    got = exported(api, "bep", "10", "meals", menu_week="2026-10-19")
    assert len(got) == 2 and {row["thucDon"] for row in got} == {str(menu)}
    assert exported(api, "bep", "10", "meals", menu_week="2031-01-06") == []


def test_loc_bang_chot_theo_giao_nhan(api):
    key = batch(api, present=2)

    def having(status):
        return str(key) in {row["id"] for row in exported(api, "bep", "11", "batches", table_status=status)}

    api.ok("bep", "11", "meal_send", {"bangChot": key, "thuc_giao": 2})
    assert having("Đang giao") and not having("Đã nhận")
    api.ok("gv", "11", "meal_receive", {"bangChot": key, "thuc_nhan": 2})
    assert having("Đã nhận") and not having("Đang giao")


@pytest.mark.parametrize("query, kept", [
    ({}, {"SS", "THU"}), ({"report_department": "Kế toán"}, {"THU"}), ({"report_period": "2026-10"}, {"SS", "THU"}),
    ({"report_period": "2026-08"}, set()), ({"report_status": "Đã duyệt"}, {"THU"}), ({"report_status": "Đã gửi"}, {"SS"}),
    ({"report_form": "Đột xuất"}, set()), ({"report_department": "Giáo vụ", "report_status": "Đã duyệt"}, set())])
def test_loc_hop_bao_cao(api, query, kept):
    """UC-10 bước 5: ban giám hiệu lọc theo bộ phận, loại, kỳ, trạng thái; nhiều điều kiện phải cùng đúng."""
    codes = {"SS": report(api, "vp", step=1, ten_bao_cao="Riêng SS"), "THU": report(api, "kt", step=2, ten_bao_cao="Riêng THU")}
    text = str(exported(api, "bgh", "14", "inbox", **query))
    assert {kind for kind in codes if f"Riêng {kind}" in text} == kept


def test_xuat_mot_phien_bao_cao(api):
    first, second = report(api, "vp", step=1, ten_bao_cao="Bản SS"), report(api, "kt", step=1, ten_bao_cao="Bản THU")
    text = str(exported(api, "bgh", "14", "inbox", report_version=first))
    assert "Bản SS" in text and "Bản THU" not in text
    assert export_status(api, "vp", "14", "mine", report_version=second) == 404, "Văn phòng không xuất được báo cáo kế toán"
    assert export_status(api, "bgh", "14", "inbox", report_version="1 OR 1=1") == 400


def test_xuat_mot_bien_lai(api):
    receive(api, child(api), 1000, number="BL-MOT")
    key = api.value("SELECT id FROM PHIEU_THU WHERE so_bien_lai='BL-MOT'")
    (row,) = exported(api, "kt", "13", "receipts", receipt=key)
    assert row["so bien lai"] == "BL-MOT" and row["so tien"] == "1000"
    assert export_status(api, "kt", "13", "receipts", receipt=999999) == 404
    assert export_status(api, "kt", "13", "receipts", receipt="-1") == 400


def test_loc_theo_cot(api):
    enroll(api, "B")
    api.at("2026-10-19", "08:00")
    rows = exported(api, "vp", "05", "moves", facet="loai", value="Xếp mới")
    assert rows and {row["loai"] for row in rows} == {"Xếp mới"}
    assert export_status(api, "vp", "05", "moves", facet="mat_khau_bam", value="x") == 400


# ---------------------------------------------------------------- hộp việc
@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_xuat_hop_viec(api, extension):
    move(api, child(api), "Chuyển lớp", "2026-10-19", to="B", approve=False)
    inbox = api.http("GET", "/api/inbox", headers=api.headers("bgh")).json
    reply = api.http("GET", f"/api/inbox/export?format={extension}", headers=api.headers("bgh"))
    assert reply.status == 200 and any(item["screen"] == "05" for item in inbox["items"])
    if extension == "csv":
        text = reply.raw.decode("utf-8-sig")
    else:
        import openpyxl
        text = str([[cell.value for cell in row] for row in openpyxl.load_workbook(io.BytesIO(reply.raw)).active.iter_rows()])
    assert all(item["label"] in text for item in inbox["items"])


@pytest.mark.parametrize("token, status", [(False, 401), ("x" * 43, 401)])
def test_xuat_hop_viec_can_dang_nhap(api, token, status):
    assert api.http("GET", "/api/inbox/export?format=csv", headers=api.headers("bgh", token)).status == status


# ---------------------------------------------------------------- tài khoản bị khóa giữa phiên
def test_khoa_tai_khoan_chan_ca_xuat_va_nhap(fresh):
    token = fresh.token("kt")
    fresh.ok("bgh", "01", "account_state", {"id": account(fresh, "kt.minh"), "trang_thai": "Khóa", "ly_do": "Nghỉ việc"})
    headers = {"X-Demo-Role": "kt", "X-Session-Token": token}
    for path in ("/api/screens/13", "/api/screens/13/export?panel=receipts&format=csv", "/api/inbox",
                 "/api/screens/02/imports/catalog/template"):
        assert fresh.http("GET", path, headers=headers).status == 401, path


def test_giam_khoan_da_thu_khong_lam_am_so_no(api):
    """QT-HP-06: giảm một khoản đã nộp đủ thì phần dôi thành số dư, không khoản nào có công nợ âm."""
    tre = child(api)
    key = bill(api, tre, OCT, step=3)
    due = api.value("SELECT sum(so_tien) FROM KHOAN_PHAI_THU WHERE bang=?", key)
    receive(api, tre, due)
    charge = api.value("SELECT id FROM KHOAN_PHAI_THU WHERE bang=? AND loai='Học phí'", key)
    voucher(api, tre, "Điều chỉnh khoản", 200000, khoanGoc=charge, chieu_dieu_chinh="Giảm")
    owing = "con_no<0 AND id NOT IN (SELECT id FROM KHOAN_PHAI_THU WHERE loai='Miễn giảm')"  # Dòng miễn giảm vốn âm.
    assert api.count("KHOAN_HIEU_LUC", owing) == 0 and api.count("PHIEU_HIEU_LUC", "du_con_lai<0") == 0
    receipt = api.value("SELECT id FROM PHIEU_THU WHERE tre=?", tre)
    assert api.value("SELECT du_con_lai FROM PHIEU_HIEU_LUC WHERE id=?", receipt) == 200000
