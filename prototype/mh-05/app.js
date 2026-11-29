
(() => {
  const {mount,row,field,action,transition,reason,facts,card,note,date,link} = Demo;
  const S=Scenario;
  // Sĩ số gốc tính cả trẻ mẫu (lớp A 26, lớp B 28), chỉ tiêu 25 theo seed, trần 30 theo Điều lệ.
  const groups=Object.fromEntries(Object.entries(S.classes).map(([k,c])=>[k,{size:c.base,target:c.target,cap:c.cap,age:c.age,teacher:k==="A"}]));
  const kid=(id,status,extra)=>row(id,S.name(id),status,{age:S.ageGroup(id),...extra});
  const waiting=[kid("T03","Chờ đủ điều kiện bắt đầu học",{tab:"waiting",summary:"TN04 đã duyệt · thiếu bản sao khai sinh"}),
    kid("T04","Chờ đủ điều kiện bắt đầu học",{tab:"waiting",summary:"TN05 chờ BGH duyệt tiếp nhận"}),
    kid("T16","Chờ xếp",{tab:"waiting",intakeStart:"2026-10-19",summary:"TN07 đủ điều kiện · học từ 19/10/2026"})];
  const roster=[...["T01","T02","T05","T06","T07","T08","T09","T12","T13"].map(id=>kid(id,"Đang học",{tab:"roster",group:"A"})),
    kid("T10","Đang học",{tab:"roster",group:"B"}),kid("T11","Đang học",{tab:"roster",group:"B"}),
    kid("T14","Thôi học",{tab:"roster",group:"B",summary:"Thôi học từ 01/10/2026"}),kid("T15","Bảo lưu",{tab:"roster",group:"B",summary:"Bảo lưu từ 01/10/2026"})];
  // Biến động đã duyệt khớp lớp theo ngày của MH-08, MH-09 (T05 sang B từ 13/10, T06 thôi học từ 14/10, T09 nghỉ dài 12–16/10).
  const moves=DemoNav.readSession("child-moves-v2",S.moves.map(m=>({...m,subject:roster.find(r=>r.id===m.subject.id)})));
  for(const profile of DemoNav.readSession("child-profiles-v2",[])){
    const entry=profile.intakes.at(-1);
    if(!entry||profile.enrolled||(profile.ended&&entry.kind!=="Tái nhập"))continue;
    const ready=entry.state==="Đã duyệt"&&entry.papers.every(p=>p.state==="Đã đối chiếu");
    const candidate=row(profile.id,profile.name,ready?"Chờ xếp":"Chờ đủ điều kiện bắt đầu học",
      {tab:"waiting",age:"Chưa xác định",intakeStart:entry.start,summary:entry.id+" · "+entry.state});
    const index=waiting.findIndex(r=>r.id===profile.id);
    if(index>=0)Object.assign(waiting[index],{...candidate,age:waiting[index].age});
    else waiting.push(candidate);
  }
  const totals=Object.keys(groups).map((key)=>row("SS-"+key,"Lớp "+key,"Đang áp dụng",{tab:"totals",group:key}));
  const records=[...waiting,...roster,...totals,...moves];
  function addRoster(m) {
    if(m.subject.tab==="waiting"&&!records.some(x=>x.tab==="roster"&&x.id===m.subject.id))
      records.push({...m.subject,tab:"roster",group:m.target,status:"Đang học",summary:"Lớp "+m.target,from:m.effective});
  }
  moves.filter(m=>m.status==="Đã duyệt").forEach(addRoster);
  const refDay=S.clock("05")[0];
  const currentDay=refDay;
  const inClass=(status)=>["Đang học","Nghỉ dài ngày"].includes(status);
  const transitions={"Chờ xếp":["Xếp lớp","Quay lại"],"Đang học":["Chuyển lớp","Nghỉ dài ngày","Bảo lưu","Thôi học"],
    "Nghỉ dài ngày":["Quay lại","Bảo lưu","Thôi học"],"Bảo lưu":["Quay lại","Thôi học"]};
  const moveTypes=Object.values(transitions).flat().filter((type,i,all)=>all.indexOf(type)===i);
  const approvedMoves=(group,date)=>moves.filter((r)=>r.status==="Đã duyệt" && r.effective<=date &&
    ([r.from,r.target].includes(group)));
  const delta=(r,g)=>(r.target===g && inClass(r.after)?1:0)-(r.from===g && inClass(r.before)?1:0);
  const size=(g,d)=>groups[g].size+approvedMoves(g,d).reduce((sum,r)=>sum+delta(r,g),0);
  // Sĩ số lớn nhất từ ngày hiệu lực trở đi: kiểm tại ngày đó và mọi ngày có biến động đã duyệt sau đó.
  const peak=(g,from)=>Math.max(...[from,...moves.filter(r=>r.status==="Đã duyệt"&&r.effective>from).map(r=>r.effective)].map(d=>size(g,d)));
  const effectiveState=(r,day)=>{
    const last=moves.filter((m)=>m.subject.id===r.id&&m.status==="Đã duyệt"&&m.effective<=day)
      .sort((a,b)=>a.effective.localeCompare(b.effective)).at(-1);
    return last ? {group:last.target,status:last.after} : {group:r.group,status:r.status};
  };
  const recordMove=(r,s)=>action(r.tab==="waiting"?"Lập xếp lớp":"Lập biến động",(v)=>{
    const before=effectiveState(r,v.date);
    const target=(["Xếp lớp","Chuyển lớp","Quay lại"].includes(v.type)?v.target:before.group);
    if (!v.date||!v.reason||!groups[target]) return {error:"Nhập ngày hiệu lực, lý do và lớp hợp lệ."};
    if(r.intakeStart&&v.date<r.intakeStart)return {error:"Ngày xếp lớp phải từ ngày vào học đã duyệt."};
    if(!transitions[before.status]?.includes(v.type))return {error:"Loại biến động không áp dụng cho trạng thái "+before.status+" tại ngày hiệu lực."};
    if (moves.some((m)=>m.subject.id===r.id&&m.status==="Chờ duyệt")) return {error:"Trẻ đang có biến động chờ duyệt."};
    if (v.type==="Chuyển lớp"&&before.group===target) return {error:"Lớp đích phải khác lớp hiện tại."};
    const after={"Nghỉ dài ngày":"Nghỉ dài ngày","Bảo lưu":"Bảo lưu","Thôi học":"Thôi học"}[v.type]||"Đang học";
    if (v.type==="Quay lại"&&before.status==="Nghỉ dài ngày"&&target!==before.group) return {error:"Trẻ nghỉ dài ngày quay lại đúng lớp cũ; đổi lớp dùng Chuyển lớp."};
    if (inClass(after) && (!inClass(before.status)||target!==before.group) && peak(target,v.date)+1>groups[target].cap)
      return {error:"Lớp đích sẽ vượt trần "+groups[target].cap+" trẻ từ ngày hiệu lực trở đi."};
    const movement=row("XL"+String(moves.length+1).padStart(2,"0"),r.name,"Chờ duyệt",{tab:"moves",subject:r,type:v.type,from:before.group,
      target,before:before.status,after,effective:v.date,recorded:currentDay,reason:v.reason,summary:v.type+" · từ "+date(v.date)});
    moves.push(movement);records.push(movement);
  },[field("type","Loại biến động",transitions[effectiveState(r,s.day).status]?.[0]||"",{choices:r.tab==="waiting"?["Xếp lớp"]:
    moveTypes.filter(type=>type!=="Xếp lớp")}),field("target","Lớp đích khi xếp/chuyển/quay lại","B",{choices:["A","B"]}),
    field("date","Ngày hiệu lực",s.day,{type:"date"}),field("reason","Lý do","",{type:"textarea"})]);
  mount({id:"05",title:"Xếp lớp & sĩ số",section:"Hồ sơ & lớp",roles:["vp","bgh"],
    tabs:[["waiting","Chờ xếp"],["roster","Danh sách theo ngày"],["moves","Biến động"],["totals","Tổng hợp kỳ"]],records,
    onApply:()=>DemoNav.writeSession("child-moves-v2",moves),
    contexts:[field("day","Ngày",refDay,{choices:[refDay,currentDay,"2026-10-19"].map((d)=>[d,date(d)]),show:s=>s.tab!=="totals"}),
      field("period","Kỳ","2026-10",{choices:[["2026-10","10/2026"]],show:s=>s.tab==="totals"}),field("group","Lớp","",{choices:[["","Tất cả"],["A","Lớp A"],["B","Lớp B"]]})],
    visible:(r,s)=>r.tab==="waiting"?!moves.some((m)=>m.subject.id===r.id&&m.status==="Đã duyệt"&&m.effective<=s.day):
      r.tab==="roster" ? (!r.from || r.from<=s.day) && (!s.group || s.group===effectiveState(r,s.day).group) :
      !s.group||[r.group,r.from,r.target].includes(s.group),
    statusRow:(r,s)=>r.tab==="roster" ? effectiveState(r,s.day).status : r.status,
    summaryRow:(r,s)=>r.tab==="totals"?"Sĩ số cuối kỳ mẫu · "+size(r.group,"2026-10-31"):
      r.tab==="roster"? "Lớp "+effectiveState(r,s.day).group+" · "+effectiveState(r,s.day).status:r.summary,
    details:(r,s)=>{
      if(r.tab==="totals"){
        const changes=approvedMoves(r.group,"2026-10-31");
        const increments=changes.filter((m)=>delta(m,r.group)>0).length;
        const decrements=changes.filter((m)=>delta(m,r.group)<0).length;
        return card("Biến động tháng 10/2026",facts([["Đầu kỳ",groups[r.group].size],["Tăng",increments],["Giảm",decrements],
          ["Cuối kỳ",size(r.group,"2026-10-31")],["Chuyển nội bộ",changes.filter((m)=>m.type==="Chuyển lớp").length]]));
      }
      if(r.tab!=="moves") return card("Thông tin xếp lớp",facts([["Nhóm tuổi",r.age],["Theo ngày",date(s.day)],
        ["Tình trạng",effectiveState(r,s.day).status],
        ...Object.keys(groups).map(g=>["Sĩ số "+g+" / chỉ tiêu / trần",size(g,s.day)+" / "+groups[g].target+" / "+groups[g].cap])]));
      const g=groups[r.target];
      const add=delta(r,r.target);
      const warnings=[size(r.target,r.effective)+(r.status==="Đã duyệt"?0:Math.max(0,add))>g.target&&"Vượt chỉ tiêu",r.subject.age!==g.age&&"Lệch nhóm tuổi",!g.teacher&&"Thiếu giáo viên"].filter(Boolean);
      return card("Biến động sĩ số",facts([["Loại",r.type],["Lớp cũ",r.from||"Chưa xếp"],["Lớp đích",r.target],["Ngày ghi",date(r.recorded||currentDay)],
        ["Ngày hiệu lực",date(r.effective)],["Lý do",r.reason],["Ý kiến",r.comment]]))+
        (warnings.length?note(warnings.join(" · "),"warning"):"")+
        (r.effective<=(r.recorded||currentDay) ? card("Đối chiếu hồi tố",facts([["Ngày ảnh hưởng",date(r.effective)],["Kỳ",Demo.month(r.effective.slice(0,7))]])+
          '<div class="demo-links">'+[["Chuyên cần","09",{date:r.effective,group:r.from||r.target,child:r.subject.id}],["Bảng phải thu","12",{period:r.effective.slice(0,7)}],
            ["Báo cáo","14",{tab:s.role==="bgh"?"school":"mine"}]].filter(([,id])=>s.role==="bgh"||id==="14")
            .map(([label,id,context])=>link(label,id,s.role,context)).join("")+"</div>"):"");
    },
    actions:(r,s)=>{
      if(s.role==="vp"&&["waiting","roster"].includes(r.tab)&&transitions[effectiveState(r,s.day).status]?.length) return [recordMove(r,s)];
      if(s.role==="bgh"&&r.tab==="moves"&&r.status==="Chờ duyệt") return [action("Duyệt biến động",()=>{
        const before=effectiveState(r.subject,r.effective);
        if(r.subject.tab==="waiting"&&!waiting.some(candidate=>candidate.id===r.subject.id&&candidate.status==="Chờ xếp"&&
          (!candidate.intakeStart||candidate.intakeStart<=r.effective)))return {error:"Đợt tiếp nhận chưa đủ điều kiện tại ngày hiệu lực."};
        if(before.status!==r.before||before.group!==r.from||!transitions[before.status]?.includes(r.type))
          return {error:"Trạng thái hoặc lớp gốc đã đổi. Đối chiếu lại trước khi duyệt."};
        if(moves.some(m=>m.subject.id===r.subject.id&&m.status==="Đã duyệt"&&m.effective>=r.effective))
          return {error:"Có biến động đã duyệt cùng ngày hoặc sau ngày này. Cần đối chiếu lịch sử trước khi duyệt hồi tố."};
        if(delta(r,r.target)>0&&peak(r.target,r.effective)+1>groups[r.target].cap)
          return {error:"Lớp đích sẽ vượt trần "+groups[r.target].cap+" trẻ từ ngày hiệu lực trở đi."};
        addRoster(r);
        return "Đã duyệt";
      }),reason("Từ chối","Từ chối",(v)=>{r.comment=v;})];
      return [];
    },
  });
})();

