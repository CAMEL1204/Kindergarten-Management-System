"""NV05 - Phương án phân công, dạy thay và đơn nghỉ ngắn ngày (UC-05, UC-06)."""
from ...shared.dates import next_day, to_date, weekdays_between
from ...shared.errors import allowed, rule, valid

ROLES = ("Chủ nhiệm", "Phụ lớp", "Dạy thay")
SUBSTITUTE = "Dạy thay"
DRAFT = "Nháp"


class AssignmentLine:
    """Một dòng phân công: giờ kết thúc sau giờ bắt đầu, ngày cuối nhập tính cả."""

    def __init__(self, data):
        rule(data["bat_dau"] < data["ket_thuc"], "Giờ kết thúc phải sau giờ bắt đầu.")
        valid(not data.get("den_ngay") or data["den_ngay"] >= data["tu_ngay"], "Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        self.values = dict(data)
        if data.get("den_ngay"):
            self.values["den_ngay"] = next_day(data["den_ngay"])
        self.is_substitute = data["vai_tro"] == SUBSTITUTE

    def ensure_substitute_basis(self):
        """Dạy thay: không thuộc phương án, có dòng gốc, có ngày cuối, đúng một căn cứ vắng."""
        v = self.values
        rule(not v.get("phuongAn") and v.get("thayCho") and v.get("den_ngay")
             and bool(v.get("donNghi")) != bool(v.get("bienDong")),
             "Dạy thay cần dòng gốc và đúng một căn cứ vắng.")

    def ensure_plan_line(self, plan, actor_id):
        v = self.values
        rule(plan["trang_thai"] == DRAFT and plan["nguoi_lap"] == actor_id,
             "Chỉ người lập được thêm dòng cho phương án nháp.")
        rule(v["tu_ngay"] >= plan["ngay_hieu_luc"] and not any(v.get(k) for k in ("thayCho", "donNghi", "bienDong")),
             "Dòng phương án phải thuộc ngày hiệu lực và không dùng căn cứ dạy thay.")

    def ensure_replaces(self, old):
        v = self.values
        rule(old["lop"] == v["lop"] and old["tu_ngay"] < v["tu_ngay"]
             and (not old["den_ngay"] or v["tu_ngay"] <= old["den_ngay"]), "Sai dòng phân công cần thay.")


class AssignmentPlan:
    """Phương án: chỉ người lập trình, phải có dòng; trả lại phải có ý kiến."""

    @staticmethod
    def ensure_submittable(plan, actor_id, has_lines):
        allowed(plan["nguoi_lap"] == actor_id, "Chỉ người lập được trình.")
        rule(has_lines, "Phương án chưa có dòng.")

    @staticmethod
    def ensure_no_conflict(conflict):
        rule(not conflict, "Trùng giáo viên/ca hoặc trùng chủ nhiệm.")


class LeaveRequest:
    """Đơn nghỉ ngắn: từ 1 đến giới hạn ngày làm việc (mặc định 5), tính cả ngày cuối."""

    def __init__(self, start, last_day, limit):
        message = f"Đơn nghỉ ngắn tối đa {limit} ngày làm việc."
        rule(to_date(start) <= to_date(last_day), message)
        self.working_days = weekdays_between(start, next_day(last_day))
        rule(0 < self.working_days <= limit, message)
        self.start, self.end = start, next_day(last_day)
