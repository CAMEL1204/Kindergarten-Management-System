"""Cấu hình ngoài duy nhất cho cả hai phân hệ: config/appsettings.json.

Biến môi trường KMS_CONFIG có thể trỏ sang tệp khác (ví dụ khi chạy test).
"""
import json
import os
from dataclasses import dataclass
from pathlib import Path

from .dates import parse_day, parse_time
from .errors import InfrastructureError

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = ROOT / "config" / "appsettings.json"


@dataclass(frozen=True)
class DatabaseSettings:
    path: Path
    schema: Path
    seed: Path | None
    busy_timeout_seconds: float
    demo_rosters: Path | None = None
    demo_history: Path | None = None


@dataclass(frozen=True)
class ServerSettings:
    host: str
    port: int
    max_body_bytes: int
    static_root: Path
    # Chu kỳ máy chủ kiểm tra mốc bàn giao sáng (tạo bù khi mở lại sau mốc).
    handover_check_seconds: int


@dataclass(frozen=True)
class DemoSettings:
    business_day: str
    business_time: str
    allow_role_header: bool
    # Mật khẩu ban đầu dùng chung của tài khoản demo; chỉ đặt cho tài khoản chưa có mật khẩu.
    initial_password: str | None
    # Tệp đăng nhập sinh cục bộ (đường dẫn này nằm trong .gitignore).
    login_file: Path | None
    # Ghi mã OTP ra nhật ký máy chủ khi chưa tích hợp SMTP/SMS. Không bao giờ trả mã cho phía gọi.
    show_demo_otp: bool


@dataclass(frozen=True)
class SecuritySettings:
    password_min_length: int
    scrypt_n: int
    session_minutes: int
    otp_minutes: int
    otp_max_attempts: int
    otp_digits: int


@dataclass(frozen=True)
class RuleSettings:
    class_size_cap: int
    short_leave_max_working_days: int
    group_arrival_max: int
    text_max_length: int


@dataclass(frozen=True)
class AppSettings:
    database: DatabaseSettings
    server: ServerSettings
    demo: DemoSettings
    security: SecuritySettings
    rules: RuleSettings
    production: bool = False


def _section(data, name):
    value = data.get(name)
    if not isinstance(value, dict):
        raise InfrastructureError(f"Thiếu mục '{name}' trong tệp cấu hình.")
    return value


def _positive(value, name, upper=None):
    if type(value) is not int or value <= 0 or (upper is not None and value > upper):
        raise InfrastructureError(f"Giá trị cấu hình '{name}' không hợp lệ.")
    return value


def _otp_digits(value):
    if type(value) is not int or not 4 <= value <= 10:
        raise InfrastructureError("Giá trị cấu hình 'otp_digits' phải từ 4 đến 10.")
    return value


def _path(value, name):
    if not isinstance(value, str) or not value.strip():
        raise InfrastructureError(f"Đường dẫn cấu hình '{name}' không hợp lệ.")
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def parse_settings(data):
    """Đổi nội dung JSON thành AppSettings, báo lỗi rõ nếu thiếu hoặc sai."""
    if not isinstance(data, dict):
        raise InfrastructureError("Tệp cấu hình phải là một đối tượng JSON.")
    db, server = _section(data, "database"), _section(data, "server")
    mode = data.get("mode", "demo")
    if mode not in ("demo", "production"):
        raise InfrastructureError("Chế độ chạy không hợp lệ.")
    production = mode == "production"
    if production and ("demo" in data or db.keys() & {"demo_rosters", "demo_history", "seed"}):
        raise InfrastructureError("Không dùng cấu hình demo trong vận hành.")
    demo = {} if production else _section(data, "demo")
    security, rules = _section(data, "security"), _section(data, "rules")
    timeout = db.get("busy_timeout_seconds", 5)
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or timeout <= 0:
        raise InfrastructureError("Giá trị cấu hình 'busy_timeout_seconds' không hợp lệ.")
    try:
        day, hour = ("", "") if production else (parse_day(demo.get("business_day")), parse_time(demo.get("business_time")))
    except Exception as error:
        raise InfrastructureError("Ngày hoặc giờ demo trong cấu hình không hợp lệ.") from error
    host = server.get("host")
    if host not in ("127.0.0.1", "localhost"):
        raise InfrastructureError("Máy chủ demo chỉ được nghe trên 127.0.0.1 hoặc localhost.")
    if not production and not isinstance(demo.get("allow_role_header"), bool):
        raise InfrastructureError("Giá trị cấu hình 'allow_role_header' phải là true hoặc false.")
    show_otp = False if production else demo.get("show_demo_otp")
    if not isinstance(show_otp, bool):
        raise InfrastructureError("Giá trị cấu hình 'show_demo_otp' phải là true hoặc false.")
    password = demo.get("initial_password")
    min_length = _positive(security.get("password_min_length"), "password_min_length", 128)
    if not production and (not isinstance(password, str) or len(password) < min_length):
        raise InfrastructureError("Mật khẩu demo ban đầu phải đủ độ dài tối thiểu.")
    if production and (min_length < 12 or security.get("scrypt_n", 0) != 16384 or
                       _path(db.get("path"), "database.path").resolve().is_relative_to(
                           _path(server.get("static_root"), "server.static_root").resolve())):
        raise InfrastructureError("Kiểm tra mật khẩu, scrypt và nơi lưu CSDL vận hành.")
    return AppSettings(
        production=production,
        database=DatabaseSettings(_path(db.get("path"), "database.path"), _path(db.get("schema"), "database.schema"),
                                  None if production else _path(db.get("seed"), "database.seed"), float(timeout),
                                  *(_path(db[key], f"database.{key}") if key in db else None
                                    for key in ("demo_rosters", "demo_history"))),
        server=ServerSettings(host, _positive(server.get("port"), "port", 65535),
                              _positive(server.get("max_body_bytes"), "max_body_bytes", 1_048_576),
                              _path(server.get("static_root"), "server.static_root"),
                              _positive(server.get("handover_check_seconds"), "handover_check_seconds", 3600)),
        demo=DemoSettings(day, hour, demo.get("allow_role_header", False), password,
                          None if production else _path(demo.get("login_file"), "demo.login_file"), show_otp),
        security=SecuritySettings(min_length,
                                  _positive(security.get("scrypt_n"), "scrypt_n", 1 << 20),
                                  _positive(security.get("session_minutes"), "session_minutes", 24 * 60),
                                  _positive(security.get("otp_minutes"), "otp_minutes", 60),
                                  _positive(security.get("otp_max_attempts"), "otp_max_attempts", 20),
                                  _otp_digits(security.get("otp_digits"))),
        rules=RuleSettings(_positive(rules.get("class_size_cap"), "class_size_cap", 100),
                           _positive(rules.get("short_leave_max_working_days"), "short_leave_max_working_days", 30),
                           _positive(rules.get("group_arrival_max"), "group_arrival_max", 100),
                           _positive(rules.get("text_max_length"), "text_max_length", 100_000)),
    )


def load_settings(path=None):
    """Đọc cấu hình từ tệp. Không có giá trị mặc định ẩn trong mã."""
    target = Path(path or os.environ.get("KMS_CONFIG") or DEFAULT_PATH)
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise InfrastructureError(f"Không tìm thấy tệp cấu hình {target}.") from error
    except json.JSONDecodeError as error:
        raise InfrastructureError(f"Tệp cấu hình {target} không phải JSON hợp lệ.") from error
    return parse_settings(data)
