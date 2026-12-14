
(() => {
  const {mount,row,field,action,reason,card,facts,note,month,money}=Demo;
  const asOf=Scenario.clock("13")[0];
  const people={T01:Scenario.name("T01"),T02:Scenario.name("T02")};
  const guardians={T01:"Linh (mẹ Bảo An)",T02:"Hạnh (mẹ Minh Anh)"};
  const saved=DemoNav.readSession("payment-demo-v2",null);
  // Cùng mã và số tiền với MH-12: học phí 3.700.000 đ, MG02 giảm 10% kỳ 10 của T02, quyết toán tiền ăn 09 của T01 vào kỳ 11.
  const bills=saved?.bills??[
    {child:"T02",id:"PT00",period:"2026-09",due:"2026-09-25",amount:3700000,paid:0},
    {child:"T01",id:"PT01",period:"2026-10",due:"2026-10-25",amount:3700000,paid:3700000},
    {child:"T02",id:"PT02",period:"2026-10",due:"2026-10-25",amount:3330000,paid:0},
    {child:"T01",id:"PT11",period:"2026-11",due:"2026-11-25",amount:3730000,paid:0},
  ];
  // BL01 theo seed: chuyển khoản ngày 05/10, đã đối chiếu sao kê.
  const receipts=saved?.receipts??[
    row("BL01",people.T01,"Đã phát hành",{tab:"receipts",child:"T01",amount:4000000,channel:"Chuyển khoản",transaction:"FT26278001",statement:"SK-2026-10-05-012",
      collectedOn:"2026-10-05",payer:guardians.T01,collector:DemoNav.roles.kt,receiptNumber:"BL01",
      allocations:[{id:"PT01",period:"2026-10",amount:3700000}],credit:300000,uses:[]}),
  ];
  const debts=bills.map(b=>row(b.id,people[b.child],"Còn nợ",{tab:"debts",...b,bill:b}));
  const pendingTransfers=saved?.pendingTransfers??[];
  const docs=(saved?.docs??[]).flatMap(({receiptId,...doc})=>{
    const receipt=receipts.find(r=>r.id===receiptId);
    return receipt?[{...doc,receipt}]:[];
  });
  const records=[...receipts,...debts,...pendingTransfers,...docs];
  let seq=saved?.seq??15;
  const reserved=r=>docs.filter((d)=>d.receipt===r&&d.status==="Chờ duyệt").reduce((n,d)=>n+d.amount,0);
  const remaining=r=>(r.credit||0)-r.uses.reduce((n,use)=>n+use.amount,0);
  const available=r=>remaining(r)-reserved(r);
  const due=b=>Math.max(0,b.amount-b.paid);
  const debtState=b=>due(b)===0?"Đã thu":b.due<asOf?"Quá hạn":"Còn nợ";
  const amountField=(v)=>field("amount","Số tiền",v,{type:"number",min:1});
  const waitingForStatement=r=>pendingTransfers.includes(r);
  const transactionCode=value=>value?.trim().toUpperCase()||"";
  function validDate(value){
    if(!/^\d{4}-\d{2}-\d{2}$/.test(value||""))return false;
    const parsed=new Date(value+"T00:00:00Z");
    return Number.isFinite(+parsed)&&parsed.toISOString().slice(0,10)===value;
  }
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
    onApply:()=>DemoNav.writeSession("payment-demo-v2",{seq,bills,receipts,pendingTransfers,
      docs:docs.map(({receipt,...doc})=>({...doc,receiptId:receipt.id}))}),
    tabs:[["receipts","Biên lai"],["debts","Công nợ"],["docs","Chứng từ điều chỉnh"]],
    summary:s=>s.tab==="docs"?note("Luồng đang thao tác được: Hoàn số dư có. Sửa biên lai, điều chỉnh khoản và hoàn chênh lệch thôi học thuộc các loại chứng từ khác, chưa mô phỏng thao tác tại đây."):"",
    contexts:[field("child","Trẻ","",{choices:[["","Tất cả"],...Object.entries(people)]})],
    visible:(r,s)=>!s.child||s.child===r.child,
    statusRow:r=>r.tab==="debts"?debtState(r.bill):waitingForStatement(r)?"Chờ đối chiếu":r.status,
    summaryRow:r=>r.tab==="debts"?month(r.period)+" · "+money(due(r.bill)):
      money(r.amount)+(r.tab==="receipts"&&r.status==="Đã phát hành"?" · Dư "+money(remaining(r)):""),
    create:s=>s.role==="kt"&&s.tab==="receipts"?action("Ghi nhận thu",v=>{
      const amount=Number(v.amount);
      if(!Number.isInteger(amount)||amount<=0)return {error:"Nhập số tiền nguyên dương."};
      if(!Object.hasOwn(people,v.child)||!validDate(v.collectedOn))return {error:"Chọn trẻ và nhập ngày thu hợp lệ."};
      if(!["Tiền mặt","Chuyển khoản"].includes(v.channel))return {error:"Chọn phương thức thu hợp lệ."};
      const payer=v.payer?.trim()||guardians[v.child];
      if(!payer)return {error:"Nhập họ tên người nộp."};
      const transfer=v.channel==="Chuyển khoản";
      const code=transfer?transactionCode(v.transaction):"";
      if(transfer&&!code)return {error:"Nhập mã giao dịch chuyển khoản."};
      if(code&&[...receipts,...pendingTransfers].some(receipt=>receipt.transaction===code))return {error:"Mã giao dịch đã được ghi nhận."};
      const number=++seq;
      const r=row((transfer?"CK":"BL")+number,people[v.child],transfer?"Chờ đối chiếu":"Đã phát hành",
        {tab:"receipts",child:v.child,amount,channel:v.channel,collectedOn:v.collectedOn,payer,collector:DemoNav.roles[s.role],
          transaction:code,receiptNumber:transfer?undefined:"BL"+number,allocations:[],credit:0,uses:[]});
      if(transfer)pendingTransfers.push(r);
      else {allocate(r);receipts.push(r);}
      records.push(r);
    },[field("child","Trẻ",s.child||"T01",{choices:Object.entries(people)}),amountField(4000000),
      field("collectedOn","Ngày thu",asOf,{type:"date"}),
      field("payer","Người nộp (bỏ trống để dùng giám hộ chính)","",{required:false}),
      field("channel","Phương thức","Tiền mặt",{choices:["Tiền mặt","Chuyển khoản"]}),
      field("transaction","Mã giao dịch nếu chuyển khoản","",{required:false})]):null,
    details:r=>{
      if(r.tab==="debts")return card("Khoản phải thu",facts([["Kỳ",month(r.period)],["Phải thu",money(r.bill.amount)],
        ["Đã phân bổ",money(r.bill.paid)],["Còn nợ",money(due(r.bill))],["Hạn",Demo.date(r.bill.due)]]))+
        (r.reminder?note("Nhắc nợ gần nhất · "+r.reminder):"");
      if(r.tab==="docs")return card("Hoàn số dư có",facts([["Trẻ",r.child],["Phiếu thu nguồn",r.receipt.receiptNumber],["Khoản gốc","Không áp dụng"],
        ["Số tiền",money(r.amount)],["Lý do",r.why],["Quyết định",r.comment],["Số dư hiện tại",money(remaining(r.receipt))]]));
      const waiting=waitingForStatement(r);
      return card(waiting?"Chuyển khoản chờ đối chiếu":"Biên lai "+r.receiptNumber,facts([
        ["Trẻ",r.child+" · "+(people[r.child]||"")],["Ngày thu",Demo.date(r.collectedOn)],["Người nộp",r.payer],["Người thu",r.collector],
        [waiting?"Số tiền chờ xác nhận":"Số tiền đã nhận",money(r.amount)],["Hình thức",r.channel],
        ...(r.channel==="Chuyển khoản"?[["Mã giao dịch",r.transaction],["Căn cứ sao kê",r.statement]]:[]),
        ...(waiting?[]:[["Đã phân bổ",money(r.allocations.reduce((n,a)=>n+a.amount,0))],["Nộp thừa ban đầu",money(r.credit)],
          ["Dư hiện còn",money(remaining(r))],["Dư có thể dùng",money(available(r))]]),
      ]))+(waiting?note("Hồ sơ chờ đối chiếu của demo, chưa ghi PHIEU_THU hay phân bổ công nợ. Cần chốt bảng lưu giao dịch và căn cứ sao kê trước khi tích hợp SQLite."):"")+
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
      if(waitingForStatement(r))return [action("Xác nhận chuyển khoản",v=>{
        if(!waitingForStatement(r))return {error:"Giao dịch đã được xác nhận."};
        const reference=v.statement?.trim();
        if(!reference)return {error:"Nhập mã dòng hoặc số chứng từ sao kê để xác nhận."};
        if(!r.transaction||transactionCode(v.bankTransaction)!==r.transaction||Number(v.bankAmount)!==r.amount)
          return {error:"Mã giao dịch và số tiền trên sao kê phải khớp với giao dịch chờ xác nhận."};
        r.statement=reference;
        r.receiptNumber="BL"+r.id.slice(2);
        allocate(r);
        r.id=r.receiptNumber;
        pendingTransfers.splice(pendingTransfers.indexOf(r),1);
        receipts.push(r);
        return "Đã phát hành";
      },[field("statement","Căn cứ sao kê (mã dòng hoặc số chứng từ)"),
        field("bankTransaction","Mã giao dịch trên sao kê"),field("bankAmount","Số tiền trên sao kê","",{type:"number",min:1})])];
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

