"use strict";

const $ = (id) => document.getElementById(id);
const tabs = ["Đón", "Trả", "Nhận trẻ hộ", "Báo nghỉ", "Tra cứu"];
const S = Scenario;
// Mã lớp nội bộ LA1/LA2 giữ như bản gốc; nhãn theo lớp A/B 4–5 tuổi của dữ liệu chung.
const classes = { LA1: S.classes.A.label + " · " + S.classes.A.age, LA2: S.classes.B.label + " · " + S.classes.B.age };
const classCode = (g) => g === "A" ? "LA1" : g === "B" ? "LA2" : "";
// Giáo viên chủ nhiệm lớp A nghỉ 16/10 (DN01, MH-07); GV05 dạy thay theo PDT01.
const roles = {
  gv: { name: "Giáo viên chủ nhiệm lớp A", menu: "gv", scope: "LA1", except: "2026-10-16", write: true, leave: true, verify: true },
  thay: { name: "Giáo viên dạy thay · " + S.staff.GV05.name, menu: "gv", scope: "LA1", from: "2026-10-16", until: "2026-10-16", write: true, leave: true, verify: true },
  truc: { name: "Nhân sự trực · đối chiếu CCCD", menu: "nv", scope: "LA1", from: "2026-10-12", until: "2026-10-16", write: true, verify: true, cccd: true },
  vp: { name: "Văn phòng · tra cứu và báo nghỉ", menu: "vp", leave: true },
  bgh: { name: "Ban giám hiệu", menu: "bgh", pickup: true, cancel: true },
  nh: { name: "Được giao duyệt nhận trẻ hộ", menu: "nv", scope: "LA1", from: "2026-10-12", until: "2026-10-13", pickup: true },
  hy: { name: "Được giao duyệt hủy lượt trả", menu: "nv", scope: "LA1", from: "2026-10-12", until: "2026-10-16", cancel: true },
};
const [today, now] = S.clock("08");
const children = Object.entries(S.children).map(([id, child]) => ({ id, name: child.name, guardian: child.guardian, relation: child.relation }));
// Lớp của trẻ theo ngày từ dữ liệu chung; biến động duyệt ở MH-05 (child-moves) ghi đè.
const groupOn = (id, date) => classCode(S.groupOn(id, date));

function seedTrip(id, child, type, time, extra = {}) {
  const date = extra.date || today;
  return { id, child, date, type, time, group: groupOn(child, date), status: "Hợp lệ", actor: "gv", history: [], ...extra };
}

// Lượt có câu chuyện riêng, khớp MH-09 (chuyên cần) và MH-04 (ủy quyền UQ01 đến hết 12/10).
const storyTrips = [
  seedTrip("GN-01", "T01", "Đón", "07:40", { date: "2026-10-12" }),
  seedTrip("GN-02", "T01", "Trả", "16:10", { date: "2026-10-12", recipient: "Vân", basis: "Ủy quyền cố định · UQ01" }),
  seedTrip("GN-03", "T01", "Đón", "08:31", { date: "2026-10-13", status: "Đã hủy", note: "Ghi sai giờ, hủy lúc 09:02 theo sổ trực" }),
  seedTrip("GN-04", "T01", "Đón", "08:29", { date: "2026-10-13", note: "Ghi lúc 09:03 theo sổ trực có chữ ký" }),
  seedTrip("GN-05", "T01", "Trả", "16:20", { date: "2026-10-13", request: "NH-01", recipient: "Hải", basis: "Nhận trẻ hộ đã duyệt · NH-01" }),
  seedTrip("GN-06", "T13", "Đón", "07:48", { date: "2026-10-13", status: "Đã hủy", note: "Ghi nhầm trẻ, hủy lúc 09:20 theo sổ trực" }),
  seedTrip("GN-08", "T05", "Đón", "09:04", { date: "2026-10-13" }),
  seedTrip("GN-20", "T05", "Trả", "16:35", { date: "2026-10-13", recipient: "Thảo", basis: "Giám hộ · Mẹ" }),
  seedTrip("GN-09", "T06", "Đón", "08:05", { date: "2026-10-13" }),
  seedTrip("GN-10", "T06", "Trả", "16:18", { date: "2026-10-13", recipient: "Hòa", basis: "Giám hộ · Bố" }),
  seedTrip("GN-11", "T07", "Đón", "07:46", { date: "2026-10-13" }),
  seedTrip("GN-18", "T07", "Trả", "16:25", { date: "2026-10-13", recipient: "Mai", basis: "Giám hộ · Mẹ" }),
  seedTrip("GN-12", "T08", "Đón", "08:02", { date: "2026-10-13" }),
  seedTrip("GN-15", "T08", "Trả", "17:36", { date: "2026-10-13", recipient: "Dũng", basis: "Giám hộ · Bố" }),
  seedTrip("GN-13", "T10", "Đón", "07:52", { date: "2026-10-13", actor: "truc" }),
  seedTrip("GN-19", "T10", "Trả", "16:30", { date: "2026-10-13", recipient: "Châu", basis: "Giám hộ · Mẹ", actor: "truc" }),
  seedTrip("GN-14", "T01", "Đón", "09:00", { date: "2026-10-16", actor: "thay" }),
  seedTrip("GN-17", "T08", "Trả", "16:15", { date: "2026-10-16", actor: "thay", recipient: "Dũng", basis: "Giám hộ · Bố", status: "Chờ duyệt hủy",
    pending: { by: "thay", reason: "Ghi trước khi giao thực tế", time: "16/10/2026 16:20" } }),
];
// Các trẻ còn lại có lượt đón/trả thường ngày để sĩ số và chuyên cần khớp MH-05, MH-09.
function routineTrips() {
  const list = [];
  for (const date of ["2026-10-12", "2026-10-13", "2026-10-16"]) {
    for (const { id } of children) {
      const g = S.groupOn(id, date);
      if (!g || S.onLongLeave(id, date) || S.absenceOn(id, date) || (id === "T13" && date === "2026-10-13")) continue;
      const story = storyTrips.filter((trip) => trip.child === id && trip.date === date);
      const actor = g === "B" ? "truc" : date === "2026-10-16" ? "thay" : "gv";
      const key = date.slice(8) + "-" + id;
      if (!story.some((trip) => trip.type === "Đón")) list.push(seedTrip("GN-" + key, id, "Đón", id.startsWith("M") ? "07:30" : "08:10", { date, actor }));
      const returned = date < today || (id.startsWith("M") && +id.slice(1) <= 10);
      if (returned && !story.some((trip) => trip.type === "Trả")) {
        const child = S.children[id];
        list.push(seedTrip("GN-" + key + "-T", id, "Trả", "16:30", { date, actor, recipient: child.guardian, basis: "Giám hộ · " + child.relation }));
      }
    }
  }
  return list;
}
const trips = DemoNav.readSession("handoff-trips-v2", [...storyTrips, ...routineTrips()]);
const requests = DemoNav.readSession("handoff-requests-v2",[
  { id: "NH-01", arrival: "GN-04", name: "Hải", relation: "Cậu", tail: "0003", status: "Đã duyệt", channel: "Điện thoại", time: "16:05", note: "Mẹ xác nhận cậu Hải đến nhận.", verifier: "gv", decision: { by: "bgh", at: "2026-10-13T16:18", reason: "Đủ căn cứ cho lượt này." } },
  { id: "NH-02", arrival: "GN-16-T07", name: "Nguyễn Thu Hà", relation: "Dì", tail: "0142", status: "Chờ duyệt", channel: "Điện thoại", time: "16:20", note: "Đã gọi lại số đăng ký. Mẹ xác nhận dì Hà đến nhận.", verifier: "truc" },
  { id: "NH-03", arrival: "GN-16-T13", name: "Phạm Minh Đức", relation: "Chú", tail: "0286", status: "Chờ xác minh" },
]);
const absences = DemoNav.readSession("handoff-absences-v2", S.absences.map((entry) => ({ ...entry, actor: "gv", status: "Hợp lệ" })));
// Trạng thái đề nghị điều chỉnh chuyên cần (MH-09) của các lượt ghi/hủy từ mốc khóa.
const adjustments = new Map(DemoNav.readSession("handoff-adjustments-v2",
  [["GN-03", "Đã duyệt"], ["GN-04", "Đã duyệt"], ["GN-06", "Chờ duyệt"], ["GN-08", "Chờ duyệt"], ["GN-14", "Chờ duyệt"]]));
