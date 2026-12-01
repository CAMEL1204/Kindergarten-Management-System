"""Tài khoản demo theo vai: Email/SĐT giả riêng, mật khẩu ban đầu dùng chung, tệp đăng nhập cục bộ.

CSDL chỉ lưu mật khẩu đã băm. Chạy lại không tạo trùng tài khoản và không đặt lại
mật khẩu đã đổi: chỉ tài khoản còn giá trị khóa '!…' (chưa đặt mật khẩu) mới nhận
mật khẩu ban đầu. Tệp đăng nhập chứa thông tin demo nên nằm ở đường dẫn riêng trong
.gitignore và chỉ được sinh trên máy chạy demo.
"""
import sqlite3
from contextlib import closing

from ..shared.security import ENTRY_POINTS, ROLES

EMAIL_DOMAIN = "demo.mamnon.test"


def demo_contact(username, account_id):
    """Email và SĐT giả, riêng cho từng tài khoản (miền .test không gửi thư thật)."""
    return f"{username}@{EMAIL_DOMAIN}", f"0901{account_id:06d}"


def _connect(path):
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def provision_demo_accounts(path, hasher, initial_password):
    """Bổ sung Email/SĐT còn trống và mật khẩu ban đầu cho tài khoản chưa đặt mật khẩu.

    Trả về danh sách tài khoản theo vai để sinh tệp đăng nhập.
    """
    with closing(_connect(path)) as db, db:
        rows = db.execute("""SELECT t.id,t.ten_dang_nhap,t.mat_khau_bam,t.vai_tro_co_ban,t.trang_thai,
                                    n.id AS nhan_su,n.ho_ten,n.email,n.sdt
                             FROM TAI_KHOAN t JOIN NHAN_SU n ON n.id=t.nhanSu ORDER BY t.id""").fetchall()
        for row in rows:
            email, phone = demo_contact(row["ten_dang_nhap"], row["id"])
            if not row["email"] and not _used(db, "email", email):
                db.execute("UPDATE NHAN_SU SET email=? WHERE id=?", (email, row["nhan_su"]))
            if not row["sdt"] and not _used(db, "sdt", phone):
                db.execute("UPDATE NHAN_SU SET sdt=? WHERE id=?", (phone, row["nhan_su"]))
            if row["mat_khau_bam"].startswith("!"):
                db.execute("UPDATE TAI_KHOAN SET mat_khau_bam=? WHERE id=?",
                           (hasher.hash(initial_password), row["id"]))
        return [dict(row) for row in db.execute("""SELECT t.id,t.ten_dang_nhap,t.mat_khau_bam,t.vai_tro_co_ban,
                       t.trang_thai,n.ho_ten,n.email,n.sdt FROM TAI_KHOAN t JOIN NHAN_SU n ON n.id=t.nhanSu
                       ORDER BY t.id""")]


def _used(db, column, value):
    return db.execute(f"SELECT 1 FROM NHAN_SU WHERE {column}=?", (value,)).fetchone() is not None


def login_file_text(accounts, hasher, initial_password):
    """Nội dung Markdown của tệp đăng nhập demo (không đưa lên git)."""
    lines = [
        "# Tài khoản demo cục bộ",
        "",
        "Tệp này do `python prototype/server.py` sinh lại mỗi lần chạy và nằm trong `.gitignore`.",
        "Mật khẩu ban đầu dùng chung cho mọi tài khoản mới. Tài khoản đã đổi mật khẩu giữ mật khẩu mới.",
        "Quên mật khẩu: nhập Email hoặc SĐT dưới đây, mã OTP demo hiện trên màn hình và trong console trình duyệt.",
        "",
        "| Vai trò | Tên đăng nhập | Họ tên | Email | SĐT | Mật khẩu | Điểm vào | Trạng thái |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in accounts:
        role = row["vai_tro_co_ban"]
        label = ROLES[role][1] if role in ROLES else "Chưa gán vai trò"
        password = initial_password if hasher.verify(initial_password, row["mat_khau_bam"]) else "Đã đổi"
        lines.append(f"| {label} | {row['ten_dang_nhap']} | {row['ho_ten']} | {row['email'] or '—'} | "
                     f"{row['sdt'] or '—'} | {password} | {ENTRY_POINTS.get(role, ('—',))[0]} | {row['trang_thai']} |")
    return "\r\n".join(lines) + "\r\n"


def write_login_file(target, accounts, hasher, initial_password):
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(login_file_text(accounts, hasher, initial_password).encode("utf-8"))
    return target
