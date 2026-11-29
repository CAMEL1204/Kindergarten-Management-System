
(() => {
  const {mount,row,field,action,transition,reason,card,facts,note,month,money,link}=Demo;
  const children={T01:"Bảo An",T02:"Minh Anh",T03:"Gia Hân"};
  const fees={"2026-10":3500000,"2026-11":3500000};
  const periods=["2026-10","2026-11","2026-12"];
  const dayPrice=25000;
  const waiver={child:"T01",from:"2026-10",until:"2026-12",percent:5,id:"MG01"};
  const fund=[
    row("PT01","Bảo An","Nháp",{tab:"charges",child:"T01",period:"2026-10",days:15,estimate:500000,closed:true,
      pending:false,credit:300000,used:0,old:250000,reason:"Đối chiếu 15 ngày có mặt",longLeave:false}),
    row("PT02","Minh Anh","Chờ duyệt",{tab:"charges",child:"T02",period:"2026-10",days:11,estimate:350000,closed:true,
      pending:true,credit:0,used:0,old:0,reason:"Có đề nghị điều chỉnh có thể đổi Có mặt",longLeave:true}),
    row("PT03","Gia Hân","Đã duyệt",{tab:"charges",child:"T03",period:"2026-10",days:8,estimate:200000,closed:true,
      pending:false,credit:0,used:0,old:0,reason:"Đã đối chiếu",longLeave:false}),
  ];
  const reconciliation=b=>row(b.id,b.name,"Đã đối soát",{tab:"meals",period:b.period,charge:b,
    days:b.days,closed:b.closed,pending:b.pending,reason:b.reason});
  const accounts=fund.map(reconciliation);
  const records=[...fund,...accounts];
  const charge=r=>r.charge||r;
  const held=r=>!r.closed||r.pending;
  const meal=r=>r.days*dayPrice;
  const offsetsFor=b=>accounts.filter(r=>r.charge.child===b.child&&r.offset?.period===b.period).map(r=>r.offset);
  const postedFor=r=>fund.filter(b=>b.child===r.charge.child&&b.luc_phat_hanh).flatMap(b=>
    b.bill.offsets.filter(line=>line.origin===r.period).map(line=>({...line,period:b.period})));
  const totalOffsets=lines=>lines.reduce((total,line)=>total+line.amount,0);
  const discount=r=>r.child===waiver.child&&r.period>=waiver.from&&r.period<waiver.until? Math.min(fees[r.period],Math.floor(fees[r.period]*waiver.percent/100)):0;
  const billFor=b=>b.bill??{fee:fees[b.period],estimate:b.estimate,discount:discount(b),
    offsets:offsetsFor(b),used:b.used,old:b.old,credit:b.credit};
  const sum=b=>b.fee+b.estimate-b.discount+totalOffsets(b.offsets);
  const billFacts=b=>[
    ["Học phí",money(b.fee)],...(b.discount?[["Miễn giảm · "+waiver.id,money(-b.discount)+" ("+waiver.percent+"%)"]]:[]),
    ["Tạm thu tiền ăn",money(b.estimate)],...b.offsets.map(line=>["Bù trừ tiền ăn · kỳ gốc "+month(line.origin),money(line.amount)]),
    ["Cấn từ dư có",money(b.used)],["Số phải nộp",money(sum(b)-b.used)],
    ["Dư có còn dùng",money(b.credit-b.used)],["Nợ kỳ cũ · tham chiếu riêng",money(b.old)],
  ];
  function updateReconciliation(r,v){
    if(v.locked!=="Đã khóa hết"||v.pending!=="Đã xử lý")return {error:"Còn ngày chưa khóa hoặc đề nghị có thể đổi Có mặt."};
    const days=Number(v.days);
    if(!Number.isInteger(days)||days<0||days>31)return {error:"Nhập số ngày từ 0 đến 31."};
    if(!periods.includes(v.period)||v.period<=r.period)return {error:"Kỳ xử lý phải là một kỳ sau kỳ gốc."};
    const b=r.charge;
    const amount=days*dayPrice-b.estimate-totalOffsets(postedFor(r));
    const target=fund.find(bill=>bill.child===b.child&&bill.period===v.period);
    const previous=r.offset&&fund.find(bill=>bill.child===b.child&&bill.period===r.offset.period);
    const unchanged=r.offset?.period===v.period&&r.offset.amount===amount;
    if(!unchanged&&((previous&&previous.status!=="Nháp")||(amount!==0&&target&&target.status!=="Nháp")))
      return {error:"Bảng nhận bù trừ đã trình duyệt, đã duyệt hoặc đã phát hành. Chỉ cập nhật dòng trên bảng nháp."};
    if(target?.status==="Nháp"){
      const otherOffsets=offsetsFor(target).filter(line=>line!==r.offset);
      if(sum({...billFor(target),offsets:otherOffsets})+amount<target.used)
        return {error:"Khoản giảm vượt số còn phải nộp của bảng kỳ xử lý."};
    }
    if(previous&&previous!==target&&sum(billFor(previous))-r.offset.amount<previous.used)
      return {error:"Không thể chuyển khoản bù trừ vì bảng nháp cũ đã dùng dư có."};
    Object.assign(r,{days,closed:true,pending:false,processing:v.period,
      offset:unchanged?r.offset:amount===0?null:{origin:r.period,period:v.period,amount}});
    return "Đã đối soát";
  }
  let next=4;
  mount({id:"12",title:"Bảng phải thu & đối soát tiền ăn",section:"Học phí",roles:["kt","bgh"],
    tabs:[["charges","Bảng phải thu"],["meals","Đối soát tiền ăn"]],records,
    contexts:[field("period","Kỳ thu",periods[0],{choices:periods.map(period=>[period,month(period)])})],
    contextNote:s=>fees[s.period]?"Biểu phí đang áp dụng · "+money(fees[s.period]):"Thiếu biểu phí cho kỳ đã chọn.",
    visible:(r,s)=>r.period===s.period,statusRow:r=>r.tab==="meals"?(held(r)?"Treo":"Đã đối soát"):r.luc_phat_hanh?"Đã phát hành":r.status,
    summaryRow:r=>{
      if(r.tab==="meals")return "Tạm thu "+money(r.charge.estimate)+" · "+(held(r)?"Chưa chốt":r.days+" ngày có mặt");
      const bill=billFor(r);
      return money(sum(bill)-bill.used);
    },
    create:s=>s.role==="kt"&&s.tab==="charges"?action("Lập bảng phải thu",v=>{
      if(!fees[s.period])return {error:"Chưa có biểu phí áp dụng cho kỳ này."};
      if(fund.some((r)=>r.child===v.child&&r.period===s.period))return {error:"Trẻ đã có bảng phải thu trong kỳ."};
      const days=Number(v.days);
      if(!Number.isInteger(days)||days<0||days>31)return {error:"Số ngày có mặt phải từ 0 đến 31."};
      const id="PT"+String(next++).padStart(2,"0");
      const record=row(id,children[v.child],"Nháp",{tab:"charges",child:v.child,period:s.period,days,estimate:350000,closed:v.closed==="Đã khóa",
        pending:false,used:0,credit:v.child==="T01"?300000:0,old:0,longLeave:false,reason:"Ngày chuyên cần chưa khóa"});
      const account=reconciliation(record);
      fund.push(record);accounts.push(account);records.push(record,account);
    },[field("child","Trẻ","T01",{choices:Object.entries(children)}),field("days","Ngày có mặt",14,{type:"number",min:0,max:31}),
      field("closed","Khóa chuyên cần","Đã khóa",{choices:["Đã khóa","Chưa khóa"]})]):null,
    details:(r,s)=>{
      const b=charge(r);
      const bill=billFor(b);
      let basis;
      if(r.tab==="meals"){
        const posted=postedFor(r);
        const applied=totalOffsets(posted);
        const remaining=meal(r)-bill.estimate-applied;
        basis=[["Kỳ gốc",month(r.period)],["Kỳ xử lý",r.processing?month(r.processing):"Chưa chọn"],
          ["Ngày có mặt đã khóa",r.closed?r.days:"Chưa khóa hết"],["Tạm thu kỳ gốc",money(bill.estimate)],
          ["Quyết toán kỳ gốc",held(r)?"Chưa chốt":money(meal(r))],["Đã bù trên bảng phát hành",money(applied)],
          ...posted.map(line=>["Đã bù kỳ "+month(line.period),money(line.amount)]),
          ["Chênh lệch còn lại",held(r)?"Chưa chốt":money(remaining)],
          ["Dòng bù trừ đang chờ phát hành",r.offset?money(r.offset.amount)+" · "+month(r.offset.period):"Không có"],
          ["Lý do",held(r)?r.reason:undefined]];
      }else{
        basis=[["Kỳ thu",month(b.period)],["Trạng thái duyệt",b.status],["Lúc phát hành",b.luc_phat_hanh],["Ghi chú",b.comment]];
      }
      return card("Căn cứ kỳ thu",facts([["Trẻ",b.child],...basis]))+
        card("Khoản phải thu",facts(billFacts(bill)))+
        (b.longLeave?note("Nghỉ dài ngày: giữ 100% học phí theo biểu phí mẫu."):"")+
        (s.role==="bgh"?'<div class="demo-links">'+link("Xem tổng hợp chuyên cần","09",s.role,{tab:"period",period:b.period})+"</div>":"");
    },
    actions:(r,s)=>{
      const b=charge(r);
      if(r.tab==="meals"){
        const later=periods.filter(period=>period>r.period);
        return s.role==="kt"&&later.length?[action("Cập nhật đối soát",v=>updateReconciliation(r,v),
          [field("locked","Các ngày liên quan",r.closed?"Đã khóa hết":"Còn ngày mở",{choices:["Còn ngày mở","Đã khóa hết"]}),
            field("pending","Đề nghị liên quan",r.pending?"Còn chờ":"Đã xử lý",{choices:["Còn chờ","Đã xử lý"]}),
            field("days","Ngày có mặt",r.days,{type:"number",min:0,max:31}),
            field("period","Kỳ xử lý",r.processing??later[0],{choices:later.map(period=>[period,month(period)])})])]:[];
      }
      if(s.role==="kt"&&b.status==="Nháp"){
        const actions=[transition("Trình duyệt","Chờ duyệt")];
        if(b.credit>b.used)actions.push(action("Cấn dư có",v=>{
          const amount=Number(v.amount);
          if(!Number.isInteger(amount)||amount<1||amount>b.credit-b.used||amount>sum(billFor(b))-b.used)return {error:"Số cấn vượt dư còn dùng hoặc số phải nộp."};
          b.used+=amount;
        },[field("amount","Số tiền cấn",b.credit-b.used,{type:"number",min:1})]));
        return actions;
      }
      if(s.role==="bgh"&&b.status==="Chờ duyệt")return [
        transition("Duyệt bảng","Đã duyệt",()=>{b.bill=billFor(b);}),reason("Trả về nháp","Nháp",v=>{b.comment=v;})];
      if(s.role==="kt"&&b.status==="Đã duyệt"&&!b.luc_phat_hanh)return [action("Phát hành thông báo",()=>{
        b.bill=billFor(b);
        b.luc_phat_hanh=new Date().toISOString();
        for(const account of accounts)if(b.bill.offsets.includes(account.offset))account.offset=null;
      })];
      return [];
    },
  });
})();

