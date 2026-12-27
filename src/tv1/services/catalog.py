"""F1.0 - Dịch vụ danh mục, lớp, miễn giảm (MH-02) và cấu hình vận hành (MH-03)."""
from datetime import date

from ...shared.approval import ApprovalWorkflow
from ...shared.commands import (APPROVED, BGH, CHILD, DECISION, DRAFT, END, PENDING, REASON, START, FieldSpec, action, id_field)
from ...shared.dates import next_day
from ...shared.errors import StaleState, rule
from ...shared.reporting import DEPARTMENT_NAMES, METRIC_DEPARTMENTS, scope_code
from ..domain.catalog import (CATALOG_KINDS, CLASS_ACTIVE, REPORT_KIND, UNDECIDED, CatalogPolicy, ClassTerm,
                              OperatingConfig, ReportKind, WaiverRequest)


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


class CalendarImpact:
    """Ảnh hưởng của việc đổi lịch nghỉ hoặc cấu hình: ngày lớp đã khóa (TV1) và kỳ đã tạm thu tiền ăn (TV2)."""

    def __init__(self, catalog, fees):
        self.catalog, self.fees = catalog, fees

    def warning(self, start, end):
        locked, prepaid = self.catalog.locked_days(start, end), self.fees.prepaid_periods(start, end)
        return f"Ảnh hưởng {locked} ngày lớp đã khóa và {prepaid} kỳ đã lập tạm thu tiền ăn." if locked or prepaid else ""

    def confirm(self, start, end, confirmation):
        """Trả về lời cảnh báo; có ảnh hưởng thì bắt buộc người dùng xác nhận đã đối chiếu."""
        warning = self.warning(start, end)
        rule(not warning or confirmation == "Đã đối chiếu", warning)
        return warning


