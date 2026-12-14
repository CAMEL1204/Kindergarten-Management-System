"""Sao lưu hoặc phục hồi SQLite sang một tệp mới, không ghi đè."""
import argparse
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def copy_verified(source: Path, destination: Path, *, merge=False):
    if destination.suffix.lower() != ".db":
        raise ValueError("Tệp đích phải có đuôi .db")
    uri = source.resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as live:
        live.execute("SELECT 1 FROM TAI_KHOAN LIMIT 1")
        # Giữ riêng việc tạo tệp để lỗi trùng tên không bao giờ xóa bản cũ.
        os.close(os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        try:
            with closing(sqlite3.connect(destination)) as target:
                live.backup(target)
                if merge:
                    from src.infrastructure.merged_schema import merge_schema
                    target.execute("PRAGMA foreign_keys=ON")
                    merge_schema(target)
                if target.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError("Kiểm tra toàn vẹn SQLite thất bại.")
                if target.execute("PRAGMA foreign_key_check").fetchone():
                    raise ValueError("Dữ liệu có lỗi khóa ngoại.")
        except BaseException:
            destination.unlink(missing_ok=True)
            raise


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--merge", action="store_true", help="Gộp theo ERD trên bản sao mới")
    args = parser.parse_args()
    try:
        copy_verified(args.source, args.destination, merge=args.merge)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.error(str(error))
    print("Đã sao chép và kiểm tra", args.destination)
