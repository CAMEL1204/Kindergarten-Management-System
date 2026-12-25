"""NV02 - Dịch vụ mở lớp năm học mới và chuyển tiếp GVCN (MH-05). Cài ClassOpeningRecorder cho TV2.

Luồng: Văn phòng lập hồ sơ nối lớp năm trước, hệ thống đưa trẻ còn học và GVCN hiện tại vào
bản nháp → Văn phòng rà ngoại lệ rồi trình; cùng lúc phương án GVCN được trình ở MH-07 →
BGH duyệt mở lớp (MH-05) và duyệt GVCN (MH-07) theo thứ tự bất kỳ → khi đủ hai quyết định,
danh sách trẻ được ghi vào lịch sử xếp lớp từ ngày hiệu lực. Lịch sử năm trước được giữ nguyên.
"""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import APPROVED, BGH, DECISION, action, id_field
from ...shared.contracts import ClassOpeningRecorder
from ...shared.dates import previous_day
from ...shared.errors import rule, valid
from ...shared.events import SourceDataChanged
from ..domain.catalog import UNDECIDED, ClassTerm
from ..domain.opening import (ATTENDING_LINES, CARRY, DRAFT, LINE_KINDS, MOVE, PENDING, PLACEMENT_KIND,
                              ClassOpening)


class OpeningApproval(ApprovalWorkflow):
    """BGH duyệt mở lớp cùng danh sách trẻ; trả lại về Nháp kèm ý kiến; người lập không tự duyệt."""

    reason_message = "Cần ý kiến khi trả lại hồ sơ mở lớp."

    def __init__(self, service):
        self.service, self.openings = service, service.openings
        self.decision_number = None

    def load(self, record_id):
        return self.openings.get(record_id)

    def creators(self, record):
        return (record["nguoi_lap"],)

    def before_approve(self, actor, record):
        valid(self.decision_number, "Nhập số quyết định mở lớp.", "so_quyet_dinh")
        ClassTerm.ensure_decision_number(self.decision_number, "so_quyet_dinh")
        self.service.check_lines(actor, record)

    def rejected_status(self):
        return DRAFT

    def save(self, actor, record, status, reason):
        if status == APPROVED:
            self.openings.update(record["id"], trang_thai=status, nguoi_duyet=actor.id, luc_duyet=actor.stamp,
                                 so_quyet_dinh=self.decision_number, y_kien=None)
        else:
            self.openings.update(record["id"], trang_thai=status, y_kien=reason, luc_trinh=None)

    def after_decision(self, actor, record, approved):
        if approved:
            # Kỳ chỉ tiêu của lớp mới nhận cùng số quyết định (bỏ qua nếu BGH đã duyệt riêng ở MH-02).
            if self.service.catalog_repo.class_term(record["hieuLuc"])["quyet_dinh"] == UNDECIDED:
                self.service.catalog.approve_class(actor, {"id": record["hieuLuc"], "quyet_dinh": self.decision_number},
                                                   from_opening=True)
            self.service.activate_if_ready(actor, self.openings.get(record["id"]))


