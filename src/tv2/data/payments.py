"""NV06 - Truy cập PHIEU_THU, PHAN_BO_THANH_TOAN, SO_DU_CO, SU_DUNG_SO_DU_CO,
CHUNG_TU_DIEU_CHINH, BUT_TOAN_PHAN_BO và các view hiệu lực (kho D7)."""
from ..domain.payments import Ledger
from .billing import credit_sources_panel, debts_panel, main_guardians_panel, render_finance_follow_up


class PaymentRepository(Ledger):
    def __init__(self, sql):
        self.sql = sql

    # Ledger
    def open_charges(self, child, stamp, bill=None):
        return self.sql.rows("""
            SELECT k.id, h.con_no FROM KHOAN_PHAI_THU k JOIN KHOAN_HIEU_LUC h ON h.id=k.id
            JOIN BANG_PHAI_THU b ON b.id=k.bang JOIN KY_THU y ON y.id=b.ky
            WHERE b.tre=? AND b.trang_thai='Đã duyệt' AND b.luc_phat_hanh<=?
              AND k.loai<>'Miễn giảm' AND h.con_no>0 AND (? IS NULL OR b.id=?)
            ORDER BY y.tu_ngay,k.id
        """, (child, stamp, bill, bill))

    def open_credits(self, child):
        return self.sql.rows("""
            SELECT s.id, h.du_con_lai FROM SO_DU_CO s JOIN PHIEU_THU p ON p.id=s.phieuNguon
            JOIN PHIEU_HIEU_LUC h ON h.id=p.id
            WHERE p.tre=? AND h.du_con_lai>0 ORDER BY p.ngay_thu,p.id
        """, (child,))

    def effective_charge(self, charge_id):
        return self.sql.get("KHOAN_HIEU_LUC", charge_id)

    def effective_receipt(self, receipt_id):
        return self.sql.get("PHIEU_HIEU_LUC", receipt_id)

    def allocations(self, charge=None, receipt=None):
        return self.sql.rows("""
            SELECT a.phieu,a.khoan,sum(a.so_tien) AS so_tien FROM (
                SELECT phieu,khoan,so_tien FROM PHAN_BO_HIEU_LUC
                UNION ALL SELECT s.phieuNguon,u.khoanDich,u.so_tien FROM SU_DUNG_SO_DU_CO u
                          JOIN SO_DU_CO s ON s.id=u.soDu WHERE u.khoanDich IS NOT NULL) a
            JOIN PHIEU_THU p ON p.id=a.phieu JOIN KHOAN_PHAI_THU k ON k.id=a.khoan
            JOIN BANG_PHAI_THU b ON b.id=k.bang JOIN KY_THU y ON y.id=b.ky
            WHERE (? IS NULL OR a.khoan=?) AND (? IS NULL OR a.phieu=?)
            GROUP BY a.phieu,a.khoan HAVING sum(a.so_tien)>0
            ORDER BY p.ngay_thu DESC,p.id DESC,y.tu_ngay DESC,a.khoan DESC
        """, (charge, charge, receipt, receipt))

    def post(self, voucher_id, receipt_id, charge_id, value):
        self.sql.insert("BUT_TOAN_PHAN_BO", chungTu=voucher_id, phieu=receipt_id, khoan=charge_id, so_tien=value)

    def credit_for(self, receipt_id):
        return self.sql.scalar("SELECT id FROM SO_DU_CO WHERE phieuNguon=?", (receipt_id,))

    def add_credit(self, receipt_id, amount):
        if self.sql.merged:
            self.sql.update("PHIEU_THU", receipt_id, du_ban_dau=amount)
            return receipt_id
        return self.sql.insert("SO_DU_CO", phieuNguon=receipt_id, so_tien=amount)

    def use_credit(self, credit_id, kind, amount, stamp, target_charge=None, voucher_id=None):
        source = "phieuNguon" if self.sql.merged else "soDu"
        values = {source: credit_id, "loai": kind, "so_tien": amount, "luc_hach_toan": stamp}
        if target_charge is not None:
            values["khoanDich"] = target_charge
        if voucher_id is not None:
            values["chungTu"] = voucher_id
        return self.sql.insert("SU_DUNG_SO_DU_CO", **values)

    # Biên lai và chứng từ
    def add_receipt(self, **values):
        return self.sql.insert("PHIEU_THU", **values)

    def allocate(self, receipt_id, charge_id, value, stamp):
        self.sql.insert("PHAN_BO_THANH_TOAN", phieu=receipt_id, khoan=charge_id, so_tien=value, luc_ghi=stamp)

    def charge(self, charge_id):
        return self.sql.get("KHOAN_PHAI_THU", charge_id)

    def bill(self, bill_id):
        return self.sql.get("BANG_PHAI_THU", bill_id)

    def bill_debt(self, bill_id):
        """Hạn nộp, lúc phát hành và số còn nợ hiện tại của một bảng phải thu."""
        self.bill(bill_id)
        return self.sql.row("""
            SELECT b.luc_phat_hanh, y.han_nop, coalesce(sum(h.con_no),0) AS con_no
            FROM BANG_PHAI_THU b JOIN KY_THU y ON y.id=b.ky
            LEFT JOIN KHOAN_PHAI_THU k ON k.bang=b.id AND k.loai<>'Miễn giảm'
            LEFT JOIN KHOAN_HIEU_LUC h ON h.id=k.id AND h.con_no>0 WHERE b.id=? GROUP BY b.id
        """, (bill_id,))

    def add_reminder(self, **values):
        return self.sql.insert("LICH_SU_NHAC_NO", **values)

    def receipt(self, receipt_id):
        return self.sql.get("PHIEU_THU", receipt_id)

    def add_voucher(self, **values):
        return self.sql.insert("CHUNG_TU_DIEU_CHINH", **values)

    def voucher(self, voucher_id):
        return self.sql.get("CHUNG_TU_DIEU_CHINH", voucher_id)

    def update_voucher(self, voucher_id, **values):
        self.sql.update("CHUNG_TU_DIEU_CHINH", voucher_id, **values)


