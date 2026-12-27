"""Số câu SQL khi dựng màn hình không được tăng theo số trẻ của lớp (NFR về hiệu năng, tiêu chí 2.3)."""
import sqlite3
from contextlib import closing
from unittest.mock import patch

from src.shared.errors import PermissionDenied
from src.shared.security import GRANTED_ROLES, SCREENS
from tests.support import AppTestCase

DAY, GROUP, ADDED = "2026-10-12", 1, 100


class ScreenQueryCount(AppTestCase):
    def count(self, call):
        """Chạy call và trả (kết quả, số câu SQL đã gửi tới SQLite)."""
        connect, statements = self.app.database.connect, []

        def instrumented():
            db = connect()
            db.set_trace_callback(statements.append)
            return db

        with patch.object(self.app.database, "connect", instrumented):
            result = call()
        return result, len(statements)

    def open(self, screen, role, **context):
        return self.count(lambda: self.app.screen_data(screen, role, {"date": DAY, "time": "16:15", **context}))

    def fill_class(self, numbers):
        """Thêm trẻ có đủ dòng ở mọi bảng mà MH-04 đến MH-13 đọc theo trẻ."""
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("UPDATE HIEU_LUC_LOP SET chi_tieu=300 WHERE lop=?", (GROUP,))
            day_id = db.execute("SELECT id FROM NGAY_LOP WHERE lop=? AND ngay_hoc=?", (GROUP, DAY)).fetchone()[0]
            meal = db.execute("SELECT id FROM BUA_AN WHERE ngay=? AND bua='Trưa'", (DAY,)).fetchone()[0]

            def add(table, **values):
                return db.execute(f"INSERT INTO {table} ({','.join(values)}) VALUES ({','.join('?' * len(values))})",
                                  tuple(values.values())).lastrowid

            for i in numbers:
                child = add("TRE", ma=f"SQL{i:03}", ho_ten=f"Trẻ thêm {i}", ngay_sinh="2022-01-01")
                person = add("NGUOI_LIEN_HE", ho_ten=f"Mẹ {i}", quan_he="Mẹ", sdt=f"09111{i:05}", dinh_danh=f"SQL{i}")
                guardian = add("GIAM_HO", tre=child, nguoi=person, quan_he="Mẹ", chinh=1, tu_ngay="2026-09-01")
                add("GIAY_UY_QUYEN", giamHo=guardian, nguoiNhan=2, so_giay=f"SQL-UQ{i}", tu_ngay="2026-09-01",
                    den_ngay="2026-12-01", can_cu="Giấy ký")
                add("LUU_Y", tre=child, noi_dung="Dị ứng", can_cu="Phiếu", tu_ngay="2026-09-01",
                    trang_thai="Đã xác nhận")
                placement = add("LICH_SU_XEP_LOP", tre=child, lop=GROUP, loai="Xếp mới", dien_di_hoc=1,
                                tu_ngay="2026-09-01", luc_ghi="2026-09-01", ly_do="Đầu năm", quyet_dinh="Đã duyệt")
                trip = add("LUOT_GIAO_NHAN", xepLop=placement, nguoi=person, giamHo=guardian, nguoiGhi=1, loai="Đón",
                           luc_thuc_te=DAY + " 07:50", luc_ghi=DAY + " 07:50", trang_thai="Hợp lệ")
                record = add("CHUYEN_CAN_NGAY", ngayLop=day_id, xepLop=placement, luotDon=trip, tre=child, ngay_hoc=DAY,
                             ket_qua="Có mặt", co_mat_moc_sang=1, ban_giao="Có mặt")
                add("DE_NGHI_DIEU_CHINH", chuyenCan=record, truoc="Có mặt", sau="Vắng không phép", ly_do="Đối chiếu",
                    chung_cu="Sổ trực", nguoi_de_nghi=1, luc_de_nghi=DAY + " 10:00", trang_thai="Chờ duyệt")
                add("YEU_CAU_NHAN_HO", luotDon=trip, nguoiLap=1, ho_ten=f"Cậu {i}", quan_he="Cậu", sdt="0900", cccd="DEMO")
                add("PHAN_HOI_BUA_AN", tre=child, bua=meal, noi_dung="Ăn hết suất", nguoi_ghi=1, luc_ghi=DAY + " 11:00")
                bill = add("BANG_PHAI_THU", ky=1, tre=child)
                add("KHOAN_PHAI_THU", bang=bill, kyGoc=1, bieuPhi=1, loai="Học phí", so_luong=1, don_gia=3700000,
                    so_tien=3700000)

    def test_no_screen_query_grows_per_child(self):
        cases = [(screen, role) for screen, (_, roles) in SCREENS.items() for role in roles.split()]
        self.fill_class([ADDED])  # Mốc so sánh đã có đủ loại dòng, để chỉ còn số trẻ khác nhau.
        before = {case: self.open(*case) for case in cases}
        self.fill_class(range(ADDED))
        for screen, role in cases:
            old, baseline = before[screen, role]
            new, count = self.open(screen, role)
            with self.subTest(screen=screen, role=role):
                self.assertEqual(count, baseline)
        # Phép đo chỉ có nghĩa khi trẻ mới thực sự hiện trên màn hình.
        for screen, role, key in (("08", "gv", "roster"), ("08", "truc", "roster"), ("09", "gv", "attendance"),
                                  ("09", "cc", "adjustments"), ("10", "gv", "children"), ("12", "kt", "bill")):
            size = {name: len(next(p["rows"] for p in data["panels"] if p["key"] == key))
                    for name, data in (("old", before[screen, role][0]), ("new", self.open(screen, role)[0]))}
            with self.subTest(screen=screen, role=role, panel=key):
                self.assertEqual(size["new"], size["old"] + ADDED)

    def test_inbox_query_count_does_not_grow_per_child(self):
        def inbox(role):
            return self.count(lambda: self.app.inbox(role, {"date": DAY, "time": "16:15"}))

        roles = ("bgh", "deputy", *GRANTED_ROLES)
        self.fill_class([ADDED])
        before = {role: inbox(role)[1] for role in roles}
        self.fill_class(range(ADDED))
        for role in roles:
            data, count = inbox(role)
            with self.subTest(role=role):
                self.assertEqual(count, before[role])
        self.assertEqual({item["tab"]: item["count"] for item in inbox("cc")[0]["items"]}, {"adjustments": ADDED + 1})

    def test_revoked_grant_and_changed_schedule_apply_on_next_open(self):
        """Kết quả kiểm quyền chỉ nhớ trong một lần dựng, không mang sang yêu cầu sau."""
        roster = lambda role, hour="16:15": self.panel("08", role, "roster", time=hour)
        self.assertEqual(len(roster("truc")), 2)
        self.assertEqual(len(roster("gv")), 2)
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute("UPDATE CAP_QUYEN SET luc_thu_hoi=? WHERE id=3", (DAY + " 16:00",))
            db.execute("UPDATE PHAN_CONG SET bat_dau='16:10' WHERE id=1")
        with self.assertRaises(PermissionDenied) as denied:
            roster("truc")
        self.assertIn("hết hiệu lực", str(denied.exception))
        self.assertEqual(roster("gv", "16:09"), [])
        self.assertEqual(len(roster("gv", "16:10")), 2)