"""NV09 - Truy cập BAO_CAO, PHIEN_BAN_BAO_CAO, ANH_CHUP, NGUON_ANH_CHUP, PHAN_HOI_DUYET,
GHI_CHU_DONG_BAO_CAO, TEP_BAO_CAO (kho D10)."""
from ...shared.contracts import MetricLine, MetricResult, ReportMetric
from ..domain.reports import APPROVED, DEPARTMENTS, NEEDS_UPDATE, SENT, SnapshotDiff, report_title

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
    line_unit = "Còn nợ (đồng)"

    def __init__(self, sql):
        self.sql = sql

    def calculate(self, start, end, class_code):
        rows = self.sql.rows("""SELECT p.id,p.phien_ghi,h.so_thu-h.da_hoan_chenh_lech FROM PHIEU_THU p
                 JOIN PHIEU_HIEU_LUC h ON h.id=p.id
                 WHERE p.ngay_thu BETWEEN :start AND :end AND p.trang_thai='Đã phát hành'
                 AND (:group IS NULL OR EXISTS (SELECT 1 FROM XEM_XEP_LOP x JOIN XEM_LOP l ON l.id=x.lop
                    WHERE x.tre=p.tre AND x.dien_di_hoc=1 AND l.ma=:group
                      AND x.tu_ngay<=p.ngay_thu AND (x.den_ngay IS NULL OR p.ngay_thu<x.den_ngay)))""",
                             {"start": start, "end": end, "group": class_code})
        return MetricResult(f"Biên lai đã phát hành từ {start} đến {end}", sum(r[2] for r in rows),
                            {r[0]: r[1] for r in rows})

    def lines(self, start, end, class_code):
        """Khoản đã phát hành tới cuối kỳ mà còn nợ: dòng cần giải thích khi báo cáo thu."""
        return [MetricLine(*row) for row in self.sql.rows(
            """SELECT 'KHOAN-' || k.id,t.ma || ' · ' || t.ho_ten || ' · ' || k.loai || ' kỳ ' || y.ma,h.con_no
               FROM KHOAN_PHAI_THU k JOIN KHOAN_HIEU_LUC h ON h.id=k.id JOIN BANG_PHAI_THU b ON b.id=k.bang
               JOIN KY_THU y ON y.id=b.ky JOIN XEM_TRE t ON t.id=b.tre
               WHERE b.luc_phat_hanh IS NOT NULL AND substr(b.luc_phat_hanh,1,10)<=:end AND k.loai<>'Miễn giảm'
                 AND h.con_no>0 AND (:group IS NULL OR EXISTS (SELECT 1 FROM XEM_XEP_LOP x JOIN XEM_LOP l ON l.id=x.lop
                    WHERE x.tre=t.id AND x.dien_di_hoc=1 AND l.ma=:group
                      AND x.tu_ngay<=:end AND (x.den_ngay IS NULL OR :start<x.den_ngay)))
               ORDER BY t.ma,y.ma,k.id""", {"start": start, "end": end, "group": class_code})]


