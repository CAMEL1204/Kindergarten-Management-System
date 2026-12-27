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

    def batch_of(self, meal_id, day_id):
        """Bảng chốt của bữa này (Sáng, Trưa, Xế) trong ngày lớp, kể cả khi chốt theo phiên thực đơn khác.

        Mỗi phiên thực đơn có dòng bữa riêng, nên so theo tên bữa chứ không theo mã dòng (QT-SA-02).
        """
        return self.sql.scalar("""SELECT c.id FROM CHOT_SUAT c JOIN BUA_AN b ON b.id=c.bua
                                  WHERE c.ngayLop=? AND b.bua=(SELECT bua FROM BUA_AN WHERE id=?)""", (day_id, meal_id))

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
        if self.sql.merged:
            key = values.pop("bangChot")
            self.sql.update("CHOT_SUAT", key, **values)
            return key
        return self.sql.insert("GIAO_SUAT_CHO_NHAN", **values)

    def clear_delivery(self, batch_id):
        if self.sql.merged:
            return  # View chờ nhận tự loại bảng chốt đã ghi thực nhận.
        self.sql.execute("DELETE FROM GIAO_SUAT_CHO_NHAN WHERE bangChot=?", (batch_id,))

    def add_receipt(self, **values):
        if self.sql.merged:
            batch = values.pop("bangChot")
            values.pop("trang_thai")
            key = self.sql.scalar("SELECT coalesce(max(ma_giao_nhan),0)+1 FROM CHOT_SUAT")
            self.sql.update("CHOT_SUAT", batch, **values, ma_giao_nhan=key, phien_giao=1,
                            cap_nhat_giao=self.sql.scalar("SELECT datetime('now')"))
            return key
        return self.sql.insert("PHIEU_GIAO_NHAN_SUAT", **values)


CUTOFF_OF_DAY = """coalesce((SELECT h.chot_{0} FROM NGAY_LOP n JOIN CAU_HINH h ON h.id=n.cauHinh
                       WHERE n.lop=l.id AND n.ngay_hoc=:day),
                   (SELECT h.chot_{0} FROM CAU_HINH h WHERE h.tu_ngay<=:day AND (h.den_ngay IS NULL OR :day<h.den_ngay)
                    ORDER BY h.tu_ngay DESC LIMIT 1))"""


