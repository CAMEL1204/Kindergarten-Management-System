"""TV1 - Bản bàn giao sáng theo mốc (tạo bù khi máy chủ mở lại sau mốc) và lời nhắc chốt ở MH-09, MH-11.

Lớp A ngày 14/10/2026: T01, T02, GVCN An (gv). Ngày 15/10: GVCN Hà (gv2). Mốc bàn giao 08:30, khóa ngày 09:00.
"""
from src.shared.errors import BusinessRuleViolation
from tests.support import AppTestCase


class HandoverSnapshot(AppTestCase):
    def handover(self, day):
        return self.panel("09", "gv", "days", day, time="16:00")[0]

    def ban_giao(self, child, day):
        return self.scalar("SELECT ban_giao FROM CHUYEN_CAN_NGAY WHERE tre=? AND ngay_hoc=?", child, day)

    def test_on_time_snapshot_uses_data_at_cutoff_and_runs_once(self):
        day = "2026-10-14"
        self.act("08", "trip", "gv", day, hour="08:20", tre=1, loai="Đón", gio="08:10")
        self.act("08", "absence", "gv", day, hour="08:25", tre=2, tu_ngay=day, den_ngay=day, ly_do="Sốt",
                 kenh="Zalo", nguoi_bao="Mẹ")
        self.assertEqual(self.app.capture_handover(day, "08:29"), [])  # chưa tới mốc
        created = self.app.capture_handover(day, "08:30")
        self.assertEqual(created, [{"lop": 1, "ngay": day, "luc_tao": day + " 08:30", "tao_bu": False}])
        self.assertEqual((self.ban_giao(1, day), self.ban_giao(2, day)), ("Có mặt", "Báo nghỉ"))
        self.assertEqual(self.app.capture_handover(day, "08:31"), [])  # chỉ một lần mỗi ngày lớp
        row = self.handover(day)
        self.assertEqual((row["ban_giao_ghi_nhan"], row["luc_tao_ban_giao"]), ("Đúng mốc", day + " 08:30"))

    def test_restart_after_cutoff_backfills_once_from_data_known_at_cutoff(self):
        day = "2026-10-15"
        self.act("08", "trip", "gv2", day, hour="08:20", tre=1, loai="Đón", gio="08:15")
        # Máy chủ tắt qua 08:30; lượt đón của T02 ghi lúc 08:45 không được vào bản bàn giao.
        self.act("08", "absence", "gv2", day, hour="08:45", tre=2, tu_ngay=day, den_ngay=day, ly_do="Ốm",
                 kenh="Điện thoại", nguoi_bao="Bố")
        created = self.app.capture_handover(day, "10:00")
        self.assertEqual(created[0]["tao_bu"], True)
        self.assertEqual((self.ban_giao(1, day), self.ban_giao(2, day)), ("Có mặt", "Chưa ghi nhận"))
        self.assertEqual(self.scalar("SELECT tao_bu FROM NGAY_LOP WHERE lop=1 AND ngay_hoc=?", day), 1)
        notices = [n["text"] for n in self.app.screen_data("09", "gv2", {"date": day, "time": "10:00"})["notices"]]
        self.assertTrue(any("tạo bù lúc 10:00" in text for text in notices))

    def test_late_trip_triggers_snapshot_before_it_is_recorded(self):
        day = "2026-10-15"
        self.act("08", "trip", "gv2", day, hour="09:30", tre=2, loai="Đón", gio="08:20")
        self.assertEqual(self.ban_giao(2, day), "Chưa ghi nhận")
        self.assertEqual(self.scalar("SELECT ket_qua FROM CHUYEN_CAN_NGAY WHERE tre=2 AND ngay_hoc=?", day),
                         "Có mặt")  # giáo viên xác nhận có mặt, bản bàn giao giữ dữ liệu tại mốc
        self.assertEqual(self.scalar("SELECT count(*) FROM DE_NGHI_DIEU_CHINH WHERE trang_thai='Chờ duyệt'"), 0)
        self.assertEqual(self.scalar("SELECT tao_bu FROM NGAY_LOP WHERE lop=1 AND ngay_hoc=?", day), 1)

    def test_cancelled_after_cutoff_still_counts_at_cutoff(self):
        day = "2026-10-14"
        trip = self.act("08", "trip", "gv", day, hour="08:20", tre=1, loai="Đón", gio="08:10")["id"]
        self.act("08", "cancel", "gv", day, hour="08:40", id=trip, ly_do="Ghi nhầm trẻ")
        self.assertEqual(self.ban_giao(1, day), "Có mặt")

    def test_seed_days_are_not_recaptured(self):
        self.assertEqual(self.app.capture_handover("2026-10-12", "16:15"), [])


