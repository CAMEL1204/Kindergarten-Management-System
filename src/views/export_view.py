"""Bộ lọc tải tệp áp dụng trên dữ liệu đã qua phân quyền của màn hình."""

import re
import unicodedata

from ..shared.errors import allowed
from ..shared.security import TEACHERS
from ..shared.statuses import AccountStatus, ApprovalStatus
from .inbox import row_status


def search_text(value):
    """Cùng quy tắc với searchText của bảng đang xem."""
    value = unicodedata.normalize("NFD", value.lower()).replace("đ", "d")
    value = re.sub(r"[\u0300-\u036f]", "", value)
    value = re.sub(r"\b(\d{2})/(\d{2})/(\d{4})\b", r"\3-\2-\1", value)
    return re.sub(r"\b\d{1,3}(?:\.\d{3})+\b", lambda m: m[0].replace(".", ""), value)


def can_export(screen, role, panel):
    return role not in TEACHERS or (screen, panel) in {("09", "period"), ("14", "mine")}


def filtered_rows(screen, key, panel, data, context, default_day, default_time):
    allowed(can_export(screen, data["actor"], key), "Vai trò hiện tại không có quyền xuất bảng này.")
    panels = {item["key"]: item["rows"] for item in data["panels"]}
    rows = panel["rows"]
    day = context.get("date", default_day)
    time = context.get("time", default_time)
    period = context.get("period")
    status = context.get("table_status")
    search = search_text(context.get("q", "").strip())
    profile = context.get("profile_flag") if screen == "04" and key == "children" else None

    if screen == "02" and (key == "fees" or (key == "catalog" and context.get("view") == "catalog")):
        rows = [row for row in rows if (row.get("loai") == "Biểu phí") == (key == "fees")]
    if screen in {"12", "13"} and key in {"bill", "debts"} and period not in {None, "", "*"}:
        rows = [row for row in rows if row.get("ky") == period]
    if screen == "12" and period not in {None, "", "*"}:
        if key == "reconcile":
            rows = [row for row in rows if row["ky_goc"] == period]
        elif key == "basis":
            reconciliations = {row["id"] for row in panels.get("reconcile", []) if row["ky_goc"] == period}
            rows = [row for row in rows if row["doiSoat"] in reconciliations]
    if screen == "13" and key == "debts" and (context.get("view") == "table" or period or status):
        rows = [row for row in rows if row.get("luc_phat_hanh") and
                row["luc_phat_hanh"] <= f"{day} {time}" and row.get("loai") != "Miễn giảm"]
    if screen == "10" and key == "meals" and context.get("menu_week"):
        week = context["menu_week"]
        versions = [row for row in panels.get("menu", []) if row["tuan"] == week]
        latest = max(versions, key=lambda row: row["phien"], default=None)
        rows = [row for row in rows if latest and row["tuan"] == week and row["thucDon"] == latest["id"]]
    if profile == "allergy":
        codes = {row["ma"] for row in panels.get("care", []) if row.get("tu_ngay") and
                 row["tu_ngay"] <= day and (not row.get("den_ngay") or day < row["den_ngay"]) and
                 not row.get("ly_do_tu_choi") and "dị ứng" in (row.get("noi_dung") or "").lower()}
        rows = [row for row in rows if row.get("ma") in codes]
    elif profile == "papers":
        rows = [row for row in rows if row.get("con_thieu")]

    if context.get("view") or status:
        rows = [{**row, "trang_thai_hien_thi": value} if value and value != row.get("trang_thai") else row
                for row, value in zip(rows, display_statuses(screen, key, rows, panels, day))]
    if status:
        rows = [row for row in rows if row.get("trang_thai_hien_thi", row.get("trang_thai")) == status]
    if search:
        fields = ("ma", "ho_ten", "lop", "trang_thai") if key in {"checkin", "checkout"} else None
        rows = [row for row in rows if search in search_text(" ".join(
            search_value(row.get(field)) for field in (fields or row)
            if not field.startswith("_") and field != "trang_thai_hien_thi"
        ))]
    if screen == "12" and key == "bill":
        charges = {}
        for charge in panels.get("debts", []):
            charges.setdefault(charge["bang"], []).append(f"{charge['loai']}: {charge['so_tien']}")
        rows = [{**row, "chi_tiet_khoan_thu": ", ".join(charges.get(row["id"], []))} for row in rows]
    return rows


def search_value(value):
    if value is None:
        return ""
    if isinstance(value, list):
        return ",".join(search_value(item) for item in value)
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, dict):
        return "[object Object]"
    return str(value)


def display_statuses(screen, key, rows, panels, day):
    if screen == "13" and key == "debts":
        totals = {}
        for row in rows:
            due, charge = totals.get(row["ma"], (0, 0))
            totals[row["ma"]] = due + (row["con_no"] or 0), charge + (row["phai_thu"] or 0)
        credit = {row["ma"] for row in panels.get("credit", []) if row["du_con_lai"] > 0}
        for row in rows:
            due, charge = totals[row["ma"]]
            yield ("Có số dư" if row["ma"] in credit else "Đã hoàn thành" if due <= 0 else
                   "Nộp một phần" if due < charge else "Chưa nộp")
        return
    delivered = {row["bangChot"] for row in panels.get("delivery", [])} if key == "batches" else set()
    pending = {row["id"] for row in panels.get("pending", [])} if key == "batches" else set()
    for row in rows:
        status = row_status(key, row) or ("Đang công tác" if key == "staff" else "")
        if key in {"catalog", "fees", "classes"}:
            if status == "Ngừng" or row.get("hieu_luc") == "Hết hiệu lực":
                status = "Ngừng áp dụng"
            elif status in {ApprovalStatus.APPROVED, AccountStatus.ACTIVE}:
                status = "Sắp áp dụng" if (row.get("tu_ngay") or "") > day else "Đang áp dụng"
        if key == "batches":
            if row["id"] in delivered:
                status = "Đã nhận"
            elif row["id"] in pending:
                status = "Đang giao"
        yield status
