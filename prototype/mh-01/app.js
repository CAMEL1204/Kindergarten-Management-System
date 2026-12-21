
(() => {
  const { mount,row,field,action,reason,facts,card,note,date } = Demo;
  const permissions = ["Trực NV08","Đối chiếu CCCD","Duyệt nhận trẻ hộ","Duyệt hủy lượt trả","Duyệt chuyên cần","Duyệt thực đơn"];
  const permissionCodes = ["TRUC_NV08","DOI_CHIEU_CCCD","DUYET","DUYET_HUY_TRA","DUYET_CHUYEN_CAN","DUYET_THUC_DON"];
  const accounts = DemoNav.readSession("accounts-v2",[
    row("TK01","Nguyễn Ngọc Mai","Hoạt động",{ tab:"accounts", staff:"GV01", username:"gv01", summary:"Giáo viên · lớp A đến 14/10", grants:DemoNav.demoGrants }),
    row("TK02","Trần Thu Trang","Hoạt động",{ tab:"accounts", staff:"GV03", username:"gv03", summary:"Giáo viên · chủ nhiệm lớp A từ 15/10", grants:[],
      absence:"Nghỉ ngắn đã duyệt 16/10 (DN01). Tạm ngừng thao tác lớp A trong ngày.",
      change:"Tạm nghỉ từ 19/10/2026 theo BD01. Áp dụng khóa tại ngày hiệu lực." }),
    row("TK03","Lê Mỹ Hạnh","Khóa",{ tab:"accounts", staff:"VP01", username:"vp01", summary:"Văn phòng", grants:[], history:["12/10/2026 · Khóa theo biến động tạm nghỉ"] }),
  ]);
  const entries = [...accounts,...permissions.map((right,i)=>row("Q"+(i+1),right,"Có hiệu lực",{tab:"permissions",summary:"Cấp riêng theo thao tác"}))];
  const asOf = Scenario.clock("01")[0];
  const requestedDate=DemoNav.params.get("date");
  const days=[...new Set([asOf,"2026-10-16","2026-10-19","2026-10-30","2026-11-02",
    ...(/^\d{4}-\d{2}-\d{2}$/.test(requestedDate||"")?[requestedDate]:[])])].sort();
  const changes=DemoNav.readSession("staff-changes-v2",[]);
  const personnel=DemoNav.readSession("staff-directory-v2",[
    {id:"GV01",name:"Nguyễn Ngọc Mai",status:"Đang làm"},{id:"GV03",name:"Trần Thu Trang",status:"Đang làm"},
    {id:"GV04",name:"Đặng Minh Vân",status:"Đang làm"},{id:"GV05",name:Scenario.staff.GV05.name,status:"Đang làm"},{id:"VP01",name:"Lê Mỹ Hạnh",status:"Tạm nghỉ"},
  ]);
  let next=Math.max(...accounts.map(r=>Number(r.id.slice(2))));
  const employment=(id,day)=>DemoNav.staffChangeAt(changes,id,day);
  const forcedLock=(id,day)=>["Tạm nghỉ","Nghỉ việc"].includes(employment(id,day)?.type);
  const statusAt=(r,s)=>r.tab==="accounts"&&forcedLock(r.staff,s.date||asOf)?"Khóa":r.status;
  // Ngày nghỉ ngắn đã duyệt theo MH-07 (DN01 của GV03).
  const leaveDays={GV03:["2026-10-16"]};
  const add = (r) => action("Cấp quyền", (v) => {
    if (!v.from || !v.until || v.from > v.until || v.start >= v.end) return { error:"Kiểm tra khoảng ngày và giờ được cấp." };
    if ((leaveDays[r.staff]||[]).some(d=>d>=v.from&&d<=v.until)) return { error:"Khoảng cấp trùng ngày nghỉ ngắn đã duyệt của nhân sự này." };
    if (!permissions.includes(v.right) || !["A","B"].includes(v.group)) return { error:"Chọn quyền và lớp hợp lệ." };
    if (r.grants.some((g)=>!g.revoked && g.right === v.right && g.group === v.group && v.from <= g.until &&
        g.from <= v.until && v.start < g.end && g.start < v.end)) return { error:"Quyền này đã có ca cấp trùng." };
    r.grants.push(v);
  }, [field("right","Mã quyền",permissions[0],{choices:permissions.map((right,i)=>[right,permissionCodes[i]+" · "+right])}),field("group","Lớp","A",{choices:["A","B"]}),
    field("from","Từ ngày",asOf,{type:"date"}),field("until","Đến hết ngày","2026-10-16",{type:"date"}),
    field("start","Giờ bắt đầu","07:00",{type:"time"}),field("end","Giờ kết thúc","17:30",{type:"time"})]);
  mount({ id:"01",title:"Tài khoản & phân quyền",section:"Quản trị",roles:["bgh"],
    tabs:[["accounts","Tài khoản"],["permissions","Mã quyền · Tra cứu"]],records:entries,
    onApply:()=>DemoNav.writeSession("accounts-v2",entries.filter(r=>r.tab==="accounts")),
    contexts:[field("date","Ngày xem hiệu lực",asOf,{choices:days.map(d=>[d,date(d)])})],
    resolveRecord:rows=>rows.find(r=>r.tab==="accounts"&&r.staff===DemoNav.params.get("staff")),
    statusRow:statusAt,
    create:s=>{
      const candidates=personnel.filter(r=>(r.status==="Đang làm"||employment(r.id,s.date)?.type==="Quay lại")&&
        !forcedLock(r.id,s.date)&&!entries.some(a=>a.staff===r.id));
      if(s.tab!=="accounts"||!candidates.length)return;
      return action("Tạo tài khoản mẫu",v=>{
        const staff=candidates.find(r=>r.id===v.staff);
        const username=v.username?.trim().toLowerCase();
        if(!staff||!username||entries.some(r=>r.username===username||r.staff===staff.id))
          return {error:"Chọn nhân sự đủ điều kiện chưa có tài khoản và tên đăng nhập duy nhất."};
        entries.push(row("TK"+String(++next).padStart(2,"0"),staff.name,"Hoạt động",
          {tab:"accounts",staff:staff.id,username,summary:v.role,grants:[]}));
      },[field("staff","Nhân sự",candidates[0].id,{choices:candidates.map(r=>[r.id,r.name])}),
        field("username","Tên đăng nhập mẫu"),field("role","Vai trò","Giáo viên",{choices:["Giáo viên","Văn phòng","Bếp","Kế toán"]})]);
    },
    details:(r,s)=>r.tab==="permissions" ? card("Phạm vi",facts([["Quyền",r.name],["Cấp theo","Lớp, ca và thời hạn; mỗi quyền là một bản ghi"]])) :
      card("Nhân sự",facts([["Mã nhân sự",r.staff],["Tên đăng nhập mẫu",r.username],["Vai trò",r.summary],
        ["Biến động",employment(r.staff,s.date||asOf)?.type||r.change],["Hạn chế theo lịch",r.absence],
        ["Lý do khóa/mở gần nhất",r.lockReason]])) +
      (r.staff===DemoNav.demoStaff?note("GV01 là tài khoản dùng khi chọn vai trò được giao quyền ở MH-08, MH-09 và MH-10."):"")+
      (r.grants.map((g)=>card(g.right,facts([["Lớp",g.group],["Ngày hiệu lực",date(g.from)+" – "+date(g.until)],["Ca",g.start+"–"+g.end],
        ["Tình trạng",g.revoked ? "Thu hồi" : g.until < (s.date||asOf) ? "Hết hiệu lực" : g.from > (s.date||asOf) ? "Sắp áp dụng" : "Có hiệu lực"]]))).join("") ||
        note("Tài khoản chưa có quyền giao riêng.")),
    actions:(r,s)=>r.tab!=="accounts" ? [] : [
      ...(forcedLock(r.staff,s.date||asOf)?[]:r.status==="Hoạt động" ?
        [add(r),reason("Khóa tài khoản","Khóa",(v)=>{r.lockReason=v;})] :
        [reason("Mở tài khoản","Hoạt động",(v)=>{r.lockReason=v;})]),
      // Nhãn có khoảng ngày và ca để mỗi dòng cấp quyền là một nút riêng.
      ...r.grants.filter((g)=>!g.revoked).map((g)=>reason("Thu hồi · "+g.right+" · "+g.group+" · "+date(g.from)+"–"+date(g.until)+" · "+g.start+"–"+g.end,
        undefined,(v)=>{g.revoked=v;})),
    ],
  });
})();

