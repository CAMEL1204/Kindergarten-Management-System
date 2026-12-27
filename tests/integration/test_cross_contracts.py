"""Hợp đồng đọc giữa hai phân hệ: kết quả ở biên và việc nâng cấp view công bố trên CSDL cũ (tiêu chí 4.5)."""
import sqlite3
from contextlib import closing

from src.app import AppScope
from src.infrastructure.schema import PUBLISHED_VIEWS, prepare_database
from tests.support import AppTestCase

DAY = "2026-10-12"


class ContractAnswers(AppTestCase):
    def ask(self, contract, method, *args):
        """Gọi hợp đồng qua đúng đối tượng mà AppScope tiêm cho bên dùng."""
        with self.app.database.transaction(write=False) as sql:
            target = AppScope(self.app, sql)
            for name in contract.split("."):
                target = getattr(target, name)
            return getattr(target, method)(*args)

    def execute(self, statement, *params):
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            return db.execute(statement, params).lastrowid

    # ---- TV2 trả lời TV1 ----
    def test_prepaid_periods_uses_half_open_ranges(self):
        """FeeUsageQuery: kỳ 03/2027 là [01/03, 01/04); chạm đúng đầu mút thì không tính."""
        period = self.execute("""INSERT INTO KY_THU(ma,tu_ngay,den_ngay,han_nop)
                                 VALUES('2027-03','2027-03-01','2027-04-01','2027-03-10')""")
        bill = self.execute("INSERT INTO BANG_PHAI_THU(ky,tre) VALUES(?,1)", period)
        count = lambda start, end: self.ask("catalog.fees", "prepaid_periods", start, end)
        self.assertEqual(count("2027-03-01", "2027-04-01"), 0, "Bảng chưa có tạm thu tiền ăn")
        fee = self.scalar("SELECT id FROM DANH_MUC WHERE loai='Biểu phí' AND ma='TA'")
        for _ in range(2):  # Hai khoản trong cùng kỳ vẫn là một kỳ.
            self.execute("""INSERT INTO KHOAN_PHAI_THU(bang,kyGoc,bieuPhi,loai,so_luong,don_gia,so_tien)
                            VALUES(?,?,?,'Tạm thu tiền ăn',1,30000,30000)""", bill, period, fee)
        for start, end, expected in (("2027-03-31", None, 1), ("2027-04-01", None, 0), ("2027-02-28", "2027-03-01", 0),
                                     ("2027-02-28", "2027-03-02", 1), ("2027-03-31", "2027-04-01", 1)):
            with self.subTest(start=start, end=end):
                self.assertEqual(count(start, end), expected)

    def test_fee_in_use_from_a_given_period(self):
        used = self.scalar("SELECT k.bieuPhi FROM KHOAN_PHAI_THU k WHERE k.bieuPhi IS NOT NULL LIMIT 1")
        latest = self.scalar("SELECT max(y.tu_ngay) FROM KHOAN_PHAI_THU k JOIN KY_THU y ON y.id=k.kyGoc WHERE k.bieuPhi=?", used)
        self.assertTrue(self.ask("catalog.fees", "fee_in_use", used))
        self.assertTrue(self.ask("catalog.fees", "fee_in_use", used, latest))
        self.assertFalse(self.ask("catalog.fees", "fee_in_use", used, latest[:8] + "02"))
        self.assertFalse(self.ask("catalog.fees", "fee_in_use", 9999))

    def test_class_assigned_counts_drafts_only_without_a_date(self):
        group = self.execute("INSERT INTO LOP(ma,nam_hoc,nhom_tuoi) VALUES('HD','2026-2027','3-4 tuổi')")
        assigned = lambda *dates: self.ask("catalog.teaching", "class_assigned", group, *dates)
        self.assertFalse(assigned())
        teacher = self.scalar("SELECT nhanSu FROM TAI_KHOAN WHERE vai_tro_co_ban='gv'")
        plan = self.execute("""INSERT INTO PHUONG_AN_PHAN_CONG(ma,nam_hoc,ngay_hieu_luc,trang_thai,nguoi_lap)
                               VALUES('PA-HD','2026-2027','2026-11-01','Nháp',1)""")
        self.execute("""INSERT INTO PHAN_CONG(phuongAn,giaoVien,lop,vai_tro,ca,bat_dau,ket_thuc,tu_ngay,den_ngay)
                               VALUES(?,?,?,'Phụ trách','Ca HD','05:00','05:30','2026-11-02','2026-11-10')""",
                     plan, teacher, group)
        self.assertTrue(assigned())
        self.assertFalse(assigned("2026-11-05"), "Dòng nháp không giữ lớp")
        for status in ("Chờ duyệt", "Đã duyệt"):
            self.execute("""UPDATE PHUONG_AN_PHAN_CONG SET trang_thai=?,nguoi_quyet_dinh=2,
                            luc_quyet_dinh='2026-10-12 08:00' WHERE id=?""", status, plan)
            for start, end, expected in (("2026-11-09", None, True), ("2026-11-10", None, False),
                                         ("2026-10-01", "2026-11-02", False), ("2026-10-01", "2026-11-03", True)):
                with self.subTest(status=status, start=start, end=end):
                    self.assertEqual(assigned(start, end), expected)

    def test_staff_by_contact_returns_everyone_who_shares_it(self):
        self.execute("UPDATE NHAN_SU SET sdt='+84 912.345-678', email=' Chung@Truong.VN ' WHERE id=1")
        self.execute("UPDATE NHAN_SU SET sdt='0912345678' WHERE id=2")
        find = lambda contact: self.ask("accounts.staffing", "staff_by_contact", contact)
        self.assertEqual(find("0912345678"), [1, 2])
        self.assertEqual(find("chung@truong.vn"), [1])
        self.assertEqual(find("khong-co@truong.vn"), [])
        self.assertEqual(self.ask("accounts.accounts", "of_staff", []), [])

    def test_authorization_used_after_ignores_cancelled_trips(self):
        columns = "xepLop,nguoi,uyQuyen,nguoiGhi,loai,luc_thuc_te,luc_ghi,trang_thai"
        row = self.scalar("SELECT count(*) FROM LUOT_GIAO_NHAN WHERE uyQuyen IS NOT NULL AND trang_thai<>'Đã hủy'")
        used = lambda stamp, key: self.ask("children.trips", "authorization_used_after", key, stamp)
        if not row:  # Dữ liệu mẫu chưa có lượt trả bằng giấy ủy quyền thì mọi giấy đều chưa dùng.
            self.assertFalse(used("2000-01-01 00:00", 1), columns)
        else:
            key, stamp = [self.scalar(f"SELECT {field} FROM LUOT_GIAO_NHAN WHERE uyQuyen IS NOT NULL AND trang_thai<>'Đã hủy'")
                          for field in ("uyQuyen", "luc_thuc_te")]
            self.assertTrue(used(stamp, key))
            self.assertFalse(used(stamp + ":01", key))

    # ---- TV1 trả lời TV2 ----
    def test_closing_time_and_class_year(self):
        self.assertEqual(self.ask("handoff.attendance", "closing_time", 1, DAY), "17:30")
        self.assertIsNone(self.ask("handoff.attendance", "closing_time", 1, "2030-01-01"))
        year = self.scalar("SELECT nam_hoc FROM LOP WHERE id=1")
        self.assertEqual(self.ask("schedule.enrollment", "class_year", 1), year)

    def test_published_placements_hide_undecided_rows(self):
        self.execute("""INSERT INTO LICH_SU_XEP_LOP(tre,lop,loai,dien_di_hoc,tu_ngay,luc_ghi,ly_do,quyet_dinh)
                        VALUES(1,2,'Chuyển lớp',1,'2026-12-01','2026-10-12','Thử','Chờ duyệt')""")
        self.assertEqual(self.scalar("SELECT count(*) FROM XEM_XEP_LOP"),
                         self.scalar("SELECT count(*) FROM LICH_SU_XEP_LOP WHERE quyet_dinh='Đã duyệt'"))
        self.assertLess(self.scalar("SELECT count(*) FROM XEM_XEP_LOP"), self.scalar("SELECT count(*) FROM LICH_SU_XEP_LOP"))


class PublishedViewUpgrade(AppTestCase):
    def test_old_database_gets_missing_and_outdated_views(self):
        names = set().union(*PUBLISHED_VIEWS.values())
        read = lambda db: dict(db.execute("SELECT name,sql FROM sqlite_schema WHERE type='view' AND name LIKE 'XEM_%'"))
        with closing(sqlite3.connect(self.db_path)) as db, db:
            current = read(db)
            self.assertEqual(set(current), names)
            for name in names - {"XEM_TRE"}:
                db.execute(f"DROP VIEW {name}")
            db.execute("DROP VIEW XEM_TRE")
            db.execute("CREATE VIEW XEM_TRE AS SELECT id,ma FROM TRE")
        for _ in range(2):  # Nâng cấp lại lần nữa không đổi gì.
            self.assertEqual(prepare_database(self.app.settings.database), "upgraded")
            with closing(sqlite3.connect(self.db_path)) as db:
                self.assertEqual(read(db), current)
        self.assertTrue(self.panel("08", "gv", "roster", time="16:15"))
