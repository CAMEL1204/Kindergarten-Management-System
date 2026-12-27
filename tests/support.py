"""Tiện ích dùng chung cho test tích hợp: mỗi ca dựng Application trên một CSDL tạm sạch.

Test tích hợp cần cả mã TV1 (src/app.py, src/tv1, tầng HTTP). Khi máy chỉ có phần
TV2, các ca này được bỏ qua kèm lý do thay vì báo lỗi import.
"""
import dataclasses
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

MISSING_TV1 = "Chưa có mã TV1 (src/app.py, src/tv1, src/presentation): bỏ qua test tích hợp."


def make_settings(db_path, **overrides):
    """Cấu hình thật từ config/appsettings.json, đổi đường dẫn CSDL sang tệp tạm."""
    from src.shared.config import load_settings
    settings = load_settings(ROOT / "config" / "appsettings.json")
    settings = dataclasses.replace(
        settings,
        database=dataclasses.replace(settings.database, path=Path(db_path), demo_rosters=None,
                                     demo_history=None),
        demo=dataclasses.replace(settings.demo, allow_role_header=True),
    )
    for section, values in overrides.items():
        settings = dataclasses.replace(settings, **{section: dataclasses.replace(getattr(settings, section), **values)})
    return settings


class AppTestCase(unittest.TestCase):
    """Mỗi ca test có CSDL demo riêng dựng từ schema + seed."""

    settings_overrides = {}

    def setUp(self):
        try:
            from src.app import Application
        except ImportError:
            self.skipTest(MISSING_TV1)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db_path = Path(folder.name) / "test.db"
        self.app = Application(make_settings(self.db_path, **self.settings_overrides))
        self.app.prepare()

    def act(self, screen, name, role, day="2026-10-12", *, hour="16:15", **data):
        return self.app.run_action(screen, name, role, {"date": day, "time": hour}, data)

    def scalar(self, query, *params):
        with closing(sqlite3.connect(self.db_path)) as db:
            return db.execute(query, params).fetchone()[0]

    def screen(self, screen, role, day="2026-10-12", **context):
        return self.app.screen_data(screen, role, {"date": day, **context})

    def panel(self, screen, role, key, day="2026-10-12", **context):
        panels = self.screen(screen, role, day, **context)["panels"]
        return next(panel["rows"] for panel in panels if panel["key"] == key)