class CatalogService:
    def __init__(self, catalog, class_cap, enrollment, fees, teaching):
        self.catalog, self.class_cap, self.enrollment = catalog, class_cap, enrollment
        self.fees, self.teaching = fees, teaching
        self.impact = CalendarImpact(catalog, fees)
        self.waivers = WaiverApproval(catalog)

    def create_entry(self, actor, data):
        CatalogPolicy.ensure_can_create(actor.is_management, actor.role, data["loai"])
        if data["loai"] == "Biểu phí":
            FieldSpec("gia_tri", "Đơn giá", "count").clean(data["gia_tri"])
            data = dict(data, ma=data["ma"].upper())
        elif data["loai"] == "Nhóm tuổi":
            ClassTerm(FieldSpec("gia_tri", "Trần nhóm tuổi", "number").clean(data["gia_tri"]), self.class_cap)
        rule(not data.get("den_ngay") or data["tu_ngay"] <= data["den_ngay"],
             "Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        if data["loai"] == REPORT_KIND:
            ReportKind.ensure_complete(data)
            data = dict(data, pham_vi=scope_code(self.enrollment, data["pham_vi"]))
        values = dict(data, den_ngay=entry_end(data))
        values["phien"] = self.catalog.next_revision(data["loai"], data["ma"])
        return {"id": self.catalog.add_entry(**values)}

    def submit_entry(self, actor, data):
        row = self.catalog.entry(data["id"])
        CatalogPolicy.ensure_can_submit(actor.is_management, row["loai"])
        self._move(row, DRAFT, PENDING)
        return {"id": row["id"]}

    def approve_entry(self, actor, data):
        row = self.catalog.entry(data["id"])
        if row["trang_thai"] != PENDING:
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        if row["loai"] == "Biểu phí":
            FieldSpec("gia_tri", "Đơn giá", "count").clean(row["gia_tri"])
        if row["loai"] == "Lịch nghỉ":
            end = row["den_ngay"] or next_day(row["tu_ngay"])
            rule(not self.catalog.holiday_overlap(row["tu_ngay"], end, row["id"], approved_only=True),
                 "Lịch nghỉ chồng ngày đã duyệt.")
            self.impact.confirm(row["tu_ngay"], end, data.get("xac_nhan"))
        rule(not self.catalog.overlap(row), "Danh mục trùng hoặc chồng khoảng hiệu lực. Kết thúc phiên trước khi duyệt.")
        self._move(row, PENDING, APPROVED)
        return {"id": row["id"]}

    def end_entry(self, actor, data):
        row = self.catalog.entry(data["id"])
        end = data["den_ngay"]
        rule(row["trang_thai"] == APPROVED and end >= actor.day and end > row["tu_ngay"]
             and (not row["den_ngay"] or end < row["den_ngay"]), "Chọn ngày ngừng áp dụng hợp lệ.")
        rule(not self._referenced(row, end), "Danh mục còn tham chiếu hiệu lực sau ngày ngừng.")
        if row["loai"] == "Lịch nghỉ":
            self.impact.confirm(end, row["den_ngay"], data.get("xac_nhan"))
        self.catalog.end_entry(row["id"], end)
        return {"id": row["id"]}

    def cancel_entry(self, actor, data):
        row = self.catalog.entry(data["id"])
        CatalogPolicy.ensure_can_create(actor.is_management, actor.role, row["loai"])
        rule(row["trang_thai"] == DRAFT and not self._referenced(row),
             "Chỉ hủy nháp chưa có tham chiếu.")
        self.catalog.delete_entry(row["id"])
        return {"id": row["id"]}

    def _referenced(self, row, end=None):
        """Danh mục đã được dùng: trong phần TV1, hoặc biểu phí đã lập khoản thu ở NV06."""
        return self.catalog.entry_referenced(row, end) or self.fees.fee_in_use(row["id"], end)

    def _class_in_use(self, group, start=None, until=None):
        return self.catalog.class_has_activity(group, start, until) or self.teaching.class_assigned(group, start, until)

    def _move(self, row, expected, status):
        if row["trang_thai"] != expected:
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        self.catalog.set_entry_status(row["id"], status)

    def create_class(self, actor, data):
        year, age, end = self._class_bounds(data["nam_hoc"], data["nhom_tuoi"], data)
        term = ClassTerm(data["chi_tieu"], min(int(age["gia_tri"]), self.class_cap))
        group = self.catalog.add_class(data["ma"], year, age)
        term_id = self.catalog.add_class_term(group, term.target, data["tu_ngay"], end)
        return {"id": group, "term": term_id}

    def _class_bounds(self, year_code, age_code, data):
        start = data["tu_ngay"]
        age_code = {"Mầm": "3-4 tuổi", "Chồi": "4-5 tuổi", "Lá": "5-6 tuổi"}.get(age_code, age_code)
        year = self.catalog.class_reference("Năm học", year_code, start)
        age = self.catalog.class_reference("Nhóm tuổi", age_code, start)
        rule(year and age and age["gia_tri"].isascii() and age["gia_tri"].isdigit(),
             "Chọn mã năm học và nhóm tuổi đã duyệt, còn hiệu lực.")
        rule(not data.get("den_ngay") or data["den_ngay"] >= start, "Khoảng hiệu lực lớp không hợp lệ.")
        limits = [row["den_ngay"] for row in (year, age) if row["den_ngay"]]
        end = next_day(data["den_ngay"]) if data.get("den_ngay") else (min(limits) if limits else None)
        rule(not limits or end <= min(limits), "Hiệu lực lớp vượt năm học hoặc nhóm tuổi.")
        return year, age, end

    def revise_class(self, actor, data):
        group = self.catalog.class_record(data["lop"])
        rule(data["tu_ngay"] >= actor.day, "Chọn ngày hiệu lực từ ngày nghiệp vụ trở đi.")
        _, age, end = self._class_bounds(group["nam_hoc"], group["nhom_tuoi"], data)
        term = ClassTerm(data["chi_tieu"], min(int(age["gia_tri"]), self.class_cap))
        return {"id": self.catalog.add_class_term(group["id"], term.target, data["tu_ngay"], end)}

    def approve_class(self, actor, data, from_opening=False):
        term = self.catalog.class_term(data["id"])
        rule(term["quyet_dinh"] == UNDECIDED, "Lớp đã có quyết định.")
        ClassTerm.ensure_decision_number(data["quyet_dinh"])
        rule(from_opening or not self.catalog.term_in_opening(term["id"]),
             "Lớp này duyệt cùng hồ sơ mở lớp năm học ở MH-05.")
        group = self.catalog.class_record(term["lop"])
        year = self.catalog.class_reference("Năm học", group["nam_hoc"], term["tu_ngay"])
        age = self.catalog.class_reference("Nhóm tuổi", group["nhom_tuoi"], term["tu_ngay"])
        rule(year and age and all(not row["den_ngay"] or (term["den_ngay"] and term["den_ngay"] <= row["den_ngay"])
                                 for row in (year, age)), "Danh mục năm học hoặc nhóm tuổi không phủ hiệu lực lớp.")
        ClassTerm(term["chi_tieu"], min(int(age["gia_tri"]), self.class_cap))
        rule(self.catalog.peak_class_size(term["lop"], term["tu_ngay"], term["den_ngay"]) <= term["chi_tieu"],
             "Chỉ tiêu thấp hơn sĩ số đã xếp hoặc đang chờ xếp.")
        for previous in self.catalog.overlapping_terms(term):
            rule(previous["tu_ngay"] < term["tu_ngay"] and term["tu_ngay"] >= actor.day,
                 "Khoảng hiệu lực chồng một phiên lớp khác.")
            # Nếu chỉ tiêu mới chỉ dùng trong một phần kỳ, giữ lại chỉ tiêu cũ cho phần kỳ sau đó.
            limits = [row["den_ngay"] for row in (previous, year, age) if row["den_ngay"]]
            tail_end = min(limits) if limits else None
            tail_start = term["den_ngay"]
            self.catalog.end_class_term(previous["id"], term["tu_ngay"])
            if tail_start and (not tail_end or tail_start < tail_end):
                tail = self.catalog.add_class_term(term["lop"], previous["chi_tieu"], tail_start, tail_end)
                self.catalog.approve_class_term(tail, previous["quyet_dinh"])
        self.catalog.approve_class_term(data["id"], data["quyet_dinh"])
        return {"id": data["id"]}

    def end_class(self, actor, data):
        term = self.catalog.class_term(data["id"])
        end = data["den_ngay"]
        rule(term["trang_thai"] == CLASS_ACTIVE and end >= actor.day and end > term["tu_ngay"]
             and (not term["den_ngay"] or end < term["den_ngay"]), "Chọn ngày ngừng lớp hợp lệ.")
        rule(not self._class_in_use(term["lop"], end, term["den_ngay"]),
             "Lớp còn xếp lớp, phân công hoặc ngày lớp sau mốc ngừng.")
        self.catalog.end_class_term(term["id"], end)
        return {"id": term["id"]}

    def cancel_class(self, actor, data):
        term = self.catalog.class_term(data["id"])
        rule(not self.catalog.term_in_opening(term["id"]), "Lớp này thuộc hồ sơ mở lớp năm học ở MH-05.")
        rule(term["quyet_dinh"] == UNDECIDED and (self.catalog.other_class_terms(term)
             or not self._class_in_use(term["lop"])), "Chỉ hủy nháp chưa có tham chiếu.")
        self.catalog.delete_class_term(term)
        return {"id": term["id"]}

    def submit_waiver(self, actor, data):
        kind = self.catalog.entry(data["loai"])
        rule(kind["tu_ngay"] <= actor.day and (not kind["den_ngay"] or actor.day < kind["den_ngay"]),
             "Loại miễn giảm không có hiệu lực trong ngày nghiệp vụ.")
        request = WaiverRequest(kind, data.get("muc_tien"), data.get("ty_le"),
                                data["tu_ky"], data.get("den_ky"))
        return {"id": self.catalog.add_waiver(
            tre=data["tre"], loai=data["loai"], muc_tien=request.amount, ty_le=request.percent,
            khoan_ap_dung=data["khoan_ap_dung"], can_cu=data["can_cu"], tu_ky=request.first_month,
            den_ky=request.end_month, nguoi_lap=actor.id, trang_thai=PENDING)}

    def decide_waiver(self, actor, data):
        return self.waivers.decide(actor, data["id"], data["quyet_dinh"])

    def revoke_waiver(self, actor, data):
        row = self.catalog.waiver(data["id"])
        rule(row["trang_thai"] == APPROVED, "Chỉ thu hồi đơn đã duyệt.")
        self.catalog.revoke_waiver(row["id"], actor.id, actor.stamp, data["ly_do"])
        return {"id": row["id"]}


def entry_end(data):
    last = data.get("den_ngay")
    if last or data["loai"] == "Lịch nghỉ":
        return next_day(last or data["tu_ngay"])
    return None


CONFIG_TIMES = {"don_tu": "Bắt đầu đón", "don_den": "Kết thúc đón", "tra_tu": "Bắt đầu trả", "tra_den": "Kết thúc trả",
                "ban_giao": "Bàn giao sáng", "khoa_ngay": "Khóa ngày", "chot_sang": "Chốt sáng",
                "chot_trua": "Chốt trưa", "chot_xe": "Chốt xế"}
MEALS = (("sang", "sáng"), ("trua", "trưa"), ("xe", "xế"))


class OperatingService:
    def __init__(self, catalog, fees):
        self.catalog, self.impact = catalog, CalendarImpact(catalog, fees)

    def configure(self, actor, data):
        data = dict(data)
        confirmation = data.pop("xac_nhan", None)
        OperatingConfig(data)
        last = self.catalog.latest_config()
        requested = data["tu_ngay"]
        recorded = self.catalog.last_configured_school_day(requested)
        if recorded:
            holidays = self.catalog.holidays()
            effective = next_day(recorded)
            while date.fromisoformat(effective).weekday() >= 5 or any(
                start <= effective < (end or next_day(start)) for start, end in holidays
            ):
                effective = next_day(effective)
            data["tu_ngay"] = effective
        revision, close_previous = OperatingConfig.next_revision(data["tu_ngay"], last)
        warning = self.impact.confirm(data["tu_ngay"], None, confirmation)
        if close_previous:
            self.catalog.close_config(last["id"], data["tu_ngay"])
        moved = f"Ngày hiệu lực được dời sang {data['tu_ngay']} để giữ cấu hình ngày đã ghi." if recorded else ""
        return {"id": self.catalog.add_config(**data, phien=revision, nguoi_duyet=actor.id),
                "warning": " ".join(filter(None, (moved, warning)))}


CONFIRM_IMPACT = ("xac_nhan?", "Xác nhận đã đối chiếu ảnh hưởng", ("Đã đối chiếu",))
STOP_DATE = ("den_ngay", "Ngừng từ ngày", "date")

ACTIONS = [
    action("02", "catalog", "Lập mục danh mục", BGH + " kt", "catalog.create_entry",
           ("loai", "Loại", CATALOG_KINDS), ("ma", "Mã"), ("gia_tri", "Giá trị"), START, END,
           ("chi_tieu?", "Chỉ tiêu báo cáo", tuple(METRIC_DEPARTMENTS)),
           ("bo_phan?", "Bộ phận lập", DEPARTMENT_NAMES),
           ("pham_vi?", "Phạm vi (mã lớp hoặc Toàn trường)"), ("ky?", "Kỳ báo cáo", "month"),
           ("han_gui?", "Hạn gửi", "date")),
    action("02", "class", "Lập lớp", "vp bgh deputy", "catalog.create_class", ("ma", "Mã lớp"),
           ("nam_hoc", "Năm học"), ("nhom_tuoi", "Nhóm tuổi"), ("chi_tieu", "Chỉ tiêu", "number"), START, END),
    action("02", "class_approve", "Duyệt hiệu lực lớp", BGH, "catalog.approve_class", id_field("ID hiệu lực lớp"),
           ("quyet_dinh", "Số quyết định")),
    action("02", "catalog_submit", "Trình mục danh mục", "bgh deputy kt", "catalog.submit_entry",
           id_field("ID mục danh mục")),
    action("02", "catalog_approve", "Duyệt mục danh mục", BGH, "catalog.approve_entry", id_field("ID mục danh mục"),
           CONFIRM_IMPACT),
    action("02", "catalog_end", "Ngừng áp dụng danh mục", BGH, "catalog.end_entry", id_field("ID mục danh mục"),
           STOP_DATE, CONFIRM_IMPACT),
    action("02", "catalog_cancel", "Hủy nháp danh mục", BGH + " kt", "catalog.cancel_entry", id_field("ID mục danh mục")),
    action("02", "class_revise", "Lập kỳ chỉ tiêu mới", "vp " + BGH, "catalog.revise_class",
           ("lop", "ID lớp", "number"), ("chi_tieu", "Chỉ tiêu", "number"), START, END),
    action("02", "class_end", "Ngừng lớp", BGH, "catalog.end_class", id_field("ID hiệu lực lớp"), STOP_DATE),
    action("02", "class_cancel", "Hủy hiệu lực lớp nháp", "vp " + BGH, "catalog.cancel_class", id_field("ID hiệu lực lớp")),
    action("02", "waiver", "Trình miễn giảm theo trẻ", "kt", "catalog.submit_waiver", CHILD,
           ("loai", "ID loại miễn giảm", "number"), ("muc_tien?", "Mức tiền", "number"),
           ("ty_le?", "Tỷ lệ %", "number"), ("khoan_ap_dung", "Loại khoản", ("Học phí", "Tạm thu tiền ăn")),
           ("can_cu", "Căn cứ"), ("tu_ky", "Từ kỳ", "month"), ("den_ky?", "Đến hết kỳ", "month")),
    action("02", "waiver_decide", "Quyết định miễn giảm", BGH, "catalog.decide_waiver",
           id_field("ID đơn miễn giảm"), DECISION),
    action("02", "waiver_revoke", "Thu hồi miễn giảm", BGH, "catalog.revoke_waiver", id_field("ID đơn miễn giảm"), REASON),
    action("03", "config", "Áp dụng phiên cấu hình mới", BGH, "operating.configure", START, CONFIRM_IMPACT,
           *((key, label, "time") for key, label in CONFIG_TIMES.items()),
           *((f"nguon_{meal}", f"Nguồn bữa {label}", ("Có mặt tại mốc chốt", "Bản bàn giao")) for meal, label in MEALS),
           *((f"dinh_muc_{meal}", f"Định mức bữa {label}") for meal, label in MEALS)),
]
