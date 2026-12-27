
"use strict";

(() => {
  const showLoadError = window.showLoadError = text => {
    document.getElementById("main").innerHTML =
      '<div class="notice error" role="alert"><p></p><button type="button" class="primary">Thử lại</button></div>';
    document.querySelector("#main p").textContent = typeof text === "string" ? text :
      "Trang chưa tải xong. Kiểm tra kết nối rồi thử lại.";
    document.querySelector("#main button").onclick = () => location.reload();
  };
  // navigation.js tải hỏng thì chưa có DemoNav, các bước sau không chạy được.
  if (typeof DemoNav === "undefined") return showLoadError();
  const offline = location.protocol === "file:";
  const screen = location.pathname.match(/\/mh-(\d{2})\/index\.html$/)?.[1];
  const role = DemoNav.params.get("role");
  if (offline && screen && Object.hasOwn(DemoNav.roles, role) && !DemoNav.canOpenLocal(screen, role)) {
    const query = new URLSearchParams({role});
    for (const key of ["date", "time"]) {
      if (DemoNav.params.has(key)) query.set(key, DemoNav.params.get(key));
    }
    location.replace("../index.html?" + query);
    return;
  }
  if (!offline) document.documentElement.classList.add("server-prototype");
  if (!offline) {
    const css = document.createElement("link");
    css.rel = "stylesheet";
    css.href = "../shared/workday.css";
    document.head.append(css);
    const workday = document.createElement("script");
    workday.src = "../shared/workday.js";
    workday.async = false;
    document.head.append(workday);
  }
  const excel = document.createElement("script");
  excel.src = "../shared/excel.js";
  excel.onload = () => {
    const script = document.createElement("script");
    script.async = false;
    script.src = offline ? "app.js" : "../shared/api-ui.js";
    script.onerror = showLoadError;
    document.head.append(script);
  };
  excel.onerror = showLoadError;
  document.head.append(excel);
})();
