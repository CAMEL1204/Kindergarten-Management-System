"""Dựng báo cáo PDF: trích mã từ kho, vẽ sơ đồ tuần tự và biểu đồ lớp, điền phiếu tự đánh giá, dịch LaTeX.

    python -X utf8 docs/report/build.py            # dựng đủ
    python -X utf8 docs/report/build.py --draft    # chỉ dịch LaTeX, không mở Excel

Cần pdfLaTeX (MiKTeX), Python 3 với openpyxl, pygments. Bước điền phiếu dùng Microsoft Excel để
tính công thức và in ra PDF; máy không có Excel thì giữ nguyên checklist.pdf đang có.
"""
import ast
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

# Tên đoạn: (tệp, dòng bắt đầu, dòng kết thúc). Tìm theo nội dung nên không lệch khi tệp thêm bớt dòng.
SNIPPETS = {
    "approval": ("src/shared/approval.py", "    def decide(self, actor", '        return {"id": record["id"]}'),
    "transaction": ("src/infrastructure/database.py", "    @contextmanager", "            connection.close()"),
    "identifier": ("src/infrastructure/database.py", "def _identifier(name)", "    return name"),
    "run_action": ("src/app.py", "    def run_action(self", "            result = handler(actor, spec.clean(data))"),
    "scope": ("src/app.py", "        self.handoff = handoff.HandoffService(", "        freshness.subscribe(self.events)"),
    "publish": ("src/shared/events.py", "    def publish(self, event)", "                    handler(event)"),
    "refresh": ("src/tv2/services/reports.py", "    def refresh(self, event=None)", "        events.subscribe(SourceDataChanged, self.refresh)"),
    "metric": ("src/shared/contracts.py", "class ReportMetric(ABC)", "tính cả hai đầu"),
    "recorder": ("src/shared/contracts.py", "class AttendanceRecorder(ABC)", None),
    "trip": ("src/tv2/services/handoff.py", "        self.attendance.ensure_class_day(placement", '        return {"id": key}'),
    "evaluate": ("src/tv1/domain/attendance.py", '        arrived = trip["luc_thuc_te"]', "        }"),
    "lockable": ("src/tv1/domain/attendance.py", "    def ensure_lockable(self)", "Ngày đã khóa"),
    "capacity": ("src/tv1/domain/placement.py", "class ClassCapacity", "Lớp sẽ vượt trần"),
    "basis": ("src/tv2/domain/handoff.py", "    def ensure_basis(self", "Lượt đón chỉ chọn"),
    "meal": ("src/tv2/domain/billing.py", "        self.planned_days = planned_days", "        self.estimate, self.settled"),
    "factory": ("src/tv2/domain/payments.py", "class VoucherFactory", "        return voucher_type()"),
    "hash": ("src/tv1/domain/accounts.py", "    def hash(self, password)", '        return f"{self.PREFIX}$'),
    "immutable": ("src/shared/immutable.py", "    def __setattr__(self", "    return cls"),
    "rollback_test": ("tests/integration/test_tv2_integration.py", "    def test_trip_rolls_back_when_attendance_contract_fails", "NGAY_LOP\"), days)"),
    "exporter": ("src/infrastructure/exporters.py", "class TableExporter(ABC)", '        """Sinh nội dung tệp."""'),
}


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


def snippets():
    from pygments import highlight
    from pygments.formatters import LatexFormatter
    from pygments.lexers import PythonLexer
    write(HERE / "code/style.tex", LatexFormatter(style="bw").get_style_defs())
    for name, (file, first, last) in SNIPPETS.items():
        source = (ROOT / file).read_text(encoding="utf-8")
        lines = source.split("\n")
        start = next(i for i, line in enumerate(lines) if line.startswith(first))
        if last is None:
            node = next(n for n in ast.parse(source).body if getattr(n, "lineno", 0) == start + 1)
            end = node.end_lineno
        else:
            end = next(i for i in range(start, len(lines)) if last in lines[i]) + 1
        body = lines[start:end]
        while lines[end - 1].count("(") and "\n".join(body).count("(") > "\n".join(body).count(")"):
            body.append(lines[end])
            end += 1
        indent = min(len(line) - len(line.lstrip()) for line in body if line.strip())
        code = "\n".join(line[indent:] for line in body)
        formatter = LatexFormatter(style="bw", linenos=True, linenostart=start + 1, verboptions=r"numbers=left")
        # Tên tệp và số dòng ghi ngay trên khung mã.
        write(HERE / f"code/{name}.tex", rf"\noindent{{\footnotesize\ttfamily {file.replace('_', chr(92) + '_')}, dòng {start + 1}--{end}}}\par\nopagebreak"
              + "\n" + highlight(code, PythonLexer(), formatter))


