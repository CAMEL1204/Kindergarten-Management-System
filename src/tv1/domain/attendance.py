"""NV03 - Chuyên cần ngày, khóa ngày 09:00 và điều chỉnh sau khóa (UC-15, UC-16).

Lượt đón NV08 là nguồn duy nhất của "Có mặt" (QT-DT-01, QT-DD-05). Trước mốc khóa, kết
quả đi theo lượt đón; sau mốc khóa mọi thay đổi phải qua đề nghị được duyệt.
"""
from datetime import datetime, timedelta

from ...shared.dates import month_after, month_bounds, next_day
from ...shared.errors import rule
from ...shared.immutable import immutable, read_only
from ...shared.statuses import AttendanceResult, StatusText


class DayStatus(StatusText):
    OPEN = "Mở"
    LOCKED = "Khóa ngày"


class HandoverLabel(StatusText):
    """Nhãn của bản bàn giao sáng: Có mặt (có lượt đón), Báo nghỉ, Chưa ghi nhận."""

    HANDOVER_PRESENT = "Có mặt"
    HANDOVER_ABSENT = "Báo nghỉ"
    HANDOVER_UNKNOWN = "Chưa ghi nhận"


class PeriodStatus(StatusText):
    """Suy ra từ lịch học và đồng hồ, không lưu trong CSDL."""

    LOCKED = "Đã khóa"
    RUNNING = "Chưa khóa"
    EMPTY = "Không có ngày học"


PRESENT, EXCUSED, UNEXCUSED, UNVERIFIED = AttendanceResult
OPEN, LOCKED = DayStatus
RELOCATE = "Ghi đúng lớp"
# Báo nghỉ chỉ là căn cứ (QT-DD-02): riêng việc có thêm hay bớt báo nghỉ không phải là đổi kết quả.
TRACKED_FIELDS = ("ket_qua", "luotDon", "den_muon")
HANDOVER_PRESENT, HANDOVER_ABSENT, HANDOVER_UNKNOWN = HandoverLabel
HANDOVER_LABELS = {PRESENT: HANDOVER_PRESENT, EXCUSED: HANDOVER_ABSENT}
END_OF_DAY = "24:00"


def handover_label(result, notice_id=None):
    """Báo nghỉ chưa được kết luận thì kết quả là Chờ xác minh nhưng bản bàn giao vẫn ghi Báo nghỉ."""
    if result == UNVERIFIED and notice_id:
        return HANDOVER_ABSENT
    return HANDOVER_LABELS.get(result, HANDOVER_UNKNOWN)


@immutable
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

    def absence_basis(self, notice, record):
        """Báo nghỉ tại mốc; kết luận của giáo viên có trước mốc thì thay cho báo nghỉ."""
        if record and record["ket_luan_vang"] and record["luc_ket_luan"] <= self.cutoff:
            return record["ket_luan_vang"] == EXCUSED
        return notice

    @staticmethod
    def label(trip, notice):
        if trip:
            return HANDOVER_PRESENT
        return HANDOVER_ABSENT if notice else HANDOVER_UNKNOWN

    @staticmethod
    def hour_on(day, now):
        """Giờ dùng để xét mốc của ngày lớp: ngày đã qua coi như cuối ngày."""
        return now[11:16] if now[:10] == day else END_OF_DAY if now[:10] > day else "00:00"


@immutable
class AttendancePeriod:
    """Kỳ chuyên cần theo tháng, tự khóa khi qua mốc khóa của ngày học cuối kỳ (QT-DD-07).

    Không có lệnh khóa kỳ: trạng thái suy ra từ lịch học và đồng hồ nghiệp vụ. Đề nghị điều chỉnh của kỳ
    cần có quyết định trước ngày học đầu tiên của kỳ kế tiếp (YC-DD-05).
    """

    def __init__(self, month, calendar):
        self.month = month
        first, last = month_bounds(month)
        self.days = tuple(calendar.days(first, next_day(last)))
        self.decide_before = self._first_day_after(month, calendar)

    @staticmethod
    def _first_day_after(month, calendar):
        """Ngày học đầu tiên sau kỳ; bỏ qua tháng nghỉ trọn (nghỉ hè), tìm tối đa một năm."""
        for _ in range(12):
            month = month_after(month)
            first, last = month_bounds(month)
            days = calendar.days(first, next_day(last))
            if days:
                return days[0]
        return None

    @property
    def last_day(self):
        return self.days[-1] if self.days else None

    def lock_stamp(self, lock_hour):
        return f"{self.last_day} {lock_hour}" if self.days and lock_hour else None

    def status(self, lock_hour, now):
        if not self.days:
            return PeriodStatus.EMPTY
        stamp = self.lock_stamp(lock_hour)
        return PeriodStatus.LOCKED if stamp and now >= stamp else PeriodStatus.RUNNING


