"""NV05 - Truy cập PHUONG_AN_PHAN_CONG, PHAN_CONG, DON_NGHI (kho D6). Cài TeachingScope, HomeroomQuery cho TV1."""
from ...shared.contracts import HomeroomQuery, TeachingScope
from .staff import StaffRepository

APPROVED_LINE = "(a.trang_thai='Đã duyệt' OR (p.phuongAn IS NULL AND p.trang_thai='Đã duyệt'))"


class ScheduleRepository(TeachingScope, HomeroomQuery):
    def __init__(self, sql):
        self.sql = sql

    # HomeroomQuery
    def homeroom_line(self, group, day):
        return self.sql.row(f"""
            SELECT p.id,p.lop,p.giaoVien,p.ca,p.bat_dau,p.ket_thuc,p.tu_ngay,p.den_ngay
            FROM PHAN_CONG p LEFT JOIN PHUONG_AN_PHAN_CONG a ON a.id=p.phuongAn
            WHERE p.lop=:g AND p.vai_tro='Chủ nhiệm' AND p.tu_ngay<=:d AND (p.den_ngay IS NULL OR :d<p.den_ngay)
              AND {APPROVED_LINE} ORDER BY p.tu_ngay DESC,p.id DESC LIMIT 1
        """, {"g": group, "d": day})

    def on_short_leave(self, staff, day):
        return self.sql.exists("""SELECT 1 FROM DON_NGHI WHERE nhanSu=? AND quyet_dinh='Đã duyệt'
                                  AND tu_ngay<=? AND ?<den_ngay""", (staff, day, day))

    # TeachingScope
    TEACHING_ON_DAY = f"""SELECT 1 FROM PHAN_CONG p LEFT JOIN PHUONG_AN_PHAN_CONG a ON a.id=p.phuongAn
            WHERE p.giaoVien=:s AND p.lop=:g AND p.tu_ngay<=day AND (p.den_ngay IS NULL OR day<p.den_ngay)
              AND (:t IS NULL OR (p.bat_dau<=:t AND :t<p.ket_thuc))
              AND {APPROVED_LINE}
              AND NOT EXISTS (SELECT 1 FROM DON_NGHI n WHERE n.nhanSu=:s AND n.quyet_dinh='Đã duyệt'
                  AND n.tu_ngay<=day AND day<n.den_ngay)
              AND NOT EXISTS (SELECT 1 FROM BIEN_DONG_NHAN_SU b WHERE b.nhanSu=:s AND b.nguoi_xac_nhan IS NOT NULL
                  AND b.trang_thai IN ('Nghỉ','Tạm nghỉ') AND b.tu_ngay<=day AND (b.den_ngay IS NULL OR day<b.den_ngay))"""

    def is_teaching(self, staff, group, day, hour=None):
        return self.last_teaching_day(staff, group, day, day, hour) is not None

    def class_assigned(self, group, from_day=None, until=None):
        # Dòng thuộc phương án không có trạng thái riêng, lấy theo phương án.
        return self.sql.exists("""SELECT 1 FROM PHAN_CONG p LEFT JOIN PHUONG_AN_PHAN_CONG a ON a.id=p.phuongAn
                 WHERE p.lop=? AND (? IS NULL OR (coalesce(p.trang_thai,a.trang_thai) IN ('Đã duyệt','Chờ duyệt')
                  AND (p.den_ngay IS NULL OR p.den_ngay>?) AND (? IS NULL OR p.tu_ngay<?)))""",
                               (group, from_day, from_day, until, until))

    def last_teaching_day(self, staff, group, start, end, hour=None):
        return self.sql.scalar(f"""
            WITH RECURSIVE days(day) AS (
                SELECT :end WHERE :end>=:start
                UNION ALL SELECT date(day,'-1 day') FROM days WHERE day>:start
            )
            SELECT day FROM days WHERE EXISTS ({self.TEACHING_ON_DAY}) LIMIT 1
        """, {"s": staff, "g": group, "start": start, "end": end, "t": hour})

    def add_plan(self, **values):
        return self.sql.insert("PHUONG_AN_PHAN_CONG", **values)

    def plan(self, plan_id):
        return self.sql.get("PHUONG_AN_PHAN_CONG", plan_id)

    def update_plan(self, plan_id, **values):
        self.sql.update("PHUONG_AN_PHAN_CONG", plan_id, **values)

    def plan_has_lines(self, plan_id):
        return self.sql.exists("SELECT 1 FROM PHAN_CONG WHERE phuongAn=?", (plan_id,))

    def plan_lines(self, plan_id):
        return self.sql.rows("SELECT * FROM PHAN_CONG WHERE phuongAn=?", (plan_id,))

    def add_line(self, **values):
        return self.sql.insert("PHAN_CONG", **values)

    def line(self, line_id):
        return self.sql.get("PHAN_CONG", line_id)

    def update_line(self, line_id, **values):
        self.sql.update("PHAN_CONG", line_id, **values)

    def delete_line(self, line_id):
        self.sql.execute("DELETE FROM PHAN_CONG WHERE id=?", (line_id,))

    def staff_change(self, change_id):
        return self.sql.get("BIEN_DONG_NHAN_SU", change_id)

    def conflicts(self, row, plan=None):
        """Dòng trùng giáo viên cùng ca hoặc trùng chủ nhiệm cùng lớp trong khoảng chồng nhau (QT-PC-02).

        row chưa lưu thì không có id. Chỉ so với dòng đã duyệt và dòng cùng phương án plan.
        """
        row = dict(row)
        return self.sql.rows("""
            SELECT p.*,l.ma AS ma_lop,n.ho_ten FROM PHAN_CONG p LEFT JOIN PHUONG_AN_PHAN_CONG a ON a.id=p.phuongAn
            JOIN XEM_LOP l ON l.id=p.lop JOIN NHAN_SU n ON n.id=p.giaoVien
            WHERE p.id<>:id AND p.id<>coalesce(:replace,-1)
                AND (a.trang_thai='Đã duyệt' OR p.trang_thai='Đã duyệt' OR p.phuongAn=:plan)
                AND (:end IS NULL OR p.tu_ngay<:end) AND (p.den_ngay IS NULL OR :start<p.den_ngay)
                AND p.bat_dau<:finish AND :begin<p.ket_thuc
                AND (p.giaoVien=:staff OR (p.lop=:group AND p.vai_tro='Chủ nhiệm' AND :role='Chủ nhiệm'))
                AND NOT EXISTS (SELECT 1 FROM PHAN_CONG q WHERE q.phuongAn=:plan AND q.thayThe=p.id
                                AND q.tu_ngay<=:start)
            ORDER BY p.giaoVien=:staff DESC,p.id
        """, {"id": row.get("id", 0), "replace": row.get("thayThe"), "plan": plan, "start": row["tu_ngay"],
              "end": row.get("den_ngay"),
              "begin": row["bat_dau"], "finish": row["ket_thuc"], "staff": row["giaoVien"], "group": row["lop"],
              "role": row["vai_tro"]})

    def add_leave(self, **values):
        return self.sql.insert("DON_NGHI", **values)

    def leave_overlap(self, staff, start, end):
        """Đơn nghỉ chờ duyệt hoặc đã duyệt của giáo viên chồng khoảng [start, end)."""
        return self.sql.exists("""SELECT 1 FROM DON_NGHI WHERE nhanSu=? AND quyet_dinh<>'Từ chối'
                                  AND tu_ngay<? AND ?<den_ngay""", (staff, end, start))

    def leaves_of(self, staff, approved_only=False):
        """Đơn nghỉ đã duyệt của giáo viên, kể cả đơn chờ duyệt nếu không yêu cầu approved_only."""
        return self.sql.rows("""SELECT * FROM DON_NGHI WHERE nhanSu=? AND (quyet_dinh='Đã duyệt'
                                OR (? AND quyet_dinh='Chờ duyệt'))""", (staff, not approved_only))

    def leave(self, leave_id):
        return self.sql.get("DON_NGHI", leave_id)

    def decide_leave(self, leave_id, decision):
        self.sql.update("DON_NGHI", leave_id, quyet_dinh=decision)


