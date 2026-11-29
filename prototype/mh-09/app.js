
"use strict";

const $ = (id) => document.getElementById(id);
const roles = { teacher: "Giáo viên lớp A", management: "Ban giám hiệu", delegate: "Người được giao duyệt" };
const names = { T01: "Bảo An", T02: "Minh Anh", T03: "Gia Hân", T04: "Khánh Linh", T05: "Tuệ Nhi", T06: "Hoàng Minh" };
const dates = {
  "2026-09-30": "Khóa kỳ", "2026-10-12": "Khóa ngày", "2026-10-13": "Khóa ngày",
  "2026-10-16": "Khóa ngày", "2026-10-19": "Mở",
};
const persisted=DemoNav.readSession("attendance",null);
const lockedDays = new Set(persisted?.lockedDays);
const lockedPeriods = new Set(persisted?.lockedPeriods??["A:2026-09","B:2026-09"]);
const lockState = (date, group) => lockedPeriods.has(group+":"+date.slice(0,7)) ? "Khóa kỳ" :
  lockedDays.has(date + group) ? "Khóa ngày" : dates[date];
const tones = {
  "Mở": "info", "Có mặt": "success", "Đã duyệt": "success", "Vắng có phép": "warning", "Đến muộn": "warning",
  "Cần đối chiếu hồi tố": "warning", "Vắng không phép": "danger", "Từ chối": "danger", "Chờ xác minh": "pending",
  "Chờ duyệt": "pending", "Khóa ngày": "locked", "Khóa kỳ": "locked",
};

const source = (id, kind, actual, recorded, evidence, proposal) => ({ id, kind, actual, recorded, evidence, proposal });
const records = persisted?.records ?? [
  row("2026-09-30", "T01", "Có mặt", "Có mặt"),
  row("2026-10-12", "T01", "Có mặt", "Có mặt",
    [source("GN-01", "Lượt đón hợp lệ", "07:40", "07:41", "Sổ trực sáng.")], "A", true),
  row("2026-10-12", "T02", "Vắng có phép", "Báo nghỉ"),
  row("2026-10-13", "T01", "Có mặt", "Chưa ghi nhận", [
    source("GN-03", "Lượt đón đã hủy", "08:31", "09:02", "Đối chiếu sổ trực."),
    source("GN-04", "Lượt đón hợp lệ", "08:29", "09:03", "Sổ trực xác nhận trẻ đến lúc 08:29."),
    source("GN-05", "Lượt trả", "16:20", "16:20", "Giờ trả chỉ dùng để đối chiếu."),
  ]),
  row("2026-10-13", "T02", "Vắng có phép", "Báo nghỉ",
    [source("BN-01", "Báo nghỉ", "", "12/10–13/10", "Phụ huynh báo nghỉ qua điện thoại.")]),
  row("2026-10-13", "T03", "Có mặt", "Có mặt", [
    source("GN-M01", "Lượt đón đã hủy", "07:40", "09:20", "Sổ trực xác nhận ghi nhầm trẻ.", { result: "Vắng không phép", automatic: true }),
  ], "A", true),
  row("2026-10-13", "T04", "Chờ xác minh", "Chưa ghi nhận", [
    source("BN-M01", "Báo nghỉ mới", "", "10:05", "Phụ huynh xác nhận trẻ nghỉ có phép.", { result: "Vắng có phép" }),
  ]),
  row("2026-10-13", "T05", "Có mặt", "Có mặt", [
    source("XL-M01", "Chuyển lớp hồi tố", "", "14:00", "Quyết định chuyển từ lớp A sang lớp B có hiệu lực trong ngày.",
      { group: "B" }),
  ]),
  row("2026-10-13", "T06", "Vắng không phép", "Chưa ghi nhận", [], "B"),
  row("2026-10-16", "T01", "Chờ xác minh", "Chưa ghi nhận", [
    source("GN-14", "Lượt đón hợp lệ", "09:00", "09:00", "Ghi nhận đúng mốc khóa.", { result: "Có mặt", late: true, automatic: true }),
    source("GN-M02", "Lượt trả", "16:30", "16:30", "Trẻ đã trả. Đề nghị từ lượt đón vẫn chờ duyệt."),
  ]),
  row("2026-10-19", "T01", "Có mặt", "Có mặt"),
  row("2026-10-19", "T02", "Chờ xác minh", "Chưa ghi nhận"),
];
function row(date, child, result, handoff, sources = [], group = "A", presentAtMorningCutoff = false) {
  const morning = Object.freeze({ co_mat_moc_sang:presentAtMorningCutoff, ban_giao:handoff });
  return { id: date + "-" + child, date, child, group, result, morning, sources, late: false, version: 1, history: [] };
}

