"""NV01 - Dịch vụ hồ sơ trẻ và tiếp nhận (MH-04)."""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import APPROVED, CHILD, DECISION, END, GV, PENDING, START, action, id_field
from ...shared.errors import StaleState, rule
from ...shared.security import require_active_child
from ..domain.children import BirthdateChange, CareNote, GuardianLink, IntakeRequest, StandingAuthorization


class IntakeApproval(ApprovalWorkflow):
    """Quyết định tiếp nhận theo QT-HS-01; từ chối phải ghi lý do."""

    def __init__(self, children):
        self.children = children

    def load(self, record_id):
        return self.children.intake(record_id)

    def save(self, actor, record, status, reason):
        values = {"trang_thai": status, "nguoi_duyet": actor.id, "luc_duyet": actor.stamp}
        if reason:
            values["ly_do"] = reason
        self.children.decide_intake(record["id"], **values)


class BirthdateApproval(ApprovalWorkflow):
    """Duyệt sửa ngày sinh: ghi lịch sử trước, chỉ sửa TRE khi giá trị gốc còn nguyên."""

    status_field = "ket_qua"

    def __init__(self, children):
        self.children = children

    def load(self, record_id):
        return self.children.history(record_id)

    def check_scope(self, actor, record):
        BirthdateChange.ensure_reviewable(record, actor.id)

    def save(self, actor, record, status, reason):
        approved = status == APPROVED
        self.children.decide_history(record["id"], ket_qua=status, nguoi_duyet=actor.id, luc_duyet=actor.stamp,
                                     ly_do=reason, nguoi_thuc_hien=actor.id if approved else None,
                                     luc_thuc_hien=actor.stamp if approved else None)

    def after_decision(self, actor, record, approved):
        if approved:
            BirthdateChange.ensure_unchanged(self.children.child(record["tre"])["ngay_sinh"], record["gia_tri_truoc"])
            self.children.set_birthdate(record["tre"], record["gia_tri_de_nghi"])


class ChildService:
    def __init__(self, children, enrollment):
        self.children, self.enrollment = children, enrollment
        self.intakes = IntakeApproval(children)
        self.birthdates = BirthdateApproval(children)

    def submit_intake(self, actor, data):
        request = IntakeRequest(data.get("tre"), data.get("ma_tre"), data.get("ho_ten"), data.get("ngay_sinh"))
        if request.reentry:
            row = self.children.child(request.child)
            rule(not self.children.has_pending_intake(request.child), "Trẻ đã có đợt chờ duyệt.")
            rule(not self.enrollment.active_placement(request.child, data["ngay_du_kien"]),
                 "Trẻ đã có lịch học hiệu lực tại ngày dự kiến.")
            child, comparison = request.child, request.comparison(row["ma"])
        else:
            duplicate = self.children.find_duplicate(data["ho_ten"], data["ngay_sinh"])
            rule(not duplicate, f"Nghi trùng hồ sơ. Đối chiếu ID {duplicate or ''}.")
            child = self.children.add_child(data["ma_tre"], data["ho_ten"], data["ngay_sinh"], data.get("dinh_danh"))
            comparison = request.comparison()
        key = self.children.add_intake(tre=child, ma=data["ma"], kenh=data["kenh"], ngay_dang_ky=actor.day,
                                       doi_chieu=comparison, ngay_du_kien=data["ngay_du_kien"], trang_thai=PENDING,
                                       ly_do=request.reason())
        return {"id": key, "tre": child}

    def decide_intake(self, actor, data):
        return self.intakes.decide(actor, data["id"], data["quyet_dinh"], data.get("ly_do"))

    def add_paper(self, actor, data):
        return {"id": self.children.add_paper(**data)}

    def authorize(self, actor, data):
        period = StandingAuthorization(data["tu_ngay"], data["den_ngay"])
        return {"id": self.children.add_authorization(**dict(data, tu_ngay=period.start, den_ngay=period.end))}

    def revoke_authorization(self, actor, data):
        StandingAuthorization.ensure_not_revoked(self.children.authorization(data["id"])["luc_thu_hoi"])
        self.children.revoke_authorization(data["id"], actor.stamp)
        return {"id": data["id"]}

    def add_care_note(self, actor, data):
        if actor.is_teacher:
            require_active_child(actor, self.enrollment, data["tre"], data["tu_ngay"])
        note = CareNote(data["tu_ngay"], data.get("den_ngay"))
        return {"id": self.children.add_care_note(**dict(data, den_ngay=note.end), trang_thai=CareNote.PENDING)}

    def confirm_care_note(self, actor, data):
        if self.children.care_note(data["id"])["trang_thai"] != CareNote.PENDING:
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        self.children.set_care_status(data["id"], CareNote.CONFIRMED)
        return {"id": data["id"]}

    def add_guardian(self, actor, data):
        values = dict(data)
        child, is_main, start = (values.pop(key) for key in ("tre", "chinh", "tu_ngay"))
        GuardianLink(is_main, is_main == 1 and self.children.has_current_main_guardian(child, start))
        person = self.children.add_contact(**values)
        return {"id": self.children.add_guardian(child, person, is_main, start, data["quan_he"])}

    def add_recipient(self, actor, data):
        return {"id": self.children.add_contact(**data)}

    def request_birthdate(self, actor, data):
        row = self.children.child(data["tre"])
        change = BirthdateChange(row["ngay_sinh"], data["ngay_sinh"])
        return {"id": self.children.add_history(
            tre=row["id"], doi_tuong="TRE", khoa_ban_ghi=row["id"], truong="ngay_sinh", gia_tri_truoc=change.current,
            gia_tri_de_nghi=change.proposed, can_cu=data["can_cu"], nguoi_de_nghi=actor.id, luc_de_nghi=actor.stamp,
            ket_qua=PENDING)}

    def decide_birthdate(self, actor, data):
        return self.birthdates.decide(actor, data["id"], data["quyet_dinh"], data.get("ly_do"))


