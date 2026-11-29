
(() => {
  const {mount,row,field,action,transition,reason,card,facts,note,month,money}=Demo;
  const asOf=Scenario.clock("13")[0];
  const people={T01:Scenario.name("T01"),T02:Scenario.name("T02")};
  // Cùng mã và số tiền với MH-12: học phí 3.700.000 đ, MG02 giảm 10% kỳ 10 của T02, quyết toán tiền ăn 09 của T01 vào kỳ 11.
  const bills=[
    {child:"T02",id:"PT00",period:"2026-09",due:"2026-09-25",amount:3700000,paid:0},
    {child:"T01",id:"PT01",period:"2026-10",due:"2026-10-25",amount:3700000,paid:3700000},
    {child:"T02",id:"PT02",period:"2026-10",due:"2026-10-25",amount:3330000,paid:0},
    {child:"T01",id:"PT11",period:"2026-11",due:"2026-11-25",amount:3730000,paid:0},
  ];
  const receipts=[
    row("BL01",people.T01,"Đã phát hành",{tab:"receipts",child:"T01",amount:4000000,channel:"Chuyển khoản",
      allocations:[{id:"PT01",period:"2026-10",amount:3700000}],credit:300000,uses:[]}),
  ];
  const debts=bills.map(b=>row(b.id,people[b.child],"Còn nợ",{tab:"debts",...b,bill:b}));
  const records=[...receipts,...debts];
  let seq=15;
  const docs=[];
  const reserved=r=>docs.filter((d)=>d.receipt===r&&d.status==="Chờ duyệt").reduce((n,d)=>n+d.amount,0);
  const remaining=r=>(r.credit||0)-r.uses.reduce((n,use)=>n+use.amount,0);
  const available=r=>remaining(r)-reserved(r);
  const due=b=>Math.max(0,b.amount-b.paid);
  const debtState=b=>due(b)===0?"Đã thu":b.due<asOf?"Quá hạn":"Còn nợ";
  const amountField=(v)=>field("amount","Số tiền",v,{type:"number",min:1});
  function allocate(r){
    let cash=r.amount;
    for(const b of bills.filter(x=>x.child===r.child&&due(x)>0).sort((a,b)=>a.period.localeCompare(b.period))){
      if(!cash)break;
      const amount=Math.min(cash,due(b));
      b.paid+=amount;cash-=amount;r.allocations.push({id:b.id,period:b.period,amount});
    }
    r.credit=cash;
  }
  function printReceipt(r){
    const receipt=document.getElementById("drawer-content");
    if(!receipt)return {error:"Chưa mở chi tiết biên lai."};
    window.print();
  }
  mount({id:"13",title:"Thu tiền, biên lai & công nợ",section:"Học phí",roles:["kt","bgh"],records,
    tabs:[["receipts","Biên lai"],["debts","Công nợ"],["docs","Chứng từ điều chỉnh"]],
    contexts:[field("child","Trẻ","",{choices:[["","Tất cả"],...Object.entries(people)]})],
    visible:(r,s)=>!s.child||s.child===r.child,
    statusRow:r=>r.tab==="debts"?debtState(r.bill):r.status,
    summaryRow:r=>r.tab==="debts"?month(r.period)+" · "+money(due(r.bill)):
      money(r.amount)+(r.tab==="receipts"&&r.status==="Đã phát hành"?" · Dư "+money(remaining(r)):""),
    create:s=>s.role==="kt"&&s.tab==="receipts"?action("Ghi nhận thu",v=>{
      const amount=Number(v.amount);
      if(!Number.isInteger(amount)||amount<=0)return {error:"Nhập số tiền nguyên dương."};
      const r=row("BL"+(++seq),people[v.child],v.channel==="Chuyển khoản"?"Chờ đối chiếu":"Đã phát hành",
        {tab:"receipts",child:v.child,amount,channel:v.channel,allocations:[],credit:0,uses:[]});
      if(r.status==="Đã phát hành")allocate(r);
      receipts.push(r);records.push(r);
    },[field("child","Trẻ",s.child||"T01",{choices:Object.entries(people)}),amountField(4000000),
      field("channel","Phương thức","Tiền mặt",{choices:["Tiền mặt","Chuyển khoản"]})]):null,
    details:r=>{
      if(r.tab==="debts")return card("Khoản phải thu",facts([["Kỳ",month(r.period)],["Phải thu",money(r.bill.amount)],
        ["Đã phân bổ",money(r.bill.paid)],["Còn nợ",money(due(r.bill))],["Hạn",Demo.date(r.bill.due)]]))+
        (r.reminder?note("Nhắc nợ gần nhất · "+r.reminder):"");
      if(r.tab==="docs")return card("Hoàn số dư có",facts([["Trẻ",r.child],["Phiếu thu nguồn",r.receipt.id],["Khoản gốc","Không áp dụng"],
        ["Số tiền",money(r.amount)],["Lý do",r.why],["Quyết định",r.comment],["Số dư hiện tại",money(remaining(r.receipt))]]));
      return card("Biên lai "+r.id,facts([["Trẻ",r.child],["Số tiền đã nhận",money(r.amount)],["Hình thức",r.channel],
        ["Đã phân bổ",money(r.allocations.reduce((n,a)=>n+a.amount,0))],["Số dư gốc",money(r.credit)],["Dư hiện còn",money(remaining(r))],
        ["Dư có thể dùng",money(available(r))]]))+
        r.allocations.map((a)=>card(a.id+" · Kỳ "+month(a.period),facts([["Phân bổ",money(a.amount)]]))).join("")+
        r.uses.map((a)=>card(a.kind,facts([["Tham chiếu",a.destination],["Số tiền",money(a.amount)]]))).join("");
    },
    actions:(r,s)=>{
      if(r.tab==="debts")return s.role==="kt"&&due(r.bill)>0?[reason("Ghi nhắc nợ",undefined,v=>{r.reminder=v;})]:[];
      if(r.tab==="docs"){
        if(s.role!=="bgh"||r.status!=="Chờ duyệt"||r.owner===s.role)return [];
        return [action("Duyệt hoàn",()=>{
          if(remaining(r.receipt)<r.amount)return {error:"Số dư nguồn không đủ để hoàn."};
          r.receipt.uses.push({kind:"Hoàn số dư có",destination:r.id,amount:r.amount});return "Đã duyệt";
        }),reason("Từ chối","Từ chối",v=>{r.comment=v;})];
      }
      if(s.role!=="kt")return [];
      if(r.status==="Chờ đối chiếu")return [action("Xác nhận chuyển khoản",()=>{
        allocate(r);return "Đã phát hành";
      })];
      const result=[action("In biên lai",()=>printReceipt(r))];
      if(available(r)>0){
        const nextBills=bills.filter(b=>b.child===r.child&&due(b)>0);
        if(nextBills.length)result.push(action("Cấn vào kỳ sau",v=>{
          const b=nextBills.find(({id})=>id===v.bill), amount=Number(v.amount);
          if(!b||!Number.isInteger(amount)||amount<1||amount>available(r)||amount>due(b))return {error:"Kiểm tra kỳ và số dư còn dùng."};
          b.paid+=amount;r.uses.push({kind:"Cấn trừ",destination:b.id,amount});
        },[field("bill","Khoản kỳ sau",nextBills[0].id,{choices:nextBills.map((b)=>[b.id,b.id+" · "+month(b.period)])}),amountField(available(r))]));
        result.push(action("Lập chứng từ hoàn",v=>{
          const amount=Number(v.amount);
          if(!v.why||!Number.isInteger(amount)||amount<1||amount>available(r))return {error:"Nhập lý do và số tiền nằm trong số dư còn dùng."};
          const doc=row("CT"+(++seq),r.name,"Chờ duyệt",{tab:"docs",child:r.child,amount,why:v.why,receipt:r,owner:s.role});
          docs.push(doc);records.push(doc);
        },[amountField(available(r)),field("why","Lý do hoàn","Trẻ thôi học",{type:"textarea"})]));
      }
      return result;
    },
  });
})();

