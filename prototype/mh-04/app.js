
"use strict";

const $ = (id) => document.getElementById(id);
const sampleDay = Scenario.clock("04")[0];
const roles = { office: "Văn phòng", principal: "Hiệu trưởng", deputy: "Phó hiệu trưởng chuyên môn", teacher: "Giáo viên" };
const views = { profile: "Hồ sơ trẻ", intake: "Đợt tiếp nhận", care: "Lưu ý chăm sóc" };
const sections = { overview: "Tổng quan", intake: "Tiếp nhận", papers: "Giấy tờ", guardians: "Giám hộ / ủy quyền", care: "Lưu ý", history: "Lịch sử" };
const tones = {
  "Tái nhập": "info", "Đã gửi": "info", "Đã duyệt": "success", "Đã đối chiếu": "success", "Đã xác nhận": "success",
  "Đang học": "success", "Có hiệu lực": "success", "Đủ điều kiện bắt đầu học": "success",
  "Chờ duyệt": "pending", "Chờ xác nhận": "pending", "Chờ đủ điều kiện bắt đầu học": "pending",
  "Thiếu giấy tờ": "warning", "Nghi trùng": "warning", "Từ chối": "danger", "Thu hồi": "locked",
};

const children = DemoNav.readSession("child-profiles-v2",[
  {
    id: "T01", name: "Bảo An", birth: "2022-03-12", group: "A", guardian: "Linh (mẹ)", enrolled: true,
    intakes: [
      { id: "TN01", kind: "Nhập mới", date: "2026-04-01", start: "2026-04-06", state: "Đã duyệt", papers: [{ name: "Bản sao khai sinh", state: "Đã đối chiếu" }] },
      { id: "TN02", kind: "Tái nhập", date: "2026-08-25", start: "2026-09-01", state: "Đã duyệt", papers: [{ name: "Phiếu tái nhập", state: "Đã đối chiếu" }] },
    ],
    authorizations: [{ name: "Vân (dì)", code: "UQ01", from: "2026-09-01", until: "2026-10-13" }],
    notes: [{ text: "Dị ứng tôm", basis: "Phiếu của phụ huynh", from: "2026-09-01", state: "Đã xác nhận" }],
    updates: [{ key: "birth", before: "2022-03-12", value: "2022-03-21", basis: "Đề nghị miệng", state: "Từ chối", reason: "Thiếu căn cứ", actor: "Hiệu trưởng" }],
  },
  {
    id: "T02", name: "Minh Anh", birth: "2022-07-10", group: "A", guardian: "Hạnh (mẹ)", enrolled: true,
    intakes: [{ id: "TN03", kind: "Nhập mới", date: "2026-08-25", start: "2026-09-01", state: "Đã duyệt", papers: [{ name: "Bản sao khai sinh", state: "Đã đối chiếu" }] }],
    authorizations: [], notes: [{ text: "Phụ huynh báo dị ứng sữa", basis: "Thông tin từ phụ huynh", from: "2026-10-13", state: "Chờ xác nhận" }], updates: [],
  },
  {
    id: "T03", name: "Gia Hân", birth: "2022-09-17", group: "", guardian: "Mai (mẹ)", enrolled: false,
    intakes: [{ id: "TN04", kind: "Nhập mới", date: "2026-10-10", start: "2026-10-19", state: "Đã duyệt",
      papers: [{ name: "Bản sao khai sinh", state: "Thiếu giấy tờ", due: "2026-10-16" }] }],
    authorizations: [], notes: [], updates: [],
  },
  {
    id: "T04", name: "Khánh Linh", birth: "2022-11-06", group: "", guardian: "Tuấn (bố)", enrolled: false,
    intakes: [{ id: "TN05", kind: "Nhập mới", date: "2026-10-12", start: "2026-10-19", state: "Chờ duyệt",
      papers: [{ name: "Bản sao khai sinh", state: "Đã đối chiếu" }] }],
    authorizations: [], notes: [], updates: [],
  },
  {
    id:"T06", name:"Hoàng Minh", birth:"2022-08-08", group:"", guardian:"Hòa (bố)", enrolled:false,
    ended:"2026-10-14", identifier:"DEMO-T06",
    intakes:[{id:"TN06",kind:"Nhập mới",date:"2026-08-25",start:"2026-09-01",state:"Đã duyệt",
      papers:[{name:"Bản sao khai sinh",state:"Đã đối chiếu"}]}],
    authorizations:[],notes:[],updates:[],
  },
  {
    id:"T16", name:"Nhật Nam", birth:"2023-02-10", group:"", guardian:"Quân (bố)", enrolled:false,
    intakes:[{id:"TN07",kind:"Nhập mới",date:"2026-10-08",start:"2026-10-19",state:"Đã duyệt",
      papers:[{name:"Bản sao khai sinh",state:"Đã đối chiếu"}]}],
    authorizations:[],notes:[],updates:[],
  },
  // Hồ sơ rút gọn của các trẻ còn lại trong dữ liệu mẫu chung, cùng mã, tên, lớp với MH-05, MH-08, MH-09.
  ...["T05","T07","T08","T09","T10","T11","T12","T13","T14","T15"].map(id=>{
    const child=Scenario.children[id];
    return { id, name:child.name, birth:child.birth, group:id==="T14"?"":Scenario.groupOn(id,sampleDay)||child.spans.at(-1)?.[0]||"", guardian:child.guardian+" ("+child.relation.toLowerCase()+")",
      enrolled:!["T14","T15"].includes(id), ...(id==="T14"?{ended:"2026-10-01"}:{}), ...(id==="T15"?{status:"Bảo lưu"}:{}),
      intakes:[{id:"TN-"+id,kind:"Nhập mới",date:"2026-08-20",start:"2026-09-01",state:"Đã duyệt",papers:[{name:"Bản sao khai sinh",state:"Đã đối chiếu"}]}],
      authorizations:[],notes:[],updates:[] };
  }),
]);
const saveProfiles=()=>DemoNav.writeSession("child-profiles-v2",children.map(child=>({
  ...child,notes:child.notes.filter(note=>!note.proposalId),
})));
const contacts=[["NLH-03","Vân (dì)"],["NLH-04","Hải (cậu)"],["NLH-05","Lan (bà ngoại)"]];
const sharedAuthorizations=DemoNav.readSession("authorizations-v2",null);
if(sharedAuthorizations)for(const child of children){
  if(Object.hasOwn(sharedAuthorizations,child.id))child.authorizations=sharedAuthorizations[child.id];
}
const saveAuthorizations=()=>DemoNav.writeSession("authorizations-v2",Object.fromEntries(children.map(child=>[child.id,child.authorizations])));
const proposals=DemoNav.readSession("care-proposals",[]);
for(const proposal of proposals){
  const child=children.find(r=>r.id===proposal.child);
  if(child)child.notes.push({...proposal,proposalId:proposal.id,state:proposal.state||"Đã gửi"});
}