class AttendanceEvaluator:
    """Tính kết quả một ngày từ lượt đón, kết luận của giáo viên, báo nghỉ và mốc cấu hình."""

    @staticmethod
    def evaluate(day, trip, notice_id, config, long_leave=False, conclusion=None):
        """long_leave: ngày thuộc khoảng nghỉ dài ngày đã xác nhận, vắng là có phép dù không báo nghỉ (QT-DD-06).

        conclusion: kết luận vắng giáo viên đã ghi (QT-DD-02). Lượt đón luôn thắng kết luận (QT-DD-05).
        notice_id: báo nghỉ chỉ được gắn làm căn cứ, chưa có kết luận thì kết quả vẫn là Chờ xác minh.
        """
        arrived = trip["luc_thuc_te"][11:16] if trip else None
        absent = EXCUSED if long_leave else conclusion or UNVERIFIED
        return {
            "ket_qua": PRESENT if trip else absent,
            "luotDon": trip["id"] if trip else None,
            "baoNghi": notice_id if notice_id and not trip else None,
            "den_muon": int(bool(trip and arrived >= config["ban_giao"])),
            "co_mat_moc_sang": int(bool(trip and arrived <= config["chot_sang"]
                                        and trip["luc_ghi"] <= day + " " + config["chot_sang"])),
        }


@immutable
class DailyAttendance:
    """Quy tắc ghi đè theo mốc giờ của một ngày lớp."""

    def __init__(self, day_row, config, hour):
        self.day_row, self.config, self.hour = read_only(day_row), read_only(config), hour

    @property
    def editable(self):
        """Còn sửa trực tiếp được: ngày chưa khóa và chưa tới mốc khóa."""
        return self.day_row["trang_thai"] == OPEN and self.hour < self.config["khoa_ngay"]

    def initial(self, evaluated, long_leave=False):
        if self.editable:
            return dict(evaluated)
        return {"ket_qua": EXCUSED if long_leave else UNVERIFIED, "den_muon": 0, "co_mat_moc_sang": 0}

    def direct_update(self, evaluated):
        """Giá trị ghi thẳng; trước mốc bàn giao thì bản bàn giao tạm cũng theo kết quả mới."""
        values = dict(evaluated)
        if self.hour < self.config["ban_giao"]:
            values["ban_giao"] = handover_label(evaluated["ket_qua"], evaluated["baoNghi"])
        return values

    @staticmethod
    def changed(existing, evaluated):
        return any(existing[key] != evaluated[key] for key in TRACKED_FIELDS)

    def ensure_lockable(self):
        rule(self.hour >= self.config["khoa_ngay"] and self.day_row["trang_thai"] == OPEN,
             "Ngày đã khóa hoặc chưa tới mốc khóa.")


class AbsenceConclusion:
    """Kết luận vắng do giáo viên xác minh theo nội quy (QT-DD-02, UC-13 bước 3)."""

    CHOICES = (EXCUSED, UNEXCUSED)

    @staticmethod
    def ensure_allowed(result, trip_id, long_leave):
        rule(not trip_id, "Trẻ đang có lượt đón hợp lệ. Lượt đón ghi nhầm thì hủy ở màn hình Đón trẻ.")
        rule(not long_leave or result == EXCUSED,
             "Trẻ đang nghỉ dài ngày đã được xác nhận nên ngày này là vắng có phép.", "ket_qua")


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
