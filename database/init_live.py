"""Tạo CSDL vận hành mới với một tài khoản Hiệu trưởng do người vận hành cung cấp."""
import argparse
import sys
import sqlite3
from getpass import getpass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.app import Application
from src.infrastructure.schema import initialize_live
from src.shared.config import load_settings
from src.shared.dates import parse_day
from src.shared.errors import AppError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/production.json"))
    settings = load_settings(parser.parse_args().config)
    if not settings.production or settings.database.path.exists():
        parser.error("Cần cấu hình vận hành và đường dẫn CSDL mới.")
    app = Application(settings)
    username = input("Tên đăng nhập Hiệu trưởng: ").strip()
    today, _ = app.business_clock()
    staff = read_staff("Hiệu trưởng", today)
    office = read_staff("Văn phòng", today)
    password = getpass("Mật khẩu riêng của Hiệu trưởng: ")
    if not username or password != getpass("Nhập lại mật khẩu: "):
        parser.error("Thiếu tên đăng nhập hoặc hai mật khẩu khác nhau.")
    initialize_live(settings.database, staff, office, username, app.hasher.hash(password), today)
    print("Đã tạo CSDL. Tạo tài khoản Văn phòng tại MH-01 và kiểm tra mốc giờ ở MH-03.")


def read_staff(title, today):
    print("Hồ sơ", title)
    staff = {key: input(label + ": ").strip() for key, label in (
        ("ma", "Mã nhân sự"), ("ho_ten", "Họ tên"), ("ngay_sinh", "Ngày sinh (YYYY-MM-DD)"),
        ("loai_giay", "Loại giấy tờ"), ("so_giay", "Số giấy tờ"), ("hop_dong", "Loại hợp đồng"),
        ("ngay_tiep_nhan", "Ngày tiếp nhận (YYYY-MM-DD)"))}
    if not all(staff.values()):
        raise ValueError("Cần điền đủ thông tin.")
    if not parse_day(staff["ngay_sinh"]) < parse_day(staff["ngay_tiep_nhan"]) <= today:
        raise ValueError("Kiểm tra ngày sinh và ngày tiếp nhận.")
    return staff


if __name__ == "__main__":
    try:
        main()
    except (AppError, OSError, ValueError, sqlite3.Error) as error:
        sys.exit(str(error))
