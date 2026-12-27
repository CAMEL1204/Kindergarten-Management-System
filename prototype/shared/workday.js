"use strict";

// Dùng lại các API đã lọc quyền của từng màn hình. Chỉ lưu mã tham chiếu trong phiên.
window.Workday = (() => {
  const topics = {
    "01":"Tài khoản và phân quyền", "02":"Danh mục và biểu phí", "03":"Cài đặt ngày học",
    "04":"Hồ sơ trẻ", "05":"Xếp lớp", "06":"Hồ sơ nhân sự", "07":"Lịch dạy và phân công",
    "08":"Đón và trả trẻ", "09":"Điểm danh", "10":"Thực đơn tuần", "11":"Suất ăn trong ngày",
    "12":"Bảng thu học phí", "13":"Thu học phí và công nợ", "14":"Báo cáo",
  };
  const escape = value => String(value ?? "").replace(/[&<>"']/g, c =>
    ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
  const normalize = value => String(value).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replaceAll("đ","d").trim();
  const minutes = time => Number(time.slice(0,2))*60 + Number(time.slice(3,5));
  const amount = n => new Intl.NumberFormat("vi-VN").format(n) + " ₫";
  const rows = (data,key) => data?.panels.find(p => p.key === key)?.rows || [];
  const schedule = (data,key) => data?.panels.find(p => p.key === key)?.schedule || [];
  const teacher = role => role.startsWith("gv");
  const historyKey = "kms-recent";
  const reset = () => sessionStorage.removeItem(historyKey);
  const read = () => {
    try { const list = JSON.parse(sessionStorage.getItem(historyKey)); return Array.isArray(list) ? list : []; }
    catch { return []; }
  };

  function tasks(role,views,day,time) {
    const list = [];
    const add = (screen, tab, title, note, label, priority=1, extra={}) => {
      if (views[screen]) list.push({screen,tab,title,note,label,priority,extra});
    };
    const count = (screen,tab,txt,link,filter=()=>true,extra={}) => {
      const n = rows(views[screen],tab).filter(filter).length;
      if (n) add(screen,tab, n+" "+txt,topics[screen],link,1,extra);
    };
    const due = (limit,screen,tab,title,label,extra) => {
      if (!limit) return;
      const left = minutes(limit)-minutes(time);
      const note = left > 0 ? (left <= 15 ? "Còn " + left + " phút" : "Từ " + limit) :
        left === 0 ? "Đến giờ · " + limit : "Đã qua mốc " + limit;
      add(screen,tab,title,note,label,left <= 15 ? 0 : 2,extra);
    };
    if (teacher(role) || role === "truc") {
      const roster = rows(views["08"],"roster");
      const arrived = roster.filter(r => r.trang_thai === "Đã đón");
      const waiting = roster.filter(r => !r.bao_nghi && r.trang_thai === "Chưa đón");
      const late = rows(views["08"],"late_pickup").length;
      if (waiting.length) add("08","checkin",waiting.length+" trẻ chưa ghi đón",
        "Kiểm tra lượt đón hoặc báo nghỉ","Xem danh sách",1,{waiting:"1"});
      const classes = schedule(views["09"],"attendance");
      for (const c of classes) {
        if (!c.trang_thai || c.trang_thai === "Mở")
          due(c.khoa_ngay,"09","attendance","Chốt điểm danh lớp "+c.ma,"Rà danh sách",{group:c._lop});
        const present = arrived.filter(r=>r.lop===c.ma).length;
        if (present) add("08","checkout",present+" trẻ còn ở lớp "+c.ma,
          c.tra_den ? "Giờ trả trẻ "+c.tra_tu+" – "+c.tra_den : "Kiểm tra người nhận", "Trả trẻ",
          c.tra_den && minutes(c.tra_den)-minutes(time)<=15 ? 0 : 1,{group:c._lop});
      }
      if (!classes.length && arrived.length) add("08","checkout",arrived.length+" trẻ còn ở lớp","Kiểm tra người nhận","Trả trẻ");
      if (late) add("08","late_pickup",late+" trẻ chưa về sau giờ trả","Kiểm tra người trông và phương án đón","Kiểm tra",0);
      count("08","requests","yêu cầu nhận hộ cần xác minh","Kiểm tra",r=>r.trang_thai==="Chờ xác minh");
      count("09","attendance","trẻ cần xác minh điểm danh","Đối chiếu",r=>r.trang_thai_dong==="Hiệu lực" && r.ket_qua==="Chờ xác minh");
    }
    if (teacher(role) || role==="bep") {
      for (const c of schedule(views["11"],"meals")) {
        if (c.bang_chot) continue;
        due(c.moc_chot,"11","batches",(role==="bep" ? "Chờ chốt" : "Chốt suất")+" bữa "+c.ten_bua.toLowerCase()+" · lớp "+c.ma,
          "Xem suất ăn",{group:c._lop});
      }
      const deliveries = rows(views["11"],"pending");
      if (role==="bep") {
        const batches = rows(views["11"],"batches").filter(b=>!deliveries.some(r=>r.id===b.id) &&
          !rows(views["11"],"delivery").some(r=>r.bangChot===b.id));
        if (batches.length) add("11","batches",batches.reduce((n,r)=>n+r.can_giao,0)+" suất chưa giao",
          batches.length+" bảng đã chốt","Xem bảng giao",0);
        count("11","adjust","đề nghị điều chỉnh suất ăn","Xác nhận",r=>r.trang_thai==="Chờ xác nhận");
        count("10","menu","thực đơn nháp","Tiếp tục lập",r=>r.trang_thai==="Nháp");
      } else if (deliveries.length) add("11","batches",deliveries.length+" lượt bếp đã giao","Đối chiếu số suất thực nhận","Kiểm tra",0);
    }
    if (role==="vp") {
      count("04","children","hồ sơ thiếu giấy tờ","Bổ sung",r=>r.con_thieu,{flag:"papers"});
      count("04","intakes","hồ sơ tiếp nhận nháp","Hoàn tất",r=>r.trang_thai==="Nháp",{state:"Nháp"});
      count("05","unassigned","trẻ chờ xếp lớp","Xếp lớp");
      count("06","staff_follow_up","giấy tờ nhân sự cần xử lý","Kiểm tra");
      const gaps=rows(views["07"],"staffing_warnings").length;
      if (gaps) add("07","staffing_warnings",gaps+" lớp cần bổ sung giáo viên","Kiểm tra lịch dạy","Phân công",0);
    }
    if (role==="kt") {
      const debts=rows(views["13"],"debts").filter(r=>r.con_no>0 && r.loai!=="Miễn giảm" && r.luc_phat_hanh && r.luc_phat_hanh<=day+" "+time);
      const overdue=debts.filter(r=>r.han_nop && r.han_nop<day).length;
      if (debts.length) add("13","debts",amount(debts.reduce((n,r)=>n+r.con_no,0))+" còn phải thu",
        debts.length+" khoản · "+overdue+" quá hạn","Xem công nợ",overdue ? 0 : 1,{period:"*",outstanding:"1"});
      count("13","overdue","bảng quá hạn chưa nhắc","Nhắc nợ",r=>r.trang_thai==="Chưa nhắc",{state:"Chưa nhắc"});
      count("12","bill","bảng thu nháp","Đối soát",r=>r.trang_thai==="Nháp",{period:"*",state:"Nháp"});
      count("12","bill","bảng đã duyệt chờ phát hành","Kiểm tra",r=>r.trang_thai==="Đã duyệt",{period:"*",state:"Đã duyệt"});
      count("13","finance_follow_up","khoản cần đối chiếu","Kiểm tra");
    }
    if (["deputy","bgh"].includes(role)) {
      const gaps=rows(views["07"],"staffing_warnings").length;
      if(gaps) add("07","staffing_warnings",gaps+" lớp cần bổ sung giáo viên","Kiểm tra lịch dạy","Xem lịch",0);
      const plans=rows(views["14"],"report_plan").filter(r=>r.trang_thai==="Quá hạn chưa gửi");
      if(plans.length) add("14","school",plans.length+" báo cáo quá hạn chưa gửi","Đối chiếu kế hoạch báo cáo","Xem kế hoạch",0,{month:plans[0].ky});
    }
    const latest=new Map();
    for (const r of rows(views["14"],"mine")) if (!latest.has(r.ma)||latest.get(r.ma).so_phien<r.so_phien) latest.set(r.ma,r);
    for (const r of latest.values()) if (["Nháp","Yêu cầu bổ sung","Cần cập nhật"].includes(r.trang_thai))
      add("14","mine",r.ten_bao_cao+" · "+r.ma,r.trang_thai+(r.han_rieng ? " · Hạn "+DemoNav.fromISO(r.han_rieng) : ""),
        "Mở báo cáo",r.han_rieng && r.han_rieng<=day ? 0 : 1,{record:r.id,detail:"1"});
    return list.sort((a,b)=>a.priority-b.priority);
  }


  function mount({demo,role,day,time,api,host,hub=false}) {
    const allowed = id => demo.screens[id]?.roles.includes(role);
    const screens = demo.menuGroups.flatMap(([,ids])=>ids).filter(allowed);
    const preferred = teacher(role) ? ["08","09","11","04"] : ({
      kt:["13","12","02","14"],bep:["11","10","14"],vp:["04","05","06","07"],
      bgh:["14","07","12","01"],deputy:["14","07","12","04"],
    })[role] || [];
    const shortcuts = [...new Set([...preferred.filter(allowed),...screens])].slice(0,4);
    const scope = JSON.stringify([demo.username,role,day]);
    const recent = () => read().filter(r => r.scope===scope && allowed(r.screen));
    const link = (screen,params={}) => "/mh-"+screen+"/index.html?"+new URLSearchParams({role,...params});
    const anchor = (href,body,cls="") => '<a class="'+cls+'" href="'+escape(href)+'">'+body+'</a>';
    const historyTitle = (screen,tab) => ({children:"Hồ sơ trẻ",staff:"Hồ sơ nhân sự",intakes:"Tiếp nhận",
      debts:"Công nợ",receipts:"Biên lai",batches:"Bảng chốt",checkout:"Trả trẻ",checkin:"Đón trẻ",
      adjustments:"Điều chỉnh",mine:"Báo cáo",bill:"Bảng thu"})[tab] || topics[screen];
    function remember(screen,tab,id,action="Đã xem",period="") {
      if (!allowed(screen) || !tab) return;
      const ref = {scope,screen,tab,id:id??null,action,period,at:Date.now()};
      const rest = read().filter(r=>r.scope!==scope || r.screen!==screen || r.tab!==tab || r.id!==ref.id);
      try { sessionStorage.setItem(historyKey,JSON.stringify([ref,...rest].slice(0,30))); } catch { /* bộ nhớ trình duyệt bị tắt */ }
    }
    function snapshot(views,queue) {
      const entries=[];
      const add=(id,title,value,tab,extra={})=>{
        if (views[id]) entries.push(anchor(link(id,{tab,...extra}),
          '<span>'+escape(title)+'</span><strong>'+escape(value)+'</strong>',"wd-figure"));
      };
      if (teacher(role) || role==="truc") {
        const roster=rows(views["08"],"roster");
        add("08","Sĩ số trong ngày",roster.length,"checkin");
        add("08","Đang ở lớp",roster.filter(r=>r.trang_thai==="Đã đón").length,"checkout",{state:"Đã đón"});
        add("08","Đã về",roster.filter(r=>r.trang_thai==="Đã trả").length,"checkout",{state:"Đã trả"});
        add("09","Lớp đã chốt điểm danh",schedule(views["09"],"attendance").filter(r=>r.luc_khoa_ngay).length,"attendance");
      } else if (role==="vp") {
        add("04","Hồ sơ trẻ",rows(views["04"],"children").length,"children");
        add("05","Trẻ chờ xếp lớp",rows(views["05"],"unassigned").length,"unassigned");
        add("06","Nhân sự",rows(views["06"],"staff").length,"staff");
        add("07","Lớp cần bổ sung giáo viên",rows(views["07"],"staffing_warnings").length,"staffing_warnings");
      } else if (role==="kt") {
        const debts=rows(views["13"],"debts").filter(r=>r.luc_phat_hanh && r.luc_phat_hanh<=day+" "+time && r.loai!=="Miễn giảm");
        add("13","Phải thu các kỳ",amount(debts.reduce((n,r)=>n+r.phai_thu,0)),"debts",{period:"*"});
        add("13","Còn nợ các kỳ",amount(debts.reduce((n,r)=>n+r.con_no,0)),"debts",{period:"*",outstanding:"1"});
        add("12","Bảng thu nháp",rows(views["12"],"bill").filter(r=>r.trang_thai==="Nháp").length,"bill",{period:"*",state:"Nháp"});
      } else if (role==="bep") {
        add("11","Suất đã chốt",rows(views["11"],"batches").reduce((n,r)=>n+r.can_giao,0),"batches");
        add("11","Bảng chờ lớp nhận",rows(views["11"],"pending").length,"batches",{state:"Đang giao"});
        add("11","Bảng đã nhận",rows(views["11"],"delivery").length,"batches",{state:"Đã nhận"});
      } else if (["bgh","deputy"].includes(role)) {
        add("07","Lớp hoạt động",rows(views["07"],"staffing_coverage").length,"schedule");
        add("07","Lớp thiếu giáo viên",rows(views["07"],"staffing_warnings").length,"staffing_warnings");
        add("14","Báo cáo chờ duyệt",queue.items.filter(q=>q.screen==="14").reduce((n,r)=>n+r.count,0),"decision_queue");
      }
      return entries.join("");
    }
    async function fetchViews(ids) {
      const views = {};
      const failures = [];
      await Promise.all([...new Set(ids.filter(allowed))].map(async id=>{
        try {
          const data=await api("/api/screens/"+id);
          if (data.actor!==role) throw Error();
          views[id]=data;
        } catch { failures.push(id); }
      }));
      return {views,failures};
    }
    const recordName = row => row.ho_ten || row.ten_bao_cao || row.so_bien_lai || row.ten_dang_nhap ||
      (row.bua && row.lop ? "Lớp "+row.lop+" · "+row.bua : row.ma || row.ten || "");
    const destination = (screen,tab,id,period) => link(screen,{tab,...(id!=null?{record:id,detail:"1"}:{}),...(period?{period}:{})});
    function historyHTML(views) {
      const items = recent().flatMap(r=>{
        const panel = views[r.screen]?.panels.find(p=>p.key===({fees:'catalog',checkin:'roster',checkout:'roster'}[r.tab]||r.tab));
        if (!panel && !["decision_queue","checkin","checkout","fees"].includes(r.tab)) return [];
        const row = panel?.rows.find(row=>row.id===r.id);
        if (r.id!=null && !row) return [];
        const name = row && recordName(row);
        const text = historyTitle(r.screen,r.tab);
        const elapsed=Math.max(0,Math.floor((Date.now()-r.at)/60000));
        return [anchor(destination(r.screen,r.tab,r.id,r.period),
          '<strong>'+escape(name || text)+'</strong><small>'+escape([r.action,name ? text : "",
            elapsed ? elapsed<60 ? elapsed+" phút trước" : Math.floor(elapsed/60)+" giờ trước" : "Vừa xong"].filter(Boolean).join(" · "))+'</small>',"wd-recent")];
      }).slice(0,7);
      return items.join("") || '<p class="wd-empty">Hồ sơ bạn mở hoặc cập nhật trong phiên này sẽ xuất hiện ở đây.</p>';
    }

    const dialog=document.createElement("dialog");
    dialog.className="wd-dialog";
    dialog.setAttribute("aria-labelledby","wd-title");
    dialog.innerHTML='<header><h2 id="wd-title"></h2><button type="button" aria-label="Đóng cửa sổ">×</button></header>'+
      '<input type="search" aria-label="Tìm nhanh" placeholder="Tên trẻ, mã hồ sơ, tên phụ huynh, số điện thoại…" autocomplete="off">'+
      '<div class="wd-results" aria-live="polite"></div>';
    document.body.append(dialog);
    const input=dialog.querySelector("input"), output=dialog.querySelector(".wd-results");
    const close=dialog.querySelector("button");
    close.onclick=()=>dialog.close();
    let request=0, disposed=false;
    const sections = {
      "01":["accounts"],"02":["classes","catalog","waivers"],"03":["config"],"04":["children","intakes"],
      "05":["unassigned","roster"],"06":["staff"],"07":["schedule"],"08":["roster","requests"],
      "09":["attendance"],"10":["menu","meals"],"11":["batches"],"12":["bill"],"13":["debts","receipts"],"14":["mine","inbox"],
    };
    function searchHTML(views) {
      const raw=normalize(input.value);
      const query=/^[0-9 .+-]+$/.test(raw) ? raw.replace(/\D/g,"") : raw;
      const menu=screens.filter(id=>normalize(topics[id]+" "+demo.screens[id].menuLabel+" mh-"+id).includes(query))
        .map(id=>anchor(link(id),escape(topics[id]),"wd-shortcut")).join("");
      if (!query) return '<h3>Đi đến</h3><div class="wd-shortcuts">'+menu+'</div>';
      const results=[];
      for (const id of screens) {
        const data=views[id];
        if (!data) continue;
        const parents=new Map();
        if(id==="04") for (const p of rows(data,"guardians")) {
          const text=(parents.get(p.tre)||"")+" "+p.ho_ten+" "+(p.sdt||"").replace(/\D/g,"");
          parents.set(p.tre,text);
        }
        for (const key of sections[id]) {
          const panel=data.panels.find(p=>p.key===key);
          if (!panel || (id==="04" && teacher(role) && key==="intakes")) continue;
          for (const r of panel.rows) {
            if (r.id==null || (key==="attendance" && r.trang_thai_dong!=="Hiệu lực")) continue;
            if (key==="debts" && (!r.luc_phat_hanh || r.luc_phat_hanh>day+" "+time || r.loai==="Miễn giảm")) continue;
            const guardian=key==="children" ? parents.get(r.id) : "";
            const label=key==="meals" ? r.mon : key==="menu" ? "Tuần "+DemoNav.fromISO(r.tuan)+" · Phiên "+r.phien :
              recordName(r) || r.gia_tri || r.tuan || panel.title;
            const fields=[label,r.ma,r.ma_tre,r.ten_dang_nhap,r.lop,r.so_bien_lai,r.mon,r.ky,r.loai,r.bua,r.tuan,r.chuc_danh,guardian].filter(Boolean);
            if (!normalize(fields.join(" ")).includes(query)) continue;
            let tab=key;
            if (key==="catalog" && r.loai==="Biểu phí") tab="fees";
            let dest=destination(id,tab,r.id,r.ky);
            if (id==="08" && key==="roster" && (teacher(role)||role==="truc"))
              dest=link(id,{tab:r.trang_thai==="Đã đón" ? "checkout":"checkin",child:r.ma});
            const subtitle=[topics[id],panel.title,r.ma,r.lop && "Lớp "+r.lop,r.ky,r.loai,r.so_bien_lai].filter(Boolean);
            if (results.length>=40) break;
            results.push(anchor(dest,"<strong>"+escape(label)+"</strong><small>"+escape([...new Set(subtitle)].join(" · "))+"</small>","wd-recent"));
          }
        }
      }
      return (menu ? '<div class="wd-shortcuts">'+menu+'</div>' : "") + results.slice(0,40).join("") +
        (results.length>=40 ? '<p class="wd-empty">Đang hiện 40 kết quả đầu. Nhập thêm từ khóa để thu hẹp.</p>' :
          !menu && !results.length ? '<p class="wd-empty">Không tìm thấy trong phạm vi của bạn. Thử tên không dấu hoặc mã trẻ.</p>' : "");
    }
    async function open(mode) {
      const current=++request;
      const search=mode==="search";
      dialog.querySelector("h2").textContent=search ? "Tìm nhanh" : mode==="recent" ? "Gần đây" : "Nhắc việc";
      input.hidden=!search;
      input.value="";
      output.innerHTML=search ? searchHTML({}) : '<p class="wd-empty">Đang tải…</p>';
      if (!dialog.open) dialog.showModal();
      (search ? input : close).focus();
      input.oninput=()=>{output.textContent="Đang tìm…";};
      if (mode==="alerts") {
        output.innerHTML=latestAlerts || '<p class="wd-empty">Đang kiểm tra…</p>';
        await refresh();
        if (current===request) output.innerHTML=latestAlerts;
        return;
      }
      const {views,failures}=await fetchViews(search?screens:recent().map(r=>r.screen));
      if (current!==request || disposed) return;
      const render=()=>{
        output.innerHTML=(search?searchHTML(views):historyHTML(views))+
          (failures.length ? '<p class="wd-empty">Một số danh sách chưa tải được. Hãy mở lại để thử lại.</p>' : "");
      };
      input.oninput=render;
      render();
    }
    dialog.onclose=()=>{request++;input.oninput=null;input.value="";output.replaceChildren();};
    dialog.onkeydown=e=>{
      const links=[...output.querySelectorAll("a")];
      if (!links.length) return;
      if (e.key==="Enter" && e.target===input) {e.preventDefault();links[0].click();}
      else if (["ArrowDown","ArrowUp"].includes(e.key)) {
        e.preventDefault();
        const i=links.indexOf(document.activeElement);
        if (e.key==="ArrowUp" && i===0 && !input.hidden) input.focus();
        else links[(i+(e.key==="ArrowDown"?1:-1)+links.length)%links.length].focus();
      }
    };
    const onKey=e=>{
      if (!(e.ctrlKey||e.metaKey) || e.key.toLowerCase()!=="k" || document.querySelector("dialog[open]:not(.wd-dialog)")) return;
      e.preventDefault();open("search");
    };
    document.addEventListener("keydown",onKey);
    const home="/index.html?"+new URLSearchParams({hub:"1",role});
    host.innerHTML=(hub?"":anchor(home,"Việc hôm nay","wd-home"))+
      '<button data-wd="search"><i aria-hidden="true"></i>Tìm nhanh <kbd>Ctrl K</kbd></button>'+
      '<button data-wd="recent">Gần đây</button><button data-wd="alerts">Nhắc việc <span hidden></span></button>';
    host.querySelectorAll("button").forEach(button=>button.onclick=()=>open(button.dataset.wd));
    const badge=host.querySelector("[data-wd=alerts] span");
    let latestAlerts="",version=0;
    const viewIds = teacher(role) ? ["08","09","11","14"] : ({
      vp:["04","05","06","07","14"],kt:["12","13","14"],bep:["10","11","14"],
      truc:["08"],bgh:["07","14"],deputy:["07","14"],
    })[role] || [];
    async function refresh() {
      const current=++version;
      try {
        const clock=await api("/api/demo");
        day=clock.businessDate;
        time=clock.businessTime;
        if (!Object.hasOwn(clock.roles,role)) throw Error();
        const [{views,failures},queue]=await Promise.all([
          fetchViews([...viewIds,...(hub?recent().map(r=>r.screen):[])]),api("/api/inbox")
        ]);
        if (current!==version || disposed) return;
        const work=tasks(role,views,day,time);
        const items=work.map(t=>anchor(link(t.screen,{tab:t.tab,...t.extra}),
          '<div><strong>'+escape(t.title)+'</strong><small>'+escape(t.note)+'</small></div><b>'+escape(t.label)+'</b>',
          "wd-task priority-"+t.priority)).join("");
        const approvals=queue.items.map(r=>anchor(link(r.screen,{tab:r.tab,pending:"1",period:"*"}),
          '<strong>'+escape(r.label)+'</strong>'+(r.due ? '<small>Cần quyết định trước ngày '+DemoNav.fromISO(r.due)+'</small>' : "")+
          '<b>'+r.count+'</b>',"wd-task priority-1")).join("");
        const warning=failures.length ? '<p class="notice">Chưa tải được '+escape(failures.map(id=>topics[id]).join(", "))+
          '. Hãy làm mới để kiểm tra.</p>' : "";
        const empty='<p class="wd-empty">Chưa có việc cần nhắc trong phạm vi của bạn.</p>';
        latestAlerts=warning+(items+approvals || empty);
        badge.textContent=work.length+queue.items.length;
        badge.hidden=badge.textContent==="0";
        if (hub) {
          document.getElementById("wd-tasks").innerHTML=warning+(items || (approvals ? '<p class="wd-empty">Xem các hồ sơ cần duyệt bên dưới.</p>' : empty));
          document.getElementById("wd-recent").innerHTML=historyHTML(views);
          document.getElementById("wd-time").textContent=DemoNav.fromISO(day)+" · "+time;
          document.getElementById("wd-count").textContent=work.length+" nhóm việc";
          document.getElementById("wd-stats").innerHTML=snapshot(views,queue);
          document.getElementById("wd-shortcuts").innerHTML=shortcuts.map(id=>anchor(link(id),escape(topics[id]),"wd-shortcut")).join("");
          if (host.onQueue) host.onQueue(queue);
        }
      } catch {
        latestAlerts='<p class="notice">Không tải được nhắc việc. Kiểm tra kết nối và đăng nhập lại nếu phiên đã hết hạn.</p>';
        badge.hidden=true;
        if (hub && !disposed) {
          document.getElementById("wd-stats").replaceChildren();
          document.getElementById("approval-queue").hidden=true;
          document.getElementById("wd-tasks").innerHTML=latestAlerts;
          document.getElementById("wd-recent").replaceChildren();
        }
      }
    }
    window.addEventListener("pageshow",e=>{if(e.persisted && !disposed) location.reload();});
    const tick=()=>{if(!document.hidden && !disposed) refresh();};
    const timer=setInterval(tick,60000);
    document.addEventListener("visibilitychange",tick);
    function destroy(){
      disposed=true;clearInterval(timer);dialog.remove();
      document.removeEventListener("keydown",onKey);
      document.removeEventListener("visibilitychange",tick);
    }
    return {remember,refresh,destroy};
  }
  return {mount,reset,topics};
})();
