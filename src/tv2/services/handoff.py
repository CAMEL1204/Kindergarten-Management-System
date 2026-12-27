"""NV08 - Dịch vụ đón trả, báo nghỉ, nhận trẻ hộ (MH-08).

Lượt đón mới hoặc bị hủy được báo sang chuyên cần của TV1 qua AttendanceRecorder.
"""
import hmac

from ...shared.approval import ApprovalWorkflow
from ...shared.commands import (APPROVED, BGH, CHILD, DECISION, END_REQUIRED, GV, PENDING, REASON, START, RowsField,
                                action, id_field)
from ...shared.dates import next_day
from ...shared.errors import AppError, StaleState, allowed, rule, valid
from ...shared.security import require_active_child
from ..domain.handoff import (ABSENCE_CHANNELS, ARRIVAL, CANCELLED, DEPARTURE, VALID, AbsenceNotice,
                              HandoffPolicy, PickupRequest, TripCancellation, TripRecord, ensure_group,
                              parse_child_list)

ABSENCE_ROLES = "vp " + GV
PICKUP_APPROVERS = BGH + " nh"
CANCELLATION_APPROVERS = BGH + " hy"


class _TripScopedApproval(ApprovalWorkflow):
    """Phần chung của hai loại duyệt gắn với một lượt trong ngày đang mở."""

    def __init__(self, service):
        self.service, self.handoff = service, service.handoff


class CancellationApproval(_TripScopedApproval):
    """Duyệt hủy lượt trả: Đồng ý -> Đã hủy, Từ chối -> lượt trở lại Hợp lệ."""

    pending_status = "Chờ duyệt hủy"
    reject_needs_reason = False
    self_approval_message = "Không được tự duyệt hủy."

    def load(self, record_id):
        return self.handoff.trip(record_id)

    def check_scope(self, actor, record):
        self.service.trip_in_scope(actor, record["id"])
        TripCancellation.ensure_reviewable(record, actor.id)

    def approved_status(self):
        return CANCELLED

    def rejected_status(self):
        return VALID

    def save(self, actor, record, status, reason):
        self.handoff.update_trip(record["id"], trang_thai=status, nguoi_duyet_huy=actor.id, luc_duyet_huy=actor.stamp)


class PickupApproval(_TripScopedApproval):
    """Duyệt nhận trẻ hộ: người lập, người xác minh không được duyệt; từ chối phải có lý do."""

    self_approval_message = "Không được tự duyệt yêu cầu."

    def load(self, record_id):
        return self.handoff.request(record_id)

    def check_scope(self, actor, record):
        self.service.trip_in_scope(actor, record["luotDon"])

    def creators(self, record):
        return (record["nguoiLap"], record["nguoi_xac_minh"])

    def before_approve(self, actor, record):
        trip, placement = self.service.trip_in_scope(actor, record["luotDon"])
        PickupRequest.ensure_still_at_school(trip, self.handoff.latest_trip(placement["tre"], actor.day, DEPARTURE))

    def save(self, actor, record, status, reason):
        self.handoff.update_request(record["id"], trang_thai=status, nguoi_duyet=actor.id, luc_duyet=actor.stamp,
                                    ly_do=reason, ma_duyet=f"NH-{actor.day}-{record['id']}" if status == APPROVED else None)


