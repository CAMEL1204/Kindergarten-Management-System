
(() => {
  const { mount,row,field,action,transition,reason,facts,card,note,date } = Demo;
  const permissions = ["Trực NV08","Đối chiếu CCCD","Duyệt nhận trẻ hộ","Duyệt hủy lượt trả","Duyệt chuyên cần","Duyệt thực đơn"];
  const entries = [
    row("TK01","Nguyễn Ngọc Mai","Hoạt động",{ tab:"accounts", staff:"GV01", summary:"Giáo viên · lớp A", grants:[
      { right:"Trực NV08", group:"A", from:"2026-10-12", until:"2026-10-16", start:"07:00", end:"17:30" },
      { right:"Duyệt nhận trẻ hộ", group:"A", from:"2026-10-12", until:"2026-10-13", start:"16:00", end:"17:30" },
    ], absence:"Nghỉ ngắn đã duyệt 16/10. Tạm ngừng thao tác lớp A trong ngày." }),
    row("TK02","Trần Thu Trang","Hoạt động",{ tab:"accounts", staff:"GV03", summary:"Giáo viên · lớp A", grants:[],
      change:"Tạm nghỉ từ 19/10/2026 theo BD01. Áp dụng khóa tại ngày hiệu lực." }),
    row("TK03","Lê Mỹ Hạnh","Khóa",{ tab:"accounts", staff:"VP01", summary:"Văn phòng", grants:[], history:["12/10/2026 · Khóa theo biến động tạm nghỉ"] }),
    ...permissions.map((right, i)=>row("Q" + (i + 1),right,"Có hiệu lực",{ tab:"permissions", summary:"Cấp riêng theo thao tác" })),
  ];
  const asOf = "2026-10-13";
  const add = (r) => action("Cấp quyền", (v) => {
    if (v.from > v.until || v.start >= v.end) return { error:"Kiểm tra khoảng ngày và giờ được cấp." };
    if (!permissions.includes(v.right) || !["A","B"].includes(v.group)) return { error:"Chọn quyền và lớp hợp lệ." };
    if (r.grants.some((g)=>!g.revoked && g.right === v.right && g.group === v.group && v.from <= g.until &&
        g.from <= v.until && v.start < g.end && g.start < v.end)) return { error:"Quyền này đã có ca cấp trùng." };
    r.grants.push(v);
  }, [field("right","Quyền",permissions[0],{choices:permissions}),field("group","Lớp","A",{choices:["A","B"]}),
    field("from","Từ ngày",asOf,{type:"date"}),field("until","Đến hết ngày","2026-10-16",{type:"date"}),
    field("start","Giờ bắt đầu","07:00",{type:"time"}),field("end","Giờ kết thúc","17:30",{type:"time"})]);
  mount({ id:"01",title:"Tài khoản & phân quyền",section:"Quản trị",roles:["bgh"],
    tabs:[["accounts","Tài khoản"],["permissions","Danh mục quyền"]],records:entries,
    details:r=>r.tab==="permissions" ? card("Phạm vi",facts([["Quyền",r.name],["Cấp theo","Lớp, ca và thời hạn; mỗi quyền là một bản ghi"]])) :
      card("Nhân sự",facts([["Mã nhân sự",r.staff],["Vai trò",r.summary],["Biến động",r.change],["Hạn chế theo lịch",r.absence],
        ["Lý do khóa/mở gần nhất",r.lockReason]])) +
      (r.grants.map((g)=>card(g.right,facts([["Lớp",g.group],["Ngày hiệu lực",date(g.from)+" – "+date(g.until)],["Ca",g.start+"–"+g.end],
        ["Tình trạng",g.revoked ? "Thu hồi" : g.until < asOf ? "Hết hiệu lực" : g.from > asOf ? "Sắp áp dụng" : "Có hiệu lực"]]))).join("") ||
        note("Tài khoản chưa có quyền giao riêng.")),
    actions:r=>r.tab!=="accounts" ? [] : [
      ...(r.status==="Hoạt động" ? [add(r),reason("Khóa tài khoản","Khóa",(v)=>{r.lockReason=v;})] :
        [reason("Mở tài khoản","Hoạt động",(v)=>{r.lockReason=v;})]),
      ...r.grants.filter((g)=>!g.revoked).map((g)=>reason("Thu hồi · "+g.right+" · "+g.group+" · "+g.start,undefined,(v)=>{g.revoked=v;})),
    ],
  });
})();

