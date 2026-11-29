
(() => {
  const {mount,row,field,action,transition,reason,card,facts,note,date,link}=Demo;
  const incoming=DemoNav.params;
  const counts=DemoNav.readSession("meal-counts",[
    row("CS01","Lớp A · Bữa trưa","Đã chốt",{tab:"batches",day:"2026-10-12",meal:"trua",group:"A",original:0,adjustments:[],delivery:null,
      source:"Bản bàn giao sáng · trẻ về sớm"}),
    row("CS02","Lớp A · Bữa sáng","Dự kiến",{tab:"batches",day:"2026-10-13",meal:"sang",group:"A",planned:2,original:null,adjustments:[],
      delivery:null,source:"Có mặt lúc chốt sáng 07:45"}),
    row("CS03","Lớp B · Bữa trưa","Đã chốt",{tab:"batches",day:"2026-10-12",meal:"trua",group:"B",original:4,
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
    onApply:()=>DemoNav.writeSession("meal-counts",counts),
    onRole:s=>{if(s.role==="gv")s.group="A";},
    contextNote:s=>s.tab==="adjust"?"Đối chiếu số chốt trước khi lập đề nghị.":"Xem số cần giao, thực giao và thực nhận.",
    summary:s=>incoming.has("record")&&!counts.some((r)=>r.id===incoming.get("record")&&contextMatches(r,s)) ?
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
      return card("Bảng chốt "+b.id,facts([["Trạng thái chốt suất",b.status],["Lớp / ngày",b.group+" · "+date(b.day)],
        ["Căn cứ",b.source],["Số chốt gốc",b.original],["Số cần giao",required(b)]]))+
        card("Phiếu giao nhận"+(receipt?" "+b.id+"-GN":""),facts([
          ["Kết quả giao nhận",receipt?.status??(b.delivery?"Chờ xác nhận thực nhận":"Chưa lập")],
          ["Số cần giao",receipt?.required??required(b)],["Số thực giao",b.delivery?.quantity],["Số thực nhận",receipt?.received],
          ["Bên giao xác nhận",b.delivery?.confirmedBy],["Bên nhận xác nhận",receipt?.confirmedBy],
          ...(difference?[["Chênh lệch so với số cần giao",(difference<0?"Thiếu ":"Thừa ")+Math.abs(difference)+" suất"],
            ["Lý do chênh lệch",receipt.reason]]:[]),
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
          b.adjustments.push({sign,amount:qty,reason:v.reason,child:v.child,status:"Chờ xác nhận",approved:null});
        },[field("sign","Chiều điều chỉnh","Tăng",{choices:["Tăng","Giảm"]}),field("amount","Số đề nghị",1,{type:"number",min:1}),
          field("child","Trẻ hoặc nhóm","Cả nhóm",{choices:["Cả nhóm","T01 · Bảo An","T02 · Minh Anh"]}),field("reason","Lý do","",{type:"textarea"})])];
        if(s.role==="bep"&&a)return [action("Xác nhận số suất",v=>{
          const qty=Number(v.value);
          if(!Number.isInteger(qty)||qty<1||qty>a.amount||(a.sign<0&&qty>required(b)))return {error:"Số xác nhận vượt giới hạn của đề nghị hoặc số cần giao."};
          a.approved=qty;a.status=qty===a.amount?"Đã xác nhận":"Xác nhận một phần";a.feedback=v.feedback;
        },[quantity(a.amount,a.amount),field("feedback","Ghi chú xác nhận","",{required:false})]),reason("Từ chối",undefined,v=>{
          a.approved=0;a.status="Từ chối";a.feedback=v;
        })];
        return [];
      }
      if(s.role==="gv"&&b.original==null)return [action("Chốt suất",v=>{
        if(!Number.isInteger(+v.value)||+v.value<0)return {error:"Nhập số suất nguyên không âm."};
        b.original=+v.value;return "Đã chốt";
      },[quantity(b.planned)])];
      if(s.role==="bep"&&b.original!=null&&!a&&b.delivery==null)return [action("Ghi thực giao",v=>{
        if(!Number.isInteger(+v.value)||+v.value<0)return {error:"Nhập số suất thực giao nguyên không âm."};
        b.delivery={quantity:+v.value,confirmedBy:DemoNav.roles[s.role]};
      },[quantity(required(b))])];
      if(s.role==="gv"&&b.delivery!=null&&!b.receipt)return [action("Ghi thực nhận",v=>{
        const received=Number(v.value);
        if(!Number.isInteger(received)||received<0)return {error:"Nhập số suất thực nhận nguyên không âm."};
        const expected=required(b);
        const mismatch=received!==expected;
        const discrepancyReason=v.reason?.trim();
        if(mismatch&&!discrepancyReason)return {error:"Nhập lý do khi số thực nhận khác số cần giao."};
        b.receipt={required:expected,received,status:mismatch?"Chênh lệch":"Khớp",
          reason:mismatch?discrepancyReason:undefined,confirmedBy:DemoNav.roles[s.role]};
        return "Đã bàn giao";
      },[quantity(b.delivery.quantity),field("reason","Lý do nếu thực nhận khác số cần giao","",{type:"textarea",required:false})])];
      return [];
    },
  });
})();

