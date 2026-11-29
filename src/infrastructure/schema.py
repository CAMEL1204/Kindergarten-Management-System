"""Dựng hoặc nâng cấp CSDL demo từ schema_sqlite.sql và seed_demo.sql."""
import sqlite3
from contextlib import closing

# Cột thêm sau khi bản demo đầu tiên đã phát cho nhóm.
ADDED_COLUMNS = {
    "CHUNG_TU_DIEU_CHINH": {"chieu_dieu_chinh": "TEXT", "chenh_lech_thu": "INTEGER", "giam_chua_thu": "INTEGER"},
    "THUC_DON": {"ghi_chu_duyet": "TEXT"},
    "DE_NGHI_DIEU_CHINH": {"ly_do_tu_choi": "TEXT"},
    "LICH_SU_XEP_LOP": {"nguoi_lap": "INTEGER REFERENCES TAI_KHOAN(id)"},
}
REFRESHED_TRIGGERS = {"kiem_tra_phan_bo", "kiem_tra_so_du", "kiem_tra_su_dung",
                      "ngu_canh_chuyen_can_ngay_insert", "ngu_canh_chuyen_can_ngay_update"}
ADDED_OBJECTS = {"BUT_TOAN_PHAN_BO", "GIAO_SUAT_CHO_NHAN", "idx_but_toan_phieu", "idx_but_toan_khoan",
                 "PHAN_BO_HIEU_LUC", "PHIEU_HIEU_LUC", "KHOAN_HIEU_LUC", "giu_but_toan_phan_bo_update",
                 "giu_but_toan_phan_bo_delete", "kiem_tra_but_toan_phan_bo",
                 "giu_chung_tu_da_hach_toan_delete", "giu_chung_tu_da_hach_toan"}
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
        return "created"
    with closing(_connect(path)) as db, db, closing(sqlite3.connect(":memory:")) as model:
        db.execute("BEGIN IMMEDIATE")
        model.executescript(schema)
        for table, fields in ADDED_COLUMNS.items():
            current = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
            for name, kind in fields.items():
                if name not in current:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")
        existing = dict(db.execute("SELECT name,sql FROM sqlite_schema").fetchall())
        for name, sql in model.execute("SELECT name,sql FROM sqlite_schema WHERE sql IS NOT NULL"):
            if name in ADDED_OBJECTS and name not in existing:
                db.execute(sql)
            elif name in REFRESHED_TRIGGERS and name in existing and existing[name] != sql:
                db.execute(f"DROP TRIGGER {name}")
                db.execute(sql)
        if not db.execute("SELECT 1 FROM TAI_KHOAN WHERE ten_dang_nhap='vp.ngoc'").fetchone():
            model.executescript(seed)
            for table, after in ADDED_ROWS:
                rows = model.execute(f"SELECT * FROM {table} WHERE id>?", (after,))
                marks = ",".join("?" for _ in rows.description)
                db.executemany(f"INSERT INTO {table} VALUES ({marks})", rows)
        db.execute("""UPDATE PHIEN_BAN_BAO_CAO SET nguoiLap=(SELECT id FROM TAI_KHOAN WHERE ten_dang_nhap='vp.ngoc')
                      WHERE nguoiLap=1 AND baoCao IN (SELECT id FROM BAO_CAO WHERE ma IN ('BC01','BC02','BC03')
                      AND bo_phan='Giáo vụ')""")
    return "upgraded"
