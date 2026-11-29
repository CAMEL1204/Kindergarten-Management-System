
(() => {
  const {mount,row,field,action,transition,reason,facts,card,note,date}=Demo;
  const S=Scenario;
  const ids=["GV01","GV03","GV04","GV05"];
  const people=Object.fromEntries(ids.map((id)=>[id,S.staff[id].name]));
  // Đủ điều kiện đứng lớp theo MH-06 (GV04 hết hạn chứng chỉ, thiếu giấy khám).
  const eligible={GV01:true,GV03:true,GV04:false,GV05:true};
  const entries=[
    row("PA01","Phương án tháng 9 · ca sáng","Đã duyệt",{tab:"plans",owner:"vp",from:"2026-09-01",person:"GV01",group:"A",shift:"Sáng",summary:"Chủ nhiệm lớp A ca sáng"}),
    row("PA00","Phương án tháng 9 · ca chiều","Đã duyệt",{tab:"plans",owner:"vp",from:"2026-09-01",person:"GV03",group:"A",shift:"Chiều",summary:"Lớp A ca chiều"}),
    row("PA02","Phương án lớp B từ 02/11","Chờ duyệt",{tab:"plans",owner:"vp",from:"2026-11-02",person:"GV03",group:"B",shift:"Sáng",summary:"Bổ sung giáo viên lớp B sau tạm nghỉ"}),
    row("LC01","Lớp A · "+people.GV01,"Có hiệu lực",{tab:"schedule",person:"GV01",group:"A",from:"2026-09-01",shift:"Sáng",summary:"PA01"}),
    row("LC02","Lớp A · "+people.GV03,"Có hiệu lực",{tab:"schedule",person:"GV03",group:"A",from:"2026-09-01",shift:"Chiều",summary:"PA00"}),
    row("LT01",people.GV01+" · lớp A","Có hiệu lực",{tab:"mine",person:"GV01",group:"A",from:"2026-10-13",until:"2026-10-13",shift:"Sáng",summary:"Phân công ngày 13/10"}),
    row("DN01",people.GV01+" · Nghỉ phép","Đã duyệt",{tab:"leave",person:"GV01",from:"2026-10-16",until:"2026-10-16",summary:"Đơn nghỉ 16/10 · 1 ngày làm việc",why:"Nghỉ phép"}),
    row("BD01",people.GV03+" · Tạm nghỉ NV04","Đã xác nhận",{tab:"absence",person:"GV03",from:"2026-10-19",until:"2026-10-30",summary:"Biến động nhân sự đã xác nhận ở MH-06",why:"Tạm nghỉ theo quyết định"}),
    row("PDT01",people.GV05+" · Dạy thay 16/10","Đã duyệt",{tab:"sub",owner:"vp",person:"GV05",replaces:"GV01",basis:"DN01",
      group:"A",shift:"Sáng",from:"2026-10-16",until:"2026-10-16",summary:"Căn cứ đơn nghỉ DN01"}),
    row("PDT02",people.GV05+" · Dạy thay 19/10–30/10","Chờ duyệt",{tab:"sub",owner:"vp",person:"GV05",replaces:"GV03",basis:"BD01",
      group:"A",shift:"Chiều",from:"2026-10-19",until:"2026-10-30",summary:"Căn cứ tạm nghỉ BD01"}),
  ];
  entries.push(row("LC-PDT01","Lớp A · "+people.GV05,"Dạy thay",{tab:"schedule",person:"GV05",replaces:"GV01",group:"A",shift:"Sáng",
    from:"2026-10-16",until:"2026-10-16",basis:"DN01",summary:"PDT01 · DN01"}));
  let sequence=10;
  const personChoices=ids.map((id)=>[id,people[id]+(eligible[id]?"":" · chưa đủ điều kiện")]);
  const overlaps=(a,b)=>a.from<=(b.until||"9999-12-31")&&b.from<=(a.until||"9999-12-31");
  const lines=()=>entries.filter((r)=>r.tab==="schedule"&&["Có hiệu lực","Dạy thay"].includes(r.status));
  const workDays=(from,until)=>{
    let count=0;
    for(let i=Date.parse(from);i<=Date.parse(until)&&count<=5;i+=86400000)if(![0,6].includes(new Date(i).getUTCDay()))count++;
    return count;
  };
  // Một giáo viên không đứng hai lớp cùng ca trong khoảng giao nhau. Cùng lớp, cùng ca, người khác là thay thế từ ngày hiệu lực.
  function conflict(v, current) {
    if(!eligible[v.person])return "Giáo viên chưa đủ điều kiện đứng lớp (MH-06).";
    const clash=lines().find((r)=>r.person===v.person&&r.shift===v.shift&&r.group!==v.group&&overlaps(r,{from:v.from}));
    if(clash)return "Giáo viên đang đứng "+S.classes[clash.group].label+" ca "+clash.shift.toLowerCase()+" ("+clash.id+") trong khoảng này.";
    if(lines().some((r)=>r.person===v.person&&r.group===v.group&&r.shift===v.shift&&r.status==="Có hiệu lực"&&overlaps(r,{from:v.from})))
      return "Phân công này đã có hiệu lực.";
    if(entries.some((r)=>r!==current&&r.tab==="plans"&&["Nháp","Chờ duyệt"].includes(r.status)&&r.group===v.group&&r.shift===v.shift&&r.from===v.from))
      return "Đã có phương án khác cho lớp, ca và ngày này.";
    return "";
  }
  const common=(v={})=>[field("person","Giáo viên",v.person||"GV03",{choices:personChoices}),field("group","Lớp",v.group||"A",{choices:Object.keys(S.classes)}),
    field("shift","Ca",v.shift||"Sáng",{choices:["Sáng","Chiều"]}),field("from","Từ ngày",v.from||"2026-11-02",{type:"date"})];
  function checkSub(v,current){
    const basis=entries.find((r)=>r.id===v.basis&&((r.tab==="leave"&&r.status==="Đã duyệt")||(r.tab==="absence"&&r.status==="Đã xác nhận")));
    if(!basis||basis.person!==v.replaces||v.person===v.replaces||v.from<basis.from||v.until>basis.until||v.until<v.from)
      return "Căn cứ phải thuộc giáo viên vắng và bao trọn khoảng dạy thay.";
    if(!eligible[v.person])return "Giáo viên dạy thay chưa đủ điều kiện đứng lớp (MH-06).";
    if(!lines().some((r)=>r.status==="Có hiệu lực"&&r.person===v.replaces&&r.group===v.group&&r.shift===v.shift&&overlaps(r,v)))
      return "Giáo viên vắng không có dòng phân công gốc ở lớp và ca này.";
    if(lines().some((r)=>r.id!=="LC-"+current?.id&&r.person===v.person&&r.shift===v.shift&&overlaps(r,v)))
      return "Giáo viên dạy thay đã có lịch cùng ca trong khoảng này.";
    if(entries.some((r)=>r!==current&&r.tab==="sub"&&r.status==="Đã duyệt"&&overlaps(r,v)&&
      r.shift===v.shift&&(r.group===v.group||r.person===v.person)))return "Trùng ca dạy thay đang hiệu lực.";
    return "";
  }
  function create(s) {
    if(s.tab==="plans"&&s.role==="vp")return action("Lập phương án",(v)=>{
      const error=conflict(v);if(error)return {error};
      entries.push(row("PA"+(++sequence),"Phương án "+S.classes[v.group].label,"Nháp",{tab:"plans",owner:s.role,...v,summary:v.shift+" · từ "+date(v.from)}));
    },common());
    if(s.tab==="leave"&&s.role==="gv")return action("Gửi đơn nghỉ",(v)=>{
      const days=workDays(v.from,v.until);
      if(!v.why||days<1||days>5)return {error:"Đơn nghỉ phải có lý do và từ 1 đến 5 ngày làm việc."};
      if(entries.some((r)=>r.tab==="leave"&&r.person==="GV01"&&!["Từ chối"].includes(r.status)&&overlaps(r,v)))return {error:"Đã có đơn nghỉ trùng ngày."};
      entries.push(row("DN"+(++sequence),people.GV01+" · Đơn nghỉ","Chờ duyệt",{tab:"leave",owner:s.role,person:"GV01",...v,summary:days+" ngày làm việc"}));
    },[field("from","Từ ngày","2026-10-26",{type:"date"}),field("until","Đến hết ngày","2026-10-27",{type:"date"}),field("why","Lý do","",{type:"textarea"})]);
    if(s.tab==="sub"&&s.role==="vp")return action("Lập phiếu dạy thay",(v)=>{
      const error=checkSub(v);if(error)return {error};
      entries.push(row("PDT"+(++sequence),people[v.person]+" · Dạy thay","Chờ duyệt",{tab:"sub",owner:s.role,...v,summary:"Căn cứ "+v.basis}));
    },[...common({person:"GV05",shift:"Chiều",from:"2026-10-19"}),field("until","Đến hết ngày","2026-10-30",{type:"date"}),
      field("replaces","Thay cho","GV03",{choices:personChoices}),
      field("basis","Căn cứ duy nhất","BD01",{choices:entries.filter((r)=>(r.tab==="leave"&&r.status==="Đã duyệt")||(r.tab==="absence"&&r.status==="Đã xác nhận"))
        .map((r)=>[r.id,(r.tab==="leave"?"Đơn nghỉ":"Tạm nghỉ NV04")+" · "+r.id+" · "+people[r.person]])})]);
  }
  mount({id:"07",title:"Phân công & lịch",section:"Nhân sự & lịch",roles:["vp","bgh","gv"],records:entries,create,
    tabs:[["plans","Phương án","vp bgh"],["schedule","Lịch hiệu lực","vp bgh"],["leave","Đơn nghỉ"],["absence","Tạm nghỉ NV04","vp bgh"],["sub","Dạy thay","vp bgh"],["mine","Lịch của tôi","gv"]],
    visible:(r,s)=>s.role!=="gv"||r.person==="GV01",
    summaryRow:r=>r.summary+(r.tab==="schedule"&&r.until?" · đến hết "+date(r.until):""),
    details:r=>card("Lịch, căn cứ và phạm vi",facts([["Giáo viên",people[r.person]],["Lớp",r.group&&S.classes[r.group].label],["Ca",r.shift],
      ["Từ ngày",date(r.from)],["Đến hết ngày",r.until?date(r.until):"Chưa định"],["Thay cho",people[r.replaces]],["Căn cứ vắng",r.basis],
      ["Lý do / ý kiến",r.comment||r.why]]))+(r.group==="B"?note("Lớp B chưa có giáo viên cố định; cần bổ sung để đủ định mức.","warning"):""),
    actions:(r,s)=>{
      if(r.tab==="plans"&&r.status==="Nháp"&&r.owner===s.role)return [
        transition("Gửi duyệt","Chờ duyệt"),action("Sửa phương án",(v)=>{
          const error=conflict(v,r);if(error)return {error};
          Object.assign(r,v,{summary:v.shift+" · từ "+date(v.from)});
        },common(r))];
      if(s.role!=="bgh"||r.status!=="Chờ duyệt"||r.owner===s.role)return [];
      return [action("Duyệt",()=>{
        if(r.tab==="plans"){
          const error=conflict(r,r);if(error)return {error};
          const end=S.nextDay(r.from,-1);
          for(const line of lines().filter((x)=>x.status==="Có hiệu lực"&&x.group===r.group&&x.shift===r.shift&&x.from<r.from&&(!x.until||x.until>=r.from)))line.until=end;
          entries.push(row("LC-"+r.id,S.classes[r.group].label+" · "+people[r.person],"Có hiệu lực",{tab:"schedule",person:r.person,group:r.group,shift:r.shift,from:r.from,summary:r.id}));
        }
        if(r.tab==="sub"){
          const error=checkSub(r,r);if(error)return {error};
          entries.push(row("LC-"+r.id,S.classes[r.group].label+" · "+people[r.person],"Dạy thay",{tab:"schedule",person:r.person,replaces:r.replaces,
            group:r.group,shift:r.shift,from:r.from,until:r.until,basis:r.basis,summary:r.id+" · "+r.basis}));
        }
        return "Đã duyệt";
      }),reason(r.tab==="plans"?"Trả về nháp":"Từ chối",r.tab==="plans"?"Nháp":"Từ chối",(v)=>{r.comment=v;})];
    },
  });
})();
