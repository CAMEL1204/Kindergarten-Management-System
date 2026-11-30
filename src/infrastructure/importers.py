"""Đọc CSV UTF-8 và trang tính đầu của mẫu Excel."""
import base64
import binascii
import csv
import io
import posixpath
import re
import zipfile
from datetime import date, timedelta
from xml.etree import ElementTree as ET

from ..shared.errors import ValidationError, valid

MAX_ROWS = 500
MAX_FILE_BYTES = 1_048_576
MAX_UPLOAD_BYTES = 1_420_000
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
CELL_REF = re.compile(r"([A-Z]{1,3})([1-9][0-9]*)")


def decode_file(payload):
    valid(isinstance(payload, dict), "Dữ liệu tải lên không hợp lệ.")
    name, encoded = payload.get("name"), payload.get("file")
    valid(isinstance(name, str) and isinstance(encoded, str), "Chọn tệp CSV hoặc Excel.")
    extension = name.rpartition(".")[2].lower()
    valid(extension in {"csv", "xlsx"}, "Chỉ hỗ trợ .csv và .xlsx.")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as error:
        raise ValidationError("Tệp tải lên không hợp lệ.") from error
    valid(0 < len(raw) <= MAX_FILE_BYTES, "Tệp phải có dữ liệu và tối đa 1 MiB.")
    return extension, raw


def read_rows(extension, raw):
    try:
        source = _csv_rows(raw) if extension == "csv" else _excel_rows(raw)
        rows = []
        for number, cells in source:
            if any(value is not None and str(value).strip() for value in cells):
                rows.append((number, cells))
                valid(len(rows) <= MAX_ROWS + 1, f"Tệp vượt quá {MAX_ROWS} dòng dữ liệu.")
        valid(len(rows) >= 2, "Tệp cần có tiêu đề và ít nhất một dòng dữ liệu.")
        return rows
    except (UnicodeError, csv.Error, ET.ParseError, zipfile.BadZipFile, KeyError, ValueError, OverflowError,
            RuntimeError, NotImplementedError, IndexError) as error:
        raise ValidationError("Không đọc được tệp. Dùng mẫu CSV UTF-8 hoặc Excel .xlsx.") from error


def _csv_rows(raw):
    text = raw.decode("utf-8-sig")
    header = next((line for line in text.splitlines() if line.strip()), "")
    delimiter = ";" if header.count(";") > header.count(",") else ","
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    while True:
        number = reader.line_num + 1
        cells = next(reader, None)
        if cells is None:
            return
        yield number, cells


def _xml(package, path):
    info = package.getinfo(path)
    valid(info.file_size <= 4 * MAX_FILE_BYTES, "Trang tính Excel quá lớn.")
    raw = package.read(info)
    valid(b"<!DOCTYPE" not in raw.upper().replace(b"\0", b""), "XML trong tệp Excel không hợp lệ.")
    return ET.fromstring(raw)


def _excel_rows(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as package:
        workbook = _xml(package, "xl/workbook.xml")
        props = workbook.find(NS + "workbookPr")
        uses_1904 = props is not None and props.get("date1904") in ("1", "true")
        sheet = workbook.find(f"{NS}sheets/{NS}sheet")
        valid(sheet is not None, "Excel chưa có trang tính.")
        relations = _xml(package, "xl/_rels/workbook.xml.rels")
        target = next((item.get("Target") for item in relations if item.get("Id") == sheet.get(REL_ID)
                       and item.get("Type", "").endswith("/worksheet") and item.get("TargetMode") != "External"), None)
        valid(bool(target), "Không tìm thấy trang tính đầu trong tệp Excel.")
        path = posixpath.normpath(target.lstrip("/") if target.startswith("/") else posixpath.join("xl", target))
        valid(path.startswith("xl/"), "Đường dẫn trang tính Excel không hợp lệ.")
        shared = []
        if "xl/sharedStrings.xml" in package.namelist():
            shared = [_excel_text(node) for node in _xml(package, "xl/sharedStrings.xml")]
        for row in _xml(package, path).findall(f"{NS}sheetData/{NS}row"):
            number = int(row.attrib["r"])
            cells = []
            for cell in row.findall(NS + "c"):
                match = CELL_REF.fullmatch(cell.attrib["r"])
                valid(match and int(match[2]) == number, "Địa chỉ ô Excel không hợp lệ.")
                column = 0
                for letter in match[1]:
                    column = column * 26 + ord(letter) - ord("A") + 1
                value = _excel_value(cell, shared, uses_1904)
                if value is None:
                    continue
                valid(column <= 32, "Tệp có dữ liệu ngoài phạm vi 32 cột.")
                cells.extend([None] * max(0, column - len(cells)))
                cells[column - 1] = value
            yield number, cells


def _excel_text(node):
    return "".join(item.text or "" for item in node.iter(NS + "t"))


class ExcelNumber(str):
    """Giữ giá trị gốc để diễn giải ngày Excel theo loại cột trong mẫu."""
    def __new__(cls, value, uses_1904):
        number = super().__new__(cls, value)
        number.uses_1904 = uses_1904
        return number

    def as_date(self):
        serial = int(self)
        valid(self.uses_1904 or serial != 60, "Ngày 29/02/1900 không hợp lệ.")
        epoch = date(1904, 1, 1) if self.uses_1904 else date(1899, 12, 31 if serial < 60 else 30)
        return (epoch + timedelta(days=serial)).isoformat()


def _excel_value(cell, shared, uses_1904):
    if cell.find(NS + "f") is not None:
        return CellError("Nhập giá trị thay cho công thức.")
    kind = cell.get("t", "n")
    if kind == "inlineStr":
        return _excel_text(cell)
    value = cell.findtext(NS + "v")
    if value is None:
        return None
    if kind == "s":
        index = int(value)
        valid(0 <= index < len(shared), "Chuỗi Excel không hợp lệ.")
        return shared[index]
    if kind == "n":
        return ExcelNumber(value, uses_1904)
    if kind in {"e", "b"}:
        return CellError("Ô phải chứa dữ liệu văn bản, số hoặc ngày hợp lệ.")
    return value[:10] if kind == "d" else value


class CellError(str):
    pass
