"""NV06 - Dịch vụ bảng phải thu và đối soát tiền ăn (MH-12).

Đọc ngày đi học, chuyên cần đã khóa, biểu phí và miễn giảm của TV1 qua hợp đồng.
"""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import BGH, CHILD, DECISION, DRAFT, END_REQUIRED, PENDING, START, action, id_field
from ...shared.dates import next_day
from ...shared.errors import NotFound, StaleState, rule
from ...shared.events import SourceDataChanged
from ...shared.statuses import AttendanceResult
from ..domain.billing import (MEAL_ESTIMATE, MEAL_SETTLEMENT, WAIVER, BillLifecycle, BillPlan, MealReconciliation,
                              WaiverCalculator)
from ..domain.payments import CreditOffset


class BillApproval(ApprovalWorkflow):
    """Duyệt bảng phải thu: trả lại về Nháp kèm ý kiến (UC-06 bước 10)."""

    reason_message = "Cần ý kiến khi trả lại bảng thu."

    def __init__(self, billing):
        self.billing = billing

    def load(self, record_id):
        return self.billing.bill(record_id)

    def creators(self, record):
        return record["nguoi_lap"], record["nguoi_trinh"]

    def rejected_status(self):
        return DRAFT

    def save(self, actor, record, status, reason):
        self.billing.update_bill(record["id"], trang_thai=status, y_kien=reason)


