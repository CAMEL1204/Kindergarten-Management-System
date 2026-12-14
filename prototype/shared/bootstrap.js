
"use strict";

(() => {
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
  const excel = document.createElement("script");
  excel.src = "../shared/excel.js";
  excel.onload = () => {
    const script = document.createElement("script");
    script.src = offline ? "app.js" : "../shared/api-ui.js";
    document.head.append(script);
  };
  document.head.append(excel);
})();
