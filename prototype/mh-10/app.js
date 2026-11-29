
(() => {
  const {mount,row,field,action,card,facts,note,date,link}=Demo;
  const weeks=[["2026-10-12","12–18/10/2026"],["2026-10-19","19–25/10/2026"]];
  const meals={sang:"Sáng",trua:"Trưa",xe:"Xế"};
  const children={T01:"Bảo An",T02:"Minh Anh"};
  const initial={
    sequence:10,
    menus:[
      {week:"2026-10-12",version:1,status:"Đã duyệt",luc_thong_bao:"2026-10-12T07:00",meals:[
        {id:"BUA01",day:"2026-10-12",meal:"trua",food:"Cơm thịt gà · canh bí",batch:"CS01"},
        {id:"BUA02",day:"2026-10-13",meal:"sang",food:"Cháo thịt bằm"},
        {id:"BUA03",day:"2026-10-14",meal:"xe",food:"Bánh mềm và sữa"},
      ]},
      {week:"2026-10-19",version:1,status:"Nháp",meals:[
        {id:"BUA04",day:"2026-10-19",meal:"trua",food:"Cá kho · canh cải"},
      ]},
    ],
    responses:[{day:"2026-10-12",meal:"trua",group:"A",child:"T01",kind:"Về sớm",when:"10:45",detail:"Phụ huynh xin về trước bữa trưa."}],
  };
  const model=DemoNav.readSession("weekly-menus",initial);
  const {menus,responses}=model;
  const entries=[];
  const save=()=>DemoNav.writeSession("weekly-menus",model);
  const latest=(week)=>menus.filter(m=>m.week===week).at(-1);
  const approved=(week)=>menus.filter(m=>m.week===week&&m.status==="Đã duyệt").at(-1);
  const notified=(week)=>menus.filter(m=>m.week===week&&m.luc_thong_bao).at(-1);
  const newId=()=>"BUA"+(++model.sequence);
  // Thông báo chỉ ghi cho lớp A (giáo viên lớp A gửi); lớp khác vẫn thấy trạng thái duyệt.
  const status=(m,s)=>m.luc_thong_bao&&(!s||s.group!=="B")?"Đã thông báo":m.status;
  const group=s=>s.group==="B"?"B":"A";
  const linkedResponses=(r,s)=>responses.filter(p=>p.day===r.day&&p.meal===r.meal&&p.group===group(s));
  function addMeal(menu,data){
    menu.meals.push(data);
    entries.unshift(row(data.id,meals[data.meal]+" · "+date(data.day),menu.status,{...data,menu,week:menu.week}));
  }
  for(const menu of menus){
    const existing=menu.meals;
    menu.meals=[];
    for(const data of existing)addMeal(menu,data);
  }
  function changeStatus(menu,status){
    menu.status=status;
    save();
  }
  const formFood=r=>[field("food","Món ăn",r.food,{type:"textarea"}),field("comment","Lưu ý khi đổi món","",{required:false})];
  const mayApprove=(m,s)=>s.role==="bgh"||(s.role==="td"&&DemoNav.hasGrant("Duyệt thực đơn",group(s),m.week,"12:00"));
  mount({id:"10",title:"Thực đơn tuần",section:"Vận hành trong ngày",roles:["bep","bgh","gv","td"],records:entries,
    tabs:[["menu","Thực đơn theo tuần"]],contexts:[field("week","Tuần","2026-10-12",{choices:weeks}),
      field("group","Lớp","A",{choices:[["A","Lớp A"],["B","Lớp B"]],show:s=>s.role!=="gv"}),
      field("meal","Bữa","",{choices:[["","Tất cả"],...Object.entries(meals)]})],
    onRole:s=>{if(s.role==="gv")s.group="A";},
    visible:(r,s)=>r.week===s.week&&(!s.meal||s.meal===r.meal)&&
      (s.role==="bep"||s.role==="bgh"||mayApprove(r.menu,s)||r.menu===approved(s.week)||r.menu===notified(s.week)),
    statusRow:(r,s)=>status(r.menu,s),summaryRow:r=>"Phiên tuần "+r.menu.version+" · "+r.food,
    create:s=>s.role==="bep"&&(!latest(s.week)||latest(s.week).status==="Nháp")?action("Lập bữa ăn",v=>{
      const start=Date.parse(s.week), when=Date.parse(v.day);
      if(!v.food||!Object.hasOwn(meals,v.meal)||!(when>=start&&when<start+7*86400000))return {error:"Chọn bữa, món và ngày thuộc tuần đang xem."};
      let menu=latest(s.week);
      if(menu?.status&&menu.status!=="Nháp")return {error:"Chỉ thêm bữa vào phiên tuần nháp."};
      if(menu?.meals.some(r=>r.day===v.day&&r.meal===v.meal))return {error:"Ngày và bữa này đã có trong phiên tuần."};
      if(!menu){menu={week:s.week,version:1,status:"Nháp",meals:[]};menus.push(menu);}
      addMeal(menu,{id:newId(),day:v.day,meal:v.meal,food:v.food});
      save();
    },[field("day","Ngày",s.week,{type:"date"}),field("meal","Bữa","trua",{choices:Object.entries(meals)}),
      field("food","Món ăn","",{type:"textarea"})]):null,
    details:(r,s)=>{
      const menu=r.menu, feedback=linkedResponses(r,s);
      const proposals=DemoNav.readSession("care-proposals",[]);
      const allergy=feedback.some(p=>p.kind==="Dị ứng"||p.kind==="Chế độ ăn");
      const needsContact=menu.recontact&&!menu.luc_thong_bao||
        (menu===notified(menu.week)&&Boolean(approved(menu.week)?.recontact&&!approved(menu.week)?.luc_thong_bao))||allergy;
      return card("Thực đơn và phiên bản",facts([["Ngày",date(r.day)],["Món ăn",r.food],["Phiên tuần",menu.version],
        ["Trạng thái duyệt tuần",menu.status],["Ý kiến",menu.comment],["Thông báo",menu.luc_thong_bao?"Đã thông báo cho lớp A":"Chưa thông báo"]]))+
        (needsContact?note("Thực đơn hoặc lưu ý ăn uống đã thay đổi. Giáo viên cần liên hệ lại với phụ huynh của trẻ liên quan.","warning"):"")+
        (s.role!=="td"?card("Phản hồi lớp "+group(s),group(s)==="A"?facts([["T01","Dị ứng tôm · Đã xác nhận"],["T02","Dị ứng sữa · Chờ xác nhận"]])+
          feedback.map(p=>facts([["Trẻ",children[p.child]],["Loại",p.kind],["Giờ về sớm",p.when],["Ghi chú",p.detail],
            ...(p.proposal?[["Hồ sơ chăm sóc",proposals.find(q=>q.id===p.proposal)?.state||"Đã gửi đề nghị · chờ Văn phòng ghi"]]:[])] )).join(""):"<p>Chưa ghi phản hồi cho lớp này.</p>"):"")+
        (allergy&&s.role==="gv"?'<div class="demo-links">'+[...new Set(feedback.filter(p=>p.proposal).map(p=>p.child))]
          .map(child=>link("Mở lưu ý · "+children[child],"04","gv",{tab:"care",child,record:r.id,week:r.week,meal:r.meal})).join("")+"</div>":"")+
        (r.batch&&menu.status==="Đã duyệt"&&["gv","bep"].includes(s.role)&&group(s)==="A"?
          '<div class="demo-links">'+link("Mở đề nghị điều chỉnh suất","11",s.role,{group:"A",date:r.day,meal:r.meal,
            record:r.batch,tab:"adjust",returnRecord:r.id,week:r.week})+"</div>":"");
    },
    actions:(r,s)=>{
      const menu=r.menu;
      const isLatest=menu===latest(menu.week);
      if(s.role==="bep"&&isLatest&&menu.status==="Nháp")return [
        action("Gửi duyệt phiên tuần",()=>changeStatus(menu,"Chờ duyệt")),action("Sửa món",v=>{
          if(!v.food)return {error:"Nhập món ăn."};
          menu.meals.find(item=>item.id===r.id).food=r.food=v.food;
          menu.comment=v.comment;save();
        },formFood(r))];
      if(s.role==="bep"&&isLatest&&menu.status==="Đã duyệt")return [action("Lập phiên điều chỉnh tuần",v=>{
        if(!v.food||v.food===r.food)return {error:"Nhập món ăn đã thay đổi."};
        const next={week:menu.week,version:menu.version+1,status:"Nháp",comment:v.comment,recontact:Boolean(notified(menu.week)),meals:[]};
        menus.push(next);
        for(const data of menu.meals)addMeal(next,{...data,id:newId(),food:data.id===r.id?v.food:data.food});
        save();
      },formFood(r))];
      if(mayApprove(menu,s)&&isLatest&&menu.status==="Chờ duyệt")return [
        action("Duyệt thực đơn tuần",()=>changeStatus(menu,"Đã duyệt")),
        action("Trả về nháp",v=>{if(!v.reason)return {error:"Nhập lý do trả lại."};menu.comment=v.reason;changeStatus(menu,"Nháp");},
          [field("reason","Lý do","",{type:"textarea"})])];
      if(s.role==="gv"&&menu===approved(menu.week)&&!menu.luc_thong_bao)return [action("Thông báo cho lớp A",()=>{
        menu.luc_thong_bao=Scenario.clock("10").join("T");save();
      })];
      const eligible=Object.entries(children).filter(([id])=>{
        const movement=DemoNav.childPlacement(id,r.day);
        return !movement||movement.target==="A"&&movement.after==="Đang học";
      });
      if(s.role==="gv"&&eligible.length&&menu===notified(menu.week))return [action("Ghi phản hồi",v=>{
        if(!eligible.some(([id])=>id===v.child)||!v.detail||(v.kind==="Về sớm"&&!v.when))return {error:"Nhập trẻ trong lớp, nội dung và giờ dự kiến nếu về sớm."};
        const followUp=v.kind==="Dị ứng"||v.kind==="Chế độ ăn";
        let proposalId;
        if(followUp){
          const proposals=DemoNav.readSession("care-proposals",[]);
          const proposal={id:"LY-"+(++model.sequence),child:v.child,text:v.detail,
            basis:"Phản hồi phụ huynh · "+date(r.day)+" · "+meals[r.meal],from:r.day};
          if(!DemoNav.writeSession("care-proposals",[...proposals,proposal]))
            return {error:"Phiên trình duyệt chưa lưu được đề nghị. Mở MH-04 để nhập trực tiếp hoặc dùng cùng địa chỉ máy chủ cho hai màn."};
          proposalId=proposal.id;
        }
        responses.push({...v,day:r.day,meal:r.meal,group:"A",proposal:proposalId});save();
      },[field("child","Trẻ",eligible[0][0],{choices:eligible}),
        field("kind","Loại","Về sớm",{choices:["Về sớm","Dị ứng","Chế độ ăn"]}),field("when","Giờ về sớm","",{type:"time",required:false}),
        field("detail","Nội dung","",{type:"textarea"})])];
      return [];
    },
  });
})();

