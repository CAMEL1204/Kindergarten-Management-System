"""Chạy bộ test song song bằng nhiều tiến trình pytest, mỗi tiến trình một phần test và một thư mục tạm riêng.

    python tests_backend/run.py                     # toàn bộ
    python tests_backend/run.py -n 4 test_20_billing.py -k ty_le
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ElementTree
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-n", type=int, default=max(2, (os.cpu_count() or 4) // 2), help="Số tiến trình")
    parser.add_argument("-v", action="store_true", help="In lý do của từng test đỏ")
    parser.add_argument("--save", type=Path, help="Ghi kết quả từng test (mã, trạng thái, lý do) ra tệp TSV")
    parser.add_argument("-k", help="Biểu thức chọn test, như pytest -k")
    args, rest = parser.parse_known_args()
    folder = Path(tempfile.mkdtemp(prefix="kms-test-"))
    targets = [str(HERE / a) if a.startswith("test_") else a for a in rest]
    if args.k:
        targets += ["-k", args.k]
    if not any(a.startswith("test_") for a in rest):
        targets.append(str(HERE))
    started = time.time()
    processes = [subprocess.Popen(
        [sys.executable, "-I", "-X", "utf8", "-m", "pytest", *targets, "-p", "no:cacheprovider", "-q", "--tb=short",
         f"--basetemp={folder / str(i)}", f"--junitxml={folder / f'{i}.xml'}", "-o", "junit_family=xunit2"],
        env={**os.environ, "KMS_SHARD": f"{i}/{args.n}"}, cwd=HERE.parent,
        stdout=open(folder / f"{i}.log", "w", encoding="utf-8"), stderr=subprocess.STDOUT) for i in range(args.n)]
    codes = [p.wait() for p in processes]
    total, red, rows, broken = Counter(), defaultdict(list), [], []
    for i, code in enumerate(codes):
        report = folder / f"{i}.xml"
        if code not in (0, 1, 5) or not report.exists():
            broken.append((folder / f"{i}.log").read_text(encoding="utf-8")[-3000:])
            continue
        for case in ElementTree.parse(report).iter("testcase"):
            bad = next((c for c in case if c.tag in ("failure", "error", "skipped")), None)
            state = {None: "pass", "failure": "fail", "error": "error", "skipped": "skip"}[bad.tag if bad is not None else None]
            name = f"{case.get('classname').split('.')[-1]}::{case.get('name')}"
            reason = re.sub(r"\s+", " ", bad.get("message") or "")[:900] if bad is not None else ""
            total[state] += 1
            rows.append((name, state, reason))
            if state != "pass":
                red[name.split("[")[0]].append((name, reason))
    for group, items in sorted(red.items()):
        print(f"\n{group}: {len(items)} ca đỏ")
        for name, reason in items if args.v else items[:3]:
            print(f"  - {name[len(group):]} {reason[:420]}")
    for text in broken:
        print("\nTIẾN TRÌNH HỎNG:\n" + text)
    if args.save:
        args.save.write_text("\n".join("\t".join(row) for row in sorted(rows)) + "\n", encoding="utf-8")
    print(f"\nTổng {sum(total.values())}: {total['pass']} đạt, {total['fail']} đỏ, {total['error']} lỗi dựng, "
          f"{total['skip']} bỏ qua. {time.time() - started:.0f} giây, {args.n} tiến trình.")
    shutil.rmtree(folder, ignore_errors=True)
    if not rows and not broken:
        print("Không có test nào khớp.")
    return 1 if red or broken or not rows else 0


if __name__ == "__main__":
    sys.exit(main())
