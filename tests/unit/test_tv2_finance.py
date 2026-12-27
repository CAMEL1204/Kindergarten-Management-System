"""TV2 - Unit test NV06: miễn giảm, đối soát tiền ăn, phân bổ thu, dư có, chứng từ đa hình."""
import unittest
from unittest.mock import Mock, create_autospec

from tests.unit.fakes import make_actor
from src.shared.contracts import AttendanceQuery, CatalogQuery, EnrollmentQuery
from src.shared.errors import BusinessRuleViolation, NotFound
from src.shared.events import EventBus, SourceDataChanged
from src.tv2.domain.billing import BillPlan, MealReconciliation, WaiverCalculator
from src.tv2.domain.payments import (AdjustmentVoucher, CreditKeeper, CreditOffset, DebtReminder, Ledger, PaymentAllocator,
                                     ReceiptPolicy, VoucherFactory)
from src.tv2.services.billing import BillingService

FEE = 3_700_000


def waiver(id_, amount=None, percent=None):
    return {"id": id_, "muc_tien": amount, "ty_le": percent}


class WaiverRounding(unittest.TestCase):
    def test_percent_rounds_half_up(self):
        self.assertEqual(WaiverCalculator.discount(5, None, 50), 3)      # 2,5 -> 3
        self.assertEqual(WaiverCalculator.discount(5, None, 10), 1)      # 0,5 -> 1
        self.assertEqual(WaiverCalculator.discount(4, None, 10), 0)      # 0,4 -> 0
        self.assertEqual(WaiverCalculator.discount(FEE, None, 100), FEE)
        self.assertEqual(WaiverCalculator.discount(FEE, 300_000, None), 300_000)

    def test_total_discount_capped_at_base_and_zero_lines_skipped(self):
        self.assertEqual(WaiverCalculator.apply(FEE, [waiver(1, percent=50), waiver(2, percent=60)]),
                         [(1, 1_850_000), (2, 1_850_000)])
        self.assertEqual(WaiverCalculator.apply(FEE, [waiver(1, amount=5_000_000)]), [(1, FEE)])
        self.assertEqual(WaiverCalculator.apply(4, [waiver(1, percent=10)]), [])
        self.assertEqual(WaiverCalculator.apply(FEE, []), [])


class Reminder(unittest.TestCase):
    """F1.6.5: ngày hạn nộp vẫn đúng hạn, từ ngày kế tiếp mới nhắc; còn nợ 1 đồng vẫn nhắc."""

    def test_due_day_debt_and_publication_boundaries(self):
        published, due = "2026-10-01 08:00", "2026-10-10"
        DebtReminder.ensure(published, due, 1, "2026-10-11 00:00")
        DebtReminder.ensure("2026-10-11 00:00", due, 1, "2026-10-11 00:00")
        for values in ((published, due, 1, "2026-10-10 23:59"), (published, due, 0, "2026-10-11 00:00"),
                       (None, due, 1, "2026-10-11 00:00"), ("2026-10-11 00:01", due, 1, "2026-10-11 00:00")):
            with self.subTest(values=values), self.assertRaises(BusinessRuleViolation):
                DebtReminder.ensure(*values)