let seq = persisted?.seq??0;
const requests = (persisted?.requests??[]).flatMap(({recordId,evidenceId,...entry})=>{
  const record=records.find(r=>r.id===recordId);
  const evidence=record?.sources.find(source=>source.id===evidenceId);
  return record&&evidence?[{...entry,record,evidence}]:[];
});
function makeRequest(record, evidence, reason, author) {
  const { group, result, late } = evidence.proposal;
  const request = {
    id: "DC-" + String(++seq).padStart(2, "0"), record, evidence, reason, author, status: "Chờ duyệt", version: record.version,
    before: { group: record.group, result: record.result, late: record.late },
    after: { group: group || record.group, result: result || record.result, late: result ? Boolean(late) : record.late },
  };
  requests.push(request);
  return request;
}
for (const record of persisted?[]:records) {
  for (const evidence of record.sources.filter(({ recorded, proposal }) => proposal?.automatic && recorded >= "09:00")) {
    makeRequest(record, evidence, evidence.evidence, "Hệ thống · MH-08");
  }
}
for(const record of records){
  const move=DemoNav.childPlacement(record.child,record.date);
  if(move?.type==="Chuyển lớp"&&move.target!==record.group&&!record.sources.some(x=>x.id===move.id))
    record.sources.push(source(move.id,"Chuyển lớp hồi tố","","",move.reason,{group:move.target}));
  const trips=DemoNav.readSession("handoff-trips",[]).filter(t=>t.child===record.child&&t.date===record.date);
  for(const trip of trips.filter(t=>Number(t.id.slice(3))>100||record.sources.some(x=>x.id===t.id))){
    const previous=record.sources.find(x=>x.id===trip.id);
    const kind=trip.type==="Trả"?"Lượt trả":trip.status==="Đã hủy"?"Lượt đón đã hủy":"Lượt đón hợp lệ";
    if(previous?.kind===kind)continue;
    const proposed=trip.type==="Đón"&&(kind==="Lượt đón đã hủy"&&record.result==="Có mặt"
      ? {result:"Vắng không phép"} : kind==="Lượt đón hợp lệ"&&record.result!=="Có mặt" ? {result:"Có mặt",late:trip.time>"08:30"} : undefined);
    if(previous)Object.assign(previous,{kind,proposal:proposed,evidence:trip.note||"Đối chiếu từ MH-08."});
    else record.sources.push(source(trip.id,kind,trip.time,trip.time,trip.note||"Đối chiếu từ MH-08.",proposed));
  }
  for(const absence of DemoNav.readSession("handoff-absences",[]).filter(a=>a.child===record.child&&a.from<=record.date&&record.date<a.until)){
    const previous=record.sources.find(x=>x.id===absence.id);
    const kind=absence.status==="Hợp lệ"?"Báo nghỉ":"Báo nghỉ đã hủy";
    if(previous?.kind===kind)continue;
    const proposal=kind==="Báo nghỉ"&&record.result==="Chờ xác minh"?{result:"Vắng có phép"}:undefined;
    const detail=source(absence.id,kind,"","",absence.note||absence.reason,proposal);
    if(previous)Object.assign(previous,detail);
    else record.sources.push(detail);
  }
}

