"""Chuyển đổi lược đồ và vòng đời CSDL tách biệt với demo."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from database.copy_verified import copy_verified
from src.app import Application
from src.infrastructure.merged_schema import merge_schema
from src.infrastructure.schema import initialize_live
from src.shared.config import load_settings
from src.shared.errors import InfrastructureError, PermissionDenied
from tests.support import ROOT, make_settings


class Operations(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "school.db"

    def legacy(self):
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        for name in ("schema_sqlite.sql", "seed_demo.sql"):
            db.executescript((ROOT / "database" / name).read_text(encoding="utf-8"))
        return db

    def test_migration_preserves_links_and_totals(self):
        source = self.legacy()
        # Khóa dư có và khóa phiếu nguồn không nhất thiết giống nhau.
        guards = source.execute("SELECT sql FROM sqlite_schema WHERE name IN "
                                "('giu_SO_DU_CO_UPDATE','giu_SU_DUNG_SO_DU_CO_UPDATE')").fetchall()
        source.execute("DROP TRIGGER giu_SO_DU_CO_UPDATE")
        source.execute("DROP TRIGGER giu_SU_DUNG_SO_DU_CO_UPDATE")
        source.execute("PRAGMA defer_foreign_keys=ON")
        source.execute("UPDATE SO_DU_CO SET id=id+100")
        source.execute("UPDATE SU_DUNG_SO_DU_CO SET soDu=soDu+100")
        for guard, in guards:
            source.execute(guard)
        source.commit()
        queries = [
            "SELECT c.id,c.taiKhoan,q.ma,c.lop,c.tu_luc,c.den_luc FROM CAP_QUYEN c JOIN QUYEN q ON q.id=c.quyen",
            "SELECT * FROM PHIEU_HIEU_LUC", "SELECT * FROM KHOAN_HIEU_LUC",
            "SELECT * FROM PHIEU_GIAO_NHAN_SUAT", "SELECT * FROM PHAN_HOI_DUYET",
            "SELECT u.id,s.phieuNguon,u.so_tien FROM SU_DUNG_SO_DU_CO u JOIN SO_DU_CO s ON s.id=u.soDu"]
        output = self.path.with_name("new.db")
        copy_verified(self.path, output, merge=True)
        with closing(sqlite3.connect(output)) as target:
            merge_schema(target)
            self.assertEqual(target.execute("SELECT count(*) FROM sqlite_schema WHERE type='table'").fetchone()[0], 60)
            for query in queries:
                self.assertEqual(sorted(source.execute(query)), sorted(target.execute(query)), query)
            self.assertEqual(source.execute("PRAGMA user_version").fetchone()[0], 0)
            self.assertFalse(target.execute("PRAGMA foreign_key_check").fetchall())
            with self.assertRaises(sqlite3.IntegrityError):
                target.execute("UPDATE PHIEU_THU SET so_tien=1 WHERE id=1")
            with self.assertRaises(sqlite3.IntegrityError):
                target.execute("UPDATE PHIEN_BAN_BAO_CAO SET quyet_dinh='Khác' WHERE id=1")

    def test_review_conflict_rolls_back_all_merges(self):
        db = self.legacy()
        db.execute("INSERT INTO PHAN_HOI_DUYET SELECT 99,phien,nguoiDuyet,quyet_dinh,noi_dung,luc_ghi "
                   "FROM PHAN_HOI_DUYET WHERE id=1")
        db.commit()
        with self.assertRaisesRegex(ValueError, "nhiều quyết định"):
            merge_schema(db)
        self.assertEqual(db.execute("SELECT count(*) FROM PHAN_HOI_DUYET WHERE phien=1").fetchone()[0], 2)
        self.assertEqual(db.execute("SELECT count(*) FROM sqlite_schema WHERE type='table'").fetchone()[0], 65)

    def test_live_first_run_and_demo_isolation(self):
        base = load_settings(ROOT / "config/production.json")
        settings = replace(base, database=replace(base.database, path=self.path))
        app = Application(settings)
        with self.assertRaises(InfrastructureError):
            app.prepare()
        staff = dict(ma="HT01", ho_ten="Kiểm thử", ngay_sinh="1980-01-01", loai_giay="CCCD",
                     so_giay="TEST", hop_dong="Chính thức", ngay_tiep_nhan="2020-01-01")
        password = "Local-Test-Only-2026"
        office = dict(staff, ma="VP01", so_giay="TEST2")
        initialize_live(settings.database, staff, office, "principal", app.hasher.hash(password), app.business_clock()[0])
        self.assertEqual(app.prepare(), "ready")
        with self.assertRaises(InfrastructureError):
            Application(make_settings(self.path)).prepare()
        with self.assertRaises(PermissionDenied):
            app.write_demo_logins()
        with self.assertRaises(PermissionDenied):
            app.request_password_reset("demo")
        token = app.login("principal", password)["token"]
        self.assertEqual(set(app.demo(token)["roles"]), {"bgh"})
        self.assertEqual(app.demo(token, {"date":"1999-01-01"})["businessDate"], app.business_clock()[0])
        self.assertEqual(app.screen_data("03", "bgh", {}, token)["actor"], "bgh")
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM TAI_KHOAN").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM TRE").fetchone()[0], 0)
        app.run_action("01", "account", "bgh", {}, dict(nhanSu=2, ten_dang_nhap="office",
                       password=password + "2", vai_tro_co_ban="vp"), token)
        vp = app.login("office", password + "2")["token"]
        self.assertEqual(app.screen_data("06", "vp", {}, vp)["actor"], "vp")

    def structure(self):
        with closing(sqlite3.connect(self.path)) as db:
            objects = {name: sql for name, sql in db.execute(
                "SELECT name,sql FROM sqlite_schema WHERE type IN ('index','trigger','view') AND sql IS NOT NULL")}
            tables = [name for name, in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")]
            return objects, {table: {row[1] for row in db.execute(f"PRAGMA table_xinfo({table})")} for table in tables}

    def strip(self):
        """Đưa CSDL phiên bản 2 về cấu trúc phát hành trước: thiếu bảng, thiếu cột, view và trigger cũ."""
        with closing(sqlite3.connect(self.path)) as db, db:
            for table in ("TEP_BAO_CAO", "GHI_CHU_DONG_BAO_CAO", "CAP_HE_THONG_CON", "LICH_SU_NHAC_NO"):
                db.execute(f"DROP TABLE {table}")
            db.execute("ALTER TABLE BANG_PHAI_THU DROP COLUMN y_kien")
            db.execute("DROP VIEW PHIEU_HIEU_LUC")
            db.execute("CREATE VIEW PHIEU_HIEU_LUC AS SELECT id FROM PHIEU_THU")
            db.execute("DROP TRIGGER kiem_tra_phan_bo")
            db.execute("CREATE TRIGGER kiem_tra_phan_bo BEFORE INSERT ON PHAN_BO_THANH_TOAN BEGIN SELECT 1; END")

    def test_older_merged_demo_is_upgraded_in_place(self):
        app = Application(make_settings(self.path))
        self.assertEqual(app.prepare(), "created")
        expected = self.structure()
        self.strip()
        self.assertNotEqual(self.structure(), expected)
        for _ in range(2):
            self.assertEqual(app.prepare(), "upgraded")
            self.assertEqual(self.structure(), expected)

    def test_older_live_database_is_upgraded_and_keeps_its_rows(self):
        base = load_settings(ROOT / "config/production.json")
        app = Application(replace(base, database=replace(base.database, path=self.path)))
        staff = dict(ma="HT01", ho_ten="Kiểm thử", ngay_sinh="1980-01-01", loai_giay="CCCD",
                     so_giay="TEST", hop_dong="Chính thức", ngay_tiep_nhan="2020-01-01")
        initialize_live(app.settings.database, staff, dict(staff, ma="VP01", so_giay="TEST2"), "principal",
                        app.hasher.hash("Local-Test-Only-2026"), app.business_clock()[0])
        expected = self.structure()
        self.strip()
        for _ in range(2):
            self.assertEqual(app.prepare(), "ready")
            self.assertEqual(self.structure(), expected)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM NHAN_SU").fetchone()[0], 2)
            self.assertEqual(db.execute("SELECT count(*) FROM TRE").fetchone()[0], 0)
            self.assertFalse(db.execute("PRAGMA foreign_key_check").fetchall())

    def test_intake_query_count_does_not_grow_per_child(self):
        app = Application(make_settings(self.path))
        app.prepare()
        connect = app.database.connect
        statements = []

        def instrumented():
            db = connect()
            db.set_trace_callback(statements.append)
            return db

        def measure():
            statements.clear()
            start = perf_counter()
            with patch.object(app.database, "connect", instrumented):
                result = app.screen_data("04", "vp", {})
            elapsed = (perf_counter() - start) * 1000
            children = next(p["rows"] for p in result["panels"] if p["key"] == "children")
            print(f"MH-04: {len(children)} children, {len(statements)} SQL, {elapsed:.1f} ms")
            return len(statements), children

        baseline, before = measure()
        with closing(connect()) as db, db:
            for i in range(120):
                child = db.execute("INSERT INTO TRE(ma,ho_ten,ngay_sinh) VALUES(?,?,'2022-01-01')",
                                   (f"PERF{i}", f"Test {i}")).lastrowid
                db.execute("""INSERT INTO DOT_TIEP_NHAN(tre,ma,kenh,ngay_dang_ky,doi_chieu,ngay_du_kien)
                              VALUES(?,?,'Trực tiếp','2026-10-01','Chưa','2026-10-12')""", (child, f"IN{i}"))
        count, after = measure()
        self.assertEqual(len(after), len(before) + 120)
        self.assertEqual(sum(bool(row["con_thieu"]) for row in after if row["ma"].startswith("PERF")), 120)
        self.assertEqual(count, baseline)
