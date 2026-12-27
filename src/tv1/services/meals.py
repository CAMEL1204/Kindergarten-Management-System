"""NV07 - Dịch vụ thực đơn (MH-10) và suất ăn (MH-11)."""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import APPROVED, BGH, CHILD, CLASS, DECISION, DRAFT, GV, PENDING, REASON, action, id_field
from ...shared.errors import StaleState, allowed, rule
from ...shared.events import SourceDataChanged
from ...shared.security import require_active_child
from ..domain.children import CareNote
from ..domain.meals import (CLOSED, DELIVERED, AdjustmentConfirmation, MealAdjustmentStatus, MealBatchState, MealCount,
                            MealHandover)
from ..domain.menus import MEAL_KINDS, WeeklyMenu

MENU_APPROVERS = BGH + " td"


class MenuApproval(ApprovalWorkflow):
    """Duyệt thực đơn: trả lại về Nháp kèm ghi chú."""

    reason_message = "Thực đơn trả lại cần ghi chú."

    def __init__(self, menus):
        self.menus = menus

    def load(self, record_id):
        return self.menus.menu(record_id)

    def creators(self, record):
        return record["nguoi_lap"], record["nguoi_trinh"]

    def check_scope(self, actor, record):
        allowed(actor.role != "td" or actor.has_grant("DUYET_THUC_DON"), "Thiếu quyền duyệt toàn trường.")

    def rejected_status(self):
        return DRAFT

    def save(self, actor, record, status, reason):
        self.menus.update_menu(record["id"], trang_thai=status, luc_duyet=actor.stamp if status == APPROVED else None,
                               ghi_chu_duyet=reason)


class MenuService:
    def __init__(self, menus, children, enrollment):
        self.menus, self.children, self.enrollment = menus, children, enrollment
        self.approval = MenuApproval(menus)

    def create(self, actor, data):
        actor.require_role({"bep"})
        WeeklyMenu.ensure_week_start(data["tuan"])
        return {"id": self.menus.add_menu(data["tuan"], self.menus.next_revision(data["tuan"]), actor.id)}

    def add_meal(self, actor, data):
        actor.require_role({"bep"})
        menu = WeeklyMenu(self.menus.menu(data["thucDon"]))
        menu.ensure_draft()
        menu.ensure_in_week(data["ngay"])
        return {"id": self.menus.add_meal(**data)}

    def edit_dish(self, actor, data):
        actor.require_role({"bep"})
        meal = self.menus.meal(data["id"])
        WeeklyMenu(self.menus.menu(meal["thucDon"])).ensure_draft()
        self.menus.update_dish(meal["id"], data["mon"])
        return {"id": meal["id"]}

    def submit(self, actor, data):
        actor.require_role({"bep"})
        row = self.menus.menu(data["id"])
        rule(self.menus.has_meals(row["id"]), "Cần có ít nhất một bữa.")
        if row["trang_thai"] != DRAFT:
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        self.menus.update_menu(row["id"], trang_thai=PENDING, ghi_chu_duyet=None, nguoi_trinh=actor.id)
        return {"id": row["id"]}

    def decide(self, actor, data):
        actor.require_role(MENU_APPROVERS.split())
        return self.approval.decide(actor, data["id"], data["quyet_dinh"], data.get("ghi_chu"))

    def announce(self, actor, data):
        actor.require_role(GV.split())
        actor.require_group(data["lop"], actor.day, actor.hour)
        menu = self.menus.menu(data["id"])
        WeeklyMenu(menu).ensure_announceable()
        self.menus.mark_announced(data["id"], data["lop"], actor.id, actor.stamp)
        if not menu["luc_thong_bao"]:
            self.menus.update_menu(data["id"], luc_thong_bao=actor.stamp)
        return {"id": data["id"]}

    def feedback(self, actor, data):
        actor.require_role(GV.split())
        meal = self.menus.meal(data["bua"])
        WeeklyMenu(self.menus.menu(meal["thucDon"])).ensure_announced()
        placement = require_active_child(actor, self.enrollment, data["tre"], meal["ngay"])
        actor.require_group(placement["lop"], actor.day, actor.hour)
        self.menus.supersede_feedback(data["tre"], data["bua"], actor.stamp)
        values = dict(data)
        if values.pop("di_ung", None):
            self.children.add_care_note(tre=data["tre"], noi_dung=data["noi_dung"], can_cu=f"Phản hồi bữa {meal['id']}",
                                        tu_ngay=meal["ngay"], trang_thai=CareNote.PENDING)
        key = self.menus.add_feedback(**values, nguoi_ghi=actor.id, luc_ghi=actor.stamp)
        return {"id": key, "bang_chot": self.menus.batch_for(data["bua"], placement["lop"])}


