"""Kiểm tra kiến trúc tầng bằng cách đọc import trong mã nguồn (không cần chạy hệ thống).

- tv1 không import tv2 và ngược lại: hai phân hệ chỉ gặp nhau qua src/shared/contracts.py và src/app.py.
- domain/ thuần: không SQL, không sqlite3, không data/services/presentation.
- services/ không viết SQL và không import sqlite3.
- shared/ không phụ thuộc phân hệ nào.
- SQL của phân hệ này không chạm bảng nội bộ của phân hệ kia, chỉ đọc view XEM_... bên kia công bố.
"""
import ast
import re
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path

from src.infrastructure.schema import PUBLISHED_VIEWS

SRC = Path(__file__).resolve().parents[1] / "src"
SQL = re.compile(r"\b(SELECT\s+\S|INSERT\s+INTO|UPDATE\s+[A-Z_]+\s+SET|DELETE\s+FROM)\b")

# Chủ của từng bảng và view, theo mục 6 của docs/survey/README.md. Bảng mới phải được xếp vào một bên.
OWNED = {
    "tv1": set("""TAI_KHOAN QUYEN CAP_QUYEN NHAT_KY_TAI_KHOAN CAP_HE_THONG_CON DANH_MUC CAU_HINH LOP HIEU_LUC_LOP
        TRE DOT_TIEP_NHAN GIAY_TO_TIEP_NHAN LICH_SU_HO_SO NGUOI_LIEN_HE LICH_SU_LIEN_HE GIAM_HO GIAY_UY_QUYEN LUU_Y
        MIEN_GIAM_TRE LICH_SU_XEP_LOP MO_LOP DONG_MO_LOP NGAY_LOP CHUYEN_CAN_NGAY DE_NGHI_DIEU_CHINH THUC_DON
        THONG_BAO_THUC_DON BUA_AN PHAN_HOI_BUA_AN CHOT_SUAT CHI_TIET_SUAT DIEU_CHINH_SUAT PHIEU_GIAO_NHAN_SUAT
        GIAO_SUAT_CHO_NHAN""".split()),
    "tv2": set("""NHAN_SU VAN_BANG GIAY_TO_NHAN_SU BIEN_DONG_NHAN_SU LICH_SU_NHAN_SU PHUONG_AN_PHAN_CONG PHAN_CONG
        DON_NGHI LUOT_GIAO_NHAN BAO_NGHI YEU_CAU_NHAN_HO THEO_DOI_TRA_MUON KY_THU BANG_PHAI_THU KHOAN_PHAI_THU
        DOI_SOAT_TIEN_AN CAN_CU_NGAY PHIEU_THU PHAN_BO_THANH_TOAN SO_DU_CO SU_DUNG_SO_DU_CO CHUNG_TU_DIEU_CHINH
        BUT_TOAN_PHAN_BO LICH_SU_NHAC_NO PHAN_BO_HIEU_LUC KHOAN_GIAM_TRU KHOAN_HIEU_LUC PHIEU_HIEU_LUC BAO_CAO
        PHIEN_BAN_BAO_CAO ANH_CHUP NGUON_ANH_CHUP PHAN_HOI_DUYET GHI_CHU_DONG_BAO_CAO TEP_BAO_CAO""".split()),
}
OTHER = {"tv1": "tv2", "tv2": "tv1"}
TABLE_IN_SQL = re.compile(r"\b(?:FROM|JOIN|INTO|UPDATE)\s+([A-Za-z_]\w*)", re.IGNORECASE)
LISTED_TABLES = re.compile(r"\bFROM\s+\w+(?:\s+\w+)?\s*,\s*[A-Z]")


