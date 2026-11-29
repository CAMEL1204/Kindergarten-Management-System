"""Run with python database/test_constraints.py. All writes target an in-memory copy."""
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ERD = ROOT.parent / "docs/analysis/diagrams/erd-he-thong.md"


def verify(db, label, query, expected):
    actual = db.execute(query).fetchall()
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected}, got {actual}")
    print("PASS", label)


def rejected(db, label, statement, expected):
    db.execute("SAVEPOINT negative_case")
    try:
        db.execute(statement)
    except sqlite3.IntegrityError as exc:
        if exc.sqlite_errorname != expected:
            raise AssertionError(f"{label}: {exc.sqlite_errorname}, {exc}") from exc
    else:
        raise AssertionError(f"{label}: invalid write accepted")
    finally:
        db.execute("ROLLBACK TO negative_case")
        db.execute("RELEASE negative_case")
    print("PASS", label, expected)


def main():
    db = sqlite3.connect(":memory:")
    source = sqlite3.connect((ROOT / "kindergarten_demo.db").as_uri() + "?mode=ro", uri=True)
    source.backup(db)
    source.close()
    db.execute("PRAGMA foreign_keys=ON")
    verify(db, "integrity", "PRAGMA integrity_check", [("ok",)])
    verify(db, "foreign keys", "PRAGMA foreign_key_check", [])
    groups = re.findall(r"^\| (D\d+) \| ([A-Z_]+) \|", ERD.read_text(encoding="utf-8"), re.M)
    verify(db, "51 ERD tables", "SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name",
           sorted((name,) for _, name in groups))
    assert len(groups) == 51
    for group in sorted({g for g, _ in groups}, key=lambda g: int(g[1:])):
        counts = [db.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]
                  for g, name in groups if g == group]
        assert min(counts) > 0
        print(group, len(counts), sum(counts))

    verify(db, "1 admission documents", """SELECT d.ma,count(g.id) FROM DOT_TIEP_NHAN d
        JOIN GIAY_TO_TIEP_NHAN g ON g.dot=d.id WHERE d.tre=1 GROUP BY d.ma""",
        [("TN01", 1), ("TN02", 1)])
    verify(db, "1 profile decisions", """SELECT h.ket_qua,
        CASE h.truong WHEN 'ho_ten' THEN t.ho_ten ELSE t.ngay_sinh END=h.gia_tri_de_nghi
        FROM LICH_SU_HO_SO h JOIN TRE t ON t.id=h.tre ORDER BY h.id""",
        [("Đã duyệt", 1), ("Từ chối", 0)])
    verify(db, "2 class history", """SELECT lop FROM LICH_SU_XEP_LOP
        WHERE tre=1 ORDER BY tu_ngay""", [(3,), (None,), (1,), (2,)])
    verify(db, "2 pickup authority", """SELECT u.nguoiNhan=l.nguoi AND
        date(l.luc_thuc_te) BETWEEN u.tu_ngay AND u.den_ngay,
        l.nguoi_duyet IS NOT NULL AND l.luc_duyet<=l.luc_thuc_te
        FROM LUOT_GIAO_NHAN l LEFT JOIN GIAY_UY_QUYEN u ON u.id=l.uyQuyen
        WHERE l.loai='Trả' ORDER BY l.id""", [(1, 0), (None, 1)])
    verify(db, "3 replacement and leave", """SELECT
        (SELECT count(*) FROM PHAN_CONG WHERE phuongAn=p.id), old.den_ngay=n.tu_ngay,
        d.nhanSu=n.giaoVien AND sub.phuongAn IS NULL AND sub.tu_ngay=d.tu_ngay
        FROM PHAN_CONG n JOIN PHAN_CONG old ON old.id=n.thayThe
        JOIN PHUONG_AN_PHAN_CONG p ON p.id=n.phuongAn AND p.trang_thai='Đã duyệt'
        JOIN PHAN_CONG sub ON sub.thayCho=n.id JOIN DON_NGHI d ON sub.donNghi=d.id""", [(2,1,1)])
    verify(db, "4 leave dates", """SELECT n.ngay_hoc FROM CHUYEN_CAN_NGAY c
        JOIN BAO_NGHI b ON b.id=c.baoNghi JOIN NGAY_LOP n ON n.id=c.ngayLop
        WHERE n.ngay_hoc BETWEEN b.tu_ngay AND b.den_ngay ORDER BY 1""",
        [("2026-10-12",),("2026-10-13",)])
    verify(db, "4 after daily lock", """SELECT c.phien FROM DE_NGHI_DIEU_CHINH d
        JOIN CHUYEN_CAN_NGAY c ON c.id=d.chuyenCan JOIN NGAY_LOP n ON n.id=c.ngayLop
        JOIN LUOT_GIAO_NHAN l ON l.id=c.luotDon AND l.id=d.luotCanCu
        JOIN LUOT_GIAO_NHAN h ON h.xepLop=l.xepLop AND h.trang_thai='Đã hủy'
        WHERE h.nguoi_huy IS NOT NULL AND h.ly_do_huy IS NOT NULL AND h.luc_huy>n.luc_khoa_ngay
        AND d.luc_de_nghi>n.luc_khoa_ngay AND d.trang_thai='Đã duyệt'""", [(2,)])
    verify(db, "5 meal reconciliation", """SELECT s.so_ban_dau, s.so_ban_dau+d.muc,
        g.can_giao,g.thuc_giao,g.thuc_nhan FROM CHI_TIET_SUAT c
        JOIN CHOT_SUAT s ON c.bangChot=s.id JOIN PHAN_HOI_BUA_AN f ON f.id=c.phanHoi
        JOIN DIEU_CHINH_SUAT d ON d.chiTiet=c.id JOIN PHIEU_GIAO_NHAN_SUAT g ON g.bangChot=s.id
        WHERE f.luc_ghi<s.luc_chot AND s.luc_chot<f.luc_thay_the AND d.xac_nhan_bep IS NOT NULL""",
        [(0,1,1,1,1)])
    verify(db, "6 credit branches", """SELECT p.so_tien,p.so_tien-a.so_tien,s.so_tien-u.so_tien,
        k.so_tien-u.so_tien,c.khoanGoc,c.phieuGoc FROM SO_DU_CO s
        JOIN PHIEU_THU p ON p.id=s.phieuNguon JOIN PHAN_BO_THANH_TOAN a ON a.phieu=p.id
        JOIN SU_DUNG_SO_DU_CO u ON u.soDu=s.id LEFT JOIN KHOAN_PHAI_THU k ON k.id=u.khoanDich
        LEFT JOIN CHUNG_TU_DIEU_CHINH c ON c.id=u.chungTu ORDER BY s.id""",
        [(4000000,300000,0,3400000,None,None),(4000000,300000,0,None,None,2)])
    verify(db, "7 periodic and exceptional", """SELECT hinh_thuc,count(*) FROM BAO_CAO
        WHERE ky='2026-10' AND pham_vi='B' GROUP BY hinh_thuc ORDER BY hinh_thuc""",
        [("Định kỳ",1),("Đột xuất",2)])
    verify(db, "7 snapshot history", """SELECT v.so_phien,v.trang_thai,a.gia_tri,
        count(n.id),count(n.phienNguon) FROM PHIEN_BAN_BAO_CAO v
        JOIN ANH_CHUP a ON a.phien=v.id JOIN NGUON_ANH_CHUP n ON n.dong=a.id
        WHERE v.baoCao=1 GROUP BY v.id ORDER BY v.so_phien""",
        [(1,"Cần cập nhật",0,1,0),(2,"Đã gửi",1,2,1)])

    rejected(db, "missing child", "UPDATE BAO_NGHI SET tre=999 WHERE id=1", "SQLITE_CONSTRAINT_FOREIGNKEY")
    rejected(db, "reversed dates", "UPDATE BAO_NGHI SET den_ngay='2026-01-01' WHERE id=1", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "negative amount", "UPDATE PHAN_BO_THANH_TOAN SET so_tien=-1 WHERE id=1", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "missing basis", "UPDATE CHUNG_TU_DIEU_CHINH SET phieuGoc=NULL,khoanGoc=NULL WHERE id=1", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "duplicate periodic", "INSERT INTO BAO_CAO SELECT 9,'BC09',hinh_thuc,loai,ky,bo_phan,pham_vi FROM BAO_CAO WHERE id=1", "SQLITE_CONSTRAINT_UNIQUE")
    rejected(db, "spent credit", "INSERT INTO SU_DUNG_SO_DU_CO VALUES (3,1,3,NULL,'Cấn trừ',1,'2026-11-05')", "SQLITE_CONSTRAINT_TRIGGER")

    db.executescript("""
        INSERT INTO LICH_SU_XEP_LOP VALUES
          (90,1,2,'Chuyển lớp',1,'2026-10-12','2026-10-13','2026-10-12','Kiểm thử','Đã duyệt'),
          (91,2,2,'Chuyển lớp',1,'2026-10-12','2026-10-13','2026-10-12','Kiểm thử','Đã duyệt');
        INSERT INTO NGAY_LOP (id,lop,cauHinh,ngay_hoc,luc_ban_giao,trang_thai)
          VALUES (90,2,1,'2026-10-12','2026-10-12 08:30','Mở');
    """)
    rejected(db, "duplicate attendance across classes", """INSERT INTO CHUYEN_CAN_NGAY
        (ngayLop,xepLop,ket_qua,ban_giao) VALUES (90,90,'Vắng không phép','Chưa ghi nhận')""",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "duplicate attendance via update", """UPDATE CHUYEN_CAN_NGAY
        SET ngayLop=90,xepLop=90,baoNghi=NULL WHERE id=2""", "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "attendance wrong class", """INSERT INTO CHUYEN_CAN_NGAY
        (ngayLop,xepLop,ket_qua,ban_giao) VALUES (2,91,'Vắng không phép','Chưa ghi nhận')""",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "attendance pickup wrong day", "UPDATE CHUYEN_CAN_NGAY SET luotDon=4 WHERE id=1",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "attendance leave wrong child", "UPDATE CHUYEN_CAN_NGAY SET baoNghi=1 WHERE id=1",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "adjustment pickup wrong day", "UPDATE DE_NGHI_DIEU_CHINH SET luotCanCu=1 WHERE id=1",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "meal close wrong day", "UPDATE CHOT_SUAT SET ngayLop=2 WHERE id=1",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "meal detail wrong day", "UPDATE CHI_TIET_SUAT SET chuyenCan=3 WHERE id=1",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "meal feedback wrong child", "UPDATE CHI_TIET_SUAT SET phanHoi=1 WHERE id=2",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "reconciliation evidence wrong child", "UPDATE CAN_CU_NGAY SET chuyenCan=2 WHERE id=1",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "charge wrong original period", "UPDATE KHOAN_PHAI_THU SET kyGoc=2 WHERE id=4",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "used school day changed", "UPDATE NGAY_LOP SET ngay_hoc='2026-10-14' WHERE id=1",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "used assignment changed", "UPDATE LICH_SU_XEP_LOP SET tre=2 WHERE id=2",
        "SQLITE_CONSTRAINT_TRIGGER")
    db.close()


if __name__ == "__main__":
    main()
