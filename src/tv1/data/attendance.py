"""NV03 - Truy cập NGAY_LOP, CAU_HINH, CHUYEN_CAN_NGAY, DE_NGHI_DIEU_CHINH (kho D4)."""
from ...shared.errors import rule


class AttendanceRepository:
    def __init__(self, sql):
        self.sql = sql

    def class_day(self, group, day):
        return self.sql.row("SELECT * FROM NGAY_LOP WHERE lop=? AND ngay_hoc=?", (group, day))

    def day(self, day_id):
        return self.sql.get("NGAY_LOP", day_id)

    def config_for(self, group, day):
        """Cấu hình đã gắn với ngày lớp, nếu chưa có thì phiên đang hiệu lực tại ngày."""
        row = self.sql.row("""
            SELECT c.* FROM CAU_HINH c WHERE c.id=coalesce(
                (SELECT cauHinh FROM NGAY_LOP WHERE lop=? AND ngay_hoc=?),
                (SELECT id FROM CAU_HINH WHERE tu_ngay<=? AND (den_ngay IS NULL OR ?<den_ngay)
                 ORDER BY tu_ngay DESC LIMIT 1))
        """, (group, day, day, day))
        rule(row, "Chưa có cấu hình áp dụng cho ngày này.")
        return row

    def config(self, config_id):
        return self.sql.get("CAU_HINH", config_id)

    def add_class_day(self, group, day, config):
        return self.sql.insert("NGAY_LOP", lop=group, ngay_hoc=day, cauHinh=config["id"],
                               luc_ban_giao=day + " " + config["ban_giao"], trang_thai="Mở")

    def copy_lock_state(self, day_id, source):
        self.sql.update("NGAY_LOP", day_id, trang_thai=source["trang_thai"], luc_khoa_ngay=source["luc_khoa_ngay"],
                        luc_khoa_ky=source["luc_khoa_ky"])

    def lock_day(self, day_id, stamp):
        self.sql.update("NGAY_LOP", day_id, trang_thai="Khóa ngày", luc_khoa_ngay=stamp)

    def record_for(self, child, day):
        return self.sql.row("SELECT * FROM CHUYEN_CAN_NGAY WHERE tre=? AND ngay_hoc=? AND trang_thai_dong='Hiệu lực'",
                            (child, day))

    def record(self, record_id):
        return self.sql.get("CHUYEN_CAN_NGAY", record_id)

    def add_record(self, **values):
        return self.sql.insert("CHUYEN_CAN_NGAY", **values)

    def update_record(self, record_id, **values):
        self.sql.update("CHUYEN_CAN_NGAY", record_id, **values)

    def add_adjustment(self, **values):
        return self.sql.insert("DE_NGHI_DIEU_CHINH", **values)

    def adjustment(self, adjustment_id):
        return self.sql.get("DE_NGHI_DIEU_CHINH", adjustment_id)

    def decide_adjustment(self, adjustment_id, **values):
        self.sql.update("DE_NGHI_DIEU_CHINH", adjustment_id, **values)

    def affected_by_move(self, child, start):
        """Chuyên cần hiệu lực từ ngày start trở đi thuộc các khoảng xếp lớp bắt đầu trước start."""
        return self.sql.rows("""
            SELECT c.*,n.lop FROM CHUYEN_CAN_NGAY c JOIN NGAY_LOP n ON n.id=c.ngayLop
            JOIN LICH_SU_XEP_LOP x ON x.id=c.xepLop WHERE c.tre=? AND c.trang_thai_dong='Hiệu lực'
              AND x.tu_ngay<? AND c.ngay_hoc>=? AND (x.den_ngay IS NULL OR c.ngay_hoc<x.den_ngay)
            ORDER BY c.ngay_hoc
        """, (child, start, start))

    def is_settled(self, child, day, group):
        """Ngày đã khóa và không còn đề nghị chờ duyệt làm đổi Có mặt hoặc đổi lớp."""
        return self.sql.exists("""
            SELECT 1 FROM NGAY_LOP n JOIN CHUYEN_CAN_NGAY c ON c.ngayLop=n.id
            WHERE n.ngay_hoc=? AND n.lop=? AND n.trang_thai<>'Mở' AND c.tre=? AND c.trang_thai_dong='Hiệu lực'
              AND NOT EXISTS (SELECT 1 FROM DE_NGHI_DIEU_CHINH a WHERE a.chuyenCan=c.id
                  AND a.trang_thai='Chờ duyệt' AND (a.loai='Ghi đúng lớp' OR (a.truoc='Có mặt')<>(a.sau='Có mặt')))
        """, (day, group, child))


