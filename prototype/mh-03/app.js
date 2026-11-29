
(() => {
  const {mount,row,field,action,facts,card,note,date} = Demo;
  const hours = [["open","Bắt đầu đón","07:00"],["breakfast","Chốt sáng","07:45"],["endIn","Kết thúc đón","08:30"],
    ["handoff","Bàn giao sáng","08:30"],["lock","Khóa chuyên cần","09:00"],["lunch","Chốt trưa","10:00"],
    ["snack","Chốt xế","13:30"],["startOut","Bắt đầu trả","16:00"],["endOut","Kết thúc trả","17:30"]];
  const meals=[["breakfast","Sáng"],["lunch","Trưa"],["snack","Xế"]];
  const presets=Object.fromEntries(hours.map(([k,,v])=>[k,v]));
  for(const [key] of meals){ presets[key+"Source"]=key==="breakfast"?"Có mặt tại mốc chốt":"Bản bàn giao";presets[key+"Portion"]="1"; }
  const entries=[row("CH01","Cấu hình năm học 2026–2027","Đang áp dụng",{from:"2026-09-01",v:1,values:{...presets},summary:"Chốt sáng 07:45 · khóa 09:00"}),
    row("CH00","Cấu hình học kỳ trước","Hết hiệu lực",{from:"2026-04-01",v:0,values:{...presets,breakfast:"07:30"},summary:"Chốt sáng 07:30"})];
  const tabs=[["main","Các phiên cấu hình"],["days","Phiên theo ngày"]];
  const pinned=row("A-1013","Lớp A · 13/10/2026","Đang áp dụng",{tab:"days",from:"2026-10-13",v:1,values:entries[0].values,summary:"Giữ CH01 · ngày đã phát sinh giao nhận"});
  entries.forEach((r)=>{r.tab="main";}); entries.push(pinned);
  mount({id:"03",title:"Cấu hình vận hành",section:"Quản trị",roles:["bgh"],tabs,records:entries,
    create:s=>s.tab==="main" ? action("Lập phiên cấu hình",(v)=>{
      if (!(v.open < v.breakfast && v.breakfast <= v.endIn && v.endIn <= v.handoff && v.handoff < v.lock &&
        v.lock <= v.lunch && v.lunch < v.snack && v.snack < v.startOut && v.startOut < v.endOut))
        return {error:"Các mốc phải theo thứ tự đón, bàn giao, khóa, chốt trưa/xế và trả."};
      if (meals.some(([k])=>!(+v[k+"Portion"]>0))) return {error:"Định mức mỗi bữa phải lớn hơn 0."};
      if(entries.some((r)=>r.tab==="main"&&r.from===v.from)) return {error:"Đã có phiên bắt đầu ngày này."};
      const version=Math.max(...entries.map((r)=>r.v))+1;
      entries.unshift(row("CH"+String(version).padStart(2,"0"),"Cấu hình phiên "+version,v.from>"2026-10-13"?"Sắp áp dụng":"Đã duyệt",
        {tab:"main",from:v.from,v:version,values:v,summary:"Chốt sáng "+v.breakfast+" · khóa "+v.lock}));
    },[field("from","Hiệu lực từ","2026-10-19",{type:"date"}),...hours.map(([key,label,value])=>field(key,label,value,{type:"time"})),
      ...meals.flatMap(([key,label])=>[field(key+"Source",label+" · nguồn danh sách",presets[key+"Source"],{choices:["Có mặt tại mốc chốt","Bản bàn giao"]}),
        field(key+"Portion",label+" · định mức",presets[key+"Portion"],{type:"number",min:0.1,step:0.1})])]) : null,
    details:r=>card("Mốc áp dụng",facts([["Phiên",r.v],["Từ ngày",date(r.from)],...hours.map(([k,label])=>[label,r.values[k]])])) +
      card("Căn cứ từng bữa",facts(meals.map(([k,label])=>[label,r.values[k+"Source"]+" · "+r.values[k+"Portion"]+" suất/trẻ"]))) +
      (r.tab==="days"?note("Phiên CH01 đã gắn ngày. Tạo phiên mới giữ nguyên căn cứ của ngày này."):""),
  });
})();

