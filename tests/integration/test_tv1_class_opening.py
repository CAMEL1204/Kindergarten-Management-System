"""TV1 - Mở lớp năm học mới, chuyển tiếp danh sách trẻ và GVCN theo khóa (MH-05 + MH-07).

Dữ liệu mẫu: tại 20/10/2026 lớp B (id 2) có T01, GVCN An (dòng 3); lớp A (id 1) có T02 (thôi học từ 01/11),
GVCN Hà (dòng 2). Lớp mới bắt đầu 02/08/2027, năm học 2027-2028.
"""
from src.shared.errors import AppError, BusinessRuleViolation, PermissionDenied
from tests.support import AppTestCase

DAY = "2026-10-20"
START = "2027-08-02"
OPENING = {"ma": "ML-LA", "ma_lop": "Lá B", "nam_hoc": "2027-2028", "nhom_tuoi": "5-6 tuổi", "chi_tieu": 30,
           "ngay_hieu_luc": START, "lopNguon": 2}


class ClassOpeningFlow(AppTestCase):
    def open_class(self, **changes):
        return self.act("05", "opening", "vp", DAY, **{**OPENING, **changes})

    def opening_row(self, day=DAY):
        return self.panel("05", "bgh", "openings", day)[-1]

    def plan_id(self, opening_id):
        return self.scalar("SELECT phuongAn FROM MO_LOP WHERE id=?", opening_id)

    def test_draft_inherits_roster_and_homeroom(self):
        created = self.open_class()
        self.assertEqual((created["so_tre"], created["gvcn"]), (1, 1))
        lines = [row for row in self.panel("05", "vp", "opening_lines") if row["ho_so"] == "ML-LA"]
        self.assertEqual([(row["ma"], row["xu_ly"]) for row in lines], [("T01", "Chuyển tiếp")])
        row = self.opening_row()
        self.assertEqual((row["trang_thai"], row["van_hanh"], row["gvcn_de_xuat"], row["lop_nguon"]),
                         ("Nháp", "Thiếu hai quyết định", "An", "B"))
        # Lớp mới chưa hoạt động: kỳ chỉ tiêu chờ quyết định mở lớp.
        self.assertEqual(self.scalar("SELECT quyet_dinh FROM HIEU_LUC_LOP WHERE lop=?", created["lop"]), "Chưa duyệt")

    def test_class_opens_only_with_both_decisions_then_from_effective_date(self):
        created = self.open_class()
        submitted = self.act("05", "opening_submit", "vp", DAY, id=created["id"])
        self.assertEqual(submitted["warning"], "")
        plan = submitted["phuongAn"]
        self.assertEqual(self.scalar("SELECT trang_thai FROM PHUONG_AN_PHAN_CONG WHERE id=?", plan), "Chờ duyệt")
        decided = self.act("05", "opening_decide", "bgh", DAY, id=created["id"], quyet_dinh="Đã duyệt",
                           so_quyet_dinh="QĐ-ML-01")
        self.assertFalse(decided["van_hanh"])
        self.assertIn("MH-07", decided["warning"])
        self.assertEqual(self.opening_row()["van_hanh"], "Thiếu quyết định GVCN")
        self.assertEqual(self.scalar("SELECT count(*) FROM LICH_SU_XEP_LOP WHERE lop=?", created["lop"]), 0)
        # Quyết định thứ hai ở MH-07 đưa lớp vào vận hành.
        self.act("07", "plan_decide", "bgh", DAY, id=plan, quyet_dinh="Đã duyệt")
        self.assertEqual(self.opening_row()["van_hanh"], "Chờ ngày hiệu lực")
        self.assertEqual(self.opening_row(START)["van_hanh"], "Đang vận hành")
        # Lịch sử năm trước giữ nguyên, khoảng ở lớp B kết thúc đúng ngày lớp mới bắt đầu.
        self.assertEqual(self.scalar("SELECT den_ngay FROM LICH_SU_XEP_LOP WHERE id=5"), START)
        self.assertEqual(self.scalar("""SELECT count(*) FROM LICH_SU_XEP_LOP WHERE tre=1 AND lop=? AND tu_ngay=?
                                        AND quyet_dinh='Đã duyệt'""", created["lop"], START), 1)
        # GVCN theo khóa: dòng của An ở lớp B kết thúc, An phụ trách lớp mới từ ngày hiệu lực.
        self.assertEqual(self.scalar("SELECT den_ngay FROM PHAN_CONG WHERE id=3"), START)
        self.assertEqual([row["lop"] for row in self.panel("08", "gv", "my_scope", START)], ["Lá B"])
        self.assertEqual(self.scalar("SELECT count(*) FROM LICH_SU_XEP_LOP WHERE tre=1 AND lop=2"), 1)

    def test_homeroom_decision_first_then_opening_activates_immediately(self):
        created = self.open_class()
        plan = self.act("05", "opening_submit", "vp", DAY, id=created["id"])["phuongAn"]
        self.act("07", "plan_decide", "bgh", DAY, id=plan, quyet_dinh="Đã duyệt")
        self.assertEqual(self.opening_row()["van_hanh"], "Thiếu quyết định mở lớp")
        decided = self.act("05", "opening_decide", "deputy", DAY, id=created["id"], quyet_dinh="Đã duyệt",
                           so_quyet_dinh="QĐ-ML-02")
        self.assertTrue(decided["van_hanh"])
        self.assertEqual(self.scalar("SELECT quyet_dinh FROM HIEU_LUC_LOP WHERE lop=?", created["lop"]), "QĐ-ML-02")

    def test_rejected_homeroom_keeps_class_out_of_operation(self):
        created = self.open_class()
        plan = self.act("05", "opening_submit", "vp", DAY, id=created["id"])["phuongAn"]
        self.act("05", "opening_decide", "bgh", DAY, id=created["id"], quyet_dinh="Đã duyệt", so_quyet_dinh="QĐ-03")
        self.act("07", "plan_decide", "bgh", DAY, id=plan, quyet_dinh="Từ chối", y_kien="Chọn giáo viên khác")
        row = self.opening_row()
        self.assertEqual((row["van_hanh"], row["quyet_dinh_gvcn"]), ("Thiếu quyết định GVCN", "Nháp"))
        self.assertEqual(self.scalar("SELECT luc_kich_hoat FROM MO_LOP WHERE id=?", created["id"]), None)

    def test_child_who_left_source_class_blocks_submit_until_handled(self):
        created = self.open_class(ma="ML-LAA", ma_lop="Lá A", lopNguon=1)
        with self.assertRaises(BusinessRuleViolation) as error:
            self.act("05", "opening_submit", "vp", DAY, id=created["id"])
        self.assertIn("T02", str(error.exception))
        line = self.scalar("SELECT id FROM DONG_MO_LOP WHERE moLop=? AND tre=2", created["id"])
        with self.assertRaises(BusinessRuleViolation):
            self.act("05", "opening_line", "vp", DAY, id=line, xu_ly="Thôi học")  # thiếu căn cứ
        with self.assertRaises(BusinessRuleViolation):
            self.act("05", "opening_line", "vp", DAY, id=line, xu_ly="Chuyển lớp", ghi_chu="x")  # thiếu lớp đích
        self.act("05", "opening_line", "vp", DAY, id=line, xu_ly="Thôi học", ghi_chu="Quyết định thôi học 01/11")
        plan = self.act("05", "opening_submit", "vp", DAY, id=created["id"])["phuongAn"]
        self.act("05", "opening_decide", "bgh", DAY, id=created["id"], quyet_dinh="Đã duyệt", so_quyet_dinh="QĐ-04")
        self.act("07", "plan_decide", "bgh", DAY, id=plan, quyet_dinh="Đã duyệt")
        # Trẻ đã thôi học trước ngày hiệu lực: không ghi thêm biến động, lớp vẫn vào vận hành.
        self.assertEqual(self.scalar("SELECT count(*) FROM LICH_SU_XEP_LOP WHERE tre=2"), 2)
        self.assertEqual(self.opening_row()["van_hanh"], "Chờ ngày hiệu lực")
        # Hà là GVCN lớp A từ 15/10 nên theo khóa sang Lá A.
        self.assertEqual(self.scalar("SELECT giaoVien FROM PHAN_CONG WHERE phuongAn=?", plan), 3)

    def test_rejection_returns_to_draft_and_resubmit_reuses_homeroom_plan(self):
        created = self.open_class()
        plan = self.act("05", "opening_submit", "vp", DAY, id=created["id"])["phuongAn"]
        with self.assertRaises(PermissionDenied):
            self.act("05", "opening_decide", "vp", DAY, id=created["id"], quyet_dinh="Đã duyệt", so_quyet_dinh="X")
        with self.assertRaises(BusinessRuleViolation):
            self.act("05", "opening_decide", "bgh", DAY, id=created["id"], quyet_dinh="Từ chối")
        with self.assertRaises(AppError):
            self.act("05", "opening_decide", "bgh", DAY, id=created["id"], quyet_dinh="Đã duyệt")  # thiếu số QĐ
        self.act("05", "opening_decide", "bgh", DAY, id=created["id"], quyet_dinh="Từ chối", y_kien="Bổ sung danh sách")
        row = self.opening_row()
        self.assertEqual((row["trang_thai"], row["y_kien"]), ("Nháp", "Bổ sung danh sách"))
        again = self.act("05", "opening_submit", "vp", DAY, id=created["id"])
        self.assertEqual(again["phuongAn"], plan)
        self.assertEqual(self.scalar("SELECT count(*) FROM PHUONG_AN_PHAN_CONG"), 3)

    def test_homeroom_other_than_source_needs_reason(self):
        with self.assertRaises(BusinessRuleViolation):
            self.open_class(gvcn=4)
        created = self.open_class(gvcn=4, ly_do="GV An nhận khóa mới sau khi lớp B tốt nghiệp")
        self.assertEqual(created["gvcn"], 4)

    def test_boundaries_of_dates_capacity_and_source_year(self):
        with self.assertRaises(BusinessRuleViolation):
            self.open_class(ngay_hieu_luc=DAY)  # không sau ngày nghiệp vụ
        with self.assertRaises(BusinessRuleViolation):
            self.open_class(nam_hoc="2026-2027", ngay_hieu_luc="2026-11-02")  # lớp nguồn cùng năm học
        tight = self.open_class(ma="ML-AB", ma_lop="Lá AB", lopNguon=1, chi_tieu=1)
        line = self.scalar("SELECT id FROM DONG_MO_LOP WHERE moLop=?", tight["id"])
        self.act("05", "opening_line", "vp", DAY, id=line, xu_ly="Thôi học", ghi_chu="Thôi học 01/11")
        # Chỉ tiêu 1 và 0 trẻ chuyển tiếp: đúng biên vẫn trình được.
        self.act("05", "opening_submit", "vp", DAY, id=tight["id"])
        crowded = self.open_class(ma="ML-AC", ma_lop="Lá AC", lopNguon=1, chi_tieu=1)
        self.assertEqual(crowded["so_tre"], 1)
        self.act("05", "placement", "vp", DAY, tre=1, lop=1, loai="Chuyển lớp", tu_ngay="2026-10-21",
                 ly_do="Quay về A")
        move = self.scalar("SELECT max(id) FROM LICH_SU_XEP_LOP")
        self.act("05", "placement_decide", "bgh", DAY, id=move, quyet_dinh="Đã duyệt")
        line = self.scalar("SELECT id FROM DONG_MO_LOP WHERE moLop=? AND tre=2", crowded["id"])
        self.act("05", "opening_line", "vp", DAY, id=line, xu_ly="Thôi học", ghi_chu="Thôi học 01/11")
        # Lúc trình, T01 (chuyển về A sau khi lập hồ sơ) được bổ sung; T02 đã đổi xử lý nên còn 1 trẻ, đúng chỉ tiêu.
        self.act("05", "opening_submit", "vp", DAY, id=crowded["id"])
        self.assertEqual(self.scalar("""SELECT count(*) FROM DONG_MO_LOP WHERE moLop=? AND xu_ly='Chuyển tiếp'""",
                                     crowded["id"]), 1)

    def test_over_capacity_is_blocked(self):
        created = self.open_class(ma="ML-OV", ma_lop="Lá OV", lopNguon=1, chi_tieu=1)
        self.act("05", "placement", "vp", DAY, tre=1, lop=1, loai="Chuyển lớp", tu_ngay="2026-10-21", ly_do="Về A")
        move = self.scalar("SELECT max(id) FROM LICH_SU_XEP_LOP")
        self.act("05", "placement_decide", "bgh", DAY, id=move, quyet_dinh="Đã duyệt")
        line = self.scalar("SELECT id FROM DONG_MO_LOP WHERE moLop=? AND tre=2", created["id"])
        self.act("05", "opening_line", "vp", DAY, id=line, xu_ly="Bảo lưu", ghi_chu="Gia đình xin bảo lưu")
        self.act("05", "placement", "vp", DAY, tre=2, lop=1, loai="Quay lại", tu_ngay="2026-11-02", ly_do="Đi học lại")
        back = self.scalar("SELECT max(id) FROM LICH_SU_XEP_LOP")
        self.act("05", "placement_decide", "bgh", DAY, id=back, quyet_dinh="Đã duyệt")
        self.act("05", "opening_line", "vp", DAY, id=line, xu_ly="Chuyển tiếp")
        with self.assertRaises(BusinessRuleViolation) as error:
            self.act("05", "opening_submit", "vp", DAY, id=created["id"])
        self.assertIn("vượt chỉ tiêu 1", str(error.exception))

    def test_class_term_is_decided_only_through_the_opening(self):
        created = self.open_class()
        term = self.scalar("SELECT hieuLuc FROM MO_LOP WHERE id=?", created["id"])
        row = next(r for r in self.panel("02", "bgh", "classes", DAY) if r["id"] == term)
        self.assertEqual(row["trang_thai"], "Theo hồ sơ mở lớp")
        for name in ("class_approve", "class_cancel"):
            with self.subTest(name=name), self.assertRaises(BusinessRuleViolation):
                self.act("02", name, "bgh", DAY, id=term, quyet_dinh="QĐ-X")
        self.act("05", "opening_submit", "vp", DAY, id=created["id"])
        tabs = {item["tab"] for item in self.app.inbox("bgh", {"date": DAY})["items"]}
        self.assertNotIn("classes", tabs)

    def test_only_draft_lines_are_editable(self):
        created = self.open_class()
        line = self.scalar("SELECT id FROM DONG_MO_LOP WHERE moLop=?", created["id"])
        self.act("05", "opening_submit", "vp", DAY, id=created["id"])
        with self.assertRaises(BusinessRuleViolation):
            self.act("05", "opening_line", "vp", DAY, id=line, xu_ly="Bảo lưu", ghi_chu="x")
        with self.assertRaises(BusinessRuleViolation):
            self.act("05", "opening_submit", "vp", DAY, id=created["id"])