class BillingService:
    def __init__(self, billing, enrollment, attendance, catalog, ledger, events):
        self.billing, self.enrollment, self.attendance, self.catalog = billing, enrollment, attendance, catalog
        self.ledger, self.events = ledger, events
        self.approval = BillApproval(billing)

    def save_period(self, actor, data):
        actor.require_role({"kt"})
        values = dict(data)
        period_id = values.pop("id", 0)
        rule(values["tu_ngay"] <= values["den_ngay"], "Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        values["den_ngay"] = next_day(values["den_ngay"])
        if period_id:
            current = self.billing.period(period_id)
            rule(current["dang_mo"], "Kỳ thu đã đóng.")
            if self.billing.period_used(period_id):
                rule(all(current[key] == values[key] for key in ("ma", "tu_ngay", "den_ngay")),
                     "Kỳ đã có nghiệp vụ, chỉ được sửa hạn nộp.")
        rule(not self.billing.period_overlap(values["tu_ngay"], values["den_ngay"], period_id),
             "Khoảng ngày trùng với kỳ thu khác.")
        saved = self.billing.save_period(period_id, **values)
        self.events.publish(SourceDataChanged("D7", "Lưu kỳ thu"))
        return {"id": saved}

    def close_period(self, actor, data):
        actor.require_role({"kt"})
        period_id = data["id"]
        rule(self.billing.period(period_id)["dang_mo"], "Kỳ thu đã đóng.")
        rule(not self.billing.has_unfinished_bills(period_id),
             "Kỳ thu còn bảng nháp hoặc chờ duyệt. Hãy xử lý các bảng trước khi đóng kỳ.")
        return {"id": self.billing.save_period(period_id, dang_mo=0)}

    def create(self, actor, data):
        actor.require_role({"kt"})
        child = data["tre"]
        if not self.enrollment.child_exists(child):
            raise NotFound("Không tìm thấy bản ghi.")
        period = self.billing.period(data["ky"])
        rule(dict(period).get("dang_mo", 1), "Kỳ thu đã đóng, hãy chọn kỳ khác.")
        days = self.enrollment.school_days(child, period["tu_ngay"], period["den_ngay"])
        BillPlan.ensure_school_days(days)
        tuition = self.catalog.fee("HP", period["tu_ngay"])
        meal = self.catalog.fee("TA", period["tu_ngay"])
        period_days = self.enrollment.period_days(period["tu_ngay"], period["den_ngay"])
        lines = BillPlan.lines(days, period_days, tuition[1], meal[1])
        key = self.billing.add_bill(child, period["id"], actor.id)
        for line, (fee_id, _) in zip(lines, (tuition, meal)):
            charge = self.billing.add_charge(bang=key, kyGoc=period["id"], bieuPhi=fee_id, loai=line.kind,
                                             so_luong=line.quantity, don_gia=line.unit_price, so_tien=line.amount)
            waivers = self.catalog.approved_waivers(child, line.kind, period["ma"])
            for waiver_id, value in WaiverCalculator.apply(line.amount, waivers):
                self.billing.add_charge(bang=key, kyGoc=period["id"], mienGiam=waiver_id, khoanApDung=charge,
                                        loai=WAIVER, so_luong=1, don_gia=value, so_tien=-value)
        return {"id": key}

    def reconcile(self, actor, data):
        actor.require_role({"kt"})
        bill = self.billing.bill(data["id"])
        prior = self.billing.period(data["kyGoc"])
        period = self.billing.period(bill["ky"])
        child = bill["tre"]
        days = self.enrollment.school_days(child, prior["tu_ngay"], prior["den_ngay"])
        MealReconciliation.ensure_target(bill, prior, period, self.billing.first_draft_after(child, prior["den_ngay"]),
                                         days)
        _, unit = self.catalog.fee("TA", prior["tu_ngay"])
        records = [record for day, group in days.items()
                   if (record := self.attendance.settled_record(child, day, group)) is not None]
        estimate = self.billing.meal_estimate(child, prior["id"])
        waivers = self.billing.meal_waivers(child, prior["id"])
        if not estimate and not waivers:  # Kỳ gốc chưa tạm thu: dùng miễn giảm đã duyệt của chính kỳ đó.
            waivers = self.catalog.approved_waivers(child, MEAL_ESTIMATE, prior["ma"])
        result = MealReconciliation(len(days), records, unit, estimate, waivers,
                                    self.billing.settled_amount(child, prior["id"]))
        key = self.billing.add_reconciliation(
            tre=child, kyGoc=prior["id"], ngay_du_kien=len(days), tien_tam_thu=result.estimate,
            ngay_co_mat=result.present_days, tien_quyet_toan=result.total,
            lan_tinh=self.billing.next_reconciliation_round(child, prior["id"]), trang_thai=result.status,
            ly_do=result.note)
        for record in records:
            self.billing.add_basis(doiSoat=key, chuyenCan=record["id"], phien_nguon=record["phien_ghi"],
                                   gia_tri=int(record["ket_qua"] == AttendanceResult.PRESENT), don_gia=unit)
        if result.settlement is not None:
            self.billing.add_charge(bang=bill["id"], kyGoc=prior["id"], doiSoat=key, loai=MEAL_SETTLEMENT, so_luong=1,
                                    don_gia=abs(result.settlement), so_tien=result.settlement)
        return {"id": key}

    def submit(self, actor, data):
        actor.require_role({"kt"})
        bill = self.billing.bill(data["id"])
        if bill["trang_thai"] != DRAFT:
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        self.billing.update_bill(bill["id"], trang_thai=PENDING, nguoi_trinh=actor.id)
        return {"id": bill["id"]}

    def decide(self, actor, data):
        actor.require_role(BGH.split())
        return self.approval.decide(actor, data["id"], data["quyet_dinh"], data.get("y_kien"))

    def publish(self, actor, data):
        actor.require_role({"kt"})
        bill = self.billing.bill(data["id"])
        BillLifecycle.ensure_publishable(bill)
        self.billing.update_bill(bill["id"], luc_phat_hanh=actor.stamp)
        CreditOffset.apply(self.ledger, bill["tre"], bill["id"], actor.stamp)
        self.events.publish(SourceDataChanged("D7", "Phát hành bảng phải thu"))
        return {"id": bill["id"]}


PERIOD_FIELDS = (("ma", "Mã kỳ", "month"), START, END_REQUIRED, ("han_nop", "Hạn nộp", "date"))

ACTIONS = [
    action("12", "period_add", "Tạo kỳ thu", "kt", "billing.save_period", *PERIOD_FIELDS),
    action("12", "period_edit", "Cập nhật kỳ thu", "kt", "billing.save_period", id_field("ID kỳ thu"), *PERIOD_FIELDS),
    action("12", "period_close", "Đóng kỳ thu", "kt", "billing.close_period", id_field("ID kỳ thu")),
    action("12", "bill", "Lập bảng phải thu", "kt", "billing.create", CHILD, ("ky", "ID kỳ thu", "number")),
    action("12", "reconcile", "Đối soát tiền ăn vào bảng nháp", "kt", "billing.reconcile", id_field("ID bảng kỳ xử lý"),
           ("kyGoc", "ID kỳ gốc", "number")),
    action("12", "bill_submit", "Trình bảng phải thu", "kt", "billing.submit", id_field("ID bảng phải thu")),
    action("12", "bill_decide", "Duyệt hoặc trả lại bảng thu", BGH, "billing.decide", id_field("ID bảng phải thu"),
           DECISION, ("y_kien?", "Ý kiến khi trả lại")),
    action("12", "bill_publish", "Phát hành bảng phải thu", "kt", "billing.publish", id_field("ID bảng phải thu")),
]
