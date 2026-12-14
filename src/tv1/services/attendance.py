"""NV03 - Dịch vụ chuyên cần (MH-09). Cài AttendanceRecorder và AttendanceQuery cho TV2."""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import BGH, CLASS, DECISION, GV, PENDING, action, id_field
from ...shared.contracts import AttendanceQuery, AttendanceRecorder
from ...shared.errors import StaleState, rule
from ...shared.events import SourceDataChanged
from ..domain.attendance import (OPEN, RELOCATE, AdjustmentReview, AttendanceEvaluator, DailyAttendance,
                                 HandoverSnapshot, handover_label)


class AttendanceService(AttendanceRecorder, AttendanceQuery):
    def __init__(self, attendance, placements, trips, events):
        self.attendance, self.placements, self.trips, self.events = attendance, placements, trips, events
        self.adjustments = AdjustmentApproval(self)

    # ---- ngày lớp ----
    def class_day(self, day_id):
        return self.attendance.day(day_id)

    def config(self, config_id):
        return self.attendance.config(config_id)

    def ensure_class_day(self, group, day):
        existing = self.attendance.class_day(group, day)
        if existing:
            return existing
        config = self.attendance.config_for(group, day)
        return self.attendance.day(self.attendance.add_class_day(group, day, config))

    def evaluate(self, placement, day_row):
        config = self.attendance.config(day_row["cauHinh"])
        day, child = day_row["ngay_hoc"], placement["tre"]
        trip = self.trips.latest_trip(child, day, "Đón")
        return AttendanceEvaluator.evaluate(day, trip, self.trips.absence_notice(child, day), config)

    # ---- Bản bàn giao sáng ----
    def capture_handover(self, group, day, now):
        """Ghi bản bàn giao sáng một lần cho ngày lớp khi đã tới mốc; trả về None nếu chưa tới hoặc đã ghi.

        Dữ liệu lấy đúng như tại mốc (QT-DD: lượt đón NV08 là nguồn của Có mặt); ghi sau mốc
        quá một phút là tạo bù và lưu thời điểm tạo bù trên ngày lớp.
        """
        if not self.placements.roster_size(group, day):
            return None
        existing = self.attendance.class_day(group, day)
        if existing and existing["luc_tao_ban_giao"]:
            return None
        snapshot = HandoverSnapshot(day, self.attendance.config_for(group, day))
        if not snapshot.due(now):
            return None
        day_row = self.ensure_class_day(group, day)
        rules = DailyAttendance(day_row, self.attendance.config(day_row["cauHinh"]), HandoverSnapshot.hour_on(day, now))
        for placement in self.placements.roster(group, day):
            child = placement["tre"]
            label = snapshot.label(self.trips.arrival_known_at(child, day, snapshot.cutoff),
                                   self.trips.absence_known_at(child, day, snapshot.cutoff))
            record = self.attendance.record_for(child, day)
            if record:
                if record["ngayLop"] == day_row["id"] and record["ban_giao"] != label:
                    self.attendance.update_record(record["id"], ban_giao=label)
                continue
            values = rules.initial(self.evaluate(placement, day_row))
            self.attendance.add_record(ngayLop=day_row["id"], xepLop=placement["id"], tre=child, ngay_hoc=day,
                                       ban_giao=label, **values)
        late = snapshot.is_late(now)
        self.attendance.mark_handover(day_row["id"], now, late)
        self.events.publish(SourceDataChanged("D4", "Bản bàn giao sáng"))
        return {"lop": group, "ngay": day, "luc_tao": now, "tao_bu": late}

    # ---- AttendanceRecorder (NV08 gọi qua hợp đồng) ----
    def sync_after_trip(self, actor, placement, trip_id, reason):
        day_row = self.ensure_class_day(placement["lop"], actor.day)
        rules = DailyAttendance(day_row, self.attendance.config(day_row["cauHinh"]), actor.hour)
        if actor.hour >= rules.config["ban_giao"] and not day_row["luc_tao_ban_giao"]:
            # Lượt ghi sau mốc không vào bản bàn giao: chốt bản bàn giao từ dữ liệu tại mốc trước.
            self.capture_handover(placement["lop"], actor.day, actor.stamp)
        evaluated = self.evaluate(placement, day_row)
        existing = self.attendance.record_for(placement["tre"], actor.day)
        if not existing:
            initial = rules.initial(evaluated)
            key = self.attendance.add_record(ngayLop=day_row["id"], xepLop=placement["id"], tre=placement["tre"],
                                             ngay_hoc=actor.day, ban_giao=handover_label(initial["ket_qua"]),
                                             **initial)
            existing = self.attendance.record(key)
        rule(existing["ngayLop"] == day_row["id"], "Chuyên cần ghi ở lớp khác; xử lý đối chiếu hồi tố trước.")
        if rules.editable:
            self.attendance.update_record(existing["id"], **rules.direct_update(evaluated), phien=existing["phien"] + 1)
        elif actor.is_teacher and evaluated["luotDon"] == trip_id:
            self.attendance.update_record(existing["id"], **AdjustmentReview.keep_morning_flag(evaluated, existing),
                                          phien=existing["phien"] + 1)
        elif DailyAttendance.changed(existing, evaluated):
            self.attendance.add_adjustment(chuyenCan=existing["id"], luotCanCu=trip_id, phien_goc=existing["phien"],
                                           truoc=existing["ket_qua"], sau=evaluated["ket_qua"], ly_do=reason,
                                           chung_cu=f"Lượt giao nhận #{trip_id}", nguoi_de_nghi=actor.id,
                                           luc_de_nghi=actor.stamp, trang_thai=PENDING)
        self.events.publish(SourceDataChanged("D4", "Lượt đón đổi chuyên cần"))

    def sync_after_absence_cancel(self, actor, placement, notice_id):
        record = self.attendance.record_for(placement["tre"], actor.day)
        if not record or record["baoNghi"] != notice_id:
            return
        day_row = self.attendance.day(record["ngayLop"])
        rules = DailyAttendance(day_row, self.attendance.config(day_row["cauHinh"]), actor.hour)
        rule(day_row["lop"] == placement["lop"] and rules.editable, "Chuyên cần không còn sửa trực tiếp được.")
        values = rules.direct_update(self.evaluate(placement, day_row))
        self.attendance.update_record(record["id"], **values, phien=record["phien"] + 1)
        self.events.publish(SourceDataChanged("D4", "Hủy báo nghỉ đổi chuyên cần"))

    # ---- AttendanceQuery (NV06 đọc qua hợp đồng) ----
    def settled_record(self, child, day, group):
        if not self.attendance.is_settled(child, day, group):
            return None
        return self.attendance.record_for(child, day)

    # ---- Hồi tố khi xếp lớp lùi ngày (gọi từ NV02, cùng TV1) ----
    def affected_by_move(self, child, start):
        return self.attendance.affected_by_move(child, start)

    def request_relocation(self, actor, move, affected):
        for previous in affected:
            target = self.ensure_class_day(move["lop"], previous["ngay_hoc"])
            source = self.attendance.day(previous["ngayLop"])
            if (target["trang_thai"] == OPEN and source["trang_thai"] != OPEN
                    and not self.placements.roster_size(move["lop"], previous["ngay_hoc"])):
                self.attendance.copy_lock_state(target["id"], source)
            self.attendance.add_adjustment(
                chuyenCan=previous["id"], luotCanCu=previous["luotDon"], ngayLopDich=target["id"], xepLopDich=move["id"],
                loai=RELOCATE, phien_goc=previous["phien"], truoc=previous["ket_qua"], sau=previous["ket_qua"],
                ly_do=move["ly_do"], chung_cu=f"Biến động xếp lớp #{move['id']}", nguoi_de_nghi=move["nguoi_lap"],
                luc_de_nghi=actor.stamp, trang_thai=PENDING)

    # ---- Lệnh MH-09 ----
    def lock(self, actor, data):
        actor.require_role(GV.split())
        group = data["lop"]
        actor.require_group(group, actor.day, actor.hour)
        day_row = self.ensure_class_day(group, actor.day)
        DailyAttendance(day_row, self.attendance.config(day_row["cauHinh"]), actor.hour).ensure_lockable()
        self.capture_handover(group, actor.day, actor.stamp)
        for placement in self.placements.roster(group, actor.day):
            if not self.attendance.record_for(placement["tre"], actor.day):
                values = self.evaluate(placement, day_row)
                self.attendance.add_record(ngayLop=day_row["id"], xepLop=placement["id"], tre=placement["tre"],
                                           ngay_hoc=actor.day, ban_giao=handover_label(values["ket_qua"]), **values)
        if self.attendance.day(day_row["id"])["trang_thai"] != OPEN:
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        self.attendance.lock_day(day_row["id"], actor.stamp)
        self.events.publish(SourceDataChanged("D4", "Khóa ngày"))
        return {"id": day_row["id"]}

    def request_adjustment(self, actor, data):
        actor.require_role(GV.split())
        record = self.attendance.record(data["id"])
        day_row = self.attendance.day(record["ngayLop"])
        rule(actor.day == record["ngay_hoc"], "Hãy mở đúng ngày chuyên cần.")
        actor.require_group(day_row["lop"], actor.day, actor.hour)
        rules = DailyAttendance(day_row, self.attendance.config(day_row["cauHinh"]), actor.hour)
        rule(not rules.editable and record["trang_thai_dong"] == "Hiệu lực",
             "Chỉ lập đề nghị cho dòng hiệu lực đã tới mốc khóa.")
        placement = self.placements.placement(record["xepLop"])
        current = self.evaluate(placement, day_row)
        notice = current["baoNghi"] if current["baoNghi"] == record["baoNghi"] else None
        if notice:
            current = AttendanceEvaluator.evaluate(
                actor.day, self.trips.latest_trip(record["tre"], actor.day, "Đón"), None, rules.config)
        rule(DailyAttendance.changed(record, current), "Không có thay đổi kết quả từ căn cứ hiện tại.")
        return {"id": self.attendance.add_adjustment(
            chuyenCan=record["id"], luotCanCu=current["luotDon"], boBaoNghi=notice, phien_goc=record["phien"],
            truoc=record["ket_qua"], sau=current["ket_qua"], ly_do=data["ly_do"],
            chung_cu=data["chung_cu"], nguoi_de_nghi=actor.id, luc_de_nghi=actor.stamp,
            trang_thai=PENDING)}

    def decide(self, actor, data):
        actor.require_role(ADJUSTMENT_APPROVERS.split())
        result = self.adjustments.decide(actor, data["id"], data["quyet_dinh"], data.get("ly_do"))
        self.events.publish(SourceDataChanged("D4", "Duyệt điều chỉnh"))
        return result


