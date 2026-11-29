
(() => {
  const {mount,row,field,action,reason,facts,card,note,date,link} = Demo;
  const asOf="2026-10-13";
  const staff=[
    row("GV01","Nguyễn Ngọc Mai","Đang làm",{tab:"staff",position:"Giáo viên",group:"Lớp A",degree:"Cao đẳng Sư phạm mầm non",
      certificate:"2026-10-29",papers:"Đã đối chiếu hồ sơ",summary:"GV lớp A · chứng chỉ sắp hết hạn"}),
    row("GV03","Trần Thu Trang","Đang làm",{tab:"staff",position:"Giáo viên",group:"Lớp A",degree:"Đại học Giáo dục mầm non",
      certificate:"2026-12-01",papers:"Đã đối chiếu hồ sơ",summary:"GV lớp A"}),
    row("GV04","Đặng Minh Vân","Đang làm",{tab:"staff",position:"Giáo viên",group:"Chưa phân công",degree:"Đại học Giáo dục mầm non",
      certificate:"2026-10-02",papers:"Thiếu giấy khám sức khỏe",summary:"Chứng chỉ hết hạn · thiếu giấy tờ"}),
    row("VP01","Lê Mỹ Hạnh","Tạm nghỉ",{tab:"staff",position:"Văn phòng",group:"Văn phòng",papers:"Đủ",summary:"Tạm nghỉ theo quyết định nhân sự"}),
  ];
  const entries=[...staff,row("BD01","Trần Thu Trang","Chờ xác nhận",{tab:"changes",person:"GV03",type:"Tạm nghỉ",
    from:"2026-10-19",until:"2026-10-30",why:"Nghỉ theo quyết định nhân sự",summary:"19–30/10/2026 · ảnh hưởng lớp A và tài khoản"})];
  const dayMs=86400000;
  function businessDays(from,until) {
    const start=new Date(from+"T00:00:00Z");
    const end=new Date(until+"T00:00:00Z");
    let days=0;
    for(let t=+start;t<=+end&&days<=5;t+=dayMs){if(![0,6].includes(new Date(t).getUTCDay()))days++;}
    return days;
  }
  function create(s){
    if(s.role!=="vp"||s.tab!=="staff")return;
    return action("Thêm hồ sơ nhân sự",(v)=>{
      const existing=staff.find((r)=>r.id===v.code||r.name.localeCompare(v.name,"vi",{sensitivity:"base"})===0);
      if(existing)return {error:"Nghi trùng hồ sơ "+existing.id+". Mở hồ sơ cũ để ghi nhận quay lại."};
      if(!v.name||!v.code)return {error:"Nhập mã và tên."};
      const record=row(v.code,v.name,"Chờ xác nhận",{tab:"staff",position:v.position,papers:"Chờ đối chiếu",summary:v.position});
      staff.push(record);entries.push(record);
    },[field("code","Mã nhân sự"),field("name","Họ tên"),field("position","Chức vụ","Giáo viên",{choices:["Giáo viên","Văn phòng","Bếp"]})]);
  }
  mount({id:"06",title:"Hồ sơ nhân sự",section:"Nhân sự & lịch",roles:["vp","bgh"],tabs:[["staff","Hồ sơ"],["changes","Biến động"]],records:entries,create,
    details:(r,s)=>{
      if(r.tab==="changes")return card("Căn cứ nhân sự",facts([["Mã nhân sự",r.person],["Biến động",r.type],["Từ ngày",date(r.from)],["Đến hết",date(r.until)],
        ["Lý do",r.why],["Ý kiến",r.comment],["Ảnh hưởng","Đối chiếu phân công và tài khoản từ ngày hiệu lực"]]))+
        '<div class="demo-links">'+link("Mở phân công & lịch","07",s.role)+(s.role==="bgh"?" "+link("Mở tài khoản","01",s.role):"")+"</div>";
      const days=(Date.parse(r.certificate)-Date.parse(asOf))/dayMs;
      const issued=r.position==="Giáo viên"?(!r.degree||!r.certificate||days<0||r.papers?.startsWith("Thiếu")||r.papers==="Chờ đối chiếu"?"Chưa đủ điều kiện":"Đủ điều kiện"):"Không áp dụng";
      return card("Hồ sơ và văn bằng",facts([["Chức vụ",r.position],["Phạm vi",r.group],["Văn bằng",r.degree],["Giấy tờ",r.papers],
        ["Hạn chứng chỉ",date(r.certificate)],["Đứng lớp ngày 13/10",issued]]))+
        (days<0?note("Chứng chỉ đã hết hạn.","warning"):days<=30?note("Chứng chỉ hết hạn trong "+days+" ngày.","warning"):"")+
        '<div class="demo-links">'+link("Nghỉ tối đa 5 ngày làm việc · Đơn nghỉ","07",s.role,{tab:"leave"})+"</div>";
    },
    actions:(r,s)=>{
      if(s.role==="bgh"&&r.status==="Chờ xác nhận")return [action("Xác nhận",()=>{
        if(r.tab==="changes"&&r.from<=asOf){
          const person=staff.find((p)=>p.id===r.person);
          person.status=r.type==="Quay lại"?"Đang làm":r.type;
        }
        return r.tab==="staff"?"Đang làm":"Đã xác nhận";
      }),reason("Từ chối","Từ chối",(v)=>{r.comment=v;})];
      if(s.role!=="vp"||r.tab!=="staff")return [];
      return [action("Cập nhật văn bằng / giấy tờ",(v)=>{
        r.degree=v.degree;r.certificate=v.certificate;r.papers=v.papers;
      },[field("degree","Văn bằng",r.degree||"",{required:false}),field("certificate","Hạn chứng chỉ",r.certificate||"",{type:"date",required:false}),
        field("papers","Tình trạng giấy tờ",r.papers)]),
        action("Lập biến động",(v)=>{
          if(!v.why || (v.until&&v.until<v.from))return {error:"Kiểm tra ngày và lý do biến động."};
          if(v.type==="Tạm nghỉ"&&!v.until)return {error:"Nhập ngày kết thúc tạm nghỉ."};
          if(v.type==="Tạm nghỉ"&&businessDays(v.from,v.until)<=5)return {error:"Dùng Đơn nghỉ ở MH-07 cho tối đa 5 ngày làm việc."};
          if(v.type==="Quay lại"&&!["Tạm nghỉ","Nghỉ việc"].includes(r.status))return {error:"Hồ sơ hiện chưa ở trạng thái tạm nghỉ/nghỉ việc."};
          entries.push(row("BD"+String(entries.length).padStart(2,"0"),r.name,"Chờ xác nhận",{tab:"changes",person:r.id,...v,summary:v.type+" · "+date(v.from)}));
        },[field("type","Biến động","Tạm nghỉ",{choices:["Tạm nghỉ","Nghỉ việc","Quay lại"]}),
          field("from","Từ ngày",asOf,{type:"date"}),field("until","Đến hết ngày","",{type:"date",required:false}),field("why","Lý do","",{type:"textarea"})])];
    },
  });
})();