let view = "day";
let current;
let currentRequest;
let opener;
let toastTimer;
const role = () => $("role").value;
const day = () => $("date").value;
const group = () => $("group").value;
const canSee = (group, date) => role() === "management" ||
  (role()==="delegate" ? DemoNav.hasGrant("Duyệt chuyên cần",group,date,"09:00")
    : group==="A"&&!DemoNav.staffUnavailable(DemoNav.demoStaff,date));
const canReview = (request) => role() !== "teacher" && canSee(request.before.group, request.record.date) &&
  canSee(request.after.group, request.record.date) && request.status === "Chờ duyệt";
const pendingFor = (record) => requests.find((request) => request.record === record && request.status === "Chờ duyệt");
const canPropose = (record) => role() === "teacher" && canSee(record.group, record.date) && lockState(record.date, record.group) !== "Mở" && !pendingFor(record);
const selectableEvidence = (record) => record.sources.filter(({ proposal }) => proposal && !proposal.automatic &&
  (proposal.group ? proposal.group !== record.group : proposal.result !== record.result));


const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
const dateText = (value) => value.split("-").reverse().join("/");
const badge = (text) => `<span class="badge ${tones[text] || "neutral"}">${esc(text)}</span>`;
const statusBadge = (state) => badge(state.result) + (state.late ? " " + badge("Đến muộn") : "");
const option = (value, label) => `<option value="${esc(value)}">${esc(label)}</option>`;
const meta = (text) => `<span class="meta">${esc(text)}</span>`;
const card = (title, body) => `<section class="record-card"><h3>${title}</h3>${body}</section>`;
const facts = (items) => `<dl class="facts">${items.map(([title, value]) => `<dt>${title}</dt><dd>${esc(value)}</dd>`).join("")}</dl>`;

function renderMenu() {
  DemoNav.paint("09", ({ teacher:"gv", management:"bgh", delegate:"cc" })[role()], "menu");
}

function visibleRows() {
  return records.filter((record) => record.group === group() && canSee(record.group, record.date));
}
function inSelectedPeriod(date){
  const period=$("period").value;
  return period==="w:2026-10-12"?date>="2026-10-12"&&date<"2026-10-19":date.startsWith(period);
}
const matchesPeriodFilter = child => (names[child]+" "+child).toLocaleLowerCase("vi")
  .includes(($("period-filter")?.value||"").trim().toLocaleLowerCase("vi"));
