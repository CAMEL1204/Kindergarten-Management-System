"""F1.0 - Truy cập DANH_MUC, LOP, HIEU_LUC_LOP, MIEN_GIAM_TRE, CAU_HINH."""
import re

from ...shared.contracts import CatalogQuery
from ...shared.errors import rule


class CatalogRepository(CatalogQuery):
    def __init__(self, sql):
        self.sql = sql

    # CatalogQuery
    def fee(self, code, day):
        row = self.sql.row("""
            SELECT id,gia_tri FROM DANH_MUC WHERE loai='Biểu phí' AND ma=? AND trang_thai='Đã duyệt'
               AND tu_ngay<=? AND (den_ngay IS NULL OR den_ngay>?) ORDER BY phien DESC LIMIT 1
        """, (code, day, day))
        rule(row and re.fullmatch(r"[0-9]+", row["gia_tri"]), "Thiếu biểu phí có hiệu lực: " + code)
        return row["id"], int(row["gia_tri"])

    def holidays(self):
        return [(r["tu_ngay"], r["den_ngay"]) for r in self.sql.rows(
            "SELECT tu_ngay,den_ngay FROM DANH_MUC WHERE loai='Lịch nghỉ' AND trang_thai='Đã duyệt'")]

    def approved_waivers(self, child, charge_kind, period_code):
        return self.sql.rows("""
            SELECT * FROM MIEN_GIAM_TRE WHERE tre=? AND khoan_ap_dung=? AND trang_thai='Đã duyệt'
              AND tu_ky<=? AND (den_ky IS NULL OR ?<den_ky) ORDER BY id
        """, (child, charge_kind, period_code, period_code))

    def report_deadline(self, metric, department, period, scope):
        return self.sql.scalar("""SELECT han_gui FROM DANH_MUC WHERE chi_tieu=? AND bo_phan=? AND ky=? AND pham_vi=?
                                  AND trang_thai='Đã duyệt' ORDER BY phien DESC LIMIT 1""",
                               (metric, department, period, scope))

    # Danh mục
    def entry(self, entry_id):
        return self.sql.get("DANH_MUC", entry_id)

    def next_revision(self, kind, code):
        return self.sql.scalar("SELECT coalesce(max(phien),0)+1 FROM DANH_MUC WHERE loai=? AND ma=?", (kind, code))

    def add_entry(self, **values):
        return self.sql.insert("DANH_MUC", **values)

    def close_overlapping(self, row):
        """Đóng các phiên đã duyệt cùng mã còn hiệu lực tại ngày bắt đầu của phiên mới."""
        self.sql.execute("""UPDATE DANH_MUC SET den_ngay=? WHERE loai=? AND ma=? AND trang_thai='Đã duyệt'
                            AND tu_ngay<? AND (den_ngay IS NULL OR den_ngay>?)""",
                         (row["tu_ngay"], row["loai"], row["ma"], row["tu_ngay"], row["tu_ngay"]))

    def set_entry_status(self, entry_id, status):
        self.sql.update("DANH_MUC", entry_id, trang_thai=status)

    # Lớp
    def classes(self):
        return self.sql.dicts("SELECT id,ma FROM LOP ORDER BY id")

    def add_class(self, code, year, age_group):
        return self.sql.insert("LOP", ma=code, nam_hoc=year, nhom_tuoi=age_group)

    def add_class_term(self, group, target, start, end):
        return self.sql.insert("HIEU_LUC_LOP", lop=group, chi_tieu=target, trang_thai="Ngừng",
                               tu_ngay=start, den_ngay=end, quyet_dinh="Chưa duyệt")

    def class_term(self, term_id):
        return self.sql.get("HIEU_LUC_LOP", term_id)

    def approve_class_term(self, term_id, decision_number):
        self.sql.update("HIEU_LUC_LOP", term_id, trang_thai="Hoạt động", quyet_dinh=decision_number)

    # Miễn giảm
    def add_waiver(self, **values):
        return self.sql.insert("MIEN_GIAM_TRE", **values)

    def waiver(self, waiver_id):
        return self.sql.get("MIEN_GIAM_TRE", waiver_id)

    def decide_waiver(self, waiver_id, status, actor_id, stamp):
        self.sql.update("MIEN_GIAM_TRE", waiver_id, trang_thai=status, nguoi_duyet=actor_id, luc_duyet=stamp)

    # Cấu hình
    def latest_config(self):
        return self.sql.row("SELECT * FROM CAU_HINH ORDER BY tu_ngay DESC LIMIT 1")

    def close_config(self, config_id, end):
        self.sql.update("CAU_HINH", config_id, den_ngay=end)

    def add_config(self, **values):
        return self.sql.insert("CAU_HINH", **values)


class CatalogScreen:
    """MH-02: danh mục, biểu phí, đơn miễn giảm, lớp."""

    def render(self, view):
        role = view.actor.role
        if role != "vp":
            condition = " WHERE loai IN ('Biểu phí','Miễn giảm','Loại miễn giảm')" if role == "kt" else ""
            view.panel("catalog", "Danh mục & biểu phí", "SELECT * FROM DANH_MUC" + condition + " ORDER BY loai,ma,phien DESC")
            view.panel("waivers", "Đơn miễn giảm", """SELECT m.id,t.ma,m.loai,m.muc_tien,m.ty_le,m.khoan_ap_dung,m.can_cu,
                       m.tu_ky,m.den_ky,m.trang_thai FROM MIEN_GIAM_TRE m JOIN TRE t ON t.id=m.tre ORDER BY m.id""")
        if role != "kt":
            view.panel("classes", "Lớp", """SELECT e.id,l.id AS lop,l.ma,l.nam_hoc,l.nhom_tuoi,e.chi_tieu,e.tu_ngay,e.den_ngay,
                       CASE WHEN e.quyet_dinh='Chưa duyệt' THEN 'Chờ duyệt' ELSE e.trang_thai END AS trang_thai
                       FROM HIEU_LUC_LOP e JOIN LOP l ON l.id=e.lop ORDER BY e.id""")


class OperatingScreen:
    """MH-03: các phiên cấu hình và ngày lớp đã gắn cấu hình."""

    def render(self, view):
        view.panel("config", "Phiên cấu hình", """SELECT id,phien,tu_ngay,den_ngay,don_tu,don_den,tra_tu,tra_den,ban_giao,
                   khoa_ngay,chot_sang,chot_trua,chot_xe,nguon_sang,nguon_trua,nguon_xe,dinh_muc_sang,dinh_muc_trua,
                   dinh_muc_xe FROM CAU_HINH ORDER BY phien DESC""")
        view.panel("days", "Cấu hình ngày đã ghi nhận", "SELECT id,lop,ngay_hoc,cauHinh,trang_thai FROM NGAY_LOP ORDER BY ngay_hoc")