class HandoffService:
    def __init__(self, handoff, enrollment, custody, attendance, group_limit):
        self.handoff, self.enrollment, self.custody = handoff, enrollment, custody
        self.attendance, self.group_limit = attendance, group_limit
        self.cancellations = CancellationApproval(self)
        self.pickups = PickupApproval(self)

    def _writer_scope(self, actor, placement, hour=None):
        HandoffPolicy.ensure_writer(actor.role)
        actor.require_group(placement["lop"], actor.day, hour or actor.hour)

    def trip_in_scope(self, actor, trip_id):
        trip = self.handoff.trip(trip_id)
        placement = self.enrollment.placement(trip["xepLop"])
        rule(trip["luc_thuc_te"][:10] == actor.day, "Hãy mở đúng ngày của lượt.")
        actor.require_group(placement["lop"], actor.day, actor.hour)
        return trip, placement

    def record_absence(self, actor, data):
        actor.require_role(ABSENCE_ROLES.split())
        first = require_active_child(actor, self.enrollment, data["tre"], data["tu_ngay"])
        last = require_active_child(actor, self.enrollment, data["tre"], data["den_ngay"])
        notice = AbsenceNotice(data["tu_ngay"], data["den_ngay"], first, last)
        AbsenceNotice.ensure_no_overlap(self.handoff.absence_overlaps(data["tre"], notice.start, notice.end))
        return {"id": self.handoff.add_absence(**dict(data, den_ngay=notice.end), luc_tiep_nhan=actor.stamp,
                                               nguoi_ghi=actor.id)}

    def cancel_absence(self, actor, data):
        actor.require_role(ABSENCE_ROLES.split())
        notice = self.handoff.absence(data["id"])
        start = max(actor.day, notice["tu_ngay"])
        rule(not notice["luc_huy"] and actor.day < notice["den_ngay"], "Báo nghỉ đã hủy hoặc hết hạn.")
        placement = require_active_child(actor, self.enrollment, notice["tre"], start)
        rule(not self.attendance.absence_protected(notice, start, actor.day, actor.hour),
             "Báo nghỉ ảnh hưởng chuyên cần đã ghi ở ngày khác hoặc đã tới mốc khóa.")
        self.handoff.cancel_absence(notice["id"], actor.id, actor.stamp, data["ly_do"])
        if start == actor.day:
            self.attendance.sync_after_absence_cancel(actor, placement, notice["id"])
        return {"id": notice["id"]}

    def record_late_pickup(self, actor, data):
        HandoffPolicy.ensure_writer(actor.role)
        trip, placement = self.trip_in_scope(actor, data["id"])
        closing = self.attendance.closing_time(placement["lop"], actor.day)
        rule(closing and trip["loai"] == ARRIVAL and trip["trang_thai"] == VALID and actor.hour >= closing,
             "Chỉ theo dõi lượt đón hợp lệ sau khung giờ trả.")
        rule(not self.handoff.latest_trip(placement["tre"], actor.day, "Trả"), "Trẻ đã được trả.")
        return {"id": self.handoff.record_late_pickup(luotDon=trip["id"], nhanSu=data["nhanSu"],
            phuong_an=data["phuong_an"], nguoi_ghi=actor.id, luc_ghi=actor.stamp)}

    def record_trip(self, actor, data):
        child = data["tre"]
        kind = data["loai"]
        hour = data.get("gio")
        if kind == ARRIVAL and not hour:
            hour = actor.hour
        valid(bool(hour), "Thiếu Giờ thực tế.", "gio")
        placement = require_active_child(actor, self.enrollment, child)
        rule(actor.day in self.enrollment.school_days(child, actor.day, next_day(actor.day)),
             "Hôm nay không phải ngày đi học (cuối tuần hoặc lịch nghỉ).")
        self._writer_scope(actor, placement)
        self._writer_scope(actor, placement, hour)
        record = TripRecord(kind, hour, actor.hour, actor.day)
        record.ensure_first_of_kind(self.handoff.latest_trip(child, actor.day, record.kind))
        guardian, authorization, request = (data.get(k) for k in ("giamHo", "uyQuyen", "yeuCau"))
        arrival = self.handoff.latest_trip(child, actor.day, ARRIVAL)
        record.ensure_basis(arrival, guardian, authorization, request)
        person = None
        if guardian:
            row = self.custody.guardian(guardian)
            TripRecord.ensure_guardian(row, child, actor.day)
            record.ensure_recipient(row)
            person = row["nguoi"]
        if authorization:
            person = self.custody.authorization(authorization)["nguoiNhan"]
        if request:
            record.ensure_request(self.handoff.request(request), arrival)
        self.attendance.ensure_class_day(placement["lop"], actor.day)
        key = self.handoff.add_trip(xepLop=placement["id"], nguoi=person, giamHo=guardian, uyQuyen=authorization,
                                    yeuCau=request, nguoiGhi=actor.id, loai=record.kind, luc_thuc_te=record.stamp,
                                    luc_ghi=actor.stamp, trang_thai=VALID, ghi_chu=data.get("ghi_chu"))
        if record.kind == ARRIVAL:
            self.attendance.sync_after_trip(actor, placement, key, data.get("ghi_chu", "Ghi lượt đón"))
        return {"id": key}

    def group_arrival(self, actor, data):
        """Ghi đón cho nhiều trẻ; trẻ lỗi chỉ hoàn tác phần của trẻ đó (điểm lưu con)."""
        HandoffPolicy.ensure_writer(actor.role)
        children = parse_child_list(data["ds_tre"], self.group_limit)
        common = {k: v for k, v in data.items() if k != "ds_tre"}
        return self._record_group(actor, [{**common, "tre": child, "loai": ARRIVAL} for child in children])

    def group_departure(self, actor, data):
        """Ghi trả cho nhiều trẻ, mỗi trẻ có người nhận và giờ giao riêng (UC-09 bước 4–6)."""
        HandoffPolicy.ensure_writer(actor.role)
        trips = [{**row, "loai": DEPARTURE} for row in data["ds_tra"]]
        ensure_group([trip["tre"] for trip in trips], self.group_limit)
        return self._record_group(actor, trips)

    def _record_group(self, actor, trips):
        """Mỗi trẻ một điểm lưu: dòng lỗi báo lý do và không làm mất dòng đã đạt."""
        rows = []
        for trip in trips:
            try:
                with self.handoff.savepoint():
                    saved = self.record_trip(actor, trip)
                rows.append({"tre": trip["tre"], "id": saved["id"]})
            except AppError as error:
                rows.append({"tre": trip["tre"], "error": str(error)})
        return {"rows": rows}

    def cancel(self, actor, data):
        HandoffPolicy.ensure_writer(actor.role)
        trip, placement = self.trip_in_scope(actor, data["id"])
        departure = self.handoff.latest_trip(placement["tre"], actor.day, DEPARTURE) if trip["loai"] == ARRIVAL else None
        status = TripCancellation.next_status(trip, departure)
        self.handoff.update_trip(trip["id"], trang_thai=status, nguoi_huy=actor.id, luc_huy=actor.stamp,
                                 ly_do_huy=data["ly_do"])
        if trip["loai"] == ARRIVAL:
            self.attendance.sync_after_trip(actor, placement, trip["id"], data["ly_do"])
        return {"id": trip["id"]}

    def decide_cancellation(self, actor, data):
        actor.require_role(CANCELLATION_APPROVERS.split())
        return self.cancellations.decide(actor, data["id"], data["quyet_dinh"])

    def request_pickup(self, actor, data):
        HandoffPolicy.ensure_writer(actor.role)
        trip, placement = self.trip_in_scope(actor, data["luotDon"])
        PickupRequest.ensure_open_arrival(trip, self.handoff.latest_trip(placement["tre"], actor.day, DEPARTURE))
        return {"id": self.handoff.add_request(**data, nguoiLap=actor.id)}

    def verify_pickup(self, actor, data):
        HandoffPolicy.ensure_writer(actor.role)
        row = self.handoff.request(data["id"])
        trip, placement = self.trip_in_scope(actor, row["luotDon"])
        allowed(actor.has_grant("DOI_CHIEU_CCCD", placement["lop"]), "Thiếu quyền đối chiếu CCCD.")
        rule(trip["trang_thai"] == VALID and hmac.compare_digest(row["cccd"].encode(), data["cccd"].encode()),
             "Căn cứ lượt đón hoặc CCCD không khớp.")
        if row["trang_thai"] != "Chờ xác minh":
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        self.handoff.update_request(row["id"], trang_thai=PENDING, kenh_xac_nhan=data["kenh_xac_nhan"],
                                    noi_dung_xac_nhan=data["noi_dung_xac_nhan"], ket_qua_doi_chieu="Khớp CCCD",
                                    luc_xac_nhan=actor.stamp, nguoi_xac_minh=actor.id, luc_xac_minh=actor.stamp)
        return {"id": row["id"]}

    def decide_pickup(self, actor, data):
        actor.require_role(PICKUP_APPROVERS.split())
        return self.pickups.decide(actor, data["id"], data["quyet_dinh"], data.get("ly_do"))

    def reveal_identity(self, actor, request_id):
        """Xem CCCD đầy đủ: chỉ người ghi lượt có quyền đối chiếu CCCD tại lớp, đúng ngày."""
        HandoffPolicy.ensure_writer(actor.role)
        request = self.handoff.request(request_id)
        trip = self.handoff.trip(request["luotDon"])
        group = self.enrollment.placement(trip["xepLop"])["lop"]
        allowed(trip["luc_thuc_te"][:10] == actor.day
                and actor.group_allowed(group, hour=actor.hour) and actor.has_grant("DOI_CHIEU_CCCD", group),
                "Thiếu quyền đối chiếu CCCD cho lượt này.")
        return {"cccd": request["cccd"]}


