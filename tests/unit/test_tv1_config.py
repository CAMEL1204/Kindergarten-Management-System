"""TV1 - Unit test tệp cấu hình ngoài duy nhất config/appsettings.json."""
import json
import tempfile
import unittest
from pathlib import Path

from src.shared.config import load_settings, parse_settings
from src.shared.errors import InfrastructureError

ROOT = Path(__file__).resolve().parents[2]


class ConfigLoading(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "config" / "appsettings.json").read_text(encoding="utf-8"))

    def test_real_config_is_valid(self):
        settings = parse_settings(self.data)
        self.assertEqual(settings.rules.class_size_cap, 35)
        self.assertEqual(settings.rules.short_leave_max_working_days, 5)
        self.assertTrue(settings.database.path.is_absolute())

    def test_invalid_values_are_rejected(self):
        cases = [("server", "port", 0), ("server", "port", 65536), ("server", "host", "0.0.0.0"),
                 ("demo", "business_day", "2026-02-30"), ("demo", "allow_role_header", "yes"),
                 ("rules", "class_size_cap", -1), ("rules", "class_size_cap", True), ("database", "path", ""),
                 ("database", "busy_timeout_seconds", 0), ("security", "password_min_length", 129)]
        for section, key, value in cases:
            data = json.loads(json.dumps(self.data))
            data[section][key] = value
            with self.subTest(section=section, key=key, value=value), self.assertRaises(InfrastructureError):
                parse_settings(data)

    def test_missing_section_or_not_an_object(self):
        broken = json.loads(json.dumps(self.data))
        del broken["rules"]
        with self.assertRaises(InfrastructureError):
            parse_settings(broken)
        with self.assertRaises(InfrastructureError):
            parse_settings([])

    def test_missing_or_malformed_file(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(InfrastructureError):
                load_settings(Path(folder) / "missing.json")
            bad = Path(folder) / "bad.json"
            bad.write_text("{", encoding="utf-8")
            with self.assertRaises(InfrastructureError):
                load_settings(bad)


if __name__ == "__main__":
    unittest.main()
