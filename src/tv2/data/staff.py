"""NV04 - Truy cập NHAN_SU, VAN_BANG, BIEN_DONG_NHAN_SU (kho D5). Cài StaffDirectory cho TV1."""
from ...shared.contracts import StaffDirectory
from ...shared.text import plain
from ..domain.staff import status_on, teaching_obstacle


class StaffRepository(StaffDirectory):
    def __init__(self, sql):
        self.sql = sql

    # StaffDirectory
    def work_status(self, staff, day):
        return status_on(self.sql.rows("""SELECT trang_thai,tu_ngay,den_ngay FROM BIEN_DONG_NHAN_SU
            WHERE nhanSu=? AND nguoi_xac_nhan IS NOT NULL AND tu_ngay<=? ORDER BY tu_ngay DESC,id DESC LIMIT 2""",
                                       (staff, day)), day)

    def eligible_teachers(self, day):
        return [{"id": row["id"], "ma": row["ma"], "ho_ten": row["ho_ten"]}
                for row in self.sql.rows("SELECT id,ma,ho_ten FROM NHAN_SU ORDER BY id")
                if any(self.teaching_obstacle(row["id"], when) is None
                       for when in (day, self._next_working_day(row["id"], day)) if when)]

    def staff_by_contact(self, contact):
        return [row["id"] for row in self.sql.rows("""SELECT id FROM NHAN_SU WHERE lower(trim(email))=:c
            OR replace(replace(replace(replace(sdt,' ',''),'.',''),'-',''),'+84','0')=:c ORDER BY id""", {"c": contact})]

    def _next_working_day(self, staff, day):
        return self.sql.scalar("""SELECT min(tu_ngay) FROM BIEN_DONG_NHAN_SU WHERE nhanSu=? AND trang_thai='Đang làm'
                                  AND nguoi_xac_nhan IS NOT NULL AND tu_ngay>?""", (staff, day))

    def teaching_obstacle(self, staff, day):
        """Lý do chưa đủ điều kiện đứng lớp tại ngày hoặc None (QT-NS-02)."""
        credentials = self.sql.rows("SELECT loai,ten,chuyen_nganh,ngay_cap,doi_chieu FROM VAN_BANG WHERE nhanSu=?",
                                    (staff,))
        return teaching_obstacle(self.work_status(staff, day), credentials, day)

    def name(self, staff):
        return self.sql.scalar("SELECT ho_ten FROM NHAN_SU WHERE id=?", (staff,)) or f"Nhân sự #{staff}"

    def same_name_staff(self, full_name, birthdate, exclude=0):
        """Hồ sơ khác có cùng họ tên và ngày sinh (YC-NS-01)."""
        return [row for row in self.sql.rows("SELECT id,ma,ho_ten FROM NHAN_SU WHERE ngay_sinh=? AND id<>? ORDER BY id",
                                             (birthdate, exclude)) if plain(row["ho_ten"]) == plain(full_name)]

    def add_staff(self, **values):
        return self.sql.insert("NHAN_SU", **values)

    def add_credential(self, **values):
        return self.sql.insert("VAN_BANG", **values)

    def add_paper(self, **values):
        return self.sql.insert("GIAY_TO_NHAN_SU", **values)

    def record(self, table, key):
        return self.sql.get(table, key)

    def edit(self, table, row, values, staff_id, actor, stamp, basis):
        changes = {key: value for key, value in values.items() if value != row[key]}
        for key, value in changes.items():
            self.sql.insert("LICH_SU_NHAN_SU", nhanSu=staff_id, doi_tuong=table, khoa_ban_ghi=row["id"],
                            truong=key, gia_tri_truoc=row[key], gia_tri_sau=value,
                            can_cu=basis, nguoi_thuc_hien=actor, luc_thuc_hien=stamp)
        self.sql.update(table, row["id"], **changes)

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
        repository = StaffRepository(view.sql)
        for row in view.panel("staff", "Hồ sơ nhân sự", """SELECT n.id,n.ma,n.ho_ten,n.ngay_sinh,n.loai_giay,n.chuc_danh,
                   n.loai_nhan_su,n.so_giay,n.hop_dong,n.sdt,n.email,n.dia_chi,n.gioi_tinh,
                   n.ngay_tiep_nhan,NULL AS trang_thai FROM NHAN_SU n ORDER BY n.id"""):
            row["trang_thai"] = repository.work_status(row["id"], view.actor.day).status
        view.panel("credentials", "Văn bằng", """SELECT id,nhanSu,loai,ten,chuyen_nganh,so_hieu,ngay_cap,han_dung,doi_chieu
                   FROM VAN_BANG""")
        view.panel("staff_papers", "Giấy tờ nhân sự", """SELECT g.id,g.nhanSu,n.ho_ten,g.loai,g.doi_chieu,g.ngay_nhan
                   FROM GIAY_TO_NHAN_SU g JOIN NHAN_SU n ON n.id=g.nhanSu ORDER BY g.id""")
        view.panel("staff_follow_up", "Giấy tờ và văn bằng cần xử lý", """
                   SELECT g.id,n.ma,n.ho_ten,g.loai,'Thiếu' AS trang_thai,NULL AS han_dung
                   FROM GIAY_TO_NHAN_SU g JOIN NHAN_SU n ON n.id=g.nhanSu WHERE g.doi_chieu='Thiếu'
                   UNION ALL SELECT v.id,n.ma,n.ho_ten,v.loai,
                   CASE WHEN v.han_dung<:day THEN 'Đã hết hạn' WHEN v.han_dung<=date(:day,'+30 days')
                       THEN 'Sắp hết hạn' ELSE v.doi_chieu END,v.han_dung
                   FROM VAN_BANG v JOIN NHAN_SU n ON n.id=v.nhanSu
                   WHERE v.doi_chieu<>'Đã đối chiếu' OR v.han_dung<=date(:day,'+30 days')""")
        view.panel("staff_history", "Lịch sử hồ sơ nhân sự", """SELECT id,nhanSu,doi_tuong,khoa_ban_ghi,truong,
                   CASE WHEN truong NOT IN ('so_giay','so_hieu') THEN gia_tri_truoc END AS gia_tri_truoc,
                   CASE WHEN truong NOT IN ('so_giay','so_hieu') THEN gia_tri_sau END AS gia_tri_sau,
                   can_cu,nguoi_thuc_hien,luc_thuc_hien FROM LICH_SU_NHAN_SU ORDER BY id DESC""")
        view.panel("changes", "Biến động nhân sự", """SELECT b.id,n.ma,n.ho_ten,b.nhanSu,b.trang_thai,b.tu_ngay,b.den_ngay,
                   b.can_cu, CASE WHEN b.nguoi_xac_nhan IS NULL THEN 'Chờ xác nhận' ELSE 'Đã xác nhận' END AS ket_qua
                   FROM BIEN_DONG_NHAN_SU b JOIN NHAN_SU n ON n.id=b.nhanSu ORDER BY b.id""")
