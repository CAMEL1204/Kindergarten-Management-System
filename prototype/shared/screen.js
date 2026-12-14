
"use strict";
window.Demo = (() => {
  const nav = window.DemoNav;
  const $ = (id) => document.getElementById(id);
  const e = nav.enc;
  const allowed = (roles, role) => !roles || roles.split(" ").includes(role);
  const tones = {
    "Nháp":"neutral", "Hết hiệu lực":"neutral", "Ngừng áp dụng":"neutral", "Dự kiến":"neutral",
    "Chờ duyệt":"pending", "Chờ xác nhận":"pending", "Chờ đối chiếu":"pending", "Chờ đủ điều kiện bắt đầu học":"pending",
    "Đã duyệt":"success", "Đã xác nhận":"success", "Hoạt động":"success", "Đang áp dụng":"success", "Có hiệu lực":"success",
    "Đang làm":"success", "Đang học":"success", "Đã chốt":"success", "Đã bàn giao":"success", "Khớp":"success",
    "Đã đối soát":"success", "Đã phát hành":"success", "Đã thu":"success", "Đã thông báo":"info", "Đã gửi":"info",
    "Sắp áp dụng":"info", "Có mặt":"success", "Tái nhập":"info", "Dư có":"info", "Dạy thay":"info",
    "Yêu cầu bổ sung":"warning", "Cần cập nhật":"warning", "Treo":"warning", "Chênh lệch":"warning",
    "Xác nhận một phần":"warning", "Còn nợ":"warning", "Thiếu giấy tờ":"warning", "Quá hạn":"danger",
    "Từ chối":"danger", "Khóa":"locked", "Thu hồi":"locked",
  };
  const badge = (status) => `<span class="badge ${tones[status] || "neutral"}">${e(status)}</span>`;
  const date = (iso) => iso ? iso.split("-").reverse().join("/") : "Chưa ghi";
  const month = (iso) => iso.split("-").reverse().join("/");
  const money = (value) => new Intl.NumberFormat("vi-VN").format(value) + " đ";
  const note = (value, tone = "info") => `<p class="notice ${tone}">${e(value)}</p>`;
  const facts = (pairs) => `<dl class="facts">${pairs.map(([key, value]) => `<dt>${e(key)}</dt><dd>${e(value ?? "Chưa ghi")}</dd>`).join("")}</dl>`;
  const card = (title, html) => `<section class="demo-card"><h3>${e(title)}</h3>${html}</section>`;
  function link(text, screen, role, context) {
    const selected = nav.localRole(role);
    return nav.canOpenLocal(screen, selected, context) ? `<a href="${e(nav.url(screen, selected, context))}">${e(text)}</a>` : "";
  }
  const row = (id, name, status, extra = {}) => ({ id, name, status, ...extra });
  const field = (key, label, value = "", options = {}) => ({ key, label, value, ...options });
  const action = (label, run, fields = []) => ({ label, run, fields });
  const transition = (label, status, effect) => action(label, () => {
    if (effect) effect();
    return status;
  });
  const reason = (label, status, effect) => action(label, ({ reason }) => {
    if (!reason) return { error: "Nhập lý do trước khi xác nhận." };
    if (effect) effect(reason);
    return status;
  }, [field("reason", "Lý do (bắt buộc)", "", { type:"textarea", required:true })]);

  const options = (values, chosen) => values.map((entry) => {
    const [value, text] = Array.isArray(entry) ? entry : [entry, entry];
    return `<option value="${e(value)}" ${String(value) === String(chosen) ? "selected" : ""}>${e(text)}</option>`;
  }).join("");
  function control(f) {
    const { key, label, value, type = "text", required = true, min, max, step } = f;
    const attrs = `name="${e(key)}" ${required ? "required" : ""}`;
    const input = f.choices ? `<select ${attrs}>${options(f.choices, value)}</select>` :
      type === "textarea" ? `<textarea ${attrs} maxlength="300" rows="3">${e(value)}</textarea>` :
      type === "date" || type === "month" ? `<input ${attrs} type="text" ${nav.dateAttrs(type)} value="${e(nav.fromISO(value, type))}">` :
        `<input ${attrs} type="${e(type)}" value="${e(value)}" ${min !== undefined ? `min="${e(min)}"` : ""}
          ${max !== undefined ? `max="${e(max)}"` : ""} ${step ? `step="${e(step)}"` : ""}>`;
    return `<label>${e(label)}${input}</label>`;
  }

  function mount(config) {
    const { id, title, section, tabs = [["main",title]], records, contexts = [] } = config;
    const roles = config.roles.filter(profile => nav.canOpenLocal(id, nav.localRole(profile)));
    const defaultRole = roles[0];
    const incomingRole = nav.scenarioRole(nav.params.get("role"));
    const state = { role:roles.includes(incomingRole) ? incomingRole : defaultRole, tab:"", query:"", page:0 };
    const visibleTabs = () => tabs.filter(([, , permits]) => allowed(permits, state.role));
    function chooseTab(key) {
      const visible = visibleTabs();
      state.tab = visible.some(([id]) => id === key) ? key : visible[0][0];
      state.page = 0;
    }
    const requestedTab = nav.params.get("tab");
    chooseTab(requestedTab === "directory" ? (state.role === "vp" ? "classes" : "school") : requestedTab);
    for (const context of contexts) {
      const incoming = nav.params.get(context.key);
      const values = context.choices.map((entry) => Array.isArray(entry) ? entry[0] : entry);
      state[context.key] = values.includes(incoming) ? incoming : context.value ?? values[0];
    }
    const previous=window.history?.state?.prototype;
    if(previous?.id===id&&roles.includes(previous.state.role)){
      Object.assign(state,previous.state);
      if(!visibleTabs().some(([key])=>key===state.tab))chooseTab(null);
    }
    const contextFields = () => contexts.filter((f) => !f.show || f.show(state));
    let selected;
    let activeAction = "";
    let opener;
    let noticeTimer;
    const activeTab = () => visibleTabs().find(([key]) => key === state.tab);
    const visibleRows = () => records.filter((r) => (!r.tab || r.tab === state.tab) && (!config.visible || config.visible(r, state)));
    const allowedRows = () => visibleRows().filter((r) => !state.query ||
      normalize(r.name + " " + r.id + " " + (config.statusRow?.(r, state) || r.status)).includes(normalize(state.query)));
    const normalize = (text) => text.toLocaleLowerCase("vi").normalize("NFD").replace(/\p{Diacritic}/gu, "").replaceAll("đ","d").trim();

    function render() {
      nav.paint(id, nav.localRole(state.role), "menu", state.tab);
      $("context-fields").innerHTML = contextFields().map((f) => control({ ...f, value:state[f.key] })).join("") +
        (config.contextNote ? `<span class="muted">${e(config.contextNote(state))}</span>` : "");
      $("context").hidden = !contextFields().length && !config.contextNote;
      $("tabs").hidden = visibleTabs().length < 2;
      $("tabs").innerHTML = visibleTabs().map(([key,label]) => `<button type="button" role="tab" id="tab-${key}"
        tabindex="${key === state.tab ? 0 : -1}" aria-selected="${key === state.tab}" aria-controls="results" data-tab="${key}">${e(label)}</button>`).join("");
      $("results").setAttribute("aria-labelledby", visibleTabs().length > 1 ? "tab-" + state.tab : "list-title");
      $("list-title").textContent = activeTab()[1];
      $("summary").innerHTML = config.summary?.(state) || "";
      const create = config.create?.(state);
      $("create").hidden = !create;
      $("create").textContent = create?.label || "";
      renderRows();
    }

    function renderRows() {
      const rows = allowedRows();
      const mayExport = state.role !== "gv" || (id === "14" && state.tab === "mine");
      const headings = config.exportHeadings || ["Mã", "Họ tên / Nội dung", "Trạng thái", "Thông tin"];
      ExcelDownload.bind($("list-title").parentElement, "MH-" + id + "-" + state.tab, headings,
        mayExport ? rows.map(r => config.exportRow?.(r, state) || [
          r.id, r.name, config.statusRow?.(r, state) || r.status, config.summaryRow?.(r, state) ?? r.summary,
        ]) : [], mayExport);
      const pages = Math.max(1, Math.ceil(rows.length / 25));
      state.page = Math.min(state.page, pages - 1);
      const section = rows.slice(state.page * 25, state.page * 25 + 25);
      $("rows").innerHTML = section.map((r) => {
        const summary = e(config.summaryRow?.(r, state) ?? r.summary ?? "");
        return `<tr><td class="child"><b>${e(r.name)}</b><small>${e(r.id)}</small>
        ${summary ? `<span class="compact-only row-summary">${summary}</span>` : ""}</td>
        <td>${badge(config.statusRow?.(r, state) || r.status)}</td><td class="optional-col">${summary}</td>
        <td><button type="button" data-record="${e(r.id)}" aria-label="Chi tiết ${e(r.name)}">Chi tiết</button></td></tr>`;
      }).join("") ||
        `<tr><td colspan="4" class="empty">${state.query ? "Không có kết quả theo bộ lọc." : "Chưa có dữ liệu trong ngữ cảnh này."}</td></tr>`;
      $("count").textContent = `${rows.length} kết quả`;
      $("paging").hidden = pages < 2;
      $("page").textContent = `Trang ${state.page + 1}/${pages}`;
      $("prev").disabled = state.page === 0;
      $("next").disabled = state.page + 1 >= pages;
      window.history?.replaceState({...window.history.state,prototype:{id,state:{...state},filters:$("filters").classList?.contains("expanded")}},"");
    }

    function available() {
      if (!selected) return [];
      if (selected.id === "") {
        const create = config.create?.(state);
        return create ? [create] : [];
      }
      return visibleRows().includes(selected) ? config.actions?.(selected, state) || [] : [];
    }
    function draw() {
      const r = selected;
      $("drawer-title").textContent = r.name;
      $("drawer-meta").textContent = `MH-${id}${r.id ? " · " + r.id : ""}`;
      const actions = available();
      const item = actions.find(({ label }) => label === activeAction);
      $("drawer-content").innerHTML = (r.id ? card("Trạng thái", badge(config.statusRow?.(r, state) || r.status) + (r.history?.length ?
        `<details><summary>Lịch sử thao tác</summary><ul class="source-list">${r.history.map((entry) => `<li>${e(entry)}</li>`).join("")}</ul></details>` : "")) +
        (config.details?.(r, state) || "") : "") +
        (item?.fields.length ? card(item.label, item.fields.map(control).join("")) : "") +
        '<p id="drawer-error" class="error" role="alert" tabindex="-1" hidden></p>';
      $("drawer-buttons").innerHTML = '<button type="button" data-close>Đóng</button>' + (item?.fields.length ?
        '<button type="button" data-back>Quay lại</button><button type="submit" class="primary">Xác nhận</button>' :
        actions.map(({ label }, i) => `<button type="button" data-action="${i}" ${i === 0 ? 'class="primary"' : ""}>${e(label)}</button>`).join(""));
      const exportDetail = !item && r.id && config.exportDetail?.(r, state);
      if (exportDetail) ExcelDownload.bind($("drawer-buttons"), exportDetail.filename, exportDetail.headings, exportDetail.rows);
    }
    function error(message) {
      $("drawer-error").textContent = message;
      $("drawer-error").hidden = false;
      $("drawer-error").focus();
    }
    function apply(item, values) {
      const live = available().find(({ label }) => label === item?.label);
      if (!live) return error("Quyền hoặc trạng thái đã thay đổi.");
      const result = live.run(values);
      if (result?.error) return error(result.error);
      if (typeof result === "string") selected.status = result;
      const label = live.label;
      if (selected.id) (selected.history ??= []).push(nav.roles[state.role] + " · " + label);
      config.onApply?.();
      activeAction = "";
      if (!selected.id) $("drawer").close();
      render();
      if ($("drawer").open) {
        draw();
        $("drawer").querySelector("[data-close]").focus();
      }
      $("result-notice").textContent = `Đã lưu · ${label}`;
      $("result-notice").hidden = false;
      clearTimeout(noticeTimer);
      noticeTimer = setTimeout(() => { $("result-notice").hidden = true; }, 3000);
    }
    function open(record, trigger) {
      selected = record;
      opener = trigger;
      activeAction = record.id ? "" : available()[0]?.label;
      draw();
      $("drawer").showModal();
      if (!record.id) $("drawer-content").querySelector("input, select, textarea")?.focus();
      else {
        $("drawer-title").tabIndex = -1;
        $("drawer-title").focus();
      }
    }
    $("title").textContent = title;
    $("crumb").textContent = section + " / MH-" + id;
    $("role").innerHTML = options(roles.map((key) => [key, nav.roles[nav.localRole(key)]]), state.role);
    $("role").onchange = (event) => {
      state.role = event.target.value;
      chooseTab(state.tab);
      config.onRole?.(state);
      render();
    };
    config.onRole?.(state);
    $("context-fields").onchange = (event) => {
      const {name,value}=event.target;
      state[name]=value;state.page=0;render();
      $("context-fields").querySelector(`[name="${name}"]`)?.focus();
    };
    function changeTab(key) { chooseTab(key); render(); $("tab-" + state.tab).focus(); }
    $("tabs").onclick = (event) => {
      const target = event.target.closest("[data-tab]");
      if (target) changeTab(target.dataset.tab);
    };
    $("tabs").onkeydown = (event) => {
      const names = visibleTabs().map(([key]) => key);
      const i = names.indexOf(state.tab);
      const targets = { ArrowLeft:(i + names.length - 1) % names.length, ArrowRight:(i + 1) % names.length, Home:0, End:names.length - 1 };
      if (!Object.hasOwn(targets, event.key)) return;
      event.preventDefault();
      changeTab(names[targets[event.key]]);
    };
    $("query").oninput = (event) => { state.query = event.target.value; state.page = 0; renderRows(); };
    $("clear").onclick = () => { $("query").value = ""; state.query = ""; state.page = 0; renderRows(); $("query").focus(); };
    function turnPage(delta) {
      state.page+=delta;renderRows();
      if (document.activeElement?.disabled) $(delta>0?"prev":"next").focus();
    }
    $("prev").onclick = () => turnPage(-1);
    $("next").onclick = () => turnPage(1);
    $("rows").onclick = (event) => {
      const trigger = event.target.closest("[data-record]");
      const record = trigger && visibleRows().find(({ id }) => id === trigger.dataset.record);
      if (record) open(record, trigger);
    };
    $("create").onclick = (event) => {
      const create = config.create?.(state);
      if (create) open(row("", create.label, ""), event.target);
    };
    $("drawer-form").onsubmit = (event) => {
      event.preventDefault();
      const data = Object.fromEntries([...new FormData(event.currentTarget)].map(([key,value]) => [key,value.trim()]));
      const invalid = nav.convertDates(event.currentTarget, data);
      if (invalid) return error(invalid);
      apply(available().find(({ label }) => label === activeAction), data);
    };
    $("drawer").onclick = (event) => {
      if (event.target.closest("[data-close]")) return $("drawer").close();
      if (event.target.closest("[data-back]")) {
        activeAction = "";
        draw();
        $("drawer").querySelector("[data-action], [data-close]").focus();
        return;
      }
      const trigger = event.target.closest("[data-action]");
      if (!trigger) return;
      const item = available()[Number(trigger.dataset.action)];
      if (!item) return;
      if (!item.fields.length) return apply(item, {});
      activeAction = item.label;
      draw();
      $("drawer-content").querySelector("input, select, textarea")?.focus();
    };
    $("drawer").onclose = () => {
      const replacement = selected?.id && [...$("rows").querySelectorAll("[data-record]")].find((item) => item.dataset.record === selected.id);
      const fallback=$("list-title");
      fallback.tabIndex=-1;
      (opener?.isConnected ? opener : replacement || fallback).focus();
      selected = null;
    };
    $("menu-open").onclick = () => $("menu").showModal();
    $("menu").onclick = (event) => { if (event.target.closest("[data-close]")) $("menu").close(); };
    $("filter-toggle").onclick = () => {
      const expanded = $("filters").classList.toggle("expanded");
      $("filter-toggle").setAttribute("aria-expanded", expanded);
      renderRows();
      if (expanded) $("query").focus();
    };
    $("query").value=state.query;
    if(previous?.filters){
      $("filters").classList.add("expanded");
      $("filter-toggle").setAttribute("aria-expanded","true");
    }
    render();
    nav.tableAccess();
    const requested = visibleRows().find((r) => r.id === nav.params.get("record")) ||
      config.resolveRecord?.(visibleRows(), state);
    if (requested) open(requested, null);
  }
  return { mount, row, field, action, transition, reason, facts, card, note, badge, date, month, money, link, e };
})();

