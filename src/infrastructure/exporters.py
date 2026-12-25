"""Xuất bảng dữ liệu màn hình ra Excel (.xlsx) hoặc CSV.

Mẫu Strategy + Factory: mỗi định dạng là một lớp con của TableExporter. Thêm định
dạng mới chỉ cần viết lớp con và gọi ExporterFactory.register.
Tiền hiển thị #,##0; ngày ISO đổi sang dd/mm/yyyy như trên giao diện.
"""
import csv
import io
import re
import zipfile
from abc import ABC, abstractmethod
from xml.sax.saxutils import escape

from ..shared.errors import ValidationError

_ISO_DAY = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})((?: [0-9]{2}:[0-9]{2}(?::[0-9]{2})?)?)")
_SHEET_FORBIDDEN = re.compile(r"[\[\]:*?/\\]")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def display_value(value):
    """Giá trị đưa ra tệp: ngày ISO -> dd/mm/yyyy, danh sách -> chuỗi phân cách dấu phẩy."""
    if isinstance(value, (list, tuple)):
        return ", ".join(str(item) for item in value)
    if isinstance(value, str):
        match = _ISO_DAY.fullmatch(value)
        if match:
            year, month, day, rest = match.groups()
            return f"{day}/{month}/{year}{rest}"
    return value


class TableExporter(ABC):
    """Hợp đồng: nhận tiêu đề, danh sách cột (khóa, nhãn) và các dòng dict; trả về bytes."""

    extension = ""
    content_type = ""

    def export(self, title, columns, rows):
        if not columns:
            raise ValidationError("Bảng không có cột để xuất.")
        return self.render(title, columns, rows)

    @abstractmethod
    def render(self, title, columns, rows):
        """Sinh nội dung tệp."""


class CsvExporter(TableExporter):
    extension, content_type = "csv", "text/csv; charset=utf-8"

    def render(self, title, columns, rows):
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\r\n")
        writer.writerow([label for _, label in columns])
        for row in rows:
            writer.writerow([self.safe(row.get(key)) for key, _ in columns])
        return ("﻿" + buffer.getvalue()).encode("utf-8")

    @staticmethod
    def safe(value):
        """Chặn chèn công thức khi mở CSV bằng Excel: thêm dấu ' trước chuỗi có thể thành công thức.

        Bảng tính bỏ khoảng trắng đầu ô, nên xét ký tự đầu tiên sau khoảng trắng. Tab và xuống dòng ở đầu
        ô cũng bị chặn vì có thể đẩy phần sau sang ô khác.
        """
        if value is None:
            return ""
        value = display_value(value)
        if isinstance(value, str) and (value.startswith(("\t", "\r", "\n"))
                                       or value.lstrip().startswith(("=", "+", "-", "@"))):
            return "'" + value
        return value


class XlsxExporter(TableExporter):
    """Tệp .xlsx tối thiểu (Office Open XML) chỉ dùng thư viện chuẩn."""

    extension = "xlsx"
    content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    MAX_ROWS = 1_048_575

    def render(self, title, columns, rows):
        if len(rows) > self.MAX_ROWS:
            raise ValidationError("Bảng vượt số dòng tối đa của Excel.")
        sheet = self._sheet(columns, rows)
        name = escape(self.sheet_name(title), {'"': "&quot;"})
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as package:
            package.writestr("[Content_Types].xml", CONTENT_TYPES)
            package.writestr("_rels/.rels", ROOT_RELS)
            package.writestr("xl/workbook.xml", WORKBOOK.format(name=name))
            package.writestr("xl/_rels/workbook.xml.rels", WORKBOOK_RELS)
            package.writestr("xl/styles.xml", STYLES)
            package.writestr("xl/worksheets/sheet1.xml", sheet)
        return buffer.getvalue()

    @staticmethod
    def sheet_name(title):
        cleaned = _SHEET_FORBIDDEN.sub(" ", title or "").strip().strip("'")
        return (cleaned or "Bang")[:31]

    @staticmethod
    def column_name(index):
        """0 -> A, 25 -> Z, 26 -> AA."""
        name = ""
        index += 1
        while index:
            index, remainder = divmod(index - 1, 26)
            name = chr(65 + remainder) + name
        return name

    def _cell(self, ref, value, style=0):
        if value is None or value == "":
            return ""
        if isinstance(value, bool):
            value = int(value)
        if isinstance(value, (int, float)):
            return f'<c r="{ref}" s="{1 if style == 0 else style}"><v>{value}</v></c>'
        text = escape(_CONTROL.sub("", str(display_value(value))))
        return f'<c r="{ref}" t="inlineStr" s="{style}"><is><t xml:space="preserve">{text}</t></is></c>'

    def _sheet(self, columns, rows):
        lines = []
        header = "".join(self._cell(f"{self.column_name(i)}1", label, 2) for i, (_, label) in enumerate(columns))
        lines.append(f'<row r="1">{header}</row>')
        for number, row in enumerate(rows, start=2):
            cells = "".join(self._cell(f"{self.column_name(i)}{number}", row.get(key)) for i, (key, _) in enumerate(columns))
            lines.append(f'<row r="{number}">{cells}</row>')
        return SHEET.format(rows="".join(lines))


class ExporterFactory:
    _formats = {}

    @classmethod
    def register(cls, exporter_type):
        cls._formats[exporter_type.extension] = exporter_type
        return exporter_type

    @classmethod
    def create(cls, extension):
        exporter_type = cls._formats.get(extension)
        if exporter_type is None:
            raise ValidationError("Định dạng xuất không hỗ trợ.")
        return exporter_type()

    @classmethod
    def formats(cls):
        return tuple(cls._formats)


ExporterFactory.register(XlsxExporter)
ExporterFactory.register(CsvExporter)

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>"""
ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""
WORKBOOK = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
<sheets><sheet name="{name}" sheetId="1" r:id="rId1"/></sheets>
</workbook>"""
WORKBOOK_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""
STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>
<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>
<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="3" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>"""
SHEET = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>{rows}</sheetData></worksheet>"""
