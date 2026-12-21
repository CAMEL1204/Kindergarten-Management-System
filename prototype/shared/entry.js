"use strict";

// Trang gốc: mở qua máy chủ thì là form đăng nhập rồi điều hướng theo quyền tài khoản;
// mở trực tiếp bằng tệp (file://) thì giữ danh sách màn hình của bản demo tĩnh.
(async () => {
  if (location.protocol === "file:") return;
  const $ = (id) => document.getElementById(id);
  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
  const sessionKey = "kindergarten-session";
  const selectionKey = "kindergarten-api-role";
  const params = new URLSearchParams(location.search);
  let day = params.get("date");
  let time = params.get("time");
  const app = $("entry-app");
  const hub = $("hub");
  let token = sessionStorage.getItem(sessionKey);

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
    hub.hidden = true;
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
    status(form, "Chưa nhập " + empty.closest("label").firstChild.textContent.trim().toLowerCase() + ". Điền ô này rồi bấm lại.", true);
    empty.setAttribute("aria-invalid", "true");
    empty.focus();
    return true;
  }

  function busy(form, on) {
    form.querySelectorAll("button, input").forEach(control => { control.disabled = on; });
  }

  // ---- Đăng nhập ----
  function loginView(message = "", username = "") {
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
    form.querySelector("[data-forgot]").onclick = () => forgotView();
    form.onsubmit = async (event) => {
      event.preventDefault();
      if (missing(form)) return;
      const values = Object.fromEntries(new FormData(form));
      busy(form, true);
      status(form, "Đang đăng nhập…");
      try {
        token = (await api("/api/login", values)).token;
        sessionStorage.setItem(sessionKey, token);
        await route();
      } catch (error) {
        busy(form, false);
        status(form, error.message + (error.status === 401 ? " Kiểm tra chữ hoa, chữ thường rồi nhập lại, hoặc chọn Quên mật khẩu." : ""), true);
        form.elements.mat_khau.setAttribute("aria-invalid", "true");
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
  function firstScreen(demo, role) {
    const entry = demo.entries[role];
    if (entry !== undefined) return entry;
    return Object.keys(demo.screens).sort().find(id => demo.screens[id].roles.includes(role)) || null;
  }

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
    day = day || demo.businessDate || "2026-10-12";
    time = time || demo.businessTime || "16:15";
    const roles = Object.keys(demo.roles);
    if (!roles.length) {
      await api("/api/logout", {});
      token = null;
      sessionStorage.removeItem(sessionKey);
      return loginView("Tài khoản chưa có vai trò được cấp tại thời điểm này.");
    }
    let notice = "";
    if (next) {
      const screen = next.pathname.slice(4, 6);
      const wanted = [next.searchParams.get("role"), sessionStorage.getItem(selectionKey), ...roles];
      const role = wanted.find(item => item && demo.roles[item] && demo.screens[screen].roles.includes(item));
      if (role) {
        next.searchParams.set("role", role);
        sessionStorage.setItem(selectionKey, role);
        return location.replace(next.pathname + next.search);
      }
      notice = "Tài khoản không có quyền mở MH-" + screen + ". Đã mở trang theo vai trò của bạn.";
    }
    const role = roles[0];
    sessionStorage.setItem(selectionKey, role);
    const screen = firstScreen(demo, role);
    if (screen) {
      const target = new URLSearchParams({ role, date: day, time, ...(notice ? { note: notice } : {}) });
      return location.replace("mh-" + screen + "/index.html?" + target);
    }
    await inboxView(demo, role, notice);
  }

  // ---- Việc chờ duyệt (điểm vào của Ban giám hiệu) ----
  async function inboxView(demo, role, notice) {
    const result = await api("/api/inbox?" + new URLSearchParams({ date: day, time }), null, role);
    const link = (screen, extra = {}) => "mh-" + screen + "/index.html?" + new URLSearchParams({ role, date: day, time,
      ...extra });
    const renderItem = item => `<li><a href="${esc(link(item.screen, { tab: item.tab, ...(role === "bgh" ? {pending:"1"} : {}) }))}">
      <span>${esc(item.label)}</span><small>MH-${esc(item.screen)} · ${esc(demo.screens[item.screen].menu)}</small>
      <strong class="badge warning" aria-label="${esc(item.count)} hồ sơ">${esc(item.count)}</strong>
      ${role === "bgh" ? '<span class="queue-open">Mở danh sách chờ</span>' : ""}</a></li>`;
    const groups = [
      ["Giao nhận trẻ cần xử lý ngay", ["08"]],
      ["Hồ sơ & lớp", ["04","05"]],
      ["Nhân sự & lịch", ["06","07"]],
      ["Vận hành trong ngày", ["09","10"]],
      ["Tài chính", ["12","13"]],
      ["Báo cáo", ["14"]],
      ["Quản trị", ["01","02","03"]],
    ];
    const queue = role === "bgh" ? groups.map(([title, screens]) => {
      const matches = result.items.filter(item => screens.includes(item.screen));
      if (!matches.length) return "";
      if (screens[0] === "08") matches.sort((a,b) => Number(b.tab === "requests") - Number(a.tab === "requests"));
      return '<section class="entry-queue-group"><h3>' + esc(title) + '</h3><ul>' +
        matches.map(renderItem).join("") + '</ul></section>';
    }).join("") : '<ul>' + result.items.map(renderItem).join("") + '</ul>';
    const screens = Object.keys(demo.screens).sort().filter(id => demo.screens[id].roles.includes(role))
      .map(id => `<a class="panel" href="${esc(link(id))}"><small>MH-${id}</small><strong>${esc(demo.screens[id].menu)}</strong></a>`)
      .join("");
    show(`<div class="entry-inbox">
      <div class="heading"><div>
        <h1>Việc chờ duyệt</h1><p class="muted">${result.items.length ? esc(result.items.reduce((sum, item) => sum + Number(item.count || 0), 0)) +
          " hồ sơ đang chờ " + esc(demo.roles[role]) + " " + esc(demo.username) + " xử lý" : "Không có hồ sơ nào đang chờ " + esc(demo.username)}
          · ngày ${esc(day.split("-").reverse().join("/"))}, ${esc(time)}</p></div>
        <div class="entry-session"><button type="button" data-password>Đổi mật khẩu</button>
        <button type="button" data-logout>Đăng xuất</button></div></div>
      ${notice ? `<p class="notice">${esc(notice)}</p>` : ""}
      <section class="panel entry-queue" aria-labelledby="queue-title"><h2 id="queue-title">Chờ bạn quyết định</h2>
        ${result.items.length ? queue : '<p class="muted">Không có hồ sơ nào chờ bạn. Mở một màn hình bên dưới để xem việc hằng ngày.</p>'}</section>
      <h2 class="entry-subtitle">Mở màn hình làm việc</h2><nav class="demo-hub" aria-label="Màn hình được mở">${screens}</nav>
    </div>`);
    app.classList.add("wide");
    app.querySelector("[data-logout]").onclick = async () => {
      await api("/api/logout", {});
      token = null;
      sessionStorage.removeItem(sessionKey);
      app.classList.remove("wide");
      loginView("Đã đăng xuất.");
    };
    app.querySelector("[data-password]").onclick = () => openPasswordDialog();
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
    loginView(params.get("note") || "");
  } catch (error) {
    show('<p class="notice">Không tải được API. Mở hệ thống qua <code>python prototype/server.py</code>.</p>');
  }
})();