let view = "profile";
let detail = "overview";
let current;
let opener;
let toastTimer;
const role = () => $("role").value;
const teacher = () => role() === "teacher";
const office = () => role() === "office";
const principal = () => role() === "principal";
const deputy = () => role() === "deputy";
const placement = child => DemoNav.childPlacement(child.id,sampleDay);
// Ngày thôi học là ngày đầu không còn học (cuối mở): trước ngày đó trẻ vẫn đang học ở lớp cũ.
const enrolledNow = child => child.enrolled || Boolean(child.ended && sampleDay < child.ended);
const leftSchool = child => profileState(child) === "Thôi học";
const lastGroup = child => Scenario.children[child.id]?.spans.at(-1)?.[0] || "";
const childGroup = child => leftSchool(child) ? "" : placement(child)?.target || child.group || Scenario.groupOn(child.id,sampleDay) || "";
const visible = (child) => child && (!teacher() || (childGroup(child) === "A" &&
  !["Bảo lưu","Thôi học"].includes(placement(child)?.after)));
const latest = (child) => child.intakes.at(-1);
const hasPapers = (intake) => intake.papers.every(({ state }) => state === "Đã đối chiếu");
const readiness = (intake) => intake.state === "Đã duyệt" && hasPapers(intake) ? "Đủ điều kiện bắt đầu học" : "Chờ đủ điều kiện bắt đầu học";
const profileState = (child) => placement(child)?.after || child.status || (enrolledNow(child) ? "Đang học" : child.ended && latest(child).kind!=="Tái nhập" ? "Thôi học" :
  readiness(latest(child)) === "Đủ điều kiện bắt đầu học" ? "Chờ xếp lớp" : readiness(latest(child)));
const careState = (child) => child.notes.some(({ state }) => state === "Chờ xác nhận") ? "Chờ xác nhận" : child.notes.at(-1)?.state || "Chưa ghi";
const className = (child) => childGroup(child) ? "Lớp " + childGroup(child) :
  leftSchool(child) ? (lastGroup(child) ? "Đã rời lớp " + lastGroup(child) : "Đã rời lớp") : "Chưa xếp";
const groupKey = (child) => childGroup(child) || (leftSchool(child) ? "x" : "-");
const date = (value) => value ? value.split("-").reverse().join("/") : "Chưa ghi";
const normalize = (value) => value.toLocaleLowerCase("vi").normalize("NFD").replace(/\p{Diacritic}/gu, "").replace(/đ/g, "d").trim();
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
const badge = (label) => `<span class="badge ${tones[label] || "neutral"}">${esc(label)}</span>`;
const facts = (items) => `<dl class="facts">${items.map(([name, value]) => `<dt>${name}</dt><dd>${esc(value)}</dd>`).join("")}</dl>`;
const card = (title, status, body) => `<section class="record-card"><h3>${esc(title)}</h3>${status ? badge(status) : ""}${body}</section>`;
const button = (id, label, primary = false) => `<button type="button" data-action="${id}" ${primary ? 'class="primary"' : ""}>${label}</button>`;
const actions = (buttons) => buttons ? `<div class="record-actions">${buttons}</div>` : "";
const options = (entries) => entries.map(([value, label]) => `<option value="${esc(value)}">${esc(label)}</option>`).join("");
// Ô ngày nhập và hiện theo dd/mm/yyyy, đổi về ISO khi gửi (DemoNav.convertDates).
const field = (label, name, value = "", type = "text", required = true) => type === "date" ?
  `<label>${label}<input ${required?"required ":""}name="${name}" type="text" ${DemoNav.dateAttrs()} value="${esc(DemoNav.fromISO(value))}"></label>` :
  `<label>${label}<input ${required?"required ":""}name="${name}" type="${type}" value="${esc(value)}" maxlength="160"></label>`;