def tables_in(text):
    """Tên đứng sau FROM, JOIN, INTO, UPDATE và tên bảng truyền riêng cho SqlGateway (chuỗi chỉ gồm chữ hoa)."""
    names = {name.upper() for name in TABLE_IN_SQL.findall(text)}
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and re.fullmatch(r"[A-Z][A-Z_]+", node.value):
            names.add(node.value)
    return names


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
        self.assert_no_import("shared", r"tv1|tv2|infrastructure|presentation|views|sqlite3|app", "Lõi chung không phụ thuộc")

    def test_domain_is_pure(self):
        for folder in ("tv1/domain", "tv2/domain"):
            self.assert_no_import(folder, r"sqlite3|\.data|\.services|presentation|views|infrastructure|http", "Domain thuần")
            for path in modules(folder):
                self.assertIsNone(SQL.search(path.read_text(encoding="utf-8")), f"Có SQL trong {path.name}")

    def test_services_have_no_sql(self):
        for folder in ("tv1/services", "tv2/services"):
            self.assert_no_import(folder, r"sqlite3|presentation|views|infrastructure", "Dịch vụ không chạm hạ tầng")
            for path in modules(folder):
                self.assertIsNone(SQL.search(path.read_text(encoding="utf-8")), f"Có SQL trong {path.name}")

    def test_data_layer_does_not_reach_up(self):
        for folder in ("tv1/data", "tv2/data"):
            self.assert_no_import(folder, r"\.services|presentation|views", "Data không gọi lên tầng trên")

    def test_subsystems_do_not_touch_each_others_tables(self):
        """Hợp đồng dữ liệu: ngoài phương thức trong contracts.py, mỗi bên chỉ đọc view bên kia công bố."""
        used = set()
        for side, other in OTHER.items():
            for path in modules(side):
                text = path.read_text(encoding="utf-8")
                names = tables_in(text)
                used |= names
                with self.subTest(file=str(path.relative_to(SRC))):
                    self.assertEqual(names & OWNED[other], set(), "Đọc thẳng bảng nội bộ của phân hệ kia")
                    self.assertIsNone(LISTED_TABLES.search(text), "Viết JOIN thay cho danh sách bảng sau FROM")
        published = set().union(*PUBLISHED_VIEWS.values())
        self.assertEqual(published - used, set(), "View công bố mà không ai đọc")

    def test_foreign_table_scan_catches_every_spelling(self):
        for text, table in (("q('SELECT 1 FROM TRE')", "TRE"), ("q('''SELECT 1 FROM\n  TRE t''')", "TRE"),
                            ("q('select * from tre')", "TRE"), ("q('SELECT 1 FROM A LEFT JOIN LOP l ON 1')", "LOP"),
                            ("sql.get('NHAN_SU', 1)", "NHAN_SU"), ("q('UPDATE KY_THU SET x=1')", "KY_THU"),
                            ("q('SELECT 1 FROM XEM_TRE')", None)):
            with self.subTest(text=text):
                self.assertEqual(tables_in(text) & (OWNED["tv1"] | OWNED["tv2"]), {table} if table else set())

    def test_every_table_has_one_owner_and_views_read_only_their_owner(self):
        self.assertEqual(OWNED["tv1"] & OWNED["tv2"], set())
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript((SRC.parent / "database/schema_sqlite.sql").read_text(encoding="utf-8"))
            objects = dict(db.execute("SELECT name,sql FROM sqlite_schema WHERE type IN ('table','view')"
                                      " AND name NOT LIKE 'sqlite_%'"))
            self.assertEqual(set(objects), OWNED["tv1"] | OWNED["tv2"] | PUBLISHED_VIEWS["tv1"] | PUBLISHED_VIEWS["tv2"])
            for side, views in PUBLISHED_VIEWS.items():
                for view in views:
                    with self.subTest(view=view):
                        read = {name.upper() for name in TABLE_IN_SQL.findall(objects[view])}
                        self.assertTrue(read and read <= OWNED[side], read)
            columns = {view: {row[1] for row in db.execute(f"PRAGMA table_info({view})")}
                       for views in PUBLISHED_VIEWS.values() for view in views}
        # Không công bố mật khẩu, số giấy tờ hay căn cứ nội bộ.
        self.assertEqual(columns["XEM_TAI_KHOAN"], {"id", "nhanSu"})
        for view, names in columns.items():
            with self.subTest(view=view):
                self.assertEqual(names & {"mat_khau_bam", "dinh_danh", "so_giay", "so_hieu", "cccd"}, set())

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

    def test_no_circular_package_or_module_dependencies(self):
        """Không có vòng import ở cả mức module lẫn mức gói trong src/, và app không phụ thuộc ngược presentation."""
        mod_graph, pkg_graph = {}, {}
        all_mods = {}
        for path in SRC.rglob("*.py"):
            rel = path.relative_to(SRC).with_suffix("")
            parts = rel.parts[:-1] if rel.name == "__init__" else rel.parts
            mod = ".".join(("src", *parts))
            all_mods[mod] = path
            mod_graph[mod] = set()
        for mod, path in all_mods.items():
            pkg = mod.split(".")[1] if len(mod.split(".")) > 1 else "src"
            pkg_graph.setdefault(pkg, set())
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                targets = []
                if isinstance(node, ast.Import):
                    targets = [alias.name for alias in node.names if alias.name.startswith("src")]
                elif isinstance(node, ast.ImportFrom):
                    if node.level:
                        base = mod.split(".")[:-node.level] if path.name != "__init__.py" else mod.split(".")[:len(mod.split(".")) - node.level + 1]
                        prefix = ".".join(base + ([node.module] if node.module else []))
                        targets = [f"{prefix}.{a.name}" if f"{prefix}.{a.name}" in all_mods else prefix for a in node.names]
                    elif node.module and node.module.startswith("src"):
                        targets = [node.module]
                for target in targets:
                    if target in all_mods and target != mod:
                        mod_graph[mod].add(target)
                        target_pkg = target.split(".")[1] if len(target.split(".")) > 1 else "src"
                        if target_pkg != pkg:
                            pkg_graph[pkg].add(target_pkg)

        def find_cycle(graph):
            state = {}
            def dfs(u):
                state[u] = 1
                for v in graph.get(u, ()):
                    if state.get(v) == 1:
                        return (u, v)
                    if state.get(v, 0) == 0:
                        found = dfs(v)
                        if found:
                            return found
                state[u] = 2
                return None
            for node in graph:
                if state.get(node, 0) == 0:
                    found = dfs(node)
                    if found:
                        return found
            return None

        self.assertIsNone(find_cycle(mod_graph), "Có vòng import ở mức module")
        self.assertIsNone(find_cycle(pkg_graph), "Có vòng import ở mức gói")
        self.assertNotIn("presentation", pkg_graph.get("app", set()), "app không được import presentation")


if __name__ == "__main__":
    unittest.main()
