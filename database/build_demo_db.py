"""Build database/kindergarten_demo.db from schema_sqlite.sql and seed_demo.sql.

Run with python database/build_demo_db.py, then python database/test_constraints.py.
The .db file is git-ignored.
"""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    out = ROOT / "kindergarten_demo.db"
    if out.exists():
        out.unlink()
    db = sqlite3.connect(out)
    for name in ("schema_sqlite.sql", "seed_demo.sql", "seed_demo_rosters.sql"):
        db.executescript((ROOT / name).read_text(encoding="utf-8"))
    tables = db.execute("SELECT count(*) FROM sqlite_schema WHERE type='table'").fetchone()[0]
    db.close()
    print(f"Built {out.name} with {tables} tables")


if __name__ == "__main__":
    main()
