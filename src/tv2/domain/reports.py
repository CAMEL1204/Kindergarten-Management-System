"""NV09 - Phiên bản báo cáo bộ phận, ảnh chụp nguồn và cờ "Cần cập nhật" (UC-09 BC).

Mỗi lần gửi chụp lại điều kiện lọc và phiên của từng dòng nguồn. Khi nguồn đổi
sau khi đã duyệt, chạy lại điều kiện là biết dòng nào mới khớp, không còn khớp
hay đổi phiên (QT-BC-04). Gửi xong là khóa, sửa phải thành phiên mới (QT-BC-03);
người lập chỉ lấy số liệu trong phạm vi của mình (QT-BC-02); gửi sau hạn được đánh dấu trễ (QT-BC-06).
"""
from ...shared.errors import allowed, rule

DEPARTMENTS = {"vp": ("Giáo vụ", "SS"), "kt": ("Kế toán", "THU"), "bep": ("Bếp", "SUAT"),
               "gv": ("Giáo viên", "CC"), "gv2": ("Giáo viên", "CC"), "gv3": ("Giáo viên", "CC")}
SCHOOL_WIDE = "Toàn trường"
DRAFT, SENT, APPROVED, NEEDS_UPDATE, REVISE = "Nháp", "Đã gửi", "Đã duyệt", "Cần cập nhật", "Yêu cầu bổ sung"
METRIC_NAMES = {"SS": "Sĩ số", "CC": "Chuyên cần", "THU": "Thu học phí", "SUAT": "Suất ăn"}
METRICS = tuple(METRIC_NAMES)


def report_title(metric, scope):
    return f"{METRIC_NAMES.get(metric, metric)} · {scope if scope == SCHOOL_WIDE else 'Lớp ' + scope}"


class ReportScope:
    """Bộ phận chỉ lập chỉ tiêu của mình; giáo viên chỉ lập theo lớp được giao."""

    def __init__(self, role, is_teacher):
        self.department, self.metric = DEPARTMENTS[role]
        self.is_teacher = is_teacher

    def ensure_matches(self, report):
        allowed((report["bo_phan"], report["loai"]) == (self.department, self.metric),
                "Loại báo cáo ngoài phạm vi bộ phận.")
        if report["pham_vi"] == SCHOOL_WIDE:
            allowed(not self.is_teacher, "Giáo viên lập báo cáo theo lớp.")


class ReportVersioning:
    """Nháp được sửa ghi chú; phiên đã gửi phải chờ duyệt; phiên đã duyệt sinh phiên mới."""

    @staticmethod
    def next_step(last, actor_id):
        """'new' (tạo phiên 1 hoặc phiên kế tiếp) hoặc 'edit' (sửa nháp hiện có)."""
        if not last:
            return "new"
        allowed(last["nguoiLap"] == actor_id, "Báo cáo thuộc người lập khác.")
        rule(last["trang_thai"] != SENT, "Phiên đang chờ duyệt.")
        return "edit" if last["trang_thai"] == DRAFT else "new"

    @staticmethod
    def ensure_sendable(version, actor_id):
        allowed(version["nguoiLap"] == actor_id, "Chỉ người lập được gửi.")
        rule(version["trang_thai"] == DRAFT, "Chỉ gửi bản nháp.")

    @staticmethod
    def is_late(day, deadline):
        return int(bool(deadline and day > deadline))


class SnapshotDiff:
    """So ảnh chụp đã lưu với kết quả chạy lại điều kiện trên nguồn hiện tại."""

    @staticmethod
    def compare(criterion, saved_value, current_value, saved_sources, current_sources):
        return {"dieu_kien": criterion, "gia_tri_cu": saved_value, "gia_tri_hien_tai": current_value,
                "moi_khop": sorted(current_sources.keys() - saved_sources.keys()),
                "khong_con_khop": sorted(saved_sources.keys() - current_sources.keys()),
                "doi_phien": sorted(k for k in current_sources.keys() & saved_sources.keys()
                                    if current_sources[k] != saved_sources[k])}

    @staticmethod
    def is_stale(diff):
        return bool(diff) and (diff["gia_tri_cu"] != diff["gia_tri_hien_tai"]
                               or any(diff[key] for key in ("moi_khop", "khong_con_khop", "doi_phien")))
