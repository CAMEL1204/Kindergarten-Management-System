"""NV06 - Truy cập KY_THU, BANG_PHAI_THU, KHOAN_PHAI_THU, DOI_SOAT_TIEN_AN, CAN_CU_NGAY (kho D7). Cài FeeUsageQuery cho TV1."""
from ...shared.contracts import FeeUsageQuery
from ...shared.statuses import ApprovalStatus


class BillingRepository(FeeUsageQuery):
    def __init__(self, sql):
        self.sql = sql

    # FeeUsageQuery
    def fee_in_use(self, fee_id, from_day=None):
        return self.sql.exists("""SELECT 1 FROM KHOAN_PHAI_THU k JOIN KY_THU y ON y.id=k.kyGoc
            WHERE k.bieuPhi=? AND (? IS NULL OR y.tu_ngay>=?)""", (fee_id, from_day, from_day))

    def prepaid_periods(self, start, end):
        return self.sql.scalar("""SELECT count(DISTINCT y.id) FROM KY_THU y JOIN BANG_PHAI_THU b ON b.ky=y.id
            JOIN KHOAN_PHAI_THU k ON k.bang=b.id AND k.loai='Tạm thu tiền ăn'
            WHERE y.den_ngay>? AND (? IS NULL OR y.tu_ngay<?)""", (start, end, end))

    def period(self, period_id):
        return self.sql.get("KY_THU", period_id)

    def period_overlap(self, start, end, exclude):
        return self.sql.exists("""SELECT 1 FROM KY_THU WHERE id<>? AND tu_ngay<? AND den_ngay>?""",
                               (exclude, end, start))

    def period_used(self, period_id):
        return self.sql.exists("""SELECT 1 FROM BANG_PHAI_THU WHERE ky=?
            UNION ALL SELECT 1 FROM DOI_SOAT_TIEN_AN WHERE kyGoc=?
            UNION ALL SELECT 1 FROM KHOAN_PHAI_THU WHERE kyGoc=?""", (period_id,) * 3)

    def has_unfinished_bills(self, period_id):
        return self.sql.exists(
            "SELECT 1 FROM BANG_PHAI_THU WHERE ky=? AND trang_thai IN ('Nháp','Chờ duyệt')",
            (period_id,))

    def save_period(self, period_id, **values):
        if period_id:
            self.sql.update("KY_THU", period_id, **values)
            return period_id
        return self.sql.insert("KY_THU", **values)

    def bill(self, bill_id):
        return self.sql.get("BANG_PHAI_THU", bill_id)

    def add_bill(self, child, period_id, creator):
        return self.sql.insert("BANG_PHAI_THU", tre=child, ky=period_id, trang_thai=ApprovalStatus.DRAFT, nguoi_lap=creator)

    def update_bill(self, bill_id, **values):
        self.sql.update("BANG_PHAI_THU", bill_id, **values)

    def add_charge(self, **values):
        return self.sql.insert("KHOAN_PHAI_THU", **values)

    def first_draft_after(self, child, day):
        return self.sql.scalar("""
            SELECT b.id FROM BANG_PHAI_THU b JOIN KY_THU y ON y.id=b.ky
            WHERE b.tre=? AND b.trang_thai='Nháp' AND y.tu_ngay>=? ORDER BY y.tu_ngay LIMIT 1
        """, (child, day))

    def settled_amount(self, child, prior_id):
        """Tổng các dòng quyết toán tiền ăn đã ghi cho kỳ gốc của trẻ, ở mọi bảng thu (QT-HP-05)."""
        return self.sql.scalar("""SELECT coalesce(sum(so_tien),0) FROM KHOAN_PHAI_THU WHERE doiSoat IN
                                  (SELECT id FROM DOI_SOAT_TIEN_AN WHERE tre=? AND kyGoc=?)""", (child, prior_id))

    def meal_estimate(self, child, period_id):
        """Tiền ăn đã tạm thu của kỳ, sau miễn giảm."""
        return self.sql.scalar("""
            SELECT coalesce(sum(k.so_tien+coalesce(
                (SELECT sum(m.so_tien) FROM KHOAN_PHAI_THU m WHERE m.khoanApDung=k.id),0)),0)
              FROM KHOAN_PHAI_THU k JOIN BANG_PHAI_THU b ON b.id=k.bang
              WHERE b.tre=? AND b.ky=? AND k.loai='Tạm thu tiền ăn'
        """, (child, period_id))

    def meal_waivers(self, child, period_id):
        """Miễn giảm đã áp trên khoản tạm thu tiền ăn của kỳ, theo thứ tự đã tính."""
        return self.sql.rows("""
            SELECT g.id,g.muc_tien,g.ty_le FROM KHOAN_PHAI_THU m JOIN KHOAN_PHAI_THU k ON k.id=m.khoanApDung
              JOIN BANG_PHAI_THU b ON b.id=k.bang JOIN XEM_MIEN_GIAM g ON g.id=m.mienGiam
              WHERE b.tre=? AND b.ky=? AND k.loai='Tạm thu tiền ăn' ORDER BY m.id
        """, (child, period_id))

    def next_reconciliation_round(self, child, prior_id):
        return self.sql.scalar("SELECT coalesce(max(lan_tinh),0)+1 FROM DOI_SOAT_TIEN_AN WHERE tre=? AND kyGoc=?",
                               (child, prior_id))

    def add_reconciliation(self, **values):
        return self.sql.insert("DOI_SOAT_TIEN_AN", **values)

    def add_basis(self, **values):
        return self.sql.insert("CAN_CU_NGAY", **values)


