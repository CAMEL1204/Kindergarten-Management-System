"""Hợp đồng của mọi thao tác, viết tách khỏi `src/`.

- Cột vai chép từ Phụ lục A của `docs/design/ma-tran-chuc-nang.md`
  (HT=bgh, PHT=deputy, GV=gv gv2 gv3, Trực=truc, NH=nh, HY=hy, CC=cc, TD=td).
- Quyền mở màn hình chép từ Phụ lục B của cùng tài liệu.
- Kiểu trường: n số nguyên ≥ 1, c số nguyên ≥ 0, t chữ, d ngày, h giờ, m tháng, p mật khẩu,
  s(a|b) chọn một trong danh sách, r(số) danh sách tối đa chừng ấy dòng. Dấu ? là không bắt buộc.
  Danh sách trường là ảnh chụp hợp đồng đã đối chiếu với đặc tả dữ liệu vào của use case;
  `test_00_contract.py` báo khi mã lệch khỏi ảnh chụp này.
"""
import re

GV = "gv gv2 gv3"
BGH = "bgh deputy"
QD = "quyet_dinh:s(Đã duyệt|Từ chối)"
INTAKE = ("dot?:n tre?:n ma_tre?:t ho_ten?:t ngay_sinh?:d dinh_danh?:t khac_tre?:t ma?:tkenh?:s(Trực tiếp|Trực tuyến) "
          "ngay_du_kien?:d ho_ten_giam_ho?:t quan_he?:t sdt?:t dinh_danh_giam_ho?:t giay_to?:r(20)")
# Trường con của một dòng giấy tờ trong hồ sơ tiếp nhận.
PAPER_ROW = "id?:n loai:t moc_nop:d doi_chieu:s(Thiếu|Đã đối chiếu) hen_bo_sung?:d ngay_nhan?:d"
SRC = "s(Có mặt tại mốc chốt|Bản bàn giao)"
# Trường con của một trẻ trong lần trả theo nhóm (UC-09 bước 4): người nhận và giờ giao riêng từng trẻ.
DEPARTURE_ROW = "tre:n gio?:h giamHo?:n uyQuyen?:n yeuCau?:n ghi_chu?:t"
# Ghi chú theo dòng số liệu và tệp minh chứng của bản nháp báo cáo (UC-10 bước 3).
REPORT_EXTRAS = " ghi_chu_dong?:r(100) dinh_kem?:r(5)"