let sequence = DemoNav.readSession("handoff-sequence",100);
for(const move of DemoNav.readSession("child-moves-v2",[])){
  const {id,name}=move.subject;
  if(move.status==="Đã duyệt"&&!children.some(c=>c.id===id))children.push({id,name,group:null,guardian:"Giám hộ",relation:"Giám hộ"});
}
let roleId = "gv";
let tab = "Trả";
let page = 0;
let sort = 0;
let selected = new Set();
let feedback = "";
let reveal = false;
let drawerData = null;
let toastTimer;
const pageSize = 25;
const previousView=window.history?.state?.handoff;

const statusTone = {
  "Chưa đón": "neutral", "Đã hủy": "neutral", "Nghỉ dài ngày": "neutral", "Hết hiệu lực": "neutral",
  "Đã đón": "success", "Đã trả": "success", "Đã duyệt": "success", "Hợp lệ": "success", "Đã ghi": "success",
  "Chờ xác minh": "pending", "Chờ duyệt": "pending", "Chờ duyệt hủy": "pending",
  "Báo nghỉ": "warning", "Đến muộn": "warning", "Trả muộn": "warning", "Từ chối": "danger", "Chưa ghi": "danger",
};
const escape = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
const badge = (label) => `<span class="badge ${statusTone[label] || "neutral"}">${escape(label)}</span>`;
const meta = (value) => value ? `<span class="meta">${escape(value)}</span>` : "";
const options = (entries, selectedId) => entries.map(([id, title]) =>
  `<option value="${escape(id)}"${id === selectedId ? " selected" : ""}>${escape(title)}</option>`).join("");
const dateText = (date) => date ? date.split("-").reverse().join("/") : "Chưa chọn";
const childOf = (id) => children.find((child) => child.id === id);
const group = () => $("class").value;
const day = () => DemoNav.toISO($("date").value);
const role = () => roles[roleId];
const nextId = (prefix) => `${prefix}-${++sequence}`;
// Thời điểm ghi theo đồng hồ mẫu của màn, không lấy giờ máy.
const stamp = () => DemoNav.fromISO(today) + " " + now;
const actorName = (id) => roles[id]?.name || "Chưa ghi";
const activeTrips = (id, type) => trips.filter((trip) => trip.child === id && trip.date === day() && trip.type === type && trip.status !== "Đã hủy");
const arrival = (id) => activeTrips(id, "Đón")[0];
const departure = (id) => activeTrips(id, "Trả")[0];
const requestFor = (id) => requests.filter((request) => request.arrival === arrival(id)?.id).at(-1);
const grantFor={truc:"Trực NV08",nh:"Duyệt nhận trẻ hộ",hy:"Duyệt hủy lượt trả"};
const groupCode=()=>group()==="LA2"?"B":"A";
const accessTime = DemoNav.params.get("time") || now;
const inScope = () => Boolean(day() && (grantFor[roleId]
  ? DemoNav.hasGrant(grantFor[roleId],groupCode(),day(),accessTime)
  : day()!==role().except&&(!role().scope||role().scope===group())&&
    (!role().from||(day()>=role().from&&day()<=role().until))&&
    (roleId!=="gv"||!DemoNav.staffUnavailable(DemoNav.demoStaff,day()))));
const can = (key,time) => {
  // Ngày chưa tới chỉ ghi được báo nghỉ trước; mọi thao tác khác cần ngày đã hoặc đang diễn ra.
  if(key!=="leave"&&day()>today)return false;
  if(grantFor[roleId])return inScope()&&Boolean(role()[key])&&DemoNav.hasGrant(grantFor[roleId],groupCode(),day(),time)&&
    (key!=="cccd"||DemoNav.hasGrant("Đối chiếu CCCD",groupCode(),day(),time));
  return inScope()&&Boolean(role()[key]);
};
const canCompareCccd = (request, child) => can("cccd") && childrenVisible(child.id) &&
  trips.some(trip=>trip.id===request.arrival&&inHistory(trip,child));
const maskedCccd = (request, child) => canCompareCccd(request, child) ? "•••• •••• "+request.tail : "Đã ẩn";
const inHistory=(trip,child)=>trip.child===child.id&&trip.date===day()&&(trip.group||groupOn(child.id,trip.date))===group();
const visibleChildren = () => inScope() ? children.filter((child) => {
  const move=DemoNav.childPlacement(child.id,day());
  if(tab==="Tra cứu"&&trips.some(t=>inHistory(t,child)))return true;
  return move ? move.target===groupCode()&&!["Thôi học","Bảo lưu"].includes(move.after) : groupOn(child.id, day()) === group();
}) : [];
const childStatus = (id) => departure(id) ? "Đã trả" : arrival(id) ? "Đã đón" : "Chưa đón";
const longLeave = (id) => (DemoNav.childPlacement(id,day())?.after==="Nghỉ dài ngày") || S.onLongLeave(id, day());
const inPeriod = (entry) => day() >= entry.from && day() < entry.until;
const noticeFor = (id) => absences.find((entry) => entry.child === id && inPeriod(entry) && entry.status === "Hợp lệ");
const requestUsed = (request) => trips.some((trip) => trip.request === request.id);
const childrenVisible = (id) => visibleChildren().some((child) => child.id === id);
const eligibleToDecide = (trip) => can("cancel") && trip.status === "Chờ duyệt hủy" && trip.pending.by !== roleId;
const cancellationHistory = (entry) => entry.by === roleId || can("cancel");
const icon = (path) => `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
const lock = icon("M7 11V8a5 5 0 0 1 10 0v3 M5 11h14v9H5z M12 15v2");

function nextDay(value, delta = 1) {
  const date = new Date(`${value}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + delta);
  return date.toISOString().slice(0, 10);
}

function renderMenu() {
  const context = {date:day(), time:accessTime};
  for (const option of $("role").options) {
    option.disabled = Boolean(grantFor[option.value]) && !DemoNav.canOpenLocal("08", option.value, context);
  }
  DemoNav.paint("08", DemoNav.localRole(roleId === "thay" ? "gv" : roleId), "menu-dialog", "", context);
}

function renderContext() {
  const ids = visibleChildren().map((child) => child.id);
  const counts = ids.reduce((result, id) => {
    if (arrival(id) && !departure(id)) result.present++;
    if (departure(id)) result.returned++;
    if (noticeFor(id) || longLeave(id)) result.absent++;
    return result;
  }, { present: 0, returned: 0, absent: 0 });
  $("privacy").innerHTML = `${lock}<span>${can("cccd")
    ? "CCCD mặc định được che. Bạn có thể mở số mẫu trong mục Đối chiếu CCCD."
    : "CCCD được che. Vai trò hiện tại không có quyền mở số đầy đủ."}</span>`;
  $("metrics").innerHTML = [
    ["Sĩ số lớp", ids.length], ["Đang ở trường", counts.present], ["Đã trả", counts.returned], ["Báo nghỉ / nghỉ dài ngày", counts.absent],
  ].map(([label, value], i) => `<div class="metric ${i === 1 ? "active" : ""}"><span>${label}</span><strong>${inScope() ? value : "—"}</strong></div>`).join("");
  let alert = "";
  if (!day()) alert = "Nhập ngày theo dạng dd/mm/yyyy.";
  else if (!inScope()) alert = "Ngày hoặc lớp đang xem nằm ngoài phạm vi phân công/cấp quyền mẫu.";
  else if (day() > today) alert = "Ngày chưa diễn ra. Chỉ ghi được báo nghỉ trước cho ngày này.";
  else if (tab === "Trả" && counts.present) alert = `Còn ${counts.present} trẻ chưa trả. Cuối khung 17:30, liên hệ giám hộ và báo BGH nếu trẻ vẫn ở trường.`;
  $("alerts").innerHTML = alert ? `<p class="notice ${inScope() ? "" : "info"}">${alert}</p>` : "";
}

