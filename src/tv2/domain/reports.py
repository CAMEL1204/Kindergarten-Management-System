"""NV09 - Phiên bản báo cáo bộ phận, ảnh chụp nguồn và cờ "Cần cập nhật" (UC-09 BC).

Mỗi lần gửi chụp lại điều kiện lọc và phiên của từng dòng nguồn. Khi nguồn đổi
sau khi đã duyệt, chạy lại điều kiện là biết dòng nào mới khớp, không còn khớp
hay đổi phiên (QT-BC-04). Gửi xong là khóa, sửa phải thành phiên mới (QT-BC-03);
người lập chỉ lấy số liệu trong phạm vi của mình (QT-BC-02); gửi sau hạn được đánh dấu trễ (QT-BC-06).
Bản nháp có ghi chú theo dòng và tệp minh chứng (YC-BC-01); gửi xong thì cả hai cũng khóa.
"""
import io
import struct
import unicodedata
import zipfile

from ...shared.errors import allowed, rule, valid
from ...shared.immutable import immutable
from ...shared.reporting import METRIC_DEPARTMENTS, SCHOOL_WIDE
from ...shared.statuses import StatusText

DEPARTMENTS = {"vp": "Giáo vụ", "kt": "Kế toán", "bep": "Bếp", "gv": "Giáo viên", "gv2": "Giáo viên", "gv3": "Giáo viên"}
METRIC_NAMES = {"SS": "Sĩ số", "CC": "Chuyên cần", "THU": "Thu học phí", "SUAT": "Suất ăn", "CONGNO": "Công nợ học phí"}
METRICS = tuple(METRIC_NAMES)


class ReportStatus(StatusText):
    DRAFT = "Nháp"
    SENT = "Đã gửi"
    APPROVED = "Đã duyệt"
    NEEDS_UPDATE = "Cần cập nhật"
    REVISE = "Yêu cầu bổ sung"


DRAFT, SENT, APPROVED, NEEDS_UPDATE, REVISE = ReportStatus


def report_title(metric, scope):
    return f"{METRIC_NAMES.get(metric, metric)} · {scope if scope == SCHOOL_WIDE else 'Lớp ' + scope}"


@immutable
class ReportScope:
    """Bộ phận chỉ lập chỉ tiêu của mình; giáo viên chỉ lập theo lớp được giao."""

    def __init__(self, role, is_teacher):
        self.department = DEPARTMENTS[role]
        self.is_teacher = is_teacher

    def ensure_matches(self, report):
        allowed(report["bo_phan"] == self.department == METRIC_DEPARTMENTS.get(report["loai"]),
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


@immutable
class Attachment:
    """Tệp minh chứng: tên an toàn, đúng loại cho phép và nội dung khớp với đuôi tệp."""

    MAX_BYTES, MAX_FILES, MAX_NAME = 1_048_576, 5, 120
    OFFICE = "application/vnd.openxmlformats-officedocument."
    TYPES = {
        "pdf": ("application/pdf", b"%PDF-"),
        "png": ("image/png", b"\x89PNG\r\n\x1a\n"),
        "jpg": ("image/jpeg", b"\xff\xd8\xff"),
        "jpeg": ("image/jpeg", b"\xff\xd8\xff"),
        "docx": (OFFICE + "wordprocessingml.document", "word/document.xml"),
        "xlsx": (OFFICE + "spreadsheetml.sheet", "xl/workbook.xml"),
    }

    def __init__(self, name, content):
        self.name, self.content = unicodedata.normalize("NFC", name).strip(), content
        stem, _, extension = self.name.rpartition(".")
        # Ký tự điều khiển và ký tự đổi chiều chữ có thể giấu đuôi tệp thật.
        safe = not any(char in '\\/:*?"<>|' or unicodedata.category(char).startswith("C") for char in self.name)
        valid(safe and stem.strip(" .") and len(self.name) <= self.MAX_NAME,
              f"Tên tệp phải có phần tên và đuôi, tối đa {self.MAX_NAME} ký tự, không chứa ký tự đặc biệt.", "dinh_kem")
        kind = self.TYPES.get(extension.lower())
        valid(kind, "Chỉ nhận tệp PDF, PNG, JPG, DOCX hoặc XLSX.", "dinh_kem")
        self.content_type, mark = kind
        matches = content.startswith(mark) if isinstance(mark, bytes) else self._has_part(content, mark)
        valid(matches, f"Nội dung tệp {self.name} không đúng loại .{extension.lower()}.", "dinh_kem")

    @staticmethod
    def _has_part(content, part):
        """DOCX, XLSX là gói zip có phần chính; chỉ đọc mục lục, không giải nén."""
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as package:
                return {part, "[Content_Types].xml"} <= set(package.namelist())
        except (zipfile.BadZipFile, zipfile.LargeZipFile, struct.error, ValueError, OverflowError, NotImplementedError,
                EOFError):
            return False

    @classmethod
    def ensure_fits(cls, existing_names, added):
        rule(len(existing_names) + len(added) <= cls.MAX_FILES,
             f"Mỗi phiên báo cáo tối đa {cls.MAX_FILES} tệp đính kèm.", "dinh_kem")
        seen = {name.casefold() for name in existing_names}
        for item in added:
            rule(item.name.casefold() not in seen, f"Phiên báo cáo đã có tệp tên {item.name}.", "dinh_kem")
            seen.add(item.name.casefold())


class LineNotes:
    """Ghi chú gắn với dòng có thật trong số liệu, hoặc dòng đã ghi chú trước đó mà nay không còn khớp."""

    MAX_ROWS = 100

    @staticmethod
    def build(rows, lines, unit, previous):
        """rows: dòng người lập gửi; lines: MetricLine hiện tại; previous: ghi chú đã lưu của phiên trước."""
        known = {note["ma_dong"]: (note["ten_dong"], None) for note in previous}
        known.update({line.code: (line.title, line.value) for line in lines})
        codes = [row["dong"] for row in rows]
        valid(len(set(codes)) == len(codes), "Mỗi dòng số liệu chỉ ghi chú một lần.", "ghi_chu_dong")
        for code in codes:
            rule(code in known, f"Dòng số liệu {code} không có trong báo cáo này.", "ghi_chu_dong")
        return [{"ma_dong": row["dong"], "ten_dong": known[row["dong"]][0], "don_vi": unit,
                 "gia_tri": known[row["dong"]][1], "ghi_chu": row["ghi_chu"]} for row in rows]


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
