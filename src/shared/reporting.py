"""Khung chung của báo cáo: chỉ tiêu, bộ phận lập và phạm vi (TV1 lập danh mục, TV2 lập báo cáo)."""
from .text import plain

SCHOOL_WIDE = "Toàn trường"
# Mỗi chỉ tiêu chỉ một bộ phận được lập (QT-BC-02).
METRIC_DEPARTMENTS = {"SS": "Giáo vụ", "CC": "Giáo viên", "THU": "Kế toán", "SUAT": "Bếp", "CONGNO": "Kế toán"}
DEPARTMENT_NAMES = tuple(dict.fromkeys(METRIC_DEPARTMENTS.values()))


def scope_code(enrollment, text):
    """Phạm vi viết đúng như danh mục, để 'a' và 'A' là một báo cáo (QT-BC-06); mã lạ thì giữ nguyên."""
    if plain(text) == plain(SCHOOL_WIDE):
        return SCHOOL_WIDE
    group = enrollment.class_by_code(text)
    return enrollment.class_code(group) if group else text