class BillAndReconciliation(unittest.TestCase):
    def test_bill_lines(self):
        lines = BillPlan.lines({"2026-10-01": 1, "2026-10-02": 1}, 2, FEE, 30_000)
        self.assertEqual([(l.kind, l.quantity, l.amount) for l in lines],
                         [("Học phí", 1, FEE), ("Tạm thu tiền ăn", 2, 60_000)])
        with self.assertRaises(BusinessRuleViolation):
            BillPlan.lines({}, 22, FEE, 30_000)

    def test_tuition_is_prorated_when_child_attends_part_of_period(self):
        """QT-HP-06: ví dụ trong tài liệu và biên làm tròn nghìn đồng."""
        for days, period, price, expected in ((18, 20, 2_500_000, 2_250_000), (18, 20, 300_000, 270_000), (20, 20, FEE, FEE),
                                              (19, 20, 10_000, 10_000), (1, 20, 10_000, 1_000), (1, 21, 10_000, 0)):
            with self.subTest(days=days, period=period, price=price):
                self.assertEqual(BillPlan.tuition(days, period, price).amount, expected)

    def test_reconciliation_pending_and_settlement_sign(self):
        present, absent = {"ket_qua": "Có mặt"}, {"ket_qua": "Vắng có phép"}
        pending = MealReconciliation(3, [present, absent], 30_000, 90_000)
        self.assertEqual((pending.status, pending.settlement), ("Treo", None))
        refund = MealReconciliation(2, [present, absent], 30_000, 60_000)
        self.assertEqual((refund.status, refund.total, refund.settlement), ("Đã đối soát", 30_000, -30_000))
        exact = MealReconciliation(2, [present, present], 30_000, 60_000)
        self.assertIsNone(exact.settlement)
        extra = MealReconciliation(1, [present], 30_000, 0)
        self.assertEqual(extra.settlement, 30_000)

    def test_second_reconciliation_only_adds_the_remainder(self):
        """QT-HP-05: tạm thu 3 ngày; đã ghi trước đó `settled`, lần này có mặt `days` ngày."""
        present, absent = {"ket_qua": "Có mặt"}, {"ket_qua": "Vắng có phép"}
        for days, settled, remaining in ((1, -60_000, None), (2, -60_000, 30_000), (3, -60_000, 60_000),
                                         (0, -60_000, -30_000), (3, 0, None), (1, 0, -60_000)):
            records = [present] * days + [absent] * (3 - days)
            with self.subTest(days=days, settled=settled):
                self.assertEqual(MealReconciliation(3, records, 30_000, 90_000, settled=settled).settlement, remaining)
        self.assertIsNone(MealReconciliation(4, [present] * 3, 30_000, 90_000, settled=-60_000).settlement)

    def test_reconciliation_target_rules(self):
        bill, prior, period = {"id": 7, "trang_thai": "Nháp"}, {"den_ngay": "2026-11-01"}, {"tu_ngay": "2026-11-01"}
        MealReconciliation.ensure_target(bill, prior, period, 7, {"2026-10-01": 1})
        cases = [(dict(bill, trang_thai="Đã duyệt"), prior, 7, {"d": 1}),
                 (bill, {"den_ngay": "2026-11-02"}, 7, {"d": 1}),
                 (bill, prior, 8, {"d": 1}),
                 (bill, prior, 7, {})]
        for b, p, first, days in cases:
            with self.subTest(first=first, days=days), self.assertRaises(BusinessRuleViolation):
                MealReconciliation.ensure_target(b, p, period, first, days)


class BillingServiceMockedContracts(unittest.TestCase):
    """Mock chéo các hợp đồng TV1: ngày đi học, biểu phí, miễn giảm, chuyên cần đã khóa."""

    def setUp(self):
        self.repo = Mock()
        self.repo.period.return_value = {"id": 1, "ma": "2026-10", "tu_ngay": "2026-10-01", "den_ngay": "2026-11-01"}
        self.repo.add_bill.return_value = 50
        self.repo.add_charge.side_effect = [101, 102, 103, 104]
        self.enrollment = create_autospec(EnrollmentQuery, instance=True)
        self.enrollment.child_exists.return_value = True
        self.enrollment.school_days.return_value = {"2026-10-01": 1, "2026-10-02": 1, "2026-10-05": 1}
        self.enrollment.period_days.return_value = 3
        self.catalog = create_autospec(CatalogQuery, instance=True)
        self.catalog.fee.side_effect = lambda code, day: {"HP": (11, FEE), "TA": (12, 30_000)}[code]
        self.catalog.approved_waivers.side_effect = lambda child, kind, period: (
            [waiver(3, percent=50)] if kind == "Học phí" else [])
        self.events, self.changes = EventBus(), []
        self.events.subscribe(SourceDataChanged, self.changes.append)
        self.service = BillingService(self.repo, self.enrollment, create_autospec(AttendanceQuery, instance=True),
                                      self.catalog, create_autospec(Ledger, instance=True, open_credits=Mock(return_value=[])),
                                      self.events)

    def test_bill_writes_charges_and_waiver_against_tuition(self):
        self.assertEqual(self.service.create(make_actor("kt"), {"tre": 1, "ky": 1}), {"id": 50})
        amounts = [call.kwargs["so_tien"] for call in self.repo.add_charge.call_args_list]
        self.assertEqual(amounts, [FEE, -1_850_000, 90_000])
        self.assertEqual(self.repo.add_charge.call_args_list[1].kwargs["khoanApDung"], 101)

    def test_unknown_child_and_no_school_days(self):
        self.enrollment.child_exists.return_value = False
        with self.assertRaises(NotFound):
            self.service.create(make_actor("kt"), {"tre": 999, "ky": 1})
        self.enrollment.child_exists.return_value = True
        self.enrollment.school_days.return_value = {}
        with self.assertRaises(BusinessRuleViolation):
            self.service.create(make_actor("kt"), {"tre": 1, "ky": 1})
        self.repo.add_bill.assert_not_called()

    def test_publishing_tells_the_reports_that_debt_changed(self):
        """Bảng vừa phát hành là nợ mới của kỳ, báo cáo công nợ đã duyệt phải được xét lại (QT-BC-04)."""
        self.repo.bill.return_value = {"id": 50, "tre": 1, "trang_thai": "Đã duyệt", "luc_phat_hanh": None}
        self.service.publish(make_actor("kt"), {"id": 50})
        self.assertEqual([event.store for event in self.changes], ["D7"])
        self.repo.bill.return_value = {"id": 51, "tre": 1, "trang_thai": "Chờ duyệt", "luc_phat_hanh": None}
        with self.assertRaises(BusinessRuleViolation):
            self.service.publish(make_actor("kt"), {"id": 51})
        self.assertEqual(len(self.changes), 1)


