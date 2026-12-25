"""TV1 - Hồ sơ tiếp nhận MH-04: lưu nháp khi còn thiếu, mở lại đúng hồ sơ để bổ sung, trình duyệt khi đủ.

Nhập hàng loạt dùng cùng dịch vụ: dòng thiếu vẫn lưu nháp, dòng cùng mã đợt bổ sung cùng hồ sơ.
"""
import base64
import unittest

from tests.support import AppTestCase
from src.shared.commands import RowsField
from src.shared.errors import BusinessRuleViolation, StaleState, ValidationError

DAY = "2026-10-12"
CHILD = {"ma_tre": "T90", "ho_ten": "Lan Chi", "ngay_sinh": "2022-05-01", "ma": "TN90", "kenh": "Trực tiếp",
         "ngay_du_kien": "2026-10-19"}
GUARDIAN = {"ho_ten_giam_ho": "Trần Thu", "quan_he": "Mẹ", "sdt": "0900000090", "dinh_danh_giam_ho": "CCCD90"}
BIRTH = {"loai": "Khai sinh", "moc_nop": DAY, "doi_chieu": "Đã đối chiếu", "ngay_nhan": DAY}
# UC-11 bước 3: phiếu đăng ký, khai sinh và thỏa thuận nhập học là giấy bắt buộc khi trình duyệt.
OTHERS = [{**BIRTH, "loai": "Phiếu đăng ký"}, {**BIRTH, "loai": "Thỏa thuận nhập học"}]
ALL_PAPERS = "Phiếu đăng ký; Khai sinh; Thỏa thuận nhập học"


