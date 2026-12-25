"""Hồi quy quanh L20: báo nghỉ chỉ là căn cứ xác minh, không tự thành Vắng có phép (QT-DD-02, UC-08, UC-13, UC-14).

Ca tái hiện gốc là test_26 `test_huy_truoc_khoa_khi_da_bao_nghi`. Tệp này kiểm biên giờ, biên khoảng ngày, thứ tự
căn cứ, nhãn bàn giao sáng và đề nghị sau khóa. Kỳ vọng lấy từ tài liệu nghiệp vụ, không lấy từ mã nguồn.
"""
import pytest

from cases import APPROVE, WED, absence, arrive, attendance_of, batch, child, children_of, group, lock, move
from test_33_high_fixes import EXCUSED, UNEXCUSED, UNVERIFIED, conclude, pending, request

THU, TUE = "2026-10-15", "2026-10-13"
NOTED, UNKNOWN = "Báo nghỉ", "Chưa ghi nhận"


def state(api, tre, day=WED):
    row = attendance_of(api, tre, day)
    return row["ket_qua"], row["ban_giao"], row["baoNghi"]


def cancel(api, trip, hour, role="gv"):
    api.at(WED, hour)
    api.ok(role, "08", "cancel", {"id": trip, "ly_do": "Ghi nhầm trẻ"})


def morning(api, day=WED):
    """Ngày bình thường: máy chủ chụp bản bàn giao đúng 08:30, giáo viên chốt lúc 09:00."""
    api.app.capture_handover(day, "08:30")
    lock(api, day=day)


def decide(api, key, decision=APPROVE):
    return api.do("bgh", "09", "attendance_decide", {"id": key, "quyet_dinh": decision, "ly_do": "Đã đối chiếu"})


# ---------------------------------------------------------------- trước mốc khóa
def test_ban_giao_ghi_bao_nghi_con_ket_qua_cho_xac_minh(api):
    """UC-13 bước 3, 4: tại 08:30 bản bàn giao vẫn ghi Báo nghỉ, kết quả chờ giáo viên xác minh."""
    tre = child(api)
    notice = absence(api, tre)
    api.app.capture_handover(WED, "08:30")
    assert state(api, tre) == (UNVERIFIED, NOTED, notice)
    lock(api)
    assert state(api, tre) == (UNVERIFIED, NOTED, notice)


@pytest.mark.parametrize("arrived, cancelled, label", [
    ("07:00", "07:01", NOTED), ("07:40", "08:05", NOTED), ("08:00", "08:29", NOTED),
    ("08:00", "08:30", "Có mặt"), ("08:00", "08:59", "Có mặt")])
def test_huy_luot_don_cua_tre_da_bao_nghi(api, arrived, cancelled, label):
    """UC-08 'Hủy trước mốc khóa': về Chờ xác minh. Bản bàn giao chỉ đổi theo việc hủy ghi trước 08:30."""
    tre = child(api)
    notice = absence(api, tre)
    trip = arrive(api, tre, arrived)
    if cancelled >= "08:30":
        api.app.capture_handover(WED, "08:30")
    cancel(api, trip, cancelled)
    assert state(api, tre) == (UNVERIFIED, label, notice)
    lock(api)
    assert state(api, tre) == (UNVERIFIED, label, notice)


@pytest.mark.parametrize("start, end, covered", [
    (TUE, TUE, False), (TUE, WED, True), (WED, WED, True), (WED, THU, True), (TUE, THU, True), (THU, THU, False)],
    ids=["hết hôm trước", "ngày cuối", "đúng một ngày", "ngày đầu", "ở giữa", "từ hôm sau"])
def test_bien_khoang_bao_nghi(api, start, end, covered):
    """Ngày đầu và ngày cuối đều tính. Trong hay ngoài khoảng thì kết quả vẫn là Chờ xác minh, chỉ nhãn khác nhau."""
    tre = child(api)
    notice = absence(api, tre, start, end)
    morning(api)
    assert state(api, tre) == ((UNVERIFIED, NOTED, notice) if covered else (UNVERIFIED, UNKNOWN, None))


