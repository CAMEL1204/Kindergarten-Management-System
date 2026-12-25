"""So chữ do người dùng gõ."""
import unicodedata


def plain(text):
    """Dạng để so hai chuỗi: không phân biệt hoa thường, cách gõ dấu (NFC) và khoảng trắng thừa."""
    return " ".join(unicodedata.normalize("NFC", text).split()).casefold()
