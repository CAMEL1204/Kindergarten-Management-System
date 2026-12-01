"""TV1 - Đối chiếu ma trận chức năng theo vai (docs/design/ma-tran-chuc-nang.md) với quyền máy chủ thực thi.

Phụ lục A, B của ma trận phải trùng ACTIONS và SCREENS trong mã; mọi cặp thao tác × vai không có
trong phụ lục bị máy chủ chặn trước khi chạy dịch vụ, mọi cặp màn hình × vai không có thì không mở được.
"""
import re

from src.shared.errors import PermissionDenied
from src.shared.security import ROLES, SCREENS, screen_roles
from tests.support import ROOT, AppTestCase

MATRIX = ROOT / "docs" / "design" / "ma-tran-chuc-nang.md"
LABELS = {"HT": {"bgh"}, "PHT": {"deputy"}, "VP": {"vp"}, "GV": {"gv", "gv2", "gv3"}, "KT": {"kt"}, "Bếp": {"bep"},
          "Trực": {"truc"}, "NH": {"nh"}, "HY": {"hy"}, "CC": {"cc"}, "TD": {"td"}}
ACTION_ROW = re.compile(r"^\| MH-(\d{2}) \| `([a-z_]+)` \| [^|]+ \| ([^|]+) \|$", re.M)
SCREEN_ROW = re.compile(r"^\| MH-(\d{2}) \| [^|]+ \| ([^|]+) \|$", re.M)


def roles_of(cell):
    return set().union(*(LABELS[label.strip()] for label in cell.split(",")))


class PermissionMatrix(AppTestCase):
    def setUp(self):
        super().setUp()
        text = MATRIX.read_text(encoding="utf-8")
        self.actions = {(screen, key): roles_of(cell) for screen, key, cell in ACTION_ROW.findall(text)}
        appendix_b = text.split("## Phụ lục B", 1)[1]
        self.screens = {screen: roles_of(cell) for screen, cell in SCREEN_ROW.findall(appendix_b)}

    def test_appendix_matches_code(self):
        code = {(spec.screen, spec.key): set(spec.roles) for spec in self.app.actions}
        self.assertEqual(self.actions, code)
        self.assertEqual(self.screens, {screen: set(screen_roles(screen)) for screen in SCREENS})

    def test_matrix_covers_all_43_leaves(self):
        text = MATRIX.read_text(encoding="utf-8")
        leaves = set(re.findall(r"^\| (F1\.\d\.\d) ", text, re.M))
        bfd = (ROOT / "docs" / "analysis" / "diagrams" / "bfd-toan-he-thong.md").read_text(encoding="utf-8")
        expected = set(re.findall(r"^\| (F1\.\d\.\d) \|", bfd, re.M))
        self.assertEqual(len(expected), 43)
        self.assertEqual(leaves, expected)

    def test_server_blocks_every_pair_outside_the_matrix(self):
        context = {"date": "2026-10-20", "time": "10:00"}
        for (screen, key), allowed in self.actions.items():
            for role in set(ROLES) - allowed:
                with self.subTest(screen=screen, action=key, role=role), self.assertRaises(PermissionDenied):
                    self.app.run_action(screen, key, role, context, {})
        for screen, allowed in self.screens.items():
            for role in set(ROLES) - allowed:
                with self.subTest(screen=screen, role=role), self.assertRaises(PermissionDenied):
                    self.app.screen_data(screen, role, context)
