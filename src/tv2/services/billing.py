"""NV06 - Dịch vụ bảng phải thu và đối soát tiền ăn (MH-12).

Đọc ngày đi học, chuyên cần đã khóa, biểu phí và miễn giảm của TV1 qua hợp đồng.
"""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import BGH, CHILD, DECISION, DRAFT, PENDING, action, id_field
from ...shared.errors import NotFound, StaleState
from ..domain.billing import MEAL_SETTLEMENT, WAIVER, BillLifecycle, BillPlan, MealReconciliation, WaiverCalculator


class BillApproval(ApprovalWorkflow):
    """Duyệt bảng phải thu: trả lại về Nháp, không bắt buộc lý do."""

    reject_needs_reason = False

    def __init__(self, billing):
        self.billing = billing

    def load(self, record_id):
        return self.billing.bill(record_id)

    def rejected_status(self):
        return DRAFT

    def save(self, actor, record, status, reason):
        self.billing.update_bill(record["id"], trang_thai=status)


class BillingService:
    def __init__(self, billing, enrollment, attendance, catalog):
        self.billing, self.enrollment, self.attendance, self.catalog = billing, enrollment, attendance, catalog
        self.approval = BillApproval(billing)

    def create(self, actor, data):
        child = data["tre"]
        if not self.enrollment.child_exists(child):
            raise NotFound("Không tìm thấy bản ghi.")
        period = self.billing.period(data["ky"])
        days = self.enrollment.school_days(child, period["tu_ngay"], period["den_ngay"])
        BillPlan.ensure_school_days(days)
        tuition = self.catalog.fee("HP", period["tu_ngay"])
        meal = self.catalog.fee("TA", period["tu_ngay"])
        lines = BillPlan.lines(days, tuition[1], meal[1])
        key = self.billing.add_bill(child, period["id"])
        for line, (fee_id, _) in zip(lines, (tuition, meal)):
            charge = self.billing.add_charge(bang=key, kyGoc=period["id"], bieuPhi=fee_id, loai=line.kind,
                                             so_luong=line.quantity, don_gia=line.unit_price, so_tien=line.amount)
            waivers = self.catalog.approved_waivers(child, line.kind, period["ma"])
            for waiver_id, value in WaiverCalculator.apply(line.amount, waivers):
                self.billing.add_charge(bang=key, kyGoc=period["id"], mienGiam=waiver_id, khoanApDung=charge,
                                        loai=WAIVER, so_luong=1, don_gia=value, so_tien=-value)
        return {"id": key}

    def reconcile(self, actor, data):
        bill = self.billing.bill(data["id"])
        prior = self.billing.period(data["kyGoc"])
        period = self.billing.period(bill["ky"])
        child = bill["tre"]
        days = self.enrollment.school_days(child, prior["tu_ngay"], prior["den_ngay"])
        MealReconciliation.ensure_target(bill, prior, period, self.billing.first_draft_after(child, prior["den_ngay"]),
                                         self.billing.has_settlement(child, prior["id"]), days)
        _, unit = self.catalog.fee("TA", prior["tu_ngay"])
        records = [record for day, group in days.items()
                   if (record := self.attendance.settled_record(child, day, group)) is not None]
        result = MealReconciliation(len(days), records, unit, self.billing.meal_estimate(child, prior["id"]))
        key = self.billing.add_reconciliation(
            tre=child, kyGoc=prior["id"], ngay_du_kien=len(days), tien_tam_thu=result.estimate,
            ngay_co_mat=result.present_days, tien_quyet_toan=result.total,
            lan_tinh=self.billing.next_reconciliation_round(child, prior["id"]), trang_thai=result.status,
            ly_do=result.note)
        for record in records:
            self.billing.add_basis(doiSoat=key, chuyenCan=record["id"], phien_nguon=record["phien_ghi"],
                                   gia_tri=int(record["ket_qua"] == "Có mặt"), don_gia=unit)
        if result.settlement is not None:
            self.billing.add_charge(bang=bill["id"], kyGoc=prior["id"], doiSoat=key, loai=MEAL_SETTLEMENT, so_luong=1,
                                    don_gia=abs(result.settlement), so_tien=result.settlement)
        return {"id": key}

    def submit(self, actor, data):
        bill = self.billing.bill(data["id"])
        if bill["trang_thai"] != DRAFT:
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        self.billing.update_bill(bill["id"], trang_thai=PENDING)
        return {"id": bill["id"]}

    def decide(self, actor, data):
        return self.approval.decide(actor, data["id"], data["quyet_dinh"])

    def publish(self, actor, data):
        bill = self.billing.bill(data["id"])
        BillLifecycle.ensure_publishable(bill)
        self.billing.update_bill(bill["id"], luc_phat_hanh=actor.stamp)
        return {"id": bill["id"]}


ACTIONS = [
    action("12", "bill", "Lập bảng phải thu", "kt", "billing.create", CHILD, ("ky", "ID kỳ thu", "number")),
    action("12", "reconcile", "Đối soát tiền ăn vào bảng nháp", "kt", "billing.reconcile", id_field("ID bảng kỳ xử lý"),
           ("kyGoc", "ID kỳ gốc", "number")),
    action("12", "bill_submit", "Trình bảng phải thu", "kt", "billing.submit", id_field("ID bảng phải thu")),
    action("12", "bill_decide", "Duyệt hoặc trả lại bảng thu", BGH, "billing.decide", id_field("ID bảng phải thu"),
           DECISION),
    action("12", "bill_publish", "Phát hành bảng phải thu", "kt", "billing.publish", id_field("ID bảng phải thu")),
]
