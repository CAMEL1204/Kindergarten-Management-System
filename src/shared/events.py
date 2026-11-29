"""Mẫu Observer: bus sự kiện đồng bộ nối TV1 và TV2 mà không gọi thẳng lớp của nhau.

Sự kiện được phát trong cùng giao dịch SQLite. Nếu một bên nhận báo lỗi thì
giao dịch hoàn tác toàn bộ, nên dữ liệu nguồn và cờ báo cáo luôn khớp nhau.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class DomainEvent:
    """Gốc của mọi sự kiện nghiệp vụ."""


@dataclass(frozen=True)
class SourceDataChanged(DomainEvent):
    """Dữ liệu nguồn của báo cáo vừa đổi.

    store là kho DFD (D3 xếp lớp, D4 chuyên cần, D7 học phí, D8 suất ăn).
    """

    store: str
    reason: str = ""


class EventBus:
    """Đăng ký và phát sự kiện theo kiểu, giữ đúng thứ tự đăng ký."""

    def __init__(self):
        self._handlers = {}
        self.published = []

    def subscribe(self, event_type, handler):
        if not (isinstance(event_type, type) and issubclass(event_type, DomainEvent)):
            raise TypeError("Chỉ đăng ký theo lớp sự kiện.")
        if not callable(handler):
            raise TypeError("Bên nhận sự kiện phải gọi được.")
        self._handlers.setdefault(event_type, []).append(handler)

    def publish(self, event):
        if not isinstance(event, DomainEvent):
            raise TypeError("Chỉ phát đối tượng DomainEvent.")
        self.published.append(event)
        for event_type, handlers in self._handlers.items():
            if isinstance(event, event_type):
                for handler in list(handlers):
                    handler(event)

    def handler_count(self, event_type):
        return len(self._handlers.get(event_type, ()))