class OpeningService(ClassOpeningRecorder):
    def __init__(self, openings, placements, catalog_repo, catalog, placement_service, homerooms, planner, events,
                 class_cap):
        self.openings, self.placements, self.catalog_repo, self.catalog = openings, placements, catalog_repo, catalog
        self.placement_service, self.homerooms, self.planner = placement_service, homerooms, planner
        self.events, self.class_cap = events, class_cap
        self.approval = OpeningApproval(self)

    # ---- Lập, rà soát, trình ----
    def create(self, actor, data):
        start, source_id = data["ngay_hieu_luc"], data.get("lopNguon")
        source = self.catalog_repo.class_record(source_id) if source_id else None
        ClassOpening.ensure_new(start, actor.day, source, data["nam_hoc"])
        source_line = self.homerooms.homeroom_line(source_id, actor.day) if source_id else None
        source_homeroom = source_line["giaoVien"] if source_line else None
        proposed = data.get("gvcn") or source_homeroom
        ClassOpening.ensure_homeroom_reason(proposed, source_homeroom, data.get("ly_do"))
        created = self.catalog.create_class(actor, {"ma": data["ma_lop"], "nam_hoc": data["nam_hoc"],
                                                    "nhom_tuoi": data["nhom_tuoi"], "chi_tieu": data["chi_tieu"],
                                                    "tu_ngay": start})
        key = self.openings.add(ma=data["ma"], lop=created["id"], lopNguon=source_id, hieuLuc=created["term"],
                                ngay_hieu_luc=start, gvcn=proposed, nguoi_lap=actor.id, luc_lap=actor.stamp,
                                ly_do=data.get("ly_do"))
        count = self._add_roster(key, source_id, actor.day) if source_id else 0
        return {"id": key, "lop": created["id"], "so_tre": count, "gvcn": proposed}

    def _add_roster(self, opening_id, source_id, day):
        added = 0
        for placement in self.placements.roster(source_id, day):
            if not self.openings.has_child(opening_id, placement["tre"]):
                self.openings.add_line(moLop=opening_id, tre=placement["tre"], xepLopNguon=placement["id"])
                added += 1
        return added

    def edit_line(self, actor, data):
        line = self.openings.line(data["id"])
        record = self.openings.get(line["moLop"])
        ClassOpening(record).ensure_editable()
        target, note = data.get("lopDich"), data.get("ghi_chu")
        ClassOpening.line(data["xu_ly"], target, note)
        if target:
            rule(target != record["lop"] and self.placements.active_class_term(target, record["ngay_hieu_luc"]),
                 "Lớp đích chưa hoạt động vào ngày hiệu lực.", "lopDich")
            rule(target != record["lopNguon"], "Lớp đích trùng lớp nguồn của trẻ.", "lopDich")
        self.openings.update_line(line["id"], xu_ly=data["xu_ly"], lopDich=target, ghi_chu=note)
        return {"id": line["id"]}

    def submit(self, actor, data):
        record = self.openings.get(data["id"])
        opening = ClassOpening(record)
        opening.ensure_editable()
        ClassOpening.ensure_homeroom(record["gvcn"])
        if record["lopNguon"]:
            # Kế thừa dữ liệu: trẻ được xếp vào lớp nguồn sau khi lập hồ sơ cũng vào danh sách.
            self._add_roster(record["id"], record["lopNguon"], previous_day(record["ngay_hieu_luc"]))
        self.check_lines(actor, record)
        warning, plan = "", record["phuongAn"]
        if plan is None:
            proposal = self._propose_homeroom(actor, record)
            plan, warning = proposal["id"], proposal["warning"]
        self.openings.update(record["id"], trang_thai=PENDING, luc_trinh=actor.stamp, phuongAn=plan, y_kien=None)
        return {"id": record["id"], "phuongAn": plan, "warning": warning}

    def _propose_homeroom(self, actor, record):
        """Trình phương án GVCN (quyết định thứ hai) cùng lúc, dùng ca của GVCN lớp năm trước nếu có."""
        group = self.catalog_repo.class_record(record["lop"])
        source_line = (self.homerooms.homeroom_line(record["lopNguon"], previous_day(record["ngay_hieu_luc"]))
                       if record["lopNguon"] else None)
        if source_line:
            shift = {key: source_line[key] for key in ("ca", "bat_dau", "ket_thuc")}
        else:
            config = self.catalog_repo.latest_config()
            rule(config, "Chưa có cấu hình vận hành để lấy giờ ca GVCN.")
            shift = {"ca": "Ngày", "bat_dau": config["don_tu"], "ket_thuc": config["tra_den"]}
        return self.planner.propose_homeroom(actor, record["lop"], record["gvcn"], record["ngay_hieu_luc"],
                                             f"PA-{record['ma']}", group["nam_hoc"], shift,
                                             source_line["id"] if source_line else None)

    def check_lines(self, actor, record):
        """Trẻ chuyển tiếp còn học ở lớp nguồn đến ngày trước hiệu lực; số chuyển tiếp không vượt chỉ tiêu."""
        lines = self.openings.lines(record["id"])
        term = self.catalog_repo.class_term(record["hieuLuc"])
        ClassOpening.ensure_capacity(sum(line["xu_ly"] == CARRY for line in lines),
                                     min(term["chi_tieu"], self.class_cap))
        last_day = previous_day(record["ngay_hieu_luc"])
        missing = []
        for line in lines:
            if line["xu_ly"] not in ATTENDING_LINES:
                continue
            active = self.placements.active_placement(line["tre"], last_day)
            if not active or active["lop"] != record["lopNguon"]:
                missing.append(line["ma"])
            if line["xu_ly"] == MOVE:
                rule(line["lopDich"] != record["lopNguon"], f"Lớp đích của trẻ {line['ma']} trùng lớp nguồn.")
                rule(self.placements.active_class_term(line["lopDich"], record["ngay_hieu_luc"]),
                     f"Lớp đích của trẻ {line['ma']} chưa hoạt động vào ngày hiệu lực.")
        ClassOpening.ensure_still_enrolled(missing, last_day)

    # ---- Quyết định và vào vận hành ----
    def decide(self, actor, data):
        self.approval.decision_number = data.get("so_quyet_dinh")
        result = self.approval.decide(actor, data["id"], data["quyet_dinh"], data.get("y_kien"))
        record = self.openings.get(data["id"])
        result["van_hanh"] = bool(record["luc_kich_hoat"])
        if record["trang_thai"] == APPROVED and not record["luc_kich_hoat"]:
            result["warning"] = "Đã duyệt mở lớp. Lớp vào vận hành khi phương án GVCN được duyệt ở MH-07."
        return result

    def activate_if_ready(self, actor, record):
        """Đủ hai quyết định: ghi danh sách trẻ vào lịch sử xếp lớp từ ngày hiệu lực (giữ lịch sử năm trước)."""
        if record["trang_thai"] != APPROVED or record["luc_kich_hoat"]:
            return False
        if not self.homerooms.homeroom_line(record["lop"], record["ngay_hieu_luc"]):
            return False
        self.check_lines(actor, record)
        last_day = previous_day(record["ngay_hieu_luc"])
        for line in self.openings.lines(record["id"]):
            kind = line["xu_ly"]
            group = record["lop"] if kind == CARRY else line["lopDich"] if kind == MOVE else None
            if group is None and not self.placements.active_placement(line["tre"], last_day):
                continue  # Trẻ đã không còn đi học trước ngày hiệu lực: không cần ghi thêm biến động.
            placement = self.placements.add(
                tre=line["tre"], lop=group, loai=PLACEMENT_KIND[kind], tu_ngay=record["ngay_hieu_luc"],
                den_ngay=None, dien_di_hoc=int(group is not None), luc_ghi=actor.stamp, quyet_dinh=PENDING,
                nguoi_lap=record["nguoi_lap"],
                ly_do=f"{kind} theo hồ sơ mở lớp {record['ma']}" + (f": {line['ghi_chu']}" if line["ghi_chu"] else ""))
            self.placement_service.approval.decide(actor, placement, APPROVED)
            self.openings.update_line(line["id"], xepLop=placement)
        self.openings.update(record["id"], luc_kich_hoat=actor.stamp)
        self.events.publish(SourceDataChanged("D3", "Mở lớp năm học"))
        return True

    # ClassOpeningRecorder
    def homeroom_decided(self, actor, groups):
        for record in self.openings.waiting_for_homeroom(groups):
            self.activate_if_ready(actor, record)

    def awaiting_opening(self, group):
        return self.openings.not_operating(group)