TABLE = [
    ("01", "account", "bgh", "nhanSu:n ten_dang_nhap:t password:p vai_tro_co_ban?:s(bgh|deputy|vp|gv|kt|bep)"),
    ("01", "password", "bgh", "id:n password:p"),
    ("01", "account_state", "bgh", "id:n trang_thai:s(Hoạt động|Khóa) ly_do:t"),
    ("01", "subsystem_grant", "bgh", "taiKhoan:n vai_tro:s(bgh|deputy|vp|gv|kt|bep) ly_do:t"),
    ("01", "subsystem_revoke", "bgh", "id:n ly_do:t"),
    ("01", "grant", "bgh", "taiKhoan:n quyen:n lop?:n vai_tro:t tu_ngay:d bat_dau?:h den_ngay?:d ket_thuc?:h"),
    ("01", "revoke", "bgh", "id:n"),
    ("02", "catalog", BGH + " kt",
     "loai:s(Biểu phí|Loại miễn giảm|Lịch nghỉ|Loại báo cáo|Danh mục trường|Năm học|Nhóm tuổi) "
     "ma:t gia_tri:t tu_ngay:d den_ngay?:d chi_tieu?:s(SS|CC|THU|SUAT|CONGNO) "
     "bo_phan?:s(Giáo vụ|Giáo viên|Kế toán|Bếp) pham_vi?:t ky?:m han_gui?:d"),
    ("02", "class", BGH + " vp", "ma:t nam_hoc:t nhom_tuoi:t chi_tieu:n tu_ngay:d den_ngay?:d"),
    ("02", "class_approve", BGH, "id:n quyet_dinh:t"),
    ("02", "catalog_submit", BGH + " kt", "id:n"),
    ("02", "catalog_approve", BGH, "id:n xac_nhan?:s(Đã đối chiếu)"),
    ("02", "catalog_end", BGH, "id:n den_ngay:d xac_nhan?:s(Đã đối chiếu)"),
    ("02", "catalog_cancel", BGH + " kt", "id:n"),
    ("02", "class_revise", BGH + " vp", "lop:n chi_tieu:n tu_ngay:d den_ngay?:d"),
    ("02", "class_end", BGH, "id:n den_ngay:d"),
    ("02", "class_cancel", BGH + " vp", "id:n"),
    ("02", "waiver", "kt", "tre:n loai:n muc_tien?:n ty_le?:n khoan_ap_dung:s(Học phí|Tạm thu tiền ăn) "
                           "can_cu:t tu_ky:m den_ky?:m"),
    ("02", "waiver_decide", BGH, "id:n " + QD),
    ("02", "waiver_revoke", BGH, "id:n ly_do:t"),
    ("03", "config", BGH, "tu_ngay:d xac_nhan?:s(Đã đối chiếu) don_tu:h don_den:h tra_tu:h tra_den:h ban_giao:h "
                          f"khoa_ngay:h chot_sang:h chot_trua:h chot_xe:h nguon_sang:{SRC} nguon_trua:{SRC} "
                          f"nguon_xe:{SRC} dinh_muc_sang:t dinh_muc_trua:t dinh_muc_xe:t"),
    ("04", "child_edit", "vp", "id:n ho_ten:t dinh_danh?:t can_cu:t khac_tre?:t"),
    ("04", "contact_edit", "vp", "id:n ho_ten:t quan_he:t sdt:t dinh_danh?:t can_cu:t"),
    ("04", "guardian_edit", "vp", "id:n quan_he:t can_cu:t"),
    ("04", "guardian_main_request", "vp", "id:n can_cu:t"),
    ("04", "guardian_main_decide", "bgh", f"id:n {QD} ly_do?:t"),
    ("04", "paper_edit", "vp", "id:n loai:t moc_nop:d doi_chieu:s(Thiếu|Đã đối chiếu) hen_bo_sung?:d "
                               "ngay_nhan?:d can_cu:t"),
    ("04", "authorization_replace", "vp", "id:n giamHo:n nguoiNhan:n so_giay:t tu_ngay:d den_ngay:d can_cu:t"),
    ("04", "care_reject", "deputy", "id:n ly_do:t"),
    ("04", "care_end", "vp", "id:n den_ngay:d ly_do:t"),
    ("04", "intake", "vp", INTAKE),
    ("04", "intake_submit", "vp", INTAKE),
    ("04", "intake_decide", "bgh", f"id:n {QD} ly_do?:t"),
    ("04", "paper", "vp", "dot:n loai:t moc_nop:d doi_chieu:s(Thiếu|Đã đối chiếu) hen_bo_sung?:d ngay_nhan?:d"),
    ("04", "authorization", "vp", "giamHo:n nguoiNhan:n so_giay:t tu_ngay:d den_ngay:d can_cu:t"),
    ("04", "authorization_revoke", "vp", "id:n can_cu?:t"),
    ("04", "care", "vp " + GV, "tre:n noi_dung:t can_cu:t tu_ngay:d den_ngay?:d"),
    ("04", "care_confirm", "deputy", "id:n"),
    ("04", "guardian", "vp", "tre:n ho_ten:t quan_he:t sdt:t dinh_danh:t chinh:c tu_ngay:d"),
    ("04", "recipient", "vp", "ho_ten:t quan_he:t sdt:t dinh_danh:t"),
    ("04", "birthdate_request", "vp", "tre:n ngay_sinh:d can_cu:t"),
    ("04", "birthdate_decide", "bgh", f"id:n {QD} ly_do?:t"),
    ("05", "placement", "vp", "tre:n lop?:n loai:s(Xếp mới|Tái nhập|Chuyển lớp|Thôi học|Nghỉ dài ngày|Bảo lưu|Quay lại) "
                              "tu_ngay:d den_ngay?:d ly_do:t"),
    ("05", "placement_decide", BGH, "id:n " + QD),
    ("05", "opening", "vp", "ma:t ma_lop:t nam_hoc:t nhom_tuoi:t chi_tieu:n ngay_hieu_luc:d lopNguon?:n gvcn?:n ly_do?:t"),
    ("05", "opening_line", "vp", "id:n xu_ly:s(Chuyển tiếp|Chuyển lớp|Bảo lưu|Thôi học) lopDich?:n ghi_chu?:t"),
    ("05", "opening_submit", "vp", "id:n"),
    ("05", "opening_decide", BGH, f"id:n {QD} so_quyet_dinh?:t y_kien?:t"),
    ("06", "staff", "vp", "ma:t ho_ten:t so_giay:t ngay_sinh:d loai_giay:t chuc_danh:t loai_nhan_su:t hop_dong:t "
                          "ngay_tiep_nhan:d sdt?:t email?:t dia_chi?:t gioi_tinh?:t"),
    ("06", "credential", "vp", "nhanSu:n so_hieu:t loai:t ten?:t chuyen_nganh?:t ngay_cap:d han_dung?:d doi_chieu:t"),
    ("06", "staff_edit", "vp", "id:n ho_ten:t ngay_sinh:d loai_giay:t chuc_danh:t loai_nhan_su:t hop_dong:t "
                               "ngay_tiep_nhan:d sdt?:t email?:t dia_chi?:t gioi_tinh?:t so_giay?:t can_cu:t"),
    ("06", "credential_edit", "vp", "id:n loai:t ten?:t chuyen_nganh?:t ngay_cap:d han_dung?:d doi_chieu:t "
                                    "so_hieu?:t can_cu:t"),
    ("06", "staff_paper", "vp", "nhanSu:n loai:t doi_chieu:s(Thiếu|Đã đối chiếu) ngay_nhan?:d"),
    ("06", "staff_paper_edit", "vp", "id:n loai:t doi_chieu:s(Thiếu|Đã đối chiếu) ngay_nhan?:d can_cu:t"),
    ("06", "staff_change", "vp", "nhanSu:n trang_thai:s(Đang làm|Tạm nghỉ|Nghỉ) tu_ngay:d den_ngay?:d can_cu:t"),
    ("06", "staff_confirm", BGH, "id:n"),
    ("07", "plan", "vp", "ma:t nam_hoc:t ngay_hieu_luc:d ly_do?:t"),
    ("07", "assignment", "vp", "lop:n giaoVien:n phuongAn?:n thayThe?:n thayCho?:n donNghi?:n bienDong?:n "
                               "vai_tro:s(Chủ nhiệm|Phụ lớp|Dạy thay) ca:t bat_dau:h ket_thuc:h tu_ngay:d den_ngay?:d"),
    ("07", "assignment_edit", "vp", "id:n xu_ly:s(Sửa|Bỏ dòng) lop?:n giaoVien?:n ca?:t bat_dau?:h ket_thuc?:h"),
    ("07", "plan_submit", "vp", "id:n"),
    ("07", "homeroom_change", "vp", "lop:n giaoVien:n tu_ngay:d nguoiBanGiao?:n ly_do:t"),
    ("07", "plan_decide", BGH, f"id:n {QD} y_kien?:t"),
    ("07", "leave", GV, "tu_ngay:d den_ngay:d ly_do:t"),
    ("07", "leave_decide", BGH, "id:n " + QD),
    ("07", "substitute_decide", BGH, "id:n " + QD),
    ("08", "late_pickup_note", GV + " truc", "id:n nhanSu:n phuong_an:t"),
    ("08", "absence_cancel", "vp " + GV, "id:n ly_do:t"),
    ("08", "absence", "vp " + GV, "tre:n tu_ngay:d den_ngay:d ly_do:t kenh:s(Điện thoại|Zalo|Đơn phụ huynh) nguoi_bao:t"),
    ("08", "trip", GV + " truc", "tre:n loai:s(Đón|Trả) gio?:h giamHo?:n uyQuyen?:n yeuCau?:n ghi_chu?:t"),
    ("08", "group_arrival", GV + " truc", "ds_tre:t gio?:h ghi_chu?:t"),
    ("08", "group_departure", GV + " truc", "ds_tra:r(100)"),
    ("08", "cancel", GV + " truc", "id:n ly_do:t"),
    ("08", "cancel_decide", BGH + " hy", "id:n " + QD),
    ("08", "pickup_request", GV + " truc", "luotDon:n ho_ten:t quan_he:t sdt:t cccd:t"),
    ("08", "pickup_verify", GV + " truc", "id:n kenh_xac_nhan:t noi_dung_xac_nhan:t cccd:t"),
    ("08", "pickup_decide", BGH + " nh", f"id:n {QD} ly_do?:t"),
    ("09", "lock", GV, "lop:n"),
    ("09", "absence_conclude", GV, "tre:n ket_qua:s(Vắng có phép|Vắng không phép|Chờ xác minh) can_cu:t"),
    ("09", "attendance_request", GV, "id:n ly_do:t chung_cu:t ket_qua?:s(Vắng có phép|Vắng không phép)"),
    ("09", "attendance_decide", BGH + " cc", f"id:n {QD} ly_do?:t"),
    ("10", "dish_edit", "bep", "id:n mon:t"),
    ("10", "menu", "bep", "tuan:d"),
    ("10", "meal", "bep", "thucDon:n ngay:d bua:s(Sáng|Trưa|Xế) mon:t"),
    ("10", "menu_submit", "bep", "id:n"),
    ("10", "menu_decide", BGH + " td", f"id:n {QD} ghi_chu?:t"),
    ("10", "announce", GV, "id:n lop:n"),
    ("10", "meal_feedback", GV, "tre:n bua:n noi_dung:t gio_ve?:h di_ung?:s(Có)"),
    ("11", "meal_count", GV, "lop:n bua:n"),
    ("11", "meal_adjust", GV, "bangChot:n chiTiet?:n chieu:s(Tăng|Giảm) so_de_nghi:n ly_do:t"),
    ("11", "meal_confirm", "bep", "id:n so_xac_nhan:c"),
    ("11", "meal_send", "bep", "bangChot:n thuc_giao:c"),
    ("11", "meal_receive", GV, "bangChot:n thuc_nhan:c ly_do_lech?:t"),
    ("12", "period_add", "kt", "ma:m tu_ngay:d den_ngay:d han_nop:d"),
    ("12", "period_edit", "kt", "id:n ma:m tu_ngay:d den_ngay:d han_nop:d"),
    ("12", "period_close", "kt", "id:n"),
    ("12", "bill", "kt", "tre:n ky:n"),
    ("12", "reconcile", "kt", "id:n kyGoc:n"),
    ("12", "bill_submit", "kt", "id:n"),
    ("12", "bill_decide", BGH, "id:n " + QD + " y_kien?:t"),
    ("12", "bill_publish", "kt", "id:n"),
    ("13", "receipt", "kt", "tre:n so_bien_lai:t so_tien:n phuong_thuc:s(Tiền mặt|Chuyển khoản) doi_chieu?:s(Đã đối chiếu)"),
    ("13", "credit", "kt", "soDu:n khoanDich:n so_tien:n"),
    ("13", "debt_reminder", "kt", "bang:n kenh:s(Điện thoại|Tin nhắn|Trực tiếp|Giấy báo) noi_dung:t"),
    ("13", "voucher", "kt", "tre:n loai:s(Điều chỉnh khoản|Sửa biên lai|Hoàn số dư có|Hoàn chênh lệch thôi học) "
                            "khoanGoc?:n phieuGoc?:n chieu_dieu_chinh?:s(Tăng|Giảm) so_tien:n giam_chua_thu?:c ly_do:t"),
    ("13", "voucher_decide", BGH, f"id:n {QD} ly_do?:t"),
    ("14", "report", "vp kt bep " + GV, "loai:s(SS|CC|THU|SUAT|CONGNO) ten_bao_cao?:t hinh_thuc:s(Định kỳ|Đột xuất) ky:m "
                                        "pham_vi:t ma_su_viec?:t su_viec?:t han_rieng?:d "
                                        "tiep_nhan?:s(Tiếp nhận bàn giao) ghi_chu?:t" + REPORT_EXTRAS),
    ("14", "report_edit", "vp kt bep " + GV, "id:n ghi_chu?:t" + REPORT_EXTRAS + " bo_dinh_kem?:r(5)"),
    ("14", "report_send", "vp kt bep " + GV, "id:n"),
    ("14", "report_decide", BGH, "id:n quyet_dinh:s(Đã duyệt|Yêu cầu bổ sung) noi_dung?:t"),
]

