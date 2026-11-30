import base64
import io
import unittest
import zipfile

from src.infrastructure.exporters import XlsxExporter
from src.infrastructure.importers import ExcelNumber, decode_file, read_rows
from src.shared.errors import AppError, ValidationError
from tests.support import AppTestCase


def upload(data):
    return {"name": "uat.csv", "file": base64.b64encode(data).decode()}


class ImportLimits(unittest.TestCase):
    def test_row_and_byte_boundaries(self):
        self.assertEqual(len(read_rows("csv", b"ma\n" + b"A\n" * 500)), 501)
        with self.assertRaises(ValidationError):
            read_rows("csv", b"ma\n" + b"A\n" * 501)
        self.assertEqual(len(decode_file(upload(b"x" * 1_048_576))[1]), 1_048_576)
        with self.assertRaises(ValidationError):
            decode_file(upload(b"x" * 1_048_577))


    def test_xlsx_reads_first_sheet_and_preserves_numeric_cell_type(self):
        exporter = XlsxExporter()
        columns = [("sdt", "sdt")]
        first = exporter.render("First", columns, [{"sdt": 1234}])
        second = exporter.render("Second", columns, [{"sdt": "other"}])
        output = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(first)) as package, zipfile.ZipFile(io.BytesIO(second)) as later, \
                zipfile.ZipFile(output, "w") as book:
            for name in package.namelist():
                content = package.read(name)
                if name == "xl/workbook.xml":
                    content = content.replace(b"</sheets>", b'<sheet name="Second" sheetId="2" r:id="rId9"/></sheets>')
                if name == "xl/_rels/workbook.xml.rels":
                    content = content.replace(b"</Relationships>", b'<Relationship Id="rId9" Type="'
                        b'http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                        b'Target="worksheets/sheet2.xml"/></Relationships>')
                book.writestr(name, content)
            book.writestr("xl/worksheets/sheet2.xml", later.read("xl/worksheets/sheet1.xml"))
        rows = read_rows("xlsx", output.getvalue())
        self.assertEqual(len(rows), 2)
        self.assertIsInstance(rows[1][1][0], ExcelNumber)


class StrictSession(AppTestCase):
    settings_overrides = {"demo": {"allow_role_header": False}}

    def test_seed_login_role_and_logout(self):
        context = {"date": "2026-10-12"}
        with self.assertRaises(AppError):
            self.app.screen_data("05", "vp", context)
        token = self.app.login("vp.ngoc", "Kms-UAT-2026")["token"]
        self.assertEqual(self.app.screen_data("05", None, context, token)["actor"], "vp")
        with self.assertRaises(AppError):
            self.app.screen_data("13", "kt", context, token)
        self.app.logout(token)
        with self.assertRaises(AppError):
            self.app.screen_data("05", "vp", context, token)


class BulkReferenceRevision(AppTestCase):
    def test_changed_reference_requires_preview_again(self):
        context = {"date": "2026-10-12"}
        header = b"ma,gia_tri,tu_ngay,den_ngay\n"
        first = upload(header + b"UAT-A,Test,2027-06-14,2027-06-15\n")
        other = upload(header + b"UAT-B,Test,2027-06-17,2027-06-18\n")

        def run(payload, preview=None):
            if preview:
                payload = {**payload, "preview": preview}
            return self.app.import_batch("03", "holidays", "bgh", context, payload, commit=bool(preview))

        original = run(first)
        self.assertEqual(run(other, run(other)["preview"])["saved"], 1)
        stale = run(first, original["preview"])
        self.assertEqual(stale["saved"], 0)
        self.assertTrue(stale["errors"])
        self.assertEqual(self.scalar("SELECT count(*) FROM DANH_MUC WHERE ma='UAT-A'"), 0)


    def test_last_line_error_saves_nothing(self):
        data = upload(b"ma,gia_tri,tu_ngay,den_ngay\n"
                      b"UAT-VALID,Test,2027-06-14,2027-06-15\n"
                      b"UAT-INVALID,Test,bad-date,2027-06-19\n")
        preview = self.app.import_batch("03", "holidays", "bgh", {"date": "2026-10-12"}, data)
        self.assertEqual(preview["saved"], 0)
        self.assertEqual(preview["errors"][0]["row"], 3)
        self.assertEqual(preview["errors"][0]["column"], "tu_ngay")
        self.assertNotIn("preview", preview)
        self.assertEqual(self.scalar("SELECT count(*) FROM DANH_MUC WHERE ma='UAT-VALID'"), 0)