def test_bao_nghi_nhieu_ngay_moi_ngay_deu_can_ket_luan(api):
    """Kết luận của ngày 14/10 không tự áp cho ngày 15/10 trong cùng một báo nghỉ."""
    tre = child(api)
    notice = absence(api, tre, WED, THU)
    api.at(WED, "08:00")
    assert conclude(api, tre, EXCUSED).status == 200
    morning(api)
    morning(api, THU)
    assert (state(api, tre), state(api, tre, THU)) == ((EXCUSED, NOTED, notice), (UNVERIFIED, NOTED, notice))


@pytest.mark.parametrize("result, label", [(EXCUSED, NOTED), (UNEXCUSED, UNKNOWN)])
def test_ket_luan_roi_rut_khi_co_bao_nghi(api, result, label):
    """Kết luận thắng báo nghỉ; rút kết luận thì về Chờ xác minh và bản bàn giao tạm ghi lại Báo nghỉ."""
    tre = child(api)
    notice = absence(api, tre)
    api.at(WED, "07:30")
    assert conclude(api, tre, result).json["ket_qua"] == result
    assert state(api, tre) == (result, label, notice)
    assert conclude(api, tre, UNVERIFIED).json["ket_qua"] == UNVERIFIED
    assert state(api, tre) == (UNVERIFIED, NOTED, notice)


@pytest.mark.parametrize("result", [EXCUSED, UNEXCUSED])
def test_huy_luot_don_ve_ket_luan_da_ghi(api, result):
    """UC-08: có báo nghỉ và đã kết luận thì hủy lượt đón về đúng kết luận, không về Chờ xác minh."""
    tre = child(api)
    absence(api, tre)
    api.at(WED, "07:20")
    assert conclude(api, tre, result).status == 200
    cancel(api, arrive(api, tre, "07:40"), "08:05")
    assert attendance_of(api, tre)["ket_qua"] == result


@pytest.mark.parametrize("hour, label", [("08:29", UNKNOWN), ("08:30", NOTED), ("08:59", NOTED)])
def test_huy_bao_nghi_truoc_khoa(api, hour, label):
    """Hủy báo nghỉ: vẫn Chờ xác minh, bỏ liên kết. Bản bàn giao chụp lúc 08:30 không đổi khi hủy từ 08:30."""
    tre = child(api)
    notice = absence(api, tre)
    if hour >= "08:30":
        api.app.capture_handover(WED, "08:30")
    api.at(WED, hour)
    api.ok("gv", "08", "absence_cancel", {"id": notice, "ly_do": "Trẻ đi học"})
    lock(api)
    assert state(api, tre) == (UNVERIFIED, label, None)


@pytest.mark.parametrize("day, result", [(WED, UNVERIFIED), (THU, EXCUSED)])
def test_nghi_dai_ngay_van_tu_ghi_vang_co_phep(api, day, result):
    """QT-DD-06: chỉ nghỉ dài ngày đã xác nhận mới tự ghi Vắng có phép; hôm trước khoảng nghỉ chỉ có báo nghỉ."""
    tre = child(api)
    absence(api, tre, WED, THU)
    move(api, tre, "Nghỉ dài ngày", THU, end="2026-10-16")
    morning(api, day)
    assert state(api, tre, day)[:2] == (result, NOTED)


@pytest.mark.parametrize("step", ["kết luận", "chốt"])
def test_dong_lap_sau_ban_giao_van_ghi_nhan_bao_nghi(api, step):
    """Lớp đã chụp bản bàn giao mà trẻ chưa có dòng: dòng lập bù khi kết luận hoặc khi chốt vẫn ghi Báo nghỉ."""
    tre = child(api)
    notice = absence(api, tre)
    api.app.capture_handover(WED, "08:30")
    api.execute("DELETE FROM CHUYEN_CAN_NGAY WHERE tre=? AND ngay_hoc=?", tre, WED)
    if step == "kết luận":
        api.at(WED, "08:40")
        assert conclude(api, tre, UNEXCUSED).status == 200
        assert state(api, tre) == (UNEXCUSED, NOTED, notice)
    else:
        lock(api)
        assert state(api, tre) == (UNVERIFIED, NOTED, notice)


