"""NV09 - Truy cập BAO_CAO, PHIEN_BAN_BAO_CAO, ANH_CHUP, NGUON_ANH_CHUP, PHAN_HOI_DUYET (kho D10)."""
from ...shared.contracts import MetricResult, ReportMetric


class RevenueMetric(ReportMetric):
    """THU - số thu hiệu lực của biên lai đã phát hành trong kỳ (kho D7)."""

    code, store, source_table = "THU", "D7", "PHIEU_THU"

    def __init__(self, sql):
        self.sql = sql

    def calculate(self, start, end, class_code):
        rows = self.sql.rows("""SELECT p.id,p.phien_ghi,h.so_thu-h.da_hoan_chenh_lech FROM PHIEU_THU p
                 JOIN PHIEU_HIEU_LUC h ON h.id=p.id
                 WHERE p.ngay_thu BETWEEN :start AND :end AND p.trang_thai='Đã phát hành'
                 AND (:group IS NULL OR EXISTS (SELECT 1 FROM LICH_SU_XEP_LOP x JOIN LOP l ON l.id=x.lop
                    WHERE x.tre=p.tre AND x.quyet_dinh='Đã duyệt' AND x.dien_di_hoc=1 AND l.ma=:group
                      AND x.tu_ngay<=p.ngay_thu AND (x.den_ngay IS NULL OR p.ngay_thu<x.den_ngay)))""",
                             {"start": start, "end": end, "group": class_code})
        return MetricResult(f"Biên lai đã phát hành từ {start} đến {end}", sum(r[2] for r in rows),
                            {r[0]: r[1] for r in rows})


class ReportRepository:
    def __init__(self, sql):
        self.sql = sql

    def report_by_code(self, code):
        return self.sql.row("SELECT * FROM BAO_CAO WHERE ma=?", (code,))

    def report(self, report_id):
        return self.sql.get("BAO_CAO", report_id)

    def add_report(self, **values):
        return self.sql.insert("BAO_CAO", **values)

    def last_version(self, report_id):
        return self.sql.row("SELECT * FROM PHIEN_BAN_BAO_CAO WHERE baoCao=? ORDER BY so_phien DESC LIMIT 1", (report_id,))

    def version(self, version_id):
        return self.sql.get("PHIEN_BAN_BAO_CAO", version_id)

    def add_version(self, **values):
        return self.sql.insert("PHIEN_BAN_BAO_CAO", **values)

    def update_version(self, version_id, **values):
        self.sql.update("PHIEN_BAN_BAO_CAO", version_id, **values)

    def add_snapshot(self, **values):
        return self.sql.insert("ANH_CHUP", **values)

    def add_source(self, **values):
        return self.sql.insert("NGUON_ANH_CHUP", **values)

    def add_review(self, **values):
        return self.sql.insert("PHAN_HOI_DUYET", **values)

    def snapshots(self):
        return self.sql.rows("""
            SELECT a.*,v.baoCao,v.trang_thai,b.ky,b.pham_vi FROM ANH_CHUP a
            JOIN PHIEN_BAN_BAO_CAO v ON v.id=a.phien JOIN BAO_CAO b ON b.id=v.baoCao
        """)

    def saved_sources(self, snapshot_id):
        return dict(self.sql.rows("SELECT khoa_nguon,phien_nguon FROM NGUON_ANH_CHUP WHERE dong=? AND khoa_nguon IS NOT NULL",
                                  (snapshot_id,)))


class ReportScreen:
    """MH-14: BGH thấy hộp nhận và tổng hợp toàn trường chỉ từ phiên đã duyệt mới nhất (QT-BC-05);
    bộ phận chỉ thấy báo cáo của mình, nháp không lên hộp BGH (QT-BC-01)."""

    SOURCE = """SELECT v.id,b.ma,b.loai,b.ky,b.bo_phan,b.pham_vi,v.so_phien,v.trang_thai,v.luc_gui,v.luc_duyet,
                b.hinh_thuc,
                v.tre_han,v.ghi_chu,v.ghi_chu_nhap FROM PHIEN_BAN_BAO_CAO v JOIN BAO_CAO b ON b.id=v.baoCao"""

    def __init__(self, reports, diff):
        """diff: hàm (dòng ảnh chụp) -> so sánh nguồn, tiêm từ dịch vụ báo cáo."""
        self.reports, self.diff = reports, diff

    def render(self, view):
        if view.actor.is_management:
            versions = view.panel("inbox", "Báo cáo đã nhận", self.SOURCE + " WHERE v.luc_gui IS NOT NULL ORDER BY b.ma,v.so_phien")
            view.panel("school", "Tổng hợp toàn trường", self.SOURCE + """ WHERE v.luc_duyet IS NOT NULL AND v.so_phien=(
                       SELECT max(w.so_phien) FROM PHIEN_BAN_BAO_CAO w WHERE w.baoCao=v.baoCao AND w.luc_duyet IS NOT NULL)
                       ORDER BY b.ma""")
            view.panel("missing_reports", "Báo cáo theo kế hoạch chưa gửi", """
                SELECT d.id,d.ma,d.chi_tieu,d.bo_phan,d.pham_vi,d.ky,d.han_gui,
                       CASE WHEN d.han_gui<:day THEN 'Quá hạn' ELSE 'Chưa gửi' END AS trang_thai
                FROM DANH_MUC d WHERE d.loai='Loại báo cáo' AND d.trang_thai='Đã duyệt'
                  AND d.ky IS NOT NULL AND d.tu_ngay<=d.ky || '-01'
                  AND (d.den_ngay IS NULL OR d.ky || '-01'<d.den_ngay)
                  AND NOT EXISTS (SELECT 1 FROM BAO_CAO b JOIN PHIEN_BAN_BAO_CAO v ON v.baoCao=b.id
                     WHERE b.loai=d.chi_tieu AND b.ky=d.ky AND b.bo_phan=d.bo_phan
                       AND b.pham_vi=d.pham_vi AND b.hinh_thuc='Định kỳ' AND v.luc_gui IS NOT NULL)
                ORDER BY d.ky,d.han_gui,d.bo_phan""")
        else:
            versions = view.panel("mine", "Báo cáo của tôi", self.SOURCE + " WHERE v.nguoiLap=:account ORDER BY b.ma,v.so_phien")
        ids = {version["id"] for version in versions}
        values = []
        for row in self.reports.snapshots():
            if row["phien"] in ids:
                diff = self.diff(row)
                values.append({"id": row["id"], "phien": row["phien"], "chi_tieu": row["chi_tieu"],
                               "pham_vi": row["pham_vi"], "gia_tri": row["gia_tri"], "ghi_chu": row["ghi_chu"],
                               **(diff or {})})
        view.add_panel("snapshots", "Ảnh chụp & thay đổi nguồn", values)
        for key, label, sql in (
            ("sources", "Nguồn dẫn chứng", """SELECT n.id,a.phien,n.kho,n.loai_nguon,n.dieu_kien,n.khoa_nguon,n.phien_nguon
                                             FROM NGUON_ANH_CHUP n JOIN ANH_CHUP a ON a.id=n.dong"""),
            ("reviews", "Phản hồi duyệt", "SELECT id,phien,quyet_dinh,noi_dung,luc_ghi FROM PHAN_HOI_DUYET"),
        ):
            view.add_panel(key, label, [row for row in view.rows(sql) if row["phien"] in ids])
