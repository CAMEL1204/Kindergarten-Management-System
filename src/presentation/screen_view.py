"""Mô hình đọc của một màn hình: các bảng (panel), liên kết và lớp được chọn.

Lớp này lọc dòng theo phạm vi lớp của người xem, che số giấy tờ và đổi mốc
kết thúc lưu (+1 ngày) về "Đến hết ngày" mà người dùng đã nhập.
"""
from ..shared.dates import previous_day

MASKED_FIELDS = ("cccd", "dinh_danh", "so_giay", "so_hieu")
INCLUSIVE_END_PANELS = ("authorizations", "absences", "leave", "periods", "holidays")


def mask(value):
    return "••••" + value[-2:]


class ScreenView:
    def __init__(self, actor, sql, group=None):
        self.actor, self.sql, self.group = actor, sql, group
        self.panels, self.links, self.notices = [], [], []
        self.params = {"day": actor.day, "staff": actor.staff, "account": actor.id}
        # Kết quả kiểm quyền của riêng lần dựng này. ScreenView không sống qua yêu cầu sau,
        # nên quyền vừa bị thu hồi hoặc phân công vừa đổi luôn được đọc lại.
        self._scope, self._grants = {}, {}

    def rows(self, sql, **extra):
        return self.sql.dicts(sql, {**self.params, **extra})

    def scoped_rows(self, sql, **extra):
        """Dòng có cột _lop, chỉ giữ lớp người xem được phép ở ngày và giờ đang xem."""
        return [row for row in self.rows(sql, **extra) if self.visible(row["_lop"])]

    def notice(self, text, tone="info", action=None):
        """Lời nhắc trên đầu màn hình; action là {key, label, data} của một thao tác một chạm."""
        self.notices.append({"text": text, "tone": tone, **({"action": action} if action else {})})

    def allows(self, group, day=None):
        """Người xem được phép với lớp ở ngày và giờ đang xem; mỗi (lớp, ngày) chỉ hỏi CSDL một lần."""
        key = (group, day or self.actor.day)
        if key not in self._scope:
            self._scope[key] = self.actor.group_allowed(group, day, self.actor.hour)
        return self._scope[key]

    def granted(self, code, group):
        """Quyền chuyên trách của người xem trên lớp; mỗi (mã quyền, lớp) chỉ hỏi CSDL một lần."""
        key = (code, group)
        if key not in self._grants:
            self._grants[key] = self.actor.has_grant(code, group)
        return self._grants[key]

    def visible(self, group, day=None):
        return (not self.group or self.group == group) and self.allows(group, day)

    def panel(self, key, title, sql, scoped=False, row_filter=None, **extra):
        cursor = self.sql.execute(sql, {**self.params, **extra})
        rows = [dict(row) for row in cursor.fetchall()]
        if scoped:
            rows = [row for row in rows if self.visible(row["_lop"], row.get("_ngay"))]
        if row_filter is not None:
            rows = [row for row in rows if row_filter(row)]
        for row in rows:
            for field in list(row):
                if field.startswith("_"):
                    del row[field]
                elif field in MASKED_FIELDS and row[field]:
                    row[field] = mask(row[field])
                elif field == "den_ngay" and row[field] and key in INCLUSIVE_END_PANELS:
                    row[field] = previous_day(row[field])
        self.add_panel(key, title, rows)
        self.panels[-1]["columns"] = [column[0] for column in cursor.description if not column[0].startswith("_")]
        return rows

    def add_panel(self, key, title, rows, columns=None):
        """columns giữ tên cột khi bảng rỗng để vẫn xuất được tệp chỉ có dòng tiêu đề."""
        self.panels.append({"key": key, "title": title, "rows": rows, **({"columns": columns} if columns else {})})
        return rows

    def replace_last_rows(self, rows):
        self.panels[-1]["rows"] = rows

    def link(self, screen, label, context):
        self.links.append({"screen": screen, "label": label, "context": context})

    def find_panel(self, key):
        return next((panel for panel in self.panels if panel["key"] == key), None)