def render_finance_follow_up(view):
    view.panel("finance_follow_up", "Cần đối chiếu tài chính", """
        SELECT s.id, t.id AS tre, t.ma, t.ho_ten, y.ma AS ky, p.id AS phieuGoc, s.id AS soDu,
               NULL AS khoanGoc, 'Thôi học còn dư có' AS can_cu, 'Chờ xử lý' AS trang_thai,
               e.du_con_lai AS so_tien
        FROM SO_DU_CO s JOIN PHIEU_THU p ON p.id=s.phieuNguon JOIN PHIEU_HIEU_LUC e ON e.id=p.id
        JOIN XEM_TRE t ON t.id=p.tre
        LEFT JOIN KY_THU y ON y.tu_ngay<=p.ngay_thu AND p.ngay_thu<y.den_ngay
        WHERE e.du_con_lai>0 AND EXISTS (
            SELECT 1 FROM XEM_XEP_LOP x WHERE x.tre=t.id AND x.loai='Thôi học'
            AND x.tu_ngay<=:day AND (x.den_ngay IS NULL OR :day<x.den_ngay))
        UNION ALL
        SELECT d.id,t.id,t.ma,t.ho_ten,y.ma,NULL,NULL,NULL,
               'Căn cứ chuyên cần đã đổi · đối soát #' || d.id,'Chờ đối chiếu',NULL
        FROM DOI_SOAT_TIEN_AN d JOIN XEM_TRE t ON t.id=d.tre JOIN KY_THU y ON y.id=d.kyGoc
        WHERE EXISTS (SELECT 1 FROM CAN_CU_NGAY a JOIN XEM_CHUYEN_CAN c ON c.id=a.chuyenCan
             WHERE a.doiSoat=d.id AND a.phien_nguon<>c.phien_ghi)
          AND d.lan_tinh=(SELECT max(lan_tinh) FROM DOI_SOAT_TIEN_AN WHERE tre=d.tre AND kyGoc=d.kyGoc)
        UNION ALL
        SELECT k.id,t.id,t.ma,t.ho_ten,y.ma,NULL,NULL,k.khoanApDung,
               'Thu hồi miễn giảm #' || m.id,'Chờ đối chiếu',-k.so_tien
        FROM XEM_MIEN_GIAM m JOIN KHOAN_PHAI_THU k ON k.mienGiam=m.id
        JOIN XEM_TRE t ON t.id=m.tre JOIN KY_THU y ON y.id=k.kyGoc
        WHERE m.luc_thu_hoi IS NOT NULL AND substr(m.luc_thu_hoi,1,10)<=:day
        ORDER BY 3,5,9""")


