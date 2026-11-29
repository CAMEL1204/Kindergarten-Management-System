"""NV02 - Xếp lớp, biến động và sĩ số (UC-13, UC-14)."""
from ...shared.dates import each_day, next_day
from ...shared.errors import rule, valid

ATTENDING_KINDS = ("Xếp mới", "Tái nhập", "Chuyển lớp", "Quay lại")
PLACEMENT_KINDS = ("Xếp mới", "Tái nhập", "Chuyển lớp", "Thôi học", "Nghỉ dài ngày", "Bảo lưu", "Quay lại")
INTAKE_KINDS = ("Xếp mới", "Tái nhập")


class PlacementChange:
    """Một dòng biến động: loại có đi học thì phải có lớp đích; chuyển lớp không có ngày cuối."""

    def __init__(self, kind, group, start, last_day=None):
        valid(kind in PLACEMENT_KINDS, "Loại biến động không hợp lệ.")
        self.kind = kind
        self.attending = kind in ATTENDING_KINDS
        rule(self.attending == bool(group), "Chọn lớp đích cho biến động có đi học.")
        rule(kind != "Chuyển lớp" or not last_day, "Chuyển lớp áp dụng đến biến động kế tiếp.")
        valid(last_day is None or last_day >= start, "Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        self.group, self.start = group, start
        self.end = next_day(last_day) if last_day else None

    @property
    def needs_intake(self):
        return self.kind in INTAKE_KINDS


class ClassCapacity:
    """Trần sĩ số (QT-XL-01): sau khi thêm trẻ, lớp không được vượt cap."""

    def __init__(self, cap):
        self.cap = cap

    def ensure_room(self, others_in_class):
        rule(others_in_class < self.cap, f"Lớp sẽ vượt trần {self.cap} trẻ.")


class PlacementTimeline:
    """Khoảng hiệu lực của trẻ: không hai biến động đã duyệt cùng ngày bắt đầu."""

    @staticmethod
    def end_before_next(start, next_start, current_end):
        """Trả về mốc kết thúc mới nếu dòng đang duyệt chồng lên biến động sau, ngược lại None."""
        rule(next_start != start, "Trẻ đã có biến động hiệu lực cùng ngày.")
        if next_start and (not current_end or current_end > next_start):
            return next_start
        return None

    @staticmethod
    def ensure_retro_target(affected, target_group):
        rule(not affected or target_group, "Có chuyên cần bị ảnh hưởng. Cần lớp đích để đối chiếu hồi tố.")
        for row in affected:
            rule(row["lop"] != target_group, "Đã có chuyên cần cùng lớp trên khoảng cần đổi.")


class SchoolCalendar:
    """Ngày đi học: thứ hai đến thứ sáu, trừ lịch nghỉ đã duyệt (lịch nghỉ không có ngày cuối là nghỉ một ngày)."""

    def __init__(self, holidays):
        self.holidays = [(start, end or next_day(start)) for start, end in holidays]

    def is_school_day(self, day):
        iso = day.isoformat()
        return day.weekday() < 5 and not any(start <= iso < end for start, end in self.holidays)

    def school_days(self, ranges):
        """ranges: (lớp, từ ngày, đến ngày không tính). Trả về {ngày: lớp}."""
        days = {}
        for group, start, end in ranges:
            for day in each_day(start, end):
                if self.is_school_day(day):
                    days[day.isoformat()] = group
        return days
