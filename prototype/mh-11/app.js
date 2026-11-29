
(() => {
  const {mount,row,field,action,reason,card,facts,note,date,link}=Demo;
  const S=Scenario;
  const incoming=DemoNav.params;
  const size=(group,day)=>S.members(group,day).length;
  const absentOrLeave=(group,day)=>S.members(group,day).filter((id)=>S.onLongLeave(id,day)||S.absenceOn(id,day));
  // Trưa 12/10 lớp A: bỏ trẻ báo nghỉ, nghỉ dài và T01 về sớm 10:45 (phản hồi MH-10).
  const lunchA=size("A","2026-10-12")-absentOrLeave("A","2026-10-12").length-1;
  // Sáng 13/10 lớp A: trẻ có mặt lúc chốt sáng 07:45 theo lượt đón MH-08 (trẻ mẫu đến 07:30).
  const breakfastA=S.members("A","2026-10-13").filter((id)=>S.children[id].sample).length;
  const counts=[
    row("CS01","Lớp A · Bữa trưa","Đã chốt",{tab:"batches",day:"2026-10-12",meal:"trua",group:"A",original:lunchA,adjustments:[],delivery:null,receive:null,
      source:"Bản bàn giao sáng · trừ "+absentOrLeave("A","2026-10-12").length+" trẻ nghỉ và T01 về sớm"}),
    row("CS02","Lớp A · Bữa sáng","Dự kiến",{tab:"batches",day:"2026-10-13",meal:"sang",group:"A",planned:breakfastA,original:null,adjustments:[],
      delivery:null,receive:null,source:"Có mặt lúc chốt sáng 07:45"}),
    row("CS03","Lớp B · Bữa trưa","Đã chốt",{tab:"batches",day:"2026-10-12",meal:"trua",group:"B",original:size("B","2026-10-12")-absentOrLeave("B","2026-10-12").length,
      adjustments:[],delivery:null,receive:null,source:"Bản bàn giao sáng"}),
  ];
  const adjust=counts.map((r)=>row(r.id,r.name,r.status,{...r,id:r.id,tab:"adjust",batch:r}));
  const entries=[...counts,...adjust];
  const batch=r=>r.batch||r;
  const required=(r)=>r.original==null?r.planned:r.original+r.adjustments.reduce((sum,a)=>sum+(a.approved==null?0:a.sign*a.approved),0);
  const current=r=>r.adjustments.find((a)=>a.status==="Chờ xác nhận");
  const contextMatches=(r,s)=>r.day===s.date&&r.group===s.group&&r.meal===s.meal;
  const quantity=(defaultValue,max)=>field("value","Số suất",defaultValue,{type:"number",min:0,max});
  const adjustStatus=r=>r.adjustments.at(-1)?.status||r.status;
  const children=(b)=>S.members(b.group,b.day).filter((id)=>!S.children[id].sample).map((id)=>id+" · "+S.name(id));
  const contextFields=[
    field("date","Ngày","2026-10-12",{choices:[["2026-10-12","12/10/2026"],["2026-10-13","13/10/2026"]]}),
    field("group","Lớp","A",{choices:Object.keys(S.classes).map((k)=>[k,S.classes[k].label]),show:s=>s.role==="bep"}),
    field("meal","Bữa","trua",{choices:[["sang","Sáng"],["trua","Trưa"],["xe","Xế"]]}),
  ];
  // Cảnh báo tham chiếu chỉ khi người dùng chưa tự đổi ngữ cảnh so với liên kết đến.
  const untouched=(s)=>["date","group","meal"].every((k)=>!incoming.has(k)||incoming.get(k)===s[k]);
  mount({id:"11",title:"Suất ăn theo bữa",section:"Vận hành trong ngày",roles:["gv","bep"],records:entries,
    tabs:[["batches","Bảng chốt và bàn giao"],["adjust","Điều chỉnh suất"]],contexts:contextFields,focusContext:true,
    onRole:s=>{if(s.role==="gv")s.group="A";},
    contextNote:s=>s.tab==="adjust"?"Đối chiếu số chốt trước khi lập đề nghị.":"Xem số cần giao, thực giao và thực nhận.",
    summary:s=>incoming.has("record")&&untouched(s)&&!counts.some((r)=>r.id===incoming.get("record")&&contextMatches(r,s)) ?
      note("Bảng chốt được tham chiếu nằm ngoài ngữ cảnh hiện tại. Kiểm tra lại lớp, ngày và bữa.","warning"):"",
    visible:(r,s)=>contextMatches(r,s),statusRow:(r)=>r.tab==="adjust"?adjustStatus(batch(r)):r.status,
    summaryRow:r=>{const v=batch(r);return "Chốt gốc "+(v.original??"Chưa chốt")+" · Cần giao "+required(v);},
    details:(r,s)=>{
      const b=batch(r);
      const validReturn=incoming.get("returnRecord")==="BUA01"&&b.id==="CS01";
      const care=S.careNotes.filter((n)=>S.groupOn(n.child,b.day)===b.group);
      const short=b.delivery!=null&&b.delivery!==required(b);
      return card("Bảng chốt "+b.id,facts([["Lớp / ngày",S.classes[b.group].label+" · "+date(b.day)],["Căn cứ",b.source],["Sĩ số lớp",size(b.group,b.day)],["Số chốt gốc",b.original],
        ["Số cần giao",required(b)],["Số thực giao",b.delivery],["Số thực nhận",b.receive],
        ["Phiếu giao nhận",b.receive==null?"Chưa lập":b.id+"-GN · "+(b.receive===b.delivery?"Khớp":"Chênh lệch")]]))+
        (care.length?card("Lưu ý ăn uống",facts(care.map((n)=>[n.child+" · "+S.name(n.child),n.text+" · "+n.state]))):"")+
        b.adjustments.map((a,i)=>card("Điều chỉnh "+(i+1)+" · "+a.status,facts([["Trẻ / nhóm",a.child],["Chiều",a.sign>0?"Tăng":"Giảm"],
          ["Số đề nghị",a.amount],["Bếp xác nhận",a.approved],["Lý do",a.reason],["Ý kiến bếp",a.feedback]]))).join("")+
        (short?note("Thực giao "+b.delivery+" "+(b.delivery<required(b)?"thiếu ":"vượt ")+Math.abs(required(b)-b.delivery)+" suất so với số cần giao "+required(b)+".","warning"):"")+
        (b.receive!=null&&b.receive<b.delivery?note("Thiếu thực nhận "+(b.delivery-b.receive)+" suất so với phiếu giao.","warning"):"")+
        (validReturn?'<div class="demo-links">'+link("Về thực đơn tuần · bữa trưa 12/10","10",s.role,{week:"2026-10-12",meal:"trua",group:b.group,record:"BUA01"})+"</div>":"");
    },
    actions:(r,s)=>{
      const b=batch(r);
      const a=current(b);
      if(r.tab==="adjust"){
        if(s.role==="gv"&&b.original!=null&&!a&&b.delivery==null)return [action("Lập đề nghị",v=>{
          const qty=Number(v.amount),sign=v.sign==="Tăng"?1:-1;
          if(!v.reason||!Number.isInteger(qty)||qty<1)return {error:"Nhập lý do và số suất nguyên dương."};
          if(sign<0&&qty>required(b))return {error:"Không thể giảm vượt số suất cần giao."};
          if(sign>0&&required(b)+qty>size(b.group,b.day))return {error:"Số cần giao không vượt sĩ số lớp ("+size(b.group,b.day)+")."};
          b.adjustments.push({sign,amount:qty,reason:v.reason,child:v.child,status:"Chờ xác nhận",approved:null});
        },[field("sign","Chiều điều chỉnh","Tăng",{choices:["Tăng","Giảm"]}),field("amount","Số đề nghị",1,{type:"number",min:1}),
          field("child","Trẻ hoặc nhóm","Cả nhóm",{choices:["Cả nhóm",...children(b)]}),field("reason","Lý do","",{type:"textarea"})])];
        if(s.role==="bep"&&a)return [action("Xác nhận số suất",v=>{
          const qty=Number(v.value);
          if(!Number.isInteger(qty)||qty<1||qty>a.amount||(a.sign<0&&qty>required(b)))return {error:"Số xác nhận vượt giới hạn của đề nghị hoặc số cần giao."};
          a.approved=qty;a.status=qty===a.amount?"Đã xác nhận":"Xác nhận một phần";a.feedback=v.feedback;
        },[quantity(a.amount,a.amount),field("feedback","Ghi chú xác nhận","",{required:false})]),reason("Từ chối",undefined,v=>{
          a.approved=0;a.status="Từ chối";a.feedback=v;
        })];
        return [];
      }
      const max=size(b.group,b.day);
      if(s.role==="gv"&&b.original==null)return [action("Chốt suất",v=>{
        if(!Number.isInteger(+v.value)||+v.value<0||+v.value>max)return {error:"Nhập số suất nguyên từ 0 đến sĩ số lớp ("+max+")."};
        b.original=+v.value;return "Đã chốt";
      },[quantity(b.planned,max)])];
      if(s.role==="bep"&&b.original!=null&&!a&&b.delivery==null)return [action("Ghi thực giao",v=>{
        if(!Number.isInteger(+v.value)||+v.value<0||+v.value>max)return {error:"Nhập số suất thực giao nguyên từ 0 đến sĩ số lớp ("+max+")."};
        b.delivery=+v.value;return "Đã bàn giao";
      },[quantity(required(b),max)])];
      if(s.role==="gv"&&b.delivery!=null&&b.receive==null)return [action("Ghi thực nhận",v=>{
        if(!Number.isInteger(+v.value)||+v.value<0)return {error:"Nhập số suất thực nhận nguyên không âm."};
        if(+v.value>b.delivery)return {error:"Thực nhận không vượt số bếp đã giao ("+b.delivery+")."};
        b.receive=+v.value;return b.receive===b.delivery?"Khớp":"Chênh lệch";
      },[quantity(b.delivery,b.delivery)])];
      return [];
    },
  });
})();
