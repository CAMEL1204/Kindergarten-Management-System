
(() => {
  const { mount,row,field,action,reason,facts,card,note,date } = Demo;
  const S = Scenario;
  const permissions = ["Trực NV08","Đối chiếu CCCD","Duyệt nhận trẻ hộ","Duyệt hủy lượt trả","Duyệt chuyên cần","Duyệt thực đơn"];
  const grant = (right, group, from, until, start, end) => ({ right, group, from, until, start, end });
  const entries = [
    row("TK01",S.staff.GV01.name,"Hoạt động",{ tab:"accounts", staff:"GV01", summary:"Giáo viên · chủ nhiệm lớp A", grants:[], leave:["2026-10-16"],
      absence:"Nghỉ ngắn đã duyệt 16/10 (DN01). Tạm ngừng thao tác lớp A trong ngày." }),
    row("TK02",S.staff.GV03.name,"Hoạt động",{ tab:"accounts", staff:"GV03", summary:"Giáo viên · lớp A ca chiều", grants:[], leave:[],
      change:"Tạm nghỉ 19/10–30/10/2026 theo BD01 đã xác nhận. Khóa từ 19/10, mở lại từ 02/11." }),
    row("TK03",S.staff.VP01.name,"Khóa",{ tab:"accounts", staff:"VP01", summary:"Văn phòng", grants:[], leave:[], history:["12/10/2026 · Khóa theo biến động tạm nghỉ"] }),
    row("TK04",S.staff.NV01.name,"Hoạt động",{ tab:"accounts", staff:"NV01", summary:"Nhân viên trực", leave:[], grants:[
      grant("Trực NV08","A","2026-10-12","2026-10-16","07:00","17:30"),
    ] }),
    row("TK05",S.staff.TT01.name,"Hoạt động",{ tab:"accounts", staff:"TT01", summary:"Tổ trưởng chuyên môn", leave:[], grants:[
      grant("Duyệt nhận trẻ hộ","A","2026-10-12","2026-10-16","16:00","17:30"),
      grant("Duyệt hủy lượt trả","A","2026-10-12","2026-10-16","16:00","17:30"),
      grant("Duyệt chuyên cần","A","2026-10-12","2026-10-13","07:00","17:30"),
    ] }),
    ...permissions.map((right, i)=>row("Q" + (i + 1),right,"Có hiệu lực",{ tab:"permissions", summary:"Cấp riêng theo thao tác" })),
  ];
  const asOf = S.clock("01")[0];
  const span = (g) => date(g.from)+"–"+date(g.until);
  const add = (r) => action("Cấp quyền", (v) => {
    if (!v.from || !v.until || v.from > v.until || v.start >= v.end) return { error:"Kiểm tra khoảng ngày và giờ được cấp." };
    if (v.until < asOf) return { error:"Không cấp quyền cho khoảng ngày đã qua." };
    if (!permissions.includes(v.right) || !Object.hasOwn(S.classes, v.group)) return { error:"Chọn quyền và lớp hợp lệ." };
    if (r.leave.some((day)=>day >= v.from && day <= v.until)) return { error:"Khoảng cấp trùng ngày nghỉ ngắn đã duyệt của nhân sự này." };
    if (r.grants.some((g)=>!g.revoked && g.right === v.right && g.group === v.group && v.from <= g.until &&
        g.from <= v.until && v.start < g.end && g.start < v.end)) return { error:"Quyền này đã có ca cấp trùng." };
    r.grants.push(v);
  }, [field("right","Quyền",permissions[0],{choices:permissions}),field("group","Lớp","A",{choices:Object.keys(S.classes)}),
    field("from","Từ ngày",asOf,{type:"date"}),field("until","Đến hết ngày","2026-10-16",{type:"date"}),
    field("start","Giờ bắt đầu","07:00",{type:"time"}),field("end","Giờ kết thúc","17:30",{type:"time"})]);
  mount({ id:"01",title:"Tài khoản & phân quyền",section:"Quản trị",roles:["bgh"],
    tabs:[["accounts","Tài khoản"],["permissions","Danh mục quyền"]],records:entries,
    details:r=>r.tab==="permissions" ? card("Phạm vi",facts([["Quyền",r.name],["Cấp theo","Lớp, ca và thời hạn; mỗi quyền là một bản ghi"]])) :
      card("Nhân sự",facts([["Mã nhân sự",r.staff],["Vai trò",r.summary],["Biến động",r.change],["Hạn chế theo lịch",r.absence],
        ["Lý do khóa/mở gần nhất",r.lockReason]])) +
      (r.grants.map((g)=>card(g.right,facts([["Lớp",g.group],["Ngày hiệu lực",span(g)],["Ca",g.start+"–"+g.end],
        ["Tình trạng",g.revoked ? "Thu hồi" : g.until < asOf ? "Hết hiệu lực" : g.from > asOf ? "Sắp áp dụng" : "Có hiệu lực"]]))).join("") ||
        note("Tài khoản chưa có quyền giao riêng.")),
    actions:r=>r.tab!=="accounts" ? [] : [
      ...(r.status==="Hoạt động" ? [add(r),reason("Khóa tài khoản","Khóa",(v)=>{r.lockReason=v;})] :
        [reason("Mở tài khoản","Hoạt động",(v)=>{r.lockReason=v;})]),
      ...r.grants.filter((g)=>!g.revoked && g.until >= asOf)
        .map((g)=>reason("Thu hồi · "+g.right+" · "+g.group+" · "+span(g)+" · "+g.start+"–"+g.end,undefined,(v)=>{g.revoked=v;})),
    ],
  });
})();