function periodRows() {
  const result = new Map();
  for (const record of visibleRows().filter(({date,child})=>inSelectedPeriod(date)&&matchesPeriodFilter(child))) {
    const total = result.get(record.child) || { child: record.child, days: 0, present: 0, open: 0, review: 0 };
    if(record.result==="Chờ xác minh") total.review++;
    if (lockState(record.date, record.group) === "Mở") total.open++;
    else {
      total.days++;
      if (record.result === "Có mặt") total.present++;
    }
    result.set(record.child, total);
  }
  return [...result.values()];
}
function periodControls(){
  const period=$("period").value;
  const days=Object.keys(dates).filter(inSelectedPeriod);
  const locked=days.length&&days.every(date=>lockState(date,group())==="Khóa kỳ");
  const hasScope=days.some(date=>canSee(group(),date));
  const canLock=role()==="teacher"&&!period.startsWith("w:")&&!locked&&days.length&&
    days.every(date=>canSee(group(),date)&&lockState(date,group())!=="Mở");
  const waiting=requests.filter(r=>r.status==="Chờ duyệt"&&inSelectedPeriod(r.record.date)&&
    canSee(group(),r.record.date)&&[r.before.group,r.after.group].includes(group())).length;
  return '<label>Tìm theo tên hoặc mã trẻ<input id="period-filter" type="search" value="'+esc(periodQuery)+'"></label>'+
    '<div class="hours"><strong>'+badge(locked?"Khóa kỳ":hasScope?"Chưa khóa kỳ":"Ngoài phạm vi")+'</strong>'+
    '<span>Tổng hợp từ ngày đã khóa trong lịch mẫu.'+(waiting?" · "+waiting+" đề nghị chờ duyệt":"")+'</span>'+
    (canLock?'<button id="lock-period" type="button">Khóa kỳ mẫu</button>':"")+
    (hasScope?'<button id="export-period" type="button">Xuất CSV</button>':"")+'</div>';
}
const previousView=window.history?.state?.attendanceView;
let periodQuery=previousView?.query||"";
function exportPeriod(){
  const rows=periodRows();
  if(!rows.length){toast("Không có dữ liệu theo bộ lọc để xuất.");return;}
  const table=[["Kỳ","Lớp","Mã trẻ","Họ tên","Có mặt","Ngày đã khóa","Chờ xác minh","Tỷ lệ"],
    ...rows.map(r=>[$("period").value,group(),r.child,names[r.child],r.present,r.days,r.review,
      r.days?(100*r.present/r.days).toFixed(1)+"%":"Không áp dụng"])];
  const url=URL.createObjectURL(new Blob(["\uFEFF"+table.map(row=>row.join(",")).join("\n")],{type:"text/csv;charset=utf-8"}));
  const link=document.createElement("a");
  link.href=url;link.download="chuyen-can-"+group()+"-"+$("period").value.replace(":","-")+".csv";
  document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function renderContext() {
  const inPeriod = view === "period";
  $("date-label").hidden = inPeriod;
  $("period-label").hidden = !inPeriod;
  const scoped = canSee(group(), day());
  $("lock-info").innerHTML = inPeriod ? periodControls() :
    `<strong>Trạng thái chuyên cần ${scoped ? badge(lockState(day(), group())) : badge("Ngoài phạm vi")}</strong>
      <span>Bàn giao sáng 08:30 · Mốc khóa ngày 09:00</span>
      ${scoped && role() === "teacher" && lockState(day(), group()) === "Mở" ?
        '<button type="button" id="lock-day">Khóa ngày mẫu</button>' : ""}`;
  if(inPeriod){
    $("period-filter").oninput=event=>{periodQuery=event.target.value;renderList();};
    if($("export-period"))$("export-period").onclick=exportPeriod;
    if($("lock-period"))$("lock-period").onclick=()=>{
      const period=$("period").value, days=Object.keys(dates).filter(inSelectedPeriod);
      if(role()!=="teacher"||period.startsWith("w:")||!days.length||
        !days.every(date=>canSee(group(),date)&&lockState(date,group())!=="Mở"))return;
      lockedPeriods.add(group()+":"+period);render();$("period").focus();
      toast("Đã khóa kỳ theo lịch và mốc khóa ngày mẫu.");
    };
  }
  if ($("lock-day")) $("lock-day").onclick = () => {
    if (role() !== "teacher" || !canSee(group(), day()) || lockState(day(), group()) !== "Mở") return;
    lockedDays.add(day() + group());
    render();
    $("date").focus();
    toast("Đã khóa chuyên cần. Dòng Chờ xác minh được giữ trong kết quả khóa.");
  };
  $("metrics").hidden = inPeriod || !scoped;
  if (inPeriod || !scoped) return;
  const rows = visibleRows().filter(({ date }) => date === day());
  $("metrics").innerHTML = [
    ["Sĩ số ghi nhận", rows.length], ["Có mặt", rows.filter(({ result }) => result === "Có mặt").length],
    ["Vắng", rows.filter(({ result }) => result.startsWith("Vắng")).length],
    ["Chờ xác minh", rows.filter(({ result }) => result === "Chờ xác minh").length],
  ].map(([label, value], i) => `<div class="metric ${i === 1 ? "active" : ""}"><span>${label}</span><strong>${value}</strong></div>`).join("");
}

function nameCell(child) {
  return `<td class="child"><b>${names[child]}</b><small>${child}</small></td>`;
}
function detailCell(record, label, request) {
  return `<td class="action"><button type="button" data-record="${record.id}" data-request="${request?.id || ""}"
    aria-label="${label} ${names[record.child]}">${label}</button></td>`;
}
function renderList() {
  let headings;
  let rows;
  if (view === "period") {
    headings = ["Họ và tên", "Có mặt / Ngày đã khóa", "Ngày đang mở", "Chờ xác minh", "Tỷ lệ"];
    rows = periodRows().map(({ child, days, present, review, open }) => `<tr>${nameCell(child)}<td>${present} / ${days}</td>
      <td>${open}</td><td>${review}</td><td>${days ? new Intl.NumberFormat("vi-VN", { style: "percent", maximumFractionDigits: 1 }).format(present / days) :
        badge("Không áp dụng")}</td></tr>`);
  } else if (view === "requests") {
    headings = ["Họ và tên", "Trạng thái", "Đề xuất", "Thao tác"];
    rows = [...requests].reverse().filter(({ record, before, after }) => record.date === day() &&
      [before.group, after.group].includes(group()) && canSee(group(), record.date)).map((request) =>
      {
        const detail=request.after.group !== request.before.group ? "Ghi đúng lớp · Lớp " + request.after.group : "Đổi kết quả · " + request.after.result;
        return `<tr>${nameCell(request.record.child)}<td>${badge(request.status)}${meta(request.id)}<small class="compact-only">${esc(detail)}</small></td>
          <td class="optional-col">${esc(detail)}</td>${detailCell(request.record, "Xem đề nghị", request)}</tr>`;
      });
  } else {
    headings = ["Họ và tên", "Kết quả hiện hành", "Bàn giao sáng", "Căn cứ gần nhất", "Thao tác"];
    rows = visibleRows().filter(({ date }) => date === day()).map((record) => {
      const pending = pendingFor(record);
      const last = record.sources.at(-1);
      const transfer = selectableEvidence(record).some(({ proposal }) => proposal.group);
      const basis=last ? esc(last.kind + " · " + last.id) : "Chưa ghi";
      return `<tr>${nameCell(record.child)}<td>${statusBadge(record)}${pending ? meta("Điều chỉnh · Chờ duyệt") : ""}
        ${transfer ? meta("Cần đối chiếu hồi tố") : ""}<small class="compact-only">Bàn giao: ${record.morning.ban_giao}<br>${basis}</small></td>
        <td class="optional-col">${record.morning.ban_giao}</td><td class="optional-col">${basis}</td>
        ${detailCell(record, "Chi tiết")}</tr>`;
    });
  }
  const empty = view !== "period" && !canSee(group(), day()) ? "Quyền được giao không áp dụng cho lớp hoặc ngày này." :
    view === "requests" ? "Chưa có đề nghị điều chỉnh trong ngữ cảnh này." : "Chưa có dữ liệu chuyên cần.";
  $("list").innerHTML = `<thead><tr>${headings.map((label, i) => `<th scope="col"
    class="${view !== "period" && i > 1 && i < headings.length - 1 ? "optional-col" : label === "Thao tác" ? "action" : ""}">${label}</th>`).join("")}</tr></thead>
    <tbody>${rows.join("") || `<tr><td class="empty" colspan="${headings.length}">${empty}</td></tr>`}</tbody>`;
  $("count").textContent = `${rows.length} kết quả`;
  window.history?.replaceState({...window.history.state,attendanceView:{
    role:role(),date:day(),group:group(),period:$("period").value,view,query:periodQuery,
  }},"");
}

function render() {
  DemoNav.writeSession("attendance",{seq,records,lockedDays:[...lockedDays],lockedPeriods:[...lockedPeriods],
    requests:requests.map(({record,evidence,...entry})=>({...entry,recordId:record.id,evidenceId:evidence.id}))});
  renderMenu();
  renderContext();
  renderList();
}


function approvalIssue(request) {
  const { record, version, before, after, evidence } = request;
  if (version !== record.version) return "Phiên kết quả gốc đã đổi. Đối chiếu lại trước khi duyệt.";
  if (!record.sources.includes(evidence)) return "Căn cứ đã thay đổi.";
  if (before.group !== after.group) return evidence.kind === "Chuyển lớp hồi tố" ? "" : "Thiếu quyết định chuyển lớp.";
  if (after.result === "Có mặt" && evidence.kind !== "Lượt đón hợp lệ") return "Lượt đón phải còn hợp lệ.";
  if (before.result === "Có mặt" && after.result !== "Có mặt" && evidence.kind !== "Lượt đón đã hủy") return "Lượt đón phải được hủy hợp lệ.";
  return "";
}

function decide(request, approve, reason) {
  if (!canReview(request)) return "Tài khoản ngoài phạm vi hoặc đề nghị đã được xử lý.";
  if (approve) {
    const issue = approvalIssue(request);
    if (issue) return issue;
    const { record, before, after } = request;
    if (before.group !== after.group) record.history.push({ ...before, status: "Đã thay thế" });
    Object.assign(record, after);
    record.version++;
  } else if (!reason.trim()) return "Nhập lý do từ chối.";
  Object.assign(request, { status: approve ? "Đã duyệt" : "Từ chối", decision: reason.trim(), reviewer: roles[role()] });
  return "";
}

function requestCard(request) {
  const { before, after } = request;
  const type = before.group !== after.group ? "Ghi đúng lớp" : "Đổi kết quả";
  const snapshot = (title, state) => `<div><small>${title}</small><strong>Lớp ${state.group}</strong><div>${statusBadge(state)}</div></div>`;
  return card(request.id + " · " + type, `<p>Đề nghị ${badge(request.status)}</p>
    <div class="compare-grid">${snapshot("Kết quả gốc", before)}${snapshot("Kết quả đề nghị", after)}</div>
    ${facts([["Ngày hiệu lực", dateText(request.record.date)], ["Căn cứ", request.evidence.id + " · " + request.evidence.kind],
      ["Người đề nghị", request.author], ["Ghi nhận căn cứ", request.evidence.recorded], ["Lý do", request.reason], ...(request.reviewer ? [["Người quyết định", request.reviewer]] : []),
      ...(request.decision ? [["Ý kiến quyết định", request.decision]] : [])])}`);
}

function sourceCard(record) {
  const items = record.sources.map((entry) => `<li><strong>${esc(entry.id + " · " + entry.kind)}</strong>
    ${meta([entry.actual && "Giờ thực tế " + entry.actual, "Ghi nhận " + entry.recorded].filter(Boolean).join(" · "))}
    ${esc(entry.evidence)}</li>`).join("");
  const hasPickupRecord = record.sources.some(({ id }) => id.startsWith("GN-") || id.startsWith("BN-"));
  const href = DemoNav.url("08", role() === "management" ? "bgh" : "gv",
    { date:record.date, group:record.group, child:record.child, tab:"lookup" });
  const link = role() !== "delegate" && hasPickupRecord ?
    '<p class="day-note"><a href="' + DemoNav.enc(href) + '">Mở MH-08 · Đón trả &amp; báo nghỉ</a></p>' : "";
  return card("Căn cứ đối chiếu", items ? `<ul class="source-list">${items}</ul>${link}` : "<p>Chưa có căn cứ bổ sung.</p>");
}

const closeButton = '<button type="button" data-close>Đóng</button>';
const reasonField = '<label>Lý do<textarea name="reason" maxlength="300" rows="2"></textarea></label><p class="error" role="alert" hidden tabindex="-1"></p>';
function renderDrawer(focus = false) {
  const record = current;
  const request = currentRequest || pendingFor(record);
  const candidates = selectableEvidence(record);
  const mayPropose = canPropose(record) && candidates.length;
  const mayVerify = role() === "teacher" && canSee(record.group, record.date) &&
    lockState(record.date, record.group) === "Mở" && record.result === "Chờ xác minh";
  const mayReview = request && canReview(request);
  const issue = mayReview ? approvalIssue(request) : "";
  $("drawer-context").textContent = `${record.child} · Lớp ${record.group} · ${dateText(record.date)}`;
  $("drawer-title").textContent = names[record.child];
  const history = record.history.map(({ group, result, status }) => `<p>Lớp ${group} · ${result} ${badge(status)}</p>`).join("");
  const prior = requests.filter((entry) => entry !== request && entry.record === record && entry.status !== "Chờ duyệt")
    .reverse().map(requestCard).join("");
  $("drawer-body").innerHTML = card("Chuyên cần", `<p>Kết quả hiện hành ${statusBadge(record)}</p>
    ${facts([["Có mặt tại mốc chốt sáng", record.morning.co_mat_moc_sang?"Có":"Không"],
      ["Bàn giao sáng 08:30", record.morning.ban_giao], ["Trạng thái ngày", lockState(record.date, record.group)], ["Phiên kết quả", record.version]])}`) +
    (record.morning.co_mat_moc_sang && record.result!=="Có mặt" ?
      '<p class="notice info">Căn cứ sáng được giữ riêng trong demo. SQLite còn cần tách cờ mốc sáng khỏi CHECK của kết quả hiện hành.</p>' : "") +
    sourceCard(record) + (request ? requestCard(request) : "") +
    (issue ? `<p class="notice">${esc(issue)}</p>` : "") +
    (request?.status === "Chờ duyệt" && !mayReview ? '<p class="notice info">Đang chờ người có quyền duyệt. Kết quả hiện hành và bản bàn giao sáng được giữ nguyên.</p>' : "") +
    (history || prior ? `<details><summary>Lịch sử điều chỉnh</summary>${history}${prior}</details>` : "") +
    (mayVerify ? `<form id="adjustment"><label>Kết quả xác minh<select name="result" required>
      ${option("","Chọn kết quả")}${option("Vắng có phép","Vắng có phép")}${option("Vắng không phép","Vắng không phép")}
      </select></label>${reasonField}</form>` : mayPropose ? `<form id="adjustment"><label>Căn cứ đề nghị<select name="evidence" required>
      ${option("", "Chọn căn cứ")}${candidates.map((entry) => option(entry.id,
        entry.id + " · " + (entry.proposal.group ? "Ghi đúng lớp " + entry.proposal.group : "Đổi sang " + entry.proposal.result))).join("")}
      </select></label>${reasonField}</form>` :
      mayReview ? `<form id="adjustment">${reasonField}<p class="muted">Bắt buộc nhập lý do nếu từ chối.</p></form>` : "");
  $("drawer-actions").innerHTML = closeButton + (mayVerify ? '<button class="primary" type="submit" form="adjustment">Lưu xác minh</button>' : mayPropose ?
    '<button class="primary" type="submit" form="adjustment">Gửi đề nghị</button>' :
    mayReview ? '<button type="submit" form="adjustment" value="reject">Từ chối</button>' +
      (issue ? "" : '<button type="submit" class="primary" form="adjustment" value="approve">Duyệt điều chỉnh</button>') : "");
  if ($("adjustment")) $("adjustment").onsubmit = (event) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const reason = data.get("reason").trim();
    let error;
    if (mayVerify) {
      const outcome = data.get("result");
      if (role() !== "teacher" || lockState(record.date, record.group) !== "Mở" || !reason ||
        !["Vắng có phép","Vắng không phép"].includes(outcome)) error = "Chọn kết quả và nhập căn cứ xác minh.";
      else {
        record.result = outcome;
        record.version++;
        record.sources.push(source("XM-" + record.child, "Xác minh vắng", "", "Trước mốc khóa", reason));
      }
    } else if (mayPropose) {
      const chosen = candidates.find(({ id }) => id === data.get("evidence"));
      if (!canPropose(record) || !chosen || !reason) error = "Chọn căn cứ và nhập lý do trước khi gửi.";
      else currentRequest = makeRequest(record, chosen, reason, roles[role()]);
    } else {
      error = decide(request, event.submitter?.value === "approve", reason);
      if (!error) currentRequest = request;
    }
    if (error) {
      const feedback = event.currentTarget.querySelector(".error");
      feedback.hidden = false;
      feedback.textContent = error;
      feedback.focus();
    } else {
      render();
      renderDrawer(true);
      toast(mayVerify ? "Đã cập nhật xác minh." : mayPropose ? "Đã gửi đề nghị." : "Đã lưu quyết định.");
    }
  };
  if (focus) $("drawer").querySelector("[data-close]").focus();
}

