"""Chuyển bản SQLite 61 bảng sang các bản ghi chủ D1, D7, D8, D10."""
import sqlite3


def _rebuild(db, table, change, source):
    # Hai bảng liên kết không có FK trỏ vào. Khôi phục cả chỉ mục và trigger.
    ddl = db.execute("SELECT sql FROM sqlite_schema WHERE type='table' AND name=?", (table,)).fetchone()[0]
    objects = db.execute("SELECT sql FROM sqlite_schema WHERE tbl_name=? AND type IN ('index','trigger') "
                         "AND sql IS NOT NULL", (table,)).fetchall()
    db.execute(change(ddl).replace("CREATE TABLE " + table, "CREATE TABLE merged_" + table, 1))
    db.execute(f"INSERT INTO merged_{table} " + source)
    db.execute(f"DROP TABLE {table}")
    db.execute(f"ALTER TABLE merged_{table} RENAME TO {table}")
    for item in objects:
        db.execute(item[0])


def _permissions(db):
    # Các mã và nhãn cố định lấy từ danh mục đã cấp, kể cả mã chưa dùng.
    rights = db.execute("SELECT id,quote(ma),quote(he_thong_con),quote(thao_tac) FROM QUYEN ORDER BY id").fetchall()
    if not rights:
        raise ValueError("Thiếu danh mục quyền.")
    cases = " ".join(f"WHEN {code} THEN {key}" for key, code, *_ in rights)
    def change(ddl):
        return ddl.replace("quyen INTEGER NOT NULL,", f"""ma_quyen TEXT NOT NULL,
            quyen INTEGER GENERATED ALWAYS AS (CASE ma_quyen {cases} END) VIRTUAL NOT NULL,""").replace(
                "FOREIGN KEY (quyen) REFERENCES QUYEN(id),", "")
    _rebuild(db, "CAP_QUYEN", change, """SELECT c.id,c.taiKhoan,q.ma,c.lop,c.vai_tro,c.pham_vi,c.tu_luc,
             c.den_luc,c.nguoi_cap,c.luc_thu_hoi FROM CAP_QUYEN c JOIN QUYEN q ON q.id=c.quyen""")
    db.execute("DROP TABLE QUYEN")
    values = ",".join("(" + ",".join(map(str, row)) + ")" for row in rights)
    db.execute("CREATE VIEW QUYEN(id,ma,he_thong_con,thao_tac) AS VALUES " + values)


