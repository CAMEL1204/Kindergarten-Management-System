"""NV06 - Thu tiền, phân bổ công nợ, dư có và chứng từ điều chỉnh (UC-10).

Biên lai gốc không bao giờ sửa hay xóa. Mọi thay đổi đi qua chứng từ điều chỉnh
được duyệt và sinh bút toán âm/dương trên sổ phân bổ BUT_TOAN_PHAN_BO (QT-HP-04).
"""
from abc import ABC, abstractmethod

from ...shared.errors import rule

INCREASE, DECREASE = "Tăng", "Giảm"
CHARGE_ADJUSTMENT = "Điều chỉnh khoản"
RECEIPT_CORRECTION = "Sửa biên lai"
CREDIT_REFUND = "Hoàn số dư có"
WITHDRAWAL_REFUND = "Hoàn chênh lệch thôi học"


class Ledger(ABC):
    """Cổng sổ cái mà lớp chứng từ cần; PaymentRepository cài lớp này (DIP)."""

    @abstractmethod
    def open_charges(self, child, stamp, bill=None):
        """Khoản đã phát hành còn nợ, cũ trước mới sau: dòng có id, con_no. Có bill thì chỉ lấy bảng đó."""

    @abstractmethod
    def open_credits(self, child):
        """Dư có còn dùng được của trẻ, phiếu cũ trước: dòng có id, du_con_lai."""

    @abstractmethod
    def effective_charge(self, charge_id):
        """Khoản sau điều chỉnh: phai_thu, da_can_tru, con_no."""

    @abstractmethod
    def effective_receipt(self, receipt_id):
        """Biên lai sau điều chỉnh: so_thu, du_con_lai."""

    @abstractmethod
    def allocations(self, charge=None, receipt=None):
        """Phần phiếu đã trả cho khoản, gồm cả cấn trừ dư có, mới trước cũ sau: phieu, khoan, so_tien."""

    @abstractmethod
    def post(self, voucher_id, receipt_id, charge_id, value):
        """Ghi một bút toán phân bổ (âm là rút bớt)."""

    @abstractmethod
    def credit_for(self, receipt_id):
        """ID dư có sinh từ biên lai hoặc None."""

    @abstractmethod
    def add_credit(self, receipt_id, amount):
        """Ghi dư có cho biên lai."""

    @abstractmethod
    def use_credit(self, credit_id, kind, amount, stamp, target_charge=None, voucher_id=None):
        """Ghi một lần cấn trừ hoặc hoàn dư có."""


class DebtReminder:
    """Nhắc nợ (F1.6.5): chỉ cho bảng đã phát hành, đã qua hạn nộp và còn nợ. Ngày hạn nộp vẫn là đúng hạn."""

    CHANNELS = ("Điện thoại", "Tin nhắn", "Trực tiếp", "Giấy báo")

    @staticmethod
    def ensure(published, due, debt, stamp):
        rule(published and published <= stamp, "Bảng phải thu chưa phát hành, chưa nhắc nợ.")
        rule(due < stamp[:10], "Chưa quá hạn nộp, chưa ghi nhắc nợ.")
        rule(debt > 0, "Bảng phải thu không còn nợ.")


class PaymentAllocator:
    """Phân bổ số tiền vào các khoản theo thứ tự cũ trước, không vượt số còn nợ."""

    @staticmethod
    def allocate(amount, open_charges, only_charge=None):
        plan, remaining = [], amount
        for charge in open_charges:
            if only_charge and charge["id"] != only_charge:
                continue
            value = min(remaining, charge["con_no"])
            if not value:
                break
            plan.append((charge["id"], value))
            remaining -= value
        return plan, remaining

    @staticmethod
    def release(amount, allocations):
        """Rút bớt amount từ các phân bổ mới nhất; báo lỗi nếu không đủ để rút."""
        if amount <= 0:
            return []
        plan, remaining = [], amount
        for row in allocations:
            value = min(remaining, row["so_tien"])
            plan.append((row["phieu"], row["khoan"], value))
            remaining -= value
            if not remaining:
                return plan
        rule(False, "Mức giảm vượt phần có thể điều chỉnh. Kiểm tra cấn trừ và hoàn đã ghi.")


class CreditKeeper:
    """Biên lai còn dư sau phân bổ thì sinh dư có một lần; dư âm là lỗi."""

    @staticmethod
    def ensure(ledger, receipt_id):
        effective = ledger.effective_receipt(receipt_id)
        rule(effective["du_con_lai"] >= 0, "Biên lai không còn đủ tiền khả dụng.")
        if effective["du_con_lai"] and not ledger.credit_for(receipt_id):
            ledger.add_credit(receipt_id, effective["du_con_lai"])


class CreditOffset:
    """Dư có tự trừ vào bảng vừa phát hành: phiếu cũ dùng trước, không vượt số còn nợ của bảng (QT-HP-07)."""

    @staticmethod
    def apply(ledger, child, bill_id, stamp):
        for credit in ledger.open_credits(child):
            plan, _ = PaymentAllocator.allocate(credit["du_con_lai"], ledger.open_charges(child, stamp, bill_id))
            for charge_id, value in plan:
                ledger.use_credit(credit["id"], "Cấn trừ", value, stamp, target_charge=charge_id)


class ReceiptPolicy:
    @staticmethod
    def ensure_reconciled(method, reconciled):
        rule(method != "Chuyển khoản" or reconciled == "Đã đối chiếu", "Cần đối chiếu chuyển khoản trước khi phát hành.")


