"""NV09 - Dịch vụ báo cáo bộ phận, duyệt và theo dõi nguồn đổi (MH-14).

Chỉ tiêu tính bằng các lớp ReportMetric được tiêm vào (Strategy). Cờ "Cần cập
nhật" được làm mới khi nhận sự kiện SourceDataChanged (Observer) từ TV1, TV2.
"""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import BGH, GV, action, id_field
from ...shared.dates import month_bounds
from ...shared.errors import rule
from ...shared.events import SourceDataChanged
from ..domain.reports import (APPROVED, METRICS, NEEDS_UPDATE, REVISE, SCHOOL_WIDE, SENT, ReportScope,
                              ReportVersioning, SnapshotDiff)


class ReportFreshness:
    """Bên nhận sự kiện: đánh dấu phiên đã duyệt có nguồn đổi là Cần cập nhật."""

    def __init__(self, reports, metrics):
        self.reports, self.metrics = reports, metrics

    def diff(self, snapshot):
        metric = self.metrics.get(snapshot["chi_tieu"])
        if metric is None:
            return None
        start, end = month_bounds(snapshot["ky"])
        scope = None if snapshot["pham_vi"] == SCHOOL_WIDE else snapshot["pham_vi"]
        result = metric.calculate(start, end, scope)
        return SnapshotDiff.compare(result.criterion, snapshot["gia_tri"], result.value,
                                    self.reports.saved_sources(snapshot["id"]), result.sources)

    def refresh(self, event=None):
        for snapshot in self.reports.snapshots():
            if snapshot["trang_thai"] == APPROVED and SnapshotDiff.is_stale(self.diff(snapshot)):
                self.reports.update_version(snapshot["phien"], trang_thai=NEEDS_UPDATE)

    def subscribe(self, events):
        events.subscribe(SourceDataChanged, self.refresh)


class ReportApproval(ApprovalWorkflow):
    """Duyệt hoặc yêu cầu bổ sung; yêu cầu bổ sung phải có nội dung."""

    pending_status = SENT
    stale_message = "Chỉ duyệt phiên đã gửi."
    self_approval_message = "Không được tự duyệt báo cáo."
    reason_message = "Ghi yêu cầu bổ sung."

    def __init__(self, reports, freshness):
        self.reports, self.freshness = reports, freshness

    def load(self, record_id):
        return self.reports.version(record_id)

    def creators(self, record):
        return (record["nguoiLap"],)

    def rejected_status(self):
        return REVISE

    def save(self, actor, record, status, reason):
        self.reports.add_review(phien=record["id"], nguoiDuyet=actor.id, quyet_dinh=status,
                                noi_dung=reason or "Đồng ý", luc_ghi=actor.stamp)
        self.reports.update_version(record["id"], trang_thai=status,
                                    luc_duyet=actor.stamp if status == APPROVED else None)

    def after_decision(self, actor, record, approved):
        self.freshness.refresh()


class ReportService:
    def __init__(self, reports, metrics, enrollment, catalog, freshness):
        self.reports, self.metrics, self.enrollment, self.catalog = reports, metrics, enrollment, catalog
        self.freshness = freshness
        self.approval = ReportApproval(reports, freshness)

    def _check_scope(self, actor, report):
        ReportScope(actor.role, actor.is_teacher).ensure_matches(report)
        if report["pham_vi"] != SCHOOL_WIDE:
            group = self.enrollment.class_by_code(report["pham_vi"])
            rule(group, "Mã lớp báo cáo không tồn tại.")
            if actor.is_teacher:
                actor.require_group(group, month_bounds(report["ky"])[1])

    def save_draft(self, actor, data):
        scope = ReportScope(actor.role, actor.is_teacher)
        draft = {key: value for key, value in data.items() if key != "ghi_chu"}
        draft["bo_phan"] = scope.department
        self._check_scope(actor, draft)
        current = self.reports.report_by_code(draft["ma"])
        if current:
            ReportVersioning.ensure_same_context(current, draft)
            report_id = current["id"]
        else:
            report_id = self.reports.add_report(**draft)
        last = self.reports.last_version(report_id)
        if ReportVersioning.next_step(last, actor.id) == "edit":
            self.reports.update_version(last["id"], ghi_chu_nhap=data.get("ghi_chu"))
            return {"id": last["id"]}
        return {"id": self.reports.add_version(baoCao=report_id, nguoiLap=actor.id,
                                               so_phien=last["so_phien"] + 1 if last else 1, trang_thai="Nháp",
                                               ghi_chu_nhap=data.get("ghi_chu"))}

    def send(self, actor, data):
        version = self.reports.version(data["id"])
        report = self.reports.report(version["baoCao"])
        self._check_scope(actor, report)
        ReportVersioning.ensure_sendable(version, actor.id)
        metric = self.metrics[report["loai"]]
        start, end = month_bounds(report["ky"])
        result = metric.calculate(start, end, None if report["pham_vi"] == SCHOOL_WIDE else report["pham_vi"])
        snapshot = self.reports.add_snapshot(phien=version["id"], chi_tieu=metric.code, chieu=report["pham_vi"],
                                             gia_tri=result.value, ghi_chu=result.criterion)
        baseline = {"dong": snapshot, "kho": metric.store, "loai_nguon": metric.source_table, "ky": report["ky"],
                    "pham_vi": report["pham_vi"], "dieu_kien": result.criterion}
        self.reports.add_source(**baseline)
        for source_key, revision in result.sources.items():
            self.reports.add_source(**baseline, khoa_nguon=source_key, phien_nguon=revision)
        deadline = self.catalog.report_deadline(metric.code, report["bo_phan"], report["ky"], report["pham_vi"])
        self.reports.update_version(version["id"], trang_thai=SENT, luc_gui=actor.stamp,
                                    tre_han=ReportVersioning.is_late(actor.day, deadline),
                                    ghi_chu=version["ghi_chu_nhap"])
        return {"id": version["id"]}

    def decide(self, actor, data):
        return self.approval.decide(actor, data["id"], data["quyet_dinh"], data.get("noi_dung"))


REPORT_ROLES = "vp kt bep " + GV
ACTIONS = [
    action("14", "report", "Lập hoặc cập nhật nháp báo cáo", REPORT_ROLES, "reports.save_draft", ("ma", "Mã báo cáo"),
           ("hinh_thuc", "Hình thức", ("Định kỳ", "Đột xuất")), ("loai", "Chỉ tiêu", METRICS),
           ("ky", "Kỳ báo cáo", "month"), ("pham_vi", "Mã lớp hoặc Toàn trường"), ("ghi_chu?", "Ghi chú")),
    action("14", "report_send", "Gửi và khóa ảnh chụp", REPORT_ROLES, "reports.send", id_field("ID phiên báo cáo")),
    action("14", "report_decide", "Duyệt hoặc yêu cầu bổ sung", BGH, "reports.decide", id_field("ID phiên báo cáo"),
           ("quyet_dinh", "Quyết định", (APPROVED, REVISE)), ("noi_dung?", "Phản hồi")),
]