ACTIONS = [
    action("04", "intake", "Trình đợt tiếp nhận", "vp", "children.submit_intake", ("tre?", "ID trẻ đã có", "number"),
           ("ma_tre?", "Mã trẻ mới"), ("ho_ten?", "Họ tên trẻ mới"), ("ngay_sinh?", "Ngày sinh trẻ mới", "date"),
           ("dinh_danh?", "Định danh trẻ mới"), ("ma", "Mã đợt"), ("kenh", "Kênh", ("Trực tiếp", "Trực tuyến")),
           ("ngay_du_kien", "Ngày học dự kiến", "date")),
    action("04", "intake_decide", "Quyết định tiếp nhận", "bgh", "children.decide_intake", id_field("ID đợt tiếp nhận"),
           DECISION, ("ly_do?", "Lý do từ chối")),
    action("04", "paper", "Bổ sung giấy tờ", "vp", "children.add_paper", ("dot", "ID đợt tiếp nhận", "number"),
           ("loai", "Loại giấy tờ"), ("moc_nop", "Mốc nộp", "date"), ("doi_chieu", "Đối chiếu", ("Thiếu", "Đã đối chiếu")),
           ("hen_bo_sung?", "Hẹn bổ sung", "date"), ("ngay_nhan?", "Ngày nhận", "date")),
    action("04", "authorization", "Ghi ủy quyền cố định", "vp", "children.authorize", ("giamHo", "ID giám hộ", "number"),
           ("nguoiNhan", "ID người nhận", "number"), ("so_giay", "Số giấy ủy quyền"), START,
           ("den_ngay", "Đến hết ngày", "date"), ("can_cu", "Căn cứ")),
    action("04", "authorization_revoke", "Thu hồi ủy quyền", "vp", "children.revoke_authorization",
           id_field("ID giấy ủy quyền")),
    action("04", "care", "Ghi lưu ý chăm sóc", "vp " + GV, "children.add_care_note", CHILD, ("noi_dung", "Nội dung"),
           ("can_cu", "Căn cứ"), START, END),
    action("04", "care_confirm", "Xác nhận lưu ý chăm sóc", "deputy", "children.confirm_care_note", id_field("ID lưu ý")),
    action("04", "guardian", "Thêm giám hộ", "vp", "children.add_guardian", CHILD, ("ho_ten", "Họ tên"),
           ("quan_he", "Quan hệ"), ("sdt?", "Điện thoại"), ("dinh_danh?", "Giấy định danh"),
           ("chinh", "Giám hộ chính", "count"), START),
    action("04", "recipient", "Thêm người được ủy quyền", "vp", "children.add_recipient", ("ho_ten", "Họ tên"),
           ("quan_he", "Quan hệ"), ("sdt", "Điện thoại"), ("dinh_danh", "Giấy định danh")),
    action("04", "birthdate_request", "Đề nghị sửa ngày sinh", "vp", "children.request_birthdate", CHILD,
           ("ngay_sinh", "Ngày sinh đối chiếu", "date"), ("can_cu", "Căn cứ")),
    action("04", "birthdate_decide", "Quyết định sửa ngày sinh", "bgh", "children.decide_birthdate",
           id_field("ID đề nghị sửa ngày sinh"), DECISION, ("ly_do?", "Lý do từ chối")),
]
