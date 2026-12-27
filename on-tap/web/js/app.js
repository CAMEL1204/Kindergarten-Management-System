// Điều hướng theo phần sau dấu # của địa chỉ. Mỗi màn hình là một hàm trả về {title, node, cleanup}.
import { h } from "./dom.js";
import { overview } from "./overview.js";
import { lessons, lesson } from "./study.js";
import { setup } from "./setup.js";
import { session } from "./session.js";
import { history, questionHistory } from "./history.js";

const ROUTES = [
  [/^\/$/, "tong-quan", overview],
  [/^\/ly-thuyet$/, "ly-thuyet", lessons],
  [/^\/ly-thuyet\/([A-Z]\d\d)$/, "ly-thuyet", lesson],
  [/^\/bai-tap$/, "bai-tap", setup],
  [/^\/phien\/(\d+)$/, "bai-tap", session],
  [/^\/lich-su$/, "lich-su", history],
  [/^\/lich-su\/([A-Z]\d\d-\d\d)$/, "lich-su", questionHistory],
];

const main = document.getElementById("noi-dung");
let turn = 0;
let cleanup = null;

function failure(error) {
  const missing = error.status === 404;
  return {
    title: missing ? "Không tìm thấy" : "Chưa tải được",
    node: h("section", { class: "trong" },
      h("h1", {}, missing ? "Không tìm thấy trang này" : "Chưa tải được trang"),
      h("p", {}, error.message),
      h("div", { class: "hang-nut" },
        !missing && h("button", { type: "button", class: "nut chinh", onclick: () => render() }, "Tải lại"),
        h("a", { class: "nut", href: "#/" }, "Về Tổng quan"))),
  };
}

export async function render({ keepScroll = false } = {}) {
  const mine = ++turn;
  const [path, search] = (location.hash.slice(1) || "/").split("?");
  const route = ROUTES.find(([pattern]) => pattern.test(path));
  main.setAttribute("aria-busy", "true");
  if (cleanup) { cleanup(); cleanup = null; }
  let view;
  try {
    if (!route) throw Object.assign(new Error("Địa chỉ này không có trong trang ôn tập."), { status: 404 });
    const params = path.match(route[0]).slice(1);
    view = await route[2](...params, new URLSearchParams(search || ""), { refresh: () => render({ keepScroll: true }) });
  } catch (error) {
    if (error.status === undefined) console.error(error);
    view = failure(error);
  }
  if (mine !== turn) {
    // Người học đã sang màn khác trong lúc chờ.
    if (view.cleanup) view.cleanup();
    return;
  }
  cleanup = view.cleanup || null;
  const top = window.scrollY;
  main.replaceChildren(view.node);
  main.removeAttribute("aria-busy");
  document.title = `${view.title} | Ôn tập OOP`;
  document.querySelectorAll("[data-phan]").forEach((a) => {
    if (route && a.dataset.phan === route[1]) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  window.scrollTo(0, keepScroll ? top : 0);
  // Lần mở đầu thì để trình duyệt tự đặt con trỏ, nhờ vậy phím Tab gặp ngay liên kết "Tới nội dung chính".
  if (!keepScroll && mine > 1) main.focus({ preventScroll: true });
  if (view.ready) view.ready();
}

document.getElementById("nhay-noi-dung").addEventListener("click", (event) => {
  event.preventDefault();
  main.focus();
});
window.addEventListener("hashchange", () => render());
render();
