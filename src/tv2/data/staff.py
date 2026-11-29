"""NV04 - Truy cập NHAN_SU, VAN_BANG, BIEN_DONG_NHAN_SU (kho D5)."""


class StaffRepository:
    def __init__(self, sql):
        self.sql = sql

    def add_staff(self, **values):
        return self.sql.insert("NHAN_SU", **values)

    def add_credential(self, **values):
        return self.sql.insert("VAN_BANG", **values)

    def add_change(self, **values):
        return self.sql.insert("BIEN_DONG_NHAN_SU", **values)

    def change(self, change_id):
        return self.sql.get("BIEN_DONG_NHAN_SU", change_id)

    def close_confirmed_from(self, staff, start):
        """Kết thúc biến động đã xác nhận còn hiệu lực tại ngày start."""
        self.sql.execute("""UPDATE BIEN_DONG_NHAN_SU SET den_ngay=? WHERE nhanSu=?
            AND nguoi_xac_nhan IS NOT NULL AND tu_ngay<? AND (den_ngay IS NULL OR den_ngay>?)""",
                         (start, staff, start, start))

    def confirm(self, change_id, actor_id):
        self.sql.update("BIEN_DONG_NHAN_SU", change_id, nguoi_xac_nhan=actor_id)


class StaffScreen:
    """MH-06: hồ sơ, văn bằng, biến động (trạng thái tính tại ngày nghiệp vụ)."""

    def render(self, view):
        view.panel("staff", "Hồ sơ nhân sự", """SELECT n.id,n.ma,n.ho_ten,n.chuc_danh,n.loai_nhan_su,n.so_giay,n.hop_dong,
                   n.ngay_tiep_nhan,(SELECT trang_thai FROM BIEN_DONG_NHAN_SU b WHERE b.nhanSu=n.id
                   AND b.nguoi_xac_nhan IS NOT NULL AND b.tu_ngay<=:day AND (b.den_ngay IS NULL OR :day<b.den_ngay)
                   ORDER BY b.tu_ngay DESC LIMIT 1) AS trang_thai FROM NHAN_SU n ORDER BY n.id""")
        view.panel("credentials", "Văn bằng", "SELECT id,nhanSu,loai,so_hieu,ngay_cap,han_dung,doi_chieu FROM VAN_BANG")
        view.panel("changes", "Biến động nhân sự", """SELECT b.id,n.ma,n.ho_ten,b.nhanSu,b.trang_thai,b.tu_ngay,b.den_ngay,
                   b.can_cu, CASE WHEN b.nguoi_xac_nhan IS NULL THEN 'Chờ xác nhận' ELSE 'Đã xác nhận' END AS ket_qua
                   FROM BIEN_DONG_NHAN_SU b JOIN NHAN_SU n ON n.id=b.nhanSu ORDER BY b.id""")