class Allocation(unittest.TestCase):
    CHARGES = [{"id": 1, "con_no": 100}, {"id": 2, "con_no": 50}]

    def test_allocate_oldest_first_with_remainder(self):
        self.assertEqual(PaymentAllocator.allocate(120, self.CHARGES), ([(1, 100), (2, 20)], 0))
        self.assertEqual(PaymentAllocator.allocate(150, self.CHARGES), ([(1, 100), (2, 50)], 0))
        self.assertEqual(PaymentAllocator.allocate(151, self.CHARGES), ([(1, 100), (2, 50)], 1))
        self.assertEqual(PaymentAllocator.allocate(10, []), ([], 10))
        self.assertEqual(PaymentAllocator.allocate(30, self.CHARGES, only_charge=2), ([(2, 30)], 0))

    def test_release_newest_first_or_fail(self):
        rows = [{"phieu": 9, "khoan": 2, "so_tien": 40}, {"phieu": 8, "khoan": 1, "so_tien": 60}]
        self.assertEqual(PaymentAllocator.release(0, rows), [])
        self.assertEqual(PaymentAllocator.release(-5, rows), [])
        self.assertEqual(PaymentAllocator.release(40, rows), [(9, 2, 40)])
        self.assertEqual(PaymentAllocator.release(100, rows), [(9, 2, 40), (8, 1, 60)])
        with self.assertRaises(BusinessRuleViolation):
            PaymentAllocator.release(101, rows)

    def test_transfer_needs_reconciliation(self):
        ReceiptPolicy.ensure_reconciled("Tiền mặt", None)
        ReceiptPolicy.ensure_reconciled("Chuyển khoản", "Đã đối chiếu")
        with self.assertRaises(BusinessRuleViolation):
            ReceiptPolicy.ensure_reconciled("Chuyển khoản", None)


class CreditOffsetOnPublish(unittest.TestCase):
    def test_oldest_credit_first_within_the_published_bill(self):
        debts = {7: 100, 8: 50}
        ledger = create_autospec(Ledger, instance=True)
        ledger.open_credits.return_value = [{"id": 1, "du_con_lai": 120}, {"id": 2, "du_con_lai": 40}]
        ledger.open_charges.side_effect = lambda child, stamp, bill: [
            {"id": key, "con_no": value} for key, value in debts.items() if value]

        def spend(credit, kind, amount, stamp, target_charge):
            debts[target_charge] -= amount
        ledger.use_credit.side_effect = spend
        CreditOffset.apply(ledger, 3, 50, "2026-11-02 08:00")
        used = [(c.args[0], c.kwargs["target_charge"], c.args[2]) for c in ledger.use_credit.call_args_list]
        self.assertEqual(used, [(1, 7, 100), (1, 8, 20), (2, 8, 30)])
        ledger.open_charges.assert_called_with(3, "2026-11-02 08:00", 50)


class CreditBalance(unittest.TestCase):
    def test_credit_created_once_and_negative_rejected(self):
        ledger = create_autospec(Ledger, instance=True)
        ledger.effective_receipt.return_value = {"du_con_lai": 300_000}
        ledger.credit_for.return_value = None
        CreditKeeper.ensure(ledger, 5)
        ledger.add_credit.assert_called_once_with(5, 300_000)
        ledger.credit_for.return_value = 1
        CreditKeeper.ensure(ledger, 5)
        self.assertEqual(ledger.add_credit.call_count, 1)
        ledger.effective_receipt.return_value = {"du_con_lai": 0}
        CreditKeeper.ensure(ledger, 6)
        self.assertEqual(ledger.add_credit.call_count, 1)
        ledger.effective_receipt.return_value = {"du_con_lai": -1}
        with self.assertRaises(BusinessRuleViolation):
            CreditKeeper.ensure(ledger, 7)