class Reminders(AppTestCase):
    def notices(self, screen, role, day, hour):
        return self.app.screen_data(screen, role, {"date": day, "time": hour})["notices"]

    def test_attendance_roster_is_scoped_and_does_not_mark_absences(self):
        def daily(role, day):
            result = self.app.screen_data("09", role, {"date": day, "time": "08:00"})
            return next(panel for panel in result["panels"] if panel["key"] == "attendance")

        before = self.scalar("SELECT count(*) FROM CHUYEN_CAN_NGAY")
        teacher = daily("gv", "2026-10-14")
        self.assertEqual({r["lop"] for r in teacher["roster"]}, {"A"})
        self.assertEqual(teacher["schedule"][0]["khoa_ngay"], "09:00")
        self.assertNotIn("roster", daily("cc", "2026-10-14"))
        self.assertEqual(self.scalar("SELECT count(*) FROM CHUYEN_CAN_NGAY"), before)

    def test_lock_reminder_has_one_tap_action_for_teacher_only(self):
        day = "2026-10-14"
        before = self.notices("09", "gv", day, "08:50")
        self.assertIn("khóa ngày lúc 09:00", before[0]["text"])
        due = [n for n in self.notices("09", "gv", day, "09:00") if n.get("action")]
        self.assertEqual(due[0]["action"], {"key": "lock", "label": "Chốt điểm danh Lớp A", "data": {"lop": 1}})
        self.assertFalse(any(n.get("action") for n in self.notices("09", "cc", day, "09:00")))
        self.act("09", "lock", "gv", day, hour="09:00", **due[0]["action"]["data"])
        after = [n["text"] for n in self.notices("09", "gv", day, "09:05")]
        self.assertTrue(any("đã chốt điểm danh lúc 09:00" in text for text in after))
        with self.assertRaises(BusinessRuleViolation):
            self.act("09", "lock", "gv", day, hour="09:05", lop=1)

    def test_meal_reminders_and_single_close(self):
        day = "2026-10-12"
        kitchen = [n["text"] for n in self.notices("11", "bep", day, "16:15")]
        self.assertFalse(any("cần giao" in text for text in kitchen))  # Đã có phiếu nhận.
        self.assertFalse(any(n.get("action") for n in self.notices("11", "gv", day, "16:15")))
        with self.assertRaises(BusinessRuleViolation) as error:
            self.act("11", "meal_count", "gv", day, lop=1, bua=1)
        self.assertIn("đề nghị điều chỉnh", str(error.exception))

    def test_meal_cutoff_boundary(self):
        self.act("10", "menu", "bep", "2026-10-14", tuan="2026-10-19")
        menu = self.scalar("SELECT max(id) FROM THUC_DON")
        self.act("10", "meal", "bep", "2026-10-14", thucDon=menu, ngay="2026-10-19", bua="Trưa", mon="Cơm cá")
        self.act("10", "menu_submit", "bep", "2026-10-14", id=menu)
        self.act("10", "menu_decide", "bgh", "2026-10-14", id=menu, quyet_dinh="Đã duyệt")
        day = "2026-10-19"
        before = self.notices("11", "gv2", day, "09:14")
        self.assertIn("chốt suất lúc 09:15", before[0]["text"])
        due = [n for n in self.notices("11", "gv2", day, "09:15") if n.get("action")]
        self.assertEqual(due[0]["action"]["key"], "meal_count")
        waiting = [n["text"] for n in self.notices("11", "bep", day, "09:15")]
        self.assertTrue(any("chờ lớp chốt" in text for text in waiting))
        result = self.act("11", "meal_count", "gv2", day, hour="09:15", **due[0]["action"]["data"])
        # Bản bàn giao sáng được ghi bù trước khi đếm theo nguồn "Bản bàn giao".
        self.assertEqual(self.scalar("SELECT tao_bu FROM NGAY_LOP WHERE lop=1 AND ngay_hoc=?", day), 1)
        self.assertEqual(self.scalar("SELECT so_ban_dau FROM CHOT_SUAT WHERE id=?", result["id"]), 0)
        def reminders():
            return [n["text"] for n in self.notices("11", "bep", day, "10:00") if "Lớp A ·" in n["text"]]

        self.assertIn("cần giao 0 suất", reminders()[0])
        self.act("11", "meal_send", "bep", day, hour="09:30", bangChot=result["id"], thuc_giao=0)
        self.assertIn("đã giao 0 suất, chờ lớp xác nhận", reminders()[0])
        self.act("11", "meal_receive", "gv2", day, hour="09:45", bangChot=result["id"], thuc_nhan=0)
        self.assertEqual(reminders(), [])
