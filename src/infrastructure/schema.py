"""Dựng hoặc nâng cấp CSDL demo từ schema_sqlite.sql và seed_demo.sql."""
import sqlite3
from contextlib import closing

# Người lập, người trình: căn cứ chặn tự duyệt khi một tài khoản giữ nhiều hệ thống con. Dòng cũ để trống.
CREATOR = {"nguoi_lap": "INTEGER REFERENCES TAI_KHOAN(id)"}
SUBMITTER = {"nguoi_trinh": "INTEGER REFERENCES TAI_KHOAN(id)"}
# Cột thêm sau khi bản demo đầu tiên đã phát cho nhóm.
ADDED_COLUMNS = {
    "BAO_CAO": {"ten_bao_cao": "TEXT", "ma_su_viec": "TEXT", "su_viec": "TEXT", "han_rieng": "TEXT"},
    "TAI_KHOAN": {"vai_tro_co_ban": "TEXT CHECK (vai_tro_co_ban IN ('bgh','deputy','vp','gv','gv2','gv3','kt','bep'))"},
    "KY_THU": {"dang_mo": "INTEGER NOT NULL DEFAULT 1 CHECK (dang_mo IN (0,1))"},
    "LOP": {"namHoc": "INTEGER REFERENCES DANH_MUC(id)", "nhomTuoi": "INTEGER REFERENCES DANH_MUC(id)"},
    "MIEN_GIAM_TRE": {"nguoi_thu_hoi": "INTEGER REFERENCES TAI_KHOAN(id)", "luc_thu_hoi": "TEXT", "ly_do_thu_hoi": "TEXT"},
    "NHAN_SU": {"sdt": "TEXT", "email": "TEXT", "dia_chi": "TEXT", "gioi_tinh": "TEXT"},
    "VAN_BANG": {"ten": "TEXT", "chuyen_nganh": "TEXT"},
    "LUU_Y": {"ly_do_tu_choi": "TEXT", **CREATOR},
    "DOT_TIEP_NHAN": {**CREATOR, **SUBMITTER},
    "BIEN_DONG_NHAN_SU": CREATOR,
    "BANG_PHAI_THU": {**CREATOR, **SUBMITTER, "y_kien": "TEXT"},
    "GIAY_UY_QUYEN": {"luc_hieu_luc": "TEXT"},
    "BAO_NGHI": {"luc_huy": "TEXT", "nguoi_huy": "INTEGER REFERENCES TAI_KHOAN(id)", "ly_do_huy": "TEXT"},
    "CHUNG_TU_DIEU_CHINH": {"chieu_dieu_chinh": "TEXT", "chenh_lech_thu": "INTEGER", "giam_chua_thu": "INTEGER"},
    "THUC_DON": {"ghi_chu_duyet": "TEXT", **CREATOR, **SUBMITTER},
    "DE_NGHI_DIEU_CHINH": {"ly_do_tu_choi": "TEXT", "boBaoNghi": "INTEGER REFERENCES BAO_NGHI(id)",
                           "ket_luan_vang": "TEXT CHECK (ket_luan_vang IN ('Vắng có phép', 'Vắng không phép'))"},
    "CHUYEN_CAN_NGAY": {"ket_luan_vang": "TEXT CHECK (ket_luan_vang IN ('Vắng có phép', 'Vắng không phép'))",
                        "can_cu_ket_luan": "TEXT", "nguoi_ket_luan": "INTEGER REFERENCES TAI_KHOAN(id)",
                        "luc_ket_luan": "TEXT"},
    "LICH_SU_XEP_LOP": {"nguoi_lap": "INTEGER REFERENCES TAI_KHOAN(id)"},
    "NGAY_LOP": {"luc_tao_ban_giao": "TEXT", "tao_bu": "INTEGER NOT NULL DEFAULT 0 CHECK (tao_bu IN (0, 1))"},
    "PHUONG_AN_PHAN_CONG": {"nguoi_ban_giao": "INTEGER REFERENCES NHAN_SU(id)"},
}
# Câu chạy một lần ngay khi vừa thêm cột: ngày lớp cũ đã có chuyên cần coi như đã ghi bản bàn giao đúng mốc.
AFTER_ADDED_COLUMN = {
    ("NGAY_LOP", "luc_tao_ban_giao"): """UPDATE NGAY_LOP SET luc_tao_ban_giao=luc_ban_giao
        WHERE luc_tao_ban_giao IS NULL AND EXISTS (SELECT 1 FROM CHUYEN_CAN_NGAY c WHERE c.ngayLop=NGAY_LOP.id)""",
}
REFRESHED_TRIGGERS = {"kiem_tra_phan_bo", "kiem_tra_so_du", "kiem_tra_su_dung", "kiem_tra_but_toan_phan_bo",
                      "ngu_canh_chuyen_can_ngay_insert", "ngu_canh_chuyen_can_ngay_update", "ngu_canh_luot_tra_insert"}
