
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
  }
  return { roles, url, params, enc, paint };
})();

