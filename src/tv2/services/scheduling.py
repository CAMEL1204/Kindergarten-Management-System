"""NV05 - Dịch vụ phân công, dạy thay, đơn nghỉ ngắn, GVCN lớp mới và đổi GVCN dài hạn (MH-07)."""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import (BGH, CLASS, DECISION, DRAFT, END, END_REQUIRED, GV, PENDING, REASON,
                                START, action, id_field)
from ...shared.contracts import HomeroomPlanner
from ...shared.dates import previous_day
from ...shared.errors import StaleState, allowed, rule
from ..domain.scheduling import (CONFLICT_WARNING, HOMEROOM, ROLES, AssignmentLine, AssignmentPlan, HomeroomChange,
                                 LeaveRequest, TeachingPost)


class PostCheck:
    """Kiểm tra QT-PC-01 cho một dòng phân công, dùng khi lập và lặp lại khi duyệt vì hồ sơ có thể đã đổi.

    Lớp năm học mới chờ vào vận hành được phân GVCN trước: hai quyết định được duyệt theo thứ tự bất kỳ.
    """

    def __init__(self, staff, enrollment):
        self.staff, self.enrollment = staff, enrollment
        self.openings = None

    def __call__(self, line):
        staff, group, day = line["giaoVien"], line["lop"], line["tu_ngay"]
        class_open = (self.enrollment.class_active(group, day)
                      or (self.openings is not None and self.openings.awaiting_opening(group)))
        TeachingPost.ensure_open(self.staff.name(staff), self.staff.teaching_obstacle(staff, day), class_open, day)


class PlanApproval(ApprovalWorkflow):
    """Duyệt phương án: trả lại về Nháp kèm ý kiến; khi duyệt kiểm lại trùng lịch từng dòng.

    Duyệt xong báo cho NV02 các lớp vừa có GVCN, để lớp năm học mới vào vận hành khi đủ hai quyết định.
    """

    reason_message = "Cần ghi ý kiến khi trả lại."

    def __init__(self, schedule, check_post):
        self.schedule, self.check_post = schedule, check_post
        self.openings = None

    def after_decision(self, actor, record, approved):
        if not approved or self.openings is None:
            return
        groups = sorted({line["lop"] for line in self.schedule.plan_lines(record["id"]) if line["vai_tro"] == HOMEROOM})
        if groups:
            self.openings.homeroom_decided(actor, groups)

    def load(self, record_id):
        return self.schedule.plan(record_id)

    def creators(self, record):
        return (record["nguoi_lap"],)

    def before_approve(self, actor, record):
        for line in self.schedule.plan_lines(record["id"]):
            self.check_post(line)
            AssignmentPlan.ensure_no_conflict(line, self.schedule.conflicts(line, record["id"]))

    def rejected_status(self):
        return DRAFT

    def save(self, actor, record, status, reason):
        self.schedule.update_plan(record["id"], trang_thai=status, nguoi_quyet_dinh=actor.id,
                                  luc_quyet_dinh=actor.stamp, y_kien=reason)


class LeaveCheck:
    """Giới hạn nghỉ ngắn tính trên cả các đơn liền nhau (QT-PC-06), dùng khi gửi và lặp lại khi duyệt."""

    def __init__(self, schedule, enrollment, limit):
        self.schedule, self.enrollment, self.limit = schedule, enrollment, limit

    def __call__(self, leave, others):
        leave.ensure_short_in_total(others, lambda start, end: self.enrollment.period_days(start, end) > 0)


class LeaveApproval(ApprovalWorkflow):
    """Duyệt đơn nghỉ ngắn: từ chối không bắt buộc lý do."""

    status_field = "quyet_dinh"
    reject_needs_reason = False

    def __init__(self, schedule, check_total):
        self.schedule, self.check_total = schedule, check_total

    def load(self, record_id):
        return self.schedule.leave(record_id)

    def check_scope(self, actor, record):
        allowed(record["nhanSu"] != actor.staff, "Không được tự duyệt đơn nghỉ của mình.")

    def before_approve(self, actor, record):
        leave = LeaveRequest(record["tu_ngay"], previous_day(record["den_ngay"]), self.check_total.limit)
        self.check_total(leave, self.schedule.leaves_of(record["nhanSu"], approved_only=True))

    def save(self, actor, record, status, reason):
        self.schedule.decide_leave(record["id"], status)


