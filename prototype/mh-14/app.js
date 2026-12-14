"use strict";

(() => {
  const {mount,row,field,action,card,facts,note,month,link,badge,money}=Demo;
  const department={gv:"Giáo viên",vp:"Giáo vụ",kt:"Kế toán",bep:"Bếp"};
  const kinds={vp:"SS",gv:"CC",kt:"THU",bep:"SUAT"};
  const school="Toàn trường";
  const covers=(record,day)=>record.from<=day&&(!record.until||day<record.until);
  const definitions={
    SS:{name:"Sĩ số",label:"Sĩ số cuối kỳ",unit:"trẻ",value:()=>1},
    CC:{name:"Chuyên cần",label:"Lượt có mặt đã khóa",unit:"lượt",value:()=>1},
    THU:{name:"Thu học phí",label:"Thực thu hiệu lực",unit:"đ",value:source=>source.paid-source.refunded},
    SUAT:{name:"Suất ăn",label:"Suất thực giao",unit:"suất",value:source=>source.delivered},
  };
  // Dữ liệu minh họa rút từ seed SQL. Bản mở qua máy chủ lấy số liệu từ SQLite.
  const placement=[
    {key:2,v:2,tre:1,scope:"A",from:"2026-09-01",until:"2026-10-20"},
    {key:3,v:1,tre:2,scope:"A",from:"2026-09-01",until:"2026-11-01"},
    {key:5,v:1,tre:1,scope:"B",from:"2026-10-20"},
    {key:6,v:1,tre:3,scope:"Mầm",from:"2026-04-06",until:"2026-06-01"},
  ];
  const attendances=[
    {key:1,v:1,scope:"A",day:"2026-10-12",locked:true,present:true},
    {key:2,v:1,scope:"A",day:"2026-10-12",locked:true,present:false},
    {key:3,v:1,scope:"A",day:"2026-10-13",locked:true,present:true},
    {key:4,v:1,scope:"A",day:"2026-10-13",locked:true,present:false},
  ];
  const receipts=[
    {key:1,v:1,tre:1,day:"2026-10-05",issued:true,paid:4000000,refunded:0},
    {key:2,v:1,tre:2,day:"2026-10-06",issued:true,paid:4000000,refunded:0},
  ];
  const meals=[{key:1,v:1,scope:"A",day:"2026-10-12",delivered:1}];
  const scenario=DemoNav.params.get("scenario")==="1";
  const transfer=placement[2];
  if(scenario){
    placement.splice(2,1);
    placement[0]={...placement[0],v:1,until:null};
  }else{
    // Sáu khoảng xếp lớp mỗi lớp từ seed_demo_rosters.sql, giữ nguyên khóa nguồn mẫu.
    for(const [scope,first,from,until] of [
      ["A",7,"2026-09-01"],["B",13,"2026-09-01"],["Mầm",19,"2025-09-01","2026-06-30"],["C",25,"2026-09-01"],
    ]){
      for(let key=first;key<first+6;key++)placement.push({key,v:1,scope,from,until});
    }
  }
  const today=Scenario.clock("14")[0];
  const scopeName=scope=>scope===school?scope:"Lớp "+scope;
  const plan={kind:"SS",scope:"B",period:"2026-10",owner:"vp",due:"2026-11-02"};
  const sameContext=(r,x)=>r.kind===x.kind&&r.scope===x.scope&&r.period===x.period&&r.owner===x.owner;
  const deadline=r=>r.type==="Đột xuất"?r.due:sameContext(r,plan)?plan.due:null;
  const formatCode=(kind,period,number)=>["BC",kind,period.replace("-",""),String(number).padStart(4,"0")].join("-");
  const definition=r=>definitions[r.kind];
  const metricName=r=>r.kind+" · "+definition(r).name;
  function current(r){
    const [year,mo]=r.period.split("-").map(Number);
    const end=new Date(Date.UTC(year,mo,0)).toISOString().slice(0,10);
    const includes=scope=>r.scope===school||scope===r.scope;
    const inPeriod=source=>source.day.slice(0,7)===r.period;
    switch(r.kind){
      case "SS":return placement.filter(source=>includes(source.scope)&&covers(source,end));
      case "CC":return attendances.filter(source=>inPeriod(source)&&includes(source.scope)&&source.locked&&source.present);
      case "THU":return receipts.filter(source=>inPeriod(source)&&source.issued&&(r.scope===school||
        placement.some(interval=>interval.tre===source.tre&&includes(interval.scope)&&covers(interval,source.day))));
      case "SUAT":return meals.filter(source=>inPeriod(source)&&includes(source.scope));
    }
  }
  const displayValue=(r,value)=>definition(r).unit==="đ"?money(value):value+" "+definition(r).unit;
  const reports=[
    {...plan,id:"BC01",name:"Sĩ số · Lớp B",type:"Định kỳ",versions:[
      {no:1,status:"Đã duyệt",value:0,sources:[],note:"Chốt tháng 10",feedback:"Đủ căn cứ lúc gửi",approved:true},
      ...(scenario?[]:[{no:2,status:"Đã gửi",value:1,sources:[transfer],note:"Gửi lại sau chuyển lớp hồi tố",late:true}]),
    ]},
    {...plan,id:"BC02",name:"Sĩ số · Kiểm tra phòng học lớp B",type:"Đột xuất",due:null,
      event:"SV-PHONG-HOC",eventText:"Kiểm tra phòng học",
      versions:[{no:1,status:"Nháp",note:"Kiểm tra phòng học"}]},
    {...plan,id:"BC03",name:"Sĩ số · Rà soát nhân lực lớp B",type:"Đột xuất",due:null,
      event:"SV-NHAN-LUC",eventText:"Rà soát nhân lực",
      versions:[{no:1,status:"Nháp",note:"Rà soát nhân lực"}]},
  ];
  const records=[];
  const tabs=[["mine","Báo cáo của tôi","vp gv kt bep"],["inbox","Báo cáo đã nhận","bgh"],["school","Tổng hợp toàn trường","bgh"]];
  const append=report=>tabs.forEach(([tab])=>records.push(row(report.id,report.name,"Nháp",{tab,report})));
  reports.forEach(append);
  const last=r=>r.versions.at(-1);
  const submitted=r=>r.versions.filter(v=>v.status!=="Nháp").at(-1);
  const approved=r=>r.versions.filter(v=>v.approved).at(-1);
  const selected=(r,tab)=>tab==="school"?approved(r):tab==="inbox"?submitted(r):last(r);
  const signature=list=>list.map(({key,v})=>key+":"+v).sort().join("|");
  const stale=(r,v)=>signature(current(r))!==signature(v.sources);
  const status=(r,v)=>v.approved&&stale(r,v)?"Cần cập nhật":v.status;
  function snapshot(r,v){
    const sources=current(r).map(source=>({...source}));
    const due=deadline(r);
    Object.assign(v,{value:sources.reduce((sum,source)=>sum+definition(r).value(source),0),sources,
      status:"Đã gửi",late:Boolean(due&&today>due)});
  }
  function sourceChanges(r,v){
    const before=new Map(v.sources.map(({key,v})=>[key,v]));
    const after=new Map(current(r).map(({key,v})=>[key,v]));
    return [...new Set([...before.keys(),...after.keys()])].filter(key=>before.get(key)!==after.get(key)).map(key=>
      [String(key),!before.has(key)?"Mới khớp · phiên "+after.get(key):!after.has(key)?"Không còn khớp":
        "Đổi phiên "+before.get(key)+" → "+after.get(key)]);
  }
  const reportHeadings = ["Mã hồ sơ","Tên báo cáo","Mã chỉ tiêu","Kỳ","Bộ phận","Phạm vi","Hình thức",
    "Phiên","Trạng thái","Giá trị lúc gửi","Trễ hạn","Ghi chú","Phản hồi"];
  const reportCells = (r, v) => [r.id,r.name,r.kind,month(r.period),department[r.owner],scopeName(r.scope),
    r.type,v.no,status(r,v),v.value,v.late ? "Có" : "",v.note,v.feedback];
  let next=reports.length;
  mount({id:"14",title:"Báo cáo",section:"Báo cáo",roles:["vp","gv","kt","bep","bgh"],tabs,records,
    exportHeadings:reportHeadings, exportRow:(r,s)=>reportCells(r.report,selected(r.report,s.tab)),
    exportDetail:r=>r.tab==="school" && {
      filename:"MH-14-school-" + r.report.id + "-phien-" + selected(r.report,r.tab).no,
      headings:reportHeadings, rows:[reportCells(r.report,selected(r.report,r.tab))],
    },
    contexts:[field("period","Kỳ báo cáo","2026-10",{choices:["2026-09","2026-10","2026-11"].map(p=>[p,month(p)])})],
    visible:(r,s)=>r.report.period===s.period&&(s.tab==="mine"?s.role===r.report.owner:Boolean(selected(r.report,s.tab))),
    summary:s=>{
      if(s.tab!=="school")return "";
      if(s.period!==plan.period)return note("Chưa có kế hoạch","warning");
      const report=reports.find(r=>r.type==="Định kỳ"&&sameContext(r,plan));
      const v=submitted(report);
      return v&&status(report,v)==="Đã duyệt"?note("Đã đủ · 1/1 đã duyệt","success"):
        note("Chưa đủ · Sĩ số lớp B: "+(v?status(report,v):"Chưa gửi"),"warning");
    },
    statusRow:r=>{
      const v=selected(r.report,r.tab);
      return v?status(r.report,v):"";
    },
    summaryRow:r=>{
      const report=r.report,v=selected(report,r.tab);
      return scopeName(report.scope)+" · "+metricName(report)+" · Phiên "+v.no+
        (v.value==null?"":": "+displayValue(report,v.value))+(v.late?" · Trễ hạn":"");
    },
    create:s=>{
      if(s.tab!=="mine")return null;
      const kind=kinds[s.role],scopes=s.role==="gv"?["A"]:["A","B","C","Mầm",school];
      return action("Lập báo cáo · "+kind,v=>{
        const adHoc=v.type==="Đột xuất";
        const event=adHoc?v.event.trim().toUpperCase():null;
        if(adHoc&&(!event||!v.eventText.trim()))return {error:"Nhập mã và nội dung sự việc cho báo cáo đột xuất."};
        const draft={kind,type:v.type,scope:v.scope,period:s.period,owner:s.role};
        if(reports.some(r=>sameContext(r,draft)&&r.type===draft.type&&(!adHoc||r.event===event))){
          return {error:"Kỳ và phạm vi này đã có báo cáo định kỳ hoặc đã có báo cáo cho sự việc."};
        }
        const report={...draft,id:formatCode(kind,s.period,++next),event,eventText:adHoc?v.eventText:null,due:adHoc?v.due:null,
          name:v.name.trim()||definitions[kind].name+" · "+scopeName(v.scope),
          versions:[{no:1,status:"Nháp",note:v.note}]};
        reports.push(report);append(report);
      },[field("name","Tên báo cáo","",{required:false}),
        field("type","Hình thức","Định kỳ",{choices:["Định kỳ","Đột xuất"]}),
        field("scope","Phạm vi",scopes[0],{choices:scopes.map(scope=>[scope,scopeName(scope)])}),
        field("event","Mã sự việc đột xuất","",{required:false}),
        field("eventText","Nội dung sự việc","",{required:false}),
        field("due","Hạn gửi riêng","",{type:"date",required:false}),
        field("note","Ghi chú","",{type:"textarea",required:false})]);
    },
    details:(r,s)=>{
      const report=r.report,chosen=selected(report,r.tab);
      return card("Hồ sơ báo cáo",facts([["Mã hồ sơ",report.id],["Mã chỉ tiêu",metricName(report)],
        ["Hình thức",report.type],["Bộ phận",department[report.owner]],["Phạm vi",scopeName(report.scope)],
        ["Kỳ",month(report.period)],["Hạn",deadline(report)?Demo.date(deadline(report)):""],
        ["Mã sự việc",report.event],["Nội dung sự việc",report.eventText]]))+
        [...report.versions].reverse().filter(v=>v.status!=="Nháp"||s.role===report.owner).map(v=>
          card("Phiên "+v.no+(v===chosen?" · Đang xem":""),badge(status(report,v))+facts([
            [definition(report).label,v.value==null?"Chưa chụp":displayValue(report,v.value)],
            ["Ghi chú",v.note],["Phản hồi",v.feedback]])+(v.sources?'<details><summary>Căn cứ và thay đổi nguồn</summary>'+
            facts([["Khóa và phiên lúc gửi",v.sources.map(x=>x.key+" / "+x.v).join(", ")||"Không có bản ghi"],
              ...sourceChanges(report,v)])+"</details>":""))).join("")+
        (report.id==="BC01"&&s.role==="bgh"?'<div class="demo-links">'+
          link("Xem sĩ số","05",s.role,{tab:"totals",period:report.period,group:"B"})+"</div>":"");
    },
    actions:(r,s)=>{
      const report=r.report,v=selected(report,s.tab);
      if(s.tab==="mine"&&s.role===report.owner){
        const noteField=[field("note","Ghi chú",v.note||"",{type:"textarea",required:false})];
        if(v.status==="Nháp")return [action("Cập nhật nháp",({note})=>{v.note=note;},noteField),
          action("Gửi báo cáo",()=>snapshot(report,v))];
        if(scenario&&report.id==="BC01"&&v.approved&&!current(report).length)
          return [action("Mô phỏng ghi chuyển lớp hồi tố",()=>{
            placement[0]={...placement[0],v:2,until:"2026-10-20"};placement.push(transfer);
          })];
        if(v.status!=="Đã gửi")return [action("Lập phiên mới",({note})=>{
          report.versions.push({no:v.no+1,status:"Nháp",note});
        },noteField)];
      }
      if(s.tab==="inbox"&&v.status==="Đã gửi")return [
        action("Duyệt báo cáo",()=>{v.approved=true;v.status="Đã duyệt";v.feedback="Đã duyệt bản chụp."}),
        action("Yêu cầu bổ sung",({reason})=>{
          if(!reason.trim())return {error:"Nhập nội dung bổ sung."};
          v.status="Yêu cầu bổ sung";v.feedback=reason;
        },[field("reason","Nội dung bổ sung","",{type:"textarea"})]),
      ];
      return [];
    },
  });
})();
