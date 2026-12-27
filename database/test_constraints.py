"""Run with python database/test_constraints.py against the fixed in-memory test fixture."""
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ERD = ROOT.parent / "docs/analysis/diagrams/erd-he-thong.md"
ENTITY_COUNT = 48
SQLITE_SPLIT_TABLES = (("D1", "QUYEN"), ("D7", "SO_DU_CO"),
                       ("D8", "PHIEU_GIAO_NHAN_SUAT"), ("D10", "PHAN_HOI_DUYET"))
IMPLEMENTATION_TABLES = ("BUT_TOAN_PHAN_BO", "CAP_HE_THONG_CON", "DONG_MO_LOP", "GHI_CHU_DONG_BAO_CAO", "GIAO_SUAT_CHO_NHAN",
                         "GIAY_TO_NHAN_SU",
                         "LICH_SU_LIEN_HE", "LICH_SU_NHAC_NO", "LICH_SU_NHAN_SU", "MO_LOP", "TEP_BAO_CAO", "THEO_DOI_TRA_MUON", "THONG_BAO_THUC_DON")
D2_D9 = range(2, 10)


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


def accepted(db, label, statement):
    db.execute(statement)
    print("PASS", label, "accepted")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    db = sqlite3.connect(":memory:")
    for name in ("schema_sqlite.sql", "seed_demo.sql"):
        db.executescript((ROOT / name).read_text(encoding="utf-8"))
    db.execute("PRAGMA foreign_keys=ON")
    verify(db, "integrity", "PRAGMA integrity_check", [("ok",)])
    verify(db, "foreign keys", "PRAGMA foreign_key_check", [])
    groups = re.findall(r"^\| (D\d+) \| ([A-Z_]+) \|", ERD.read_text(encoding="utf-8"), re.M)
    assert len(groups) == len({name for _, name in groups}) == ENTITY_COUNT
    sqlite_groups = groups + list(SQLITE_SPLIT_TABLES)
    verify(db, f"{ENTITY_COUNT} ERD entities plus split and implementation tables",
           "SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name",
           sorted([(name,) for _, name in sqlite_groups] + [(name,) for name in IMPLEMENTATION_TABLES]))
    for group in sorted({g for g, _ in sqlite_groups}, key=lambda g: int(g[1:])):
        counts = [db.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]
                  for g, name in sqlite_groups if g == group]
        assert min(counts) > 0, group
        print(group, len(counts), sum(counts))
    missing = [name for g, name in sqlite_groups if int(g[1:]) in D2_D9 and not {"phien_ghi", "luc_cap_nhat"} <= {
        r[1] for r in db.execute(f'PRAGMA table_info("{name}")')}]
    assert not missing, missing
    print("PASS D2-D9 implicit phien_ghi/luc_cap_nhat")

    verify(db, "1 admission documents", """SELECT d.ma,count(g.id) FROM DOT_TIEP_NHAN d
        JOIN GIAY_TO_TIEP_NHAN g ON g.dot=d.id WHERE d.tre=1 GROUP BY d.ma""",
        [("TN01", 1), ("TN02", 1)])
    verify(db, "1 profile decisions", """SELECT h.ket_qua,
        CASE h.truong WHEN 'ho_ten' THEN t.ho_ten ELSE t.ngay_sinh END=h.gia_tri_de_nghi
        FROM LICH_SU_HO_SO h JOIN TRE t ON t.id=h.tre ORDER BY h.id""",
        [("Đã duyệt", 1), ("Từ chối", 0)])
    verify(db, "2 class history", """SELECT lop FROM LICH_SU_XEP_LOP
        WHERE tre=1 ORDER BY tu_ngay""", [(3,), (None,), (1,), (2,)])
    verify(db, "2 pickup basis", """SELECT l.id,
        u.nguoiNhan=l.nguoi AND date(l.luc_thuc_te)>=u.tu_ngay AND date(l.luc_thuc_te)<u.den_ngay,
        y.trang_thai='Đã duyệt' AND y.luc_duyet<=l.luc_thuc_te AND l.nguoi IS NULL
        FROM LUOT_GIAO_NHAN l LEFT JOIN GIAY_UY_QUYEN u ON u.id=l.uyQuyen
        LEFT JOIN YEU_CAU_NHAN_HO y ON y.id=l.yeuCau
        WHERE l.loai='Trả' ORDER BY l.id""", [(2, 1, 0), (5, None, 1)])
    verify(db, "3 replacement and leave", """SELECT
        (SELECT count(*) FROM PHAN_CONG WHERE phuongAn=p.id), old.den_ngay=n.tu_ngay,
        d.nhanSu=n.giaoVien AND sub.phuongAn IS NULL AND sub.tu_ngay=d.tu_ngay AND sub.den_ngay=d.den_ngay
        FROM PHAN_CONG n JOIN PHAN_CONG old ON old.id=n.thayThe
        JOIN PHUONG_AN_PHAN_CONG p ON p.id=n.phuongAn AND p.trang_thai='Đã duyệt'
        JOIN PHAN_CONG sub ON sub.thayCho=n.id JOIN DON_NGHI d ON sub.donNghi=d.id""", [(2, 1, 1)])
    verify(db, "4 leave dates end-exclusive", """SELECT c.ngay_hoc FROM CHUYEN_CAN_NGAY c
        JOIN BAO_NGHI b ON b.id=c.baoNghi
        WHERE c.ngay_hoc>=b.tu_ngay AND c.ngay_hoc<b.den_ngay ORDER BY 1""",
        [("2026-10-12",), ("2026-10-13",)])
    verify(db, "4 after daily lock", """SELECT c.phien FROM DE_NGHI_DIEU_CHINH d
        JOIN CHUYEN_CAN_NGAY c ON c.id=d.chuyenCan JOIN NGAY_LOP n ON n.id=c.ngayLop
        JOIN LUOT_GIAO_NHAN l ON l.id=c.luotDon AND l.id=d.luotCanCu
        JOIN LUOT_GIAO_NHAN h ON h.xepLop=l.xepLop AND h.trang_thai='Đã hủy'
        WHERE h.nguoi_huy IS NOT NULL AND h.ly_do_huy IS NOT NULL AND h.luc_huy>n.luc_khoa_ngay
        AND d.luc_de_nghi>n.luc_khoa_ngay AND d.trang_thai='Đã duyệt'""", [(2,)])
    verify(db, "5 meal reconciliation", """SELECT s.so_ban_dau,
        s.so_ban_dau+SUM(CASE d.chieu WHEN 'Tăng' THEN d.so_xac_nhan ELSE -d.so_xac_nhan END),
        g.can_giao,g.thuc_giao,g.thuc_nhan FROM CHOT_SUAT s
        JOIN DIEU_CHINH_SUAT d ON d.bangChot=s.id JOIN PHIEU_GIAO_NHAN_SUAT g ON g.bangChot=s.id
        JOIN CHI_TIET_SUAT c ON c.id=d.chiTiet JOIN PHAN_HOI_BUA_AN f ON f.id=c.phanHoi
        WHERE f.luc_ghi<s.luc_chot AND s.luc_chot<f.luc_thay_the GROUP BY s.id""",
        [(0, 1, 1, 1, 1)])
    verify(db, "6 credit branches", """SELECT p.so_tien,p.so_tien-a.so_tien,s.so_tien-u.so_tien,
        k.so_tien-u.so_tien,c.khoanGoc,c.phieuGoc FROM SO_DU_CO s
        JOIN PHIEU_THU p ON p.id=s.phieuNguon JOIN PHAN_BO_THANH_TOAN a ON a.phieu=p.id
        JOIN SU_DUNG_SO_DU_CO u ON u.soDu=s.id LEFT JOIN KHOAN_PHAI_THU k ON k.id=u.khoanDich
        LEFT JOIN CHUNG_TU_DIEU_CHINH c ON c.id=u.chungTu ORDER BY s.id""",
        [(4000000, 300000, 0, 3400000, None, None), (4000000, 300000, 0, None, None, 2)])
    verify(db, "7 periodic and exceptional", """SELECT hinh_thuc,count(*) FROM BAO_CAO
        WHERE ky='2026-10' AND pham_vi='B' GROUP BY hinh_thuc ORDER BY hinh_thuc""",
        [("Định kỳ", 1), ("Đột xuất", 2)])
    verify(db, "7 snapshot history", """SELECT v.so_phien,v.trang_thai,a.gia_tri,
        count(n.id),count(n.khoa_nguon) FROM PHIEN_BAN_BAO_CAO v
        JOIN ANH_CHUP a ON a.phien=v.id JOIN NGUON_ANH_CHUP n ON n.dong=a.id
        WHERE v.baoCao=1 GROUP BY v.id ORDER BY v.so_phien""",
        [(1, "Cần cập nhật", 0, 1, 0), (2, "Đã gửi", 1, 2, 1)])
    verify(db, "7 write versions bump", """SELECT id,phien_ghi FROM LICH_SU_XEP_LOP
        WHERE id IN (2,5) ORDER BY id""", [(2, 2), (5, 1)])

    rejected(db, "missing child", "UPDATE BAO_NGHI SET tre=999 WHERE id=1", "SQLITE_CONSTRAINT_FOREIGNKEY")
    rejected(db, "reversed dates", "UPDATE BAO_NGHI SET den_ngay='2026-01-01' WHERE id=1", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "empty leave range tu=den", "UPDATE BAO_NGHI SET den_ngay=tu_ngay WHERE id=1", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "empty pickup authority tu=den", "UPDATE GIAY_UY_QUYEN SET den_ngay=tu_ngay WHERE id=1", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "negative amount", "UPDATE PHAN_BO_THANH_TOAN SET so_tien=-1 WHERE id=1", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "missing basis", "UPDATE CHUNG_TU_DIEU_CHINH SET phieuGoc=NULL,khoanGoc=NULL WHERE id=1", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "credit refund with original charge", "UPDATE CHUNG_TU_DIEU_CHINH SET khoanGoc=2 WHERE id=1", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "voucher other child", "UPDATE CHUNG_TU_DIEU_CHINH SET tre=1 WHERE id=1", "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "voucher rejected without reason", """UPDATE CHUNG_TU_DIEU_CHINH
        SET trang_thai='Từ chối', ly_do_tu_choi=' ' WHERE id=1""", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "voucher self-approval", "UPDATE CHUNG_TU_DIEU_CHINH SET nguoi_duyet=5 WHERE id=1", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "duplicate periodic", """INSERT INTO BAO_CAO (id,ma,hinh_thuc,loai,ky,bo_phan,pham_vi)
             SELECT 9,'BC09',hinh_thuc,loai,ky,bo_phan,pham_vi FROM BAO_CAO WHERE id=1""", "SQLITE_CONSTRAINT_UNIQUE")
    rejected(db, "spent credit", "INSERT INTO SU_DUNG_SO_DU_CO (id,soDu,khoanDich,chungTu,loai,so_tien,luc_hach_toan) VALUES (3,1,3,NULL,'Cấn trừ',1,'2026-11-05')", "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "plan self-approval", "UPDATE PHUONG_AN_PHAN_CONG SET nguoi_quyet_dinh=1 WHERE id=1", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "evidence row without version", """INSERT INTO NGUON_ANH_CHUP
        (dong,kho,loai_nguon,ky,pham_vi,dieu_kien,khoa_nguon,phien_nguon)
        VALUES (1,'D3','LICH_SU_XEP_LOP','2026-10','B','x',5,NULL)""", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "evidence from D10", """INSERT INTO NGUON_ANH_CHUP
        (dong,kho,loai_nguon,ky,pham_vi,dieu_kien) VALUES (1,'D10','BAO_CAO','2026-10','B','x')""",
        "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "account without password hash", "UPDATE TAI_KHOAN SET mat_khau_bam='' WHERE id=1", "SQLITE_CONSTRAINT_CHECK")

    # QT-HS-05 và QT-DT-04: giấy ghi đến hết 12/10 (lưu 13/10); lượt đón 13/10 đã có (id 4).
    rejected(db, "pickup authority expired on stored end date", """INSERT INTO LUOT_GIAO_NHAN
        (xepLop,nguoi,uyQuyen,nguoiGhi,loai,luc_thuc_te,luc_ghi,trang_thai)
        VALUES (2,2,1,1,'Trả','2026-10-13 16:30','2026-10-13 16:30','Hợp lệ')""", "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "pickup authority wrong receiver", """INSERT INTO LUOT_GIAO_NHAN
        (xepLop,nguoi,uyQuyen,nguoiGhi,loai,luc_thuc_te,luc_ghi,trang_thai)
        VALUES (2,3,1,1,'Trả','2026-10-12 16:30','2026-10-12 16:30','Hợp lệ')""", "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "pickup with two bases", """INSERT INTO LUOT_GIAO_NHAN
        (xepLop,nguoi,giamHo,uyQuyen,nguoiGhi,loai,luc_thuc_te,luc_ghi,trang_thai)
        VALUES (2,1,1,1,1,'Trả','2026-10-12 16:30','2026-10-12 16:30','Hợp lệ')""", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "pickup without drop-off", """INSERT INTO LUOT_GIAO_NHAN
        (xepLop,nguoi,giamHo,nguoiGhi,loai,luc_thuc_te,luc_ghi,trang_thai)
        VALUES (2,1,1,1,'Trả','2026-10-14 16:30','2026-10-14 16:30','Hợp lệ')""", "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "proxy request reused", """INSERT INTO LUOT_GIAO_NHAN
        (xepLop,yeuCau,nguoiGhi,loai,luc_thuc_te,luc_ghi,trang_thai)
        VALUES (2,1,1,'Trả','2026-10-13 16:40','2026-10-13 16:40','Hợp lệ')""", "SQLITE_CONSTRAINT_UNIQUE")
    db.execute("""INSERT INTO YEU_CAU_NHAN_HO (id,luotDon,nguoiLap,ho_ten,quan_he,sdt,cccd,trang_thai)
        VALUES (2,1,1,'Người lạ','Hàng xóm','0900000009','DEMO09','Chờ xác minh')""")
    rejected(db, "proxy request not approved", """INSERT INTO LUOT_GIAO_NHAN
        (xepLop,yeuCau,nguoiGhi,loai,luc_thuc_te,luc_ghi,trang_thai)
        VALUES (2,2,1,'Trả','2026-10-12 16:40','2026-10-12 16:40','Hợp lệ')""", "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "proxy request approved before verification", """UPDATE YEU_CAU_NHAN_HO
        SET trang_thai='Đã duyệt', ma_duyet='X', nguoi_duyet=2, luc_duyet='2026-10-12 16:30' WHERE id=2""",
        "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "proxy request on cancelled drop-off", """INSERT INTO YEU_CAU_NHAN_HO
        (luotDon,nguoiLap,ho_ten,quan_he,sdt,cccd) VALUES (3,1,'A','B','0','C')""", "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "cancel pickup without approver (QT-DT-07)", """UPDATE LUOT_GIAO_NHAN
        SET trang_thai='Đã hủy', nguoi_huy=1, luc_huy='2026-10-12 16:30', ly_do_huy='Nhầm' WHERE id=2""",
        "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "cancel pickup approved by requester", """UPDATE LUOT_GIAO_NHAN
        SET trang_thai='Đã hủy', nguoi_huy=1, luc_huy='2026-10-12 16:30', ly_do_huy='Nhầm',
        nguoi_duyet_huy=1, luc_duyet_huy='2026-10-12 16:35' WHERE id=2""", "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "cancel drop-off with live pickup", """UPDATE LUOT_GIAO_NHAN
        SET trang_thai='Đã hủy', nguoi_huy=1, luc_huy='2026-10-12 16:30', ly_do_huy='Nhầm' WHERE id=1""",
        "SQLITE_CONSTRAINT_TRIGGER")

    # NV07: số cần giao hiện tại = 0 + 1 = 1.
    rejected(db, "meal decrease beyond need", """INSERT INTO DIEU_CHINH_SUAT
        (bangChot,chieu,so_de_nghi,so_xac_nhan,ly_do,luc_phat_sinh,nguoi_de_nghi,xac_nhan_bep,luc_xac_nhan,trang_thai)
        VALUES (1,'Giảm',2,2,'Về sớm','2026-10-12 10:00',1,6,'2026-10-12 10:05','Đã xác nhận')""",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "partial confirmation equal to request", """INSERT INTO DIEU_CHINH_SUAT
        (bangChot,chieu,so_de_nghi,so_xac_nhan,ly_do,luc_phat_sinh,nguoi_de_nghi,xac_nhan_bep,luc_xac_nhan,trang_thai)
        VALUES (1,'Tăng',2,2,'x','2026-10-12 10:00',1,6,'2026-10-12 10:05','Xác nhận một phần')""",
        "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "rejection with confirmed meals", """INSERT INTO DIEU_CHINH_SUAT
        (bangChot,chieu,so_de_nghi,so_xac_nhan,ly_do,luc_phat_sinh,nguoi_de_nghi,xac_nhan_bep,luc_xac_nhan,trang_thai)
        VALUES (1,'Tăng',2,1,'x','2026-10-12 10:00',1,6,'2026-10-12 10:05','Từ chối')""",
        "SQLITE_CONSTRAINT_CHECK")
    db.execute("SAVEPOINT meal_zero")
    accepted(db, "meal decrease to exactly zero", """INSERT INTO DIEU_CHINH_SUAT
        (bangChot,chieu,so_de_nghi,so_xac_nhan,ly_do,luc_phat_sinh,nguoi_de_nghi,xac_nhan_bep,luc_xac_nhan,trang_thai)
        VALUES (1,'Giảm',3,1,'Về sớm','2026-10-12 10:00',1,6,'2026-10-12 10:05','Xác nhận một phần')""")
    db.execute("ROLLBACK TO meal_zero")
    db.execute("RELEASE meal_zero")
    accepted(db, "group adjustment without child", """INSERT INTO DIEU_CHINH_SUAT
        (bangChot,chieu,so_de_nghi,ly_do,luc_phat_sinh,nguoi_de_nghi)
        VALUES (1,'Tăng',23,'Khách tham quan','2026-10-12 09:40',1)""")

    # QT-HP-03: khoản 3 = 3.700.000, đã cấn trừ 300.000, còn 3.400.000.
    rejected(db, "exemption pending", """INSERT INTO KHOAN_PHAI_THU
        (bang,kyGoc,mienGiam,khoanApDung,loai,so_luong,don_gia,so_tien)
        VALUES (3,2,1,3,'Miễn giảm',1,0,-1850000)""", "SQLITE_CONSTRAINT_TRIGGER")
    db.execute("""UPDATE MIEN_GIAM_TRE SET trang_thai='Đã duyệt', nguoi_duyet=2,
        luc_duyet='2026-10-30', tu_ky='2026-11', den_ky='2026-12' WHERE id=1""")
    rejected(db, "exemption beyond remaining due", """INSERT INTO KHOAN_PHAI_THU
        (bang,kyGoc,mienGiam,khoanApDung,loai,so_luong,don_gia,so_tien)
        VALUES (3,2,1,3,'Miễn giảm',1,0,-3400001)""", "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "exemption line positive", """INSERT INTO KHOAN_PHAI_THU
        (bang,kyGoc,mienGiam,khoanApDung,loai,so_luong,don_gia,so_tien)
        VALUES (3,2,1,3,'Miễn giảm',1,0,1)""", "SQLITE_CONSTRAINT_CHECK")
    db.execute("SAVEPOINT exemption_edge")
    accepted(db, "exemption to exactly zero due", """INSERT INTO KHOAN_PHAI_THU
        (bang,kyGoc,mienGiam,khoanApDung,loai,so_luong,don_gia,so_tien)
        VALUES (3,2,1,3,'Miễn giảm',1,0,-3400000)""")
    db.execute("ROLLBACK TO exemption_edge")
    db.execute("RELEASE exemption_edge")
    rejected(db, "exemption empty period tu_ky=den_ky", """UPDATE MIEN_GIAM_TRE
        SET den_ky='2026-11' WHERE id=1""", "SQLITE_CONSTRAINT_CHECK")
    db.execute("UPDATE MIEN_GIAM_TRE SET tu_ky='2026-12', den_ky='2027-01' WHERE id=1")
    rejected(db, "exemption period not reached", """INSERT INTO KHOAN_PHAI_THU
        (bang,kyGoc,mienGiam,khoanApDung,loai,so_luong,don_gia,so_tien)
        VALUES (3,2,1,3,'Miễn giảm',1,0,-1850000)""", "SQLITE_CONSTRAINT_TRIGGER")

    # UC-05: dạy thay do tạm nghỉ (PDT-2026-10-01).
    db.execute("""INSERT INTO BIEN_DONG_NHAN_SU (id,nhanSu,trang_thai,dung_lop,day_thay,tu_ngay,den_ngay,can_cu,nguoi_xac_nhan)
        VALUES (90,3,'Tạm nghỉ',0,0,'2026-10-19','2026-11-02','Nghỉ ốm',2)""")
    rejected(db, "substitute with two bases", """INSERT INTO PHAN_CONG
        (lop,giaoVien,thayCho,donNghi,bienDong,vai_tro,ca,bat_dau,ket_thuc,tu_ngay,den_ngay,nguoi_lap,nguoi_duyet,trang_thai)
        VALUES (1,4,2,1,90,'Dạy thay','Ngày','07:00','17:30','2026-10-19','2026-10-31',1,2,'Đã duyệt')""",
        "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "substitute basis of other teacher", """INSERT INTO PHAN_CONG
        (lop,giaoVien,thayCho,bienDong,vai_tro,ca,bat_dau,ket_thuc,tu_ngay,den_ngay,nguoi_lap,nguoi_duyet,trang_thai)
        VALUES (1,4,2,1,'Dạy thay','Ngày','07:00','17:30','2026-10-19','2026-10-31',1,2,'Đã duyệt')""",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "substitute beyond leave", """INSERT INTO PHAN_CONG
        (lop,giaoVien,thayCho,bienDong,vai_tro,ca,bat_dau,ket_thuc,tu_ngay,den_ngay,nguoi_lap,nguoi_duyet,trang_thai)
        VALUES (1,4,2,90,'Dạy thay','Ngày','07:00','17:30','2026-10-19','2026-11-03',1,2,'Đã duyệt')""",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "substitute self-approval", """INSERT INTO PHAN_CONG
        (lop,giaoVien,thayCho,bienDong,vai_tro,ca,bat_dau,ket_thuc,tu_ngay,den_ngay,nguoi_lap,nguoi_duyet,trang_thai)
        VALUES (1,4,2,90,'Dạy thay','Ngày','07:00','17:30','2026-10-19','2026-10-31',1,1,'Đã duyệt')""",
        "SQLITE_CONSTRAINT_CHECK")
    accepted(db, "substitute for temporary leave", """INSERT INTO PHAN_CONG
        (lop,giaoVien,thayCho,bienDong,vai_tro,ca,bat_dau,ket_thuc,tu_ngay,den_ngay,nguoi_lap,nguoi_duyet,trang_thai)
        VALUES (1,4,2,90,'Dạy thay','Ngày','07:00','17:30','2026-10-19','2026-11-02',1,2,'Đã duyệt')""")

    db.executescript("""
        INSERT INTO LICH_SU_XEP_LOP (id,tre,lop,loai,dien_di_hoc,tu_ngay,den_ngay,luc_ghi,ly_do,quyet_dinh) VALUES
          (90,1,2,'Chuyển lớp',1,'2026-10-12','2026-10-13','2026-10-12','Kiểm thử','Đã duyệt'),
          (91,2,2,'Chuyển lớp',1,'2026-10-12','2026-10-13','2026-10-12','Kiểm thử','Đã duyệt');
        INSERT INTO NGAY_LOP (id,lop,cauHinh,ngay_hoc,luc_ban_giao,trang_thai) VALUES
          (90,2,1,'2026-10-12','2026-10-12 08:30','Mở'),
          (91,1,1,'2026-10-14','2026-10-14 08:30','Mở');
    """)
    rejected(db, "duplicate attendance across classes", """INSERT INTO CHUYEN_CAN_NGAY
        (ngayLop,xepLop,tre,ngay_hoc,ket_qua,ban_giao) VALUES (90,90,1,'2026-10-12','Vắng không phép','Chưa ghi nhận')""",
        "SQLITE_CONSTRAINT_UNIQUE")
    rejected(db, "duplicate attendance via update", """UPDATE CHUYEN_CAN_NGAY
        SET ngayLop=90,xepLop=90,tre=1,baoNghi=NULL WHERE id=2""", "SQLITE_CONSTRAINT_UNIQUE")
    rejected(db, "attendance copied child mismatch", """UPDATE CHUYEN_CAN_NGAY
        SET ngayLop=90,xepLop=90,baoNghi=NULL WHERE id=2""", "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "attendance wrong class", """INSERT INTO CHUYEN_CAN_NGAY
        (ngayLop,xepLop,tre,ngay_hoc,ket_qua,ban_giao) VALUES (91,91,2,'2026-10-14','Vắng không phép','Chưa ghi nhận')""",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "leave notice on its stored end date", """INSERT INTO CHUYEN_CAN_NGAY
        (ngayLop,xepLop,baoNghi,tre,ngay_hoc,ket_qua,ban_giao) VALUES (91,3,1,2,'2026-10-14','Vắng có phép','Báo nghỉ')""",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "present without drop-off", """INSERT INTO CHUYEN_CAN_NGAY
        (ngayLop,xepLop,tre,ngay_hoc,ket_qua,ban_giao) VALUES (91,3,2,'2026-10-14','Có mặt','Có mặt')""",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "breakfast flag without present", """INSERT INTO CHUYEN_CAN_NGAY
        (ngayLop,xepLop,tre,ngay_hoc,ket_qua,co_mat_moc_sang,ban_giao) VALUES (91,3,2,'2026-10-14','Chờ xác minh',1,'x')""",
        "SQLITE_CONSTRAINT_CHECK")
    rejected(db, "attendance pickup wrong day", "UPDATE CHUYEN_CAN_NGAY SET luotDon=4 WHERE id=1",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "attendance leave wrong child", "UPDATE CHUYEN_CAN_NGAY SET baoNghi=1 WHERE id=1",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "adjustment pickup wrong day", "UPDATE DE_NGHI_DIEU_CHINH SET luotCanCu=1 WHERE id=1",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "adjustment without target", """INSERT INTO DE_NGHI_DIEU_CHINH
        (loai,truoc,sau,ly_do,chung_cu,nguoi_de_nghi,luc_de_nghi,trang_thai)
        VALUES ('Đổi kết quả','a','b','c','d',1,'2026-10-14 10:00','Chờ duyệt')""", "SQLITE_CONSTRAINT_CHECK")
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
    rejected(db, "used school day changed", "UPDATE NGAY_LOP SET ngay_hoc='2026-10-15' WHERE id=1",
        "SQLITE_CONSTRAINT_TRIGGER")
    rejected(db, "used assignment changed", "UPDATE LICH_SU_XEP_LOP SET tre=2 WHERE id=2",
        "SQLITE_CONSTRAINT_TRIGGER")

    # A-03 / UC-14: T02 chuyển từ lớp A sang lớp B hồi tố từ 14/10 khi ngày 14/10 đã khóa ở lớp A.
    accepted(db, "locked pending-verification result", """INSERT INTO CHUYEN_CAN_NGAY
        (id,ngayLop,xepLop,tre,ngay_hoc,ket_qua,ban_giao) VALUES (90,91,3,2,'2026-10-14','Chờ xác minh','Chưa ghi nhận')""")
    db.executescript("""
        INSERT INTO LICH_SU_XEP_LOP (id,tre,lop,loai,dien_di_hoc,tu_ngay,den_ngay,luc_ghi,ly_do,quyet_dinh)
          VALUES (92,2,2,'Chuyển lớp',1,'2026-10-14','2026-11-01','2026-10-20','Hồi tố','Đã duyệt');
        INSERT INTO NGAY_LOP (id,lop,cauHinh,ngay_hoc,luc_ban_giao,trang_thai)
          VALUES (93,2,1,'2026-10-14','2026-10-14 08:30','Khóa ngày');
    """)
    rejected(db, "retro move without correct-class request", "UPDATE LICH_SU_XEP_LOP SET den_ngay='2026-10-14' WHERE id=3",
        "SQLITE_CONSTRAINT_TRIGGER")
    accepted(db, "correct-class request", """INSERT INTO DE_NGHI_DIEU_CHINH
        (id,chuyenCan,ngayLopDich,xepLopDich,loai,truoc,sau,ly_do,chung_cu,nguoi_de_nghi,luc_de_nghi,trang_thai)
        VALUES (90,90,93,92,'Ghi đúng lớp','Lớp A','Lớp B','Chuyển lớp hồi tố','QĐ chuyển lớp',1,'2026-10-20 10:00','Chờ duyệt')""")
    accepted(db, "retro move after request", "UPDATE LICH_SU_XEP_LOP SET den_ngay='2026-10-14' WHERE id=3")
    db.execute("UPDATE CHUYEN_CAN_NGAY SET trang_thai_dong='Đã thay thế' WHERE id=90")
    accepted(db, "replacement row in target class", """INSERT INTO CHUYEN_CAN_NGAY
        (ngayLop,xepLop,thayThe,tre,ngay_hoc,ket_qua,ban_giao) VALUES (93,92,90,2,'2026-10-14','Chờ xác minh','Chưa ghi nhận')""")
    verify(db, "one active result per child/day after retro", """SELECT count(*) FROM CHUYEN_CAN_NGAY
        WHERE tre=2 AND ngay_hoc='2026-10-14' AND trang_thai_dong='Hiệu lực'""", [(1,)])
    rejected(db, "reopen replaced row", "UPDATE CHUYEN_CAN_NGAY SET trang_thai_dong='Hiệu lực' WHERE id=90",
        "SQLITE_CONSTRAINT_UNIQUE")
    db.close()
    print("ALL PASS")


if __name__ == "__main__":
    main()
