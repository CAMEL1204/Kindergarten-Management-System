"""NV01 - Hồ sơ trẻ, tiếp nhận, giám hộ, ủy quyền, lưu ý chăm sóc (UC-11, UC-12)."""
import unicodedata

from ...shared.dates import next_day
from ...shared.errors import allowed, rule, valid
from ...shared.immutable import immutable
from ...shared.statuses import ConfirmationStatus
from ...shared.text import plain


def same_name(first, second):
    """So họ tên không phân biệt hoa thường, cách gõ dấu và khoảng trắng thừa."""
    return plain(first) == plain(second)


@immutable
class DuplicateReview:
    """Đối chiếu nghi trùng (QT-HS-02, UC-11 bước 2): các trẻ đã có cùng họ tên và ngày sinh.

    Được coi là trẻ khác khi hai số định danh đều có và khác nhau, hoặc Văn phòng ghi căn cứ. Thiếu cả hai
    thì chặn. result là kết quả đối chiếu ghi ở đợt tiếp nhận, None khi không nghi trùng; finding và basis là
    dòng lịch sử, basis None khi không có gì cần lưu.
    """

    def __init__(self, suspects, identity, basis=None):
        codes = ", ".join(row["ma"] for row in suspects)
        proven = all(self._different(row["dinh_danh"], identity) for row in suspects)
        rule(proven or basis, f"Nghi trùng hồ sơ: {codes} có cùng họ tên và ngày sinh. Trẻ cũ quay lại thì chọn tái "
             "nhập. Trẻ khác thì ghi căn cứ đối chiếu vào ô Căn cứ là trẻ khác.", "khac_tre")
        self.basis = basis or ("số định danh khác nhau" if suspects else None)
        self.finding = "Khác trẻ " + codes if suspects else "Không trùng trẻ đã có"
        self.result = f"{self.finding}: {self.basis}" if suspects else None
        self.warning = f"Trùng họ tên và ngày sinh với {codes}, đã ghi là trẻ khác." if suspects else None

    @staticmethod
    def _different(first, second):
        """Bỏ dấu cách, dấu chấm, gạch nối trước khi so: cùng một số viết khác kiểu không phải hai trẻ."""
        first, second = ("".join(filter(str.isalnum, number or "")).casefold() for number in (first, second))
        return bool(first and second) and first != second


@immutable
class IntakeRequest:
    """Đợt tiếp nhận: trẻ đã có hồ sơ (tái nhập) hoặc trẻ mới cần đủ mã, họ tên, ngày sinh."""

    NEW, REENTRY = "Trẻ mới", "Tái nhập"

    def __init__(self, existing_child, new_code=None, full_name=None, birthdate=None):
        self.reentry = existing_child is not None
        if not self.reentry:
            missing = [key for key, value in (("ma_tre", new_code), ("ho_ten", full_name), ("ngay_sinh", birthdate))
                       if not value]
            rule(not missing, "Cần đủ mã, họ tên và ngày sinh.", missing[0] if missing else None)
        self.child = existing_child

    def comparison(self, existing_code=None):
        return "Trùng mã " + existing_code + " đã nghỉ" if self.reentry else self.NEW

    def reason(self):
        return self.REENTRY if self.reentry else None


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