class IntakeDraftFlow(AppTestCase):
    def draft_status(self, key):
        return self.scalar("SELECT trang_thai FROM DOT_TIEP_NHAN WHERE id=?", key)

    def test_draft_missing_items_reopen_supplement_and_submit(self):
        saved = self.act("04", "intake", "vp", DAY, **CHILD)
        self.assertEqual(saved["con_thieu"], ["Giám hộ chính", *ALL_PAPERS.split("; ")])
        self.assertEqual(self.draft_status(saved["id"]), "Nháp")
        row = next(r for r in self.panel("04", "vp", "children") if r["ma"] == "T90")
        self.assertEqual((row["dot"], row["tiep_nhan"], row["con_thieu"]), (saved["id"], "Nháp", "Giám hộ chính; " + ALL_PAPERS))
        self.assertEqual(next(r for r in self.panel("04", "vp", "intakes") if r["id"] == saved["id"])["con_thieu"],
                         "Giám hộ chính; " + ALL_PAPERS)
        with self.assertRaises(BusinessRuleViolation) as missing:
            self.act("04", "intake_submit", "vp", DAY, dot=saved["id"])
        self.assertIn("Giám hộ chính", str(missing.exception))
        self.assertEqual(self.draft_status(saved["id"]), "Nháp")

        # Mở lại chính hồ sơ: phần bổ sung gắn vào đúng đợt, không tạo trẻ hay đợt mới.
        later = self.act("04", "intake", "vp", DAY, dot=saved["id"], **GUARDIAN, giay_to=[
            *OTHERS, {"loai": "Khai sinh", "moc_nop": DAY, "doi_chieu": "Thiếu", "hen_bo_sung": "2026-10-16"}])
        self.assertEqual((later["id"], later["tre"]), (saved["id"], saved["tre"]))
        self.assertEqual(later["con_thieu"], ["Khai sinh chưa đối chiếu"])
        self.assertEqual(self.scalar("SELECT count(*) FROM TRE WHERE ma='T90'"), 1)
        self.assertEqual(self.scalar("SELECT count(*) FROM DOT_TIEP_NHAN WHERE tre=?", saved["tre"]), 1)
        self.assertEqual(self.scalar("SELECT chinh FROM GIAM_HO WHERE tre=?", saved["tre"]), 1)
        paper = self.scalar("SELECT id FROM GIAY_TO_TIEP_NHAN WHERE dot=? AND loai='Khai sinh'", saved["id"])

        submitted = self.act("04", "intake_submit", "vp", DAY, dot=saved["id"], giay_to=[{"id": paper, **BIRTH}])
        self.assertEqual(submitted["con_thieu"], [])
        self.assertEqual(self.draft_status(saved["id"]), "Chờ duyệt")
        self.assertEqual(self.scalar("SELECT count(*) FROM GIAY_TO_TIEP_NHAN WHERE dot=?", saved["id"]), 3)
        self.assertEqual(self.scalar("""SELECT count(*) FROM LICH_SU_HO_SO WHERE doi_tuong='GIAY_TO_TIEP_NHAN'
                                        AND khoa_ban_ghi=? AND truong='doi_chieu'""", paper), 1)
        with self.assertRaises(StaleState):
            self.act("04", "intake", "vp", DAY, dot=saved["id"], **GUARDIAN)
        self.act("04", "intake_decide", "bgh", DAY, id=saved["id"], quyet_dinh="Đã duyệt")
        self.assertEqual(self.draft_status(saved["id"]), "Đã duyệt")

    def test_draft_edits_new_child_and_paper_of_same_kind(self):
        saved = self.act("04", "intake", "vp", DAY, **CHILD)
        self.act("04", "intake", "vp", DAY, dot=saved["id"], ho_ten="Lan Chi Trần", ma="TN91",
                 giay_to=[{"loai": "Khai sinh", "moc_nop": DAY, "doi_chieu": "Thiếu"}])
        self.act("04", "intake", "vp", DAY, dot=saved["id"], giay_to=[{**BIRTH, "loai": "khai sinh"}])
        self.assertEqual(self.scalar("SELECT ho_ten FROM TRE WHERE id=?", saved["tre"]), "Lan Chi Trần")
        self.assertEqual(self.scalar("SELECT ma FROM DOT_TIEP_NHAN WHERE id=?", saved["id"]), "TN91")
        self.assertEqual(self.scalar("SELECT count(*) FROM GIAY_TO_TIEP_NHAN WHERE dot=?", saved["id"]), 1)
        self.assertEqual(self.scalar("SELECT doi_chieu FROM GIAY_TO_TIEP_NHAN WHERE dot=?", saved["id"]), "Đã đối chiếu")

    def test_complete_record_submits_in_one_step(self):
        result = self.act("04", "intake_submit", "vp", DAY, **CHILD, **GUARDIAN, giay_to=[BIRTH, *OTHERS])
        self.assertEqual(self.draft_status(result["id"]), "Chờ duyệt")

    def test_failed_submit_keeps_nothing(self):
        with self.assertRaises(BusinessRuleViolation):
            self.act("04", "intake_submit", "vp", DAY, **CHILD)
        self.assertEqual(self.scalar("SELECT count(*) FROM TRE WHERE ma='T90'"), 0)

    def test_partial_guardian_and_unreceived_paper_are_rejected(self):
        with self.assertRaises(ValidationError) as partial:
            self.act("04", "intake", "vp", DAY, **CHILD, ho_ten_giam_ho="Trần Thu", sdt="0900000090")
        self.assertEqual(partial.exception.field, "quan_he")
        self.assertIn("quan hệ, định danh", str(partial.exception))
        self.assertEqual(self.scalar("SELECT count(*) FROM TRE WHERE ma='T90'"), 0)
        with self.assertRaises(ValidationError) as paper:
            self.act("04", "intake", "vp", DAY, **CHILD, giay_to=[{**BIRTH, "ngay_nhan": None}])
        self.assertEqual(paper.exception.field, "ngay_nhan")

    def test_creation_needs_child_and_intake_fields(self):
        for missing in ("ma_tre", "ho_ten", "ngay_sinh", "ma", "kenh", "ngay_du_kien"):
            with self.subTest(missing=missing), self.assertRaises((ValidationError, BusinessRuleViolation)) as error:
                self.act("04", "intake", "vp", DAY, **{k: v for k, v in CHILD.items() if k != missing})
            self.assertEqual(error.exception.field, missing)
        with self.assertRaises(ValidationError) as future:
            self.act("04", "intake", "vp", DAY, **{**CHILD, "ngay_sinh": "2026-10-13"})
        self.assertEqual(future.exception.field, "ngay_sinh")
        self.act("04", "intake", "vp", DAY, **{**CHILD, "ngay_sinh": DAY})

    def test_one_open_record_per_child_and_unique_codes(self):
        first = self.act("04", "intake", "vp", "2026-11-08", tre=2, ma="TN95", kenh="Trực tiếp",
                         ngay_du_kien="2026-11-10")
        self.assertEqual(first["con_thieu"], [])
        with self.assertRaises(BusinessRuleViolation) as again:
            self.act("04", "intake", "vp", "2026-11-08", tre=2, ma="TN96", kenh="Trực tiếp", ngay_du_kien="2026-11-10")
        self.assertIn("TN95", str(again.exception))
        with self.assertRaises(BusinessRuleViolation) as code:
            self.act("04", "intake", "vp", DAY, **{**CHILD, "ma": "tn95"})
        self.assertEqual(code.exception.field, "ma")
        with self.assertRaises(BusinessRuleViolation) as other:
            self.act("04", "intake", "vp", "2026-11-08", tre=2, ma="TN97", ho_ten="Tên khác", kenh="Trực tiếp",
                     ngay_du_kien="2026-11-10")
        self.assertEqual(other.exception.field, "ho_ten")


class RowsFieldLimits(unittest.TestCase):
    def test_rows_boundaries(self):
        field = RowsField("giay_to?", "Giấy tờ", (("loai", "Loại"),), max_rows=2)
        self.assertIsNone(field.clean([]))
        self.assertEqual(field.clean([{"loai": " A "}, {"loai": "B"}]), [{"loai": "A"}, {"loai": "B"}])
        for bad in ([{"loai": "A"}] * 3, "A", [1], [{"loai": ""}]):
            with self.subTest(bad=bad), self.assertRaises(ValidationError) as error:
                field.clean(bad)
            self.assertEqual(error.exception.field, "giay_to")