class SubstituteApproval(ApprovalWorkflow):
    """Duyệt dạy thay: chỉ dòng Dạy thay, người lập không tự duyệt, không trùng lịch."""

    reject_needs_reason = False
    self_approval_message = "Dòng không đủ điều kiện duyệt."

    def __init__(self, schedule, check_post):
        self.schedule, self.check_post = schedule, check_post

    def load(self, record_id):
        return self.schedule.line(record_id)

    def check_scope(self, actor, record):
        allowed(record["vai_tro"] == "Dạy thay", self.self_approval_message)

    def creators(self, record):
        return (record["nguoi_lap"],)

    def before_approve(self, actor, record):
        self.check_post(record)
        AssignmentPlan.ensure_no_conflict(record, self.schedule.conflicts(record))

    def save(self, actor, record, status, reason):
        self.schedule.update_line(record["id"], trang_thai=status, nguoi_duyet=actor.id)


class ScheduleService(HomeroomPlanner):
    def __init__(self, schedule, short_leave_limit, staff, enrollment):
        self.schedule, self.short_leave_limit = schedule, short_leave_limit
        self.enrollment = enrollment
        self.check_post = PostCheck(staff, enrollment)
        self.plans = PlanApproval(schedule, self.check_post)
        self.check_total = LeaveCheck(schedule, enrollment, short_leave_limit)
        self.leaves = LeaveApproval(schedule, self.check_total)
        self.substitutes = SubstituteApproval(schedule, self.check_post)

    def bind_openings(self, recorder):
        """Gốc ghép nối gắn ClassOpeningRecorder của TV1 (hai dịch vụ cần nhau nên không qua hàm khởi tạo)."""
        self.plans.openings = self.check_post.openings = recorder

    # HomeroomPlanner
    def propose_homeroom(self, actor, group, staff, start, code, school_year, shift, carried_line=None):
        carried = self.schedule.line(carried_line) if carried_line else None
        plan = self.schedule.add_plan(ma=code, nam_hoc=school_year, ngay_hieu_luc=start, nguoi_lap=actor.id,
                                      trang_thai=PENDING, luc_trinh=actor.stamp,
                                      ly_do="GVCN lớp mới theo hồ sơ mở lớp năm học")
        values = {"lop": group, "giaoVien": staff, "phuongAn": plan, "vai_tro": HOMEROOM, "tu_ngay": start,
                  "thayThe": carried["id"] if AssignmentLine.carries_over(carried, staff, start) else None,
                  "ca": shift["ca"], "bat_dau": shift["bat_dau"], "ket_thuc": shift["ket_thuc"]}
        AssignmentLine(values)
        self.check_post(values)
        key = self.schedule.add_line(**values)
        conflicts = self.schedule.conflicts({**values, "id": key}, plan)
        return {"id": plan, "warning": CONFLICT_WARNING if conflicts else ""}

    def change_homeroom(self, actor, data):
        """Đề nghị đổi GVCN dài hạn: một phương án Chờ duyệt thay dòng GVCN hiện tại từ ngày hiệu lực."""
        group, staff, start = data["lop"], data["giaoVien"], data["tu_ngay"]
        current = self.schedule.homeroom_line(group, start)
        HomeroomChange.ensure_valid(current, staff, start, actor.day)
        values = {"lop": group, "giaoVien": staff, "vai_tro": HOMEROOM, "tu_ngay": start, "thayThe": current["id"],
                  "ca": current["ca"], "bat_dau": current["bat_dau"], "ket_thuc": current["ket_thuc"]}
        AssignmentLine(values).ensure_replaces(self.schedule.line(current["id"]))
        self.check_post(values)
        plan = self.schedule.add_plan(ma=f"DGVCN-{group}-{start}", nam_hoc=self.enrollment.class_year(group),
                                      ngay_hieu_luc=start, nguoi_lap=actor.id, trang_thai=PENDING,
                                      luc_trinh=actor.stamp, ly_do=data["ly_do"],
                                      nguoi_ban_giao=data.get("nguoiBanGiao") or current["giaoVien"])
        key = self.schedule.add_line(**values, phuongAn=plan)
        warnings = []
        if self.schedule.conflicts({**values, "id": key}, plan):
            warnings.append(CONFLICT_WARNING)
        if self.schedule.on_short_leave(current["giaoVien"], start):
            warnings.append(HomeroomChange.SHORT_LEAVE_HINT)
        return {"id": plan, "warning": " ".join(warnings)}

    def create_plan(self, actor, data):
        return {"id": self.schedule.add_plan(**data, nguoi_lap=actor.id)}

    def add_line(self, actor, data):
        line = AssignmentLine(data)
        values = dict(line.values)
        if line.is_substitute:
            line.ensure_substitute_basis()
            if values.get("bienDong"):
                rule(self.schedule.staff_change(values["bienDong"])["nguoi_xac_nhan"], "Biến động tạm nghỉ chưa xác nhận.")
            values.update(nguoi_lap=actor.id, trang_thai=PENDING)
        else:
            rule(values.get("phuongAn"), "Chọn phương án.")
            line.ensure_plan_line(self.schedule.plan(values["phuongAn"]), actor.id)
            if values.get("thayThe"):
                line.ensure_replaces(self.schedule.line(values["thayThe"]))
        self.check_post(values)
        warning = self._check_conflicts(values, values.get("phuongAn"))
        return {"id": self.schedule.add_line(**values), **warning}

    def _check_conflicts(self, line, plan):
        """Chặn lưu dòng trùng lịch (UC-05 bước 3); riêng dòng đang chờ đổi chéo GVCN chỉ cảnh báo."""
        conflicts = self.schedule.conflicts(line, plan)
        AssignmentPlan.ensure_no_conflict(line, [other for other in conflicts
                                                 if not AssignmentPlan.awaits_swap(line, other, plan)])
        if not conflicts:
            return {}
        return {"warning": AssignmentPlan.conflict_text(line, conflicts[0]) +
                " Thêm dòng thay GVCN ở lớp đó vào cùng phương án trước khi trình duyệt."}

    def change_draft_line(self, actor, data):
        row = self.schedule.line(data["id"])
        rule(row["phuongAn"], "Chỉ sửa hoặc bỏ dòng thuộc phương án nháp.")
        plan = self.schedule.plan(row["phuongAn"])
        rule(plan["trang_thai"] == DRAFT and plan["nguoi_lap"] == actor.id,
             "Chỉ người lập được thay đổi dòng phương án nháp.")
        if data["xu_ly"] == "Bỏ dòng":
            self.schedule.delete_line(row["id"])
        else:
            values = dict(row)
            values.update({key: data[key] for key in ("lop", "giaoVien", "ca", "bat_dau", "ket_thuc")
                           if key in data})
            line = AssignmentLine(values)
            line.ensure_plan_line(plan, actor.id)
            if values.get("thayThe"):
                line.ensure_replaces(self.schedule.line(values["thayThe"]))
            self.check_post(values)
            warning = self._check_conflicts(values, plan["id"])
            self.schedule.update_line(row["id"], **{key: values[key]
                for key in ("lop", "giaoVien", "ca", "bat_dau", "ket_thuc")})
            return {"id": row["id"], **warning}
        return {"id": row["id"]}

    def submit_plan(self, actor, data):
        plan = self.schedule.plan(data["id"])
        AssignmentPlan.ensure_submittable(plan, actor.id, self.schedule.plan_has_lines(plan["id"]))
        if plan["trang_thai"] != DRAFT:
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        for line in self.schedule.plan_lines(plan["id"]):
            AssignmentPlan.ensure_no_conflict(line, self.schedule.conflicts(line, plan["id"]))
        self.schedule.update_plan(plan["id"], trang_thai=PENDING, luc_trinh=actor.stamp)
        return {"id": plan["id"]}

    def decide_plan(self, actor, data):
        return self.plans.decide(actor, data["id"], data["quyet_dinh"], data.get("y_kien"))

    def submit_leave(self, actor, data):
        leave = LeaveRequest(data["tu_ngay"], data["den_ngay"], self.short_leave_limit)
        rule(not self.schedule.leave_overlap(actor.staff, leave.start, leave.end),
             "Đã có đơn nghỉ chờ duyệt hoặc đã duyệt trùng ngày này.")
        self.check_total(leave, self.schedule.leaves_of(actor.staff))
        return {"id": self.schedule.add_leave(tu_ngay=leave.start, den_ngay=leave.end, ly_do=data["ly_do"],
                                              nhanSu=actor.staff, quyet_dinh=PENDING)}

    def decide_leave(self, actor, data):
        return self.leaves.decide(actor, data["id"], data["quyet_dinh"])

    def decide_substitute(self, actor, data):
        return self.substitutes.decide(actor, data["id"], data["quyet_dinh"])