# Trần chung của cấu hình group_arrival_max; số trẻ thực tế mỗi lần do dịch vụ kiểm theo cấu hình.
GROUP_CEILING = 100

ACTIONS = [
    action("08", "late_pickup_note", "Ghi người tiếp tục trông và phương án", GV + " truc",
           "handoff.record_late_pickup", id_field("ID lượt đón"), ("nhanSu", "ID nhân sự tiếp tục trông", "number"),
           ("phuong_an", "Phương án liên hệ và tiếp tục trông")),
    action("08", "absence_cancel", "Hủy báo nghỉ", ABSENCE_ROLES, "handoff.cancel_absence", id_field("ID báo nghỉ"), REASON),
    action("08", "absence", "Ghi báo nghỉ", ABSENCE_ROLES, "handoff.record_absence", CHILD, START, END_REQUIRED,
           ("ly_do", "Nội dung"), ("kenh", "Kênh tiếp nhận", ABSENCE_CHANNELS), ("nguoi_bao", "Người báo")),
    action("08", "trip", "Ghi lượt đón hoặc trả", GV + " truc", "handoff.record_trip", CHILD,
           ("loai", "Loại lượt", (ARRIVAL, DEPARTURE)), ("gio?", "Giờ thực tế", "time"),
           ("giamHo?", "ID giám hộ", "number"), ("uyQuyen?", "ID giấy ủy quyền", "number"),
           ("yeuCau?", "ID yêu cầu nhận hộ", "number"), ("ghi_chu?", "Ghi chú")),
    action("08", "group_arrival", "Ghi đón theo nhóm", GV + " truc", "handoff.group_arrival",
           ("ds_tre", "ID trẻ, cách nhau bằng dấu phẩy (tối đa 35)"), ("gio?", "Giờ thực tế", "time"),
           ("ghi_chu?", "Ghi chú chung")),
    # Người nhận và giờ giao không bắt buộc ở tầng nhập: dòng thiếu bị chặn riêng, dòng khác vẫn ghi (UC-09 bước 5).
    action("08", "group_departure", "Ghi trả theo nhóm", GV + " truc", "handoff.group_departure",
           RowsField("ds_tra", "Danh sách trả", [
               CHILD, ("gio?", "Giờ giao thực tế", "time"), ("giamHo?", "ID giám hộ", "number"),
               ("uyQuyen?", "ID giấy ủy quyền", "number"), ("yeuCau?", "ID yêu cầu nhận hộ", "number"),
               ("ghi_chu?", "Ghi chú")], max_rows=GROUP_CEILING)),
    action("08", "cancel", "Hủy lượt đón hoặc xin hủy lượt trả", GV + " truc", "handoff.cancel", id_field("ID lượt"),
           REASON),
    action("08", "cancel_decide", "Quyết định hủy lượt trả", CANCELLATION_APPROVERS, "handoff.decide_cancellation",
           id_field("ID lượt trả"), DECISION),
    action("08", "pickup_request", "Lập yêu cầu nhận trẻ hộ", GV + " truc", "handoff.request_pickup",
           ("luotDon", "ID lượt đón", "number"), ("ho_ten", "Họ tên người nhận"), ("quan_he", "Quan hệ"),
           ("sdt", "Số điện thoại"), ("cccd", "CCCD")),
    action("08", "pickup_verify", "Xác minh người nhận hộ", GV + " truc", "handoff.verify_pickup", id_field("ID yêu cầu"),
           ("kenh_xac_nhan", "Kênh xác nhận"), ("noi_dung_xac_nhan", "Nội dung xác nhận"), ("cccd", "CCCD đã đối chiếu")),
    action("08", "pickup_decide", "Quyết định nhận trẻ hộ", PICKUP_APPROVERS, "handoff.decide_pickup", id_field("ID yêu cầu"),
           DECISION, ("ly_do?", "Lý do từ chối")),
]
