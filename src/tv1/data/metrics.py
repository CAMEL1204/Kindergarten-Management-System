"""NV09 - Chỉ tiêu báo cáo lấy từ kho của TV1 (Strategy cài khung ReportMetric của TV2)."""
from abc import abstractmethod

from ...shared.contracts import MetricLine, MetricResult, ReportMetric


class _SqlMetric(ReportMetric):
    """Phần chung: chạy câu lọc, cộng cột giá trị, giữ phiên từng dòng nguồn."""

    sql = ""
    line_sql = ""

    def __init__(self, sql_gateway):
        self.gateway = sql_gateway

    @abstractmethod
    def criterion(self, start, end):
        """Câu mô tả điều kiện lọc lưu kèm ảnh chụp."""

    def calculate(self, start, end, class_code):
        rows = self.gateway.rows(self.sql, {"start": start, "end": end, "group": class_code})
        return MetricResult(self.criterion(start, end), sum(row[2] for row in rows), {row[0]: row[1] for row in rows})

    def lines(self, start, end, class_code):
        return [MetricLine(*row) for row in
                self.gateway.rows(self.line_sql, {"start": start, "end": end, "group": class_code})]


class ClassSizeMetric(_SqlMetric):
    """SS - sĩ số đang học tại ngày cuối kỳ (kho D3)."""

    code, store, source_table = "SS", "D3", "LICH_SU_XEP_LOP"
    sql = """SELECT x.id,x.phien_ghi,1 FROM LICH_SU_XEP_LOP x JOIN LOP l ON l.id=x.lop
             WHERE x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt' AND x.tu_ngay<=:end
               AND (x.den_ngay IS NULL OR :end<x.den_ngay) AND (:group IS NULL OR l.ma=:group)"""
    line_unit = "Sĩ số"
    line_sql = """SELECT l.ma,'Lớp ' || l.ma,count(*) FROM LICH_SU_XEP_LOP x JOIN LOP l ON l.id=x.lop
                  WHERE x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt' AND x.tu_ngay<=:end
                    AND (x.den_ngay IS NULL OR :end<x.den_ngay) AND (:group IS NULL OR l.ma=:group)
                  GROUP BY l.ma ORDER BY l.ma"""

    def criterion(self, start, end):
        return f"Đang học tại ngày {end}"


class AttendanceMetric(_SqlMetric):
    """CC - số lượt Có mặt trong các ngày đã khóa (kho D4)."""

    code, store, source_table = "CC", "D4", "CHUYEN_CAN_NGAY"
    sql = """SELECT c.id,c.phien_ghi,1 FROM CHUYEN_CAN_NGAY c JOIN NGAY_LOP n ON n.id=c.ngayLop JOIN LOP l ON l.id=n.lop
             WHERE c.ngay_hoc BETWEEN :start AND :end AND c.trang_thai_dong='Hiệu lực'
               AND c.ket_qua='Có mặt' AND n.trang_thai<>'Mở' AND (:group IS NULL OR l.ma=:group)"""
    line_unit = "Số ngày vắng"
    line_sql = """SELECT t.ma,t.ma || ' · ' || t.ho_ten,sum(c.ket_qua<>'Có mặt') FROM CHUYEN_CAN_NGAY c JOIN TRE t ON t.id=c.tre
                  JOIN NGAY_LOP n ON n.id=c.ngayLop JOIN LOP l ON l.id=n.lop
                  WHERE c.ngay_hoc BETWEEN :start AND :end AND c.trang_thai_dong='Hiệu lực' AND n.trang_thai<>'Mở'
                    AND (:group IS NULL OR l.ma=:group)
                  GROUP BY t.id ORDER BY t.ma"""

    def criterion(self, start, end):
        return f"Có mặt đã khóa từ {start} đến {end}"


class MealMetric(_SqlMetric):
    """SUAT - suất thực giao theo phiếu giao nhận (kho D8)."""

    code, store, source_table = "SUAT", "D8", "PHIEU_GIAO_NHAN_SUAT"
    sql = """SELECT g.id,g.phien_ghi,g.thuc_giao FROM PHIEU_GIAO_NHAN_SUAT g
             JOIN CHOT_SUAT c ON c.id=g.bangChot JOIN NGAY_LOP n ON n.id=c.ngayLop JOIN LOP l ON l.id=n.lop
             WHERE n.ngay_hoc BETWEEN :start AND :end AND (:group IS NULL OR l.ma=:group)"""
    line_unit = "Suất thực giao"
    line_sql = """SELECT l.ma,'Lớp ' || l.ma,sum(g.thuc_giao) FROM PHIEU_GIAO_NHAN_SUAT g
                  JOIN CHOT_SUAT c ON c.id=g.bangChot JOIN NGAY_LOP n ON n.id=c.ngayLop JOIN LOP l ON l.id=n.lop
                  WHERE n.ngay_hoc BETWEEN :start AND :end AND (:group IS NULL OR l.ma=:group)
                  GROUP BY l.ma ORDER BY l.ma"""

    def criterion(self, start, end):
        return f"Suất thực giao từ {start} đến {end}"
