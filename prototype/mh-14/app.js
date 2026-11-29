
(() => {
  const {mount,row,field,action,card,facts,note,month,link,badge,money}=Demo;
  const department={gv:"Lớp A",vp:"Văn phòng",kt:"Kế toán",bep:"Bếp"};
  const definitions={
    population:{label:"Sĩ số cuối kỳ",unit:"trẻ",scopes:["Lớp A","Lớp B"],owner:"vp",value:x=>x.enrolled?1:0},
    attendance:{label:"Lượt có mặt",unit:"lượt",scopes:["Lớp A"],owner:"gv",value:x=>x.present?1:0},
    tuition:{label:"Số tiền đã thu",unit:"đ",scopes:["Kế toán"],owner:"kt",value:x=>x.collected},
    meals:{label:"Số suất thực nhận",unit:"suất",scopes:["Lớp A","Lớp B"],owner:"bep",value:x=>x.received},
    // Số biến động sĩ số (LICH_SU_XEP_LOP) của lớp trong kỳ; BC01 phiên 1 duyệt ngày 12/10.
    moves:{label:"Biến động sĩ số",unit:"lượt",scopes:["Lớp A","Lớp B"],owner:"vp",value:()=>1},
  };
  const kinds={vp:"population",gv:"attendance",kt:"tuition",bep:"meals"};
  const sources=[
    {kind:"attendance",scope:"Lớp A",period:"2026-10",key:"CC-A-T01",v:2,present:true},
    {kind:"attendance",scope:"Lớp A",period:"2026-10",key:"CC-A-T02",v:1,present:false},
    {kind:"tuition",scope:"Kế toán",period:"2026-10",key:"BL01",v:1,collected:4000000},
    {kind:"meals",scope:"Lớp A",period:"2026-10",key:"CS01-GN",v:1,received:1},
    {kind:"meals",scope:"Lớp A",period:"2026-10",key:"CS02-GN",v:1,received:24},
  ];
  const definition=r=>definitions[r.kind];
  const current=r=>sources.filter(x=>x.kind===r.kind&&x.scope===r.scope&&x.period===r.period);
  const displayValue=(r,value)=>definition(r).unit==="đ"?money(value):value+" "+definition(r).unit;
  const filterFor=r=>({kind:r.kind,period:r.period,department:department[r.owner],scope:r.scope});
  const reports=[
    {id:"BC01",name:"Biến động sĩ số lớp B",kind:"moves",owner:"vp",scope:"Lớp B",period:"2026-10",type:"Định kỳ",due:"2026-11-03",
      versions:[{no:1,status:"Đã duyệt",value:0,sources:[],feedback:"Đã đối chiếu biến động đến 12/10.",approved:true}]},
    {id:"BC02",name:"Chuyên cần lớp A",kind:"attendance",owner:"gv",scope:"Lớp A",period:"2026-10",type:"Định kỳ",due:"2026-11-03",
      versions:[{no:1,status:"Đã gửi",value:1,sources:sources.filter(x=>x.kind==="attendance").map(x=>({...x}))}]},
    {id:"BC03",name:"Đối soát học phí",kind:"tuition",owner:"kt",scope:"Kế toán",period:"2026-10",type:"Định kỳ",due:"2026-11-03",
      versions:[{no:1,status:"Nháp",value:0,sources:[]}]},
    {id:"BC04",name:"Suất ăn tháng 9",kind:"meals",owner:"bep",scope:"Lớp A",period:"2026-09",type:"Định kỳ",due:"2026-10-03",
      versions:[{no:1,status:"Nháp",value:0,sources:[]}]},
  ];
  const today=Scenario.clock("14")[0];
  const nextMonth=(p)=>{const [y,m]=p.split("-").map(Number);return new Date(Date.UTC(y,m,1)).toISOString().slice(0,7);};
  // Trễ hạn khi đã qua hạn gửi theo thời điểm mẫu mà chưa gửi phiên nào.
  const late=(report)=>report.due<today&&report.versions.every((v)=>v.status==="Nháp");
  for(const r of reports)for(const v of r.versions)if(v.status!=="Nháp")v.filter=filterFor(r);
  const records=[];
  const tabs=[["mine","Báo cáo của tôi","vp gv kt bep"],["inbox","Hộp báo cáo nhận được","bgh"],["school","Tổng hợp toàn trường","bgh"]];
  for(const report of reports) append(report);
  function append(report){for(const [tab] of tabs)records.push(row(report.id,report.name,"Nháp",{tab,report}));}
  const last=r=>r.versions.at(-1);
  const approved=r=>r.versions.filter(v=>v.approved).at(-1);
  const signature=list=>list.map(({key,v})=>key+":"+v).sort().join("|");
  const stale=(r,v)=>signature(current(r))!==signature(v.sources);
  function reportStatus(r,tab){
    const v=tab==="school"?approved(r):last(r);
    if(!v)return "Chưa có bản duyệt";
    if(v.approved&&stale(r,v))return "Cần cập nhật";
    return v.status;
  }
  function snapshot(r,version){
    const rows=current(r);
    Object.assign(version,{value:rows.reduce((sum,x)=>sum+definition(r).value(x),0),sources:rows.map(x=>({...x})),
      filter:filterFor(r),status:"Đã gửi"});
  }
  function sourceChanges(r,v){
    const before=new Map(v.sources.map(x=>[x.key,x.v]));
    const after=new Map(current(r).map(x=>[x.key,x.v]));
    return [...new Set([...before.keys(),...after.keys()])].filter(k=>before.get(k)!==after.get(k)).map(k=>
      [k,!before.has(k)?"Mới khớp · phiên "+after.get(k):!after.has(k)?"Không còn khớp · phiên cũ "+before.get(k):
        "Đổi phiên "+before.get(k)+" → "+after.get(k)]);
  }
  function exportReport(r){
    const v=approved(r);
    if(!v)return {error:"Chưa có bản đã duyệt để xuất."};
    const csvCell=(value)=>{
      const text=String(value);
      const safe=typeof value==="string"&&/^[\s]*[=+@-]/.test(text)?"'"+text:text;
      return '"'+safe.replaceAll('"','""')+'"';
    };
    const csv="\uFEFF"+[["Mã","Báo cáo","Kỳ","Phạm vi","Phiên","Chỉ tiêu","Giá trị","Đơn vị"],
      [r.id,r.name,month(r.period),r.scope,v.no,definition(r).label,v.value,definition(r).unit]]
      .map(row=>row.map(csvCell).join(",")).join("\n");
    const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
    const a=document.createElement("a");a.href=url;a.download=r.id+"-phien-"+v.no+".csv";
    document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);
  }
  let next=10;
  mount({id:"14",title:"Báo cáo",section:"Báo cáo",roles:["vp","gv","kt","bep","bgh"],tabs,records,
    contexts:[field("period","Kỳ báo cáo","2026-10",{choices:[["2026-09","09/2026"],["2026-10","10/2026"],["2026-11","11/2026"]]})],
    visible:(r,s)=>r.report.period===s.period&&(s.tab==="mine"?s.role===r.report.owner:
      s.tab==="inbox"?r.report.versions.some(v=>v.status!=="Nháp"):Boolean(approved(r.report))),
    summary:s=>{
      if(s.tab!=="school")return "";
      const verified=reports.filter(r=>r.period===s.period&&approved(r));
      const missing=Object.entries(department).filter(([key])=>!verified.some(r=>r.owner===key)).map(([,name])=>name);
      return missing.length?note("Thiếu bản đã duyệt · "+missing.join(", "),"warning"):"";
    },
    statusRow:(r)=>reportStatus(r.report,r.tab),
    summaryRow:r=>{
      const report=r.report;
      const v=r.tab==="school"?approved(report):last(report);
      return report.scope+" · Phiên "+v.no+" · "+definition(report).label+": "+(v.status==="Nháp"?"Chưa chụp":displayValue(report,v.value))+
        (late(report)?" · Trễ hạn":"");
    },
    create:s=>s.tab==="mine" ? action("Lập báo cáo",v=>{
      const kind=kinds[s.role], config=definitions[kind];
      const event=v.event?.trim().toUpperCase();
      if(!v.name||!config.scopes.includes(v.scope)||(v.type==="Đột xuất"&&!event))return {error:"Nhập tên, chọn phạm vi hợp lệ và nhập mã sự việc nếu lập báo cáo đột xuất."};
      if(reports.some(r=>v.type==="Định kỳ"&&r.type==="Định kỳ"&&r.kind===kind&&r.owner===s.role&&r.period===s.period&&r.scope===v.scope||
        v.type==="Đột xuất"&&r.type==="Đột xuất"&&r.event===event))
        return {error:"Báo cáo trùng loại/kỳ/bộ phận/phạm vi hoặc mã sự việc."};
      const r={id:"BC"+(++next),name:v.name,kind,type:v.type,scope:v.scope,period:s.period,owner:s.role,event,
        due:v.due,versions:[{no:1,status:"Nháp",value:0,sources:[]}]};
      reports.push(r);append(r);
    },[field("name","Tên báo cáo"),field("type","Hình thức","Định kỳ",{choices:["Định kỳ","Đột xuất"]}),
      field("scope","Phạm vi · "+definitions[kinds[s.role]].label,definitions[kinds[s.role]].scopes[0],
        {choices:definitions[kinds[s.role]].scopes}),field("event","Mã sự việc","",{required:false}),
      field("due","Hạn gửi",nextMonth(s.period)+"-03",{type:"date"})]):null,
    details:(r,s)=>{
      const report=r.report;
      const chosen=r.tab==="school"?approved(report):r.tab==="inbox"?report.versions.filter(v=>v.status!=="Nháp").at(-1):last(report);
      return card("Phạm vi báo cáo",facts([["Hình thức",report.type],["Bộ phận",department[report.owner]],["Phạm vi",report.scope],
        ["Kỳ",month(report.period)],["Hạn",Demo.date(report.due)],["Mã sự việc",report.event],
        ["Loại chỉ tiêu",definition(report).label],["Phiên tổng hợp",approved(report)?.no],["Nguồn mẫu hiện tại",current(report).length]]))+
        (approved(report)&&stale(report,approved(report))?note("Nguồn đã đổi. Tổng hợp giữ phiên duyệt gần nhất cho đến khi phiên mới được duyệt.","warning"):"")+
        [...report.versions].reverse().filter(v=>v.status!=="Nháp"||s.role===report.owner).map(v=>card("Phiên "+v.no+(v===chosen?" · Đang xem":""),
          badge(v.status)+facts([[definition(report).label,v.status==="Nháp"?"Chưa chụp":displayValue(report,v.value)],["Ý kiến",v.feedback]])+
          (v.filter?'<details><summary>Căn cứ và thay đổi nguồn</summary>'+facts([["Điều kiện lọc",v.filter.department+" · "+v.filter.scope+" · "+month(v.filter.period)],
            ["Khóa và phiên lúc chụp",v.sources.map(x=>x.key+" / "+x.v).join(", ")||"Không có bản ghi"],...sourceChanges(report,v)])+"</details>":""))).join("")+
        (report.id==="BC01"&&s.role==="bgh"?'<div class="demo-links">'+link("Xem sĩ số kỳ","05",s.role,{tab:"totals",period:report.period,group:"B"})+"</div>":"");
    },
    actions:(r,s)=>{
      const report=r.report,v=last(report);
      if(s.tab==="school")return [action("Xuất CSV",()=>exportReport(report))];
      if(s.tab==="mine"&&s.role===report.owner){
        if(v.status==="Nháp")return [action("Chụp số liệu và gửi",()=>snapshot(report,v))];
        if(v.status==="Yêu cầu bổ sung"||v.approved&&stale(report,v))return [action("Chụp và gửi phiên mới",()=>{
          const replacement={no:v.no+1};snapshot(report,replacement);report.versions.push(replacement);
        })];
        if(report.id==="BC01"&&v.approved&&current(report).length===0)return [action("Mô phỏng ghi biến động XL01 (MH-05)",()=>{
          sources.push({kind:"moves",scope:"Lớp B",period:report.period,key:"XL01",v:1});
        })];
      }
      if(s.tab==="inbox"&&s.role==="bgh"&&v.status==="Đã gửi")return [
        action("Duyệt báo cáo",()=>{
          if(stale(report,v))return {error:"Nguồn đã đổi từ lúc gửi. Yêu cầu bộ phận bổ sung phiên."};
          v.approved=true;v.status="Đã duyệt";v.feedback="Đã duyệt bản chụp.";
        }),
        action("Yêu cầu bổ sung",({reason})=>{
          if(!reason)return {error:"Nhập nội dung bổ sung."};v.status="Yêu cầu bổ sung";v.feedback=reason;
        },[field("reason","Nội dung bổ sung","",{type:"textarea"})])];
      return [];
    },
  });
})();