def overdue_panels(view):
    """Danh sách nhắc nợ: mỗi dòng một bảng đã phát hành, qua hạn nộp và còn nợ; kèm lịch sử đã nhắc (UC-07, YC-HP-04)."""
    view.panel("overdue", "Nợ quá hạn", """
        SELECT b.id,t.ma,t.ho_ten,
               (SELECT l.ma FROM XEM_XEP_LOP x JOIN XEM_LOP l ON l.id=x.lop WHERE x.tre=t.id
                  AND x.tu_ngay<=:day AND (x.den_ngay IS NULL OR :day<x.den_ngay)
                  ORDER BY x.tu_ngay DESC,x.id DESC LIMIT 1) AS lop,
               y.ma AS ky,y.han_nop,CAST(julianday(:day)-julianday(y.han_nop) AS INTEGER) AS so_ngay_qua_han,
               sum(h.phai_thu) AS phai_thu,sum(h.phai_thu)-sum(max(h.con_no,0)) AS da_thu,sum(max(h.con_no,0)) AS con_no,
               coalesce(r.lan,0) AS so_lan_nhac,r.gan_nhat AS lan_nhac_gan_nhat,
               CASE WHEN r.lan IS NULL THEN 'Chưa nhắc' ELSE 'Đã nhắc' END AS trang_thai,
               (SELECT g.ho_ten FROM XEM_GIAM_HO g WHERE g.tre=t.id AND g.chinh=1
                  AND g.tu_ngay<=:day AND (g.den_ngay IS NULL OR :day<g.den_ngay) ORDER BY g.id LIMIT 1) AS giam_ho_chinh,
               (SELECT g.sdt FROM XEM_GIAM_HO g WHERE g.tre=t.id AND g.chinh=1
                  AND g.tu_ngay<=:day AND (g.den_ngay IS NULL OR :day<g.den_ngay) ORDER BY g.id LIMIT 1) AS sdt
        FROM BANG_PHAI_THU b JOIN KY_THU y ON y.id=b.ky JOIN XEM_TRE t ON t.id=b.tre
        JOIN KHOAN_PHAI_THU k ON k.bang=b.id AND k.loai<>'Miễn giảm' JOIN KHOAN_HIEU_LUC h ON h.id=k.id
        LEFT JOIN (SELECT bang,count(*) AS lan,max(luc_nhac) AS gan_nhat FROM LICH_SU_NHAC_NO GROUP BY bang) r ON r.bang=b.id
        WHERE b.luc_phat_hanh<=:stamp AND y.han_nop<:day
        GROUP BY b.id HAVING sum(max(h.con_no,0))>0 ORDER BY y.han_nop,t.ma""", stamp=view.actor.stamp)
    view.panel("reminders", "Lịch sử nhắc nợ", """
        SELECT r.id,r.bang,t.ma,t.ho_ten,y.ma AS ky,r.luc_nhac,r.kenh,r.noi_dung,r.so_con_no,n.ho_ten AS nguoi_nhac
        FROM LICH_SU_NHAC_NO r JOIN BANG_PHAI_THU b ON b.id=r.bang JOIN XEM_TRE t ON t.id=b.tre JOIN KY_THU y ON y.id=b.ky
        JOIN XEM_TAI_KHOAN a ON a.id=r.nguoi_nhac JOIN NHAN_SU n ON n.id=a.nhanSu ORDER BY r.luc_nhac DESC,r.id DESC""")


