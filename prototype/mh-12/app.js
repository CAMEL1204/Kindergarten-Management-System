
(() => {
  const {mount,row,field,action,transition,reason,card,facts,note,month,money,link}=Demo;
  const S=Scenario;
  const today=S.clock("12")[0];
  const attendance=S.attendance();
  const nextMonth=(p)=>{const [y,m]=p.split("-").map(Number);return new Date(Date.UTC(y,m,1)).toISOString().slice(0,7);};
  const fee=(p)=>p>=S.fees.from?S.fees.tuition:0;
  const children=Object.keys(S.named).filter((id)=>S.named[id].spans.length);
  const enrolledIn=(id,p)=>S.named[id].spans.some(([,from,until])=>from<nextMonth(p)+"-01"&&(!until||until>p+"-01"));
  // Đối soát tiền ăn đọc chuyên cần MH-09: chỉ tính ngày Có mặt đã khóa; treo khi kỳ chưa hết, còn ngày mở hoặc còn đề nghị có thể đổi Có mặt.
  function reconcile(child,p){
    const rows=attendance.filter((r)=>r.child===child&&r.date.startsWith(p));
    const reasons=[];
    if(nextMonth(p)+"-01">today)reasons.push("Kỳ chưa kết thúc");
    const open=rows.filter((r)=>S.lockStates[r.date]==="Mở");
    if(open.length)reasons.push("Còn "+open.length+" ngày chưa khóa");
    const pending=rows.filter(S.pendingProposal);
    if(pending.length)reasons.push("Còn đề nghị chờ duyệt ngày "+pending.map((r)=>S.fmt(r.date).slice(0,5)).join(", "));
    const days=rows.filter((r)=>S.lockStates[r.date]!=="Mở"&&r.result==="Có mặt").length;
    return {days,reasons,held:reasons.length>0,amount:days*S.fees.mealPrice,processing:processing(child,p)};
  }
  const waiverOf=(child,p)=>S.waivers.find((w)=>w.child===child&&w.status==="Đã duyệt"&&p>=w.from&&(!w.until||p<w.until));
  const discount=(child,p)=>{const w=waiverOf(child,p);return w?Math.min(fee(p),Math.floor(fee(p)*w.percent/100)):0;};
  // Kỳ xử lý: bảng còn nháp đầu tiên sau kỳ gốc. Bảng đã trình giữ nguyên các khoản quyết toán đã gắn lúc trình.
  function processing(child,p){
    const frozen=charges.find((b)=>b.child===child&&b.settled?.includes(p));
    if(frozen)return frozen.period;
    for(let q=nextMonth(p);q<="2027-12";q=nextMonth(q)){
      const b=charges.find((x)=>x.child===child&&x.period===q);
      if(!b||b.status==="Nháp")return q;
    }
    return "";
  }
  const sourcePeriods=[...new Set(Object.keys(S.lockStates).map((d)=>d.slice(0,7)))];
  const settlement=(child,p)=>sourcePeriods.filter((x)=>x<p&&processing(child,x)===p)
    .map((x)=>({period:x,...reconcile(child,x)})).filter((x)=>!x.held);
  const settledOf=(r)=>r.settled?settlement(r.child,r.period).filter((x)=>r.settled.includes(x.period)):settlement(r.child,r.period);
  const total=(r)=>fee(r.period)-discount(r.child,r.period)+settledOf(r).reduce((n,x)=>n+x.amount,0);
  // Bảng đã trình/duyệt/phát hành mang danh sách kỳ quyết toán cố định (settled).
  const bill=(id,child,period,status,extra={})=>row(id,S.name(child),status,{tab:"charges",child,period,...(status==="Nháp"?{}:{settled:[]}),...extra});
  const charges=[bill("PT00","T02","2026-09","Đã phát hành"),bill("PT01","T01","2026-10","Đã phát hành"),
    bill("PT02","T02","2026-10","Chờ duyệt"),bill("PT03","T05","2026-10","Nháp"),bill("PT04","T09","2026-10","Nháp",{longLeave:true})];
  const meals=[];
  const addMeal=(b)=>meals.push(row(b.id,b.name,"Treo",{tab:"meals",child:b.child,period:b.period,charge:b}));
  charges.forEach(addMeal);
  const records=[...charges,...meals];
  // Mã bảng mới bắt đầu từ PT11 (bảng kỳ 11/2026 của T01 ở MH-13).
  let next=10;
  mount({id:"12",title:"Bảng phải thu & đối soát tiền ăn",section:"Học phí",roles:["kt","bgh"],
    tabs:[["charges","Bảng phải thu"],["meals","Đối soát tiền ăn"]],records,
    contexts:[field("period","Kỳ thu","2026-10",{choices:["2026-08","2026-09","2026-10","2026-11","2026-12"].map((p)=>[p,month(p)])})],
    contextNote:s=>fee(s.period)?"Biểu phí BP01 đang áp dụng · "+money(fee(s.period)):"Thiếu biểu phí cho kỳ đã chọn.",
    visible:(r,s)=>r.period===s.period,statusRow:r=>r.tab==="meals"?(reconcile(r.child,r.period).held?"Treo":"Đã đối soát"):r.status,
    summaryRow:r=>{
      if(r.tab==="charges")return money(total(r));
      const x=reconcile(r.child,r.period);
      return x.days+" ngày có mặt đã khóa · "+(x.held?x.reasons[0]:"quyết toán "+money(x.amount)+" vào kỳ "+month(x.processing));
    },
    create:s=>s.role==="kt"&&s.tab==="charges"?action("Lập bảng phải thu",v=>{
      if(!fee(s.period))return {error:"Chưa có biểu phí áp dụng cho kỳ này."};
      if(!enrolledIn(v.child,s.period))return {error:"Trẻ không thuộc diện đi học trong kỳ (MH-05)."};
      if(charges.some((r)=>r.child===v.child&&r.period===s.period))return {error:"Trẻ đã có bảng phải thu trong kỳ."};
      const record=bill("PT"+String(++next).padStart(2,"0"),v.child,s.period,"Nháp");
      charges.push(record);records.push(record);addMeal(record);records.push(meals.at(-1));
    },[field("child","Trẻ","T01",{choices:children.map((id)=>[id,id+" · "+S.name(id)])})]):null,
    details:(r,s)=>{
      const b=r.charge||r;
      const x=reconcile(b.child,b.period);
      const w=waiverOf(b.child,b.period);
      const settled=settledOf(b);
      return card("Đối soát tiền ăn kỳ "+month(b.period),facts([["Trẻ",b.child+" · "+S.name(b.child)],["Kỳ gốc",month(b.period)],["Kỳ xử lý",month(x.processing)],
        ["Ngày có mặt đã khóa",x.days],["Tạm tính tiền ăn",money(x.amount)],["Đối soát",x.held?"Treo":"Đã đối soát"],["Lý do treo",x.reasons.join(" · ")||"Không"]]))+
        card("Khoản phải thu kỳ "+month(b.period),facts([["Học phí",money(fee(b.period))],...(w?[["Miễn giảm · "+w.id,money(-discount(b.child,b.period))+" ("+w.percent+"%)"]]:[]),
          ...settled.map((t)=>["Quyết toán tiền ăn kỳ "+month(t.period),money(t.amount)+" ("+t.days+" ngày)"]),["Số phải nộp",money(total(b))]]))+
        (b.child==="T01"?note("Dư có 300.000 đ từ biên lai BL01 được cấn ở MH-13, không cấn tại đây.","info"):"")+
        (b.longLeave?note("Nghỉ dài ngày: giữ 100% học phí theo biểu phí."):"")+
        '<div class="demo-links">'+(s.role==="bgh"?link("Xem chuyên cần kỳ","09",s.role,{tab:"period",period:b.period})+" ":"")+
        link("Thu tiền & công nợ","13",s.role,{child:b.child})+"</div>";
    },
    actions:(r,s)=>{
      const b=r.charge||r;
      if(r.tab==="meals")return s.role==="kt"&&reconcile(b.child,b.period).held?[action("Đối soát lại từ chuyên cần",()=>{
        const x=reconcile(b.child,b.period);
        if(x.held)return {error:"Vẫn treo: "+x.reasons.join(" · ")+"."};
      })]:[];
      if(s.role==="kt"&&b.status==="Nháp")return [transition("Trình duyệt","Chờ duyệt",()=>{b.settled=settlement(b.child,b.period).map((x)=>x.period);})];
      if(s.role==="bgh"&&b.status==="Chờ duyệt")return [transition("Duyệt bảng","Đã duyệt"),reason("Trả về nháp","Nháp",v=>{b.comment=v;delete b.settled;})];
      if(s.role==="kt"&&b.status==="Đã duyệt")return [transition("Phát hành thông báo","Đã phát hành")];
      return [];
    },
  });
})();