function rowData() {
  return visibleChildren().flatMap((child) => {
    const { id } = child;
    const state = childStatus(id);
    const flag = longLeave(id) ? "Nghỉ dài ngày" : noticeFor(id) ? "Báo nghỉ" : "";
    const request = requestFor(id);
    const base = { child, state, flag };
    if (tab === "Nhận trẻ hộ") {
      if (request) return [{ ...base, key: request.id, entry: request, type: "request" }];
      return state === "Đã đón" && can("verify") ? [{ ...base, key: id, type: "child" }] : [];
    }
    if (tab === "Báo nghỉ") return absences.filter((entry) => entry.child === id && inPeriod(entry))
      .map((entry) => ({ ...base, key: entry.id, entry, type: "absence" }));
    if (tab === "Tra cứu") return [
      ...trips.filter((trip) => inHistory(trip,child)).map((entry) => ({ ...base, key: entry.id, entry, type: "trip" })),
      ...requests.filter((item) => trips.some((trip) => trip.id === item.arrival && inHistory(trip,child)))
        .map((entry) => ({ ...base, key: entry.id, entry, type: "request" })),
      ...absences.filter((entry) => entry.child === id && inPeriod(entry)).map((entry) => ({ ...base, key: entry.id, entry, type: "absence" })),
    ];
    const entry = tab === "Đón" ? arrival(id) : departure(id);
    return [{ ...base, key: id, entry, request, type: "child" }];
  });
}

function rowStatuses(row) {
  const timeFlag = row.entry?.type === "Trả" && row.entry.time > "17:30" ? "Trả muộn" :
    row.entry?.type === "Đón" && row.entry.time > "08:30" ? "Đến muộn" : "";
  return [row.state, row.flag, row.entry?.status, row.request?.status, timeFlag].filter(Boolean);
}

const statusLists = {
  "Đón": ["Chưa đón", "Đã đón", "Đã trả", "Đến muộn", "Báo nghỉ", "Nghỉ dài ngày"],
  "Trả": ["Đã đón", "Đã trả", "Chưa đón", "Chờ xác minh", "Chờ duyệt", "Đã duyệt", "Từ chối", "Chờ duyệt hủy", "Trả muộn"],
  "Báo nghỉ": ["Hợp lệ", "Đã hủy"],
  "Nhận trẻ hộ": ["Đã đón", "Chờ xác minh", "Chờ duyệt", "Đã duyệt", "Từ chối"],
  "Tra cứu": ["Hợp lệ", "Chờ duyệt hủy", "Đã hủy", "Chờ xác minh", "Chờ duyệt", "Đã duyệt", "Từ chối", "Đến muộn", "Trả muộn"],
};
const groupAction = () => (tab === "Đón" || tab === "Trả") && can("write");
const canSelect = (row) => groupAction() && !row.entry && (tab === "Đón" || row.state === "Đã đón");
const normalize = (value) => value.toLocaleLowerCase("vi").normalize("NFD").replace(/\p{Diacritic}/gu, "").replace(/đ/g, "d");

function rowMarkup(row) {
  const { child, key, entry, request, state, flag, type } = row;
  const action = type === "child" && tab === "Nhận trẻ hộ" ? "Lập yêu cầu" :
    entry?.status === "Chờ duyệt hủy" && eligibleToDecide(entry) ? "Xử lý hủy" : "Chi tiết";
  const secondary = type === "request" ? `Nhận trẻ hộ · ${entry.id}` :
    type === "absence" ? `Báo nghỉ · ${entry.id}` : entry ? `Lượt ${entry.type.toLowerCase()} · ${entry.id}` : "";
  const record = entry ? badge(entry.status) : "Chưa ghi";
  const time = type === "absence" ? `${dateText(entry.from)} – ${dateText(nextDay(entry.until, -1))}` : escape(entry?.time || arrival(child.id)?.time || "Chưa ghi");
  let basis = entry?.basis || entry?.reason || entry?.note;
  if (entry?.recipient) basis = `${entry.recipient} · ${entry.basis}`;
  if (type === "request") basis = `${entry.name} · CCCD ${maskedCccd(entry, child)}`;
  if (type === "child" && tab === "Trả" && !entry && request && !requestUsed(request)) {
    basis = `${request.name} · Nhận trẻ hộ`;
  }
  if (!basis && type === "child" && tab === "Trả" && state === "Đã đón") {
    basis = child.id === "T01" && day() >= "2026-10-13" ? "UQ01 hết hiệu lực từ 13/10" : "Chưa chọn người nhận";
  }
  const late = rowStatuses(row).find((status) => status === "Đến muộn" || status === "Trả muộn");
  const compactRequest = tab === "Trả" && type === "child" && !entry && request && !requestUsed(request) ? request.status : "";
  const adjusted = adjustments.get(arrival(child.id)?.id);
  const attendance = tab === "Trả" && adjusted ? meta("Chuyên cần · " + adjusted + " điều chỉnh") : "";
  return `<tr ${selected.has(key) ? "data-selected" : ""}>
    ${groupAction() ? `<td class="check-cell">${canSelect(row) ? `<label><input type="checkbox" data-select="${key}" aria-label="Chọn ${escape(child.name)}" ${selected.has(key) ? "checked" : ""}></label>` : ""}</td>` : ""}
    <td class="child"><b>${escape(child.name)}</b><small>${child.id}${type === "child" ? "" : " · " + escape(secondary)}</small></td>
    <td>${type === "absence" || type === "request" ? record : badge(state)}
      ${type !== "absence" && type !== "request" && flag ? badge(flag) : ""}
      ${entry?.status === "Chờ duyệt hủy" && type !== "absence" ? meta("Lượt") + badge("Chờ duyệt hủy") : ""}${attendance}
      ${compactRequest ? '<span class="compact-only">' + badge(compactRequest) + "</span>" : ""}</td>
    <td class="time optional-col">${time}${late ? badge(late) : ""}</td>
    <td class="optional-col">${type === "child" && !entry && request && !requestUsed(request) && tab === "Trả" ? badge(request.status) + meta(basis) : escape(basis || "Chưa ghi")}
      ${type === "trip" ? meta("Lượt · " + entry.status) : ""}</td>
    <td class="action"><button data-detail="${key}" aria-label="${action} ${escape(child.name)}${type === "child" ? "" : " " + key}">${action}</button></td>
  </tr>`;
}

