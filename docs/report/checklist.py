"""Điền phiếu tự đánh giá (trang tính Nhóm 02 người) và in ra checklist.pdf.

Số trang minh chứng lấy từ nhãn sec:<mã> và end:<mã> của báo cáo vừa dịch. Phiếu gốc ở thư mục gốc của
kho được giữ nguyên, bản đã điền là phieu-tu-danh-gia.xlsx. Mức chữ và minh chứng sửa tại ENTRIES.
"""
import re
import shutil
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "Checklist_BTL_HTTTQL_v2026 (1).xlsx"
FILLED = HERE / "phieu-tu-danh-gia.xlsx"
SHEET = "Nhóm 02 người"

# mã: (mức, đã tự kiểm, tệp hoặc lớp, chỉ số). Dòng của mỗi tiêu chí là 10 trở đi, theo đúng thứ tự.
ENTRIES = {
    "1.1": ("A", "X", "bfd-toan-he-thong.md; api-ui.js; http_server.py",
            "BFD 7 nhánh (4/3); 18 UC (11/7), 5 liên PH; 14 form (8/6); 6 vai trò, 84 cặp vai trò–màn hình đã gọi thử"),
    "1.2": ("A", "X", "[TV1] tv1/data/metrics.py; [TV2] tv2/data/reports.py; exporters.py",
            "8 form M-D (3/5); 5 báo cáo (3/2) + 1 tổng hợp; khớp 5/5 số tính tay; Excel, CSV, in PDF"),
    "1.3": ("A", "X", "seed_demo*.sql; build_demo_db.py; doi-chung-bao-cao.md",
            "1.352 dòng (717/635), phủ 60/60 bảng, 3 kỳ thu, 0 lỗi khóa ngoại"),
    "1.4": ("B", "X", "README.md; docs/video/video-demo.mp4; git log, git blame",
            "Chạy bản sao sạch 12,2 giây; 109+ commit, 8 PR; src/ 42%/58%. Commit dồn 5 ngày đầu"),
    "2.1": ("A", "X", "base.css; api-ui.js; FieldSpec (commands.py)",
            "14/14 màn hình chung một khung; kiểm tra ở form, khai báo, domain, CSDL"),
    "2.2": ("A", "X", "errors.py; Database.transaction; PasswordHasher",
            "1 cây ngoại lệ, 0 except rỗng; scrypt; 0 lỗi máy chủ trên 513 yêu cầu; 5 test rollback"),
    "2.3": ("A", "X", "appsettings.json; test_query_count.py",
            "Trung vị 6–26 ms mỗi màn hình; số câu SQL không tăng theo số trẻ; dựng CSDL 0,6 giây"),
    "2.4": ("B", "X", "src/tv1, src/tv2, src/shared; screen-map.md",
            "219 lớp, 1.153 hàm, trung vị 3 dòng/hàm. Tên màn hình dùng mh-NN thay frm_"),
    "3.1": ("B", "X", "docs/survey; traceability.md",
            "9 nghiệp vụ 4W+1H, 8 biểu mẫu, 43 chức năng ánh xạ đủ. Biểu mẫu là mô phỏng"),
    "3.2": ("B", "X", "tv1/domain, tv2/domain; erd-he-thong.md",
            "48 thực thể, 75 lớp domain (39/36), 3 liên kết n–n có thuộc tính"),
    "3.3": ("A", "X", "[TV1] ClassCapacity, DailyAttendance; [TV2] TripRecord, MealReconciliation",
            "55 quy tắc, nêu 12 (4/4 và 4 liên PH); gọi vượt giao diện nhận 403"),
    "4.1": ("A", "X", "uml-lop-he-thong.png; schema_sqlite.sql",
            "UML 51 lớp khớp mã, đủ 6 quan hệ; 60 bảng 3NF, 165 khóa ngoại, 45 khóa nối hai PH"),
    "4.2": ("A", "X", "so-do-hanh-vi.md; [TV1] HV-03, 04, 05; [TV2] HV-01, 02, 06",
            "6 sơ đồ (4 tuần tự xuyên PH + 2 trạng thái); 3 call stack thật khớp 100%; 11 chuyển bị cấm"),
    "4.3": ("A", "X", "so-do-goi.md; src/views; test_architecture.py",
            "0 vòng trên 79 module và mức gói; tách views khỏi presentation; 0 import tv1–tv2; 0 SQL trong lõi"),
    "4.4": ("A", "X", "immutable.py; ApprovalWorkflow; ReportMetric; AdjustmentVoucher",
            "30 lớp bất biến, 4 cây đa hình, 0 rẽ nhánh theo loại; chỉ tiêu TV1 chạy qua khung báo cáo TV2"),
    "4.5": ("A", "X", "contracts.py; events.py; AppScope (app.py)",
            "15 hợp đồng, 1 sự kiện, 14 view công bố; mọi dịch vụ nhận hợp đồng qua __init__"),
    "4.6": ("A", "X", "approval.py; events.py; [TV1] EnrollmentDirectory; [TV2] VoucherFactory",
            "6 mẫu GoF đủ 3 nhóm; 3 cầu nối TV1–TV2; thử mở rộng 3 lớp mới với 0 dòng sửa mã cũ"),
    "5.1": ("A", "X", "ma-tran-kiem-thu.md; tests/unit (gồm test_tv1_menus_opening_services.py)",
            "61 ca ma trận (26/25); 181 unit test không cần DB; 100% mock chéo dùng create_autospec"),
    "5.2": ("A", "X", "tests/integration; test_45_sample_month.py",
            "127 test; 3 ca rollback xuyên PH; 5/5 báo cáo khớp tính tay; RBAC 13 vai trò × 14 màn hình"),
    "5.3": ("B", None, "tests/; phần trực tiếp chờ vấn đáp",
            "321/321 đạt; bắt 9/9 lỗi tiêm thử (100%). Chờ thao tác gỡ lỗi và hỏi chéo trực tiếp"),
}
OWNER = "[TV1][TV2]"