# Phụ lục B: vai được mở từng màn hình.
SCREENS = {
    "01": "bgh", "02": BGH + " vp kt", "03": BGH, "04": BGH + " vp " + GV, "05": BGH + " vp", "06": BGH + " vp",
    "07": BGH + " vp " + GV, "08": "vp " + GV + " truc nh hy", "09": GV + " cc", "10": BGH + " bep td " + GV,
    "11": "bep " + GV, "12": BGH + " kt", "13": BGH + " kt", "14": BGH + " vp kt bep " + GV,
}
TITLES = {
    "01": "Quản trị tài khoản", "02": "Cập nhật danh mục dùng chung", "03": "Thiết lập cấu hình vận hành",
    "04": "Quản lý hồ sơ trẻ", "05": "Quản lý xếp lớp", "06": "Quản lý hồ sơ nhân sự",
    "07": "Quản lý phân công giảng dạy", "08": "Quản lý giao nhận trẻ", "09": "Quản lý chuyên cần",
    "10": "Quản lý thực đơn", "11": "Quản lý suất ăn", "12": "Lập bảng phải thu",
    "13": "Quản lý thanh toán học phí", "14": "Quản lý báo cáo",
}

SAMPLE = {"n": 1, "c": 1, "t": "Nội dung thử", "d": "2026-10-20", "h": "08:00", "m": "2026-12", "p": "Mat-khau-moi-1",
          }
