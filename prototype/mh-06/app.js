
(() => {
  const {mount,row,field,action,reason,facts,card,note,date,link} = Demo;
  const asOf="2026-10-13";
  const initialStaff=[
    row("GV01","Nguyễn Ngọc Mai","Đang làm",{tab:"staff",position:"Giáo viên",group:"Lớp A",degree:"Cao đẳng Sư phạm mầm non",
      certificate:"2026-10-29",papers:"Đã đối chiếu hồ sơ",summary:"GV lớp A · chứng chỉ sắp hết hạn"}),
    row("GV03","Trần Thu Trang","Đang làm",{tab:"staff",position:"Giáo viên",group:"Lớp A",degree:"Đại học Giáo dục mầm non",
      certificate:"2026-12-01",papers:"Đã đối chiếu hồ sơ",summary:"GV lớp A"}),
    row("GV04","Đặng Minh Vân","Đang làm",{tab:"staff",position:"Giáo viên",group:"Chưa phân công",degree:"Đại học Giáo dục mầm non",
      certificate:"2026-10-02",papers:"Thiếu giấy khám sức khỏe",summary:"Chứng chỉ hết hạn · thiếu giấy tờ"}),
    row("GV05",Scenario.staff.GV05.name,"Đang làm",{tab:"staff",position:"Giáo viên",group:"Giáo viên dự phòng · dạy thay",degree:"Đại học Giáo dục mầm non",
      certificate:"2027-06-30",papers:"Đã đối chiếu hồ sơ",summary:"Đủ điều kiện dạy thay"}),
    row("VP01","Lê Mỹ Hạnh","Tạm nghỉ",{tab:"staff",position:"Văn phòng",group:"Văn phòng",papers:"Đủ",summary:"Tạm nghỉ theo quyết định nhân sự"}),
  ];
  const staff=DemoNav.readSession("staff-directory-v2",initialStaff);
  // BD01 đã xác nhận (MH-07 dùng làm căn cứ dạy thay PDT02); BD02 chờ BGH xác nhận.
  const changes=DemoNav.readSession("staff-changes-v2",[row("BD01","Trần Thu Trang","Đã xác nhận",{tab:"changes",person:"GV03",type:"Tạm nghỉ",
    from:"2026-10-19",until:"2026-10-30",why:"Nghỉ theo quyết định nhân sự",summary:"19–30/10/2026 · ảnh hưởng lớp A và tài khoản"}),
    row("BD02","Đặng Minh Vân","Chờ xác nhận",{tab:"changes",person:"GV04",type:"Nghỉ việc",
    from:"2026-11-01",why:"Đơn xin nghỉ việc",summary:"Từ 01/11/2026 · chưa phân công lớp"})]);
  const entries=[...staff,...changes];
  const saveStaff=()=>DemoNav.writeSession("staff-directory-v2",staff);
  const saveChanges=()=>DemoNav.writeSession("staff-changes-v2",changes);
  const effectiveStatus=(r,day)=>{
    const change=DemoNav.staffChangeAt(changes,r.id,day);
    return change?.type==="Quay lại"?"Đang làm":change?.type||r.status;
  };
  const dayMs=86400000;
  function create(s){
    if(DemoNav.params.get("scenario")==="1"&&s.role==="bgh"&&s.tab==="changes")return action("Ghi ngoại lệ lịch làm việc mẫu",v=>{
      if(!v.day||!["Làm việc","Nghỉ"].includes(v.working))return {error:"Chọn ngày và trạng thái lịch."};
      const calendar=DemoNav.readSession("working-days",{});
      if(!DemoNav.writeSession("working-days",{...calendar,[v.day]:v.working==="Làm việc"}))
        return {error:"Phiên trình duyệt chưa lưu được lịch dùng chung."};
    },[field("day","Ngày",s.date,{type:"date"}),field("working","Lịch đã xác nhận","Nghỉ",{choices:["Nghỉ","Làm việc"]})]);
    if(s.role!=="vp"||s.tab!=="staff")return;
    return action("Thêm hồ sơ nhân sự",(v)=>{
      const existing=staff.find((r)=>r.id===v.code||r.name.localeCompare(v.name,"vi",{sensitivity:"base"})===0);
      if(existing)return {error:"Nghi trùng hồ sơ "+existing.id+". Mở hồ sơ cũ để ghi nhận quay lại."};
      if(!v.name||!v.code)return {error:"Nhập mã và tên."};
      const record=row(v.code,v.name,"Chờ xác nhận",{tab:"staff",position:v.position,papers:"Chờ đối chiếu",summary:v.position});
      staff.push(record);entries.push(record);saveStaff();
    },[field("code","Mã nhân sự"),field("name","Họ tên"),field("position","Chức vụ","Giáo viên",{choices:["Giáo viên","Văn phòng","Bếp"]})]);
  }
  mount({id:"06",title:"Hồ sơ nhân sự",section:"Nhân sự & lịch",roles:["vp","bgh"],tabs:[["staff","Hồ sơ"],["changes","Biến động"]],records:entries,create,
    contexts:[field("date","Ngày xem hiệu lực",asOf,{choices:[asOf,"2026-10-16","2026-10-19","2026-10-30","2026-11-02"].map(d=>[d,date(d)])})],
    statusRow:(r,s)=>r.tab==="staff"?effectiveStatus(r,s.date):r.status,
    details:(r,s)=>{
      if(r.tab==="changes")return card("Căn cứ nhân sự",facts([["Mã nhân sự",r.person],["Biến động",r.type],["Từ ngày",date(r.from)],["Đến hết",date(r.until)],
        ["Lý do",r.why],["Ý kiến",r.comment],["Ảnh hưởng","Đối chiếu phân công và tài khoản từ ngày hiệu lực"]]))+
        '<div class="demo-links">'+link("Mở phân công & lịch","07",s.role,{tab:"schedule"})+
        (s.role==="bgh"?" "+link("Mở tài khoản","01",s.role,{date:r.from,staff:r.person}):"")+"</div>";
      const days=(Date.parse(r.certificate)-Date.parse(s.date))/dayMs;
      const issued=r.position==="Giáo viên"?(effectiveStatus(r,s.date)!=="Đang làm"||!r.degree||!r.certificate||days<0||
        r.papers?.startsWith("Thiếu")||r.papers==="Chờ đối chiếu"?"Chưa đủ điều kiện":"Đủ điều kiện"):"Không áp dụng";
      return card("Hồ sơ và văn bằng",facts([["Chức vụ",r.position],["Phạm vi",r.group],["Văn bằng",r.degree],["Giấy tờ",r.papers],
        ["Hạn chứng chỉ",date(r.certificate)],["Đứng lớp ngày "+date(s.date),issued]]))+
        (days<0?note("Chứng chỉ đã hết hạn.","warning"):days===0?note("Chứng chỉ hết hạn hôm nay, còn hiệu lực đến hết ngày.","warning"):
          days<=30?note("Chứng chỉ hết hạn trong "+days+" ngày.","warning"):"")+
        '<div class="demo-links">'+link("Nghỉ tối đa 5 ngày làm việc · Đơn nghỉ","07",s.role,{tab:"leave"})+"</div>";
    },
    actions:(r,s)=>{
      if(s.role==="bgh"&&r.status==="Chờ xác nhận")return [action("Xác nhận",()=>{
        r.status=r.tab==="staff"?"Đang làm":"Đã xác nhận";
        if(r.tab==="staff")saveStaff();else saveChanges();
      }),reason("Từ chối","Từ chối",(v)=>{r.comment=v;r.status="Từ chối";if(r.tab==="staff")saveStaff();else saveChanges();})];
      if(s.role!=="vp"||r.tab!=="staff")return [];
      return [action("Cập nhật văn bằng / giấy tờ",(v)=>{
        r.degree=v.degree;r.certificate=v.certificate;r.papers=v.papers;saveStaff();
      },[field("degree","Văn bằng",r.degree||"",{required:false}),field("certificate","Hạn chứng chỉ",r.certificate||"",{type:"date",required:false}),
        field("papers","Tình trạng giấy tờ",r.papers)]),
        action("Lập biến động",(v)=>{
          if(!v.why || (v.until&&v.until<v.from))return {error:"Kiểm tra ngày và lý do biến động."};
          if(v.type==="Tạm nghỉ"&&!v.until)return {error:"Nhập ngày kết thúc tạm nghỉ."};
          if(v.type==="Tạm nghỉ"&&DemoNav.workingDays(v.from,v.until)<=5)return {error:"Dùng Đơn nghỉ ở MH-07 cho tối đa 5 ngày làm việc."};
          if(v.type==="Quay lại"&&!["Tạm nghỉ","Nghỉ việc"].includes(effectiveStatus(r,v.from)))return {error:"Hồ sơ tại ngày hiệu lực chưa ở trạng thái tạm nghỉ/nghỉ việc."};
          const change=row("BD"+String(entries.length).padStart(2,"0"),r.name,"Chờ xác nhận",{tab:"changes",person:r.id,...v,summary:v.type+" · "+date(v.from)});
          changes.push(change);entries.push(change);saveChanges();
        },[field("type","Biến động","Tạm nghỉ",{choices:["Tạm nghỉ","Nghỉ việc","Quay lại"]}),
          field("from","Từ ngày",asOf,{type:"date"}),field("until","Đến hết ngày","",{type:"date",required:false}),field("why","Lý do","",{type:"textarea"})])];
    },
  });
})();

