
(() => {
  const {mount,row,field,action,transition,reason,card,facts,note,date,link}=Demo;
  const incoming=DemoNav.params;
  const S=Scenario;
  const size=(group,day)=>S.members(group,day).length;
  const away=(group,day)=>S.members(group,day).filter(id=>S.onLongLeave(id,day)||S.absenceOn(id,day)).length;
  // Số chốt lấy từ dữ liệu chung: trưa 12/10 lớp A bỏ trẻ nghỉ và T01 về sớm 10:45 (MH-10); sáng 13/10 là trẻ có mặt lúc 07:45 (MH-08).
  const counts=DemoNav.readSession("meal-counts-v2",[
    row("CS01","Lớp A · Bữa trưa","Đã chốt",{tab:"batches",day:"2026-10-12",meal:"trua",group:"A",original:size("A","2026-10-12")-away("A","2026-10-12")-1,
      adjustments:[],delivery:null,source:"Bản bàn giao sáng · trừ "+away("A","2026-10-12")+" trẻ nghỉ và T01 về sớm"}),
    row("CS02","Lớp A · Bữa sáng","Dự kiến",{tab:"batches",day:"2026-10-13",meal:"sang",group:"A",
      planned:S.members("A","2026-10-13").filter(id=>S.children[id].sample).length,original:null,adjustments:[],
      delivery:null,source:"Có mặt lúc chốt sáng 07:45"}),
    row("CS03","Lớp B · Bữa trưa","Đã chốt",{tab:"batches",day:"2026-10-12",meal:"trua",group:"B",original:size("B","2026-10-12")-away("B","2026-10-12"),
      adjustments:[],delivery:null,source:"Bản bàn giao sáng"}),
  ]);
  const adjust=counts.map((r)=>row(r.id,r.name,r.status,{...r,id:r.id,tab:"adjust",batch:r}));
  const entries=[...counts,...adjust];
  const batch=r=>r.batch||r;
  const required=(r)=>r.original==null?r.planned:r.original+r.adjustments.reduce((sum,a)=>sum+(a.approved==null?0:a.sign*a.approved),0);
  const current=r=>r.adjustments.find((a)=>a.status==="Chờ xác nhận");
  const contextMatches=(r,s)=>r.day===s.date&&r.group===s.group&&r.meal===s.meal;
  const quantity=(defaultValue,max)=>field("value","Số suất",defaultValue,{type:"number",min:0,max});
  const adjustStatus=r=>r.adjustments.at(-1)?.status||r.status;
  const contextFields=[
    field("date","Ngày","2026-10-12",{choices:[["2026-10-12","12/10/2026"],["2026-10-13","13/10/2026"]]}),
    field("group","Lớp","A",{choices:[["A","Lớp A"],["B","Lớp B"]],show:s=>s.role==="bep"}),
    field("meal","Bữa","trua",{choices:[["sang","Sáng"],["trua","Trưa"],["xe","Xế"]]}),
  ];
  mount({id:"11",title:"Suất ăn theo bữa",section:"Vận hành trong ngày",roles:["gv","bep"],records:entries,
    tabs:[["batches","Bảng chốt và bàn giao"],["adjust","Điều chỉnh suất"]],contexts:contextFields,
    onApply:()=>DemoNav.writeSession("meal-counts-v2",counts),
    onRole:s=>{if(s.role==="gv")s.group="A";},
    contextNote:s=>s.tab==="adjust"?"Đối chiếu số chốt trước khi lập đề nghị.":"Xem số cần giao, thực giao và thực nhận.",
    // Cảnh báo tham chiếu chỉ khi người dùng chưa tự đổi ngữ cảnh so với liên kết đến.
    summary:s=>incoming.has("record")&&["date","group","meal"].every(k=>!incoming.has(k)||incoming.get(k)===s[k])&&!counts.some((r)=>r.id===incoming.get("record")&&contextMatches(r,s)) ?
      note("Bảng chốt được tham chiếu nằm ngoài ngữ cảnh hiện tại. Kiểm tra lại lớp, ngày và bữa.","warning"):"",
    visible:(r,s)=>contextMatches(r,s),statusRow:(r)=>r.tab==="adjust"?adjustStatus(batch(r)):r.status,
    summaryRow:r=>{
      const b=batch(r);
      return "Chốt gốc "+(b.original??"Chưa chốt")+" · Cần giao "+required(b)+
        (r.tab==="batches"&&b.delivery ? " · Giao nhận: "+(b.receipt?.status??"Chờ xác nhận thực nhận") : "");
    },
    details:(r,s)=>{
      const b=batch(r);
      const returnRecord=incoming.get("returnRecord");
      const week=incoming.get("week");
      const validReturn=/^BUA\d+$/.test(returnRecord||"")&&/^\d{4}-\d{2}-\d{2}$/.test(week||"")&&
        incoming.get("record")===b.id&&incoming.get("group")===b.group&&incoming.get("date")===b.day&&
        incoming.get("meal")===b.meal&&Date.parse(b.day)>=Date.parse(week)&&Date.parse(b.day)<Date.parse(week)+7*86400000;
      const receipt=b.receipt;
      const difference=receipt ? receipt.received-receipt.required : 0;
      const care=S.careNotes.filter(n=>S.groupOn(n.child,b.day)===b.group);
      return card("Bảng chốt "+b.id,facts([["Trạng thái chốt suất",b.status],["Lớp / ngày",b.group+" · "+date(b.day)],
        ["Căn cứ",b.source],["Sĩ số lớp",size(b.group,b.day)],["Số chốt gốc",b.original],["Số cần giao",required(b)]]))+
        (care.length?card("Lưu ý ăn uống",facts(care.map(n=>[n.child+" · "+S.name(n.child),n.text+" · "+n.state]))):"")+
        (b.delivery&&b.delivery.quantity!==required(b)?note("Thực giao "+b.delivery.quantity+" lệch "+Math.abs(required(b)-b.delivery.quantity)+
          " suất so với số cần giao "+required(b)+".","warning"):"")+
        card("Phiếu giao nhận"+(receipt?" "+b.id+"-GN":""),facts([
          ["Kết quả giao nhận",receipt?.status??(b.delivery?"Chờ xác nhận thực nhận":"Chưa lập")],
          ["Số cần giao",receipt?.required??required(b)],["Số thực giao",b.delivery?.quantity],["Số thực nhận",receipt?.received],
          ["Bên giao xác nhận",b.delivery?.confirmedBy],["Bên nhận xác nhận",receipt?.confirmedBy],
          ...(difference?[["Chênh lệch so với số cần giao",(difference<0?"Thiếu ":"Thừa ")+Math.abs(difference)+" suất"]]:[]),
          ...(receipt?.reason?[["Lý do chênh lệch",receipt.reason]]:[]),
        ]))+
        b.adjustments.map((a,i)=>card("Điều chỉnh "+(i+1)+" · "+a.status,facts([["Trẻ / nhóm",a.child],["Chiều",a.sign>0?"Tăng":"Giảm"],
          ["Số đề nghị",a.amount],["Bếp xác nhận",a.approved],["Lý do",a.reason],["Ý kiến bếp",a.feedback]]))).join("")+
        (validReturn?'<div class="demo-links">'+link("Về thực đơn tuần","10",s.role,{week,meal:b.meal,group:b.group,
          record:returnRecord,date:b.day})+"</div>":"");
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
          field("child","Trẻ hoặc nhóm","Cả nhóm",{choices:["Cả nhóm",...S.members(b.group,b.day).filter(id=>!S.children[id].sample).map(id=>id+" · "+S.name(id))]}),field("reason","Lý do","",{type:"textarea"})])];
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
        b.delivery={quantity:+v.value,confirmedBy:DemoNav.roles[s.role]};
      },[quantity(required(b),max)])];
      if(s.role==="gv"&&b.delivery!=null&&!b.receipt)return [action("Ghi thực nhận",v=>{
        const received=Number(v.value);
        if(!Number.isInteger(received)||received<0)return {error:"Nhập số suất thực nhận nguyên không âm."};
        if(received>b.delivery.quantity)return {error:"Thực nhận không vượt số bếp đã giao ("+b.delivery.quantity+")."};
        const expected=required(b);
        const mismatch=received!==expected||b.delivery.quantity!==expected;
        const discrepancyReason=v.reason?.trim();
        if(mismatch&&!discrepancyReason)return {error:"Nhập lý do khi số cần giao, thực giao và thực nhận không khớp."};
        b.receipt={required:expected,received,status:mismatch?"Chênh lệch":"Khớp",
          reason:mismatch?discrepancyReason:undefined,confirmedBy:DemoNav.roles[s.role]};
        return "Đã bàn giao";
      },[quantity(b.delivery.quantity,b.delivery.quantity),field("reason","Lý do chênh lệch","",{type:"textarea",required:false})])];
      return [];
    },
  });
})();

