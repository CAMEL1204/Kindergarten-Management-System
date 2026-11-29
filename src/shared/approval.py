"""Mẫu Template Method: khung chung cho mọi quyết định duyệt hoặc từ chối.

Thứ tự cố định: nạp bản ghi -> kiểm tra phạm vi -> cấm tự duyệt -> từ chối phải
có lý do -> bản ghi còn chờ duyệt -> kiểm tra riêng khi duyệt -> ghi -> việc sau.
Lớp con của TV1 và TV2 chỉ cài các bước móc (hook), không viết lại thứ tự.
"""
from abc import ABC, abstractmethod

from .commands import APPROVED, PENDING, REJECTED
from .errors import allowed, rule


class ApprovalWorkflow(ABC):
    status_field = "trang_thai"
    pending_status = PENDING
    reject_needs_reason = True
    self_approval_message = "Người lập không được tự duyệt."
    reason_message = "Cần lý do từ chối."
    stale_message = "Trạng thái đã đổi. Tải lại danh sách."

    def decide(self, actor, record_id, decision, reason=None):
        record = self.load(record_id)
        self.check_scope(actor, record)
        allowed(actor.id not in self.creators(record), self.self_approval_message)
        approve = decision == APPROVED
        rule(approve or not self.reject_needs_reason or reason, self.reason_message)
        rule(record[self.status_field] == self.pending_status, self.stale_message)
        if approve:
            self.before_approve(actor, record)
        self.save(actor, record, self.approved_status() if approve else self.rejected_status(), reason)
        self.after_decision(actor, record, approve)
        return {"id": record["id"]}

    # ---- bước bắt buộc ----
    @abstractmethod
    def load(self, record_id):
        """Đọc bản ghi cần quyết định (NotFound nếu không có)."""

    @abstractmethod
    def save(self, actor, record, status, reason):
        """Ghi trạng thái mới và người quyết định."""

    # ---- bước móc, mặc định không làm gì ----
    def check_scope(self, actor, record):
        """Kiểm tra phạm vi lớp, ngày hoặc quyền riêng của loại bản ghi."""

    def creators(self, record):
        """Những tài khoản đã lập hoặc xác minh, không được tự duyệt."""
        return ()

    def before_approve(self, actor, record):
        """Điều kiện chỉ áp dụng khi duyệt."""

    def after_decision(self, actor, record, approved):
        """Việc làm thêm sau khi ghi quyết định."""

    def approved_status(self):
        return APPROVED

    def rejected_status(self):
        return REJECTED
