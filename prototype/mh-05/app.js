
(() => {
  const {mount,row,field,action,reason,facts,card,note,date,link} = Demo;
  const S = Scenario;
  const today = S.clock("05")[0];
  const groups = Object.fromEntries(Object.entries(S.classes).map(([key, c]) => [key, { ...c, teacher: key === "A" }]));
  const kid = (id, status, extra) => row(id, S.name(id), status, { age:S.ageGroup(id), ...extra });
  const waiting=[kid("T03","Chờ đủ điều kiện bắt đầu học",{tab:"waiting",summary:"TN04 đã duyệt · thiếu bản sao khai sinh"}),
    kid("T04","Chờ đủ điều kiện bắt đầu học",{tab:"waiting",summary:"TN05 chờ BGH duyệt tiếp nhận"}),
    kid("T16","Chờ xếp",{tab:"waiting",start:"2026-10-19",summary:"TN06 đủ điều kiện · học từ 19/10/2026"})];
  const roster=[...["T01","T02","T05","T06","T07","T08","T09","T12","T13"].map((id)=>kid(id,"Đang học",{tab:"roster",group:"A"})),
    kid("T10","Đang học",{tab:"roster",group:"B"}),kid("T11","Đang học",{tab:"roster",group:"B"}),
    kid("T14","Thôi học",{tab:"roster",group:"B",summary:"Thôi học từ 01/10/2026"}),kid("T15","Bảo lưu",{tab:"roster",group:"B",summary:"Bảo lưu từ 01/10/2026"})];
  const subject=(id)=>roster.find((r)=>r.id===id);
  const move=(id,childId,type,from,target,before,after,effective,recorded,reasonText)=>row(id,S.name(childId),"Đã duyệt",{tab:"moves",subject:subject(childId),
    type,from,target,before,after,effective,recorded,reason:reasonText,summary:type+" · từ "+date(effective)});
  // Biến động đã duyệt, khớp lớp theo ngày của dữ liệu chung (MH-08, MH-09).
  const moves=[move("XL01","T05","Chuyển lớp","A","B","Đang học","Đang học","2026-10-13","2026-10-13","Quyết định chuyển lớp, ghi lúc 14:00"),
    move("XL02","T06","Thôi học","A","A","Đang học","Thôi học","2026-10-14","2026-10-12","Gia đình chuyển nơi ở"),
    move("XL03","T09","Nghỉ dài ngày","A","A","Đang học","Nghỉ dài ngày","2026-10-12","2026-10-09","Điều trị sau phẫu thuật"),
    move("XL04","T09","Quay lại","A","A","Nghỉ dài ngày","Đang học","2026-10-17","2026-10-09","Hết thời gian nghỉ dài ngày")];
  const totals=Object.keys(groups).map((key)=>row("SS-"+key,groups[key].label,"Đang áp dụng",{tab:"totals",group:key}));
  const records=[...waiting,...roster,...moves,...totals];
  const inClass=(status)=>["Đang học","Nghỉ dài ngày"].includes(status);
  const approved=()=>moves.filter((r)=>r.status==="Đã duyệt");
  const delta=(r,g)=>(r.target===g && inClass(r.after)?1:0)-(r.from===g && inClass(r.before)?1:0);
  const size=(g,d)=>groups[g].base+approved().filter((r)=>r.effective<=d).reduce((sum,r)=>sum+delta(r,g),0);
  // Sĩ số lớn nhất từ ngày hiệu lực trở đi: kiểm tại ngày đó và tại mọi ngày có biến động đã duyệt sau đó.
  const peak=(g,from)=>Math.max(...[from,...approved().filter((r)=>r.effective>from).map((r)=>r.effective)].map((d)=>size(g,d)));
  const effectiveState=(r,day)=>{
    const last=approved().filter((m)=>m.subject===r&&m.effective<=day).sort((a,b)=>a.effective.localeCompare(b.effective)).at(-1);
    return last ? {group:last.target,status:last.after} : {group:r.group,status:r.status};
  };
  const allowedFrom={ "Xếp lớp":["Chờ xếp"], "Chuyển lớp":["Đang học","Nghỉ dài ngày"], "Nghỉ dài ngày":["Đang học"],
    "Bảo lưu":["Đang học","Nghỉ dài ngày"], "Thôi học":["Đang học","Nghỉ dài ngày","Bảo lưu"], "Quay lại":["Nghỉ dài ngày","Bảo lưu","Thôi học"] };
  const recordMove=(r,s)=>action(r.tab==="waiting"?"Lập xếp lớp":"Lập biến động",(v)=>{
    if (!v.reason || !v.date) return {error:"Nhập ngày hiệu lực và lý do."};
    if (moves.some((m)=>m.subject===r&&m.status==="Chờ duyệt")) return {error:"Trẻ đang có biến động chờ duyệt."};
    const lastDate=approved().filter((m)=>m.subject===r).map((m)=>m.effective).sort().at(-1);
    if (lastDate && v.date<=lastDate) return {error:"Ngày hiệu lực phải sau biến động đã duyệt gần nhất ("+date(lastDate)+")."};
    if (r.start && v.date<r.start) return {error:"Trẻ chỉ vào lớp từ ngày dự kiến học "+date(r.start)+"."};
    const before=effectiveState(r,v.date);
    if (!allowedFrom[v.type]?.includes(before.status)) return {error:"Không lập được "+v.type.toLowerCase()+" khi trẻ đang ở trạng thái "+before.status+"."};
    const target=["Xếp lớp","Chuyển lớp","Quay lại"].includes(v.type)?v.target:before.group;
    if (!groups[target]) return {error:"Chọn lớp hợp lệ."};
    if (v.type==="Chuyển lớp"&&before.group===target) return {error:"Lớp đích phải khác lớp hiện tại."};
    if (v.type==="Quay lại"&&before.status==="Nghỉ dài ngày"&&target!==before.group) return {error:"Trẻ nghỉ dài ngày quay lại đúng lớp cũ; đổi lớp dùng Chuyển lớp."};
    const after={"Nghỉ dài ngày":"Nghỉ dài ngày","Bảo lưu":"Bảo lưu","Thôi học":"Thôi học"}[v.type]||"Đang học";
    const draft={from:before.group,target,before:before.status,after};
    if (delta(draft,target)>0 && peak(target,v.date)+1>groups[target].cap) return {error:"Lớp đích sẽ vượt trần "+groups[target].cap+" trẻ từ ngày hiệu lực trở đi."};
    const movement=row("XL"+String(moves.length+1).padStart(2,"0"),r.name,"Chờ duyệt",{tab:"moves",subject:r,type:v.type,...draft,
      effective:v.date,recorded:today,reason:v.reason,summary:v.type+" · từ "+date(v.date)});
    moves.push(movement);records.push(movement);
  },[field("type","Loại biến động",r.tab==="waiting"?"Xếp lớp":"Chuyển lớp",{choices:r.tab==="waiting"?["Xếp lớp"]:
    ["Chuyển lớp","Nghỉ dài ngày","Bảo lưu","Thôi học","Quay lại"]}),field("target","Lớp đích khi xếp/chuyển/quay lại",r.group||"A",{choices:Object.keys(groups)}),
    field("date","Ngày hiệu lực",r.start&&r.start>s.day?r.start:s.day,{type:"date"}),field("reason","Lý do","",{type:"textarea"})]);
  const period=(s)=>s.period||"2026-10";
  const inPeriod=(r,p)=>r.effective.startsWith(p);
  mount({id:"05",title:"Xếp lớp & sĩ số",section:"Hồ sơ & lớp",roles:["vp","bgh"],
    tabs:[["waiting","Chờ xếp"],["roster","Danh sách theo ngày"],["moves","Biến động"],["totals","Tổng hợp kỳ"]],records,
    contexts:[field("day","Ngày",today,{choices:[today,"2026-10-16","2026-10-19"].map((d)=>[d,date(d)]),show:s=>s.tab!=="totals"}),
      field("period","Kỳ","2026-10",{choices:[["2026-10","10/2026"]],show:s=>s.tab==="totals"}),field("group","Lớp","",{choices:[["","Tất cả"],...Object.keys(groups).map((k)=>[k,groups[k].label])]})],
    contextNote:s=>s.tab==="roster"?"Danh sách hiện trẻ có tên; sĩ số tính cả trẻ mẫu của lớp.":"",
    visible:(r,s)=>r.tab==="waiting"?!moves.some((m)=>m.subject===r&&m.status==="Đã duyệt"&&m.effective<=s.day):
      r.tab==="roster" ? (!r.from || r.from<=s.day) && (!s.group || s.group===effectiveState(r,s.day).group) :
      !s.group||[r.group,r.from,r.target].includes(s.group),
    statusRow:(r,s)=>r.tab==="roster" ? effectiveState(r,s.day).status : r.status,
    summaryRow:(r,s)=>r.tab==="totals"?"Sĩ số cuối kỳ "+size(r.group,"2026-10-31")+" / trần "+groups[r.group].cap:
      r.tab==="roster"? groups[effectiveState(r,s.day).group].label+" · "+effectiveState(r,s.day).status+(r.summary?" · "+r.summary:""):r.summary,
    details:(r,s)=>{
      if(r.tab==="totals"){
        const changes=approved().filter((m)=>inPeriod(m,period(s))&&delta(m,r.group)!==0||inPeriod(m,period(s))&&m.type==="Chuyển lớp"&&[m.from,m.target].includes(r.group));
        return card("Biến động "+Demo.month(period(s)),facts([["Đầu kỳ",size(r.group,"2026-09-30")],["Tăng",changes.filter((m)=>delta(m,r.group)>0).length],
          ["Giảm",changes.filter((m)=>delta(m,r.group)<0).length],["Cuối kỳ",size(r.group,"2026-10-31")],
          ["Chuyển nội bộ",changes.filter((m)=>m.type==="Chuyển lớp").length],["Chỉ tiêu / trần",groups[r.group].target+" / "+groups[r.group].cap]]));
      }
      if(r.tab!=="moves") return card("Thông tin xếp lớp",facts([["Nhóm tuổi",r.age],["Theo ngày",date(s.day)],
        ["Tình trạng",effectiveState(r,s.day).status],...Object.keys(groups).map((g)=>["Sĩ số "+g+" / chỉ tiêu / trần",size(g,s.day)+" / "+groups[g].target+" / "+groups[g].cap])]));
      const g=groups[r.target];
      const adds=delta(r,r.target)>0;
      const warnings=adds?[size(r.target,r.effective)+(r.status==="Đã duyệt"?0:1)>g.target&&"Vượt chỉ tiêu",r.subject.age!==g.age&&"Lệch nhóm tuổi",!g.teacher&&"Thiếu giáo viên"].filter(Boolean):[];
      return card("Biến động sĩ số",facts([["Loại",r.type],["Trạng thái trước",r.before],["Lớp cũ",r.from?groups[r.from].label:"Chưa xếp"],["Lớp đích",groups[r.target].label],
        ["Ngày ghi",date(r.recorded)],["Ngày hiệu lực",date(r.effective)],["Lý do",r.reason],["Ý kiến",r.comment]]))+
        (warnings.length?note(warnings.join(" · "),"warning"):"")+
        (r.effective<=r.recorded ? card("Đối chiếu hồi tố",facts([["Ngày ảnh hưởng",date(r.effective)],["Kỳ",Demo.month(r.effective.slice(0,7))]])+
          '<div class="demo-links">'+[["Chuyên cần","09",{date:r.effective,group:r.from||r.target}],["Bảng phải thu","12",{period:r.effective.slice(0,7)}],
            ["Báo cáo","14",{tab:s.role==="bgh"?"school":"mine"}]].filter(([,id])=>s.role==="bgh"||id==="14")
            .map(([label,id,context])=>link(label,id,s.role,context)).join("")+"</div>"):"");
    },
    actions:(r,s)=>{
      if(s.role==="vp"&&["waiting","roster"].includes(r.tab)&&r.status!=="Chờ đủ điều kiện bắt đầu học") return [recordMove(r,s)];
      if(s.role==="bgh"&&r.tab==="moves"&&r.status==="Chờ duyệt") return [action("Duyệt biến động",()=>{
        if(delta(r,r.target)>0&&peak(r.target,r.effective)+1>groups[r.target].cap)return {error:"Lớp đích sẽ vượt trần "+groups[r.target].cap+" trẻ từ ngày hiệu lực trở đi."};
        if(r.subject.tab==="waiting"&&!records.some((x)=>x.tab==="roster"&&x.id===r.subject.id))
          records.push(row(r.subject.id,r.name,"Đang học",{...r.subject,tab:"roster",group:r.target,status:"Đang học",summary:"",from:r.effective,history:[]}));
        return "Đã duyệt";
      }),reason("Từ chối","Từ chối",(v)=>{r.comment=v;})];
      return [];
    },
  });
})();
