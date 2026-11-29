
(() => {
  const {mount,row,field,action,reason,facts,card,note,date,link} = Demo;
  const asOf=Scenario.clock("06")[0];
  const N=(id)=>Scenario.staff[id].name;
  const staff=[
    row("GV01",N("GV01"),"Đang làm",{tab:"staff",position:"Giáo viên",group:"Chủ nhiệm lớp A · ca sáng",degree:"Cao đẳng Sư phạm mầm non",
      certificate:"2026-10-29",papers:"Đã đối chiếu hồ sơ",summary:"GV lớp A · chứng chỉ sắp hết hạn"}),
    row("GV03",N("GV03"),"Đang làm",{tab:"staff",position:"Giáo viên",group:"Lớp A · ca chiều",degree:"Đại học Giáo dục mầm non",
      certificate:"2026-12-01",papers:"Đã đối chiếu hồ sơ",summary:"GV lớp A · tạm nghỉ từ 19/10"}),
    row("GV04",N("GV04"),"Đang làm",{tab:"staff",position:"Giáo viên",group:"Chưa phân công",degree:"Đại học Giáo dục mầm non",
      certificate:"2026-10-02",papers:"Thiếu giấy khám sức khỏe",summary:"Chứng chỉ hết hạn · thiếu giấy tờ"}),
    row("GV05",N("GV05"),"Đang làm",{tab:"staff",position:"Giáo viên",group:"Giáo viên dự phòng · dạy thay",degree:"Đại học Giáo dục mầm non",
      certificate:"2027-06-30",papers:"Đã đối chiếu hồ sơ",summary:"Đủ điều kiện dạy thay"}),
    row("VP01",N("VP01"),"Tạm nghỉ",{tab:"staff",position:"Văn phòng",group:"Văn phòng",papers:"Đủ",summary:"Tạm nghỉ theo quyết định nhân sự"}),
    row("NV01",N("NV01"),"Đang làm",{tab:"staff",position:"Nhân viên",group:"Trực cổng · quyền trực NV08",papers:"Đủ",summary:"Nhân viên trực"}),
    row("TT01",N("TT01"),"Đang làm",{tab:"staff",position:"Giáo viên",group:"Tổ trưởng chuyên môn",degree:"Đại học Giáo dục mầm non",
      certificate:"2027-03-15",papers:"Đã đối chiếu hồ sơ",summary:"Được giao duyệt ngoại lệ NV08, chuyên cần"}),
  ];
  const entries=[...staff,row("BD01",N("GV03"),"Đã xác nhận",{tab:"changes",person:"GV03",type:"Tạm nghỉ",
    from:"2026-10-19",until:"2026-10-30",why:"Nghỉ theo quyết định nhân sự",summary:"19–30/10/2026 · ảnh hưởng lớp A ca chiều và tài khoản"}),
    row("BD02",N("GV04"),"Chờ xác nhận",{tab:"changes",person:"GV04",type:"Nghỉ việc",
    from:"2026-11-01",why:"Đơn xin nghỉ việc",summary:"Từ 01/11/2026 · chưa phân công lớp"})];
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
      const existing=staff.find((r)=>r.id.toUpperCase()===v.code.toUpperCase()||r.name.localeCompare(v.name,"vi",{sensitivity:"base"})===0);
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
        ["Hạn chứng chỉ",r.certificate?"Đến hết "+date(r.certificate):"Chưa ghi"],["Đứng lớp ngày "+date(asOf),issued]]))+
        (days<0?note("Chứng chỉ đã hết hạn.","warning"):days===0?note("Chứng chỉ hết hạn hôm nay, còn hiệu lực đến hết ngày.","warning"):
          days<=30?note("Chứng chỉ hết hạn trong "+days+" ngày.","warning"):"")+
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
          if(entries.some((x)=>x.tab==="changes"&&x.person===r.id&&x.status==="Chờ xác nhận"))return {error:"Nhân sự đang có biến động chờ xác nhận."};
          if(v.type!=="Quay lại"&&v.type===r.status)return {error:"Hồ sơ đã ở trạng thái "+r.status.toLowerCase()+"."};
          if(v.type==="Nghỉ việc")v.until="";
          if(v.type==="Tạm nghỉ"&&!v.until)return {error:"Nhập ngày kết thúc tạm nghỉ."};
          if(v.type==="Tạm nghỉ"&&businessDays(v.from,v.until)<=5)return {error:"Dùng Đơn nghỉ ở MH-07 cho tối đa 5 ngày làm việc."};
          if(v.type==="Quay lại"&&!["Tạm nghỉ","Nghỉ việc"].includes(r.status))return {error:"Hồ sơ hiện chưa ở trạng thái tạm nghỉ/nghỉ việc."};
          entries.push(row("BD"+String(entries.length).padStart(2,"0"),r.name,"Chờ xác nhận",{tab:"changes",person:r.id,...v,summary:v.type+" · "+date(v.from)}));
        },[field("type","Biến động","Tạm nghỉ",{choices:["Tạm nghỉ","Nghỉ việc","Quay lại"]}),
          field("from","Từ ngày",asOf,{type:"date"}),field("until","Đến hết ngày","",{type:"date",required:false}),field("why","Lý do","",{type:"textarea"})])];
    },
  });
})();

