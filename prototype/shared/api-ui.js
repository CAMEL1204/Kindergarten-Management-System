
"use strict";

(async () => {
  const screen = location.pathname.match(/mh-(\d{2})\//)?.[1];
  const q = new URLSearchParams(location.search);
  const $ = (id) => document.getElementById(id);
  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
  const names = {
    ngay_co_mat:"Ngày đi học", ngay_da_khoa:"Ngày đã chốt", ty_le:"Tỷ lệ đi học", phien:"Phiên bản",
    truoc:"Trước điều chỉnh", sau:"Đề nghị", chung_cu:"Minh chứng",
    id: "Mã", ma: "Mã", ho_ten: "Họ tên", ngay_hoc: "Ngày", ngay: "Ngày", lop: "Lớp", tre: "ID trẻ",
    ngay_sinh_truoc: "Ngày sinh đang dùng", ngay_sinh_de_nghi: "Ngày sinh đề nghị", ly_do: "Lý do",
    ma_tre: "Mã trẻ", trang_thai: "Trạng thái", du_con_lai: "Dư còn dùng", con_no: "Còn nợ",
    phai_thu: "Phải thu sau điều chỉnh", da_phan_bo: "Đã phân bổ", da_can_tru: "Đã cấn trừ",
    so_tien: "Số tiền gốc", so_thu: "Số thu hiệu lực", so_ban_dau: "Chốt gốc", dieu_chinh: "Điều chỉnh",
    can_giao: "Cần giao", thuc_giao: "Thực giao", thuc_nhan: "Thực nhận", gia_tri: "Giá trị",
    gia_tri_cu: "Ảnh đã gửi", gia_tri_hien_tai: "Nguồn hiện tại", moi_khop: "Mới khớp",
    khong_con_khop: "Không còn khớp", doi_phien: "Đổi phiên nguồn", pham_vi: "Phạm vi",
    den_ngay: "Đến ngày", tu_ngay: "Từ ngày", so_phien: "Phiên", so_bien_lai: "Số biên lai",
    doiSoat: "ID đối soát", bangChot: "ID bảng chốt", khoanGoc: "ID khoản gốc", phieuGoc: "ID phiếu gốc",
    luc_thuc_te: "Giờ thực tế", luc_ghi: "Giờ ghi", nguoi_lap: "Người lập", nguoi_duyet: "Người duyệt",
    trang_thai_dong: "Hiệu lực dòng", co_mat_moc_sang: "Có mặt tại mốc sáng", den_muon: "Đến muộn",
    so_xac_nhan: "Số xác nhận", so_de_nghi: "Số đề nghị", khoanDich: "ID khoản đích",
    can_cu_ket_luan: "Căn cứ xác minh", bao_nghi: "Báo nghỉ",
    quyet_dinh: "Quyết định", ket_qua: "Kết quả", donNghi: "ID đơn nghỉ", bienDong: "ID biến động",
    nam_hoc: "Năm học", chuc_danh: "Chức danh", ghi_chu: "Ghi chú", luotDon: "ID lượt đón",
    dot: "ID hồ sơ tiếp nhận", tiep_nhan: "Hồ sơ tiếp nhận", con_thieu: "Còn thiếu", kenh: "Kênh",
    ngay_sinh: "Ngày sinh", ngay_du_kien: "Ngày học dự kiến", ngay_dang_ky: "Ngày đăng ký", doi_chieu: "Đối chiếu", doi_chieu_trung: "Đối chiếu trùng",
    loai_giay: "Loại giấy tờ", ho_ten_giam_ho: "Họ tên giám hộ", che_do: "Chế độ", ma_dot: "Mã đợt",
    van_hanh: "Vận hành", quyet_dinh_gvcn: "Quyết định GVCN", gvcn_de_xuat: "GVCN đề xuất", lop_nguon: "Lớp năm trước",
    chuyen_tiep: "Chuyển tiếp", ngoai_le: "Ngoại lệ", phuong_an_gvcn: "Phương án GVCN", so_quyet_dinh: "Số quyết định",
    xu_ly: "Xử lý", lop_dich: "Lớp đích", ho_so: "Hồ sơ", luc_kich_hoat: "Vào vận hành lúc", y_kien: "Ý kiến",
    ban_giao: "Bàn giao sáng", ban_giao_ghi_nhan: "Bản bàn giao", luc_tao_ban_giao: "Ghi bàn giao lúc", nhan_ho_cho: "Nhận hộ",
    nguoi_ban_giao: "Người bàn giao", nguoi_bao: "Người báo", luc_tiep_nhan: "Lúc tiếp nhận", email: "Email", sdt: "SĐT",
    so_lieu: "Số liệu", nhom_tuoi: "Nhóm tuổi", ngay_hieu_luc: "Ngày hiệu lực", chi_tieu: "Chỉ tiêu", luc_trinh: "Lúc trình",
    luc_duyet: "Lúc duyệt", luc_khoa_ngay: "Giờ chốt điểm danh", luc_ban_giao: "Mốc bàn giao", lopDich: "ID lớp đích",
    xepLop: "ID xếp lớp", ghi_chu_duyet: "Ghi chú duyệt",
    quan_he: "Quan hệ với trẻ", noi_dung: "Nội dung", can_cu: "Căn cứ",
    loai: "Loại", so_giay: "Số giấy", moc_nop: "Mốc nộp", hen_bo_sung: "Hẹn bổ sung",
    ngay_nhan: "Ngày nhận", luc_hieu_luc: "Thời điểm hiệu lực", luc_thu_hoi: "Thời điểm thu hồi",
    he_thong_con_kiem_nhiem: "Kiêm nhiệm", vai_tro_kiem_nhiem: "Hệ thống con", luc_cap: "Thời điểm cấp",
    nguoi_cap: "Người cấp", nguoi_thu_hoi: "Người thu hồi", ly_do_thu_hoi: "Lý do thu hồi",
    quyen: "Mã quyền", soDu: "Biên lai nguồn", phieuNguon: "Phiếu nguồn", da_su_dung_du: "Đã sử dụng dư",
    ben_giao: "Người giao", ben_nhan: "Người nhận", luc_giao: "Lúc giao", ly_do_lech: "Lý do chênh lệch",
    khoa_nguon: "Khóa nguồn", phien_nguon: "Phiên nguồn", dieu_kien: "Điều kiện lọc",
    bo_phan: "Bộ phận", luc_gui: "Lúc gửi", tre_han: "Trễ hạn", ghi_chu_nhap: "Ghi chú bản nháp",
    phien: "Phiên", bua: "Bữa", ky_goc: "Kỳ gốc", id_ky: "Mã tham chiếu kỳ thu",
    ngay_co_mat: "Số ngày có mặt", tien_tam_thu: "Tiền tạm thu", tien_quyet_toan: "Tiền quyết toán",
    dinh_danh: "Số định danh", gioi_tinh: "Giới tính", dia_chi: "Địa chỉ", cccd: "CCCD", so_hieu: "Số hiệu",
    chuyen_nganh: "Chuyên ngành", ngay_cap: "Ngày cấp", han_dung: "Hạn dùng", hop_dong: "Hợp đồng",
    ngay_tiep_nhan: "Ngày tiếp nhận", ngay_vao_lop: "Ngày vào lớp", hieu_luc: "Hiệu lực",
    canh_bao_nhom_tuoi: "Cảnh báo nhóm tuổi", doi_tuong: "Đối tượng", khoa_ban_ghi: "ID bản ghi", gia_tri_sau: "Giá trị sau",
    nguoi_de_nghi: "Người đề nghị", luc_de_nghi: "Lúc đề nghị", nguoi_thuc_hien: "Người thực hiện", luc_thuc_hien: "Lúc thực hiện",
    nguoi_quyet_dinh: "Người quyết định", luc_quyet_dinh: "Lúc quyết định", ly_do_tu_choi: "Lý do từ chối", ma_duyet: "Mã duyệt",
    luc_huy: "Lúc hủy", ly_do_huy: "Lý do hủy", luc_cap_nhat: "Lúc cập nhật", phien_ghi: "Lần cập nhật",
    thao_tac: "Thao tác", he_thong_con: "Hệ thống con", tu_luc: "Từ lúc", den_luc: "Đến lúc", thu_hoi: "Thu hồi lúc",
    don_tu: "Đón từ", don_den: "Đón đến", tra_tu: "Trả từ", tra_den: "Trả đến", chot_sang: "Chốt suất sáng",
    nguon_sang: "Nguồn tính bữa sáng", nguon_trua: "Nguồn tính bữa trưa", nguon_xe: "Nguồn tính bữa xế",
    dinh_muc_sang: "Định mức bữa sáng", dinh_muc_trua: "Định mức bữa trưa", dinh_muc_xe: "Định mức bữa xế",
    gio_don: "Giờ đón", gio_tra: "Giờ trả", gio_ve: "Giờ về", nguoi_duoc_uy_quyen: "Người được ủy quyền",
    nguoi_trong: "Người tiếp tục trông", phuong_an: "Phương án", yeu_cau_dang_cho: "Yêu cầu nhận hộ đang chờ",
    nguoi_duoc_thay: "Người được thay", vang_mat: "Vắng mặt", ngay_da_khoa: "Số ngày đã khóa",
    tuan: "Tuần từ", mon: "Món", mon_cu: "Món cũ", mon_moi: "Món mới", luc_thong_bao: "Lúc thông báo", luc_thay_the: "Lúc thay thế",
    co_suat: "Có suất", ly_do_loai: "Lý do không tính suất", chieu: "Chiều điều chỉnh", chieu_dieu_chinh: "Chiều điều chỉnh",
    so_ngay_qua_han: "Số ngày quá hạn", da_thu: "Đã thu", so_lan_nhac: "Số lần đã nhắc", lan_nhac_gan_nhat: "Lần nhắc gần nhất",
    giam_ho_chinh: "Người giám hộ chính", luc_nhac: "Lúc nhắc", so_con_no: "Còn nợ lúc nhắc", nguoi_nhac: "Người nhắc", bang: "Mã bảng phải thu",
    ngay_thu: "Ngày thu", phuong_thuc: "Phương thức", nguoi_thu: "Người thu", han_nop: "Hạn nộp", luc_phat_hanh: "Lúc phát hành",
    tu_ky: "Từ kỳ", den_ky: "Đến kỳ", muc_tien: "Mức tiền", ty_le: "Tỷ lệ (%)", khoan_ap_dung: "Khoản áp dụng",
    don_gia: "Đơn giá", lan_tinh: "Lần tính", dang_mo: "Đang mở", bang_chua_hoan_tat: "Số bảng chưa hoàn tất",
    ngay_hach_toan: "Ngày hạch toán", luc_hach_toan: "Lúc hạch toán", chenh_lech_thu: "Chênh lệch số thu",
    giam_chua_thu: "Giảm phần chưa thu", da_hoan_chenh_lech: "Đã hoàn chênh lệch",
    bat_buoc: "Số báo cáo bắt buộc", da_duyet: "Số báo cáo đã duyệt", ma_dong: "Mã dòng", ten_dong: "Tên dòng", don_vi: "Đơn vị",
    dong: "ID dòng nguồn", kho: "Kho dữ liệu", bang: "ID bảng thu", khoan: "ID khoản thu", khoanApDung: "ID khoản được giảm",
    phieu: "ID biên lai", chungTu: "ID chứng từ", cauHinh: "ID phiên cấu hình", chiTiet: "ID chi tiết suất", thucDon: "ID thực đơn",
    taiKhoan: "ID tài khoản", nhanSu: "ID nhân sự", giaoVien: "ID giáo viên", phuongAn: "ID phương án", thayCho: "ID dòng được thay",
    nguoi: "ID người liên hệ", nguoiNhan: "ID người nhận", giamHo: "ID giám hộ", uyQuyen: "ID giấy ủy quyền",
    yeuCau: "ID yêu cầu nhận hộ", id_lop: "ID lớp",
    luc_khoa_ky: "Mốc khóa kỳ", ngay_chua_chot: "Số ngày chưa chốt", cho_xac_minh: "Lượt chờ xác minh",
    de_nghi_cho: "Đề nghị chờ duyệt", han_duyet: "Cần duyệt trước ngày",
  };
  const label = (key) => names[key] || officeLabels[key] || key.replaceAll("_", " ");
  // Giữ đồng bộ với search_text trong export_view.py.
  function searchText(value) {
    return value.toLocaleLowerCase("vi").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replaceAll("đ", "d")
      .replace(/\b(\d{2})\/(\d{2})\/(\d{4})\b/g, "$3-$2-$1")
      .replace(/\b\d{1,3}(?:\.\d{3})+\b/g, amount => amount.replaceAll(".", ""));
  }

  function format(value) {
    if (Array.isArray(value)) return value.join(", ");
    if (typeof value === "number") return new Intl.NumberFormat("vi-VN").format(value);
    if (typeof value === "string") {
      if (/^\d{4}-\d\d$/.test(value)) return DemoNav.fromISO(value, "month");
      if (/^\d{4}-\d\d-\d\d(?:[ T]\d\d:\d\d(?::\d\d)?(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)?)?$/.test(value)) {
        return DemoNav.fromISO(value.slice(0, 10)) + (value.length > 10 ? " " + value.slice(11, 16) : "");
      }
    }
    return value ?? "";
  }

  const localKinds = ["date", "month", "time"];
  const localHint = { date:"dd/mm/yyyy", month:"mm/yyyy", time:"HH:mm" };
  const hourPattern = /^(?:[01]\d|2[0-3]):[0-5]\d$/;
  function localInput(kind, value = "", attrs = "", limits = {}) {
    const localized = kind === "time" ? String(value).slice(0, 5) : DemoNav.fromISO(value, kind);
    return '<input type="text" autocomplete="off"' +
      ' placeholder="' + localHint[kind] + '" title="' + localHint[kind] + '" data-local-kind="' + kind +
      '" value="' + esc(localized) + '"' + attrs +
      (limits.min ? ' data-min="' + esc(limits.min) + '"' : "") +
      (limits.max ? ' data-max="' + esc(limits.max) + '"' : "") + '>';
  }

  function localValue(input) {
    const kind = input.dataset.localKind;
    const raw = input.value.trim();
    if (!kind || !raw) return raw;
    const value = kind === "time" ? (hourPattern.test(raw) ? raw : "") : DemoNav.toISO(raw, kind);
    const error = !value ? "Nhập theo dạng " + localHint[kind] + (kind === "date" ? " và dùng ngày có thật." : ".") :
      input.dataset.min && value < input.dataset.min ? "Giá trị sớm nhất là " + format(input.dataset.min) + "." :
      input.dataset.max && value > input.dataset.max ? "Giá trị muộn nhất là " + format(input.dataset.max) + "." : "";
    if (error) throw Object.assign(new Error(error), {input});
    return value;
  }

  function formValues(form) {
    const values = Object.fromEntries(new FormData(form));
    for (const input of form.querySelectorAll("input[data-local-kind][name]:enabled")) values[input.name] = localValue(input);
    return values;
  }
  const initial = { "01":"bgh", "02":"bgh", "03":"bgh", "04":"vp", "05":"vp", "06":"vp", "07":"vp",
    "08":"gv", "09":"gv", "10":"gv", "11":"gv", "12":"kt", "13":"kt", "14":"bgh" };
  const defaults = { directory:"classes", week:"menu", day:"attendance", mine:"mine",
    don:"checkin", tra:"checkout", nghi:"absences", ...(screen === "08" ? {history:"roster"} : {}) };
  const startingPanel = { "03":"config", "08":"checkin", "09":"attendance", "11":"batches", "13":"debts" };
  const selectionKey = "kindergarten-api-role";
  const sessionKey = "kindergarten-session";
  let token = sessionStorage.getItem(sessionKey);
  const requestedPanel = defaults[q.get("tab")] || q.get("tab");
  let workday, lastSave;
  let waitingOnly = q.get("waiting") === "1" && screen === "08" && q.get("tab") === "checkin";
  let outstanding = q.get("outstanding") === "1" && screen === "13";
  let demo, data, panelKey = requestedPanel || startingPanel[screen], role;
  let currentRecord = q.get("record");
  let facet = "", facetValue = "";
  let statusFilter = q.get("state"), selectedPeriod = q.get("period") || "";
  let reportPeriodFilter = q.get("month") || "", reportDeptFilter = "", reportFormFilter = "";
  const teacherMeals = () => screen === "11" && role.startsWith("gv");
  const teacherMealPanels = ["batches", "adjust"];
  const officeLayouts = {
    "02": {tabs:{classes:"Lớp học & Chỉ tiêu", class_references:"Năm học & nhóm tuổi"}, primary:{classes:"class"}},
    "04": {tabs:{intakes:"Đợt tiếp nhận", children:"Hồ sơ trẻ"}, lookup:"Tra cứu hồ sơ",
      primary:{intakes:"intake", children:"intake", contacts:"recipient"}, imports:["intakes","children"]},
    "05": {tabs:{unassigned:"Chờ xếp lớp", roster:"Danh sách & sĩ số", openings:"Mở lớp năm học"},
      lookup:"Tra cứu xếp lớp", primary:{unassigned:"placement", openings:"opening"}, imports:["unassigned"]},
    "06": {tabs:{staff:"Hồ sơ nhân sự", changes:"Biến động nhân sự", staff_follow_up:"Giấy tờ cần xử lý"},
      lookup:"Tra cứu nhân sự", primary:{staff:"staff"}},
    "07": {tabs:{plans:"Phương án phân công", schedule:"Lịch & dạy thay"}, lookup:"Đối chiếu lịch",
      primary:{plans:"plan", schedule:"assignment"}},
    "08": {tabs:{absences:"Báo nghỉ"}, lookup:"Tra cứu giao nhận", primary:{absences:"absence"}},
    "14": {tabs:{mine:"Báo cáo của tôi"}, primary:{mine:"report"}},
  };
  const officeLayout = () => (role === "vp" || (screen === "14" && !principalLayout())) ? officeLayouts[screen] : null;
  const principalLayouts = {
    "01": {tabs:{accounts:"Tài khoản người dùng", subsystems:"Hệ thống con kiêm nhiệm", grants:"Quyền cấp riêng có thời hạn"},
      lookup:"Tra cứu quản trị", primary:{accounts:"account", subsystems:"subsystem_grant", grants:"grant"}},
    "04": {tabs:{decision_queue:"Chờ quyết định", children:"Hồ sơ trẻ", care:"Lưu ý chăm sóc"}, lookup:"Tra cứu hồ sơ"},
    "05": {tabs:{decision_queue:"Chờ quyết định", roster:"Tra cứu lớp"}, lookup:"Đối chiếu xếp lớp"},
    "06": {tabs:{decision_queue:"Biến động chờ xác nhận", staff:"Hồ sơ nhân sự", staff_follow_up:"Giấy tờ cần xử lý"},
      lookup:"Tra cứu nhân sự"},
    "07": {tabs:{decision_queue:"Chờ quyết định"}, lookup:"Đối chiếu lịch"},
    "08": {tabs:{decision_queue:"Chờ quyết định giao nhận"}, lookup:"Tra cứu giao nhận"},
    "09": {tabs:{decision_queue:"Điều chỉnh chờ duyệt"}, lookup:"Tra cứu điểm danh"},
    "10": {tabs:{decision_queue:"Phiên chờ duyệt"}, lookup:"Tra cứu thực đơn"},
    "12": {tabs:{decision_queue:"Bảng thu chờ duyệt", finance_follow_up:"Cần đối chiếu tài chính"}, lookup:"Đối chiếu bảng thu"},
    "14": {tabs:{decision_queue:"Báo cáo chờ duyệt", inbox:"Báo cáo đã nhận", school:"Tổng hợp toàn trường"}},
  };
  const approvalRoles = {nh:"08", hy:"08", cc:"09", td:"10"};
  const principalLayout = () => (["bgh","deputy"].includes(role) || approvalRoles[role] === screen)
    ? principalLayouts[screen] : null;
  const sharedLayouts = {
    "02": {tabs:{classes:"Lớp học & Chỉ tiêu", fees:"Biểu phí", waivers:"Chế độ miễn giảm", catalog:"Danh mục hệ thống"},
      primary:{classes:"class", fees:"catalog", waivers:"waiver", catalog:"catalog"}, imports:["fees","catalog"]},
    "03": {tabs:{config:"Phiên cấu hình", holidays:"Lịch nghỉ & Cấu hình ngày"}, lookup:"Cấu hình ngày đã ghi nhận",
      primary:{config:"config"}, imports:["holidays"]},
    "13": {tabs:{debts:"Công nợ", overdue:"Nợ quá hạn", receipts:"Biên lai", credit:"Số dư cấn trừ", vouchers:"Chứng từ điều chỉnh / Hoàn tiền"},
      primary:{overdue:"debt_reminder", receipts:"receipt", credit:"credit", vouchers:"voucher"}, lookup:"Tra cứu tài chính"},
  };
  const billingLayout = {
    tabs:{bill:"Bảng phải thu", reconcile:"Đối soát", periods:"Kỳ thu"},
    primary:{bill:"bill", periods:"period_add"},
    lookup:"Tra cứu đối soát",
    lookupPanels:["finance_follow_up","debts","basis"],
  };
  const billingWork = () => screen === "12" && role === "kt";
  const workLayout = () => principalLayout() || officeLayout() || sharedLayouts[screen] ||
    (billingWork() ? billingLayout : null);
  let pendingOnly = q.get("pending") === "1";
  let day, time;  // Đồng hồ nghiệp vụ, luôn lấy từ máy chủ.
  let group = ({ A:"1", B:"2" })[q.get("group")] || q.get("group") || "";
  const dmy = (iso) => String(iso || "").split("-").reverse().join("/");
  const offsetDay = (iso, offset) => {
    const date = new Date(iso + "T00:00:00Z");
    date.setUTCDate(date.getUTCDate() + offset);
    return date.toISOString().slice(0, 10);
  };
  const weekStart = iso => offsetDay(iso, -((new Date(iso + "T00:00:00Z").getUTCDay() + 6) % 7));

  function href(target, context = {}, as = role) {
    const params = new URLSearchParams({ role: as, ...context });
    return "../mh-" + target + "/index.html?" + params;
  }

  function sessionHeaders() {
    return token ? { "X-Session-Token": token, "X-Demo-Role": role || "" } : { "X-Demo-Role": role || "" };
  }

  function clearSession() {
    Workday.reset();
    token = null;
    sessionStorage.removeItem(sessionKey);
  }

  // Đăng nhập ở trang gốc; giữ đích của link trực tiếp, trang gốc kiểm tra quyền trước khi quay lại.
  function signedOut(note = "") {
    const target = new URLSearchParams({ next: location.pathname + location.search, ...(note ? { note } : {}) });
    location.replace("../index.html?" + target);
  }

  function openPasswordDialog() {
    const dialog = document.createElement("dialog");
    dialog.className = "modal session-dialog";
    dialog.setAttribute("aria-labelledby", "password-title");
    dialog.innerHTML = `<form class="session-form" novalidate>
      <header class="dialog-header"><h2 id="password-title">Đổi mật khẩu</h2></header>
      <div class="dialog-body session-fields">
        <input type="hidden" name="username" autocomplete="username" value="${esc(demo.username)}">
        <label>Mật khẩu hiện tại <input name="mat_khau_hien_tai" type="password" autocomplete="current-password" required></label>
        <label>Mật khẩu mới <input name="mat_khau_moi" type="password" autocomplete="new-password" required></label>
        <label>Nhập lại mật khẩu mới <input name="nhap_lai" type="password" autocomplete="new-password" required></label>
        <p class="session-message" role="status" aria-live="polite"></p>
      </div>
      <footer class="dialog-actions"><button type="button" data-cancel>Hủy</button>
        <button class="primary" type="submit">Đổi mật khẩu</button></footer></form>`;
    document.body.append(dialog);
    const form = dialog.querySelector("form");
    const status = form.querySelector(".session-message");
    const say = (text, error = false) => { status.textContent = text; status.classList.toggle("session-error", error); };
    dialog.addEventListener("close", () => dialog.remove());
    form.querySelector("[data-cancel]").onclick = () => dialog.close();
    form.onsubmit = async (event) => {
      event.preventDefault();
      const values = Object.fromEntries(new FormData(form));
      const empty = [...form.querySelectorAll("input[required]")].find(input => !input.value);
      if (empty) { say("Nhập " + empty.closest("label").firstChild.textContent.trim().toLowerCase() + ".", true); return empty.focus(); }
      if (values.mat_khau_moi !== values.nhap_lai) return say("Hai lần nhập mật khẩu mới chưa khớp.", true);
      form.querySelectorAll("button,input").forEach(control => { control.disabled = true; });
      try {
        token = (await api("/api/password", { mat_khau_hien_tai: values.mat_khau_hien_tai,
          mat_khau_moi: values.mat_khau_moi })).token;
        sessionStorage.setItem(sessionKey, token);
        say("Đã đổi mật khẩu. Các phiên khác của tài khoản đã đóng.");
        setTimeout(() => dialog.close(), 1200);
      } catch (error) {
        form.querySelectorAll("button,input").forEach(control => { control.disabled = false; });
        say(error.message, true);
      }
    };
    dialog.showModal();
  }

  async function api(url, body) {
    return DemoNav.requestJSON(url, { headers: { ...sessionHeaders(), "Content-Type": "application/json" },
      ...(body ? { method:"POST", body:JSON.stringify(body) } : {}) });
  }

  const context = new URLSearchParams(group ? {group} : {});
  if (screen === "04" && q.get("status")) context.set("status", q.get("status"));
  const url = "/api/screens/" + screen;
  const screenUrl = () => url + "?" + context;

  async function runAction(key, body) {
    if (!can(key)) throw new Error("Vai trò không có quyền thực hiện.");
    const result = await api(url + "/actions/" + key + "?" + context, body);
    lastSave = {key, result, panel:panelKey};
    return result;
  }

  const home = () => "../index.html?" + new URLSearchParams({hub:"1",role});

  function shell() {
    const topbar = document.querySelector(".topbar");
    topbar.hidden = true;
    topbar.className = "app-menu-bar";
    topbar.innerHTML = '<button type="button" id="menu-open" aria-label="Mở điều hướng"><span class="app-menu-icon" aria-hidden="true"></span></button><strong>Quản lý mầm non</strong>';
    DemoNav.mountAppSidebar({
      html: DemoNav.renderRoleSidebar(demo, role, href, home(), screen),
      desktop: $("sidebar"),
      drawer: document.querySelector("dialog.menu-drawer"),
      trigger: $("menu-open"),
      demo, role, home: home(), password: openPasswordDialog,
      session: async button => {
        if (!token) return signedOut();
        button.disabled = true;
        try {
          await api("/api/logout", {});
          clearSession();
          location.reload();
        } catch (error) {
          message(error.message, true);
          button.disabled = false;
        }
      },
    });

    // Tên ở thanh bên giữ theo BFD. Tiêu đề trong trang nói rõ việc cần làm.
    const taskTitles = {
      "01":"Tài khoản và phân quyền", "02":"Danh mục dùng chung", "03":"Cài đặt ngày học",
      "04":role.startsWith("gv") ? "Trẻ trong lớp" : "Hồ sơ trẻ", "05":"Xếp lớp",
      "06":"Hồ sơ nhân sự", "07":role.startsWith("gv") ? "Lịch dạy và nghỉ phép" : "Phân công giáo viên",
      "08":role === "vp" ? "Tiếp nhận báo nghỉ" : "Đón và trả trẻ",
      "09":"Điểm danh", "10":"Thực đơn tuần", "11":"Suất ăn trong ngày",
      "12":"Bảng thu học phí", "13":"Thu học phí và công nợ", "14":"Báo cáo",
    };
    const title = ({nh:"Duyệt yêu cầu nhận trẻ hộ", hy:"Duyệt hủy lượt trả trẻ",
      cc:"Duyệt điều chỉnh điểm danh", td:"Duyệt thực đơn"})[role] || taskTitles[screen];
    document.body.dataset.screen = screen;
    document.title = title;
    const roleDescription = {
      nh:"Đối chiếu thông tin người nhận hộ trước khi duyệt yêu cầu.",
      hy:"Kiểm tra lý do và lượt trả gốc trước khi duyệt hủy.",
      cc:"So sánh kết quả đã chốt với đề nghị điều chỉnh và chứng cứ.",
      td:"Đối chiếu từng bữa và thay đổi giữa các phiên trước khi duyệt.",
    };
    const descriptions = {
      "01":"Quản lý trạng thái tài khoản, hệ thống con và quyền theo lớp, ca, thời hạn.",
      "02":"Theo dõi danh mục, biểu phí, miễn giảm và chỉ tiêu đang áp dụng.",
      "03":"Xem các mốc vận hành hiện hành và thiết lập phiên tiếp theo.",
      "04":role.startsWith("gv") ? "Xem thông tin của trẻ và những lưu ý khi chăm sóc." : "Kiểm tra giấy tờ và người giám hộ trước khi hoàn tất hồ sơ.",
      "05":"Đối chiếu sĩ số theo ngày, lập xếp lớp và chuẩn bị chuyển tiếp năm học.",
      "06":"Theo dõi hồ sơ, văn bằng, giấy tờ và biến động nhân sự.",
      "07":role.startsWith("gv") ? "Kiểm tra lớp và giờ dạy trước khi đăng ký nghỉ." : "Kiểm tra lớp còn thiếu giáo viên trước khi phân công.",
      "08":role === "vp" ? "Ghi lại thời gian nghỉ và thông tin người báo." : "Chọn trẻ đã đến để ghi đón. Khi trả trẻ, kiểm tra người nhận.",
      "09":"Đối chiếu báo nghỉ để kết luận trẻ vắng, chốt ngày hoặc đề nghị điều chỉnh.",
      "10":"Xem thực đơn theo ngày và bữa, theo dõi thay đổi và lưu ý ăn uống.",
      "11":role === "bep" ? "Kiểm tra số suất từng lớp đã chốt trước khi ghi số suất giao." : "Chốt số suất theo bữa và xác nhận số suất lớp đã nhận.",
      "12":"Lập bảng theo kỳ, đối soát tiền ăn, trình duyệt và phát hành.",
      "13":"Chọn kỳ thu và tìm tên trẻ để xem số tiền còn phải nộp.",
      "14":principalLayout() ? "Đối chiếu số liệu từng bộ phận trước khi duyệt báo cáo." : "Kiểm tra số liệu theo kỳ trước khi gửi báo cáo.",
    };
    const clockText = dmy(day) + " · " + time;
    $("main").innerHTML = `
      <nav class="wd-tools" id="wd-tools" aria-label="Tiện ích"></nav>
      <div class="heading"><div><h1>${esc(title)}</h1>
        <p class="muted">${esc(roleDescription[role] || descriptions[screen])}</p></div><div id="api-links"></div></div>
      <form id="api-context-filters" class="context panel context-fields" aria-label="Bộ lọc nghiệp vụ" hidden>
        <label id="api-group-label" hidden>Lớp <select name="group" id="api-group" disabled><option value="">Tất cả lớp được phép</option></select></label>
        <label id="api-period-label" hidden>Kỳ thu <select id="api-period" name="period" disabled></select></label>
        <label id="api-status-label" hidden>Trạng thái <select id="api-status" name="status" disabled>
          <option value="">Tất cả trạng thái</option><option>Đang học</option><option>Chưa xếp lớp</option>
          <option>Chờ duyệt</option><option>Nháp</option><option>Từ chối</option><option>Nghỉ dài ngày</option>
          <option>Bảo lưu</option><option>Thôi học</option><option>Nghỉ học</option>
        </select></label>
      </form>
      <div id="day-rail" class="day-rail" hidden></div>
      <section id="api-overview" class="screen-overview" aria-label="Tình hình hiện tại" hidden></section>
      <p id="api-scope" class="notice info" role="status" hidden></p>
      <div id="api-notices" aria-live="polite" hidden></div>
      <p id="api-message" tabindex="-1" role="status" hidden></p>
      <section class="panel weekly-menu" id="api-week-menu" aria-labelledby="api-week-title" hidden></section>
      <section class="panel records" id="api-records" aria-label="Dữ liệu nghiệp vụ" hidden>
        <div id="api-main-tabs" class="tabs" aria-label="Chế độ giao nhận" hidden></div>
        <div id="api-tabs" class="tabs demo-tabs" aria-label="Chế độ xem"></div>
        <p class="office-queue-filter" id="api-queue-filter" hidden><span>Đang xem việc chờ xử lý</span>
          <button type="button" class="text-button">Xem tất cả</button></p>
        <div id="api-guide" class="work-guide" hidden></div>
        <div class="table-heading"><div class="table-heading-title"><h2 id="api-title" tabindex="-1"></h2><span role="status" id="api-count" class="muted"></span></div>
          <div class="table-heading-actions"><span id="api-imports"></span>
          <div class="export-actions" id="api-export-actions" hidden>
            <button type="button" class="text-button" data-export="xlsx">Xuất Excel</button>
            <button type="button" class="text-button" data-export="csv">Xuất CSV</button>
            <button type="button" class="text-button" id="api-print-list" hidden>In hoặc lưu PDF</button>
          </div>
          <button type="button" class="primary" id="api-single-action" hidden></button>
          <button type="button" class="primary" id="api-meal-count" hidden>Chốt số suất ăn</button>
          <button type="button" class="primary office-primary" id="api-office-primary" hidden></button></div></div>
        <div class="filters"><label class="search">Tìm trong danh sách <input id="api-search" type="search" placeholder="Tìm cả khi gõ không dấu"></label>
          <label id="api-state-label" hidden>Trạng thái <select id="api-state"></select></label>
          <label id="api-profile-flag-label" hidden>Cảnh báo <select id="api-profile-flag">
            <option value="">Tất cả hồ sơ</option><option value="papers">Thiếu giấy tờ</option>
            <option value="allergy">Có lưu ý dị ứng</option>
          </select></label>
          <span id="api-facets"></span>
          <button type="button" class="text-button" id="api-clear-filters" hidden>Xóa bộ lọc</button>
          <label id="api-actions-label" hidden>Việc cần làm <select id="api-actions"></select></label></div>
        <div id="api-selection" class="selection" hidden></div>
        <div class="table-scroll" tabindex="0" role="region" aria-label="Bảng dữ liệu">
          <table><thead id="api-head"></thead><tbody id="api-rows"></tbody></table>
        </div>
      </section>
      <dialog id="api-drawer" class="drawer" aria-labelledby="api-drawer-title">
        <header class="dialog-header"><h2 id="api-drawer-title"></h2><button type="button" id="api-close" class="close" aria-label="Đóng">×</button></header>
        <form id="api-form" class="demo-form"><div class="dialog-body" id="api-fields"></div>
          <p id="api-error" class="notice" role="alert" tabindex="-1" hidden></p>
          <footer class="dialog-actions"><button type="submit" class="primary" id="api-save">Lưu thay đổi</button>
            <button type="submit" id="api-save-alt" hidden></button></footer>
        </form>
      </dialog>`;
    // Ghim ở cấp body để nút không nằm trong luồng màn hình, kể cả khi CSS dùng chung chưa tải.
    document.body.insertAdjacentHTML("beforeend", `
      <button id="api-clock-toggle" class="api-clock-toggle" type="button" popovertarget="api-context" aria-haspopup="dialog"
        aria-label="Xem ngày giờ nghiệp vụ, hiện tại ${esc(clockText)}" title="Ngày giờ nghiệp vụ · ${esc(clockText)}"
        style="position: fixed; right: 20px; top: var(--clock-top, auto); bottom: var(--clock-bottom, 20px); z-index: 999; display: grid; place-items: center;
          width: 44px; height: 44px; box-sizing: border-box; border: 0; border-radius: 9999px; padding: 0;
          background: var(--primary, #0f766e); color: var(--panel, #fff)">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
          stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false">
          <circle cx="12" cy="12" r="9"></circle><path d="M12 7v5h4"></path>
        </svg>
      </button>
      <div id="api-context" class="panel api-clock-popover" popover="auto" role="dialog"
        aria-labelledby="api-clock-title"
        style="position: fixed; inset: var(--clock-popover-top, auto) 20px var(--clock-popover-bottom, 72px) auto; margin: 0">
        <h2 id="api-clock-title">Ngày giờ nghiệp vụ</h2>
        <p class="api-clock-current"><span>Đang áp dụng</span><strong>${esc(clockText)}</strong></p>
        <p class="muted">Ngày giờ do máy chủ quản lý.</p>
      </div>`);
    if (demo.production) {
      $("api-clock-toggle").remove();
      $("api-context").setAttribute("inert", "");
    }
    const drawer = $("api-drawer");
    const markEdited = () => {
      if (!$("api-save").hidden) drawer.dataset.dirty = "1";
    };
    drawer.addEventListener("input", markEdited);
    drawer.addEventListener("change", markEdited);
    const unsaved = () => drawer.open && drawer.dataset.dirty === "1";
    const mayClose = () => ($("api-save").hidden || !$("api-save").disabled) && (!unsaved() ||
      window.confirm("Bỏ những thay đổi chưa lưu? Chọn Hủy để tiếp tục nhập."));
    $("api-close").onclick = () => { if (mayClose()) drawer.close(); };
    drawer.oncancel = event => { if (!mayClose()) event.preventDefault(); };
    window.addEventListener("beforeunload", event => {
      if (unsaved() || picked.size) {
        event.preventDefault();
        event.returnValue = true;
      }
    });
    $("api-status").value = q.get("status") || "";
    const contextFilters = $("api-context-filters");
    const applyFilters = () => {
      const filters = Object.fromEntries(new FormData(contextFilters));
      location.href = href(screen, { ...filters, tab:panelKey || "", ...(pendingOnly ? {pending:"1"} : {}) });
    };
    contextFilters.onsubmit = event => event.preventDefault();
    $("api-group").onchange = $("api-status").onchange = applyFilters;
    bindFormErrors($("api-form"), $("api-error"));
    if (screen === "08" && q.has("child")) $("api-search").value = q.get("child");
    if (screen === "04" && q.get("flag") === "papers") $("api-profile-flag").value = "papers";
    $("api-search").oninput = drawTable;
    $("api-state").onchange = event => { statusFilter = event.target.value; justSaved.clear(); drawTable(); };
    $("api-clear-filters").onclick = clearFilters;
    $("api-profile-flag").onchange = drawTable;
    $("api-period").onchange = event => {
      selectedPeriod = event.target.value;
      const link = $("api-links").querySelector("[data-payment-link]");
      if (link) link.href = href("13", {tab:"receipts", period:selectedPeriod});
      drawOverview();
      drawTable();
    };
    $("api-actions").onchange = (event) => {
      const action = data.actions.find(a => a.key === event.target.value);
      if (action) openAction(action);
      event.target.value = "";
    };
  }

  // Xuất đúng bảng đang xem, theo phạm vi của vai trò hiện tại (máy chủ lọc và che số giấy tờ).
  async function download(format, receipt, reportDetail) {
    const params = new URLSearchParams({ ...Object.fromEntries(context), panel: reportDetail?.panel || panelKey, format });
    if (receipt != null) params.set("receipt", receipt);
    else if (!reportDetail) {
      params.set("view", screen === "02" && panelKey === "catalog" ? "catalog" : "table");
      params.set("q", $("api-search").value.trim());
      if (statusFilter) params.set("table_status", statusFilter);
      if (["12", "13"].includes(screen)) params.set("period", selectedPeriod);
      if (screen === "04" && panelKey === "children") params.set("profile_flag", $("api-profile-flag").value);
      if (facet && facetValue) {
        params.set("facet", facet);
        params.set("value", facetValue);
      }
    }
    if (screen === "14") {
      for (const [key, value] of Object.entries({
        report_period:reportDetail ? "" : reportPeriodFilter, report_department:reportDetail ? "" : reportDeptFilter,
        report_form:reportDetail ? "" : reportFormFilter, report_status:reportDetail ? "" : statusFilter,
        report_version:reportDetail?.id,
      })) if (value) params.set(key, value);
    }
    await downloadFile(url + "/export?" + params, "MH-" + screen + "-" + params.get("panel") + "." + format);
  }

  async function downloadFile(address, fallback) {
    await ExcelDownload.fetchFile(address, sessionHeaders(), fallback);
  }

  function drawExport(panel, rows, local = false) {
    const actions = $("api-export-actions");
    const key = panel.exportAs || (panel.key === "fees" ? "catalog" : panel.key);
    actions.hidden = panel.key !== "decision_queue" && !data.export_panels.includes(key);
    const print = $("api-print-list");
    print.hidden = screen !== "14" || panel.key !== "school";
    print.disabled = !rows.length;
    print.onclick = () => printReportSummary(rows);
    for (const button of actions.querySelectorAll("[data-export]")) {
      const format = button.dataset.export;
      button.hidden = local && format === "csv";
      button.dataset.empty = rows.length ? "0" : "1";
      button.disabled = !rows.length || button.dataset.busy === "1";
      button.onclick = async () => {
        if (button.disabled || button.hidden || actions.hidden) return;
        button.dataset.busy = "1";
        button.disabled = true;
        try {
          if (local) {
            const fields = [...new Set(rows.flatMap(Object.keys))].filter(field => !field.startsWith("_"));
            ExcelDownload.save(ExcelDownload.workbook(fields.map(officeLabel),
              rows.map(row => fields.map(field => Array.isArray(row[field]) ? row[field].join(", ") : row[field]))),
              "MH-" + screen + "-" + panel.key + (pendingOnly ? "-cho-duyet" : "") + ".xlsx");
          } else await download(format);
        } catch (error) { message(error.message, true); }
        finally {
          delete button.dataset.busy;
          button.disabled = button.dataset.empty === "1";
        }
      };
    }
  }

  function message(text, error = false) {
    $("api-message").hidden = !text;
    $("api-message").className = error ? "notice error" : "notice";
    $("api-message").textContent = text;
  }

  function loadFailed(error, saved = "") {
    message(saved + error.message + " ", true);
    const retry = document.createElement("button");
    retry.type = "button";
    retry.textContent = "Thử lại";
    retry.onclick = () => location.reload();
    $("api-message").append(retry);
  }

  // Lập được bảng khi kỳ đang xem còn mở. Xem tất cả kỳ thì chọn kỳ ngay trên biểu mẫu.
  const billable = () => panelRows("periods").some(row => row.dang_mo === 1 && ["*", row.ma].includes(selectedPeriod));

  function clearFormError(form, summary) {
    const hint = form.querySelector(".field-error");
    if (hint) {
      const input = form.querySelector('[aria-invalid="true"]');
      input?.removeAttribute("aria-invalid");
      const descriptions = input?.getAttribute("aria-describedby")?.split(" ").filter(id => id !== hint.id) || [];
      if (descriptions.length) input.setAttribute("aria-describedby", descriptions.join(" "));
      else input?.removeAttribute("aria-describedby");
      hint.remove();
    }
    summary.hidden = true;
  }

  // Thông báo kiểm tra của trình duyệt đổi sang tiếng Việt, nêu tên ô và cách sửa.
  function fieldProblem(el) {
    const v = el.validity, name = (el.closest("label")?.firstChild?.textContent || el.getAttribute("aria-label") || "ô này").trim();
    const shown = (value) => el.type === "date" ? dmy(value) : value;
    if (v.valueMissing) return el.tagName === "SELECT" ? "Chưa chọn \"" + name + "\". Chọn một mục trong danh sách." :
      el.type === "checkbox" ? "Cần tích \"" + name + "\" trước khi lưu." : "Chưa nhập \"" + name + "\". Điền ô này rồi bấm lại.";
    if (v.rangeUnderflow) return el.type === "date" ? "\"" + name + "\" không được trước " + shown(el.min) + ". Chọn ngày từ " + shown(el.min) + " trở đi." :
      "\"" + name + "\" nhỏ hơn mức cho phép (tối thiểu " + el.min + "). Nhập giá trị lớn hơn hoặc bằng " + el.min + ".";
    if (v.rangeOverflow) return el.type === "date" ? "\"" + name + "\" không được sau " + shown(el.max) + ". Chọn ngày trước hoặc đúng " + shown(el.max) + "." :
      "\"" + name + "\" lớn hơn mức cho phép (tối đa " + el.max + "). Nhập giá trị nhỏ hơn hoặc bằng " + el.max + ".";
    if (v.typeMismatch || v.badInput || v.patternMismatch) return "\"" + name + "\" chưa đúng định dạng. Kiểm tra lại và nhập theo mẫu của ô.";
    if (v.tooLong) return "\"" + name + "\" quá dài. Rút ngắn tối đa " + el.maxLength + " ký tự.";
    return "";
  }
  function bindFormErrors(form, summary) {
    form.addEventListener("invalid", event => {
      event.preventDefault();
      if (form.dataset.validating) return;
      form.dataset.validating = "true";
      const input = event.target;
      showFormError(form, summary, Object.assign(new Error(fieldProblem(input) || input.validationMessage), {input}));
      setTimeout(() => { delete form.dataset.validating; });  // Sau mọi sự kiện invalid của lần bấm này: giữ ô sai đầu tiên.
    }, true);
    for (const type of ["input", "change"]) form.addEventListener(type, (event) => {
      const field = form.querySelector('[aria-invalid="true"]');
      if (!field || field === event.target) clearFormError(form, summary);
    });
  }

  function showFormError(form, summary, error) {
    clearFormError(form, summary);
    const named = form.elements.namedItem(error.field || "");
    const input = error.input || (error.field === "giay_to" ? form.querySelector(".paper-row [data-key]") : named);
    const label = input?.closest?.("label");
    summary.textContent = error.message;
    summary.hidden = false;
    if (!label || input.disabled || input.type === "hidden" || input.closest("[hidden]")) {
      summary.focus();
      return;
    }
    const hint = document.createElement("span");
    hint.id = summary.id + "-field";
    hint.className = "field-error";
    hint.textContent = error.message;
    input.setAttribute("aria-invalid", "true");
    input.setAttribute("aria-describedby", [input.getAttribute("aria-describedby"), hint.id].filter(Boolean).join(" "));
    label.after(hint);
    for (let part = input.parentElement; part && part !== form; part = part.parentElement) {
      if (part.tagName === "DETAILS") part.open = true;
    }
    input.focus();
  }

  function drawerError(error) {
    showFormError($("api-form"), $("api-error"), error);
  }

  function filePayload(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(new Error("Không đọc được tệp."));
      reader.onload = () => resolve({name:file.name, file:reader.result.split(",")[1]});
      reader.readAsDataURL(file);
    });
  }

  const importHelp = {
    intakes:"Mỗi mã đợt là một hồ sơ, lưu ở trạng thái Nháp. Hồ sơ mới cần mã trẻ, họ tên, ngày sinh, kênh và ngày học dự kiến. " +
      "Giám hộ và giấy tờ có thể để trống rồi bổ sung sau; nếu điền giám hộ thì điền đủ bốn cột. Thêm dòng cùng mã đợt và mã trẻ " +
      "để ghi thêm giấy tờ hoặc giám hộ cho cùng hồ sơ. Xem trước cho biết mục còn thiếu của từng hồ sơ. " +
      "Trẻ trùng họ tên và ngày sinh với trẻ khác thì lập hồ sơ riêng để ghi kết quả đối chiếu. " +
      "Sau khi lưu, mở lại hồ sơ từ danh sách trẻ để bổ sung và trình duyệt.",
    placements:"Điền mã trẻ và mã lớp. Các loại hỗ trợ gồm Xếp mới, Tái nhập, Chuyển lớp và Quay lại. Biến động được lưu ở trạng thái Chờ duyệt.",
    catalog:"Mỗi dòng tạo một mục nháp. Loại báo cáo cần chỉ tiêu, bộ phận, phạm vi, kỳ và hạn gửi.",
    holidays:"Mỗi dòng tạo một lịch nghỉ nháp. Bỏ trống den_ngay cho lịch nghỉ một ngày.",
  };

  function openImport(profile) {
    const base = url + "/imports/" + profile.key + "/";
    const address = (step, extra = {}) => base + step + "?" + new URLSearchParams({
      ...Object.fromEntries(context), ...extra,
    });
    showDrawer(profile.title, '<p>' + esc(importHelp[profile.key]) +
      '</p><p>Nhập ngày theo YYYY-MM-DD. Trong Excel, đặt cột điện thoại và định danh ở dạng văn bản.</p>' +
      '<p><button type="button" data-template="csv">Tải mẫu CSV</button> ' +
      '<button type="button" data-template="xlsx">Tải mẫu Excel</button></p>' +
      '<label>Tệp nhập <input id="api-import-file" type="file" accept=".csv,.xlsx" required></label>' +
      '<div id="api-preview" aria-live="polite"></div>', true);
    const file = $("api-import-file");
    const save = $("api-save");
    let checked;
    save.textContent = "Xem trước";
    file.onchange = () => {
      checked = null;
      $("api-preview").replaceChildren();
      $("api-error").hidden = true;
      save.textContent = "Xem trước";
    };
    $("api-fields").querySelectorAll("[data-template]").forEach(button => button.onclick = async () => {
      try {
        const format = button.dataset.template;
        await downloadFile(address("template", {format}), "mau." + format);
      } catch (error) {
        drawerError(error);
      }
    });
    $("api-form").onsubmit = async event => {
      event.preventDefault();
      save.disabled = true;
      file.disabled = true;
      $("api-error").hidden = true;
      try {
        const selected = file.files[0];
        if (!selected || selected.size > 1048576) throw new Error("Chọn tệp có dung lượng tối đa 1 MiB.");
        const payload = await filePayload(selected);
        const result = await api(address(checked ? "commit" : "preview"), {...payload, preview:checked});
        if (result.saved) {
          $("api-drawer").close();
          await finish("Đã nhập " + result.saved + " dòng từ tệp.");
          return;
        }
        checked = result.preview;
        showPreview(result);
        save.textContent = checked ? "Xác nhận lưu cả lô" : "Xem trước";
      } catch (error) {
        checked = null;
        save.textContent = "Xem trước";
        drawerError(error);
      } finally {
        save.disabled = false;
        file.disabled = false;
      }
    };
  }

  function showPreview(result) {
    const table = (rows, columns, title) => rows.length ?
      '<h3>' + esc(title) + '</h3><div class="table-scroll" tabindex="0" role="region" aria-label="' + esc(title) +
      '"><table><thead><tr>' + columns.map(key => '<th scope="col">' +
        esc(({row:"Dòng", column:"Tên cột", reason:"Lý do"})[key] || label(key)) + "</th>").join("") +
      '</tr></thead><tbody>' + rows.map(row => '<tr>' + columns.map(key => "<td>" +
        esc(row[key]) + "</td>").join("") + '</tr>').join("") + "</tbody></table></div>" : "";
    $("api-preview").innerHTML = '<p>' + result.rows.length + " / " + result.total + ' dòng hợp lệ.</p>' +
      table(result.errors, ["row","column","reason"], "Lỗi cần sửa") +
      table(result.rows, [...new Set(result.rows.flatMap(Object.keys))], "Dữ liệu xem trước");
  }

  function openPlacementBatch() {
    const children = [...new Map(panelRows("unassigned").map(row => [row.ma_tre,row])).values()];
    const classes = panelRows("rollup").filter(row => row.chi_tieu > row.si_so);
    showDrawer("Xếp lớp hàng loạt", (!children.length || !classes.length) ?
      '<p class="muted">Cần có trẻ chờ xếp và lớp còn chỉ tiêu trong ngày đang xem.</p>' :
      '<label>Lớp đích <select name="ma_lop" required><option value="">Chọn lớp</option>' + classes.map(row =>
        '<option value="' + esc(row.ma) + '">' + esc(row.ma + " · Còn " + (row.chi_tieu - row.si_so) + " chỗ") + '</option>'
      ).join("") + '</select></label>' +
      '<label>Ngày hiệu lực ' + localInput("date",day,' name="tu_ngay" required') + '</label>' +
      '<label>Lý do <input name="ly_do" required value="Xếp lớp từ danh sách chờ"></label>' +
      '<fieldset class="placement-pick"><legend>Chọn trẻ chờ xếp</legend>' + children.map(row =>
        '<label class="check"><input type="checkbox" name="ma_tre" value="' + esc(row.ma_tre) + '"> ' +
        esc(row.ho_ten + " · " + row.ma_tre) + '</label>').join("") +
      '</fieldset><div id="api-preview" aria-live="polite"></div>', Boolean(children.length && classes.length));
    if (!children.length || !classes.length) return;
    const form = $("api-form");
    const save = $("api-save");
    const address = step => url + "/imports/placements/" + step + "?" + context;
    const cell = value => '"' + String(value).replaceAll('"','""') + '"';
    let preview = null;
    const reset = () => {
      preview = null;
      $("api-preview").replaceChildren();
      save.textContent = "Xem trước";
    };
    reset();
    $("api-fields").onchange = reset;
    $("api-drawer").addEventListener("close", () => { $("api-fields").onchange = null; }, {once:true});
    form.onsubmit = async event => {
      event.preventDefault();
      save.disabled = true;
      try {
        const values = formValues(form);
        const children = new FormData(form).getAll("ma_tre");
        if (!children.length) throw Object.assign(new Error("Chọn ít nhất một trẻ để xếp lớp."),
          {input:form.querySelector('[name="ma_tre"]')});
        const csv = ["ma_tre,ma_lop,loai,tu_ngay,den_ngay,ly_do", ...children.map(child =>
          [child,values.ma_lop,"Xếp mới",values.tu_ngay,"",values.ly_do].map(cell).join(","))].join("\r\n");
        const payload = await filePayload(new File([csv],"xep-lop.csv",{type:"text/csv"}));
        const result = await api(address(preview ? "commit" : "preview"), {...payload,preview});
        if (result.saved) {
          $("api-drawer").close();
          return await finish("Đã trình xếp lớp cho " + result.saved + " trẻ.");
        }
        preview = result.preview;
        showPreview(result);
        save.textContent = preview ? "Xác nhận trình xếp lớp" : "Xem trước";
      } catch (error) {
        reset();
        drawerError(error);
      } finally {
        save.disabled = false;
      }
    };
  }

  // Bản in mở ở cửa sổ riêng; hộp thoại in của trình duyệt có lựa chọn lưu thành PDF. Bị chặn cửa sổ thì in từ khung ẩn.
  function printPage(title, html, landscape = false) {
    const page = window.open("", "_blank", "popup,width=" + (landscape ? 1100 : 800) + ",height=650");
    if (page) return writePage(page, title, html, landscape);
    const frame = document.createElement("iframe");
    frame.title = "Bản in";
    frame.style.cssText = "position:fixed;width:1px;height:1px;left:-10000px;border:0";
    document.body.append(frame);
    writePage(frame.contentWindow, title, html, landscape);
    frame.contentWindow.addEventListener("afterprint", () => frame.remove(), { once: true });
  }

  function writePage(page, title, html, landscape) {
    if (page.opener) page.opener = null;
    page.document.write('<!doctype html><html lang="vi"><meta charset="utf-8"><title>' + esc(title) +
      '</title><style>@page{size:A4' + (landscape ? " landscape" : "") + ';margin:15mm}body{font:' + (landscape ? 13 : 16) +
      'px system-ui;margin:3rem;color:#171717}@media print{body{margin:0}}dl{display:grid;' +
      'grid-template-columns:12rem auto;gap:.7rem}dt{font-weight:600}dd{margin:0;white-space:pre-line}' +
      'table{width:100%;border-collapse:collapse;margin:1rem 0}th,td{border:1px solid #767676;padding:.4rem;text-align:left;' +
      'vertical-align:top}thead{display:table-header-group}tr{break-inside:avoid}td.number{text-align:right;white-space:nowrap}' +
      '.sign{display:flex;justify-content:space-between;margin-top:2rem;break-inside:avoid}.sign p{min-width:14rem;text-align:center}' +
      '</style><main>' + html + '</main></html>');
    page.document.close();
    page.focus();
    window.requestAnimationFrame(() => page.print());
  }

  const printFacts = items => "<dl>" + items.map(([name, value]) => "<dt>" + esc(name) + "</dt><dd>" + esc(value) +
    "</dd>").join("") + "</dl>";
  const printTable = (headings, rows) => "<table><thead><tr>" + headings.map(text => '<th scope="col">' + esc(text) + "</th>").join("") +
    "</tr></thead><tbody>" + rows.map(row => "<tr>" + row.map(cell => typeof cell === "object" ?
      '<td class="number">' + esc(cell.number) + "</td>" : "<td>" + esc(cell) + "</td>").join("") + "</tr>").join("") + "</tbody></table>";
  const printSign = who => '<div class="sign"><p>In lúc ' + esc(format(day + " " + time)) + "</p><p>" + esc(who) +
    "<br>(Ký, ghi rõ họ tên)</p></div>";

  function printReceipt(row) {
    const fields = ["ma","ho_ten","ngay_thu","phuong_thuc","so_tien","so_thu","da_phan_bo","du_con_lai","nguoi_thu","trang_thai"];
    printPage("Biên lai " + row.so_bien_lai, "<h1>Biên lai thu tiền</h1><p>Số biên lai " + esc(row.so_bien_lai) + "</p>" +
      printFacts(fields.map(key => [label(key), format(row[key])])));
  }

  // Số liệu báo cáo in ra giống số trên màn hình, thêm đơn vị vì bản in không có chú thích cột.
  const reportUnits = { SS:"trẻ", CC:"lượt có mặt", THU:"đồng", SUAT:"suất", CONGNO:"đồng" };
  // Bộ phận chỉ lập chỉ tiêu của mình (QT-BC-02); máy chủ kiểm lại khi lưu.
  const reportKinds = () => ({vp:["SS"], kt:["THU","CONGNO"], bep:["SUAT"]})[role] || ["CC"];
  const reportNumber = row => row.gia_tri == null ? "—" : format(row.gia_tri) + (reportUnits[row.loai] ? " " + reportUnits[row.loai] : "");
  const reportScope = row => row.pham_vi === "Toàn trường" ? row.pham_vi : "Lớp " + row.pham_vi;

  function printReportSummary(rows) {
    const filters = [reportPeriodFilter && "Kỳ " + format(reportPeriodFilter), reportDeptFilter && "Bộ phận " + reportDeptFilter,
      reportFormFilter && "Hình thức " + reportFormFilter, statusFilter && "Trạng thái " + statusFilter,
      $("api-search").value.trim() && "Tìm “" + $("api-search").value.trim() + "”"].filter(Boolean);
    const progress = panelRows("report_periods").filter(item => rows.some(row => row.ky === item.ky));
    printPage("Báo cáo tổng hợp toàn trường", "<h1>Báo cáo tổng hợp toàn trường</h1><p>Chỉ gồm phiên báo cáo đã duyệt mới nhất. " +
      esc(filters.length ? "Đang lọc theo: " + filters.join(", ") + "." : "Gồm mọi kỳ báo cáo.") + "</p>" +
      printTable(["Báo cáo","Kỳ","Bộ phận","Phạm vi","Giá trị lúc gửi","Phiên","Trạng thái","Người lập","Lúc duyệt"],
        rows.map(row => [row.ten_bao_cao + " (" + row.ma + ")", format(row.ky), row.bo_phan, reportScope(row),
          {number:reportNumber(row)}, format(row.so_phien), displayStatus("school", row), row.nguoi_lap, format(row.luc_duyet)])) +
      (progress.length ? "<h2>Tình trạng kỳ báo cáo</h2>" + printTable(["Kỳ","Đã duyệt trên số bắt buộc","Tình trạng"],
        progress.map(item => [format(item.ky), format(item.da_duyet) + "/" + format(item.bat_buoc), item.trang_thai])) : "") +
      printSign("Hiệu trưởng"), true);
  }

  function printReportVersion(row) {
    const notes = panelRows("report_notes").filter(item => item.phien === row.id);
    const reviews = panelRows("reviews").filter(item => item.phien === row.id);
    const files = panelRows("report_files").filter(item => item.phien === row.id);
    const parts = panelRows("snapshots").filter(item => item.phien === row.id && item.chi_tieu !== row.loai);
    const optional = ["ma_su_viec","su_viec","han_rieng","ghi_chu","ghi_chu_nhap"].filter(key => row[key] != null && row[key] !== "");
    printPage("Báo cáo " + row.ma + " phiên " + row.so_phien, "<h1>" + esc(row.ten_bao_cao) + "</h1><p>Mã hồ sơ " + esc(row.ma) + "</p>" +
      printFacts([["Kỳ báo cáo", format(row.ky)], ["Bộ phận", row.bo_phan], ["Phạm vi", reportScope(row)],
        ["Hình thức", row.hinh_thuc], ["Phiên", format(row.so_phien)], ["Trạng thái", displayStatus("school", row)],
        ["Giá trị lúc gửi", reportNumber(row)], ["Người lập", row.nguoi_lap], ["Lúc gửi", format(row.luc_gui) || "Chưa gửi"],
        ["Lúc duyệt", format(row.luc_duyet) || "Chưa duyệt"], ["Trễ hạn", officeValue("tre_han", row.tre_han) || "—"],
        ...optional.map(key => [officeLabel(key), format(row[key])])]) +
      (parts.length ? "<h2>Số liệu thành phần lúc gửi</h2>" + printTable(["Chỉ tiêu","Số liệu"],
        parts.map(item => [item.chi_tieu, {number:reportNumber({loai:row.loai, gia_tri:item.gia_tri})}])) : "") +
      (notes.length ? "<h2>Ghi chú theo dòng số liệu</h2>" + printTable(["Dòng số liệu","Số liệu","Ghi chú"],
        notes.map(item => [item.ten_dong, lineCaption(item), item.ghi_chu])) : "") +
      (files.length ? "<h2>Tệp đính kèm</h2>" + printTable(["Tên tệp","Dung lượng"], files.map(item => [item.ten, fileSize(item.kich_thuoc)])) : "") +
      (reviews.length ? "<h2>Quyết định và phản hồi</h2>" + printTable(["Quyết định","Người quyết định","Thời điểm","Phản hồi"],
        reviews.map(item => [item.quyet_dinh, item.nguoi_duyet, format(item.luc_ghi), item.noi_dung || "—"])) : "") +
      printSign("Người lập báo cáo"));
  }

  // Sau khi ghi xong: tải lại danh sách rồi báo kết quả. Tải lại lỗi thì vẫn nói việc đã ghi, tránh làm lại lần nữa.
  async function finish(text, warning = false) {
    const saved = lastSave;
    lastSave = null;
    const sections = ["api-overview", "api-records", "api-week-menu", "api-notices", "api-context-filters"].map($);
    for (const section of sections) section.inert = true;
    message(text + " Đang tải lại dữ liệu…", warning);
    try {
      await load();
    } catch (error) {
      loadFailed(error, text + " Không cần ghi lại. ");
      return $("api-message").focus();
    }
    for (const section of sections) section.inert = false;
    message(text, warning);
    afterSave(saved, warning);
    workday.refresh();
  }

  async function load() {
    let outOfScope = "";
    try {
      data = await api(screenUrl());
    } catch (error) {
      // MH-08: lớp đang chọn không còn trong phạm vi ở ngày hoặc giờ mới. Mở các lớp được giao và nói rõ vì sao.
      if (screen !== "08" || error.status !== 403 || !group) throw error;
      outOfScope = "Lớp " + (classCodes()[group] || (/^\D/.test(q.get("group") || "") ? q.get("group") : "đã chọn")) +
        " nằm ngoài phạm vi ngày " + dmy(day) + " lúc " + time + ".";
      context.delete("group");
      group = "";
      data = await api(screenUrl());
    }
    if (screen === "02" && data.panels.some(panel => panel.key === "catalog")) {
      const catalog = data.panels.find(panel => panel.key === "catalog");
      data.panels.push({...catalog, key:"fees", title:"Biểu phí", rows:catalog.rows.filter(row => row.loai === "Biểu phí")});
      catalog.rows = catalog.rows.filter(row => row.loai !== "Biểu phí");
    }
    if (screen === "08") {
      rememberClassCodes(data.groups);
      const roster = data.panels.find(p => p.key === "roster");
      if (roster) data.panels.unshift(
        { key:"checkin", title:"Đón theo danh sách lớp", rows:roster.rows, exportAs:"roster" },
        { key:"checkout", title:"Trả theo danh sách lớp", rows:roster.rows, exportAs:"roster" });
      drawScope(outOfScope);
    }
    if (screen === "09") prepareAttendance();
    if (workLayout() && (!panelKey || (!requestedPanel && ["08","09"].includes(screen) &&
        ["checkin","attendance"].includes(panelKey)))) {
      panelKey = Object.keys(workLayout().tabs).find(key => key === "decision_queue" || data.panels.some(p => p.key === key));
    }
    if (teacherMeals() && !teacherMealPanels.includes(panelKey)) panelKey = "batches";
    if (!data.panels.some(p => p.key === panelKey) && !(principalLayout() && panelKey === "decision_queue")) {
      panelKey = Object.keys(workLayout()?.tabs || {}).find(key => data.panels.some(p => p.key === key)) || data.panels[0]?.key;
    }
    const filter = $("api-group");
    $("api-group-label").hidden = !["04","08","09","10","11"].includes(screen) || !data.groups.length;
    filter.disabled = $("api-group-label").hidden;
    filter.innerHTML = '<option value="">Tất cả lớp được phép</option>' +
      data.groups.map(g => '<option value="' + g.id + '">' + esc(g.ma) + "</option>").join("");
    // Giáo viên chỉ được giao một lớp trong ngày: mở đúng lớp đó, dữ liệu đã được máy chủ lọc theo lớp/ca.
    filter.value = group || (["08","09","11"].includes(screen) && data.groups.length === 1 ? String(data.groups[0].id) : "");
    if (["12","13"].includes(screen)) {
      const periods = [...new Set([...panelRows("periods").map(row => row.ma), ...panelRows("debts").map(row => row.ky)])].sort();
      const current = panelRows("periods").find(row => row.tu_ngay <= day && day <= row.den_ngay)?.ma || day.slice(0, 7);
      if (!periods.includes(selectedPeriod) && selectedPeriod !== "*") selectedPeriod = periods.includes(current) ? current : periods.at(-1) || "*";
      const control = $("api-period");
      control.innerHTML = periods.map(period => `<option value="${esc(period)}">${esc(format(period))}</option>`).join("") +
        '<option value="*">Tất cả kỳ thu</option>';
      control.value = selectedPeriod;
      control.disabled = $("api-period-label").hidden = !periods.length;
    }
    if (statusFilter === null) statusFilter = q.has("child") || waitingOnly ? "" : openingStatus();
    drawOverview();
    if (screen === "10") drawTeacherMenu();
    if (!teacherMeals() && screen !== "09") drawNotices();
    $("api-imports").innerHTML = (screen === "04" && can("intake") && !officeLayout() ?
      '<button type="button" class="primary" id="api-intake-new">Tạo hồ sơ tiếp nhận</button> ' : "") +
      (screen === "05" && data.imports.some(profile => profile.key === "placements") ?
        '<button type="button" id="api-placement-batch">Xếp lớp từ danh sách chờ</button> ' : "") +
      data.imports.map(profile =>
      '<button type="button" data-import="' + esc(profile.key) + '">' +
      esc(({intakes:"Nhập hồ sơ hàng loạt", placements:"Nhập xếp lớp hàng loạt", catalog:"Nhập danh mục hàng loạt",
        holidays:"Nhập lịch nghỉ hàng loạt"})[profile.key]) + '</button>').join(" ");
    $("api-imports").querySelectorAll("[data-import]").forEach(button => button.onclick = () =>
      openImport(data.imports.find(profile => profile.key === button.dataset.import)));
    if ($("api-intake-new")) $("api-intake-new").onclick = () => openIntake();
    if ($("api-placement-batch")) $("api-placement-batch").onclick = openPlacementBatch;
    const next = {
      "04": ["05", "unassigned", "Xếp lớp cho trẻ"], "08": ["09", "attendance", "Xem điểm danh"],
      "09": ["11", "batches", "Xem suất ăn"],
    }[screen];
    if (screen === "09" && demo.screens["08"].roles.includes(role)) {
      data.links.unshift({screen:"08", label:"Đón trẻ và báo nghỉ", context:{tab:"checkin", group}});
    }
    if (next && demo.screens[next[0]].roles.includes(role)) {
      data.links.unshift({screen: next[0], label: next[2], context: {tab: next[1], ...(group ? {group} : {})}});
    }
    let links = data.links.filter(link => demo.screens[link.screen]?.roles.includes(role))
      .map(link => '<a class="text-button" href="' + esc(href(link.screen, link.context)) +
      '">' + esc(link.label) + "</a>");
    if (screen === "12" && demo.screens["13"].roles.includes(role)) {
      links.unshift('<a class="text-button" data-payment-link href="' +
        esc(href("13", {tab:"receipts", period:selectedPeriod})) + '">Thu tiền và xem biên lai</a>');
    }
    if (screen === "11" && q.get("returnRecord")) {
      links.push('<a class="text-button" href="' + esc(href("10", { tab:"meals", record:q.get("returnRecord"),
        group, week:q.get("week") || "" })) + '">Quay lại bữa trong thực đơn</a>');
    }
    $("api-links").innerHTML = [...new Set(links)].join(" ");
    const stamp = document.createElement("span");
    stamp.className = "business-stamp";
    stamp.textContent = dmy(day) + " · " + time;
    $("api-links").prepend(stamp);
    drawRail();
    $("api-records").hidden = false;
    drawTable();
    if (screen === "02" && q.get("holiday") === "1" && can("catalog")) {
      q.delete("holiday");
      history.replaceState(null, "", location.pathname + "?" + q);
      openAction(data.actions.find(action => action.key === "catalog"), {loai:"Lịch nghỉ",tu_ngay:day}, "Lập lịch nghỉ theo khoảng ngày");
    }
  }

  const money = amount => new Intl.NumberFormat("vi-VN").format(amount) + " ₫";
  const sum = (rows, field) => rows.reduce((total, row) => total + (Number(row[field]) || 0), 0);
  const activeOnDay = row => row.tu_ngay <= day && (!row.den_ngay || day < row.den_ngay);
  const currentConfig = () => panelRows("config").find(activeOnDay);
  const inPeriod = row => !selectedPeriod || selectedPeriod === "*" || row.ky === selectedPeriod;
  const isPayable = row => row.luc_phat_hanh && row.luc_phat_hanh <= day + " " + time && row.loai !== "Miễn giảm";

  const dailyTeacher = () => screen === "09" && role.startsWith("gv");
  const dailyPanel = () => data.panels.find(p => p.key === "attendance");
  const attendanceLabel = status => ({"Vắng có phép":"Nghỉ có phép", "Vắng không phép":"Nghỉ không phép",
    "Chờ xác minh":"Cần xác minh"})[status] || status;
  const shortTime = value => value?.slice(-5) || "—";

  function prepareAttendance() {
    const names = {days:"Giờ bàn giao và chốt", attendance:"Danh sách lớp",
      period:"Tổng hợp tháng", adjustments:"Đề nghị điều chỉnh"};
    for (const panel of data.panels) if (names[panel.key]) panel.title = names[panel.key];
    if (!dailyTeacher()) return;
    const panel = dailyPanel();
    const active = panel.rows.filter(r => r.trang_thai_dong === "Hiệu lực");
    const roster = panel.roster || [];
    const recorded = new Map(active.map(r => [JSON.stringify([r.lop,r.ma]), r]));
    // Trẻ chưa có kết quả chỉ xuất hiện trong giao diện, không ghi vắng vào sổ.
    panel.children = roster.map(child => {
      const key = JSON.stringify([child.lop,child.ma]);
      const result = recorded.get(key);
      recorded.delete(key);
      return result || {...child, ket_qua:"Chưa có kết quả"};
    });
    panel.other = [...recorded.values()];
    if (!panel.roster) {
      panel.children = active;
      panel.other = [];
    }
    data.panels = [panel, ...data.panels.filter(p => p !== panel)];
  }

  function drawAttendanceOverview() {
    const overview = $("api-overview");
    const {children, schedule, other} = dailyPanel();
    const pending = panelRows("adjustments").filter(r => r.trang_thai === "Chờ duyệt").length;
    const leave = sum(panelRows("long_leave"), "so_tre") - sum(panelRows("long_leave"), "da_ghi");
    const statuses = ["Có mặt","Vắng có phép","Vắng không phép","Chờ xác minh","Chưa có kết quả"];
    const totals = statuses.map(status => children.filter(r => r.ket_qua === status).length);
    const missing = totals[4];
    const unverified = totals[3];
    const blocks = (schedule || []).map(item => {
      const closed = item.trang_thai && item.trang_thai !== "Mở";
      const due = can("lock") && data.notices.some(n => n.action?.key === "lock" && n.action.data.lop === item._lop);
      const handover = item.luc_tao_ban_giao ? (item.tao_bu ? "Ghi bù bàn giao lúc " : "Đã bàn giao lúc ") +
        shortTime(item.luc_tao_ban_giao) : "Bàn giao lúc " + (item.ban_giao || "—");
      const state = closed ? "Đã chốt lúc " + shortTime(item.luc_khoa_ngay) : due ? "Đến giờ chốt" :
        item.khoa_ngay ? "Chốt từ " + item.khoa_ngay : "Chưa có giờ chốt";
      return '<div class="daily-class"><strong>Lớp ' + esc(item.ma) + '</strong><span class="badge ' +
        (closed ? "success" : due ? "warning" : "info") + '">' + esc(state) +
        '</span><span class="muted">' + esc(handover) + '</span>' +
        (due ? '<button class="primary" data-lock-class="' + item._lop + '">Chốt điểm danh lớp ' + esc(item.ma) + '</button>' : "") + '</div>';
    });
    const filters = ["Tất cả", ...statuses].map((label,i) => {
      const count = i ? totals[i-1] : children.length;
      return '<button type="button" data-daily-filter="' + esc(i ? label : "") + '" class="daily-stat daily-color-' + i +
        '" aria-pressed="false"' + (i && !count ? " disabled" : "") + '><span>' + esc(attendanceLabel(label)) +
        '</span><strong>' + count + '</strong></button>';
    });
    const closed = schedule?.some(s => s.trang_thai && s.trang_thai !== "Mở");
    overview.innerHTML = '<div class="panel daily-summary">' + blocks.join("") +
      '<div class="daily-stats" role="group" aria-label="Lọc trẻ theo kết quả điểm danh">' + filters.join("") + '</div>' +
      (missing || unverified || leave || pending || other.length ? '<div class="daily-note">' +
        (missing ? '<button data-missing>' + missing + ' trẻ chưa có kết quả</button><span>' +
          (closed ? "Đối chiếu với danh sách đón trẻ và báo nghỉ." : "Kiểm tra lượt đón và báo nghỉ trước khi chốt.") + '</span>' : "") +
        (unverified ? '<button data-daily-filter="Chờ xác minh">' + unverified +
          ' trẻ cần xác minh</button><span>Kiểm tra thông tin với phụ huynh và xem lại lượt đón.</span>' : "") +
        (leave ? '<span>Nghỉ dài ngày ngoài danh sách trên · ' + leave + ' trẻ</span>' : "") +
        (pending ? '<button data-adjustments>' + pending + ' đề nghị chờ duyệt</button>' : "") +
        (other.length ? '<details><summary>Kết quả ngoài danh sách lớp (' + other.length + ')</summary>' +
          other.map(r => '<p>' + esc([r.ho_ten,r.ma,r.lop,r.ket_qua].join(" · ")) + '</p>').join("") + '</details>' : "") +
        '</div>' : "") + '</div>';
    overview.hidden = false;
    if (!schedule) drawNotices();
    for (const button of overview.querySelectorAll("[data-lock-class]")) button.onclick = () => {
      const item = schedule.find(s => String(s._lop) === button.dataset.lockClass);
      const list = children.filter(r => r.lop === item.ma);
      const unchecked = list.filter(r => !r.id || r.ket_qua === "Chờ xác minh");
      rowForm("Chốt điểm danh · Lớp " + item.ma,
        facts([["Ngày học",dmy(day)],["Sĩ số cần điểm danh",list.length + " trẻ"]]) +
        (unchecked.length ? '<p class="notice">' + unchecked.length + ' trẻ cần kiểm tra trước khi chốt.</p><ul>' +
          unchecked.map(r => '<li>' + esc(r.ho_ten + " · " + r.ma) + '</li>').join("") + '</ul>' : "") +
        '<p>Sau khi chốt, nếu cần sửa kết quả, hãy gửi đề nghị điều chỉnh.</p>' +
        '<button type="button" id="review-day">Quay lại kiểm tra</button>',
        "Xác nhận chốt lớp " + item.ma, "lock", () => ({lop:item._lop}), "day:" + item._lop,
        () => "Đã chốt điểm danh lớp " + item.ma + ".");
      $("review-day").onclick = () => $("api-close").click();
      $("review-day").focus();
    };
    for (const button of overview.querySelectorAll("[data-daily-filter],[data-missing],[data-adjustments]")) {
      button.onclick = () => {
        if (button.hasAttribute("data-adjustments")) pickPanel("adjustments", {status:"Chờ duyệt"});
        else pickPanel("attendance", {status:button.dataset.dailyFilter ?? "Chưa có kết quả"});
        $("api-title").focus({preventScroll:true});
        if ($("api-rows").getBoundingClientRect().top > innerHeight - 80) $("api-records").scrollIntoView({block:"start"});
      };
    }
  }

  function drawDailyList(panel) {
    const search = $("api-search");
    search.placeholder = "Tên hoặc mã trẻ";
    const query = searchText(search.value.trim());
    if (!panel.children.some(row => row.ket_qua === statusFilter)) statusFilter = "";
    $("api-state-label").hidden = true; // Các số lượng ngay trên danh sách đã là bộ lọc.
    for (const button of $("api-overview").querySelectorAll("[data-daily-filter]")) {
      button.setAttribute("aria-pressed", String(button.dataset.dailyFilter === statusFilter));
    }
    $("api-clear-filters").hidden = !query && !statusFilter;
    const chosen = row => row.id != null && String(row.id) === currentRecord;
    const rows = panel.children.filter(row => (!statusFilter || row.ket_qua === statusFilter) &&
      (!query || searchText([row.ho_ten,row.ma,row.lop].join(" ")).includes(query)))
      .sort((a,b) => Number(chosen(b)) - Number(chosen(a)));
    $("api-title").textContent = statusFilter ? attendanceLabel(statusFilter) : "Danh sách điểm danh";
    $("api-count").hidden = false;
    $("api-count").textContent = rows.length + (rows.length !== panel.children.length ? " / " + panel.children.length : "") + " trẻ";
    drawExport(panel, rows);
    $("api-head").innerHTML = '<tr><th scope="col">Họ tên trẻ</th><th scope="col">Kết quả</th>' +
      '<th scope="col" class="optional-col">Bàn giao sáng</th><th scope="col">Thao tác</th></tr>';
    $("api-rows").innerHTML = rows.map((row,i) => {
      const state = row.ket_qua === "Có mặt" ? "success" : row.ket_qua === "Chờ xác minh" ? "warning" :
        row.ket_qua === "Vắng có phép" ? "info" : row.ket_qua === "Vắng không phép" ? "danger" : "neutral";
      return '<tr' + (chosen(row) ? ' class="api-selected"' : "") + '><td><strong>' + esc(row.ho_ten) + '</strong><span class="meta">' +
        esc(row.ma + " · Lớp " + row.lop) + '</span></td><td><span class="badge ' + state + '">' +
        esc(attendanceLabel(row.ket_qua)) + '</span>' + (row.den_muon ? '<span class="meta">Đến muộn</span>' : "") +
        '</td><td class="optional-col">' + esc(row.ban_giao || "—") + '</td><td>' +
        (row.id ? '<button type="button" data-row="' + i + '" aria-label="Mở chi tiết: ' + esc(row.ho_ten) + '">Mở chi tiết</button>' :
          '<a class="daily-link" href="' + esc(href("08",{tab:"checkin",group:row._lop,child:row.ma})) + '">Kiểm tra đón trẻ</a>') +
        '</td></tr>';
    }).join("") || '<tr><td colspan="4" class="empty">' + (query || statusFilter ?
      "Không tìm thấy trẻ. Hãy đổi tên, mã trẻ hoặc xóa bộ lọc." : "Chưa có trẻ cần điểm danh trong lớp và ngày đã chọn.") + '</td></tr>';
    for (const button of $("api-rows").querySelectorAll("[data-row]")) button.onclick = () => showDailyChild(rows[button.dataset.row]);
  }

  function drawAttendanceHistory(panel, rows) {
    const month = panel.key === "period";
    const state = month && panelRows("period_status").find(row => row.ky === day.slice(0,7) &&
      (!group || row.lop === data.groups.find(item => String(item.id) === group)?.ma));
    $("api-title").textContent = month ? "Tháng " + format(day.slice(0,7)) + " · Chỉ tính ngày đã chốt" +
      (state ? " · Kỳ " + state.trang_thai.toLowerCase() : "") : "Mốc giờ theo lớp";
    $("api-search").placeholder = month ? "Tên hoặc mã trẻ" : "Tên lớp";
    const headings = month ? ["Họ tên trẻ","Số ngày đi học","Số ngày đã chốt","Tỷ lệ đi học","Còn cần xử lý"] :
      ["Lớp","Bàn giao sáng","Giờ ghi nhận","Chốt điểm danh"];
    $("api-head").innerHTML = "<tr>" + headings.map(h => '<th scope="col">' + h + "</th>").join("") + "</tr>";
    $("api-rows").innerHTML = rows.map(row => {
      const open = [row.cho_xac_minh && row.cho_xac_minh + " ngày cần xác minh",
        row.de_nghi_cho && row.de_nghi_cho + " đề nghị chờ duyệt"].filter(Boolean).join(", ");
      const values = month ? [row.ngay_co_mat, row.ngay_da_khoa, row.ty_le, open || "Không"] :
        [shortTime(row.luc_ban_giao), row.luc_tao_ban_giao ? shortTime(row.luc_tao_ban_giao) +
          (row.ban_giao_ghi_nhan === "Tạo bù" ? " (ghi bù)" : "") : "Chưa ghi",
          row.luc_khoa_ngay ? shortTime(row.luc_khoa_ngay) : "Chưa chốt"];
      return "<tr><td><strong>" + esc(month ? row.ho_ten : row.ma) + "</strong>" +
        (month ? '<span class="meta">' + esc(row.ma) + '</span>' : "") + "</td>" +
        values.map(v => "<td>" + esc(v) + "</td>").join("") + "</tr>";
    }).join("") || '<tr><td colspan="' + headings.length + '" class="empty">' + ($("api-search").value || statusFilter ?
      "Không có kết quả phù hợp." : month ? "Chưa có dữ liệu điểm danh trong tháng này." :
        "Chưa ghi nhận bàn giao hoặc chốt điểm danh trong ngày.") + "</td></tr>";
  }

  function showDailyChild(row) {
    workday.remember(screen,"attendance",row.id);
    const schedule = dailyPanel().schedule?.find(s => s.ma === row.lop);
    const pending = panelRows("adjustments").some(a => a.ma === row.ma && a.trang_thai === "Chờ duyệt");
    const adjustable = can("attendance_request") && row.trang_thai_dong === "Hiệu lực" && !pending &&
      (schedule?.luc_khoa_ngay || (schedule?.khoa_ngay && time >= schedule.khoa_ngay));
    showDrawer("Điểm danh · " + row.ho_ten, facts([["Mã trẻ",row.ma],["Lớp",row.lop],["Ngày",dmy(day)],
      ["Kết quả",attendanceLabel(row.ket_qua)],["Bàn giao sáng",row.ban_giao || "—"],
      ["Đến muộn",row.den_muon ? "Có" : "Không"]]) +
      (row.ket_qua === "Chờ xác minh" ? '<p class="notice">Kiểm tra lượt đón hoặc báo nghỉ với phụ huynh trước khi gửi đề nghị.</p>' : "") +
      (pending ? '<p class="notice">Đề nghị điều chỉnh của trẻ đang chờ duyệt.</p>' :
        adjustable ? '<button type="button" id="request-change" data-op="attendance_request">Đề nghị điều chỉnh</button>' : "") +
      '<p><a class="daily-link" href="' + esc(href("08",{tab:"checkin",group:data.groups.find(g=>g.ma===row.lop)?.id || "",child:row.ma})) +
        '">Xem lượt đón và báo nghỉ</a></p>', false);
    if ($("request-change")) {
      $("request-change").onclick = () => openAction(data.actions.find(a=>a.key==="attendance_request"), row);
    }
  }

  function drawOverview() {
    if (dailyTeacher()) return drawAttendanceOverview();
    const rows = panelRows;
    const count = (key, field, value) => rows(key).filter(row => row[field] === value).length;
    const unique = (items, field) => new Set(items.map(row => row[field]).filter(Boolean)).size;
    const shortcut = (label, value, panel, title, status, flag) =>
      [label, value, "", false, {panel, title, status, flag}];
    const cards = {
      "01": () => {
        const stamp = day + " " + time;
        const activeAccounts = new Set(rows("accounts").filter(row => row.trang_thai === "Hoạt động").map(row => row.id));
        return [shortcut("Đang hoạt động", activeAccounts.size, "accounts", "Xem tài khoản đang hoạt động", "Hoạt động"),
          shortcut("Đã khóa", count("accounts","trang_thai","Khóa"), "accounts", "Xem tài khoản đã khóa", "Khóa"),
          ["Quyền chuyên trách có thời hạn đang hiệu lực", rows("grants").filter(row =>
            ["TRUC_NV08","DUYET","DUYET_HUY_TRA","DUYET_CHUYEN_CAN","DUYET_THUC_DON"].includes(row.ma) &&
            activeAccounts.has(row.taiKhoan) &&
            !row.luc_thu_hoi && row.tu_luc <= stamp && stamp < row.den_luc).length]];
      },
      "02": () => {
        const entries = [...rows("catalog"), ...rows("fees"), ...rows("class_references")];
        const classes = rows("classes").filter(row => row.trang_thai === "Hoạt động" && activeOnDay(row));
        const month = day.slice(0, 7);
        const waivers = rows("waivers").filter(row => row.trang_thai === "Đã duyệt" &&
          row.tu_ky <= month && (!row.den_ky || month <= row.den_ky));
        return [["Chờ duyệt", [...entries,...rows("classes"),...rows("waivers")].filter(row => row.trang_thai === "Chờ duyệt").length],
          ["Đang áp dụng", entries.filter(row => activeOnDay(row) && row.trang_thai === "Đã duyệt").length + classes.length + waivers.length],
          ...(rows("classes").length ? [["Tổng chỉ tiêu hiện hành", sum(classes,"chi_tieu")]] : [])];
      },
      "03": () => {
        const config = currentConfig();
        if (!config) return [["Cấu hình đang áp dụng", "Chưa có phiên"]];
        return [["Phiên đang áp dụng", config.phien, "Từ " + dmy(config.tu_ngay)],
          ["Khung đón sáng", config.don_tu + "–" + config.don_den],
          ["Khung trả chiều", config.tra_tu + "–" + config.tra_den],
          ["Bàn giao sáng", config.ban_giao], ["Chốt điểm danh", config.khoa_ngay],
          ["Chốt suất sáng", config.chot_sang], ["Chốt suất trưa", config.chot_trua], ["Chốt suất xế", config.chot_xe]];
      },
      "04": () => {
        const visible = new Set(rows("children").map(row => row.ma));
        const care = rows("care").filter(row => visible.has(row.ma) && activeOnDay(row) &&
          !row.ly_do_tu_choi && !["Từ chối","Đã kết thúc"].includes(row.trang_thai));
        return [...(role.startsWith("gv") ? [] : [["Chờ duyệt tiếp nhận", rows("children").filter(row => row.tiep_nhan === "Chờ duyệt").length],
          shortcut("Còn thiếu giấy tờ", rows("children").filter(row => row.con_thieu).length, "children", "Xem hồ sơ thiếu giấy tờ", "", "papers")]),
          ["Trẻ có lưu ý chăm sóc", unique(care,"ma")]];
      },
      "05": () => [shortcut("Trẻ chờ xếp lớp", rows("unassigned").length, "unassigned", "Xem trẻ chờ xếp lớp"), ...rows("rollup")
        .filter(row => row.chi_tieu != null || row.si_so > 0).map(row => ["Lớp " + row.ma,
          row.si_so + " / " + (row.chi_tieu ?? "—"), "Sĩ số / Chỉ tiêu", row.chi_tieu != null && row.si_so > row.chi_tieu])],
      "06": () => [shortcut("Tổng nhân sự", rows("staff").length, "staff", "Xem hồ sơ nhân sự"),
        ["Đang công tác", rows("staff").filter(row => !["Tạm nghỉ","Nghỉ","Nghỉ phép"].includes(row.trang_thai)).length],
        ["Tạm nghỉ / Nghỉ phép", rows("staff").filter(row => ["Tạm nghỉ","Nghỉ phép"].includes(row.trang_thai)).length],
        ["Biến động chờ xác nhận", count("changes","ket_qua","Chờ xác nhận")]],
      "07": () => [["Đơn nghỉ chờ duyệt", count("leave","quyet_dinh","Chờ duyệt")],
        ...(role.startsWith("gv") ? [["Phân công đang hiệu lực", rows("schedule").filter(activeOnDay).length]] :
          [["Lớp đủ phân công", Math.max(0, rows("staffing_coverage").length - rows("staffing_warnings").length)],
            ["Lớp cần bổ sung giáo viên", rows("staffing_warnings").length],
            ["Dạy thay chờ duyệt", rows("schedule").filter(row => row.thayCho && row.trang_thai === "Chờ duyệt").length]])],
      "08": () => [["Tổng sĩ số", rows("roster").length],
        ["Chưa đến", rows("roster").filter(row => row.trang_thai === "Chưa đón" && !row.bao_nghi).length],
        ...(workLayout() ? [["Đang ở lớp", count("roster","trang_thai","Đã đón")], ["Đã trả", count("roster","trang_thai","Đã trả")]] : [
          shortcut("Đang ở lớp", count("roster","trang_thai","Đã đón"), "checkout", "Mở danh sách trả trẻ đang ở lớp", "Đã đón"),
          shortcut("Đã trả", count("roster","trang_thai","Đã trả"), "checkout", "Xem trẻ đã trả", "Đã trả")]),
        ["Báo nghỉ", rows("roster").filter(row => row.bao_nghi).length], ["Chờ duyệt nhận hộ", count("requests","trang_thai","Chờ duyệt")]],
      "09": () => {
        const attendance = rows("attendance").filter(row => row.trang_thai_dong === "Hiệu lực");
        // Trẻ nghỉ dài ngày đã có dòng Vắng có phép trong bảng: chỉ đếm ở mục Nghỉ dài ngày.
        const longLeave = sum(rows("long_leave"),"so_tre");
        const recordedLeave = sum(rows("long_leave"),"da_ghi");
        const total = attendance.length + longLeave - recordedLeave;
        const percent = amount => total ? new Intl.NumberFormat("vi-VN",{style:"percent",maximumFractionDigits:1})
          .format(amount / total) : "—";
        return [...rows("days").map(row => ["Lớp " + row.ma, row.luc_khoa_ngay ? "Đã chốt lúc " + row.luc_khoa_ngay.slice(11,16) : "Chưa chốt",
          row.luc_ban_giao ? "Bàn giao sáng " + (row.luc_ban_giao.includes(" ") ? row.luc_ban_giao.slice(11,16) : row.luc_ban_giao.slice(0,5)) : "Chưa ghi mốc bàn giao"]),
          ...["Chờ duyệt","Đã duyệt","Từ chối"].map(status => shortcut("Điều chỉnh " + status.toLowerCase(),
            count("adjustments","trang_thai",status), "adjustments", "Xem đề nghị · " + status, status)),
          ...[["Có mặt","Có mặt"],["Nghỉ có phép","Vắng có phép"],["Nghỉ không phép","Vắng không phép"],
            ["Chờ xác minh","Chờ xác minh"]].map(([label,status]) =>
              [label,percent(attendance.filter(row => row.ket_qua === status).length -
                (status === "Vắng có phép" ? recordedLeave : 0))]),
          ["Nghỉ dài ngày",percent(longLeave)]];
      },
      "10": () => {
        const menus = rows("menu").filter(row => row.tuan === weekStart(day));
        return [["Tuần từ " + dmy(weekStart(day)), menus[0]?.trang_thai || "Chưa có thực đơn",
          menus.length ? "Phiên " + menus[0].phien : ""],
          ...(data.panels.some(panel => panel.key === "care") ? [["Trẻ có lưu ý ăn uống", unique(rows("care"),"ma")]] : [])];
      },
      "11": () => [["Suất chưa giao", sum(rows("batches").filter(row => displayStatus("batches",row) === "Đã chốt"),"can_giao")],
        shortcut("Bảng đã chốt", rows("batches").length, "batches", "Xem tất cả bảng chốt"),
        shortcut("Chờ lớp xác nhận", rows("pending").length, "batches", "Xem bảng đã giao chờ nhận", "Đang giao"),
        shortcut("Đã nhận", rows("delivery").length, "batches", "Xem bảng đã nhận", "Đã nhận")],
      "12": () => {
        const bills = rows("bill").filter(inPeriod);
        const period = rows("periods").find(row => row.ma === selectedPeriod);
        const states = ["Nháp","Chờ duyệt","Đã duyệt","Đã phát hành"];
        return [["Kỳ thu", selectedPeriod === "*" ? "Tất cả kỳ" : format(selectedPeriod),
          period?.dang_mo === 0 ? "Đã đóng" : (states.find(state => bills.some(row => row.trang_thai === state)) || period?.trang_thai || "")],
          shortcut("Trẻ được tính phí", unique(bills,"ma"), "bill", "Xem bảng phải thu của kỳ"), ["Tổng phải thu dự kiến", money(sum(rows("debts").filter(inPeriod),"so_tien"))]];
      },
      "13": () => {
        const debts = rows("debts").filter(row => inPeriod(row) && isPayable(row));
        return [shortcut("Tổng phải thu", money(sum(debts,"phai_thu")), "debts", "Xem công nợ theo kỳ"), ["Đã thu theo kỳ", money(sum(debts,"da_phan_bo"))],
          ["Dư nợ chưa thu", money(sum(debts,"con_no"))], ["Số dư có thể cấn trừ", money(sum(rows("credit"),"du_con_lai")), "Theo tất cả kỳ thu", false,
            {panel:"credit", title:"Xem số dư của tất cả kỳ thu"}]];
      },
      "14": () => {
        const month = day.slice(0, 7);
        const reports = new Map();
        for (const report of [...rows("mine"),...rows("inbox"),...rows("school")].filter(row => row.ky === month)) {
          if (!reports.has(report.ma) || reports.get(report.ma).so_phien < report.so_phien) reports.set(report.ma, report);
        }
        return principalLayout() ? [] : [["Kỳ báo cáo", format(month)],
          ...["Nháp","Đã gửi","Yêu cầu bổ sung","Đã duyệt","Cần cập nhật"].map(status =>
            [status, [...reports.values()].filter(row => row.trang_thai === status).length])];
      },
    }[screen]();
    const extra = billingWork() ? `<ol class="billing-steps" aria-label="Trình tự lập bảng phải thu">
      <li>Tạo bảng từ biểu phí và miễn giảm</li><li>Đối soát tiền ăn</li><li>Trình duyệt</li><li>Phát hành</li></ol>` : "";
    const overview = $("api-overview");
    overview.innerHTML = (cards.length ? '<div class="metrics">' + cards.map(([label, value, note, warning]) =>
      `<div class="metric${warning ? " metric-warning" : ""}"><span>${esc(label)}</span><strong>${esc(value)}</strong>
        ${note ? `<small class="muted">${esc(note)}</small>` : ""}</div>`).join("") + "</div>" : "") + extra +
      (screen === "07" && !role.startsWith("gv") ? scheduleMatrix() : "") +
      (screen === "14" && principalLayout() ? '<div id="api-report-plan"></div>' : "");
    // Chỉ tạo lối tắt khi vai hiện tại có bảng đích và số liệu tương ứng.
    const metrics = overview.querySelectorAll(".metric");
    cards.forEach(([, value, , , target], index) => {
      if (!target || !value || !data.panels.some(panel => panel.key === target.panel)) return;
      const card = metrics[index];
      const button = document.createElement("button");
      button.type = "button";
      button.className = card.className;
      button.title = target.title;
      button.setAttribute("aria-label", target.title + " · " + value);
      button.append(...card.childNodes);
      button.onclick = () => {
        if (!pickPanel(target.panel, target)) return;
        $("api-title").focus({preventScroll:true});
        $("api-records").scrollIntoView({block:"start"});
      };
      card.replaceWith(button);
    });
    const matrix = $("api-schedule-export");
    if (matrix) {
      const table = matrix.closest("details").querySelector("table");
      const [headings, ...rows] = Array.from(table.rows, row => Array.from(row.cells, cell => cell.textContent.trim()));
      ExcelDownload.bind(matrix, "MH-07-schedule-matrix", headings, rows);
    }
    overview.hidden = false;
  }

  function drawReportPlan() {
    const target = $("api-report-plan");
    if (!target) return;
    const period = reportPeriodFilter || day.slice(0, 7);
    const progress = panelRows("report_periods").find(row => row.ky === period);
    const plans = panelRows("report_plan").filter(row => row.ky === period);
    const isOpen = target.querySelector("details")?.open || false;
    const status = progress?.trang_thai || "Chưa có kế hoạch";
    const count = plans.length ? ` · ${progress.da_duyet}/${progress.bat_buoc} đã duyệt` : "";
    const summary = `<span>Kế hoạch báo cáo · ${esc(format(period))}</span>
      <span class="badge ${status === "Đã đủ" ? "success" : "warning"}">${esc(status + count)}</span>` +
      (progress?.so_lieu ? ` <span class="badge info">Số liệu ${esc(progress.so_lieu.toLowerCase())}</span>` : "");
    if (!plans.length) {
      target.innerHTML = `<div class="panel report-plan-summary">${summary} <button type="button" disabled>Xuất Excel</button></div>`;
      return;
    }
    const body = `<div class="table-heading"><button type="button" id="api-plan-export">Xuất Excel</button></div>
        <div class="table-scroll" tabindex="0" role="region" aria-label="Trạng thái theo kế hoạch">
          <table><thead><tr><th scope="col">Chỉ tiêu</th><th scope="col">Bộ phận / Phạm vi</th><th scope="col">Hạn nộp</th><th scope="col">Trạng thái</th></tr></thead>
          <tbody>${plans.map(row => `<tr>
            <td><strong>${esc(row.ma)} · ${esc(officeValue("loai", row.chi_tieu))}</strong></td>
            <td>${esc(row.bo_phan)} · ${esc(row.pham_vi === "Toàn trường" ? row.pham_vi : "Lớp " + row.pham_vi)}</td>
            <td>${esc(format(row.han_gui))}</td>
            <td><span class="badge ${row.trang_thai === "Đã duyệt" ? "success" : "warning"}">${esc(row.trang_thai)}</span></td>
          </tr>`).join("")}</tbody></table></div>`;
    target.innerHTML = `<details class="panel schedule-matrix report-planned-missing"${isOpen ? " open" : ""}>
      <summary>${summary}</summary>${body}</details>`;
    $("api-plan-export").onclick = async () => {
      const params = new URLSearchParams(context);
      params.set("panel", "report_plan");
      params.set("report_period", period);
      try { await downloadFile(url + "/export?" + params, "MH-14-report_plan.xlsx"); }
      catch (error) { message(error.message, true); }
    };
  }

  function scheduleMatrix() {
    const classes = panelRows("staffing_coverage");
    if (!classes.length) return "";
    const schedule = panelRows("schedule").filter(row => activeOnDay(row) && row.trang_thai === "Đã duyệt");
    const shifts = [...new Set(schedule.map(row => row.ca))];
    if (!shifts.length) return "";
    return `<details class="panel schedule-matrix"><summary>Lịch phân công theo lớp và ca</summary>
      <div class="table-heading" id="api-schedule-export"></div>
      <div class="table-scroll" tabindex="0" role="region" aria-label="Lịch phân công theo lớp và ca">
      <table><thead><tr><th scope="col">Lớp</th>${shifts.map(shift => `<th scope="col">${esc(shift)}</th>`).join("")}</tr></thead>
      <tbody>${classes.map(group => `<tr><th scope="row">${esc(group.ma)}</th>${shifts.map(shift => {
        const lines = schedule.filter(row => row.lop === group.ma && row.ca === shift);
        return '<td>' + (lines.map(row => esc(row.ho_ten + (row.thayCho ? " (dạy thay)" :
          row.vai_tro === "Chủ nhiệm" ? " (chủ nhiệm)" : ""))).join(", ") || '<span class="badge warning">Chưa phân công</span>') + '</td>';
      }).join("")}</tr>`).join("")}</tbody></table></div></details>`;
  }

  // Dải mốc trong ngày: các mốc theo cấu hình đang áp dụng (MH-03, phiên 1). Giáo viên không đọc được MH-03 nên giá trị đặt cố định ở đây.
  const dayMilestones = [["07:00","Mở đón"], ["07:45","Chốt suất sáng"], ["08:30","Bàn giao sáng"], ["09:00","Khóa điểm danh"],
    ["09:15","Chốt suất trưa"], ["14:00","Chốt suất xế"], ["16:00","Mở trả"], ["17:30","Đóng trả"]];
  const minutesOf = (hhmm) => Number(hhmm.slice(0, 2)) * 60 + Number(hhmm.slice(3, 5));
  const weekdays = ["Chủ nhật","Thứ Hai","Thứ Ba","Thứ Tư","Thứ Năm","Thứ Sáu","Thứ Bảy"];
  const span = (minutes) => minutes >= 60 ? Math.floor(minutes / 60) + " giờ" + (minutes % 60 ? " " + minutes % 60 + " phút" : "") : minutes + " phút";

  function drawRail() {
    const box = $("day-rail");
    if (!["08","09","11"].includes(screen) || !day || !time) { box.hidden = true; return; }
    const now = minutesOf(time);
    const marks = dayMilestones.map(([at, name]) => ({ at, name, minutes: minutesOf(at) }));
    const nextIndex = marks.findIndex(mark => mark.minutes > now);
    const step = 100 / (marks.length - 1);
    let place = nextIndex === -1 ? 100 : 0;
    if (nextIndex > 0) place = (nextIndex - 1 + (now - marks[nextIndex - 1].minutes) /
      (marks[nextIndex].minutes - marks[nextIndex - 1].minutes)) * step;
    const next = marks[nextIndex];
    const hint = !next ? "Đã qua mốc cuối ngày. Mọi việc trong ngày đã tới hạn." :
      nextIndex === 0 ? "Chưa tới giờ mở đón. Mốc đầu tiên là " + next.name.toLowerCase() + " lúc " + next.at + "." :
      "Còn " + span(next.minutes - now) + " nữa tới mốc " + next.name.toLowerCase() + " (" + next.at + ").";
    const date = new Date(day + "T00:00:00Z");
    box.innerHTML = '<div class="day-rail-head"><strong>' + esc(weekdays[date.getUTCDay()] + " " + dmy(day)) + '</strong>' +
      '<span class="day-rail-now">Giờ đang xem ' + esc(time) + '</span></div>' +
      '<div class="day-rail-track" role="img" aria-label="' + esc(hint) + '"><div class="day-rail-line"></div>' +
      '<div class="day-rail-done" style="width:' + place + '%"></div>' +
      marks.map((mark, index) => '<span class="day-rail-dot' + (mark.minutes <= now ? " past" : index === nextIndex ? " next" : "") +
        '" style="left:' + index * step + '%"></span>').join("") +
      '<div class="day-rail-pointer" id="day-rail-pointer" style="left:0"></div></div>' +
      '<div class="day-rail-labels" aria-hidden="true">' + marks.map((mark, index) => '<span' + (index === nextIndex ? ' class="next"' : "") +
        ' style="left:' + index * step + '%"><b>' + mark.at + '</b>' + esc(mark.name) + '</span>').join("") + '</div>' +
      '<p class="day-rail-hint" role="status">' + esc(hint) + '</p>';
    box.hidden = false;
    requestAnimationFrame(() => requestAnimationFrame(() => { const pointer = $("day-rail-pointer"); if (pointer) pointer.style.left = place + "%"; }));
  }

  function drawTeacherMenu() {
    const currentWeek = weekStart(day);
    const versions = new Map();
    for (const menu of panelRows("menu")) {
      if (!versions.has(menu.tuan) || versions.get(menu.tuan).phien < menu.phien) versions.set(menu.tuan, menu);
    }
    const mealsByWeek = new Map();
    for (const meal of panelRows("meals")) {
      if (versions.get(meal.tuan)?.id !== meal.thucDon) continue;
      if (!mealsByWeek.has(meal.tuan)) mealsByWeek.set(meal.tuan, new Map());
      mealsByWeek.get(meal.tuan).set(meal.ngay + meal.bua, meal.mon);
    }
    const firstWeek = [offsetDay(currentWeek, -7), ...mealsByWeek.keys()].sort()[0];
    const lastWeek = [currentWeek, ...versions.keys()].sort().at(-1);
    const weekdays = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"];
    const section = $("api-week-menu");
    section.innerHTML = `<div class="weekly-menu-header">
      <h2 id="api-week-title"><button type="button" id="api-week-range" popovertarget="api-week-picker">
        <span id="api-week-range-text" aria-live="polite"></span>
      </button></h2>
      <button type="button" id="api-week-current">Tuần này</button>
      <span id="api-week-status" class="badge neutral"></span>
      ${data.export_panels.includes("meals") ? '<button type="button" id="api-week-export">Xuất Excel</button>' : ""}
      <div id="api-week-picker" class="weekly-menu-picker" popover>
        <form id="api-week-form">
          <label>Chọn ngày trong tuần
            ${localInput("date", "", ' id="api-week-date" required autofocus', {min:firstWeek, max:offsetDay(lastWeek, 6)})}
          </label>
          <p class="muted" id="api-week-error" role="status" hidden></p>
          <button type="submit" class="primary">Xem tuần</button>
        </form>
      </div>
    </div>
    <div id="api-week-actions" class="week-actions" hidden></div>
    <p class="muted weekly-menu-empty" id="api-week-empty" hidden>Tuần này chưa có món ăn trong phạm vi đang xem.</p>
    <table class="weekly-menu-table" aria-labelledby="api-week-title">
      <thead><tr><th scope="col">Ngày</th><th scope="col">Sáng</th><th scope="col">Trưa</th><th scope="col">Xế</th></tr></thead>
      <tbody id="api-week-days"></tbody>
    </table>`;
    const range = $("api-week-range");
    const picker = $("api-week-picker");
    const dateInput = $("api-week-date");
    const error = $("api-week-error");
    const allergyNotes = panelRows("care").filter(row => row.trang_thai === "Đã xác nhận" && /dị ứng/i.test(row.noi_dung || ""));
    const normalized = text => String(text || "").toLocaleLowerCase("vi").normalize("NFC");
    function dishCell(dish) {
      if (!dish) return '<td><span class="muted">—</span></td>';
      const dishWords = " " + normalized(dish).replace(/[^\p{L}\p{N}]+/gu, " ") + " ";
      const needsReview = allergyNotes.some(row => {
        const allergy = normalized(row.noi_dung).match(/dị ứng\s*:?\s*(?:với\s+)?([^.!\n]+)/u);
        return allergy?.[1].split(/,|;|\svà\s/u).some(food => food.trim() && dishWords.includes(" " + food.trim() + " "));
      });
      return "<td>" + esc(dish) + (needsReview ? '<span class="meta missing">Đối chiếu lưu ý dị ứng</span>' : "") + "</td>";
    }

    function showWeek(week, selectedDay = week) {
      const dishes = mealsByWeek.get(week);
      const version = versions.get(week);
      const period = dmy(week) + " – " + dmy(offsetDay(week, 6));
      $("api-week-range-text").textContent = period;
      range.setAttribute("aria-label", "Chọn tuần · " + period);
      dateInput.value = DemoNav.fromISO(selectedDay);
      error.hidden = true;
      $("api-week-empty").hidden = Boolean(dishes?.size);
      $("api-week-status").textContent = version ? "Phiên " + version.phien + " · " + version.trang_thai : "Chưa có thực đơn";
      const exportButton = $("api-week-export");
      if (exportButton) {
        exportButton.disabled = !dishes?.size;
        exportButton.onclick = async () => {
          const params = new URLSearchParams(context);
          params.set("panel", "meals");
          params.set("menu_week", week);
          try { await downloadFile(url + "/export?" + params, "MH-10-meals.xlsx"); }
          catch (error) { message(error.message, true); }
        };
      }
      drawWeekActions(version);
      $("api-week-days").innerHTML = weekdays.map((label, offset) => {
        const date = offsetDay(week, offset);
        const today = date === day;
        return `<tr${today ? ' class="weekly-menu-today"' : ""}>
          <th scope="row"><span>${label}</span>
            <time datetime="${date}"${today ? ' aria-current="date"' : ""}>${dmy(date).slice(0, 5)}</time>
            ${today ? '<small class="weekly-menu-today-label">Hôm nay</small>' : ""}
          </th>
          ${["Sáng","Trưa","Xế"].map(meal => dishCell(dishes?.get(date + meal))).join("")}
        </tr>`;
      }).join("");
    }

    dateInput.oninput = () => { error.hidden = true; };
    $("api-week-form").onsubmit = (event) => {
      event.preventDefault();
      let chosen;
      try { chosen = localValue(dateInput); }
      catch (invalid) {
        error.textContent = invalid.message;
        error.hidden = false;
        dateInput.focus();
        return;
      }
      const week = weekStart(chosen);
      if (week > currentWeek && !versions.has(week)) {
        error.textContent = "Tuần được chọn chưa có thực đơn.";
        error.hidden = false;
        dateInput.focus();
        return;
      }
      showWeek(week, chosen);
      picker.hidePopover();
      range.focus();
    };
    $("api-week-current").onclick = () => {
      showWeek(currentWeek, day);
      section.querySelector(".weekly-menu-today")?.scrollIntoView({ block: "nearest" });
    };
    showWeek(currentWeek, day);
    section.hidden = false;
  }

  function drawWeekActions(version) {
    const controls = $("api-week-actions");
    const classId = group || (data.groups.length === 1 ? data.groups[0].id : "");
    const announced = version && classId && panelRows("menu_notices").some(notice => notice.tuan === version.tuan &&
      notice.phien === version.phien && data.groups.find(item => item.ma === notice.lop)?.id === Number(classId));
    const announce = can("announce") && version?.trang_thai === "Đã duyệt" && !announced;
    const feedback = can("meal_feedback") && version?.tuan === weekStart(day);
    controls.hidden = !(announce || announced || feedback);
    controls.innerHTML = (announce ? '<button class="primary" type="button" data-announce>Ghi đã thông báo thực đơn</button>' :
      announced ? '<span class="badge success">Đã thông báo cho lớp</span>' : "") +
      (feedback ? '<button type="button" data-feedback>Ghi phản hồi hoặc lịch về sớm</button>' : "");
    const announceButton = controls.querySelector("[data-announce]");
    if (announceButton) announceButton.onclick = async () => {
      if (!classId) return openAction(data.actions.find(action => action.key === "announce"), {id:version.id});
      announceButton.disabled = true;
      try {
        await runAction("announce", {id:version.id, lop:classId});
        await finish("Đã ghi thông báo thực đơn cho lớp.");
      } catch (error) {
        message(error.message, true);
        announceButton.disabled = false;
      }
    };
    const feedbackButton = controls.querySelector("[data-feedback]");
    if (feedbackButton) feedbackButton.onclick = () => openAction(data.actions.find(action => action.key === "meal_feedback"));
  }

  // Lời nhắc theo mốc do máy chủ tính; nút trên lời nhắc gửi đúng thao tác với lớp/bữa đã điền sẵn.
  function drawNotices() {
    const box = $("api-notices");
    const notices = teacherMeals() && panelKey !== "batches" ? [] : data.notices || [];
    box.hidden = !notices.length;
    box.innerHTML = notices.map((notice, index) => '<p class="notice' + (notice.tone === "warning" ? "" : " info") + '">' +
      "<span>" + esc(notice.text) + "</span>" + (notice.action && !teacherMeals() ? '<button type="button" class="primary" data-notice="' +
      index + '">' + esc(notice.action.label) + "</button>" : "") + "</p>").join("");
    if (role === "bep" && screen === "11" && notices.length > 2 && notices.every(n => !n.action)) {
      const group = document.createElement("details");
      const summary = document.createElement("summary");
      const warnings = notices.filter(n => n.tone === "warning").length;
      summary.textContent = "Nhắc việc theo lớp và bữa (" + notices.length + ")" +
        (warnings ? " · " + warnings + " lượt quá giờ chốt" : "");
      group.append(summary, ...box.children);
      box.append(group);
    }
    box.querySelectorAll("[data-notice]").forEach(button => button.onclick = async () => {
      const action = notices[button.dataset.notice].action;
      button.disabled = true;
      try {
        const result = await runAction(action.key, action.data);
        await finish(action.label + " · đã ghi" + (result.id != null ? " #" + result.id : "") + ".");
      } catch (error) {
        message(error.message, true);
        button.disabled = false;
      }
    });
  }

  const rowActions = {
    account_follow_up:{account_state:"*"}, accounts:{account_state:"Hoạt động|Khóa"}, grants:{revoke:"*"},
    subsystems:{subsystem_revoke:"Có hiệu lực"},
    catalog:{catalog_submit:"Nháp",catalog_approve:"Chờ duyệt",catalog_end:"Đã duyệt",catalog_cancel:"Nháp"},
    fees:{catalog_submit:"Nháp",catalog_approve:"Chờ duyệt",catalog_end:"Đã duyệt",catalog_cancel:"Nháp"},
    classes:{class_approve:"Chờ duyệt",class_cancel:"Chờ duyệt",class_end:"Hoạt động",class_revise:"Hoạt động|Ngừng"},
    waivers:{waiver_decide:"Chờ duyệt",waiver_revoke:"Đã duyệt"}, intakes:{intake_decide:"Chờ duyệt"},
    history:{birthdate_decide:"Chờ duyệt",guardian_main_decide:"Chờ duyệt"},
    children:{child_edit:"*"}, contacts:{contact_edit:"*"}, papers:{paper_edit:"*"},
    guardians:{guardian_edit:"*",guardian_main_request:"*"},
    authorizations:{authorization_revoke:"*",authorization_replace:"*"},
    care:{care_confirm:"Chờ xác nhận",care_reject:"Chờ xác nhận",care_end:"Đã xác nhận"},
    staff:{staff_edit:"*"}, credentials:{credential_edit:"*"}, staff_papers:{staff_paper_edit:"*"},
    moves:{placement_decide:"Chờ duyệt"}, openings:{opening_submit:"Nháp",opening_decide:"Chờ duyệt"},
    opening_lines:{opening_line:"Nháp"},
    changes:{staff_confirm:"Chờ xác nhận"}, plans:{plan_submit:"Nháp",plan_decide:"Chờ duyệt"},
    schedule:{assignment_edit:"Nháp",substitute_decide:"Chờ duyệt"}, leave:{leave_decide:"Chờ duyệt"},
    arrivals:{cancel:"Hợp lệ"}, departures:{cancel:"Hợp lệ",cancel_decide:"Chờ duyệt hủy"},
    late_pickup:{late_pickup_note:"*"}, requests:{pickup_verify:"Chờ xác minh",pickup_decide:"Chờ duyệt"}, absences:{absence_cancel:"Đã ghi"},
    attendance:{attendance_request:"*"}, adjustments:{attendance_decide:"Chờ duyệt"}, menu:{menu_submit:"Nháp",menu_decide:"Chờ duyệt",announce:"Đã duyệt"},
    adjust:{meal_confirm:"Chờ xác nhận"}, bill:{bill_submit:"Nháp",bill_decide:"Chờ duyệt",bill_publish:"Đã duyệt",reconcile:"Nháp"},
    meals:{dish_edit:"Nháp"}, periods:{period_edit:"Đang mở",period_close:"Đang mở"},
    vouchers:{voucher_decide:"Chờ duyệt"}, inbox:{report_decide:"Đã gửi"}, mine:{report_send:"Nháp"},
  };
  const principalQueues = {
    "01":[["account_follow_up","account_state","Tài khoản cần đối chiếu"]],
    "02":[["catalog","catalog_approve","Mục danh mục"],["fees","catalog_approve","Biểu phí"],["classes","class_approve","Hiệu lực lớp"],
      ["waivers","waiver_decide","Đơn miễn giảm"]],
    "04":[["intakes","intake_decide","Tiếp nhận trẻ"],["history","birthdate_decide","Sửa ngày sinh","ngay_sinh"],
      ["history","guardian_main_decide","Đổi giám hộ chính","chinh"],["care","care_confirm","Lưu ý chăm sóc"]],
    "05":[["moves","placement_decide","Xếp lớp và biến động"],["openings","opening_decide","Mở lớp năm học"]],
    "06":[["changes","staff_confirm","Biến động nhân sự"]],
    "07":[["plans","plan_decide","Phương án phân công"],["schedule","substitute_decide","Dạy thay"],
      ["leave","leave_decide","Đơn nghỉ ngắn"]],
    "08":[["requests","pickup_decide","Nhận trẻ hộ"],["departures","cancel_decide","Hủy lượt trả"]],
    "09":[["adjustments","attendance_decide","Điều chỉnh điểm danh"]],
    "10":[["menu","menu_decide","Duyệt thực đơn"]],
    "12":[["bill","bill_decide","Duyệt bảng thu"]],
    "13":[["vouchers","voucher_decide","Quyết định và hạch toán"]],
    "14":[["inbox","report_decide","Duyệt báo cáo"]],
  };
  const recordStatus = (key, row) => (key === "changes" ? row.ket_qua : null) ||
    row.trang_thai || row.quyet_dinh || row.ket_qua || (key === "staff" ? "Đang công tác" : "");
  function displayStatus(key, row) {
    const status = recordStatus(key, row);
    if (key === "config" && row.tu_ngay) return row.tu_ngay > day ? "Sắp áp dụng" : activeOnDay(row) ? "Đang áp dụng" : "Hết hiệu lực";
    if (["catalog","fees","classes"].includes(key)) {
      if (status === "Ngừng" || row.hieu_luc === "Hết hiệu lực") return "Ngừng áp dụng";
      if (["Đã duyệt","Hoạt động"].includes(status)) return row.tu_ngay > day ? "Sắp áp dụng" : "Đang áp dụng";
    }
    if (key === "debts" && screen === "13") {
      const debts = panelRows("debts").filter(item => inPeriod(item) && isPayable(item) && item.ma === row.ma);
      const due = sum(debts,"con_no");
      if (panelRows("credit").some(item => item.ma === row.ma && item.du_con_lai > 0)) return "Có số dư";
      if (due <= 0) return "Đã hoàn thành";
      return due < sum(debts,"phai_thu") ? "Nộp một phần" : "Chưa nộp";
    }
    if (key === "batches") {
      if (panelRows("delivery").some(item => item.bangChot === row.id)) return "Đã nhận";
      if (panelRows("pending").some(item => item.id === row.id)) return "Đang giao";
    }
    return status;
  }
  function principalQueue(key) {
    return (principalQueues[screen] || []).flatMap(([source, action, kind, field]) => {
      if ((key && source !== key) || !can(action)) return [];
      const panel = data.panels.find(p => p.key === source);
      const statuses = rowActions[source]?.[action];
      if (!panel || !statuses) return [];
      return panel.rows.filter(row =>
        (statuses === "*" || statuses.split("|").includes(recordStatus(source, row))) &&
        (!field || row.truong === field)).map(row => ({panel,row,kind}));
    });
  }
  const handoffTabs = [
    { title:"Đón", keys:["checkin","arrivals"] },
    { title:"Trả", keys:["checkout","departures","recipients","late_pickup","requests"] },
    { title:"Báo nghỉ", keys:["absences"] }, { title:"Tra cứu", keys:["roster"] },
  ];

  // Màu trạng thái theo bảng ở docs/design/design-system.md mục 4. Chữ luôn đi kèm màu.
  const toneWords = [
    ["danger", /^(Từ chối|Quá hạn|Vắng không phép|Không đủ điều kiện)/],
    ["locked", /^(Khóa|Thu hồi)/],
    ["warning", /^(Cần |Yêu cầu bổ sung|Chênh lệch|Treo|Đến muộn|Trả muộn|Thiếu|Sắp hết hạn|Còn nợ|Vắng có phép|Báo nghỉ|Nghỉ|Bảo lưu|Thôi học|Tạm nghỉ)/],
    ["pending", /^(Chờ|Đang chờ)/],
    ["success", /^(Đã (duyệt|đón|trả|chốt|bàn giao|phát hành|đối soát|ghi|xác nhận|gửi duyệt xong)|Hoạt động|Có hiệu lực|Đang học|Có mặt|Khớp|Hợp lệ|Đang áp dụng)/],
    ["info", /^(Đã gửi|Đã thông báo|Sắp áp dụng|Tái nhập|Dạy thay|Dư có|Mở$|Đang cập nhật|Đang mở)/],
  ];
  const toneFor = (text) => (toneWords.find(([, pattern]) => pattern.test(String(text || ""))) || ["neutral"])[0];
  const tabActions = {
    "01": {accounts:["account"]},
    "02": {catalog:["catalog"], classes:["class"], waivers:["waiver"]},
    "03": {config:["config"]},
    "04": {care:["care"]},
    "07": {schedule:["leave"], leave:["leave"]},
    "10": {menu:["menu"], feedback:["meal_feedback"]},
    "11": {adjust:["meal_adjust"]},
    "12": {periods:["period_add"], bill:["bill"]},
    "13": {overdue:["debt_reminder"], receipts:["receipt"], credit:["credit"], vouchers:["voucher"]},
    "14": {mine:["report"]},
  };
  const nestedPanels = {
    "07": ["staffing_coverage"],
    "09": ["long_leave"],
    "10": ["children"],
    "11": ["details", "delivery", "pending"],
    "12": ["credit"],
    "13": ["allocations", "credit_uses"],
    "14": ["snapshots", "sources", "reviews", "report_plan", "report_periods", "report_notes", "report_files", "report_lines"],
  };

  // Danh sách đón mở sẵn ở trẻ chưa đón (UC-08 bước 2), các bảng khác hiện đủ.
  const NOT_ARRIVED = "Chưa đón";
  const openingStatus = () => panelKey === "checkin" && !workLayout() ? NOT_ARRIVED : "";

  function resetFilters(status = "") {
    statusFilter = status;
    outstanding = waitingOnly = false;
    facet = facetValue = reportPeriodFilter = reportDeptFilter = reportFormFilter = "";
    delete $("api-facets").dataset.signature;
    $("api-profile-flag").value = "";
    $("api-search").value = "";
    justSaved.clear();
  }

  const profileStatus = () => $("api-status").disabled ? "" : $("api-status").value;
  const filtering = () => Boolean($("api-search").value.trim() || statusFilter || facetValue || $("api-profile-flag").value ||
    profileStatus() || waitingOnly || outstanding || reportPeriodFilter || reportDeptFilter || reportFormFilter);

  function clearFilters() {
    const reload = profileStatus();
    resetFilters();
    if (reload) {
      $("api-status").value = "";
      return $("api-status").onchange();
    }
    drawTable();
    $("api-search").focus();
  }

  // Phân biệt chưa có dữ liệu với không có kết quả do đang lọc.
  function emptyText(otherPeriods) {
    if (filtering()) return "Không có mục nào khớp. Xóa ô tìm kiếm hoặc đổi bộ lọc để xem thêm.";
    if (pendingOnly) return "Không còn việc nào chờ xử lý.";
    if (otherPeriods) return "Chưa có dữ liệu trong kỳ thu đang chọn.";
    return group ? "Chưa có dữ liệu của lớp đang chọn." : "Chưa có dữ liệu.";
  }

  // Hướng dẫn dựa trên dữ liệu của thẻ đang mở và các thao tác máy chủ cho phép.
  function drawGuide(panel) {
    const key = panel.key;
    const guide = $("api-guide");
    const waiting = (source,status) => panelRows(source).filter(r=>recordStatus(source,r)===status).length;
    const tips = {
      accounts:["Cấp quyền riêng","Chọn tài khoản đang hoạt động. Kiểm tra lớp và thời hạn trước khi cấp quyền.", "grants","Xem quyền đã cấp"],
      grants:["Quyền có thời hạn","Chỉ cấp quyền trong thời gian người được giao nhiệm vụ cần sử dụng.", "accounts","Kiểm tra tài khoản"],
      classes:["Chỉ tiêu lớp","Đối chiếu năm học và nhóm tuổi. Chỉ tiêu mới cần được duyệt trước khi áp dụng."],
      fees:["Biểu phí","Kiểm tra ngày bắt đầu áp dụng và các mức phí đã duyệt trước khi lập bảng thu."],
      waivers:["Miễn giảm học phí","Kiểm tra trẻ, kỳ áp dụng và mức miễn giảm của từng đơn."],
      catalog:["Danh mục dùng chung","Mở từng mục để xem thời hạn áp dụng và các thay đổi cần duyệt."],
      config:["Mốc giờ trong ngày","Kiểm tra giờ đón, bàn giao, chốt điểm danh và trả trẻ.", "holidays","Xem lịch nghỉ"],
      holidays:["Lịch nghỉ","Đối chiếu ngày nghỉ đã duyệt trước khi thay đổi lịch học."],
      intakes:["Tiếp nhận trẻ","Lưu nháp để bổ sung giấy tờ. Khi hồ sơ đầy đủ, mở lại để trình duyệt.", "children","Tra hồ sơ trẻ"],
      children:["Chăm sóc trẻ","Mở hồ sơ để kiểm tra người giám hộ, liên hệ và lưu ý chăm sóc."],
      unassigned:["Chọn lớp cho trẻ","Đối chiếu số chỗ còn trống vào ngày dự kiến đi học.", "roster","Kiểm tra sĩ số"],
      openings:["Chuẩn bị năm học","Kiểm tra danh sách chuyển lớp và giáo viên chủ nhiệm trước khi trình duyệt."],
      staff:["Hồ sơ nhân sự","Mở hồ sơ để xem văn bằng, giấy tờ hoặc thay đổi công tác.", "staff_follow_up","Kiểm tra giấy tờ"],
      staff_follow_up:["Giấy tờ cần xử lý","Đối chiếu từng giấy tờ với hồ sơ nhân viên.", "staff","Mở hồ sơ nhân sự"],
      plans:["Lập lịch dạy","Tạo phương án, thêm giáo viên theo lớp và ca, sau đó trình duyệt.", "schedule","Đối chiếu lịch"],
      schedule:role.startsWith("gv") ? ["Lịch của bạn","Kiểm tra ca dạy trước khi gửi đơn nghỉ.", "leave","Xem đơn nghỉ"] :
        ["Lịch theo lớp","Kiểm tra ca trống và thời gian nghỉ trước khi xếp người dạy thay."],
      checkout:["Trả trẻ","Đối chiếu người nhận trước khi ghi trả. Nếu người nhận chưa được đăng ký, kiểm tra yêu cầu nhận hộ.","requests","Xem yêu cầu nhận hộ"],
      absences:["Báo nghỉ","Kiểm tra các ngày nghỉ đã ghi trước khi thêm thông báo mới."],
      menu:role==="bep" ? ["Lập thực đơn","Thêm bữa vào bản nháp rồi kiểm tra cả tuần trước khi trình duyệt.","meals","Xem từng bữa"] : null,
      batches:role==="bep" ? ["Giao suất ăn","Đối chiếu đề nghị tăng, giảm trước khi ghi số suất đã giao.","adjust","Xem điều chỉnh"] : null,
      bill:role==="kt" ? ["Lập bảng thu","Chọn kỳ đang mở, kiểm tra tiền ăn và miễn giảm trước khi trình duyệt.","periods","Kiểm tra kỳ thu"] : null,
      reconcile:["Đối soát tiền ăn","So sánh ngày đi học với số tiền đã tạm thu.","bill","Về bảng thu"],
      debts:["Công nợ",outstanding ? "Chỉ hiện khoản còn nợ. Xóa lọc để xem cả khoản đã thanh toán." :
        role==="kt" ? "Chọn khoản còn nợ để ghi thu. Hệ thống phân bổ cho các khoản cũ trước." : "Kiểm tra số còn nợ theo từng kỳ thu.","receipts","Tra biên lai"],
      overdue:["Nợ quá hạn","Gồm mọi kỳ thu đã qua hạn nộp mà còn nợ. Xuất tệp để nhắc, rồi ghi lại từng lần nhắc.","reminders","Xem lịch sử nhắc"],
      receipts:["Biên lai","Chọn biên lai để in hoặc xem cách phân bổ khoản thu.", "credit","Xem số dư"],
      mine:["Nộp báo cáo","Mở bản nháp, kiểm tra số liệu và chọn gửi. Nếu cần bổ sung, hãy đọc phản hồi trước khi lập phiên mới."],
      school:["Báo cáo toàn trường","Chọn kỳ và bộ phận để đối chiếu số đã duyệt với kế hoạch."],
      decision_queue:["Chờ duyệt","Mở từng hồ sơ để đối chiếu trước khi quyết định."],
    };
    let tip=tips[key];
    if (key==="decision_queue" && !principalQueue().length) tip=["Đã xử lý hết","Bạn có thể tra cứu các hồ sơ đã xử lý trong danh sách bên cạnh."];
    if (key==="staff" && panelRows("staff_follow_up").length) tip[0]=panelRows("staff_follow_up").length+" giấy tờ cần kiểm tra";
    if (key==="intakes" && waiting("intakes","Nháp")) tip[0]=waiting("intakes","Nháp")+" hồ sơ nháp";
    if (key==="unassigned" && panelRows("rollup").length) {
      const room=panelRows("rollup").filter(r=>r.chi_tieu>r.si_so);
      tip[0]=room.length ? room.length+" lớp còn chỗ" : "Chưa có lớp còn chỗ";
      tip[1]=room.length ? room.map(r=>"Lớp "+r.ma+" còn "+(r.chi_tieu-r.si_so)+" chỗ").join(" · ") :
        "Kiểm tra ngày hiệu lực và chỉ tiêu trước khi xếp lớp.";
    }
    if (key==="bill" && role==="kt" && !billable())
      tip=["Chưa thể lập bảng",selectedPeriod==="*" ? "Chưa có kỳ thu nào đang mở." : "Kỳ đang xem đã đóng. Hãy chọn kỳ thu khác.","periods","Xem kỳ thu"];
    if (key==="batches" && teacherMeals() && !data.notices.some(n=>n.action?.key==="meal_count")) {
      const left=data.panels.find(p=>p.key==="meals")?.schedule?.filter(r=>!r.bang_chot) || [];
      tip=left.length ? ["Chưa đến lúc chốt","Xem mốc giờ của từng bữa bên trên."] :
        panelRows("batches").length ? ["Đã chốt suất","Nếu số trẻ ăn thay đổi, mở bảng chốt để kiểm tra điều kiện điều chỉnh.","adjust","Xem đề nghị"] :
          ["Chưa có bữa để chốt","Kiểm tra thực đơn đã duyệt và lớp được phân công trong ngày."];
    }
    if (key==="checkout" && !panel.rows.some(r=>r.trang_thai==="Đã đón"))
      tip=["Không có trẻ đang ở lớp","Chỉ có thể ghi trả sau khi có lượt đón hợp lệ.","checkin","Kiểm tra lượt đón"];
    guide.hidden=!tip;
    if (!tip) return;
    const [title,text,target,label]=tip;
    const jump=target && data.panels.some(p=>p.key===target);
    guide.innerHTML='<div>'+(title === officePanelTitle(panel) ? "" : '<strong>'+esc(title)+'</strong> ')+esc(text)+'</div>'+
      (jump ? '<button type="button">'+esc(label)+'</button>' : "");
    if (jump) guide.querySelector("button").onclick=()=>{if(pickPanel(target)) $("api-title").focus();};
  }

  function detailGuidance(key,row) {
    const status=recordStatus(key,row);
    if (key==="accounts" && row.ten_dang_nhap===demo.username) return "Bạn không thể tự khóa tài khoản đang sử dụng.";
    if (key==="grants" && row.luc_thu_hoi) return "Quyền này đã được thu hồi. Nếu cần, hãy cấp quyền mới.";
    if (key==="intakes" && row.con_thieu) return "Cần bổ sung trước khi trình duyệt · "+row.con_thieu;
    if (key==="bill" && role==="kt" && status==="Chờ duyệt") return "Chỉ phát hành bảng thu sau khi ban giám hiệu duyệt.";
    if (key==="periods" && row.bang_chua_hoan_tat) return "Chưa thể đóng kỳ vì còn bảng nháp hoặc bảng chờ duyệt.";
    if (key==="debts" && screen==="13" && row.con_no<=0) return "Khoản này đã thanh toán đủ. Xem biên lai để kiểm tra khoản thu.";
    if (key==="batches") {
      if (panelRows("delivery").some(r=>r.bangChot===row.id)) return "Lớp đã xác nhận thực nhận. Không ghi giao lần nữa.";
      if (panelRows("pending").some(r=>r.id===row.id)) return "Bếp đã giao. Lớp cần xác nhận số suất thực nhận.";
      if (panelRows("adjust").some(r=>r.bangChot===row.id && r.trang_thai==="Chờ xác nhận")) return "Bếp cần xác nhận đề nghị điều chỉnh trước khi giao.";
    }
    if (key==="mine" && status==="Đã gửi") return "Báo cáo đang chờ duyệt. Kiểm tra phản hồi trước khi lập phiên mới.";
    if (key==="menu" && status==="Đã duyệt" && role==="bep") return "Để thay đổi món, hãy lập phiên mới của tuần này.";
    if (["Chờ duyệt","Chờ xác nhận"].includes(status) && !principalLayout()) return "Hồ sơ đã gửi. Hãy kiểm tra kết quả xử lý trước khi gửi thêm.";
    return "";
  }

  function afterSave(saved,warning) {
    const key=saved?.key;
    const destinations={
      account:["01","accounts","Xem tài khoản"], grant:["01","grants","Kiểm tra thời hạn"],
      config:["03","config","Kiểm tra giờ áp dụng"],catalog:["02",panelKey,"Xem bản nháp"],
      intake:["04","intakes","Mở lại hồ sơ"], intake_submit:["04","intakes","Theo dõi duyệt"],
      intake_decide:["05","unassigned","Kiểm tra xếp lớp"],placement:["05","moves","Xem đề nghị xếp lớp"],
      staff:["06","staff","Bổ sung giấy tờ"],staff_change:["06","changes","Theo dõi thay đổi"],
      plan:["07","plans","Thêm phân công"], assignment:["07","schedule","Kiểm tra lịch"],
      leave:["07","leave","Theo dõi đơn nghỉ"],trip:["09","attendance","Kiểm tra điểm danh"],
      group_arrival:["09","attendance","Kiểm tra điểm danh"],group_departure:["08","departures","Xem lượt trả"],absence:["08","absences","Xem ngày nghỉ"],
      pickup_request:["08","requests","Theo dõi nhận hộ"],lock:["11","batches","Kiểm tra suất ăn"],
      attendance_request:["09","adjustments","Theo dõi đề nghị"], menu:["10","menu","Thêm bữa ăn"],
      meal:["10","menu","Kiểm tra thực đơn"],menu_submit:["10","menu","Theo dõi duyệt"],
      meal_count:["11","batches","Kiểm tra bảng chốt"],meal_send:["11","batches","Theo dõi thực nhận"],
      meal_adjust:["11","adjust","Xem đề nghị"], bill:["12","bill","Kiểm tra bảng thu"],
      reconcile:["12","bill","Kiểm tra trước khi trình"],bill_publish:["13","debts","Xem công nợ"],
      receipt:["13","receipts","Xem và in biên lai"],credit:["13","debts","Kiểm tra công nợ"],debt_reminder:["13","reminders","Xem lịch sử nhắc"],
      voucher:["13","vouchers","Theo dõi chứng từ"],report:["14","mine","Kiểm tra bản nháp"],
      report_edit:["14","mine","Xem phiên vừa lưu"],report_send:["14","mine","Theo dõi duyệt"],
    };
    const [target,tab,label]=destinations[key] || [screen,panelKey,"Xem danh sách"];
    const id=saved?.result.id;
    const own=screen===target && data.panels.some(p=>p.key===tab);
    const direct=own && ["account","grant","intake","intake_submit","staff","plan","menu","meal_count","bill","receipt","report","report_edit"]
      .includes(key) && id!=null && panelRows(tab).some(r=>r.id===id);
    workday.remember(screen,own ? tab : saved?.panel || panelKey,direct ? id : null,
      key === "meal_count" ? "Đã chốt số suất ăn" : data.actions.find(a=>a.key===key)?.title || "Đã cập nhật",selectedPeriod);
    const box=$("api-message");
    if (!warning) box.className="notice success work-success";
    if (!warning && demo.screens[target]?.roles.includes(role)) {
      const next=document.createElement("a");
      next.className="daily-link";
      next.textContent=label;
      next.href=href(target,{tab,...(direct?{record:id,detail:"1"}:{}),...(group && ["08","09","11"].includes(target)?{group}:{}),
        ...(selectedPeriod && ["12","13"].includes(target)?{period:selectedPeriod}:{})});
      box.append(" ",next);
    }
    box.focus();
  }

  const searches = new Map();
  function pickPanel(key, shortcut) {
    if (key !== panelKey && picked.size &&
        !confirm("Đổi danh sách sẽ bỏ chọn " + picked.size + " trẻ. Tiếp tục?")) return false;
    if (key !== panelKey) picked.clear();
    searches.set(panelKey, $("api-search").value);
    panelKey = key;
    pendingOnly = false;
    outstanding = waitingOnly = false;
    currentRecord = null;
    resetFilters(shortcut ? shortcut.status || "" : openingStatus());
    $("api-profile-flag").value = shortcut?.flag || "";
    $("api-search").value = shortcut ? "" : searches.get(key) || "";
    drawTable();
    return true;
  }

  const tableLabels = {
    accounts:["Nhân viên","Tài khoản và vai trò"], grants:["Người được cấp quyền","Phạm vi và thời hạn"],
    classes:["Lớp","Nhóm tuổi và chỉ tiêu"], fees:["Khoản thu","Mức thu và thời hạn"],
    waivers:["Trẻ được miễn giảm","Kỳ và mức miễn giảm"], catalog:["Danh mục","Giá trị áp dụng"],
    config:["Phiên cấu hình","Ngày áp dụng và giờ chốt"], holidays:["Ngày nghỉ","Thời gian nghỉ"],
    intakes:["Họ tên trẻ","Thông tin tiếp nhận"], children:["Họ tên trẻ","Lớp và ngày sinh"],
    guardians:["Người giám hộ","Quan hệ và liên hệ"], unassigned:["Trẻ chờ xếp lớp","Ngày dự kiến"],
    roster:["Họ tên trẻ","Thông tin lớp"], staff:["Nhân viên","Thông tin công tác"],
    schedule:["Lớp và giáo viên","Phân công"], absences:["Trẻ nghỉ học","Thông tin nghỉ"],
    attendance:["Họ tên trẻ","Kết quả điểm danh"], period_status:["Lớp","Kỳ và việc còn lại"], adjustments:["Đề nghị điều chỉnh","Nội dung thay đổi"],
    menu:["Tuần thực đơn","Thông báo"], meals:["Ngày và bữa","Món ăn"],
    batches:["Lớp và bữa","Số suất ăn"], bill:["Họ tên trẻ","Kỳ và khoản thu"],
    debts:["Họ tên trẻ","Kỳ và số tiền"], overdue:["Họ tên trẻ","Số tiền và hạn nộp"], receipts:["Biên lai","Thông tin thu tiền"],
    mine:["Báo cáo của tôi","Kỳ báo cáo"], inbox:["Báo cáo gửi đến","Đơn vị và kỳ báo cáo"],
    school:["Báo cáo toàn trường","Phạm vi tổng hợp"]
  };

  function drawTable() {
    if (!data) return;
    const principal = principalLayout();
    const queue = principal && panelKey === "decision_queue";
    const records = queue ? principalQueue() : [];
    const panel = queue ? {key:panelKey, title:principal.tabs[panelKey], rows:[]} :
      data.panels.find(p => p.key === panelKey);
    if (!panel) return;
    $("api-head").closest("table").classList.toggle("handoff-roster", Boolean(panel.exportAs && !workLayout()));
    drawGuide(panel);
    const showStatus = screen === "04" && !role.startsWith("gv") && (!principal || panelKey === "children");
    $("api-status-label").hidden = !showStatus;
    $("api-status").disabled = !showStatus;
    if (dailyTeacher() && data.groups.length === 1) {
      $("api-group-label").hidden = $("api-group").disabled = true;
    }
    // Danh sách nợ quá hạn gồm mọi kỳ, lọc kỳ bằng cột Kỳ thu của bảng.
    if (screen === "13") $("api-period-label").hidden = $("api-period").disabled = panelKey === "overdue" || !$("api-period").options.length;
    $("api-context-filters").hidden = ["api-group","api-period","api-status"].every(id => $(id).disabled);
    const office = workLayout();
    const activeTab = handoffTabs.find(tab => tab.keys.includes(panelKey));
    if (screen === "08" && !office) {
      $("api-main-tabs").hidden = false;
      $("api-main-tabs").innerHTML = handoffTabs.map(tab => '<button type="button" data-key="' + tab.keys[0] +
        '" aria-pressed="' + (tab === activeTab) + '">' + tab.title + '</button>').join("");
      $("api-main-tabs").querySelectorAll("button").forEach(button => button.onclick = () => {
        if (button.getAttribute("aria-pressed") === "true") return;
        if (!pickPanel(button.dataset.key)) return;
        $("api-main-tabs").querySelector('[aria-pressed="true"]').focus();
      });
    }
    $("api-records").classList.toggle("attendance-history", screen === "09" && ["days","period"].includes(panel.key));
    $("api-records").classList.toggle("daily-list", dailyTeacher() && panel.key === "attendance");
    $("api-search").placeholder = ({"04":"Tên hoặc mã trẻ", "06":"Tên hoặc mã nhân viên", "08":"Tên hoặc mã trẻ",
      "13":"Tên trẻ, mã hoặc số tiền"})[screen] || "Nhập từ khóa";
    const teacherProfiles = screen === "04" && role.startsWith("gv");
    $("api-profile-flag-label").hidden = screen !== "04" || panelKey !== "children";
    const nested = nestedPanels[screen] || [];
    const panels = office ? Object.entries(office.tabs).flatMap(([key,title]) =>
      data.panels.some(p => p.key === key) || (principal && key === "decision_queue") ? [{key,title}] : []) :
      screen === "08" ? data.panels.filter(p => activeTab?.keys.includes(p.key)) :
      teacherProfiles ? data.panels.filter(p => ["children","care"].includes(p.key)) :
        teacherMeals() ? data.panels.filter(p => teacherMealPanels.includes(p.key)) :
          data.panels.filter(p => !nested.includes(p.key));
    const lookup = office?.lookup ? data.panels.filter(p => {
      if (billingWork()) return (panelKey === "reconcile" || billingLayout.lookupPanels.includes(panelKey)) &&
        billingLayout.lookupPanels.includes(p.key);
      return !Object.hasOwn(office.tabs, p.key) && !nested.includes(p.key) && (!p.exportAs || p.key === panelKey);
    }) : [];
    $("api-tabs").hidden = panels.length <= 1 && !lookup.length;
    $("api-tabs").innerHTML = panels.map(p => '<button type="button" data-panel="' + esc(p.key) +
      '" aria-pressed="' + (p.key === panelKey) + '">' + esc(office?.tabs[p.key] || p.title) + "</button>").join("") +
      (lookup.length ? '<select id="api-office-lookup" aria-label="' + esc(office.lookup) + '">' +
        '<option value="">' + esc(office.lookup) + '</option>' + lookup.map(p =>
          '<option value="' + esc(p.key) + '"' + (p.key === panelKey ? " selected" : "") + '>' +
          esc(officePanelTitle(p)) + '</option>').join("") + '</select>' : "");
    $("api-tabs").querySelectorAll("[data-panel]").forEach(button => button.onclick = () => {
      if (panelKey === button.dataset.panel) return;
      if (!pickPanel(button.dataset.panel)) return;
      $("api-tabs").querySelector('[aria-pressed="true"]').focus();
    });
    if ($("api-office-lookup")) $("api-office-lookup").onchange = (event) => {
      if (!event.target.value) return;
      pickPanel(event.target.value);
      $("api-office-lookup").focus();
    };
    const allowedActions = tabActions[screen]?.[panelKey] || [];
    const actions = data.actions.filter(action => allowedActions.includes(action.key));
    const primary = office && data.actions.find(action => action.key === office.primary?.[panelKey]);
    const officeButton = $("api-office-primary");
    const holidayLink = screen === "03" && panelKey === "holidays";
    officeButton.hidden = !primary && !holidayLink;
    officeButton.disabled = primary?.key==="bill" && !billable();
    officeButton.textContent = holidayLink ? "Lập lịch nghỉ theo khoảng ngày" : primary ? officeActionTitle(primary) : "";
    officeButton.onclick = primary ? () => {
      if (primary.key === "intake") return openIntake();
      const defaults = {
        config: {...currentConfig(), tu_ngay:offsetDay(day, 1)},
        placement: {loai:"Xếp mới"},
        catalog: {loai:panelKey === "fees" ? "Biểu phí" : ""},
        bill: {ky:panelRows("periods").find(row => row.ma === selectedPeriod && row.dang_mo === 1)?.id},
      };
      openAction(primary, defaults[primary.key] || {});
    } : holidayLink ? () => { location.href = href("02",{tab:"catalog",holiday:"1"}); } : null;
    const singleAction = !office && actions.length === 1 ? actions[0] : null;
    const directAction = $("api-single-action");
    directAction.hidden = !singleAction;
    directAction.textContent = singleAction ? officeActionTitle(singleAction) : "";
    directAction.onclick = singleAction ? () => openAction(singleAction) : null;
    $("api-actions-label").hidden = Boolean(office) || !actions.length || Boolean(singleAction);
    $("api-imports").hidden = Boolean(office && !office.imports?.includes(panelKey));
    $("api-actions").innerHTML = '<option value="">Chọn việc cần làm</option>' +
      actions.map(a => '<option value="' + esc(a.key) + '">' + esc(a.title) + "</option>").join("");
    if (teacherMeals()) {
      const count = data.actions.find(a => a.key === "meal_count");
      const button = $("api-meal-count");
      const due = data.notices.filter(n=>n.action?.key==="meal_count");
      button.hidden = panelKey !== "batches" || !count || !due.length;
      button.onclick = () => {
        if (due.length === 1) return openAction(count,due[0].action.data,"Chốt số suất ăn");
        showDrawer("Chọn lớp và bữa cần chốt",due.map((n,i)=>
          '<button type="button" data-due="'+i+'">'+esc(n.action.label)+'</button>').join(""),false);
        $("api-fields").querySelectorAll("[data-due]").forEach(b=>b.onclick=()=>
          openAction(count,due[b.dataset.due].action.data,"Chốt số suất ăn"));
      };
      drawNotices();
    }
    const pendingFilter = $("api-queue-filter");
    pendingFilter.hidden = !pendingOnly || Boolean(queue);
    pendingFilter.querySelector("button").onclick = () => {
      pendingOnly = false;
      drawTable();
      ($("api-office-lookup") || $("api-tabs").querySelector('[aria-pressed="true"]') || $("api-search")).focus();
    };
    const facetKeys = ["lop","loai","loai_nhan_su","chuc_danh","vai_tro_co_ban",
      "ca","vai_tro","phuong_thuc","doi_chieu","bua","bo_phan","ky"];
    const keys = ["01","02","05","06","07","11","13"].includes(screen)
      ? facetKeys.filter(key => panel.rows.some(row => row[key] != null)) : [];
    const values = [...new Set(panel.rows.map(row => row[facet]).filter(value => value != null))].sort();
    const selectOptions = options => options.map(option =>
      '<option value="' + esc(option) + '">' + esc(facetKeys.includes(option) ? officeLabel(option) :
        facet === "vai_tro_co_ban" ? officeValue(facet,option) : format(option)) + '</option>').join("");
    const controls = $("api-facets");
    if (screen === "14") {
      $("api-search").placeholder = "Tìm mã, tên báo cáo, chỉ tiêu...";
      const sourceRows = queue ? records.map(item => item.row) : panel.rows;
      const periods = [...new Set([...sourceRows, ...panelRows("report_periods")].map(r => r.ky).filter(Boolean))].sort().reverse();
      const depts = [...new Set(sourceRows.map(r => r.bo_phan).filter(Boolean))].sort();
      const forms = [...new Set(sourceRows.map(r => r.hinh_thuc).filter(Boolean))].sort();
      if (!periods.includes(reportPeriodFilter)) reportPeriodFilter = "";
      if (!depts.includes(reportDeptFilter)) reportDeptFilter = "";
      if (!forms.includes(reportFormFilter)) reportFormFilter = "";
      const sig14 = JSON.stringify([panel.key, periods, depts, forms]);
      if (controls.dataset.signature !== sig14) {
        controls.dataset.signature = sig14;
        controls.innerHTML =
          (periods.length ? '<label>Kỳ <select id="api-report-period"><option value="">Tất cả kỳ</option>' +
            periods.map(p => `<option value="${esc(p)}">${esc(format(p))}</option>`).join("") + '</select></label>' : "") +
          (depts.length ? '<label>Bộ phận <select id="api-report-dept"><option value="">Tất cả bộ phận</option>' +
            depts.map(d => `<option value="${esc(d)}">${esc(d)}</option>`).join("") + '</select></label>' : "") +
          (forms.length ? '<label>Hình thức <select id="api-report-form"><option value="">Tất cả hình thức</option>' +
            forms.map(f => `<option value="${esc(f)}">${esc(f)}</option>`).join("") + '</select></label>' : "");
        if ($("api-report-period")) $("api-report-period").onchange = e => { reportPeriodFilter = e.target.value; drawTable(); };
        if ($("api-report-dept")) $("api-report-dept").onchange = e => { reportDeptFilter = e.target.value; drawTable(); };
        if ($("api-report-form")) $("api-report-form").onchange = e => { reportFormFilter = e.target.value; drawTable(); };
      }
      if ($("api-report-period")) $("api-report-period").value = reportPeriodFilter;
      if ($("api-report-dept")) $("api-report-dept").value = reportDeptFilter;
      if ($("api-report-form")) $("api-report-form").value = reportFormFilter;
      drawReportPlan();
    } else {
      const signature = JSON.stringify([panel.key, keys, facet, values]);
      if (controls.dataset.signature !== signature) {
        controls.dataset.signature = signature;
        controls.innerHTML = keys.length ? '<label>Lọc theo <select id="api-facet"><option value="">Chọn cột</option>' +
          selectOptions(keys) + '</select></label>' + (facet ?
          '<label>Giá trị <select id="api-facet-value"><option value="">Tất cả</option>' + selectOptions(values) +
          '</select></label>' : "") : "";
        if ($("api-facet")) {
          $("api-facet").value = facet;
          $("api-facet").onchange = event => { facet = event.target.value; facetValue = ""; drawTable(); };
        }
        if ($("api-facet-value")) {
          $("api-facet-value").value = facetValue;
          $("api-facet-value").onchange = event => { facetValue = event.target.value; drawTable(); };
        }
      }
    }
    $("api-selection").hidden = true;
    const visibleRows = pendingOnly && !queue ?
      [...new Set((panel.key === "catalog" ? [...principalQueue("catalog"), ...principalQueue("fees")] : principalQueue(panel.key))
        .map(item => item.row))] : panel.rows;
    let periodRows = visibleRows;
    if (["12","13"].includes(screen) && ["bill","debts"].includes(panel.key)) {
      periodRows = visibleRows.filter(row => inPeriod(row) && (screen !== "13" || isPayable(row)));
    } else if (screen === "12" && ["reconcile","basis"].includes(panel.key)) {
      const inReconcilePeriod = row => inPeriod({ky:row.ky_goc});
      const ids = new Set(panelRows("reconcile").filter(inReconcilePeriod).map(row => row.id));
      periodRows = visibleRows.filter(panel.key === "reconcile" ? inReconcilePeriod : row => ids.has(row.doiSoat));
    }
    if (dailyTeacher() && panel.key === "attendance") return drawDailyList(panel);
    for (const button of $("api-overview").querySelectorAll("[data-daily-filter]")) button.setAttribute("aria-pressed","false");
    const statuses = [...new Set([...periodRows.map(row => displayStatus(panel.key,row)),
      ...(panel.key === "checkin" && periodRows.length ? [NOT_ARRIVED] : [])].filter(Boolean))].sort();
    const stateControl = $("api-state");
    $("api-state-label").hidden = waitingOnly || !statuses.length || showStatus;
    stateControl.innerHTML = '<option value="">Tất cả trạng thái</option>' + selectOptions(statuses);
    if (!statuses.includes(statusFilter)) statusFilter = "";
    stateControl.value = statusFilter;
    $("api-clear-filters").hidden = !filtering() && !facet;
    if (panel.exportAs && !office) return drawHandoff(panel);
    const search = searchText($("api-search").value.trim());
    if (queue) return drawPrincipalQueue(panel.title, records, search);
    const profileFlag = $("api-profile-flag").value;
    const allergy = profileFlag === "allergy" ? new Set(panelRows("care").filter(row => activeOnDay(row) &&
      !row.ly_do_tu_choi && /dị ứng/i.test(row.noi_dung || "")).map(row => row.ma)) : null;
    const filtered = periodRows.filter(row => !outstanding || panel.key !== "debts" || row.con_no > 0)
      .filter(row => !facetValue || String(row[facet]) === facetValue)
      .filter(row => screen !== "14" || ((!reportPeriodFilter || row.ky === reportPeriodFilter) &&
        (!reportDeptFilter || row.bo_phan === reportDeptFilter) &&
        (!reportFormFilter || row.hinh_thuc === reportFormFilter)))
      .filter(row => !statusFilter || displayStatus(panel.key,row) === statusFilter)
      .filter(row => (profileFlag !== "papers" || row.con_thieu) && (!allergy || allergy.has(row.ma)))
      .filter(row => !search || searchText(Object.entries(row).filter(([key]) => !key.startsWith("_"))
      .map(([, value]) => value).join(" ")).includes(search));
    const identifier = panel.key === "adjust" ? "bangChot" : "id";
    if (panel.key === "unassigned" && q.has("child") && !currentRecord) {
      const target = panel.rows.find(item => String(item.tre) === q.get("child"));
      if (target) currentRecord = String(target.id);
      else message("Trẻ được chọn không có trong danh sách chờ xếp lớp tại ngày này.", true);
    }
    const rows = currentRecord ? [...filtered].sort((a,b) =>
      Number(String(b[identifier]) === currentRecord) - Number(String(a[identifier]) === currentRecord)) : filtered;
    drawExport(panel, rows, pendingOnly || outstanding);
    $("api-title").textContent = office ? officePanelTitle(panel) : panel.title;
    const hideCount = (teacherMeals() && panel.key === "batches") ||
      (screen === "07" && role.startsWith("gv") && panel.key === "schedule") ||
      (screen === "14" && role.startsWith("gv") && panel.key === "mine");
    const narrowed = rows.length < periodRows.length;
    $("api-count").hidden = hideCount && !narrowed;
    const unit = ({children:"trẻ", unassigned:"trẻ", staff:"nhân viên", accounts:"tài khoản", intakes:"hồ sơ",
      adjustments:"đề nghị", period:"trẻ", days:"lớp", classes:"lớp", batches:"bảng chốt", receipts:"biên lai",
      debts:"khoản thu", overdue:"bảng quá hạn", reminders:"lần nhắc", mine:"báo cáo", inbox:"báo cáo", school:"báo cáo"})[panel.key] || "mục";
    $("api-count").textContent = narrowed ? rows.length + " / " + periodRows.length + " " + unit :
      hideCount ? "" : rows.length + " " + unit;
    if (!narrowed && office && screen === "05" && panel.key === "roster") {
      $("api-count").textContent = panelRows("rollup").map(item => "Lớp " + item.ma + " · " + item.si_so + " trẻ").join(" · ");
    }
    if (screen === "09" && ["days","period"].includes(panel.key)) return drawAttendanceHistory(panel,rows);
    if (screen === "07" && role.startsWith("gv") && panel.key === "schedule") return drawTeacherSchedule(rows);
    const cols = Object.keys(panel.rows[0] || {}).filter(key => !key.startsWith("_"));
    const summary = panel.key === "meals" ? ["mon"] : panel.key === "menu" ? ["luc_duyet","luc_thong_bao"] :
      screen === "13" && panel.key === "debts" ? ["ky","phai_thu","da_phan_bo"] :
      panel.key === "receipts" ? ["ho_ten","ngay_thu","phuong_thuc","so_tien"] :
      panel.key === "adjustments" && screen === "09" ? ["truoc","sau","ly_do"] :
        screen === "11" && panel.key === "batches" ? ["so_ban_dau","dieu_chinh","can_giao"] : office ? officeSummaryFields[panel.key] || [] :
      teacherProfiles && panel.key === "children" ? ["lop","ngay_sinh"] :
      cols.filter(k => !["id","ma","ho_ten","trang_thai","quyet_dinh","ket_qua","con_thieu"].includes(k)).slice(0,3);
    const [subject, info] = tableLabels[panel.key] || [panel.title, "Thông tin"];
    $("api-head").innerHTML = '<tr><th scope="col">' + esc(subject) + '</th><th scope="col">Trạng thái</th>' +
      '<th scope="col" class="optional-col">' + esc(info) + '</th><th scope="col">Thao tác</th></tr>';
    $("api-rows").innerHTML = rows.map((row, index) => {
      const status = displayStatus(panel.key,row) ||
        (office && screen === "05" && panel.key === "roster" ? "Đang học" : "");
      const main = panel.key === "meals" ? [row.ngay && dmy(row.ngay),row.bua].filter(Boolean).join(" · ") :
        panel.key === "receipts" ? row.so_bien_lai : panel.key === "menu" ? officeRowTitle("menu",row) :
        screen === "09" && panel.key === "adjustments" ?
        panelRows("attendance").find(r => r.ma === row.ma)?.ho_ten || row.ma :
        screen === "11" && panel.key === "batches" ? "Lớp " + row.lop + " · " + row.bua :
        office ? officeRowTitle(panel.key, row) :
        row.so_bien_lai || row.ho_ten || row.ma || row.bua || row.loai || row.thao_tac || "Mục số " + (row.id ?? index + 1);
      const sub = screen === "09" && panel.key === "adjustments" ? row.ma :
        screen === "13" && panel.key === "debts" ?
        [row.ma, row.loai, "Còn nợ " + money(row.con_no)].filter(Boolean).join(" · ") :
        screen === "11" && panel.key === "batches" ? "Theo bảng chốt · " + row.can_giao + " suất" :
        screen === "14" && ["mine","inbox","school"].includes(panel.key)
        ? [row.hinh_thuc, row.so_phien != null ? "Phiên " + row.so_phien : "", Number(row.tre_han) ? "Trễ hạn" : ""].filter(Boolean).join(" · ")
        : [row.ho_ten ? row.ma : ""].filter(Boolean).join(" · ");
      const contextual = officeRowActions(panel.key, row).filter(item => item.inline);
      return '<tr' + (String(row[identifier]) === currentRecord ? ' class="api-selected"' : "") +
        '><td><strong>' + esc(main) + '</strong><span class="meta">' + esc(sub) + '</span></td><td>' +
        (status ? badge(status) : "") +
        (row.con_thieu ? '<span class="meta missing">Còn thiếu: ' + esc(row.con_thieu) + "</span>" : "") +
        '</td><td class="optional-col">' + summary.map(col =>
          row[col] == null ? "" : '<span class="meta">' + esc((office ? officeLabel(col) : label(col)) + " · " +
            (["so_tien","phai_thu","con_no","so_con_no","da_phan_bo","muc_tien","tien_quyet_toan"].includes(col) ?
              money(row[col]) : office ? officeValue(col, row[col]) : format(row[col]))) + '</span>').join("") +
        (panel.key === "bill" ? panelRows("debts").filter(charge => charge.bang === row.id).map(charge =>
          '<span class="meta">' + esc(charge.loai + " · " + money(charge.so_tien)) + '</span>').join("") : "") +
        '</td><td><button type="button" data-row="' + index + '" aria-label="Mở chi tiết: ' + esc(main) + '">Mở chi tiết</button> ' +
        contextual.map(item => '<button type="button" data-office-row="' + index + '" data-office-action="' +
          esc(item.key) + '">' + esc(item.title) + '</button>').join(" ") + '</td></tr>';
    }).join("") || '<tr><td class="empty" colspan="4">' + emptyText(visibleRows.length > 0 && !periodRows.length) + '</td></tr>';
    $("api-rows").querySelectorAll("[data-row]").forEach(button => button.onclick = () => openDetail(panel, rows[button.dataset.row]));
    $("api-rows").querySelectorAll("[data-office-row]").forEach(button => button.onclick = () => {
      const item = officeRowActions(panel.key, rows[button.dataset.officeRow]).find(a => a.key === button.dataset.officeAction);
      openAction(item.action, item.values, item.title);
    });
  }

  function drawPrincipalQueue(title, records, search) {
    const rows = records.filter(({panel,row}) => screen !== "12" || panel.key !== "bill" || inPeriod(row))
      .filter(({row}) => screen !== "14" || ((!reportPeriodFilter || row.ky === reportPeriodFilter) &&
        (!reportDeptFilter || row.bo_phan === reportDeptFilter) &&
        (!reportFormFilter || row.hinh_thuc === reportFormFilter)))
      .filter(({kind,row}) => !search || searchText((screen === "14" ? Object.values(row) : [kind,...Object.values(row)])
        .join(" ")).includes(search));
    drawExport({key:"decision_queue"}, rows.map(({panel, row, kind}) => ({
      hang_doi:kind, ho_so:officeRowTitle(panel.key,row), ...row,
    })), true);
    $("api-title").textContent = title;
    $("api-count").hidden = false;
    $("api-count").textContent = rows.length + " việc chờ xử lý";
    $("api-head").innerHTML = '<tr><th scope="col">Hồ sơ</th><th scope="col">Trạng thái</th>' +
      '<th scope="col" class="optional-col">Thông tin đối chiếu</th><th scope="col">Thao tác</th></tr>';
    $("api-rows").innerHTML = rows.map(({panel,row,kind}, index) => '<tr><td><strong>' +
      esc(officeRowTitle(panel.key,row)) + '</strong><span class="meta">' + esc(kind) + '</span></td><td>' +
      '<span class="badge pending">' + esc(recordStatus(panel.key,row)) + '</span></td>' +
      '<td class="optional-col">' + (officeSummaryFields[panel.key] || []).filter(field => row[field] != null)
        .map(field => '<span class="meta">' + esc(officeLabel(field) + " · " + officeValue(field,row[field])) + '</span>').join("") +
      '</td><td><button type="button" class="primary" data-queue-row="' + index + '" aria-label="Xem và quyết định: ' +
        esc(officeRowTitle(panel.key,row)) + '">Xem và quyết định</button></td></tr>').join("") ||
      '<tr><td class="empty" colspan="4">' + (search ? "Không có hồ sơ khớp ô tìm kiếm. Xóa ô tìm kiếm để xem đủ danh sách." : "Không còn việc nào chờ bạn xử lý.") + '</td></tr>';
    $("api-rows").querySelectorAll("[data-queue-row]").forEach(button => button.onclick = () => {
      const item = rows[button.dataset.queueRow];
      openDetail(item.panel,item.row);
    });
  }

  function scheduleSummary(row) {
    const today = row.tu_ngay <= day && (!row.den_ngay || day < row.den_ngay);
    const monday = weekStart(day);
    const thisWeek = row.tu_ngay < offsetDay(monday, 7) && (!row.den_ngay || monday < row.den_ngay);
    const end = row.den_ngay ? offsetDay(row.den_ngay, -1) : "";
    const dates = !end ? "Từ " + dmy(row.tu_ngay) :
      end === row.tu_ngay ? dmy(end) : dmy(row.tu_ngay) + " – " + dmy(end);
    return {
      today, thisWeek, dates,
      shift: (row.ca === "Ngày" ? "Cả ngày" : row.ca) + " · " + row.bat_dau + "–" + row.ket_thuc,
      duty: row.vai_tro === "Chủ nhiệm" ? "Giáo viên chủ nhiệm" : row.vai_tro,
      status: today ? row.vang_mat || "Đang hiệu lực" : row.tu_ngay > day ? "Sắp hiệu lực" : "Hết hiệu lực",
    };
  }

  function drawTeacherSchedule(records) {
    const rows = records.map(row => ({row, ...scheduleSummary(row)}))
      .sort((a, b) => Number(b.today) - Number(a.today) || Number(b.thisWeek) - Number(a.thisWeek)
        || b.row.tu_ngay.localeCompare(a.row.tu_ngay) || a.row.bat_dau.localeCompare(b.row.bat_dau));
    $("api-head").innerHTML = '<tr><th scope="col">Ngày / Ca</th><th scope="col">Lớp</th><th scope="col">Vai trò</th>' +
      '<th scope="col">Hiệu lực</th><th scope="col">Thao tác</th></tr>';
    $("api-rows").innerHTML = rows.map(({row, today, thisWeek, dates, shift, duty, status}, index) =>
      `<tr class="${today ? "teaching-today" : thisWeek ? "teaching-this-week" : ""}">
        <td><strong>${esc(dates)}</strong><span class="meta">${esc(shift)}</span>
          ${today || thisWeek ? '<span class="meta teaching-current">' + (today ? "Hôm nay" : "Tuần này") + '</span>' : ""}</td>
        <td>${esc(row.lop)}</td>
        <td>${esc(duty)}${row.nguoi_duoc_thay ? '<span class="meta">Thay cho ' + esc(row.nguoi_duoc_thay) + '</span>' : ""}
          ${row.ghi_chu ? '<span class="meta teaching-note">' + esc(row.ghi_chu) + '</span>' : ""}</td>
        <td><span class="badge ${status === "Đang hiệu lực" ? "success" : toneFor(status)}">${esc(status)}</span></td>
        <td><button type="button" data-row="${index}">Mở chi tiết</button></td></tr>`).join("") ||
      '<tr><td class="empty" colspan="5">Chưa có lịch trong khoảng này. Đổi ngày xem hoặc nhờ văn phòng kiểm tra phân công.</td></tr>';
    $("api-rows").querySelectorAll("[data-row]").forEach(button => button.onclick = () => {
      const item = rows[button.dataset.row];
      const {row, dates, shift, duty, status} = item;
      showDrawer("Lịch của tôi · Lớp " + row.lop, facts([
        ["Giáo viên", row.ho_ten], ["Ngày áp dụng", dates], ["Ca", shift], ["Vai trò", duty],
        ["Hiệu lực", status], ...(row.nguoi_duoc_thay ? [["Thay cho", row.nguoi_duoc_thay]] : []),
        ...(row.ghi_chu ? [["Ghi chú", row.ghi_chu]] : []),
      ]), false);
    });
  }

  // ---- MH-08: đón, trả, báo nghỉ ngay trên danh sách lớp ----
  const picked = new Set();
  const results = new Map();
  const justSaved = new Set();  // Dòng vừa ghi vẫn hiện cùng kết quả dù không còn khớp bộ lọc.
  const codesKey = "kindergarten-class-codes";
  const can = (key) => data.actions.some(a => a.key === key);
  // Ghi theo nhóm: đón chỉ cho trẻ chưa đón và không có báo nghỉ (trẻ có báo nghỉ đón riêng để xác nhận có mặt),
  // trả cho trẻ đã đón mà chưa trả (UC-08, UC-09).
  const GROUPS = {
    checkin:{action:"group_arrival", verb:"Ghi đón", hint:"Tích chọn trẻ đã đến để ghi đón",
      all:"Chọn tất cả trẻ chưa đón đang hiện", selectable:row => row.trang_thai === "Chưa đón" && !row.bao_nghi},
    checkout:{action:"group_departure", verb:"Ghi trả", hint:"Tích chọn trẻ có người đến nhận để ghi trả",
      all:"Chọn tất cả trẻ chưa trả đang hiện", selectable:row => row.trang_thai === "Đã đón"},
  };
  const groupLimit = () => demo.groupArrivalMax || 35;
  const tone = { "Chưa ghi":"danger" };
  const badge = (text) => '<span class="badge ' + (tone[text] || toneFor(text)) + '">' + esc(text) + "</span>";
  const facts = (items) => '<dl class="facts">' + items.map(([key, value]) =>
    "<dt>" + esc(key) + "</dt><dd>" + esc(format(value) || "—") + "</dd>").join("") + "</dl>";

  function classCodes() {
    try { return JSON.parse(sessionStorage.getItem(codesKey)) || {}; }
    catch (error) { return {}; }
  }

  function rememberClassCodes(groups) {
    const codes = classCodes();
    for (const item of groups) codes[item.id] = item.ma;
    sessionStorage.setItem(codesKey, JSON.stringify(codes));
  }

  // Câu phạm vi theo ngày: giáo viên đọc từ phân công trong ngày, vai trò khác đọc các lớp được phép.
  function drawScope(outOfScope) {
    const who = demo.roles[role] || role;
    const lines = data.panels.find(p => p.key === "my_scope")?.rows;
    let text = "Ngày " + dmy(day) + ", " + who;
    if (lines) {
      const active = lines.filter(line => line.trang_thai === "Phụ trách");
      const away = lines.find(line => line.trang_thai !== "Phụ trách");
      if (active.length) {
        text += " phụ trách " + active.map(line => "lớp " + line.lop + " (" + line.vai_tro.toLowerCase() + ", ca " +
          line.ca.toLowerCase() + " " + line.bat_dau + "–" + line.ket_thuc + ")").join("; ") + ".";
        if (!active.some(line => line.bat_dau <= time && time < line.ket_thuc)) {
          text += " Giờ " + time + " nằm ngoài ca được giao.";
        }
      } else if (away) text += " " + away.trang_thai.toLowerCase() + ", không phụ trách lớp nào.";
      else text += " chưa được phân công lớp nào.";
    } else {
      text += data.groups.length ? " xem được lớp " + data.groups.map(item => item.ma).join(", ") + "." :
        " không có lớp nào trong phạm vi lúc " + time + ".";
    }
    $("api-scope").className = "notice" + (outOfScope ? "" : " info");
    $("api-scope").textContent = (outOfScope ? outOfScope + " " : "") + text;
    $("api-scope").hidden = false;
  }

  function drawHandoff(panel) {
    const checkin = panel.key === "checkin";
    const kind = GROUPS[panel.key];
    const grouped = can(kind.action);
    const search = searchText($("api-search").value.trim());
    const rows = panel.rows.filter(row => !statusFilter || row.trang_thai === statusFilter || justSaved.has(panel.key + ":" + row.id))
      .filter(row => !waitingOnly || !checkin || (row.trang_thai === "Chưa đón" && !row.bao_nghi) || justSaved.has(panel.key + ":" + row.id))
      .filter(row => !search || searchText([row.ma, row.ho_ten, row.lop, row.trang_thai].join(" ")).includes(search));
    drawExport(panel, rows, waitingOnly);
    const selectable = (row) => grouped && kind.selectable(row);
    for (const id of [...picked]) if (!panel.rows.some(row => row.id === id && selectable(row))) picked.delete(id);
    const pickable = rows.filter(selectable);
    $("api-title").textContent = waitingOnly && checkin ? "Trẻ chưa đón, chưa báo nghỉ" : panel.title;
    $("api-count").hidden = false;
    $("api-count").textContent = rows.length + (rows.length < panel.rows.length ? " / " + panel.rows.length : "") + " trẻ";
    $("api-head").innerHTML = "<tr>" + (grouped ? '<th scope="col" class="check-cell"><label><input type="checkbox" ' +
      'id="api-pick-all" aria-label="' + kind.all + '"' + (pickable.length ? "" : " disabled") +
      "></label></th>" : "") + '<th scope="col">Trẻ</th><th scope="col" class="roster-status">Trạng thái</th>' +
      '<th scope="col" class="time">Giờ đón</th><th scope="col" class="time">Giờ trả</th>' +
      '<th scope="col" class="action">Thao tác</th></tr>';
    $("api-rows").innerHTML = rows.map(row => {
      const result = results.get(panel.key + ":" + row.id);
      const buttons = [];
      if (checkin && row.trang_thai === "Chưa đón") {
        if (can("trip")) buttons.push('<button type="button" class="primary" data-arrive="' + row.id + '" aria-label="Ghi đón ' + esc(row.ho_ten) + '">Ghi đón</button>');
        if (can("absence") && !row.bao_nghi) buttons.push('<button type="button" data-absence="' + row.id + '" aria-label="Ghi báo nghỉ cho ' + esc(row.ho_ten) + '">Ghi báo nghỉ</button>');
      }
      if (!checkin && row.trang_thai === "Đã đón" && can("trip")) {
        buttons.push('<button type="button" class="primary" data-depart="' + row.id + '" aria-label="Ghi trả ' + esc(row.ho_ten) + '">Ghi trả</button>');
        if (can("pickup_request") && !row.nhan_ho_cho) {
          buttons.push('<button type="button" data-pickup="' + row.id + '" aria-label="Ghi nhận hộ cho ' + esc(row.ho_ten) + '">Ghi nhận hộ</button>');
        }
      }
      const hint = !checkin && row.trang_thai === "Chưa đón" ? '<span class="meta">Chưa có lượt đón</span>' : "";
      const status = badge(row.trang_thai) + (row.bao_nghi ? " " + badge("Báo nghỉ") : "") +
        (row.nhan_ho_cho ? " " + badge("Nhận hộ: " + row.nhan_ho_cho) : "") +
        (result ? '<span class="meta">' + badge(result.ok ? "Đã ghi" : "Chưa ghi") + " " + esc(result.text) + "</span>" : "");
      const hours = [row.gio_don && "Đón " + row.gio_don, row.gio_tra && "Trả " + row.gio_tra].filter(Boolean).join(" · ");
      return "<tr" + (picked.has(row.id) ? " data-selected" : "") + ">" +
        (grouped ? '<td class="check-cell">' + (selectable(row) ? '<label><input type="checkbox" data-pick="' + row.id +
          '" aria-label="Chọn ' + esc(row.ho_ten) + '"' + (picked.has(row.id) ? " checked" : "") + "></label>" : "") +
          "</td>" : "") +
        '<td class="child"><b>' + esc(row.ho_ten) + "</b><small>" + esc(row.ma + " · Lớp " + row.lop) + "</small>" +
          '<div class="compact-only">' + status + (hours ? '<small>' + esc(hours) + '</small>' : "") + '</div></td>' +
        '<td class="roster-status">' + status + '</td><td class="time">' + esc(row.gio_don || "—") +
        '</td><td class="time">' + esc(row.gio_tra || "—") + '</td><td class="action">' +
        (buttons.length ? '<div class="roster-actions">' + buttons.join(" ") + '</div>' : hint) + "</td></tr>";
    }).join("") || '<tr><td class="empty" colspan="' + (grouped ? 6 : 5) + '">' +
      (!panel.rows.length ? "Không có trẻ trong lớp được phép vào ngày này." :
        checkin && statusFilter === NOT_ARRIVED && !search ? "Không còn trẻ nào chưa đón." : emptyText()) + '</td></tr>';
    drawSelection(panel, grouped, pickable);
    $("api-rows").onclick = (event) => {
      const button = event.target.closest("[data-arrive],[data-depart],[data-absence],[data-pickup]");
      if (!button) return;
      const row = panel.rows.find(item => String(item.id) === (button.dataset.arrive || button.dataset.depart ||
        button.dataset.absence || button.dataset.pickup));
      if (button.dataset.arrive) openArrival(row);
      else if (button.dataset.depart) openDeparture(row);
      else if (button.dataset.pickup) openAction(data.actions.find(action => action.key === "pickup_request"), {luotDon:row.luot_don});
      else openAbsence(row);
    };
    $("api-rows").onchange = (event) => {
      const id = Number(event.target.dataset.pick);
      if (!id) return;
      if (event.target.checked && picked.size >= groupLimit()) {
        event.target.checked = false;
        return message("Mỗi lần chỉ " + kind.verb.toLowerCase() + " tối đa " + groupLimit() + " trẻ.", true);
      }
      if (event.target.checked) picked.add(id);
      else picked.delete(id);
      event.target.closest("tr").toggleAttribute("data-selected", event.target.checked);
      drawSelection(panel, grouped, pickable);
    };
    if ($("api-pick-all")) $("api-pick-all").onchange = (event) => {
      for (const row of pickable) {
        if (event.target.checked) {
          if (picked.size < groupLimit()) picked.add(row.id);
        }
        else picked.delete(row.id);
      }
      drawHandoff(panel);
      $("api-pick-all").focus();
    };
  }

  function drawSelection(panel, grouped, pickable) {
    const kind = GROUPS[panel.key];
    const bar = $("api-selection");
    bar.hidden = !grouped || !pickable.length && !picked.size;
    if (bar.hidden) return;
    const all = $("api-pick-all");
    const count = pickable.filter(row => picked.has(row.id)).length;
    if (all) {
      all.checked = count > 0 && count === pickable.length;
      all.indeterminate = count > 0 && count < pickable.length;
    }
    bar.innerHTML = "<strong>" + (picked.size ? "Đã chọn " + picked.size + "/" + groupLimit() + " trẻ" : kind.hint) +
      '</strong>' + (picked.size > count ? '<span class="badge warning">' +
        (picked.size - count) + ' trẻ ngoài bộ lọc</span>' : "") + (panel.key === "checkin" ? '<span>Giờ đón ' + esc(time) + '</span>' : "") +
      '<button type="button" class="primary" id="api-group-save"' + (picked.size ? "" : " disabled") + ">" + kind.verb +
      (picked.size ? " " + picked.size + " trẻ" : "") + "</button>" +
      (picked.size ? '<button type="button" class="text-button" id="api-unpick">Bỏ chọn</button>' : "");
    $("api-group-save").onclick = () => (panel.key === "checkin" ? confirmGroup : confirmGroupDeparture)(pickable);
    if ($("api-unpick")) $("api-unpick").onclick = () => { picked.clear(); drawTable(); $("api-search").focus(); };
  }

  // Trẻ đã chọn ở bảng đón hoặc trả; đánh dấu trẻ đang bị bộ lọc che.
  function pickedRows(key, pickable) {
    const visible = new Set(pickable.map(row => row.id));
    const rows = data.panels.find(panel => panel.key === key).rows.filter(row => picked.has(row.id));
    const hidden = rows.filter(row => !visible.has(row.id)).length;
    return {rows, warning:hidden ? '<p class="notice error">' + hidden + " trẻ nằm ngoài bộ lọc hiện tại.</p>" : "",
      name:row => "<b>" + esc(row.ho_ten) + "</b> " + esc(row.ma + " · Lớp " + row.lop + (visible.has(row.id) ? "" : " (ngoài bộ lọc)"))};
  }

  // Hộp xác nhận chung của đón nhóm và trả nhóm: chỉ ghi khi bấm xác nhận, mất mạng thì giữ nguyên nội dung đã nhập.
  function groupDialog({title, body, confirm, wide = false, save}) {
    const dialog = document.createElement("dialog");
    dialog.className = "modal session-dialog" + (wide ? " wide" : "");
    dialog.setAttribute("aria-labelledby", "group-title");
    dialog.innerHTML = `<form class="session-form" novalidate>
      <header class="dialog-header"><h2 id="group-title">${esc(title)}</h2></header>
      <div class="dialog-body session-fields">${body}<p class="session-message session-error" role="alert"></p></div>
      <footer class="dialog-actions"><button type="button" data-cancel>Quay lại</button>
        <button class="primary" type="submit">${esc(confirm)}</button></footer></form>`;
    document.body.append(dialog);
    const form = dialog.querySelector("form");
    const submit = form.querySelector("[type=submit]");
    dialog.addEventListener("close", () => dialog.remove());
    form.querySelector("[data-cancel]").onclick = () => dialog.close();
    form.onsubmit = async event => {
      event.preventDefault();
      submit.disabled = true;
      try {
        const show = await save(form);
        dialog.close();
        await show();
      } catch (error) {
        form.querySelector(".session-message").textContent = error.message;
        submit.disabled = false;
        error.input?.focus();
      }
    };
    dialog.showModal();
    return {form, submit};
  }

  // Đón nhóm: liệt kê trẻ đã chọn, một giờ và một ghi chú chung (UC-08 bước 4).
  function confirmGroup(pickable) {
    const {rows, warning, name} = pickedRows("checkin", pickable);
    groupDialog({title:"Ghi đón " + rows.length + " trẻ", confirm:"Xác nhận đón " + rows.length + " trẻ",
      body:`<p>Ngày ${esc(dmy(day))}, giờ đón thực tế ${esc(time)}.</p>${warning}
        <ol class="group-list">${rows.map(row => "<li>" + name(row) + "</li>").join("")}</ol>
        <label>Người đưa trẻ và ghi chú (không bắt buộc) <input name="ghi_chu" maxlength="300" autocomplete="off"></label>`,
      save:async form => {
        const result = await runAction("group_arrival",
          { ds_tre: rows.map(row => row.id).join(","), gio: time, ghi_chu: form.elements.ghi_chu.value });
        return () => showGroupResult("checkin", result.rows, () => "Đón lúc " + time);
      }});
  }

  // Trả nhóm: từng trẻ có người nhận và giờ giao riêng, ô người nhận ban đầu để trống (UC-09 bước 3–5).
  function confirmGroupDeparture(pickable) {
    const {rows, warning, name} = pickedRows("checkout", pickable);
    const people = new Map(rows.map(row => [row.id, pickupPeople(row)]));
    const {form, submit} = groupDialog({title:"Ghi trả " + rows.length + " trẻ", wide:true,
      confirm:"Xác nhận trả " + rows.length + " trẻ",
      body:`<p>Ngày ${esc(dmy(day))}. Đối chiếu từng người đến nhận, rồi chọn đúng người và giờ giao của từng trẻ.</p>${warning}
        <ol class="group-list departure-list">${rows.map(row => `<li data-child="${row.id}">${name(row)}
          <span class="meta">Đón lúc ${esc(row.gio_don)}${row.nhan_ho_cho ? " · Nhận hộ: " + esc(row.nhan_ho_cho) : ""}</span>
          <div class="departure-fields"><label>Người nhận ${pickupSelect(people.get(row.id), "Người nhận " + row.ho_ten)}</label>
          <label>Giờ giao ${localInput("time", time, ' name="gio" aria-label="Giờ giao ' + esc(row.ho_ten) + '"', {min:row.gio_don})}</label></div>
          <p class="meta" data-hint></p></li>`).join("")}</ol>
        <p class="notice" data-missing role="status"></p>`,
      save:async form => {
        const values = [...form.querySelectorAll("[data-child]")].map(item => {
          const [field, id] = item.querySelector("select").value.split(":");
          return { tre:Number(item.dataset.child), ...(item.querySelector("[name=gio]").value.trim() ?
            { gio:localValue(item.querySelector("[name=gio]")) } : {}), ...(field ? { [field]:Number(id) } : {}) };
        });
        const result = await runAction("group_departure", { ds_tra:values });
        return () => showGroupResult("checkout", result.rows, tre => {
          const value = values.find(item => item.tre === tre);
          const person = people.get(tre).find(item => value[item.truong] === item.can_cu);
          return "Trả cho " + (person?.ho_ten || "người nhận") + " lúc " + value.gio;
        });
      }});
    const check = () => {
      let missing = 0;
      for (const item of form.querySelectorAll("[data-child]")) {
        const select = item.querySelector("select");
        item.querySelector("[data-hint]").textContent = select.options.length < 2 ? "Chưa có người nhận hợp lệ trong ngày." :
          limitPickup(select, item.querySelector("[name=gio]").value);
        if (!select.value || !item.querySelector("[name=gio]").value.trim()) missing += 1;
      }
      const note = form.querySelector("[data-missing]");
      note.hidden = !missing;
      note.textContent = missing + " trẻ chưa đủ người nhận và giờ giao. Trẻ đó sẽ không được ghi trả và vẫn ở danh sách chưa trả.";
      submit.disabled = missing === rows.length;
      submit.textContent = "Xác nhận trả " + (rows.length - missing) + " trẻ";
    };
    form.addEventListener("input", check);
    form.addEventListener("change", check);
    check();
  }

  async function showGroupResult(key, rows, success) {
    picked.clear();
    justSaved.clear();
    for (const row of rows) {
      justSaved.add(key + ":" + row.tre);
      results.set(key + ":" + row.tre, row.error ? { ok:false, text:row.error } : { ok:true, text:success(row.tre) });
      if (row.error) picked.add(row.tre);
    }
    const done = rows.filter(row => !row.error).length;
    await finish("Đã " + GROUPS[key].verb.toLowerCase() + " " + done + "/" + rows.length + " trẻ." +
      (done < rows.length ? " Trẻ chưa ghi vẫn được chọn, xem lý do trên từng dòng." : ""), done < rows.length);
  }

  // Mở biểu mẫu của một trẻ, gửi một thao tác, ghi kết quả lên dòng của trẻ đó.
  function rowForm(title, content, saveLabel, actionKey, build, resultKey, success) {
    showDrawer(title, content, true);
    $("api-save").textContent = saveLabel;
    $("api-form").onsubmit = async (event) => {
      event.preventDefault();
      $("api-save").disabled = true;
      clearFormError(event.currentTarget, $("api-error"));
      try {
        const values = formValues(event.currentTarget);
        const result = await runAction(actionKey, build(values));
        $("api-drawer").close();
        const text = success(result, values);
        results.set(resultKey, { ok:true, text });
        justSaved.clear();
        justSaved.add(resultKey);
        await finish(title.split(" · ").pop() + " · " + text);
      } catch (error) {
        drawerError(error);
      } finally {
        $("api-save").disabled = false;
      }
    };
    $("api-form").querySelector("input:not([type=hidden]),select")?.focus();
  }

  function openArrival(row) {
    rowForm("Ghi đón · " + row.ho_ten, facts([["Trẻ", row.ho_ten + " · " + row.ma],
      ["Lớp / ngày", row.lop + " · " + dmy(day)], ["Giờ đón thực tế", time]]) +
      (row.bao_nghi ? '<p class="notice">Trẻ có báo nghỉ #' + esc(row.bao_nghi) + ' trong ngày này.</p>' +
        '<label class="check"><input type="checkbox" name="xac_nhan" required> Đã đối chiếu báo nghỉ, trẻ có mặt</label>' : ""),
      "Ghi đón", "trip", () => ({ tre: row.id, loai: "Đón", gio: time,
        ...(row.bao_nghi ? { ghi_chu: "Có mặt dù có báo nghỉ #" + row.bao_nghi } : {}) }),
      "checkin:" + row.id, () => "Đón lúc " + time);
  }

  function pickupBasis(person) {
    const sameDay = (stamp) => stamp && stamp.slice(0, 10) === day ? stamp.slice(11, 16) : "";
    if (person.loai === "Giám hộ") return "Giám hộ";
    if (person.loai === "Nhận hộ") return "Nhận trẻ hộ đã duyệt #" + person.can_cu + " lúc " + person.tu_luc.slice(11, 16);
    return "Ủy quyền cố định #" + person.can_cu + (sameDay(person.tu_luc) ? " · hiệu lực từ " + sameDay(person.tu_luc) : "") +
      (sameDay(person.thu_hoi) ? " · thu hồi lúc " + sameDay(person.thu_hoi) : "");
  }

  const pickupPeople = row => (data.panels.find(p => p.key === "pickup_people")?.rows || []).filter(person => person.tre === row.id);

  // Căn cứ được kiểm tra theo giờ trả: giấy ủy quyền hiệu lực hoặc thu hồi trong ngày khóa lựa chọn ngoài khung giờ.
  function pickupSelect(people, name = "") {
    const sameDay = (stamp) => stamp && stamp.slice(0, 10) === day ? stamp.slice(11, 16) : "";
    return '<select name="nguoi" required' + (name ? ' aria-label="' + esc(name) + '"' : "") +
      '><option value="">Chọn người đã đối chiếu</option>' +
      people.map(person => '<option value="' + esc(person.truong + ":" + person.can_cu) + '" data-from="' +
        esc(sameDay(person.tu_luc)) + '" data-until="' + esc(sameDay(person.thu_hoi)) + '">' +
        esc(person.ho_ten + " · " + person.quan_he + " · " + pickupBasis(person)) + "</option>").join("") + "</select>";
  }

  // Khóa căn cứ không hợp lệ tại giờ đang nhập; trả về lời giải thích để hiện dưới ô.
  function limitPickup(select, entered) {
    const hour = hourPattern.test(entered.trim()) ? entered.trim() : "";
    for (const option of select.options) {
      if (!option.dataset.from && !option.dataset.until) continue;
      option.disabled = Boolean(hour && ((option.dataset.from && hour < option.dataset.from) ||
        (option.dataset.until && hour >= option.dataset.until)));
    }
    if (select.selectedOptions[0]?.disabled) select.value = "";
    return [...select.options].some(option => option.disabled) ?
      "Một số căn cứ không hợp lệ lúc " + hour + " nên không chọn được." : "";
  }

  function openDeparture(row) {
    const people = pickupPeople(row);
    const waiting = row.nhan_ho_cho ? '<p class="notice">Yêu cầu nhận trẻ hộ đang ' + esc(row.nhan_ho_cho.toLowerCase()) +
      ". Trẻ vẫn ở trạng thái Đã đón cho đến khi yêu cầu được duyệt.</p>" : "";
    const choice = "<label>Người nhận " + pickupSelect(people) + "</label>" +
      '<p class="meta" id="api-pickup-hint" role="status"></p>' +
       (people.length ? "" : '<p class="notice">Chưa có người nhận hợp lệ trong ngày.</p>') +
       (can("pickup_request") && row.luot_don && !row.nhan_ho_cho
         ? '<p><button type="button" id="api-other-pickup">Lựa chọn khác · Lập yêu cầu nhận trẻ hộ</button></p>' : "");
    rowForm("Trả trẻ · " + row.ho_ten, facts([["Trẻ", row.ho_ten + " · " + row.ma],
      ["Lớp / ngày", row.lop + " · " + dmy(day)], ["Giờ đón", row.gio_don]]) + waiting + choice +
      '<label>Giờ trả thực tế ' + localInput("time", time, ' name="gio" required', {min:row.gio_don}) + '</label>',
      "Ghi trả", "trip", values => {
        const [field, id] = String(values.nguoi || "").split(":");
        return { tre: row.id, loai: "Trả", gio: values.gio, ...(field ? { [field]: id } : {}) };
      }, "checkout:" + row.id, (result, values) => {
        const person = people.find(item => item.truong + ":" + item.can_cu === values.nguoi);
        return "Trả cho " + (person?.ho_ten || "người nhận") + " lúc " + values.gio;
      });
    const form = $("api-form");
    const select = form.elements.nguoi;
    const other = $("api-other-pickup");
    if (other) other.onclick = () => {
      if ($("api-drawer").dataset.dirty && !window.confirm("Bỏ thay đổi để lập yêu cầu nhận trẻ hộ?")) return;
      openAction(data.actions.find(action => action.key === "pickup_request"), {luotDon: row.luot_don});
    };
    const check = () => {
      $("api-pickup-hint").textContent = limitPickup(select, form.elements.gio.value);
    };
    form.elements.gio.addEventListener("input", check);
    check();
  }

  // Báo nghỉ: kênh, người báo (gợi ý giám hộ, người được ủy quyền), khoảng nghỉ và nội dung.
  function openAbsence(row) {
    const channels = data.actions.find(a => a.key === "absence")?.fields.find(f => f.name === "kenh")?.options || [];
    const reporters = (data.panels.find(p => p.key === "pickup_people")?.rows || [])
      .filter(person => person.tre === row.id && person.loai !== "Nhận hộ")
      .map(person => person.quan_he + " " + person.ho_ten);
    rowForm("Báo nghỉ · " + row.ho_ten, facts([["Trẻ", row.ho_ten + " · " + row.ma], ["Lớp", row.lop]]) +
      '<label>Kênh tiếp nhận <select name="kenh" required>' + channels.map(option => "<option>" + esc(option) +
        "</option>").join("") + "</select></label>" +
      '<label>Người báo <input name="nguoi_bao" maxlength="120" required list="api-reporters" value="' +
        esc(reporters[0] || "") + '"></label><datalist id="api-reporters">' + reporters.map(name =>
        '<option value="' + esc(name) + '">').join("") + "</datalist>" +
      '<label>Từ ngày ' + localInput("date", day, ' name="tu_ngay" required') + '</label>' +
      '<label>Đến hết ngày ' + localInput("date", day, ' name="den_ngay" required') + '</label>' +
      '<label>Nội dung <input name="ly_do" maxlength="300" required></label>' +
      '<p class="meta">Minh chứng đính kèm (ảnh tin nhắn, đơn) sẽ bổ sung ở đợt sau.</p>',
      "Lưu báo nghỉ", "absence", values => ({ tre: row.id, ...values }), "checkin:" + row.id,
      (result, values) => "Báo nghỉ " + dmy(values.tu_ngay) +
        (values.den_ngay !== values.tu_ngay ? "–" + dmy(values.den_ngay) : "") + " qua " + values.kenh);
    // "Đến hết ngày" không được trước "Từ ngày": báo ngay cạnh ô thay vì chờ máy chủ từ chối.
    const absenceForm = $("api-form");
    const syncEnd = () => { absenceForm.elements.den_ngay.min = absenceForm.elements.tu_ngay.value; };
    absenceForm.elements.tu_ngay.addEventListener("input", syncEnd);
    syncEnd();
  }

  // ---- MH-04: hồ sơ tiếp nhận gồm Thông tin trẻ, Giám hộ và liên hệ, Giấy tờ; lưu nháp hoặc trình duyệt một lần ----
  const panelRows = (key) => data.panels.find(p => p.key === key)?.rows || [];

  function intakeInput(name, text, value = "", type = "text", extra = "") {
    const attrs = ' name="' + name + '"' + extra;
    const input = type === "date" ? localInput(type, value, attrs, name === "ngay_sinh" ? {max:day} : {}) :
      '<input type="' + type + '" value="' + esc(value ?? "") + '"' + attrs + '>';
    return '<label>' + esc(text) + " " + input + "</label>";
  }

  function paperRow(paper = {}) {
    const choice = (value) => '<option' + (paper.doi_chieu === value ? " selected" : "") + ">" + value + "</option>";
    const field = (key, text, type = "text") => {
      const attrs = ' data-key="' + key + '"';
      const input = type === "date" ? localInput(type, paper[key], attrs) :
        '<input' + attrs + ' value="' + esc(paper[key] ?? "") + '">';
      return '<label>' + text + " " + input + "</label>";
    };
    return '<div class="paper-row"' + (paper.id ? ' data-paper="' + esc(paper.id) + '"' : " data-paper") + ">" +
      field("loai", "Loại giấy tờ") + field("moc_nop", "Mốc nộp", "date") +
      '<label>Đối chiếu <select data-key="doi_chieu">' + choice("Thiếu") + choice("Đã đối chiếu") + "</select></label>" +
      field("ngay_nhan", "Ngày nhận", "date") + field("hen_bo_sung", "Hẹn bổ sung", "date") +
      (paper.id ? '<p class="meta">Giấy tờ #' + esc(paper.id) + " đã lưu</p>" :
        '<p><button type="button" class="text-button" data-remove-paper>Bỏ dòng này</button></p>') + "</div>";
  }

  function openIntake(key) {
    const record = key ? panelRows("intakes").find(row => row.id === key) : null;
    if (key && (!record || record.trang_thai !== "Nháp")) {
      return message("Hồ sơ tiếp nhận #" + key + " không còn ở trạng thái Nháp. Tải lại danh sách.", true);
    }
    const reentry = record?.ly_do === "Tái nhập";
    const guardians = record ? panelRows("guardians").filter(row => row.tre === record.tre &&
      (!row.den_ngay || row.den_ngay > day)) : [];
    const papers = record ? panelRows("papers").filter(row => row.dot === record.id) : [];
    const hasMain = guardians.some(row => Number(row.chinh) === 1);
    const children = panelRows("children");
    const status = record ? (record.con_thieu ? '<p class="notice">Còn thiếu: ' + esc(record.con_thieu) +
      ". Bổ sung rồi bấm Lưu nháp, hoặc bấm Trình duyệt khi đã đủ.</p>" :
      '<p class="notice info">Hồ sơ đã đủ mục bắt buộc. Bấm Trình duyệt để chuyển cho Hiệu trưởng.</p>') :
      '<p class="muted">Nhập tất cả thông tin đang có. Còn thiếu thì bấm Lưu nháp; hồ sơ ghi rõ mục còn thiếu và mở lại được từ danh sách trẻ.</p>';
    // Chỉ hiện khi máy chủ báo trùng họ tên và ngày sinh với trẻ đã có.
    const otherChild = '<div id="api-other-child" hidden>' + intakeInput("khac_tre", "Căn cứ là trẻ khác") + "</div>";
    const child = !record ? '<label>Loại hồ sơ <select id="api-intake-mode"><option value="new">Trẻ mới</option>' +
        '<option value="reentry">Tái nhập · trẻ đã có hồ sơ</option></select></label>' +
        '<label data-mode="reentry" hidden>Trẻ đã có hồ sơ <select name="tre" disabled required><option value="">Chọn trẻ</option>' +
        children.map(row => '<option value="' + esc(row.id) + '">' + esc(row.ma + " · " + row.ho_ten + " · " +
          (row.trang_thai || "")) + "</option>").join("") + "</select></label>" +
        '<div data-mode="new">' + intakeInput("ma_tre", "Mã trẻ", "", "text", " required") +
        intakeInput("ho_ten", "Họ tên trẻ", "", "text", " required") +
        intakeInput("ngay_sinh", "Ngày sinh", "", "date", " required") +
        intakeInput("dinh_danh", "Định danh trẻ (nếu có)") + otherChild + "</div>" :
      reentry ? facts([["Trẻ", record.ho_ten + " · " + record.ma_tre], ["Ngày sinh", dmy(record.ngay_sinh)],
          ["Đối chiếu", record.doi_chieu]]) :
        intakeInput("ma_tre", "Mã trẻ", record.ma_tre, "text", " required") +
        intakeInput("ho_ten", "Họ tên trẻ", record.ho_ten, "text", " required") +
        intakeInput("ngay_sinh", "Ngày sinh", record.ngay_sinh, "date", " required") +
        intakeInput("dinh_danh", "Định danh trẻ", "", "text", record.dinh_danh ?
          ' placeholder="Đã lưu ' + esc(record.dinh_danh) + ', để trống để giữ"' : "") + otherChild;
    const existing = guardians.map(row => '<li>' + esc(row.ho_ten + " · " + row.quan_he + " · " +
      (Number(row.chinh) === 1 ? "giám hộ chính" : "giám hộ phụ") + " · " + (row.sdt || "")) + "</li>").join("");
    const content = status + '<fieldset class="group-row intake-section"><legend>Thông tin trẻ</legend>' + child +
        intakeInput("ma", "Mã đợt tiếp nhận", record?.ma, "text", " required") +
        '<label>Kênh tiếp nhận <select name="kenh" required>' + ["Trực tiếp", "Trực tuyến"].map(option =>
          "<option" + (record?.kenh === option ? " selected" : "") + ">" + option + "</option>").join("") + "</select></label>" +
        intakeInput("ngay_du_kien", "Ngày học dự kiến", record?.ngay_du_kien, "date", " required") + "</fieldset>" +
      '<details class="group-row intake-section"><summary>Giám hộ và liên hệ' +
        (hasMain ? " · Đã có giám hộ chính" : "") + '</summary>' +
        (existing ? '<ul class="intake-list">' + existing + "</ul>" : "") +
        '<p class="meta">' + (hasMain ? "Đã có giám hộ chính. Điền dưới đây để thêm giám hộ khác." :
          "Người đầu tiên được ghi là giám hộ chính.") + " Điền đủ bốn ô hoặc để trống để bổ sung sau.</p>" +
        intakeInput("ho_ten_giam_ho", "Họ tên giám hộ") + intakeInput("quan_he", "Quan hệ với trẻ") +
        intakeInput("sdt", "Điện thoại", "", "tel") + intakeInput("dinh_danh_giam_ho", "Định danh giám hộ (CCCD)") +
      "</details>" +
      '<details class="group-row intake-section"><summary>Giấy tờ' +
        (papers.length ? " · " + papers.length + " mục" : "") + '</summary>' +
        '<p class="meta">Phiếu đăng ký, Khai sinh và Thỏa thuận nhập học phải đối chiếu trước khi trình duyệt. Giấy khác chưa nộp thì ghi Thiếu kèm hẹn bổ sung.</p>' +
        '<div id="api-papers">' + (papers.length ? papers.map(paperRow).join("") : paperRow()) + "</div>" +
        '<p><button type="button" id="api-paper-add">Thêm giấy tờ</button></p></details>';
    showDrawer(record ? "Hồ sơ tiếp nhận " + record.ma + " · " + record.ho_ten : "Tạo hồ sơ tiếp nhận", content, true);
    const form = $("api-form");
    const save = $("api-save");
    const submit = $("api-save-alt");
    // Enter trong ô nhập luôn là Lưu nháp (nút gửi đầu tiên); hồ sơ đã đủ thì Trình duyệt là nút chính.
    const ready = record && !record.con_thieu;
    save.textContent = "Lưu nháp";
    submit.textContent = "Trình duyệt";
    submit.hidden = !can("intake_submit");
    save.className = ready ? "" : "primary";
    submit.className = ready ? "primary" : "";
    if ($("api-intake-mode")) $("api-intake-mode").onchange = (event) => {
      for (const part of form.querySelectorAll("[data-mode]")) {
        part.hidden = part.dataset.mode !== event.target.value;
        part.querySelectorAll("input,select").forEach(input => input.disabled = part.hidden);
      }
    };
    $("api-paper-add").onclick = () => {
      $("api-papers").insertAdjacentHTML("beforeend", paperRow());
      $("api-papers").lastElementChild.querySelector("input").focus();
    };
    $("api-papers").onclick = (event) => {
      if (event.target.matches("[data-remove-paper]")) {
        event.target.closest(".paper-row").remove();
        $("api-drawer").dataset.dirty = "1";
      }
    };
    form.onsubmit = async (event) => {
      event.preventDefault();
      const submitting = event.submitter === submit;
      save.disabled = submit.disabled = true;
      clearFormError(form, $("api-error"));
      try {
        const values = Object.fromEntries(Object.entries(formValues(form)).filter(([, value]) => String(value).trim() !== ""));
        values.giay_to = [...form.querySelectorAll(".paper-row")].map(row => {
          const item = row.dataset.paper ? { id: Number(row.dataset.paper) } : {};
          for (const input of row.querySelectorAll("[data-key]")) {
            const value = localValue(input);
            if (value) item[input.dataset.key] = value;
          }
          return item;
        }).filter(item => item.id || ["loai", "moc_nop", "ngay_nhan", "hen_bo_sung"].some(name => item[name]));
        if (record) values.dot = record.id;
        const result = await runAction(submitting ? "intake_submit" : "intake", values);
        $("api-drawer").close();
        currentRecord = String(panelKey === "intakes" ? result.id : result.tre);
        const code = values.ma || record?.ma || "#" + result.id;
        await finish((submitting ? "Đã trình duyệt hồ sơ " + code + " cho Hiệu trưởng." :
          "Đã lưu nháp hồ sơ " + code + ". " + (result.con_thieu.length ? "Còn thiếu: " + result.con_thieu.join("; ") +
            ". Mở lại hồ sơ từ danh sách trẻ để bổ sung." : "Hồ sơ đã đủ mục bắt buộc, có thể trình duyệt.")) +
          (result.warning ? " " + result.warning : ""));
      } catch (error) {
        if (error.field === "khac_tre" && $("api-other-child")) $("api-other-child").hidden = false;
        drawerError(error);
      } finally {
        save.disabled = submit.disabled = false;
      }
    };
    form.querySelector("input:not([disabled]),select:not([disabled])")?.focus();
  }

  function showDrawer(title, content, editing) {
    delete $("api-drawer").dataset.dirty;
    $("api-drawer-title").textContent = title;
    clearFormError($("api-form"), $("api-error"));
    $("api-fields").oninput = null;
    $("api-fields").innerHTML = content;
    $("api-fields").scrollTop = 0;
    $("api-save").disabled = false;
    $("api-save").hidden = !editing;
    $("api-save").textContent = "Lưu thay đổi";
    $("api-save").className = "primary";
    $("api-save-alt").hidden = true;
    if (!$("api-drawer").open) $("api-drawer").showModal();
    else $("api-close").focus();
  }

  const officeSummaryFields = {
    accounts:["ten_dang_nhap","vai_tro_co_ban","he_thong_con_kiem_nhiem"],
    subsystems:["ten_dang_nhap","vai_tro_kiem_nhiem","ly_do","luc_cap"], account_follow_up:["bien_dong","tu_ngay","xu_ly"],
    grants:["thao_tac","pham_vi","den_luc"], rights:["thao_tac","he_thong_con"],
    catalog:["loai","gia_tri","tu_ngay"], fees:["gia_tri","tu_ngay","den_ngay"], waivers:["tu_ky","den_ky","muc_tien","ty_le"],
    config:["tu_ngay","ban_giao","khoa_ngay"], holidays:["gia_tri","tu_ngay","den_ngay"],
    days:["lop","ngay_hoc"], period_status:["ky","luc_khoa_ky","ngay_chua_chot","cho_xac_minh","de_nghi_cho","han_duyet"], adjustments:["ngay_hoc","truoc","sau","chung_cu"],
    menu:["tuan","phien","luc_thong_bao"], meals:["ngay","bua","mon"],
    changed_meals:["ngay","bua","mon_cu","mon_moi"], menu_notices:["tuan","lop","luc_ghi"],
    bill:["ky","luc_phat_hanh","y_kien"], reconcile:["ky_goc","ngay_co_mat","tien_quyet_toan"],
    basis:["ngay_hoc","ket_qua","phien_nguon"], periods:["tu_ngay","den_ngay","han_nop"],
    debts:["ky","loai","con_no"], overdue:["ky","con_no","han_nop","so_ngay_qua_han","lan_nhac_gan_nhat"],
    reminders:["ky","luc_nhac","kenh","so_con_no"], vouchers:["loai","so_tien","ly_do"],
    credit:["so_bien_lai","so_tien","da_su_dung_du","du_con_lai"],
    details:["co_suat","ly_do_loai"], pending:["thuc_giao","ben_giao","luc_giao"],
    delivery:["can_giao","thuc_giao","thuc_nhan","trang_thai"],
    inbox:["ky","bo_phan","pham_vi","gia_tri"], school:["ky","bo_phan","pham_vi","gia_tri"],
    finance_follow_up:["ky","loai","ly_do"],
    classes:["nam_hoc","nhom_tuoi","chi_tieu","tu_ngay"], class_references:["loai","gia_tri"],
    children:["lop","ngay_sinh","moc_ho_so"], intakes:["ngay_du_kien","con_thieu","ngay_dang_ky"],
    papers:["loai","doi_chieu","hen_bo_sung"], guardians:["quan_he","chinh","sdt"], contacts:["quan_he","sdt"],
    authorizations:["tu_ngay","den_ngay","luc_thu_hoi"], care:["noi_dung","tu_ngay","den_ngay"],
    history:["truong","gia_tri_truoc","gia_tri_de_nghi","ngay_sinh_truoc","ngay_sinh_de_nghi"],
    contact_history:["truong","luc_thuc_hien"],
    unassigned:["ngay_du_kien"], roster:["lop","tu_ngay"], rollup:["si_so"],
    moves:["loai","lop","tu_ngay"], openings:["nam_hoc","ngay_hieu_luc","van_hanh"],
    opening_lines:["xu_ly","lop_dich","ghi_chu"], teachers:["chuc_danh"],
    staff:["chuc_danh","loai_nhan_su"], staff_follow_up:["loai","han_dung"],
    changes:["tu_ngay","den_ngay","can_cu"], credentials:["loai","ten","han_dung"],
    staff_papers:["loai","doi_chieu","ngay_nhan"], staff_history:["truong","luc_ghi"],
    plans:["nam_hoc","ngay_hieu_luc","ly_do"], schedule:["vai_tro","ca","tu_ngay","den_ngay"],
    leave:["tu_ngay","den_ngay","ly_do"], staffing_warnings:["so_giao_vien","so_chu_nhiem"],
    absences:["lop","tu_ngay","den_ngay"], arrivals:["luc_thuc_te","ghi_chu"],
    departures:["luc_thuc_te","ly_do_huy","ghi_chu"], requests:["quan_he","ly_do","luc_xac_minh"],
    late_pickup:["ma","gio_don"], pickup_people:["quan_he","loai"],
    recipients:["quan_he","tu_ngay","den_ngay"], mine:["ky","bo_phan","pham_vi","gia_tri"],
    snapshots:["chi_tieu","gia_tri","gia_tri_hien_tai"], sources:["loai_nguon","dieu_kien"],
    reviews:["noi_dung","luc_ghi"],
  };
  const officeLabels = {
    id:"Mã bản ghi", lop:"Lớp", loai:screen === "14" ? "Mã chỉ tiêu" : "Loại", vai_tro:"Vai trò", ca:"Ca", ky:"Kỳ báo cáo", so_phien:"Phiên",
    ten_bao_cao:"Tên báo cáo", nguoi_lap:"Người lập", ma_su_viec:"Mã sự việc", su_viec:"Nội dung sự việc",
    han_rieng:"Hạn gửi riêng",
    gia_tri:screen === "14" ? "Giá trị lúc gửi" : "Giá trị",
    chi_tieu:"Chỉ tiêu", si_so:"Sĩ số", chinh:"Giám hộ chính", can_cu:"Căn cứ",
    ho_so:"Hồ sơ mở lớp", so_giao_vien:"Số giáo viên", so_chu_nhiem:"Số giáo viên chủ nhiệm",
    moc_ho_so:"Tình trạng xếp lớp", nguoi_bao:"Người báo", ngay_du_kien:"Dự kiến đi học",
    tu_ngay:"Từ ngày", den_ngay:"Đến ngày", hinh_thuc:"Hình thức", trang_thai:"Trạng thái", pham_vi:"Phạm vi",
    luot_don:"Lượt đón", luot_tra:"Lượt trả", ket_thuc:"Giờ kết thúc", bat_dau:"Giờ bắt đầu",
    loai_nhan_su:"Loại nhân sự", ten:"Tên văn bằng", canh_bao:"Cảnh báo", loai_nguon:"Dữ liệu dùng để tính",
    dieu_kien:"Cách tính", gia_tri_de_nghi:"Giá trị đề nghị", gia_tri_truoc:"Giá trị trước",
    truoc:"Kết quả trước", sau:"Kết quả đề nghị", chung_cu:"Chứng cứ", truong:"Thông tin thay đổi",
    ban_giao:"Bàn giao sáng", khoa_ngay:"Chốt điểm danh", chot_trua:"Chốt suất trưa", chot_xe:"Chốt suất xế",
    bo_phan:"Bộ phận", vai_tro_co_ban:"Vai trò", ten_dang_nhap:"Tên đăng nhập", bien_dong:"Biến động nhân sự", han_gui:"Hạn gửi",
  };
  const officeLabel = field => (["12","13"].includes(screen) && field === "ky" ? "Kỳ thu" : screen === "09" && field === "ky" ? "Tháng" : officeLabels[field]) || label(field);
  function officeValue(field, value) {
    if (["chinh","tre_han"].includes(field) && value != null) return Number(value) ? "Có" : "Không";
    if (field === "truong") return label(value || "");
    if (field === "he_thong_con_kiem_nhiem" && value) {
      return value.split(",").map(item => officeValue("vai_tro_co_ban", item)).join(", ");
    }
    if (["vai_tro_co_ban","vai_tro_kiem_nhiem","vai_tro"].includes(field)) return ({
      bgh:"Hiệu trưởng", deputy:"Phó hiệu trưởng", vp:"Văn phòng", gv:"Giáo viên",
      gv2:"Giáo viên", gv3:"Giáo viên", kt:"Kế toán", bep:"Bếp",
    })[value] || format(value);
    if (["loai","chi_tieu"].includes(field) && typeof value === "string") {
      const name = ({SS:"Sĩ số", CC:"Chuyên cần", THU:"Thu học phí", SUAT:"Suất ăn", CONGNO:"Công nợ học phí"})[value];
      return name && screen === "14" ? value + " · " + name : name || value;
    }
    return format(value);
  }
  function officePanelTitle(panel) {
    return workLayout()?.tabs[panel.key] || ({
      moves:"Biến động xếp lớp", opening_lines:"Danh sách chuyển tiếp", schedule:"Lịch & dạy thay",
      roster:"Danh sách trẻ theo ngày", snapshots:"Số liệu lúc gửi và thay đổi", recipients:"Căn cứ người nhận",
    })[panel.key] || panel.title;
  }
  function officeRowTitle(key, row) {
    if (key === "snapshots") return officeValue("chi_tieu", row.chi_tieu);
    if (key === "credit") return "Biên lai " + row.so_bien_lai;
    if (key === "period_status") return "Lớp " + row.lop;
    if (key === "schedule") return "Lớp " + row.lop + " · " + row.ho_ten;
    if (["mine","inbox","school"].includes(key)) return row.ten_bao_cao + " · " + row.ma;
    if (key === "menu") return "Tuần từ " + dmy(row.tuan) + " · Phiên " + row.phien;
    if (["config","current_config"].includes(key)) return "Phiên " + row.phien;
    if (key === "history") return panelRows("children").find(child => child.id === row.tre)?.ho_ten || "Thay đổi hồ sơ trẻ";
    if (key === "requests" && principalLayout()) {
      const trip = panelRows("arrivals").find(item => item.id === row.luotDon);
      if (trip) return trip.ho_ten + " · Người nhận: " + row.ho_ten;
    }
    if (key === "adjustments" && principalLayout()) {
      return panelRows("attendance").find(item => item.ma === row.ma)?.ho_ten || row.ma || "Điều chỉnh điểm danh";
    }
    return row.ho_ten || row.ten || row.ma || row.lop || row.loai ||
      officeValue("chi_tieu", row.chi_tieu) || row.quyet_dinh || "Bản ghi";
  }
  const officeActionLabels = {
    attendance_request:"Gửi đề nghị điều chỉnh", attendance_decide:"Duyệt hoặc từ chối",
    intake:"Tạo hồ sơ tiếp nhận", placement:"Trình xếp lớp", report:"Lập báo cáo",
    report_send:"Gửi báo cáo", opening_submit:"Trình mở lớp và giáo viên chủ nhiệm",
    homeroom_change:"Đề nghị đổi giáo viên chủ nhiệm",
  };
  const principalActionLabels = {config:"Áp dụng phiên mới", intake_decide:"Quyết định tiếp nhận",
    staff_confirm:"Xác nhận biến động", report_decide:"Duyệt hoặc yêu cầu bổ sung"};
  const officeActionTitle = action => (["bgh","deputy"].includes(role) && principalActionLabels[action.key]) ||
    (officeLayout() && officeActionLabels[action.key]) || action.title;

  function officeRowActions(key, row) {
    const billChild = key === "debts" && screen === "13" && isPayable(row) && row.con_no > 0 ?
      panelRows("children").find(child => child.ma === row.ma) : null;
    const availableCredit = billChild && panelRows("credit").find(item => item.ma === row.ma && item.du_con_lai > 0);
    const delivery = key === "batches" && panelRows("pending").find(item => item.id === row.id);
    const existingDelivery = key === "batches" && panelRows("delivery").some(item => item.bangChot === row.id);
    const waitingAdjustment = key === "batches" && panelRows("adjust").some(item => item.bangChot === row.id && item.trang_thai === "Chờ xác nhận");
    const leaveLines = key === "leave" && row.quyet_dinh === "Đã duyệt" ?
      panelRows("schedule").filter(line => line.giaoVien === row.nhanSu && line.trang_thai === "Đã duyệt" &&
        line.tu_ngay <= row.tu_ngay && (!line.den_ngay || line.den_ngay > row.den_ngay)) : [];
    const original = leaveLines.length === 1 ? leaveLines[0] : {};
    const catalogActions = [
      ["catalog_submit", {id:row.id}, "Trình duyệt", row.trang_thai === "Nháp"],
      ["catalog_cancel", {id:row.id}, "Hủy nháp", row.trang_thai === "Nháp"],
      ["catalog_approve", {id:row.id}, "Duyệt", row.trang_thai === "Chờ duyệt"],
    ];
    const context = {
      accounts: [["account_state", {id:row.id,trang_thai:row.trang_thai === "Khóa" ? "Hoạt động" : "Khóa"},
        row.trang_thai === "Khóa" ? "Mở khóa" : "Khóa", row.ten_dang_nhap !== demo.username],
        ["password", {id:row.id}, "Đặt lại mật khẩu"], ["subsystem_grant", {taiKhoan:row.id}], ["grant", {taiKhoan:row.id}]],
      grants:[["revoke", {id:row.id}, "Thu hồi quyền", !row.luc_thu_hoi]],
      catalog:catalogActions,
      fees:catalogActions,
      children: [["birthdate_request", {tre:row.id}], ["guardian", {tre:row.id}], ["care", {tre:row.id}]],
      not_arrived: [["absence_conclude", {tre:row.id}, "Kết luận vắng",
        !panelRows("days").some(item => item.ma === row.lop && item.luc_khoa_ngay)]],
      intakes: [["paper", {dot:row.id}]],
      guardians: [["authorization", {giamHo:row.id}]],
      unassigned: [["placement", {tre:row.tre,loai:"Xếp mới"}, "Trình xếp lớp"]],
      roster: screen === "05" ? [["placement", {tre:row.tre}, "Trình biến động"]] : [],
      staff: [["credential", {nhanSu:row.id}], ["staff_paper", {nhanSu:row.id}],
        ["staff_change", {nhanSu:row.id}, "Trình biến động"]],
      plans: row.trang_thai === "Nháp" ? [["assignment", {phuongAn:row.id}]] : [],
      leave: [["assignment", {donNghi:row.id,thayCho:original.id,
        lop:data.groups.find(g => g.ma === original.lop)?.id,ca:original.ca,
        bat_dau:original.bat_dau,ket_thuc:original.ket_thuc,tu_ngay:row.tu_ngay,den_ngay:row.den_ngay,
        vai_tro:"Dạy thay"}, "Lập dạy thay", leaveLines.length > 0]],
      schedule: [["homeroom_change", {lop:data.groups.find(g => g.ma === row.lop)?.id,
        nguoiBanGiao:panelRows("schedule").find(line => line.lop === row.lop &&
          line.vai_tro === "Chủ nhiệm" && line.trang_thai === "Đã duyệt" && activeOnDay(line))?.giaoVien}]],
      menu: row.trang_thai === "Nháp" ? [["meal", {thucDon:row.id}]] : [],
      periods: Number(row.dang_mo) === 1 ? [["bill", {ky:row.id}, "Lập bảng phải thu"]] : [],
      bill: [["reconcile", {id:row.id}, "Đối soát tiền ăn", row.trang_thai === "Nháp"],
        ["bill_submit", {id:row.id}, "Trình duyệt", row.trang_thai === "Nháp"],
        ["bill_publish", {id:row.id}, "Phát hành", row.trang_thai === "Đã duyệt"]],
      debts: billChild ? [["receipt", {tre:billChild.id}, "Ghi thu & phát hành biên lai"],
        ["credit", {soDu:availableCredit?.id,khoanDich:row.id,so_tien:Math.min(availableCredit?.du_con_lai || 0,row.con_no)},
          "Cấn trừ dư", Boolean(availableCredit)]] : [],
      overdue: [["debt_reminder", {bang:row.id}, "Ghi lần nhắc"]],
      batches: [["meal_send", {bangChot:row.id,thuc_giao:row.can_giao}, "Ghi thực giao",
        row.trang_thai === "Đã chốt" && !delivery && !existingDelivery && !waitingAdjustment],
        ["meal_receive", {bangChot:row.id,thuc_nhan:delivery?.thuc_giao}, "Ghi thực nhận", Boolean(delivery)],
        ["meal_adjust", {bangChot:row.id}, "Đề nghị điều chỉnh",
          row.trang_thai === "Đã chốt" && !delivery && !existingDelivery && !waitingAdjustment]],
      mine: row.trang_thai === "Đã gửi" || panelRows("mine").some(other => other.ma === row.ma && other.so_phien > row.so_phien)
        ? [] : [["report_edit", {...row,ghi_chu:row.ghi_chu_nhap ?? row.ghi_chu},
        row.trang_thai === "Nháp" ? "Cập nhật nháp" : "Lập phiên mới"]],
    }[key] || [];
    return context.flatMap(([key, values, title, visible = true]) => {
      const action = data.actions.find(item => item.key === key);
      return action && visible ? [{key, action, values, inline:Boolean(title), title:title || officeActionTitle(action)}] : [];
    });
  }

  function officeRelated(key, row) {
    const child = key === "children" ? row.id : row.tre;
    const intakeIds = new Set(panelRows("intakes").filter(item => item.tre === child).map(item => item.id));
    const guardians = panelRows("guardians").filter(item => item.tre === child);
    const related = {
      children:{intakes:r => r.tre === child, papers:r => intakeIds.has(r.dot), guardians:r => r.tre === child,
        contacts:r => guardians.some(g => g.nguoi === r.id), authorizations:r => guardians.some(g => g.id === r.giamHo),
        care:r => r.tre === child, history:r => r.tre === child},
      intakes:{papers:r => r.dot === row.id, guardians:r => r.tre === child},
      contacts:{contact_history:r => r.nguoi === row.id},
      accounts:{subsystems:r => r.taiKhoan === row.id, grants:r => r.taiKhoan === row.id, log:r => r.taiKhoan === row.id},
      openings:{opening_lines:r => r.ho_so === row.ma},
      staff:{credentials:r => r.nhanSu === row.id, staff_papers:r => r.nhanSu === row.id,
        staff_history:r => r.nhanSu === row.id, changes:r => r.nhanSu === row.id},
      plans:{schedule:r => r.phuongAn === row.id},
      adjustments:{attendance:r => r.ma === row.ma && r.ngay_hoc === row.ngay_hoc,
        days:r => r.ngay_hoc === row.ngay_hoc},
      mine:{snapshots:r => r.phien === row.id},
      inbox:{snapshots:r => r.phien === row.id},
      school:{snapshots:r => r.phien === row.id},
      menu:{meals:r => r.thucDon === row.id, changed_meals:r => r.tuan === row.tuan && r.phien === row.phien,
        menu_notices:r => r.tuan === row.tuan && r.phien === row.phien},
      bill:{debts:r => r.bang === row.id, reconcile:r => r.ma === row.ma && r.ky_goc === row.ky,
        credit:r => r.ma === row.ma && r.du_con_lai > 0},
      reconcile:{basis:r => r.doiSoat === row.id},
      batches:{details:r => r.bangChot === row.id, adjust:r => r.bangChot === row.id},
      overdue:{debts:r => r.bang === row.id && r.loai !== "Miễn giảm", reminders:r => r.bang === row.id},
      receipts:{allocations:r => r.phieu === row.id,
        credit_uses:r => panelRows("credit").some(credit => credit.phieuNguon === row.id && credit.id === r.soDu)},
      credit:{credit_uses:r => r.soDu === row.id},
    }[key] || {};
    return Object.entries(related).flatMap(([target, matches]) => {
      const panel = data.panels.find(item => item.key === target);
      return panel ? [{panel, rows:panel.rows.filter(matches)}] : [];
    });
  }

  function principalMenuChanges(menu) {
    const previous = panelRows("menu").filter(row => row.tuan === menu.tuan && row.phien < menu.phien &&
      row.trang_thai === "Đã duyệt").sort((a,b) => b.phien - a.phien)[0];
    if (!previous) return "";
    const meals = panelRows("meals");
    const before = new Map(meals.filter(row => row.thucDon === previous.id).map(row => [row.ngay + row.bua,row]));
    const after = new Map(meals.filter(row => row.thucDon === menu.id).map(row => [row.ngay + row.bua,row]));
    const changes = [...new Set([...before.keys(),...after.keys()])].filter(key => before.get(key)?.mon !== after.get(key)?.mon);
    if (!changes.length) return "";
    return '<section class="office-related"><h3>Món thay đổi so với phiên ' + esc(previous.phien) + '</h3>' +
      changes.map(key => {
        const meal = after.get(key) || before.get(key);
        return '<div class="office-related-row"><strong>' + esc(dmy(meal.ngay) + " · Bữa " + meal.bua.toLowerCase()) +
          '</strong>' + facts([["Món trước",before.get(key)?.mon],["Món mới",after.get(key)?.mon]]) + '</div>';
      }).join("") + '</section>';
  }

  function mealHandoff(batch) {
    const delivery = panelRows("delivery").find(item => item.bangChot === batch.id);
    const pending = panelRows("pending").find(item => item.id === batch.id);
    const stage = delivery ? "Đã bàn giao" : pending ? "Chờ xác nhận thực nhận" :
      batch.trang_thai === "Đã chốt" ? "Chờ bếp giao" : "Chưa chốt suất";
    const items = [["Giai đoạn", stage], ["Chốt ban đầu", batch.so_ban_dau],
      ["Điều chỉnh đã xác nhận", batch.dieu_chinh], ["Cần giao", delivery?.can_giao ?? batch.can_giao]];
    if (panelRows("adjust").some(row => row.bangChot === batch.id && row.trang_thai === "Chờ xác nhận")) {
      items.push(["Chưa thể giao", "Còn đề nghị điều chỉnh chờ bếp xác nhận"]);
    }
    if (delivery || pending) {
      const handoff = delivery || pending;
      items.push(["Thực giao", handoff.thuc_giao], ["Người giao", handoff.ben_giao]);
      if (pending && !delivery) items.push(["Lúc giao", format(pending.luc_giao)]);
    }
    if (delivery) items.push(["Thực nhận", delivery.thuc_nhan], ["Người nhận", delivery.ben_nhan],
      ["Thực nhận trừ cần giao", delivery.thuc_nhan - delivery.can_giao],
      ["Kết quả", delivery.trang_thai], ["Lý do chênh lệch", delivery.ly_do_lech]);
    return '<section class="group-row"><h3>Giao nhận suất ăn</h3>' + facts(items) + '</section>';
  }

  function comparison(caption, headings, rows) {
    return '<table class="value-comparison"><caption>' + esc(caption) + '</caption><thead><tr>' +
      headings.map(text => '<th scope="col">' + esc(text) + '</th>').join("") + '</tr></thead><tbody>' +
      rows.map(([name, ...values]) => '<tr><th scope="row">' + esc(name) + '</th>' +
        values.map(value => '<td>' + esc(format(value ?? "—")) + '</td>').join("") + '</tr>').join("") +
      '</tbody></table>';
  }

  function snapshotValues(snapshot) {
    const before = snapshot.gia_tri_cu ?? snapshot.gia_tri;
    const after = snapshot.gia_tri_hien_tai;
    const delta = before != null && after != null && Number.isFinite(Number(after) - Number(before))
      ? Number(after) - Number(before) : null;
    return comparison("Đối chiếu chỉ tiêu", ["Mốc", "Giá trị"], [
      ["Số liệu lúc gửi", before], ["Số liệu nguồn hiện tại", after],
      ["Chênh lệch", delta > 0 ? "+" + format(delta) : delta]]);
  }

  function catalogComparison(key, row) {
    if (key !== "fees" && key !== "catalog") return "";
    const earlier = panelRows(key).filter(item => item.loai === row.loai && item.ma === row.ma &&
      item.phien < row.phien && item.trang_thai === "Đã duyệt").sort((a,b) => b.phien - a.phien)[0];
    const state = item => item.trang_thai !== "Đã duyệt" ? item.trang_thai :
      item.tu_ngay > day ? "Sắp áp dụng" : activeOnDay(item) ? "Đang áp dụng" : "Hết hiệu lực";
    if (!earlier) return facts([["Hiệu lực tại " + dmy(day), state(row)]]);
    const price = item => key === "fees" ? money(Number(item.gia_tri)) : item.gia_tri;
    return comparison("Đối chiếu phiên danh mục", ["Phiên", earlier.phien, row.phien],
      [["Giá trị", price(earlier), price(row)], ["Từ ngày", earlier.tu_ngay, row.tu_ngay],
       ["Hiệu lực", state(earlier), state(row)]]);
  }

  function detailTotals(key, sections) {
    const rows = name => sections.find(section => section.panel.key === name)?.rows;
    const summaries = {
      children: () => [["Giám hộ", rows("guardians")?.length], ["Giấy tờ", rows("papers")?.length],
        ["Đợt tiếp nhận", rows("intakes")?.length]],
      staff: () => [["Bằng cấp", rows("credentials")?.length], ["Giấy tờ", rows("staff_papers")?.length],
        ["Biến động", rows("changes")?.length]],
      batches: () => [["Trẻ trong danh sách", rows("details")?.length],
        ["Trẻ có suất ban đầu", rows("details") && sum(rows("details"), "co_suat")],
        ["Đề nghị điều chỉnh", rows("adjust")?.length]],
      bill: () => [["Số khoản", rows("debts")?.length], ["Tổng theo bảng", rows("debts") &&
        money(sum(rows("debts"), "so_tien"))], ["Lần đối soát", rows("reconcile")?.length]],
      accounts: () => [["Lần cấp quyền", rows("grants")?.length], ["Nhật ký", rows("log")?.length]],
      openings: () => [["Trẻ chuyển tiếp", rows("opening_lines")?.length]],
      plans: () => [["Lượt phân công", rows("schedule")?.length]],
      menu: () => [["Bữa ăn", rows("meals")?.length], ["Thông báo", rows("menu_notices")?.length]],
      receipts: () => [["Số khoản", rows("allocations")?.length], ["Đã phân bổ", rows("allocations") &&
        money(sum(rows("allocations"), "so_tien"))]],
    };
    const items = summaries[key]?.().filter(([,value]) => value != null);
    return items?.length ? '<dl class="detail-totals">' + items.map(([name, value]) =>
      '<div><dt>' + esc(name) + '</dt><dd>' + esc(format(value)) + '</dd></div>').join("") + '</dl>' : "";
  }

  function configComparison() {
    const prior = currentConfig();
    if (!prior) return;
    const box = $("api-config-diff");
    const form = $("api-form");
    const render = () => {
      const changes = [...form.elements].filter(field => field.name && field.name in prior &&
        field.name !== "tu_ngay" && String(prior[field.name] ?? "") !== field.value)
        .map(field => [officeLabel(field.name), prior[field.name], field.value || "Chưa nhập"]);
      box.innerHTML = changes.length ? comparison("Thay đổi so với phiên đang áp dụng",
        ["Thiết lập", "Hiện tại", "Đề xuất"], changes) : "Các thiết lập giữ nguyên.";
    };
    box.parentElement.oninput = render;
    render();
  }

  const childDetailGroups = [
    ["Thông tin chung & Giám hộ", ["guardians","contacts","history"]],
    ["Giấy tờ hồ sơ", ["intakes","papers"]],
    ["Ủy quyền nhận trẻ", ["authorizations"]],
    ["Lưu ý chăm sóc", ["care"]],
  ];

  function detailTabs(groups, render) {
    return '<div class="tabs demo-tabs detail-tabs" role="tablist" aria-label="Nội dung hồ sơ">' +
      groups.map(([title], index) => `<button type="button" role="tab" id="detail-tab-${index}"
        aria-controls="detail-content-${index}" aria-selected="${index === 0}" tabindex="${index === 0 ? 0 : -1}">${esc(title)}</button>`).join("") +
      "</div>" + groups.map(([, keys], index) => `<section id="detail-content-${index}" role="tabpanel"
        aria-labelledby="detail-tab-${index}"${index ? " hidden" : ""}>${render(keys,index) || '<p class="muted">Chưa có thông tin.</p>'}</section>`).join("");
  }

  function bindDetailTabs() {
    const tabs = [...$("api-fields").querySelectorAll(".detail-tabs [role=tab]")];
    const choose = selected => {
      tabs.forEach(tab => {
        const active = tab === selected;
        tab.setAttribute("aria-selected", String(active));
        tab.tabIndex = active ? 0 : -1;
        $(tab.getAttribute("aria-controls")).hidden = !active;
      });
      selected.focus();
    };
    tabs.forEach((tab, index) => {
      tab.onclick = () => choose(tab);
      tab.onkeydown = event => {
        const target = {Home:0,End:tabs.length - 1,ArrowLeft:(index + tabs.length - 1) % tabs.length,
          ArrowRight:(index + 1) % tabs.length}[event.key];
        if (target == null) return;
        event.preventDefault();
        choose(tabs[target]);
      };
    });
  }

  function openDetail(panel, row, back) {
    if (!back) workday.remember(screen,panel.key,row.id,"Đã xem",selectedPeriod);
    if (dailyTeacher() && panel.key === "attendance") return showDailyChild(row);
    if (screen === "04" && role.startsWith("gv") && panel.key === "children") {
      return openTeacherProfile(row);
    }
    const statuses = rowActions[panel.key] || {};
    const status = panel.key === "changes" ? row.ket_qua : row.trang_thai || row.quyet_dinh || row.ket_qua;
    const options = data.actions.filter(a => statuses[a.key] &&
      (a.key !== "account_state" || row.ten_dang_nhap !== demo.username || !demo.username) &&
      (statuses[a.key] === "*" || statuses[a.key].split("|").includes(status)));
    if (panel.key === "batches" && status === "Đã chốt") {
      const delivered = panelRows("pending").some(item => item.id === row.id);
      const waiting = panelRows("adjust").some(item => item.bangChot === row.id && item.trang_thai === "Chờ xác nhận");
      const keys = delivered ? ["meal_receive"] : waiting ? [] : ["meal_send", "meal_adjust"];
      options.push(...data.actions.filter(action => keys.includes(action.key)));
    }
    if (panel.key === "finance_follow_up" && screen === "13") {
      options.push(...data.actions.filter(a =>
        (a.key === "credit" && row.soDu) || (a.key === "voucher" && (row.phieuGoc || row.khoanGoc))));
    }
    const canReveal = panel.key === "requests" && row._can_reveal;
    const allowedOptions = options.filter(a => (a.key !== "intake_submit" || !row.con_thieu)
      && (a.key !== "pickup_verify" || canReveal)
      && (a.key !== "birthdate_decide" || row.truong === "ngay_sinh")
      && (a.key !== "guardian_main_decide" || row.truong === "chinh")
      && (a.key !== "guardian_main_request" || Number(row.chinh) === 0)
      && (a.key !== "period_close" || !row.bang_chua_hoan_tat)
      && (a.key !== "catalog_end" || row.hieu_luc !== "Hết hiệu lực")
      && (a.key !== "revoke" && a.key !== "authorization_revoke" || !row.luc_thu_hoi));
    // MH-04: hồ sơ tiếp nhận nháp mở lại đúng hồ sơ đó để bổ sung, đủ mục bắt buộc thì trình duyệt ngay.
    const draft = screen === "04" && can("intake") ? (panel.key === "intakes" && row.trang_thai === "Nháp" ? row.id :
      panel.key === "children" && row.tiep_nhan === "Nháp" ? row.dot : null) : null;
    const office = workLayout();
    const contextual = officeRowActions(panel.key, row);
    const credit = panel.key === "receipts" ? panelRows("credit").find(item => item.phieuNguon === row.id) :
      panel.key === "credit" ? row : null;
    if (screen === "13" && credit?.du_con_lai > 0) {
      for (const action of data.actions.filter(item => ["credit", "voucher"].includes(item.key))) {
        const values = action.key === "credit" ? {soDu: credit.id} :
          {loai: "Hoàn số dư có", phieuGoc: credit.phieuNguon, tre: panelRows("children").find(item => item.ma === credit.ma)?.id};
        contextual.push({key: action.key, action, values,
          title: action.key === "credit" ? "Cấn trừ dư có" : "Lập chứng từ hoàn dư"});
      }
    }
    const sections = office || ["11","12","13","14"].includes(screen) ? officeRelated(panel.key, row) : [];
    const reportVersion = ["mine", "inbox", "school"].includes(panel.key);
    const reviews = reportVersion
      ? panelRows("reviews").filter(item => item.phien === row.id).map(item => facts([
        ["Quyết định", item.quyet_dinh], ["Người quyết định", item.nguoi_duyet],
        ["Thời điểm", format(item.luc_ghi)], ["Phản hồi", item.noi_dung],
      ])).join("") : "";
    const snapshotSources = panel.key === "snapshots" ? sourceEvidence(row) : "";
    // Kế toán báo học phí và ghi người nộp theo giám hộ chính (UC-16).
    const payer = ["12","13"].includes(screen) && row.ma && panel.key !== "guardians" ?
      panelRows("guardians").find(item => item.ma === row.ma) : null;
    const payerFacts = payer ? facts([["Người giám hộ chính", payer.ho_ten + " · " + payer.quan_he],
      ["Điện thoại giám hộ", payer.sdt]]) : "";
    const openingCredit = panel.key === "receipts" ? facts([["Nộp thừa ban đầu", credit?.so_tien ?? 0]]) : "";
    const sectionMarkup = sections.map(({panel, rows}, section) =>
      '<details class="office-related"' + (["basis","snapshots"].includes(panel.key) ? " open" : "") +
      '><summary>' + esc(officePanelTitle(panel)) + ' (' + rows.length + ')</summary>' +
      (rows.length ? rows.map((item, index) => {
        const summary = panel.key === "snapshots" ? "" : (officeSummaryFields[panel.key] || []).filter(field => item[field] != null)
          .map(field => officeLabel(field) + " · " + officeValue(field, item[field])).join("  /  ");
        return '<div class="office-related-row"><div><strong>' + esc(officeRowTitle(panel.key, item)) + '</strong>' +
          (summary ? '<span class="meta">' + esc(summary) + '</span>' : "") +
          (panel.key === "snapshots" ? snapshotValues(item) : "") + '</div>' +
          '<button type="button" data-office-section="' + section + '" data-office-item="' + index + '">Mở chi tiết</button></div>';
      }).join("") : '<p class="muted">Chưa có thông tin.</p>') + '</details>');
    const groups = screen === "04" && panel.key === "children" ? childDetailGroups : panel.key === "staff" && screen === "06" ? [
      ["Hồ sơ cá nhân", ["staff_history"]],
      ["Bằng cấp & Giấy tờ", ["credentials","staff_papers"]],
      ["Lịch sử biến động", ["changes"]],
    ] : null;
    const profile = facts(Object.entries(row).filter(([key]) => !key.startsWith("_") && (!office || !["id","taiKhoan"].includes(key)) &&
      (panel.key !== "adjustments" || !["truoc","sau"].includes(key)) &&
      (panel.key !== "batches" || !["so_ban_dau","dieu_chinh","can_giao","thuc_giao","thuc_nhan","trang_thai"].includes(key)) &&
      (panel.key !== "bill" || !["tre","id_ky"].includes(key)) &&
      (!reportVersion || !["ghi_chu","ghi_chu_nhap","su_viec","ma_su_viec","han_rieng"].includes(key) || row[key] != null) &&
      (panel.key !== "snapshots" || !["dieu_kien","ghi_chu","gia_tri","gia_tri_cu","gia_tri_hien_tai","phien",
        "moi_khop","khong_con_khop","doi_phien"].includes(key)))
      .map(([key,value]) => [office ? officeLabel(key) : label(key), (office ? officeValue(key,value) : format(value)) || "—"]));
    const related = groups ? detailTabs(groups, (keys, index) =>
      (index === 0 ? profile : "") +
      sections.map((section, i) => keys.includes(section.panel.key) ? sectionMarkup[i] : "").join("")) : sectionMarkup.join("");
    showDrawer(office ? officeRowTitle(panel.key, row) : panel.title + (row.id != null ? " · #" + row.id : ""),
      (back ? '<button type="button" class="text-button" id="api-office-back">Quay về hồ sơ</button>' : "") +
      (screen === "04" && panel.key === "children" && demo.screens["05"].roles.includes(role)
        ? '<a class="text-button" href="' + esc(href("05", {tab:"unassigned", child:row.id})) +
          '">Kiểm tra xếp lớp cho trẻ này</a>' : "") +
      catalogComparison(panel.key, row) + detailTotals(panel.key, sections) +
      (panel.key === "adjustments" ? comparison("Điều chỉnh điểm danh", ["Nội dung","Trước","Đề nghị"],
        [[row.loai, row.truoc, row.sau]]) : "") +
      (panel.key === "batches" ? mealHandoff(row) : "") + (panel.key === "snapshots" ? snapshotValues(row) : "") +
      (reviews ? '<section class="group-row"><h3>Quyết định và phản hồi</h3>' + reviews + '</section>' : "") +
      (reportVersion ? related + reportExtras(row) : "") +
      payerFacts + (groups ? related : profile) +
      (panel.key === "menu" && row.trang_thai !== "Từ chối" ? principalMenuChanges(row) : "") +
      (draft ? '<p><button type="button" class="primary" id="api-intake-open">Mở hồ sơ để bổ sung</button>' +
        (!row.con_thieu && can("intake_submit") ? ' <button type="button" id="api-intake-submit">Trình duyệt</button>' : "") +
        "</p>" : "") + allowedOptions.filter(a => !contextual.some(item => item.key === a.key)).map(a => '<button type="button" data-op="' + esc(a.key) + '">' +
        esc(officeActionTitle(a)) + "</button> ").join("") +
      contextual.map(a => '<button type="button" data-office-detail="' + esc(a.key) + '">' + esc(a.title) + "</button> ").join("") +
       snapshotSources + openingCredit + (reportVersion || groups ? "" : related) +
      (canReveal ? '<button id="api-reveal" type="button">Đối chiếu CCCD</button><output id="api-cccd"></output>' : "") +
      (panel.key === "finance_follow_up" && screen === "12" ?
         '<p><a href="' + esc(href("13", {tab:"finance_follow_up"})) + '">Mở xử lý tài chính</a></p>' : "") +
      (reportVersion && data.export_panels.includes(panel.key) ? '<p><button data-report-export="xlsx" type="button">Xuất Excel</button> ' +
        '<button data-report-export="csv" type="button">Xuất phiên CSV</button> ' +
        '<button id="api-print-report" type="button">In hoặc lưu PDF</button></p>' : "") +
       (panel.key === "receipts" ? '<p><button id="api-print" type="button">In biên lai</button> ' +
        '<button data-receipt="xlsx" type="button">Xuất Excel</button> ' +
        '<button data-receipt="csv" type="button">Xuất biên lai CSV</button></p>' : ""), false);
    const reason = detailGuidance(panel.key,row);
    if (reason) $("api-fields").insertAdjacentHTML("afterbegin",'<p class="work-explain">'+esc(reason)+'</p>');
    bindDetailTabs();
    $("api-fields").querySelectorAll("[data-op]").forEach(button => button.onclick = () =>
      openAction(options.find(a => a.key === button.dataset.op), {
        ...row, dinh_danh:"", so_giay:"", so_hieu:"", bangChot:row.id, luotDon:row.id,
        // Lý do và ý kiến là của người đang thao tác, không lấy chữ của người lập hay của lần quyết định trước.
        ly_do:"", y_kien:"",
      }));
    $("api-fields").querySelectorAll("[data-office-detail]").forEach(button => button.onclick = () => {
      const item = contextual.find(a => a.key === button.dataset.officeDetail);
      openAction(item.action, item.values, item.title);
    });
    $("api-fields").querySelectorAll("[data-office-section]").forEach(button => button.onclick = () => {
      const section = sections[button.dataset.officeSection];
      openDetail(section.panel, section.rows[button.dataset.officeItem], () => openDetail(panel, row, back));
    });
    if ($("api-office-back")) $("api-office-back").onclick = back;
    if ($("api-intake-open")) $("api-intake-open").onclick = () => openIntake(draft);
    if ($("api-intake-submit")) $("api-intake-submit").onclick = async () => {
      $("api-intake-submit").disabled = true;
      try {
        await runAction("intake_submit", { dot: draft });
        $("api-drawer").close();
        await finish("Đã trình duyệt hồ sơ tiếp nhận #" + draft + " cho Hiệu trưởng.");
      } catch (error) {
        drawerError(error);
        $("api-intake-submit").disabled = false;
      }
    };
    if ($("api-print")) $("api-print").onclick = () => printReceipt(row);
    if ($("api-print-report")) $("api-print-report").onclick = () => printReportVersion(row);
    $("api-fields").querySelectorAll("[data-report-export]").forEach(button => button.onclick = async () => {
      try { await download(button.dataset.reportExport, null, {panel:panel.key,id:row.id}); }
      catch (error) { drawerError(error); }
    });
    $("api-fields").querySelectorAll("[data-report-file]").forEach(button => button.onclick = async () => {
      const file = panelRows("report_files").find(item => String(item.id) === button.dataset.reportFile);
      button.disabled = true;
      try { await downloadFile(url + "/files/" + file.id + "?" + context, file.ten); }
      catch (error) { drawerError(error); }
      finally { button.disabled = false; }
    });
    $("api-fields").querySelectorAll("[data-receipt]").forEach(button => button.onclick = async () => {
      try { await download(button.dataset.receipt, row.id); }
      catch (error) { drawerError(error); }
    });
    if (canReveal) $("api-reveal").onclick = async () => {
      try {
        const value = await api(url + "/pickup/" + row.id + "/cccd?" + context);
        $("api-cccd").textContent = value.cccd;
      } catch (error) {
        $("api-cccd").textContent = error.message;
      }
    };
  }

  function sourceEvidence(snapshot) {
    // Số thành phần (phải thu, quá hạn...) dùng chung dẫn chứng với dòng chính của phiên.
    const rows = panelRows("sources").filter(item => item.phien === snapshot.phien);
    const baseline = rows.find(item => item.khoa_nguon == null);
    const keys = rows.filter(item => item.khoa_nguon != null);
    const sources = {
      LICH_SU_XEP_LOP:"Lịch sử xếp lớp", CHUYEN_CAN_NGAY:"Điểm danh theo ngày",
      PHIEU_THU:"Phiếu thu", PHIEU_GIAO_NHAN_SUAT:"Phiếu giao nhận suất ăn",
      KHOAN_PHAI_THU:"Khoản phải thu",
    };
    const changes = ["moi_khop","khong_con_khop","doi_phien"]
      .filter(key => snapshot[key]?.length).map(key => [label(key), format(snapshot[key])]);
    return '<section class="group-row"><h3>Dẫn chứng lúc gửi</h3>' +
      facts([["Dữ liệu dùng để tính", sources[baseline?.loai_nguon] || officeValue("chi_tieu", snapshot.chi_tieu)]]) +
      '<details><summary>Điều kiện lọc và bản ghi nguồn</summary>' +
      facts([["Mã nguồn", baseline?.loai_nguon], ["Điều kiện lọc", baseline?.dieu_kien ?? snapshot.ghi_chu]]) +
      (changes.length ? facts(changes) : "") +
      (keys.length ? keys.map(item => facts([["Khóa nguồn", item.khoa_nguon], ["Phiên nguồn", item.phien_nguon]])).join("") :
        '<p class="muted">Không có bản ghi khớp tại lúc gửi.</p>') + '</details></section>';
  }

  function openTeacherProfile(child) {
    const profile = facts([
      ["Mã trẻ", child.ma], ["Ngày sinh", dmy(child.ngay_sinh)], ["Định danh", child.dinh_danh],
      ["Lớp", child.lop], ["Nhóm tuổi", child.nhom_tuoi], ["Năm học", child.nam_hoc],
      ["Vào lớp từ", dmy(child.ngay_vao_lop)], ["Trạng thái", child.trang_thai],
    ]);
    function sectionFor(key) {
      const panel = data.panels.find(item => item.key === key);
      if (!panel) return "";
      const rows = panel.rows.filter(row => row.tre === child.id);
      const content = rows.map(row => facts(Object.entries(row)
        .filter(([field]) => !["id","tre","ma","ho_ten"].includes(field) ||
          (field === "ho_ten" && ["guardians","authorizations"].includes(key)) ||
          (field === "ma" && key === "intakes"))
        .map(([field, value]) => [field === "chinh" ? "Giám hộ chính" : label(field),
          field === "chinh" ? (value ? "Có" : "Không") :
            /^\d{4}-\d{2}-\d{2}$/.test(value) ? dmy(value) : format(value)]))).join("");
      return '<section class="group-row"><h3>' + esc(panel.title) + '</h3>' +
        (content || '<p class="muted">Chưa có thông tin.</p>') + '</section>';
    }
    showDrawer(child.ho_ten, detailTabs(childDetailGroups, (keys, index) =>
      (index === 0 ? profile : "") + keys.map(sectionFor).join("")), false);
    bindDetailTabs();
  }

  // Lớp nháp hoặc đã ngừng không nằm trong ô chọn. MH-07 phân công trước cho lớp chờ mở, MH-02 xử lý mọi lớp.
  function classChoices(field, value) {
    const usable = {lopNguon:["Đang mở","Đã ngừng"]}[field] || (screen === "07" ? ["Đang mở","Chờ mở"] : ["Đang mở"]);
    return data.groups.filter(item => screen === "02" || usable.includes(item.tinh_trang) || String(item.id) === String(value));
  }

  function choicesFor(field, value) {
    if (["lop", "lopNguon", "lopDich"].includes(field)) return classChoices(field, value);
    const panels = { tre:["children","roster","not_arrived"], nhanSu:["staff","teachers"], giaoVien:["teachers"],
      gvcn:["teachers"], nguoiBanGiao:["teachers"],
      quyen:["rights"], taiKhoan:["accounts"], phuongAn:["plans"], thayCho:["schedule"], thayThe:["schedule"],
      donNghi:["leave"], bienDong:["changes"], dot:["intakes"], giamHo:["guardians"],
      nguoiNhan:["contacts"], thucDon:["menu"], bua:["meals"], bangChot:["batches"], chiTiet:["details"],
      soDu:["credit"], bang:["overdue"], khoanDich:["debts"], khoanGoc:["debts"], phieuGoc:["receipts"],
      ky:["periods"], kyGoc:["periods"], luotDon:["arrivals"], yeuCau:["requests"] };
    return data.panels.find(p => panels[field]?.includes(p.key))?.rows.filter(row =>
      row.id != null && (field !== "ky" || row.dang_mo === 1) &&
      (field !== "soDu" || row.du_con_lai > 0)) || [];
  }

  // MH-14: ghi chú theo dòng số liệu và tệp đính kèm của một phiên báo cáo.
  const fileSize = bytes => bytes < 1024 ? bytes + " B" : bytes < 1048576 ? format(Math.ceil(bytes / 1024)) + " KB" :
    format(Math.round(bytes / 104857.6) / 10) + " MB";
  const lineCaption = line => line.gia_tri == null ? "Không còn trong số liệu" : line.don_vi + ": " + format(line.gia_tri);

  function reportExtras(version) {
    const notes = panelRows("report_notes").filter(item => item.phien === version.id);
    const files = panelRows("report_files").filter(item => item.phien === version.id);
    return '<section class="group-row report-extras"><h3>Ghi chú theo dòng số liệu</h3>' +
      (notes.length ? notes.map(item => '<div class="office-related-row"><div><strong>' + esc(item.ten_dong) + '</strong>' +
        '<span class="meta">' + esc(lineCaption(item)) + '</span><p>' + esc(item.ghi_chu) + '</p></div></div>').join("") :
        '<p class="muted">Chưa có ghi chú theo dòng.</p>') +
      '<h3>Tệp đính kèm</h3>' +
      (files.length ? files.map(item => '<div class="office-related-row"><div><strong>' + esc(item.ten) + '</strong>' +
        '<span class="meta">' + esc(fileSize(item.kich_thuoc) + " · " + item.nguoi_tai + " · " + format(item.luc_tai)) + '</span></div>' +
        '<button type="button" data-report-file="' + esc(item.id) + '">Tải tệp</button></div>').join("") :
        '<p class="muted">Chưa có tệp đính kèm.</p>') + '</section>';
  }

  function reportNoteRow(line, note = "") {
    return '<div class="report-note" data-line="' + esc(line.ma_dong) + '"><label>' + esc(line.ten_dong) +
      ' <span class="meta">' + esc(lineCaption(line)) + '</span><textarea required maxlength="2000">' + esc(note) + '</textarea></label>' +
      '<button type="button" data-note-remove>Bỏ ghi chú</button></div>';
  }

  function reportField(field, version) {
    if (field.name === "ghi_chu_dong") {
      if (version.id == null) return "";
      const lines = panelRows("report_lines").filter(item => item.phien === version.id);
      const notes = panelRows("report_notes").filter(item => item.phien === version.id);
      return '<fieldset class="report-field"><legend>Ghi chú theo dòng số liệu</legend><div id="report-notes">' +
        notes.map(note => reportNoteRow(lines.find(line => line.ma_dong === note.ma_dong) || {...note, gia_tri:null}, note.ghi_chu)).join("") +
        '</div>' + (lines.length ? '<label>Dòng cần ghi chú <select id="report-line"></select></label>' +
          '<button type="button" id="report-line-add">Thêm ghi chú</button>' :
          '<p class="muted">Kỳ này chưa có dòng số liệu để ghi chú.</p>') + '</fieldset>';
    }
    if (field.name === "bo_dinh_kem") {
      const files = panelRows("report_files").filter(item => item.phien === version.id);
      return files.length ? '<fieldset class="report-field"><legend>Tệp đang đính kèm</legend>' + files.map(item =>
        '<label class="check"><input type="checkbox" data-file-remove="' + esc(item.id) + '"> Bỏ tệp ' + esc(item.ten) +
        ' <span class="meta">' + esc(fileSize(item.kich_thuoc)) + '</span></label>').join("") + '</fieldset>' : "";
    }
    return '<label>Thêm tệp đính kèm <input type="file" name="dinh_kem" multiple accept=".pdf,.png,.jpg,.jpeg,.docx,.xlsx">' +
      '<span class="meta">PDF, PNG, JPG, DOCX hoặc XLSX. Tối đa ' + field.max_rows + ' tệp mỗi phiên, mỗi tệp ' +
      fileSize(field.fields.find(item => item.type === "file").max_bytes) + '.</span></label>';
  }

  function bindReportFields(version) {
    const box = $("report-notes"), picker = $("report-line");
    if (!box) return;
    const lines = panelRows("report_lines").filter(item => item.phien === version.id);
    const refresh = () => {
      if (!picker) return;
      const used = new Set([...box.children].map(item => item.dataset.line));
      const free = lines.filter(line => !used.has(line.ma_dong));
      picker.innerHTML = free.map(line => '<option value="' + esc(line.ma_dong) + '">' +
        esc(line.ten_dong + " · " + lineCaption(line)) + '</option>').join("");
      picker.disabled = $("report-line-add").disabled = !free.length;
    };
    box.onclick = event => {
      const button = event.target.closest("[data-note-remove]");
      if (!button) return;
      button.closest(".report-note").remove();
      refresh();
      picker?.focus();
    };
    if (picker) $("report-line-add").onclick = () => {
      const line = lines.find(item => item.ma_dong === picker.value);
      if (!line) return;
      box.insertAdjacentHTML("beforeend", reportNoteRow(line));
      box.lastElementChild.querySelector("textarea").focus();
      refresh();
    };
    refresh();
  }

  async function reportPayload(form, action) {
    const spec = action.fields.find(field => field.name === "dinh_kem");
    const limit = spec.fields.find(field => field.type === "file").max_bytes;
    const files = [...form.elements.dinh_kem.files];
    const problem = files.length > spec.max_rows ? "Mỗi phiên báo cáo tối đa " + spec.max_rows + " tệp đính kèm." :
      files.filter(file => !file.size).map(file => "Tệp " + file.name + " rỗng.")[0] ||
      files.filter(file => file.size > limit).map(file => "Tệp " + file.name + " lớn hơn " + fileSize(limit) + ".")[0];
    if (problem) throw Object.assign(new Error(problem), {field:"dinh_kem"});
    const contents = await Promise.all(files.map(filePayload));
    const payload = {...formValues(form), dinh_kem:contents.map(item => ({ten:item.name, noi_dung:item.file}))};
    if (action.key === "report_edit") {
      payload.ghi_chu_dong = [...form.querySelectorAll(".report-note")].map(item =>
        ({dong:item.dataset.line, ghi_chu:item.querySelector("textarea").value}));
      payload.bo_dinh_kem = [...form.querySelectorAll("[data-file-remove]:checked")].map(item => ({id:item.dataset.fileRemove}));
    }
    return payload;
  }

  function bindContextHint(action) {
    const form = $("api-form");
    const hint = document.createElement("p");
    hint.className = "notice info";
    hint.setAttribute("aria-live", "polite");
    $("api-fields").append(hint);
    function render() {
      const fields = form.elements;
      if (action === "account") {
        const selected = fields.vai_tro_co_ban.value;
        const screens = Object.values(demo.screens).filter(item => item.roles.includes(selected));
        hint.textContent = selected ? "Menu theo vai trò cơ bản: " + screens.map(item => item.menuLabel).join(", ") :
          "Chưa chọn vai trò cơ bản. Tài khoản cần quyền còn hiệu lực để làm việc.";
      } else {
        const target = panelRows("rollup").find(item => String(item.id) === fields.lop.value);
        hint.hidden = !target;
        if (!target) return;
        const already = panelRows("roster").some(item => String(item.tre) === fields.tre.value && item.lop === target.ma);
        const next = target.si_so + (already ? 0 : 1);
        hint.textContent = "Lớp " + target.ma + " ngày " + dmy(day) + " có " + target.si_so +
          " trẻ. Nếu xếp vào lớp này: " + next + " trẻ. " + (target.chi_tieu == null ? "Chưa có chỉ tiêu." :
            "Chỉ tiêu: " + target.chi_tieu + (next > target.chi_tieu ? " · Vượt chỉ tiêu." : "."));
      }
    }
    hint.parentElement.oninput = render;
    render();
  }

  function bindReceiptPreview() {
    const {tre, so_tien:amount} = $("api-form").elements;
    const preview = $("api-receipt-preview");
    const all = $("api-pay-all");
    // Cùng thứ tự kỳ và khoản với PaymentRepository.open_charges.
    let charges = [];
    function render() {
      const value = Number(amount.value);
      let left = Number.isSafeInteger(value) && value > 0 ? value : 0;
      const lines = [];
      for (const item of charges) {
        if (!left) break;
        const allocated = Math.min(left, item.con_no);
        lines.push('<li>' + esc(format(item.ky) + " · " + item.loai + " · " + money(allocated)) +
          (inPeriod(item) ? "" : " (ngoài kỳ đang xem)") + '</li>');
        left -= allocated;
      }
      preview.innerHTML = lines.length || left ? '<strong>Phân bổ dự kiến</strong><ul>' +
        lines.join("") + '</ul> Dư có mới: ' + money(left) : "";
    }
    function selectChild() {
      const child = panelRows("children").find(item => String(item.id) === tre.value);
      charges = panelRows("debts").filter(item => child && item.ma === child.ma &&
        item.con_no > 0 && isPayable(item));
      amount.value = sum(charges.filter(inPeriod), "con_no") || "";
      const total = sum(charges, "con_no");
      all.disabled = !total;
      all.textContent = "Điền toàn bộ công nợ (" + money(total) + ")";
      render();
    }
    all.onclick = () => {
      amount.value = sum(charges, "con_no");
      amount.dispatchEvent(new Event("input", {bubbles:true}));
    };
    tre.onchange = selectChild;
    amount.oninput = render;
    selectChild();
  }

  function openAction(action, row = {}, title = officeActionTitle(action)) {
    const office = workLayout();
    const orderedFields = action.key === "bill" ? [...action.fields].sort((a,b) => (b.name === "ky") - (a.name === "ky")) :
      action.key === "report_edit" ? [...action.fields].sort((a,b) => (a.name === "dinh_kem") - (b.name === "dinh_kem")) :
      action.fields;
    const fields = orderedFields.map(f => {
      const req = f.required ? " required" : "";
      const presentationLabels = {quyen:"Mã quyền", soDu:"Biên lai nguồn", phieuGoc:"Biên lai gốc",
        ...(screen === "12" ? {ky:"Kỳ thu", tre:"Trẻ cần lập bảng"} : {}),
        ...(action.key === "absence_conclude" ? {tre:"Trẻ"} : {})};
      const fieldLabel = (action.key === "attendance_request" && f.name === "chung_cu" ? "Minh chứng (ví dụ: tin nhắn của phụ huynh)" : "") || presentationLabels[f.name] ||
        (office ? f.label.replace(/^ID /, "").replace(/^./, letter => letter.toUpperCase()) : f.label);
      const defaultValues = {
        grant:{tu_ngay:day,bat_dau:time},
        config:{tu_ngay:offsetDay(day, 1)},
        menu:{tuan:weekStart(day)},
        meal:{ngay:day},
        leave:{tu_ngay:day,den_ngay:day},
        period_add:{ma:day.slice(0,7)},
        report:{ky:reportPeriodFilter || day.slice(0,7), hinh_thuc:"Định kỳ",
          loai:reportKinds()[0]},
        receipt:{phuong_thuc:"Tiền mặt"},
      };
      let value = row[f.name] ?? defaultValues[action.key]?.[f.name] ?? "";
      if (action.key==="meal_count" && ["bua","lop"].includes(f.name) && value) {
        const meal = panelRows("meals").find(m=>m.id===Number(value));
        const name = f.name==="lop" ? "Lớp "+data.groups.find(g=>g.id===Number(value))?.ma :
          [meal?.bua,meal?.mon].filter(Boolean).join(" · ");
        return '<p><strong>'+esc(name)+'</strong></p><input type="hidden" name="'+f.name+'" value="'+esc(value)+'">';
      }
      if (["report_edit","subsystem_revoke","attendance_request","attendance_decide"].includes(action.key) && f.name === "id" && value) {
        return '<input type="hidden" name="id" value="' + esc(value) + '">';
      }
      if (f.type === "rows" && ["report","report_edit"].includes(action.key)) return reportField(f, action.key === "report" ? {} : row);
      if (["report","report_edit"].includes(action.key) && ["ghi_chu","su_viec"].includes(f.name)) {
        return '<label>' + esc(fieldLabel) + '<textarea name="' + esc(f.name) + '">' + esc(value) + '</textarea></label>';
      }
      if (f.name === "lop" && !value && action.key !== "grant") {
        value = group || (data.groups.length === 1 ? data.groups[0].id : "");
      }
      if (f.name === "bangChot" && !value && screen === "11") value = q.get("record") || "";
      if (f.name === "gio") value = time;
      if (f.type === "select") {
        const options = action.key === "catalog" && f.name === "loai" && role === "kt" ?
          f.options.filter(option => ["Biểu phí","Loại miễn giảm"].includes(option)) : f.options;
        return '<label>' + esc(fieldLabel) + ' <select name="' + esc(f.name) + '"' + req +
        '><option value="">Chọn</option>' + options.map(o => '<option value="' + esc(o) + '"' +
          (o === value ? " selected" : "") + '>' + esc(office ? officeValue(f.name, o) : o) +
          '</option>').join("") + "</select></label>";
      }
      const pickupChild = action.key === "pickup_request" && f.name === "luotDon";
      let choices = pickupChild ? (data.panels.find(p => p.key === "roster")?.rows || [])
        .filter(child => child.trang_thai === "Đã đón" && child.luot_don)
        .map(child => ({ ...child, id:child.luot_don })) : f.type === "number" ? choicesFor(f.name, value) : [];
      if (action.key === "meal_feedback" && f.name === "bua") choices = choices.filter(meal => meal.ngay === day);
      if (pickupChild || choices.length || (f.type === "number" && (["ky","soDu","phieuGoc","bang"].includes(f.name) ||
        (action.key === "bill" && f.name === "tre") || (action.key === "meal_feedback" && ["tre","bua"].includes(f.name))))) return '<label>' +
        esc(pickupChild ? "Trẻ đã đón" : fieldLabel) + ' <select name="' + esc(f.name) + '"' + req +
        '><option value="">' + (pickupChild && !choices.length ? "Chưa có trẻ đang chờ trả" : "Chọn") + '</option>' +
        choices.map(option => '<option value="' + esc(option.id) + '"' +
          (String(option.id) === String(value) ? " selected" : "") + '>' + esc(
          (f.name === "soDu" ? option.so_bien_lai + " · " + format(option.du_con_lai) + " ₫" :
            (office || action.key === "absence_conclude" || ["quyen","phieuGoc"].includes(f.name) ? "" : "#" + option.id + " · ") +
            ([option.ma, option.ho_ten || option.so_bien_lai || option.bua || option.loai || option.thao_tac, f.name === "bang" ? "Kỳ " + format(option.ky) : ""]
              .filter(Boolean).join(" · ") || (office ? "Mã " + option.id : "")))) +
          '</option>').join("") + '</select></label>';
      const kind = ({nam_hoc:"Năm học", nhom_tuoi:"Nhóm tuổi"})[f.name];
      const referencePanel = data.panels.find(p => p.key === "class_references" || p.key === "catalog");
      if (kind && referencePanel) {
        const codes = [...new Set(referencePanel.rows.filter(item => item.loai === kind &&
          (item.trang_thai == null || item.trang_thai === "Đã duyệt")).map(item => item.ma))];
        return '<label>' + esc(fieldLabel) + ' <select name="' + esc(f.name) + '"' + req +
          '><option value="">Chọn mã</option>' + codes.map(code => '<option' + (code === value ? " selected" : "") +
          '>' + esc(code) + '</option>').join("") + '</select></label>';
      }
      if (localKinds.includes(f.type)) {
        return '<label>' + esc(fieldLabel) + " " + localInput(f.type, value, ' name="' + esc(f.name) + '"' + req) + "</label>";
      }
      const type = f.type === "count" ? "number" : f.type;
      return '<label>' + esc(fieldLabel) + ' <input name="' + esc(f.name) + '" type="' + esc(type) + '" value="' + esc(value) +
        '"' + req + (type === "number" ? ' min="' + (f.type === "count" ? 0 : 1) + '" step="1"' : "") + '></label>';
    }).join("");
    const advisory = action.key === "meal_count" ?
      '<p class="notice info">Kiểm tra điểm danh và các trường hợp về sớm trước khi chốt. Nếu số suất thay đổi sau đó, hãy gửi đề nghị điều chỉnh cho bếp.</p>' :
      action.key === "attendance_request" ?
      facts([["Trẻ", row.ho_ten + " · " + row.ma], ["Lớp", row.lop], ["Ngày", dmy(day)], ["Kết quả hiện tại",row.ket_qua]]) +
      '<p class="notice info">Hệ thống sẽ đối chiếu lại lượt đón và báo nghỉ. Nếu bạn đang đề nghị bỏ báo nghỉ, hãy ghi rõ lý do bên dưới.</p>' :
      action.key === "attendance_decide" ? facts([["Mã trẻ",row.ma],["Kết quả hiện tại",row.truoc],["Đề nghị",row.sau]]) :
      action.key === "config" ?
      '<p class="notice info">Phiên mới áp dụng từ ngày hiệu lực. Ngày lớp đã ghi có thể làm dời mốc áp dụng. Hãy đối chiếu các mốc đón trẻ, trả trẻ, điểm danh và chốt suất ăn trước khi lưu.</p>' :
      action.key === "receipt" ? '<p class="notice info">Tiền thu được phân bổ vào khoản nợ đã phát hành theo thứ tự kỳ thu. Phần dư được ghi vào số dư có.</p>' :
      action.key === "bill_publish" ? '<p class="notice info">Khi phát hành, số dư có của trẻ được tự trừ vào bảng này.</p>' :
      action.key === "subsystem_grant" ? '<p class="notice info">Có hiệu lực ngay trên tài khoản đang dùng. Người kiêm nhiệm chọn vai ở mục Chuyển vai trò và không được duyệt hồ sơ do chính mình lập.</p>' :
      action.key === "report" ? '<p class="notice info">Lưu nháp xong, mở lại báo cáo để ghi chú từng dòng số liệu trước khi gửi.</p>' :
      action.key === "homeroom_change" ? '<p class="notice info">Dùng phân công dạy thay khi GVCN nghỉ ngắn ngày, tối đa 5 ngày làm việc.</p>' : "";
    const receipt = action.key === "receipt";
    showDrawer(title, advisory + fields + (receipt ?
      '<p>Số tiền gợi ý theo ' + esc(selectedPeriod === "*" ? "tất cả kỳ" : "kỳ " + format(selectedPeriod)) +
      '. Nợ cũ được thanh toán trước.</p><button type="button" id="api-pay-all"></button>' +
      '<div class="notice info" aria-live="polite" id="api-receipt-preview"></div>' : ""), true);
    if (action.key === "config") {
      $("api-fields").insertAdjacentHTML("beforeend", '<div id="api-config-diff" aria-live="polite"></div>');
      configComparison();
    }
    if (receipt) bindReceiptPreview();
    if (["placement","account"].includes(action.key)) bindContextHint(action.key);
    if (action.key === "report_edit") bindReportFields(row);
    if (action.key === "report") {
      const {loai,hinh_thuc,ma_su_viec,su_viec,han_rieng,tiep_nhan} = $("api-form").elements;
      for (const option of [...loai.options]) if (!reportKinds().includes(option.value)) option.remove();
      const updateReportFields = () => {
        const adHoc = hinh_thuc.value === "Đột xuất";
        for (const field of [ma_su_viec,su_viec,han_rieng]) {
          field.closest("label").hidden = field.disabled = !adHoc;
          field.required = adHoc && field !== han_rieng;
        }
        tiep_nhan.closest("label").hidden = tiep_nhan.disabled = adHoc || !role.startsWith("gv");
      };
      hinh_thuc.onchange = updateReportFields;
      updateReportFields();
    }
    $("api-save").textContent = title;
    $("api-fields").querySelector("input:not([type=hidden]):enabled,select:enabled,textarea:enabled")?.focus();
    if (action.key === "voucher") {
      const {tre, loai, khoanGoc, phieuGoc, chieu_dieu_chinh, giam_chua_thu} = $("api-form").elements;
      const receipts = new Map(panelRows("receipts").map(item => [String(item.id), item]));
      const setFields = () => {
        const refund = loai.value === "Hoàn số dư có";
        const child = panelRows("children").find(item => String(item.id) === tre.value);
        for (const field of [khoanGoc, chieu_dieu_chinh, giam_chua_thu]) {
          field.closest("label").hidden = field.disabled = refund;
        }
        for (const option of phieuGoc.options) {
          const receipt = receipts.get(option.value);
          option.hidden = option.disabled = Boolean(receipt &&
            ((child && receipt.ma !== child.ma) || (refund && !(receipt.du_con_lai > 0))));
        }
        if (phieuGoc.selectedOptions[0]?.disabled) phieuGoc.value = "";
        phieuGoc.required = refund;
      };
      loai.onchange = setFields;
      tre.onchange = setFields;
      setFields();
    }
    if (action.key === "catalog") {
      const kind = $("api-form").elements.loai;
      const value = $("api-form").elements.gia_tri;
      const configureValue = () => {
        const numeric = ["Biểu phí", "Nhóm tuổi"].includes(kind.value);
        value.type = numeric ? "number" : "text";
        value.min = kind.value === "Nhóm tuổi" ? 1 : 0;
        value.max = 999999999999;
        value.step = 1;
        // Loại báo cáo phải có đủ chỉ tiêu, bộ phận, phạm vi, kỳ và hạn gửi; loại khác không dùng.
        const isReport = kind.value === "Loại báo cáo";
        for (const name of ["chi_tieu","bo_phan","pham_vi","ky","han_gui"]) {
          const field = $("api-form").elements[name];
          field.closest("label").hidden = field.disabled = !isReport;
          field.required = isReport;
        }
      };
      const {chi_tieu, bo_phan} = $("api-form").elements;
      chi_tieu.onchange = () => {
        bo_phan.value = {SS:"Giáo vụ", CC:"Giáo viên", THU:"Kế toán", SUAT:"Bếp", CONGNO:"Kế toán"}[chi_tieu.value] || "";
      };
      kind.onchange = configureValue;
      configureValue();
    }
    $("api-form").onsubmit = async (event) => {
      event.preventDefault();
      $("api-save").disabled = true;
      clearFormError(event.currentTarget, $("api-error"));
      try {
        const form = event.currentTarget;
        const values = ["report","report_edit"].includes(action.key) ? await reportPayload(form, action) : formValues(form);
        const result = await runAction(action.key, values);
        $("api-drawer").close();
        await finish(result.rows ? result.rows.map(row => "Trẻ mã " + row.tre + ": " +
          (row.error ? row.error : "đã ghi")).join(" · ") :
           (receipt ? "Đã phát hành biên lai " + values.so_bien_lai + " · " + money(Number(values.so_tien)) +
             ". Dư có mới: " + money(result.du_co) + "." : title + " · Đã lưu.") +
           (result.warning ? " " + result.warning : ""));
      } catch (error) {
        drawerError(error);
      } finally {
        $("api-save").disabled = false;
      }
    };
  }

  try {
    try {
      demo = await api("/api/demo?" + context);
    } catch (error) {
      if (!token || error.status !== 401) throw error;
      clearSession();
      return signedOut(error.message);
    }
    if (!token && !demo.allowRoleHeader) return signedOut();
    day = demo.businessDate;
    time = demo.businessTime;
    const requested = q.get("role") || sessionStorage.getItem(selectionKey);
    const available = Object.keys(demo.roles);
    role = Object.hasOwn(demo.roles, requested) ? requested : [initial[screen], ...available].find(
      candidate => available.includes(candidate) && demo.screens[screen].roles.includes(candidate));
    if (!role) {
      role = available[0];
      if (!role) {
        if (token) await api("/api/logout", {});
        clearSession();
        return signedOut("Tài khoản chưa có vai trò được cấp tại thời điểm này.");
      }
    }
    sessionStorage.setItem(selectionKey, role);
    const note = requested && !Object.hasOwn(demo.roles, requested) ? "Vai trò đã chọn không còn hiệu lực." : "";
    if (!demo.screens[screen].roles.includes(role)) {
      const target = DemoNav.firstAllowedScreen(demo, role);
      return location.replace(href(target, {note: note || "Vai trò đang dùng không có quyền mở MH-" + screen + "."}));
    }
    shell();
    workday = Workday.mount({demo,role,day,time,api,host:$("wd-tools")});
    await load();
    workday.refresh();
    if (q.get("detail")==="1" && currentRecord) {
      const panel = data.panels.find(p => p.key===panelKey);
      const row = panel?.rows.find(r => String(r.id)===currentRecord);
      if (row && (panelKey!=="debts" || screen!=="13" || isPayable(row))) openDetail(panel,row);
      else message("Hồ sơ không còn trong phạm vi đang xem. Hãy tìm lại theo tên hoặc mã.", true);
    }
    if (q.get("note") || note) message(q.get("note") || note, true);
  } catch (error) {
    console.error(error);
    if ($("api-message")) loadFailed(error);
    else window.showLoadError(error.message);
  }
})();