function renderTable() {
  const search = normalize($("search").value.trim());
  const name = tab === "Tra cứu" ? normalize($("recipient").value.trim()) : "";
  const filter = $("status").value;
  let rows = rowData().filter((row) => normalize(`${row.child.id} ${row.child.name}`).includes(search) &&
    (!filter || rowStatuses(row).includes(filter)) &&
    (!name || normalize(row.entry?.recipient || (row.type === "request" ? row.entry.name : "")).includes(name)));
  if (sort) rows.sort((a, b) => sort * a.child.name.localeCompare(b.child.name, "vi"));
  const mayExport = !["gv", "gv2", "gv3", "thay"].includes(roleId);
  const exportTabs = {"Đón":"checkin", "Trả":"checkout", "Báo nghỉ":"absences", "Nhận trẻ hộ":"requests", "Tra cứu":"lookup"};
  ExcelDownload.bind($("counter").closest(".table-heading"), "MH-08-" + exportTabs[tab],
    ["Ngày", "Lớp", "Mã trẻ", "Họ tên", "Mã bản ghi", "Trạng thái", "Giờ thực tế", "Từ ngày nghỉ",
      "Đến hết ngày nghỉ", "Người nhận", "Căn cứ / ghi chú"],
    mayExport ? rows.map(row => {
      const {child, entry, request, type} = row;
      const recipient = entry?.recipient || (type === "request" ? entry.name : request?.name);
      const note = type === "request" ? "CCCD " + maskedCccd(entry, child) :
        (entry?.basis || entry?.reason || entry?.note);
      return [dateText(day()), groupCode(), child.id, child.name, entry?.id,
        [...new Set(rowStatuses(row))].join(" · "), entry?.time || arrival(child.id)?.time,
        type === "absence" ? dateText(entry.from) : "", type === "absence" ? dateText(nextDay(entry.until, -1)) : "",
        recipient, note];
    }) : [], mayExport);
  page = Math.min(page, Math.max(0, Math.ceil(rows.length / pageSize) - 1));
  const current = rows.slice(page * pageSize, (page + 1) * pageSize);
  const all = current.filter(canSelect);
  const cols = groupAction() ? 6 : 5;
  $("thead").innerHTML = `<tr>
    ${groupAction() ? `<th scope="col" class="check-cell"><label><input type="checkbox" id="select-page" aria-label="Chọn tất cả dòng đủ điều kiện trên trang" ${all.length ? "" : "disabled"}></label></th>` : ""}
    <th scope="col" ${sort ? `aria-sort="${sort === 1 ? "ascending" : "descending"}"` : ""}><button class="text-button" id="sort-name">Họ và tên ${sort === -1 ? "↓" : "↑"}</button></th>
    <th scope="col">Trạng thái</th><th scope="col" class="time optional-col">${tab === "Báo nghỉ" ? "Thời gian nghỉ" : "Giờ thực tế"}</th>
    <th scope="col" class="optional-col">${tab === "Trả" ? "Người nhận / căn cứ" : "Căn cứ / ghi chú"}</th>
    <th scope="col" class="action">Thao tác</th>
  </tr>`;
  $("tbody").innerHTML = current.length ? current.map(rowMarkup).join("") :
    `<tr><td class="empty" colspan="${cols}">${search || name || filter ? "Không có kết quả theo bộ lọc." : "Chưa có dữ liệu trong ngữ cảnh này."}</td></tr>`;
  $("counter").textContent = `${rows.length} kết quả`;
  $("pagination").innerHTML = `<span>${rows.length ? page * pageSize + 1 : 0}–${page * pageSize + current.length} / ${rows.length} · 25 dòng mỗi trang</span>
    <div><button id="prev" aria-label="Trang trước" ${page === 0 ? "disabled" : ""}>‹</button>
    <button id="next" aria-label="Trang sau" ${(page + 1) * pageSize >= rows.length ? "disabled" : ""}>›</button></div>`;
  $("sort-name").onclick = () => { sort = sort === 1 ? -1 : 1; renderTable(); $("sort-name").focus(); };
  $("prev").onclick = () => { page--; renderTable(); ($("prev").disabled ? $("next") : $("prev")).focus(); };
  $("next").onclick = () => { page++; renderTable(); ($("next").disabled ? $("prev") : $("next")).focus(); };
  function syncSelection() {
    const pageBox = $("select-page");
    if (pageBox) {
      const count = all.filter((row) => selected.has(row.key)).length;
      pageBox.checked = all.length > 0 && count === all.length;
      pageBox.indeterminate = count > 0 && count < all.length;
    }
    for (const box of $("tbody").querySelectorAll("[data-select]")) {
      box.checked = selected.has(box.dataset.select);
      box.closest("tr").toggleAttribute("data-selected", box.checked);
    }
    $("selection").hidden = selected.size === 0;
    $("selection").innerHTML = `<strong>Đã chọn ${selected.size}/35 trẻ</strong><button class="text-button" id="unselect">Bỏ chọn</button>`;
    $("unselect").onclick = () => { selected.clear(); syncSelection(); $("select-page")?.focus(); };
    $("primary").disabled = groupAction() && selected.size === 0;
    if (groupAction()) $("primary").textContent = `${tab}${selected.size ? " " + selected.size : ""} trẻ đã chọn`;
  }
  if ($("select-page")) $("select-page").onchange = (event) => {
    for (const row of all) {
      if (!event.target.checked) selected.delete(row.key);
      else if (selected.size < 35) selected.add(row.key);
    }
    if (event.target.checked && all.some((row) => !selected.has(row.key))) toast("Mỗi nhóm tối đa 35 trẻ.");
    syncSelection();
  };
  $("tbody").onchange = (event) => {
    const key = event.target.dataset.select;
    if (!key) return;
    if (!event.target.checked) selected.delete(key);
    else if (selected.size < 35) selected.add(key);
    else toast("Mỗi nhóm tối đa 35 trẻ.");
    syncSelection();
  };
  syncSelection();
  window.history?.replaceState({...window.history.state,handoff:{
    roleId,tab,page,sort,group:group(),date:day(),search:$("search").value,status:$("status").value,
    recipient:$("recipient").value,expanded:$("filters").classList.contains("expanded"),
  }},"");
}

function render() {
  renderMenu();
  renderContext();
  $("primary").hidden = !groupAction() && !(tab === "Báo nghỉ" && can("leave"));
  if (tab === "Báo nghỉ") $("primary").textContent = "Ghi báo nghỉ";
  $("feedback").innerHTML = feedback;
  renderTable();
}

function setTab(value, focus = false) {
  tab = value;
  const active = [...document.querySelectorAll("[data-tab]")].find((button) => button.dataset.tab === value);
  for (const button of document.querySelectorAll("[data-tab]")) {
    button.setAttribute("aria-selected", button === active);
    button.tabIndex = button === active ? 0 : -1;
  }
  $("records-panel").setAttribute("aria-labelledby", active.id);
  $("list-title").textContent = {
    "Đón": "Danh sách đón trẻ", "Trả": "Danh sách trả trẻ", "Nhận trẻ hộ": "Yêu cầu nhận trẻ hộ",
    "Báo nghỉ": "Danh sách báo nghỉ", "Tra cứu": "Lịch sử giao nhận",
  }[tab];
  $("list-caption").textContent = {
    "Đón": "Ghi giờ đón thực tế theo từng trẻ.",
    "Trả": "Chọn trẻ đã đón và đối chiếu người đến nhận trước khi giao.",
    "Nhận trẻ hộ": "Lập và xử lý yêu cầu nhận trẻ hộ.",
    "Báo nghỉ": "Tra các báo nghỉ bao gồm ngày đang xem.",
    "Tra cứu": "Xem lượt đón, lượt trả, báo nghỉ và yêu cầu nhận trẻ hộ.",
  }[tab];
  $("recipient-filter").hidden = tab !== "Tra cứu";
  $("status").innerHTML = options([["", "Tất cả"], ...statusLists[tab].map((status) => [status, status])]);
  clearFilters();
  feedback = "";
  render();
  if (focus) active.focus();
}

function clearFilters() {
  for (const id of ["search", "status", "recipient"]) $(id).value = "";
  page = 0;
  selected.clear();
}

function toast(message) {
  clearTimeout(toastTimer);
  $("toast").textContent = message;
  $("toast").hidden = false;
  toastTimer = setTimeout(() => { $("toast").hidden = true; }, 3500);
}

function setContext() {
  const previous = group();
  const fixed=grantFor[roleId]?null:role().scope;
  $("class").innerHTML = options(Object.entries(classes).filter(([id]) => !fixed || fixed === id));
  if ([...$("class").options].some((option) => option.value === previous)) $("class").value = previous;
  $("class").disabled = Boolean(fixed);
  clearFilters();
  feedback = "";
  render();
}


const facts = (items) => `<dl class="facts">${items.map(([key, value]) => `<dt>${key}</dt><dd>${escape(value || "Chưa ghi")}</dd>`).join("")}</dl>`;
const closeButton = '<button type="button" data-close>Quay lại</button>';
const submit = (label, tone = "primary") => `<button type="submit" class="${tone}">${label}</button>`;
const header = (id, title) => `<div class="dialog-header"><h2 id="${id}-title">${title}</h2><button class="close" type="button" data-close aria-label="Đóng">×</button></div>`;
const noteField = (name, label) => `<label>${label} <textarea name="${name}" rows="2" required maxlength="300"></textarea></label>`;
const field = (name, title, type = "text", value = "") => type === "date" ?
  `<label>${title}<input name="${name}" type="text" ${DemoNav.dateAttrs()} value="${escape(DemoNav.fromISO(value))}" required></label>` :
  `<label>${title}<input name="${name}" type="${type}" value="${escape(value)}" required></label>`;
