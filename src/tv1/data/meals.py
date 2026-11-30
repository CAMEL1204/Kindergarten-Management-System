"""NV07 - Truy cập CHOT_SUAT, CHI_TIET_SUAT, DIEU_CHINH_SUAT, GIAO_SUAT_CHO_NHAN,
PHIEU_GIAO_NHAN_SUAT (kho D8, phần suất ăn)."""

ACTIVE = "x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt' AND x.tu_ngay<=:day AND (x.den_ngay IS NULL OR :day<x.den_ngay)"


class MealRepository:
    def __init__(self, sql):
        self.sql = sql

    def day_records_with_feedback(self, meal_id, day_id):
        """Chuyên cần hiệu lực của ngày lớp kèm phản hồi về sớm còn hiệu lực cho bữa."""
        return self.sql.rows("""
            SELECT c.*,f.id AS feedback,f.gio_ve FROM CHUYEN_CAN_NGAY c
            LEFT JOIN PHAN_HOI_BUA_AN f ON f.tre=c.tre AND f.bua=? AND f.luc_thay_the IS NULL
            WHERE c.ngayLop=? AND c.trang_thai_dong='Hiệu lực'
        """, (meal_id, day_id))

    def add_batch(self, **values):
        return self.sql.insert("CHOT_SUAT", **values)

    def add_line(self, **values):
        return self.sql.insert("CHI_TIET_SUAT", **values)

    def batch(self, batch_id):
        return self.sql.get("CHOT_SUAT", batch_id)

    def set_batch_status(self, batch_id, status):
        self.sql.update("CHOT_SUAT", batch_id, trang_thai=status)

    def needed(self, batch):
        change = self.sql.scalar("""SELECT coalesce(sum(CASE chieu WHEN 'Tăng' THEN so_xac_nhan ELSE -so_xac_nhan END),0)
                                    FROM DIEU_CHINH_SUAT WHERE bangChot=?""", (batch["id"],))
        return batch["so_ban_dau"] + change

    def pending_delivery(self, batch_id):
        return self.sql.row("SELECT * FROM GIAO_SUAT_CHO_NHAN WHERE bangChot=?", (batch_id,))

    def has_pending_adjustment(self, batch_id):
        return self.sql.exists("SELECT 1 FROM DIEU_CHINH_SUAT WHERE bangChot=? AND trang_thai='Chờ xác nhận'",
                               (batch_id,))

    def add_adjustment(self, **values):
        return self.sql.insert("DIEU_CHINH_SUAT", **values)

    def adjustment(self, adjustment_id):
        return self.sql.get("DIEU_CHINH_SUAT", adjustment_id)

    def confirm_adjustment(self, adjustment_id, **values):
        self.sql.update("DIEU_CHINH_SUAT", adjustment_id, **values)

    def add_delivery(self, **values):
        return self.sql.insert("GIAO_SUAT_CHO_NHAN", **values)

    def clear_delivery(self, batch_id):
        self.sql.execute("DELETE FROM GIAO_SUAT_CHO_NHAN WHERE bangChot=?", (batch_id,))

    def add_receipt(self, **values):
        return self.sql.insert("PHIEU_GIAO_NHAN_SUAT", **values)


class MealScreen:
    """MH-11: bữa trong ngày, bảng chốt, chi tiết, điều chỉnh, giao nhận, lưu ý ăn uống."""

    def render(self, view):
        view.panel("meals", "Bữa được duyệt trong ngày", """SELECT b.id,b.ngay,b.bua,b.mon FROM BUA_AN b JOIN THUC_DON m
                   ON m.id=b.thucDon WHERE b.ngay=:day AND m.trang_thai='Đã duyệt'""")
        view.panel("batches", "Bảng chốt", """SELECT c.id,n.lop AS _lop,l.ma AS lop,b.bua,n.ngay_hoc,c.so_ban_dau,
                   coalesce(sum(CASE WHEN d.chieu='Tăng' THEN d.so_xac_nhan ELSE -d.so_xac_nhan END),0) AS dieu_chinh,
                   c.so_ban_dau+coalesce(sum(CASE WHEN d.chieu='Tăng' THEN d.so_xac_nhan ELSE -d.so_xac_nhan END),0)
                   AS can_giao, c.trang_thai FROM CHOT_SUAT c JOIN NGAY_LOP n ON n.id=c.ngayLop JOIN LOP l ON l.id=n.lop
                   JOIN BUA_AN b ON b.id=c.bua LEFT JOIN DIEU_CHINH_SUAT d ON d.bangChot=c.id WHERE n.ngay_hoc=:day
                   GROUP BY c.id""", scoped=True)
        view.panel("details", "Chi tiết suất", """SELECT d.id,d.bangChot,t.ma,t.ho_ten,d.co_suat,d.ly_do_loai,n.lop AS _lop
                   FROM CHI_TIET_SUAT d JOIN CHOT_SUAT c ON c.id=d.bangChot JOIN NGAY_LOP n ON n.id=c.ngayLop
                   JOIN CHUYEN_CAN_NGAY a ON a.id=d.chuyenCan JOIN TRE t ON t.id=a.tre WHERE n.ngay_hoc=:day""",
                   scoped=True)
        view.panel("adjust", "Điều chỉnh", """SELECT d.id,d.bangChot,d.chiTiet,d.chieu,d.so_de_nghi,d.so_xac_nhan,d.ly_do,
                   d.trang_thai,n.lop AS _lop FROM DIEU_CHINH_SUAT d JOIN CHOT_SUAT c ON c.id=d.bangChot
                   JOIN NGAY_LOP n ON n.id=c.ngayLop WHERE n.ngay_hoc=:day""", scoped=True)
        view.panel("delivery", "Phiếu giao nhận", """SELECT g.id,g.bangChot,g.can_giao,g.thuc_giao,g.thuc_nhan,g.ly_do_lech,
                   g.trang_thai,n.lop AS _lop FROM PHIEU_GIAO_NHAN_SUAT g JOIN CHOT_SUAT c ON c.id=g.bangChot
                   JOIN NGAY_LOP n ON n.id=c.ngayLop WHERE n.ngay_hoc=:day""", scoped=True)
        view.panel("pending", "Giao chờ nhận", """SELECT g.bangChot AS id,g.thuc_giao,g.luc_giao,n.lop AS _lop
                   FROM GIAO_SUAT_CHO_NHAN g JOIN CHOT_SUAT c ON c.id=g.bangChot JOIN NGAY_LOP n ON n.id=c.ngayLop
                   WHERE n.ngay_hoc=:day""", scoped=True)
        view.panel("care", "Lưu ý ăn uống", f"""SELECT u.id,t.ma,t.ho_ten,u.noi_dung,u.trang_thai,x.lop AS _lop
                   FROM LUU_Y u JOIN TRE t ON t.id=u.tre JOIN LICH_SU_XEP_LOP x ON x.tre=u.tre
                   WHERE {ACTIVE} AND u.tu_ngay<=:day AND (u.den_ngay IS NULL OR :day<u.den_ngay)
                   AND u.ly_do_tu_choi IS NULL""", scoped=True)