# View đổi cách tính so với bản đã phát: thay bằng định nghĩa hiện hành.
REFRESHED_VIEWS = {"KHOAN_HIEU_LUC", "PHIEU_HIEU_LUC"}
ADDED_OBJECTS = {"KHOAN_GIAM_TRU", "THONG_BAO_THUC_DON", "THEO_DOI_TRA_MUON", "GIAY_TO_NHAN_SU", "LICH_SU_NHAN_SU", "LICH_SU_LIEN_HE", "bieu_phi_insert", "bieu_phi_update", "ky_thu_mo_insert",
                 "BUT_TOAN_PHAN_BO", "GIAO_SUAT_CHO_NHAN", "idx_but_toan_phieu", "idx_but_toan_khoan",
                 "PHAN_BO_HIEU_LUC", "PHIEU_HIEU_LUC", "KHOAN_HIEU_LUC", "giu_but_toan_phan_bo_update",
                 "giu_but_toan_phan_bo_delete", "kiem_tra_but_toan_phan_bo",
                 "giu_chung_tu_da_hach_toan_delete", "giu_chung_tu_da_hach_toan",
                 "CAP_HE_THONG_CON", "idx_cap_he_thong_con_hieu_luc", "idx_cap_he_thong_con_taiKhoan",
                 "idx_cap_he_thong_con_nguoi_cap", "idx_cap_he_thong_con_nguoi_thu_hoi",
                 "GHI_CHU_DONG_BAO_CAO", "TEP_BAO_CAO", "idx_tep_bao_cao_nguoi_tai",
                 "giu_ghi_chu_dong_insert", "giu_ghi_chu_dong_update", "giu_ghi_chu_dong_delete",
                 "giu_tep_bao_cao_insert", "giu_tep_bao_cao_update", "giu_tep_bao_cao_delete",
                 "MO_LOP", "DONG_MO_LOP", "idx_mo_lop_lopNguon", "idx_mo_lop_phuongAn", "idx_dong_mo_lop_tre"}
ADDED_ROWS = (("NHAN_SU", 6), ("TAI_KHOAN", 6), ("QUYEN", 2), ("CAP_QUYEN", 2))


