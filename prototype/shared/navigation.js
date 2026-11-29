
"use strict";
window.DemoNav = (() => {
  const roles = { bgh:"Ban giám hiệu", vp:"Văn phòng", gv:"Giáo viên · Lớp A", kt:"Kế toán", bep:"Bộ phận bếp", truc:"Nhân sự trực",
    nh:"Được giao duyệt nhận trẻ hộ", hy:"Được giao duyệt hủy lượt trả", cc:"Được giao duyệt chuyên cần", td:"Được ủy quyền duyệt thực đơn" };
  const menu = [
    ["Hồ sơ & lớp", [["04","Hồ sơ trẻ","bgh vp gv"],["05","Xếp lớp & sĩ số","bgh vp"]]],
    ["Vận hành trong ngày", [["08","Đón trả & báo nghỉ","bgh vp gv truc nh hy"],["09","Chuyên cần","bgh gv cc"],["10","Thực đơn tuần","bgh gv bep td"],["11","Suất ăn theo bữa","gv bep"]]],
    ["Nhân sự & lịch", [["06","Hồ sơ nhân sự","bgh vp"],["07","Phân công & lịch của tôi","bgh vp gv"]]],
    ["Học phí", [["02","Biểu phí & miễn giảm","bgh kt","fees"],["12","Bảng phải thu","bgh kt"],["13","Thu tiền & công nợ","bgh kt"]]],
    ["Báo cáo", [["14","Báo cáo của tôi","gv vp kt bep","mine"],["14","Hộp báo cáo nhận được","bgh","inbox"],["14","Tổng hợp toàn trường","bgh","school"]]],
    ["Quản trị", [["01","Tài khoản & phân quyền","bgh"],["02","Danh mục dùng chung","bgh vp","directory"],["03","Cấu hình vận hành","bgh"]]],
  ];
  const params = new URLSearchParams(location.search);
  const enc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" })[char]);
  function url(id, role, context = {}) {
    const query = new URLSearchParams({ ...(role ? { role } : {}), ...context }).toString();
    return `../mh-${id}/index.html${query ? "?" + query : ""}`;
  }
  function render(id, role, tab = "") {
    const groups = menu.map(([title, items]) => {
      const links = items.filter(([, , allowed]) => allowed.split(" ").includes(role));
      return links.length ? `<p class="nav-group">${enc(title)}</p>${links.map(([screen, label, , target]) => {
        if (screen === "07" && role === "gv") target = "mine";
        const current = screen === id && (!target || target === tab || (target === "directory" && ["school","classes"].includes(tab)));
        return `<a href="${enc(url(screen, role, target ? { tab: target } : {}))}" ${current ? 'aria-current="page"' : ""}>${enc(label)}</a>`;
      }).join("")}` : "";
    }).join("");
    return `<a href="../index.html" class="brand hub-link"><span class="brand-mark" aria-hidden="true">MN</span>Quản lý mầm non</a>
      <nav class="nav" aria-label="Điều hướng chính">${groups}</nav>`;
  }
  function paint(id, role, mobileId, tab) {
    const html = render(id, role, tab);
    document.getElementById("sidebar").innerHTML = html;
    document.getElementById(mobileId).innerHTML = html + '<div class="dialog-actions"><button type="button" data-close>Đóng menu</button></div>';
    const heading = document.querySelector("main .heading > div");
    if (window.Scenario && heading && !document.getElementById("clock-chip")) {
      const chip = document.createElement("p");
      chip.id = "clock-chip";
      chip.className = "badge info clock-chip";
      chip.textContent = Scenario.clockText(id);
      heading.append(chip);
    }
  }
  // Ngày hiển thị và nhập theo dd/MM/yyyy, kỳ theo MM/yyyy; lưu nội bộ theo ISO.
  function fromISO(value, kind = "date") {
    if (!value) return "";
    const parts = value.split("-");
    return kind === "month" ? parts[1] + "/" + parts[0] : parts.reverse().join("/");
  }
  function toISO(text, kind = "date") {
    const value = String(text || "").trim();
    if (kind === "month") {
      const match = /^(\d{2})\/(\d{4})$/.exec(value);
      return match && +match[1] >= 1 && +match[1] <= 12 ? match[2] + "-" + match[1] : "";
    }
    const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(value);
    if (!match) return "";
    const iso = match[3] + "-" + match[2] + "-" + match[1];
    const date = new Date(iso + "T00:00:00Z");
    return !Number.isNaN(+date) && date.toISOString().slice(0, 10) === iso ? iso : "";
  }
  const dateAttrs = (kind = "date") => kind === "month" ?
    'inputmode="numeric" placeholder="mm/yyyy" pattern="\\d{2}/\\d{4}" data-kind="month" autocomplete="off"' :
    'inputmode="numeric" placeholder="dd/mm/yyyy" pattern="\\d{2}/\\d{2}/\\d{4}" data-kind="date" autocomplete="off"';
  // Đổi mọi ô ngày/kỳ trong form về ISO. Trả về chuỗi lỗi nếu có ô sai định dạng.
  function convertDates(form, values) {
    for (const input of form.querySelectorAll("[data-kind]")) {
      if (!input.value.trim()) { values[input.name] = ""; continue; }
      const iso = toISO(input.value, input.dataset.kind);
      if (!iso) return input.dataset.kind === "month" ? "Kỳ phải theo dạng mm/yyyy." : "Ngày phải theo dạng dd/mm/yyyy và là ngày có thật.";
      values[input.name] = iso;
    }
    return "";
  }
  return { roles, url, params, enc, paint, fromISO, toISO, dateAttrs, convertDates };
})();