class DebtMetric(ReportMetric):
    """CONGNO - số còn nợ của các bảng đã phát hành trong kỳ thu, kèm phải thu, đã thu và quá hạn (kho D7).

    Trẻ đổi lớp trong kỳ chỉ tính vào lớp sau cùng, nên tổng các lớp không đếm trùng. Phiên của một khoản
    tăng theo mỗi lần thu, cấn trừ, bút toán hoặc chứng từ, vì các lần đó không ghi vào chính dòng khoản.
    """

    code, store, source_table = "CONGNO", "D7", "KHOAN_PHAI_THU"
    line_unit = "Còn nợ (đồng)"

    def __init__(self, sql):
        self.sql = sql

    def _charges(self, start, end, class_code):
        return self.sql.rows("""
            SELECT k.id,t.ma,t.ho_ten,max(h.phai_thu,0) AS phai_thu,max(h.con_no,0) AS con_no,y.han_nop<:end AS qua_han,
                   k.phien_ghi+(SELECT count(*) FROM PHAN_BO_THANH_TOAN p WHERE p.khoan=k.id)
                   +(SELECT count(*) FROM BUT_TOAN_PHAN_BO p WHERE p.khoan=k.id)
                   +(SELECT count(*) FROM SU_DUNG_SO_DU_CO u WHERE u.khoanDich=k.id)
                   +(SELECT count(*) FROM CHUNG_TU_DIEU_CHINH c WHERE c.khoanGoc=k.id AND c.trang_thai='Đã duyệt') AS phien
            FROM KY_THU y JOIN BANG_PHAI_THU b ON b.ky=y.id JOIN XEM_TRE t ON t.id=b.tre
            JOIN KHOAN_PHAI_THU k ON k.bang=b.id AND k.loai<>'Miễn giảm' JOIN KHOAN_HIEU_LUC h ON h.id=k.id
            WHERE y.ma=:period AND b.luc_phat_hanh IS NOT NULL AND (:group IS NULL OR :group=(
                SELECT l.ma FROM XEM_XEP_LOP x JOIN XEM_LOP l ON l.id=x.lop WHERE x.tre=b.tre AND x.dien_di_hoc=1
                  AND x.tu_ngay<=:end AND (x.den_ngay IS NULL OR :start<x.den_ngay)
                ORDER BY x.tu_ngay DESC,x.id DESC LIMIT 1))
            ORDER BY t.ma,k.id""", {"start": start, "end": end, "period": start[:7], "group": class_code})

    def calculate(self, start, end, class_code):
        rows = self._charges(start, end, class_code)
        due, debt = sum(row["phai_thu"] for row in rows), sum(row["con_no"] for row in rows)
        return MetricResult(
            f"Bảng phải thu đã phát hành của kỳ thu {start[:7]}", debt, {row["id"]: row["phien"] for row in rows},
            {"Phải thu": due, "Đã thu và cấn trừ": due - debt,
             "Quá hạn cuối kỳ": sum(row["con_no"] for row in rows if row["qua_han"])})

    def lines(self, start, end, class_code):
        """Mỗi trẻ còn nợ là một dòng, kể cả khi nợ ở nhiều khoản của cùng bảng."""
        debts = {}
        for row in self._charges(start, end, class_code):
            title, total = debts.get(row["ma"], (f"{row['ma']} · {row['ho_ten']}", 0))
            debts[row["ma"]] = title, total + row["con_no"]
        return [MetricLine(code, title, total) for code, (title, total) in debts.items() if total]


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
        return self.sql.row("""SELECT v.*,t.nhanSu FROM PHIEN_BAN_BAO_CAO v JOIN XEM_TAI_KHOAN t ON t.id=v.nguoiLap
                               WHERE v.baoCao=? ORDER BY v.so_phien DESC LIMIT 1""", (report_id,))

    def version(self, version_id):
        return self.sql.get("PHIEN_BAN_BAO_CAO", version_id)

    def add_version(self, **values):
        return self.sql.insert("PHIEN_BAN_BAO_CAO", **values)

    def update_version(self, version_id, **values):
        self.sql.update("PHIEN_BAN_BAO_CAO", version_id, **values)

    # ---- ghi chú theo dòng và tệp của bản nháp ----
    def line_notes(self, version_id):
        return self.sql.rows("SELECT * FROM GHI_CHU_DONG_BAO_CAO WHERE phien=? ORDER BY id", (version_id,))

    def replace_line_notes(self, version_id, notes):
        self.sql.execute("DELETE FROM GHI_CHU_DONG_BAO_CAO WHERE phien=?", (version_id,))
        for note in notes:
            self.sql.insert("GHI_CHU_DONG_BAO_CAO", phien=version_id, **note)

    def update_line_value(self, note_id, value):
        self.sql.update("GHI_CHU_DONG_BAO_CAO", note_id, gia_tri=value)

    def file_names(self, version_id):
        return dict(self.sql.rows("SELECT id,ten FROM TEP_BAO_CAO WHERE phien=? ORDER BY id", (version_id,)))

    def file(self, file_id, message):
        return self.sql.get("TEP_BAO_CAO", file_id, message)

    def add_file(self, **values):
        return self.sql.insert("TEP_BAO_CAO", **values)

    def remove_file(self, file_id):
        self.sql.execute("DELETE FROM TEP_BAO_CAO WHERE id=?", (file_id,))

    def copy_file(self, file_id, version_id):
        self.sql.execute("""INSERT INTO TEP_BAO_CAO(phien,ten,loai,kich_thuoc,noi_dung,nguoi_tai,luc_tai)
                            SELECT ?,ten,loai,kich_thuoc,noi_dung,nguoi_tai,luc_tai FROM TEP_BAO_CAO WHERE id=?""",
                         (version_id, file_id))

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
            SELECT a.*,v.baoCao,v.trang_thai,b.loai,b.ky,b.pham_vi FROM ANH_CHUP a
            JOIN PHIEN_BAN_BAO_CAO v ON v.id=a.phien JOIN BAO_CAO b ON b.id=v.baoCao
        """)

    def saved_sources(self, snapshot_id):
        return dict(self.sql.rows("SELECT khoa_nguon,phien_nguon FROM NGUON_ANH_CHUP WHERE dong=? AND khoa_nguon IS NOT NULL",
                                  (snapshot_id,)))


class ReportScreen:
    """MH-14: BGH thấy hộp nhận và tổng hợp toàn trường chỉ từ phiên đã duyệt mới nhất (QT-BC-05);
    bộ phận chỉ thấy báo cáo của mình, nháp không lên hộp BGH (QT-BC-01).

    Người kiêm hai bộ phận chỉ thấy báo cáo của bộ phận đang làm việc."""

    SOURCE = """SELECT v.id,b.ma,b.ten_bao_cao,b.loai,b.ky,b.bo_phan,b.pham_vi,v.so_phien,v.trang_thai,
                a.gia_tri,b.hinh_thuc,n.ho_ten AS nguoi_lap,b.ma_su_viec,b.su_viec,b.han_rieng,v.luc_gui,v.luc_duyet,v.tre_han,
                v.ghi_chu,CASE WHEN v.trang_thai='Nháp' THEN coalesce(v.ghi_chu_nhap,v.ghi_chu) END AS ghi_chu_nhap
                FROM PHIEN_BAN_BAO_CAO v JOIN BAO_CAO b ON b.id=v.baoCao
                JOIN XEM_TAI_KHOAN t ON t.id=v.nguoiLap JOIN NHAN_SU n ON n.id=t.nhanSu
                LEFT JOIN ANH_CHUP a ON a.phien=v.id AND a.chi_tieu=b.loai AND a.chieu=b.pham_vi"""
    PLAN = """SELECT id,ma,chi_tieu,bo_phan,pham_vi,ky,han_gui FROM XEM_KE_HOACH_BAO_CAO
              ORDER BY ky,han_gui,bo_phan,ma"""

    def __init__(self, reports, diff, lines):
        """diff: hàm (dòng ảnh chụp) -> so sánh nguồn; lines: hàm (báo cáo) -> (đơn vị, các dòng số liệu).
        Cả hai được tiêm từ dịch vụ báo cáo."""
        self.reports, self.diff, self.lines = reports, diff, lines

    def render(self, view):
        school = []
        if view.actor.is_management:
            versions = view.panel("inbox", "Báo cáo đã nhận", self.SOURCE + " WHERE v.luc_gui IS NOT NULL ORDER BY b.ma,v.so_phien")
            school = view.panel("school", "Tổng hợp toàn trường", self.SOURCE + """ WHERE v.luc_duyet IS NOT NULL AND v.so_phien=(
                       SELECT max(w.so_phien) FROM PHIEN_BAN_BAO_CAO w WHERE w.baoCao=v.baoCao AND w.luc_duyet IS NOT NULL)
                       ORDER BY b.ma""")
        else:
            versions = view.panel("mine", "Báo cáo của tôi", self.SOURCE + """ WHERE v.nguoiLap=:account
                                  AND b.bo_phan=:department ORDER BY b.ma,v.so_phien""",
                                  department=DEPARTMENTS[view.actor.role])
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
            self.render_plan(view, versions, school)
        view.add_panel("snapshots", "Ảnh chụp & thay đổi nguồn", values,
                       ["id", "phien", "chi_tieu", "pham_vi", "gia_tri", "ghi_chu", "dieu_kien", "gia_tri_cu",
                        "gia_tri_hien_tai", "moi_khop", "khong_con_khop", "doi_phien"])
        for key, label, sql, columns in (
            ("sources", "Nguồn dẫn chứng", """SELECT n.id,n.dong,a.phien,n.kho,n.loai_nguon,n.dieu_kien,n.khoa_nguon,n.phien_nguon
                                             FROM NGUON_ANH_CHUP n JOIN ANH_CHUP a ON a.id=n.dong""",
             ["id", "dong", "phien", "kho", "loai_nguon", "dieu_kien", "khoa_nguon", "phien_nguon"]),
            ("reviews", "Quyết định và phản hồi", """SELECT d.id,d.phien,d.quyet_dinh,d.noi_dung,d.luc_ghi,
                n.ho_ten AS nguoi_duyet FROM PHAN_HOI_DUYET d JOIN XEM_TAI_KHOAN t ON t.id=d.nguoiDuyet
                JOIN NHAN_SU n ON n.id=t.nhanSu""",
             ["id", "phien", "quyet_dinh", "noi_dung", "luc_ghi", "nguoi_duyet"]),
            ("report_notes", "Ghi chú theo dòng số liệu", """SELECT id,phien,ma_dong,ten_dong,don_vi,gia_tri,ghi_chu
                                                            FROM GHI_CHU_DONG_BAO_CAO ORDER BY id""",
             ["id", "phien", "ma_dong", "ten_dong", "don_vi", "gia_tri", "ghi_chu"]),
            ("report_files", "Tệp đính kèm", """SELECT f.id,f.phien,f.ten,f.kich_thuoc,f.luc_tai,n.ho_ten AS nguoi_tai
                FROM TEP_BAO_CAO f JOIN XEM_TAI_KHOAN t ON t.id=f.nguoi_tai JOIN NHAN_SU n ON n.id=t.nhanSu ORDER BY f.id""",
             ["id", "phien", "ten", "kich_thuoc", "luc_tai", "nguoi_tai"]),
        ):
            view.add_panel(key, label, [row for row in view.rows(sql) if row["phien"] in ids], columns)
        if not view.actor.is_management:
            self.render_lines(view, versions)

    def render_lines(self, view, versions):
        """Dòng số liệu để chọn khi ghi chú, chỉ cho phiên người lập còn sửa hoặc lập phiên kế tiếp được."""
        latest = {version["ma"]: version for version in versions}
        rows = []
        for version in latest.values():
            if version["trang_thai"] != SENT:
                unit, lines = self.lines(version)
                rows += [{"phien": version["id"], "ma_dong": line.code, "ten_dong": line.title, "don_vi": unit,
                          "gia_tri": line.value} for line in lines]
        view.add_panel("report_lines", "Dòng số liệu hiện tại", rows, ["phien", "ma_dong", "ten_dong", "don_vi", "gia_tri"])

    def render_plan(self, view, versions, school):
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
        # Kỳ có thể vừa thiếu báo cáo vừa có số liệu đang cập nhật nên ghi ở hai cột (QT-BC-05).
        updating = {row["ky"] for row in school if row["trang_thai"] == NEEDS_UPDATE}
        view.add_panel("report_periods", "Mức độ hoàn tất theo kỳ", [
            {"ky": period, "bat_buoc": total, "da_duyet": approved,
             "trang_thai": "Chưa có kế hoạch" if not total else "Đã đủ" if approved == total else "Chưa đủ",
             "so_lieu": "Đang cập nhật" if period in updating else None}
            for period, (total, approved) in sorted(counts.items(), reverse=True)
        ])
