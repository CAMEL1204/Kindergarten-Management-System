"""NV06 - Bảng phải thu theo kỳ, miễn giảm và đối soát tiền ăn (UC-09).

Tiền ăn tạm thu theo số ngày đi học dự kiến; kỳ sau quyết toán theo số ngày
"Có mặt" của chuyên cần đã khóa (QT-HP-05, QT-DD-07).
"""
from dataclasses import dataclass

from ...shared.errors import rule
from ...shared.immutable import immutable
from ...shared.statuses import ApprovalStatus, AttendanceResult

TUITION, MEAL_ESTIMATE, WAIVER, MEAL_SETTLEMENT = "Học phí", "Tạm thu tiền ăn", "Miễn giảm", "Quyết toán tiền ăn"


@dataclass(frozen=True)
class ChargeLine:
    """Một dòng phải thu. amount bỏ trống thì bằng số lượng nhân đơn giá."""

    kind: str
    quantity: int
    unit_price: int
    amount: int | None = None

    def __post_init__(self):
        if self.amount is None:
            object.__setattr__(self, "amount", self.quantity * self.unit_price)


class WaiverCalculator:
    """Áp lần lượt các miễn giảm đã duyệt; tổng giảm không vượt số tiền khoản, phải thu không âm (QT-HP-03)."""

    @staticmethod
    def discount(base, amount, percent):
        """Mức giảm của một miễn giảm: số tiền cố định, hoặc tỷ lệ làm tròn nửa lên."""
        return amount if amount else (base * percent + 50) // 100

    @classmethod
    def apply(cls, base, waivers):
        """Trả về [(id miễn giảm, số giảm)] bỏ qua dòng giảm 0."""
        remaining, result = base, []
        for waiver in waivers:
            value = min(remaining, cls.discount(base, waiver["muc_tien"], waiver["ty_le"]))
            if value:
                result.append((waiver["id"], value))
                remaining -= value
        return result


class BillPlan:
    """Các dòng của bảng phải thu: học phí theo ngày thuộc diện và tạm thu tiền ăn theo số ngày đi học."""

    ROUNDING = 1000

    @staticmethod
    def ensure_school_days(school_days):
        rule(school_days, "Trẻ không có ngày đi học theo xếp lớp trong kỳ.")

    @classmethod
    def tuition(cls, days, period_days, price):
        """Thuộc diện cả kỳ thu đủ; vào hoặc rời giữa kỳ tính đơn giá × ngày ÷ ngày học của kỳ, tròn nghìn (QT-HP-06).

        Dòng tính tỷ lệ ghi số ngày thuộc diện vào số lượng và giữ đơn giá tháng để đối chiếu.
        """
        if days >= period_days:
            return ChargeLine(TUITION, 1, price)
        unit = period_days * cls.ROUNDING
        amount = (price * days * 2 + unit) // (unit * 2) * cls.ROUNDING
        return ChargeLine(TUITION, days, price, amount)

    @classmethod
    def lines(cls, school_days, period_days, tuition_price, meal_price):
        cls.ensure_school_days(school_days)
        days = len(school_days)
        return [cls.tuition(days, period_days, tuition_price), ChargeLine(MEAL_ESTIMATE, days, meal_price)]


@immutable
class MealReconciliation:
    """Kết quả đối soát tiền ăn của một kỳ gốc.

    estimate là tiền tạm thu sau miễn giảm. Tiền theo ngày có mặt áp cùng các miễn giảm đã tính
    trên khoản tạm thu, nếu không trẻ được miễn sẽ bị trả lại số tiền chưa từng nộp (QT-HP-03, QT-HP-05).
    settled là tổng các dòng quyết toán đã ghi cho kỳ gốc ở những lần đối soát trước (UC-06 bước 6).
    """

    def __init__(self, planned_days, settled_records, unit_price, estimate, waivers=(), settled=0):
        self.planned_days = planned_days
        self.present_days = sum(record["ket_qua"] == AttendanceResult.PRESENT for record in settled_records)
        self.pending = len(settled_records) < planned_days
        actual = self.present_days * unit_price
        self.total = actual - sum(value for _, value in WaiverCalculator.apply(actual, waivers))
        self.estimate, self.settled = estimate, settled

    @property
    def status(self):
        return "Treo" if self.pending else "Đã đối soát"

    @property
    def note(self):
        return "Còn ngày chưa khóa hoặc đề nghị chờ duyệt" if self.pending else "Căn cứ chuyên cần đã khóa"

    @property
    def settlement(self):
        """Phần chênh lệch còn lại cần thêm vào bảng kỳ xử lý (dương: thu thêm, âm: giảm).

        None nếu còn treo hoặc các lần trước đã ghi đủ, nên chạy lại cùng dữ liệu không sinh thêm dòng.
        """
        remaining = self.total - self.estimate - self.settled
        return None if self.pending or not remaining else remaining

    @staticmethod
    def ensure_target(bill, prior, period, first_draft_id, planned_days):
        rule(bill["trang_thai"] == ApprovalStatus.DRAFT and prior["den_ngay"] <= period["tu_ngay"],
             "Chọn bảng còn nháp của kỳ xử lý sau kỳ gốc.")
        rule(first_draft_id == bill["id"], "Chuyển vào bảng nháp đầu tiên sau kỳ gốc.")
        rule(planned_days, "Không có lịch đi học kỳ gốc.")


class BillLifecycle:
    """Nháp -> Chờ duyệt -> Đã duyệt -> phát hành; trả lại thì về Nháp."""

    @staticmethod
    def ensure_publishable(bill):
        rule(bill["trang_thai"] == ApprovalStatus.APPROVED and bill["luc_phat_hanh"] is None,
             "Bảng chưa duyệt hoặc đã phát hành.")
