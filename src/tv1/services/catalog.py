"""F1.0 - Dịch vụ danh mục, lớp, miễn giảm (MH-02) và cấu hình vận hành (MH-03)."""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import (APPROVED, BGH, CHILD, DECISION, DRAFT, END, PENDING, START, action, id_field)
from ...shared.dates import next_day
from ...shared.errors import StaleState, rule
from ..domain.catalog import CATALOG_KINDS, CatalogPolicy, ClassTerm, OperatingConfig, WaiverRequest


class WaiverApproval(ApprovalWorkflow):
    """Duyệt miễn giảm: người lập không tự duyệt; từ chối không bắt buộc lý do."""

    reject_needs_reason = False

    def __init__(self, catalog):
        self.catalog = catalog

    def load(self, record_id):
        return self.catalog.waiver(record_id)

    def creators(self, record):
        return (record["nguoi_lap"],)

    def save(self, actor, record, status, reason):
        self.catalog.decide_waiver(record["id"], status, actor.id, actor.stamp)


class CatalogService:
    def __init__(self, catalog, class_cap):
        self.catalog, self.class_cap = catalog, class_cap
        self.waivers = WaiverApproval(catalog)

    def create_entry(self, actor, data):
        CatalogPolicy.ensure_can_create(actor.is_management, actor.role, data["loai"])
        values = dict(data, den_ngay=next_day(data["den_ngay"]) if data.get("den_ngay") else None)
        values["phien"] = self.catalog.next_revision(data["loai"], data["ma"])
        return {"id": self.catalog.add_entry(**values)}

    def submit_entry(self, actor, data):
        row = self.catalog.entry(data["id"])
        CatalogPolicy.ensure_can_submit(actor.is_management, row["loai"])
        self._move(row, DRAFT, PENDING)
        return {"id": row["id"]}

    def approve_entry(self, actor, data):
        row = self.catalog.entry(data["id"])
        self.catalog.close_overlapping(row)
        self._move(row, PENDING, APPROVED)
        return {"id": row["id"]}

    def _move(self, row, expected, status):
        if row["trang_thai"] != expected:
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        self.catalog.set_entry_status(row["id"], status)

    def create_class(self, actor, data):
        term = ClassTerm(data["chi_tieu"], self.class_cap)
        group = self.catalog.add_class(data["ma"], data["nam_hoc"], data["nhom_tuoi"])
        self.catalog.add_class_term(group, term.target, data["tu_ngay"],
                                    next_day(data["den_ngay"]) if data.get("den_ngay") else None)
        return {"id": group}

    def approve_class(self, actor, data):
        rule(self.catalog.class_term(data["id"])["quyet_dinh"] == "Chưa duyệt", "Lớp đã có quyết định.")
        self.catalog.approve_class_term(data["id"], data["quyet_dinh"])
        return {"id": data["id"]}

    def submit_waiver(self, actor, data):
        request = WaiverRequest(self.catalog.entry(data["loai"]), data.get("muc_tien"), data.get("ty_le"),
                                data["tu_ky"], data.get("den_ky"))
        return {"id": self.catalog.add_waiver(
            tre=data["tre"], loai=data["loai"], muc_tien=request.amount, ty_le=request.percent,
            khoan_ap_dung=data["khoan_ap_dung"], can_cu=data["can_cu"], tu_ky=request.first_month,
            den_ky=request.end_month, nguoi_lap=actor.id, trang_thai=PENDING)}

    def decide_waiver(self, actor, data):
        return self.waivers.decide(actor, data["id"], data["quyet_dinh"])


CONFIG_TIMES = {"don_tu": "Bắt đầu đón", "don_den": "Kết thúc đón", "tra_tu": "Bắt đầu trả", "tra_den": "Kết thúc trả",
                "ban_giao": "Bàn giao sáng", "khoa_ngay": "Khóa ngày", "chot_sang": "Chốt sáng",
                "chot_trua": "Chốt trưa", "chot_xe": "Chốt xế"}
MEALS = (("sang", "sáng"), ("trua", "trưa"), ("xe", "xế"))


class OperatingService:
    def __init__(self, catalog):
        self.catalog = catalog

    def configure(self, actor, data):
        OperatingConfig(data)
        last = self.catalog.latest_config()
        revision, close_previous = OperatingConfig.next_revision(data["tu_ngay"], last)
        if close_previous:
            self.catalog.close_config(last["id"], data["tu_ngay"])
        return {"id": self.catalog.add_config(**data, phien=revision, nguoi_duyet=actor.id)}


ACTIONS = [
    action("02", "catalog", "Lập mục danh mục", "bgh deputy vp kt", "catalog.create_entry",
           ("loai", "Loại", CATALOG_KINDS), ("ma", "Mã"), ("gia_tri", "Giá trị"), START, END),
    action("02", "class", "Lập lớp", "vp bgh deputy", "catalog.create_class", ("ma", "Mã lớp"),
           ("nam_hoc", "Năm học"), ("nhom_tuoi", "Nhóm tuổi"), ("chi_tieu", "Chỉ tiêu", "number"), START, END),
    action("02", "class_approve", "Duyệt hiệu lực lớp", BGH, "catalog.approve_class", id_field("ID hiệu lực lớp"),
           ("quyet_dinh", "Số quyết định")),
    action("02", "catalog_submit", "Trình mục danh mục", "bgh deputy kt", "catalog.submit_entry",
           id_field("ID mục danh mục")),
    action("02", "catalog_approve", "Duyệt mục danh mục", BGH, "catalog.approve_entry", id_field("ID mục danh mục")),
    action("02", "waiver", "Trình miễn giảm theo trẻ", "kt", "catalog.submit_waiver", CHILD,
           ("loai", "ID loại miễn giảm", "number"), ("muc_tien?", "Mức tiền", "number"),
           ("ty_le?", "Tỷ lệ %", "number"), ("khoan_ap_dung", "Loại khoản", ("Học phí", "Tạm thu tiền ăn")),
           ("can_cu", "Căn cứ"), ("tu_ky", "Từ kỳ", "month"), ("den_ky?", "Đến hết kỳ", "month")),
    action("02", "waiver_decide", "Quyết định miễn giảm", BGH, "catalog.decide_waiver",
           id_field("ID đơn miễn giảm"), DECISION),
    action("03", "config", "Áp dụng phiên cấu hình mới", BGH, "operating.configure", START,
           *((key, label, "time") for key, label in CONFIG_TIMES.items()),
           *((f"nguon_{meal}", f"Nguồn bữa {label}", ("Có mặt tại mốc chốt", "Bản bàn giao")) for meal, label in MEALS),
           *((f"dinh_muc_{meal}", f"Định mức bữa {label}") for meal, label in MEALS)),
]
