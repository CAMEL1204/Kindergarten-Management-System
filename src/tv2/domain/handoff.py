"""NV08 - Lượt đón, lượt trả, báo nghỉ, nhận trẻ hộ (UC-07, UC-08).

"Đón" chỉ là lượt buổi sáng. Buổi chiều dùng "trả", căn cứ là đúng một trong:
giám hộ còn hiệu lực, giấy ủy quyền cố định, yêu cầu nhận trẻ hộ đã duyệt.
"""
import re

from ...shared.dates import next_day
from ...shared.errors import allowed, rule, valid
from ...shared.immutable import immutable
from ...shared.statuses import ApprovalStatus, StatusText

ARRIVAL, DEPARTURE = "Đón", "Trả"
HANDOFF_ROLES = frozenset({"gv", "gv2", "gv3", "truc"})
# Kênh phụ huynh báo nghỉ; minh chứng đính kèm để đợt sau.
ABSENCE_CHANNELS = ("Điện thoại", "Zalo", "Đơn phụ huynh")


class TripStatus(StatusText):
    VALID = "Hợp lệ"
    CANCELLED = "Đã hủy"
    CANCEL_PENDING = "Chờ duyệt hủy"


VALID, CANCELLED, CANCEL_PENDING = TripStatus


@immutable
class TripRecord:
    """Kiểm tra một lượt trước khi ghi."""

    def __init__(self, kind, hour, recorded_hour, day):
        valid(kind in (ARRIVAL, DEPARTURE), "Loại lượt không hợp lệ.")
        rule(hour <= recorded_hour, "Giờ thực tế không thể sau giờ ghi.")
        self.kind, self.stamp = kind, day + " " + hour

    def ensure_first_of_kind(self, existing):
        rule(not existing, "Trẻ đã có lượt này.")

    def ensure_basis(self, arrival, guardian, authorization, request):
        if self.kind == DEPARTURE:
            rule(arrival and arrival["luc_thuc_te"] < self.stamp, "Cần lượt đón trước giờ trả.")
            rule(sum(bool(k) for k in (guardian, authorization, request)) == 1, "Chọn đúng một căn cứ trả.")
        else:
            rule(not authorization and not request, "Lượt đón chỉ chọn giám hộ nếu có.")

    @staticmethod
    def ensure_guardian(row, child, day):
        rule(row["tre"] == child and row["tu_ngay"] <= day and (not row["den_ngay"] or day < row["den_ngay"]),
             "Giám hộ không còn hiệu lực cho trẻ.")

    def ensure_recipient(self, guardian):
        """Lượt trả chỉ giao cho giám hộ chính; giám hộ phụ cần ủy quyền hoặc duyệt nhận hộ (QT-HS-05, QT-DT-04)."""
        rule(self.kind == ARRIVAL or guardian["chinh"],
             "Chỉ người giám hộ chính được nhận trẻ. Người khác cần giấy ủy quyền hoặc yêu cầu nhận hộ đã duyệt.")

    def ensure_request(self, request, arrival):
        rule(arrival and request["luotDon"] == arrival["id"] and request["trang_thai"] == ApprovalStatus.APPROVED
             and request["luc_duyet"] <= self.stamp, "Yêu cầu chưa duyệt cho lượt đón này tại giờ trả.")


class HandoffPolicy:
    """Chỉ giáo viên được giao lớp và nhân sự trực được ghi lượt; vai trò khác chỉ tra cứu."""

    @staticmethod
    def ensure_writer(role):
        allowed(role in HANDOFF_ROLES, "Vai trò chỉ được tra cứu.")


class TripCancellation:
    """Hủy lượt đón có hiệu lực ngay; hủy lượt trả phải chờ duyệt."""

    @staticmethod
    def next_status(trip, has_departure):
        rule(trip["trang_thai"] == VALID, "Lượt không còn hợp lệ để hủy.")
        if trip["loai"] == ARRIVAL:
            rule(not has_departure, "Còn lượt trả chưa hủy.")
            return CANCELLED
        return CANCEL_PENDING

    @staticmethod
    def ensure_reviewable(trip, actor_id):
        allowed(trip["loai"] == DEPARTURE and trip["nguoi_huy"] != actor_id, "Không được tự duyệt hủy.")


@immutable
class AbsenceNotice:
    """Báo nghỉ của trẻ: không đi qua biến động lớp, không chồng báo nghỉ khác."""

    def __init__(self, start, last_day, start_placement, end_placement):
        valid(last_day >= start, "Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        rule(start_placement["id"] == end_placement["id"], "Khoảng nghỉ đi qua biến động lớp. Ghi riêng từng khoảng.")
        self.start, self.end = start, next_day(last_day)

    @staticmethod
    def ensure_no_overlap(overlap):
        rule(not overlap, "Đã có báo nghỉ trùng ngày.")


class PickupRequest:
    """Yêu cầu nhận trẻ hộ: Chờ xác minh -> Chờ duyệt -> Đã duyệt/Từ chối."""

    @staticmethod
    def ensure_open_arrival(trip, has_departure):
        rule(trip["loai"] == ARRIVAL and trip["trang_thai"] == VALID and not has_departure,
             "Lượt đón không đủ điều kiện.")

    @staticmethod
    def ensure_still_at_school(trip, has_departure):
        rule(trip["trang_thai"] == VALID and not has_departure, "Trẻ không còn ở trường theo lượt này.")


def parse_child_list(text, limit):
    """Danh sách ID trẻ cho đón theo nhóm: 1..limit ID dương, không trùng."""
    tokens = [token.strip() for token in text.split(",")]
    rule(1 <= len(tokens) <= limit and all(re.fullmatch(r"[1-9][0-9]{0,11}", t) for t in tokens),
         f"Nhập từ 1 đến {limit} ID trẻ hợp lệ.")
    children = [int(token) for token in tokens]
    ensure_group(children, limit)
    return children


def ensure_group(children, limit):
    """Một lần ghi theo nhóm: 1..limit trẻ, mỗi trẻ đúng một dòng."""
    rule(1 <= len(children) <= limit, f"Mỗi lần ghi từ 1 đến {limit} trẻ.")
    rule(len(set(children)) == len(children), "Danh sách trẻ bị trùng.")