VOLUME = ("TỰ KÊ KHAI KHỐI LƯỢNG (Nhóm 2 SV điền): BFD cấp 2: 7 nhánh (TV1: 4/TV2: 3) | UC: 18 (5 liên PH) | "
          "Form NV: 14 (8 M-D) | Báo cáo: 6 | Entity/UML: 75/51 lớp | Bảng 3NF: 60 (45 FK nối) | Quy tắc: 55 | "
          "GoF: 6 mẫu (cầu nối: Observer, Strategy, Template Method) | Seed: 1.352 dòng | "
          "Tests: 181 Unit + 127 Int | Git: 109+ commits (TV1: 54% / TV2: 46%)")


def config(name):
    text = (HERE / "config.tex").read_text(encoding="utf-8")
    return re.search(r"\\newcommand\{\\" + name + r"\}\{(.*)\}", text)[1]


def evidence(code, labels):
    _, _, files, numbers = ENTRIES[code]
    first, last = labels["sec:" + code], labels["end:" + code]
    pages = f"Tr.{first}" if first == last else f"Tr.{first}–{last}"
    return f"{OWNER} {pages} | {files} | {numbers}"


def write_cells(sheet, labels):
    sheet.Range("A4").Value = (
        f"Mã nhóm: {config('ReportGroup')}   Tên đề tài: Hệ thống thông tin quản lý trường mầm non   "
        f"TV1 (MSSV – Họ tên): {config('StudentOneID')} – {config('StudentOne')}   "
        f"TV2 (MSSV – Họ tên): {config('StudentTwoID')} – {config('StudentTwo')}   "
        "Git: github.com/CAMEL1204/Kindergarten-Management-System")
    sheet.Range("A5").Value = VOLUME
    for row, code in enumerate(ENTRIES, 10):
        if str(sheet.Range(f"A{row}").Text) != code:
            raise SystemExit(f"Dòng {row} của phiếu không phải tiêu chí {code}.")
        grade, checked, *_ = ENTRIES[code]
        sheet.Range(f"E{row}").Value = grade
        sheet.Range(f"G{row}").Value = checked
        sheet.Range(f"H{row}").Value = evidence(code, labels)


def page(sheet, area, orientation):
    setup = sheet.PageSetup
    setup.PrintArea, setup.Orientation, setup.PaperSize = area, orientation, 9
    setup.Zoom = False
    setup.FitToPagesWide = setup.FitToPagesTall = 1
    setup.LeftMargin = setup.RightMargin = 20
    setup.TopMargin = setup.BottomMargin = 18
    setup.HeaderMargin = setup.FooterMargin = 8
    setup.CenterHorizontally = True
    setup.CenterFooter = setup.CenterHeader = setup.LeftFooter = setup.RightFooter = ""