ACTIONS = [
    action("07", "plan", "Lập phương án", "vp", "schedule.create_plan", ("ma", "Mã phương án"), ("nam_hoc", "Năm học"),
           ("ngay_hieu_luc", "Ngày hiệu lực", "date"), ("ly_do?", "Lý do")),
    action("07", "assignment", "Thêm dòng phân công hoặc dạy thay", "vp", "schedule.add_line", CLASS,
           ("giaoVien", "ID giáo viên", "number"), ("phuongAn?", "ID phương án", "number"),
           ("thayThe?", "ID dòng phân công hết hiệu lực", "number"), ("thayCho?", "ID dòng gốc cần dạy thay", "number"),
           ("donNghi?", "ID đơn nghỉ", "number"), ("bienDong?", "ID biến động tạm nghỉ", "number"),
           ("vai_tro", "Vai trò", ROLES), ("ca", "Tên ca"), ("bat_dau", "Giờ bắt đầu", "time"),
           ("ket_thuc", "Giờ kết thúc", "time"), START, END),
    action("07", "assignment_edit", "Sửa hoặc bỏ dòng nháp", "vp", "schedule.change_draft_line",
           id_field("ID dòng"), ("xu_ly", "Xử lý", ("Sửa", "Bỏ dòng")), ("lop?", "Lớp", "number"),
           ("giaoVien?", "Giáo viên", "number"), ("ca?", "Tên ca"),
           ("bat_dau?", "Giờ bắt đầu", "time"), ("ket_thuc?", "Giờ kết thúc", "time")),
    action("07", "plan_submit", "Trình phương án", "vp", "schedule.submit_plan", id_field("ID phương án")),
    action("07", "homeroom_change", "Đề nghị đổi GVCN dài hạn", "vp", "schedule.change_homeroom", CLASS,
           ("giaoVien", "ID giáo viên nhận lớp", "number"), ("tu_ngay", "Ngày hiệu lực", "date"),
           ("nguoiBanGiao?", "ID người bàn giao (mặc định GVCN hiện tại)", "number"),
           ("ly_do", "Lý do (nghỉ việc, nghỉ kéo dài, chưa rõ ngày trở lại)")),
    action("07", "plan_decide", "Duyệt hoặc trả lại phương án", BGH, "schedule.decide_plan", id_field("ID phương án"),
           DECISION, ("y_kien?", "Ý kiến trả lại")),
    action("07", "leave", "Gửi đơn nghỉ ngắn", GV, "schedule.submit_leave", START, END_REQUIRED, REASON),
    action("07", "leave_decide", "Quyết định đơn nghỉ", BGH, "schedule.decide_leave", id_field("ID đơn nghỉ"), DECISION),
    action("07", "substitute_decide", "Quyết định dạy thay", BGH, "schedule.decide_substitute",
           id_field("ID dòng dạy thay"), DECISION),
]