class PaymentScreen:
    """MH-13: công nợ, nợ quá hạn, biên lai, phân bổ, dư có, chứng từ, bút toán."""

    def render(self, view):
        debts_panel(view)
        overdue_panels(view)
        view.panel("receipts", "Biên lai", """SELECT p.id,t.ma,t.ho_ten,p.so_bien_lai,p.ngay_thu,p.phuong_thuc,p.so_tien,h.so_thu,
                   h.da_phan_bo,h.da_hoan_chenh_lech,h.du_con_lai,p.trang_thai,n.ho_ten AS nguoi_thu
                   FROM PHIEU_THU p JOIN PHIEU_HIEU_LUC h ON h.id=p.id JOIN XEM_TRE t ON t.id=p.tre
                   JOIN XEM_TAI_KHOAN a ON a.id=p.nguoi_thu JOIN NHAN_SU n ON n.id=a.nhanSu ORDER BY p.ngay_thu,p.id""")
        view.panel("allocations", "Phân bổ hiệu lực", """SELECT phieu,khoan,so_tien FROM PHAN_BO_HIEU_LUC
                   WHERE so_tien>=0 ORDER BY phieu,khoan""")
        credit_sources_panel(view)
        view.panel("credit_uses", "Lịch sử cấn trừ & hoàn dư", """SELECT id,soDu,khoanDich,chungTu,loai,so_tien,
                   luc_hach_toan FROM SU_DUNG_SO_DU_CO ORDER BY id""")
        view.panel("vouchers", "Chứng từ điều chỉnh", """SELECT c.id,t.ma,c.loai,c.khoanGoc,c.phieuGoc,c.so_tien,
                   c.chieu_dieu_chinh,c.chenh_lech_thu,c.giam_chua_thu,c.ly_do,c.trang_thai,c.ly_do_tu_choi,
                   c.ngay_hach_toan FROM CHUNG_TU_DIEU_CHINH c JOIN XEM_TRE t ON t.id=c.tre ORDER BY c.id""")
        view.panel("postings", "Bút toán phân bổ", "SELECT id,chungTu,phieu,khoan,so_tien FROM BUT_TOAN_PHAN_BO ORDER BY id")
        render_finance_follow_up(view)
        view.panel("children", "Danh sách trẻ", "SELECT id,ma,ho_ten FROM XEM_TRE")
        main_guardians_panel(view)
