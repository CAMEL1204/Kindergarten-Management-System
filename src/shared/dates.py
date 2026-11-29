"""Ngày, giờ và kỳ tháng theo quy ước của dự án.

Ngày bắt đầu tính cả ngày đó. Ngày kết thúc lưu là ngày đầu tiên hết hiệu lực,
còn người dùng nhập "Đến hết ngày" theo kiểu tính cả ngày cuối.
"""
import re
from calendar import monthrange
from datetime import date, time, timedelta

from .errors import ValidationError

_MONTH = re.compile(r"[0-9]{4}-[0-9]{2}")


def parse_day(value):
    """Kiểm tra chuỗi ngày YYYY-MM-DD đúng tuyệt đối (không nhận 2026-1-5)."""
    try:
        result = date.fromisoformat(value).isoformat()
    except (TypeError, ValueError) as error:
        raise ValidationError("Ngày phải có dạng YYYY-MM-DD.") from error
    if result != value:
        raise ValidationError("Ngày phải có dạng YYYY-MM-DD.")
    return result


def parse_time(value):
    """Kiểm tra chuỗi giờ HH:MM (không nhận giây)."""
    try:
        result = time.fromisoformat(value).isoformat(timespec="minutes")
    except (TypeError, ValueError) as error:
        raise ValidationError("Giờ phải có dạng HH:MM.") from error
    if result != value:
        raise ValidationError("Giờ phải có dạng HH:MM.")
    return result


def parse_month(value):
    """Kiểm tra kỳ tháng YYYY-MM."""
    if isinstance(value, str) and _MONTH.fullmatch(value):
        parse_day(value + "-01")
        return value
    raise ValidationError("Kỳ phải có dạng YYYY-MM.")


def to_date(day):
    return date.fromisoformat(parse_day(day))


def next_day(day):
    """Ngày kế tiếp. Dùng để đổi "Đến hết ngày" sang mốc kết thúc không tính."""
    return (to_date(day) + timedelta(days=1)).isoformat()


def previous_day(day):
    """Ngày liền trước. Dùng khi hiển thị lại mốc kết thúc cho người dùng."""
    return (to_date(day) - timedelta(days=1)).isoformat()


def month_after(month):
    """Kỳ tháng kế tiếp, ví dụ 2026-12 thành 2027-01."""
    year, number = map(int, parse_month(month).split("-"))
    return f"{year + (number == 12):04}-{number % 12 + 1:02}"


def month_bounds(month):
    """Ngày đầu và ngày cuối (tính cả) của kỳ tháng."""
    year, number = map(int, parse_month(month).split("-"))
    return f"{month}-01", f"{month}-{monthrange(year, number)[1]:02}"


def weekdays_between(start, end_exclusive):
    """Số ngày thứ hai đến thứ sáu trong khoảng [start, end_exclusive)."""
    first, last = to_date(start), to_date(end_exclusive)
    return sum((first + timedelta(days=i)).weekday() < 5 for i in range(max(0, (last - first).days)))


def days_between(start, end):
    return (to_date(end) - to_date(start)).days


def is_monday(day):
    return to_date(day).weekday() == 0


def each_day(start, end_exclusive):
    """Duyệt từng ngày trong khoảng [start, end_exclusive)."""
    first, last = to_date(start), to_date(end_exclusive)
    for offset in range(max(0, (last - first).days)):
        yield first + timedelta(days=offset)
