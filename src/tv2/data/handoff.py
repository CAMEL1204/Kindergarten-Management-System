"""NV08 - Truy cập LUOT_GIAO_NHAN, BAO_NGHI, YEU_CAU_NHAN_HO (kho D9). Cài TripQuery cho TV1."""
from ...shared.contracts import TripQuery
from ..domain.handoff import HANDOFF_ROLES

ACTIVE = "x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt' AND x.tu_ngay<=:day AND (x.den_ngay IS NULL OR :day<x.den_ngay)"


class HandoffRepository(TripQuery):
    def __init__(self, sql):
        self.sql = sql

    # TripQuery
    def latest_trip(self, child, day, kind):
        return self.sql.row("""
            SELECT g.* FROM LUOT_GIAO_NHAN g JOIN LICH_SU_XEP_LOP x ON x.id=g.xepLop
            WHERE x.tre=? AND substr(g.luc_thuc_te,1,10)=? AND g.loai=? AND g.trang_thai<>'Đã hủy'
            ORDER BY g.id DESC LIMIT 1
        """, (child, day, kind))

    def trip(self, trip_id):
        return self.sql.get("LUOT_GIAO_NHAN", trip_id)

    def absence_notice(self, child, day):
        return self.sql.scalar("""SELECT id FROM BAO_NGHI WHERE tre=? AND tu_ngay<=? AND ?<den_ngay
                               AND (luc_huy IS NULL OR ?<substr(luc_huy,1,10)) ORDER BY id DESC LIMIT 1""",
                               (child, day, day, day))

    def arrival_known_at(self, child, day, stamp):
        return self.sql.row("""
            SELECT g.* FROM LUOT_GIAO_NHAN g JOIN LICH_SU_XEP_LOP x ON x.id=g.xepLop
            WHERE x.tre=:c AND substr(g.luc_thuc_te,1,10)=:d AND g.loai='Đón'
              AND g.luc_thuc_te<=:s AND g.luc_ghi<=:s AND (g.luc_huy IS NULL OR g.luc_huy>:s)
            ORDER BY g.id DESC LIMIT 1
        """, {"c": child, "d": day, "s": stamp})

    def absence_known_at(self, child, day, stamp):
        return self.sql.scalar("""SELECT id FROM BAO_NGHI WHERE tre=:c AND tu_ngay<=:d AND :d<den_ngay
                               AND luc_tiep_nhan<=:s AND (luc_huy IS NULL OR luc_huy>:s)
                               ORDER BY id DESC LIMIT 1""", {"c": child, "d": day, "s": stamp})

    def savepoint(self):
        return self.sql.savepoint("trip")

    def add_trip(self, **values):
        return self.sql.insert("LUOT_GIAO_NHAN", **values)

    def update_trip(self, trip_id, **values):
        self.sql.update("LUOT_GIAO_NHAN", trip_id, **values)

    def absence_overlaps(self, child, start, end):
        return self.sql.exists("""SELECT 1 FROM BAO_NGHI WHERE tre=? AND tu_ngay<?
            AND min(den_ngay,coalesce(substr(luc_huy,1,10),den_ngay))>?
            AND (luc_huy IS NULL OR substr(luc_huy,1,10)>tu_ngay)""", (child, end, start))

    def add_absence(self, **values):
        return self.sql.insert("BAO_NGHI", **values)

    def absence(self, key):
        return self.sql.get("BAO_NGHI", key)

    def absence_has_protected_attendance(self, notice, start, day, hour):
        return self.sql.exists("""SELECT 1 FROM CHUYEN_CAN_NGAY c JOIN NGAY_LOP n ON n.id=c.ngayLop
            JOIN CAU_HINH h ON h.id=n.cauHinh WHERE c.baoNghi=? AND c.ngay_hoc>=?
              AND (c.ngay_hoc<>? OR n.trang_thai<>'Mở' OR ?>=h.khoa_ngay OR c.trang_thai_dong<>'Hiệu lực')
            UNION ALL SELECT 1 FROM NGAY_LOP n JOIN LICH_SU_XEP_LOP x ON x.lop=n.lop AND x.tre=?
            WHERE n.ngay_hoc>=? AND n.ngay_hoc<? AND n.trang_thai<>'Mở' AND x.quyet_dinh='Đã duyệt'
              AND x.dien_di_hoc=1 AND x.tu_ngay<=n.ngay_hoc AND (x.den_ngay IS NULL OR x.den_ngay>n.ngay_hoc)""",
            (notice["id"], start, day, hour, notice["tre"], start, notice["den_ngay"]))

    def cancel_absence(self, key, actor, stamp, reason):
        self.sql.update("BAO_NGHI", key, nguoi_huy=actor, luc_huy=stamp, ly_do_huy=reason)

    def closing_time(self, group, day):
        return self.sql.scalar("""SELECT h.tra_den FROM NGAY_LOP n JOIN CAU_HINH h ON h.id=n.cauHinh
                                  WHERE n.lop=? AND n.ngay_hoc=?""", (group, day))

    def record_late_pickup(self, **values):
        return self.sql.insert("THEO_DOI_TRA_MUON", **values)

    def add_request(self, **values):
        return self.sql.insert("YEU_CAU_NHAN_HO", **values)

    def request(self, request_id):
        return self.sql.get("YEU_CAU_NHAN_HO", request_id)

    def update_request(self, request_id, **values):
        self.sql.update("YEU_CAU_NHAN_HO", request_id, **values)


