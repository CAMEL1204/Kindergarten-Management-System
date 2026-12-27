"""NV04 - Hồ sơ nhân sự và biến động (UC-04).

Nghỉ ngắn ngày (≤ 5 ngày làm việc) là đơn nghỉ NV05 (QT-PC-06), không khóa tài
khoản. Tạm nghỉ dài hơn là biến động NV04 (QT-NS-03).
"""
import unicodedata

from ...shared.contracts import WorkStatus
from ...shared.dates import next_day, weekdays_between
from ...shared.errors import rule, valid
from ...shared.immutable import immutable
from ...shared.statuses import StaffStatus

STAFF_STATUSES = tuple(StaffStatus)
WORKING, TEMPORARY_LEAVE, RESIGNED = StaffStatus
VERIFIED = "Đã đối chiếu"


def status_on(changes, day):
    """Trạng thái làm việc tại ngày từ các biến động đã xác nhận bắt đầu không sau ngày, mới nhất trước.

    Hết tạm nghỉ thì trở lại đang làm từ ngày kết thúc (QT-NS-03). Nghỉ việc không tự hết: phải có biến
    động Đang làm mới. Đang làm đã qua ngày kết thúc thì không còn là đang làm việc.
    """
    if not changes:
        return WorkStatus()
    latest = changes[0]
    ended = bool(latest["den_ngay"]) and latest["den_ngay"] <= day
    if latest["trang_thai"] == TEMPORARY_LEAVE and ended:
        return WorkStatus(WORKING, latest["den_ngay"], returned=True)
    if latest["trang_thai"] == WORKING:
        after_leave = len(changes) > 1 and changes[1]["trang_thai"] != WORKING
        return WorkStatus() if ended else WorkStatus(WORKING, latest["tu_ngay"], returned=after_leave)
    return WorkStatus(latest["trang_thai"], latest["tu_ngay"])


class TeachingQualification:
    """Bằng cao đẳng sư phạm mầm non (giáo dục mầm non) trở lên, đã đối chiếu (QT-NS-02).

    Trình độ và ngành đọc từ loại, tên và chuyên ngành của dòng văn bằng. Chứng chỉ không thay cho bằng;
    hạn của chứng chỉ không loại nhân sự khỏi danh sách (QT-NS-05).
    """

    FIELDS = ("sư phạm mầm non", "giáo dục mầm non")
    LEVELS = ("cao đẳng", "đại học", "cử nhân", "thạc sĩ", "thạc sỹ", "tiến sĩ", "tiến sỹ")
    NOT_DEGREES = ("chứng chỉ", "chứng nhận")

    @classmethod
    def accepts(cls, credential, day):
        text = " ".join(unicodedata.normalize("NFC", credential[key] or "").casefold()
                        for key in ("loai", "ten", "chuyen_nganh"))
        text = " ".join(text.split())
        return (credential["doi_chieu"] == VERIFIED and credential["ngay_cap"] <= day
                and any(field in text for field in cls.FIELDS) and any(level in text for level in cls.LEVELS)
                and not any(word in text for word in cls.NOT_DEGREES))


def teaching_obstacle(status, credentials, day):
    """Lý do nhân sự chưa đủ điều kiện đứng lớp tại ngày, None nếu đủ (QT-NS-02)."""
    if status.away:
        return "đã nghỉ việc" if status.status != TEMPORARY_LEAVE else "đang tạm nghỉ"
    if not status.working:
        return "chưa được xác nhận đang làm việc"
    if not any(TeachingQualification.accepts(row, day) for row in credentials):
        return "chưa có bằng cao đẳng sư phạm mầm non trở lên đã đối chiếu"
    return None


@immutable
class StaffChange:
    """Một biến động nhân sự: ngày cuối nhập tính cả, lưu mốc không tính."""

    def __init__(self, status, start, last_day, short_leave_limit):
        valid(status in STAFF_STATUSES, "Biến động nhân sự không hợp lệ.")
        valid(last_day is None or last_day >= start, "Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        self.status, self.start = status, start
        self.end = next_day(last_day) if last_day else None
        rule(status != TEMPORARY_LEAVE or self.end, "Nhập ngày kết thúc tạm nghỉ.")
        if status == TEMPORARY_LEAVE:
            rule(weekdays_between(start, self.end) > short_leave_limit,
                 f"Nghỉ tối đa {short_leave_limit} ngày làm việc dùng đơn nghỉ tại MH-07.")

    @property
    def keeps_class(self):
        """Đang làm thì giữ lớp và được dạy thay; tạm nghỉ hoặc nghỉ thì không."""
        return int(self.status == WORKING)

    @staticmethod
    def ensure_unconfirmed(row):
        rule(row["nguoi_xac_nhan"] is None, "Biến động đã xác nhận.")


def duplicate_warning(others):
    """Cảnh báo hồ sơ trùng họ tên và ngày sinh để Văn phòng đối chiếu (QT-NS-01, YC-NS-01).

    Chỉ cảnh báo, vì hai người khác nhau có thể trùng. Trùng số giấy tờ thì CSDL đã chặn.
    """
    if not others:
        return {}
    codes = ", ".join(row["ma"] for row in others)
    return {"warning": f"Nghi trùng hồ sơ: {codes} có cùng họ tên và ngày sinh. Đối chiếu giấy tờ tùy thân; "
                       "nếu là người cũ quay lại, dùng hồ sơ cũ và ghi biến động mới."}