class ScheduleScreen:
    """MH-07: giáo viên chỉ thấy lịch và đơn nghỉ của mình."""

    def render(self, view):
        teacher = view.actor.is_teacher
        if not teacher:
            view.panel("plans", "Phương án", """SELECT a.id,a.ma,a.nam_hoc,a.ngay_hieu_luc,a.trang_thai,a.nguoi_lap,
                       a.nguoi_quyet_dinh,a.luc_quyet_dinh,a.ly_do,n.ho_ten AS nguoi_ban_giao,a.y_kien
                       FROM PHUONG_AN_PHAN_CONG a LEFT JOIN NHAN_SU n ON n.id=a.nguoi_ban_giao ORDER BY a.id""")
        condition = " WHERE p.giaoVien=:staff AND (a.trang_thai='Đã duyệt' OR p.trang_thai='Đã duyệt')" if teacher else ""
        teacher_columns = """, s.ho_ten AS nguoi_duoc_thay, a.ly_do AS ghi_chu,
                   CASE WHEN EXISTS (
                       SELECT 1 FROM DON_NGHI d WHERE d.nhanSu=p.giaoVien AND d.quyet_dinh='Đã duyệt'
                       AND d.tu_ngay<=:day AND :day<d.den_ngay
                   ) THEN 'Nghỉ phép' WHEN EXISTS (
                       SELECT 1 FROM BIEN_DONG_NHAN_SU b WHERE b.nhanSu=p.giaoVien AND b.nguoi_xac_nhan IS NOT NULL
                       AND b.trang_thai IN ('Nghỉ','Tạm nghỉ') AND b.tu_ngay<=:day
                       AND (b.den_ngay IS NULL OR :day<b.den_ngay)
                   ) THEN 'Tạm nghỉ' END AS vang_mat""" if teacher else ""
        substitute_join = """ LEFT JOIN PHAN_CONG g ON g.id=p.thayCho AND g.lop=p.lop
                   LEFT JOIN NHAN_SU s ON s.id=g.giaoVien""" if teacher else ""
        view.panel("schedule", "Lịch của tôi" if teacher else "Dòng phân công & dạy thay", """SELECT p.id,n.ma,n.ho_ten,
                   l.ma AS lop,p.giaoVien,p.phuongAn,p.thayCho,p.donNghi,p.bienDong,p.vai_tro,p.ca,p.bat_dau,p.ket_thuc,
                   p.tu_ngay,p.den_ngay,coalesce(p.trang_thai,a.trang_thai) AS trang_thai""" + teacher_columns + """
                   FROM PHAN_CONG p
                   JOIN NHAN_SU n ON n.id=p.giaoVien JOIN XEM_LOP l ON l.id=p.lop
                   LEFT JOIN PHUONG_AN_PHAN_CONG a ON a.id=p.phuongAn""" + substitute_join + condition + " ORDER BY p.id")
        view.panel("leave", "Đơn nghỉ", """SELECT d.id,n.ma,n.ho_ten,d.nhanSu,d.tu_ngay,d.den_ngay,d.ly_do,d.quyet_dinh
                   FROM DON_NGHI d JOIN NHAN_SU n ON n.id=d.nhanSu""" + (" WHERE d.nhanSu=:staff" if teacher else ""))
        if not teacher:
            coverage = view.panel("staffing_coverage", "Bố trí giáo viên theo lớp", """
                WITH coverage AS (
                    SELECT l.id,l.ma,l.nhom_tuoi,
                           count(DISTINCT p.giaoVien) AS so_giao_vien,
                           count(DISTINCT CASE WHEN p.vai_tro='Chủ nhiệm' THEN p.giaoVien END) AS so_chu_nhiem
                    FROM XEM_LOP l JOIN XEM_LOP_HOAT_DONG e ON e.lop=l.id
                        AND e.tu_ngay<=:day AND (e.den_ngay IS NULL OR :day<e.den_ngay)
                    LEFT JOIN PHAN_CONG p ON p.lop=l.id AND p.tu_ngay<=:day
                        AND (p.den_ngay IS NULL OR :day<p.den_ngay)
                        AND (p.trang_thai='Đã duyệt' OR EXISTS (
                            SELECT 1 FROM PHUONG_AN_PHAN_CONG a WHERE a.id=p.phuongAn AND a.trang_thai='Đã duyệt'))
                        AND NOT EXISTS (SELECT 1 FROM DON_NGHI d WHERE d.nhanSu=p.giaoVien
                            AND d.quyet_dinh='Đã duyệt' AND d.tu_ngay<=:day AND :day<d.den_ngay)
                        AND NOT EXISTS (SELECT 1 FROM BIEN_DONG_NHAN_SU b WHERE b.nhanSu=p.giaoVien
                            AND b.nguoi_xac_nhan IS NOT NULL AND b.trang_thai IN ('Nghỉ','Tạm nghỉ')
                            AND b.tu_ngay<=:day AND (b.den_ngay IS NULL OR :day<b.den_ngay))
                    GROUP BY l.id
                )
                SELECT *,CASE WHEN so_chu_nhiem=0 THEN 'Chưa có chủ nhiệm'
                              WHEN so_giao_vien<2 THEN 'Chỉ có một giáo viên'
                              ELSE 'Đủ phân công' END AS trang_thai
                FROM coverage ORDER BY ma""")
            view.add_panel("staffing_warnings", "Lớp cần đối chiếu bố trí giáo viên",
                           [row for row in coverage if row["trang_thai"] != "Đủ phân công"])
            on_leave = {row["nhanSu"] for row in view.rows("""SELECT nhanSu FROM DON_NGHI
                        WHERE quyet_dinh='Đã duyệt' AND tu_ngay<=:day AND :day<den_ngay""")}
            view.add_panel("teachers", "Nhân sự đủ điều kiện đứng lớp",
                           [row for row in StaffRepository(view.sql).eligible_teachers(view.actor.day)
                            if row["id"] not in on_leave], ["id", "ma", "ho_ten"])
