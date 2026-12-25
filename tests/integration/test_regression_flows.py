"""Hồi quy: các luồng liên phân hệ đã chạy trên bản trước khi tái cấu trúc phải cho kết quả y hệt."""
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from tests.support import AppTestCase
from src.presentation.http_server import make_handler
from src.shared.errors import AppError, BusinessRuleViolation, PermissionDenied
from src.shared.security import SCREENS


class RegressionFlows(AppTestCase):
    def voucher(self, kind, amount, child=1, **links):
        return self.act("13", "voucher", "kt", tre=child, loai=kind, so_tien=amount, ly_do="Đối chiếu", **links)["id"]

    def decide(self, key, day="2026-10-12", decision="Đã duyệt", **extra):
        return self.act("13", "voucher_decide", "bgh", day, id=key, quyet_dinh=decision, **extra)

    def test_http_all_screens_and_role_denial(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.app, quiet=True)) as http:
            thread = threading.Thread(target=http.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{http.server_port}"
            try:
                with urlopen(base + "/api/health") as res:
                    self.assertEqual(json.load(res), {"ok": True, "foreign_keys": True})
                    self.assertEqual(res.headers["Cache-Control"], "no-store")
                for asset in ("navigation.js", "styles.css"):
                    url = base + "/shared/" + asset + "?v=account-card"
                    with urlopen(url) as res:
                        self.assertEqual(res.headers["Cache-Control"], "no-store")
                        modified = res.headers["Last-Modified"]
                        content = res.read()
                        self.assertIn(b"account-avatar", content)
                    request = Request(url, headers={"If-Modified-Since": modified})
                    with urlopen(request) as res:
                        self.assertEqual(res.status, 200)
                        self.assertEqual(res.read(), content)
                for screen, (_, roles) in SCREENS.items():
                    request = Request(base + "/api/screens/MH-" + screen, headers={"X-Demo-Role": roles.split()[0]})
                    with urlopen(request) as res:
                        self.assertTrue(json.load(res)["panels"])
                    with urlopen(base + "/mh-" + screen + "/index.html") as res:
                        self.assertEqual(res.headers["Cache-Control"], "no-store")
                        self.assertIn(b"shared/bootstrap.js", res.read())
                with self.assertRaises(HTTPError) as denied:
                    urlopen(Request(base + "/api/screens/13", headers={"X-Demo-Role": "gv"}))
                self.assertEqual(denied.exception.code, 403)
                denied.exception.close()
                post = Request(base + "/api/screens/13/actions/voucher", data=json.dumps({
                    "tre": 1, "loai": "Điều chỉnh khoản", "so_tien": 1000, "khoanGoc": 1,
                    "chieu_dieu_chinh": "Tăng", "ly_do": "Kiểm tra HTTP"}).encode(),
                    headers={"X-Demo-Role": "kt", "Content-Type": "application/json"})
                with urlopen(post) as res:
                    self.assertGreater(json.load(res)["id"], 1)
            finally:
                http.shutdown()
                thread.join()

    def test_scope_cccd_and_revocation(self):
        context = {"date": "2026-10-13", "time": "16:10"}
        listed = self.panel("08", "gv", "requests", context["date"])[0]["cccd"]
        self.assertTrue(listed.startswith("••••"))
        self.assertEqual(self.app.reveal_pickup("gv", context, 1)["cccd"], "DEMO03")
        with self.assertRaises(PermissionDenied):
            self.app.reveal_pickup("vp", context, 1)
        with self.assertRaises(PermissionDenied):
            self.app.screen_data("08", "gv", {**context, "group": "2"})
        self.act("01", "revoke", "bgh", id=5)
        with self.assertRaises(PermissionDenied):
            self.app.reveal_pickup("gv", context, 1)

    def test_reentry_same_child(self):
        self.assertEqual([r["ma"] for r in self.panel("04", "vp", "intakes") if r["tre"] == 1], ["TN01", "TN02"])
        intake = self.act("04", "intake_submit", "vp", "2026-11-08", tre=2, ma="TN04", kenh="Trực tiếp",
                          ngay_du_kien="2026-11-10")
        self.assertEqual(intake["tre"], 2)
        self.act("04", "intake_decide", "bgh", "2026-11-09", id=intake["id"], quyet_dinh="Đã duyệt")
        placement = self.act("05", "placement", "vp", "2026-11-09", tre=2, lop=1, loai="Tái nhập",
                             tu_ngay="2026-11-10", ly_do="Học lại")["id"]
        with self.assertRaises(BusinessRuleViolation):
            self.act("05", "placement_decide", "bgh", "2026-11-09", id=placement, quyet_dinh="Đã duyệt")
        self.act("04", "paper", "vp", "2026-11-09", dot=intake["id"], loai="Phiếu tái nhập", moc_nop="2026-11-10",
                 doi_chieu="Đã đối chiếu", ngay_nhan="2026-11-09")
        self.act("05", "placement_decide", "bgh", "2026-11-09", id=placement, quyet_dinh="Đã duyệt")
        self.assertEqual(self.scalar("SELECT count(*) FROM TRE"), 2)
        self.assertEqual(self.scalar("SELECT quyet_dinh FROM LICH_SU_XEP_LOP WHERE id=?", placement), "Đã duyệt")

    def test_pa02_and_substitute(self):
        key = self.act("07", "plan", "vp", ma="PA03", nam_hoc="2026-2027", ngay_hieu_luc="2026-10-20")["id"]
        self.act("07", "assignment", "vp", lop=2, giaoVien=1, phuongAn=key, thayThe=3, vai_tro="Chủ nhiệm", ca="Ngày",
                 bat_dau="07:00", ket_thuc="17:30", tu_ngay="2026-10-20")
        self.act("07", "plan_submit", "vp", id=key)
        self.act("07", "plan_decide", "bgh", id=key, quyet_dinh="Đã duyệt")
        self.assertEqual(self.scalar("SELECT den_ngay FROM PHAN_CONG WHERE id=3"), "2026-10-20")

    def test_attendance_after_lock_and_authorization_expiry(self):
        self.act("09", "lock", "gv", "2026-10-14", hour="09:05", lop=1)
        trip = self.act("08", "trip", "gv", "2026-10-14", hour="09:05", tre=1, loai="Đón", gio="08:20", giamHo=1)
        self.assertEqual(self.panel("09", "gv", "adjustments", "2026-10-14"), [])
        self.assertEqual(self.scalar("SELECT luotDon FROM CHUYEN_CAN_NGAY WHERE tre=1 AND ngay_hoc='2026-10-14'"),
                         trip["id"])
        with self.assertRaises(AppError):
            self.act("08", "trip", "gv", "2026-10-14", tre=1, loai="Trả", gio="16:00", uyQuyen=1)
        self.act("08", "trip", "gv", "2026-10-14", tre=1, loai="Trả", gio="16:00", giamHo=1)

    def test_retro_placement_retains_arrival_and_replaces_attendance(self):
        movement = self.act("05", "placement", "vp", "2026-11-05", tre=1, lop=2, loai="Chuyển lớp",
                            tu_ngay="2026-10-13", ly_do="Ghi đúng lớp hồi tố")["id"]
        self.act("05", "placement_decide", "bgh", "2026-11-05", id=movement, quyet_dinh="Đã duyệt")
        pending = next(r for r in self.panel("09", "gv", "adjustments", "2026-10-13") if r["loai"] == "Ghi đúng lớp")
        self.assertNotIn(pending["id"], [row["id"] for row in self.panel("09", "cc", "adjustments", "2026-10-13")])
        for decision in ("Đã duyệt", "Từ chối"):
            with self.subTest(decision=decision), self.assertRaises(PermissionDenied):
                self.act("09", "attendance_decide", "cc", "2026-10-13", id=pending["id"],
                         quyet_dinh=decision, ly_do="Ngoài phạm vi lớp được giao")
        self.act("09", "attendance_decide", "bgh", "2026-10-13", id=pending["id"], quyet_dinh="Đã duyệt")
        self.assertEqual(self.scalar("SELECT count(*) FROM CHUYEN_CAN_NGAY WHERE tre=1 AND ngay_hoc='2026-10-13'"), 2)
        self.assertEqual(self.scalar("""SELECT c.luotDon FROM CHUYEN_CAN_NGAY c JOIN NGAY_LOP n ON n.id=c.ngayLop
            WHERE c.tre=1 AND n.lop=2 AND c.trang_thai_dong='Hiệu lực'"""), 4)

    def test_group_arrival_and_waiver(self):
        trips = self.act("08", "group_arrival", "gv", "2026-10-14", hour="08:00", ds_tre="1,2,999", gio="07:45")["rows"]
        self.assertEqual([row["tre"] for row in trips if "id" in row], [1, 2])
        self.assertIn("error", trips[2])
        key = self.act("02", "waiver", "kt", tre=1, loai=3, ty_le=50, khoan_ap_dung="Học phí",
                       can_cu="Đối chiếu hồ sơ", tu_ky="2026-10", den_ky="2026-10")["id"]
        self.act("02", "waiver_decide", "bgh", id=key, quyet_dinh="Đã duyệt")
        self.assertEqual(self.scalar("SELECT den_ky FROM MIEN_GIAM_TRE WHERE id=?", key), "2026-11")

    def test_meals_zero_to_one(self):
        self.assertEqual([(r["so_ban_dau"], r["dieu_chinh"], r["can_giao"]) for r in self.panel("11", "gv", "batches")],
                         [(0, 1, 1)])
        menu = self.act("10", "menu", "bep", tuan="2026-10-12")["id"]
        meal = self.act("10", "meal", "bep", thucDon=menu, ngay="2026-10-12", bua="Xế", mon="Bánh")["id"]
        self.act("10", "menu_submit", "bep", id=menu)
        self.act("10", "menu_decide", "td", id=menu, quyet_dinh="Đã duyệt")
        self.act("10", "announce", "gv", id=menu, lop=1)
        self.act("10", "meal_feedback", "gv", tre=1, bua=meal, noi_dung="Dị ứng cần xác nhận", gio_ve="14:00", di_ung="Có")
        batch = self.act("11", "meal_count", "gv", lop=1, bua=meal)["id"]
        self.act("10", "meal_feedback", "gv", tre=1, bua=meal, noi_dung="Hủy lịch về sớm")
        self.assertTrue(any(row["noi_dung"] == "Dị ứng cần xác nhận" for row in self.panel("04", "vp", "care")))
        self.assertTrue(any(r["context"]["record"] == batch for r in self.app.screen_data("10", "gv", {})["links"]))
        old = self.scalar("SELECT so_ban_dau FROM CHOT_SUAT WHERE id=?", batch)
        adjustment = self.act("11", "meal_adjust", "gv", bangChot=batch, chieu="Tăng", so_de_nghi=1, ly_do="Ở lại")["id"]
        self.act("11", "meal_confirm", "bep", id=adjustment, so_xac_nhan=1)
        self.act("11", "meal_send", "bep", bangChot=batch, thuc_giao=old + 1)
        with self.assertRaises(BusinessRuleViolation):
            self.act("11", "meal_receive", "gv", bangChot=batch, thuc_nhan=old + 2)
        self.act("11", "meal_receive", "gv", bangChot=batch, thuc_nhan=old + 1)
        self.assertEqual(self.scalar("SELECT thuc_nhan FROM PHIEU_GIAO_NHAN_SUAT WHERE bangChot=?", batch), old + 1)

    def test_credit_branches(self):
        self.assertEqual(self.scalar("SELECT count(*) FROM SU_DUNG_SO_DU_CO WHERE so_tien=300000"), 2)
        income = self.act("13", "receipt", "kt", "2026-10-14", tre=1, so_bien_lai="BL03", so_tien=300_000,
                          phuong_thuc="Tiền mặt")["id"]
        credit = self.scalar("SELECT id FROM SO_DU_CO WHERE phieuNguon=?", income)
        self.act("13", "credit", "kt", "2026-11-02", soDu=credit, khoanDich=3, so_tien=300_000)
        self.assertEqual(self.scalar("SELECT du_con_lai FROM PHIEU_HIEU_LUC WHERE id=?", income), 0)
        income = self.act("13", "receipt", "kt", "2026-10-14", tre=2, so_bien_lai="BL04", so_tien=300_000,
                          phuong_thuc="Tiền mặt")["id"]
        key = self.voucher("Hoàn số dư có", 300_000, child=2, phieuGoc=income)
        with self.assertRaises(BusinessRuleViolation):
            self.decide(key)
        self.decide(key, "2026-11-02")
        self.assertEqual(self.scalar("SELECT du_con_lai FROM PHIEU_HIEU_LUC WHERE id=?", income), 0)

    def test_financial_adjustments_transactional(self):
        charge = self.voucher("Điều chỉnh khoản", 100_000, khoanGoc=1, chieu_dieu_chinh="Tăng")
        self.decide(charge)
        self.assertEqual(self.scalar("SELECT con_no FROM KHOAN_HIEU_LUC WHERE id=1"), 100_000)
        with self.assertRaises(BusinessRuleViolation):
            self.decide(charge)
        receipt = self.voucher("Sửa biên lai", 100_000, phieuGoc=1, chieu_dieu_chinh="Tăng")
        self.decide(receipt)
        self.assertEqual(self.scalar("SELECT con_no FROM KHOAN_HIEU_LUC WHERE id=1"), 0)
        self.assertEqual(self.scalar("SELECT so_tien FROM PHIEU_THU WHERE id=1"), 4_000_000)
        self.assertEqual(self.scalar("SELECT so_thu FROM PHIEU_HIEU_LUC WHERE id=1"), 4_100_000)
        decrease = self.voucher("Sửa biên lai", 200_000, phieuGoc=1, chieu_dieu_chinh="Giảm")
        november = self.scalar("SELECT con_no FROM KHOAN_HIEU_LUC WHERE id=3")
        self.decide(decrease, "2026-11-02")
        # QT-HP-07: tiền của biên lai trả kỳ cũ trước, nên phần sửa giảm lấy lại từ khoản tháng 11 đã trừ bằng dư có.
        self.assertEqual(self.scalar("SELECT con_no FROM KHOAN_HIEU_LUC WHERE id=1"), 0)
        self.assertEqual(self.scalar("SELECT con_no FROM KHOAN_HIEU_LUC WHERE id=3"), november + 200_000)
        reject = self.voucher("Điều chỉnh khoản", 20_000, khoanGoc=1, chieu_dieu_chinh="Tăng")
        with self.assertRaises(BusinessRuleViolation):
            self.decide(reject, decision="Từ chối")
        self.decide(reject, decision="Từ chối", ly_do="Không khớp")
        self.assertEqual(self.scalar("SELECT con_no FROM KHOAN_HIEU_LUC WHERE id=1"), 0)
        over = self.voucher("Điều chỉnh khoản", 4_000_000, khoanGoc=1, chieu_dieu_chinh="Giảm")
        with self.assertRaises(BusinessRuleViolation):
            self.decide(over)
        self.assertEqual(self.scalar("SELECT trang_thai FROM CHUNG_TU_DIEU_CHINH WHERE id=?", over), "Chờ duyệt")
        down = self.voucher("Điều chỉnh khoản", 350_000, khoanGoc=1, chieu_dieu_chinh="Giảm")
        self.decide(down)
        self.assertEqual(self.scalar("SELECT con_no FROM KHOAN_HIEU_LUC WHERE id=1"), 0)
        self.assertEqual(self.scalar("SELECT so_tien FROM BUT_TOAN_PHAN_BO WHERE chungTu=?", down), -350_000)
        self.assertEqual(self.scalar("SELECT du_con_lai FROM PHIEU_HIEU_LUC WHERE id=1"), 350_000)

    def test_withdrawal_refund(self):
        key = self.voucher("Hoàn chênh lệch thôi học", 125_000, child=2, khoanGoc=2, phieuGoc=2)
        self.decide(key, "2026-11-02")
        self.assertEqual(self.scalar("SELECT da_hoan_chenh_lech FROM PHIEU_HIEU_LUC WHERE id=2"), 125_000)
        self.assertEqual(self.scalar("SELECT con_no FROM KHOAN_HIEU_LUC WHERE id=2"), 0)
        self.assertEqual(self.scalar("SELECT so_tien FROM BUT_TOAN_PHAN_BO WHERE chungTu=?", key), -125_000)

    def test_bc01_retains_snapshot_and_catches_source_change(self):
        self.assertEqual([r["gia_tri"] for r in self.panel("14", "bgh", "snapshots")], [0, 1])
        self.assertEqual(self.panel("14", "bgh", "school")[0]["so_phien"], 1)
        self.act("14", "report_decide", "bgh", "2026-11-04", id=4, quyet_dinh="Đã duyệt")
        self.assertEqual(self.panel("14", "bgh", "school")[0]["so_phien"], 2)
        movement = self.act("05", "placement", "vp", "2026-11-05", tre=1, lop=1, loai="Chuyển lớp",
                            tu_ngay="2026-10-30", ly_do="Hiệu lực hồi tố")["id"]
        self.act("05", "placement_decide", "bgh", "2026-11-05", id=movement, quyet_dinh="Đã duyệt")
        self.assertEqual(self.panel("14", "bgh", "school")[0]["trang_thai"], "Cần cập nhật")
        draft = self.act("14", "report_edit", "vp", "2026-11-06", id=4)
        self.act("14", "report_send", "vp", "2026-11-06", id=draft["id"])
        self.assertEqual([r["gia_tri"] for r in self.panel("14", "bgh", "snapshots")], [0, 1, 0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