# ---- Sơ đồ tuần tự: đọc Mermaid trong docs/design/so-do-hanh-vi.md rồi vẽ bằng TikZ ----
TEX = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}"}


def tex(text):
    return "".join(TEX.get(c, c) for c in text)


def two_lines(name):
    words = re.findall(r"[A-Z][a-z]+|[^A-Z]+", name) if " " not in name else name.split()
    if len(words) < 2 or len(name) < 10:
        return tex(name)
    cut = min(range(1, len(words)), key=lambda k: abs(sum(map(len, words[:k])) - sum(map(len, words[k:]))))
    glue = " " if " " in name else ""
    return tex(glue.join(words[:cut])) + r"\\" + tex(glue.join(words[cut:]))


def sequence(source, width=16.6, step=0.5):
    people, group, order, body, y, number, blocks = {}, None, [], [], 0.0, 0, []
    rows = [line.strip() for line in source.split("\n") if line.strip()]
    for line in rows:
        if line.startswith("box "):
            group = line[4:].strip()
        elif line == "end" and group and not body and not blocks:
            group = None
        else:
            found = re.match(r"(?:participant|actor) (\w+) as (.+)", line)
            if found:
                people[found[1]] = (found[2], group)
                order.append(found[1])
            elif order and line != "autonumber":
                body.append(line)
    gap = width / len(order)
    x = {key: gap * (i + 0.5) for i, key in enumerate(order)}
    out = []
    for line in body:
        message = re.match(r"(\w+)(-->>|->>)(\w+): (.+)", line)
        note = re.match(r"Note over (\w+): (.+)", line)
        block = re.match(r"(alt|opt|loop|else)\s*(.*)", line)
        if message:
            a, arrow, b, text = message.groups()
            number += 1
            y -= step
            style = "seqreply" if arrow == "-->>" else "seqcall"
            label = rf"\textbf{{{number}}}~{tex(text)}"
            if a == b:
                out.append(rf"\draw[seqcall] ({x[a]:.2f},{y + .06:.2f}) -- ++(.28,0) -- ++(0,-.16) -- ++(-.28,0);")
                anchor, px = ("west", x[a] + .34) if x[a] < width * .62 else ("east", x[a] - .08)
                out.append(rf"\node[seqtext,anchor={anchor}] at ({px:.2f},{y - .02:.2f}) {{{label}}};")
            else:
                out.append(rf"\draw[{style}] ({x[a]:.2f},{y:.2f}) -- ({x[b]:.2f},{y:.2f});")
                left, right = sorted((x[a], x[b]))
                if (left + right) / 2 < width * .6:
                    out.append(rf"\node[seqtext,anchor=south west] at ({left + .06:.2f},{y + .015:.2f}) {{{label}}};")
                else:
                    out.append(rf"\node[seqtext,anchor=south east] at ({right - .06:.2f},{y + .015:.2f}) {{{label}}};")
        elif note:
            y -= step
            px = x[note[1]]
            anchor, px = ("west", max(.05, px - .8)) if px < width * .6 else ("east", px + .8)
            out.append(rf"\node[seqnote,anchor={anchor}] at ({px:.2f},{y:.2f}) {{{tex(note[2])}}};")
        elif block and block[1] != "else":
            y -= step * .8
            inset = .08 * (len(blocks) + 1)
            blocks.append((y + .2, inset))
            out.append(rf"\node[seqtag,anchor=north west] at ({inset:.2f},{y + .2:.2f}) {{{block[1]}}};")
            out.append(rf"\node[seqguard,anchor=west] at ({inset + .62:.2f},{y + .04:.2f}) {{[{tex(block[2])}]}};")
            y -= .1
        elif block:
            y -= step * .75
            _, inset = blocks[-1]
            out.append(rf"\draw[seqframe,dashed] ({inset:.2f},{y + .2:.2f}) -- ({width - inset:.2f},{y + .2:.2f});")
            out.append(rf"\node[seqguard,anchor=west] at ({inset + .62:.2f},{y + .02:.2f}) {{[{tex(block[2] or 'ngược lại')}]}};")
            y -= .1
        elif line == "end" and blocks:
            top, inset = blocks.pop()
            y -= .2
            out.append(rf"\draw[seqframe] ({inset:.2f},{top:.2f}) rectangle ({width - inset:.2f},{y:.2f});")
    y -= .3
    head = []
    for key in order:
        name, side = people[key]
        fill = {"TV1": "tvmot", "TV2": "tvhai"}.get(side, "chung" if key in ("EB", "App") else "nenxam")
        head.append(rf"\draw[seqlife] ({x[key]:.2f},-.05) -- ({x[key]:.2f},{y:.2f});")
        head.append(rf"\node[seqhead,fill={fill},text width={gap - .16:.2f}cm] at ({x[key]:.2f},.32) {{{two_lines(name)}}};")
    return "\n".join([r"\begin{tikzpicture}[seqtext/.style={font=\sffamily\fontsize{5.8}{6.4}\selectfont,inner sep=.8pt,fill=white,fill opacity=.88,text opacity=1},",
                      r"seqcall/.style={-{Latex[length=1.5mm,width=1.1mm]},line width=.4pt},seqreply/.style={seqcall,dashed},",
                      r"seqlife/.style={black!45,line width=.3pt,dash pattern=on 1.6pt off 1.4pt},seqframe/.style={black!60,line width=.4pt},",
                      r"seqtag/.style={draw=black!60,fill=nenxam,font=\sffamily\bfseries\fontsize{5.6}{6}\selectfont,inner sep=1.3pt},",
                      r"seqguard/.style={font=\sffamily\itshape\fontsize{5.8}{6.4}\selectfont,inner sep=.8pt,fill=white},",
                      r"seqnote/.style={draw=black!40,fill=chung,font=\sffamily\fontsize{5.6}{6.2}\selectfont,inner sep=1.6pt},",
                      r"seqhead/.style={draw=black!70,align=center,font=\sffamily\bfseries\fontsize{5.6}{6.3}\selectfont,inner sep=1.6pt,minimum height=.62cm}]",
                      *head, *out, r"\end{tikzpicture}"])