class AdjustmentVoucher(ABC):
    """Mẫu đa hình: mỗi loại chứng từ tự kiểm tra lúc lập và tự hạch toán lúc duyệt.

    Hợp đồng LSP: validate chỉ báo lỗi, không ghi; post chỉ ghi qua Ledger và
    chỉ được gọi sau khi chứng từ đã chuyển sang Đã duyệt.
    """

    kind = ""
    needs_withdrawal = False
    allows_unpaid_reduction = False
    allows_direction = False

    def validate(self, charge, receipt, direction, unpaid_reduction):
        self.check_links(charge, receipt, direction)
        rule(unpaid_reduction is None or self.allows_unpaid_reduction, "Chỉ nhập khoản giảm chưa thu khi thôi học.")
        rule(direction is None or self.allows_direction,
             "Loại chứng từ này không cần chiều điều chỉnh.")

    @abstractmethod
    def check_links(self, charge, receipt, direction):
        """Khoản gốc, phiếu gốc, chiều điều chỉnh bắt buộc theo loại."""

    def stored_direction(self, direction):
        return None

    def receipt_delta(self, amount, direction):
        return None

    @abstractmethod
    def post(self, ledger, voucher, child, stamp):
        """Hạch toán chứng từ đã duyệt."""


class ChargeAdjustment(AdjustmentVoucher):
    kind = CHARGE_ADJUSTMENT
    allows_direction = True

    def check_links(self, charge, receipt, direction):
        rule(charge and direction and not receipt, "Chọn khoản gốc và chiều điều chỉnh.")

    def stored_direction(self, direction):
        return direction

    def post(self, ledger, voucher, child, stamp):
        rule(voucher["chieu_dieu_chinh"], "Chứng từ thiếu chiều điều chỉnh.")
        adjusted = ledger.effective_charge(voucher["khoanGoc"])
        rule(adjusted["phai_thu"] >= 0, "Mức giảm vượt số phải thu của khoản.")
        rows = ledger.allocations(charge=voucher["khoanGoc"])
        for receipt_id, charge_id, value in PaymentAllocator.release(-adjusted["con_no"], rows):
            ledger.post(voucher["id"], receipt_id, charge_id, -value)
            CreditKeeper.ensure(ledger, receipt_id)


class ReceiptCorrection(AdjustmentVoucher):
    kind = RECEIPT_CORRECTION
    allows_direction = True

    def check_links(self, charge, receipt, direction):
        rule(receipt and direction, "Chọn phiếu gốc và chiều sửa số tiền thu.")

    def receipt_delta(self, amount, direction):
        return amount * (1 if direction == INCREASE else -1)

    def post(self, ledger, voucher, child, stamp):
        delta, receipt = voucher["chenh_lech_thu"], voucher["phieuGoc"]
        rule(delta, "Chứng từ thiếu chênh lệch cần sửa.")
        effective = ledger.effective_receipt(receipt)
        rule(effective["so_thu"] > 0, "Số tiền thu sau sửa phải lớn hơn 0.")
        if delta < 0:
            for receipt_id, charge_id, value in PaymentAllocator.release(-effective["du_con_lai"],
                                                                         ledger.allocations(receipt=receipt)):
                ledger.post(voucher["id"], receipt_id, charge_id, -value)
        else:
            plan, _ = PaymentAllocator.allocate(delta, ledger.open_charges(child, stamp), voucher["khoanGoc"])
            for charge_id, value in plan:
                ledger.post(voucher["id"], receipt, charge_id, value)
        CreditKeeper.ensure(ledger, receipt)


class CreditRefund(AdjustmentVoucher):
    """Hoàn khi phụ huynh đề nghị hoặc trẻ thôi học (QT-HP-07); căn cứ là lý do ghi trên chứng từ."""

    kind = CREDIT_REFUND

    def check_links(self, charge, receipt, direction):
        rule(receipt and not charge, "Hoàn dư chỉ chọn phiếu nguồn.")

    def post(self, ledger, voucher, child, stamp):
        credit = ledger.credit_for(voucher["phieuGoc"])
        rule(credit, "Phiếu nguồn không có dư có.")
        ledger.use_credit(credit, "Hoàn", voucher["so_tien"], stamp, voucher_id=voucher["id"])


class WithdrawalRefund(AdjustmentVoucher):
    kind = WITHDRAWAL_REFUND
    needs_withdrawal = True
    allows_unpaid_reduction = True

    def check_links(self, charge, receipt, direction):
        rule(receipt and charge, "Hoàn chênh lệch cần khoản và phiếu gốc.")

    def post(self, ledger, voucher, child, stamp):
        ledger.post(voucher["id"], voucher["phieuGoc"], voucher["khoanGoc"], -voucher["so_tien"])
        rule(ledger.effective_charge(voucher["khoanGoc"])["con_no"] >= 0, "Mức giảm chưa thu vượt công nợ của khoản.")
        CreditKeeper.ensure(ledger, voucher["phieuGoc"])


class VoucherFactory:
    """Mẫu Factory: chọn lớp chứng từ theo loại. Thêm loại mới chỉ cần đăng ký lớp con."""

    _types = {}

    @classmethod
    def register(cls, voucher_type):
        cls._types[voucher_type.kind] = voucher_type
        return voucher_type

    @classmethod
    def kinds(cls):
        return tuple(cls._types)

    @classmethod
    def create(cls, kind):
        voucher_type = cls._types.get(kind)
        rule(voucher_type, "Loại chứng từ không hợp lệ.")
        return voucher_type()


for _type in (ChargeAdjustment, ReceiptCorrection, CreditRefund, WithdrawalRefund):
    VoucherFactory.register(_type)