def lines(text, width):
    """Số dòng ước lượng khi ngắt chữ cỡ 11 trong cột rộng width."""
    return -(-len(str(text or "")) // int(width * .98))


def print_front(sheet):
    """Trang 1: cột A đến H, chia lại cột và dòng để chữ lớn nhất có thể trên một trang A4."""
    for row, height in ((4, 34), (5, 50)):
        sheet.Range(f"A{row}:N{row}").UnMerge()
        sheet.Range(f"A{row}:H{row}").Merge()
        sheet.Range(f"A{row}").WrapText = True
        sheet.Rows(row).RowHeight = height
        sheet.Range(f"A{row}").Font.Size = 11.5
    widths = dict(zip("ABCDEFGH", (5, 11, 14, 80, 7.5, 7.5, 6.5, 58)))
    for column, width in widths.items():
        sheet.Columns(column).ColumnWidth = width
    sheet.Range("A9:H36").Font.Size = 11
    for row in range(10, 30):
        cell = sheet.Range(f"H{row}")
        cell.WrapText, cell.HorizontalAlignment, cell.VerticalAlignment = True, -4131, -4108
        count = max(lines(sheet.Range(f"D{row}").Value, widths["D"]), lines(cell.Value, widths["H"]))
        sheet.Rows(row).RowHeight = max(count, 4) * 14.2 + 5
    for row in range(6, 9):
        sheet.Rows(row).RowHeight = 3
    sheet.Rows(9).RowHeight = 46
    for row in range(30, 37):
        sheet.Rows(row).RowHeight = 24
    sheet.Rows(33).RowHeight = 32
    if sheet.Range("A30").Value == "9r":  # Chữ gõ nhầm trong phiếu gốc.
        sheet.Range("A30").Value = "TỔNG ĐIỂM THỰC TÍNH (Chưa áp cổng) / 10.00"
    page(sheet, "$A$2:$H$36", 1)


def print_back(sheet):
    """Trang 2: bảng đối chiếu hai chiều và bảng tổng hợp điểm."""
    sheet.Range("A4:N5").UnMerge()
    sheet.Range("A4:A5").ClearContents()
    for row in (4, 5, 6, 7, 8):
        sheet.Rows(row).Hidden = True
    widths = dict(zip("JKLMN", (9, 38, 44, 62, 38)))
    for column, width in widths.items():
        sheet.Columns(column).ColumnWidth = width
    sheet.Range("J9:N44").Font.Size = 11
    for row in range(10, 30):
        count = max(lines(sheet.Range(f"{column}{row}").Value, widths[column]) for column in "KLMN")
        sheet.Rows(row).RowHeight = max(count, 3) * 14.2 + 5
    for row in range(30, 45):
        sheet.Rows(row).RowHeight = 32
    page(sheet, "$J$2:$N$44", 1)


def fill_via_powershell(labels):
    """Dự phòng khi không cài pywin32: điều khiển Excel COM qua PowerShell của Windows."""
    import json
    import subprocess
    folder = Path(tempfile.mkdtemp(prefix="kms-phieu-"))
    work = folder / "phieu.xlsx"
    shutil.copyfile(SOURCE, work)
    payload = {
        "work": str(work),
        "filled": str(FILLED),
        "sheet": SHEET,
        "a4": (
            f"Mã nhóm: {config('ReportGroup')}   Tên đề tài: Hệ thống thông tin quản lý trường mầm non   "
            f"TV1 (MSSV – Họ tên): {config('StudentOneID')} – {config('StudentOne')}   "
            f"TV2 (MSSV – Họ tên): {config('StudentTwoID')} – {config('StudentTwo')}   "
            "Git: github.com/CAMEL1204/Kindergarten-Management-System"
        ),
        "a5": VOLUME,
        "rows": [
            {"row": row, "code": code, "grade": ENTRIES[code][0], "checked": ENTRIES[code][1],
             "evidence": evidence(code, labels)}
            for row, code in enumerate(ENTRIES, 10)
        ],
        "truoc_xlsx": str(folder / "truoc.xlsx"),
        "truoc_pdf": str(folder / "truoc.pdf"),
        "sau_xlsx": str(folder / "sau.xlsx"),
        "sau_pdf": str(folder / "sau.pdf"),
    }
    cfg = folder / "data.json"
    cfg.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    ps1 = folder / "run.ps1"
    ps1.write_bytes(b"\xef\xbb\xbf" + r'''
$ErrorActionPreference = 'Stop'
$data = Get-Content -Raw -Encoding UTF8 $args[0] | ConvertFrom-Json
function Set-Page($sheet, $area) {
    $s = $sheet.PageSetup
    $s.PrintArea = $area; $s.Orientation = 1; $s.PaperSize = 9
    $s.Zoom = $false; $s.FitToPagesWide = 1; $s.FitToPagesTall = 1
    $s.LeftMargin = 20; $s.RightMargin = 20; $s.TopMargin = 18; $s.BottomMargin = 18
    $s.HeaderMargin = 8; $s.FooterMargin = 8; $s.CenterHorizontally = $true
    $s.CenterFooter = ''; $s.CenterHeader = ''; $s.LeftFooter = ''; $s.RightFooter = ''
}
function Est-Lines($text, $w) {
    $len = if ($null -eq $text) { 0 } else { ([string]$text).Length }
    $den = [int]($w * 0.98)
    if ($den -le 0) { $den = 1 }
    return [int][Math]::Ceiling($len / $den)
}
$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false; $excel.DisplayAlerts = $false
$resize = $excel.MapPaperSize; $excel.MapPaperSize = $false
try {
    $book = $excel.Workbooks.Open($data.work)
    $sheet = $book.Worksheets.Item($data.sheet)
    $sheet.Range('A4').Value2 = $data.a4
    $sheet.Range('A5').Value2 = $data.a5
    foreach ($r in $data.rows) {
        if ([string]$sheet.Range("A$($r.row)").Text -ne $r.code) {
            throw "Dòng $($r.row) của phiếu không phải tiêu chí $($r.code)."
        }
        $sheet.Range("E$($r.row)").Value2 = $r.grade
        if ($null -ne $r.checked) { $sheet.Range("G$($r.row)").Value2 = $r.checked } else { $sheet.Range("G$($r.row)").ClearContents() | Out-Null }
        $sheet.Range("H$($r.row)").Value2 = $r.evidence
    }
    $sheet.Activate() | Out-Null
    $excel.Calculate()
    $total = $sheet.Range('F30').Value2
    $final = $sheet.Range('F34').Value2
    $g1 = $sheet.Range('E31').Value2; $g2 = $sheet.Range('E32').Value2
    $book.Save(); $book.Close($false)
    Copy-Item -Force $data.work $data.filled

    Copy-Item -Force $data.work $data.truoc_xlsx
    $book = $excel.Workbooks.Open($data.truoc_xlsx)
    $sheet = $book.Worksheets.Item($data.sheet)
    foreach ($pair in @(@(4,34), @(5,50))) {
        $rn = $pair[0]; $rh = $pair[1]
        $sheet.Range("A${rn}:N${rn}").UnMerge()
        $sheet.Range("A${rn}:H${rn}").Merge()
        $sheet.Range("A${rn}").WrapText = $true
        $sheet.Range("${rn}:${rn}").RowHeight = [double]$rh
        $sheet.Range("A${rn}").Font.Size = 11.5
    }
    $w1 = @{A=5;B=11;C=14;D=80;E=7.5;F=7.5;G=6.5;H=58}
    foreach ($k in $w1.Keys) { $sheet.Range("${k}:${k}").ColumnWidth = [double]$w1[$k] }
    $sheet.Range('A9:H36').Font.Size = 11
    for ($rn = 10; $rn -lt 30; $rn++) {
        $cell = $sheet.Range("H$rn")
        $cell.WrapText = $true; $cell.HorizontalAlignment = -4131; $cell.VerticalAlignment = -4108
        $c1 = Est-Lines $sheet.Range("D$rn").Value2 $w1['D']
        $c2 = Est-Lines $cell.Value2 $w1['H']
        $cnt = [Math]::Max([Math]::Max($c1, $c2), 4)
        $sheet.Range("${rn}:${rn}").RowHeight = [double]($cnt * 14.2 + 5)
    }
    for ($rn = 6; $rn -lt 9; $rn++) { $sheet.Range("${rn}:${rn}").RowHeight = 3.0 }
    $sheet.Range("9:9").RowHeight = 46.0
    for ($rn = 30; $rn -lt 37; $rn++) { $sheet.Range("${rn}:${rn}").RowHeight = 24.0 }
    $sheet.Range("33:33").RowHeight = 32.0
    if ($sheet.Range('A30').Value2 -eq '9r') {
        $sheet.Range('A30').Value2 = 'TỔNG ĐIỂM THỰC TÍNH (Chưa áp cổng) / 10.00'
    }
    Set-Page $sheet '$A$2:$H$36'
    $sheet.ExportAsFixedFormat(0, $data.truoc_pdf)
    $book.Close($false)

    Copy-Item -Force $data.work $data.sau_xlsx
    $book = $excel.Workbooks.Open($data.sau_xlsx)
    $sheet = $book.Worksheets.Item($data.sheet)
    $sheet.Range('A4:N5').UnMerge()
    $sheet.Range('A4:A5').ClearContents() | Out-Null
    foreach ($rn in @(4,5,6,7,8)) { $sheet.Range("${rn}:${rn}").EntireRow.Hidden = $true }
    $w2 = @{J=9;K=38;L=44;M=62;N=38}
    foreach ($k in $w2.Keys) { $sheet.Range("${k}:${k}").ColumnWidth = [double]$w2[$k] }
    $sheet.Range('J9:N44').Font.Size = 11
    for ($rn = 10; $rn -lt 30; $rn++) {
        $cnt = 3
        foreach ($col in @('K','L','M','N')) {
            $c = Est-Lines $sheet.Range("$col$rn").Value2 $w2[$col]
            if ($c -gt $cnt) { $cnt = $c }
        }
        $sheet.Range("${rn}:${rn}").RowHeight = [double]($cnt * 14.2 + 5)
    }
    for ($rn = 30; $rn -lt 45; $rn++) { $sheet.Range("${rn}:${rn}").RowHeight = 32.0 }
    Set-Page $sheet '$J$2:$N$44'
    $sheet.ExportAsFixedFormat(0, $data.sau_pdf)
    $book.Close($false)
    Write-Output "OK|$total|$final|$g1|$g2"
} finally {
    $excel.MapPaperSize = $resize
    $excel.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel) | Out-Null
}
'''.encode("utf-8"))
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1), str(cfg)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", check=True,
        )
        merge([folder / "truoc.pdf", folder / "sau.pdf"], HERE / "checklist.pdf", folder)
        line = next((l for l in res.stdout.splitlines() if l.startswith("OK|")), "")
        if line:
            _, total, final, g1, g2 = line.split("|")
            print(f"Phiếu: {total} điểm thô, chốt {final}, cổng ({g1}, {g2}).")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def fill(labels):
    try:
        import win32com.client
        excel = win32com.client.DispatchEx("Excel.Application")
    except Exception as error:
        try:
            fill_via_powershell(labels)
            return
        except Exception as ps_error:  # Máy không có Excel: giữ phiếu đã in lần trước.
            print("Bỏ qua bước điền phiếu, không mở được Excel:", error, "/", ps_error)
            return
    excel.Visible = excel.DisplayAlerts = False
    resize, excel.MapPaperSize = excel.MapPaperSize, False  # giữ đúng khổ A4
    folder = Path(tempfile.mkdtemp(prefix="kms-phieu-"))
    parts = []
    try:
        work = folder / "phieu.xlsx"
        shutil.copyfile(SOURCE, work)
        book = excel.Workbooks.Open(str(work))
        sheet = book.Worksheets(SHEET)
        write_cells(sheet, labels)
        sheet.Activate()
        excel.Calculate()
        total, final = sheet.Range("F30").Value, sheet.Range("F34").Value
        gates = sheet.Range("E31").Value, sheet.Range("E32").Value
        book.Save()
        book.Close(False)
        shutil.copyfile(work, FILLED)
        for name, layout in (("truoc", print_front), ("sau", print_back)):
            copy = folder / f"{name}.xlsx"
            shutil.copyfile(work, copy)
            book = excel.Workbooks.Open(str(copy))
            sheet = book.Worksheets(SHEET)
            layout(sheet)
            target = folder / f"{name}.pdf"
            sheet.ExportAsFixedFormat(0, str(target))
            book.Close(False)
            parts.append(target)
    finally:
        excel.MapPaperSize = resize
        excel.Quit()
    merge(parts, HERE / "checklist.pdf", folder)
    shutil.rmtree(folder, ignore_errors=True)
    print(f"Phiếu: {total} điểm thô, chốt {final}, cổng {gates}.")


def merge(parts, target, folder):
    """Ghép hai trang bằng pdfLaTeX để không cần thêm thư viện PDF."""
    import subprocess
    body = "".join(rf"\includepdf[pages=-,fitpaper=true]{{{part.name}}}" for part in parts)
    (folder / "ghep.tex").write_text(r"\documentclass[a4paper]{article}\usepackage{pdfpages}\begin{document}" + body
                                     + r"\end{document}", encoding="ascii")
    subprocess.run(["pdflatex", "-interaction=batchmode", "-halt-on-error", "ghep.tex"], cwd=folder, check=True,
                   capture_output=True)
    target.write_bytes((folder / "ghep.pdf").read_bytes())
