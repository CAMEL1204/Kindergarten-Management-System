"""NV01 - Truy cập TRE, DOT_TIEP_NHAN, GIAY_TO_TIEP_NHAN, GIAM_HO, NGUOI_LIEN_HE,
GIAY_UY_QUYEN, LUU_Y, LICH_SU_HO_SO (kho D2). Cài CustodyQuery cho TV2."""
from ...shared.contracts import CustodyQuery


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

    def find_duplicate(self, full_name, birthdate):
        return self.sql.scalar("SELECT id FROM TRE WHERE ho_ten=? COLLATE NOCASE AND ngay_sinh=?", (full_name, birthdate))

    def add_child(self, code, full_name, birthdate, identifier):
        return self.sql.insert("TRE", ma=code, ho_ten=full_name, ngay_sinh=birthdate, dinh_danh=identifier)

    def has_pending_intake(self, child):
        return self.sql.exists("SELECT 1 FROM DOT_TIEP_NHAN WHERE tre=? AND trang_thai='Chờ duyệt'", (child,))

    def add_intake(self, **values):
        return self.sql.insert("DOT_TIEP_NHAN", **values)

    def intake(self, intake_id):
        return self.sql.get("DOT_TIEP_NHAN", intake_id)

    def decide_intake(self, intake_id, **values):
        self.sql.update("DOT_TIEP_NHAN", intake_id, **values)

    def latest_intake_before(self, child, day):
        return self.sql.row("""SELECT d.id,d.trang_thai FROM DOT_TIEP_NHAN d WHERE d.tre=? AND d.ngay_du_kien<=?
                               ORDER BY d.ngay_dang_ky DESC,d.id DESC LIMIT 1""", (child, day))

    def papers_complete(self, intake_id, day):
        """Có ít nhất một giấy tờ và mọi giấy tờ đến hạn đều đã đối chiếu, đã nhận."""
        return bool(self.sql.scalar("""
            SELECT count(*)>0 AND sum(doi_chieu<>'Đã đối chiếu' OR ngay_nhan IS NULL)=0
            FROM GIAY_TO_TIEP_NHAN WHERE dot=? AND (moc_nop IS NULL OR moc_nop<=?)""", (intake_id, day)))

    def add_paper(self, **values):
        return self.sql.insert("GIAY_TO_TIEP_NHAN", **values)

    def add_authorization(self, **values):
        return self.sql.insert("GIAY_UY_QUYEN", **values)

    def revoke_authorization(self, authorization_id, stamp):
        self.sql.update("GIAY_UY_QUYEN", authorization_id, luc_thu_hoi=stamp)

    def add_care_note(self, **values):
        return self.sql.insert("LUU_Y", **values)

    def care_note(self, note_id):
        return self.sql.get("LUU_Y", note_id)

    def set_care_status(self, note_id, status):
        self.sql.update("LUU_Y", note_id, trang_thai=status)

    def has_current_main_guardian(self, child, day):
        return self.sql.exists("SELECT 1 FROM GIAM_HO WHERE tre=? AND chinh=1 AND (den_ngay IS NULL OR den_ngay>?)",
                               (child, day))

    def add_contact(self, **values):
        return self.sql.insert("NGUOI_LIEN_HE", **values)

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
    """MH-04: giáo viên chỉ thấy lưu ý của trẻ trong lớp; văn phòng, BGH thấy đủ hồ sơ."""

    CARE = "u.id,t.ma,t.ho_ten,u.tre,u.noi_dung,u.can_cu,u.tu_ngay,u.den_ngay,u.trang_thai"

    def render(self, view):
        if view.actor.is_teacher:
            view.panel("care", "Lưu ý chăm sóc", f"""SELECT {self.CARE},x.lop AS _lop FROM LUU_Y u JOIN TRE t ON t.id=u.tre
                       JOIN LICH_SU_XEP_LOP x ON x.tre=t.id WHERE {ACTIVE} AND u.tu_ngay<=:day
                       AND (u.den_ngay IS NULL OR :day<u.den_ngay)""", scoped=True)
            return
        view.panel("children", "Hồ sơ trẻ", "SELECT id,ma,ho_ten,ngay_sinh,dinh_danh FROM TRE ORDER BY ma")
        view.panel("intakes", "Đợt tiếp nhận", """SELECT d.id,d.ma,t.ma AS ma_tre,d.tre,d.ngay_dang_ky,d.ngay_du_kien,
                   d.doi_chieu,d.trang_thai,d.ly_do FROM DOT_TIEP_NHAN d JOIN TRE t ON t.id=d.tre ORDER BY d.id""")
        view.panel("papers", "Giấy tờ", """SELECT g.id,d.ma,g.dot,g.loai,g.moc_nop,g.doi_chieu,g.hen_bo_sung,g.ngay_nhan
                   FROM GIAY_TO_TIEP_NHAN g JOIN DOT_TIEP_NHAN d ON d.id=g.dot ORDER BY g.id""")
        view.panel("guardians", "Giám hộ", """SELECT h.id,t.ma,h.tre,n.ho_ten,h.quan_he,h.chinh,n.dinh_danh
                   FROM GIAM_HO h JOIN NGUOI_LIEN_HE n ON n.id=h.nguoi JOIN TRE t ON t.id=h.tre""")
        view.panel("authorizations", "Ủy quyền cố định", """SELECT u.id,t.ma,u.giamHo,n.id AS nguoiNhan,n.ho_ten,
                   u.so_giay,u.tu_ngay,u.den_ngay,u.luc_thu_hoi FROM GIAY_UY_QUYEN u
                   JOIN NGUOI_LIEN_HE n ON n.id=u.nguoiNhan JOIN GIAM_HO h ON h.id=u.giamHo JOIN TRE t ON t.id=h.tre""")
        view.panel("contacts", "Người liên hệ", "SELECT id,ho_ten,quan_he,dinh_danh FROM NGUOI_LIEN_HE ORDER BY id")
        view.panel("care", "Lưu ý chăm sóc", f"SELECT {self.CARE} FROM LUU_Y u JOIN TRE t ON t.id=u.tre")
        view.panel("history", "Lịch sử hồ sơ", """SELECT id,tre,doi_tuong,khoa_ban_ghi,truong,ket_qua,luc_de_nghi,luc_duyet,
                   ly_do, CASE WHEN truong='ngay_sinh' THEN gia_tri_truoc END AS ngay_sinh_truoc,
                   CASE WHEN truong='ngay_sinh' THEN gia_tri_de_nghi END AS ngay_sinh_de_nghi
                   FROM LICH_SU_HO_SO ORDER BY id""")
