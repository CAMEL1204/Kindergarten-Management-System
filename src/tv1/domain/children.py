"""NV01 - Hồ sơ trẻ, tiếp nhận, giám hộ, ủy quyền, lưu ý chăm sóc (UC-11, UC-12)."""
from ...shared.dates import next_day
from ...shared.errors import rule, valid


class IntakeRequest:
    """Đợt tiếp nhận: trẻ đã có hồ sơ (tái nhập) hoặc trẻ mới cần đủ mã, họ tên, ngày sinh."""

    def __init__(self, existing_child, new_code=None, full_name=None, birthdate=None):
        self.reentry = existing_child is not None
        if not self.reentry:
            rule(all((new_code, full_name, birthdate)), "Cần đủ mã, họ tên và ngày sinh.")
        self.child = existing_child

    def comparison(self, existing_code=None):
        return "Trùng mã " + existing_code + " đã nghỉ" if self.reentry else "Trẻ mới"

    def reason(self):
        return "Tái nhập" if self.reentry else None


class StandingAuthorization:
    """Ủy quyền cố định (QT-HS-05): người dùng nhập "Đến hết ngày", lưu +1 ngày."""

    def __init__(self, start, last_day):
        valid(last_day >= start, "Ngày kết thúc ủy quyền phải từ ngày bắt đầu trở đi.")
        self.start, self.end = start, next_day(last_day)

    @staticmethod
    def ensure_not_revoked(revoked_at):
        rule(not revoked_at, "Giấy ủy quyền đã thu hồi.")


class CareNote:
    """Lưu ý chăm sóc: chờ phó hiệu trưởng xác nhận; mốc kết thúc không tính."""

    PENDING, CONFIRMED = "Chờ xác nhận", "Đã xác nhận"

    def __init__(self, start, last_day=None):
        valid(last_day is None or last_day >= start, "Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        self.start = start
        self.end = next_day(last_day) if last_day else None


class GuardianLink:
    """Giám hộ: cờ chính chỉ 0 hoặc 1, mỗi trẻ chỉ một giám hộ chính còn hiệu lực."""

    def __init__(self, is_main, has_current_main):
        rule(is_main in (0, 1), "Giám hộ chính chỉ nhận 0 hoặc 1.")
        rule(not is_main or not has_current_main, "Trẻ đã có giám hộ chính. Dùng đề nghị đổi giám hộ.")
        self.is_main = is_main


class BirthdateChange:
    """Đề nghị sửa ngày sinh: giá trị mới phải khác, khi duyệt giá trị gốc chưa bị đổi."""

    def __init__(self, current, proposed):
        rule(current != proposed, "Giá trị không thay đổi.")
        self.current, self.proposed = current, proposed

    @staticmethod
    def ensure_reviewable(record, actor_id):
        rule(record["doi_tuong"] == "TRE" and record["truong"] == "ngay_sinh" and record["nguoi_de_nghi"] != actor_id,
             "Đề nghị không thuộc thẩm quyền.")

    @staticmethod
    def ensure_unchanged(current, original):
        rule(current == original, "Giá trị gốc đã thay đổi.")
