"""NV04 - Dịch vụ hồ sơ nhân sự và biến động (MH-06)."""
from ...shared.commands import BGH, END, START, action, id_field
from ...shared.errors import allowed, rule
from ..domain.staff import STAFF_STATUSES, StaffChange, duplicate_warning


class StaffService:
    def __init__(self, staff, short_leave_limit):
        self.staff, self.short_leave_limit = staff, short_leave_limit

    def add_staff(self, actor, data):
        self._validate_staff(actor, data)
        warning = duplicate_warning(self.staff.same_name_staff(data["ho_ten"], data["ngay_sinh"]))
        return {"id": self.staff.add_staff(**data), **warning}

    def add_credential(self, actor, data):
        self._validate_credential(data)
        return {"id": self.staff.add_credential(**data)}

    @staticmethod
    def _validate_staff(actor, data):
        rule(data["ngay_sinh"] <= min(actor.day, data["ngay_tiep_nhan"]), "Ngày sinh không hợp lệ.")
        email = data.get("email")
        rule(not email or (email.count("@") == 1 and all(email.split("@")) and not any(c.isspace() for c in email)),
             "Email không hợp lệ.")

    @staticmethod
    def _validate_credential(data):
        rule(not data.get("han_dung") or data["han_dung"] >= data["ngay_cap"], "Hạn dùng phải từ ngày cấp trở đi.")

    def edit_staff(self, actor, data):
        row = self.staff.record("NHAN_SU", data["id"])
        values = {key: data.get(key) for key in ("ho_ten", "ngay_sinh", "loai_giay", "chuc_danh",
                  "loai_nhan_su", "hop_dong", "ngay_tiep_nhan", "sdt", "email", "dia_chi", "gioi_tinh")}
        if "so_giay" in data:
            values["so_giay"] = data["so_giay"]
        self._validate_staff(actor, values)
        renamed = (row["ho_ten"], row["ngay_sinh"]) != (values["ho_ten"], values["ngay_sinh"])
        warning = duplicate_warning(self.staff.same_name_staff(values["ho_ten"], values["ngay_sinh"], row["id"])
                                    if renamed else [])
        self.staff.edit("NHAN_SU", row, values, row["id"], actor.id, actor.stamp, data["can_cu"])
        return {"id": row["id"], **warning}

    def edit_credential(self, actor, data):
        row = self.staff.record("VAN_BANG", data["id"])
        values = {key: data.get(key) for key in ("loai", "ten", "chuyen_nganh", "ngay_cap", "han_dung", "doi_chieu")}
        if "so_hieu" in data:
            values["so_hieu"] = data["so_hieu"]
        self._validate_credential(values)
        self.staff.edit("VAN_BANG", row, values, row["nhanSu"], actor.id, actor.stamp, data["can_cu"])
        return {"id": row["id"]}

    def add_paper(self, actor, data):
        self._validate_paper(actor, data)
        return {"id": self.staff.add_paper(**data)}

    def edit_paper(self, actor, data):
        row = self.staff.record("GIAY_TO_NHAN_SU", data["id"])
        values = {key: data.get(key) for key in ("loai", "doi_chieu", "ngay_nhan")}
        self._validate_paper(actor, values)
        self.staff.edit("GIAY_TO_NHAN_SU", row, values, row["nhanSu"], actor.id, actor.stamp, data["can_cu"])
        return {"id": row["id"]}

    @staticmethod
    def _validate_paper(actor, data):
        received = data.get("ngay_nhan")
        rule(data["doi_chieu"] != "Đã đối chiếu" or received, "Cần ngày nhận giấy tờ đã đối chiếu.")
        rule(not received or received <= actor.day, "Ngày nhận giấy tờ sau ngày nghiệp vụ.")

    def submit_change(self, actor, data):
        change = StaffChange(data["trang_thai"], data["tu_ngay"], data.get("den_ngay"), self.short_leave_limit)
        return {"id": self.staff.add_change(nhanSu=data["nhanSu"], trang_thai=change.status, tu_ngay=change.start,
                                            den_ngay=change.end, can_cu=data["can_cu"], dung_lop=change.keeps_class,
                                            day_thay=change.keeps_class, nguoi_lap=actor.id)}

    def confirm_change(self, actor, data):
        row = self.staff.change(data["id"])
        allowed(row["nguoi_lap"] != actor.id, "Người lập không được tự xác nhận biến động.")
        StaffChange.ensure_unconfirmed(row)
        self.staff.close_confirmed_from(row["nhanSu"], row["tu_ngay"])
        self.staff.confirm(row["id"], actor.id)
        return {"id": row["id"]}


STAFF_DETAILS = (("ho_ten", "Họ tên"), ("ngay_sinh", "Ngày sinh", "date"), ("loai_giay", "Loại giấy"),
                 ("chuc_danh", "Chức danh"), ("loai_nhan_su", "Loại nhân sự"), ("hop_dong", "Hợp đồng"),
                 ("ngay_tiep_nhan", "Ngày tiếp nhận", "date"), ("sdt?", "Điện thoại"), ("email?", "Email"),
                 ("dia_chi?", "Địa chỉ"), ("gioi_tinh?", "Giới tính"))
CREDENTIAL_DETAILS = (("loai", "Loại văn bằng"), ("ten?", "Tên văn bằng"), ("chuyen_nganh?", "Chuyên ngành"),
                      ("ngay_cap", "Ngày cấp", "date"),
                      ("han_dung?", "Hạn dùng", "date"), ("doi_chieu", "Kết quả đối chiếu"))
PAPERS = (("loai", "Loại giấy tờ"), ("doi_chieu", "Đối chiếu", ("Thiếu", "Đã đối chiếu")),
          ("ngay_nhan?", "Ngày nhận", "date"))

ACTIONS = [
    action("06", "staff", "Thêm hồ sơ nhân sự", "vp", "staff.add_staff", ("ma", "Mã nhân sự"), ("ho_ten", "Họ tên"),
           ("so_giay", "Số giấy"), *STAFF_DETAILS[1:]),
    action("06", "credential", "Ghi văn bằng", "vp", "staff.add_credential", ("nhanSu", "ID nhân sự", "number"),
           ("so_hieu", "Số hiệu"), *CREDENTIAL_DETAILS),
    action("06", "staff_edit", "Sửa hồ sơ nhân sự", "vp", "staff.edit_staff", id_field("ID nhân sự"),
           *STAFF_DETAILS, ("so_giay?", "Số giấy mới"), ("can_cu", "Căn cứ")),
    action("06", "credential_edit", "Sửa thông tin văn bằng", "vp", "staff.edit_credential", id_field("ID văn bằng"),
           *CREDENTIAL_DETAILS, ("so_hieu?", "Số hiệu mới"), ("can_cu", "Căn cứ")),
    action("06", "staff_paper", "Bổ sung giấy tờ nhân sự", "vp", "staff.add_paper", ("nhanSu", "ID nhân sự", "number"),
           *PAPERS),
    action("06", "staff_paper_edit", "Sửa giấy tờ nhân sự", "vp", "staff.edit_paper", id_field("ID giấy tờ"),
           *PAPERS, ("can_cu", "Căn cứ")),
    action("06", "staff_change", "Trình biến động nhân sự", "vp", "staff.submit_change",
           ("nhanSu", "ID nhân sự", "number"), ("trang_thai", "Biến động", STAFF_STATUSES), START, END,
           ("can_cu", "Căn cứ")),
    action("06", "staff_confirm", "Xác nhận biến động", BGH, "staff.confirm_change", id_field("ID biến động nhân sự")),
]
