
"use strict";
window.DemoNav = (() => {
  const roles = { bgh:"Hiệu trưởng", deputy:"Phó hiệu trưởng chuyên môn", vp:"Văn phòng", gv:"Giáo viên · Lớp A",
    gv2:"Giáo viên Hà", gv3:"Giáo viên Mai", kt:"Kế toán", bep:"Bộ phận bếp", truc:"Nhân sự trực",
    nh:"Được giao duyệt nhận trẻ hộ", hy:"Được giao duyệt hủy lượt trả", cc:"Được giao duyệt chuyên cần", td:"Được ủy quyền duyệt thực đơn" };
  const profiles = { deputy:"bgh", gv2:"gv", gv3:"gv" };
  const grantRights = { truc:"Trực NV08", nh:"Duyệt nhận trẻ hộ", hy:"Duyệt hủy lượt trả",
    cc:"Duyệt chuyên cần", td:"Duyệt thực đơn" };
  const menu = [
    ["Quản trị hệ thống", [
      ["01", "Quản trị tài khoản", "bgh"],
      ["03", "Thiết lập cấu hình vận hành", "bgh deputy"],
    ]],
    ["Quản lý thông tin danh mục", [
      ["02", "Cập nhật danh mục dùng chung", "bgh deputy vp kt"],
    ]],
    ["Quản lý trẻ và lớp học", [
      ["04", "Quản lý hồ sơ trẻ", "bgh deputy vp gv"],
      ["05", "Quản lý xếp lớp", "bgh deputy vp"],
      ["08", "Quản lý giao nhận trẻ", "vp gv truc nh hy"],
      ["09", "Quản lý chuyên cần", "gv cc"],
    ]],
    ["Quản lý nhân sự", [
      ["06", "Quản lý hồ sơ nhân sự", "bgh deputy vp"],
      ["07", "Quản lý phân công giảng dạy", "bgh deputy vp gv"],
    ]],
    ["Báo cáo thống kê", [
      ["14", "Quản lý báo cáo", "bgh deputy gv vp kt bep"],
    ]],
    ["Quản lý học phí", [
      ["12", "Lập bảng phải thu", "bgh deputy kt"],
      ["13", "Quản lý thanh toán học phí", "bgh deputy kt"],
    ]],
    ["Quản lý bữa ăn", [
      ["10", "Quản lý thực đơn", "bgh deputy gv bep td"],
      ["11", "Quản lý suất ăn", "gv bep"],
    ]],
  ];
  const localScreens = new Map(menu.flatMap(([, items]) => items).map(item => [item[0], item]));
  const screenTitle = id => localScreens.get(id)?.[1];
  const params = new URLSearchParams(location.search);
  const scenarioRole = role => Object.hasOwn(profiles, role) ? profiles[role] : role;
  function localRole(profile) {
    const incoming = params.get("role");
    return scenarioRole(incoming) === profile ? incoming : profile;
  }
  const enc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" })[char]);
  function url(id, role, context = {}) {
    const query = new URLSearchParams({ ...(role ? { role } : {}), ...context }).toString();
    return `../mh-${id}/index.html${query ? "?" + query : ""}`;
  }
  function renderGroups(groups, isVisible, renderLink) {
    return groups.map(([title, items]) => {
      const links = items.filter(isVisible);
      return links.length ? `<p class="nav-group">${enc(title)}</p>${links.map(renderLink).join("")}` : "";
    }).join("");
  }
  function sidebar(groups, isVisible, renderLink, home, activeScreen) {
    const visible = groups.map(([title, items]) => [title, items.filter(isVisible)]).filter(([, items]) => items.length);
    const openGroup = visible.find(([, items]) => items.some(item => (Array.isArray(item) ? item[0] : item) === activeScreen)) || visible[0];
    return `<a href="${enc(home)}" class="brand hub-link"><span class="brand-mark" aria-hidden="true">MN</span>Quản lý mầm non</a>
      <nav class="nav" aria-label="Điều hướng chính">${visible.map(group =>
        `<details class="nav-branch"${group === openGroup ? " open" : ""}><summary class="nav-group">${enc(group[0])}</summary>
          ${group[1].map(renderLink).join("")}</details>`).join("")}</nav>`;
  }
  function renderRoleSidebar(demo, role, href, home, activeScreen) {
    return sidebar(demo.menuGroups, id => Object.hasOwn(demo.roles, role) && demo.screens[id].roles.includes(role), id =>
      `<a href="${enc(href(id))}"${id === activeScreen ? ' aria-current="page"' : ""}>${enc(demo.screens[id].menuLabel)}</a>`, home, activeScreen);
  }
  let mobileShellViewport;
  function syncMobileShell() {
    const header = document.querySelector(".app-menu-bar");
    if (!header) return;
    header.hidden = !mobileShellViewport.matches;
    if (header.hidden) {
      const menu = document.querySelector(".menu-drawer[open]");
      if (menu) menu.close();
    }
  }
  function mountAppSidebar({html, desktop, drawer, trigger, demo, role, home, password, session}) {
    if (!mobileShellViewport) {
      mobileShellViewport = window.matchMedia("(max-width: 1023px)");
      mobileShellViewport.addEventListener("change", syncMobileShell);
    }
    syncMobileShell();
    for (const container of [desktop, drawer]) {
      const id = container.id + "-account-menu";
      const activeRole = demo.roles[role];
      const grants = Object.entries(demo.roles).filter(([key]) => key !== role);
      const initial = Array.from(demo.username?.trim() || "")[0]?.toLocaleUpperCase("vi") || "";
      const identity = `<span class="account-avatar" aria-hidden="true">${enc(initial)}</span>
        <span class="sidebar-identity"><strong>${enc(demo.username)}</strong><small>${enc(activeRole)}</small></span>`;
      const account = demo.username ? `<button type="button" class="sidebar-account" popovertarget="${enc(id)}"
        aria-label="Tài khoản ${enc(demo.username)}" aria-haspopup="dialog">
        ${identity}
        <span class="account-chevron" aria-hidden="true"></span></button>
        <div class="panel account-popover" id="${enc(id)}" popover="auto" role="dialog" aria-label="Tài khoản">
          <div class="account-profile">${identity}</div>
          ${grants.length ? '<div class="account-grants"><p>Vai trò khác đang có, chuyển ở trang chủ</p><ul>' +
            grants.map(([, name]) => '<li>' + enc(name) + '</li>').join("") + '</ul></div>' : ""}
          <div class="account-actions">
            <a href="${enc(home)}">Về trang chủ</a>
            <button type="button" data-account-password>Đổi mật khẩu</button>
          </div>
          <div class="account-exit"><button type="button" data-account-session>Đăng xuất</button></div>
        </div>` : '<button type="button" data-account-session>Đăng nhập</button>';
      container.innerHTML = html + `<footer class="sidebar-footer">${account}</footer>` +
        (container === drawer ? '<button type="button" data-menu-close class="app-menu-close" aria-label="Đóng menu" autofocus>×</button>' : "");
      const panel = container.querySelector(".account-popover");
      const passwordButton = container.querySelector("[data-account-password]");
      if (panel) {
        const accountButton = container.querySelector(".sidebar-account");
        panel.addEventListener("beforetoggle", event => {
          if (event.newState !== "open") return;
          const bounds = accountButton.getBoundingClientRect();
          panel.style.bottom = document.documentElement.clientHeight - bounds.top + 8 + "px";
          panel.style.left = bounds.left + "px";
          panel.style.width = bounds.width + "px";
        });
        passwordButton.onclick = () => {
          panel.hidePopover();
          if (drawer.open) drawer.close();
          password();
        };
      }
      const sessionButton = container.querySelector("[data-account-session]");
      sessionButton.onclick = () => session(sessionButton);
    }
    desktop.hidden = false;
    drawer.querySelector("[data-menu-close]").onclick = () => drawer.close();
    trigger.onclick = () => drawer.showModal();
  }
  function firstAllowedScreen(demo, role) {
    return demo.menuGroups.flatMap(([, screens]) => screens).find(id => demo.screens[id].roles.includes(role));
  }
  function renderHubRoles(demo, role, href) {
    const roles = Object.entries(demo.roles);
    if (roles.length < 2) return "";
    return `<details class="hub-roles"><summary>Chuyển vai trò</summary>
      <nav class="panel" aria-label="Vai trò được cấp">${roles.map(([id, name]) =>
        `<a href="${enc(href(id))}"${id === role ? ' aria-current="page"' : ""}>${enc(name)}</a>`).join("")}</nav>
      </details>`;
  }
  function queueGroups(demo, role, items) {
    return demo.menuGroups.flatMap(([title, ids]) => {
      const matches = ids.flatMap(id => Object.hasOwn(demo.roles, role) && demo.screens[id].roles.includes(role)
        ? items.filter(item => item.screen === id) : []);
      return matches.length ? [[title, matches]] : [];
    });
  }
  function localQuery(role, context = {}) {
    const query = new URLSearchParams({role});
    for (const key of ["date", "time"]) {
      const value = context[key] || params.get(key);
      if (value) query.set(key, value);
    }
    return query;
  }
  function canOpenLocal(screen, role, context = {}) {
    const menuRole = ["gv2", "gv3"].includes(role) ? "gv" : role;
    if (!localScreens.get(screen)?.[2].split(" ").includes(menuRole)) return false;
    if (!Object.hasOwn(grantRights, role)) return true;
    // MH-09 mặc định xem bảng ngày 13/10 lúc 09:00 của kịch bản điều chỉnh.
    const [day, time] = role === "cc" ? ["2026-10-13", "09:00"] : window.Scenario.clock(screen);
    const query = localQuery(role, context);
    return hasGrant(grantRights[role], null, query.get("date") || day, query.get("time") || time);
  }
  function renderLocalHub(role) {
    return renderGroups(menu, ([id]) => canOpenLocal(id, role), ([id, label]) =>
      `<a class="panel" href="mh-${id}/index.html?${enc(localQuery(role))}">${enc(label)}</a>`);
  }
  function render(id, role, tab = "", context = {}) {
    return sidebar(menu, ([screen]) => canOpenLocal(screen, role, context), ([screen, label]) => {
      const target = screen === "07" && scenarioRole(role) === "gv" ? "mine" : "";
      const current = screen === id && (!target || target === tab);
      const query = localQuery(role, context);
      if (target) query.set("tab", target);
      return `<a href="../mh-${screen}/index.html?${enc(query)}" ${current ? 'aria-current="page"' : ""}>${enc(label)}</a>`;
    }, "../index.html?" + localQuery(role, context), id);
  }
  function paint(id, role, mobileId, tab, context) {
    const html = render(id, role, tab, context);
    document.getElementById("sidebar").innerHTML = html;
    document.getElementById(mobileId).innerHTML = html + '<div class="dialog-actions"><button type="button" data-close>Đóng menu</button></div>';
    const heading = document.querySelector("main .heading > div");
    const title = heading?.querySelector("h1");
    if (title) {
      title.textContent = screenTitle(id);
      document.title = screenTitle(id);
    }
    if (window.Scenario && heading && !document.getElementById("clock-chip")) {
      const chip = document.createElement("p");
      chip.id = "clock-chip";
      chip.className = "badge info clock-chip";
      chip.textContent = Scenario.clockText(id);
      heading.append(chip);
    }
  }
  // Ngày hiển thị và nhập theo dd/MM/yyyy, kỳ theo MM/yyyy; lưu nội bộ theo ISO.
  function fromISO(value, kind = "date") {
    if (!value) return "";
    const parts = value.split("-");
    return kind === "month" ? parts[1] + "/" + parts[0] : parts.reverse().join("/");
  }
  function toISO(text, kind = "date") {
    const value = String(text || "").trim();
    if (kind === "month") {
      const match = /^(\d{2})\/(\d{4})$/.exec(value);
      return match && +match[1] >= 1 && +match[1] <= 12 ? match[2] + "-" + match[1] : "";
    }
    const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(value);
    if (!match) return "";
    const iso = match[3] + "-" + match[2] + "-" + match[1];
    const date = new Date(iso + "T00:00:00Z");
    return !Number.isNaN(+date) && date.toISOString().slice(0, 10) === iso ? iso : "";
  }
  const dateAttrs = (kind = "date") => kind === "month" ?
    'inputmode="numeric" placeholder="mm/yyyy" pattern="\\d{2}/\\d{4}" data-kind="month" autocomplete="off"' :
    'inputmode="numeric" placeholder="dd/mm/yyyy" pattern="\\d{2}/\\d{2}/\\d{4}" data-kind="date" autocomplete="off"';
  // Thông báo kiểm tra hợp lệ bằng tiếng Việt thay cho thông báo theo ngôn ngữ máy của trình duyệt.
  const viNumber = (value) => Number(value).toLocaleString("vi-VN", { maximumFractionDigits: 6 });
  function fieldName(input) {
    const label = input.closest("label");
    const text = label ? [...label.childNodes].filter((node) => node.nodeType === Node.TEXT_NODE)
      .map((node) => node.textContent).join(" ").replace(/\s+/g, " ").trim() : "";
    return text || input.getAttribute("aria-label") || "";
  }
  function validityMessage(input) {
    const v = input.validity;
    const name = fieldName(input);
    const kind = input.dataset.kind || (input.placeholder === "dd/mm/yyyy" ? "date" : input.placeholder === "mm/yyyy" ? "month" : "");
    const step = input.getAttribute("step");
    const message = v.valueMissing ? (input.tagName === "SELECT" ? "Chọn một giá trị." : "Không được để trống.") :
      v.badInput ? "Nhập một số hợp lệ." :
      v.rangeUnderflow ? "Giá trị nhỏ nhất là " + viNumber(input.min) + "." :
      v.rangeOverflow ? "Giá trị lớn nhất là " + viNumber(input.max) + "." :
      v.stepMismatch ? (!step || Number(step) === 1 ? "Chỉ nhập số nguyên." : "Giá trị phải theo bước " + viNumber(step) + ".") :
      v.patternMismatch ? (kind === "month" ? "Kỳ phải theo dạng mm/yyyy." : kind === "date" ? "Ngày phải theo dạng dd/mm/yyyy." : "Giá trị không đúng định dạng.") :
      v.tooLong ? "Tối đa " + input.maxLength + " ký tự." :
      v.typeMismatch ? "Giá trị không đúng định dạng." : "Giá trị không hợp lệ.";
    return name ? name + ": " + message : message;
  }
  document.addEventListener("invalid", (event) => {
    const input = event.target;
    input.setCustomValidity("");
    if (!input.validity.valid) input.setCustomValidity(validityMessage(input));
  }, true);
  for (const type of ["input", "change"]) document.addEventListener(type, (event) => event.target.setCustomValidity?.(""), true);
  // Gọi máy chủ. Mất mạng hoặc phản hồi hỏng được nói bằng tiếng Việt thay cho lỗi của trình duyệt.
  async function request(url, options) {
    try { return await fetch(url, options); }
    catch { throw new Error("Không kết nối được máy chủ. Kiểm tra mạng rồi thử lại."); }
  }
  async function requestJSON(url, options) {
    const response = await request(url, options);
    const result = await response.json().catch(() => null);
    if (response.ok && result) return result;
    throw Object.assign(new Error(result ? result.error || "Yêu cầu không thành công." :
      "Máy chủ đang gặp sự cố. Thử lại sau ít phút."), {status:response.status, field:result?.field});
  }
  // Đổi mọi ô ngày/kỳ trong form về ISO. Trả về chuỗi lỗi nếu có ô sai định dạng.
  function convertDates(form, values) {
    for (const input of form.querySelectorAll("[data-kind]")) {
      if (!input.value.trim()) { values[input.name] = ""; continue; }
      const iso = toISO(input.value, input.dataset.kind);
      if (!iso) return input.dataset.kind === "month" ? "Kỳ phải theo dạng mm/yyyy." : "Ngày phải theo dạng dd/mm/yyyy và là ngày có thật.";
      values[input.name] = iso;
    }
    return "";
  }
  function readSession(key, fallback) {
    try { return JSON.parse(sessionStorage.getItem("kindergarten-demo:"+key)) ?? fallback; }
    catch { return fallback; }
  }
  function writeSession(key, value) {
    try {
      const storageKey="kindergarten-demo:"+key;
      const json=JSON.stringify(value);
      if(sessionStorage.getItem(storageKey)!==json){
        sessionStorage.setItem(storageKey,json);
        sessionStorage.setItem("kindergarten-demo:revision",JSON.stringify(readSession("revision",0)+1));
      }
      return true;
    }
    catch { return false; }
  }
  let revision;
  window.addEventListener?.("pagehide",()=>{revision=readSession("revision",0);});
  window.addEventListener?.("pageshow",event=>{
    if(event.persisted&&revision!==readSession("revision",0))location.reload();
  });
  function staffChangeAt(changes, person, day) {
    return changes.filter(r=>r.person===person&&r.status==="Đã xác nhận"&&r.from<=day&&(!r.until||day<=r.until))
      .sort((a,b)=>a.from.localeCompare(b.from)).at(-1);
  }
  const demoStaff = "GV01";
  const demoGrants = [
    ["Trực NV08","2026-10-16","07:00","17:30"], ["Đối chiếu CCCD","2026-10-16","07:00","17:30"],
    ["Duyệt nhận trẻ hộ","2026-10-16","16:00","17:30"], ["Duyệt hủy lượt trả","2026-10-16","16:00","17:30"],
    ["Duyệt chuyên cần","2026-10-13","09:00","17:30"], ["Duyệt thực đơn","2026-10-16","07:00","17:30"],
  ].map(([right,until,start,end])=>({right,group:"A",from:"2026-10-12",until,start,end}));
  function staffUnavailable(person, day) {
    const change=staffChangeAt(readSession("staff-changes-v2",[]),person,day);
    const account=readSession("accounts-v2",[]).find(r=>r.staff===person);
    return account?.status==="Khóa" || ["Tạm nghỉ","Nghỉ việc"].includes(change?.type);
  }
  function hasGrant(right, group, day, time) {
    const account=readSession("accounts-v2",[]).find(r=>r.staff===demoStaff);
    return !staffUnavailable(demoStaff,day) && (account?.grants ?? demoGrants).some(g=>
      !g.revoked && g.right===right && (group===null || g.group===group) && g.from<=day && day<=g.until && (!time||g.start<=time && time<g.end));
  }
  function childPlacement(id, day) {
    return readSession("child-moves-v2",window.Scenario?.moves||[]).filter(m=>m.subject.id===id&&m.status==="Đã duyệt"&&m.effective<=day)
      .sort((a,b)=>a.effective.localeCompare(b.effective)).at(-1);
  }
  function tableAccess() {
    for (const region of Array.from(document.querySelectorAll?.(".table-scroll") || [])) {
      region.tabIndex=0;
      region.setAttribute("role","region");
      if (!region.hasAttribute("aria-label")) region.setAttribute("aria-label","Bảng dữ liệu, cuộn ngang khi cần");
      region.addEventListener("keydown",event=>{
        if(event.target!==region||region.scrollWidth<=region.clientWidth||!["ArrowLeft","ArrowRight"].includes(event.key))return;
        event.preventDefault();
        region.scrollLeft+=event.key==="ArrowRight"?48:-48;
      });
    }
  }
  function workingDays(from, until, cap=5) {
    const overrides=readSession("working-days",{});
    let count=0;
    for(let t=Date.parse(from);t<=Date.parse(until)&&count<=cap;t+=86400000){
      const day=new Date(t);
      if(overrides[day.toISOString().slice(0,10)]??![0,6].includes(day.getUTCDay()))count++;
    }
    return count;
  }
  return { request, requestJSON, roles, url, params, enc, paint, screenTitle, renderRoleSidebar, mountAppSidebar, renderHubRoles, queueGroups,
    firstAllowedScreen, scenarioRole, localRole, canOpenLocal, renderLocalHub,
    fromISO, toISO, dateAttrs, convertDates, readSession, writeSession, staffChangeAt, workingDays,
    demoStaff, demoGrants, staffUnavailable, hasGrant, childPlacement, tableAccess };
})();

