"""NV09 - Truy cập BAO_CAO, PHIEN_BAN_BAO_CAO, ANH_CHUP, NGUON_ANH_CHUP, PHAN_HOI_DUYET (kho D10)."""
from ...shared.contracts import MetricResult, ReportMetric
from ..domain.reports import APPROVED, NEEDS_UPDATE, SnapshotDiff, report_title

REPORT_COLUMNS = (
    ("ma", "Mã hồ sơ"), ("ten_bao_cao", "Tên báo cáo"), ("loai", "Mã chỉ tiêu"),
    ("ky", "Kỳ"), ("bo_phan", "Bộ phận"), ("pham_vi", "Phạm vi"), ("hinh_thuc", "Hình thức"),
    ("so_phien", "Phiên"), ("trang_thai", "Trạng thái"), ("gia_tri", "Giá trị lúc gửi"),
    ("nguoi_lap", "Người lập"), ("luc_gui", "Lúc gửi"), ("luc_duyet", "Lúc duyệt"), ("tre_han", "Trễ hạn"),
    ("ma_su_viec", "Mã sự việc"), ("su_viec", "Nội dung sự việc"), ("han_rieng", "Hạn gửi riêng"),
    ("ghi_chu", "Ghi chú lúc gửi"), ("ghi_chu_nhap", "Ghi chú nháp"),
)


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

    def periodic_report(self, metric, period, department, scope):
        return self.sql.row("""SELECT * FROM BAO_CAO WHERE loai=? AND ky=? AND bo_phan=? AND pham_vi=?
                               AND hinh_thuc='Định kỳ'""", (metric, period, department, scope))

    def has_event_report(self, metric, period, department, scope, event_code):
        return self.sql.exists("""SELECT 1 FROM BAO_CAO WHERE loai=? AND ky=? AND bo_phan=? AND pham_vi=?
                                  AND hinh_thuc='Đột xuất' AND ma_su_viec=?""",
                               (metric, period, department, scope, event_code))

    def report(self, report_id):
        return self.sql.get("BAO_CAO", report_id)

    def add_report(self, **values):
        # Giao dịch ghi BEGIN IMMEDIATE giữ phép cấp số và INSERT trong cùng khóa.
        report_id = self.sql.scalar("SELECT coalesce(max(id),0)+1 FROM BAO_CAO")
        code = f"BC-{values['loai']}-{values['ky'].replace('-', '')}-{report_id:04d}"
        return self.sql.insert("BAO_CAO", id=report_id, ma=code, **values)

    def last_version(self, report_id):
        return self.sql.row("""SELECT v.*,t.nhanSu FROM PHIEN_BAN_BAO_CAO v JOIN TAI_KHOAN t ON t.id=v.nguoiLap
                               WHERE v.baoCao=? ORDER BY v.so_phien DESC LIMIT 1""", (report_id,))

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
        if self.sql.merged:
            key = self.sql.scalar("SELECT coalesce(max(ma_phan_hoi),0)+1 FROM PHIEN_BAN_BAO_CAO")
            self.sql.update("PHIEN_BAN_BAO_CAO", values.pop("phien"), **values, ma_phan_hoi=key)
            return key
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

    SOURCE = """SELECT v.id,b.ma,b.ten_bao_cao,b.loai,b.ky,b.bo_phan,b.pham_vi,v.so_phien,v.trang_thai,
                a.gia_tri,b.hinh_thuc,n.ho_ten AS nguoi_lap,b.ma_su_viec,b.su_viec,b.han_rieng,v.luc_gui,v.luc_duyet,v.tre_han,
                v.ghi_chu,CASE WHEN v.trang_thai='Nháp' THEN coalesce(v.ghi_chu_nhap,v.ghi_chu) END AS ghi_chu_nhap
                FROM PHIEN_BAN_BAO_CAO v JOIN BAO_CAO b ON b.id=v.baoCao
                JOIN TAI_KHOAN t ON t.id=v.nguoiLap JOIN NHAN_SU n ON n.id=t.nhanSu
                LEFT JOIN ANH_CHUP a ON a.phien=v.id AND a.chi_tieu=b.loai AND a.chieu=b.pham_vi"""
    PLAN = """WITH plans AS (
                SELECT d.id,d.ma,d.chi_tieu,d.bo_phan,d.pham_vi,d.ky,d.han_gui,
                       row_number() OVER (PARTITION BY d.ky,d.chi_tieu,d.bo_phan,d.pham_vi
                                          ORDER BY d.phien DESC,d.id DESC) AS rank
                FROM DANH_MUC d WHERE d.loai IN ('Loại báo cáo','Báo cáo') AND d.trang_thai='Đã duyệt'
                  AND d.ky IS NOT NULL AND d.chi_tieu IS NOT NULL AND d.bo_phan IS NOT NULL
                  AND d.pham_vi IS NOT NULL AND d.han_gui IS NOT NULL AND d.tu_ngay<=d.ky || '-01'
                  AND (d.den_ngay IS NULL OR d.ky || '-01'<d.den_ngay)
              )
              SELECT id,ma,chi_tieu,bo_phan,pham_vi,ky,han_gui FROM plans WHERE rank=1
              ORDER BY ky,han_gui,bo_phan,ma"""

    def __init__(self, reports, diff):
        """diff: hàm (dòng ảnh chụp) -> so sánh nguồn, tiêm từ dịch vụ báo cáo."""
        self.reports, self.diff = reports, diff

    def render(self, view):
        school = []
        if view.actor.is_management:
            versions = view.panel("inbox", "Báo cáo đã nhận", self.SOURCE + " WHERE v.luc_gui IS NOT NULL ORDER BY b.ma,v.so_phien")
            school = view.panel("school", "Tổng hợp toàn trường", self.SOURCE + """ WHERE v.luc_duyet IS NOT NULL AND v.so_phien=(
                       SELECT max(w.so_phien) FROM PHIEN_BAN_BAO_CAO w WHERE w.baoCao=v.baoCao AND w.luc_duyet IS NOT NULL)
                       ORDER BY b.ma""")
        else:
            versions = view.panel("mine", "Báo cáo của tôi", self.SOURCE + " WHERE v.nguoiLap=:account ORDER BY b.ma,v.so_phien")
        ids = {version["id"] for version in versions}
        values = []
        stale_versions = set()
        for row in self.reports.snapshots():
            if row["phien"] in ids:
                diff = self.diff(row)
                if row["trang_thai"] == APPROVED and SnapshotDiff.is_stale(diff):
                    stale_versions.add(row["phien"])
                values.append({"id": row["id"], "phien": row["phien"], "chi_tieu": row["chi_tieu"],
                               "pham_vi": row["pham_vi"], "gia_tri": row["gia_tri"], "ghi_chu": row["ghi_chu"],
                               **(diff or {})})
        for version in versions + school:
            if not version["ten_bao_cao"]:
                version["ten_bao_cao"] = report_title(version["loai"], version["pham_vi"])
            if version["id"] in stale_versions:
                version["trang_thai"] = NEEDS_UPDATE
        if view.actor.is_management:
            self.render_plan(view, versions)
        view.add_panel("snapshots", "Ảnh chụp & thay đổi nguồn", values)
        for key, label, sql in (
            ("sources", "Nguồn dẫn chứng", """SELECT n.id,n.dong,a.phien,n.kho,n.loai_nguon,n.dieu_kien,n.khoa_nguon,n.phien_nguon
                                             FROM NGUON_ANH_CHUP n JOIN ANH_CHUP a ON a.id=n.dong"""),
            ("reviews", "Quyết định và phản hồi", """SELECT d.id,d.phien,d.quyet_dinh,d.noi_dung,d.luc_ghi,
                n.ho_ten AS nguoi_duyet FROM PHAN_HOI_DUYET d JOIN TAI_KHOAN t ON t.id=d.nguoiDuyet
                JOIN NHAN_SU n ON n.id=t.nhanSu"""),
        ):
            view.add_panel(key, label, [row for row in view.rows(sql) if row["phien"] in ids])

    def render_plan(self, view, versions):
        plans = view.rows(self.PLAN)
        latest = {}
        for version in versions:
            if version["hinh_thuc"] == "Định kỳ":
                key = (version["ky"], version["loai"], version["bo_phan"], version["pham_vi"])
                if key not in latest or latest[key]["so_phien"] < version["so_phien"]:
                    latest[key] = version
        counts = {version["ky"]: [0, 0] for version in versions}
        counts.setdefault(view.actor.day[:7], [0, 0])
        for plan in plans:
            key = (plan["ky"], plan["chi_tieu"], plan["bo_phan"], plan["pham_vi"])
            version = latest.get(key)
            pending = "Quá hạn chưa gửi" if plan["han_gui"] < view.actor.day else "Chưa gửi"
            status = version["trang_thai"] if version else pending
            plan["trang_thai"] = "Thiếu số liệu đã chụp" if status == APPROVED and version["gia_tri"] is None else status
            count = counts.setdefault(plan["ky"], [0, 0])
            count[0] += 1
            count[1] += plan["trang_thai"] == APPROVED
        view.add_panel("report_plan", "Yêu cầu theo kế hoạch", plans)
        view.add_panel("report_periods", "Mức độ hoàn tất theo kỳ", [
            {"ky": period, "bat_buoc": total, "da_duyet": approved,
             "trang_thai": "Chưa có kế hoạch" if not total else "Đã đủ" if approved == total else "Chưa đủ"}
            for period, (total, approved) in sorted(counts.items(), reverse=True)
        ])
