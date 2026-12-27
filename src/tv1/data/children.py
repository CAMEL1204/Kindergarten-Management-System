"""NV01 - Truy cập TRE, DOT_TIEP_NHAN, GIAY_TO_TIEP_NHAN, GIAM_HO, NGUOI_LIEN_HE,
GIAY_UY_QUYEN, LUU_Y, LICH_SU_HO_SO (kho D2). Cài CustodyQuery cho TV2."""
from ...shared.contracts import CustodyQuery
from ..domain.children import IntakeChecklist, same_name


class ChildRepository(CustodyQuery):
    def __init__(self, sql):
        self.sql = sql

    # CustodyQuery
    def guardian(self, guardian_id):
        return self.sql.get("GIAM_HO", guardian_id)

    def authorization(self, authorization_id):
        return self.sql.get("GIAY_UY_QUYEN", authorization_id)

    def child(self, child_id):
        return self.sql.get("TRE", child_id)

    def same_name_children(self, full_name, birthdate, exclude=0):
        """Mọi trẻ khác có cùng họ tên và ngày sinh (YC-HS-01)."""
        return [row for row in self.sql.rows("SELECT id,ma,ho_ten,dinh_danh FROM TRE WHERE ngay_sinh=? AND id<>? "
                                             "ORDER BY id", (birthdate, exclude)) if same_name(row["ho_ten"], full_name)]

    def add_child(self, code, full_name, birthdate, identifier):
        return self.sql.insert("TRE", ma=code, ho_ten=full_name, ngay_sinh=birthdate, dinh_danh=identifier)

    def open_intake(self, child, exclude=0):
        """Hồ sơ tiếp nhận đang nháp hoặc chờ duyệt của trẻ: mỗi trẻ chỉ một hồ sơ đang xử lý."""
        return self.sql.row("""SELECT * FROM DOT_TIEP_NHAN WHERE tre=? AND id<>?
                               AND trang_thai IN ('Nháp','Chờ duyệt') ORDER BY id LIMIT 1""", (child, exclude))

    def intake_by_code(self, code):
        return self.sql.row("SELECT * FROM DOT_TIEP_NHAN WHERE ma=? COLLATE NOCASE", (code,))

    def child_has_other_intake(self, child, intake_id):
        return self.sql.exists("SELECT 1 FROM DOT_TIEP_NHAN WHERE tre=? AND id<>?", (child, intake_id))

    def intake_checklist(self, intake_id, day):
        record = self.intake(intake_id)
        papers = self.sql.rows("SELECT loai,moc_nop,doi_chieu,ngay_nhan FROM GIAY_TO_TIEP_NHAN WHERE dot=? ORDER BY id",
                               (intake_id,))
        return IntakeChecklist(self.intake_has_prior_approval(record["tre"], intake_id),
                               self.has_current_main_guardian(record["tre"], day), papers, day)

    def add_intake(self, **values):
        return self.sql.insert("DOT_TIEP_NHAN", **values)

    def intake(self, intake_id):
        return self.sql.get("DOT_TIEP_NHAN", intake_id)

    def decide_intake(self, intake_id, **values):
        self.sql.update("DOT_TIEP_NHAN", intake_id, **values)

    def latest_intake_before(self, child, day):
        return self.sql.row("""SELECT d.id,d.trang_thai FROM DOT_TIEP_NHAN d WHERE d.tre=? AND d.ngay_du_kien<=?
                               ORDER BY d.ngay_dang_ky DESC,d.id DESC LIMIT 1""", (child, day))

    def intake_has_prior_approval(self, child, intake_id):
        return self.sql.exists("""SELECT 1 FROM DOT_TIEP_NHAN
                                  WHERE tre=? AND id<>? AND trang_thai='Đã duyệt'""", (child, intake_id))

    def papers_complete(self, intake_id, day):
        """Có ít nhất một giấy tờ và mọi giấy tờ đến hạn đều đã đối chiếu, đã nhận."""
        return bool(self.sql.scalar("""
            SELECT count(*)>0 AND sum(doi_chieu<>'Đã đối chiếu' OR ngay_nhan IS NULL)=0
            FROM GIAY_TO_TIEP_NHAN WHERE dot=? AND (moc_nop IS NULL OR moc_nop<=?)""", (intake_id, day)))

    def add_paper(self, **values):
        return self.sql.insert("GIAY_TO_TIEP_NHAN", **values)

    def paper_by_type(self, intake_id, kind):
        return self.sql.row("SELECT * FROM GIAY_TO_TIEP_NHAN WHERE dot=? AND loai=? COLLATE NOCASE ORDER BY id LIMIT 1",
                            (intake_id, kind))

    def paper(self, key):
        return self.sql.row("""SELECT g.*,d.tre FROM GIAY_TO_TIEP_NHAN g JOIN DOT_TIEP_NHAN d ON d.id=g.dot
                            WHERE g.id=?""", (self.sql.get("GIAY_TO_TIEP_NHAN", key)["id"],))

    def contact(self, key):
        return self.sql.get("NGUOI_LIEN_HE", key)

    def contact_children(self, key):
        return [row[0] for row in self.sql.rows("""SELECT tre FROM GIAM_HO WHERE nguoi=?
            UNION SELECT h.tre FROM GIAY_UY_QUYEN u JOIN GIAM_HO h ON h.id=u.giamHo WHERE u.nguoiNhan=?""", (key, key))]

    def update_record(self, table, key, values):
        self.sql.update(table, key, **values)

    def current_main(self, child, day):
        return self.sql.row("""SELECT * FROM GIAM_HO WHERE tre=? AND chinh=1 AND tu_ngay<=?
            AND (den_ngay IS NULL OR den_ngay>?) ORDER BY id DESC LIMIT 1""", (child, day, day))

    def pending_main(self, child):
        return self.sql.exists("""SELECT 1 FROM LICH_SU_HO_SO
            WHERE tre=? AND doi_tuong='GIAM_HO' AND truong='chinh' AND ket_qua='Chờ duyệt'""", (child,))

    def future_main(self, child, day):
        return self.sql.exists("SELECT 1 FROM GIAM_HO WHERE tre=? AND chinh=1 AND tu_ngay>?", (child, day))

    def switch_main(self, old, new, day):
        for row, flag in ((old, 0), (new, 1)):
            if row is None:
                continue
            if row["tu_ngay"] == day:
                self.sql.update("GIAM_HO", row["id"], chinh=flag)
                continue
            self.sql.update("GIAM_HO", row["id"], den_ngay=day)
            self.sql.insert("GIAM_HO", tre=row["tre"], nguoi=row["nguoi"], quan_he=row["quan_he"],
                            chinh=flag, tu_ngay=day, den_ngay=row["den_ngay"])

    def authorization_overlaps(self, child, recipient, start, end, stamp):
        return self.sql.exists("""SELECT 1 FROM GIAY_UY_QUYEN u JOIN GIAM_HO h ON h.id=u.giamHo
            WHERE h.tre=? AND u.nguoiNhan=? AND u.tu_ngay<? AND u.den_ngay>?
              AND (u.luc_thu_hoi IS NULL OR u.luc_thu_hoi>?)""", (child, recipient, end, start, stamp))

    def add_authorization(self, **values):
        return self.sql.insert("GIAY_UY_QUYEN", **values)

    def revoke_authorization(self, authorization_id, stamp):
        self.sql.update("GIAY_UY_QUYEN", authorization_id, luc_thu_hoi=stamp)

    def authorization_used_after(self, authorization_id, stamp):
        return self.sql.exists("""SELECT 1 FROM LUOT_GIAO_NHAN WHERE uyQuyen=? AND luc_thuc_te>=?
                               AND trang_thai<>'Đã hủy'""", (authorization_id, stamp))

    def add_care_note(self, **values):
        return self.sql.insert("LUU_Y", **values)

    def care_note(self, note_id):
        return self.sql.get("LUU_Y", note_id)

    def set_care_status(self, note_id, status):
        self.sql.update("LUU_Y", note_id, trang_thai=status)

    def has_current_main_guardian(self, child, day):
        return self.sql.exists("SELECT 1 FROM GIAM_HO WHERE tre=? AND chinh=1 AND (den_ngay IS NULL OR den_ngay>?)",
                               (child, day))

    def guardian_for_person(self, child, person, day):
        return self.sql.row("""SELECT * FROM GIAM_HO WHERE tre=? AND nguoi=? AND tu_ngay<=?
            AND (den_ngay IS NULL OR den_ngay>?)""", (child, person, day, day))

    def add_contact(self, **values):
        return self.sql.insert("NGUOI_LIEN_HE", **values)

    def contact_by_identity(self, identifier):
        return self.sql.row("SELECT * FROM NGUOI_LIEN_HE WHERE dinh_danh=? ORDER BY id LIMIT 1", (identifier,))

    def log_contact_changes(self, actor, stamp, row, values, basis):
        for key, value in values.items():
            if value != row[key]:
                self.sql.insert("LICH_SU_LIEN_HE", nguoi=row["id"], truong=key, gia_tri_truoc=row[key],
                                gia_tri_sau=value, can_cu=basis, nguoi_thuc_hien=actor, luc_thuc_hien=stamp)

    def child_by_code(self, code):
        return self.sql.row("SELECT * FROM TRE WHERE ma=? COLLATE NOCASE", (code,))

    def child_by_identity(self, identifier):
        return self.sql.row("SELECT * FROM TRE WHERE dinh_danh=?", (identifier,))

    def add_guardian(self, child, person, is_main, start, relation):
        return self.sql.insert("GIAM_HO", tre=child, nguoi=person, chinh=is_main, tu_ngay=start, quan_he=relation)

    def add_history(self, **values):
        return self.sql.insert("LICH_SU_HO_SO", **values)

    def history(self, history_id):
        return self.sql.get("LICH_SU_HO_SO", history_id)

    def decide_history(self, history_id, **values):
        self.sql.update("LICH_SU_HO_SO", history_id, **values)

    def set_birthdate(self, child, birthdate):
        self.sql.update("TRE", child, ngay_sinh=birthdate)


