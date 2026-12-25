"""NV07 - Truy cập THUC_DON, BUA_AN, PHAN_HOI_BUA_AN (kho D8, phần thực đơn)."""

ACTIVE = "x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt' AND x.tu_ngay<=:day AND (x.den_ngay IS NULL OR :day<x.den_ngay)"


class MenuRepository:
    def __init__(self, sql):
        self.sql = sql

    def next_revision(self, week):
        return self.sql.scalar("SELECT coalesce(max(phien),0)+1 FROM THUC_DON WHERE tuan=?", (week,))

    def add_menu(self, week, revision, creator):
        return self.sql.insert("THUC_DON", tuan=week, phien=revision, nguoi_lap=creator)

    def menu(self, menu_id):
        return self.sql.get("THUC_DON", menu_id)

    def update_menu(self, menu_id, **values):
        self.sql.update("THUC_DON", menu_id, **values)

    def add_meal(self, **values):
        return self.sql.insert("BUA_AN", **values)

    def meal(self, meal_id):
        return self.sql.get("BUA_AN", meal_id)

    def update_dish(self, meal_id, dish):
        self.sql.update("BUA_AN", meal_id, mon=dish)

    def has_meals(self, menu_id):
        return self.sql.exists("SELECT 1 FROM BUA_AN WHERE thucDon=?", (menu_id,))

    def supersede_feedback(self, child, meal_id, stamp):
        self.sql.execute("UPDATE PHAN_HOI_BUA_AN SET luc_thay_the=? WHERE tre=? AND bua=? AND luc_thay_the IS NULL",
                         (stamp, child, meal_id))

    def add_feedback(self, **values):
        return self.sql.insert("PHAN_HOI_BUA_AN", **values)

    def batch_for(self, meal_id, group):
        return self.sql.scalar("""SELECT s.id FROM BUA_AN m JOIN BUA_AN b ON b.ngay=m.ngay AND b.bua=m.bua
                                  JOIN CHOT_SUAT s ON s.bua=b.id JOIN NGAY_LOP n ON n.id=s.ngayLop
                                  WHERE m.id=? AND n.lop=?""", (meal_id, group))

    def mark_announced(self, menu, group, account, stamp):
        self.sql.execute("""INSERT INTO THONG_BAO_THUC_DON(thucDon,lop,nguoi_ghi,luc_ghi)
                            VALUES (?,?,?,?) ON CONFLICT(thucDon,lop) DO NOTHING""",
                         (menu,group,account,stamp))


class MenuScreen:
    """MH-10: giáo viên chỉ thấy thực đơn đã duyệt; bếp, giáo viên thấy phản hồi và lối sang MH-11."""

    def render(self, view):
        teacher = view.actor.is_teacher
        condition = " WHERE trang_thai='Đã duyệt'" if teacher else ""
        view.panel("menu", "Phiên thực đơn", "SELECT id,tuan,phien,trang_thai,luc_duyet,luc_thong_bao,ghi_chu_duyet "
                   "FROM THUC_DON" + condition + " ORDER BY tuan DESC,phien DESC")
        view.panel("menu_notices", "Thông báo thực đơn theo lớp", """
            SELECT a.id,m.tuan,m.phien,l.ma AS lop,a.lop AS _lop,a.luc_ghi
            FROM THONG_BAO_THUC_DON a JOIN THUC_DON m ON m.id=a.thucDon JOIN LOP l ON l.id=a.lop
            ORDER BY m.tuan DESC,m.phien DESC,l.ma""", scoped=True)
        view.panel("changed_meals", "Bữa thay đổi sau thông báo", """
            SELECT n.id,m.tuan,m.phien,n.ngay,n.bua,o.mon AS mon_cu,n.mon AS mon_moi
            FROM THUC_DON m JOIN BUA_AN n ON n.thucDon=m.id
            JOIN THUC_DON p ON p.id=(SELECT id FROM THUC_DON WHERE tuan=m.tuan AND phien<m.phien
                 AND luc_thong_bao IS NOT NULL ORDER BY phien DESC LIMIT 1)
            LEFT JOIN BUA_AN o ON o.thucDon=p.id AND o.ngay=n.ngay AND o.bua=n.bua
            WHERE m.trang_thai='Đã duyệt' AND (o.id IS NULL OR o.mon<>n.mon)
            ORDER BY m.tuan DESC,n.ngay,n.bua""")
        condition = " WHERE m.trang_thai='Đã duyệt'" if teacher else ""
        view.panel("meals", "Bữa trong tuần", """SELECT b.id,m.tuan,b.thucDon,b.ngay,b.bua,b.mon,m.trang_thai
                   FROM BUA_AN b JOIN THUC_DON m ON m.id=b.thucDon""" + condition + " ORDER BY b.ngay,b.id")
        if not (teacher or view.actor.role == "bep"):
            return
        if teacher:
            view.panel("children", "Trẻ trong lớp", f"""SELECT DISTINCT t.id,t.ma,t.ho_ten,x.lop AS _lop
                       FROM TRE t JOIN LICH_SU_XEP_LOP x ON x.tre=t.id WHERE {ACTIVE}""", scoped=True)
        view.panel("feedback", "Phản hồi & về sớm", f"""SELECT f.id,t.ma,t.ho_ten,b.id AS bua,b.ngay,f.noi_dung,f.gio_ve,
                   f.luc_ghi,f.luc_thay_the,x.lop AS _lop FROM PHAN_HOI_BUA_AN f JOIN BUA_AN b ON b.id=f.bua
                   JOIN TRE t ON t.id=f.tre JOIN LICH_SU_XEP_LOP x ON x.tre=f.tre WHERE {ACTIVE} AND b.ngay=:day""",
                   scoped=True)
        view.panel("care", "Cảnh báo ăn uống", f"""SELECT u.id,t.ma,t.ho_ten,u.noi_dung,u.trang_thai,x.lop AS _lop
                   FROM LUU_Y u JOIN TRE t ON t.id=u.tre JOIN LICH_SU_XEP_LOP x ON x.tre=u.tre
                   WHERE {ACTIVE} AND u.tu_ngay<=:day AND (u.den_ngay IS NULL OR :day<u.den_ngay)
                   AND u.ly_do_tu_choi IS NULL""", scoped=True)
        for row in view.rows("""SELECT c.id,b.id AS bua,b.bua AS label,m.tuan,n.lop,l.ma FROM CHOT_SUAT c
                   JOIN NGAY_LOP n ON n.id=c.ngayLop JOIN BUA_AN b ON b.id=c.bua JOIN THUC_DON m ON m.id=b.thucDon
                   JOIN LOP l ON l.id=n.lop WHERE n.ngay_hoc=:day"""):
            if view.visible(row["lop"]):
                view.link("11", f"Mở đề nghị điều chỉnh suất · {row['ma']} · {row['label']}",
                          {"group": row["lop"], "record": row["id"], "returnRecord": row["bua"],
                           "week": row["tuan"], "tab": "adjust"})