const message = (value, tone = "") => `<p class="notice ${tone}">${escape(value)}</p>`;

function formData(form) {
  const values = Object.fromEntries(new FormData(form));
  for (const key of Object.keys(values)) values[key] = values[key].trim();
  return values;
}

function openModal(title, body, button, handler, wide = false) {
  const dialog = $("modal");
  dialog.classList.toggle("wide", wide);
  dialog.innerHTML = header("modal", title) + `<form class="form-shell">
    <div class="dialog-body fields">${body}<p id="modal-error" class="error" role="alert" tabindex="-1" hidden></p></div>
    <div class="dialog-actions">${closeButton}${button}</div></form>`;
  const form = dialog.querySelector("form");
  form.onsubmit = (event) => {
    event.preventDefault();
    const values = formData(form);
    const error = DemoNav.convertDates(form, values) || handler(values);
    if (error) {
      const alert = $("modal-error");
      alert.textContent = error;
      alert.hidden = false;
      alert.focus();
    }
  };
  dialog.showModal();
  dialog.querySelector(".dialog-actions [data-close]").focus();
  return form;
}

function finish(messageText, target = "") {
  DemoNav.writeSession("handoff-trips-v2",trips);
  DemoNav.writeSession("handoff-requests-v2",requests);
  DemoNav.writeSession("handoff-absences-v2",absences);
  DemoNav.writeSession("handoff-adjustments-v2",[...adjustments]);
  DemoNav.writeSession("handoff-sequence",sequence);
  if ($("modal").open) $("modal").close();
  render();
  if ($("drawer").open && drawerData) {
    renderDrawer();
    $("drawer").querySelector(".close").focus();
  }
  else if (target) {
    const button = document.querySelector(`[data-detail="${target}"]`);
    (button || document.querySelector('[aria-selected="true"]')).focus();
  }
  toast(messageText);
}

function recipientChoices(id, at) {
  const child = childOf(id);
  const entries = [{ id: "guardian", name: child.guardian, basis: "Giám hộ · " + child.relation, ok: true }];
  const authorizations=DemoNav.readSession("authorizations-v2",null);
  const defaults=id==="T01"?[{name:"Vân",code:"UQ01",from:"2026-09-01",until:"2026-10-13"}]:[];
  for(const grant of authorizations?.[id]??defaults){
    const revoked=Boolean(grant.revokedAt&&day()+"T"+(at||"00:00")+":00">=grant.revokedAt);
    const valid=day()>=grant.from&&day()<grant.until&&!revoked;
    entries.push({ id:grant.code==="UQ01"?"uq":"uq-"+grant.code,name:grant.name,
      basis:"Ủy quyền cố định · "+grant.code+" · đến hết "+dateText(nextDay(grant.until,-1))+
        (grant.revokedAt?.startsWith(day()+"T")?" · thu hồi lúc "+grant.revokedAt.slice(11,16):""),ok:valid,authorization:true,revoked });
  }
  const request = requestFor(id);
  if (request && request.status === "Đã duyệt" && !requestUsed(request)) {
    const approvedAt = request.decision?.at;
    const validTime = approvedAt?.slice(0, 10) === day() && (!at||day()+"T"+at>=approvedAt);
    entries.push({ id: request.id, name: request.name, basis: "Nhận trẻ hộ đã duyệt · " + request.id,
      ok: validTime, request: request.id, approvedAt });
  }
  return entries;
}

function showGroup(ids) {
  if (!groupAction() || !ids.length || ids.length > 35) return;
  const type = tab;
  const body = `<p>${classes[group()]} · ${dateText(day())} · ${ids.length} trẻ. Giờ thực tế dùng định dạng 24 giờ.</p>` +
    ids.map((id) => {
      const child = childOf(id);
      const entries = recipientChoices(id);
      const choices = entries.filter((entry) => entry.ok).map((entry) => [entry.id, `${entry.name} · ${entry.basis}`]);
      const expired = entries.filter((entry) => entry.authorization && !entry.ok);
      const request = requestFor(id);
      const restriction = request && requestUsed(request) ? "Yêu cầu nhận hộ cũ đã gắn với một lượt. Cần hồ sơ mới nếu tiếp tục nhận hộ." :
        request && request.status !== "Đã duyệt" ? "Yêu cầu · " + request.status : "";
      const absence = noticeFor(id);
      return `<fieldset class="group-row"><legend>${escape(child.name)} · ${id}</legend>
        ${type === "Đón" ? `<p>Giờ đón thực tế ${escape(now)}</p>` :
          `<label>Giờ trả thực tế<input type="time" name="time-${id}" value="${escape(now)}"></label>`}
        ${type === "Trả" ? `<label>Người nhận<select name="recipient-${id}">${options([["", "Chọn người đã đối chiếu"], ...choices], "guardian")}</select></label>
          ${expired.map(entry=>meta(entry.name+" · "+entry.basis+" · "+(entry.revoked?"Thu hồi":"Không còn hiệu lực tại giờ trả"))).join("")}${meta(restriction)}` :
          `${absence ? badge("Báo nghỉ") : ""}${longLeave(id) ? badge("Nghỉ dài ngày") : ""}
          ${absence ? `<label class="check"><input type="checkbox" name="absence-${id}"> Đã đối chiếu báo nghỉ và xác nhận trẻ có mặt</label>` : ""}`}
      </fieldset>`;
    }).join("");
  openModal(`Xác nhận ${type.toLowerCase()} theo nhóm`, body, submit(`Ghi lượt ${type.toLowerCase()}`), (data) => {
    if (!can("write")) return "Quyền ghi lượt đã hết hiệu lực.";
    const results = ids.map((id) => {
      const time = type === "Đón" ? now : data["time-" + id];
      const choice = data["recipient-" + id];
      let recipient;
      let error = "";
      if (!childrenVisible(id) || longLeave(id)) error = "Trẻ nghỉ dài ngày hoặc ngoài phạm vi.";
      else if (type === "Đón" && arrival(id)) error = "Đã có lượt đón chưa hủy.";
      else if (type === "Đón" && noticeFor(id) && !data["absence-" + id]) error = "Cần đối chiếu báo nghỉ.";
      else if (type === "Trả" && (!arrival(id) || departure(id))) error = "Thiếu lượt đón hoặc đã có lượt trả chưa hủy.";
      else if (!time) error = "Thiếu giờ thực tế.";
      else if (day() === today && time > now) error = "Giờ thực tế chưa tới (" + now + ").";
      else if (type === "Đón" && (time < "07:00" || time > "17:30")) error = "Giờ đón phải trong giờ trường mở cửa 07:00–17:30.";
      else if (type === "Trả" && time > "19:00") error = "Giờ trả quá muộn so với ngày học; kiểm tra lại.";
      else if (!can("write",time)) error = "Giờ ghi nhận nằm ngoài ca được giao.";
      else if (type === "Trả") {
        recipient = recipientChoices(id, time).find((item) => item.id === choice);
        if (!choice) error = "Chưa chọn người nhận đủ điều kiện.";
        else if (recipient?.approvedAt?.slice(0, 10) === day() && day()+"T"+time < recipient.approvedAt)
          error = "Giờ trả trước giờ duyệt nhận trẻ hộ (" + recipient.approvedAt.slice(11) + ").";
        else if (!recipient?.ok) error = "Căn cứ nhận trẻ không còn đủ điều kiện.";
        else if (time < arrival(id).time) error = "Giờ trả phải từ giờ đón thực tế.";
      }
      if (error) return { id, error };
      const trip = seedTrip(nextId("GN"), id, type, time, { date: day(), actor: roleId, group:group() });
      if (recipient) Object.assign(trip, { recipient: recipient.name, basis: recipient.basis, request: recipient.request });
      trips.push(trip);
      return { id };
    });
    selected = new Set(results.filter((item) => item.error).map((item) => item.id));
    feedback = `<div class="notice info"><strong>Kết quả ghi nhóm</strong><ul class="results">${results.map(({ id, error }) =>
      `<li>${escape(childOf(id).name)} · ${error ? badge("Chưa ghi") + " " + escape(error) : badge("Đã ghi")}</li>`).join("")}</ul></div>`;
    finish("Đã kiểm tra từng dòng.", ids[0]);
    return "";
  }, true);
}