const noteField = (label, name) => `<label>${label}<textarea required rows="3" maxlength="300" name="${name}"></textarea></label>`;

function renderMenu() {
  DemoNav.paint("04", ({ office:"vp", principal:"bgh", deputy:"deputy", teacher:DemoNav.localRole("gv") })[role()], "menu");
}

function showTabs(id, panel, labels, active) {
  $(id).innerHTML = Object.entries(labels).map(([key, label]) => `<button type="button" id="${id}-${key}" role="tab"
    aria-selected="${key === active}" aria-controls="${panel}" tabindex="${key === active ? 0 : -1}" data-tab="${key}">${label}</button>`).join("");
  $(panel).setAttribute("aria-labelledby", `${id}-${active}`);
}

function bindTabs(id, choose) {
  const tabs = $(id);
  tabs.onclick = (event) => {
    const tab = event.target.closest("[data-tab]");
    if (tab) choose(tab.dataset.tab);
  };
  tabs.onkeydown = (event) => {
    const keys = [...tabs.querySelectorAll("[data-tab]")].map((tab) => tab.dataset.tab);
    const i = keys.indexOf(event.target.dataset.tab);
    const destinations = { ArrowLeft: (i + keys.length - 1) % keys.length, ArrowRight: (i + 1) % keys.length, Home: 0, End: keys.length - 1 };
    if (i < 0 || !Object.hasOwn(destinations, event.key)) return;
    event.preventDefault();
    choose(keys[destinations[event.key]]);
  };
}

function filterStates() {
  const read = $("status-filter").value;
  const source = children.filter(visible);
  const states = view === "intake" ? source.flatMap((child) => child.intakes.map(({ state }) => state)) :
    source.map(view === "care" ? careState : profileState);
  $("status-filter").innerHTML = options([["", "Tất cả"], ...[...new Set(states)].map((value) => [value, value])]);
  if (states.includes(read)) $("status-filter").value = read;
}

function renderList() {
  const filter = $("status-filter").value;
  const group = $("class-filter").value;
  const query = normalize($("query").value);
  const rows = children.filter((child) => visible(child) && (!group || groupKey(child) === group) &&
    normalize(child.name + " " + child.id).includes(query)).flatMap((child) => {
    if (view === "intake") return [...child.intakes].reverse().map((entry) => ({ child, entry, state: entry.state }));
    return [{ child, state: view === "care" ? careState(child) : profileState(child) }];
  }).filter(({ state }) => !filter || filter === state);
  const extra = { profile: "Đợt tiếp nhận gần nhất", intake: "Điều kiện bắt đầu học", care: "Lưu ý gần nhất" }[view];
  ExcelDownload.bind($("count").parentElement, "MH-04-" + view,
    ["Mã trẻ", "Họ tên", "Lớp", "Trạng thái", "Mã đợt tiếp nhận", "Loại tiếp nhận", extra],
    teacher() ? [] : rows.map(({child, entry, state}) => {
      const intake = entry || latest(child);
      const value = view === "care" ? child.notes.at(-1)?.text : view === "intake" ? readiness(entry) : date(intake.date);
      return [child.id, child.name, className(child), state, intake.id, intake.kind, value];
    }), !teacher());
  $("list").innerHTML = `<thead><tr><th scope="col">Họ và tên</th><th scope="col" class="optional-col">Lớp</th>
    <th scope="col">Trạng thái</th><th scope="col" class="optional-col">${extra}</th><th scope="col" class="action">Thao tác</th></tr></thead>
    <tbody>${rows.map(({ child, entry, state }) => {
      const supplementary = view === "care" ? esc(child.notes.at(-1)?.text || "Chưa ghi") :
        view === "intake" ? badge(readiness(entry)) : esc(latest(child).id + " · " + date(latest(child).date));
      const intake = entry || latest(child);
      return `<tr>
        <td class="child"><div class="profile-name"><span class="profile-mark" aria-hidden="true">${child.id}</span>
          <div><b>${esc(child.name)}</b><small>${child.id}${entry ? " · " + entry.id : ""}</small></div></div></td>
        <td class="optional-col">${className(child)}</td>
        <td>${badge(state)} ${view !== "care" && intake.kind === "Tái nhập" ? badge("Tái nhập") : ""}</td>
        <td class="optional-col">${supplementary}</td>
        <td class="action"><button type="button" data-child="${child.id}" data-entry="${entry?.id || ""}"
          aria-label="Xem ${esc(child.name)}${entry ? " " + entry.id : ""}">Xem chi tiết</button></td></tr>`;
    }).join("") || '<tr><td class="empty" colspan="5">Không có hồ sơ theo bộ lọc.</td></tr>'}</tbody>`;
  $("count").textContent = `${rows.length} kết quả`;
}
function refresh() { filterStates(); renderList(); }