def test_nhac_chot_dem_ca_tre_co_bao_nghi(api):
    """UC-13 bước 5: lời nhắc ở mốc khóa phải tính trẻ có báo nghỉ mà chưa ai kết luận."""
    roster = children_of(api, "A", WED)
    absence(api, roster[-1])
    api.app.capture_handover(WED, "08:30")
    api.at(WED, "09:00")
    texts = [notice["text"] for notice in api.screen("gv", "09").json["notices"]]
    assert any(f"Còn {len(roster)} trẻ chờ xác minh" in text for text in texts), texts


def test_bao_nghi_khong_tao_suat(api):
    """QT-SA: chưa kết luận vẫn không có mặt, nên không có suất."""
    absence(api, child(api))
    assert api.get("CHOT_SUAT", batch(api, present=0))["so_ban_dau"] == 0


# ---------------------------------------------------------------- từ mốc khóa
def test_huy_luot_don_sau_khoa_khi_co_bao_nghi(api):
    """QT-DT-07, UC-14: đề nghị ghi Có mặt → Chờ xác minh; Có mặt giữ tới khi duyệt."""
    tre = child(api)
    notice = absence(api, tre)
    trip = arrive(api, tre, "07:40")
    lock(api)
    cancel(api, trip, "09:20")
    line = pending(api, tre)[0]
    assert (line["truoc"], line["sau"], attendance_of(api, tre)["ket_qua"]) == ("Có mặt", UNVERIFIED, "Có mặt")
    assert decide(api, line["id"]).status == 200
    assert state(api, tre) == (UNVERIFIED, "Có mặt", notice)


@pytest.mark.parametrize("result", [EXCUSED, UNEXCUSED])
def test_ket_luan_sau_khoa_khi_co_bao_nghi(api, result):
    """UC-14 'Thủ công từ giáo viên': giáo viên chọn kết luận, duyệt xong mới đổi; báo nghỉ giữ làm căn cứ."""
    tre = child(api)
    notice = absence(api, tre)
    morning(api)
    api.at(WED, "10:05")
    key = request(api, tre, result).json["id"]
    assert state(api, tre) == (UNVERIFIED, NOTED, notice)
    assert decide(api, key).status == 200
    assert state(api, tre) == (result, NOTED, notice)


def late_day(api, tre):
    """Không máy nào mở từ sáng: ngày lớp chỉ được lập lúc chốt nên dòng của trẻ chưa gắn báo nghỉ."""
    api.at(WED, "08:45")
    api.ok("gv", "08", "absence", {"tre": tre, "tu_ngay": WED, "den_ngay": WED, "ly_do": "Sốt", "kenh": "Zalo",
                                   "nguoi_bao": "Mẹ"})
    lock(api)
    assert attendance_of(api, tre)["ket_qua"] == UNVERIFIED


def test_bao_nghi_khong_tu_thanh_de_nghi_sau_khoa(api):
    """QT-DD-02: có báo nghỉ mà không chọn kết luận thì không lập đề nghị; chọn kết luận thì được."""
    tre = child(api)
    late_day(api, tre)
    api.at(WED, "10:05")
    api.refused(409, "gv", "09", "attendance_request",
                {"id": attendance_of(api, tre)["id"], "ly_do": "x", "chung_cu": "y"}, text="kết luận")
    assert pending(api, tre) == []
    assert decide(api, request(api, tre, EXCUSED).json["id"]).status == 200
    assert attendance_of(api, tre)["ket_qua"] == EXCUSED


