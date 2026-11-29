"""NV04 - Dịch vụ hồ sơ nhân sự và biến động (MH-06)."""
from ...shared.commands import BGH, END, START, action, id_field
from ..domain.staff import STAFF_STATUSES, StaffChange


class StaffService:
    def __init__(self, staff, short_leave_limit):
        self.staff, self.short_leave_limit = staff, short_leave_limit

    def add_staff(self, actor, data):
        return {"id": self.staff.add_staff(**data)}

    def add_credential(self, actor, data):
        return {"id": self.staff.add_credential(**data)}

    def submit_change(self, actor, data):
        change = StaffChange(data["trang_thai"], data["tu_ngay"], data.get("den_ngay"), self.short_leave_limit)
        return {"id": self.staff.add_change(nhanSu=data["nhanSu"], trang_thai=change.status, tu_ngay=change.start,
                                            den_ngay=change.end, can_cu=data["can_cu"], dung_lop=change.keeps_class,
                                            day_thay=change.keeps_class)}

    def confirm_change(self, actor, data):
        row = self.staff.change(data["id"])
        StaffChange.ensure_unconfirmed(row)
        self.staff.close_confirmed_from(row["nhanSu"], row["tu_ngay"])
        self.staff.confirm(row["id"], actor.id)
        return {"id": row["id"]}


ACTIONS = [
    action("06", "staff", "Thêm hồ sơ nhân sự", "vp", "staff.add_staff", ("ma", "Mã nhân sự"), ("ho_ten", "Họ tên"),
           ("ngay_sinh", "Ngày sinh", "date"), ("loai_giay", "Loại giấy"), ("so_giay", "Số giấy"),
           ("chuc_danh", "Chức danh"), ("loai_nhan_su", "Loại nhân sự"), ("hop_dong", "Hợp đồng"),
           ("ngay_tiep_nhan", "Ngày tiếp nhận", "date")),
    action("06", "credential", "Ghi văn bằng", "vp", "staff.add_credential", ("nhanSu", "ID nhân sự", "number"),
           ("loai", "Loại văn bằng"), ("so_hieu", "Số hiệu"), ("ngay_cap", "Ngày cấp", "date"),
           ("han_dung?", "Hạn dùng", "date"), ("doi_chieu", "Kết quả đối chiếu")),
    action("06", "staff_change", "Trình biến động nhân sự", "vp", "staff.submit_change",
           ("nhanSu", "ID nhân sự", "number"), ("trang_thai", "Biến động", STAFF_STATUSES), START, END,
           ("can_cu", "Căn cứ")),
    action("06", "staff_confirm", "Xác nhận biến động", BGH, "staff.confirm_change", id_field("ID biến động nhân sự")),
]
