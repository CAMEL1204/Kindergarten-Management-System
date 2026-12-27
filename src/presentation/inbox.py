"""Việc chờ duyệt của người đang thao tác, gom từ mô hình đọc của từng màn hình.

Không viết SQL riêng: mỗi hàng đợi là một bảng (panel) của màn hình nghiệp vụ, đọc
qua Application.screen_data nên giữ nguyên phạm vi lớp, ngày, giờ và quyền được cấp.
Một hàng đợi chỉ hiện khi vai trò được chạy thao tác duyệt tương ứng.
"""
from ..shared.commands import PENDING
from ..shared.statuses import ConfirmationStatus
from ..tv2.domain.handoff import CANCEL_PENDING
from ..tv2.domain.reports import SENT

CONFIRMING = ConfirmationStatus.PENDING

# (màn hình, bảng, thao tác duyệt, trạng thái chờ, nhãn). None là mọi dòng của bảng.
QUEUES = (
    ("01", "account_follow_up", "account_state", None, "Tài khoản cần đối chiếu khóa/mở"),
    ("02", "catalog", "catalog_approve", (PENDING,), "Mục danh mục chờ duyệt"),
    ("02", "classes", "class_approve", (PENDING,), "Hiệu lực lớp chờ duyệt"),
    ("02", "waivers", "waiver_decide", (PENDING,), "Đơn miễn giảm chờ duyệt"),
    ("04", "intakes", "intake_decide", (PENDING,), "Hồ sơ tiếp nhận chờ duyệt"),
    ("04", "history", "birthdate_decide", (PENDING,), "Đề nghị sửa ngày sinh, giám hộ chính"),
    ("04", "care", "care_confirm", (CONFIRMING,), "Lưu ý chăm sóc chờ xác nhận"),
    ("05", "openings", "opening_decide", (PENDING,), "Hồ sơ mở lớp năm học chờ duyệt"),
    ("05", "moves", "placement_decide", (PENDING,), "Biến động xếp lớp chờ duyệt"),
    ("06", "changes", "staff_confirm", (CONFIRMING,), "Biến động nhân sự chờ xác nhận"),
    ("07", "plans", "plan_decide", (PENDING,), "Phương án phân công, GVCN chờ duyệt"),
    ("07", "schedule", "substitute_decide", (PENDING,), "Dạy thay chờ duyệt"),
    ("07", "leave", "leave_decide", (PENDING,), "Đơn nghỉ ngắn chờ duyệt"),
    ("08", "departures", "cancel_decide", (CANCEL_PENDING,), "Lượt trả chờ duyệt hủy"),
    ("08", "requests", "pickup_decide", (PENDING,), "Nhận trẻ hộ chờ duyệt"),
    ("09", "adjustments", "attendance_decide", (PENDING,), "Điều chỉnh chuyên cần sau khóa"),
    ("10", "menu", "menu_decide", (PENDING,), "Thực đơn chờ duyệt"),
    ("12", "bill", "bill_decide", (PENDING,), "Bảng phải thu chờ duyệt"),
    ("13", "vouchers", "voucher_decide", (PENDING,), "Chứng từ điều chỉnh, hoàn chờ duyệt"),
    ("14", "inbox", "report_decide", (SENT,), "Báo cáo đã gửi chờ duyệt"),
)


def row_status(panel_key, row):
    if panel_key == "changes":
        return row.get("ket_qua")
    return row.get("trang_thai") or row.get("quyet_dinh") or row.get("ket_qua")


def collect(load_screen, can_open, can_run):
    """load_screen(mã) trả dữ liệu màn hình; can_open(mã), can_run(mã, thao tác) kiểm tra quyền."""
    loaded, items = {}, []
    for screen, panel_key, action, statuses, label in QUEUES:
        if not can_open(screen) or not can_run(screen, action):
            continue
        if screen not in loaded:
            loaded[screen] = load_screen(screen)
        panel = next((p for p in loaded[screen]["panels"] if p["key"] == panel_key), None)
        if panel is None:
            continue
        waiting = [row for row in panel["rows"] if statuses is None or row_status(panel_key, row) in statuses]
        if waiting:
            item = {"screen": screen, "tab": panel_key, "label": label, "count": len(waiting)}
            # Hạn quyết định sớm nhất, chỉ có ở hàng đợi nêu hạn (đề nghị điều chỉnh chuyên cần, YC-DD-05).
            deadlines = [row["han_duyet"] for row in waiting if row.get("han_duyet")]
            items.append({**item, "due": min(deadlines)} if deadlines else item)
    return items
