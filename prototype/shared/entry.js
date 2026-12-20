"use strict";

// Trang gốc điều hướng theo tài khoản máy chủ hoặc vai trò của kịch bản mẫu khi mở bằng file://.
(async () => {
  const $ = (id) => document.getElementById(id);
  if (location.protocol === "file:") {
    const select = $("hub-role");
    for (const [role, name] of Object.entries(DemoNav.roles)) select.add(new Option(name, role));
    const requested = DemoNav.params.get("role") || DemoNav.readSession("hub-role", "bgh");
    select.value = Object.hasOwn(DemoNav.roles, requested) ? requested : "bgh";
    const render = () => {
      const links = DemoNav.renderLocalHub(select.value);
      $("hub-menu").innerHTML = links;
      $("hub-empty").hidden = Boolean(links);
      DemoNav.writeSession("hub-role", select.value);
    };
    select.onchange = render;
    render();
    $("hub").hidden = false;
    return;
  }
  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
  const sessionKey = "kindergarten-session";
  const selectionKey = "kindergarten-api-role";
  const params = new URLSearchParams(location.search);
  let day = params.get("date");
  let time = params.get("time");
  const app = $("entry-app");
  let token = sessionStorage.getItem(sessionKey);
  let production = false;

  // Chỉ quay lại đường dẫn màn hình nội bộ /mh-NN/index.html, không chuyển sang nơi khác.
  function safeNext(value) {
    if (!value) return null;
    try {
      const target = new URL(value, location.origin);
      return target.origin === location.origin && /^\/mh-\d{2}\/index\.html$/.test(target.pathname) ? target : null;
    } catch (error) {
      return null;
    }
  }
  const next = safeNext(params.get("next"));
  day = day || next?.searchParams.get("date");
  time = time || next?.searchParams.get("time");

  async function api(url, body, role) {
    const headers = { "Content-Type": "application/json", ...(token ? { "X-Session-Token": token } : {}),
      ...(role ? { "X-Demo-Role": role } : {}) };
    const response = await fetch(url, { headers, ...(body ? { method: "POST", body: JSON.stringify(body) } : {}) });
    const result = await response.json();
    if (!response.ok) {
      const error = new Error(result.error || "Yêu cầu không thành công.");
      error.status = response.status;
      error.field = result.field;
      throw error;
    }
    return result;
  }

  function show(html) {
    app.innerHTML = html;
    app.hidden = false;
  }

  function status(form, text, error = false) {
    const line = form.querySelector(".entry-message");
    line.textContent = text;
    line.classList.toggle("session-error", error);
  }

  // Kiểm tra trường trống bằng câu tiếng Việt trước khi gửi (form dùng novalidate).
  function missing(form) {
    const empty = [...form.querySelectorAll("input[required]")].find(input => !input.value.trim());
    if (!empty) return false;
    status(form, "Nhập " + empty.closest("label").firstChild.textContent.trim().toLowerCase() + ".", true);
    empty.focus();
    return true;
  }

  function busy(form, on) {
    form.querySelectorAll("button, input").forEach(control => { control.disabled = on; });
  }

  // ---- Đăng nhập ----
  function loginView(message = "", username = "") {
    document.title = "Quản lý mầm non · Đăng nhập";
    $("sidebar").hidden = true;
    $("entry").classList.remove("workspace");
    show(`<form id="login" class="panel entry-form" method="post" action="#" novalidate>
      <header class="entry-header"><span class="brand-mark" aria-hidden="true">MN</span>
        <div><h1>Đăng nhập</h1><p class="muted">Hệ thống quản lý trường mầm non</p></div></header>
      <div class="entry-fields">
        <label>Tên đăng nhập <input name="ten_dang_nhap" autocomplete="username" autocapitalize="none"
          spellcheck="false" required value="${esc(username)}"></label>
        <label>Mật khẩu <input name="mat_khau" type="password" autocomplete="current-password" required></label>
        <p class="entry-message" role="status" aria-live="polite">${esc(message)}</p>
      </div>
      <footer class="entry-actions">
        <button type="button" class="text-button" data-forgot>Quên mật khẩu?</button>
        <button type="submit" class="primary">Đăng nhập</button>
      </footer>
    </form>`);
    const form = $("login");
    form.querySelector("[data-forgot]").onclick = () => {
      if (production) status(form, "Liên hệ Hiệu trưởng để đặt lại mật khẩu.");
      else forgotView();
    };
    form.onsubmit = async (event) => {
      event.preventDefault();
      if (missing(form)) return;
      const values = Object.fromEntries(new FormData(form));
      busy(form, true);
      status(form, "Đang đăng nhập…");
      try {
        token = (await api("/api/login", values)).token;
        Workday.reset();
        sessionStorage.setItem(sessionKey, token);
        await route();
      } catch (error) {
        busy(form, false);
        status(form, error.message, true);
        form.elements.mat_khau.select();
      }
    };
    form.elements[username ? "mat_khau" : "ten_dang_nhap"].focus();
  }

  // ---- Quên mật khẩu: Email/SĐT → OTP giả lập → mật khẩu mới ----
  function forgotView(identifier = "") {
    show(`<form id="forgot" class="panel entry-form" method="post" action="#" novalidate>
      <header class="entry-header"><div><h1>Quên mật khẩu</h1>
        <p class="muted">Nhập Email hoặc SĐT đã gắn với tài khoản để nhận mã OTP.</p></div></header>
      <div class="entry-fields">
        <label>Email hoặc SĐT <input name="dinh_danh" autocomplete="username" inputmode="email" required
          value="${esc(identifier)}"></label>
        <p class="entry-message" role="status" aria-live="polite"></p>
      </div>
      <footer class="entry-actions">
        <button type="button" class="text-button" data-back>Quay lại đăng nhập</button>
        <button type="submit" class="primary">Gửi mã OTP</button>
      </footer>
    </form>`);
    const form = $("forgot");
    form.querySelector("[data-back]").onclick = () => loginView();
    form.onsubmit = async (event) => {
      event.preventDefault();
      if (missing(form)) return;
      await sendCode(form, form.elements.dinh_danh.value.trim());
    };
    form.elements.dinh_danh.focus();
  }

  async function sendCode(form, identifier) {
    busy(form, true);
    try {
      const result = await api("/api/password/forgot", { dinh_danh: identifier });
      if (result.otp_demo) console.info("OTP demo cho " + identifier + ": " + result.otp_demo);
      resetView(identifier, result);
    } catch (error) {
      busy(form, false);
      status(form, error.message, true);
    }
  }

  function resetView(identifier, sent) {
    show(`<form id="reset" class="panel entry-form" method="post" action="#" novalidate>
      <header class="entry-header"><div><h1>Đặt mật khẩu mới</h1>
        <p class="muted">${esc(sent.message)} Mã có hiệu lực ${esc(sent.han_phut)} phút và chỉ dùng một lần.</p></div></header>
      <div class="entry-fields">
        ${sent.otp_demo ? `<p class="notice info entry-otp"><span>OTP demo</span> <strong>${esc(sent.otp_demo)}</strong>
          <small>Không gửi SMTP/SMS. Mã cũng được ghi vào console trình duyệt.</small></p>` : ""}
        <input type="hidden" name="dinh_danh" autocomplete="username" value="${esc(identifier)}">
        <label>Mã OTP <input name="otp" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]*" required></label>
        <label>Mật khẩu mới <input name="mat_khau_moi" type="password" autocomplete="new-password" required></label>
        <label>Nhập lại mật khẩu mới <input name="nhap_lai" type="password" autocomplete="new-password" required></label>
        <p class="entry-message" role="status" aria-live="polite"></p>
      </div>
      <footer class="entry-actions">
        <button type="button" class="text-button" data-resend>Gửi lại mã</button>
        <button type="submit" class="primary">Đặt mật khẩu</button>
      </footer>
    </form>`);
    const form = $("reset");
    form.querySelector("[data-resend]").onclick = () => sendCode(form, identifier);
    form.onsubmit = async (event) => {
      event.preventDefault();
      if (missing(form)) return;
      const values = Object.fromEntries(new FormData(form));
      if (values.mat_khau_moi !== values.nhap_lai) {
        status(form, "Hai lần nhập mật khẩu mới chưa khớp.", true);
        return form.elements.nhap_lai.select();
      }
      busy(form, true);
      try {
        const result = await api("/api/password/reset", { dinh_danh: identifier, otp: values.otp.trim(),
          mat_khau_moi: values.mat_khau_moi });
        loginView("Đã đặt lại mật khẩu. Đăng nhập bằng mật khẩu mới.", result.ten_dang_nhap);
      } catch (error) {
        busy(form, false);
        status(form, error.message, true);
        const field = form.elements[error.field === "mat_khau_moi" ? "mat_khau_moi" : "otp"];
        field?.select();
      }
    };
    form.elements.otp.focus();
  }

  // ---- Điều hướng theo quyền ----
  async function route() {
    let demo;
    try {
      demo = await api("/api/demo?" + new URLSearchParams({ ...(day ? { date: day } : {}), ...(time ? { time } : {}) }));
    } catch (error) {
      if (error.status !== 401) throw error;
      token = null;
      sessionStorage.removeItem(sessionKey);
      return loginView(error.message);
    }
    production = Boolean(demo.production);
    day = demo.production ? demo.businessDate : day || demo.businessDate || "2026-10-12";
    time = demo.production ? demo.businessTime : time || demo.businessTime || "16:15";
    const roles = Object.keys(demo.roles);
    if (!roles.length) {
      await api("/api/logout", {});
      token = null;
      sessionStorage.removeItem(sessionKey);
      return loginView("Tài khoản chưa có vai trò được cấp tại thời điểm này.");
    }
    let notice = "";
    let role = [params.get("role"), sessionStorage.getItem(selectionKey), ...roles].find(item => roles.includes(item));
    if (next) {
      const screen = next.pathname.slice(4, 6);
      const requested = next.searchParams.get("role");
      const wanted = Object.hasOwn(demo.roles, requested) ? [requested] : [sessionStorage.getItem(selectionKey), ...roles];
      role = wanted.find(item => roles.includes(item) && demo.screens[screen]?.roles.includes(item)) ||
        (roles.includes(requested) ? requested : roles[0]);
      if (demo.screens[screen]?.roles.includes(role)) {
        next.searchParams.set("role", role);
        next.searchParams.set("date", day);
        next.searchParams.set("time", time);
        sessionStorage.setItem(selectionKey, role);
        return location.replace(next.pathname + next.search);
      }
      notice = "Tài khoản không có quyền mở MH-" + screen + ". Đã mở trang theo vai trò của bạn.";
    }
    sessionStorage.setItem(selectionKey, role);
    await hubView(demo, role, notice);
  }

  async function hubView(demo, role, notice) {
    const link = (screen, extra = {}) => "mh-" + screen + "/index.html?" + new URLSearchParams({ role, date: day, time,
      ...extra });
    const pending = {pending:"1"};
    const renderItem = item => `<li><a href="${esc(link(item.screen, { tab: item.tab, ...pending, ...(["12","13"].includes(item.screen) ? {period:"*"} : {}) }))}">
      <span>${esc(item.label)}</span>
      <strong class="badge warning" aria-label="${esc(item.count)} hồ sơ">${esc(item.count)}</strong>
      </a></li>`;
    function renderQueue(result) {
      const groups = DemoNav.queueGroups(demo, role, result.items);
      const total = groups.flatMap(([, items]) => items).reduce((sum, item) => sum + item.count, 0);
      const queue = groups.map(([title, items]) => {
      const screens = [...new Set(items.map(item => item.screen))];
      return `<section class="entry-queue-group"><h2>${esc(title)}</h2>${screens.map(id =>
        `<h3>${esc(demo.screens[id].menuLabel)}</h3><ul>${items.filter(item => item.screen === id)
          .map(renderItem).join("")}</ul>`).join("")}</section>`;
    }).join("");
      $("queue-total").textContent = total + " việc chờ duyệt";
      $("hub-export").disabled = !total;
      $("queue-items").innerHTML = queue;
      $("approval-queue").hidden = !total && !["bgh","deputy","cc","td","nh","hy"].includes(role);
      if (!total) $("queue-items").innerHTML = '<p class="wd-empty">Không có hồ sơ chờ duyệt.</p>';
    }
    const hubUrl = selected => "?" + new URLSearchParams({hub:"1", role:selected, date:day, time});
    document.title = "Việc hôm nay · Quản lý mầm non";
    show(`<div class="entry-inbox">
      <header class="app-menu-bar" hidden>
        <button type="button" data-menu aria-label="Mở điều hướng"><span class="app-menu-icon" aria-hidden="true"></span></button><strong>Quản lý mầm non</strong>
      </header>
      <nav class="wd-tools" id="wd-tools" aria-label="Tiện ích"></nav>
      <div class="heading hub-heading">
        <div><h1 id="queue-title">Việc hôm nay</h1><p class="muted">${esc(demo.roles[role])} · <span id="wd-time">${esc(DemoNav.fromISO(day))} · ${esc(time)}</span></p></div>
        ${DemoNav.renderHubRoles(demo, role, hubUrl)}
      </div>
      ${notice ? `<p class="notice">${esc(notice)}</p>` : ""}
      <div id="wd-stats" aria-label="Tổng quan theo vai trò"></div>
      <div class="wd-board">
        <div class="wd-stack">
          <section class="panel wd-section" id="approval-queue" hidden>
            <header><h2 id="queue-total">Chờ duyệt</h2><button type="button" id="hub-export" disabled>Xuất Excel</button></header>
            <p id="hub-export-error" role="status" hidden></p>
            <div class="entry-queue" id="queue-items"></div>
          </section>
          <section class="panel wd-section">
            <header><h2>Việc cần làm</h2><span id="wd-count"></span><button id="wd-refresh">Làm mới</button></header>
            <div id="wd-tasks"><p class="wd-empty">Đang kiểm tra công việc…</p></div>
          </section>
        </div>
        <div class="wd-stack">
          <section class="panel wd-section"><header><h2>Mở nhanh</h2></header><div class="wd-shortcuts" id="wd-shortcuts"></div></section>
          <section class="panel wd-section"><header><h2>Gần đây</h2></header><div id="wd-recent"></div></section>
        </div>
      </div>
    </div>`);
    const host = $("wd-tools");
    host.onQueue = renderQueue;
    const workday = Workday.mount({demo,role,day,time,api:url=>api(url,null,role),host,hub:true});
    $("wd-refresh").onclick = workday.refresh;
    workday.refresh();
    $("hub-export").onclick = async (event) => {
      const button = event.currentTarget;
      button.disabled = true;
      $("hub-export-error").hidden = true;
      try {
        await ExcelDownload.fetchFile("/api/inbox/export?" + new URLSearchParams({date:day, time}),
          {"X-Demo-Role":role, ...(token ? {"X-Session-Token":token} : {})}, "hang-doi.xlsx");
      } catch (error) {
        $("hub-export-error").textContent = error.message;
        $("hub-export-error").hidden = false;
      } finally { button.disabled = false; }
    };
    const currentHub = hubUrl(role);
    const menu = $("entry-menu");
    $("entry").classList.add("workspace");
    app.classList.add("wide");
    DemoNav.mountAppSidebar({
      html: DemoNav.renderRoleSidebar(demo, role, link, currentHub),
      desktop: $("sidebar"), drawer: menu, trigger: app.querySelector("[data-menu]"),
      demo, role, home: currentHub, password: openPasswordDialog,
      session: async button => {
        button.disabled = true;
        try {
          await api("/api/logout", {});
          token = null;
          workday.destroy();
          Workday.reset();
          sessionStorage.removeItem(sessionKey);
          if (menu.open) menu.close();
          app.classList.remove("wide");
          loginView("Đã đăng xuất.");
        } catch (error) {
          button.disabled = false;
          window.alert(error.message);
        }
      },
    });
  }

  function openPasswordDialog() {
    const dialog = document.createElement("dialog");
    dialog.className = "modal session-dialog";
    dialog.setAttribute("aria-labelledby", "password-title");
    dialog.innerHTML = `<form class="session-form" novalidate>
      <header class="dialog-header"><h2 id="password-title">Đổi mật khẩu</h2></header>
      <div class="dialog-body session-fields">
        <label>Mật khẩu hiện tại <input name="mat_khau_hien_tai" type="password" autocomplete="current-password" required></label>
        <label>Mật khẩu mới <input name="mat_khau_moi" type="password" autocomplete="new-password" required></label>
        <label>Nhập lại mật khẩu mới <input name="nhap_lai" type="password" autocomplete="new-password" required></label>
        <p class="entry-message session-message" role="status" aria-live="polite"></p>
      </div>
      <footer class="dialog-actions"><button type="button" data-cancel>Hủy</button>
        <button class="primary" type="submit">Đổi mật khẩu</button></footer></form>`;
    document.body.append(dialog);
    const form = dialog.querySelector("form");
    dialog.addEventListener("close", () => dialog.remove());
    form.querySelector("[data-cancel]").onclick = () => dialog.close();
    form.onsubmit = async (event) => {
      event.preventDefault();
      if (missing(form)) return;
      const values = Object.fromEntries(new FormData(form));
      if (values.mat_khau_moi !== values.nhap_lai) return status(form, "Hai lần nhập mật khẩu mới chưa khớp.", true);
      busy(form, true);
      try {
        token = (await api("/api/password", { mat_khau_hien_tai: values.mat_khau_hien_tai,
          mat_khau_moi: values.mat_khau_moi })).token;
        sessionStorage.setItem(sessionKey, token);
        status(form, "Đã đổi mật khẩu. Các phiên khác của tài khoản đã đóng.");
        setTimeout(() => dialog.close(), 1200);
      } catch (error) {
        busy(form, false);
        status(form, error.message, true);
      }
    };
    dialog.showModal();
  }

  try {
    if (token) return await route();
    production = Boolean((await api("/api/demo")).production);
    loginView(params.get("note") || "");
  } catch (error) {
    show('<p class="notice">Không tải được API. Mở hệ thống qua <code>python prototype/server.py</code>.</p>');
  }
})();
