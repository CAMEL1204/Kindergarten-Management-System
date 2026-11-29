"""Kiểm tra kiến trúc tầng bằng cách đọc import trong mã nguồn (không cần chạy hệ thống).

- tv1 không import tv2 và ngược lại: hai phân hệ chỉ gặp nhau qua src/shared/contracts.py và src/app.py.
- domain/ thuần: không SQL, không sqlite3, không data/services/presentation.
- services/ không viết SQL và không import sqlite3.
- shared/ không phụ thuộc phân hệ nào.
"""
import ast
import re
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
SQL = re.compile(r"\b(SELECT\s+\S|INSERT\s+INTO|UPDATE\s+[A-Z_]+\s+SET|DELETE\s+FROM)\b")


def modules(folder):
    return sorted((SRC / folder).rglob("*.py"))


def imports(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.append("." * node.level + (node.module or ""))
    return names


class LayerRules(unittest.TestCase):
    def assert_no_import(self, folder, pattern, why):
        for path in modules(folder):
            for name in imports(path):
                with self.subTest(file=str(path.relative_to(SRC)), name=name):
                    self.assertIsNone(re.search(pattern, name), why)

    def test_subsystems_do_not_import_each_other(self):
        self.assert_no_import("tv1", r"tv2", "TV1 chỉ được biết TV2 qua hợp đồng")
        self.assert_no_import("tv2", r"tv1", "TV2 chỉ được biết TV1 qua hợp đồng")

    def test_shared_kernel_is_independent(self):
        self.assert_no_import("shared", r"tv1|tv2|infrastructure|presentation|sqlite3|app", "Lõi chung không phụ thuộc")

    def test_domain_is_pure(self):
        for folder in ("tv1/domain", "tv2/domain"):
            self.assert_no_import(folder, r"sqlite3|\.data|\.services|presentation|infrastructure|http", "Domain thuần")
            for path in modules(folder):
                self.assertIsNone(SQL.search(path.read_text(encoding="utf-8")), f"Có SQL trong {path.name}")

    def test_services_have_no_sql(self):
        for folder in ("tv1/services", "tv2/services"):
            self.assert_no_import(folder, r"sqlite3|presentation|infrastructure", "Dịch vụ không chạm hạ tầng")
            for path in modules(folder):
                self.assertIsNone(SQL.search(path.read_text(encoding="utf-8")), f"Có SQL trong {path.name}")

    def test_data_layer_does_not_reach_up(self):
        for folder in ("tv1/data", "tv2/data"):
            self.assert_no_import(folder, r"\.services|presentation", "Data không gọi lên tầng trên")

    def test_no_empty_except_blocks(self):
        for path in SRC.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.ExceptHandler):
                    body = [n for n in node.body if not isinstance(n, ast.Expr)]
                    with self.subTest(file=path.name, line=node.lineno):
                        self.assertFalse(len(node.body) == 1 and isinstance(node.body[0], ast.Pass),
                                         "Khối except rỗng")
                        self.assertTrue(body or node.body, "Khối except rỗng")


if __name__ == "__main__":
    unittest.main()
