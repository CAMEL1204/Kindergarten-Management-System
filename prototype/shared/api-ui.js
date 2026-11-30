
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
  };
  const label = (key) => names[key] || key.replaceAll("_", " ");
  const format = (value) => Array.isArray(value) ? value.join(", ") : typeof value === "number" ?
    new Intl.NumberFormat("vi-VN").format(value) : value ?? "";
  const initial = { "01":"bgh", "02":"bgh", "03":"bgh", "04":"vp", "05":"vp", "06":"vp", "07":"vp",
    "08":"gv", "09":"gv", "10":"gv", "11":"gv", "12":"kt", "13":"kt", "14":"bgh" };
  const defaults = { fees:"catalog", directory:"classes", week:"menu", day:"attendance", mine:"mine",
    don:"arrivals", tra:"departures", nghi:"absences", history:"roster" };
  const startingPanel = { "08":"arrivals", "09":"attendance", "11":"batches" };
  const selectionKey = "kindergarten-api-role";
  let demo, data, panelKey = defaults[q.get("tab")] || q.get("tab") || startingPanel[screen], role;
  let currentRecord = q.get("record");
  const day = q.get("date") || "2026-10-12";
  const time = q.get("time") || "16:15";
  const group = ({ A:"1", B:"2" })[q.get("group")] || q.get("group") || "";

  function href(target, context = {}, as = role) {
    const params = new URLSearchParams({ role: as, date: day, time, ...context });
    return "../mh-" + target + "/index.html?" + params;
  }

  async function api(url, body) {
    const response = await fetch(url, { headers: { "X-Demo-Role": role || "", "Content-Type": "application/json" },
      ...(body ? { method:"POST", body:JSON.stringify(body) } : {}) });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Yêu cầu không thành công.");
    return result;
  }

  const context = new URLSearchParams({ date:day, time, ...(group ? {group} : {}) });
  if (screen === "04" && q.get("status")) context.set("status", q.get("status"));
  const url = "/api/screens/" + screen;
  const urlFor = (action) => url + (action ? "/actions/" + action : "") + "?" + context;

  function nav() {
    const sections = [
      ["Hồ sơ & lớp", ["04","05"]], ["Vận hành trong ngày", ["08","09","10","11"]],
      ["Nhân sự & lịch", ["06","07"]], ["Học phí", ["12","13"]], ["Báo cáo", ["14"]],
      ["Quản trị", ["01","02","03"]],
    ];
    const links = sections.map(([name, ids]) => {
      const items = ids.filter(id => demo.screens[id].roles.includes(role));
      return items.length ? '<p class="nav-group">' + esc(name) + "</p>" + items.map(id =>
        '<a href="' + esc(href(id)) + '"' + (id === screen ? ' aria-current="page"' : "") + ">" +
          esc(demo.screens[id].title) + "</a>").join("") : "";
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
    let select = $("role");
    if (!(select instanceof HTMLSelectElement)) {
      document.querySelector(".topbar").insertAdjacentHTML("beforeend", '<label class="role-control">Vai trò demo <select id="api-role"></select></label>');
      select = $("api-role");
    }
    select.innerHTML = Object.entries(demo.roles).map(([key, name]) => '<option value="' + key + '">' + esc(name) + "</option>").join("");
    select.value = role;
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
    if ($("crumb")) $("crumb").textContent = "MH-" + screen;
    nav();

    $("main").innerHTML = `
      <div class="heading"><div><p class="eyebrow">MH-${screen}</p><h1>${esc(demo.screens[screen].title)}</h1></div></div>
      <form id="api-context" class="context panel"><div class="context-fields">
        <label>Ngày nghiệp vụ <input name="date" type="date" value="${esc(day)}" required></label>
        <label>Giờ demo <input name="time" type="time" value="${esc(time)}" required></label>
        <label id="api-group-label" hidden>Lớp <select name="group" id="api-group"><option value="">Tất cả lớp được phép</option></select></label>
        <label id="api-status-label" hidden>Trạng thái <select id="api-status" name="status" disabled>
          <option value="">Tất cả trạng thái</option><option>Đang học</option><option>Chưa xếp lớp</option>
          <option>Chờ duyệt</option><option>Nháp</option><option>Từ chối</option><option>Nghỉ dài ngày</option>
          <option>Bảo lưu</option><option>Thôi học</option><option>Nghỉ học</option>
        </select></label>
        <button type="submit">Áp dụng</button>
      </div></form>
      <p id="api-message" role="status" hidden></p>
      <div id="api-links"></div>
      <section class="panel records" id="api-records" aria-label="Dữ liệu nghiệp vụ" hidden>
        <div id="api-main-tabs" class="tabs" aria-label="Chế độ giao nhận" hidden></div>
        <div id="api-tabs" class="tabs demo-tabs" aria-label="Chế độ xem"></div>
        <div class="table-heading"><h2 id="api-title"></h2><span id="api-count" class="muted"></span>
          <span class="export-actions"><button type="button" class="text-button" data-export="xlsx">Xuất Excel</button>
          <button type="button" class="text-button" data-export="csv">Xuất CSV</button></span></div>
        <div class="filters"><label class="search">Tìm trong danh sách <input id="api-search" type="search"></label>
          <span id="api-imports"></span>
          <label id="api-actions-label" hidden>Thao tác <select id="api-actions"></select></label></div>
        <div class="table-scroll" tabindex="0" role="region" aria-label="Bảng dữ liệu">
          <table><thead id="api-head"></thead><tbody id="api-rows"></tbody></table>
        </div>
      </section>
      <dialog id="api-drawer" class="drawer" aria-labelledby="api-drawer-title">
        <header class="dialog-header"><h2 id="api-drawer-title"></h2><button type="button" id="api-close" class="close" aria-label="Đóng">×</button></header>
        <form id="api-form" class="demo-form"><div class="dialog-body" id="api-fields"></div>
          <p id="api-error" class="notice" role="alert" hidden></p>
          <footer class="dialog-actions"><button type="submit" class="primary" id="api-save">Lưu vào SQLite</button></footer>
        </form>
      </dialog>`;
    $("api-close").onclick = () => $("api-drawer").close();
    $("api-status").value = q.get("status") || "";
    $("api-context").onsubmit = (event) => {
      event.preventDefault();
      const fields = Object.fromEntries(new FormData(event.currentTarget));
      location.href = href(screen, { ...fields, tab:panelKey || "" });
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
    const params = new URLSearchParams({ ...Object.fromEntries(context), panel: panelKey || "", format });
    if (receipt != null) params.set("receipt", receipt);
    else params.set("q", $("api-search").value.trim());
    await downloadFile(url + "/export?" + params, "bang." + format);
  }

  async function downloadFile(address, fallback) {
    const response = await fetch(address, { headers: { "X-Demo-Role": role || "" } });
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
    intakes:"Chế độ Mới cần họ tên, ngày sinh và đủ bốn trường giám hộ. Tái nhập dùng lại mã trẻ. Đợt tiếp nhận được lưu ở trạng thái Chờ duyệt.",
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
          message("Đã lưu " + result.saved + " dòng vào SQLite.");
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
    if (!page) return drawerError(new Error("Trình duyệt đang chặn cửa sổ in."));
    page.opener = null;
    const fields = ["ma","ho_ten","ngay_thu","phuong_thuc","so_tien","so_thu","da_phan_bo","du_con_lai","nguoi_thu","trang_thai"];
    page.document.write('<!doctype html><html lang="vi"><meta charset="utf-8"><title>Biên lai ' +
      esc(row.so_bien_lai) + '</title><style>body{font:16px system-ui;margin:3rem;color:#171717}dl{display:grid;' +
      'grid-template-columns:12rem auto;gap:.7rem}dt{font-weight:600}dd{margin:0}</style><main><h1>Biên lai thu tiền</h1>' +
      '<p>Số biên lai ' + esc(row.so_bien_lai) + '</p><dl>' + fields.map(key => "<dt>" + esc(label(key)) +
        "</dt><dd>" + esc(format(row[key])) + "</dd>").join("") + "</dl></main></html>");
    page.document.close();
    page.focus();
    page.print();
  }

  async function load() {
    data = await api(urlFor());
    if (!data.panels.some(p => p.key === panelKey)) panelKey = data.panels[0]?.key;
    const filter = $("api-group");
    $("api-group-label").hidden = !["04","08","09","10","11"].includes(screen) || !data.groups.length;
    filter.innerHTML = '<option value="">Tất cả lớp được phép</option>' +
      data.groups.map(g => '<option value="' + g.id + '">' + esc(g.ma) + "</option>").join("");
    filter.value = group;
    $("api-imports").innerHTML = data.imports.map(profile =>
      '<button type="button" data-import="' + esc(profile.key) + '">' + esc(profile.title) + '</button>').join(" ");
    $("api-imports").querySelectorAll("[data-import]").forEach(button => button.onclick = () =>
      openImport(data.imports.find(profile => profile.key === button.dataset.import)));
    let links = data.links.map(link => '<a class="text-button" href="' + esc(href(link.screen, link.context)) +
      '">' + esc(link.label) + "</a>");
    if (screen === "11" && q.get("returnRecord")) {
      links.push('<a class="text-button" href="' + esc(href("10", { tab:"meals", record:q.get("returnRecord"),
        group, week:q.get("week") || "" })) + '">Quay lại bữa trong thực đơn</a>');
    }
    $("api-links").innerHTML = links.join(" ");
    $("api-records").hidden = false;
    drawTable();
  }

  const rowActions = {
    accounts:{account_state:"Hoạt động|Khóa"}, grants:{revoke:"*"},
    catalog:{catalog_submit:"Nháp",catalog_approve:"Chờ duyệt",catalog_end:"Đã duyệt",catalog_cancel:"Nháp"},
    classes:{class_approve:"Chờ duyệt",class_cancel:"Chờ duyệt",class_end:"Hoạt động",class_revise:"Hoạt động|Ngừng"},
    waivers:{waiver_decide:"Chờ duyệt",waiver_revoke:"Đã duyệt"}, intakes:{intake_decide:"Chờ duyệt"},
    history:{birthdate_decide:"Chờ duyệt",guardian_main_decide:"Chờ duyệt"},
    children:{child_edit:"*"}, contacts:{contact_edit:"*"}, papers:{paper_edit:"*"},
    guardians:{guardian_edit:"*",guardian_main_request:"*"},
    authorizations:{authorization_revoke:"*",authorization_replace:"*"},
    care:{care_confirm:"Chờ xác nhận",care_reject:"Chờ xác nhận",care_end:"Đã xác nhận"},
    staff:{staff_edit:"*"}, credentials:{credential_edit:"*"}, staff_papers:{staff_paper_edit:"*"},
    moves:{placement_decide:"Chờ duyệt"},
    changes:{staff_confirm:"Chờ xác nhận"}, plans:{plan_submit:"Nháp",plan_decide:"Chờ duyệt"},
    schedule:{substitute_decide:"Chờ duyệt"}, leave:{leave_decide:"Chờ duyệt"},
    arrivals:{cancel:"Hợp lệ"}, departures:{cancel:"Hợp lệ",cancel_decide:"Chờ duyệt hủy"},
    requests:{pickup_verify:"Chờ xác minh",pickup_decide:"Chờ duyệt"}, absences:{absence_cancel:"Đã ghi"},
    adjustments:{attendance_decide:"Chờ duyệt"}, menu:{menu_submit:"Nháp",menu_decide:"Chờ duyệt",announce:"Đã duyệt"},
    adjust:{meal_confirm:"Chờ xác nhận"}, bill:{bill_submit:"Nháp",bill_decide:"Chờ duyệt",bill_publish:"Đã duyệt",reconcile:"Nháp"},
    meals:{dish_edit:"Nháp"}, periods:{period_edit:"Đang mở",period_close:"Đang mở"},
    vouchers:{voucher_decide:"Chờ duyệt"}, inbox:{report_decide:"Đã gửi"}, mine:{report_send:"Nháp"},
  };
  const statusOnly = new Set(Object.values(rowActions).flatMap(group => Object.keys(group)));
  const handoffTabs = [
    { title:"Đón", keys:["arrivals"] }, { title:"Trả", keys:["departures","requests","recipients"] },
    { title:"Báo nghỉ", keys:["absences"] }, { title:"Tra cứu", keys:["roster"] },
  ];

  function pickPanel(key) {
    panelKey = key;
    currentRecord = null;
    $("api-search").value = "";
    drawTable();
  }

  function drawTable() {
    const panel = data?.panels.find(p => p.key === panelKey);
    if (!panel) return;
    const showStatus = screen === "04" && !role.startsWith("gv");
    $("api-status-label").hidden = !showStatus;
    $("api-status").disabled = !showStatus;
    const activeTab = handoffTabs.find(tab => tab.keys.includes(panelKey));
    if (screen === "08") {
      $("api-main-tabs").hidden = false;
      $("api-main-tabs").innerHTML = handoffTabs.map(tab => '<button type="button" data-key="' + tab.keys[0] +
        '" aria-pressed="' + (tab === activeTab) + '">' + tab.title + '</button>').join("");
      $("api-main-tabs").querySelectorAll("button").forEach(button => button.onclick = () => {
        pickPanel(button.dataset.key);
        $("api-main-tabs").querySelector('[aria-pressed="true"]').focus();
      });
    }
    const panels = screen === "08" ? data.panels.filter(p => activeTab?.keys.includes(p.key)) : data.panels;
    $("api-tabs").hidden = panels.length <= 1;
    $("api-tabs").innerHTML = panels.map(p => '<button type="button" data-panel="' + esc(p.key) +
      '" aria-pressed="' + (p.key === panelKey) + '">' + esc(p.title) + "</button>").join("");
    $("api-tabs").querySelectorAll("button").forEach(button => button.onclick = () => {
      pickPanel(button.dataset.panel);
      $("api-tabs").querySelector('[aria-pressed="true"]').focus();
    });
    const actions = data.actions.filter(a => !statusOnly.has(a.key));
    $("api-actions-label").hidden = !actions.length;
    $("api-actions").innerHTML = '<option value="">Chọn thao tác</option>' +
      actions.map(a => '<option value="' + esc(a.key) + '">' + esc(a.title) + "</option>").join("");
    const search = $("api-search").value.trim().toLocaleLowerCase("vi");
    const filtered = panel.rows.filter(row => Object.entries(row).filter(([key]) => !key.startsWith("_"))
      .map(([, value]) => value).join(" ").toLocaleLowerCase("vi").includes(search));
    const identifier = panel.key === "adjust" ? "bangChot" : "id";
    const rows = currentRecord ? [...filtered].sort((a,b) =>
      Number(String(b[identifier]) === currentRecord) - Number(String(a[identifier]) === currentRecord)) : filtered;
    $("api-title").textContent = panel.title;
    $("api-count").textContent = rows.length + " bản ghi";
    const cols = Object.keys(panel.rows[0] || {}).filter(key => !key.startsWith("_"));
    const summary = cols.filter(k => !["id","ma","ho_ten","trang_thai","quyet_dinh","ket_qua"].includes(k)).slice(0,3);
    $("api-head").innerHTML = '<tr><th scope="col">Tên / Mã</th><th scope="col">Trạng thái</th>' +
      '<th scope="col" class="optional-col">Tóm tắt</th><th scope="col">Thao tác</th></tr>';
    $("api-rows").innerHTML = rows.map((row, index) => {
      const status = row.trang_thai || row.quyet_dinh || row.ket_qua || "";
      const main = row.so_bien_lai || row.ho_ten || row.ma || row.bua || row.loai || row.thao_tac || "Bản ghi";
      const sub = [row.id != null ? "#" + row.id : "", row.ho_ten ? row.ma : ""].filter(Boolean).join(" · ");
      return '<tr' + (String(row[identifier]) === currentRecord ? ' class="api-selected"' : "") +
        '><td><strong>' + esc(main) + '</strong><span class="meta">' + esc(sub) + '</span></td><td>' +
        (status ? '<span class="badge ' + (/^(Đã|Hoạt động|Khớp|Có mặt)/.test(status) ? "success" : "neutral") +
          '">' + esc(status) + "</span>" : "—") + '</td><td class="optional-col">' + summary.map(col =>
          row[col] == null ? "" : '<span class="meta">' + esc(label(col) + " · " + format(row[col])) + '</span>').join("") +
        '</td><td><button type="button" data-row="' + index + '">Chi tiết</button></td></tr>';
    }).join("") || '<tr><td colspan="4">Chưa có bản ghi phù hợp.</td></tr>';
    $("api-rows").querySelectorAll("[data-row]").forEach(button => button.onclick = () => openDetail(panel, rows[button.dataset.row]));
  }

  function showDrawer(title, content, editing) {
    $("api-drawer-title").textContent = title;
    $("api-fields").innerHTML = content;
    $("api-error").hidden = true;
    $("api-save").hidden = !editing;
    $("api-save").textContent = "Lưu vào SQLite";
    if (!$("api-drawer").open) $("api-drawer").showModal();
  }

  function openDetail(panel, row) {
    const statuses = rowActions[panel.key] || {};
    const status = panel.key === "changes" ? row.ket_qua : row.trang_thai || row.quyet_dinh || row.ket_qua;
    const options = data.actions.filter(a => statuses[a.key] &&
      (statuses[a.key] === "*" || statuses[a.key].split("|").includes(status)));
    if (panel.key === "batches" && status === "Đã chốt") {
      options.push(...data.actions.filter(a => ["meal_adjust","meal_send","meal_receive"].includes(a.key)));
    }
    if (panel.key === "arrivals" && status === "Hợp lệ") {
      options.push(...data.actions.filter(a => a.key === "pickup_request"));
    }
    const canReveal = panel.key === "requests" && row._can_reveal;
    const allowedOptions = options.filter(a => (a.key !== "pickup_verify" || canReveal)
      && (a.key !== "birthdate_decide" || row.truong === "ngay_sinh")
      && (a.key !== "guardian_main_decide" || row.truong === "chinh")
      && (a.key !== "guardian_main_request" || Number(row.chinh) === 0)
      && (a.key !== "catalog_end" || row.hieu_luc !== "Hết hiệu lực")
      && (a.key !== "revoke" && a.key !== "authorization_revoke" || !row.luc_thu_hoi)
      && (a.key !== "announce" || !row.luc_thong_bao));
    showDrawer(panel.title + (row.id != null ? " · #" + row.id : ""), '<dl class="facts">' +
      Object.entries(row).filter(([k]) => !k.startsWith("_"))
        .map(([k,v]) => "<dt>" + esc(label(k)) + "</dt><dd>" + esc(format(v) || "—") + "</dd>").join("") +
      "</dl>" + allowedOptions.map(a => '<button type="button" data-op="' + esc(a.key) + '">' + esc(a.title) + "</button> ").join("") +
      (canReveal ? '<button id="api-reveal" type="button">Đối chiếu CCCD</button><output id="api-cccd"></output>' : "") +
      (panel.key === "receipts" ? '<p><button id="api-print" type="button">In biên lai</button> ' +
        '<button data-receipt="xlsx" type="button">Xuất biên lai Excel</button> ' +
        '<button data-receipt="csv" type="button">Xuất biên lai CSV</button></p>' : ""), false);
    $("api-fields").querySelectorAll("[data-op]").forEach(button => button.onclick = () =>
      openAction(options.find(a => a.key === button.dataset.op), {
        ...row, dinh_danh:"", so_giay:"", so_hieu:"", bangChot:row.id, luotDon:row.id,
      }));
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

  function choicesFor(field) {
    if (field === "lop") return data.groups;
    const panels = { tre:["children","roster"], nhanSu:["staff","teachers"], giaoVien:["teachers"],
      quyen:["rights"], taiKhoan:["accounts"], phuongAn:["plans"], thayCho:["schedule"], thayThe:["schedule"],
      donNghi:["leave"], bienDong:["changes"], dot:["intakes"], giamHo:["guardians"],
      nguoiNhan:["contacts"], thucDon:["menu"], bua:["meals"], bangChot:["batches"], chiTiet:["details"],
      soDu:["credit"], khoanDich:["debts"], khoanGoc:["debts"], phieuGoc:["receipts"],
      ky:["periods"], kyGoc:["periods"], luotDon:["arrivals"], yeuCau:["requests"] };
    return data.panels.find(p => panels[field]?.includes(p.key))?.rows.filter(row =>
      row.id != null && (field !== "ky" || row.dang_mo === 1)) || [];
  }

  function openAction(action, row = {}) {
    const fields = action.fields.map(f => {
      const req = f.required ? " required" : "";
      let value = row[f.name] ?? "";
      if (f.name === "lop" && group) value = group;
      if (f.name === "bangChot" && !value && screen === "11") value = q.get("record") || "";
      if (f.name === "gio") value = time;
      if (f.type === "select") return '<label>' + esc(f.label) + ' <select name="' + esc(f.name) + '"' + req +
        '><option value="">Chọn</option>' + f.options.map(o => '<option' + (o === value ? " selected" : "") +
          '>' + esc(o) + '</option>').join("") + "</select></label>";
      const choices = f.type === "number" ? choicesFor(f.name) : [];
      if (choices.length || (f.type === "number" && f.name === "ky")) return '<label>' + esc(f.label) + ' <select name="' + esc(f.name) + '"' + req +
        '><option value="">Chọn</option>' + choices.map(option => '<option value="' + esc(option.id) + '"' +
          (String(option.id) === String(value) ? " selected" : "") + '>' + esc("#" + option.id + " · " +
          [option.ma, option.ho_ten || option.so_bien_lai || option.bua || option.loai || option.thao_tac].filter(Boolean).join(" · ")) +
          '</option>').join("") + '</select></label>';
      const kind = ({nam_hoc:"Năm học", nhom_tuoi:"Nhóm tuổi"})[f.name];
      const referencePanel = data.panels.find(p => p.key === "class_references" || p.key === "catalog");
      if (kind && referencePanel) {
        const codes = [...new Set(referencePanel.rows.filter(item => item.loai === kind &&
          (item.trang_thai == null || item.trang_thai === "Đã duyệt")).map(item => item.ma))];
        return '<label>' + esc(f.label) + ' <select name="' + esc(f.name) + '"' + req +
          '><option value="">Chọn mã</option>' + codes.map(code => '<option' + (code === value ? " selected" : "") +
          '>' + esc(code) + '</option>').join("") + '</select></label>';
      }
      const type = f.type === "count" ? "number" : f.type;
      return '<label>' + esc(f.label) + ' <input name="' + esc(f.name) + '" type="' + esc(type) + '" value="' + esc(value) +
        '"' + req + (type === "number" ? ' min="' + (f.type === "count" ? 0 : 1) + '" step="1"' : "") + '></label>';
    }).join("");
    showDrawer(action.title, fields, true);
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
        message(result.rows ? result.rows.map(row => "#" + row.tre + " " +
          (row.error ? row.error : "đã ghi lượt #" + row.id)).join(" · ") :
          "Đã ghi vào SQLite" + (result.id != null ? " · #" + result.id : "") + ". " + (result.warning || ""));
      } catch (error) {
        $("api-error").textContent = error.message;
        $("api-error").hidden = false;
      } finally {
        $("api-save").disabled = false;
      }
    };
  }

  try {
    demo = await api("/api/demo");
    const requested = q.get("role") || sessionStorage.getItem(selectionKey);
    role = demo.roles[requested] ? requested : initial[screen];
    if (!q.get("role") && !demo.screens[screen].roles.includes(role)) role = initial[screen];
    sessionStorage.setItem(selectionKey, role);
    shell();
    await load();
  } catch (error) {
    if ($("api-message")) message(error.message, true);
    else $("main").textContent = "Không tải được API. Mở prototype qua python prototype/server.py.";
  }
})();
