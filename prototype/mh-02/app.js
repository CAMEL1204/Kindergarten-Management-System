
(() => {
  const {mount,row,field,action,transition,reason,facts,card,date,month,money} = Demo;
  const S = Scenario;
  const asOf = S.clock("02")[0];
  const sizeA = S.members("A", asOf).length, sizeB = S.members("B", asOf).length;
  const waiverRow = (w) => row(w.id,"Miễn giảm · "+w.child+" "+S.name(w.child),w.status,{tab:"fees",v:1,from:w.from,until:w.until,value:String(w.percent),
    unit:"%",scope:"Đơn miễn giảm",owner:"kt",summary:w.percent+"% học phí · từ kỳ "+month(w.from)+(w.until?" đến hết kỳ "+month(minusMonth(w.until)):"")});
  function minusMonth(value){const [y,m]=value.split("-").map(Number);return new Date(Date.UTC(y,m-2,1)).toISOString().slice(0,7);}
  const plusMonth=(value)=>{const [y,m]=value.split("-").map(Number);return new Date(Date.UTC(y,m,1)).toISOString().slice(0,7);};
  const list = [
    row("DM01","Lịch nghỉ học kỳ I","Đang áp dụng",{tab:"school",v:1,from:"2026-09-01",until:"2027-01-01",value:"12/10 vẫn tổ chức học",scope:"Lịch trường",summary:"Phiên 1 · gắn với các ngày đã ghi nhận"}),
    row("DM02","Báo cáo biến động sĩ số lớp","Nháp",{tab:"school",v:2,from:"2026-11-01",value:"Văn phòng · theo tháng · hạn ngày 03 · đầu/tăng/giảm/cuối kỳ",scope:"Loại báo cáo",owner:"bgh"}),
    row("LOP-A",S.classes.A.label+" · "+S.classes.A.age,"Đang áp dụng",{tab:"classes",v:1,from:"2026-08-01",value:String(S.classes.A.target),scope:"Chỉ tiêu",
      summary:"Chỉ tiêu "+S.classes.A.target+" · trần "+S.classes.A.cap+" · sĩ số "+sizeA}),
    row("LOP-B",S.classes.B.label+" · "+S.classes.B.age,"Chờ duyệt",{tab:"classes",v:2,from:"2026-10-19",value:"28",scope:"Chỉ tiêu",owner:"vp",
      summary:"Đề nghị chỉ tiêu "+S.classes.B.target+" → 28 · trần "+S.classes.B.cap+" · sĩ số "+sizeB}),
    row("BP01","Học phí tiêu chuẩn","Đang áp dụng",{tab:"fees",v:1,from:S.fees.from,value:String(S.fees.tuition),scope:"Biểu phí đã dùng"}),
    ...S.waivers.map(waiverRow),
    row("DM03","Lịch hè cũ","Hết hiệu lực",{tab:"school",v:1,from:"2026-06-01",until:"2026-09-01",value:"Kết thúc 31/08",scope:"Lịch trường"}),
  ];
  // Hai tài khoản BGH mẫu để tách người lập và người duyệt (theo bản TV1).
  const accounts={"bgh-a":"BGH · Tài khoản A","bgh-b":"BGH · Tài khoản B"};
  const actor=s=>s.role==="bgh"?s.account||"bgh-a":s.role;
  const author=r=>r.ownerAccount||(r.owner==="bgh"?"bgh-a":r.owner);
  const permitted = (s) => s.tab==="school" ? s.role==="bgh" : s.tab==="classes" ? s.role==="vp" || s.role==="bgh" : s.role==="kt";
  let next = 10;
  const shown = (r) => r.scope.startsWith("Biểu phí") ? money(+r.value) : r.unit==="đ" ? money(+r.value) : r.value+(r.unit?" "+r.unit:"");
  const summaryOf = (r) => r.summary || (r.scope.startsWith("Biểu phí") ? money(+r.value)+"/tháng · phiên "+r.v : shown(r));
  const fromText = (r) => r.from.length===7 ? "Kỳ "+month(r.from) : date(r.from);
  // Ngày kết thúc lưu cuối mở; màn chỉ hiện ngày cuối còn hiệu lực.
  const untilText = (r) => !r.until ? "Chưa định" : r.until.length===7 ? "Hết kỳ "+month(minusMonth(r.until)) : "Hết ngày "+date(S.nextDay(r.until,-1));
  const create = (s) => {
    if (!permitted(s)) return;
    const fees=s.tab==="fees";
    const fields=[field("name",fees?"Tên biểu phí hoặc mã trẻ":"Tên danh mục"),
      ...(fees?[field("scope","Loại","Biểu phí",{choices:["Biểu phí","Đơn miễn giảm"]}),field("unit","Đơn vị","đ",{choices:["đ","%"]}),
        field("period","Từ kỳ","2026-11",{type:"month"}),field("last","Đến hết kỳ","2026-12",{type:"month",required:false})]:
        [field("from","Hiệu lực từ","2026-11-01",{type:"date"})]),field("value",fees?"Mức phí / miễn giảm":"Giá trị")];
    return action("Lập danh mục",(v)=>{
      if (!v.name || !v.value) return { error:"Nhập tên và giá trị." };
      if ((fees || s.tab==="classes") && (!Number.isFinite(Number(v.value)) || Number(v.value)<=0)) return {error:"Nhập giá trị dương."};
      if (fees && ((v.last && v.last<v.period) || (v.unit==="%" && Number(v.value)>100) || (v.scope==="Biểu phí" && v.unit==="%"))) return {error:"Kiểm tra kỳ và đơn vị áp dụng."};
      if (!fees && v.from <= asOf) return {error:"Hiệu lực phải sau ngày đang xem; ngày đã phát sinh giữ phiên cũ."};
      list.push(row("DM"+(++next),v.name,"Nháp",{tab:s.tab,v:1,from:fees?v.period:v.from,until:fees&&v.last?plusMonth(v.last):undefined,
        scope:v.scope||(s.tab==="classes"?"Chỉ tiêu":"Danh mục trường"),value:v.value,unit:fees?v.unit:"",owner:s.role,ownerAccount:actor(s)}));
    },fields);
  };
  const newerOf = (r) => list.find((x)=>x.previous===r && ["Nháp","Chờ duyệt"].includes(x.status));
  mount({id:"02",title:"Danh mục dùng chung",section:"Quản trị",roles:["bgh","vp","kt"],
    contexts:[field("account","Tài khoản BGH mẫu","bgh-a",{choices:Object.entries(accounts),show:s=>s.role==="bgh"})],
    tabs:[["school","Danh mục trường","bgh"],["classes","Lớp","bgh vp"],["fees","Biểu phí & miễn giảm","bgh kt"]],records:list,create,
    summaryRow:r=>summaryOf(r),
    details:r=>card("Phiên và hiệu lực",facts([["Loại",r.scope],["Phiên",r.v],["Giá trị",shown(r)],
      ["Từ",fromText(r)],["Đến",untilText(r)],["Người lập",r.owner?accounts[author(r)]??DemoNav.roles[r.owner]:"Dữ liệu ban đầu"],
      ["Người quyết định",accounts[r.reviewedBy]],["Ý kiến",r.comment]])) +
      (r.scope==="Lịch trường" ? Demo.note("Đổi lịch nghỉ có thể ảnh hưởng chuyên cần, suất ăn và bảng phải thu."):"") +
      (r.id==="LOP-B" ? Demo.note("Sĩ số "+sizeB+" vượt chỉ tiêu hiện hành "+S.classes.B.target+", còn dưới trần "+S.classes.B.cap+".", "warning"):""),
    actions:(r,s)=>{
      if (r.status==="Nháp" && author(r)===actor(s)) return [transition("Gửi duyệt","Chờ duyệt")];
      // Người lập không tự duyệt, kể cả danh mục do BGH lập.
      if (r.status==="Chờ duyệt" && s.role==="bgh" && author(r)!==actor(s)) return [
        transition("Duyệt danh mục",r.from > asOf.slice(0, r.from.length) ? "Sắp áp dụng" : "Đã duyệt",()=>{
          r.reviewedBy=actor(s);
          // Phiên mới thay phiên cũ từ ngày hiệu lực của nó.
          if (r.previous) { r.previous.until = r.from; if (r.from <= asOf.slice(0, r.from.length)) r.previous.status = "Hết hiệu lực"; }
        }),reason("Từ chối","Từ chối",(v)=>{r.comment=v;r.reviewedBy=actor(s);})];
      if (r.scope==="Biểu phí đã dùng" && s.role==="kt" && !r.until && !newerOf(r)) return [action("Mở phiên mới",({value,from})=>{
        if (!(+value>0)) return {error:"Biểu phí phải lớn hơn 0."};
        if (from <= r.from || from <= asOf.slice(0,7)) return {error:"Phiên mới phải bắt đầu từ kỳ sau kỳ đang thu."};
        list.push(row("BP"+(++next),r.name,"Nháp",{tab:"fees",scope:"Biểu phí",v:r.v+1,value,from,owner:s.role,previous:r,history:[]}));
      },[field("value","Mức phí mới",r.value,{type:"number",min:1}),field("from","Áp dụng từ kỳ","2026-11",{type:"month"})])];
      if (s.role==="bgh" && ["Đang áp dụng","Đã duyệt","Sắp áp dụng"].includes(r.status)) return [reason(r.scope==="Đơn miễn giảm"?"Thu hồi":"Ngừng áp dụng",
        r.scope==="Đơn miễn giảm"?"Thu hồi":"Ngừng áp dụng",(v)=>{r.comment=v;})];
      return [];
    },
  });
})();