class AttendanceScreen:
    """MH-09: khóa ngày, chuyên cần theo ngày, tổng hợp kỳ, điều chỉnh sau khóa."""

    def render(self, view):
        view.panel("days", "Khóa ngày", """SELECT n.id,l.ma,n.ngay_hoc,n.trang_thai,n.luc_ban_giao,n.luc_khoa_ngay,
                   n.lop AS _lop FROM NGAY_LOP n JOIN LOP l ON l.id=n.lop WHERE n.ngay_hoc=:day""", scoped=True)
        view.panel("attendance", "Theo ngày", """SELECT c.id,t.ma,t.ho_ten,c.ngay_hoc,c.ket_qua,c.den_muon,c.ban_giao,
                   c.co_mat_moc_sang,c.trang_thai_dong,c.phien,n.lop AS _lop
                   FROM CHUYEN_CAN_NGAY c JOIN NGAY_LOP n ON n.id=c.ngayLop JOIN TRE t ON t.id=c.tre
                   WHERE n.ngay_hoc=:day ORDER BY t.ma,c.id""", scoped=True)
        summary = view.panel("period", "Tổng hợp kỳ", """SELECT c.tre,t.ma,t.ho_ten,c.ngay_hoc,n.lop AS _lop,
                   c.ngay_hoc AS _ngay,c.ket_qua,n.trang_thai FROM CHUYEN_CAN_NGAY c JOIN NGAY_LOP n ON n.id=c.ngayLop
                   JOIN TRE t ON t.id=c.tre WHERE substr(c.ngay_hoc,1,7)=substr(:day,1,7)
                   AND c.trang_thai_dong='Hiệu lực'""", scoped=True)
        view.replace_last_rows(period_totals(summary))
        view.panel("adjustments", "Điều chỉnh sau khóa", """SELECT a.id,t.ma,c.ngay_hoc,n.lop AS _lop,a.loai,a.truoc,
                   a.sau,a.ly_do,a.chung_cu,a.trang_thai,a.ly_do_tu_choi FROM DE_NGHI_DIEU_CHINH a
                   JOIN CHUYEN_CAN_NGAY c ON c.id=a.chuyenCan JOIN TRE t ON t.id=c.tre
                   JOIN NGAY_LOP n ON n.id=c.ngayLop WHERE n.ngay_hoc=:day""", scoped=True)


def period_totals(rows):
    """Tỷ lệ chuyên cần chỉ tính trên ngày đã khóa; chưa có ngày khóa thì ghi Không áp dụng."""
    totals = {}
    for row in rows:
        subject = totals.setdefault(row["tre"], {"id": row["tre"], "ma": row["ma"], "ho_ten": row["ho_ten"],
                                                 "ngay_da_khoa": 0, "ngay_co_mat": 0, "ty_le": "Không áp dụng"})
        if row["trang_thai"] != "Mở":
            subject["ngay_da_khoa"] += 1
            subject["ngay_co_mat"] += row["ket_qua"] == "Có mặt"
            subject["ty_le"] = f"{100 * subject['ngay_co_mat'] / subject['ngay_da_khoa']:.0f}%"
    return list(totals.values())
