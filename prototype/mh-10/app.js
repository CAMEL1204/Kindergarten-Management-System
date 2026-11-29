
(() => {
  const {mount,row,field,action,transition,reason,card,facts,note,date,link,e,badge}=Demo;
  const entries=[
    row("BUA01","Trưa · Thứ Hai","Đã thông báo",{day:"2026-10-12",week:"2026-10-12",meal:"trua",version:1,food:"Cơm thịt gà · canh bí",owner:"bep",
      summary:"12/10 · Cơm thịt gà, canh bí",sent:true,locked:true,batch:"CS01",
      responses:[{child:"T01 · Bảo An",kind:"Về sớm",when:"10:45",detail:"Phụ huynh xin về trước bữa trưa."}]}),
    row("BUA02","Sáng · Thứ Ba","Chờ duyệt",{day:"2026-10-13",week:"2026-10-12",meal:"sang",version:1,food:"Cháo thịt bằm",owner:"bep",
      summary:"13/10 · Cháo thịt bằm",responses:[]}),
    row("BUA03","Xế · Thứ Tư","Nháp",{day:"2026-10-14",week:"2026-10-12",meal:"xe",version:1,food:"Bánh mềm và sữa",owner:"bep",
      summary:"14/10 · Bánh mềm và sữa",responses:[]}),
    row("BUA04","Trưa · Thứ Hai tuần sau","Đã duyệt",{day:"2026-10-19",week:"2026-10-19",meal:"trua",version:1,food:"Cá kho · canh cải",owner:"bep",responses:[]}),
  ];
  const weeks=[["2026-10-12","12–18/10/2026"],["2026-10-19","19–25/10/2026"]];
  const group=s=>s.group==="B"?"B":"A";
  const isVisible=(r,s)=>r.week===s.week&&(s.role==="bgh"||s.role==="bep"||
    (s.role==="td"&&r.day<="2026-10-14")||["Đã duyệt","Đã thông báo"].includes(r.status));
  const formFood=(r)=>[field("food","Món ăn",r.food,{type:"textarea"}),field("comment","Lưu ý khi đổi món","",{required:false})];
  let next=10;
  mount({id:"10",title:"Thực đơn tuần",section:"Vận hành trong ngày",roles:["bep","bgh","gv","td"],records:entries,
    tabs:[["menu","Thực đơn theo tuần"]],contexts:[field("week","Tuần","2026-10-12",{choices:weeks}),
      field("group","Lớp","A",{choices:[["A","Lớp A"],["B","Lớp B"]],show:s=>s.role!=="gv"}),
      field("meal","Bữa","",{choices:[["","Tất cả"],["sang","Sáng"],["trua","Trưa"],["xe","Xế"]]})],
    onRole:s=>{if(s.role==="gv")s.group="A";},
    visible:(r,s)=>isVisible(r,s)&&(!s.meal||r.meal===s.meal),summaryRow:r=>date(r.day)+" · "+r.food,
    create:s=>s.role==="bep" ? action("Lập bữa ăn",v=>{
      if(!v.food)return {error:"Nhập món ăn."};
      if(entries.some((r)=>r.day===v.day&&r.meal===v.meal&&!r.superseded))return {error:"Ngày và bữa này đã có thực đơn."};
      const wk=weeks.find(([start],i)=>v.day>=start && (i===weeks.length-1 ? v.day<="2026-10-25" : v.day<weeks[i+1][0]));
      if(!wk)return {error:"Chọn ngày trong các tuần demo."};
      const title={sang:"Sáng",trua:"Trưa",xe:"Xế"}[v.meal]+" · "+date(v.day);
      entries.push(row("BUA"+(++next),title,"Nháp",{...v,week:wk[0],version:1,owner:s.role,responses:[]}));
    },[field("day","Ngày",s.week,{type:"date"}),field("meal","Bữa","trua",{choices:[["sang","Sáng"],["trua","Trưa"],["xe","Xế"]]}),
      field("food","Món ăn","",{type:"textarea"})]):null,
    details:(r,s)=>card("Thực đơn và phiên bản",facts([["Ngày",date(r.day)],["Món ăn",r.food],["Phiên",r.version],["Ý kiến",r.comment],
      ["Thông báo",r.sent?"Đã thông báo cho lớp A":"Chưa thông báo"]]))+
      (r.recontact?note("Thực đơn hoặc lưu ý đã đổi sau thông báo. Giáo viên cần liên hệ lại phụ huynh.","warning"):"")+
      (s.role!=="td"?card("Phản hồi lớp "+group(s),group(s)==="A" ? facts([["T01","Dị ứng tôm · Đã xác nhận"],["T02","Dị ứng sữa · Chờ xác nhận"]])+
        r.responses.map((p)=>facts([["Trẻ",p.child],["Loại",p.kind],["Giờ về sớm",p.when],["Ghi chú",p.detail]])).join(""):"<p>Chưa ghi phản hồi cho lớp này.</p>"):"")+
      (r.locked&&["gv","bep"].includes(s.role)&&group(s)==="A"?
        '<div class="demo-links">'+link("Mở đề nghị điều chỉnh suất","11",s.role,{group:"A",date:r.day,meal:r.meal,record:r.batch,tab:"adjust",
          returnRecord:r.id,week:r.week})+"</div>":""),
    actions:(r,s)=>{
      if(r.superseded)return [];
      if(s.role==="bep"&&r.status==="Nháp")return [
        transition("Gửi duyệt","Chờ duyệt"),action("Sửa thực đơn",v=>{if(!v.food)return {error:"Nhập món ăn."};Object.assign(r,v);},formFood(r))];
      if(s.role==="bep"&&r.status==="Đã thông báo")return [action("Lập phiên điều chỉnh",v=>{
        if(!v.food||v.food===r.food)return {error:"Nhập món ăn đã thay đổi."};
        r.superseded=true;
        r.recontact=true;
        entries.unshift(row("BUA"+(++next),r.name,"Nháp",{...r,id:"BUA"+next,status:"Nháp",food:v.food,comment:v.comment,
          version:r.version+1,sent:false,recontact:true,superseded:false,history:[],responses:r.responses.map((p)=>({...p}))}));
      },formFood(r))];
      if(["bgh","td"].includes(s.role)&&r.status==="Chờ duyệt")return [
        transition("Duyệt thực đơn","Đã duyệt"),reason("Trả về nháp","Nháp",v=>{r.comment=v;})];
      if(s.role==="gv"&&r.status==="Đã duyệt")return [transition("Thông báo cho lớp A","Đã thông báo",()=>{r.sent=true;r.recontact=false;})];
      if(s.role==="gv"&&r.status==="Đã thông báo")return [action("Ghi phản hồi",v=>{
        if(!v.detail||(v.kind==="Về sớm"&&!v.when))return {error:"Nhập nội dung; phản hồi về sớm cần giờ dự kiến."};
        r.responses.push(v);
        if(v.kind!=="Về sớm")r.recontact=true;
      },[field("child","Trẻ","T01 · Bảo An",{choices:["T01 · Bảo An","T02 · Minh Anh"]}),
        field("kind","Loại","Về sớm",{choices:["Về sớm","Dị ứng","Chế độ ăn"]}),field("when","Giờ về sớm","",{type:"time",required:false}),
        field("detail","Nội dung","",{type:"textarea"})])];
      return [];
    },
  });
})();