function openAbsenceForm() {
  if (!can("leave") || !visibleChildren().length) return;
  const body = `<label>Trẻ<select name="child" required>${options([["", "Chọn trẻ"], ...visibleChildren().map(({ id, name }) => [id, name])])}</select></label>
    ${field("from", "Từ ngày", "date", day())}${field("until", "Đến ngày (bao gồm)", "date", day())}
    <p class="muted" id="return-day">Trẻ đi học lại từ ngày ${dateText(nextDay(day()))}.</p>
    ${noteField("reason", "Lý do báo nghỉ")}${field("reporter", "Người báo")}
    <label>Kênh nhận tin<select name="channel">${options(["Điện thoại", "Tin nhắn", "Trực tiếp"].map((name) => [name, name]))}</select></label>`;
  const form = openModal("Ghi báo nghỉ", body, submit("Lưu báo nghỉ"), (data) => {
    if (!can("leave") || !childrenVisible(data.child)) return "Trẻ hoặc ngày nằm ngoài phạm vi.";
    if (data.until < data.from) return "Đến ngày phải từ Từ ngày trở đi.";
    if (!data.reason || !data.reporter) return "Nhập người báo và lý do.";
    const until = nextDay(data.until);
    if (absences.some((entry) => entry.child === data.child && entry.status === "Hợp lệ" &&
        data.from < entry.until && entry.from < until)) return "Trẻ đã có báo nghỉ giao với khoảng ngày này.";
    const id = nextId("BN");
    absences.push({ ...data, until, id, status: "Hợp lệ", actor: roleId });
    finish(`Đã ghi báo nghỉ. Đi học lại từ ${dateText(until)}.`, id);
    return "";
  }, true);
  form.elements.until.setAttribute("aria-describedby", "return-day");
  form.elements.until.oninput = (event) => {
    const iso = DemoNav.toISO(event.target.value);
    $("return-day").textContent = iso ? `Trẻ đi học lại từ ngày ${dateText(nextDay(iso))}.` : "Nhập ngày theo dạng dd/mm/yyyy.";
  };
}

// Ngày đã qua đã khóa; hôm nay khóa từ 09:00 theo cấu hình MH-03.
const isLocked = () => day() < today || (day() === today && now >= "09:00");
function cancelRecord(entry, child, type) {
  const pickup = type === "Trả";
  const absence = type === "Báo nghỉ";
  if (absence ? !can("leave") : !can("write")) return;
  const blocked = type === "Đón" && departure(child.id);
  openModal(`Hủy ${absence ? "báo nghỉ" : "lượt " + type.toLowerCase()}`,
    facts([["Mã bản ghi", entry.id], ["Trẻ", child.name], ["Ngày", dateText(day())], ["Giờ thực tế", entry.time]]) +
    (blocked ? message("Chưa thể hủy lượt đón vì còn lượt trả chưa hủy.") :
      message(pickup ? "Lượt sẽ chờ người khác duyệt. Chỉ đề nghị khi trẻ thực tế còn ở trường." :
        absence ? "Demo giữ báo nghỉ với trạng thái Đã hủy. Phương án lưu cần chốt." :
        isLocked() ? "Ngày đã khóa. Demo đánh dấu đề nghị điều chỉnh MH-09 và giữ kết quả chuyên cần đang dùng." :
          "Trẻ trở về Chưa đón. Chuyên cần sẽ được đối chiếu từ căn cứ còn lại.", "info") +
      noteField("reason", "Lý do hủy (bắt buộc)") + (pickup ?
        '<label class="check"><input type="checkbox" name="present" required> Tôi xác nhận trẻ thực tế còn ở trường</label>' : "")),
    blocked ? "" : submit(pickup ? "Gửi duyệt hủy lượt trả" : `Xác nhận hủy ${absence ? "báo nghỉ" : "lượt đón"}`, "danger-button"), (data) => {
      if ((absence ? !can("leave") : !can("write")) || entry.status !== "Hợp lệ" || blocked ||
          (type === "Đón" && departure(child.id))) return "Bản ghi hoặc quyền đã thay đổi.";
      if (!data.reason || (pickup && !data.present)) return "Nhập lý do và xác nhận điều kiện hủy.";
      if (pickup) {
        entry.status = "Chờ duyệt hủy";
        entry.pending = { by: roleId, reason: data.reason, time: stamp() };
      } else {
        entry.status = "Đã hủy";
        entry.note = data.reason;
        if (type === "Đón" && isLocked()) adjustments.set(entry.id, "Chờ duyệt");
      }
      finish(pickup ? "Đã gửi đề nghị hủy lượt trả." : "Đã hủy và giữ bản ghi trong lịch sử.");
      return "";
    });
}

function decideCancel(entry, child, approve) {
  if (!eligibleToDecide(entry)) return;
  openModal(approve ? "Duyệt hủy lượt trả" : "Từ chối hủy lượt trả",
    facts([["Lượt trả", entry.id], ["Trẻ", child.name], ["Lý do đề nghị", entry.pending.reason]]) +
    (approve ? message("Lượt thành Đã hủy, trẻ quay về Đã đón. Bản bàn giao sáng giữ nguyên.", "info") +
      '<label class="check"><input type="checkbox" name="present" required> Đã đối chiếu trẻ thực tế còn ở trường</label>' :
      message("Quy tắc demo: lượt về Hợp lệ, trẻ vẫn Đã trả, lưu quyết định trong lịch sử của lượt.", "info") +
      noteField("reason", "Lý do từ chối (bắt buộc)")), submit(approve ? "Duyệt hủy lượt trả" : "Từ chối hủy lượt trả", approve ? "danger-button" : "primary"),
    (data) => {
      if (!eligibleToDecide(entry)) return "Lượt hoặc quyền xử lý đã thay đổi.";
      if (approve ? !data.present : !data.reason) return "Bổ sung căn cứ quyết định.";
      entry.history.push({ ...entry.pending, response: approve ? "Đã duyệt hủy" : "Từ chối hủy", decider: roleId, decisionTime: stamp(), decisionReason: data.reason });
      entry.status = approve ? "Đã hủy" : "Hợp lệ";
      delete entry.pending;
      finish(approve ? "Đã hủy lượt trả. Trẻ trở về Đã đón." : "Đã từ chối hủy. Lượt trả hợp lệ.");
      return "";
    });
}


function editException(child, request) {
  const current = arrival(child.id);
  const body = (request ? "" : field("name", "Họ tên người nhận hộ") + field("relation", "Quan hệ với trẻ")) +
    `<label>Kênh đã đăng ký<select name="channel">${options([["", "Chọn kênh"], ["Điện thoại", "Điện thoại"], ["Tin nhắn", "Tin nhắn"]])}</select></label>
    ${field("time", "Giờ giám hộ xác nhận", "time")}${noteField("note", "Nội dung xác nhận và ghi chú")}
    <label class="check"><input name="match" type="checkbox"> CCCD đã được đối chiếu và khớp</label>
    <p>Có thể lưu Chờ xác minh khi còn thiếu căn cứ. CCCD là số mẫu.</p>`;
  const form = openModal(request ? "Ghi căn cứ xác minh" : "Lập yêu cầu nhận trẻ hộ", body, submit("Lưu căn cứ"), (data) => {
    if (!can("verify") || !current || current !== arrival(child.id) || departure(child.id) ||
        (request && request.status !== "Chờ xác minh")) return "Trẻ hoặc yêu cầu đã thay đổi.";
    if (!request && (!data.name || !data.relation)) return "Nhập họ tên và quan hệ.";
    const entry = request || { id: nextId("NH"), arrival: current.id, name: data.name, relation: data.relation, tail: "0391", status: "Chờ xác minh" };
    Object.assign(entry, { channel: data.channel, time: data.time, note: data.note, verifier: data.match ? roleId : "" });
    if (!request) requests.push(entry);
    drawerData.entry = entry;
    finish("Đã lưu căn cứ xác minh.");
    return "";
  }, true);
  for (const name of ["channel", "time", "note"]) {
    form.elements[name].required = false;
    if (request?.[name]) form.elements[name].value = request[name];
  }
  form.elements.match.checked = Boolean(request?.verifier);
}

