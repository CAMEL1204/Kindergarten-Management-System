"""NV09 - Dịch vụ báo cáo bộ phận, duyệt và theo dõi nguồn đổi (MH-14).

Chỉ tiêu tính bằng các lớp ReportMetric được tiêm vào (Strategy). Cờ "Cần cập
nhật" được làm mới khi nhận sự kiện SourceDataChanged (Observer) từ TV1, TV2.
"""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import BGH, GV, FileField, RowsField, action, id_field
from ...shared.dates import month_bounds
from ...shared.errors import NotFound, allowed, rule
from ...shared.events import SourceDataChanged
from ...shared.reporting import scope_code
from ..domain.reports import (APPROVED, DRAFT, METRICS, NEEDS_UPDATE, REVISE, SCHOOL_WIDE, SENT, Attachment, LineNotes,
                              ReportScope, ReportVersioning, SnapshotDiff, report_title)


class ReportFreshness:
    """Bên nhận sự kiện: đánh dấu phiên đã duyệt có nguồn đổi là Cần cập nhật."""

    def __init__(self, reports, metrics):
        self.reports, self.metrics = reports, metrics

    def diff(self, snapshot):
        metric = self.metrics.get(snapshot["loai"])
        if metric is None:
            return None
        start, end = month_bounds(snapshot["ky"])
        scope = None if snapshot["pham_vi"] == SCHOOL_WIDE else snapshot["pham_vi"]
        result = metric.calculate(start, end, scope)
        if snapshot["chi_tieu"] != metric.code:  # Số thành phần: chỉ so giá trị, nguồn đã so ở dòng chính.
            value = result.parts.get(snapshot["chi_tieu"])
            return None if value is None else SnapshotDiff.compare(result.criterion, snapshot["gia_tri"], value, {}, {})
        return SnapshotDiff.compare(result.criterion, snapshot["gia_tri"], result.value,
                                    self.reports.saved_sources(snapshot["id"]), result.sources)

    def refresh(self, event=None):
        for snapshot in self.reports.snapshots():
            if snapshot["trang_thai"] == APPROVED and SnapshotDiff.is_stale(self.diff(snapshot)):
                self.reports.update_version(snapshot["phien"], trang_thai=NEEDS_UPDATE)

    def subscribe(self, events):
        events.subscribe(SourceDataChanged, self.refresh)


