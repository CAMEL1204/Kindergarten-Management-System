
(() => {
  const {mount,row,field,action,transition,reason,facts,card,note,date,link} = Demo;
  const groups={A:{size:26,target:27,cap:30,age:"4–5 tuổi",teacher:true},B:{size:28,target:28,cap:29,age:"4–5 tuổi",teacher:false}};
  const waiting=[row("T03","Gia Hân","Chờ đủ điều kiện bắt đầu học",{tab:"waiting",age:"4–5 tuổi",summary:"Thiếu bản sao khai sinh"}),
    row("T04","Thiên Phúc","Chờ xếp",{tab:"waiting",age:"3–4 tuổi",summary:"TN05 đã đủ điều kiện"})];
  const roster=[row("T01","Bảo An","Đang học",{tab:"roster",group:"A",age:"4–5 tuổi",summary:"Lớp A"}),
    row("T02","Minh Anh","Nghỉ dài ngày",{tab:"roster",group:"A",age:"4–5 tuổi",summary:"Lớp A · từ 13/10"}),
    row("T05","Tuệ Nhi","Bảo lưu",{tab:"roster",group:"B",age:"4–5 tuổi",summary:"Lớp B"}),
    row("T06","Hoàng Minh","Thôi học",{tab:"roster",group:"B",age:"4–5 tuổi",summary:"Lớp B · từ 12/10"})];
  const moves=[];
  const totals=Object.keys(groups).map((key)=>row("SS-"+key,"Lớp "+key,"Đang áp dụng",{tab:"totals",group:key}));
  const records=[...waiting,...roster,...totals];
  const refDay="2026-10-13";
  const currentDay="2026-10-16";
  const when=(s)=>s.day;
  const inClass=(status)=>["Đang học","Nghỉ dài ngày"].includes(status);
  const approvedMoves=(group,date)=>moves.filter((r)=>r.status==="Đã duyệt" && r.effective<=date &&
    ([r.from,r.target].includes(group)));
  const delta=(r,g)=>(r.target===g && inClass(r.after)?1:0)-(r.from===g && inClass(r.before)?1:0);
  const size=(g,d)=>groups[g].size+approvedMoves(g,d).reduce((sum,r)=>sum+delta(r,g),0);
  const effectiveState=(r,day)=>{
    const last=moves.filter((m)=>m.subject===r&&m.status==="Đã duyệt"&&m.effective<=day)
      .sort((a,b)=>a.effective.localeCompare(b.effective)).at(-1);
    return last ? {group:last.target,status:last.after} : {group:r.group,status:r.status};
  };
  const recordMove=(r,s)=>action(r.tab==="waiting"?"Lập xếp lớp":"Lập biến động",(v)=>{
    const before=effectiveState(r,v.date);
    const target=(["Xếp lớp","Chuyển lớp","Quay lại"].includes(v.type)?v.target:before.group);
    if (!v.reason || !groups[target]) return {error:"Nhập lý do và lớp hợp lệ."};
    if (moves.some((m)=>m.subject===r&&m.status==="Chờ duyệt")) return {error:"Trẻ đang có biến động chờ duyệt."};
    if (v.type==="Chuyển lớp"&&before.group===target) return {error:"Lớp đích phải khác lớp hiện tại."};
    const after={"Nghỉ dài ngày":"Nghỉ dài ngày","Bảo lưu":"Bảo lưu","Thôi học":"Thôi học"}[v.type]||"Đang học";
    if (inClass(after) && (!inClass(before.status)||target!==before.group) && size(target,v.date)>=groups[target].cap) return {error:"Lớp đích đã đạt trần sĩ số."};
    const movement=row("XL"+String(moves.length+1).padStart(2,"0"),r.name,"Chờ duyệt",{tab:"moves",subject:r,type:v.type,from:before.group,
      target,before:before.status,after,effective:v.date,reason:v.reason,summary:v.type+" · từ "+date(v.date)});
    moves.push(movement);records.push(movement);
  },[field("type","Loại biến động",r.tab==="waiting"?"Xếp lớp":"Chuyển lớp",{choices:r.tab==="waiting"?["Xếp lớp"]:
    ["Chuyển lớp","Nghỉ dài ngày","Bảo lưu","Thôi học","Quay lại"]}),field("target","Lớp đích khi xếp/chuyển/quay lại","B",{choices:["A","B"]}),
    field("date","Ngày hiệu lực",s.day,{type:"date"}),field("reason","Lý do","",{type:"textarea"})]);
  mount({id:"05",title:"Xếp lớp & sĩ số",section:"Hồ sơ & lớp",roles:["vp","bgh"],
    tabs:[["waiting","Chờ xếp"],["roster","Danh sách theo ngày"],["moves","Biến động"],["totals","Tổng hợp kỳ"]],records,
    contexts:[field("day","Ngày",refDay,{choices:[refDay,currentDay,"2026-10-19"].map((d)=>[d,date(d)]),show:s=>s.tab!=="totals"}),
      field("period","Kỳ","2026-10",{choices:[["2026-10","10/2026"]],show:s=>s.tab==="totals"}),field("group","Lớp","",{choices:[["","Tất cả"],["A","Lớp A"],["B","Lớp B"]]})],
    visible:(r,s)=>r.tab==="waiting"?!moves.some((m)=>m.subject===r&&m.status==="Đã duyệt"&&m.effective<=s.day):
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
        ["Tình trạng",effectiveState(r,s.day).status],["Sĩ số A / trần",size("A",s.day)+" / 30"],["Sĩ số B / trần",size("B",s.day)+" / 29"]]));
      const g=groups[r.target];
      const add=delta(r,r.target);
      const warnings=[size(r.target,r.effective)+(r.status==="Đã duyệt"?0:Math.max(0,add))>g.target&&"Vượt chỉ tiêu",r.subject.age!==g.age&&"Lệch nhóm tuổi",!g.teacher&&"Thiếu giáo viên"].filter(Boolean);
      return card("Biến động sĩ số",facts([["Loại",r.type],["Lớp cũ",r.from||"Chưa xếp"],["Lớp đích",r.target],["Ngày ghi",date(currentDay)],
        ["Ngày hiệu lực",date(r.effective)],["Lý do",r.reason],["Ý kiến",r.comment]]))+
        (warnings.length?note(warnings.join(" · "),"warning"):"")+
        (r.effective<currentDay ? card("Đối chiếu hồi tố",facts([["Ngày ảnh hưởng",date(r.effective)],["Kỳ",Demo.month(r.effective.slice(0,7))]])+
          '<div class="demo-links">'+[["Chuyên cần","09",{date:r.effective,group:r.target}],["Bảng phải thu","12",{period:r.effective.slice(0,7)}],
            ["Báo cáo","14",{tab:s.role==="bgh"?"school":"mine"}]].filter(([,id])=>s.role==="bgh"||id==="14")
            .map(([label,id,context])=>link(label,id,s.role,context)).join("")+"</div>"):"");
    },
    actions:(r,s)=>{
      if(s.role==="vp"&&["waiting","roster"].includes(r.tab)&&r.status!=="Chờ đủ điều kiện bắt đầu học") return [recordMove(r,s)];
      if(s.role==="bgh"&&r.tab==="moves"&&r.status==="Chờ duyệt") return [action("Duyệt biến động",()=>{
        if(delta(r,r.target)>0&&size(r.target,r.effective)>=groups[r.target].cap)return {error:"Lớp đích đã đạt trần sĩ số."};
        if(r.subject.tab==="waiting"&&!records.some((x)=>x.id===r.subject.id+"-XL"))
          records.push(row(r.subject.id+"-XL",r.name,"Đang học",{...r.subject,id:r.subject.id+"-XL",tab:"roster",group:r.target,status:"Đang học",summary:"Lớp "+r.target,from:r.effective}));
        return "Đã duyệt";
      }),reason("Từ chối","Từ chối",(v)=>{r.comment=v;})];
      return [];
    },
  });
})();

