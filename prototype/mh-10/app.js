
(() => {
  const {mount,row,field,action,transition,reason,card,facts,note,date,link}=Demo;
  const S=Scenario;
  const today=S.clock("10")[0];
  // Thực đơn dùng chung toàn trường; việc thông báo ghi riêng theo lớp.
  const entries=[
    row("BUA01","Trưa · Thứ Hai 12/10","Đã duyệt",{day:"2026-10-12",week:"2026-10-12",meal:"trua",version:1,food:"Cơm thịt gà · canh bí",owner:"bep",
      sent:{A:true},locked:true,batch:"CS01",
      responses:[{child:"T01 · "+S.name("T01"),kind:"Về sớm",when:"10:45",detail:"Phụ huynh xin về trước bữa trưa."}]}),
    row("BUA02","Sáng · Thứ Hai 19/10","Chờ duyệt",{day:"2026-10-19",week:"2026-10-19",meal:"sang",version:1,food:"Cháo thịt bằm",owner:"bep",sent:{},responses:[]}),
    row("BUA03","Xế · Thứ Ba 20/10","Nháp",{day:"2026-10-20",week:"2026-10-19",meal:"xe",version:1,food:"Bánh mềm và sữa",owner:"bep",sent:{},responses:[]}),
    row("BUA04","Trưa · Thứ Hai 19/10","Đã duyệt",{day:"2026-10-19",week:"2026-10-19",meal:"trua",version:1,food:"Cá kho · canh cải",owner:"bep",sent:{},responses:[]}),
  ];
  const weeks=[["2026-10-12","12–18/10/2026"],["2026-10-19","19–25/10/2026"]];
  const group=s=>s.group==="B"?"B":"A";
  const statusOf=(r,s)=>r.status==="Đã duyệt"&&r.sent[group(s)]?"Đã thông báo":r.status;
  const notifiedAny=(r)=>r.status==="Đã duyệt"&&Object.values(r.sent).some(Boolean);
  // Người được ủy quyền duyệt thực đơn chỉ trong tuần được giao (19–25/10).
  // Phiên cũ còn hiện cho tới khi phiên điều chỉnh được duyệt.
  const replaced=(r)=>Boolean(r.supersededBy)&&entries.some((x)=>x.id===r.supersededBy&&x.status==="Đã duyệt");
  const isVisible=(r,s)=>r.week===s.week&&!replaced(r)&&(s.role==="bgh"||s.role==="bep"||
    (s.role==="td"&&r.week==="2026-10-19")||r.status==="Đã duyệt");
  const formFood=(r)=>[field("food","Món ăn",r.food,{type:"textarea"}),field("comment","Lưu ý khi đổi món","",{required:false})];
  const careFacts=(g)=>S.careNotes.filter((n)=>S.groupOn(n.child,today)===g).map((n)=>[n.child,n.text+" · "+n.state]);
  let next=10;
  mount({id:"10",title:"Thực đơn tuần",section:"Vận hành trong ngày",roles:["bep","bgh","gv","td"],records:entries,
    tabs:[["menu","Thực đơn theo tuần"]],contexts:[field("week","Tuần","2026-10-12",{choices:weeks}),
      field("group","Lớp","A",{choices:Object.keys(S.classes).map((k)=>[k,S.classes[k].label]),show:s=>s.role!=="gv"}),
      field("meal","Bữa","",{choices:[["","Tất cả"],["sang","Sáng"],["trua","Trưa"],["xe","Xế"]]})],
    onRole:s=>{if(s.role==="gv")s.group="A";},
    visible:(r,s)=>isVisible(r,s)&&(!s.meal||r.meal===s.meal),statusRow:(r,s)=>statusOf(r,s),summaryRow:r=>date(r.day)+" · "+r.food,
    create:s=>s.role==="bep" ? action("Lập bữa ăn",v=>{
      if(!v.food)return {error:"Nhập món ăn."};
      if(v.day<=today)return {error:"Chỉ lập thực đơn cho ngày sau "+date(today)+"."};
      if(entries.some((r)=>r.day===v.day&&r.meal===v.meal))return {error:"Ngày và bữa này đã có thực đơn."};
      const wk=weeks.find(([start],i)=>v.day>=start && (i===weeks.length-1 ? v.day<="2026-10-25" : v.day<weeks[i+1][0]));
      if(!wk)return {error:"Chọn ngày trong các tuần demo."};
      const title={sang:"Sáng",trua:"Trưa",xe:"Xế"}[v.meal]+" · "+date(v.day);
      entries.push(row("BUA"+(++next),title,"Nháp",{...v,week:wk[0],version:1,owner:s.role,sent:{},responses:[]}));
    },[field("day","Ngày","2026-10-21",{type:"date"}),field("meal","Bữa","trua",{choices:[["sang","Sáng"],["trua","Trưa"],["xe","Xế"]]}),
      field("food","Món ăn","",{type:"textarea"})]):null,
    details:(r,s)=>card("Thực đơn và phiên bản",facts([["Ngày",date(r.day)],["Món ăn",r.food],["Phiên",r.version],["Thay phiên",r.replaces],
      ["Phiên điều chỉnh",r.supersededBy?r.supersededBy+" · chờ duyệt, phiên này vẫn dùng":undefined],["Ý kiến",r.comment],
      ["Thông báo "+S.classes[group(s)].label,r.sent[group(s)]?"Đã thông báo":"Chưa thông báo"]]))+
      (r.recontact?note("Thực đơn hoặc lưu ý đã đổi sau thông báo. Giáo viên cần liên hệ lại phụ huynh.","warning"):"")+
      (s.role!=="td"?card("Phản hồi "+S.classes[group(s)].label,(careFacts(group(s)).length?facts(careFacts(group(s))):"")+
        (group(s)==="A"?r.responses.map((p)=>facts([["Trẻ",p.child],["Loại",p.kind],["Giờ về sớm",p.when],["Ghi chú",p.detail]])).join(""):"")||
        "<p>Chưa ghi phản hồi cho lớp này.</p>"):"")+
      (r.locked&&["gv","bep"].includes(s.role)&&group(s)==="A"?
        '<div class="demo-links">'+link("Mở đề nghị điều chỉnh suất","11",s.role,{group:"A",date:r.day,meal:r.meal,record:r.batch,tab:"adjust",
          returnRecord:r.id,week:r.week})+"</div>":""),
    actions:(r,s)=>{
      if(r.supersededBy)return [];
      if(s.role==="bep"&&r.status==="Nháp")return [
        transition("Gửi duyệt","Chờ duyệt"),action("Sửa thực đơn",v=>{if(!v.food)return {error:"Nhập món ăn."};Object.assign(r,v);},formFood(r))];
      if(s.role==="bep"&&notifiedAny(r))return [action("Lập phiên điều chỉnh",v=>{
        if(!v.food||v.food===r.food)return {error:"Nhập món ăn đã thay đổi."};
        r.supersededBy="BUA"+(++next);
        entries.unshift(row(r.supersededBy,r.name,"Nháp",{...r,id:r.supersededBy,status:"Nháp",food:v.food,comment:v.comment,replaces:r.id+" · phiên "+r.version,
          version:r.version+1,sent:{},recontact:true,supersededBy:undefined,history:[],responses:r.responses.map((p)=>({...p}))}));
      },formFood(r))];
      if(["bgh","td"].includes(s.role)&&r.status==="Chờ duyệt")return [
        transition("Duyệt thực đơn","Đã duyệt"),reason("Trả về nháp","Nháp",v=>{r.comment=v;})];
      if(s.role==="gv"&&r.status==="Đã duyệt"&&!r.sent.A)return [action("Thông báo cho lớp A",()=>{r.sent.A=true;r.recontact=false;})];
      if(s.role==="gv"&&r.sent.A)return [action("Ghi phản hồi",v=>{
        if(!v.detail||(v.kind==="Về sớm"&&!v.when))return {error:"Nhập nội dung; phản hồi về sớm cần giờ dự kiến."};
        r.responses.push(v);
        if(v.kind!=="Về sớm")r.recontact=true;
      },[field("child","Trẻ","T01 · "+S.name("T01"),{choices:S.members("A",r.day).filter((id)=>!S.children[id].sample).map((id)=>id+" · "+S.name(id))}),
        field("kind","Loại","Về sớm",{choices:["Về sớm","Dị ứng","Chế độ ăn"]}),field("when","Giờ về sớm","",{type:"time",required:false}),
        field("detail","Nội dung","",{type:"textarea"})])];
      return [];
    },
  });
})();
