"""NV06 - Bảng phải thu theo kỳ, miễn giảm và đối soát tiền ăn (UC-09).

Tiền ăn tạm thu theo số ngày đi học dự kiến; kỳ sau quyết toán theo số ngày
"Có mặt" của chuyên cần đã khóa (QT-HP-05, QT-DD-07).
"""
from dataclasses import dataclass

from ...shared.errors import rule

TUITION, MEAL_ESTIMATE, WAIVER, MEAL_SETTLEMENT = "Học phí", "Tạm thu tiền ăn", "Miễn giảm", "Quyết toán tiền ăn"
DRAFT, APPROVED = "Nháp", "Đã duyệt"


@dataclass(frozen=True)
class ChargeLine:
    kind: str
    quantity: int
    unit_price: int

    @property
    def amount(self):
        return self.quantity * self.unit_price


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
    """Các dòng của bảng phải thu: học phí 1 kỳ và tạm thu tiền ăn theo số ngày đi học."""

    @staticmethod
    def ensure_school_days(school_days):
        rule(school_days, "Trẻ không có ngày đi học theo xếp lớp trong kỳ.")

    @classmethod
    def lines(cls, school_days, tuition_price, meal_price):
        cls.ensure_school_days(school_days)
        return [ChargeLine(TUITION, 1, tuition_price), ChargeLine(MEAL_ESTIMATE, len(school_days), meal_price)]


class MealReconciliation:
    """Kết quả đối soát tiền ăn của một kỳ gốc."""

    def __init__(self, planned_days, settled_records, unit_price, estimate):
        self.planned_days = planned_days
        self.present_days = sum(record["ket_qua"] == "Có mặt" for record in settled_records)
        self.pending = len(settled_records) < planned_days
        self.total = self.present_days * unit_price
        self.estimate = estimate

    @property
    def status(self):
        return "Treo" if self.pending else "Đã đối soát"

    @property
    def note(self):
        return "Còn ngày chưa khóa hoặc đề nghị chờ duyệt" if self.pending else "Căn cứ chuyên cần đã khóa"

    @property
    def settlement(self):
        """Chênh lệch cần thêm vào bảng kỳ xử lý (dương: thu thêm, âm: giảm), None nếu chưa quyết toán."""
        if self.pending or self.total == self.estimate:
            return None
        return self.total - self.estimate

    @staticmethod
    def ensure_target(bill, prior, period, first_draft_id, already_settled, planned_days):
        rule(bill["trang_thai"] == DRAFT and prior["den_ngay"] <= period["tu_ngay"],
             "Chọn bảng còn nháp của kỳ xử lý sau kỳ gốc.")
        rule(first_draft_id == bill["id"], "Chuyển vào bảng nháp đầu tiên sau kỳ gốc.")
        rule(not already_settled, "Kỳ gốc đã có dòng quyết toán.")
        rule(planned_days, "Không có lịch đi học kỳ gốc.")


class BillLifecycle:
    """Nháp -> Chờ duyệt -> Đã duyệt -> phát hành; trả lại thì về Nháp."""

    @staticmethod
    def ensure_publishable(bill):
        rule(bill["trang_thai"] == APPROVED and bill["luc_phat_hanh"] is None, "Bảng chưa duyệt hoặc đã phát hành.")
