"use strict";
// Dữ liệu mẫu dùng chung cho mọi màn. Mỗi mã trẻ, mã nhân sự, lớp, biểu phí chỉ khai báo một lần tại đây.
// Mỗi màn là ảnh chụp tại một thời điểm mẫu riêng (clock). Màn sau không được chứa dữ liệu mà màn trước đã có khác đi.
window.Scenario = (() => {
  const clocks = {
    "01": ["2026-10-13", "10:00"], "02": ["2026-10-13", "10:00"], "03": ["2026-10-13", "10:00"],
    "04": ["2026-10-13", "10:00"], "05": ["2026-10-13", "15:00"], "06": ["2026-10-13", "10:00"],
    "07": ["2026-10-13", "10:00"], "08": ["2026-10-16", "16:40"], "09": ["2026-10-19", "08:45"],
    "10": ["2026-10-16", "10:00"], "11": ["2026-10-13", "07:40"], "12": ["2026-10-19", "10:00"],
    "13": ["2026-10-31", "10:00"], "14": ["2026-11-04", "09:00"],
  };
  const classes = {
    A: { label: "Lớp A", age: "4–5 tuổi", target: 25, cap: 30, base: 26 },
    B: { label: "Lớp B", age: "4–5 tuổi", target: 25, cap: 30, base: 28 },
  };
  // spans: các khoảng thuộc lớp (from bao gồm, until là ngày đầu tiên không còn thuộc lớp).
  const named = {
    T01: { name: "Bảo An", birth: "2022-03-12", guardian: "Linh", relation: "Mẹ", spans: [["A", "2026-09-01"]] },
    T02: { name: "Minh Anh", birth: "2022-07-10", guardian: "Hạnh", relation: "Mẹ", spans: [["A", "2026-09-01", "2026-11-01"]] },
    T03: { name: "Gia Hân", birth: "2022-09-17", guardian: "Mai", relation: "Mẹ", spans: [] },
    T04: { name: "Khánh Linh", birth: "2022-11-06", guardian: "Tuấn", relation: "Bố", spans: [] },
    T05: { name: "Tuệ Nhi", birth: "2022-05-20", guardian: "Thảo", relation: "Mẹ", spans: [["A", "2026-09-01", "2026-10-13"], ["B", "2026-10-13"]] },
    T06: { name: "Hoàng Minh", birth: "2022-08-08", guardian: "Hòa", relation: "Bố", spans: [["A", "2026-09-01", "2026-10-14"]] },
    T07: { name: "Ngọc Diệp", birth: "2022-04-02", guardian: "Mai", relation: "Mẹ", spans: [["A", "2026-09-01"]] },
    T08: { name: "Đức Anh", birth: "2022-06-15", guardian: "Dũng", relation: "Bố", spans: [["A", "2026-09-01"]] },
    T09: { name: "Hà My", birth: "2022-08-30", guardian: "Trang", relation: "Mẹ", spans: [["A", "2026-09-01"]] },
    T10: { name: "Anh Thư", birth: "2022-02-11", guardian: "Châu", relation: "Mẹ", spans: [["B", "2026-09-01"]] },
    T11: { name: "Quang Minh", birth: "2022-10-03", guardian: "Tâm", relation: "Bố", spans: [["B", "2026-09-01"]] },
    T12: { name: "Gia Bảo", birth: "2022-12-01", guardian: "Lực", relation: "Bố", spans: [["A", "2026-09-01"]] },
    T13: { name: "Phương Linh", birth: "2022-03-28", guardian: "Phương", relation: "Mẹ", spans: [["A", "2026-09-01"]] },
    T14: { name: "Quốc Bảo", birth: "2022-07-19", guardian: "Sơn", relation: "Bố", spans: [["B", "2026-09-01", "2026-10-01"]] },
    T15: { name: "Hải Yến", birth: "2022-09-09", guardian: "Lan", relation: "Mẹ", spans: [["B", "2026-09-01", "2026-10-01"]] },
    T16: { name: "Nhật Nam", birth: "2023-02-10", guardian: "Quân", relation: "Bố", spans: [] },
  };
  // Trẻ mẫu không tên để sĩ số khớp Xếp lớp: lớp A 17 trẻ, lớp B 26 trẻ.
  const samples = {};
  for (let i = 1; i <= 43; i++) {
    const id = "M" + String(i).padStart(2, "0");
    samples[id] = { name: "Trẻ mẫu " + String(i).padStart(2, "0"), birth: "2022-06-01", guardian: "Giám hộ mẫu", relation: "Giám hộ",
      spans: [[i <= 17 ? "A" : "B", "2026-09-01"]], sample: true };
  }
  const children = { ...named, ...samples };
  const staff = {
    GV01: { name: "Nguyễn Ngọc Mai", position: "Giáo viên" }, GV03: { name: "Trần Thu Trang", position: "Giáo viên" },
    GV04: { name: "Đặng Minh Vân", position: "Giáo viên" }, GV05: { name: "Trịnh Thị Nga", position: "Giáo viên" },
    VP01: { name: "Lê Mỹ Hạnh", position: "Văn phòng" }, NV01: { name: "Phạm Văn Long", position: "Nhân viên" },
    TT01: { name: "Võ Thị Hồng", position: "Tổ trưởng chuyên môn" },
  };
  const longLeave = { T09: ["2026-10-12", "2026-10-17"] };
  // Biến động xếp lớp đã duyệt (MH-05). Màn khác đọc qua DemoNav.childPlacement khi phiên chưa có dữ liệu.
  const move = (id, child, type, from, target, before, after, effective, recorded, reason) => ({ id, name: named[child].name, status: "Đã duyệt", tab: "moves",
    subject: { id: child, name: named[child].name }, type, from, target, before, after, effective, recorded, reason, summary: type + " · từ " + effective.split("-").reverse().join("/") });
  const moves = [
    move("XL01", "T05", "Chuyển lớp", "A", "B", "Đang học", "Đang học", "2026-10-13", "2026-10-13", "Quyết định chuyển lớp, ghi lúc 14:00"),
    move("XL02", "T06", "Thôi học", "A", "A", "Đang học", "Thôi học", "2026-10-14", "2026-10-12", "Gia đình chuyển nơi ở"),
    move("XL03", "T09", "Nghỉ dài ngày", "A", "A", "Đang học", "Nghỉ dài ngày", "2026-10-12", "2026-10-09", "Điều trị sau phẫu thuật"),
    move("XL04", "T09", "Quay lại", "A", "A", "Nghỉ dài ngày", "Đang học", "2026-10-17", "2026-10-09", "Hết thời gian nghỉ dài ngày"),
  ];
  const absences = [
    { id: "BN-01", child: "T02", from: "2026-10-12", until: "2026-10-14", reason: "Về quê", channel: "Điện thoại", reporter: "Mẹ Minh Anh", recorded: "11/10/2026 18:30" },
    { id: "BN-02", child: "T12", from: "2026-10-13", until: "2026-10-14", reason: "Sốt nhẹ", channel: "Điện thoại", reporter: "Bố Gia Bảo", recorded: "13/10/2026 10:05" },
  ];
  const careNotes = [
    { child: "T01", text: "Dị ứng tôm", state: "Đã xác nhận" },
    { child: "T02", text: "Phụ huynh báo dị ứng sữa", state: "Chờ xác nhận" },
  ];
  const fees = { tuition: 3700000, from: "2026-09", mealPrice: 30000 };
  const waivers = [
    { id: "MG01", child: "T01", percent: 50, from: "2026-12", until: null, status: "Chờ duyệt" },
    { id: "MG02", child: "T02", percent: 10, from: "2026-10", until: "2026-11", status: "Đã duyệt" },
  ];
  const lockStates = { "2026-09-30": "Khóa kỳ", "2026-10-12": "Khóa ngày", "2026-10-13": "Khóa ngày", "2026-10-16": "Khóa ngày", "2026-10-19": "Mở" };

  const groupOn = (id, day) => {
    const span = children[id]?.spans.find(([, from, until]) => day >= from && (!until || day < until));
    return span ? span[0] : "";
  };
  const members = (group, day) => Object.keys(children).filter((id) => groupOn(id, day) === group);
  const name = (id) => children[id]?.name || id;
  const ageGroup = (id) => ({ 2022: "4–5 tuổi", 2023: "3–4 tuổi", 2021: "5–6 tuổi" })[children[id]?.birth.slice(0, 4)] || "Chưa xác định";
  const onLongLeave = (id, day) => Boolean(longLeave[id] && day >= longLeave[id][0] && day < longLeave[id][1]);
  const absenceOn = (id, day) => absences.find((entry) => entry.child === id && day >= entry.from && day < entry.until);
  const fmt = (iso) => iso ? iso.split("-").reverse().join("/") : "";
  const clock = (screen) => clocks[screen] || clocks["01"];
  const clockText = (screen) => "Thời điểm mẫu · " + fmt(clock(screen)[0]) + " " + clock(screen)[1];
  const nextDay = (iso, delta = 1) => {
    const date = new Date(iso + "T00:00:00Z");
    date.setUTCDate(date.getUTCDate() + delta);
    return date.toISOString().slice(0, 10);
  };

  // Chuyên cần mẫu (nguồn của MH-09 và căn cứ đối soát tiền ăn MH-12).
  function attendance() {
    const src = (id, kind, actual, recorded, evidence, proposal) => ({ id, kind, actual, recorded, evidence, proposal });
    const rec = (date, child, group, result, handoff, sources = [], extra = {}) =>
      ({ id: date + "-" + child, date, child, group, result, handoff, sources, late: false, version: 1, history: [], ...extra });
    const stories = {
      "2026-10-12-T01": rec("2026-10-12", "T01", "A", "Có mặt", "Có mặt", [src("GN-01", "Lượt đón hợp lệ", "07:40", "07:41", "Sổ trực sáng.")]),
      "2026-10-13-T01": rec("2026-10-13", "T01", "A", "Có mặt", "Chưa ghi nhận", [
        src("GN-03", "Lượt đón đã hủy", "08:31", "09:02", "Ghi sai giờ, hủy sau mốc khóa."),
        src("GN-04", "Lượt đón hợp lệ", "08:29", "09:03", "Sổ trực xác nhận trẻ đến lúc 08:29.",
          { result: "Có mặt", late: false, automatic: true, resolved: "Đã duyệt", before: { result: "Có mặt", late: true } }),
        src("GN-05", "Lượt trả", "16:20", "16:20", "Giờ trả chỉ dùng để đối chiếu."),
      ], { version: 2 }),
      "2026-10-13-T05": rec("2026-10-13", "T05", "A", "Chờ xác minh", "Chưa ghi nhận", [
        src("GN-08", "Lượt đón hợp lệ", "09:04", "09:04", "Trẻ đến sau mốc khóa.", { result: "Có mặt", late: true, automatic: true }),
        src("XL01", "Chuyển lớp hồi tố", "", "14:00", "Quyết định chuyển từ lớp A sang lớp B có hiệu lực từ 13/10.", { group: "B" }),
      ]),
      "2026-10-13-T06": rec("2026-10-13", "T06", "A", "Có mặt", "Có mặt", [src("GN-09", "Lượt đón hợp lệ", "08:05", "08:05", "Ngày học cuối trước khi thôi học.")]),
      "2026-10-13-T12": rec("2026-10-13", "T12", "A", "Chờ xác minh", "Chưa ghi nhận", [
        src("BN-02", "Báo nghỉ mới", "", "10:05", "Phụ huynh báo trẻ nghỉ sau mốc khóa.", { result: "Vắng có phép" }),
      ]),
      "2026-10-13-T13": rec("2026-10-13", "T13", "A", "Có mặt", "Có mặt", [
        src("GN-06", "Lượt đón đã hủy", "07:48", "09:20", "Sổ trực xác nhận ghi nhầm trẻ.", { result: "Vắng không phép", automatic: true }),
      ]),
      "2026-10-16-T01": rec("2026-10-16", "T01", "A", "Chờ xác minh", "Chưa ghi nhận", [
        src("GN-14", "Lượt đón hợp lệ", "09:00", "09:00", "Ghi nhận đúng mốc khóa.", { result: "Có mặt", late: true, automatic: true }),
      ]),
      "2026-10-19-T02": rec("2026-10-19", "T02", "A", "Chờ xác minh", "Chưa ghi nhận"),
    };
    const rows = [];
    for (const day of Object.keys(lockStates)) {
      for (const group of Object.keys(classes)) {
        for (const id of members(group, day)) {
          const story = stories[day + "-" + id];
          if (story) { rows.push(story); continue; }
          const absence = absenceOn(id, day);
          if (onLongLeave(id, day)) rows.push(rec(day, id, group, "Vắng có phép", "Nghỉ dài ngày"));
          else if (absence) rows.push(rec(day, id, group, "Vắng có phép", "Báo nghỉ", [src(absence.id, "Báo nghỉ", "", fmt(absence.from) + "–" + fmt(nextDay(absence.until, -1)), "Phụ huynh báo trước.")]));
          else rows.push(rec(day, id, group, "Có mặt", "Có mặt"));
        }
      }
    }
    return rows;
  }
  // Đề nghị đang chờ có thể đổi Có mặt: lượt ghi/hủy từ mốc khóa 09:00 chưa được xử lý.
  const pendingProposal = (record) => record.sources.some(({ recorded, proposal }) =>
    proposal?.automatic && !proposal.resolved && recorded >= "09:00");

  return { clocks, clock, clockText, classes, children, named, staff, longLeave, moves, absences, careNotes, fees, waivers, lockStates,
    groupOn, members, name, ageGroup, onLongLeave, absenceOn, attendance, pendingProposal, nextDay, fmt };
})();