class ReportLines:
    """Dòng số liệu của một báo cáo theo chỉ tiêu, kỳ và phạm vi của nó."""

    def __init__(self, metrics):
        self.metrics = metrics

    def current(self, report):
        metric = self.metrics.get(report["loai"])
        if metric is None:
            return "", []
        start, end = month_bounds(report["ky"])
        return metric.line_unit, metric.lines(start, end, None if report["pham_vi"] == SCHOOL_WIDE else report["pham_vi"])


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
    def __init__(self, reports, metrics, enrollment, catalog, freshness, teaching):
        self.reports, self.metrics, self.enrollment, self.catalog = reports, metrics, enrollment, catalog
        self.freshness = freshness
        self.teaching = teaching
        self.approval = ReportApproval(reports, freshness)
        self.lines = ReportLines(metrics)

    def _check_scope(self, actor, report):
        ReportScope(actor.role, actor.is_teacher).ensure_matches(report)
        if report["pham_vi"] != SCHOOL_WIDE:
            group = self.enrollment.class_by_code(report["pham_vi"])
            rule(group, "Mã lớp báo cáo không tồn tại.")
            if actor.is_teacher:
                start, end = month_bounds(report["ky"])
                allowed(self.teaching.last_teaching_day(actor.staff, group, start, end),
                        "Không có phân công hiệu lực tại lớp này trong kỳ báo cáo.")
            return group

    def save_draft(self, actor, data):
        actor.require_role(REPORT_ROLES.split())
        draft = {key: data[key] for key in ("hinh_thuc", "loai", "ky")}
        draft["pham_vi"] = scope_code(self.enrollment, data["pham_vi"])
        draft["bo_phan"] = ReportScope(actor.role, actor.is_teacher).department
        group = self._check_scope(actor, draft)
        context = (draft["loai"], draft["ky"], draft["bo_phan"], draft["pham_vi"])
        if draft["hinh_thuc"] == "Định kỳ":
            current = self.reports.periodic_report(*context)
            if current:
                rule(data.get("tiep_nhan") and actor.is_teacher,
                     "Kỳ và phạm vi này đã có báo cáo định kỳ. Mở báo cáo hiện có hoặc chọn tiếp nhận bàn giao.")
                return self._take_over(actor, current, group, data)
            rule(not data.get("tiep_nhan"), "Chưa có báo cáo định kỳ để tiếp nhận.")
        else:
            code = data.get("ma_su_viec")
            rule(code and data.get("su_viec"), "Nhập mã và nội dung sự việc cho báo cáo đột xuất.")
            rule(not self.reports.has_event_report(*context, code.upper()), "Sự việc này đã có báo cáo trong kỳ.")
            draft.update(ma_su_viec=code.upper(), su_viec=data["su_viec"], han_rieng=data.get("han_rieng"))
        draft["ten_bao_cao"] = data.get("ten_bao_cao") or report_title(draft["loai"], draft["pham_vi"])
        report_id = self.reports.add_report(**draft)
        return self._save_extras(actor, self._add_draft(report_id, actor.id, 1, data.get("ghi_chu")), draft, data)

    def edit_draft(self, actor, data):
        actor.require_role(REPORT_ROLES.split())
        version = self.reports.version(data["id"])
        report_id = version["baoCao"]
        report = self.reports.report(report_id)
        self._check_scope(actor, report)
        last = self.reports.last_version(report_id)
        rule(last["id"] == version["id"], "Đã có phiên mới hơn. Tải lại danh sách báo cáo.")
        if ReportVersioning.next_step(last, actor.id) == "edit":
            self.reports.update_version(last["id"], ghi_chu_nhap=data.get("ghi_chu"))
            return self._save_extras(actor, last["id"], report, data, last["id"])
        draft = self._add_draft(report_id, actor.id, last["so_phien"] + 1, data.get("ghi_chu"))
        return self._save_extras(actor, draft, report, data, last["id"])

    def _take_over(self, actor, report, group, data):
        last = self.reports.last_version(report["id"])
        rule(last and last["nguoiLap"] != actor.id, "Bạn đang phụ trách hồ sơ này.")
        rule(last["trang_thai"] != SENT, "Phiên đang chờ duyệt. Tiếp nhận sau khi có quyết định.")
        start, end = month_bounds(report["ky"])
        prior_day = self.teaching.last_teaching_day(last["nhanSu"], group, start, end)
        new_day = self.teaching.last_teaching_day(actor.staff, group, start, min(end, actor.day))
        allowed(new_day and (not prior_day or new_day > prior_day),
                "Chỉ giáo viên có phân công kế tiếp đã hiệu lực trong kỳ được tiếp nhận.")
        if last["trang_thai"] == DRAFT:
            self.reports.update_version(last["id"], nguoiLap=actor.id,
                                        ghi_chu_nhap=data.get("ghi_chu") or last["ghi_chu_nhap"])
            draft = last["id"]
        else:
            draft = self._add_draft(report["id"], actor.id, last["so_phien"] + 1, data.get("ghi_chu"))
        # Người nhận bàn giao chưa gửi ghi chú dòng thì giữ phần người trước đã ghi.
        kept = [{"dong": note["ma_dong"], "ghi_chu": note["ghi_chu"]} for note in self.reports.line_notes(last["id"])]
        return self._save_extras(actor, draft, report, {"ghi_chu_dong": kept, **data}, last["id"])

    def _add_draft(self, report_id, account, number, note):
        return self.reports.add_version(baoCao=report_id, nguoiLap=account, so_phien=number,
                                        trang_thai=DRAFT, ghi_chu_nhap=note)

    def _save_extras(self, actor, draft, report, data, source=None):
        """Lưu ghi chú dòng và tệp vào bản nháp `draft`; `source` là phiên đang mở (chính nó hoặc phiên trước).

        Ghi chú dòng được thay cả danh sách như ghi chú chung. Tệp được giữ lại trừ tệp nằm trong `bo_dinh_kem`.
        """
        unit, lines = self.lines.current(report)
        previous = self.reports.line_notes(source) if source else []
        self.reports.replace_line_notes(draft, LineNotes.build(data.get("ghi_chu_dong") or [], lines, unit, previous))
        files = self.reports.file_names(source) if source else {}
        removed = {row["id"] for row in data.get("bo_dinh_kem") or []}
        if not removed <= files.keys():
            raise NotFound("Tệp cần bỏ không thuộc phiên báo cáo này.", field="bo_dinh_kem")
        for file_id in files:
            if draft == source and file_id in removed:
                self.reports.remove_file(file_id)
            elif draft != source and file_id not in removed:
                self.reports.copy_file(file_id, draft)
        added = [Attachment(row["ten"], row["noi_dung"]) for row in data.get("dinh_kem") or []]
        Attachment.ensure_fits([name for file_id, name in files.items() if file_id not in removed], added)
        for item in added:
            self.reports.add_file(phien=draft, ten=item.name, loai=item.content_type, kich_thuoc=len(item.content),
                                  noi_dung=item.content, nguoi_tai=actor.id, luc_tai=actor.stamp)
        return {"id": draft}

    def file(self, actor, file_id):
        """Tệp cho người lập phiên, hoặc ban giám hiệu sau khi phiên đã gửi (QT-BC-01).

        Tệp ngoài phạm vi trả lời như tệp không có, để không lộ là bản nháp đã tồn tại.
        """
        missing = "Không tìm thấy tệp trong phạm vi đang xem."
        item = self.reports.file(file_id, missing)
        version = self.reports.version(item["phien"])
        if actor.is_management:
            visible = version["luc_gui"] is not None
        else:
            department = ReportScope(actor.role, actor.is_teacher).department
            visible = (version["nguoiLap"], self.reports.report(version["baoCao"])["bo_phan"]) == (actor.id, department)
        if not visible:
            raise NotFound(missing)
        return item["ten"], item["loai"], bytes(item["noi_dung"])

    def send(self, actor, data):
        actor.require_role(REPORT_ROLES.split())
        version = self.reports.version(data["id"])
        report = self.reports.report(version["baoCao"])
        self._check_scope(actor, report)
        ReportVersioning.ensure_sendable(version, actor.id)
        metric = self.metrics[report["loai"]]
        start, end = month_bounds(report["ky"])
        result = metric.calculate(start, end, None if report["pham_vi"] == SCHOOL_WIDE else report["pham_vi"])
        values = {line.code: line.value for line in self.lines.current(report)[1]}
        for note in self.reports.line_notes(version["id"]):
            self.reports.update_line_value(note["id"], values.get(note["ma_dong"]))
        snapshot = self.reports.add_snapshot(phien=version["id"], chi_tieu=metric.code, chieu=report["pham_vi"],
                                             gia_tri=result.value, ghi_chu=result.criterion)
        for name, value in result.parts.items():
            self.reports.add_snapshot(phien=version["id"], chi_tieu=name, chieu=report["pham_vi"], gia_tri=value,
                                      ghi_chu=result.criterion)
        baseline = {"dong": snapshot, "kho": metric.store, "loai_nguon": metric.source_table, "ky": report["ky"],
                    "pham_vi": report["pham_vi"], "dieu_kien": result.criterion}
        self.reports.add_source(**baseline)
        for source_key, revision in result.sources.items():
            self.reports.add_source(**baseline, khoa_nguon=source_key, phien_nguon=revision)
        deadline = (report["han_rieng"] if report["hinh_thuc"] == "Đột xuất" else
                    self.catalog.report_deadline(metric.code, report["bo_phan"], report["ky"], report["pham_vi"]))
        self.reports.update_version(version["id"], trang_thai=SENT, luc_gui=actor.stamp,
                                    tre_han=ReportVersioning.is_late(actor.day, deadline),
                                    ghi_chu=version["ghi_chu_nhap"])
        return {"id": version["id"]}

    def decide(self, actor, data):
        actor.require_role(BGH.split())
        return self.approval.decide(actor, data["id"], data["quyet_dinh"], data.get("noi_dung"))


