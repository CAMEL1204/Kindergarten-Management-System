"""NV06 - Dịch vụ thu tiền, cấn trừ dư có và chứng từ điều chỉnh (MH-13)."""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import APPROVED, BGH, CHILD, DECISION, PENDING, REASON, REJECTED, action, id_field
from ...shared.errors import rule
from ...shared.events import SourceDataChanged
from ..domain.payments import (DECREASE, INCREASE, CreditKeeper, DebtReminder, PaymentAllocator, ReceiptPolicy, VoucherFactory)


class VoucherApproval(ApprovalWorkflow):
    """Duyệt chứng từ: kiểm tra khoản, phiếu đã phát hành; sau khi duyệt mới hạch toán."""

    stale_message = "Chứng từ đã có quyết định hoặc chưa trình duyệt."

    def __init__(self, payments, enrollment):
        self.payments, self.enrollment = payments, enrollment

    def load(self, record_id):
        return self.payments.voucher(record_id)

    def creators(self, record):
        return (record["nguoi_lap"],)

    def before_approve(self, actor, voucher):
        if voucher["khoanGoc"]:
            charge = self.payments.charge(voucher["khoanGoc"])
            bill = self.payments.bill(charge["bang"])
            rule(bill["trang_thai"] == APPROVED and bill["luc_phat_hanh"] and bill["luc_phat_hanh"] <= actor.stamp
                 and charge["loai"] != "Miễn giảm", "Chỉ điều chỉnh khoản đã phát hành.")
        if voucher["phieuGoc"]:
            source = self.payments.receipt(voucher["phieuGoc"])
            rule(source["trang_thai"] == "Đã phát hành" and source["ngay_thu"] <= actor.day,
                 "Phiếu nguồn chưa phát hành tại ngày hạch toán.")
        if VoucherFactory.create(voucher["loai"]).needs_withdrawal:
            rule(self.enrollment.has_withdrawal(voucher["tre"], actor.day), "Chưa có quyết định thôi học hiệu lực.")

    def save(self, actor, voucher, status, reason):
        if status == REJECTED:
            self.payments.update_voucher(voucher["id"], trang_thai=status, nguoi_duyet=actor.id, ly_do_tu_choi=reason)
        else:
            self.payments.update_voucher(voucher["id"], trang_thai=status, nguoi_duyet=actor.id, ngay_hach_toan=actor.day)

    def after_decision(self, actor, voucher, approved):
        if approved:
            VoucherFactory.create(voucher["loai"]).post(self.payments, voucher, voucher["tre"], actor.stamp)


class PaymentService:
    def __init__(self, payments, enrollment, events):
        self.payments, self.events = payments, events
        self.approval = VoucherApproval(payments, enrollment)

    def receive(self, actor, data):
        actor.require_role({"kt"})
        ReceiptPolicy.ensure_reconciled(data["phuong_thuc"], data.get("doi_chieu"))
        receipt = self.payments.add_receipt(tre=data["tre"], so_bien_lai=data["so_bien_lai"], ngay_thu=actor.day,
                                            so_tien=data["so_tien"], phuong_thuc=data["phuong_thuc"],
                                            nguoi_thu=actor.id, trang_thai="Đã phát hành")
        plan, remaining = PaymentAllocator.allocate(data["so_tien"], self.payments.open_charges(data["tre"], actor.stamp))
        for charge_id, value in plan:
            self.payments.allocate(receipt, charge_id, value, actor.stamp)
        CreditKeeper.ensure(self.payments, receipt)
        self.events.publish(SourceDataChanged("D7", "Thu tiền"))
        return {"id": receipt, "du_co": remaining}

    def use_credit(self, actor, data):
        actor.require_role({"kt"})
        key = self.payments.use_credit(data["soDu"], "Cấn trừ", data["so_tien"], actor.stamp,
                                       target_charge=data["khoanDich"])
        self.events.publish(SourceDataChanged("D7", "Cấn trừ dư có"))
        return {"id": key}

    def remind(self, actor, data):
        """Ghi một lần nhắc nợ kèm số còn nợ lúc nhắc. Không đổi công nợ nên không phát sự kiện nguồn (F1.6.5)."""
        actor.require_role({"kt"})
        bill = self.payments.bill_debt(data["bang"])
        DebtReminder.ensure(bill["luc_phat_hanh"], bill["han_nop"], bill["con_no"], actor.stamp)
        return {"id": self.payments.add_reminder(bang=data["bang"], kenh=data["kenh"], noi_dung=data["noi_dung"],
                                                 so_con_no=bill["con_no"], nguoi_nhac=actor.id, luc_nhac=actor.stamp)}

    def submit_voucher(self, actor, data):
        actor.require_role({"kt"})
        voucher = VoucherFactory.create(data["loai"])
        direction = data.get("chieu_dieu_chinh")
        voucher.validate(data.get("khoanGoc"), data.get("phieuGoc"), direction, data.get("giam_chua_thu"))
        key = self.payments.add_voucher(
            tre=data["tre"], khoanGoc=data.get("khoanGoc"), phieuGoc=data.get("phieuGoc"), loai=voucher.kind,
            so_tien=data["so_tien"], ly_do=data["ly_do"], nguoi_lap=actor.id, trang_thai=PENDING,
            chieu_dieu_chinh=voucher.stored_direction(direction),
            chenh_lech_thu=voucher.receipt_delta(data["so_tien"], direction), giam_chua_thu=data.get("giam_chua_thu"))
        return {"id": key}

    def decide_voucher(self, actor, data):
        actor.require_role(BGH.split())
        result = self.approval.decide(actor, data["id"], data["quyet_dinh"], data.get("ly_do"))
        self.events.publish(SourceDataChanged("D7", "Duyệt chứng từ"))
        return result


ACTIONS = [
    action("13", "receipt", "Ghi thu và phát hành biên lai", "kt", "payments.receive", CHILD,
           ("so_bien_lai", "Số biên lai"), ("so_tien", "Số tiền", "number"),
           ("phuong_thuc", "Phương thức", ("Tiền mặt", "Chuyển khoản")),
           ("doi_chieu?", "Đối chiếu chuyển khoản", ("Đã đối chiếu",))),
    action("13", "credit", "Cấn trừ dư kỳ sau", "kt", "payments.use_credit", ("soDu", "ID dư có", "number"),
           ("khoanDich", "ID khoản đích", "number"), ("so_tien", "Số tiền", "number")),
    action("13", "debt_reminder", "Ghi lần nhắc nợ", "kt", "payments.remind", ("bang", "Bảng phải thu quá hạn", "number"),
           ("kenh", "Kênh nhắc", DebtReminder.CHANNELS), ("noi_dung", "Nội dung nhắc")),
    action("13", "voucher", "Trình chứng từ điều chỉnh hoặc hoàn", "kt", "payments.submit_voucher", CHILD,
           ("loai", "Loại", VoucherFactory.kinds()), ("khoanGoc?", "ID khoản gốc", "number"),
           ("phieuGoc?", "ID phiếu gốc", "number"), ("chieu_dieu_chinh?", "Chiều tăng hoặc giảm", (INCREASE, DECREASE)),
           ("so_tien", "Số tiền", "number"), ("giam_chua_thu?", "Khoản giảm chưa thu khi thôi học", "count"), REASON),
    action("13", "voucher_decide", "Quyết định và hạch toán chứng từ", BGH, "payments.decide_voucher",
           id_field("ID chứng từ"), DECISION, ("ly_do?", "Lý do từ chối")),
]
