"""Kiểm tra nội dung khi soạn: `python on-tap/tools/check_content.py [mã chủ đề…]`.

1. Cấu trúc bài và câu (giống lúc máy chủ khởi động).
2. Nguồn của câu về bài tập lớn còn đúng đoạn chữ trong tệp.
3. Đáp án đúng không lộ vì dài nhất.
4. Mã C# chạy thật: câu hỏi so với `expect`, bài lý thuyết so với chú thích
   `// In ra: …` hoặc `// Lỗi CS0144`. Phần sau dòng `// Main` được đặt vào hàm Main.
"""
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from ontap.data.content_files import ContentFiles, stale_sources  # noqa: E402
from ontap.domain.content import Catalog  # noqa: E402
from ontap.domain.errors import ContentError  # noqa: E402

CSC = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
BLOCK = re.compile(r"```csharp\n(.*?)```", re.S)
LONGEST_LIMIT = 0.40


def squeeze(text):
    return " ".join(text.split())


def program(code):
    declarations, _, main = code.partition("// Main\n")
    usings = "".join(re.findall(r"^using [\w. =]+;\n", declarations, re.M))
    declarations = re.sub(r"^using [\w. =]+;\n", "", declarations, flags=re.M)
    base = "".join(f"using {n};\n" for n in ("System", "System.Collections", "System.Collections.Generic")
                   if f"using {n};" not in usings)
    return f"{base}{usings}{declarations}\nclass ChuongTrinh {{ static void Main() {{\n{main}\n}} }}\n"


def run_csharp(code, folder, name):
    """Trả về mã lỗi biên dịch như `CS0144`, hoặc phần chữ in ra."""
    source, binary = Path(folder) / f"{name}.cs", Path(folder) / f"{name}.exe"
    source.write_text(program(code), encoding="utf-8-sig")
    build = subprocess.run([str(CSC), "/nologo", "/utf8output", f"/out:{binary}", str(source)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    errors = sorted(set(re.findall(r"error (CS\d+)", build.stdout)))
    if errors:
        return " ".join(errors)
    ran = subprocess.run([str(binary)], capture_output=True, text=True, errors="replace", timeout=20)
    if ran.returncode:
        crash = re.search(r"System\.[\w.]*Exception", ran.stderr)
        return squeeze(f"{ran.stdout} {crash[0] if crash else 'lỗi lúc chạy'}")
    return squeeze(ran.stdout)


def csharp_jobs(topics):
    """`(tên, mã, kết quả cần có)` của mọi đoạn kiểm được."""
    for topic in topics:
        for i, code in enumerate(BLOCK.findall(topic.lesson.text.replace("\r\n", "\n")), 1):
            printed = re.findall(r"// In ra: ?(.*)", code)
            error = re.findall(r"// Lỗi (CS\d+)", code)
            if printed or error:
                yield f"{topic.code}.md đoạn {i}", code, squeeze(" ".join(error or printed))
        for q in topic.questions:
            if q.expect:
                code = BLOCK.findall(q.prompt.replace("\r\n", "\n"))
                yield q.code, code[0] if code else "", squeeze(q.expect)


def check_csharp(topics):
    jobs = list(csharp_jobs(topics))
    if not CSC.exists():
        return [f"Không có {CSC}, chưa kiểm được {len(jobs)} đoạn C#"], 0
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(4) as pool:
        got = list(pool.map(lambda job: run_csharp(job[1][1], folder, f"p{job[0]}"), enumerate(jobs)))
    return [f"{name}: ghi {want!r}, chạy ra {real!r}" for (name, _, want), real in zip(jobs, got) if real != want], len(jobs)


def longest_share(questions):
    """Tỷ lệ câu có đáp án đúng dài hơn hẳn mọi phương án khác."""
    longest = [q.code for q in questions if len(q.options[0].text) > max(len(o.text) for o in q.options[1:])]
    return len(longest) / max(len(questions), 1), longest


def main(codes):
    sys.stdout.reconfigure(encoding="utf-8")
    files = ContentFiles(HERE / "content")
    try:
        if codes:
            topics = load_some(files, codes)
        else:
            topics = files.load().topics()
    except ContentError as error:
        print(error)
        return 1
    questions = [q for t in topics for q in t.questions]
    problems = stale_sources(Catalog([type("B", (), {"topics": topics})()]), HERE.parent)
    failed, count = check_csharp(topics)
    problems += failed
    share, longest = longest_share(questions)
    print(f"{len(topics)} chủ đề, {len(questions)} câu, {count} đoạn C# đã chạy, đáp án đúng dài nhất ở {share:.0%} số câu")
    if share > LONGEST_LIMIT:
        problems.append(f"Đáp án đúng dài nhất quá {LONGEST_LIMIT:.0%}: {', '.join(longest)}")
    print("\n".join(problems) or "Không có lỗi.")
    return bool(problems)


def load_some(files, codes):
    """Nạp riêng vài chủ đề, dùng khi các chủ đề khác chưa soạn xong."""
    tree = files._toml(files.folder / "tree.toml")
    files.lectures = {x["code"]: type("L", (), x)() for x in tree["lecture"]}
    topics = [files._topic(b["code"], t["code"], t["title"]) for b in tree["branch"] for t in b["topic"] if t["code"] in codes]
    if files.problems:
        raise ContentError(files.problems)
    return topics


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