REPORT_ROLES = "vp kt bep " + GV
EXTRAS = (
    RowsField("ghi_chu_dong?", "Ghi chú theo dòng", [("dong", "Dòng số liệu"), ("ghi_chu", "Ghi chú")],
              max_rows=LineNotes.MAX_ROWS),
    RowsField("dinh_kem?", "Tệp đính kèm", [("ten", "Tên tệp"), FileField("noi_dung", "Nội dung tệp", Attachment.MAX_BYTES)],
              max_rows=Attachment.MAX_FILES),
)
ACTIONS = [
    action("14", "report", "Lập báo cáo", REPORT_ROLES, "reports.save_draft",
           ("loai", "Mã chỉ tiêu", METRICS), ("ten_bao_cao?", "Tên báo cáo"),
           ("hinh_thuc", "Hình thức", ("Định kỳ", "Đột xuất")), ("ky", "Kỳ báo cáo", "month"),
           ("pham_vi", "Mã lớp hoặc Toàn trường"), ("ma_su_viec?", "Mã sự việc"), ("su_viec?", "Nội dung sự việc"),
           ("han_rieng?", "Hạn gửi riêng", "date"), ("tiep_nhan?", "Bàn giao", ("Tiếp nhận bàn giao",)),
           ("ghi_chu?", "Ghi chú"), *EXTRAS),
    action("14", "report_edit", "Cập nhật nháp hoặc lập phiên mới", REPORT_ROLES, "reports.edit_draft",
           id_field("ID phiên báo cáo"), ("ghi_chu?", "Ghi chú"), *EXTRAS,
           RowsField("bo_dinh_kem?", "Tệp đính kèm cần bỏ", [("id", "Mã tệp", "number")], max_rows=Attachment.MAX_FILES)),
    action("14", "report_send", "Gửi và khóa ảnh chụp", REPORT_ROLES, "reports.send", id_field("ID phiên báo cáo")),
    action("14", "report_decide", "Duyệt hoặc yêu cầu bổ sung", BGH, "reports.decide", id_field("ID phiên báo cáo"),
           ("quyet_dinh", "Quyết định", (APPROVED, REVISE)), ("noi_dung?", "Phản hồi")),
]
