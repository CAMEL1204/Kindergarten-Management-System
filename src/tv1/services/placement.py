"""NV02 - Dịch vụ xếp lớp và biến động (MH-05). Cài EnrollmentQuery cho TV2."""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import APPROVED, BGH, CHILD, DECISION, END, PENDING, REASON, START, action, id_field
from ...shared.contracts import EnrollmentQuery
from ...shared.dates import previous_day
from ...shared.errors import allowed, rule
from ...shared.events import SourceDataChanged
from ..domain.placement import (LONG_LEAVE, PLACEMENT_KINDS, TRANSFER, ClassCapacity, PlacementChange,
                                PlacementTimeline, SchoolCalendar)


class EnrollmentDirectory(EnrollmentQuery):
    """Adapter: gom kho xếp lớp và lịch nghỉ thành hợp đồng EnrollmentQuery."""

    def __init__(self, placements, catalog):
        self.placements, self.catalog = placements, catalog

    def active_placement(self, child, day):
        return self.placements.active_placement(child, day)

    def placement(self, placement_id):
        return self.placements.placement(placement_id)

    def school_days(self, child, start, end_exclusive):
        calendar = SchoolCalendar(self.catalog.holidays())
        return calendar.school_days(self.placements.attending_ranges(child, start, end_exclusive))

    def calendar(self):
        """Lịch học của trường, dùng trong TV1 (tổng hợp và khóa kỳ chuyên cần)."""
        return SchoolCalendar(self.catalog.holidays())

    def period_days(self, start, end_exclusive):
        return SchoolCalendar(self.catalog.holidays()).count(start, end_exclusive)

    def roster_size(self, group, day):
        return self.placements.roster_size(group, day)

    def has_withdrawal(self, child, day):
        return self.placements.has_withdrawal(child, day)

    def class_active(self, group, day):
        return self.placements.active_class_term(group, day) is not None

    def child_exists(self, child):
        return self.placements.child_exists(child)

    def class_by_code(self, code):
        return self.placements.class_by_code(code)

    def class_code(self, group):
        return self.placements.class_code(group)

    def class_year(self, group):
        return self.catalog.class_record(group)["nam_hoc"]


class PlacementApproval(ApprovalWorkflow):
    """Duyệt biến động xếp lớp: kiểm tra tiếp nhận, lớp hoạt động, trần sĩ số, hồi tố chuyên cần."""

    reject_needs_reason = False
    self_approval_message = "Cần người duyệt khác người lập."
    stale_message = "Biến động đã có quyết định."
    status_field = "quyet_dinh"

    def __init__(self, placements, children, attendance, capacity):
        self.placements, self.children, self.attendance, self.capacity = placements, children, attendance, capacity

    def load(self, record_id):
        return self.placements.placement(record_id)

    def check_scope(self, actor, record):
        # Dòng không ghi người lập thì không chứng minh được hai người khác nhau.
        allowed(record["nguoi_lap"], self.self_approval_message)

    def creators(self, record):
        return (record["nguoi_lap"],)

    def before_approve(self, actor, row):
        start, child = row["tu_ngay"], row["tre"]
        if row["dien_di_hoc"]:
            if row["loai"] in ("Xếp mới", "Tái nhập"):
                intake = self.children.latest_intake_before(child, start)
                rule(intake and intake["trang_thai"] == APPROVED and self.children.papers_complete(intake["id"], start),
                     "Chưa đủ điều kiện bắt đầu học.")
            if row["loai"] == TRANSFER:
                # Mở lớp năm học: xếp lớp năm cũ có thể kết thúc đúng ngày lớp mới bắt đầu.
                PlacementChange.ensure_transfer(self.placements.active_placement(child, start)
                                                or self.placements.active_placement(child, previous_day(start)), row["lop"])
            rule(self.placements.active_class_term(row["lop"], start), "Lớp chưa hoạt động vào ngày hiệu lực.")
            self.capacity.ensure_room(self.placements.class_size_without(row["lop"], child, start))
        next_start = self.placements.next_approved_start(child, start, PlacementTimeline.independent_kind(row["loai"]))
        new_end = PlacementTimeline.end_before_next(start, next_start, row["den_ngay"])
        if row["dien_di_hoc"]:
            self.check_capacity(row["lop"], child, start, new_end or row["den_ngay"])
        if new_end:
            self.placements.set_end(row["id"], new_end)
        affected = self.attendance.affected_by_move(child, start)
        PlacementTimeline.ensure_retro_target(affected, row["lop"])
        self.attendance.request_relocation(actor, row, affected)
        if row["loai"] == LONG_LEAVE:
            self.placements.close_previous(child, start, only=LONG_LEAVE)
        elif row["loai"] == TRANSFER:
            self.placements.close_previous(child, start, keep=LONG_LEAVE)
        else:
            self.placements.close_previous(child, start)

    def save(self, actor, record, status, reason):
        self.placements.set_decision(record["id"], status)

    def check_capacity(self, group, child, start, end, include_pending=False):
        conflict = self.placements.capacity_conflict(group, child, start, end, self.capacity.cap, include_pending)
        if conflict:
            rule(False, f"Lớp sẽ vượt chỉ tiêu {conflict['target']} trẻ vào ngày {conflict['day']}.")


class PlacementService:
    def __init__(self, placements, children, attendance, events, class_cap):
        self.placements, self.events = placements, events
        self.approval = PlacementApproval(placements, children, attendance, ClassCapacity(class_cap))

    def submit(self, actor, data):
        change = PlacementChange(data["loai"], data.get("lop"), data["tu_ngay"], data.get("den_ngay"))
        if change.attending:
            rule(self.placements.active_class_term(change.group, change.start), "Lớp chưa hoạt động vào ngày hiệu lực.")
        if change.kind == TRANSFER:
            PlacementChange.ensure_transfer(self.placements.active_placement(data["tre"], change.start), change.group)
        return {"id": self.placements.add(tre=data["tre"], lop=change.group, loai=change.kind, tu_ngay=change.start,
                                          den_ngay=change.end, ly_do=data["ly_do"], dien_di_hoc=int(change.attending),
                                          luc_ghi=actor.stamp, quyet_dinh=PENDING, nguoi_lap=actor.id)}

    def decide(self, actor, data):
        result = self.approval.decide(actor, data["id"], data["quyet_dinh"])
        self.events.publish(SourceDataChanged("D3", "Quyết định xếp lớp"))
        return result


ACTIONS = [
    action("05", "placement", "Trình xếp lớp hoặc biến động", "vp", "placement.submit", CHILD,
           ("lop?", "ID lớp đích", "number"), ("loai", "Loại", PLACEMENT_KINDS), START, END, REASON),
    action("05", "placement_decide", "Quyết định xếp lớp", BGH, "placement.decide", id_field("ID biến động"), DECISION),
]
