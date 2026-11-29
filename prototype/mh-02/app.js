
(() => {
  const {mount,row,field,action,transition,reason,facts,card,date,month,money} = Demo;
  const list = [
    row("DM01","Lịch nghỉ học kỳ I","Đang áp dụng",{tab:"school",v:1,from:"2026-09-01",until:"2027-01-01",value:"12/10 vẫn tổ chức học",scope:"Lịch trường",summary:"Phiên 1 · gắn với các ngày đã ghi nhận"}),
    row("DM02","Báo cáo sĩ số lớp","Nháp",{tab:"school",v:2,from:"2026-11-01",value:"Văn phòng · theo tháng · hạn ngày 03 · sĩ số đầu/tăng/giảm/cuối",scope:"Loại báo cáo",owner:"bgh"}),
    row("LOP-A","Lớp A · 4–5 tuổi","Đang áp dụng",{tab:"classes",v:1,from:"2026-09-01",value:"30",scope:"Trần sĩ số",summary:"Chỉ tiêu 28 · sĩ số 26"}),
    row("LOP-B","Lớp B · 4–5 tuổi","Chờ duyệt",{tab:"classes",v:2,from:"2026-10-19",value:"30",scope:"Trần sĩ số",owner:"vp",summary:"Chỉ tiêu 28 · sĩ số 29"}),
    row("BP01","Học phí tiêu chuẩn","Đang áp dụng",{tab:"fees",v:1,from:"2026-09-01",value:"3700000",scope:"Biểu phí đã dùng",summary:"3.700.000 đ/tháng"}),
    row("MG01","Miễn giảm · T01 Bảo An","Chờ duyệt",{tab:"fees",v:1,from:"2026-10",until:"2026-12",value:"10",unit:"%",scope:"Đơn miễn giảm",owner:"kt",summary:"10% · kỳ 10–11/2026"}),
    row("DM03","Lịch hè cũ","Hết hiệu lực",{tab:"school",v:1,from:"2026-06-01",until:"2026-09-01",value:"Kết thúc 31/08",scope:"Lịch trường"}),
  ];
  const permitted = (s) => s.tab==="school" ? s.role==="bgh" : s.tab==="classes" ? s.role==="vp" || s.role==="bgh" : s.role==="kt";
  const accounts={"bgh-a":"BGH · Tài khoản A","bgh-b":"BGH · Tài khoản B"};
  const actor=s=>s.role==="bgh"?s.account||"bgh-a":s.role;
  const author=r=>r.ownerAccount||(r.owner==="bgh"?"bgh-a":r.owner);
  let next = 10;
  const plusMonth=(value)=>{const [y,m]=value.split("-").map(Number);return new Date(Date.UTC(y,m,1)).toISOString().slice(0,7);};
  const minusMonth=(value)=>{const [y,m]=value.split("-").map(Number);return new Date(Date.UTC(y,m-2,1)).toISOString().slice(0,7);};
  const create = (s) => {
    if (!permitted(s)) return;
    const fees=s.tab==="fees";
    const fields=[field("name",fees?"Tên biểu phí hoặc mã trẻ":"Tên danh mục"),
      ...(fees?[field("scope","Loại","Biểu phí",{choices:["Biểu phí","Đơn miễn giảm"]}),field("unit","Đơn vị","đ",{choices:["đ","%"]}),
        field("period","Từ kỳ","2026-11",{type:"month"}),field("last","Đến hết kỳ","2026-12",{type:"month"})]:
        [field("from","Hiệu lực từ","2026-11-01",{type:"date"})]),field("value",fees?"Mức phí / miễn giảm":"Giá trị")];
    return action("Lập danh mục",(v)=>{
      if (!v.name || !v.value) return { error:"Nhập tên và giá trị." };
      if ((fees || s.tab==="classes") && (!Number.isFinite(Number(v.value)) || Number(v.value)<=0)) return {error:"Nhập giá trị dương."};
      if (fees && (v.last<v.period || (v.unit==="%" && Number(v.value)>100) || (v.scope==="Biểu phí" && v.unit==="%"))) return {error:"Kiểm tra kỳ và đơn vị áp dụng."};
      list.push(row("DM"+(++next),v.name,"Nháp",{tab:s.tab,v:1,from:fees?v.period:v.from,until:fees?plusMonth(v.last):undefined,
        scope:v.scope||(s.tab==="classes"?"Trần sĩ số":"Danh mục trường"),value:v.value,unit:v.unit,owner:s.role,ownerAccount:actor(s)}));
    },fields);
  };
  mount({id:"02",title:"Danh mục dùng chung",section:"Quản trị",roles:["bgh","vp","kt"],
    contexts:[field("account","Tài khoản BGH mẫu","bgh-a",{choices:Object.entries(accounts),show:s=>s.role==="bgh"})],
    tabs:[["school","Danh mục trường","bgh"],["classes","Lớp","bgh vp"],["fees","Biểu phí & miễn giảm","bgh kt"]],records:list,create,
    details:r=>card("Phiên và hiệu lực",facts([["Loại",r.scope],["Phiên",r.v],["Giá trị",r.scope.startsWith("Biểu phí")?money(r.value):r.value+(r.unit?" "+r.unit:"")],
      ["Từ",r.from.length===7?month(r.from):date(r.from)],["Đến",r.until?.length===7?month(minusMonth(r.until)):date(r.until)],
      ["Người lập",accounts[author(r)]??DemoNav.roles[r.owner]??"Dữ liệu ban đầu"],
      ["Người quyết định",accounts[r.reviewedBy]],["Ý kiến",r.comment]])) +
      (r.scope==="Lịch trường" ? Demo.note("Đổi lịch nghỉ có thể ảnh hưởng chuyên cần, suất ăn và bảng phải thu."):"") +
      (r.id==="LOP-B" ? Demo.note("Sĩ số 29 vượt chỉ tiêu 28, còn dưới trần 30.", "warning"):""),
    actions:(r,s)=>{
      if (r.status==="Nháp" && author(r)===actor(s)) return [transition("Gửi duyệt","Chờ duyệt")];
      if (r.status==="Chờ duyệt" && s.role==="bgh" && author(r)!==actor(s)) return [
        transition("Duyệt danh mục","Đã duyệt",()=>{r.reviewedBy=actor(s);}),
        reason("Từ chối","Từ chối",(v)=>{r.comment=v;r.reviewedBy=actor(s);})];
      if (r.scope==="Biểu phí đã dùng" && s.role==="kt") return [action("Mở phiên mới",({value,from})=>{
        if (+value<=0) return {error:"Biểu phí phải lớn hơn 0."};
        list.push(row("BP"+(++next),r.name,"Nháp",{...r,id:"BP"+next,status:"Nháp",scope:"Biểu phí",v:r.v+1,value,from,owner:s.role,history:[]}));
      },[field("value","Mức phí mới",r.value,{type:"number",min:1}),field("from","Hiệu lực từ","2026-11-01",{type:"date"})])];
      if (s.role==="bgh" && ["Đang áp dụng","Đã duyệt"].includes(r.status)) return [reason(r.scope==="Đơn miễn giảm"?"Thu hồi":"Ngừng áp dụng",
        r.scope==="Đơn miễn giảm"?"Thu hồi":"Ngừng áp dụng",(v)=>{r.comment=v;})];
      return [];
    },
  });
})();