def _credits(db):
    db.execute("DROP TRIGGER giu_PHIEU_THU_UPDATE")
    db.execute("DROP TRIGGER phien_phieu_thu")
    db.execute("ALTER TABLE PHIEU_THU ADD COLUMN du_ban_dau INTEGER NOT NULL DEFAULT 0 CHECK(du_ban_dau>=0)")
    db.execute("ALTER TABLE PHIEU_THU ADD COLUMN ma_du_cu INTEGER")
    db.execute("ALTER TABLE PHIEU_THU ADD COLUMN phien_du_cu INTEGER")
    db.execute("ALTER TABLE PHIEU_THU ADD COLUMN cap_nhat_du_cu TEXT")
    db.execute("""UPDATE PHIEU_THU AS p SET du_ban_dau=s.so_tien,ma_du_cu=s.id,
                  phien_du_cu=s.phien_ghi,cap_nhat_du_cu=s.luc_cap_nhat FROM SO_DU_CO s WHERE p.id=s.phieuNguon""")
    def change(ddl):
        return ddl.replace("soDu INTEGER NOT NULL,", """phieuNguon INTEGER NOT NULL REFERENCES PHIEU_THU(id),
                 soDu INTEGER GENERATED ALWAYS AS (phieuNguon) VIRTUAL,""").replace(
                    "FOREIGN KEY (soDu) REFERENCES SO_DU_CO(id),", "")
    _rebuild(db, "SU_DUNG_SO_DU_CO", change, """SELECT u.id,u.phien_ghi,u.luc_cap_nhat,s.phieuNguon,
        u.khoanDich,u.chungTu,u.loai,u.so_tien,u.luc_hach_toan FROM SU_DUNG_SO_DU_CO u JOIN SO_DU_CO s ON s.id=u.soDu""")
    db.execute("DROP TABLE SO_DU_CO")
    db.execute("""CREATE VIEW SO_DU_CO AS SELECT id,coalesce(phien_du_cu,phien_ghi) AS phien_ghi,
                  coalesce(cap_nhat_du_cu,luc_cap_nhat) AS luc_cap_nhat,id AS phieuNguon,
                  du_ban_dau AS so_tien FROM PHIEU_THU WHERE du_ban_dau>0""")
    db.execute("""CREATE TRIGGER giu_PHIEU_THU_UPDATE BEFORE UPDATE ON PHIEU_THU
        WHEN OLD.trang_thai='Đã phát hành' AND (OLD.du_ban_dau>0 OR NEW.du_ban_dau<=0 OR
          NEW.du_ban_dau IS NOT (SELECT du_con_lai FROM PHIEU_HIEU_LUC WHERE id=OLD.id) OR
          NEW.ma_du_cu IS NOT OLD.ma_du_cu OR NEW.phien_du_cu IS NOT OLD.phien_du_cu OR
          NEW.cap_nhat_du_cu IS NOT OLD.cap_nhat_du_cu OR
          NEW.id<>OLD.id OR NEW.tre<>OLD.tre OR NEW.so_bien_lai<>OLD.so_bien_lai OR NEW.ngay_thu<>OLD.ngay_thu
          OR NEW.so_tien<>OLD.so_tien OR NEW.phuong_thuc<>OLD.phuong_thuc OR NEW.nguoi_thu<>OLD.nguoi_thu
          OR NEW.trang_thai<>OLD.trang_thai OR NEW.phien_ghi<>OLD.phien_ghi OR NEW.luc_cap_nhat<>OLD.luc_cap_nhat)
        BEGIN SELECT RAISE(ABORT,'Giữ nguyên lịch sử đã ghi'); END""")
    db.execute("""CREATE TRIGGER phien_phieu_thu AFTER UPDATE ON PHIEU_THU
        WHEN OLD.trang_thai='Nháp' AND NEW.trang_thai='Nháp' AND NEW.phien_ghi=OLD.phien_ghi
        BEGIN UPDATE PHIEU_THU SET phien_ghi=OLD.phien_ghi+1,luc_cap_nhat=datetime('now') WHERE id=NEW.id; END""")
    db.execute("""CREATE TRIGGER kiem_tra_so_du BEFORE INSERT ON PHIEU_THU WHEN NEW.du_ban_dau<>0
        BEGIN SELECT RAISE(ABORT,'Chưa phân bổ phiếu'); END""")
    db.execute("""CREATE TRIGGER nguon_du BEFORE INSERT ON SU_DUNG_SO_DU_CO
        WHEN NOT EXISTS(SELECT 1 FROM SO_DU_CO WHERE id=NEW.phieuNguon)
        BEGIN SELECT RAISE(ABORT,'Phiếu không có dư'); END""")


def _meals(db):
    trigger = db.execute("SELECT sql FROM sqlite_schema WHERE name='phien_chot_suat'").fetchone()[0]
    db.execute("DROP TRIGGER phien_chot_suat")
    for column in ("ma_giao_nhan INTEGER", "phien_giao INTEGER", "cap_nhat_giao TEXT",
                   "can_giao INTEGER CHECK(can_giao>=0)", "thuc_giao INTEGER CHECK(thuc_giao>=0)",
                   "thuc_nhan INTEGER CHECK(thuc_nhan>=0)", "ly_do_lech TEXT", "luc_giao TEXT",
                   "ben_giao INTEGER REFERENCES TAI_KHOAN(id)", "ben_nhan INTEGER REFERENCES TAI_KHOAN(id)"):
        db.execute("ALTER TABLE CHOT_SUAT ADD COLUMN " + column)
    db.execute("""UPDATE CHOT_SUAT AS c SET thuc_giao=g.thuc_giao,ben_giao=g.ben_giao,luc_giao=g.luc_giao
                  FROM GIAO_SUAT_CHO_NHAN g WHERE c.id=g.bangChot""")
    db.execute("""UPDATE CHOT_SUAT AS c SET ma_giao_nhan=g.id,phien_giao=g.phien_ghi,cap_nhat_giao=g.luc_cap_nhat,
        can_giao=g.can_giao,thuc_giao=g.thuc_giao,thuc_nhan=g.thuc_nhan,ly_do_lech=g.ly_do_lech,
        ben_giao=g.ben_giao,ben_nhan=g.ben_nhan FROM PHIEU_GIAO_NHAN_SUAT g WHERE c.id=g.bangChot""")
    db.execute("CREATE UNIQUE INDEX uq_giao_nhan ON CHOT_SUAT(ma_giao_nhan)")
    db.execute("DROP TABLE GIAO_SUAT_CHO_NHAN")
    db.execute("DROP TABLE PHIEU_GIAO_NHAN_SUAT")
    db.execute("""CREATE VIEW GIAO_SUAT_CHO_NHAN AS SELECT id AS bangChot,thuc_giao,ben_giao,luc_giao
        FROM CHOT_SUAT WHERE thuc_giao IS NOT NULL AND thuc_nhan IS NULL""")
    db.execute("""CREATE VIEW PHIEU_GIAO_NHAN_SUAT AS SELECT ma_giao_nhan AS id,phien_giao AS phien_ghi,
        cap_nhat_giao AS luc_cap_nhat,id AS bangChot,can_giao,thuc_giao,thuc_nhan,ly_do_lech,ben_giao,ben_nhan,
        CASE WHEN can_giao=thuc_giao AND thuc_giao=thuc_nhan THEN 'Khớp' ELSE 'Chênh lệch' END AS trang_thai
        FROM CHOT_SUAT WHERE thuc_nhan IS NOT NULL""")
    db.execute(trigger)
    db.execute("""CREATE TRIGGER giu_giao_nhan BEFORE UPDATE OF ma_giao_nhan,phien_giao,cap_nhat_giao,
        can_giao,thuc_giao,thuc_nhan,ly_do_lech,ben_giao,ben_nhan,luc_giao ON CHOT_SUAT
        WHEN OLD.ma_giao_nhan IS NOT NULL OR
          (NEW.thuc_giao IS NOT NULL AND NEW.ben_giao IS NULL) OR
          (NEW.thuc_nhan IS NOT NULL AND (NEW.thuc_giao IS NULL OR NEW.thuc_nhan>NEW.thuc_giao
           OR NEW.ben_nhan IS NULL OR NEW.ma_giao_nhan IS NULL OR NEW.can_giao IS NULL))
        BEGIN SELECT RAISE(ABORT,'Giao nhận suất không hợp lệ'); END""")


