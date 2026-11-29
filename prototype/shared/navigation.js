
"use strict";
window.DemoNav = (() => {
  const roles = { bgh:"Ban giám hiệu", vp:"Văn phòng", gv:"Giáo viên · Lớp A", kt:"Kế toán", bep:"Bộ phận bếp", truc:"Nhân sự trực",
    nh:"Được giao duyệt nhận trẻ hộ", hy:"Được giao duyệt hủy lượt trả", cc:"Được giao duyệt chuyên cần", td:"Được ủy quyền duyệt thực đơn" };
  const menu = [
    ["Hồ sơ & lớp", [["04","Hồ sơ trẻ","bgh vp gv"],["05","Xếp lớp & sĩ số","bgh vp"]]],
    ["Vận hành trong ngày", [["08","Đón trả & báo nghỉ","bgh vp gv truc nh hy"],["09","Chuyên cần","bgh gv cc"],["10","Thực đơn tuần","bgh gv bep td"],["11","Suất ăn theo bữa","gv bep"]]],
    ["Nhân sự & lịch", [["06","Hồ sơ nhân sự","bgh vp"],["07","Phân công & lịch của tôi","bgh vp gv"]]],
    ["Học phí", [["02","Biểu phí & miễn giảm","bgh kt","fees"],["12","Bảng phải thu","bgh kt"],["13","Thu tiền & công nợ","bgh kt"]]],
    ["Báo cáo", [["14","Báo cáo của tôi","gv vp kt bep","mine"],["14","Hộp báo cáo nhận được","bgh","inbox"],["14","Tổng hợp toàn trường","bgh","school"]]],
    ["Quản trị", [["01","Tài khoản & phân quyền","bgh"],["02","Danh mục dùng chung","bgh vp","directory"],["03","Cấu hình vận hành","bgh"]]],
  ];
  const params = new URLSearchParams(location.search);
  const enc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" })[char]);
  function url(id, role, context = {}) {
    const query = new URLSearchParams({ ...(role ? { role } : {}), ...context }).toString();
    return `../mh-${id}/index.html${query ? "?" + query : ""}`;
  }
  function render(id, role, tab = "") {
    const groups = menu.map(([title, items]) => {
      const links = items.filter(([, , allowed]) => allowed.split(" ").includes(role));
      return links.length ? `<p class="nav-group">${enc(title)}</p>${links.map(([screen, label, , target]) => {
        if (screen === "07" && role === "gv") target = "mine";
        const current = screen === id && (!target || target === tab || (target === "directory" && ["school","classes"].includes(tab)));
        return `<a href="${enc(url(screen, role, target ? { tab: target } : {}))}" ${current ? 'aria-current="page"' : ""}>${enc(label)}</a>`;
      }).join("")}` : "";
    }).join("");
    return `<a href="../index.html" class="brand hub-link"><span class="brand-mark" aria-hidden="true">MN</span>Quản lý mầm non</a>
      <nav class="nav" aria-label="Điều hướng chính">${groups}</nav>`;
  }
  function paint(id, role, mobileId, tab) {
    const html = render(id, role, tab);
    document.getElementById("sidebar").innerHTML = html;
    document.getElementById(mobileId).innerHTML = html + '<div class="dialog-actions"><button type="button" data-close>Đóng menu</button></div>';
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
    ["Duyệt nhận trẻ hộ","2026-10-13","16:00","17:30"], ["Duyệt hủy lượt trả","2026-10-16","16:00","17:30"],
    ["Duyệt chuyên cần","2026-10-13","09:00","17:30"], ["Duyệt thực đơn","2026-10-16","07:00","17:30"],
  ].map(([right,until,start,end])=>({right,group:"A",from:"2026-10-12",until,start,end}));
  function staffUnavailable(person, day) {
    const change=staffChangeAt(readSession("staff-changes",[]),person,day);
    const account=readSession("accounts",[]).find(r=>r.staff===person);
    return account?.status==="Khóa" || ["Tạm nghỉ","Nghỉ việc"].includes(change?.type);
  }
  function hasGrant(right, group, day, time) {
    const account=readSession("accounts",[]).find(r=>r.staff===demoStaff);
    return !staffUnavailable(demoStaff,day) && (account?.grants ?? demoGrants).some(g=>
      !g.revoked && g.right===right && g.group===group && g.from<=day && day<=g.until && (!time||g.start<=time && time<g.end));
  }
  function childPlacement(id, day) {
    return readSession("child-moves",[]).filter(m=>m.subject.id===id&&m.status==="Đã duyệt"&&m.effective<=day)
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
  return { roles, url, params, enc, paint, readSession, writeSession, staffChangeAt, workingDays,
    demoStaff, demoGrants, staffUnavailable, hasGrant, childPlacement, tableAccess };
})();

