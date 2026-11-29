
(() => {
  const {mount,row,field,action,card,facts,note,month,link,e,badge}=Demo;
  const department={gv:"Lớp A",vp:"Văn phòng",kt:"Kế toán",bep:"Bếp"};
  const reports=[
    // Chỉ tiêu là số biến động sĩ số lớp B trong kỳ (lọc LICH_SU_XEP_LOP theo lớp và kỳ). Phiên 1 gửi và duyệt ngày 12/10.
    {id:"BC01",name:"Biến động sĩ số lớp B",owner:"vp",scope:"Lớp B",period:"2026-10",type:"Định kỳ",due:"2026-11-03",current:[],
      versions:[{no:1,status:"Đã duyệt",value:0,sources:[],feedback:"Đã đối chiếu biến động đến 12/10.",approved:true}]},
    {id:"BC02",name:"Chuyên cần lớp A",owner:"gv",scope:"Lớp A",period:"2026-10",type:"Định kỳ",due:"2026-11-03",
      current:[{key:"CC-A-T01",v:2},{key:"CC-A-T02",v:1}],
      versions:[{no:1,status:"Đã gửi",value:2,sources:[{key:"CC-A-T01",v:2},{key:"CC-A-T02",v:1}]}]},
    {id:"BC03",name:"Đối soát học phí",owner:"kt",scope:"Kế toán",period:"2026-10",type:"Định kỳ",due:"2026-11-03",
      current:[{key:"PT01",v:1}],versions:[{no:1,status:"Nháp",value:1,sources:[]}]},
    {id:"BC04",name:"Suất ăn tháng 9",owner:"bep",scope:"Bếp",period:"2026-09",type:"Định kỳ",due:"2026-10-03",
      current:[{key:"CS-09",v:1}],versions:[{no:1,status:"Nháp",value:1,sources:[]}]},
  ];
  const today=Scenario.clock("14")[0];
  const nextMonth=(p)=>{const [y,m]=p.split("-").map(Number);return new Date(Date.UTC(y,m,1)).toISOString().slice(0,7);};
  // Trễ hạn khi chưa từng gửi phiên nào mà đã qua hạn gửi.
  const late=(report)=>report.due<today&&report.versions.every((v)=>v.status==="Nháp");
  const records=[];
  const tabs=[["mine","Báo cáo của tôi","vp gv kt bep"],["inbox","Hộp báo cáo nhận được","bgh"],["school","Tổng hợp toàn trường","bgh"]];
  for(const report of reports) append(report);
  function append(report){for(const [tab] of tabs)records.push(row(report.id,report.name,"Nháp",{tab,report}));}
  const last=r=>r.versions.at(-1);
  const approved=r=>r.versions.filter(v=>v.approved).at(-1);
  const signature=list=>list.map(({key,v})=>key+":"+v).sort().join("|");
  const stale=(r,v)=>signature(r.current)!==signature(v.sources);
  function reportStatus(r,tab){
    const v=tab==="school"?approved(r):last(r);
    if(!v)return "Chưa có bản duyệt";
    if(v.approved&&stale(r,v))return "Cần cập nhật";
    return v.status;
  }
  function snapshot(r,version){
    Object.assign(version,{value:r.current.length,sources:r.current.map(x=>({...x})),status:"Đã gửi"});
  }
  function sourceChanges(r,v){
    const before=new Map(v.sources.map(x=>[x.key,x.v]));
    const after=new Map(r.current.map(x=>[x.key,x.v]));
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
    const csv="\uFEFF"+[["Mã","Báo cáo","Kỳ","Phạm vi","Phiên","Chỉ tiêu"],[r.id,r.name,month(r.period),r.scope,v.no,v.value]]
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
      return report.scope+" · Phiên "+v.no+" · Chỉ tiêu "+v.value+(late(report)?" · Trễ hạn":"");
    },
    create:s=>s.tab==="mine" ? action("Lập báo cáo",v=>{
      if(!v.name||!v.scope||(v.type==="Đột xuất"&&!v.event))return {error:"Nhập tên, phạm vi và mã sự việc nếu lập báo cáo đột xuất."};
      if(reports.some(r=>r.owner===s.role&&(v.type==="Định kỳ"&&r.type==="Định kỳ"&&r.period===s.period&&r.scope===department[s.role]&&r.name===v.name||
        v.type==="Đột xuất"&&r.event===v.event)))return {error:"Báo cáo trùng loại/kỳ/bộ phận/phạm vi hoặc mã sự việc."};
      const r={id:"BC"+(++next),name:v.name,type:v.type,scope:department[s.role],period:s.period,owner:s.role,event:v.event,
        due:v.due,current:[],versions:[{no:1,status:"Nháp",value:0,sources:[]}]};
      reports.push(r);append(r);
    },[field("name","Tên / loại báo cáo"),field("type","Hình thức","Định kỳ",{choices:["Định kỳ","Đột xuất"]}),
      field("scope","Phạm vi bộ phận",department[s.role],{choices:[department[s.role]]}),field("event","Mã sự việc","",{required:false}),
      field("due","Hạn gửi",nextMonth(s.period)+"-03",{type:"date"})]):null,
    details:(r,s)=>{
      const report=r.report;
      const chosen=r.tab==="school"?approved(report):r.tab==="inbox"?report.versions.filter(v=>v.status!=="Nháp").at(-1):last(report);
      return card("Phạm vi báo cáo",facts([["Hình thức",report.type],["Bộ phận",department[report.owner]],["Phạm vi",report.scope],
        ["Kỳ",month(report.period)],["Hạn",Demo.date(report.due)],["Mã sự việc",report.event],
        ["Phiên tổng hợp",approved(report)?.no],["Nguồn hiện tại",report.current.length]]))+
        (approved(report)&&stale(report,approved(report))?note("Nguồn đã đổi. Tổng hợp giữ phiên duyệt gần nhất cho đến khi phiên mới được duyệt.","warning"):"")+
        [...report.versions].reverse().filter(v=>v.status!=="Nháp"||s.role===report.owner).map(v=>card("Phiên "+v.no+(v===chosen?" · Đang xem":""),
          badge(v.status)+facts([["Chỉ tiêu đã chụp",v.value],["Ý kiến",v.feedback]])+
          '<details><summary>Căn cứ và thay đổi nguồn</summary>'+facts([["Điều kiện lọc",report.scope+" · "+month(report.period)],
            ["Khóa và phiên lúc chụp",v.sources.map(x=>x.key+" / "+x.v).join(", ")||"Không có bản ghi"],...sourceChanges(report,v)])+"</details>")).join("")+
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
        if(report.id==="BC01"&&v.approved&&report.current.length===0)return [action("Mô phỏng ghi biến động XL01 (MH-05)",()=>{report.current=[{key:"XL01",v:1}];})];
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

