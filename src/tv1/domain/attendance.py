"""NV03 - Chuyên cần ngày, khóa ngày 09:00 và điều chỉnh sau khóa (UC-15, UC-16).

Lượt đón NV08 là nguồn duy nhất của "Có mặt" (QT-DT-01, QT-DD-05). Trước mốc khóa, kết
quả đi theo lượt đón; sau mốc khóa mọi thay đổi phải qua đề nghị được duyệt.
"""
from ...shared.errors import rule

PRESENT, EXCUSED, UNVERIFIED = "Có mặt", "Vắng có phép", "Chờ xác minh"
OPEN, LOCKED = "Mở", "Khóa ngày"
RELOCATE = "Ghi đúng lớp"
TRACKED_FIELDS = ("ket_qua", "luotDon", "baoNghi", "den_muon")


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
        """Giá trị ghi thẳng; trước mốc bàn giao thì bản bàn giao cũng theo kết quả mới."""
        values = dict(evaluated)
        if self.hour < self.config["ban_giao"]:
            values["ban_giao"] = evaluated["ket_qua"]
        return values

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