let selectedIntake = "";
const propertyNames = { birth: "Ngày sinh", guardian: "Giám hộ chính" };
const profileValue = (key, value) => key === "birth" ? date(value) : value;
function updateCard(change) {
  return card(propertyNames[change.key], change.state, facts([
    ["Đang dùng", profileValue(change.key, current[change.key])], ["Giá trị đề nghị", profileValue(change.key, change.value)],
    ["Căn cứ", change.basis], ...(change.reason ? [["Lý do", change.reason]] : []),
  ]) + actions(principal() && change.state === "Chờ duyệt" ? button("reject-update", "Từ chối") + button("approve-update", "Duyệt cập nhật", true) : ""));
}

function overview() {
  return card("Thông tin đang dùng", profileState(current), facts([
    ["Mã trẻ", current.id], ["Ngày sinh", date(current.birth)], ["Lớp", className(current)], ["Giám hộ chính", current.guardian],
  ]) + actions(office() && !current.updates.some(({ state }) => state === "Chờ duyệt") ? button("edit", "Cập nhật hồ sơ", true) : "")) +
    current.updates.filter(({ state }) => state !== "Đã duyệt").slice(-2).reverse().map(updateCard).join("");
}
function intakeCards() {
  return [...current.intakes].reverse().map((entry) => card(entry.id + " · " + entry.kind, entry.state, facts([
    ["Ngày đăng ký", date(entry.date)], ["Kênh tiếp nhận", entry.channel || "Trực tiếp"], ["Dự kiến học", date(entry.start)], ["Điều kiện nhập học", readiness(entry)],
  ]) + (entry.id === selectedIntake ? '<p class="muted">Đợt đang tra cứu</p>' : "") +
    (entry.reason ? `<p class="muted">${esc(entry.reason)}</p>` : "") +
    (entry.comparison ? facts([["Căn cứ đối chiếu",entry.comparison]]) : "") +
    actions(office() && entry.state === "Nháp" ? button("submit-intake:" + entry.id, "Gửi duyệt", true) : principal() && entry.state === "Chờ duyệt" ?
      button("reject-intake:" + entry.id, "Từ chối") + button("approve-intake:" + entry.id, "Duyệt tiếp nhận", true) : ""))).join("");
}
function papers() {
  return [...current.intakes].reverse().map((entry) => card(entry.id + " · " + entry.kind, "", entry.papers.map((paper, i) =>
    `<p><strong>${esc(paper.name)}</strong> ${badge(paper.state)}</p>
    ${paper.due && paper.state === "Thiếu giấy tờ" ? `<p class="muted">Hẹn bổ sung trước hoặc trong ngày ${date(paper.due)}.</p>` : ""}
    ${actions(office() && paper.state === "Thiếu giấy tờ" ? button(`paper:${entry.id}:${i}`, "Xác nhận đã đối chiếu") : "")}`).join(""))).join("");
}
function guardians() {
  return card("Giám hộ chính", "", facts([["Người giám hộ", current.guardian]])) +
    (current.authorizations.map((entry, i) => card(entry.code + " · " + entry.name,
      entry.revoked ? "Thu hồi" : sampleDay < entry.from ? "Sắp áp dụng" : sampleDay >= entry.until ? "Hết hiệu lực" : "Có hiệu lực",
      facts([["Từ ngày", date(entry.from)], ["Đến hết ngày", date(previousDay(entry.until))],
        ["Ngày tra hiệu lực", date(sampleDay)], ["Đối chiếu CCCD", "Đã ẩn"],
        ["Mã người nhận",entry.contact||"NLH-03"],["Căn cứ",entry.basis||"Giấy ủy quyền mẫu đã đối chiếu"],
        ...(entry.revoked ? [["Thời điểm thu hồi",entry.revokedAt],["Lý do thu hồi (ghi chú demo)", entry.revoked]] : [])]) +
        actions(office() && !entry.revoked && sampleDay < entry.until ? button("revoke-authorization:" + i, "Thu hồi ủy quyền") : ""))).join("") ||
      '<p class="muted">Chưa có giấy ủy quyền cố định.</p>') +
    actions(office() ? button("add-authorization", "Ghi giấy ủy quyền", true) : "");
}
function addAuthorization() {
  const child = current;
  form("Ghi giấy ủy quyền", `<label>Người nhận từ danh bạ mẫu<select name="contact" required>${options(contacts)}</select></label>` +
    field("Số giấy", "code") + field("Căn cứ đối chiếu", "basis") +
    field("Từ ngày", "from", sampleDay, "date") + field("Đến hết ngày", "last", sampleDay, "date"), "Lưu giấy ủy quyền", (v) => {
    if (!office() || !visible(child)) return "Tài khoản không có quyền ghi.";
    const contact=contacts.find(([id])=>id===v.contact);
    if (!contact || !v.basis || !v.code || !v.from || !v.last || v.from > v.last) return "Kiểm tra người nhận, căn cứ, số giấy và khoảng hiệu lực.";
    if (children.some(r=>r.authorizations.some(entry=>entry.code===v.code))) return "Số giấy ủy quyền đã được sử dụng.";
    const end = new Date(v.last + "T00:00:00Z");
    end.setUTCDate(end.getUTCDate() + 1);
    child.authorizations.push({ name:contact[1],contact:contact[0],basis:v.basis,code:v.code,from:v.from,until:end.toISOString().slice(0,10) });
    saveAuthorizations();
    finish("Đã ghi giấy ủy quyền.");
    return "";
  });
}
function previousDay(value) {
  const day = new Date(value + "T00:00:00Z");
  day.setUTCDate(day.getUTCDate() - 1);
  return day.toISOString().slice(0, 10);
}
function careCards() {
  const {params,url}=DemoNav;
  const fromMenu=params.get("child")===current.id&&/^BUA\d+$/.test(params.get("record")||"");
  return (fromMenu?'<div class="demo-links"><a href="'+esc(url("10","gv",{record:params.get("record"),week:params.get("week"),
    meal:params.get("meal"),group:"A"}))+'">Về bữa trong thực đơn tuần</a></div>':"")+
    actions(office() || teacher() ? button("care-add", office() ? "Ghi lưu ý" : "Gửi đề nghị lưu ý", true) : "") +
    ([...current.notes].reverse().map((note) => card("Lưu ý chăm sóc", note.state,
      `<p><strong>${esc(note.text)}</strong></p>${facts([["Căn cứ", note.basis], ["Áp dụng từ", date(note.from)],
        ...(note.reason ? [["Lý do", note.reason]] : [])])}${actions(
        note.state === "Đã gửi" && office() ? button("care-record:" + current.notes.indexOf(note), "Ghi chờ xác nhận", true) :
        deputy() && note.state === "Chờ xác nhận" ? button("care-reject:" + current.notes.indexOf(note), "Từ chối") +
        button("care-confirm:" + current.notes.indexOf(note), "Xác nhận lưu ý", true) : "")}`)).join("") ||
      '<p class="muted">Chưa ghi lưu ý chăm sóc.</p>');
}
function history() {
  return [...current.updates].reverse().map((entry) => card(propertyNames[entry.key], entry.state, facts([
    ["Trước", profileValue(entry.key, entry.before)], ["Đề nghị", profileValue(entry.key, entry.value)],
    ["Căn cứ", entry.basis], ["Người xử lý", entry.actor || "Chờ hiệu trưởng"], ...(entry.reason ? [["Lý do", entry.reason]] : []),
  ]))).join("") || '<p class="muted">Chưa có thay đổi hồ sơ.</p>';
}

