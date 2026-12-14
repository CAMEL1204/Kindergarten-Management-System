"""Tầng truy cập SQLite dùng chung: kết nối, giao dịch và câu lệnh có tham số.

Chỉ tầng data/ và infrastructure/ được nhập module này. Tên bảng, tên cột ghép
vào câu SQL đều phải qua _identifier để chặn chèn SQL; giá trị luôn đi bằng dấu ?.
Lỗi sqlite3 được đổi sang cây ngoại lệ chung để tầng trên không phụ thuộc SQLite.
"""
import re
import sqlite3
from contextlib import contextmanager

from ..shared.errors import DataIntegrityError, InfrastructureError, NotFound

_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _identifier(name):
    if not isinstance(name, str) or not _IDENTIFIER.fullmatch(name):
        raise ValueError(f"Tên bảng hoặc cột không hợp lệ: {name!r}")
    return name


class Database:
    """Tạo kết nối đã bật khóa ngoại và trả dòng dạng sqlite3.Row."""

    def __init__(self, path, timeout=5.0):
        self.path = path
        self.timeout = timeout

    def connect(self):
        try:
            connection = sqlite3.connect(self.path, timeout=self.timeout)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
        except sqlite3.Error as error:
            raise InfrastructureError("Không mở được cơ sở dữ liệu.") from error
        return connection

    @contextmanager
    def transaction(self, write=True):
        """Một đơn vị công việc: commit khi xong, rollback khi có lỗi bất kỳ."""
        connection = self.connect()
        try:
            gateway = SqlGateway(connection)
            gateway.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield gateway
            if write:
                connection.commit()
            else:
                connection.rollback()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()


class SqlGateway:
    """Các thao tác SQL cơ bản trên một kết nối đang mở giao dịch."""

    def __init__(self, connection):
        self.connection = connection
        self.merged = connection.execute("PRAGMA user_version").fetchone()[0] == 2

    def execute(self, sql, params=()):
        try:
            return self.connection.execute(sql, params)
        except sqlite3.IntegrityError as error:
            raise DataIntegrityError.from_database(str(error)) from error
        except sqlite3.OperationalError as error:
            raise InfrastructureError("SQLite chưa xử lý được yêu cầu.") from error

    def table_snapshot(self, tables):
        return [
            [tuple(row) for row in self.rows(f"SELECT * FROM {_identifier(table)} ORDER BY id")]
            for table in tables
        ]

    def row(self, sql, params=()):
        return self.execute(sql, params).fetchone()

    def rows(self, sql, params=()):
        return self.execute(sql, params).fetchall()

    def dicts(self, sql, params=()):
        return [dict(row) for row in self.execute(sql, params)]

    def scalar(self, sql, params=()):
        row = self.execute(sql, params).fetchone()
        return None if row is None else row[0]

    def exists(self, sql, params=()):
        return self.execute(sql, params).fetchone() is not None

    def get(self, table, key, message="Không tìm thấy bản ghi."):
        row = self.execute(f"SELECT * FROM {_identifier(table)} WHERE id=?", (key,)).fetchone()
        if row is None:
            raise NotFound(message)
        return row

    def insert(self, table, **values):
        columns = ", ".join(_identifier(name) for name in values)
        markers = ", ".join("?" for _ in values)
        return self.execute(f"INSERT INTO {_identifier(table)} ({columns}) VALUES ({markers})",
                            tuple(values.values())).lastrowid

    def update(self, table, key, **values):
        if not values:
            return
        columns = ", ".join(f"{_identifier(name)}=?" for name in values)
        self.execute(f"UPDATE {_identifier(table)} SET {columns} WHERE id=?", (*values.values(), key))

    @contextmanager
    def savepoint(self, name="buoc"):
        """Điểm lưu con: lỗi ở một dòng chỉ hoàn tác dòng đó."""
        name = _identifier(name)
        self.execute(f"SAVEPOINT {name}")
        try:
            yield
        except BaseException:
            self.execute(f"ROLLBACK TO {name}")
            raise
        finally:
            self.execute(f"RELEASE {name}")