ACTIVE = "x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt' AND x.tu_ngay<=:day AND (x.den_ngay IS NULL OR :day<x.den_ngay)"


class ChildScreen:
    """MH-04: giáo viên xem hồ sơ trẻ trong lớp được phân công."""

    CARE = """u.id,t.ma,t.ho_ten,u.tre,u.noi_dung,u.can_cu,u.tu_ngay,u.den_ngay,
              CASE WHEN u.ly_do_tu_choi IS NOT NULL THEN 'Từ chối' ELSE u.trang_thai END AS trang_thai"""

    @staticmethod
    def _mark_missing(day, children, intakes, papers, guardians):
        """Hồ sơ nháp hoặc chờ duyệt ghi rõ mục còn thiếu theo cùng quy tắc với lúc trình và lúc duyệt.
        Hồ sơ đã duyệt ghi giấy tờ còn hẹn bổ sung để Văn phòng theo dõi tiếp (QT-HS-01).
        Dùng các dòng đã tải, không truy vấn từng trẻ."""
        approved = {row["tre"] for row in intakes if row["trang_thai"] == "Đã duyệt"}
        main = {row["tre"] for row in guardians if row["chinh"] and
                (not row["den_ngay"] or row["den_ngay"] > day)}
        by_intake = {}
        for paper in papers:
            by_intake.setdefault(paper["dot"], []).append(paper)
        missing = {}
        for row in intakes:
            own = by_intake.get(row["id"], [])
            if row["trang_thai"] in ("Nháp", "Chờ duyệt"):
                missing[row["id"]] = IntakeChecklist(row["tre"] in approved, row["tre"] in main, own, day).text() or None
            elif row["trang_thai"] == "Đã duyệt":
                missing[row["id"]] = IntakeChecklist.outstanding(own) or None
            row["con_thieu"] = missing.get(row["id"])
        for row in children:
            row["con_thieu"] = missing.get(row["dot"])

    def render(self, view):
        if view.actor.is_teacher:
            self._teacher_profiles(view)
            return
        children = view.panel("children", "Hồ sơ trẻ", """WITH profiles AS (
            SELECT t.id,t.ma,t.ho_ten,t.ngay_sinh,t.dinh_danh,
                   l.ma AS lop,l.id AS _lop,
                   CASE WHEN a.id IS NOT NULL THEN 'Đủ điều kiện bắt đầu học'
                        WHEN EXISTS (SELECT 1 FROM LICH_SU_XEP_LOP k WHERE k.tre=t.id AND k.dien_di_hoc=1
                           AND (k.quyet_dinh='Chờ duyệt' OR (k.quyet_dinh='Đã duyệt' AND k.tu_ngay>:day)))
                             THEN 'Đã xếp dự kiến'
                        WHEN d.trang_thai='Đã duyệt' THEN 'Đủ điều kiện tiếp nhận'
                   END AS moc_ho_so,
                   CASE WHEN x.dien_di_hoc=1 THEN 'Đang học'
                        WHEN x.id IS NOT NULL THEN x.loai
                        WHEN d.trang_thai='Đã duyệt' OR d.id IS NULL THEN 'Chưa xếp lớp'
                        ELSE d.trang_thai END AS trang_thai,
                   d.id AS dot,d.trang_thai AS tiep_nhan,NULL AS con_thieu
            FROM TRE t LEFT JOIN LICH_SU_XEP_LOP x ON x.id=(SELECT y.id FROM LICH_SU_XEP_LOP y
                WHERE y.tre=t.id AND y.quyet_dinh='Đã duyệt' AND y.tu_ngay<=:day
                AND (y.den_ngay IS NULL OR y.den_ngay>:day)
                AND (y.loai<>'Nghỉ dài ngày' OR EXISTS (SELECT 1 FROM LICH_SU_XEP_LOP k WHERE k.tre=t.id
                    AND k.dien_di_hoc=1 AND k.quyet_dinh='Đã duyệt' AND k.tu_ngay<=:day
                    AND (k.den_ngay IS NULL OR k.den_ngay>:day)))
                ORDER BY y.loai='Nghỉ dài ngày' DESC,y.tu_ngay DESC,y.id DESC LIMIT 1)
            LEFT JOIN LICH_SU_XEP_LOP a ON a.id=(SELECT y.id FROM LICH_SU_XEP_LOP y WHERE y.tre=t.id AND y.dien_di_hoc=1
                AND y.quyet_dinh='Đã duyệt' AND y.tu_ngay<=:day AND (y.den_ngay IS NULL OR y.den_ngay>:day)
                ORDER BY y.tu_ngay DESC,y.id DESC LIMIT 1)
            LEFT JOIN LOP l ON l.id=a.lop LEFT JOIN DOT_TIEP_NHAN d ON d.id=(SELECT y.id FROM DOT_TIEP_NHAN y
                WHERE y.tre=t.id AND y.ngay_dang_ky<=:day ORDER BY y.ngay_dang_ky DESC,y.id DESC LIMIT 1)
            )
            SELECT * FROM profiles WHERE (:child_group IS NULL OR _lop=:child_group)
              AND (:child_status='' OR trang_thai=:child_status) ORDER BY ma""")
        intakes = view.panel("intakes", "Đợt tiếp nhận", """SELECT d.id,d.ma,t.ma AS ma_tre,d.tre,t.ho_ten,t.ngay_sinh,
                   t.dinh_danh,d.kenh,d.ngay_dang_ky,d.ngay_du_kien,d.doi_chieu,d.trang_thai,
                   NULL AS con_thieu,d.ly_do FROM DOT_TIEP_NHAN d JOIN TRE t ON t.id=d.tre ORDER BY d.id""")
        papers = view.panel("papers", "Giấy tờ", """SELECT g.id,d.ma,g.dot,g.loai,g.moc_nop,g.doi_chieu,g.hen_bo_sung,g.ngay_nhan
                   FROM GIAY_TO_TIEP_NHAN g JOIN DOT_TIEP_NHAN d ON d.id=g.dot ORDER BY g.id""")
        guardians = view.panel("guardians", "Giám hộ", """SELECT h.id,t.ma,h.tre,h.nguoi,n.ho_ten,h.quan_he,h.chinh,n.dinh_danh,
                   n.sdt,h.tu_ngay,h.den_ngay
                   FROM GIAM_HO h JOIN NGUOI_LIEN_HE n ON n.id=h.nguoi JOIN TRE t ON t.id=h.tre""")
        self._mark_missing(view.actor.day, children, intakes, papers, guardians)
        view.panel("authorizations", "Ủy quyền cố định", """SELECT u.id,t.ma,u.giamHo,n.id AS nguoiNhan,n.ho_ten,
                   u.so_giay,u.tu_ngay,u.den_ngay,u.luc_hieu_luc,u.luc_thu_hoi FROM GIAY_UY_QUYEN u
                   JOIN NGUOI_LIEN_HE n ON n.id=u.nguoiNhan JOIN GIAM_HO h ON h.id=u.giamHo JOIN TRE t ON t.id=h.tre""")
        view.panel("contacts", "Người liên hệ", "SELECT id,ho_ten,quan_he,sdt,dinh_danh FROM NGUOI_LIEN_HE ORDER BY id")
        view.panel("contact_history", "Lịch sử liên hệ", """SELECT id,nguoi,truong,
                   CASE WHEN truong<>'dinh_danh' THEN gia_tri_truoc END AS gia_tri_truoc,
                   CASE WHEN truong<>'dinh_danh' THEN gia_tri_sau END AS gia_tri_sau,
                   can_cu,nguoi_thuc_hien,luc_thuc_hien FROM LICH_SU_LIEN_HE ORDER BY id DESC""")
        view.panel("care", "Lưu ý chăm sóc", f"SELECT {self.CARE},u.ly_do_tu_choi FROM LUU_Y u JOIN TRE t ON t.id=u.tre")
        view.panel("history", "Lịch sử hồ sơ", """SELECT id,tre,doi_tuong,khoa_ban_ghi,truong,ket_qua,luc_de_nghi,luc_duyet,
                   can_cu,nguoi_de_nghi,nguoi_thuc_hien,nguoi_duyet,luc_thuc_hien,ly_do,
                   CASE WHEN truong<>'dinh_danh' THEN gia_tri_truoc END AS gia_tri_truoc,
                   CASE WHEN truong<>'dinh_danh' THEN gia_tri_de_nghi END AS gia_tri_de_nghi,
                   CASE WHEN truong='ngay_sinh' THEN gia_tri_truoc END AS ngay_sinh_truoc,
                   CASE WHEN truong='ngay_sinh' THEN gia_tri_de_nghi END AS ngay_sinh_de_nghi
                   FROM LICH_SU_HO_SO ORDER BY id""")

    def _teacher_profiles(self, view):
        in_class = "JOIN LICH_SU_XEP_LOP x ON x.tre=t.id"
        view.panel("children", "Danh sách lớp", f"""SELECT t.id,t.ma,t.ho_ten,t.ngay_sinh,t.dinh_danh,
                   l.ma AS lop,l.nhom_tuoi,l.nam_hoc,x.tu_ngay AS ngay_vao_lop,'Đang học' AS trang_thai,x.lop AS _lop
                   FROM TRE t {in_class} JOIN LOP l ON l.id=x.lop WHERE {ACTIVE}
                   ORDER BY l.ma,t.ho_ten,t.ma""", scoped=True)
        view.panel("guardians", "Giám hộ và liên hệ", f"""SELECT h.tre,n.ho_ten,h.quan_he,n.sdt,h.chinh,x.lop AS _lop
                   FROM GIAM_HO h JOIN NGUOI_LIEN_HE n ON n.id=h.nguoi JOIN TRE t ON t.id=h.tre
                   {in_class} WHERE {ACTIVE} AND h.tu_ngay<=:day AND (h.den_ngay IS NULL OR :day<h.den_ngay)
                   ORDER BY h.chinh DESC,h.id""", scoped=True)
        view.panel("authorizations", "Người được ủy quyền", f"""SELECT h.tre,n.ho_ten,n.quan_he,n.sdt,u.so_giay,
                   u.tu_ngay,u.den_ngay,u.luc_hieu_luc,u.luc_thu_hoi,x.lop AS _lop
                   FROM GIAY_UY_QUYEN u JOIN GIAM_HO h ON h.id=u.giamHo
                   JOIN NGUOI_LIEN_HE n ON n.id=u.nguoiNhan JOIN TRE t ON t.id=h.tre
                   {in_class} WHERE {ACTIVE} AND h.tu_ngay<=:day AND (h.den_ngay IS NULL OR :day<h.den_ngay)
                   AND u.tu_ngay<=:day AND :day<u.den_ngay
                   AND (u.luc_hieu_luc IS NULL OR date(u.luc_hieu_luc)<=:day)
                   AND (u.luc_thu_hoi IS NULL OR date(u.luc_thu_hoi)>=:day)
                   ORDER BY u.id""", scoped=True)
        view.panel("intakes", "Tiếp nhận", f"""SELECT d.tre,d.ma,d.kenh,d.ngay_dang_ky,d.ngay_du_kien,d.trang_thai,
                   x.lop AS _lop FROM DOT_TIEP_NHAN d JOIN TRE t ON t.id=d.tre
                   {in_class} WHERE {ACTIVE} AND d.ngay_dang_ky<=:day ORDER BY d.ngay_dang_ky DESC,d.id DESC""",
                   scoped=True)
        view.panel("papers", "Giấy tờ tiếp nhận", f"""SELECT d.tre,d.ma AS ma_dot,g.loai,g.doi_chieu,
                   g.moc_nop,g.hen_bo_sung,g.ngay_nhan,x.lop AS _lop FROM GIAY_TO_TIEP_NHAN g
                   JOIN DOT_TIEP_NHAN d ON d.id=g.dot JOIN TRE t ON t.id=d.tre
                   {in_class} WHERE {ACTIVE} AND d.ngay_dang_ky<=:day ORDER BY d.ngay_dang_ky DESC,g.id""",
                   scoped=True)
        view.panel("care", "Lưu ý chăm sóc", f"""SELECT {self.CARE},x.lop AS _lop FROM LUU_Y u JOIN TRE t ON t.id=u.tre
                   {in_class} WHERE {ACTIVE} AND u.tu_ngay<=:day
                   AND (u.den_ngay IS NULL OR :day<u.den_ngay) AND u.ly_do_tu_choi IS NULL""", scoped=True)
