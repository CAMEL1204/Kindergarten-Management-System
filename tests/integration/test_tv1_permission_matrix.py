"""TV1 - Đối chiếu ma trận chức năng theo vai (docs/design/ma-tran-chuc-nang.md) với quyền máy chủ thực thi.

Phụ lục A, B của ma trận phải trùng ACTIONS và SCREENS trong mã; mọi cặp thao tác × vai không có
trong phụ lục bị máy chủ chặn trước khi chạy dịch vụ, mọi cặp màn hình × vai không có thì không mở được.
"""
import re

from src.shared.errors import PermissionDenied, ValidationError
from src.shared.security import ROLES, SCREENS, screen_roles
from tests.support import ROOT, AppTestCase

MATRIX = ROOT / "docs" / "design" / "ma-tran-chuc-nang.md"
BFD = ROOT / "docs" / "analysis" / "diagrams" / "bfd-toan-he-thong.md"
LABELS = {"HT": {"bgh"}, "PHT": {"deputy"}, "VP": {"vp"}, "GV": {"gv", "gv2", "gv3"}, "KT": {"kt"}, "Bếp": {"bep"},
          "Trực": {"truc"}, "NH": {"nh"}, "HY": {"hy"}, "CC": {"cc"}, "TD": {"td"}}
ACTION_ROW = re.compile(r"^\| MH-(\d{2}) \| `([a-z_]+)` \| [^|]+ \| ([^|]+) \|$", re.M)
SCREEN_ROW = re.compile(r"^\| MH-(\d{2}) \| [^|]+ \| ([^|]+) \|$", re.M)
BFD_ROW = re.compile(r"^\| F1\.\d ([^|]+?) \| TV\d \| ([^|]+?) \| MH-(\d{2}) \|", re.M)
BY_ROLE = {
    "bgh": "01 02 03 04 05 06 07 10 12 13 14",
    "deputy": "02 03 04 05 06 07 10 12 13 14",
    "vp": "02 04 05 06 07 08 14",
    **dict.fromkeys(("gv", "gv2", "gv3"), "04 07 08 09 10 11 14"),
    "kt": "02 12 13 14",
    "bep": "10 11 14",
    **dict.fromkeys(("truc", "nh", "hy"), "08"),
    "cc": "09",
    "td": "10",
}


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
        self.assertEqual({role: {screen for screen, roles in self.screens.items() if role in roles} for role in ROLES},
                         {role: set(screens.split()) for role, screens in BY_ROLE.items()})

    def test_matrix_covers_all_43_leaves(self):
        text = MATRIX.read_text(encoding="utf-8")
        leaves = set(re.findall(r"^\| (F1\.\d\.\d) ", text, re.M))
        bfd = BFD.read_text(encoding="utf-8")
        expected = set(re.findall(r"^\| (F1\.\d\.\d) \|", bfd, re.M))
        self.assertEqual(len(expected), 43)
        self.assertEqual(leaves, expected)

    def test_navigation_metadata_matches_bfd_in_order_for_every_role(self):
        demo = self.app.demo(context={"date": "2026-10-12", "time": "16:15"})
        leaves = BFD_ROW.findall(BFD.read_text(encoding="utf-8"))
        self.assertEqual(len(leaves), 14)
        self.assertEqual(list(self.screens), [screen for _, _, screen in leaves])
        self.assertEqual(set(demo["roles"]), set(ROLES))
        groups = demo["menuGroups"]
        screens = demo["screens"]
        self.assertEqual([(group, screens[screen]["menuLabel"], screen) for group, ids in groups for screen in ids], leaves)
        for _, title, screen in leaves:
            with self.subTest(screen=screen):
                self.assertEqual({screens[screen][field] for field in ("title", "menu", "menuLabel")}, {title})
                role = next(iter(self.screens[screen]))
                self.assertEqual(self.app.screen_data(screen, role, {"date": "2026-10-12", "time": "16:15"})["title"], title)
        for role in demo["roles"]:
            with self.subTest(role=role):
                actual = [(group, screens[screen]["menuLabel"], screen) for group, ids in groups for screen in ids
                          if role in screens[screen]["roles"]]
                self.assertEqual(actual, [leaf for leaf in leaves if role in self.screens[leaf[2]]])

    def test_management_screen_restrictions_leave_approval_actions_available(self):
        context = {"date": "2026-10-12", "time": "16:15"}
        for role, account_id in (("bgh", 2), ("deputy", 8)):
            token = self.app.sessions.open(account_id)
            items = self.app.inbox(role, context, token)["items"]
            self.assertTrue(all(item["screen"] in BY_ROLE[role].split() for item in items))
            for screen, action in (("08", "pickup_decide"), ("08", "cancel_decide"), ("09", "attendance_decide")):
                with self.subTest(role=role, screen=screen, action=action):
                    with self.assertRaises(PermissionDenied):
                        self.app.screen_data(screen, role, context, token)
                    # Lệnh tới bước kiểm tra dữ liệu dù vai này không mở được màn hình.
                    with self.assertRaises(ValidationError):
                        self.app.run_action(screen, action, role, context, {}, token)

    def test_delegated_roles_only_open_their_screen_during_the_grant(self):
        active = {"date": "2026-10-12", "time": "16:15"}
        before = {**active, "date": "2026-09-30"}
        for role in ("truc", "nh", "hy", "cc", "td"):
            with self.subTest(role=role):
                screen = BY_ROLE[role]
                self.assertIn(role, self.app.demo(context=active)["roles"])
                self.assertNotIn(role, self.app.demo(context=before)["roles"])
                self.assertEqual(self.app.screen_data(screen, role, active)["screen"], screen)
                with self.assertRaises(PermissionDenied):
                    self.app.screen_data(screen, role, before)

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
