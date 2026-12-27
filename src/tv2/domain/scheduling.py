"""NV05 - Phương án phân công, dạy thay và đơn nghỉ ngắn ngày (UC-05, UC-06)."""
from ...shared.dates import next_day, to_date, weekdays_between
from ...shared.errors import BusinessRuleViolation, allowed, rule, valid
from ...shared.immutable import immutable, read_only
from ...shared.statuses import ApprovalStatus

ROLES = ("Chủ nhiệm", "Phụ lớp", "Dạy thay")
HOMEROOM = "Chủ nhiệm"
SUBSTITUTE = "Dạy thay"
CONFLICT_WARNING = "Dòng GVCN đang trùng lịch giáo viên hoặc trùng chủ nhiệm; xử lý tại MH-07 trước khi BGH duyệt."


@immutable
class AssignmentLine:
    """Một dòng phân công: giờ kết thúc sau giờ bắt đầu, ngày cuối nhập tính cả."""

    def __init__(self, data):
        rule(data["bat_dau"] < data["ket_thuc"], "Giờ kết thúc phải sau giờ bắt đầu.")
        valid(not data.get("den_ngay") or data["den_ngay"] >= data["tu_ngay"], "Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        values = dict(data)
        if data.get("den_ngay"):
            values["den_ngay"] = next_day(data["den_ngay"])
        self.values = read_only(values)
        self.is_substitute = data["vai_tro"] == SUBSTITUTE

    def ensure_substitute_basis(self):
        """Dạy thay: không thuộc phương án, có dòng gốc, có ngày cuối, đúng một căn cứ vắng."""
        v = self.values
        rule(not v.get("phuongAn") and v.get("thayCho") and v.get("den_ngay")
             and bool(v.get("donNghi")) != bool(v.get("bienDong")),
             "Dạy thay cần dòng gốc và đúng một căn cứ vắng.")

    def ensure_plan_line(self, plan, actor_id):
        v = self.values
        rule(plan["trang_thai"] == ApprovalStatus.DRAFT and plan["nguoi_lap"] == actor_id,
             "Chỉ người lập được thêm dòng cho phương án nháp.")
        rule(v["tu_ngay"] >= plan["ngay_hieu_luc"] and not any(v.get(k) for k in ("thayCho", "donNghi", "bienDong")),
             "Dòng phương án phải thuộc ngày hiệu lực và không dùng căn cứ dạy thay.")

    def ensure_replaces(self, old):
        v = self.values
        rule(old["lop"] == v["lop"] and old["tu_ngay"] < v["tu_ngay"]
             and (not old["den_ngay"] or v["tu_ngay"] <= old["den_ngay"]), "Sai dòng phân công cần thay.")

    @staticmethod
    def carries_over(old, staff, start):
        """GVCN theo khóa: dòng Chủ nhiệm cũ của cùng giáo viên còn phủ ngày lớp mới bắt đầu thì kết thúc ở ngày đó.

        Dòng đã kết thúc trước ngày bắt đầu thì không thay (trigger duyệt sẽ kéo dài nhầm dòng cũ).
        """
        return bool(old and old["vai_tro"] == HOMEROOM and old["giaoVien"] == staff and old["tu_ngay"] < start
                    and (old["den_ngay"] is None or start <= old["den_ngay"]))


class TeachingPost:
    """Điều kiện của một dòng phân công tại ngày bắt đầu: người đủ điều kiện, lớp đang hoạt động (QT-PC-01)."""

    @staticmethod
    def ensure_open(name, obstacle, class_open, day):
        rule(obstacle is None, f"{name} {obstacle}, chưa đủ điều kiện đứng lớp từ {day}.", "giaoVien")
        rule(class_open, f"Lớp không hoạt động vào ngày {day}.", "lop")


class HomeroomChange:
    """Đổi GVCN dài hạn (nghỉ việc, nghỉ kéo dài, chưa rõ ngày trở lại): BGH duyệt kèm lý do, người bàn giao, ngày hiệu lực.

    Vắng có thời hạn thì giữ GVCN và dạy thay (đơn nghỉ ngắn hoặc tạm nghỉ). Khoảng một tháng đến một học kỳ
    là mốc tham khảo để BGH xem xét, không phải điều kiện chặn.
    """

    SHORT_LEAVE_HINT = ("GVCN hiện tại đang nghỉ ngắn ngày đã duyệt: nếu dự kiến quay lại, giữ GVCN và lập dạy thay. "
                        "Đổi GVCN dài hạn thường xét khi vắng từ khoảng một tháng đến một học kỳ.")

    @staticmethod
    def ensure_valid(current, staff, start, today):
        rule(start >= today, "Ngày hiệu lực đổi GVCN phải từ ngày nghiệp vụ trở đi.")
        rule(current, "Lớp chưa có GVCN đã duyệt tại ngày hiệu lực.")
        rule(current["giaoVien"] != staff, "Giáo viên mới trùng GVCN hiện tại.")


class AssignmentPlan:
    """Phương án: chỉ người lập trình, phải có dòng; trả lại phải có ý kiến."""

    @staticmethod
    def ensure_submittable(plan, actor_id, has_lines):
        allowed(plan["nguoi_lap"] == actor_id, "Chỉ người lập được trình.")
        rule(has_lines, "Phương án chưa có dòng.")

    @staticmethod
    def ensure_no_conflict(line, conflicts):
        """Chặn dòng trùng lịch, nêu lớp và ca đang trùng (QT-PC-02)."""
        if conflicts:
            other = conflicts[0]
            raise BusinessRuleViolation(AssignmentPlan.conflict_text(line, other),
                                        field="giaoVien" if other["giaoVien"] == line["giaoVien"] else "lop")

    @staticmethod
    def conflict_text(line, other):
        shift = f"lớp {other['ma_lop']}, ca {other['ca']} ({other['bat_dau']}–{other['ket_thuc']})"
        if other["giaoVien"] == line["giaoVien"]:
            return f"Trùng ca: {other['ho_ten']} đã được phân công {shift}."
        return f"Trùng chủ nhiệm: {shift} đã có {other['ho_ten']}."

    @staticmethod
    def awaits_swap(line, other, plan):
        """Hai lớp đổi GVCN cho nhau: dòng nhập trước luôn trùng lịch cũ của người đó ở lớp kia, tới khi dòng
        thay ở lớp kia được thêm vào cùng phương án. Dòng này được lưu kèm cảnh báo, trình duyệt sẽ kiểm lại."""
        return bool(line["vai_tro"] == HOMEROOM == other["vai_tro"] and line.get("thayThe")
                    and other["giaoVien"] == line["giaoVien"] and other["phuongAn"] != plan
                    and other["tu_ngay"] < line["tu_ngay"])


@immutable
class LeaveRequest:
    """Đơn nghỉ ngắn: từ 1 đến giới hạn ngày làm việc (mặc định 5), tính cả ngày cuối."""

    def __init__(self, start, last_day, limit):
        message = f"Đơn nghỉ ngắn tối đa {limit} ngày làm việc."
        rule(to_date(start) <= to_date(last_day), message)
        self.working_days = weekdays_between(start, next_day(last_day))
        rule(0 < self.working_days <= limit, message)
        self.start, self.end, self.limit = start, next_day(last_day), limit

    def ensure_short_in_total(self, others, has_working_day):
        """Các đơn liền nhau tính là một lần nghỉ: từ 6 ngày làm việc liên tục là tạm nghỉ (QT-NS-03).

        others: các đơn khác của cùng người, không chồng nhau. has_working_day(từ, đến không tính) cho biết
        giữa hai đơn có ngày làm việc nào không; chỉ có cuối tuần hoặc ngày nghỉ của trường thì vẫn là liền nhau.
        """
        total, start, end = self.working_days, self.start, self.end
        ordered = sorted(others, key=lambda row: row["tu_ngay"])
        for row in reversed(ordered):
            if row["tu_ngay"] < self.start:
                if has_working_day(row["den_ngay"], start):
                    break
                total, start = total + weekdays_between(row["tu_ngay"], row["den_ngay"]), row["tu_ngay"]
        for row in ordered:
            if row["tu_ngay"] >= self.end:
                if has_working_day(end, row["tu_ngay"]):
                    break
                total, end = total + weekdays_between(row["tu_ngay"], row["den_ngay"]), row["den_ngay"]
        rule(total <= self.limit, f"Cộng các đơn liền nhau là {total} ngày làm việc. Nghỉ liên tục từ {self.limit + 1} "
             "ngày làm việc phải ghi tạm nghỉ tại MH-06.")