function toast(text) {
  clearTimeout(toastTimer);
  $("toast").textContent = text;
  $("toast").hidden = false;
  toastTimer = setTimeout(() => { $("toast").hidden = true; }, 3000);
}
function setView(next, focus = false) {
  view = next;
  for (const button of $("tabs").querySelectorAll("[data-tab]")) {
    const active = button.dataset.tab === view;
    button.setAttribute("aria-selected", active);
    button.tabIndex = active ? 0 : -1;
  }
  $("results").setAttribute("aria-labelledby", "tab-" + view);
  $("list-title").textContent = { day: "Chuyên cần theo trẻ", period: "Tổng hợp chuyên cần kỳ", requests: "Đề nghị điều chỉnh" }[view];
  render();
  if (focus) $("tab-" + view).focus();
}

$("list").onclick = (event) => {
  const trigger = event.target.closest("[data-record]");
  if (!trigger) return;
  current = records.find(({ id }) => id === trigger.dataset.record);
  currentRequest = requests.find(({ id }) => id === trigger.dataset.request);
  opener = trigger;
  renderDrawer();
  $("drawer").showModal();
};
$("drawer").addEventListener("close", () => {
  const replacement = [...$("list").querySelectorAll("[data-record]")].find((node) =>
    node.dataset.record === opener?.dataset.record && node.dataset.request === opener?.dataset.request);
  (opener?.isConnected ? opener : replacement || $("tab-" + view)).focus();
  current = null;
  currentRequest = null;
});
for (const id of ["drawer", "menu"]) $(id).onclick = (event) => {
  if (event.target.closest("[data-close], [aria-current='page']")) $(id).close();
};
$("menu-button").onclick = () => $("menu").showModal();
$("tabs").onclick = (event) => {
  const selected = event.target.closest("[data-tab]");
  if (selected) setView(selected.dataset.tab, true);
};
$("tabs").onkeydown = (event) => {
  const keys = ["day", "period", "requests"];
  const index = keys.indexOf(view);
  const next = { ArrowLeft: (index + 2) % 3, ArrowRight: (index + 1) % 3, Home: 0, End: 2 };
  if (!Object.hasOwn(next, event.key)) return;
  event.preventDefault();
  setView(keys[next[event.key]], true);
};
$("role").onchange = () => {
  $("group").disabled = role() === "teacher";
  if ($("group").disabled) $("group").value = "A";
  render();
};
for (const id of ["group", "date", "period"]) $(id).onchange = render;
$("date").innerHTML = Object.keys(dates).map((value) => option(value, dateText(value))).join("");
$("date").value = "2026-10-13";
$("period").innerHTML = option("2026-09", "09/2026") + option("2026-10", "10/2026") +
  option("w:2026-10-12", "Tuần 12–18/10/2026");
$("period").value = "2026-10";
$("role").value = previousView?.role||({ gv:"teacher", bgh:"management", cc:"delegate" })[DemoNav.params.get("role")] || "teacher";
$("group").value = role() !== "teacher" && (previousView?.group||DemoNav.params.get("group")) === "B" ? "B" : "A";
$("group").disabled = role() === "teacher";
const incomingDate = previousView?.date||DemoNav.params.get("date");
if (Object.hasOwn(dates, incomingDate)) $("date").value = incomingDate;
const incomingPeriod = previousView?.period||DemoNav.params.get("period");
if (["2026-09","2026-10","w:2026-10-12"].includes(incomingPeriod)) $("period").value = incomingPeriod;
setView(previousView?.view||(DemoNav.params.get("tab") === "period" ? "period" : "day"));
DemoNav.tableAccess();
const requestedChild=DemoNav.params.get("child");
const requestedTrigger=Array.from($("list").querySelectorAll("[data-record]")).find(button=>button.dataset.record===day()+"-"+requestedChild);
if(requestedTrigger)requestedTrigger.click();