# Một dòng đúng kiểu cho từng trường danh sách. Nội dung tệp là base64 của "%PDF-1.4".
ROW_SAMPLE = {"giay_to": {"loai": "Khai sinh", "moc_nop": "2026-10-20", "doi_chieu": "Thiếu"},
              "ghi_chu_dong": {"dong": "A", "ghi_chu": "Nội dung thử"},
              "ds_tra": {"tre": 1, "gio": "08:00", "giamHo": 1},
              "dinh_kem": {"ten": "minh-chung.pdf", "noi_dung": "JVBERi0xLjQ="}, "bo_dinh_kem": {"id": 1}}


class Field:
    def __init__(self, text):
        self.name, self.kind, options = re.fullmatch(r"(\w+\??):([ntcdhmpsr])(?:\((.*)\))?", text).groups()
        self.required = not self.name.endswith("?")
        self.name = self.name.rstrip("?")
        self.max_rows = int(options) if self.kind == "r" else None
        self.options = tuple(options.split("|")) if self.kind == "s" else None

    @property
    def sample(self):
        if self.kind == "r":
            return [ROW_SAMPLE[self.name]]
        return self.options[0] if self.options else SAMPLE[self.kind]


def parse_fields(text):
    return [Field(item) for item in re.findall(r"\w+\??:[ntcdhmpsr](?:\([^)]*\))?", text)]


class Action:
    def __init__(self, screen, key, roles, fields):
        self.screen, self.key, self.roles = screen, key, tuple(roles.split())
        self.fields = parse_fields(fields)

    @property
    def id(self):
        return f"{self.screen}-{self.key}"

    @property
    def role(self):
        """Một vai được phép, dùng khi test không nhắm vào phân quyền."""
        return self.roles[0]

    def sample(self, optional=False):
        """Thân yêu cầu đúng kiểu cho mọi trường (chưa chắc đúng nghiệp vụ)."""
        body = {f.name: f.sample for f in self.fields if f.required or optional}
        if self.key == "catalog":
            body["loai"] = "Danh mục trường"  # Loại duy nhất nhận giá trị là chữ tự do.
        return body


ACTIONS = [Action(*row) for row in TABLE]
BY_KEY = {(a.screen, a.key): a for a in ACTIONS}