def main_guardians_panel(view):
    """Giám hộ chính đang hiệu lực, chỉ đọc từ NV01 để báo học phí và ghi người nộp (UC-16, YC-HP-05).

    Không lấy lưu ý chăm sóc, giấy tờ, giám hộ phụ hay người được ủy quyền.
    """
    view.panel("guardians", "Người giám hộ chính", """
        SELECT h.tre,t.ma,h.ho_ten,h.quan_he,h.sdt
        FROM XEM_GIAM_HO h JOIN XEM_TRE t ON t.id=h.tre
        WHERE h.chinh=1 AND h.tu_ngay<=:day AND (h.den_ngay IS NULL OR :day<h.den_ngay) ORDER BY t.ma,h.id
    """)


def credit_sources_panel(view):
    view.panel("credit", "Dư có theo biên lai", """
        SELECT s.id,s.phieuNguon,p.so_bien_lai,t.ma,s.so_tien,h.da_su_dung_du,h.du_con_lai
        FROM SO_DU_CO s JOIN PHIEU_THU p ON p.id=s.phieuNguon JOIN XEM_TRE t ON t.id=p.tre
        JOIN PHIEU_HIEU_LUC h ON h.id=p.id ORDER BY s.id
    """)


class BillingScreen:
    """MH-12: bảng theo kỳ, công nợ, đối soát tiền ăn, căn cứ chuyên cần."""

    def render(self, view):
        view.panel("bill", "Bảng theo kỳ", """SELECT b.id,t.ma,t.ho_ten,b.tre,y.ma AS ky,b.ky AS id_ky,
                   CASE WHEN b.luc_phat_hanh IS NOT NULL THEN 'Đã phát hành' ELSE b.trang_thai END AS trang_thai,
                   b.luc_phat_hanh,b.y_kien FROM BANG_PHAI_THU b JOIN XEM_TRE t ON t.id=b.tre JOIN KY_THU y ON y.id=b.ky
                   ORDER BY y.tu_ngay,b.id""")
        debts_panel(view)
        credit_sources_panel(view)
        view.panel("reconcile", "Đối soát tiền ăn", """SELECT d.id,t.ma,y.ma AS ky_goc,d.ngay_du_kien,d.ngay_co_mat,
                   d.tien_tam_thu,d.tien_quyet_toan,d.trang_thai,d.ly_do,d.lan_tinh FROM DOI_SOAT_TIEN_AN d
                   JOIN XEM_TRE t ON t.id=d.tre JOIN KY_THU y ON y.id=d.kyGoc""")
        view.panel("basis", "Căn cứ chuyên cần", """SELECT a.id,a.doiSoat,t.ma,c.ngay_hoc,c.ket_qua,a.phien_nguon,a.gia_tri,
                   a.don_gia FROM CAN_CU_NGAY a JOIN XEM_CHUYEN_CAN c ON c.id=a.chuyenCan JOIN XEM_TRE t ON t.id=c.tre""")
        render_finance_follow_up(view)
        view.panel("periods", "Kỳ thu", """SELECT y.*,CASE WHEN dang_mo=1 THEN 'Đang mở' ELSE 'Đã đóng' END AS trang_thai,
                   (SELECT count(*) FROM BANG_PHAI_THU b WHERE b.ky=y.id
                      AND b.trang_thai IN ('Nháp','Chờ duyệt')) AS bang_chua_hoan_tat
                   FROM KY_THU y ORDER BY tu_ngay""")
        view.panel("children", "Danh sách trẻ", "SELECT id,ma,ho_ten FROM XEM_TRE")
        main_guardians_panel(view)


def debts_panel(view):
    view.panel("debts", "Khoản phải thu & công nợ", """SELECT k.id,t.ma,t.ho_ten,y.ma AS ky,k.bang,k.loai,k.so_tien,
               h.phai_thu,h.da_phan_bo,h.da_can_tru,h.con_no,y.han_nop,k.khoanApDung,b.luc_phat_hanh FROM KHOAN_PHAI_THU k
               JOIN KHOAN_HIEU_LUC h ON h.id=k.id JOIN BANG_PHAI_THU b ON b.id=k.bang
               JOIN XEM_TRE t ON t.id=b.tre JOIN KY_THU y ON y.id=b.ky ORDER BY y.tu_ngay,k.id""")