@immutable
class IntakeChecklist:
    """Mục còn thiếu của hồ sơ tiếp nhận (QT-HS-01), dùng chung khi lưu nháp, trình duyệt và duyệt.

    Trẻ tái nhập đã có đợt được duyệt dùng lại hồ sơ cũ nên không bắt buộc bổ sung.
    Trẻ mới cần giám hộ chính và đủ giấy tờ của mốc đăng ký, mốc duyệt tiếp nhận (UC-11 bước 3), dù văn
    phòng có khai dòng giấy đó hay hẹn ngày nộp sau. Giấy tờ khác đến hạn cũng phải đã đối chiếu và có
    ngày nhận; chưa đến hạn thì đi theo hẹn bổ sung.
    """

    RECONCILED = "Đã đối chiếu"
    REQUIRED = ("Phiếu đăng ký", "Khai sinh", "Thỏa thuận nhập học")

    def __init__(self, has_prior_approval, has_main_guardian, papers, day):
        self.items = () if has_prior_approval else tuple(self._missing(has_main_guardian, papers, day))

    @classmethod
    def _missing(cls, has_main_guardian, papers, day):
        items = [] if has_main_guardian else ["Giám hộ chính"]
        for kind in cls.REQUIRED:
            declared = [paper for paper in papers if cls._is_kind(paper["loai"], kind)]
            if not declared:
                items.append(kind)
            elif not any(map(cls._reconciled, declared)) and not any(paper["moc_nop"] <= day for paper in declared):
                items.append(declared[0]["loai"] + " chưa đối chiếu")
        return items + [paper["loai"] + " chưa đối chiếu" for paper in papers
                        if paper["moc_nop"] <= day and not cls._reconciled(paper)]

    @classmethod
    def outstanding(cls, papers):
        """Giấy tờ hồ sơ đã duyệt còn phải theo dõi, kể cả chưa đến mốc nộp (QT-HS-01, QT-HS-03)."""
        return "; ".join(paper["loai"] + " chưa đối chiếu" for paper in papers if not cls._reconciled(paper))

    @classmethod
    def _reconciled(cls, paper):
        return paper["doi_chieu"] == cls.RECONCILED and bool(paper["ngay_nhan"])

    @staticmethod
    def _is_kind(name, kind):
        """Loại giấy là ô nhập tự do: so không phân biệt hoa thường, dấu, i/y ("Giấy khai sinh bản sao")."""
        def plain(text):
            letters = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
            letters = "".join(letter for letter in letters if not unicodedata.combining(letter))
            return " ".join(letters.replace("y", "i").split())
        return plain(kind) in plain(name)

    @property
    def complete(self):
        return not self.items

    def text(self):
        return "; ".join(self.items)


@immutable
class StandingAuthorization:
    """Ủy quyền cố định (QT-HS-05): người dùng nhập "Đến hết ngày", lưu +1 ngày."""

    def __init__(self, start, last_day):
        valid(last_day >= start, "Ngày kết thúc ủy quyền phải từ ngày bắt đầu trở đi.")
        self.start, self.end = start, next_day(last_day)

    @staticmethod
    def ensure_not_revoked(revoked_at):
        rule(not revoked_at, "Giấy ủy quyền đã thu hồi.")


@immutable
class CareNote:
    """Lưu ý chăm sóc: chờ phó hiệu trưởng xác nhận; mốc kết thúc không tính."""

    PENDING, CONFIRMED = ConfirmationStatus

    def __init__(self, start, last_day=None):
        valid(last_day is None or last_day >= start, "Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        self.start = start
        self.end = next_day(last_day) if last_day else None

    @staticmethod
    def ensure_reviewer(row, actor_id):
        allowed(row["nguoi_lap"] != actor_id, "Người ghi lưu ý không được tự xác nhận hoặc từ chối.")


@immutable
class GuardianLink:
    """Giám hộ: cờ chính chỉ 0 hoặc 1, mỗi trẻ chỉ một giám hộ chính còn hiệu lực."""

    def __init__(self, is_main, has_current_main):
        rule(is_main in (0, 1), "Giám hộ chính chỉ nhận 0 hoặc 1.")
        rule(not is_main or not has_current_main, "Trẻ đã có giám hộ chính. Dùng đề nghị đổi giám hộ.")
        self.is_main = is_main


@immutable
class BirthdateChange:
    """Đề nghị sửa ngày sinh: giá trị mới phải khác, khi duyệt giá trị gốc chưa bị đổi."""

    def __init__(self, current, proposed):
        rule(current != proposed, "Giá trị không thay đổi.")
        self.current, self.proposed = current, proposed

    @staticmethod
    def ensure_reviewable(record):
        rule(record["doi_tuong"] == "TRE" and record["truong"] == "ngay_sinh",
             "Đề nghị không thuộc thẩm quyền.")

    @staticmethod
    def ensure_unchanged(current, original):
        rule(current == original, "Giá trị gốc đã thay đổi.")
