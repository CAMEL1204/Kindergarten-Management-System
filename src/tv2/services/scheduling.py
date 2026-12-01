"""NV05 - Dịch vụ phân công, dạy thay, đơn nghỉ ngắn, GVCN lớp mới và đổi GVCN dài hạn (MH-07)."""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import (BGH, CLASS, DECISION, DRAFT, END, END_REQUIRED, GV, PENDING, REASON,
                                START, action, id_field)
from ...shared.contracts import HomeroomPlanner
from ...shared.errors import StaleState, allowed, rule
from ..domain.scheduling import (CONFLICT_WARNING, HOMEROOM, ROLES, AssignmentLine, AssignmentPlan, HomeroomChange,
                                 LeaveRequest)


class PlanApproval(ApprovalWorkflow):
    """Duyệt phương án: trả lại về Nháp kèm ý kiến; khi duyệt kiểm tra trùng lịch từng dòng.

    Duyệt xong báo cho NV02 các lớp vừa có GVCN, để lớp năm học mới vào vận hành khi đủ hai quyết định.
    """

    reason_message = "Cần ghi ý kiến khi trả lại."

    def __init__(self, schedule):
        self.schedule = schedule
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
            AssignmentPlan.ensure_no_conflict(self.schedule.has_conflict(line, record["id"]))

    def rejected_status(self):
        return DRAFT

    def save(self, actor, record, status, reason):
        self.schedule.update_plan(record["id"], trang_thai=status, nguoi_quyet_dinh=actor.id,
                                  luc_quyet_dinh=actor.stamp, y_kien=reason)


class LeaveApproval(ApprovalWorkflow):
    """Duyệt đơn nghỉ ngắn: từ chối không bắt buộc lý do."""

    status_field = "quyet_dinh"
    reject_needs_reason = False

    def __init__(self, schedule):
        self.schedule = schedule

    def load(self, record_id):
        return self.schedule.leave(record_id)

    def save(self, actor, record, status, reason):
        self.schedule.decide_leave(record["id"], status)


class SubstituteApproval(ApprovalWorkflow):
    """Duyệt dạy thay: chỉ dòng Dạy thay, người lập không tự duyệt, không trùng lịch."""

    reject_needs_reason = False
    self_approval_message = "Dòng không đủ điều kiện duyệt."

    def __init__(self, schedule):
        self.schedule = schedule

    def load(self, record_id):
        return self.schedule.line(record_id)

    def check_scope(self, actor, record):
        allowed(record["vai_tro"] == "Dạy thay", self.self_approval_message)

    def creators(self, record):
        return (record["nguoi_lap"],)

    def before_approve(self, actor, record):
        AssignmentPlan.ensure_no_conflict(self.schedule.has_conflict(record))

    def save(self, actor, record, status, reason):
        self.schedule.update_line(record["id"], trang_thai=status, nguoi_duyet=actor.id)


class ScheduleService(HomeroomPlanner):
    def __init__(self, schedule, short_leave_limit):
        self.schedule, self.short_leave_limit = schedule, short_leave_limit
        self.plans = PlanApproval(schedule)
        self.leaves = LeaveApproval(schedule)
        self.substitutes = SubstituteApproval(schedule)

    def bind_openings(self, recorder):
        """Gốc ghép nối gắn ClassOpeningRecorder của TV1 (hai dịch vụ cần nhau nên không qua hàm khởi tạo)."""
        self.plans.openings = recorder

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
        key = self.schedule.add_line(**values)
        conflict = self.schedule.has_conflict({**values, "id": key, "den_ngay": None}, plan)
        return {"id": plan, "warning": CONFLICT_WARNING if conflict else ""}

    def change_homeroom(self, actor, data):
        """Đề nghị đổi GVCN dài hạn: một phương án Chờ duyệt thay dòng GVCN hiện tại từ ngày hiệu lực."""
        group, staff, start = data["lop"], data["giaoVien"], data["tu_ngay"]
        current = self.schedule.homeroom_line(group, start)
        HomeroomChange.ensure_valid(current, staff, start, actor.day)
        values = {"lop": group, "giaoVien": staff, "vai_tro": HOMEROOM, "tu_ngay": start, "thayThe": current["id"],
                  "ca": current["ca"], "bat_dau": current["bat_dau"], "ket_thuc": current["ket_thuc"]}
        AssignmentLine(values).ensure_replaces(self.schedule.line(current["id"]))
        plan = self.schedule.add_plan(ma=f"DGVCN-{group}-{start}", nam_hoc=self.schedule.class_year(group),
                                      ngay_hieu_luc=start, nguoi_lap=actor.id, trang_thai=PENDING,
                                      luc_trinh=actor.stamp, ly_do=data["ly_do"],
                                      nguoi_ban_giao=data.get("nguoiBanGiao") or current["giaoVien"])
        key = self.schedule.add_line(**values, phuongAn=plan)
        warnings = []
        if self.schedule.has_conflict({**values, "id": key, "den_ngay": None}, plan):
            warnings.append(CONFLICT_WARNING)
        if self.schedule.on_short_leave(current["giaoVien"], start):
            warnings.append(HomeroomChange.SHORT_LEAVE_HINT)
        return {"id": plan, "warning": " ".join(warnings)}

    def create_plan(self, actor, data):
        return {"id": self.schedule.add_plan(**data, nguoi_lap=actor.id)}

    def add_line(self, actor, data):
        line = AssignmentLine(data)
        values = line.values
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
        return {"id": self.schedule.add_line(**values)}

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
            self.schedule.update_line(row["id"], **{key: values[key]
                for key in ("lop", "giaoVien", "ca", "bat_dau", "ket_thuc")})
        return {"id": row["id"]}

    def submit_plan(self, actor, data):
        plan = self.schedule.plan(data["id"])
        AssignmentPlan.ensure_submittable(plan, actor.id, self.schedule.plan_has_lines(plan["id"]))
        if plan["trang_thai"] != DRAFT:
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        self.schedule.update_plan(plan["id"], trang_thai=PENDING, luc_trinh=actor.stamp)
        return {"id": plan["id"]}

    def decide_plan(self, actor, data):
        return self.plans.decide(actor, data["id"], data["quyet_dinh"], data.get("y_kien"))

    def submit_leave(self, actor, data):
        leave = LeaveRequest(data["tu_ngay"], data["den_ngay"], self.short_leave_limit)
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