def upload(text):
    return {"name": "ho-so.csv", "file": base64.b64encode(text.encode("utf-8")).decode()}


HEADER = ("che_do,ma_tre,ho_ten,ngay_sinh,ma_dot,kenh,ngay_du_kien,ho_ten_giam_ho,quan_he,sdt,dinh_danh_giam_ho,"
          "loai_giay,moc_nop,doi_chieu,ngay_nhan,hen_bo_sung\n")


class IntakeBulkDrafts(AppTestCase):
    def run_file(self, text, commit=True):
        context = {"date": DAY}
        preview = self.app.import_batch("04", "intakes", "vp", context, upload(text))
        if not commit or "preview" not in preview:
            return preview
        return self.app.import_batch("04", "intakes", "vp", context, {**upload(text), "preview": preview["preview"]},
                                     commit=True)

    def test_missing_rows_saved_as_drafts_and_supplemented_later(self):
        text = (HEADER +
                "Mới,T91,Hà My,2022-02-02,TN91,Trực tiếp,2026-10-19,,,,,,,,,\n"
                "Mới,T91,,,TN91,,,Lê Hoa,Mẹ,0900000091,CCCD91,Khai sinh,2026-10-12,Thiếu,,2026-10-16\n"
                "Mới,T92,Bảo Nam,2022-03-03,TN92,Trực tuyến,2026-10-19,,,,,,,,,\n")
        preview = self.run_file(text, commit=False)
        self.assertEqual(preview["errors"], [])
        self.assertEqual([row["con_thieu"] for row in preview["rows"]],
                         ["Phiếu đăng ký; Thỏa thuận nhập học; Khai sinh chưa đối chiếu"] * 2 +
                         ["Giám hộ chính; " + ALL_PAPERS])
        self.assertEqual(self.run_file(text)["saved"], 3)
        self.assertEqual(self.scalar("SELECT group_concat(trang_thai) FROM DOT_TIEP_NHAN WHERE ma IN ('TN91','TN92')"),
                         "Nháp,Nháp")
        self.assertEqual(self.scalar("SELECT count(*) FROM GIAY_TO_TIEP_NHAN g JOIN DOT_TIEP_NHAN d ON d.id=g.dot "
                                     "WHERE d.ma='TN91'"), 1)
        # Nhập lại cùng mã đợt bổ sung đúng hồ sơ nháp: giấy tờ cùng loại được cập nhật, không thêm dòng.
        again = self.run_file(HEADER + "Mới,T91,,,TN91,,,,,,,Khai sinh,2026-10-12,Đã đối chiếu,2026-10-12,\n")
        self.assertEqual(again["rows"][0]["con_thieu"], "Phiếu đăng ký; Thỏa thuận nhập học")
        key = self.scalar("SELECT id FROM DOT_TIEP_NHAN WHERE ma='TN91'")
        self.assertEqual(self.scalar("SELECT count(*) FROM GIAY_TO_TIEP_NHAN WHERE dot=?", key), 1)
        full = self.run_file(HEADER + "".join(f"Mới,T91,,,TN91,,,,,,,{kind},2026-10-12,Đã đối chiếu,2026-10-12,\n"
                                              for kind in ("Phiếu đăng ký", "Thỏa thuận nhập học")))
        self.assertEqual(full["rows"][-1]["con_thieu"], "Đủ, có thể trình duyệt")
        self.act("04", "intake_submit", "vp", DAY, dot=key)
        submitted = self.run_file(HEADER + "Mới,T91,,,TN91,,,,,,,Phiếu tiêm,2026-10-12,Thiếu,,\n", commit=False)
        self.assertEqual([(e["row"], e["column"]) for e in submitted["errors"]], [(2, "ma_dot")])

    def test_rows_of_one_record_must_agree(self):
        text = (HEADER +
                "Mới,T93,Ngọc,2022-04-04,TN93,Trực tiếp,2026-10-19,,,,,,,,,\n"
                "Mới,T94,,,TN93,,,,,,,,,,,\n"
                "Mới,T93,Ngọc Ánh,,TN93,,,,,,,,,,,\n"
                "Mới,T93,,,TN99,Trực tiếp,2026-10-19,,,,,,,,,\n"
                "Mới,T95,Hòa,2022-04-04,TN95,Trực tiếp,2026-10-19,Lê Hoa,,,,,,,,\n"
                "Mới,T96,Hưng,2022-04-04,TN96,Trực tiếp,2026-10-19,,,,,Khai sinh,,,,\n"
                "Mới,T97,An,2022-04-04,TN97,,2026-10-19,,,,,,,,,\n")
        preview = self.run_file(text, commit=False)
        self.assertEqual([(e["row"], e["column"]) for e in preview["errors"]],
                         [(3, "ma_tre"), (4, "ho_ten"), (5, "ma_tre"), (6, "quan_he"), (7, "moc_nop"), (8, "kenh")])
        self.assertEqual(self.scalar("SELECT count(*) FROM TRE WHERE ma LIKE 'T9_'"), 0)


if __name__ == "__main__":
    unittest.main()
