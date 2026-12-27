"""Lưu tiến độ bằng SQLite. Mỗi thao tác ghi là một giao dịch."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from ..domain.errors import StateConflict, StoreError
from ..domain.ports import SessionStore
from ..domain.session import RUNNING, Answer, Session

SCHEMA = Path(__file__).with_name("schema.sql")
OBJECTS = {"PHIEN_LAM", "CAU_TRA_LOI", "Y_DA_DAT", "BAI_DA_DOC", "KET_QUA_CAU"}


class SqliteStore(SessionStore):
    def __init__(self, path):
        try:
            if str(path) != ":memory:":
                Path(path).parent.mkdir(parents=True, exist_ok=True)
            # `http_server.py` bảo đảm mỗi lúc chỉ một luồng dùng kết nối.
            self.db = sqlite3.connect(path, isolation_level=None, check_same_thread=False, timeout=10)
        except (OSError, sqlite3.Error) as error:
            raise StoreError(f"Không mở được tệp lịch sử {path}: {error}") from None
        try:
            self.db.row_factory = sqlite3.Row
            self.db.execute("PRAGMA foreign_keys = ON")
            self._prepare(path)
        except sqlite3.Error as error:
            self.close()
            raise StoreError(f"Không mở được tệp lịch sử {path}: {error}") from None
        except StoreError:
            self.close()
            raise

    def _prepare(self, path):
        """Tệp mới thì tạo bảng. Tệp của chương trình khác thì từ chối, không thêm gì vào đó."""
        found = {r["name"] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")}
        if found >= OBJECTS:
            return
        if found:
            raise StoreError(f"{path} không phải tệp lịch sử của trang ôn tập. Hãy chọn tệp khác cho --db.")
        with self._write():
            for statement in _statements(SCHEMA.read_text(encoding="utf-8")):
                self.db.execute(statement)

    def close(self):
        self.db.close()

    @contextmanager
    def _write(self):
        try:
            self.db.execute("BEGIN IMMEDIATE")
            yield
            self.db.execute("COMMIT")
        except BaseException as error:
            # COMMIT cũng có thể hỏng. Để giao dịch mở lại thì mọi lần ghi sau đều hỏng theo.
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            if isinstance(error, sqlite3.OperationalError):
                raise StoreError("Chưa ghi được tệp lịch sử. Tệp đang bị chương trình khác giữ, "
                                 "chỉ cho đọc hoặc ổ đĩa đã đầy.") from error
            raise

    # --- Phiên -----------------------------------------------------------------

    def create(self, mode, scope, started_at, deadline, answers, source_id=None):
        with self._write():
            if self.db.execute("SELECT 1 FROM PHIEN_LAM WHERE trang_thai = ?", (RUNNING,)).fetchone():
                raise StateConflict("Bạn đang có một phiên làm dở.")
            session_id = self.db.execute(
                "INSERT INTO PHIEN_LAM (che_do, bo_loc, phien_goc, bat_dau, han_nop) VALUES (?, ?, ?, ?, ?)",
                (mode, json.dumps(scope, ensure_ascii=False), source_id, started_at, deadline)).lastrowid
            self.db.executemany(
                "INSERT INTO CAU_TRA_LOI (phien, thu_tu, ma_cau, ban_cau, thu_tu_pa, so_y) VALUES (?, ?, ?, ?, ?, ?)",
                [(session_id, a.order, a.question, a.fingerprint, "".join(map(str, a.option_order)), a.point_count)
                 for a in answers])
        return session_id

    def get(self, session_id):
        return next(iter(self._sessions("WHERE id = ?", (session_id,))), None)

    def running(self):
        return next(iter(self._sessions("WHERE trang_thai = ?", (RUNNING,))), None)

    def all(self):
        return self._sessions("ORDER BY id DESC")

    def _sessions(self, clause, values=()):
        rows = self.db.execute(f"SELECT * FROM PHIEN_LAM {clause}", values).fetchall()
        one = rows[0]["id"] if len(rows) == 1 else None
        where, args = ("WHERE phien = ?", (one,)) if one is not None else ("", ())
        points, answers = {}, {}
        for r in self.db.execute(f"SELECT * FROM Y_DA_DAT {where} ORDER BY y", args):
            points.setdefault((r["phien"], r["thu_tu"]), []).append(r["y"])
        for r in self.db.execute(f"SELECT * FROM CAU_TRA_LOI {where} ORDER BY phien, thu_tu", args):
            answers.setdefault(r["phien"], []).append(Answer(
                r["thu_tu"], r["ma_cau"], r["ban_cau"], tuple(map(int, r["thu_tu_pa"])), r["so_y"],
                r["lua_chon"], r["giai_thich"], bool(r["danh_dau"]), r["cham_luc"], r["doi_chieu_luc"],
                tuple(points.get((r["phien"], r["thu_tu"]), ()))))
        return [Session(r["id"], r["che_do"], r["trang_thai"], r["bat_dau"], r["han_nop"], r["ket_thuc"],
                        r["phien_goc"], json.loads(r["bo_loc"]), tuple(answers.get(r["id"], ())))
                for r in rows]

    # --- Câu trả lời -------------------------------------------------------------

    def save_answer(self, session_id, order, choice, explanation, flagged):
        with self._write():
            return self.db.execute(
                "UPDATE CAU_TRA_LOI SET lua_chon = ?, giai_thich = ?, danh_dau = ? "
                "WHERE phien = ? AND thu_tu = ? AND cham_luc IS NULL",
                (choice, explanation, flagged, session_id, order)).rowcount == 1

    def flag(self, session_id, order, flagged):
        with self._write():
            self.db.execute("UPDATE CAU_TRA_LOI SET danh_dau = ? WHERE phien = ? AND thu_tu = ?",
                            (flagged, session_id, order))

    def check(self, session_id, order, choice, explanation, at):
        with self._write():
            return self.db.execute(
                "UPDATE CAU_TRA_LOI SET lua_chon = ?, giai_thich = ?, cham_luc = ? "
                "WHERE phien = ? AND thu_tu = ? AND cham_luc IS NULL",
                (choice, explanation, at, session_id, order)).rowcount == 1

    def finish(self, session_id, at, grade_rest):
        with self._write():
            closed = self.db.execute(
                "UPDATE PHIEN_LAM SET trang_thai = 'da_xong', ket_thuc = ? WHERE id = ? AND trang_thai = ?",
                (at, session_id, RUNNING)).rowcount
            if closed and grade_rest:
                self.db.execute("UPDATE CAU_TRA_LOI SET cham_luc = ? WHERE phien = ? AND cham_luc IS NULL",
                                (at, session_id))

    def set_points(self, session_id, order, covered, at):
        with self._write():
            self.db.execute("DELETE FROM Y_DA_DAT WHERE phien = ? AND thu_tu = ?", (session_id, order))
            self.db.executemany("INSERT INTO Y_DA_DAT VALUES (?, ?, ?)", [(session_id, order, y) for y in covered])
            self.db.execute("UPDATE CAU_TRA_LOI SET doi_chieu_luc = ? WHERE phien = ? AND thu_tu = ?",
                            (at, session_id, order))

    def attempts(self):
        found = {}
        for r in self.db.execute("SELECT * FROM KET_QUA_CAU ORDER BY cham_luc, phien, thu_tu"):
            complete = None if r["du_y"] is None else bool(r["du_y"])
            found.setdefault(r["ma_cau"], []).append(
                (r["cham_luc"], r["phien"], r["lua_chon"], bool(r["dung"]), complete, r["ban_cau"]))
        return found

    # --- Lý thuyết ---------------------------------------------------------------

    def lessons_read(self):
        return {r["ma_chu_de"]: r["doc_luc"] for r in self.db.execute("SELECT * FROM BAI_DA_DOC")}

    def set_read(self, topic, at):
        with self._write():
            if at is None:
                self.db.execute("DELETE FROM BAI_DA_DOC WHERE ma_chu_de = ?", (topic,))
            else:
                self.db.execute("INSERT INTO BAI_DA_DOC VALUES (?, ?) ON CONFLICT(ma_chu_de) DO NOTHING", (topic, at))


def _statements(script):
    """Tách kịch bản thành từng lệnh, vì `executescript` tự đóng giao dịch đang mở."""
    pending = ""
    for line in script.splitlines(keepends=True):
        pending += line
        if sqlite3.complete_statement(pending):
            yield pending
            pending = ""