function renderDrawer(focus = false) {
  const visibleSections = teacher() ? Object.fromEntries(Object.entries(sections).filter(([key]) => key !== "history")) : sections;
  showTabs("detail-tabs", "detail-panel", visibleSections, detail);
  $("drawer-meta").textContent = `${current.id} · ${className(current)}`;
  $("drawer-title").textContent = current.name;
  $("detail-panel").innerHTML = { overview, intake: intakeCards, papers, guardians, care: careCards, history }[detail]();
  if (focus) $(`detail-tabs-${detail}`).focus();
}
function openChild(child, section, trigger, intake = "") {
  if (!visible(child)) return;
  current = child;
  detail = teacher() && section === "history" ? "overview" : section;
  opener = trigger;
  selectedIntake = intake;
  renderDrawer();
  $("drawer").showModal();
}


function toast(text) {
  clearTimeout(toastTimer);
  $("toast").textContent = text;
  $("toast").hidden = false;
  toastTimer = setTimeout(() => { $("toast").hidden = true; }, 3200);
}
function finish(text) {
  saveProfiles();
  if ($("modal").open) $("modal").close();
  refresh();
  if (current && $("drawer").open) renderDrawer(true);
  toast(text);
}
function form(title, body, submitLabel, onSubmit) {
  const dialog = $("modal");
  dialog.innerHTML = `<header class="dialog-header"><h2 id="modal-title">${title}</h2>
    <button type="button" class="close" data-close aria-label="Đóng hộp thoại">×</button></header>
    <form class="form-shell"><div class="dialog-body">${body}<p class="error" role="alert" tabindex="-1" hidden></p></div>
    <footer class="dialog-actions"><button type="button" data-close>Quay lại</button>
      <button class="primary" type="submit">${submitLabel}</button></footer></form>`;
  const element = dialog.querySelector("form");
  element.onsubmit = (event) => {
    event.preventDefault();
    const values = Object.fromEntries([...new FormData(element)].map(([key, value]) => [key, value.trim()]));
    const error = DemoNav.convertDates(element, values) || onSubmit(values);
    if (error) {
      const feedback = element.querySelector(".error");
      feedback.hidden = false;
      feedback.textContent = error;
      feedback.focus();
    }
  };
  dialog.showModal();
  const first = element.querySelector("input, select, textarea, [data-close]");
  first?.focus();
}
function editProfile() {
  const child = current;
  form("Cập nhật hồ sơ", `<label>Trường cập nhật <select name="key">${options(Object.entries(propertyNames))}</select></label>
    <div id="new-value">${field("Ngày sinh mới (bắt buộc)", "value", child.birth, "date")}</div>
    ${noteField("Căn cứ đã đối chiếu (bắt buộc)", "basis")}
    <p class="muted">Hiệu trưởng duyệt trước khi áp dụng giá trị mới.</p>`, "Gửi duyệt", ({ key, value, basis }) => {
    if (!office() || !visible(child) || !Object.hasOwn(propertyNames, key) || child.updates.some(({ state }) => state === "Chờ duyệt")) return "Hồ sơ đã thay đổi. Mở lại trước khi gửi.";
    if (!value || !basis || value === child[key]) return "Nhập giá trị mới và căn cứ đối chiếu.";
    if (key === "birth" && value > sampleDay) return "Ngày sinh phải trước hoặc bằng ngày đang đối chiếu.";
    child.updates.push({ key, before: child[key], value, basis, state: "Chờ duyệt" });
    finish("Đã gửi đề nghị cập nhật.");
    return "";
  });
  $("modal").querySelector('[name="key"]').onchange = (event) => {
    $("new-value").innerHTML = event.target.value === "birth" ? field("Ngày sinh mới (bắt buộc)", "value", child.birth, "date") :
      field("Giám hộ chính mới (bắt buộc)", "value", child.guardian);
  };
}
function addCare() {
  const child = current;
  const asOffice = office();
  form(asOffice ? "Ghi lưu ý chăm sóc" : "Đề nghị lưu ý chăm sóc",
    noteField("Nội dung lưu ý (bắt buộc)", "text") + field("Căn cứ (bắt buộc)", "basis") +
    field("Áp dụng từ (bắt buộc)", "from", sampleDay, "date"), asOffice ? "Lưu chờ xác nhận" : "Gửi văn phòng",
    ({ text, basis, from }) => {
      if (!visible(child) || !(asOffice ? office() : teacher())) return "Tài khoản ngoài phạm vi cập nhật.";
      if (!text || !basis || !from) return "Nhập nội dung, căn cứ và ngày áp dụng.";
      child.notes.push({ text, basis, from, state: asOffice ? "Chờ xác nhận" : "Đã gửi" });
      finish(asOffice ? "Đã ghi lưu ý chờ xác nhận." : "Đã gửi đề nghị cho văn phòng.");
      return "";
    });
}
function decide(title, record, allowed, state, apply) {
  const reject = state === "Từ chối";
  const requiresReason = reject || state === "Thu hồi";
  form(title, requiresReason ? noteField("Lý do (bắt buộc)", "reason") :
    `<p>Áp dụng quyết định cho hồ sơ của <strong>${esc(current.name)}</strong>.</p>`, title, ({ reason }) => {
    if (!allowed()) return "Hồ sơ đã thay đổi hoặc ngoài quyền xử lý.";
    if (requiresReason && !reason) return "Nhập lý do trước khi xác nhận.";
    Object.assign(record, { state, reason, actor: roles[role()] });
    if(record.proposalId){
      const proposal=proposals.find(p=>p.id===record.proposalId);
      if(proposal){
        Object.assign(proposal,{state,reason});
        DemoNav.writeSession("care-proposals",proposals);
      }
    }
    if (!reject) apply?.();
    finish("Đã lưu quyết định.");
    return "";
  });
}
function detailAction(id) {
  if (!visible(current)) return;
  const [action, key, index] = id.split(":");
  if (action === "edit" && office()) editProfile();
  if (action === "add-authorization" && office()) addAuthorization();
  if (action === "revoke-authorization" && office()) {
    const entry = current.authorizations[key];
    if (entry && !entry.revoked && sampleDay < entry.until) {
      decide("Thu hồi ủy quyền", entry, () => office() && !entry.revoked, "Thu hồi", () => {
        entry.revoked=entry.reason;
        entry.revokedAt=sampleDay+"T"+new Intl.DateTimeFormat("en-GB",{hour:"2-digit",minute:"2-digit",second:"2-digit",
          hourCycle:"h23",timeZone:"Asia/Ho_Chi_Minh"}).format(new Date());
        saveAuthorizations();
      });
    }
  }
  if (action === "care-add" && (office() || teacher())) addCare();
  if (action === "reject-update" || action === "approve-update") {
    const change = current.updates.find(({ state }) => state === "Chờ duyệt");
    if (change && principal()) {
      const reject = action === "reject-update";
      const child = current;
      decide(reject ? "Từ chối cập nhật" : "Duyệt cập nhật", change,
        () => principal() && visible(child) && change.state === "Chờ duyệt", reject ? "Từ chối" : "Đã duyệt",
        () => { child[change.key] = change.value; });
    }
  }
  if (action === "paper" && office()) {
    const paper = current.intakes.find(({ id }) => id === key)?.papers[index];
    if (paper?.state === "Thiếu giấy tờ") {
      decide("Xác nhận đã đối chiếu", paper, () => office() && paper.state === "Thiếu giấy tờ", "Đã đối chiếu");
    }
  }
  if (action === "submit-intake" && office()) {
    const entry = current.intakes.find(({ id }) => id === key);
    if (entry?.state === "Nháp") {
      decide("Gửi duyệt tiếp nhận", entry, () => office() && entry.state === "Nháp", "Chờ duyệt");
    }
  }
  if ((action === "approve-intake" || action === "reject-intake") && principal()) {
    const entry = current.intakes.find(({ id }) => id === key);
    if (entry?.state === "Chờ duyệt") {
      const reject = action === "reject-intake";
      decide(reject ? "Từ chối tiếp nhận" : "Duyệt tiếp nhận", entry,
        () => principal() && entry.state === "Chờ duyệt", reject ? "Từ chối" : "Đã duyệt");
    }
  }
  const note = current.notes[key];
  if (action === "care-record" && office() && note?.state === "Đã gửi") {
    decide("Ghi chờ xác nhận", note, () => office() && note.state === "Đã gửi", "Chờ xác nhận");
  }
  if ((action === "care-confirm" || action === "care-reject") && deputy() && note?.state === "Chờ xác nhận") {
    const reject = action === "care-reject";
    decide(reject ? "Từ chối lưu ý" : "Xác nhận lưu ý", note,
      () => deputy() && note.state === "Chờ xác nhận", reject ? "Từ chối" : "Đã xác nhận");
  }
}

