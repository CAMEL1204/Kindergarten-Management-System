// Lý thuyết: danh sách bài và trang đọc bài.
import { LEVELS, branchName, get, put } from "./api.js";
import { day, h, notify, rich } from "./dom.js";
import { once, startSession } from "./start.js";

export async function lessons() {
  const { branches } = await get("/overview");
  const topics = branches.flatMap((b) => b.topics);
  const read = topics.filter((t) => t.read_at).length;
  return {
    title: "Lý thuyết",
    node: h("div", {},
      h("h1", {}, "Lý thuyết"),
      h("p", { class: "dan" }, `${topics.length} bài, bạn đã đọc ${read}. Mỗi bài đi kèm 8 câu hỏi.`),
      h("div", { class: "ba-nhanh" }, branches.map((b) => h("section", {},
        h("h2", {}, branchName(b)),
        h("ul", { class: "ds-bai" }, b.topics.map((t) => h("li", { class: t.read_at ? "vach da-doc" : "vach" },
          h("a", { href: `#/ly-thuyet/${t.code}` }, t.title),
          h("span", { class: "phu" }, t.read_at ? `Đã đọc ${day(t.read_at)}` : "Chưa đọc")))))))),
  };
}

export async function lesson(code, _query, { refresh }) {
  const [t, { branches }] = await Promise.all([get(`/topics/${code}`), get("/overview")]);
  const names = new Map(branches.flatMap((b) => b.topics).map((x) => [x.code, x.title]));
  const due = t.counts.sai + t.counts.dang_on;
  const body = rich(t.html, "bai-doc");

  const mark = h("button", {
    type: "button", class: "nut", onclick: once(async () => {
      try {
        await put(`/topics/${code}/read`, { read: !t.read_at });
        notify(t.read_at ? "Đã bỏ dấu đã đọc." : "Đã đánh dấu đã đọc.");
        refresh();
      } catch (error) {
        notify(error.message);
      }
    }),
  }, t.read_at ? "Bỏ dấu đã đọc" : "Đánh dấu đã đọc");

  return {
    title: t.title,
    node: h("div", { class: "doc-bai" },
      h("aside", { class: "cay" }, tree(branches, code)),
      h("article", {},
        h("h1", {}, t.title),
        body,
        h("div", { class: "hang-nut cuoi-bai" },
          h("button", { type: "button", class: "nut chinh", onclick: once(() => startSession({ topics: [code], count: t.total })) },
            `Làm ${t.total} câu của chủ đề này`),
          due > 0 && h("button", { type: "button", class: "nut", onclick: once(() => startSession({ topics: [code], status: "can_on", count: due })) },
            `Làm lại ${due} câu cần ôn`),
          mark),
        h("nav", { class: "bai-ke", "aria-label": "Bài trước và bài sau" },
          t.previous && h("a", { href: `#/ly-thuyet/${t.previous}` }, h("span", { class: "phu" }, "Bài trước"), names.get(t.previous)),
          t.next && h("a", { class: "sau", href: `#/ly-thuyet/${t.next}` }, h("span", { class: "phu" }, "Bài sau"), names.get(t.next)))),
      h("aside", { class: "ben-bai" },
        h("nav", { "aria-label": "Các mục trong bài" },
          h("h2", {}, "Trong bài"),
          h("ul", {}, t.toc.map((item) => h("li", {}, h("button", {
            type: "button", class: "lien-ket", onclick: () => jump(body, item.id),
          }, item.title))))),
        h("h2", {}, "Câu hỏi của bài"),
        h("ul", { class: "cau-cua-bai" }, t.questions.map((q) => h("li", {},
          h("a", { href: `#/lich-su/${q.code}` }, `${q.code} ${LEVELS[q.level]}`),
          h("span", { class: `nhan ${q.status}` }, q.often_wrong ? `${q.status_name}, hay sai` : q.status_name)))))),
  };
}

function jump(body, id) {
  const heading = body.querySelector(`#${id}`);
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  heading.tabIndex = -1;
  heading.scrollIntoView({ behavior: calm ? "auto" : "smooth" });
  heading.focus({ preventScroll: true });
}

function tree(branches, current) {
  return [
    h("label", { class: "chon-bai" }, "Chọn bài",
      h("select", { onchange: (e) => { location.hash = `#/ly-thuyet/${e.target.value}`; } }, branches.map((b) =>
        h("optgroup", { label: branchName(b) }, b.topics.map((t) =>
          h("option", { value: t.code, selected: t.code === current }, t.title)))))),
    h("nav", { "aria-label": "Cây chủ đề" }, branches.map((b) =>
      h("details", { open: b.topics.some((t) => t.code === current) },
        h("summary", {}, branchName(b)),
        h("ul", { class: "ds-bai" }, b.topics.map((t) => h("li", { class: t.read_at ? "vach da-doc" : "vach" },
          h("a", { href: `#/ly-thuyet/${t.code}`, "aria-current": t.code === current ? "page" : null }, t.title),
          t.read_at && h("span", { class: "an" }, " (đã đọc)"))))))),
  ];
}
