"""NV02 - Truy cập MO_LOP, DONG_MO_LOP (bảng triển khai của kho D3)."""


class OpeningRepository:
    def __init__(self, sql):
        self.sql = sql

    def add(self, **values):
        return self.sql.insert("MO_LOP", **values)

    def get(self, opening_id):
        return self.sql.get("MO_LOP", opening_id)

    def update(self, opening_id, **values):
        self.sql.update("MO_LOP", opening_id, **values)

    def add_line(self, **values):
        return self.sql.insert("DONG_MO_LOP", **values)

    def line(self, line_id):
        return self.sql.get("DONG_MO_LOP", line_id)

    def update_line(self, line_id, **values):
        self.sql.update("DONG_MO_LOP", line_id, **values)

    def lines(self, opening_id):
        return self.sql.rows("""SELECT d.*,t.ma FROM DONG_MO_LOP d JOIN TRE t ON t.id=d.tre
                                WHERE d.moLop=? ORDER BY t.ma""", (opening_id,))

    def has_child(self, opening_id, child):
        return self.sql.exists("SELECT 1 FROM DONG_MO_LOP WHERE moLop=? AND tre=?", (opening_id, child))

    def not_operating(self, group):
        return self.sql.exists("SELECT 1 FROM MO_LOP WHERE lop=? AND luc_kich_hoat IS NULL", (group,))

    def waiting_for_homeroom(self, groups):
        """Hồ sơ đã duyệt mở lớp nhưng chưa vào vận hành, của các lớp cho trước."""
        marks = ",".join("?" for _ in groups)
        return self.sql.rows(f"""SELECT * FROM MO_LOP WHERE trang_thai='Đã duyệt' AND luc_kich_hoat IS NULL
                                 AND lop IN ({marks}) ORDER BY id""", tuple(groups))