def _connect(path):
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def prepare_database(settings):
    """Tạo CSDL nếu chưa có; nếu có rồi thì bổ sung cột, bảng, trigger còn thiếu."""
    path = settings.path
    schema = settings.schema.read_text(encoding="utf-8")
    seed = settings.seed.read_text(encoding="utf-8")
    if not path.exists():
        with closing(_connect(path)) as db:
            db.executescript(schema)
            db.executescript(seed)
            seed_demo_rosters(db, settings.demo_rosters)
        return "created"
    with closing(_connect(path)) as db, db, closing(sqlite3.connect(":memory:")) as model:
        db.execute("BEGIN IMMEDIATE")
        model.executescript(schema)
        for table, fields in ADDED_COLUMNS.items():
            current = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
            for name, kind in fields.items():
                if name not in current:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")
                    if (table, name) in AFTER_ADDED_COLUMN:
                        db.execute(AFTER_ADDED_COLUMN[table, name])
        existing = dict(db.execute("SELECT name,sql FROM sqlite_schema").fetchall())
        for name, sql in model.execute("SELECT name,sql FROM sqlite_schema WHERE sql IS NOT NULL"):
            if name in ADDED_OBJECTS and name not in existing:
                db.execute(sql)
            elif name in REFRESHED_TRIGGERS and name in existing and existing[name] != sql:
                db.execute(f"DROP TRIGGER {name}")
                db.execute(sql)
            elif name in REFRESHED_VIEWS and name in existing and existing[name] != sql:
                db.execute(f"DROP VIEW {name}")
                db.execute(sql)
        model.executescript(seed)
        if not db.execute("SELECT 1 FROM TAI_KHOAN WHERE ten_dang_nhap='vp.ngoc'").fetchone():
            for table, after in ADDED_ROWS:
                rows = model.execute(f"SELECT * FROM {table} WHERE id>?", (after,))
                marks = ",".join("?" for _ in rows.description)
                db.executemany(f"INSERT INTO {table} VALUES ({marks})", rows)
        _complete_demo_staff(db, model)
        db.execute("""UPDATE PHIEN_BAN_BAO_CAO SET nguoiLap=(SELECT id FROM TAI_KHOAN WHERE ten_dang_nhap='vp.ngoc')
                      WHERE nguoiLap=1 AND baoCao IN (SELECT id FROM BAO_CAO WHERE ma IN ('BC01','BC02','BC03')
                      AND bo_phan='Giáo vụ')""")
        db.execute("""UPDATE PHIEN_BAN_BAO_CAO
                      SET ghi_chu_nhap=coalesce(ghi_chu_nhap,ghi_chu),ghi_chu=NULL
                      WHERE trang_thai='Nháp' AND ghi_chu IS NOT NULL""")
        for code, title, event_code, event in model.execute(
            "SELECT ma,ten_bao_cao,ma_su_viec,su_viec FROM BAO_CAO WHERE ma IN ('BC02','BC03')"
        ):
            db.execute("""UPDATE BAO_CAO SET ten_bao_cao=coalesce(ten_bao_cao,?),
                          ma_su_viec=coalesce(ma_su_viec,?),su_viec=coalesce(su_viec,?)
                          WHERE ma=? AND hinh_thuc='Đột xuất' AND loai='SS' AND ky='2026-10'
                            AND bo_phan='Giáo vụ' AND pham_vi='B'""", (title, event_code, event, code))
        db.execute("""INSERT INTO DANH_MUC(loai,ma,gia_tri,tu_ngay,trang_thai)
                      SELECT 'Biểu phí','TA','30000','2026-09-01','Đã duyệt'
                      WHERE NOT EXISTS (SELECT 1 FROM DANH_MUC WHERE loai='Biểu phí' AND ma='TA')
                        AND EXISTS (SELECT 1 FROM DANH_MUC WHERE loai='Biểu phí' AND ma='HP'
                                    AND gia_tri='3700000' AND tu_ngay='2026-09-01')""")
        for username, role, password_hash in model.execute(
            "SELECT ten_dang_nhap,vai_tro_co_ban,mat_khau_bam FROM TAI_KHOAN"
        ):
            db.execute("""UPDATE TAI_KHOAN SET vai_tro_co_ban=coalesce(vai_tro_co_ban,?),
                        mat_khau_bam=CASE WHEN mat_khau_bam='!chua-dat' THEN ? ELSE mat_khau_bam END
                        WHERE ten_dang_nhap=?""", (role, password_hash, username))
        for entry in model.execute("""SELECT loai,ma,gia_tri,tu_ngay,den_ngay FROM DANH_MUC
                                      WHERE loai IN ('Năm học','Nhóm tuổi')"""):
            db.execute("""INSERT INTO DANH_MUC(loai,ma,gia_tri,tu_ngay,den_ngay,trang_thai)
                          SELECT ?,?,?,?,?,'Đã duyệt'
                          WHERE NOT EXISTS (SELECT 1 FROM DANH_MUC WHERE loai=? AND ma=?)""", (*entry, *entry[:2]))
        for field, legacy, kind in (("namHoc", "nam_hoc", "Năm học"), ("nhomTuoi", "nhom_tuoi", "Nhóm tuổi")):
            db.execute(f"""UPDATE LOP SET {field}=(SELECT d.id FROM DANH_MUC d WHERE d.loai=?
                           AND d.ma=LOP.{legacy} AND d.trang_thai='Đã duyệt' ORDER BY d.phien LIMIT 1)
                           WHERE {field} IS NULL""", (kind,))
        for code, start, legacy_end, end in (("2026-10", "2026-10-01", "2026-10-31", "2026-11-01"),
                                              ("2026-11", "2026-11-01", "2026-11-30", "2026-12-01")):
            db.execute("UPDATE KY_THU SET den_ngay=? WHERE ma=? AND tu_ngay=? AND den_ngay=?",
                       (end, code, start, legacy_end))
        seed_demo_rosters(db, settings.demo_rosters)
    return "upgraded"


def _complete_demo_staff(db, model):
    """Bổ sung xác nhận làm việc và bằng cho nhân sự mẫu của bản demo cũ (điều kiện mở tài khoản, đứng lớp).

    Chỉ thêm cho đúng nhân sự mẫu (khớp mã và số giấy) chưa có dòng nào, nên không đè dữ liệu người dùng nhập.
    """
    db.execute("""UPDATE VAN_BANG SET loai='Cao đẳng sư phạm mầm non'
                  WHERE so_hieu='SP01' AND loai='Sư phạm mầm non' AND ten IS NULL""")
    for table, fields in (("BIEN_DONG_NHAN_SU", "trang_thai,dung_lop,day_thay,tu_ngay,can_cu"),
                          ("VAN_BANG", "loai,so_hieu,ngay_cap,doi_chieu")):
        names = fields.split(",")
        confirmed = ",nguoi_xac_nhan" if table == "BIEN_DONG_NHAN_SU" else ""
        approver = ",(SELECT id FROM TAI_KHOAN WHERE ten_dang_nhap='bgh.lan')" if confirmed else ""
        rows = model.execute(f"""SELECT n.ma,n.so_giay,{",".join("r." + name for name in names)}
                                 FROM {table} r JOIN NHAN_SU n ON n.id=r.nhanSu ORDER BY r.id""").fetchall()
        for code, paper, *values in rows:
            db.execute(f"""INSERT INTO {table}(nhanSu,{fields}{confirmed})
                           SELECT n.id,{",".join("?" for _ in names)}{approver} FROM NHAN_SU n
                           WHERE n.ma=? AND n.so_giay=? AND NOT EXISTS (SELECT 1 FROM {table} WHERE nhanSu=n.id)""",
                       (*values, code, paper))


def seed_demo_rosters(db, path):
    if path is not None:
        db.executescript(path.read_text(encoding="utf-8"))