def test_khong_sinh_de_nghi_rong_khi_huy_luot_truc_ghi(api):
    """Nhân sự trực ghi rồi hủy lượt đón sau khóa: kết quả trước và sau đều Chờ xác minh thì không thêm đề nghị."""
    tre = child(api)
    late_day(api, tre)
    api.at(WED, "09:30")
    trip = api.ok("truc", "08", "trip", {"tre": tre, "loai": "Đón", "gio": "09:30"})["id"]
    assert [row["sau"] for row in pending(api, tre)] == ["Có mặt"]
    cancel(api, trip, "09:40", role="truc")
    assert [row["sau"] for row in pending(api, tre)] == ["Có mặt"]
    assert decide(api, pending(api, tre)[0]["id"]).status == 409  # lượt đón đã hủy, không duyệt sang Có mặt được
    assert attendance_of(api, tre)["ket_qua"] == UNVERIFIED


def test_bo_can_cu_bao_nghi_sau_khoa(api):
    """Bỏ căn cứ báo nghỉ ghi sai: chỉ gỡ liên kết, làm lại lần hai thì không còn gì để đổi."""
    tre = child(api)
    notice = absence(api, tre)
    morning(api)
    api.at(WED, "10:05")
    key = request(api, tre, None).json["id"]
    assert state(api, tre)[2] == notice
    assert decide(api, key).status == 200
    assert state(api, tre) == (UNVERIFIED, NOTED, None)
    assert request(api, tre, None).status == 409


def test_dong_cu_vang_co_phep_tu_bao_nghi(api):
    """Dòng khóa trước bản sửa (Vắng có phép, không ghi kết luận) giữ nguyên; bỏ căn cứ thì về Chờ xác minh."""
    tre = child(api)
    absence(api, tre)
    morning(api)
    api.execute("UPDATE CHUYEN_CAN_NGAY SET ket_qua=? WHERE tre=? AND ngay_hoc=?", EXCUSED, tre, WED)
    api.at(WED, "10:05")
    api.screen("gv", "09")
    assert attendance_of(api, tre)["ket_qua"] == EXCUSED
    assert decide(api, request(api, tre, None).json["id"]).status == 200
    assert attendance_of(api, tre)["ket_qua"] == UNVERIFIED


@pytest.mark.parametrize("concluded, result", [(False, UNVERIFIED), (True, EXCUSED)])
def test_ghi_dung_lop_giu_cho_xac_minh_va_bao_nghi(api, concluded, result):
    """QT-XL-05: chuyển lớp hồi tố mang nguyên kết quả và báo nghỉ, không tự đổi thành Vắng có phép."""
    tre = child(api)
    notice = absence(api, tre)
    if concluded:
        api.at(WED, "08:00")
        assert conclude(api, tre, EXCUSED).status == 200
    morning(api)
    api.at(THU, "10:00")
    move(api, tre, "Chuyển lớp", WED, to="B")
    key = next(row["id"] for row in pending(api, tre) if row["loai"] == "Ghi đúng lớp")
    api.ok("deputy", "09", "attendance_decide", {"id": key, "quyet_dinh": APPROVE})
    assert state(api, tre) == (result, NOTED, notice)
    assert api.get("NGAY_LOP", attendance_of(api, tre)["ngayLop"])["lop"] == group(api, "B")


def test_du_lieu_mau_vang_co_phep_deu_co_ket_luan(api):
    """Dữ liệu mẫu theo đúng quy tắc: Vắng có phép phải có người kết luận, trừ nghỉ dài ngày."""
    assert api.rows("""SELECT c.id FROM CHUYEN_CAN_NGAY c WHERE c.ket_qua<>'Có mặt' AND c.ket_qua<>'Chờ xác minh'
        AND (c.ket_luan_vang IS NULL OR c.nguoi_ket_luan IS NULL OR c.can_cu_ket_luan IS NULL OR c.luc_ket_luan IS NULL)
        AND NOT EXISTS (SELECT 1 FROM LICH_SU_XEP_LOP k WHERE k.tre=c.tre AND k.loai='Nghỉ dài ngày'
        AND k.quyet_dinh='Đã duyệt' AND k.tu_ngay<=c.ngay_hoc AND (k.den_ngay IS NULL OR c.ngay_hoc<k.den_ngay))""") == []
