"""NV02 - Mở lớp năm học mới, chuyển tiếp danh sách trẻ và GVCN theo khóa.

Hai quyết định liên kết: BGH duyệt mở lớp cùng danh sách trẻ (MH-05) và duyệt phân công
GVCN (MH-07). Lớp chỉ vào vận hành khi có cả hai quyết định và đến ngày hiệu lực.
"""
from ...shared.errors import rule, valid
from ...shared.immutable import immutable, read_only
from ...shared.statuses import ApprovalStatus

CARRY, MOVE, RESERVE, WITHDRAW = "Chuyển tiếp", "Chuyển lớp", "Bảo lưu", "Thôi học"
LINE_KINDS = (CARRY, MOVE, RESERVE, WITHDRAW)
ATTENDING_LINES = (CARRY, MOVE)
# Loại biến động ghi vào LICH_SU_XEP_LOP khi lớp vào vận hành.
PLACEMENT_KIND = {CARRY: "Chuyển lớp", MOVE: "Chuyển lớp", RESERVE: "Bảo lưu", WITHDRAW: "Thôi học"}


@immutable
class ClassOpening:
    """Hồ sơ mở lớp: nối lớp năm trước cùng khóa, danh sách chuyển tiếp và GVCN đề xuất."""

    def __init__(self, record):
        self.record = read_only(record)

    @staticmethod
    def ensure_new(start, today, source, school_year):
        rule(start > today, "Ngày hiệu lực của lớp mới phải sau ngày nghiệp vụ.")
        if source:
            rule(source["nam_hoc"] < school_year, "Lớp năm trước phải thuộc năm học trước năm học của lớp mới.")

    @staticmethod
    def ensure_homeroom_reason(proposed, source_homeroom, reason):
        """GVCN theo cùng khóa đến khi tốt nghiệp: đề xuất người khác GVCN lớp năm trước phải có lý do."""
        rule(not source_homeroom or not proposed or proposed == source_homeroom or reason,
             "GVCN theo khóa: đề xuất GVCN khác lớp năm trước cần ghi lý do.", "ly_do")

    def ensure_status(self, status, message):
        rule(self.record["trang_thai"] == status, message)

    def ensure_editable(self):
        self.ensure_status(ApprovalStatus.DRAFT, "Chỉ sửa hồ sơ mở lớp đang Nháp.")

    @staticmethod
    def line(kind, target, note):
        valid(kind in LINE_KINDS, "Cách xử lý không hợp lệ.", "xu_ly")
        rule((kind == MOVE) == bool(target), "Chuyển lớp cần chọn lớp đích; cách xử lý khác không chọn lớp đích.",
             "lopDich")
        rule(kind == CARRY or (note and note.strip()), "Ghi căn cứ cho trẻ không chuyển tiếp.", "ghi_chu")

    @staticmethod
    def ensure_capacity(carried, target):
        rule(carried <= target, f"Danh sách chuyển tiếp {carried} trẻ vượt chỉ tiêu {target} của lớp mới.")

    @staticmethod
    def ensure_still_enrolled(codes, day):
        rule(not codes, "Trẻ " + ", ".join(codes) + f" không còn học ở lớp nguồn đến ngày {day}. "
             "Đổi cách xử lý dòng (Thôi học, Bảo lưu hoặc Chuyển lớp) rồi trình lại.")

    @staticmethod
    def ensure_homeroom(proposed):
        rule(proposed, "Chọn GVCN đề xuất trước khi trình.", "gvcn")
