"""Hợp đồng ghép nối TV1 <-> TV2.

Phân hệ này chỉ biết phân hệ kia qua các lớp trừu tượng dưới đây. Lớp cài đặt
được tiêm qua hàm khởi tạo tại gốc ghép nối (src/app.py). Cột "Bên cài" ghi ai
viết lớp cụ thể; bên còn lại chỉ dùng kiểu cha.

Kiểm tra nghiệp vụ cần dữ liệu bên kia thì gọi phương thức ở đây. Câu dựng màn hình
thì đọc view XEM_... do bên sở hữu công bố (cuối database/schema_sqlite.sql), không
đọc bảng nội bộ. tests/test_architecture.py quét tên bảng để giữ quy tắc này.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from .statuses import StaffStatus


# ---- TV1 cài, TV2 dùng -------------------------------------------------------

class AccountDirectory(ABC):
    """F1.0 (TV1): đọc tài khoản để dựng ngữ cảnh người dùng."""

    @abstractmethod
    def account(self, account_id):
        """Trả về dict có id, nhanSu, trang_thai, vai_tro_co_ban, he_thong_con (cấp thêm) hoặc None."""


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
    def period_days(self, start, end_exclusive):
        """Số ngày có lịch học của trường trong khoảng, không phụ thuộc trẻ."""

    @abstractmethod
    def roster_size(self, group, day):
        """Sĩ số đi học của lớp tại ngày."""

    @abstractmethod
    def has_withdrawal(self, child, day):
        """True nếu có quyết định thôi học hiệu lực tại ngày."""

    @abstractmethod
    def class_active(self, group, day):
        """True nếu lớp có quyết định hoạt động phủ ngày (QT-PC-01)."""

    @abstractmethod
    def child_exists(self, child):
        """True nếu có hồ sơ trẻ."""

    @abstractmethod
    def class_by_code(self, code):
        """ID lớp theo mã lớp, không phân biệt hoa thường nhưng ưu tiên mã viết đúng; hoặc None."""

    @abstractmethod
    def class_code(self, group):
        """Mã lớp viết đúng như trong danh mục, theo ID lớp."""

    @abstractmethod
    def class_year(self, group):
        """Mã năm học của lớp."""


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

    @abstractmethod
    def absence_protected(self, notice, start, day, hour):
        """True nếu hủy báo nghỉ từ ngày start sẽ đụng chuyên cần đã ghi ở ngày khác hoặc đã tới mốc khóa."""

    @abstractmethod
    def closing_time(self, group, day):
        """Giờ cuối khung trả của ngày lớp, hoặc None nếu ngày lớp chưa mở."""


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

@dataclass(frozen=True)
class WorkStatus:
    """Trạng thái làm việc của một nhân sự tại một ngày, chỉ tính biến động đã xác nhận (QT-NS-03).

    status là Đang làm, Tạm nghỉ, Nghỉ hoặc None (chưa được xác nhận làm việc). returned: vừa trở lại
    làm việc sau một lần nghỉ.
    """

    status: str | None = None
    since: str | None = None
    returned: bool = False

    @property
    def working(self):
        return self.status == StaffStatus.WORKING

    @property
    def away(self):
        return self.status in (StaffStatus.TEMPORARY_LEAVE, StaffStatus.RESIGNED)


class StaffDirectory(ABC):
    """NV04 (TV2): trạng thái làm việc và danh sách đủ điều kiện đứng lớp (QT-NS-02, QT-NS-03, YC-NS-05)."""

    @abstractmethod
    def work_status(self, staff, day):
        """WorkStatus của nhân sự tại ngày."""

    @abstractmethod
    def eligible_teachers(self, day):
        """Dòng (id, ma, ho_ten) của nhân sự đủ điều kiện đứng lớp tại ngày hoặc sẽ đi làm từ ngày sau đó."""

    @abstractmethod
    def staff_by_contact(self, contact):
        """ID các nhân sự có Email hoặc SĐT khớp (đã chuẩn hóa); có thể nhiều người dùng chung."""


class TeachingScope(ABC):
    """NV04 + NV05 (TV2): giáo viên có được giao lớp tại ngày, giờ hay không."""

    @abstractmethod
    def is_teaching(self, staff, group, day, hour=None):
        """True nếu có phân công đã duyệt và không nghỉ, không tạm nghỉ."""

    @abstractmethod
    def class_assigned(self, group, from_day=None, until=None):
        """True nếu lớp có phân công đã duyệt hoặc chờ duyệt trong [from_day, until).

        from_day None: tính mọi dòng từng lập, kể cả nháp.
        """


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

    @abstractmethod
    def arrival_known_at(self, child, day, stamp):
        """Lượt đón trong ngày có giờ thực tế và giờ ghi không sau stamp, chưa bị hủy tại stamp, hoặc None."""

    @abstractmethod
    def absence_known_at(self, child, day, stamp):
        """ID báo nghỉ phủ ngày, tiếp nhận không sau stamp và chưa hủy tại stamp, hoặc None."""

    @abstractmethod
    def authorization_used_after(self, authorization_id, stamp):
        """True nếu có lượt trả chưa hủy dùng giấy ủy quyền này từ stamp trở đi."""


class FeeUsageQuery(ABC):
    """NV06 (TV2): biểu phí và lịch nghỉ đã đi vào bảng phải thu hay chưa, để F1.0 không sửa căn cứ đã dùng."""

    @abstractmethod
    def fee_in_use(self, fee_id, from_day=None):
        """True nếu biểu phí đã lập khoản thu cho kỳ bắt đầu từ from_day trở đi (None là mọi kỳ)."""

    @abstractmethod
    def prepaid_periods(self, start, end):
        """Số kỳ đã lập tạm thu tiền ăn có ngày nằm trong [start, end); end None là không giới hạn."""


class HomeroomQuery(ABC):
    """NV05 (TV2): giáo viên chủ nhiệm đã duyệt của lớp tại ngày (kể cả khi đang vắng có thời hạn)."""

    @abstractmethod
    def homeroom_line(self, group, day):
        """Dòng phân công Chủ nhiệm đã duyệt phủ ngày (id, giaoVien, ca, bat_dau, ket_thuc) hoặc None."""


class HomeroomPlanner(ABC):
    """NV05 (TV2): lập phương án GVCN cho lớp mới và trình BGH duyệt tại MH-07."""

    @abstractmethod
    def propose_homeroom(self, actor, group, staff, start, code, school_year, shift, carried_line=None):
        """Tạo phương án Chờ duyệt gồm một dòng Chủ nhiệm từ ngày start; carried_line là dòng GVCN
        cũ của cùng giáo viên ở lớp năm trước, kết thúc khi phương án được duyệt.
        Trả về {"id": phương án, "warning": cảnh báo trùng lịch hoặc ""}."""


# ---- TV1 cài, TV2 gọi khi duyệt GVCN ----------------------------------------

class ClassOpeningRecorder(ABC):
    """NV02 (TV1): lớp năm học mới vào vận hành khi đủ quyết định mở lớp và quyết định GVCN."""

    @abstractmethod
    def homeroom_decided(self, actor, groups):
        """Phương án có dòng Chủ nhiệm của các lớp này vừa được duyệt."""

    @abstractmethod
    def awaiting_opening(self, group):
        """True nếu lớp có hồ sơ mở lớp năm học chưa vào vận hành: GVCN được trình trước khi lớp hoạt động."""


# ---- Báo cáo (TV2 định nghĩa khung, hai bên cùng cài chỉ tiêu) ----------------

@dataclass(frozen=True)
class MetricResult:
    """Kết quả một chỉ tiêu: điều kiện lọc, giá trị, phiên của từng dòng nguồn và các số thành phần đi kèm."""

    criterion: str
    value: int
    sources: dict = field(default_factory=dict)
    parts: dict = field(default_factory=dict)


@dataclass(frozen=True)
class MetricLine:
    """Một dòng số liệu của báo cáo để người lập ghi chú: một lớp, một trẻ hoặc một khoản."""

    code: str
    title: str
    value: int


class ReportMetric(ABC):
    """Mẫu Strategy: mỗi chỉ tiêu báo cáo là một lớp con.

    Hợp đồng LSP: calculate không ghi dữ liệu, value không âm, sources là
    {khóa dòng nguồn: phiên}, parts là {tên: số} chụp cùng giá trị chính. Thêm chỉ tiêu mới chỉ cần thêm lớp con và đăng ký.
    """

    code = ""
    store = ""
    source_table = ""
    line_unit = ""

    @abstractmethod
    def calculate(self, start, end, class_code):
        """Tính chỉ tiêu trong [start, end] (tính cả hai đầu), class_code None là toàn trường."""

    def lines(self, start, end, class_code):
        """Các MetricLine cùng phạm vi với calculate; giá trị tính theo line_unit. Không ghi dữ liệu."""
        return []
