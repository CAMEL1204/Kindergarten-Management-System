"""F1.0 - Truy cập bảng TAI_KHOAN, QUYEN, CAP_QUYEN, NHAT_KY_TAI_KHOAN (kho D1)."""
from ...shared.contracts import AccountDirectory, GrantQuery


class AccountRepository(AccountDirectory, GrantQuery):
    def __init__(self, sql):
        self.sql = sql

    # AccountDirectory
    def account(self, account_id):
        row = self.sql.row("SELECT id,nhanSu,ten_dang_nhap,trang_thai,vai_tro_co_ban FROM TAI_KHOAN WHERE id=?", (account_id,))
        return dict(row) if row else None

    # GrantQuery
    def has_grant(self, account_id, code, group, stamp, any_group=False):
        return self.sql.exists("""
            SELECT 1 FROM CAP_QUYEN c JOIN QUYEN q ON q.id=c.quyen
            WHERE c.taiKhoan=? AND q.ma=? AND (c.lop IS NULL OR c.lop=? OR ?)
              AND c.tu_luc<=? AND (c.den_luc IS NULL OR ?<c.den_luc)
              AND c.luc_thu_hoi IS NULL
        """, (account_id, code, group, bool(any_group), stamp, stamp))

    def by_username(self, username):
        return self.sql.row("SELECT * FROM TAI_KHOAN WHERE ten_dang_nhap=?", (username,))

    def by_contact(self, contact):
        """Tài khoản có Email hoặc SĐT của nhân sự khớp (đã chuẩn hóa); trùng nhiều dòng thì bên gọi từ chối."""
        return self.sql.rows("""
            SELECT t.* FROM TAI_KHOAN t JOIN NHAN_SU n ON n.id=t.nhanSu
            WHERE lower(trim(n.email))=:c
               OR replace(replace(replace(replace(n.sdt,' ',''),'.',''),'-',''),'+84','0')=:c
        """, {"c": contact})

    def get(self, account_id):
        return self.sql.get("TAI_KHOAN", account_id)

    def create(self, staff, username, password_hash, role=None):
        return self.sql.insert("TAI_KHOAN", nhanSu=staff, ten_dang_nhap=username, mat_khau_bam=password_hash,
                               trang_thai="Hoạt động", vai_tro_co_ban=role)

    def set_status(self, account_id, status):
        self.sql.update("TAI_KHOAN", account_id, trang_thai=status)

    def set_password(self, account_id, password_hash):
        self.sql.update("TAI_KHOAN", account_id, mat_khau_bam=password_hash)

    def log(self, account_id, operation, stamp, actor_id, reason):
        return self.sql.insert("NHAT_KY_TAI_KHOAN", taiKhoan=account_id, thao_tac=operation, luc_ghi=stamp,
                               nguoi_thuc_hien=actor_id, ly_do=reason)

    def class_code(self, group):
        return self.sql.get("LOP", group)["ma"]

    def permission(self, permission_id):
        return self.sql.get("QUYEN", permission_id)

    def grant(self, account_id, permission_id, grant, role_name, actor_id):
        permission = {"ma_quyen": self.permission(permission_id)["ma"]} if self.sql.merged else {"quyen": permission_id}
        return self.sql.insert("CAP_QUYEN", taiKhoan=account_id, **permission, lop=grant.group,
                               vai_tro=role_name, pham_vi=grant.scope, tu_luc=grant.starts, den_luc=grant.ends,
                               nguoi_cap=actor_id)

    def grant_row(self, grant_id):
        return self.sql.get("CAP_QUYEN", grant_id)

    def revoke(self, grant_id, stamp):
        self.sql.update("CAP_QUYEN", grant_id, luc_thu_hoi=stamp)


class AccountScreen:
    """MH-01: tài khoản, quyền đã cấp, danh sách quyền, nhân sự, nhật ký."""

    def render(self, view):
        view.panel("accounts", "Tài khoản", """SELECT t.id,n.ma,n.ho_ten,t.ten_dang_nhap,t.trang_thai,t.vai_tro_co_ban,
                   n.email,n.sdt FROM TAI_KHOAN t
                   JOIN NHAN_SU n ON n.id=t.nhanSu ORDER BY t.id""")
        view.panel("grants", "Quyền đã cấp", """SELECT c.id,c.taiKhoan,q.ma,q.thao_tac,c.pham_vi,c.tu_luc,c.den_luc,
                   c.luc_thu_hoi FROM CAP_QUYEN c JOIN QUYEN q ON q.id=c.quyen ORDER BY c.id""")
        view.panel("rights", "Danh sách quyền", "SELECT * FROM QUYEN ORDER BY id")
        view.panel("staff", "Nhân sự", "SELECT id,ma,ho_ten,chuc_danh FROM NHAN_SU ORDER BY id")
        view.panel("account_follow_up", "Tài khoản cần đối chiếu", """
                   SELECT t.id,n.ma,n.ho_ten,b.trang_thai AS bien_dong,b.tu_ngay,t.trang_thai,
                          CASE WHEN t.trang_thai='Khóa' THEN 'Xem xét mở' ELSE 'Xem xét khóa' END AS xu_ly
                   FROM TAI_KHOAN t JOIN NHAN_SU n ON n.id=t.nhanSu
                   JOIN BIEN_DONG_NHAN_SU b ON b.id=(
                       SELECT id FROM BIEN_DONG_NHAN_SU WHERE nhanSu=n.id AND nguoi_xac_nhan IS NOT NULL
                         AND tu_ngay<=:day AND (den_ngay IS NULL OR :day<den_ngay) ORDER BY tu_ngay DESC,id DESC LIMIT 1)
                   WHERE (b.trang_thai IN ('Tạm nghỉ','Nghỉ') AND t.trang_thai='Hoạt động')
                      OR (b.trang_thai='Hết tạm nghỉ' AND t.trang_thai='Khóa')""")
        view.panel("log", "Nhật ký", "SELECT * FROM NHAT_KY_TAI_KHOAN ORDER BY id DESC")
