"""Đóng gói bất biến của lớp miền: thuộc tính chỉ được gán một lần, trong __init__."""
from types import MappingProxyType


def immutable(cls):
    """Trang trí lớp để không gán lại hay xóa được thuộc tính sau khi tạo.

    __init__ đã kiểm tra dữ liệu, nên đối tượng hợp lệ lúc tạo thì hợp lệ mãi. Dataclass dùng frozen=True.
    """
    def __setattr__(self, name, value):
        if hasattr(self, name):
            raise AttributeError(f"{cls.__name__}.{name} không được gán lại.")
        object.__setattr__(self, name, value)

    def __delattr__(self, name):
        raise AttributeError(f"{cls.__name__}.{name} không được xóa.")

    cls.__setattr__, cls.__delattr__ = __setattr__, __delattr__
    return cls


def read_only(row):
    """Bản chỉ đọc của một dòng dữ liệu. Sửa dòng gốc sau đó không ảnh hưởng đối tượng miền."""
    return MappingProxyType(dict(row))
