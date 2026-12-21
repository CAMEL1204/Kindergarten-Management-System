
"use strict";

(async () => {
  const screen = location.pathname.match(/mh-(\d{2})\//)?.[1];
  const q = new URLSearchParams(location.search);
  const $ = (id) => document.getElementById(id);
  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
  const names = {
    id: "ID", ma: "Mã", ho_ten: "Họ tên", ngay_hoc: "Ngày", ngay: "Ngày", lop: "Lớp", tre: "ID trẻ",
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
    quyet_dinh: "Quyết định", donNghi: "ID đơn nghỉ", bienDong: "ID biến động",
    nam_hoc: "Năm học", chuc_danh: "Chức danh", ghi_chu: "Ghi chú", luotDon: "ID lượt đón",
    dot: "ID hồ sơ tiếp nhận", tiep_nhan: "Hồ sơ tiếp nhận", con_thieu: "Còn thiếu", kenh: "Kênh",
    ngay_sinh: "Ngày sinh", ngay_du_kien: "Ngày học dự kiến", ngay_dang_ky: "Ngày đăng ký", doi_chieu: "Đối chiếu",
    loai_giay: "Loại giấy tờ", ho_ten_giam_ho: "Họ tên giám hộ", che_do: "Chế độ", ma_dot: "Mã đợt",
    van_hanh: "Vận hành", quyet_dinh_gvcn: "Quyết định GVCN", gvcn_de_xuat: "GVCN đề xuất", lop_nguon: "Lớp năm trước",
    chuyen_tiep: "Chuyển tiếp", ngoai_le: "Ngoại lệ", phuong_an_gvcn: "Phương án GVCN", so_quyet_dinh: "Số quyết định",
    xu_ly: "Xử lý", lop_dich: "Lớp đích", ho_so: "Hồ sơ", luc_kich_hoat: "Vào vận hành lúc", y_kien: "Ý kiến",
    ban_giao_ghi_nhan: "Bản bàn giao", luc_tao_ban_giao: "Ghi bàn giao lúc", nhan_ho_cho: "Nhận hộ",
    nguoi_ban_giao: "Người bàn giao", nguoi_bao: "Người báo", luc_tiep_nhan: "Lúc tiếp nhận", email: "Email", sdt: "SĐT",
    nhom_tuoi: "Nhóm tuổi", ngay_hieu_luc: "Ngày hiệu lực", chi_tieu: "Chỉ tiêu", luc_trinh: "Lúc trình",
    luc_duyet: "Lúc duyệt", luc_khoa_ngay: "Lúc khóa ngày", luc_ban_giao: "Mốc bàn giao", lopDich: "ID lớp đích",
    xepLop: "ID xếp lớp", ghi_chu_duyet: "Ghi chú duyệt",
    quan_he: "Quan hệ với trẻ", noi_dung: "Nội dung", can_cu: "Căn cứ",
    loai: "Loại", so_giay: "Số giấy", moc_nop: "Mốc nộp", hen_bo_sung: "Hẹn bổ sung",
    ngay_nhan: "Ngày nhận", luc_hieu_luc: "Thời điểm hiệu lực", luc_thu_hoi: "Thời điểm thu hồi",
  };
  const label = (key) => names[key] || key.replaceAll("_", " ");
  const format = (value) => Array.isArray(value) ? value.join(", ") : typeof value === "number" ?
    new Intl.NumberFormat("vi-VN").format(value) : value ?? "";
  const initial = { "01":"bgh", "02":"bgh", "03":"bgh", "04":"vp", "05":"vp", "06":"vp", "07":"vp",
    "08":"gv", "09":"gv", "10":"gv", "11":"gv", "12":"kt", "13":"kt", "14":"bgh" };
  const defaults = { fees:"catalog", directory:"classes", week:"menu", day:"attendance", mine:"mine",
    don:"checkin", tra:"checkout", nghi:"absences", history:"roster" };
  const startingPanel = { "08":"checkin", "09":"attendance", "11":"batches" };
  const selectionKey = "kindergarten-api-role";
  const sessionKey = "kindergarten-session";
  let token = sessionStorage.getItem(sessionKey);
  const requestedPanel = defaults[q.get("tab")] || q.get("tab");
  let demo, data, panelKey = requestedPanel || startingPanel[screen], role;
  let currentRecord = q.get("record");
  let facet = "", facetValue = "";
  const teacherMeals = () => screen === "11" && role.startsWith("gv");
  const teacherMealPanels = ["batches", "adjust"];
  const officeLayouts = {
    "02": {tabs:{classes:"Lớp", class_references:"Năm học & nhóm tuổi"}, primary:{classes:"class", class_references:"catalog"}},
    "04": {tabs:{intakes:"Đợt tiếp nhận", children:"Hồ sơ trẻ"}, lookup:"Tra cứu hồ sơ",
      primary:{intakes:"intake", children:"intake", contacts:"recipient"}, imports:["intakes","children"]},
    "05": {tabs:{unassigned:"Chờ xếp lớp", roster:"Danh sách & sĩ số", openings:"Mở lớp năm học"},
      lookup:"Tra cứu xếp lớp", primary:{unassigned:"placement", openings:"opening"}, imports:["unassigned"]},
    "06": {tabs:{staff:"Hồ sơ nhân sự", changes:"Biến động nhân sự", staff_follow_up:"Giấy tờ cần xử lý"},
      lookup:"Tra cứu nhân sự", primary:{staff:"staff"}},
    "07": {tabs:{plans:"Phương án phân công", schedule:"Lịch & dạy thay"}, lookup:"Đối chiếu lịch",
      primary:{plans:"plan", schedule:"assignment"}},
    "08": {tabs:{absences:"Báo nghỉ"}, lookup:"Tra cứu giao nhận", primary:{absences:"absence"}},
    "14": {tabs:{mine:"Báo cáo của tôi"}, lookup:"Tra cứu báo cáo", primary:{mine:"report"}},
  };
  const officeLayout = () => role === "vp" ? officeLayouts[screen] : null;
  const principalLayouts = {
    "01": {tabs:{account_follow_up:"Tài khoản cần đối chiếu", accounts:"Tài khoản", grants:"Quyền đã cấp"},
      lookup:"Tra cứu quản trị", primary:{accounts:"account"}},
    "02": {tabs:{decision_queue:"Chờ duyệt", catalog:"Danh mục & biểu phí", classes:"Lớp", waivers:"Miễn giảm"},
      lookup:"Tra cứu danh mục", primary:{catalog:"catalog", classes:"class"}},
    "03": {tabs:{current_config:"Cấu hình đang áp dụng"}, lookup:"Lịch sử áp dụng",
      primary:{current_config:"config", config:"config"}},
    "04": {tabs:{decision_queue:"Chờ quyết định", children:"Hồ sơ trẻ"}, lookup:"Tra cứu hồ sơ"},
    "05": {tabs:{decision_queue:"Chờ quyết định", roster:"Tra cứu lớp"}, lookup:"Đối chiếu xếp lớp"},
    "06": {tabs:{decision_queue:"Biến động chờ xác nhận", staff:"Hồ sơ nhân sự", staff_follow_up:"Giấy tờ cần xử lý"},
      lookup:"Tra cứu nhân sự"},
    "07": {tabs:{decision_queue:"Chờ quyết định"}, lookup:"Đối chiếu lịch"},
    "08": {tabs:{decision_queue:"Chờ quyết định giao nhận"}, lookup:"Tra cứu giao nhận"},
    "09": {tabs:{decision_queue:"Điều chỉnh chờ duyệt"}, lookup:"Tra cứu chuyên cần"},
    "10": {tabs:{decision_queue:"Phiên chờ duyệt"}, lookup:"Tra cứu thực đơn"},
    "12": {tabs:{decision_queue:"Bảng thu chờ duyệt", finance_follow_up:"Cần đối chiếu tài chính"}, lookup:"Đối chiếu bảng thu"},
    "13": {tabs:{decision_queue:"Chứng từ chờ quyết định", finance_follow_up:"Cần đối chiếu tài chính"}, lookup:"Tra cứu tài chính"},
    "14": {tabs:{decision_queue:"Báo cáo chờ duyệt", school:"Tổng hợp toàn trường",
      missing_reports:"Báo cáo chưa gửi theo kế hoạch"}, lookup:"Tra cứu báo cáo"},
  };
  const principalLayout = () => role === "bgh" ? principalLayouts[screen] : null;
  const workLayout = () => principalLayout() || officeLayout();
  let pendingOnly = q.get("pending") === "1";
  let day = q.get("date");
  let time = q.get("time");
  let group = ({ A:"1", B:"2" })[q.get("group")] || q.get("group") || "";
  const dmy = (iso) => String(iso || "").split("-").reverse().join("/");
  const offsetDay = (iso, offset) => {
    const date = new Date(iso + "T00:00:00Z");
    date.setUTCDate(date.getUTCDate() + offset);
    return date.toISOString().slice(0, 10);
  };
  const weekStart = iso => offsetDay(iso, -((new Date(iso + "T00:00:00Z").getUTCDay() + 6) % 7));

  function href(target, context = {}, as = role) {
    const params = new URLSearchParams({ role: as, date: day, time, ...context });
    return "../mh-" + target + "/index.html?" + params;
  }

  function sessionHeaders() {
    return token ? { "X-Session-Token": token, "X-Demo-Role": role || "" } : { "X-Demo-Role": role || "" };
  }

  function clearSession() {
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
    const response = await fetch(url, { headers: { ...sessionHeaders(), "Content-Type": "application/json" },
      ...(body ? { method:"POST", body:JSON.stringify(body) } : {}) });
    const result = await response.json();
    if (!response.ok) {
      const error = new Error(result.error || "Yêu cầu không thành công.");
      error.status = response.status;
      error.field = result.field;
      throw error;
    }
    return result;
  }

  const context = new URLSearchParams({ ...(day ? {date:day} : {}), ...(time ? {time} : {}), ...(group ? {group} : {}) });
  if (screen === "04" && q.get("status")) context.set("status", q.get("status"));
  const url = "/api/screens/" + screen;
  const urlFor = (action) => url + (action ? "/actions/" + action : "") + "?" + context;

  function nav() {
    const sections = [
      ["Hồ sơ & lớp", ["04","05"]], ["Vận hành trong ngày", ["08","09","10","11"]],
      ["Nhân sự & lịch", ["06","07"]], ["Học phí", ["12","13"]], ["Báo cáo", ["14"]],
      ["Quản trị", ["01","02","03"]],
    ];
    const links = (principalLayout() ? '<a class="text-button" href="../index.html?' +
      esc(new URLSearchParams({date:day,time})) + '">Việc chờ duyệt</a>' : "") + sections.map(([name, ids]) => {
      const items = ids.filter(id => demo.screens[id].roles.includes(role));
      return items.length ? '<p class="nav-group">' + esc(name) + "</p>" + items.map(id =>
        '<a href="' + esc(href(id)) + '"' + (id === screen ? ' aria-current="page"' : "") + ">" +
          esc(demo.screens[id].menu || demo.screens[id].title) + "</a>").join("") : "";
    }).join("");
    const html = '<a href="../index.html" class="brand hub-link"><span class="brand-mark" aria-hidden="true">MN</span>Quản lý mầm non</a>' +
      '<nav class="nav" aria-label="Điều hướng chính">' + links + "</nav>";
    $("sidebar").innerHTML = html;
    const menu = document.querySelector("dialog.menu-drawer");
    if (menu) {
      menu.innerHTML = html + '<div class="dialog-actions"><button type="button">Đóng menu</button></div>';
      menu.querySelector("button").onclick = () => menu.close();
      const button = $("menu-open") || document.querySelector(".mobile-menu");
      if (button) button.onclick = () => menu.showModal();
    }
  }

  function shell() {
    const topbar = document.querySelector(".topbar");
    const originalRole = $("role")?.closest(".role-control");
    const session = document.createElement("div");
    session.className = "session-controls";
    if (token) {
      originalRole?.remove();
      const identity = document.createElement("div");
      identity.className = "session-identity";
      const username = document.createElement("strong");
      username.textContent = demo.username;
      const activeRole = document.createElement("span");
      activeRole.textContent = ["gv", "gv2", "gv3"].includes(role) ? "Giáo viên" : demo.roles[role];
      identity.append(username, activeRole);
      session.append(identity);
    }

    if (!token || Object.keys(demo.roles).length > 1) {
      const control = document.createElement("label");
      control.className = "role-control";
      control.textContent = token ? "Làm việc với vai trò" : "Vai trò mẫu";
      const select = document.createElement("select");
      for (const [key, name] of Object.entries(demo.roles)) select.add(new Option(name, key));
      select.value = role;
      control.append(select);
      originalRole?.remove();
      session.append(control);
      select.onchange = () => {
        sessionStorage.setItem(selectionKey, select.value);
        const target = demo.screens[screen].roles.includes(select.value) ? screen :
          Object.keys(demo.screens).find(id => demo.screens[id].roles.includes(select.value));
        const kept = Object.fromEntries(q);
        delete kept.group;
        delete kept.role;
        if (target !== screen) for (const key of ["record","tab","returnRecord","week","status"]) delete kept[key];
        location.href = href(target, kept, select.value);
      };
    }

    if (token) {
      const passwordButton = document.createElement("button");
      passwordButton.type = "button";
      passwordButton.textContent = "Đổi mật khẩu";
      passwordButton.onclick = () => openPasswordDialog();
      session.append(passwordButton);
    }
    const sessionButton = document.createElement("button");
    sessionButton.type = "button";
    sessionButton.textContent = token ? "Đăng xuất" : "Đăng nhập";
    session.append(sessionButton);
    topbar.append(session);
    sessionButton.onclick = async () => {
      if (!token) return signedOut();
      sessionButton.disabled = true;
      try {
        await api("/api/logout", {});
        clearSession();
        location.reload();
      } catch (error) {
        message(error.message, true);
        sessionButton.disabled = false;
      }
    };
    if ($("crumb")) $("crumb").textContent = "MH-" + screen;
    nav();

    $("main").innerHTML = `
      <div class="heading"><div><p class="eyebrow">MH-${screen}</p><h1>${esc(demo.screens[screen].title)}</h1></div></div>
      <form id="api-context" class="context panel"><div class="context-fields">
        <label>Xem ngày <input name="date" type="date" value="${esc(day)}" required></label>
        <label>Tính đến giờ <input name="time" type="time" value="${esc(time)}" required></label>
        <label id="api-group-label" hidden>Lớp <select name="group" id="api-group"><option value="">Tất cả lớp được phép</option></select></label>
        <label id="api-status-label" hidden>Trạng thái <select id="api-status" name="status" disabled>
          <option value="">Tất cả trạng thái</option><option>Đang học</option><option>Chưa xếp lớp</option>
          <option>Chờ duyệt</option><option>Nháp</option><option>Từ chối</option><option>Nghỉ dài ngày</option>
          <option>Bảo lưu</option><option>Thôi học</option><option>Nghỉ học</option>
        </select></label>
        <button type="submit">Xem ngày và giờ này</button>
      </div></form>
      <div id="day-rail" class="day-rail" hidden></div>
      <p id="api-scope" class="notice info" role="status" hidden></p>
      <div id="api-notices" aria-live="polite" hidden></div>
      <p id="api-message" role="status" hidden></p>
      <div id="api-links"></div>
      <section class="panel weekly-menu" id="api-week-menu" aria-labelledby="api-week-title" hidden></section>
      <section class="panel records" id="api-records" aria-label="Dữ liệu nghiệp vụ" hidden>
        <div id="api-main-tabs" class="tabs" aria-label="Chế độ giao nhận" hidden></div>
        <div id="api-tabs" class="tabs demo-tabs" aria-label="Chế độ xem"></div>
        <p class="office-queue-filter" id="api-queue-filter" hidden><span>Đang xem việc chờ xử lý</span>
          <button type="button" class="text-button">Xem tất cả</button></p>
        <div class="table-heading"><h2 id="api-title"></h2><span id="api-count" class="muted"></span>
          <button type="button" class="primary office-primary" id="api-office-primary" hidden></button>
          <button type="button" class="primary" id="api-meal-count" hidden>Chốt suất theo chuyên cần</button>
          <span class="export-actions" id="api-export-actions" hidden>
            <button type="button" class="text-button" data-export="xlsx">Xuất Excel</button>
            <button type="button" class="text-button" data-export="csv">Xuất CSV</button></span></div>
        <div class="filters"><label class="search">Tìm trong danh sách <input id="api-search" type="search"></label>
          <span id="api-facets"></span><span id="api-imports"></span>
          <button type="button" class="primary" id="api-single-action" hidden></button>
          <label id="api-actions-label" hidden>Việc cần làm <select id="api-actions"></select></label></div>
        <div id="api-selection" class="selection" hidden></div>
        <div class="table-scroll" tabindex="0" role="region" aria-label="Bảng dữ liệu">
          <table><thead id="api-head"></thead><tbody id="api-rows"></tbody></table>
        </div>
      </section>
      <dialog id="api-drawer" class="drawer" aria-labelledby="api-drawer-title">
        <header class="dialog-header"><h2 id="api-drawer-title"></h2><button type="button" id="api-close" class="close" aria-label="Đóng">×</button></header>
        <form id="api-form" class="demo-form"><div class="dialog-body" id="api-fields"></div>
          <p id="api-error" class="notice" role="alert" hidden></p>
          <footer class="dialog-actions"><button type="submit" class="primary" id="api-save">Lưu thay đổi</button>
            <button type="submit" id="api-save-alt" hidden></button></footer>
        </form>
      </dialog>`;
    $("api-close").onclick = () => $("api-drawer").close();
    // Thông báo kiểm tra của trình duyệt đổi sang tiếng Việt, nêu tên ô và cách sửa.
    const fieldName = (el) => (el.closest("label")?.firstChild?.textContent || el.getAttribute("aria-label") || "ô này").trim();
    const fieldProblem = (el) => {
      const v = el.validity, name = fieldName(el);
      if (v.valueMissing) return el.tagName === "SELECT" ? "Chưa chọn \"" + name + "\". Chọn một mục trong danh sách." :
        el.type === "checkbox" ? "Cần tích \"" + name + "\" trước khi lưu." : "Chưa nhập \"" + name + "\". Điền ô này rồi bấm lại.";
      const shown = (value) => el.type === "date" ? dmy(value) : value;
      if (v.rangeUnderflow) return el.type === "date" ? "\"" + name + "\" không được trước " + shown(el.min) + ". Chọn ngày từ " + shown(el.min) + " trở đi." :
        "\"" + name + "\" nhỏ hơn mức cho phép (tối thiểu " + el.min + "). Nhập giá trị lớn hơn hoặc bằng " + el.min + ".";
      if (v.rangeOverflow) return el.type === "date" ? "\"" + name + "\" không được sau " + shown(el.max) + ". Chọn ngày trước hoặc đúng " + shown(el.max) + "." :
        "\"" + name + "\" lớn hơn mức cho phép (tối đa " + el.max + "). Nhập giá trị nhỏ hơn hoặc bằng " + el.max + ".";
      if (v.typeMismatch || v.badInput || v.patternMismatch) return "\"" + name + "\" chưa đúng định dạng. Kiểm tra lại và nhập theo mẫu của ô.";
      if (v.tooLong) return "\"" + name + "\" quá dài. Rút ngắn tối đa " + el.maxLength + " ký tự.";
      return "";
    };
    $("api-drawer").addEventListener("invalid", (event) => {
      event.target.setCustomValidity("");
      event.target.setCustomValidity(fieldProblem(event.target));
      event.target.setAttribute("aria-invalid", "true");
    }, true);
    $("api-drawer").addEventListener("input", (event) => {
      event.target.setCustomValidity?.("");
      event.target.removeAttribute?.("aria-invalid");
    });
    $("api-status").value = q.get("status") || "";
    $("api-context").onsubmit = (event) => {
      event.preventDefault();
      const fields = Object.fromEntries(new FormData(event.currentTarget));
      location.href = href(screen, { ...fields, tab:panelKey || "", ...(pendingOnly ? {pending:"1"} : {}) });
    };
    $("api-search").oninput = drawTable;
    document.querySelectorAll("[data-export]").forEach(button => button.onclick = async () => {
      button.disabled = true;
      try { await download(button.dataset.export); }
      catch (error) { message(error.message, true); }
      finally { button.disabled = false; }
    });
    $("api-actions").onchange = (event) => {
      const action = data.actions.find(a => a.key === event.target.value);
      if (action) openAction(action);
      event.target.value = "";
    };
  }

  // Xuất đúng bảng đang xem, theo phạm vi của vai trò hiện tại (máy chủ lọc và che số giấy tờ).
  async function download(format, receipt) {
    // Danh sách đón/trả theo lớp dựng từ bảng roster nên xuất bảng roster.
    const exported = data?.panels.find(p => p.key === panelKey)?.exportAs || panelKey || "";
    const params = new URLSearchParams({ ...Object.fromEntries(context), panel: exported, format });
    if (receipt != null) params.set("receipt", receipt);
    else {
      params.set("q", $("api-search").value.trim());
      if (facet && facetValue) {
        params.set("facet", facet);
        params.set("value", facetValue);
      }
    }
    await downloadFile(url + "/export?" + params, "bang." + format);
  }

  async function downloadFile(address, fallback) {
    const response = await fetch(address, { headers: sessionHeaders() });
    if (!response.ok) {
      const result = await response.json().catch(() => ({}));
      throw new Error(result.error || "Không xuất được bảng.");
    }
    const header = response.headers.get("Content-Disposition") || "";
    const name = decodeURIComponent(header.match(/filename\*=UTF-8''([^;]+)/)?.[1] || fallback);
    const link = document.createElement("a");
    link.href = URL.createObjectURL(await response.blob());
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }

  function message(text, error = false) {
    $("api-message").hidden = !text;
    $("api-message").className = error ? "notice error" : "notice";
    $("api-message").textContent = text;
  }

  function drawerError(error) {
    $("api-error").textContent = error.message;
    $("api-error").hidden = false;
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
          await load();
          message("Đã nhập " + result.saved + " dòng từ tệp.");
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

  function printReceipt(row) {
    const page = window.open("", "_blank", "popup,width=800,height=650");
    if (!page) {
      const frame = document.createElement("iframe");
      frame.title = "Bản in biên lai";
      frame.style.cssText = "position:fixed;width:1px;height:1px;left:-10000px;border:0";
      document.body.append(frame);
      writeReceipt(frame.contentWindow, row);
      frame.contentWindow.addEventListener("afterprint", () => frame.remove(), { once: true });
      return;
    }
    writeReceipt(page, row);
  }

  function writeReceipt(page, row) {
    if (page.opener) page.opener = null;
    const fields = ["ma","ho_ten","ngay_thu","phuong_thuc","so_tien","so_thu","da_phan_bo","du_con_lai","nguoi_thu","trang_thai"];
    page.document.write('<!doctype html><html lang="vi"><meta charset="utf-8"><title>Biên lai ' +
      esc(row.so_bien_lai) + '</title><style>body{font:16px system-ui;margin:3rem;color:#171717}dl{display:grid;' +
      'grid-template-columns:12rem auto;gap:.7rem}dt{font-weight:600}dd{margin:0}</style><main><h1>Biên lai thu tiền</h1>' +
      '<p>Số biên lai ' + esc(row.so_bien_lai) + '</p><dl>' + fields.map(key => "<dt>" + esc(label(key)) +
        "</dt><dd>" + esc(format(row[key])) + "</dd>").join("") + "</dl></main></html>");
    page.document.close();
    page.focus();
    window.requestAnimationFrame(() => page.print());
  }

  async function load() {
    let outOfScope = "";
    try {
      data = await api(urlFor());
    } catch (error) {
      // MH-08: lớp đang chọn không còn trong phạm vi ở ngày hoặc giờ mới. Mở các lớp được giao và nói rõ vì sao.
      if (screen !== "08" || error.status !== 403 || !group) throw error;
      outOfScope = "Lớp " + (classCodes()[group] || (/^\D/.test(q.get("group") || "") ? q.get("group") : "đã chọn")) +
        " nằm ngoài phạm vi ngày " + dmy(day) + " lúc " + time + ".";
      context.delete("group");
      group = "";
      data = await api(urlFor());
    }
    if (screen === "10" && role.startsWith("gv")) {
      $("api-context").hidden = true;
      drawTeacherMenu();
      return;
    }
    if (screen === "08") {
      rememberClassCodes(data.groups);
      const roster = data.panels.find(p => p.key === "roster");
      if (roster) data.panels.unshift(
        { key:"checkin", title:"Đón theo danh sách lớp", rows:roster.rows, exportAs:"roster" },
        { key:"checkout", title:"Trả theo danh sách lớp", rows:roster.rows, exportAs:"roster" });
      drawScope(outOfScope);
    }
    if (workLayout() && (!panelKey || (!requestedPanel && ["08","09"].includes(screen) &&
        ["checkin","attendance"].includes(panelKey)))) {
      panelKey = Object.keys(workLayout().tabs)[0];
    }
    if (teacherMeals() && !teacherMealPanels.includes(panelKey)) panelKey = "batches";
    if (!data.panels.some(p => p.key === panelKey) && !(principalLayout() && ["decision_queue","current_config"].includes(panelKey))) {
      panelKey = workLayout() ? Object.keys(workLayout().tabs)[0] : data.panels[0]?.key;
    }
    const filter = $("api-group");
    $("api-group-label").hidden = !["04","08","09","10","11"].includes(screen) || !data.groups.length;
    filter.innerHTML = '<option value="">Tất cả lớp được phép</option>' +
      data.groups.map(g => '<option value="' + g.id + '">' + esc(g.ma) + "</option>").join("");
    // Giáo viên chỉ được giao một lớp trong ngày: mở đúng lớp đó, dữ liệu đã được máy chủ lọc theo lớp/ca.
    filter.value = group || (["08","09","11"].includes(screen) && data.groups.length === 1 ? String(data.groups[0].id) : "");
    if (!teacherMeals()) drawNotices();
    $("api-imports").innerHTML = (screen === "04" && can("intake") && !officeLayout() ?
      '<button type="button" class="primary" id="api-intake-new">Tạo hồ sơ tiếp nhận</button> ' : "") +
      data.imports.map(profile =>
      '<button type="button" data-import="' + esc(profile.key) + '">' +
      esc(officeLayout() ? ({intakes:"Nhập hồ sơ hàng loạt",placements:"Nhập xếp lớp hàng loạt"})[profile.key] || profile.title :
        profile.title) + '</button>').join(" ");
    $("api-imports").querySelectorAll("[data-import]").forEach(button => button.onclick = () =>
      openImport(data.imports.find(profile => profile.key === button.dataset.import)));
    if ($("api-intake-new")) $("api-intake-new").onclick = () => openIntake();
    const next = {
      "04": ["05", "unassigned", "Mở xếp lớp"], "08": ["09", "attendance", "Mở điểm danh"],
      "09": ["11", "batches", "Mở suất ăn"], "12": ["13", "receipts", "Mở thu tiền và biên lai"],
    }[screen];
    if (next && demo.screens[next[0]].roles.includes(role)) {
      data.links.unshift({screen: next[0], label: next[2], context: {tab: next[1], ...(group ? {group} : {})}});
    }
    let links = data.links.map(link => '<a class="text-button" href="' + esc(href(link.screen, link.context)) +
      '">' + esc(link.label) + "</a>");
    if (screen === "11" && q.get("returnRecord")) {
      links.push('<a class="text-button" href="' + esc(href("10", { tab:"meals", record:q.get("returnRecord"),
        group, week:q.get("week") || "" })) + '">Quay lại bữa trong thực đơn</a>');
    }
    $("api-links").innerHTML = links.join(" ");
    drawRail();
    $("api-records").hidden = false;
    drawTable();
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
    const approved = new Map();
    for (const menu of panelRows("menu")) {
      if (menu.trang_thai === "Đã duyệt" && (!approved.has(menu.tuan) || approved.get(menu.tuan).phien < menu.phien)) {
        approved.set(menu.tuan, menu);
      }
    }
    const mealsByWeek = new Map();
    for (const meal of panelRows("meals")) {
      if (approved.get(meal.tuan)?.id !== meal.thucDon || !["Trưa", "Xế"].includes(meal.bua)) continue;
      if (!mealsByWeek.has(meal.tuan)) mealsByWeek.set(meal.tuan, new Map());
      mealsByWeek.get(meal.tuan).set(meal.ngay + meal.bua, meal.mon);
    }
    const firstWeek = [offsetDay(currentWeek, -7), ...mealsByWeek.keys()].sort()[0];
    const lastWeek = [currentWeek, ...mealsByWeek.keys()].sort().at(-1);
    const weekdays = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"];
    const section = $("api-week-menu");
    section.innerHTML = `<div class="weekly-menu-header">
      <h2 id="api-week-title"><button type="button" id="api-week-range" popovertarget="api-week-picker">
        <span id="api-week-range-text" aria-live="polite"></span>
      </button></h2>
      <button type="button" id="api-week-current">Hôm nay</button>
      <div id="api-week-picker" class="weekly-menu-picker" popover>
        <form id="api-week-form">
          <label>Chọn ngày trong tuần
            <input type="date" id="api-week-date" min="${firstWeek}" max="${offsetDay(lastWeek, 6)}" required autofocus>
          </label>
          <p class="muted" id="api-week-error" role="status" hidden></p>
          <button type="submit" class="primary">Xem tuần</button>
        </form>
      </div>
    </div>
    <p class="muted weekly-menu-empty" id="api-week-empty" hidden>Tuần này chưa có thực đơn trưa và xế đã duyệt.</p>
    <table class="weekly-menu-table" aria-labelledby="api-week-title">
      <thead><tr><th scope="col">Ngày</th><th scope="col">Bữa trưa</th><th scope="col">Bữa xế</th></tr></thead>
      <tbody id="api-week-days"></tbody>
    </table>`;
    const range = $("api-week-range");
    const picker = $("api-week-picker");
    const dateInput = $("api-week-date");
    const error = $("api-week-error");

    function showWeek(week, selectedDay = week) {
      const dishes = mealsByWeek.get(week);
      const period = dmy(week) + " – " + dmy(offsetDay(week, 6));
      $("api-week-range-text").textContent = period;
      range.setAttribute("aria-label", "Chọn tuần · " + period);
      dateInput.value = selectedDay;
      error.hidden = true;
      $("api-week-empty").hidden = Boolean(dishes?.size);
      $("api-week-days").innerHTML = weekdays.map((label, offset) => {
        const date = offsetDay(week, offset);
        const today = date === day;
        return `<tr${today ? ' class="weekly-menu-today"' : ""}>
          <th scope="row"><span>${label}</span>
            <time datetime="${date}"${today ? ' aria-current="date"' : ""}>${dmy(date).slice(0, 5)}</time>
            ${today ? '<small class="weekly-menu-today-label">Hôm nay</small>' : ""}
          </th>
          <td>${dishes?.get(date + "Trưa") ? esc(dishes.get(date + "Trưa")) : '<span class="muted">—</span>'}</td>
          <td>${dishes?.get(date + "Xế") ? esc(dishes.get(date + "Xế")) : '<span class="muted">—</span>'}</td>
        </tr>`;
      }).join("");
    }

    dateInput.oninput = () => { error.hidden = true; };
    $("api-week-form").onsubmit = (event) => {
      event.preventDefault();
      const chosen = dateInput.value;
      const week = weekStart(chosen);
      if (week > currentWeek && !mealsByWeek.has(week)) {
        error.textContent = "Tuần được chọn chưa có thực đơn đã duyệt.";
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

  // Lời nhắc theo mốc do máy chủ tính; nút trên lời nhắc gửi đúng thao tác với lớp/bữa đã điền sẵn.
  function drawNotices() {
    const box = $("api-notices");
    const notices = teacherMeals() && panelKey !== "batches" ? [] : data.notices || [];
    box.hidden = !notices.length;
    box.innerHTML = notices.map((notice, index) => '<p class="notice' + (notice.tone === "warning" ? "" : " info") + '">' +
      "<span>" + esc(notice.text) + "</span>" + (notice.action && !teacherMeals() ? '<button type="button" class="primary" data-notice="' +
      index + '">' + esc(notice.action.label) + "</button>" : "") + "</p>").join("");
    box.querySelectorAll("[data-notice]").forEach(button => button.onclick = async () => {
      const action = notices[button.dataset.notice].action;
      button.disabled = true;
      try {
        const result = await api(urlFor(action.key), action.data);
        await load();
        message(action.label + " · đã ghi" + (result.id != null ? " #" + result.id : "") + ".");
      } catch (error) {
        message(error.message, true);
        button.disabled = false;
      }
    });
  }

  const rowActions = {
    account_follow_up:{account_state:"*"}, accounts:{account_state:"Hoạt động|Khóa"}, grants:{revoke:"*"},
    catalog:{catalog_submit:"Nháp",catalog_approve:"Chờ duyệt",catalog_end:"Đã duyệt",catalog_cancel:"Nháp"},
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
  const statusOnly = new Set(Object.values(rowActions).flatMap(group => Object.keys(group)));
  const principalQueues = {
    "01":[["account_follow_up","account_state","Tài khoản cần đối chiếu"]],
    "02":[["catalog","catalog_approve","Mục danh mục"],["classes","class_approve","Hiệu lực lớp"],
      ["waivers","waiver_decide","Đơn miễn giảm"]],
    "04":[["intakes","intake_decide","Tiếp nhận trẻ"],["history","birthdate_decide","Sửa ngày sinh","ngay_sinh"],
      ["history","guardian_main_decide","Đổi giám hộ chính","chinh"]],
    "05":[["moves","placement_decide","Xếp lớp và biến động"],["openings","opening_decide","Mở lớp năm học"]],
    "06":[["changes","staff_confirm","Biến động nhân sự"]],
    "07":[["plans","plan_decide","Phương án phân công"],["schedule","substitute_decide","Dạy thay"],
      ["leave","leave_decide","Đơn nghỉ ngắn"]],
    "08":[["requests","pickup_decide","Nhận trẻ hộ"],["departures","cancel_decide","Hủy lượt trả"]],
    "09":[["adjustments","attendance_decide","Điều chỉnh chuyên cần"]],
    "10":[["menu","menu_decide","Duyệt thực đơn"]],
    "12":[["bill","bill_decide","Duyệt bảng thu"]],
    "13":[["vouchers","voucher_decide","Quyết định và hạch toán"]],
    "14":[["inbox","report_decide","Duyệt báo cáo"]],
  };
  const recordStatus = (key, row) => (key === "changes" ? row.ket_qua : null) ||
    row.trang_thai || row.quyet_dinh || row.ket_qua || "";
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
    { title:"Trả", keys:["checkout","departures","recipients","late_pickup"] },
    { title:"Nhận trẻ hộ", keys:["requests"] },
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

  function pickPanel(key) {
    panelKey = key;
    pendingOnly = false;
    currentRecord = null;
    facet = facetValue = "";
    picked.clear();
    $("api-search").value = "";
    drawTable();
  }

  function drawTable() {
    if (!data) return;
    const principal = principalLayout();
    const queue = principal && panelKey === "decision_queue";
    const currentConfig = principal && panelKey === "current_config";
    const records = queue ? principalQueue() : [];
    const panel = queue ? {key:panelKey, title:principal.tabs[panelKey], rows:[]} :
      currentConfig ? {key:panelKey, title:principal.tabs[panelKey],
        rows:panelRows("config").filter(row => row.tu_ngay <= day && (!row.den_ngay || day < row.den_ngay)).slice(0, 1)} :
      data.panels.find(p => p.key === panelKey);
    if (!panel) return;
    $("api-export-actions").hidden = Boolean(queue || currentConfig || (principal && pendingOnly)) ||
      (role.startsWith("gv") && (screen !== "14" || panel.key !== "mine"));
    const showStatus = screen === "04" && !role.startsWith("gv") && (!principal || panelKey === "children");
    $("api-status-label").hidden = !showStatus;
    $("api-status").disabled = !showStatus;
    const office = workLayout();
    const activeTab = handoffTabs.find(tab => tab.keys.includes(panelKey));
    if (screen === "08" && !office) {
      $("api-main-tabs").hidden = false;
      $("api-main-tabs").innerHTML = handoffTabs.map(tab => '<button type="button" data-key="' + tab.keys[0] +
        '" aria-pressed="' + (tab === activeTab) + '">' + tab.title + '</button>').join("");
      $("api-main-tabs").querySelectorAll("button").forEach(button => button.onclick = () => {
        pickPanel(button.dataset.key);
        $("api-main-tabs").querySelector('[aria-pressed="true"]').focus();
      });
    }
    const teacherProfiles = screen === "04" && role.startsWith("gv");
    const panels = office ? Object.entries(office.tabs).flatMap(([key,title]) =>
      data.panels.some(p => p.key === key) || (principal && ["decision_queue","current_config"].includes(key)) ? [{key,title}] : []) :
      screen === "08" ? data.panels.filter(p => activeTab?.keys.includes(p.key)) :
      teacherProfiles ? data.panels.filter(p => ["children","care"].includes(p.key)) :
        teacherMeals() ? data.panels.filter(p => teacherMealPanels.includes(p.key)) : data.panels;
    const lookup = office?.lookup ? data.panels.filter(p =>
      !Object.hasOwn(office.tabs, p.key) && (!p.exportAs || p.key === panelKey)) : [];
    $("api-tabs").hidden = panels.length <= 1 && !lookup.length;
    $("api-tabs").innerHTML = panels.map(p => '<button type="button" data-panel="' + esc(p.key) +
      '" aria-pressed="' + (p.key === panelKey) + '">' + esc(office?.tabs[p.key] || p.title) + "</button>").join("") +
      (lookup.length ? '<select id="api-office-lookup" aria-label="' + esc(office.lookup) + '">' +
        '<option value="">' + esc(office.lookup) + '</option>' + lookup.map(p =>
          '<option value="' + esc(p.key) + '"' + (p.key === panelKey ? " selected" : "") + '>' +
          esc(officePanelTitle(p)) + '</option>').join("") + '</select>' : "");
    $("api-tabs").querySelectorAll("[data-panel]").forEach(button => button.onclick = () => {
      pickPanel(button.dataset.panel);
      $("api-tabs").querySelector('[aria-pressed="true"]').focus();
    });
    if ($("api-office-lookup")) $("api-office-lookup").onchange = (event) => {
      if (!event.target.value) return;
      pickPanel(event.target.value);
      $("api-office-lookup").focus();
    };
    // MH-08 ghi đón, trả và báo nghỉ ngay trên dòng của trẻ, không nhập ID qua danh sách thao tác.
    // MH-04 lập và bổ sung hồ sơ tiếp nhận bằng biểu mẫu riêng (nút Tạo hồ sơ tiếp nhận, Mở hồ sơ trên dòng).
    const actions = teacherMeals() ? data.actions.filter(a => panelKey === "adjust" &&
      ["meal_adjust","meal_receive"].includes(a.key)) :
      data.actions.filter(a => !statusOnly.has(a.key) && !(screen === "08" && onRow.has(a.key)) &&
      (a.key !== "pickup_request" || panelKey === "requests") &&
      !(screen === "04" && intakeForm.has(a.key)));
    const primary = office && data.actions.find(action => action.key === office.primary?.[panelKey]);
    const officeButton = $("api-office-primary");
    officeButton.hidden = !primary;
    officeButton.textContent = primary ? officeActionTitle(primary) : "";
    officeButton.onclick = primary ? () => {
      if (primary.key === "intake") return openIntake();
      openAction(primary, panelKey === "unassigned" ? {loai:"Xếp mới"} : {});
    } : null;
    const singleAction = !office && screen === "07" && actions.length === 1 ? actions[0] : null;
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
      button.hidden = panelKey !== "batches" || !count;
      button.onclick = () => openAction(count, { lop: data.groups.length === 1 ? data.groups[0].id : "" });
      drawNotices();
    }
    const pendingFilter = $("api-queue-filter");
    pendingFilter.hidden = !principal || !pendingOnly || Boolean(queue || currentConfig);
    pendingFilter.querySelector("button").onclick = () => {
      pendingOnly = false;
      drawTable();
      $("api-office-lookup")?.focus();
    };
    const facetKeys = ["lop","loai","loai_nhan_su","chuc_danh","trang_thai","quyet_dinh",
      "ca","vai_tro","ky","phuong_thuc","doi_chieu"];
    const keys = ["05","06","07","13"].includes(screen)
      ? facetKeys.filter(key => panel.rows.some(row => row[key] != null)) : [];
    const values = [...new Set(panel.rows.map(row => row[facet]).filter(value => value != null))].sort();
    const selectOptions = options => options.map(option =>
      '<option value="' + esc(option) + '">' + esc(facetKeys.includes(option) ? label(option) : option) + '</option>').join("");
    const controls = $("api-facets");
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
    $("api-selection").hidden = true;
    if (panel.exportAs && !office) return drawHandoff(panel);
    const search = $("api-search").value.trim().toLocaleLowerCase("vi");
    if (queue) return drawPrincipalQueue(panel.title, records, search);
    const sourceRows = principal && pendingOnly ? [...new Set(principalQueue(panel.key).map(item => item.row))] : panel.rows;
    const filtered = sourceRows.filter(row => !facetValue || String(row[facet]) === facetValue)
      .filter(row => Object.entries(row).filter(([key]) => !key.startsWith("_"))
      .map(([, value]) => value).join(" ").toLocaleLowerCase("vi").includes(search));
    const identifier = panel.key === "adjust" ? "bangChot" : "id";
    const rows = currentRecord ? [...filtered].sort((a,b) =>
      Number(String(b[identifier]) === currentRecord) - Number(String(a[identifier]) === currentRecord)) : filtered;
    $("api-title").textContent = office ? officePanelTitle(panel) : panel.title;
    const hideCount = (screen === "09" && role.startsWith("gv") && panel.key === "attendance") ||
      (teacherMeals() && panel.key === "batches") ||
      (screen === "07" && role.startsWith("gv") && panel.key === "schedule") ||
      (screen === "14" && role.startsWith("gv") && panel.key === "mine");
    $("api-count").hidden = hideCount;
    $("api-count").textContent = hideCount ? "" : rows.length + " mục";
    if (office && screen === "05" && panel.key === "roster") {
      $("api-count").textContent = panelRows("rollup").map(item => "Lớp " + item.ma + " · " + item.si_so + " trẻ").join(" · ");
    }
    if (screen === "07" && role.startsWith("gv") && panel.key === "schedule") return drawTeacherSchedule(rows);
    const cols = Object.keys(panel.rows[0] || {}).filter(key => !key.startsWith("_"));
    const summary = office ? officeSummaryFields[panel.key] || [] :
      teacherProfiles && panel.key === "children" ? ["lop","ngay_sinh"] :
      cols.filter(k => !["id","ma","ho_ten","trang_thai","quyet_dinh","ket_qua","con_thieu"].includes(k)).slice(0,3);
    $("api-head").innerHTML = '<tr><th scope="col">Tên / Mã</th><th scope="col">Trạng thái</th>' +
      '<th scope="col" class="optional-col">Tóm tắt</th><th scope="col">Thao tác</th></tr>';
    $("api-rows").innerHTML = rows.map((row, index) => {
      const status = row.trang_thai || row.quyet_dinh || row.ket_qua ||
        (office && screen === "05" && panel.key === "roster" ? "Đang học" : "");
      const main = office ? officeRowTitle(panel.key, row) :
        row.so_bien_lai || row.ho_ten || row.ma || row.bua || row.loai || row.thao_tac || "Mục số " + (row.id ?? index + 1);
      const sub = [row.ho_ten ? row.ma : ""].filter(Boolean).join(" · ");
      const contextual = office ? officeRowActions(panel.key, row).filter(item => item.inline) : [];
      return '<tr' + (String(row[identifier]) === currentRecord ? ' class="api-selected"' : "") +
        '><td><strong>' + esc(main) + '</strong><span class="meta">' + esc(sub) + '</span></td><td>' +
        (status ? '<span class="badge ' + toneFor(status) + '">' + esc(status) + "</span>" : "") +
        (row.con_thieu ? '<span class="meta missing">Còn thiếu: ' + esc(row.con_thieu) + "</span>" : "") +
        '</td><td class="optional-col">' + summary.map(col =>
          row[col] == null ? "" : '<span class="meta">' + esc((office ? officeLabel(col) : label(col)) + " · " +
            (office ? officeValue(col, row[col]) : format(row[col]))) + '</span>').join("") +
        '</td><td><button type="button" data-row="' + index + '" aria-label="Mở chi tiết: ' + esc(main) + '">Mở chi tiết</button> ' +
        contextual.map(item => '<button type="button" data-office-row="' + index + '" data-office-action="' +
          esc(item.key) + '">' + esc(item.title) + '</button>').join(" ") + '</td></tr>';
    }).join("") || '<tr><td class="empty" colspan="4">Không có mục nào khớp. Xóa ô tìm kiếm hoặc đổi bộ lọc để xem thêm.</td></tr>';
    $("api-rows").querySelectorAll("[data-row]").forEach(button => button.onclick = () => openDetail(panel, rows[button.dataset.row]));
    $("api-rows").querySelectorAll("[data-office-row]").forEach(button => button.onclick = () => {
      const item = officeRowActions(panel.key, rows[button.dataset.officeRow]).find(a => a.key === button.dataset.officeAction);
      openAction(item.action, item.values, item.title);
    });
  }

  function drawPrincipalQueue(title, records, search) {
    const rows = records.filter(({kind,row}) => [kind,...Object.values(row)].join(" ").toLocaleLowerCase("vi").includes(search));
    $("api-title").textContent = title;
    $("api-count").hidden = false;
    $("api-count").textContent = rows.length ? rows.length + " việc chờ xử lý" : "";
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
  const onRow = new Set(["trip", "group_arrival", "absence"]);
  const picked = new Set();
  const results = new Map();
  const codesKey = "kindergarten-class-codes";
  const can = (key) => data.actions.some(a => a.key === key);
  const tone = { "Chưa ghi":"danger" };
  const badge = (text) => '<span class="badge ' + (tone[text] || toneFor(text)) + '">' + esc(text) + "</span>";
  const facts = (items) => '<dl class="facts">' + items.map(([key, value]) =>
    "<dt>" + esc(key) + "</dt><dd>" + esc(value || "—") + "</dd>").join("") + "</dl>";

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
    const grouped = checkin && can("group_arrival");
    const search = $("api-search").value.trim().toLocaleLowerCase("vi");
    const rows = panel.rows.filter(row => [row.ma, row.ho_ten, row.lop, row.trang_thai].join(" ")
      .toLocaleLowerCase("vi").includes(search));
    // Đón nhóm chỉ cho trẻ chưa đón và không có báo nghỉ; trẻ có báo nghỉ đón riêng để xác nhận có mặt.
    const selectable = (row) => grouped && row.trang_thai === "Chưa đón" && !row.bao_nghi;
    for (const id of [...picked]) if (!panel.rows.some(row => row.id === id && selectable(row))) picked.delete(id);
    const pickable = rows.filter(selectable);
    $("api-title").textContent = panel.title;
    $("api-count").hidden = checkin;
    $("api-count").textContent = checkin ? "" : rows.length + " trẻ";
    $("api-head").innerHTML = "<tr>" + (grouped ? '<th scope="col" class="check-cell"><label><input type="checkbox" ' +
      'id="api-pick-all" aria-label="Chọn tất cả trẻ chưa đón đang hiện"' + (pickable.length ? "" : " disabled") +
      "></label></th>" : "") + '<th scope="col">Trẻ</th><th scope="col">Trạng thái</th>' +
      '<th scope="col" class="time">Giờ đón</th><th scope="col" class="time">Giờ trả</th>' +
      '<th scope="col" class="action">Thao tác</th></tr>';
    $("api-rows").innerHTML = rows.map(row => {
      const result = results.get(panel.key + ":" + row.id);
      const buttons = [];
      if (checkin && row.trang_thai === "Chưa đón") {
        if (can("trip")) buttons.push('<button type="button" data-arrive="' + row.id + '" aria-label="Ghi đón ' + esc(row.ho_ten) + '">Ghi đón</button>');
        if (can("absence") && !row.bao_nghi) buttons.push('<button type="button" data-absence="' + row.id + '" aria-label="Ghi báo nghỉ cho ' + esc(row.ho_ten) + '">Ghi báo nghỉ</button>');
      }
      if (!checkin && row.trang_thai === "Đã đón" && can("trip")) {
        buttons.push('<button type="button" class="primary" data-depart="' + row.id + '" aria-label="Ghi trả ' + esc(row.ho_ten) + '">Ghi trả</button>');
      }
      const hint = !checkin && row.trang_thai === "Chưa đón" ? '<span class="meta">Chưa có lượt đón</span>' : "";
      return "<tr" + (picked.has(row.id) ? " data-selected" : "") + ">" +
        (grouped ? '<td class="check-cell">' + (selectable(row) ? '<label><input type="checkbox" data-pick="' + row.id +
          '" aria-label="Chọn ' + esc(row.ho_ten) + '"' + (picked.has(row.id) ? " checked" : "") + "></label>" : "") +
          "</td>" : "") +
        '<td class="child"><b>' + esc(row.ho_ten) + "</b><small>" + esc(row.ma + " · Lớp " + row.lop) + "</small></td>" +
        "<td>" + badge(row.trang_thai) + (row.bao_nghi ? " " + badge("Báo nghỉ") : "") +
          (row.nhan_ho_cho ? " " + badge("Nhận hộ: " + row.nhan_ho_cho) : "") +
          (result ? '<span class="meta">' + badge(result.ok ? "Đã ghi" : "Chưa ghi") + " " + esc(result.text) + "</span>" : "") +
        '</td><td class="time">' + esc(row.gio_don || "—") + '</td><td class="time">' + esc(row.gio_tra || "—") +
        '</td><td class="action">' + (buttons.join(" ") || hint) + "</td></tr>";
    }).join("") || '<tr><td class="empty" colspan="' + (grouped ? 6 : 5) +
      '">Không có trẻ trong lớp được phép theo ngày và bộ lọc này.</td></tr>';
    drawSelection(grouped, pickable);
    $("api-rows").onclick = (event) => {
      const button = event.target.closest("[data-arrive],[data-depart],[data-absence]");
      if (!button) return;
      const row = panel.rows.find(item => String(item.id) === (button.dataset.arrive || button.dataset.depart ||
        button.dataset.absence));
      if (button.dataset.arrive) openArrival(row);
      else if (button.dataset.depart) openDeparture(row);
      else openAbsence(row);
    };
    $("api-rows").onchange = (event) => {
      const id = Number(event.target.dataset.pick);
      if (!id) return;
      if (event.target.checked) picked.add(id);
      else picked.delete(id);
      event.target.closest("tr").toggleAttribute("data-selected", event.target.checked);
      drawSelection(grouped, pickable);
    };
    if ($("api-pick-all")) $("api-pick-all").onchange = (event) => {
      for (const row of pickable) {
        if (event.target.checked) picked.add(row.id);
        else picked.delete(row.id);
      }
      drawHandoff(panel);
      $("api-pick-all").focus();
    };
  }

  function drawSelection(grouped, pickable) {
    const bar = $("api-selection");
    bar.hidden = !grouped || !pickable.length && !picked.size;
    if (bar.hidden) return;
    const all = $("api-pick-all");
    if (all) {
      const count = pickable.filter(row => picked.has(row.id)).length;
      all.checked = count > 0 && count === pickable.length;
      all.indeterminate = count > 0 && count < pickable.length;
    }
    bar.innerHTML = "<strong>" + (picked.size ? "Đã chọn " + picked.size + " trẻ" : "Tích chọn trẻ đã đến để ghi đón") +
      '</strong><span>Giờ đón ' + esc(time) + '</span>' +
      '<button type="button" class="primary" id="api-group-save"' + (picked.size ? "" : " disabled") + ">Ghi đón" +
      (picked.size ? " " + picked.size + " trẻ" : "") + "</button>" +
      (picked.size ? '<button type="button" class="text-button" id="api-unpick">Bỏ chọn</button>' : "");
    $("api-group-save").onclick = () => saveGroup();
    if ($("api-unpick")) $("api-unpick").onclick = () => { picked.clear(); drawTable(); $("api-search").focus(); };
  }

  async function saveGroup() {
    const button = $("api-group-save");
    const ids = [...picked];
    button.disabled = true;
    try {
      const result = await api(urlFor("group_arrival"), { ds_tre: ids.join(","), gio: time });
      picked.clear();
      for (const row of result.rows) {
        results.set("checkin:" + row.tre, row.error ? { ok:false, text:row.error } : { ok:true, text:"Đón lúc " + time });
        if (row.error) picked.add(row.tre);
      }
      await load();
      const done = result.rows.filter(row => !row.error).length;
      message("Đã ghi đón " + done + "/" + result.rows.length + " trẻ." +
        (done < result.rows.length ? " Trẻ chưa ghi vẫn được chọn, xem lý do trên từng dòng." : ""), done < result.rows.length);
    } catch (error) {
      message(error.message, true);
      button.disabled = false;
    }
  }

  // Mở biểu mẫu của một trẻ, gửi một thao tác, ghi kết quả lên dòng của trẻ đó.
  function rowForm(title, content, saveLabel, actionKey, build, resultKey, success) {
    showDrawer(title, content, true);
    $("api-save").textContent = saveLabel;
    $("api-form").onsubmit = async (event) => {
      event.preventDefault();
      $("api-save").disabled = true;
      $("api-error").hidden = true;
      try {
        const values = Object.fromEntries(new FormData(event.currentTarget));
        const result = await api(urlFor(actionKey), build(values));
        $("api-drawer").close();
        const text = success(result, values);
        results.set(resultKey, { ok:true, text });
        await load();
        message(title.split(" · ").pop() + " · " + text);
      } catch (error) {
        $("api-error").textContent = error.message;
        $("api-error").hidden = false;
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

  function openDeparture(row) {
    const people = (data.panels.find(p => p.key === "pickup_people")?.rows || []).filter(person => person.tre === row.id);
    const guardians = people.filter(person => person.truong === "giamHo");
    const defaultGuardian = guardians.length === 1 ? guardians[0] : null;
    const sameDay = (stamp) => stamp && stamp.slice(0, 10) === day ? stamp.slice(11, 16) : "";
    const waiting = row.nhan_ho_cho ? '<p class="notice">Yêu cầu nhận trẻ hộ đang ' + esc(row.nhan_ho_cho.toLowerCase()) +
      ". Trẻ vẫn ở trạng thái Đã đón cho đến khi yêu cầu được duyệt.</p>" : "";
    // Căn cứ được kiểm tra theo giờ trả: giấy ủy quyền hiệu lực hoặc thu hồi trong ngày khóa lựa chọn ngoài khung giờ.
    const choice = '<label>Người nhận <select name="nguoi" required><option value="">Chọn người đã đối chiếu</option>' +
      people.map(person => '<option value="' + esc(person.truong + ":" + person.can_cu) + '"' +
        (person === defaultGuardian ? ' selected' : '') + ' data-from="' +
        esc(sameDay(person.tu_luc)) + '" data-until="' + esc(sameDay(person.thu_hoi)) + '">' +
        esc(person.ho_ten + " · " + person.quan_he + " · " + pickupBasis(person)) + "</option>").join("") +
      "</select></label>" +
      '<p class="meta" id="api-pickup-hint" role="status"></p>' +
      (people.length ? "" : '<p class="notice">Chưa có người nhận hợp lệ trong ngày.</p>');
    rowForm("Trả trẻ · " + row.ho_ten, facts([["Trẻ", row.ho_ten + " · " + row.ma],
      ["Lớp / ngày", row.lop + " · " + dmy(day)], ["Giờ đón", row.gio_don]]) + waiting + choice +
      '<label>Giờ trả thực tế <input name="gio" type="time" value="' + esc(time) + '" min="' + esc(row.gio_don || "") +
      '" required></label>',
      "Ghi trả", "trip", values => {
        const [field, id] = String(values.nguoi || "").split(":");
        return { tre: row.id, loai: "Trả", gio: values.gio, ...(field ? { [field]: id } : {}) };
      }, "checkout:" + row.id, (result, values) => {
        const person = people.find(item => item.truong + ":" + item.can_cu === values.nguoi);
        return "Trả cho " + (person?.ho_ten || "người nhận") + " lúc " + values.gio;
      });
    const form = $("api-form");
    const select = form.elements.nguoi;
    const check = () => {
      const hour = form.elements.gio.value;
      for (const option of select.options) {
        if (!option.dataset.from && !option.dataset.until) continue;
        option.disabled = Boolean(hour && ((option.dataset.from && hour < option.dataset.from) ||
          (option.dataset.until && hour >= option.dataset.until)));
      }
      if (select.selectedOptions[0]?.disabled) select.value = "";
      $("api-pickup-hint").textContent = [...select.options].some(option => option.disabled) ?
        "Một số căn cứ không hợp lệ lúc " + hour + " nên không chọn được." : "";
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
      '<label>Từ ngày <input name="tu_ngay" type="date" value="' + esc(day) + '" required></label>' +
      '<label>Đến hết ngày <input name="den_ngay" type="date" value="' + esc(day) + '" required></label>' +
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
  const intakeForm = new Set(["intake", "intake_submit"]);
  const panelRows = (key) => data.panels.find(p => p.key === key)?.rows || [];

  function intakeInput(name, text, value = "", type = "text", extra = "") {
    return '<label>' + esc(text) + ' <input name="' + name + '" type="' + type + '" value="' + esc(value ?? "") + '"' +
      extra + "></label>";
  }

  function paperRow(paper = {}) {
    const choice = (value) => '<option' + (paper.doi_chieu === value ? " selected" : "") + ">" + value + "</option>";
    const field = (key, text, type = "text") => '<label>' + text + ' <input data-key="' + key + '" type="' + type +
      '" value="' + esc(paper[key] ?? "") + '"></label>';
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
    const child = !record ? '<label>Loại hồ sơ <select id="api-intake-mode"><option value="new">Trẻ mới</option>' +
        '<option value="reentry">Tái nhập · trẻ đã có hồ sơ</option></select></label>' +
        '<label data-mode="reentry" hidden>Trẻ đã có hồ sơ <select name="tre" disabled required><option value="">Chọn trẻ</option>' +
        children.map(row => '<option value="' + esc(row.id) + '">' + esc(row.ma + " · " + row.ho_ten + " · " +
          (row.trang_thai || "")) + "</option>").join("") + "</select></label>" +
        '<div data-mode="new">' + intakeInput("ma_tre", "Mã trẻ", "", "text", " required") +
        intakeInput("ho_ten", "Họ tên trẻ", "", "text", " required") +
        intakeInput("ngay_sinh", "Ngày sinh", "", "date", ' required max="' + esc(day) + '"') +
        intakeInput("dinh_danh", "Định danh trẻ (nếu có)") + "</div>" :
      reentry ? facts([["Trẻ", record.ho_ten + " · " + record.ma_tre], ["Ngày sinh", dmy(record.ngay_sinh)],
          ["Đối chiếu", record.doi_chieu]]) :
        intakeInput("ma_tre", "Mã trẻ", record.ma_tre, "text", " required") +
        intakeInput("ho_ten", "Họ tên trẻ", record.ho_ten, "text", " required") +
        intakeInput("ngay_sinh", "Ngày sinh", record.ngay_sinh, "date", ' required max="' + esc(day) + '"') +
        intakeInput("dinh_danh", "Định danh trẻ", "", "text", record.dinh_danh ?
          ' placeholder="Đã lưu ' + esc(record.dinh_danh) + ', để trống để giữ"' : "");
    const existing = guardians.map(row => '<li>' + esc(row.ho_ten + " · " + row.quan_he + " · " +
      (Number(row.chinh) === 1 ? "giám hộ chính" : "giám hộ phụ") + " · " + (row.sdt || "")) + "</li>").join("");
    const content = status + '<fieldset class="group-row intake-section"><legend>Thông tin trẻ</legend>' + child +
        intakeInput("ma", "Mã đợt tiếp nhận", record?.ma, "text", " required") +
        '<label>Kênh tiếp nhận <select name="kenh" required>' + ["Trực tiếp", "Trực tuyến"].map(option =>
          "<option" + (record?.kenh === option ? " selected" : "") + ">" + option + "</option>").join("") + "</select></label>" +
        intakeInput("ngay_du_kien", "Ngày học dự kiến", record?.ngay_du_kien, "date", " required") + "</fieldset>" +
      '<fieldset class="group-row intake-section"><legend>Giám hộ và liên hệ</legend>' +
        (existing ? '<ul class="intake-list">' + existing + "</ul>" : "") +
        '<p class="meta">' + (hasMain ? "Đã có giám hộ chính. Điền dưới đây để thêm giám hộ khác." :
          "Người đầu tiên được ghi là giám hộ chính.") + " Điền đủ bốn ô hoặc để trống để bổ sung sau.</p>" +
        intakeInput("ho_ten_giam_ho", "Họ tên giám hộ") + intakeInput("quan_he", "Quan hệ với trẻ") +
        intakeInput("sdt", "Điện thoại", "", "tel") + intakeInput("dinh_danh_giam_ho", "Định danh giám hộ (CCCD)") +
      "</fieldset>" +
      '<fieldset class="group-row intake-section"><legend>Giấy tờ</legend>' +
        '<p class="meta">Giấy tờ đến hạn cần đối chiếu và có ngày nhận. Giấy chưa nộp ghi Thiếu kèm hẹn bổ sung.</p>' +
        '<div id="api-papers">' + (papers.length ? papers.map(paperRow).join("") : paperRow()) + "</div>" +
        '<p><button type="button" id="api-paper-add">Thêm giấy tờ</button></p></fieldset>';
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
      if (event.target.matches("[data-remove-paper]")) event.target.closest(".paper-row").remove();
    };
    form.onsubmit = async (event) => {
      event.preventDefault();
      const submitting = event.submitter === submit;
      const values = Object.fromEntries([...new FormData(form)].filter(([, value]) => String(value).trim() !== ""));
      values.giay_to = [...form.querySelectorAll(".paper-row")].map(row => {
        const item = row.dataset.paper ? { id: Number(row.dataset.paper) } : {};
        row.querySelectorAll("[data-key]").forEach(input => { if (input.value.trim()) item[input.dataset.key] = input.value.trim(); });
        return item;
      }).filter(item => item.id || ["loai", "moc_nop", "ngay_nhan", "hen_bo_sung"].some(name => item[name]));
      if (record) values.dot = record.id;
      save.disabled = submit.disabled = true;
      $("api-error").hidden = true;
      try {
        const result = await api(urlFor(submitting ? "intake_submit" : "intake"), values);
        $("api-drawer").close();
        currentRecord = String(panelKey === "intakes" ? result.id : result.tre);
        await load();
        const code = values.ma || record?.ma || "#" + result.id;
        message(submitting ? "Đã trình duyệt hồ sơ " + code + " cho Hiệu trưởng." :
          "Đã lưu nháp hồ sơ " + code + ". " + (result.con_thieu.length ? "Còn thiếu: " + result.con_thieu.join("; ") +
            ". Mở lại hồ sơ từ danh sách trẻ để bổ sung." : "Hồ sơ đã đủ mục bắt buộc, có thể trình duyệt."));
      } catch (error) {
        drawerError(error);
        const target = error.field === "giay_to" ? form.querySelector(".paper-row [data-key]") :
          error.field ? form.elements[error.field] : null;
        if (target && !target.disabled) target.focus();
      } finally {
        save.disabled = submit.disabled = false;
      }
    };
    form.querySelector("input:not([disabled]),select:not([disabled])")?.focus();
  }

  function showDrawer(title, content, editing) {
    $("api-drawer-title").textContent = title;
    $("api-fields").innerHTML = content;
    $("api-error").hidden = true;
    $("api-save").hidden = !editing;
    $("api-save").textContent = "Lưu thay đổi";
    $("api-save").className = "primary";
    $("api-save-alt").hidden = true;
    if (!$("api-drawer").open) $("api-drawer").showModal();
  }

  const officeSummaryFields = {
    accounts:["ten_dang_nhap","vai_tro_co_ban"], account_follow_up:["bien_dong","tu_ngay","xu_ly"],
    grants:["thao_tac","pham_vi","den_luc"], rights:["thao_tac","he_thong_con"],
    catalog:["loai","gia_tri","tu_ngay"], waivers:["ky","muc_tien","ty_le","can_cu"],
    config:["phien","tu_ngay","ban_giao","khoa_ngay"], current_config:["tu_ngay","ban_giao","khoa_ngay","chot_trua","chot_xe"],
    days:["lop","ngay_hoc"], adjustments:["ngay_hoc","truoc","sau","chung_cu"],
    menu:["tuan","phien","luc_thong_bao"], meals:["ngay","bua","mon"],
    changed_meals:["ngay","bua","mon_cu","mon_moi"], menu_notices:["tuan","lop","luc_ghi"],
    bill:["ky","luc_phat_hanh"], vouchers:["loai","so_tien","ly_do"],
    inbox:["ky","bo_phan","pham_vi","so_phien"], school:["ky","bo_phan","pham_vi","so_phien"],
    missing_reports:["ky","bo_phan","pham_vi","han_gui"], finance_follow_up:["ky","loai","ly_do"],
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
    recipients:["quan_he","tu_ngay","den_ngay"], mine:["ky","pham_vi","loai","so_phien"],
    snapshots:["chi_tieu","gia_tri","gia_tri_hien_tai"], sources:["loai_nguon","dieu_kien"],
    reviews:["noi_dung","luc_ghi"],
  };
  const officeLabels = {
    id:"Mã bản ghi", lop:"Lớp", loai:"Loại", vai_tro:"Vai trò", ca:"Ca", ky:"Kỳ báo cáo", so_phien:"Phiên",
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
  const officeLabel = field => officeLabels[field] || label(field);
  function officeValue(field, value) {
    if (typeof value === "string" && /^\d{4}-\d\d-\d\d( \d\d:\d\d.*)?$/.test(value)) {
      return dmy(value.slice(0, 10)) + value.slice(10, 16);
    }
    if (field === "chinh" && value != null) return Number(value) ? "Có" : "Không";
    if (field === "truong") return label(value || "");
    if (field === "vai_tro_co_ban") return ({
      bgh:"Hiệu trưởng", deputy:"Phó hiệu trưởng", vp:"Văn phòng", gv:"Giáo viên",
      gv2:"Giáo viên", gv3:"Giáo viên", kt:"Kế toán", bep:"Bếp",
    })[value] || format(value);
    if (["loai","chi_tieu"].includes(field) && typeof value === "string") {
      return ({SS:"Sĩ số", CC:"Chuyên cần", THU:"Thu học phí", SUAT:"Suất ăn"})[value] || value;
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
    if (key === "schedule") return "Lớp " + row.lop + " · " + row.ho_ten;
    if (["mine","inbox","school"].includes(key)) return row.ma + " · " + officeValue("loai", row.loai);
    if (key === "menu") return "Tuần từ " + dmy(row.tuan) + " · Phiên " + row.phien;
    if (["config","current_config"].includes(key)) return "Phiên " + row.phien;
    if (key === "history") return panelRows("children").find(child => child.id === row.tre)?.ho_ten || "Thay đổi hồ sơ trẻ";
    if (key === "requests" && principalLayout()) {
      const trip = panelRows("arrivals").find(item => item.id === row.luotDon);
      if (trip) return trip.ho_ten + " · Người nhận: " + row.ho_ten;
    }
    if (key === "adjustments" && principalLayout()) {
      return panelRows("attendance").find(item => item.ma === row.ma)?.ho_ten || row.ma || "Điều chỉnh chuyên cần";
    }
    return row.ho_ten || row.ten || row.ma || row.lop || row.loai ||
      officeValue("chi_tieu", row.chi_tieu) || row.quyet_dinh || "Bản ghi";
  }
  const officeActionLabels = {
    intake:"Tạo hồ sơ tiếp nhận", placement:"Trình xếp lớp", report:"Lập báo cáo",
    report_send:"Gửi báo cáo", opening_submit:"Trình mở lớp và giáo viên chủ nhiệm",
    homeroom_change:"Đề nghị đổi giáo viên chủ nhiệm",
  };
  const principalActionLabels = {config:"Áp dụng phiên mới", intake_decide:"Quyết định tiếp nhận",
    staff_confirm:"Xác nhận biến động", report_decide:"Duyệt hoặc yêu cầu bổ sung"};
  const officeActionTitle = action => (principalLayout() && principalActionLabels[action.key]) ||
    (officeLayout() && officeActionLabels[action.key]) || action.title;

  function officeRowActions(key, row) {
    const context = {
      accounts: [["password", {id:row.id}], ["grant", {taiKhoan:row.id}]],
      children: [["birthdate_request", {tre:row.id}], ["guardian", {tre:row.id}], ["care", {tre:row.id}]],
      intakes: [["paper", {dot:row.id}]],
      guardians: [["authorization", {giamHo:row.id}]],
      unassigned: [["placement", {tre:row.tre,loai:"Xếp mới"}, "Trình xếp lớp"]],
      roster: screen === "05" ? [["placement", {tre:row.tre}, "Trình biến động"]] : [],
      staff: [["credential", {nhanSu:row.id}], ["staff_paper", {nhanSu:row.id}],
        ["staff_change", {nhanSu:row.id}, "Trình biến động"]],
      plans: row.trang_thai === "Nháp" ? [["assignment", {phuongAn:row.id}]] : [],
      schedule: [["homeroom_change", {lop:data.groups.find(g => g.ma === row.lop)?.id}]],
      classes: [["class_revise", {lop:row.lop,chi_tieu:row.chi_tieu}]],
      mine: row.trang_thai === "Đã gửi" ? [] : [["report", {...row,ghi_chu:row.ghi_chu_nhap},
        row.trang_thai === "Nháp" ? "Cập nhật nháp" : "Lập phiên mới"]],
    }[key] || [];
    return context.flatMap(([key, values, title]) => {
      const action = data.actions.find(item => item.key === key);
      return action ? [{key, action, values, inline:Boolean(title), title:title || officeActionTitle(action)}] : [];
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
      accounts:{grants:r => r.taiKhoan === row.id, log:r => r.taiKhoan === row.id},
      openings:{opening_lines:r => r.ho_so === row.ma},
      staff:{credentials:r => r.nhanSu === row.id, staff_papers:r => r.nhanSu === row.id,
        staff_history:r => r.nhanSu === row.id, changes:r => r.nhanSu === row.id},
      plans:{schedule:r => r.phuongAn === row.id},
      adjustments:{attendance:r => r.ma === row.ma && r.ngay_hoc === row.ngay_hoc,
        days:r => r.ngay_hoc === row.ngay_hoc},
      mine:{snapshots:r => r.phien === row.id, sources:r => r.phien === row.id, reviews:r => r.phien === row.id},
      inbox:{snapshots:r => r.phien === row.id, sources:r => r.phien === row.id, reviews:r => r.phien === row.id},
      school:{snapshots:r => r.phien === row.id, sources:r => r.phien === row.id, reviews:r => r.phien === row.id},
      menu:{meals:r => r.thucDon === row.id, changed_meals:r => r.tuan === row.tuan && r.phien === row.phien,
        menu_notices:r => r.tuan === row.tuan && r.phien === row.phien},
      bill:{debts:r => r.bang === row.id, reconcile:r => r.ma === row.ma && r.ky_goc === row.ky},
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

  function openDetail(panel, row, back) {
    if (screen === "04" && role.startsWith("gv") && panel.key === "children") {
      return openTeacherProfile(row);
    }
    const statuses = rowActions[panel.key] || {};
    const status = panel.key === "changes" ? row.ket_qua : row.trang_thai || row.quyet_dinh || row.ket_qua;
    const options = data.actions.filter(a => statuses[a.key] &&
      (statuses[a.key] === "*" || statuses[a.key].split("|").includes(status)));
    if (panel.key === "batches" && status === "Đã chốt" && !teacherMeals()) {
      options.push(...data.actions.filter(a => ["meal_adjust","meal_send","meal_receive"].includes(a.key)));
    }
    if (panel.key === "finance_follow_up" && screen === "13") {
      options.push(...data.actions.filter(a =>
        (a.key === "credit" && row.soDu) || (a.key === "voucher" && (row.phieuGoc || row.khoanGoc))));
    }
    const canReveal = panel.key === "requests" && row._can_reveal;
    const allowedOptions = options.filter(a => (a.key !== "pickup_verify" || canReveal)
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
    const contextual = office ? officeRowActions(panel.key, row) : [];
    const sections = office ? officeRelated(panel.key, row) : [];
    const related = sections.map(({panel, rows}, section) =>
      '<details class="office-related"><summary>' + esc(officePanelTitle(panel)) + '</summary>' +
      (rows.length ? rows.map((item, index) => {
        const summary = (officeSummaryFields[panel.key] || []).filter(field => item[field] != null)
          .map(field => officeLabel(field) + " · " + officeValue(field, item[field])).join("  /  ");
        return '<div class="office-related-row"><div><strong>' + esc(officeRowTitle(panel.key, item)) + '</strong>' +
          (summary ? '<span class="meta">' + esc(summary) + '</span>' : "") + '</div>' +
          '<button type="button" data-office-section="' + section + '" data-office-item="' + index + '">Mở chi tiết</button></div>';
      }).join("") : '<p class="muted">Chưa có thông tin.</p>') + '</details>').join("");
    showDrawer(office ? officeRowTitle(panel.key, row) : panel.title + (row.id != null ? " · #" + row.id : ""),
      (back ? '<button type="button" class="text-button" id="api-office-back">Quay về hồ sơ</button>' : "") + '<dl class="facts">' +
      Object.entries(row).filter(([k]) => !k.startsWith("_") && (!office || k !== "id"))
        .map(([k,v]) => "<dt>" + esc(office ? officeLabel(k) : label(k)) + "</dt><dd>" +
          esc((office ? officeValue(k,v) : format(v)) || "—") + "</dd>").join("") +
      "</dl>" + (principalLayout() && panel.key === "menu" && row.trang_thai === "Chờ duyệt" ? principalMenuChanges(row) : "") +
      (draft ? '<p><button type="button" class="primary" id="api-intake-open">Mở hồ sơ để bổ sung</button>' +
        (!row.con_thieu && can("intake_submit") ? ' <button type="button" id="api-intake-submit">Trình duyệt</button>' : "") +
        "</p>" : "") + allowedOptions.map(a => '<button type="button" data-op="' + esc(a.key) + '">' +
        esc(officeActionTitle(a)) + "</button> ").join("") +
      contextual.map(a => '<button type="button" data-office-detail="' + esc(a.key) + '">' + esc(a.title) + "</button> ").join("") +
      related +
      (canReveal ? '<button id="api-reveal" type="button">Đối chiếu CCCD</button><output id="api-cccd"></output>' : "") +
      (panel.key === "finance_follow_up" && screen === "12" ?
         '<p><a href="' + esc(href("13", {tab:"finance_follow_up"})) + '">Mở xử lý tài chính</a></p>' : "") +
       (panel.key === "receipts" ? '<p><button id="api-print" type="button">In biên lai</button> ' +
        '<button data-receipt="xlsx" type="button">Xuất biên lai Excel</button> ' +
        '<button data-receipt="csv" type="button">Xuất biên lai CSV</button></p>' : ""), false);
    $("api-fields").querySelectorAll("[data-op]").forEach(button => button.onclick = () =>
      openAction(options.find(a => a.key === button.dataset.op), {
        ...row, dinh_danh:"", so_giay:"", so_hieu:"", bangChot:row.id, luotDon:row.id,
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
        await api(urlFor("intake_submit"), { dot: draft });
        $("api-drawer").close();
        await load();
        message("Đã trình duyệt hồ sơ tiếp nhận #" + draft + " cho Hiệu trưởng.");
      } catch (error) {
        drawerError(error);
        $("api-intake-submit").disabled = false;
      }
    };
    if ($("api-print")) $("api-print").onclick = () => printReceipt(row);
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

  function openTeacherProfile(child) {
    const profile = facts([
      ["Mã trẻ", child.ma], ["Ngày sinh", dmy(child.ngay_sinh)], ["Định danh", child.dinh_danh],
      ["Lớp", child.lop], ["Nhóm tuổi", child.nhom_tuoi], ["Năm học", child.nam_hoc],
      ["Vào lớp từ", dmy(child.ngay_vao_lop)], ["Trạng thái", child.trang_thai],
    ]);
    const sections = ["guardians", "authorizations", "intakes", "papers", "care"].map(key => {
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
    }).join("");
    showDrawer(child.ho_ten, profile + sections, false);
  }

  function choicesFor(field) {
    if (["lop", "lopNguon", "lopDich"].includes(field)) return data.groups;
    const panels = { tre:["children","roster"], nhanSu:["staff","teachers"], giaoVien:["teachers"],
      gvcn:["teachers"], nguoiBanGiao:["teachers"],
      quyen:["rights"], taiKhoan:["accounts"], phuongAn:["plans"], thayCho:["schedule"], thayThe:["schedule"],
      donNghi:["leave"], bienDong:["changes"], dot:["intakes"], giamHo:["guardians"],
      nguoiNhan:["contacts"], thucDon:["menu"], bua:["meals"], bangChot:["batches"], chiTiet:["details"],
      soDu:["credit"], khoanDich:["debts"], khoanGoc:["debts"], phieuGoc:["receipts"],
      ky:["periods"], kyGoc:["periods"], luotDon:["arrivals"], yeuCau:["requests"] };
    return data.panels.find(p => panels[field]?.includes(p.key))?.rows.filter(row =>
      row.id != null && (field !== "ky" || row.dang_mo === 1)) || [];
  }

  function openAction(action, row = {}, title = officeActionTitle(action)) {
    const office = workLayout();
    const fields = action.fields.map(f => {
      const req = f.required ? " required" : "";
      const fieldLabel = office ? f.label.replace(/^ID /, "").replace(/^./, letter => letter.toUpperCase()) : f.label;
      let value = row[f.name] ?? "";
      if (f.name === "lop" && group) value = group;
      if (f.name === "bangChot" && !value && screen === "11") value = q.get("record") || "";
      if (f.name === "gio") value = time;
      if (f.type === "select") return '<label>' + esc(fieldLabel) + ' <select name="' + esc(f.name) + '"' + req +
        '><option value="">Chọn</option>' + f.options.map(o => '<option value="' + esc(o) + '"' +
          (o === value ? " selected" : "") + '>' + esc(office ? officeValue(f.name, o) : o) +
          '</option>').join("") + "</select></label>";
      const pickupChild = action.key === "pickup_request" && f.name === "luotDon";
      const choices = pickupChild ? (data.panels.find(p => p.key === "roster")?.rows || [])
        .filter(child => child.trang_thai === "Đã đón" && child.luot_don)
        .map(child => ({ ...child, id:child.luot_don })) : f.type === "number" ? choicesFor(f.name) : [];
      if (pickupChild || choices.length || (f.type === "number" && f.name === "ky")) return '<label>' +
        esc(pickupChild ? "Trẻ đã đón" : fieldLabel) + ' <select name="' + esc(f.name) + '"' + req +
        '><option value="">' + (pickupChild && !choices.length ? "Chưa có trẻ đang chờ trả" : "Chọn") + '</option>' +
        choices.map(option => '<option value="' + esc(option.id) + '"' +
          (String(option.id) === String(value) ? " selected" : "") + '>' + esc(
          (office ? "" : "#" + option.id + " · ") +
          ([option.ma, option.ho_ten || option.so_bien_lai || option.bua || option.loai || option.thao_tac]
            .filter(Boolean).join(" · ") || (office ? "Mã " + option.id : ""))) +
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
      const type = f.type === "count" ? "number" : f.type;
      return '<label>' + esc(fieldLabel) + ' <input name="' + esc(f.name) + '" type="' + esc(type) + '" value="' + esc(value) +
        '"' + req + (type === "number" ? ' min="' + (f.type === "count" ? 0 : 1) + '" step="1"' : "") + '></label>';
    }).join("");
    showDrawer(title, fields, true);
    $("api-save").textContent = title;
    if (action.key === "catalog") {
      const kind = $("api-form").elements.loai;
      const value = $("api-form").elements.gia_tri;
      const configureValue = () => {
        const numeric = ["Biểu phí", "Nhóm tuổi"].includes(kind.value);
        value.type = numeric ? "number" : "text";
        value.min = kind.value === "Nhóm tuổi" ? 1 : 0;
        value.max = 999999999999;
        value.step = 1;
      };
      kind.onchange = configureValue;
      configureValue();
    }
    $("api-form").onsubmit = async (event) => {
      event.preventDefault();
      $("api-save").disabled = true;
      $("api-error").hidden = true;
      try {
        const result = await api(urlFor(action.key), Object.fromEntries(new FormData(event.currentTarget)));
        $("api-drawer").close();
        await load();
        message(result.rows ? result.rows.map(row => "Trẻ mã " + row.tre + ": " +
          (row.error ? row.error : "đã ghi")).join(" · ") :
          "Đã lưu" + (result.id != null ? " · mã " + result.id : "") + ". " + (result.warning || ""));
      } catch (error) {
        $("api-error").textContent = error.message;
        $("api-error").hidden = false;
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
    day = day || demo.businessDate || "2026-10-12";
    time = time || demo.businessTime || "16:15";
    context.set("date", day);
    context.set("time", time);
    const requested = q.get("role") || sessionStorage.getItem(selectionKey);
    const available = Object.keys(demo.roles);
    role = [requested, initial[screen], ...available].find(
      candidate => demo.roles[candidate] && demo.screens[screen].roles.includes(candidate));
    if (!role) {
      role = available[0];
      const target = Object.keys(demo.screens).find(id => demo.screens[id].roles.includes(role));
      if (target) return location.replace(href(target));
      await api("/api/logout", {});
      clearSession();
      return signedOut("Tài khoản chưa có vai trò được cấp tại thời điểm này.");
    }
    sessionStorage.setItem(selectionKey, role);
    shell();
    await load();
    if (q.get("note")) message(q.get("note"), true);
  } catch (error) {
    if ($("api-message")) message(error.message, true);
    else $("main").textContent = "Không tải được API. Mở prototype qua python prototype/server.py.";
  }
})();