class AdjustmentApproval(ApprovalWorkflow):
    """Duyệt đề nghị điều chỉnh sau khóa: đúng ngày, đúng phạm vi lớp, không tự duyệt."""

    self_approval_message = "Không được tự duyệt đề nghị."

    def __init__(self, service):
        self.service = service
        self.attendance = service.attendance

    def load(self, record_id):
        request = self.attendance.adjustment(record_id)
        rule(request["chuyenCan"], "Đề nghị thiếu dòng chuyên cần gốc.")
        return request

    def check_scope(self, actor, request):
        record = self.attendance.record(request["chuyenCan"])
        rule(actor.day == record["ngay_hoc"], "Hãy mở đúng ngày chuyên cần.")
        actor.require_group(self.attendance.day(record["ngayLop"])["lop"], record["ngay_hoc"], actor.hour)
        if request["loai"] == RELOCATE:
            target = self.attendance.day(request["ngayLopDich"])
            actor.require_group(target["lop"], target["ngay_hoc"], actor.hour)

    def creators(self, request):
        return (request["nguoi_de_nghi"],)

    def before_approve(self, actor, request):
        record = self.attendance.record(request["chuyenCan"])
        AdjustmentReview.ensure_applicable(record, request, self.attendance.day(record["ngayLop"]))

    def after_decision(self, actor, request, approved):
        """Ghi kết quả mới sau khi đề nghị đã chuyển sang Đã duyệt (trigger cần thứ tự này)."""
        if not approved:
            return
        record = self.attendance.record(request["chuyenCan"])
        day_row = self.attendance.day(record["ngayLop"])
        if request["loai"] == RELOCATE:
            target = self.attendance.day(request["ngayLopDich"])
            self.attendance.update_record(record["id"], trang_thai_dong="Đã thay thế")
            self.attendance.add_record(
                ngayLop=target["id"], xepLop=request["xepLopDich"], thayThe=record["id"], tre=record["tre"],
                ngay_hoc=record["ngay_hoc"], ket_qua=record["ket_qua"], ban_giao=record["ban_giao"],
                luotDon=record["luotDon"], baoNghi=record["baoNghi"], den_muon=record["den_muon"],
                co_mat_moc_sang=record["co_mat_moc_sang"], phien=record["phien"] + 1)
        else:
            placement = self.service.placements.placement(record["xepLop"])
            current = self.service.evaluate(placement, day_row)
            if request["boBaoNghi"] is not None:
                rule(current["baoNghi"] == record["baoNghi"] == request["boBaoNghi"],
                     "Báo nghỉ làm căn cứ đã thay đổi.")
                current = AttendanceEvaluator.evaluate(
                    record["ngay_hoc"], None, None, self.service.config(day_row["cauHinh"]))
            AdjustmentReview.ensure_same_result(current, request["sau"])
            self.attendance.update_record(record["id"], **AdjustmentReview.keep_morning_flag(current, record),
                                          phien=record["phien"] + 1)

    def save(self, actor, request, status, reason):
        self.attendance.decide_adjustment(request["id"], trang_thai=status, nguoi_duyet=actor.id,
                                          luc_duyet=max(actor.stamp, request["luc_de_nghi"]), ly_do_tu_choi=reason)


ADJUSTMENT_APPROVERS = BGH + " cc"
ACTIONS = [
    action("09", "lock", "Chốt điểm danh ngày", GV, "attendance.lock", CLASS),
    action("09", "attendance_request", "Đề nghị điều chỉnh hoặc bỏ căn cứ báo nghỉ", GV,
           "attendance.request_adjustment", id_field("ID dòng chuyên cần"), ("ly_do", "Lý do"),
           ("chung_cu", "Chứng cứ")),
    action("09", "attendance_decide", "Quyết định điều chỉnh sau khóa", ADJUSTMENT_APPROVERS, "attendance.decide",
           id_field("ID đề nghị"), DECISION, ("ly_do?", "Lý do từ chối")),
]
