"""NV03 - Chuyên cần ngày, khóa ngày 09:00 và điều chỉnh sau khóa (UC-15, UC-16).

Lượt đón NV08 là nguồn duy nhất của "Có mặt" (QT-DT-01, QT-DD-05). Trước mốc khóa, kết
quả đi theo lượt đón; sau mốc khóa mọi thay đổi phải qua đề nghị được duyệt.
"""
from datetime import datetime, timedelta

from ...shared.errors import rule

PRESENT, EXCUSED, UNVERIFIED = "Có mặt", "Vắng có phép", "Chờ xác minh"
OPEN, LOCKED = "Mở", "Khóa ngày"
RELOCATE = "Ghi đúng lớp"
TRACKED_FIELDS = ("ket_qua", "luotDon", "baoNghi", "den_muon")
# Nhãn của bản bàn giao sáng: Có mặt (có lượt đón), Báo nghỉ, Chưa ghi nhận.
HANDOVER_PRESENT, HANDOVER_ABSENT, HANDOVER_UNKNOWN = "Có mặt", "Báo nghỉ", "Chưa ghi nhận"
HANDOVER_LABELS = {PRESENT: HANDOVER_PRESENT, EXCUSED: HANDOVER_ABSENT}
END_OF_DAY = "24:00"


def handover_label(result):
    return HANDOVER_LABELS.get(result, HANDOVER_UNKNOWN)


class HandoverSnapshot:
    """Bản bàn giao sáng của một ngày lớp (QT-DD, mốc ban_giao của cấu hình).

    Ghi một lần cho mỗi ngày lớp, chỉ từ dữ liệu đã có tại mốc: lượt đón có giờ thực tế
    và giờ ghi không sau mốc, báo nghỉ tiếp nhận không sau mốc, chưa bị hủy tại mốc.
    Ghi muộn hơn mốc quá một phút (máy chủ tắt qua mốc) là tạo bù và lưu thời điểm tạo bù.
    """

    GRACE = timedelta(minutes=1)

    def __init__(self, day, config):
        self.day = day
        self.cutoff = day + " " + config["ban_giao"]

    def due(self, now):
        return now >= self.cutoff

    def is_late(self, now):
        cutoff = datetime.strptime(self.cutoff, "%Y-%m-%d %H:%M")
        return datetime.strptime(now[:16], "%Y-%m-%d %H:%M") > cutoff + self.GRACE

    @staticmethod
    def label(trip, notice):
        if trip:
            return HANDOVER_PRESENT
        return HANDOVER_ABSENT if notice else HANDOVER_UNKNOWN

    @staticmethod
    def hour_on(day, now):
        """Giờ dùng để xét mốc của ngày lớp: ngày đã qua coi như cuối ngày."""
        return now[11:16] if now[:10] == day else END_OF_DAY if now[:10] > day else "00:00"


class AttendanceEvaluator:
    """Tính kết quả một ngày từ lượt đón, báo nghỉ và mốc cấu hình."""

    @staticmethod
    def evaluate(day, trip, notice_id, config):
        arrived = trip["luc_thuc_te"][11:16] if trip else None
        return {
            "ket_qua": PRESENT if trip else EXCUSED if notice_id else UNVERIFIED,
            "luotDon": trip["id"] if trip else None,
            "baoNghi": notice_id if notice_id and not trip else None,
            "den_muon": int(bool(trip and arrived > config["don_den"])),
            "co_mat_moc_sang": int(bool(trip and arrived <= config["chot_sang"]
                                        and trip["luc_ghi"] <= day + " " + config["chot_sang"])),
        }


class DailyAttendance:
    """Quy tắc ghi đè theo mốc giờ của một ngày lớp."""

    def __init__(self, day_row, config, hour):
        self.day_row, self.config, self.hour = day_row, config, hour

    @property
    def editable(self):
        """Còn sửa trực tiếp được: ngày chưa khóa và chưa tới mốc khóa."""
        return self.day_row["trang_thai"] == OPEN and self.hour < self.config["khoa_ngay"]

    def initial(self, evaluated):
        if self.editable:
            return dict(evaluated)
        return {"ket_qua": UNVERIFIED, "den_muon": 0, "co_mat_moc_sang": 0}

    def direct_update(self, evaluated):
        """Giá trị ghi thẳng; trước mốc bàn giao thì bản bàn giao tạm cũng theo kết quả mới."""
        values = dict(evaluated)
        if self.hour < self.config["ban_giao"]:
            values["ban_giao"] = handover_label(evaluated["ket_qua"])
        return values

    @property
    def lock_due(self):
        """Đã tới mốc khóa mà ngày còn mở: nhắc giáo viên rà và bấm chốt một lần."""
        return self.day_row["trang_thai"] == OPEN and self.hour >= self.config["khoa_ngay"]

    @staticmethod
    def changed(existing, evaluated):
        return any(existing[key] != evaluated[key] for key in TRACKED_FIELDS)

    def ensure_lockable(self):
        rule(self.hour >= self.config["khoa_ngay"] and self.day_row["trang_thai"] == OPEN,
             "Ngày đã khóa hoặc chưa tới mốc khóa.")


class AdjustmentReview:
    """Điều kiện duyệt đề nghị điều chỉnh sau khóa."""

    @staticmethod
    def ensure_applicable(record, request, day_row):
        rule(record["trang_thai_dong"] == "Hiệu lực" and request["phien_goc"] in (None, record["phien"])
             and (day_row["trang_thai"] != OPEN or request["loai"] == RELOCATE),
             "Kết quả gốc đã thay đổi hoặc ngày chưa khóa.")

    @staticmethod
    def ensure_same_result(current, requested):
        rule(current["ket_qua"] == requested, "Căn cứ mới đã thay đổi.")

    @staticmethod
    def keep_morning_flag(current, record):
        current["co_mat_moc_sang"] = record["co_mat_moc_sang"] if current["ket_qua"] == PRESENT else 0
        return current