$("compare").onclick = () => {
  if (!office()) return;
  form("Đối chiếu hồ sơ nghi trùng",
    field("Họ tên trẻ", "name", "Bảo An", "text", false) + field("Ngày sinh", "birth", "2022-03-12", "date", false) +
    field("Mã trẻ cũ", "oldId", "", "text", false) + field("Định danh mẫu", "identifier", "", "text", false) +
    '<div id="match" aria-live="polite"></div>', "Tìm hồ sơ", ({ name, birth, oldId, identifier }) => {
      if (!office()) return "Tài khoản không có quyền đối chiếu.";
      const code = oldId?.trim().toUpperCase();
      const identity = identifier?.trim().toUpperCase();
      if (!code && !identity && !(name?.trim() && birth)) return "Nhập mã trẻ, định danh hoặc cặp họ tên và ngày sinh.";
      const matches = children.filter((child) => code || identity
        ? (!code || child.id === code) && (!identity || child.identifier === identity)
        : normalize(child.name) === normalize(name) && child.birth === birth);
      if (!matches.length) {
        $("match").textContent = "Không tìm thấy hồ sơ mẫu khớp thông tin đã nhập.";
        return "";
      }
      $("match").innerHTML = matches.map((match) => card(match.name + " · " + match.id,
        match.ended && !enrolledNow(match) ? "Đã kết thúc theo học" : "Có hồ sơ",
        facts([["Người giám hộ", match.guardian], ["Đợt gần nhất", latest(match).id]]) +
        actions(button("match-" + match.id, "Xem đợt tiếp nhận")))).join("");
      for (const match of matches) {
        $("match").querySelector(`[data-action="match-${match.id}"]`).onclick = () => {
          $("modal").close();
          openChild(match, "intake", $("compare"), latest(match).id);
        };
      }
      return "";
    });
};

