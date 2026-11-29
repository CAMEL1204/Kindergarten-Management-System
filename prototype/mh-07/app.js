
(() => {
  const {mount,row,field,action,reason,facts,card,note,date}=Demo;
  const people={GV01:"Nguyễn Ngọc Mai",GV03:"Trần Thu Trang",GV04:"Đặng Minh Vân"};
  const entries=DemoNav.readSession("scheduling",[
    row("PA01","Phương án tháng 9","Đã duyệt",{tab:"plans",owner:"vp",from:"2026-09-01",person:"GV01",group:"A",shift:"Sáng",summary:"Chủ nhiệm lớp A đến trước 15/10"}),
    row("PA02","Phương án thay đổi 15/10","Chờ duyệt",{tab:"plans",owner:"vp",from:"2026-10-15",person:"GV03",group:"A",shift:"Sáng",
      previous:"LC01",summary:"Thay PA01 · hiệu lực 15/10"}),
    row("LC01","Lịch lớp A · Nguyễn Ngọc Mai","Có hiệu lực",{tab:"schedule",person:"GV01",group:"A",from:"2026-09-01",until:"2026-10-14",shift:"Sáng",summary:"PA01 · đến hết 14/10"}),
    row("LT01","Nguyễn Ngọc Mai · trực lớp A","Có hiệu lực",{tab:"mine",person:"GV01",group:"A",from:"2026-10-13",until:"2026-10-13",shift:"Sáng",summary:"Phân công ngày 13/10"}),
    row("DN01","Trần Thu Trang · Nghỉ phép","Đã duyệt",{tab:"leave",person:"GV03",from:"2026-10-16",until:"2026-10-16",summary:"Đơn nghỉ 16/10",why:"Nghỉ phép"}),
    row("BD01","Trần Thu Trang · Tạm nghỉ NV04","Đã duyệt",{tab:"absence",person:"GV03",from:"2026-10-19",until:"2026-10-30",summary:"Biến động nhân sự",why:"Tạm nghỉ theo quyết định"}),
    row("PDT01","Đặng Minh Vân · Dạy thay 16/10","Chờ duyệt",{tab:"sub",owner:"vp",person:"GV04",replaces:"GV03",basis:"DN01",
      group:"A",shift:"Sáng",from:"2026-10-16",until:"2026-10-16",summary:"Căn cứ đơn nghỉ DN01"}),
  ]);
  const staffChanges=DemoNav.readSession("staff-changes",null);
  if(staffChanges){
    for(let i=entries.length-1;i>=0;i--)if(entries[i].tab==="absence")entries.splice(i,1);
    for(const change of staffChanges.filter(r=>r.type==="Tạm nghỉ"&&r.status==="Đã xác nhận"&&r.until)){
      entries.push(row(change.id,change.name+" · Tạm nghỉ NV04","Đã duyệt",
        {tab:"absence",person:change.person,from:change.from,until:change.until,summary:"Biến động đã xác nhận",why:change.why}));
    }
  }
  let sequence=DemoNav.readSession("scheduling-sequence",10);
  const personChoices=Object.entries(people);
  const schedule=()=>entries.filter(r=>r.tab==="schedule");
  // Ngày kết thúc hiển thị trên prototype là ngày cuối vẫn có hiệu lực.
  const overlaps=(a,b)=>(!a.until||b.from<=a.until)&&(!b.until||a.from<=b.until);
  const covers=(a,b)=>a.from<=b.from&&(!a.until||(b.until&&b.until<=a.until));
  const regular=r=>!r.replaces;
  function dayBefore(date){
    const day=new Date(date+"T00:00:00Z");
    day.setUTCDate(day.getUTCDate()-1);
    return day.toISOString().slice(0,10);
  }
  function conflict(v, exception){
    const clash=schedule().find(r=>r!==exception&&overlaps(r,v)&&(
      (r.shift===v.shift&&(r.person===v.person||r.group===v.group))||
      (regular(r)&&regular(v)&&r.group===v.group)
    ));
    if(!clash)return "";
    return (clash.shift===v.shift?"Trùng ca":"Trùng chủ nhiệm")+" với lịch "+clash.id+" · lớp "+clash.group+" · ca "+clash.shift+".";
  }
  function checkPlan(v){
    const previous=schedule().find(r=>r.id===v.previous);
    if(v.previous&&(!previous||!regular(previous)||previous.group!==v.group||previous.shift!==v.shift||
      previous.from>=v.from||(previous.until&&previous.until<dayBefore(v.from))))
      return "Dòng bị thay phải là lịch thường liền trước của cùng lớp và ca.";
    return conflict(v,previous);
  }
  const common=(v={})=>[field("person","Giáo viên",v.person||"GV03",{choices:personChoices}),field("group","Lớp",v.group||"A",{choices:["A","B"]}),
    field("shift","Ca",v.shift||"Sáng",{choices:["Sáng","Chiều"]}),field("from","Từ ngày",v.from||"2026-10-19",{type:"date"})];
  const planFields=(v={})=>[...common(v),field("previous","Lịch thường bị thay",v.previous||"",{required:false,
    choices:[["","Không thay lịch"],...schedule().filter(regular).map(r=>[r.id,r.id+" · lớp "+r.group+" · "+r.shift+" · "+people[r.person]])]})];
  function checkSub(v){
    const basis=entries.find((r)=>r.id===v.basis&&["leave","absence"].includes(r.tab)&&r.status==="Đã duyệt");
    if(!basis||basis.person!==v.replaces||v.person===v.replaces||v.from<basis.from||v.until>basis.until||v.until<v.from)
      return "Căn cứ phải thuộc giáo viên vắng và bao trọn khoảng dạy thay.";
    const original=schedule().find(r=>regular(r)&&r.person===v.replaces&&r.group===v.group&&r.shift===v.shift&&covers(r,v));
    if(!original)return "Không có lịch gốc của giáo viên vắng bao trọn lớp, ca và khoảng dạy thay.";
    if(entries.some(r=>["leave","absence"].includes(r.tab)&&r.status==="Đã duyệt"&&r.person===v.person&&overlaps(r,v)))
      return "Giáo viên được chọn dạy thay đang nghỉ trong khoảng này.";
    return conflict(v,original);
  }
  function create(s) {
    if(s.tab==="plans"&&s.role==="vp")return action("Lập phương án",(v)=>{
      const error=checkPlan(v);if(error)return {error};
      entries.push(row("PA"+(++sequence),"Phương án lớp "+v.group,"Nháp",{tab:"plans",owner:s.role,...v,summary:v.shift+" · từ "+date(v.from)}));
    },planFields());
    if(s.tab==="leave"&&s.role==="gv")return action("Gửi đơn nghỉ",(v)=>{
      const days=DemoNav.workingDays(v.from,v.until);
      if(!v.why||days<1||days>5)return {error:"Đơn nghỉ phải có lý do và từ 1 đến 5 ngày làm việc."};
      entries.push(row("DN"+(++sequence),people.GV01+" · Đơn nghỉ","Chờ duyệt",{tab:"leave",owner:s.role,person:"GV01",...v,summary:days+" ngày làm việc"}));
    },[field("from","Từ ngày","2026-10-19",{type:"date"}),field("until","Đến hết ngày","2026-10-20",{type:"date"}),field("why","Lý do","",{type:"textarea"})]);
    if(s.tab==="sub"&&s.role==="vp")return action("Lập phiếu dạy thay",(v)=>{
      const error=checkSub(v);if(error)return {error};
      entries.push(row("PDT"+(++sequence),people[v.person]+" · Dạy thay","Chờ duyệt",{tab:"sub",owner:s.role,...v,summary:"Căn cứ "+v.basis}));
    },[...common({person:"GV04"}),field("until","Đến hết ngày","2026-10-30",{type:"date"}),
      field("replaces","Thay cho","GV03",{choices:personChoices}),
      field("basis","Căn cứ duy nhất","BD01",{choices:entries.filter((r)=>["leave","absence"].includes(r.tab)&&r.status==="Đã duyệt")
        .map((r)=>[r.id,(r.tab==="leave"?"Đơn nghỉ":"Tạm nghỉ NV04")+" · "+r.id])})]);
  }
  mount({id:"07",title:"Phân công & lịch",section:"Nhân sự & lịch",roles:["vp","bgh","gv"],records:entries,create,
    onApply:()=>{
      DemoNav.writeSession("scheduling",entries);
      DemoNav.writeSession("scheduling-sequence",sequence);
    },
    tabs:[["plans","Phương án","vp bgh"],["schedule","Lịch hiệu lực","vp bgh"],["leave","Đơn nghỉ"],["sub","Dạy thay","vp bgh"],["mine","Lịch của tôi","gv"]],
    visible:(r,s)=>s.role!=="gv"||r.person==="GV01",
    details:r=>card("Lịch, căn cứ và phạm vi",facts([["Giáo viên",people[r.person]],["Lớp",r.group],["Ca",r.shift],
      ["Từ ngày",date(r.from)],["Đến hết ngày",date(r.until)],["Thay cho",people[r.replaces]],["Căn cứ vắng",r.basis],
      ...(r.previous?[["Lịch thường bị thay",r.previous]]:[]),
      ["Lý do / ý kiến",r.comment||r.why]]))+(r.group==="B"?note("Cần bổ sung giáo viên để đủ định mức.","warning"):""),
    actions:(r,s)=>{
      if(r.tab==="plans"&&r.status==="Nháp"&&r.owner===s.role)return [
        action("Gửi duyệt",()=>{
          const error=checkPlan(r);
          return error?{error}:"Chờ duyệt";
        }),action("Sửa phương án",(v)=>{
          const error=checkPlan(v);if(error)return {error};
          Object.assign(r,v,{summary:v.shift+" · từ "+date(v.from)});
        },planFields(r))];
      if(s.role!=="bgh"||r.status!=="Chờ duyệt"||r.owner===s.role)return [];
      return [action("Duyệt",()=>{
        if(r.tab==="plans"){
          const error=checkPlan(r);if(error)return {error};
          const previous=schedule().find(line=>line.id===r.previous);
          if(previous)previous.until=dayBefore(r.from);
          entries.push(row("LC-"+r.id,"Lớp "+r.group+" · "+people[r.person],"Có hiệu lực",{tab:"schedule",person:r.person,group:r.group,shift:r.shift,from:r.from,summary:r.id}));
        }
        if(r.tab==="sub"){
          const error=checkSub(r);if(error)return {error};
          entries.push(row("LC-"+r.id,"Lớp "+r.group+" · "+people[r.person],"Dạy thay",{tab:"schedule",person:r.person,replaces:r.replaces,
            group:r.group,shift:r.shift,from:r.from,until:r.until,basis:r.basis,summary:r.id+" · "+r.basis}));
        }
        return "Đã duyệt";
      }),reason(r.tab==="plans"?"Trả về nháp":"Từ chối",r.tab==="plans"?"Nháp":"Từ chối",(v)=>{r.comment=v;})];
    },
  });
})();

