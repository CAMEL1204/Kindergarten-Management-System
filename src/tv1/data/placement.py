"""NV02 - Truy cập LICH_SU_XEP_LOP, HIEU_LUC_LOP (kho D3)."""

ACTIVE = "x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt' AND x.tu_ngay<=:day AND (x.den_ngay IS NULL OR :day<x.den_ngay)"


class PlacementRepository:
    def __init__(self, sql):
        self.sql = sql

    def active_placement(self, child, day):
        return self.sql.row("""
            SELECT * FROM LICH_SU_XEP_LOP WHERE tre=? AND dien_di_hoc=1
              AND quyet_dinh='Đã duyệt' AND tu_ngay<=? AND (den_ngay IS NULL OR ?<den_ngay)
            ORDER BY tu_ngay DESC LIMIT 1
        """, (child, day, day))

    def placement(self, placement_id):
        return self.sql.get("LICH_SU_XEP_LOP", placement_id)

    def attending_ranges(self, child, start, end_exclusive):
        """Các khoảng đi học đã duyệt cắt theo [start, end_exclusive): (lớp, từ, đến không tính)."""
        return [(r["lop"], r["begin"], r["finish"]) for r in self.sql.rows("""
            SELECT lop,max(tu_ngay,?) AS begin,min(coalesce(den_ngay,?),?) AS finish
            FROM LICH_SU_XEP_LOP WHERE tre=? AND dien_di_hoc=1 AND quyet_dinh='Đã duyệt'
              AND tu_ngay<? AND (den_ngay IS NULL OR den_ngay>?)
        """, (start, end_exclusive, end_exclusive, child, end_exclusive, start))]

    def roster_size(self, group, day):
        return self.sql.scalar("""
            SELECT count(DISTINCT tre) FROM LICH_SU_XEP_LOP WHERE lop=? AND quyet_dinh='Đã duyệt'
              AND dien_di_hoc=1 AND tu_ngay<=? AND (den_ngay IS NULL OR den_ngay>?)
        """, (group, day, day))

    def class_size_without(self, group, child, day):
        return self.sql.scalar("""
            SELECT count(DISTINCT tre) FROM LICH_SU_XEP_LOP WHERE lop=? AND tre<>? AND quyet_dinh='Đã duyệt'
              AND dien_di_hoc=1 AND tu_ngay<=? AND (den_ngay IS NULL OR den_ngay>?)
        """, (group, child, day, day))

    def roster(self, group, day):
        return self.sql.rows("""
            SELECT * FROM LICH_SU_XEP_LOP WHERE lop=? AND dien_di_hoc=1 AND quyet_dinh='Đã duyệt'
              AND tu_ngay<=? AND (den_ngay IS NULL OR ?<den_ngay)
        """, (group, day, day))

    def has_withdrawal(self, child, day):
        return self.sql.exists("""
            SELECT 1 FROM LICH_SU_XEP_LOP WHERE tre=? AND loai='Thôi học' AND quyet_dinh='Đã duyệt'
              AND tu_ngay<=? AND (den_ngay IS NULL OR ?<den_ngay)
        """, (child, day, day))

    def child_exists(self, child):
        return self.sql.exists("SELECT 1 FROM TRE WHERE id=?", (child,))

    def class_by_code(self, code):
        return self.sql.scalar("SELECT id FROM LOP WHERE ma=? COLLATE NOCASE ORDER BY nam_hoc DESC LIMIT 1", (code,))

    def active_class_term(self, group, day):
        return self.sql.row("""
            SELECT * FROM HIEU_LUC_LOP WHERE lop=? AND trang_thai='Hoạt động' AND tu_ngay<=?
            AND (den_ngay IS NULL OR ?<den_ngay) ORDER BY tu_ngay DESC LIMIT 1
        """, (group, day, day))

    def pending_for(self, child):
        return self.sql.exists("SELECT 1 FROM LICH_SU_XEP_LOP WHERE tre=? AND quyet_dinh='Chờ duyệt'", (child,))

    def capacity_conflict(self, group, child, start, end, cap, include_pending=False):
        return self.sql.row("""WITH terms AS (
            SELECT tu_ngay,den_ngay,chi_tieu FROM HIEU_LUC_LOP WHERE lop=? AND trang_thai='Hoạt động'
              AND (den_ngay IS NULL OR den_ngay>?) AND (? IS NULL OR tu_ngay<?)
        ), roster AS (
            SELECT tre,tu_ngay,den_ngay FROM LICH_SU_XEP_LOP WHERE lop=? AND tre<>? AND dien_di_hoc=1
              AND (quyet_dinh='Đã duyệt' OR (? AND quyet_dinh='Chờ duyệt'))
              AND (den_ngay IS NULL OR den_ngay>?) AND (? IS NULL OR tu_ngay<?)
        ), boundaries(day) AS (
            SELECT ? UNION SELECT tu_ngay FROM roster WHERE tu_ngay>? UNION SELECT tu_ngay FROM terms WHERE tu_ngay>?
        )
        SELECT b.day,min(t.chi_tieu,?) AS target
        FROM boundaries b JOIN terms t ON t.tu_ngay<=b.day AND (t.den_ngay IS NULL OR t.den_ngay>b.day)
        LEFT JOIN roster r ON r.tu_ngay<=b.day AND (r.den_ngay IS NULL OR r.den_ngay>b.day)
        GROUP BY b.day,t.chi_tieu HAVING count(DISTINCT r.tre)>=target ORDER BY b.day LIMIT 1""",
        (group, start, end, end, group, child, include_pending, start, end, end, start, start, start, cap))

    def next_approved_start(self, child, start):
        return self.sql.scalar("""SELECT min(tu_ngay) FROM LICH_SU_XEP_LOP
            WHERE tre=? AND quyet_dinh='Đã duyệt' AND tu_ngay>=?""", (child, start))

    def add(self, **values):
        return self.sql.insert("LICH_SU_XEP_LOP", **values)

    def set_end(self, placement_id, end):
        self.sql.update("LICH_SU_XEP_LOP", placement_id, den_ngay=end)

    def set_decision(self, placement_id, decision):
        self.sql.update("LICH_SU_XEP_LOP", placement_id, quyet_dinh=decision)

    def close_previous(self, child, start):
        """Kết thúc mọi khoảng đã duyệt của trẻ đang phủ ngày start."""
        self.sql.execute("""UPDATE LICH_SU_XEP_LOP SET den_ngay=?
            WHERE tre=? AND quyet_dinh='Đã duyệt' AND tu_ngay<? AND (den_ngay IS NULL OR den_ngay>?)""",
                         (start, child, start, start))


