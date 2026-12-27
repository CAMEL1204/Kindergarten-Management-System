"""F1.0 - Truy cập bảng TAI_KHOAN, CAP_HE_THONG_CON, QUYEN, CAP_QUYEN, NHAT_KY_TAI_KHOAN (kho D1)."""
from ...shared.contracts import AccountDirectory, GrantQuery


class AccountRepository(AccountDirectory, GrantQuery):
    def __init__(self, sql):
        self.sql = sql

    # AccountDirectory
    def account(self, account_id):
        row = self.sql.row("SELECT id,nhanSu,ten_dang_nhap,trang_thai,vai_tro_co_ban FROM TAI_KHOAN WHERE id=?", (account_id,))
        return {**dict(row), "he_thong_con": self.extra_subsystems(account_id)} if row else None

    def extra_subsystems(self, account_id):
        """Các hệ thống con kiêm nhiệm còn hiệu lực, theo thứ tự cấp."""
        return [row["vai_tro"] for row in self.sql.rows("""SELECT vai_tro FROM CAP_HE_THONG_CON
            WHERE taiKhoan=? AND luc_thu_hoi IS NULL ORDER BY id""", (account_id,))]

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

    def add_subsystem(self, account_id, role, reason, actor_id, stamp):
        return self.sql.insert("CAP_HE_THONG_CON", taiKhoan=account_id, vai_tro=role, ly_do=reason,
                               nguoi_cap=actor_id, luc_cap=stamp)

    def subsystem(self, grant_id):
        return self.sql.get("CAP_HE_THONG_CON", grant_id)

    def revoke_subsystem(self, grant_id, reason, actor_id, stamp):
        self.sql.update("CAP_HE_THONG_CON", grant_id, nguoi_thu_hoi=actor_id, luc_thu_hoi=stamp, ly_do_thu_hoi=reason)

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
    """MH-01: tài khoản, hệ thống con kiêm nhiệm, quyền đã cấp, danh sách quyền, nhân sự, nhật ký."""

    def __init__(self, staffing):
        self.staffing = staffing

    def _follow_up(self, view):
        """Nhắc khóa tài khoản từ ngày nghỉ có hiệu lực, nhắc mở lại khi đã trở lại làm việc (YC-NS-05)."""
        result = []
        for row in view.rows("""SELECT t.id,n.ma,n.ho_ten,t.trang_thai,t.nhanSu FROM TAI_KHOAN t
                                JOIN NHAN_SU n ON n.id=t.nhanSu ORDER BY t.id"""):
            status = self.staffing.work_status(row["nhanSu"], view.actor.day)
            locked = row["trang_thai"] == "Khóa"
            if (status.away and not locked) or (status.returned and locked):
                result.append({"id": row["id"], "ma": row["ma"], "ho_ten": row["ho_ten"],
                               "bien_dong": "Trở lại làm việc" if locked else status.status, "tu_ngay": status.since,
                               "trang_thai": row["trang_thai"], "xu_ly": "Xem xét mở" if locked else "Xem xét khóa"})
        return result

    def render(self, view):
        view.panel("accounts", "Tài khoản", """SELECT t.id,n.ma,n.ho_ten,t.ten_dang_nhap,t.trang_thai,t.vai_tro_co_ban,
                   (SELECT group_concat(h.vai_tro) FROM CAP_HE_THONG_CON h
                    WHERE h.taiKhoan=t.id AND h.luc_thu_hoi IS NULL) AS he_thong_con_kiem_nhiem,
                   n.email,n.sdt FROM TAI_KHOAN t
                   JOIN NHAN_SU n ON n.id=t.nhanSu ORDER BY t.id""")
        view.panel("subsystems", "Hệ thống con kiêm nhiệm", """SELECT h.id,h.taiKhoan,n.ma,n.ho_ten,t.ten_dang_nhap,
                   h.vai_tro AS vai_tro_kiem_nhiem,CASE WHEN h.luc_thu_hoi IS NULL THEN 'Có hiệu lực' ELSE 'Thu hồi' END
                   AS trang_thai,h.ly_do,c.ho_ten AS nguoi_cap,h.luc_cap,r.ho_ten AS nguoi_thu_hoi,h.luc_thu_hoi,
                   h.ly_do_thu_hoi FROM CAP_HE_THONG_CON h
                   JOIN TAI_KHOAN t ON t.id=h.taiKhoan JOIN NHAN_SU n ON n.id=t.nhanSu
                   JOIN TAI_KHOAN tc ON tc.id=h.nguoi_cap JOIN NHAN_SU c ON c.id=tc.nhanSu
                   LEFT JOIN TAI_KHOAN tr ON tr.id=h.nguoi_thu_hoi LEFT JOIN NHAN_SU r ON r.id=tr.nhanSu
                   ORDER BY h.luc_thu_hoi IS NOT NULL,h.id""")
        view.panel("grants", "Quyền đã cấp", """SELECT c.id,c.taiKhoan,q.ma,q.thao_tac,c.pham_vi,c.tu_luc,c.den_luc,
                   c.luc_thu_hoi FROM CAP_QUYEN c JOIN QUYEN q ON q.id=c.quyen ORDER BY c.id""")
        view.panel("rights", "Danh sách quyền", "SELECT * FROM QUYEN ORDER BY id")
        view.panel("staff", "Nhân sự", "SELECT id,ma,ho_ten,chuc_danh FROM NHAN_SU ORDER BY id")
        view.add_panel("account_follow_up", "Tài khoản cần đối chiếu", self._follow_up(view),
                       ["id", "ma", "ho_ten", "bien_dong", "tu_ngay", "trang_thai", "xu_ly"])
        view.panel("log", "Nhật ký", "SELECT * FROM NHAT_KY_TAI_KHOAN ORDER BY id DESC")