const verified = (request) => Boolean(request.channel && request.time && request.note && request.verifier);
const mayDecideRequest = (request, child) => can("pickup") && request.status === "Chờ duyệt" &&
  request.arrival === arrival(child.id)?.id && !departure(child.id) && verified(request);

function decideException(request, child, approve) {
  const title = approve ? "Duyệt nhận trẻ hộ" : "Từ chối nhận trẻ hộ";
  const defaultTime = day() === today ? (request.time > now ? request.time : now) : request.time > "17:00" ? request.time : "17:00";
  openModal(title, facts([["Yêu cầu", request.id], ["Trẻ", child.name], ["Người nhận hộ", request.name]]) +
    (approve ? message("Chỉ ghi lượt trả cho người này từ giờ duyệt trở đi. Trẻ vẫn Đã đón đến khi ghi trả.", "info") +
      field("approvalTime", "Giờ duyệt ngày " + dateText(day()) + " (mô phỏng)", "time", defaultTime) :
      noteField("reason", "Lý do từ chối (bắt buộc)")), submit(title), (data) => {
    if (!mayDecideRequest(request, child)) return "Hồ sơ chưa đủ căn cứ hoặc đã thay đổi.";
    if (approve && (!/^([01]\d|2[0-3]):[0-5]\d$/.test(data.approvalTime) || data.approvalTime < request.time))
      return "Giờ duyệt phải từ giờ giám hộ xác nhận trở đi.";
    if (approve && day() === today && data.approvalTime > now) return "Giờ duyệt chưa tới (" + now + ").";
    if(approve&&!can("pickup",data.approvalTime))return "Giờ duyệt nằm ngoài ca được giao.";
    if (!approve && !data.reason) return "Nhập lý do từ chối.";
    request.status = approve ? "Đã duyệt" : "Từ chối";
    request.decision = { by: roleId, ...(approve ? {at:day()+"T"+data.approvalTime} : {time:stamp()}),
      reason: data.reason || "Đủ căn cứ cho lượt này." };
    finish(approve ? "Đã duyệt. Người nhận xuất hiện trong xác nhận lượt trả." : "Đã từ chối. Trẻ vẫn được trông tại trường.");
    return "";
  });
}

function exceptionDetails(child, request, action) {
  const current = arrival(child.id);
  const canVerify = tab === "Nhận trẻ hộ" && can("verify") && current && !departure(child.id);
  let body = facts([["Lượt đón căn cứ", request?.arrival || current?.id], ["Lượt dự kiến", "Trả · " + dateText(day())]]);
  if (!request) {
    if (canVerify) action("create-request", "Lập yêu cầu", () => editException(child), "primary");
    return body + message("Chưa có yêu cầu nhận hộ. Chỉ ghi lượt trả khi đủ căn cứ.", "info");
  }
  const mayCompare = canCompareCccd(request, child);
  body += `<p>Yêu cầu ${request.id} · ${badge(request.status)}</p>` +
    facts([["Người nhận hộ", request.name], ["Quan hệ", request.relation]]) +
    `<section class="group-row"><strong>Đối chiếu CCCD</strong>
      <p>${escape(reveal && mayCompare ? "0000 0000 " + request.tail + " (mẫu)" : maskedCccd(request, child))}</p>
      ${mayCompare ? `<button type="button" id="reveal" aria-pressed="${reveal}">${reveal ? "Che CCCD" : "Hiện CCCD mẫu"}</button>` :
        '<p class="muted">Cần quyền đối chiếu để mở số đầy đủ.</p>'}</section>` +
    facts([["Kênh đã đăng ký", request.channel], ["Giờ xác nhận", request.time], ["Ghi chú xác minh", request.note],
      ["Kết quả đối chiếu", request.verifier ? "Khớp CCCD" : ""],
      ["Người xác minh", request.verifier ? actorName(request.verifier) : ""]]);
  if (request.decision) body += `<details><summary>Quyết định nhận trẻ hộ</summary>${facts([
    ["Người quyết định", actorName(request.decision.by)],
    ["Thời điểm",request.decision.at ? dateText(request.decision.at.slice(0, 10))+" "+request.decision.at.slice(11) : request.decision.time],
    ["Ghi chú", request.decision.reason],
  ])}</details>`;
  if (requestUsed(request)) {
    body += message("Yêu cầu đã gắn với một lượt trả. Nếu lượt cũ đã hủy, demo yêu cầu lập và duyệt hồ sơ mới.");
    if (canVerify) action("new-request", "Lập yêu cầu mới", () => editException(child), "primary");
  } else if (request.status === "Chờ xác minh") {
    if (canVerify) action("verify-request", "Ghi căn cứ", () => editException(child, request));
    if (canVerify && verified(request)) action("send-request", "Gửi duyệt", () => {
      if (!can("verify") || departure(child.id) || request.status !== "Chờ xác minh") return;
      request.status = "Chờ duyệt";
      finish("Đã gửi duyệt nhận trẻ hộ.");
    }, "primary");
    else body += message("Cần xác nhận giám hộ qua kênh đăng ký và đối chiếu CCCD.");
  } else if (mayDecideRequest(request, child)) {
    body += message(role().until ? "Quyền nhận hộ được giao đến " + dateText(role().until) + "." : "Thẩm quyền duyệt theo chức danh BGH.", "info");
    action("reject-request", "Từ chối", () => decideException(request, child, false));
    action("approve-request", "Duyệt nhận trẻ hộ", () => decideException(request, child, true), "primary");
  } else if (request.status === "Chờ duyệt") {
    body += message("Đang chờ người có thẩm quyền duyệt đúng hồ sơ.", "info");
  } else if (request.status === "Đã duyệt") {
    body += message("Người nhận đã đủ căn cứ cho lượt này. Ghi lượt trả để cập nhật trạng thái trẻ.", "info");
  } else if (canVerify) {
    action("retry-request", "Lập yêu cầu mới", () => editException(child), "primary");
  }
  return body;
}

