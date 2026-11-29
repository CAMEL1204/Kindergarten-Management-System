
(() => {
  const {mount,row,field,action,transition,reason,card,facts,note,month,money,link}=Demo;
  const children={T01:"Bảo An",T02:"Minh Anh",T03:"Gia Hân"};
  const fees={"2026-10":3500000,"2026-11":3500000};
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
  const accounts=fund.map((r)=>row(r.id,r.name,"Đã đối soát",{...r,tab:"meals",charge:r}));
  const records=[...fund,...accounts];
  const charge=r=>r.charge||r;
  const held=r=>!r.closed||r.pending;
  const estimate=r=>r.estimate;
  const meal=r=>r.days*dayPrice;
  const discount=r=>r.child===waiver.child&&r.period>=waiver.from&&r.period<waiver.until? Math.min(fees[r.period],Math.floor(fees[r.period]*waiver.percent/100)):0;
  const sum=r=>fees[r.period]+(held(r)?estimate(r):meal(r))-discount(r);
  let next=4;
  mount({id:"12",title:"Bảng phải thu & đối soát tiền ăn",section:"Học phí",roles:["kt","bgh"],
    tabs:[["charges","Bảng phải thu"],["meals","Đối soát tiền ăn"]],records,
    contexts:[field("period","Kỳ thu","2026-10",{choices:[["2026-10","10/2026"],["2026-11","11/2026"],["2026-12","12/2026"]]})],
    contextNote:s=>fees[s.period]?"Biểu phí đang áp dụng · "+money(fees[s.period]):"Thiếu biểu phí cho kỳ đã chọn.",
    visible:(r,s)=>r.period===s.period,statusRow:r=>r.tab==="meals"?(held(charge(r))?"Treo":"Đã đối soát"):r.status,
    summaryRow:r=>r.tab==="meals"?"Tạm thu "+money(r.estimate)+" · "+(held(charge(r))?"Chưa chốt":charge(r).days+" ngày có mặt"):money(sum(r)-r.used),
    create:s=>s.role==="kt"&&s.tab==="charges"?action("Lập bảng phải thu",v=>{
      if(!fees[s.period])return {error:"Chưa có biểu phí áp dụng cho kỳ này."};
      if(fund.some((r)=>r.child===v.child&&r.period===s.period))return {error:"Trẻ đã có bảng phải thu trong kỳ."};
      const days=Number(v.days);
      if(!Number.isInteger(days)||days<0||days>31)return {error:"Số ngày có mặt phải từ 0 đến 31."};
      const id="PT"+String(next++).padStart(2,"0");
      const record=row(id,children[v.child],"Nháp",{tab:"charges",child:v.child,period:s.period,days,estimate:350000,closed:v.closed==="Đã khóa",
        pending:false,used:0,credit:v.child==="T01"?300000:0,old:0,longLeave:false,reason:"Ngày chuyên cần chưa khóa"});
      fund.push(record);records.push(record,row(id,record.name,"Treo",{...record,tab:"meals",charge:record}));
    },[field("child","Trẻ","T01",{choices:Object.entries(children)}),field("days","Ngày có mặt",14,{type:"number",min:0,max:31}),
      field("closed","Khóa chuyên cần","Đã khóa",{choices:["Đã khóa","Chưa khóa"]})]):null,
    details:(r,s)=>{
      const b=charge(r);
      const remain=b.credit-b.used;
      return card("Căn cứ kỳ thu",facts([["Trẻ",b.child],["Kỳ gốc",month(b.period)],["Kỳ xử lý",month(b.processing||b.period)],
        ["Ngày có mặt đã khóa",b.closed?b.days:"Chưa khóa hết"],["Tiền ăn tạm thu",money(estimate(b))],
        ["Chênh lệch tiền ăn",held(b)?"Chưa chốt":money(meal(b)-estimate(b))],["Đối soát",held(b)?"Treo":"Đã đối soát"],["Lý do",held(b)?b.reason:b.comment]]))+
        card("Khoản phải thu",facts([["Học phí",money(fees[b.period])],...(discount(b)?[["Miễn giảm · "+waiver.id,money(-discount(b))+" ("+waiver.percent+"%)"]]:[]),
          ["Tiền ăn",money(held(b)?estimate(b):meal(b))],["Cấn từ dư có",money(b.used)],["Số phải nộp",money(sum(b)-b.used)],
          ["Dư có còn dùng",money(remain)],["Nợ kỳ cũ · tham chiếu riêng",money(b.old)]]))+
        (b.longLeave?note("Nghỉ dài ngày: giữ 100% học phí theo biểu phí mẫu."):"")+
        (s.role==="bgh"?'<div class="demo-links">'+link("Xem tổng hợp chuyên cần","09",s.role,{tab:"period",period:b.period})+"</div>":"");
    },
    actions:(r,s)=>{
      const b=charge(r);
      if(r.tab==="meals")return s.role==="kt"&&held(b)?[action("Cập nhật đối soát",v=>{
        if(v.locked!=="Đã khóa hết"||v.pending!=="Đã xử lý")return {error:"Còn ngày chưa khóa hoặc đề nghị có thể đổi Có mặt."};
        const days=Number(v.days);
        if(!Number.isInteger(days)||days<0||days>31)return {error:"Nhập số ngày từ 0 đến 31."};
        Object.assign(b,{days,closed:true,pending:false,processing:v.period});return "Đã đối soát";
      },[field("locked","Các ngày liên quan","Còn ngày mở",{choices:["Còn ngày mở","Đã khóa hết"]}),
        field("pending","Đề nghị liên quan","Còn chờ",{choices:["Còn chờ","Đã xử lý"]}),
        field("days","Ngày có mặt",b.days,{type:"number",min:0,max:31}),field("period","Kỳ xử lý",b.period,{type:"month"})])]:[];
      if(s.role==="kt"&&b.status==="Nháp"){
        const actions=[transition("Trình duyệt","Chờ duyệt")];
        if(b.credit>b.used)actions.push(action("Cấn dư có",v=>{
          const amount=Number(v.amount);
          if(!Number.isInteger(amount)||amount<1||amount>b.credit-b.used||amount>sum(b)-b.used)return {error:"Số cấn vượt dư còn dùng hoặc số phải nộp."};
          b.used+=amount;
        },[field("amount","Số tiền cấn",b.credit-b.used,{type:"number",min:1})]));
        return actions;
      }
      if(s.role==="bgh"&&b.status==="Chờ duyệt")return [transition("Duyệt bảng","Đã duyệt"),reason("Trả về nháp","Nháp",v=>{b.comment=v;})];
      if(s.role==="kt"&&b.status==="Đã duyệt")return [transition("Phát hành thông báo","Đã phát hành")];
      return [];
    },
  });
})();

