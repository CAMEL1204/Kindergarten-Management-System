"""docs/testing/ma-tran-kiem-thu.md phải khớp test đang có: tên test, mã UC, mã quy tắc và số ca tổng kết (tiêu chí 5.1)."""
import ast
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATRIX = (ROOT / "docs/testing/ma-tran-kiem-thu.md").read_text(encoding="utf-8")
TECHNIQUES = ("Phân vùng tương đương", "Phân tích biên", "Chuyển trạng thái", "Ngoại lệ")
MEMBERS = ("TV1", "TV2")
TARGET = re.compile(r"`(test_\w+)` ở \[[\w.]+\]\(\.\./\.\./(tests/[\w/]+\.py)\)")


def cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


CASES = [cells(line) for line in MATRIX.splitlines() if line.startswith("| TC-")]
SUMMARY = {row[0].split(" (")[0]: row[1:] for row in map(cells, MATRIX.split("## 5.")[1].splitlines()) if len(row) == 3}


class TestMatrix(unittest.TestCase):
    def test_every_listed_test_exists_exactly_once(self):
        defined = {}
        for number, *_, target in CASES:
            with self.subTest(case=number):
                name, path = TARGET.fullmatch(target).groups()
                if path not in defined:
                    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
                    defined[path] = Counter(node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef))
                self.assertEqual(defined[path][name], 1)

    def test_codes_exist_in_the_documents(self):
        rules = {code for path in (ROOT / "docs/survey").glob("0*.md")
                 for code in re.findall(r"^\| (QT-[A-Z]+-\d+) \|", path.read_text(encoding="utf-8"), re.MULTILINE)}
        use_cases = {path.name[:5].upper() for path in (ROOT / "docs/analysis/use-cases").glob("uc-*.md")}
        for number, _, codes, technique, expected, _ in CASES:
            with self.subTest(case=number):
                self.assertLessEqual(set(codes.split(", ")), rules | use_cases)
                self.assertIn(technique, TECHNIQUES)
                self.assertTrue(expected)
        self.assertEqual([code for code, times in Counter(case[0] for case in CASES).items() if times > 1], [])

    def test_quota_and_summary_per_member(self):
        for column, member in enumerate(MEMBERS):
            unit = [case for case in CASES if case[1] == member and "/unit/" in case[5]]
            mocked = [case[0] for case in unit if case[4].startswith("Giả lập")]
            techniques = Counter(case[3] for case in unit)
            with self.subTest(member=member):
                self.assertGreaterEqual(len(unit), 9)
                self.assertGreaterEqual(len(mocked), 2)
                self.assertEqual(set(techniques), set(TECHNIQUES))
                self.assertEqual(SUMMARY["Ca đơn vị"][column], str(len(unit)))
                self.assertEqual(SUMMARY["Ca giả lập phân hệ kia"][column], f"{len(mocked)}: {', '.join(mocked)}")
                for technique in TECHNIQUES:
                    self.assertEqual(SUMMARY[technique][column], str(techniques[technique]))


if __name__ == "__main__":
    unittest.main()
