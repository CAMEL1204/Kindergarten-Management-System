"""Hợp đồng ghép nối TV1 <-> TV2.

Phân hệ này chỉ biết phân hệ kia qua các lớp trừu tượng dưới đây. Lớp cài đặt
được tiêm qua hàm khởi tạo tại gốc ghép nối (src/app.py). Cột "Bên cài" ghi ai
viết lớp cụ thể; bên còn lại chỉ dùng kiểu cha.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


# ---- TV1 cài, TV2 dùng -------------------------------------------------------

class AccountDirectory(ABC):
    """F1.0 (TV1): đọc tài khoản để dựng ngữ cảnh người dùng."""

    @abstractmethod
    def account(self, account_id):
        """Trả về dict có id, nhanSu, trang_thai hoặc None."""


class GrantQuery(ABC):
    """F1.0 (TV1): quyền được cấp theo lớp và khung giờ (QT-HS, QT-DT)."""

    @abstractmethod
    def has_grant(self, account_id, code, group, stamp, any_group=False):
        """True nếu tài khoản có quyền code còn hiệu lực tại stamp."""


class CatalogQuery(ABC):
    """F1.0 (TV1): danh mục dùng chung đã duyệt (biểu phí, lịch nghỉ)."""

    @abstractmethod
    def fee(self, code, day):
        """Trả về (id biểu phí, đơn giá) đang hiệu lực tại ngày."""

    @abstractmethod
    def holidays(self):
        """Danh sách (từ ngày, đến ngày không tính hoặc None) đã duyệt."""

    @abstractmethod
    def approved_waivers(self, child, charge_kind, period_code):
        """Miễn giảm đã duyệt của trẻ cho loại khoản, còn hiệu lực ở kỳ (YYYY-MM)."""

    @abstractmethod
    def report_deadline(self, metric, department, period, scope):
        """Hạn gửi báo cáo đã duyệt hoặc None."""


class EnrollmentQuery(ABC):
    """NV02 (TV1): xếp lớp đã duyệt là nguồn duy nhất về trẻ đang học ở lớp nào."""

    @abstractmethod
    def active_placement(self, child, day):
        """Dòng xếp lớp đi học hiệu lực tại ngày hoặc None."""

    @abstractmethod
    def placement(self, placement_id):
        """Dòng xếp lớp theo ID (báo NotFound nếu không có)."""

    @abstractmethod
    def school_days(self, child, start, end_exclusive):
        """Các ngày đi học (thứ hai đến thứ sáu, trừ lịch nghỉ) -> ID lớp."""

    @abstractmethod
    def roster_size(self, group, day):
        """Sĩ số đi học của lớp tại ngày."""

    @abstractmethod
    def has_withdrawal(self, child, day):
        """True nếu có quyết định thôi học hiệu lực tại ngày."""

    @abstractmethod
    def child_exists(self, child):
        """True nếu có hồ sơ trẻ."""

    @abstractmethod
    def class_by_code(self, code):
        """ID lớp mới nhất theo mã lớp hoặc None."""


class CustodyQuery(ABC):
    """NV01 (TV1): giám hộ và giấy ủy quyền cố định là căn cứ trả trẻ (QT-HS-05)."""

    @abstractmethod
    def guardian(self, guardian_id):
        """Dòng GIAM_HO theo ID (báo NotFound nếu không có)."""

    @abstractmethod
    def authorization(self, authorization_id):
        """Dòng GIAY_UY_QUYEN theo ID (báo NotFound nếu không có)."""


class AttendanceQuery(ABC):
    """NV03 (TV1): chuyên cần đã khóa, đọc cho đối soát tiền ăn (QT-HP-05, QT-DD-07)."""

    @abstractmethod
    def settled_record(self, child, day, group):
        """Dòng chuyên cần hiệu lực nếu ngày đã khóa và không còn đề nghị làm đổi kết quả."""


class AttendanceRecorder(ABC):
    """NV03 (TV1): NV08 báo lượt đón mới hoặc bị hủy để chuyên cần cập nhật."""

    @abstractmethod
    def ensure_class_day(self, group, day):
        """Mở ngày lớp (gắn phiên cấu hình đang hiệu lực) nếu chưa có."""

    @abstractmethod
    def sync_after_trip(self, actor, placement, trip_id, reason):
        """Cập nhật chuyên cần trước mốc khóa, sau mốc khóa thì lập đề nghị điều chỉnh."""

    @abstractmethod
    def sync_after_absence_cancel(self, actor, placement, notice_id):
        """Tính lại dòng chuyên cần còn mở đang dùng báo nghỉ vừa hủy."""


# ---- TV2 cài, TV1 dùng -------------------------------------------------------

class TeachingScope(ABC):
    """NV04 + NV05 (TV2): giáo viên có được giao lớp tại ngày, giờ hay không."""

    @abstractmethod
    def is_teaching(self, staff, group, day, hour=None):
        """True nếu có phân công đã duyệt và không nghỉ, không tạm nghỉ."""


class TripQuery(ABC):
    """NV08 (TV2): lượt đón là nguồn duy nhất của "Có mặt" (QT-DT-01, QT-DD-05)."""

    @abstractmethod
    def latest_trip(self, child, day, kind):
        """Lượt chưa hủy mới nhất của trẻ trong ngày (kind là Đón hoặc Trả)."""

    @abstractmethod
    def trip(self, trip_id):
        """Lượt giao nhận theo ID."""

    @abstractmethod
    def absence_notice(self, child, day):
        """ID báo nghỉ phủ ngày hoặc None."""


# ---- Báo cáo (TV2 định nghĩa khung, hai bên cùng cài chỉ tiêu) ----------------

@dataclass(frozen=True)
class MetricResult:
    """Kết quả một chỉ tiêu: điều kiện lọc, giá trị và phiên của từng dòng nguồn."""

    criterion: str
    value: int
    sources: dict = field(default_factory=dict)


class ReportMetric(ABC):
    """Mẫu Strategy: mỗi chỉ tiêu báo cáo là một lớp con.

    Hợp đồng LSP: calculate không ghi dữ liệu, value không âm, sources là
    {khóa dòng nguồn: phiên}. Thêm chỉ tiêu mới chỉ cần thêm lớp con và đăng ký.
    """

    code = ""
    store = ""
    source_table = ""

    @abstractmethod
    def calculate(self, start, end, class_code):
        """Tính chỉ tiêu trong [start, end] (tính cả hai đầu), class_code None là toàn trường."""