def sequences():
    text = (ROOT / "docs/design/so-do-hanh-vi.md").read_text(encoding="utf-8")
    for code, source in re.findall(r"## (HV-\d\d)\..*?```mermaid\nsequenceDiagram\n(.*?)```", text, re.S):
        write(HERE / f"figures/{code.lower()}.tex", sequence(source))


def compile_pdf(times):
    out = Path(tempfile.gettempdir()) / "kms-report"
    for folder in ("", "frontmatter", "chapters"):
        (out / folder).mkdir(parents=True, exist_ok=True)
    for _ in range(times):
        run = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", f"-output-directory={out}", "main.tex"],
                             cwd=HERE, capture_output=True)
        if run.returncode:
            log = run.stdout.decode("utf-8", "replace")
            print(log[max(log.find("\n!"), 0):][:1500])
            sys.exit("LaTeX báo lỗi.")
    return out


def pages(out):
    """Nhãn trong báo cáo -> số trang in ở chân trang."""
    aux = (out / "main.aux").read_text(encoding="utf-8", errors="replace")
    return dict(re.findall(r"\\newlabel\{([^}]+)\}\{\{.*?\}\{(\w+)\}", aux))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    snippets()
    sequences()
    import uml
    uml.draw(write)
    draft = "--draft" in sys.argv
    out = compile_pdf(1 if "--once" in sys.argv else 2 if draft else 3)
    if not draft:
        import checklist
        checklist.fill(pages(out))
        out = compile_pdf(2)
    target = HERE / "bao-cao.pdf"
    target.write_bytes((out / "main.pdf").read_bytes())
    print("Đã dựng", target)


if __name__ == "__main__":
    main()