class MealService:
    def __init__(self, meals, menus, attendance, enrollment, trips, events):
        self.meals, self.menus, self.attendance = meals, menus, attendance
        self.enrollment, self.trips, self.events = enrollment, trips, events

    def _batch_in_scope(self, actor, batch_id):
        batch = self.meals.batch(batch_id)
        day = self.attendance.class_day(batch["ngayLop"])
        rule(day["ngay_hoc"] == actor.day, "Hãy mở đúng ngày của bảng chốt.")
        actor.require_group(day["lop"], day["ngay_hoc"], actor.hour)
        return batch, day

    def close(self, actor, data):
        actor.require_role(GV.split())
        group = data["lop"]
        actor.require_group(group, actor.day, actor.hour)
        meal = self.menus.meal(data["bua"])
        menu = self.menus.menu(meal["thucDon"])
        rule(meal["ngay"] == actor.day and menu["trang_thai"] == APPROVED, "Bữa chưa duyệt hoặc lệch ngày.")
        day = self.attendance.ensure_class_day(group, actor.day)
        counter = MealCount(meal["bua"], self.attendance.config(day["cauHinh"]), actor.day)
        counter.ensure_time(actor.hour)
        rule(not self.meals.batch_of(meal["id"], day["id"]),
             "Bữa đã chốt. Phát sinh sau chốt lập đề nghị điều chỉnh suất.")
        # Nguồn "Bản bàn giao" cần bản bàn giao sáng đã ghi theo mốc trước khi đếm.
        self.attendance.capture_handover(group, actor.day, actor.stamp)
        lines = []
        for record in self.meals.day_records_with_feedback(meal["id"], day["id"]):
            trip = self.trips.trip(record["luotDon"]) if record["luotDon"] else None
            lines.append((record, *counter.line(record, trip)))
        total = sum(served for _, served, _ in lines)
        MealCount.ensure_within_roster(total, self.enrollment.roster_size(group, actor.day))
        key = self.meals.add_batch(bua=meal["id"], ngayLop=day["id"], luc_chot=actor.stamp, nguoi_chot=actor.id,
                                   so_ban_dau=total, trang_thai=CLOSED)
        for record, served, reason in lines:
            self.meals.add_line(bangChot=key, chuyenCan=record["id"], phanHoi=record["feedback"], co_suat=served,
                                ly_do_loai=reason)
        return {"id": key}

    def request_adjustment(self, actor, data):
        actor.require_role(GV.split())
        batch, _ = self._batch_in_scope(actor, data["bangChot"])
        MealBatchState(batch, self.meals.pending_delivery(batch["id"])).ensure_adjustable()
        return {"id": self.meals.add_adjustment(**data, luc_phat_sinh=actor.stamp, nguoi_de_nghi=actor.id)}

    def confirm_adjustment(self, actor, data):
        actor.require_role({"bep"})
        row = self.meals.adjustment(data["id"])
        allowed(row["nguoi_de_nghi"] != actor.id, "Người đề nghị không được tự xác nhận điều chỉnh.")
        batch, day = self._batch_in_scope(actor, row["bangChot"])
        confirmed = data["so_xac_nhan"]
        state = MealBatchState(batch, self.meals.pending_delivery(batch["id"]))
        AdjustmentConfirmation.ensure_valid(state.open, confirmed, row["so_de_nghi"])
        AdjustmentConfirmation.needed_after(self.meals.needed(batch), confirmed, row["chieu"],
                                            self.enrollment.roster_size(day["lop"], actor.day))
        if row["trang_thai"] != MealAdjustmentStatus.PENDING:
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        self.meals.confirm_adjustment(row["id"], trang_thai=AdjustmentConfirmation.status(confirmed, row["so_de_nghi"]),
                                      so_xac_nhan=confirmed, xac_nhan_bep=actor.id, luc_xac_nhan=actor.stamp)
        return {"id": row["id"]}

    def deliver(self, actor, data):
        actor.require_role({"bep"})
        batch, day = self._batch_in_scope(actor, data["bangChot"])
        if self.meals.pending_delivery(batch["id"]):
            raise StaleState("Bếp đã ghi giao suất của bảng chốt này. Tải lại danh sách.")
        MealHandover.ensure_deliverable(batch, data["thuc_giao"], self.enrollment.roster_size(day["lop"], actor.day),
                                        self.meals.has_pending_adjustment(batch["id"]))
        return {"id": self.meals.add_delivery(**data, ben_giao=actor.id, luc_giao=actor.stamp)}

    def receive(self, actor, data):
        actor.require_role(GV.split())
        batch, _ = self._batch_in_scope(actor, data["bangChot"])
        delivery = self.meals.pending_delivery(batch["id"])
        allowed(not delivery or delivery["ben_giao"] != actor.id, "Bên giao và bên nhận phải là hai người.")
        needed = self.meals.needed(batch)
        status = MealHandover.receive(batch, delivery, data["thuc_nhan"], needed, data.get("ly_do_lech"))
        key = self.meals.add_receipt(**data, can_giao=needed, thuc_giao=delivery["thuc_giao"],
                                     ben_giao=delivery["ben_giao"], ben_nhan=actor.id, trang_thai=status)
        self.meals.clear_delivery(batch["id"])
        self.meals.set_batch_status(batch["id"], DELIVERED)
        self.events.publish(SourceDataChanged("D8", "Bàn giao suất"))
        return {"id": key}


