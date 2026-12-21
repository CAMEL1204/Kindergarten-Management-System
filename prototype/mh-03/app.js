
(() => {
  const {mount,row,field,action,facts,card,note,date} = Demo;
  const asOf = Scenario.clock("03")[0];
  // Mốc giờ theo seed CAU_HINH phiên 1 (chốt trưa 09:15, chốt xế 14:00).
  const hours = [["open","Bắt đầu đón","07:00"],["breakfast","Chốt sáng","07:45"],["endIn","Kết thúc đón","08:30"],
    ["handoff","Bàn giao sáng","08:30"],["lock","Khóa chuyên cần","09:00"],["lunch","Chốt trưa","09:15"],
    ["snack","Chốt xế","14:00"],["startOut","Bắt đầu trả","16:00"],["endOut","Kết thúc trả","17:30"]];
  const meals=[["breakfast","Sáng"],["lunch","Trưa"],["snack","Xế"]];
  const presets=Object.fromEntries(hours.map(([k,,v])=>[k,v]));
  for(const [key] of meals){ presets[key+"Source"]=key==="breakfast"?"Có mặt tại mốc chốt":"Bản bàn giao";presets[key+"Portion"]="1"; }
  const entries=[row("CH01","Cấu hình năm học 2026–2027","Đang áp dụng",{from:"2026-09-01",v:1,values:{...presets}}),
    row("CH00","Cấu hình học kỳ trước","Hết hiệu lực",{from:"2026-04-01",until:"2026-09-01",v:0,values:{...presets,breakfast:"07:30"}})];
  const tabs=[["main","Phiên cấu hình"],["days","Lịch nghỉ & Cấu hình ngày"]];
  const pinned=row("A-1013","Lớp A · 13/10/2026","Đang áp dụng",{tab:"days",from:"2026-10-13",v:1,values:entries[0].values,summary:"Giữ CH01 · ngày đã phát sinh giao nhận"});
  entries.forEach((r)=>{r.tab="main";}); entries.push(pinned);
  const statusOf = (r) => r.tab==="days" ? r.status : r.from > asOf ? "Sắp áp dụng" : r.until && r.until <= asOf ? "Hết hiệu lực" : "Đang áp dụng";
  const range = (r) => "Từ "+date(r.from)+(r.until ? " đến hết "+date(Scenario.nextDay(r.until,-1)) : "");
  const currentConfig = () => entries.find(r => r.tab === "main" && statusOf(r) === "Đang áp dụng");
  mount({id:"03",title:"Cấu hình vận hành",section:"Quản trị",roles:["bgh"],tabs,records:entries,
    summary:()=>{
      const current = currentConfig();
      return current ? card("Thông số cấu hình đang áp dụng", facts([
        ["Phiên",current.v],["Hiệu lực",range(current)],...hours.map(([key,label])=>[label,current.values[key]]),
      ])) : note("Chưa có phiên có hiệu lực vào ngày demo.");
    },
    statusRow:r=>statusOf(r),summaryRow:r=>r.summary||range(r)+" · chốt sáng "+r.values.breakfast+" · khóa "+r.values.lock,
    create:s=>s.tab==="main" ? action("Lập phiên cấu hình",(v)=>{
      if (!(v.open < v.breakfast && v.breakfast <= v.endIn && v.endIn <= v.handoff && v.handoff < v.lock &&
        v.lock <= v.lunch && v.lunch < v.snack && v.snack < v.startOut && v.startOut < v.endOut))
        return {error:"Các mốc phải theo thứ tự đón, bàn giao, khóa, chốt trưa/xế và trả."};
      if (meals.some(([k])=>!(+v[k+"Portion"]>0))) return {error:"Định mức mỗi bữa phải lớn hơn 0."};
      // Ngày đã có giao nhận, chốt suất hoặc khóa giữ cấu hình cũ: phiên mới chỉ áp dụng từ ngày sau ngày đang xem.
      if (!v.from || v.from <= asOf) return {error:"Phiên mới phải bắt đầu sau "+date(asOf)+"; các ngày đã phát sinh giữ phiên cũ."};
      if (entries.some((r)=>r.tab==="main"&&r.from>=v.from)) return {error:"Đã có phiên bắt đầu từ ngày này hoặc muộn hơn."};
      const version=Math.max(...entries.map((r)=>r.v))+1;
      const current=entries.find((r)=>r.tab==="main"&&!r.until&&r.from<v.from);
      if (current) current.until=v.from;
      entries.unshift(row("CH"+String(version).padStart(2,"0"),"Cấu hình phiên "+version,"Sắp áp dụng",{tab:"main",from:v.from,v:version,values:v}));
    },[field("from","Hiệu lực từ",Scenario.nextDay(asOf,1),{type:"date"}),
      ...hours.map(([key,label])=>field(key,label,(currentConfig()?.values || presets)[key],{type:"time"})),
      ...meals.flatMap(([key,label])=>[field(key+"Source",label+" · nguồn danh sách",(currentConfig()?.values || presets)[key+"Source"],
        {choices:["Có mặt tại mốc chốt","Bản bàn giao"]}),
        field(key+"Portion",label+" · định mức",(currentConfig()?.values || presets)[key+"Portion"],{type:"number",min:0.1,step:0.1})])]) : null,
    details:r=>card("Mốc áp dụng",facts([["Phiên",r.v],["Hiệu lực",range(r)],...hours.map(([k,label])=>[label,r.values[k]])])) +
      card("Căn cứ từng bữa",facts(meals.map(([k,label])=>[label,r.values[k+"Source"]+" · "+r.values[k+"Portion"]+" suất/trẻ"]))) +
      (r.tab==="days"?note("Phiên CH01 đã gắn ngày. Tạo phiên mới giữ nguyên căn cứ của ngày này."):""),
  });
})();