class VoucherPolymorphism(unittest.TestCase):
    def test_factory_returns_subclasses_of_one_contract(self):
        for kind in VoucherFactory.kinds():
            voucher = VoucherFactory.create(kind)
            self.assertIsInstance(voucher, AdjustmentVoucher)
            self.assertEqual(voucher.kind, kind)
        with self.assertRaises(BusinessRuleViolation):
            VoucherFactory.create("Xóa nợ")

    def test_link_rules_per_kind(self):
        valid = {"Điều chỉnh khoản": (1, None, "Tăng"), "Sửa biên lai": (None, 1, "Giảm"),
                 "Hoàn số dư có": (None, 1, None), "Hoàn chênh lệch thôi học": (1, 1, None)}
        invalid = {"Điều chỉnh khoản": [(1, 1, "Tăng"), (1, None, None)], "Sửa biên lai": [(None, 1, None)],
                   "Hoàn số dư có": [(1, 1, None), (None, 1, "Tăng")], "Hoàn chênh lệch thôi học": [(None, 1, None)]}
        for kind, links in valid.items():
            VoucherFactory.create(kind).validate(*links, None)
        for kind, cases in invalid.items():
            for links in cases:
                with self.subTest(kind=kind, links=links), self.assertRaises(BusinessRuleViolation):
                    VoucherFactory.create(kind).validate(*links, None)
        with self.assertRaises(BusinessRuleViolation):
            VoucherFactory.create("Điều chỉnh khoản").validate(1, None, "Tăng", 0)
        VoucherFactory.create("Hoàn chênh lệch thôi học").validate(1, 1, None, 0)

    def test_corrected_receipt_must_stay_above_zero(self):
        voucher = {"id": 9, "chenh_lech_thu": -500_000, "phieuGoc": 3, "khoanGoc": None}
        for left, accepted in ((1, True), (0, False), (-1, False)):
            ledger = create_autospec(Ledger, instance=True)
            ledger.effective_receipt.return_value = {"so_thu": left, "du_con_lai": 0}
            ledger.allocations.return_value = []
            with self.subTest(so_thu=left):
                if accepted:
                    VoucherFactory.create("Sửa biên lai").post(ledger, voucher, 1, "2026-10-20 09:00")
                else:
                    with self.assertRaises(BusinessRuleViolation):
                        VoucherFactory.create("Sửa biên lai").post(ledger, voucher, 1, "2026-10-20 09:00")
                    ledger.post.assert_not_called()

    def test_stored_values_per_kind(self):
        self.assertEqual(VoucherFactory.create("Sửa biên lai").receipt_delta(100, "Giảm"), -100)
        self.assertEqual(VoucherFactory.create("Sửa biên lai").receipt_delta(100, "Tăng"), 100)
        self.assertIsNone(VoucherFactory.create("Điều chỉnh khoản").receipt_delta(100, "Tăng"))
        self.assertEqual(VoucherFactory.create("Điều chỉnh khoản").stored_direction("Giảm"), "Giảm")
        self.assertIsNone(VoucherFactory.create("Sửa biên lai").stored_direction("Giảm"))

    def test_withdrawal_post_through_ledger_contract(self):
        ledger = create_autospec(Ledger, instance=True)
        ledger.effective_charge.return_value = {"con_no": 0}
        ledger.effective_receipt.return_value = {"du_con_lai": 125_000}
        ledger.credit_for.return_value = None
        voucher = {"id": 4, "phieuGoc": 2, "khoanGoc": 2, "so_tien": 125_000}
        VoucherFactory.create("Hoàn chênh lệch thôi học").post(ledger, voucher, 2, "2026-11-02 16:15")
        ledger.post.assert_called_once_with(4, 2, 2, -125_000)
        ledger.effective_charge.return_value = {"con_no": -1}
        with self.assertRaises(BusinessRuleViolation):
            VoucherFactory.create("Hoàn chênh lệch thôi học").post(ledger, voucher, 2, "2026-11-02 16:15")


if __name__ == "__main__":
    unittest.main()