function tripDetails(child, entry, action) {
  let body = entry ? `<p>Lượt ${entry.type.toLowerCase()} · ${entry.id} · ${badge(entry.status)}</p>` + facts([
    ["Giờ thực tế", entry.time], ["Người ghi", actorName(entry.actor)], ["Người nhận", entry.recipient],
    ["Căn cứ", entry.basis], ["Ghi chú", entry.note],
  ]) : message("Chưa ghi lượt trong tab này.", "info");
  if (noticeFor(child.id)) body += `<p>${badge("Báo nghỉ")} ${escape(noticeFor(child.id).reason)}</p>`;
  if (longLeave(child.id)) body += `<p>${badge("Nghỉ dài ngày")} ${S.longLeave[child.id] ? "Đến hết " + dateText(nextDay(S.longLeave[child.id][1], -1)) : "Theo biến động MH-05"}</p>`;
  const adjusted = adjustments.get(entry?.id) || adjustments.get(arrival(child.id)?.id);
  if (adjusted) {
    body += message("MH-09 · " + adjusted + " điều chỉnh chuyên cần." + (adjusted === "Chờ duyệt" ? " Nếu đủ căn cứ giao nhận, vẫn có thể trả trẻ." : ""), "info");
  }
  if (!entry) return body;
  if (entry.status === "Chờ duyệt hủy") {
    if (cancellationHistory(entry.pending)) body += facts([
      ["Người đề nghị", actorName(entry.pending.by)], ["Lý do đề nghị", entry.pending.reason], ["Thời điểm đề nghị", entry.pending.time],
    ]);
    if (eligibleToDecide(entry)) {
      action("reject-cancel", "Từ chối", () => decideCancel(entry, child, false));
      action("approve-cancel", "Duyệt hủy lượt trả", () => decideCancel(entry, child, true), "primary");
    } else body += message(entry.pending.by === roleId ? "Người đề nghị cần chờ người khác có thẩm quyền duyệt." : "Đang chờ người có quyền duyệt hủy.", "info");
  }
  const history = entry.history.filter(cancellationHistory);
  if (history.length) body += `<details><summary>Lịch sử xử lý hủy (${history.length})</summary>${history.map((event) => facts([
    ["Quyết định", event.response], ["Người xử lý", actorName(event.decider)], ["Thời điểm", event.decisionTime],
    ["Lý do quyết định", event.decisionReason], ["Lý do đề nghị", event.reason],
  ])).join("")}</details>`;
  if (entry.status === "Hợp lệ" && can("write")) {
    action("cancel-record", entry.type === "Trả" ? "Đề nghị hủy lượt trả" : "Hủy lượt đón", () => cancelRecord(entry, child, entry.type));
  }
  if (entry.request) action("show-basis", "Xem yêu cầu nhận hộ", () => {
    drawerData.mode = "exception";
    drawerData.entry = requests.find((request) => request.id === entry.request);
    renderDrawer();
    $("drawer").querySelector(".close").focus();
  });
  return body;
}

function renderDrawer() {
  const { child, entry, mode } = drawerData;
  const dialog = $("drawer");
  const title = { exception: "Xác minh nhận trẻ hộ", absence: "Chi tiết báo nghỉ", trip: "Chi tiết giao nhận" }[mode];
  let body = facts([["Trẻ", `${child.name} · ${child.id}`], ["Lớp / ngày", `${classes[group()]} · ${dateText(day())}`]]);
  body += `<p>Trẻ · ${badge(childStatus(child.id))}</p>`;
  const actions = [];
  const handlers = {};
  function action(id, label, handler, tone = "") {
    actions.push(`<button type="button" id="${id}" class="${tone}">${label}</button>`);
    handlers[id] = handler;
  }
  if (mode === "exception") body += exceptionDetails(child, entry || requestFor(child.id), action);
  else if (mode === "absence") {
    body += `<p>Báo nghỉ ${entry.id} · ${badge(entry.status)}</p>` + facts([
      ["Từ ngày", dateText(entry.from)], ["Đến hết ngày", dateText(nextDay(entry.until, -1))],
      ["Đi học lại từ", dateText(entry.until)], ["Người báo", entry.reporter], ["Kênh nhận", entry.channel],
      ["Lý do", entry.reason], ["Lý do hủy", entry.note],
    ]);
    if (entry.status === "Hợp lệ" && can("leave")) action("cancel-record", "Hủy báo nghỉ", () => cancelRecord(entry, child, "Báo nghỉ"));
  } else body += tripDetails(child, entry, action);
  dialog.innerHTML = header("drawer", title) + `<div class="dialog-body">${body}</div>
    <div class="dialog-actions">${closeButton}${actions.join("")}</div>`;
  for (const [id, handler] of Object.entries(handlers)) $(id).onclick = handler;
  if ($("reveal")) $("reveal").onclick = () => { reveal = !reveal; renderDrawer(); $("reveal").focus(); };
}

function openDrawer(data) {
  if (!childrenVisible(data.child.id)) return;
  reveal = false;
  drawerData = { ...data, opener: document.activeElement };
  renderDrawer();
  $("drawer").showModal();
}

$("drawer").addEventListener("close", () => {
  if ($("drawer").open) return;
  const data = drawerData;
  drawerData = null;
  reveal = false;
  $("drawer").replaceChildren();
  if (data?.opener?.isConnected) data.opener.focus();
  else {
    const trigger = [...document.querySelectorAll("[data-detail]")].find((button) => button.dataset.detail === data?.opener?.dataset.detail);
    (trigger || document.querySelector('[aria-selected="true"]')).focus();
  }
});
for (const id of ["drawer", "modal", "menu-dialog"]) {
  $(id).addEventListener("click", (event) => {
    if (event.target.closest("[data-close]")) $(id).close();
  });
}

$("tbody").onclick = (event) => {
  const trigger = event.target.closest("[data-detail]");
  if (!trigger) return;
  const row = rowData().find((item) => item.key === trigger.dataset.detail);
  if (!row) return;
  const exception = row.type === "request" || tab === "Nhận trẻ hộ";
  openDrawer({ child: row.child, entry: exception ? row.request || row.entry : row.entry,
    mode: exception ? "exception" : row.type === "absence" ? "absence" : "trip" });
};
$("primary").onclick = () => tab === "Báo nghỉ" ? openAbsenceForm() : showGroup([...selected]);
for (const button of document.querySelectorAll("[data-tab]")) {
  button.onclick = () => setTab(button.dataset.tab, true);
  button.onkeydown = (event) => {
    const i = tabs.indexOf(tab);
    const targets = { ArrowLeft: (i + 3) % 4, ArrowRight: (i + 1) % 4, Home: 0, End: 3 };
    if (Object.hasOwn(targets, event.key)) {
      event.preventDefault();
      setTab(tabs[targets[event.key]], true);
    }
  };
}
for (const id of ["search", "status", "recipient"]) $(id).oninput = () => { page = 0; renderTable(); };
$("clear").onclick = () => { clearFilters(); renderTable(); $("search").focus(); };
$("filter-toggle").onclick = () => {
  const open = $("filters").classList.toggle("expanded");
  $("filter-toggle").setAttribute("aria-expanded", open);
  renderTable();
  if (open) $("search").focus();
};
for (const id of ["date", "class"]) $(id).onchange = () => {
  clearFilters();
  feedback = "";
  render();
};
$("menu-open").onclick = () => $("menu-dialog").showModal();
$("role").innerHTML = options(Object.entries(roles).filter(([id]) => id !== "bgh").map(([id, item]) => [id, item.name]));
const incoming = previousView?.roleId || DemoNav.scenarioRole(DemoNav.params.get("role"));
// Ngày mẫu 16/10 giáo viên chủ nhiệm nghỉ (DN01), nên mặc định mở bằng vai trò giáo viên dạy thay.
roleId = incoming !== "bgh" && Object.hasOwn(roles, incoming) ? incoming : "thay";
$("role").value = roleId;
$("role").onchange = (event) => {
  roleId = event.target.value;
  setContext();
};
const incomingDate = previousView?.date||DemoNav.params.get("date");
$("date").value = DemoNav.fromISO(/^\d{4}-\d{2}-\d{2}$/.test(incomingDate || "") ? incomingDate : today);
setContext();
const incomingGroup = previousView?.group||({ A:"LA1", B:"LA2" })[DemoNav.params.get("group")];
if ((!role().scope||grantFor[roleId]) && incomingGroup) $("class").value = incomingGroup;
setTab(previousView?.tab||(DemoNav.params.get("tab") === "lookup" ? "Tra cứu" : tab));
const incomingChild = DemoNav.params.get("child");
if(previousView){
  for(const id of ["search","status","recipient"])$(id).value=previousView[id];
  sort=previousView.sort;page=previousView.page;
  if(previousView.expanded){
    $("filters").classList.add("expanded");
    $("filter-toggle").setAttribute("aria-expanded","true");
  }
  renderTable();
} else if (incomingChild && visibleChildren().some(({ id }) => id === incomingChild)) {
  $("search").value = incomingChild;
  $("filters").classList.add("expanded");
  $("filter-toggle").setAttribute("aria-expanded","true");
  renderTable();
}
DemoNav.tableAccess();