def _reviews(db):
    if db.execute("SELECT phien FROM PHAN_HOI_DUYET GROUP BY phien HAVING count(*)>1").fetchone():
        raise ValueError("Phiên có nhiều quyết định. Cần đối chiếu lịch sử trước khi chuyển.")
    for column in ("ma_phan_hoi INTEGER", "nguoiDuyet INTEGER REFERENCES TAI_KHOAN(id)",
                   "quyet_dinh TEXT", "noi_dung TEXT", "luc_ghi TEXT"):
        db.execute("ALTER TABLE PHIEN_BAN_BAO_CAO ADD COLUMN " + column)
    db.execute("""UPDATE PHIEN_BAN_BAO_CAO AS p SET ma_phan_hoi=d.id, nguoiDuyet=d.nguoiDuyet,
        quyet_dinh=d.quyet_dinh, noi_dung=d.noi_dung, luc_ghi=d.luc_ghi FROM PHAN_HOI_DUYET d WHERE p.id=d.phien""")
    db.execute("CREATE UNIQUE INDEX uq_phan_hoi ON PHIEN_BAN_BAO_CAO(ma_phan_hoi)")
    db.execute("DROP TABLE PHAN_HOI_DUYET")
    db.execute("""CREATE VIEW PHAN_HOI_DUYET AS SELECT ma_phan_hoi AS id,id AS phien,nguoiDuyet,
        quyet_dinh,noi_dung,luc_ghi FROM PHIEN_BAN_BAO_CAO WHERE ma_phan_hoi IS NOT NULL""")
    db.execute("""CREATE TRIGGER giu_quyet_dinh BEFORE UPDATE OF ma_phan_hoi,nguoiDuyet,quyet_dinh,noi_dung,luc_ghi
        ON PHIEN_BAN_BAO_CAO WHEN OLD.ma_phan_hoi IS NOT NULL
        BEGIN SELECT RAISE(ABORT,'Phiên đã có quyết định'); END""")


def merge_schema(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version == 2:
        return
    if version != 0 or db.in_transaction:
        raise ValueError("Cần lược đồ gốc và kết nối chưa mở giao dịch.")
    previous = db.execute("PRAGMA legacy_alter_table").fetchone()[0]
    db.execute("PRAGMA legacy_alter_table=ON")
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Dữ liệu nguồn có khóa ngoại không hợp lệ.")
            if db.execute("""SELECT 1 FROM PHIEU_GIAO_NHAN_SUAT WHERE trang_thai<>
                    CASE WHEN can_giao=thuc_giao AND thuc_giao=thuc_nhan THEN 'Khớp' ELSE 'Chênh lệch' END""").fetchone():
                raise ValueError("Cần đối chiếu số lượng và trạng thái giao nhận trước khi chuyển.")
            _permissions(db)
            _credits(db)
            _meals(db)
            _reviews(db)
            if db.execute("PRAGMA foreign_key_check").fetchone() or db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise sqlite3.IntegrityError("Không thể kiểm chứng dữ liệu sau khi gộp.")
            db.execute("PRAGMA user_version=2")
    finally:
        db.execute(f"PRAGMA legacy_alter_table={previous}")