class MealScreen:
    """MH-11: bữa trong ngày, bảng chốt, chi tiết, điều chỉnh, giao nhận, lưu ý ăn uống."""

    @staticmethod
    def remind(view):
        """Nhắc ở từng mốc bữa: giáo viên kiểm tra và xác nhận chốt; bếp thấy số cần giao khi lớp đã chốt."""
        rows = view.scoped_rows(f"""
            SELECT b.id AS bua,b.bua AS ten_bua,l.id AS _lop,l.ma,
                   CASE b.bua WHEN 'Sáng' THEN {CUTOFF_OF_DAY.format("sang")} WHEN 'Trưa' THEN {CUTOFF_OF_DAY.format("trua")}
                        ELSE {CUTOFF_OF_DAY.format("xe")} END AS moc_chot,
                   c.id AS bang_chot, g.thuc_giao, p.thuc_nhan,
                   c.so_ban_dau+coalesce((SELECT sum(CASE WHEN d.chieu='Tăng' THEN d.so_xac_nhan
                           ELSE -d.so_xac_nhan END) FROM DIEU_CHINH_SUAT d WHERE d.bangChot=c.id),0) AS can_giao
            FROM BUA_AN b JOIN THUC_DON m ON m.id=b.thucDon AND m.trang_thai='Đã duyệt' CROSS JOIN LOP l
            LEFT JOIN NGAY_LOP n ON n.lop=l.id AND n.ngay_hoc=:day
            LEFT JOIN CHOT_SUAT c ON c.id=(SELECT s.id FROM CHOT_SUAT s JOIN BUA_AN k ON k.id=s.bua
                                           WHERE s.ngayLop=n.id AND k.bua=b.bua)
            LEFT JOIN GIAO_SUAT_CHO_NHAN g ON g.bangChot=c.id
            LEFT JOIN PHIEU_GIAO_NHAN_SUAT p ON p.bangChot=c.id
            WHERE b.ngay=:day AND EXISTS (SELECT 1 FROM LICH_SU_XEP_LOP x WHERE x.lop=l.id AND {ACTIVE})
              AND NOT EXISTS (SELECT 1 FROM BUA_AN s JOIN THUC_DON p ON p.id=s.thucDon AND p.trang_thai='Đã duyệt'
                              WHERE s.ngay=b.ngay AND s.bua=b.bua AND p.phien>m.phien)
            ORDER BY CASE b.bua WHEN 'Sáng' THEN 1 WHEN 'Trưa' THEN 2 ELSE 3 END,l.ma""")
        kitchen = view.actor.role == "bep"
        for row in rows:
            name = f"Lớp {row['ma']} · bữa {row['ten_bua'].lower()}"
            if row["bang_chot"]:
                if kitchen and row["thuc_nhan"] is None and row["thuc_giao"] is not None:
                    view.notice(f"{name}: đã giao {row['thuc_giao']} suất, chờ lớp xác nhận.")
                elif kitchen and row["thuc_nhan"] is None:
                    view.notice(f"{name}: đã chốt, cần giao {row['can_giao']} suất.")
                continue
            if not row["moc_chot"]:
                continue
            if view.actor.hour < row["moc_chot"]:
                view.notice(f"{name}: chốt suất lúc {row['moc_chot']}.")
            elif kitchen:
                view.notice(f"{name}: đã qua mốc {row['moc_chot']}, chờ lớp chốt suất.", "warning")
            else:
                view.notice(f"{name}: đã tới mốc chốt {row['moc_chot']}. Kiểm tra danh sách rồi xác nhận chốt; "
                            "phát sinh sau chốt lập đề nghị điều chỉnh.", "warning",
                            {"key": "meal_count", "label": f"Chốt suất {name}",
                             "data": {"lop": row["_lop"], "bua": row["bua"]}})

        return rows

    def render(self, view):
        schedule = self.remind(view)
        view.panel("meals", "Bữa được duyệt trong ngày", """SELECT b.id,b.ngay,b.bua,b.mon FROM BUA_AN b JOIN THUC_DON m
                   ON m.id=b.thucDon WHERE b.ngay=:day AND m.trang_thai='Đã duyệt'""")
        view.find_panel("meals")["schedule"] = schedule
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
        view.panel("delivery", "Kết quả giao nhận", """SELECT g.id,g.bangChot,g.can_giao,g.thuc_giao,g.thuc_nhan,g.ly_do_lech,
                   g.trang_thai,ng.ho_ten AS ben_giao,nn.ho_ten AS ben_nhan,n.lop AS _lop
                   FROM PHIEU_GIAO_NHAN_SUAT g JOIN CHOT_SUAT c ON c.id=g.bangChot
                   JOIN NGAY_LOP n ON n.id=c.ngayLop JOIN TAI_KHOAN a ON a.id=g.ben_giao
                   JOIN XEM_NHAN_SU ng ON ng.id=a.nhanSu JOIN TAI_KHOAN b ON b.id=g.ben_nhan
                   JOIN XEM_NHAN_SU nn ON nn.id=b.nhanSu WHERE n.ngay_hoc=:day""", scoped=True)
        view.panel("pending", "Đã giao, chờ xác nhận thực nhận", """SELECT g.bangChot AS id,g.thuc_giao,g.luc_giao,
                   s.ho_ten AS ben_giao,n.lop AS _lop
                   FROM GIAO_SUAT_CHO_NHAN g JOIN CHOT_SUAT c ON c.id=g.bangChot JOIN NGAY_LOP n ON n.id=c.ngayLop
                   JOIN TAI_KHOAN a ON a.id=g.ben_giao JOIN XEM_NHAN_SU s ON s.id=a.nhanSu
                   WHERE n.ngay_hoc=:day""", scoped=True)
        view.panel("care", "Lưu ý ăn uống", f"""SELECT u.id,t.ma,t.ho_ten,u.noi_dung,u.trang_thai,x.lop AS _lop
                   FROM LUU_Y u JOIN TRE t ON t.id=u.tre JOIN LICH_SU_XEP_LOP x ON x.tre=u.tre
                   WHERE {ACTIVE} AND u.tu_ngay<=:day AND (u.den_ngay IS NULL OR :day<u.den_ngay)
                   AND u.ly_do_tu_choi IS NULL""", scoped=True)