class HandoffScreen:
    """MH-08: danh sách trẻ, lượt đón, lượt trả, báo nghỉ, nhận trẻ hộ, căn cứ người nhận."""

    def render(self, view):
        # Mỗi dòng là một trẻ: lượt đón hợp lệ, lượt trả chưa hủy và báo nghỉ của ngày, để ghi ngay trên dòng.
        view.panel("roster", "Danh sách trẻ", f"""
            WITH trips AS (
                SELECT y.tre,g.id,g.loai,g.trang_thai,substr(g.luc_thuc_te,12,5) AS gio
                FROM LUOT_GIAO_NHAN g JOIN LICH_SU_XEP_LOP y ON y.id=g.xepLop
                WHERE substr(g.luc_thuc_te,1,10)=:day AND g.trang_thai<>'Đã hủy')
            SELECT t.id,t.ma,t.ho_ten,l.ma AS lop,x.lop AS _lop,
                   CASE WHEN r.id IS NOT NULL THEN 'Đã trả' WHEN d.id IS NOT NULL THEN 'Đã đón'
                        ELSE 'Chưa đón' END AS trang_thai,
                   d.id AS luot_don,d.gio AS gio_don,r.id AS luot_tra,r.gio AS gio_tra,
                   (SELECT b.id FROM BAO_NGHI b WHERE b.tre=t.id AND b.tu_ngay<=:day AND :day<b.den_ngay
                      AND (b.luc_huy IS NULL OR :day<substr(b.luc_huy,1,10)) ORDER BY b.id DESC LIMIT 1) AS bao_nghi,
                   (SELECT q.trang_thai FROM YEU_CAU_NHAN_HO q WHERE q.luotDon=d.id
                      AND q.trang_thai IN ('Chờ xác minh','Chờ duyệt') ORDER BY q.id DESC LIMIT 1) AS nhan_ho_cho
            FROM TRE t JOIN LICH_SU_XEP_LOP x ON x.tre=t.id JOIN LOP l ON l.id=x.lop
            LEFT JOIN trips d ON d.id=(SELECT max(id) FROM trips WHERE tre=t.id AND loai='Đón' AND trang_thai='Hợp lệ')
            LEFT JOIN trips r ON r.id=(SELECT max(id) FROM trips WHERE tre=t.id AND loai='Trả')
            WHERE {ACTIVE} ORDER BY l.ma,t.ho_ten,t.id""", scoped=True)
        # Người được nhận trẻ trong ngày, chọn theo tên khi trả: giám hộ, giấy ủy quyền, nhận hộ đã duyệt chưa dùng.
        # Giờ hiệu lực và giờ thu hồi trong ngày vẫn do trigger LUOT_GIAO_NHAN kiểm tra theo giờ trả.
        view.panel("pickup_people", "Người được nhận trẻ", f"""
            SELECT t.id AS tre,t.ma,'Giám hộ' AS loai,'giamHo' AS truong,h.id AS can_cu,n.ho_ten,h.quan_he,
                   NULL AS tu_luc,NULL AS thu_hoi,x.lop AS _lop
            FROM TRE t JOIN LICH_SU_XEP_LOP x ON x.tre=t.id JOIN GIAM_HO h ON h.tre=t.id
            JOIN NGUOI_LIEN_HE n ON n.id=h.nguoi
            WHERE {ACTIVE} AND h.chinh=1 AND h.tu_ngay<=:day AND (h.den_ngay IS NULL OR :day<h.den_ngay)
            UNION ALL
            SELECT t.id,t.ma,'Ủy quyền','uyQuyen',u.id,n.ho_ten,n.quan_he,u.luc_hieu_luc,u.luc_thu_hoi,x.lop
            FROM TRE t JOIN LICH_SU_XEP_LOP x ON x.tre=t.id JOIN GIAM_HO h ON h.tre=t.id
            JOIN GIAY_UY_QUYEN u ON u.giamHo=h.id JOIN NGUOI_LIEN_HE n ON n.id=u.nguoiNhan
            WHERE {ACTIVE} AND u.tu_ngay<=:day AND :day<u.den_ngay
              AND (u.luc_hieu_luc IS NULL OR substr(u.luc_hieu_luc,1,10)<=:day)
              AND (u.luc_thu_hoi IS NULL OR substr(u.luc_thu_hoi,1,10)>=:day)
            UNION ALL
            SELECT t.id,t.ma,'Nhận hộ','yeuCau',q.id,q.ho_ten,q.quan_he,q.luc_duyet,NULL,x.lop
            FROM YEU_CAU_NHAN_HO q JOIN LUOT_GIAO_NHAN g ON g.id=q.luotDon
            JOIN LICH_SU_XEP_LOP x ON x.id=g.xepLop JOIN TRE t ON t.id=x.tre
            WHERE q.trang_thai='Đã duyệt' AND g.trang_thai='Hợp lệ' AND substr(g.luc_thuc_te,1,10)=:day
              AND NOT EXISTS (SELECT 1 FROM LUOT_GIAO_NHAN r WHERE r.yeuCau=q.id AND r.trang_thai<>'Đã hủy')
            ORDER BY 1,3,6""", scoped=True)
        if view.actor.is_teacher:
            # Lớp và ca giáo viên được giao trong ngày, cùng điều kiện với ScheduleRepository.is_teaching.
            view.panel("my_scope", "Phân công trong ngày", """
                SELECT l.ma AS lop,p.lop AS id_lop,p.vai_tro,p.ca,p.bat_dau,p.ket_thuc,
                       CASE WHEN EXISTS (SELECT 1 FROM DON_NGHI n WHERE n.nhanSu=p.giaoVien AND n.quyet_dinh='Đã duyệt'
                                AND n.tu_ngay<=:day AND :day<n.den_ngay) THEN 'Nghỉ phép'
                            WHEN EXISTS (SELECT 1 FROM BIEN_DONG_NHAN_SU b WHERE b.nhanSu=p.giaoVien
                                AND b.nguoi_xac_nhan IS NOT NULL AND b.trang_thai IN ('Nghỉ','Tạm nghỉ')
                                AND b.tu_ngay<=:day AND (b.den_ngay IS NULL OR :day<b.den_ngay)) THEN 'Tạm nghỉ'
                            ELSE 'Phụ trách' END AS trang_thai
                FROM PHAN_CONG p JOIN LOP l ON l.id=p.lop LEFT JOIN PHUONG_AN_PHAN_CONG a ON a.id=p.phuongAn
                WHERE p.giaoVien=:staff AND p.tu_ngay<=:day AND (p.den_ngay IS NULL OR :day<p.den_ngay)
                  AND (a.trang_thai='Đã duyệt' OR (p.phuongAn IS NULL AND p.trang_thai='Đã duyệt'))
                ORDER BY p.bat_dau,l.ma""")
        for kind, key in (("Đón", "arrivals"), ("Trả", "departures")):
            view.panel(key, f"Lượt {kind.lower()} đã ghi", """SELECT g.id,t.ma,t.ho_ten,x.lop AS _lop,g.luc_thuc_te,g.luc_ghi,g.trang_thai,g.giamHo,
                       g.uyQuyen,g.yeuCau,g.ghi_chu,g.ly_do_huy FROM LUOT_GIAO_NHAN g
                       JOIN LICH_SU_XEP_LOP x ON x.id=g.xepLop JOIN TRE t ON t.id=x.tre
                       WHERE substr(g.luc_thuc_te,1,10)=:day AND g.loai=:kind ORDER BY g.id""", scoped=True, kind=kind)
        view.panel("absences", "Báo nghỉ", f"""SELECT b.id,t.ma,t.ho_ten,x.lop AS _lop,b.tu_ngay,b.den_ngay,b.ly_do,b.kenh,
                   b.nguoi_bao,b.luc_tiep_nhan,b.luc_huy,b.ly_do_huy,CASE WHEN b.luc_huy IS NULL THEN 'Đã ghi' ELSE 'Đã hủy' END AS trang_thai
                   FROM BAO_NGHI b JOIN TRE t ON t.id=b.tre JOIN LICH_SU_XEP_LOP x ON x.tre=b.tre WHERE {ACTIVE}
                   AND :day<b.den_ngay""", scoped=True)
        requests = view.panel("requests", "Nhận trẻ hộ", """SELECT q.id,q.luotDon,q.ho_ten,q.quan_he,q.cccd,q.trang_thai,
                   q.ma_duyet,q.ly_do,x.lop AS _lop,x.lop AS id_lop FROM YEU_CAU_NHAN_HO q
                   JOIN LUOT_GIAO_NHAN g ON g.id=q.luotDon JOIN LICH_SU_XEP_LOP x ON x.id=g.xepLop
                   WHERE substr(g.luc_thuc_te,1,10)=:day""", scoped=True)
        for row in requests:
            group = row.pop("id_lop")
            row["_can_reveal"] = view.actor.role in HANDOFF_ROLES and view.actor.has_grant(
                "DOI_CHIEU_CCCD", group)
        view.panel("late_pickup", "Chưa trả sau khung giờ", """
            SELECT g.id,t.ma,t.ho_ten,x.lop AS _lop,
                (SELECT count(*) FROM YEU_CAU_NHAN_HO q WHERE q.luotDon=g.id
                    AND q.trang_thai IN ('Chờ xác minh','Chờ duyệt')) AS yeu_cau_dang_cho,
                n.ho_ten AS nguoi_trong,f.phuong_an,f.luc_ghi
            FROM LUOT_GIAO_NHAN g JOIN LICH_SU_XEP_LOP x ON x.id=g.xepLop
            JOIN TRE t ON t.id=x.tre JOIN NGAY_LOP d ON d.lop=x.lop AND d.ngay_hoc=:day
            JOIN CAU_HINH h ON h.id=d.cauHinh
            LEFT JOIN THEO_DOI_TRA_MUON f ON f.id=(SELECT max(id) FROM THEO_DOI_TRA_MUON WHERE luotDon=g.id)
            LEFT JOIN NHAN_SU n ON n.id=f.nhanSu
            WHERE g.loai='Đón' AND g.trang_thai='Hợp lệ' AND substr(g.luc_thuc_te,1,10)=:day
              AND :hour>=h.tra_den AND NOT EXISTS (
                SELECT 1 FROM LUOT_GIAO_NHAN r JOIN LICH_SU_XEP_LOP rx ON rx.id=r.xepLop
                WHERE rx.tre=x.tre AND r.loai='Trả' AND r.trang_thai<>'Đã hủy'
                AND substr(r.luc_thuc_te,1,10)=:day)
        """, scoped=True, hour=view.actor.hour)
        view.panel("recipients", "Căn cứ người nhận", f"""SELECT h.id AS giamHo,u.id AS uyQuyen,t.ma,n.ho_ten,
                   (SELECT ho_ten FROM NGUOI_LIEN_HE WHERE id=u.nguoiNhan) AS nguoi_duoc_uy_quyen,
                   x.lop AS _lop,u.tu_ngay,u.den_ngay,u.luc_thu_hoi FROM TRE t JOIN LICH_SU_XEP_LOP x ON x.tre=t.id
                   JOIN GIAM_HO h ON h.tre=t.id LEFT JOIN GIAY_UY_QUYEN u ON u.giamHo=h.id
                   JOIN NGUOI_LIEN_HE n ON n.id=h.nguoi WHERE {ACTIVE}
                   AND ((h.chinh=1 AND h.tu_ngay<=:day AND (h.den_ngay IS NULL OR :day<h.den_ngay))
                     OR (u.tu_ngay<=:day AND :day<u.den_ngay
                         AND (u.luc_thu_hoi IS NULL OR substr(u.luc_thu_hoi,1,10)>=:day)))""", scoped=True)
