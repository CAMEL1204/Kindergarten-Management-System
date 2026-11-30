"""NV01 - Hồ sơ trẻ, tiếp nhận, giám hộ, ủy quyền, lưu ý chăm sóc (UC-11, UC-12)."""
import unicodedata

from ...shared.dates import next_day
from ...shared.errors import rule, valid


def same_name(first, second):
    """So họ tên không phân biệt hoa thường và cách gõ dấu (NFC)."""
    return unicodedata.normalize("NFC", first).casefold() == unicodedata.normalize("NFC", second).casefold()


class IntakeRequest:
    """Đợt tiếp nhận: trẻ đã có hồ sơ (tái nhập) hoặc trẻ mới cần đủ mã, họ tên, ngày sinh."""

    def __init__(self, existing_child, new_code=None, full_name=None, birthdate=None):
        self.reentry = existing_child is not None
        if not self.reentry:
            missing = [key for key, value in (("ma_tre", new_code), ("ho_ten", full_name), ("ngay_sinh", birthdate))
                       if not value]
            rule(not missing, "Cần đủ mã, họ tên và ngày sinh.", missing[0] if missing else None)
        self.child = existing_child

    def comparison(self, existing_code=None):
        return "Trùng mã " + existing_code + " đã nghỉ" if self.reentry else "Trẻ mới"

    def reason(self):
        return "Tái nhập" if self.reentry else None


GUARDIAN_FIELDS = (("ho_ten_giam_ho", "họ tên"), ("quan_he", "quan hệ"), ("sdt", "điện thoại"),
                   ("dinh_danh_giam_ho", "định danh"))


def guardian_entry(data):
    """Phần giám hộ của hồ sơ: để trống cả phần thì bổ sung sau, đã điền thì phải đủ bốn trường
    vì NGUOI_LIEN_HE không nhận ô trống."""
    values = {key: data.get(key) for key, _ in GUARDIAN_FIELDS}
    if not any(values.values()):
        return None
    missing = [(key, label) for key, label in GUARDIAN_FIELDS if not values[key]]
    valid(not missing, "Giám hộ còn thiếu " + ", ".join(label for _, label in missing) +
          ". Điền đủ hoặc để trống cả phần giám hộ rồi bổ sung sau.", missing[0][0] if missing else None)
    return values


class IntakeChecklist:
    """Mục còn thiếu của hồ sơ tiếp nhận (QT-HS-01), dùng chung khi lưu nháp, trình duyệt và duyệt.

    Trẻ tái nhập đã có đợt được duyệt dùng lại hồ sơ cũ nên không bắt buộc bổ sung.
    Trẻ mới cần giám hộ chính và ít nhất một giấy tờ đến hạn; mọi giấy tờ đến hạn
    phải đã đối chiếu và có ngày nhận. Giấy tờ chưa đến hạn đi theo hẹn bổ sung.
    """

    RECONCILED = "Đã đối chiếu"

    def __init__(self, has_prior_approval, has_main_guardian, papers, day):
        self.items = []
        if has_prior_approval:
            return
        if not has_main_guardian:
            self.items.append("Giám hộ chính")
        due = [paper for paper in papers if paper["moc_nop"] <= day]
        if not papers:
            self.items.append("Giấy tờ")
        elif not due:
            self.items.append("Giấy tờ đến hạn")
        for paper in due:
            if paper["doi_chieu"] != self.RECONCILED or not paper["ngay_nhan"]:
                self.items.append(paper["loai"] + " chưa đối chiếu")

    @property
    def complete(self):
        return not self.items

    def text(self):
        return "; ".join(self.items)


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