class PlacementScreen:
    """MH-05: danh sách theo ngày, chờ xếp, biến động, sĩ số."""

    def render(self, view):
        view.panel("roster", "Danh sách theo ngày", f"""SELECT x.id,t.ma,t.ho_ten,x.tre,l.ma AS lop,x.loai,x.tu_ngay,
                   x.den_ngay FROM LICH_SU_XEP_LOP x JOIN TRE t ON t.id=x.tre JOIN LOP l ON l.id=x.lop
                   WHERE {ACTIVE} ORDER BY l.ma,t.ma""")
        view.panel("unassigned", "Chờ xếp", """SELECT d.id,d.ma,t.id AS tre,t.ho_ten,d.ngay_du_kien,d.trang_thai
                   FROM DOT_TIEP_NHAN d JOIN TRE t ON t.id=d.tre WHERE d.trang_thai='Đã duyệt' AND NOT EXISTS (
                   SELECT 1 FROM LICH_SU_XEP_LOP x WHERE x.tre=d.tre AND x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt'
                   AND x.tu_ngay>=d.ngay_du_kien) ORDER BY d.id""")
        view.panel("moves", "Biến động", """SELECT x.id,t.ma,t.ho_ten,x.tre,l.ma AS lop,x.loai,x.tu_ngay,x.den_ngay,
                   x.luc_ghi,x.ly_do,x.quyet_dinh,l.nhom_tuoi,
                   CASE WHEN l.nhom_tuoi GLOB '[3-5]-[4-6] tuổi'
                          AND CAST(substr(coalesce(l.nam_hoc,x.tu_ngay),1,4) AS INTEGER)
                              - CAST(substr(t.ngay_sinh,1,4) AS INTEGER) <> CAST(substr(l.nhom_tuoi,1,1) AS INTEGER)
                        THEN 'Đối chiếu nhóm tuổi theo năm sinh' END AS canh_bao_nhom_tuoi,
                   CASE WHEN x.dien_di_hoc=1 AND (x.quyet_dinh='Chờ duyệt'
                           OR (x.quyet_dinh='Đã duyệt' AND x.tu_ngay>:day)) THEN 'Đã xếp dự kiến'
                        WHEN x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt'
                           AND x.tu_ngay<=:day AND (x.den_ngay IS NULL OR :day<x.den_ngay)
                             THEN 'Đủ điều kiện bắt đầu học' END AS moc_ho_so FROM LICH_SU_XEP_LOP x JOIN TRE t ON t.id=x.tre
                   LEFT JOIN LOP l ON l.id=x.lop ORDER BY x.id""")
        view.panel("rollup", "Sĩ số theo ngày", f"""SELECT l.id,l.ma,count(DISTINCT x.tre) AS si_so
                   FROM LOP l LEFT JOIN LICH_SU_XEP_LOP x ON x.lop=l.id AND {ACTIVE} GROUP BY l.id ORDER BY l.id""")