// Mã mới nối tiếp mã lớn nhất của dữ liệu mẫu chung (T16, TN07) để không trùng trẻ ở màn khác.
let childSequence = Math.max(...Object.keys(Scenario.named).map((id) => +id.slice(1)), ...children.map((c) => +c.id.slice(1) || 0));
let intakeSequence = Math.max(7, ...children.flatMap((c) => c.intakes.map((i) => +i.id.slice(2) || 0)));
$("intake-new").onclick = () => {
  if (!office()) return;
  form("Lập đợt tiếp nhận", field("Họ tên trẻ", "name") + field("Ngày sinh", "birth", "", "date") +
    field("Giám hộ chính", "guardian") + field("Ngày dự kiến học", "start", "2026-10-19", "date") +
    field("Mã trẻ cũ khi tái nhập","oldId","","text",false) + field("Định danh mẫu nếu có","identifier","","text",false) +
    '<label>Kết quả đối chiếu<select name="mode"><option value="new">Nhập mới</option><option value="return">Xác nhận tái nhập</option><option value="separate">Xác nhận là trẻ khác</option></select></label>' +
    field("Căn cứ xác minh khi tái nhập hoặc trùng thông tin","comparison","","text",false) +
    '<label>Kênh tiếp nhận<select name="channel"><option>Trực tiếp</option><option>Trực tuyến</option></select></label>',
    "Lưu nháp", (v) => {
      if (!office() || !v.name || !v.guardian || !v.birth || !v.start || v.birth > sampleDay || v.start < sampleDay) return "Kiểm tra thông tin và các mốc ngày.";
      const suspects=children.filter(child=>normalize(child.name)===normalize(v.name)&&child.birth===v.birth);
      const identifier=v.identifier?.trim().toUpperCase();
      const sameId=identifier&&children.find(child=>child.identifier===identifier);
      const mode=v.mode||"new";
      const match=mode==="return"?children.find(child=>child.id===v.oldId?.trim().toUpperCase()):null;
      if(mode==="return"&&(!match||enrolledNow(match)||!match.ended||v.start<match.ended||!v.comparison||
        (!suspects.includes(match)&&sameId!==match)|| (sameId&&sameId!==match)||
        ["Nháp","Chờ duyệt"].includes(latest(match).state)))
        return "Chỉ tái nhập hồ sơ đã kết thúc học, đúng mã và có căn cứ; không tạo đợt khi đang chờ xử lý.";
      if(mode!=="return"&&sameId)return "Định danh đã gắn với hồ sơ "+sameId.id+". Hãy đối chiếu lại.";
      if(mode==="separate"&&(!suspects.length||!v.comparison))return "Cần có hồ sơ nghi trùng và căn cứ xác nhận đây là trẻ khác.";
      if(mode==="new"&&suspects.length)return "Nghi trùng hồ sơ "+suspects.map(r=>r.id).join(", ")+". Chọn kết quả đối chiếu và ghi căn cứ.";
      const child = match || { id:"T" + String(++childSequence).padStart(2, "0"), name:v.name, birth:v.birth, guardian:v.guardian, group:"",
        enrolled:false, identifier, intakes:[], authorizations:[], notes:[], updates:[] };
      child.intakes.push({ id:"TN" + String(++intakeSequence).padStart(2, "0"), kind:match?"Tái nhập":"Nhập mới", date:sampleDay, start:v.start,
        channel:v.channel, comparison:v.comparison, state:"Nháp", papers:[{ name:"Bản sao khai sinh", state:"Thiếu giấy tờ", due:v.start }] });
      if (!match) children.push(child);
      selectView("intake");
      finish("Đã lưu đợt tiếp nhận nháp.");
    });
};