ACTIONS = [
    action("05", "opening", "Lập hồ sơ mở lớp năm học", "vp", "openings.create", ("ma", "Mã hồ sơ mở lớp"),
           ("ma_lop", "Mã lớp mới"), ("nam_hoc", "Năm học"), ("nhom_tuoi", "Nhóm tuổi"),
           ("chi_tieu", "Chỉ tiêu", "number"), ("ngay_hieu_luc", "Ngày hiệu lực", "date"),
           ("lopNguon?", "ID lớp năm trước cùng khóa", "number"),
           ("gvcn?", "ID GVCN đề xuất (mặc định GVCN lớp năm trước)", "number"),
           ("ly_do?", "Lý do khi đổi GVCN so với lớp năm trước")),
    action("05", "opening_line", "Xử lý trẻ trong danh sách chuyển tiếp", "vp", "openings.edit_line",
           id_field("ID dòng chuyển tiếp"), ("xu_ly", "Cách xử lý", LINE_KINDS), ("lopDich?", "ID lớp đích", "number"),
           ("ghi_chu?", "Căn cứ")),
    action("05", "opening_submit", "Trình mở lớp và GVCN", "vp", "openings.submit", id_field("ID hồ sơ mở lớp")),
    action("05", "opening_decide", "Quyết định mở lớp", BGH, "openings.decide", id_field("ID hồ sơ mở lớp"), DECISION,
           ("so_quyet_dinh?", "Số quyết định"), ("y_kien?", "Ý kiến khi trả lại")),
]
