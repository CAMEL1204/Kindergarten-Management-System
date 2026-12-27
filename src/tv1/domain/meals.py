"""NV07 - Chốt suất theo bữa, điều chỉnh, bàn giao bếp - lớp (UC-18).

Số suất lấy từ chuyên cần đã ghi (QT-SA-01): theo bản bàn giao hoặc theo lượt
đón có trước mốc chốt, trừ trẻ về sớm trước giờ phục vụ.
"""
from ...shared.errors import rule
from ...shared.immutable import immutable, read_only
from ...shared.statuses import StatusText
from .attendance import HANDOVER_PRESENT

MEAL_KEYS = {"Sáng": "sang", "Trưa": "trua", "Xế": "xe"}
SERVICE_TIME = {"Sáng": "08:00", "Trưa": "11:30", "Xế": "15:00"}
FROM_HANDOVER = "Bản bàn giao"


class MealBatchStatus(StatusText):
    CLOSED = "Đã chốt"
    DELIVERED = "Đã bàn giao"


class MealAdjustmentStatus(StatusText):
    PENDING = "Chờ xác nhận"
    CONFIRMED = "Đã xác nhận"
    PARTIAL = "Xác nhận một phần"
    REJECTED = "Từ chối"


CLOSED, DELIVERED = MealBatchStatus


@immutable
class MealCount:
    """Tính bảng chốt một bữa cho một lớp."""

    def __init__(self, meal_kind, config, day):
        self.kind = meal_kind
        self.key = MEAL_KEYS[meal_kind]
        self.config, self.day = read_only(config), day
        self.cutoff = day + " " + config["chot_" + self.key]

    def ensure_time(self, hour):
        rule(hour >= self.config["chot_" + self.key], "Chưa đến mốc chốt suất.")

    def is_present(self, record, trip):
        if self.config["nguon_" + self.key] == FROM_HANDOVER:
            return record["ban_giao"] == HANDOVER_PRESENT
        return bool(trip and trip["luc_thuc_te"] <= self.cutoff and trip["luc_ghi"] <= self.cutoff
                    and (not trip["luc_huy"] or self.cutoff < trip["luc_huy"]))

    def line(self, record, trip):
        """(có suất 0/1, lý do loại hoặc None)."""
        early = bool(record["gio_ve"] and record["gio_ve"] <= SERVICE_TIME[self.kind])
        served = int(self.is_present(record, trip) and not early)
        return served, None if served else ("Về sớm" if early else "Không có mặt tại mốc")

    @staticmethod
    def ensure_within_roster(count, roster):
        rule(count <= roster, "Số suất vượt sĩ số.")


@immutable
class MealBatchState:
    """Bảng chốt: chỉ đề nghị, xác nhận, giao khi còn Đã chốt và chưa có lượt giao chờ nhận."""

    def __init__(self, batch, pending_delivery):
        self.batch, self.pending_delivery = read_only(batch), bool(pending_delivery)

    @property
    def open(self):
        return self.batch["trang_thai"] == CLOSED and not self.pending_delivery

    def ensure_adjustable(self):
        rule(self.open, "Bảng đã bàn giao.")


class AdjustmentConfirmation:
    """Bếp xác nhận 0 (từ chối), một phần hoặc đủ số đề nghị; số cần giao nằm trong [0, sĩ số]."""

    @staticmethod
    def status(confirmed, requested):
        if confirmed == 0:
            return MealAdjustmentStatus.REJECTED
        return MealAdjustmentStatus.CONFIRMED if confirmed == requested else MealAdjustmentStatus.PARTIAL

    @staticmethod
    def ensure_valid(batch_open, confirmed, requested):
        rule(batch_open and confirmed <= requested, "Số xác nhận vượt đề nghị hoặc bảng đã bàn giao.")

    @staticmethod
    def needed_after(needed, confirmed, direction, roster):
        after = needed + confirmed * (1 if direction == "Tăng" else -1)
        rule(0 <= after <= roster, "Số cần giao vượt giới hạn sĩ số.")
        return after


class MealHandover:
    """Bếp giao, lớp nhận: thực nhận không vượt thực giao; lệch phải có lý do."""

    @staticmethod
    def ensure_deliverable(batch, delivered, roster, has_pending):
        rule(batch["trang_thai"] == CLOSED and delivered <= roster, "Bảng đã bàn giao hoặc thực giao vượt sĩ số.")
        rule(not has_pending, "Còn đề nghị điều chỉnh chờ xác nhận.")

    @staticmethod
    def receive(batch, delivery, received, needed, reason):
        rule(delivery and batch["trang_thai"] == CLOSED and received <= delivery["thuc_giao"],
             "Bếp chưa giao hoặc thực nhận vượt thực giao.")
        match = received == delivery["thuc_giao"] == needed
        rule(match or reason, "Cần ghi lý do chênh lệch.")
        return "Khớp" if match else "Chênh lệch"