function selectView(next, focus = false) {
  view = next;
  const labels = teacher() ? { profile: "Danh sách lớp", care: views.care } : views;
  showTabs("main-tabs", "results-panel", labels, view);
  $("status-filter").value = "";
  refresh();
  if (focus) $(`main-tabs-${view}`).focus();
}
function setRole() {
  renderMenu();
  $("class-filter").innerHTML = options(teacher() ? [["A", "Lớp A"]] : [["", "Tất cả"], ["A", "Lớp A"], ["B", "Lớp B"], ["-", "Chưa xếp"], ["x", "Đã rời lớp"]]);
  $("class-filter").disabled = teacher();
  $("compare").hidden = !office();
  $("intake-new").hidden = !office();
  selectView(teacher() ? "profile" : view);
}

$("open-menu").onclick = () => $("menu").showModal();
$("role").onchange = setRole;
for (const id of ["query", "class-filter", "status-filter"]) $(id).oninput = renderList;
$("clear").onclick = () => {
  $("query").value = "";
  $("status-filter").value = "";
  $("class-filter").value = teacher() ? "A" : "";
  renderList();
  $("query").focus();
};
$("list").onclick = (event) => {
  const trigger = event.target.closest("[data-child]");
  if (!trigger) return;
  const section = view === "profile" ? "overview" : view;
  openChild(children.find(({ id }) => id === trigger.dataset.child), section, trigger, trigger.dataset.entry);
};
$("detail-panel").onclick = (event) => {
  const trigger = event.target.closest("[data-action]");
  if (trigger) detailAction(trigger.dataset.action);
};
for (const id of ["drawer", "modal", "menu"]) {
  $(id).addEventListener("click", (event) => {
    if (event.target.closest("[data-close]")) $(id).close();
  });
}
$("menu").addEventListener("click", (event) => {
  if (event.target.closest('[aria-current="page"]')) $("menu").close();
});
$("drawer").addEventListener("close", () => {
  if ($("drawer").open) return;
  const replacement = [...$("list").querySelectorAll("[data-child]")].find((item) =>
    item.dataset.child === opener?.dataset.child && item.dataset.entry === opener?.dataset.entry);
  (opener?.isConnected ? opener : replacement || $(`main-tabs-${view}`))?.focus();
  current = null;
  $("detail-panel").replaceChildren();
});
bindTabs("main-tabs", (next) => selectView(next, true));
bindTabs("detail-tabs", (next) => { detail = next; renderDrawer(true); });
const requestedRole = DemoNav.params.get("role");
$("role").value = requestedRole === "deputy" ? "deputy" :
  ({ vp:"office", bgh:"principal", gv:"teacher" })[DemoNav.scenarioRole(requestedRole)] || "office";
if(DemoNav.params.get("tab")==="care")view="care";
setRole();
DemoNav.tableAccess();
const requestedChild=children.find(child=>child.id===DemoNav.params.get("child"));
if (visible(requestedChild)) {
  selectView("care");
  openChild(requestedChild, "care", $("main-tabs-care"));
}