ACTIONS = [
    action("10", "dish_edit", "Sửa món trong thực đơn nháp", "bep", "menus.edit_dish",
           id_field("ID bữa ăn"), ("mon", "Món ăn")),
    action("10", "menu", "Lập phiên thực đơn", "bep", "menus.create", ("tuan", "Ngày thứ hai đầu tuần", "date")),
    action("10", "meal", "Thêm bữa ăn vào thực đơn", "bep", "menus.add_meal", ("thucDon", "ID thực đơn", "number"),
           ("ngay", "Ngày phục vụ", "date"), ("bua", "Bữa", MEAL_KINDS), ("mon", "Danh sách món")),
    action("10", "menu_submit", "Trình thực đơn", "bep", "menus.submit", id_field("ID thực đơn")),
    action("10", "menu_decide", "Quyết định thực đơn", MENU_APPROVERS, "menus.decide", id_field("ID thực đơn"), DECISION,
           ("ghi_chu?", "Ghi chú khi trả lại")),
    action("10", "announce", "Ghi đã thông báo thực đơn", GV, "menus.announce", id_field("ID thực đơn"), CLASS),
    action("10", "meal_feedback", "Ghi phản hồi hoặc lịch về sớm", GV, "menus.feedback", CHILD,
           ("bua", "ID bữa ăn", "number"), ("noi_dung", "Nội dung"), ("gio_ve?", "Giờ về sớm", "time"),
           ("di_ung?", "Chuyển lưu ý dị ứng", ("Có",))),
    action("11", "meal_count", "Chốt suất theo chuyên cần", GV, "meals.close", CLASS, ("bua", "ID bữa ăn", "number")),
    action("11", "meal_adjust", "Đề nghị điều chỉnh suất", GV, "meals.request_adjustment",
           ("bangChot", "ID bảng chốt", "number"), ("chiTiet?", "ID chi tiết suất theo trẻ", "number"),
           ("chieu", "Chiều", ("Tăng", "Giảm")), ("so_de_nghi", "Số suất", "number"), REASON),
    action("11", "meal_confirm", "Xác nhận điều chỉnh suất", "bep", "meals.confirm_adjustment", id_field("ID đề nghị"),
           ("so_xac_nhan", "Số suất xác nhận (0 để từ chối)", "count")),
    action("11", "meal_send", "Ghi số thực giao của bếp", "bep", "meals.deliver", ("bangChot", "ID bảng chốt", "number"),
           ("thuc_giao", "Thực giao", "count")),
    action("11", "meal_receive", "Ghi số thực nhận", GV, "meals.receive", ("bangChot", "ID bảng chốt", "number"),
           ("thuc_nhan", "Thực nhận", "count"), ("ly_do_lech?", "Lý do lệch")),
]
