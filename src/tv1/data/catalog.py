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
        start = period + "-01"
        return self.sql.scalar("""SELECT han_gui FROM DANH_MUC WHERE chi_tieu=? AND bo_phan=? AND ky=? AND pham_vi=?
                                  AND loai IN ('Loại báo cáo','Báo cáo') AND han_gui IS NOT NULL
                                  AND trang_thai='Đã duyệt' AND tu_ngay<=?
                                  AND (den_ngay IS NULL OR den_ngay>?) ORDER BY phien DESC,id DESC LIMIT 1""",
                               (metric, department, period, scope, start, start))

    # Danh mục
    def entry(self, entry_id):
        return self.sql.get("DANH_MUC", entry_id)

    def next_revision(self, kind, code):
        return self.sql.scalar("SELECT coalesce(max(phien),0)+1 FROM DANH_MUC WHERE loai=? AND ma=?", (kind, code))

    def add_entry(self, **values):
        return self.sql.insert("DANH_MUC", **values)

    def overlap(self, row):
        return self.sql.exists("""SELECT 1 FROM DANH_MUC
            WHERE loai=? AND ma=? COLLATE NOCASE AND id<>? AND trang_thai='Đã duyệt'
              AND (den_ngay IS NULL OR den_ngay>?) AND (? IS NULL OR tu_ngay<?)""",
            (row["loai"], row["ma"], row["id"], row["tu_ngay"], row["den_ngay"], row["den_ngay"]))

    def holiday_overlap(self, start, end, exclude=0, approved_only=False):
        return self.sql.exists("""SELECT 1 FROM DANH_MUC WHERE loai='Lịch nghỉ' AND id<>?
            AND (?=0 OR trang_thai='Đã duyệt') AND tu_ngay<?
            AND coalesce(den_ngay,date(tu_ngay,'+1 day'))>?""", (exclude, approved_only, end, start))

    def import_overlap(self, kind, code, start, end):
        return self.sql.exists("""SELECT 1 FROM DANH_MUC WHERE loai=? AND ma=? COLLATE NOCASE
            AND (den_ngay IS NULL OR den_ngay>?) AND (? IS NULL OR tu_ngay<?)""", (kind, code, start, end, end))

    def calendar_impacts(self, start, end):
        locked = self.sql.scalar("""SELECT count(*) FROM NGAY_LOP WHERE ngay_hoc>=? AND (? IS NULL OR ngay_hoc<?)
            AND trang_thai IN ('Khóa ngày','Khóa kỳ')""", (start, end, end))
        prepaid = self.sql.scalar("""SELECT count(DISTINCT y.id) FROM KY_THU y JOIN BANG_PHAI_THU b ON b.ky=y.id
            JOIN KHOAN_PHAI_THU k ON k.bang=b.id AND k.loai='Tạm thu tiền ăn'
            WHERE y.den_ngay>? AND (? IS NULL OR y.tu_ngay<?)""", (start, end, end))
        return f"Ảnh hưởng {locked} ngày lớp đã khóa và {prepaid} kỳ đã lập tạm thu tiền ăn." if locked or prepaid else ""

    def entry_referenced(self, entry, end=None):
        if entry["loai"] in ("Năm học", "Nhóm tuổi"):
            return self.sql.exists("""SELECT 1 FROM LOP l LEFT JOIN HIEU_LUC_LOP e ON e.lop=l.id
                WHERE (l.namHoc=? OR l.nhomTuoi=?) AND (? IS NULL OR
                       (e.trang_thai='Hoạt động' AND (e.den_ngay IS NULL OR e.den_ngay>?)))""",
                (entry["id"], entry["id"], end, end))
        return self.sql.exists("""SELECT 1 FROM KHOAN_PHAI_THU k JOIN KY_THU y ON y.id=k.kyGoc
            WHERE k.bieuPhi=? AND (? IS NULL OR y.tu_ngay>=?)
            UNION ALL SELECT 1 FROM MIEN_GIAM_TRE WHERE loai=? AND ? IS NULL""",
            (entry["id"], end, end, entry["id"], end))

    def end_entry(self, entry_id, end):
        self.sql.update("DANH_MUC", entry_id, den_ngay=end)

    def delete_entry(self, entry_id):
        self.sql.execute("DELETE FROM DANH_MUC WHERE id=?", (entry_id,))

    def set_entry_status(self, entry_id, status):
        self.sql.update("DANH_MUC", entry_id, trang_thai=status)

    # Lớp
    def classes(self):
        return self.sql.dicts("SELECT id,ma FROM LOP ORDER BY id")

    def class_choices(self, day):
        """Lớp kèm tình trạng ở ngày đang xem, để biểu mẫu chỉ cho chọn lớp dùng được (UAT QT03, QT04)."""
        return self.sql.dicts("""SELECT l.id,l.ma,
            CASE WHEN EXISTS (SELECT 1 FROM HIEU_LUC_LOP e WHERE e.lop=l.id AND e.trang_thai='Hoạt động'
                              AND (e.den_ngay IS NULL OR e.den_ngay>?)) THEN 'Đang mở'
                 WHEN EXISTS (SELECT 1 FROM HIEU_LUC_LOP e WHERE e.lop=l.id AND e.trang_thai='Hoạt động') THEN 'Đã ngừng'
                 WHEN EXISTS (SELECT 1 FROM MO_LOP m WHERE m.lop=l.id AND m.luc_kich_hoat IS NULL) THEN 'Chờ mở'
                 ELSE 'Nháp' END AS tinh_trang FROM LOP l ORDER BY l.id""", (day,))

    def add_class(self, code, year, age_group):
        return self.sql.insert("LOP", ma=code, nam_hoc=year["ma"], nhom_tuoi=age_group["ma"],
                               namHoc=year["id"], nhomTuoi=age_group["id"])

    def class_record(self, group):
        return self.sql.get("LOP", group)

    def class_reference(self, kind, code, day):
        return self.sql.row("""SELECT * FROM DANH_MUC WHERE loai=? AND ma=? AND trang_thai='Đã duyệt'
            AND tu_ngay<=? AND (den_ngay IS NULL OR den_ngay>?) ORDER BY phien DESC LIMIT 1""", (kind, code, day, day))

    def add_class_term(self, group, target, start, end):
        return self.sql.insert("HIEU_LUC_LOP", lop=group, chi_tieu=target, trang_thai="Ngừng",
                               tu_ngay=start, den_ngay=end, quyet_dinh="Chưa duyệt")

    def class_term(self, term_id):
        return self.sql.get("HIEU_LUC_LOP", term_id)

    def other_class_terms(self, term):
        return self.sql.exists("SELECT 1 FROM HIEU_LUC_LOP WHERE lop=? AND id<>?", (term["lop"], term["id"]))

    def overlapping_terms(self, term):
        return self.sql.rows("""SELECT * FROM HIEU_LUC_LOP WHERE lop=? AND id<>? AND quyet_dinh<>'Chưa duyệt'
            AND (den_ngay IS NULL OR den_ngay>?) AND (? IS NULL OR tu_ngay<?)""",
            (term["lop"], term["id"], term["tu_ngay"], term["den_ngay"], term["den_ngay"]))

    def class_has_activity(self, group, from_day=None, until=None, include_days=True):
        return self.sql.exists("""SELECT 1 FROM LICH_SU_XEP_LOP WHERE lop=? AND (? IS NULL OR
                 (quyet_dinh IN ('Đã duyệt','Chờ duyệt') AND (den_ngay IS NULL OR den_ngay>?)
                  AND (? IS NULL OR tu_ngay<?)))
            UNION ALL SELECT 1 FROM PHAN_CONG WHERE lop=? AND (? IS NULL OR
                 (trang_thai IN ('Đã duyệt','Chờ duyệt') AND (den_ngay IS NULL OR den_ngay>?)
                  AND (? IS NULL OR tu_ngay<?)))
            UNION ALL SELECT 1 FROM NGAY_LOP WHERE lop=? AND ? AND (? IS NULL OR ngay_hoc>=?)
                 AND (? IS NULL OR ngay_hoc<?)
            UNION ALL SELECT 1 FROM CAP_QUYEN WHERE lop=? AND ? IS NULL""",
            (group, from_day, from_day, until, until) * 2
            + (group, include_days, from_day, from_day, until, until, group, from_day))

    def end_class_term(self, term_id, end):
        self.sql.update("HIEU_LUC_LOP", term_id, den_ngay=end)

    def peak_class_size(self, group, start, end):
        return self.sql.scalar("""WITH roster AS (
              SELECT tre,tu_ngay,den_ngay FROM LICH_SU_XEP_LOP WHERE lop=? AND dien_di_hoc=1
                AND quyet_dinh IN ('Đã duyệt','Chờ duyệt') AND (den_ngay IS NULL OR den_ngay>?)
                AND (? IS NULL OR tu_ngay<?)
            ), boundaries(day) AS (SELECT ? UNION SELECT tu_ngay FROM roster WHERE tu_ngay>?)
            SELECT coalesce(max(size),0) FROM (
                SELECT count(DISTINCT r.tre) AS size FROM boundaries b LEFT JOIN roster r
                ON r.tu_ngay<=b.day AND (r.den_ngay IS NULL OR r.den_ngay>b.day) GROUP BY b.day
            )""", (group, start, end, end, start, start))

    def delete_class_term(self, term):
        self.sql.execute("DELETE FROM HIEU_LUC_LOP WHERE id=?", (term["id"],))
        self.sql.execute("""DELETE FROM LOP WHERE id=? AND NOT EXISTS
                         (SELECT 1 FROM HIEU_LUC_LOP WHERE lop=?)""", (term["lop"], term["lop"]))

    def term_in_opening(self, term_id):
        return self.sql.exists("SELECT 1 FROM MO_LOP WHERE hieuLuc=?", (term_id,))

    def approve_class_term(self, term_id, decision_number):
        self.sql.update("HIEU_LUC_LOP", term_id, trang_thai="Hoạt động", quyet_dinh=decision_number)

    # Miễn giảm
    def add_waiver(self, **values):
        return self.sql.insert("MIEN_GIAM_TRE", **values)

    def waiver(self, waiver_id):
        return self.sql.get("MIEN_GIAM_TRE", waiver_id)

    def decide_waiver(self, waiver_id, status, actor_id, stamp):
        self.sql.update("MIEN_GIAM_TRE", waiver_id, trang_thai=status, nguoi_duyet=actor_id, luc_duyet=stamp)

    def revoke_waiver(self, waiver_id, actor, stamp, reason):
        self.sql.update("MIEN_GIAM_TRE", waiver_id, trang_thai="Thu hồi", nguoi_thu_hoi=actor,
                        luc_thu_hoi=stamp, ly_do_thu_hoi=reason)

    # Cấu hình
    def last_configured_school_day(self, start):
        return self.sql.scalar("SELECT max(ngay_hoc) FROM NGAY_LOP WHERE ngay_hoc>=?", (start,))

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
            view.panel("catalog", "Danh mục & biểu phí", """SELECT d.*,
                       CASE WHEN trang_thai='Đã duyệt' AND den_ngay<=:day THEN 'Hết hiệu lực'
                            ELSE trang_thai END AS hieu_luc FROM DANH_MUC d""" + condition + " ORDER BY loai,ma,phien DESC")
            view.panel("waivers", "Đơn miễn giảm", """SELECT m.id,t.ma,m.loai,m.muc_tien,m.ty_le,m.khoan_ap_dung,m.can_cu,
                       m.tu_ky,m.den_ky,m.trang_thai,m.luc_thu_hoi,m.nguoi_thu_hoi,m.ly_do_thu_hoi
                       FROM MIEN_GIAM_TRE m JOIN TRE t ON t.id=m.tre ORDER BY m.id""")
        if role != "kt":
            # Kỳ chỉ tiêu của lớp mở theo năm học được duyệt cùng hồ sơ mở lớp ở MH-05, không duyệt riêng ở đây.
            view.panel("classes", "Lớp", """SELECT e.id,l.id AS lop,l.ma,l.nam_hoc,l.nhom_tuoi,e.chi_tieu,e.tu_ngay,e.den_ngay,
                       CASE WHEN e.quyet_dinh='Chưa duyệt' AND EXISTS (SELECT 1 FROM MO_LOP m WHERE m.hieuLuc=e.id)
                                 THEN 'Theo hồ sơ mở lớp'
                            WHEN e.quyet_dinh='Chưa duyệt' THEN 'Chờ duyệt' WHEN e.den_ngay<=:day THEN 'Ngừng'
                            ELSE e.trang_thai END AS trang_thai
                       FROM HIEU_LUC_LOP e JOIN LOP l ON l.id=e.lop ORDER BY e.id""")
            if role == "vp":
                view.panel("class_references", "Năm học và nhóm tuổi", """SELECT id,loai,ma,gia_tri,tu_ngay,den_ngay
                           FROM DANH_MUC WHERE loai IN ('Năm học','Nhóm tuổi') AND trang_thai='Đã duyệt'
                           ORDER BY loai,tu_ngay DESC,ma""")


class OperatingScreen:
    """MH-03: các phiên cấu hình và ngày lớp đã gắn cấu hình."""

    def render(self, view):
        view.panel("config", "Phiên cấu hình", """SELECT id,phien,tu_ngay,den_ngay,don_tu,don_den,tra_tu,tra_den,ban_giao,
                   khoa_ngay,chot_sang,chot_trua,chot_xe,nguon_sang,nguon_trua,nguon_xe,dinh_muc_sang,dinh_muc_trua,
                   dinh_muc_xe FROM CAU_HINH ORDER BY phien DESC""")
        view.panel("days", "Cấu hình ngày đã ghi nhận", "SELECT id,lop,ngay_hoc,cauHinh,trang_thai FROM NGAY_LOP ORDER BY ngay_hoc")
        view.panel("holidays", "Lịch nghỉ", """SELECT id,ma,gia_tri,tu_ngay,den_ngay,trang_thai
                   FROM DANH_MUC WHERE loai='Lịch nghỉ' ORDER BY tu_ngay DESC,phien DESC""")
