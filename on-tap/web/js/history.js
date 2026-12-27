// Lịch sử: theo lần làm, theo câu, và trang riêng của một câu.
import { LEVELS, STATUSES, branches, filterQuery, get } from "./api.js";
import { decimal, h, rich, when } from "./dom.js";
import { options, sourceLine } from "./question.js";
import { once, startSession } from "./start.js";

const tabs = (now) => h("nav", { class: "the-chuyen", "aria-label": "Cách xem lịch sử" },
  h("a", { href: "#/lich-su", "aria-current": now === "lan" ? "page" : null }, "Theo lần làm"),
  h("a", { href: "#/lich-su?xem=cau", "aria-current": now === "cau" ? "page" : null }, "Theo câu"));

export function history(query) {
  return query.get("xem") === "cau" ? byQuestion(query) : bySession();
}

async function bySession() {
  const [{ sessions }, tree] = await Promise.all([get("/sessions"), branches()]);
  return {
    title: "Lịch sử",
    node: h("div", {}, h("h1", {}, "Lịch sử"), tabs("lan"),
      sessions.length === 0
        ? h("div", { class: "trong" }, h("p", {}, "Bạn chưa làm bài nào. Kết quả từng lần làm sẽ nằm ở đây."),
          h("a", { class: "nut chinh", href: "#/bai-tap" }, "Làm bài đầu tiên"))
        : h("div", { class: "cuon" }, h("table", { class: "bang" },
          h("thead", {}, h("tr", {}, ["Bắt đầu", "Chế độ", "Phạm vi", "Kết quả", "Điểm", ""].map((t) =>
            h("th", { scope: "col" }, t || h("span", { class: "an" }, "Mở"))))),
          h("tbody", {}, sessions.map((s) => sessionRow(s, tree)))))),
  };
}

function sessionRow(s, tree) {
  const open = s.state === "dang_lam";
  const result = open ? `Đang làm, ${s.answered}/${s.total} câu`
    : s.graded ? `Đúng ${s.correct}/${s.graded}${s.total > s.graded ? `, bỏ qua ${s.total - s.graded} câu` : ""}` : "Chưa kiểm tra câu nào";
  return h("tr", {},
    h("th", { scope: "row" }, when(s.started_at)),
    h("td", {}, s.mode_name),
    h("td", {}, scopeText(s, tree)),
    h("td", {}, result),
    h("td", { class: "so-lieu" }, s.score === null ? "" : decimal(s.score)),
    h("td", {}, h("a", { href: `#/phien/${s.id}` }, open ? "Làm tiếp" : "Xem lại")));
}

/** "Chung, mức Nhận biết, câu cần ôn" */
export function scopeText(s, tree) {
  const { topics, levels, status } = s.scope;
  if (s.source_id) return status === "sai" ? "Làm lại câu sai của lần trước" : "Làm lại cả bài lần trước";
  const left = new Set(topics);
  const names = [];
  for (const b of tree) {
    if (left.size && b.topics.every((t) => left.has(t.code))) {
      names.push(b.name);
      b.topics.forEach((t) => left.delete(t.code));
    }
  }
  const titles = tree.flatMap((b) => b.topics).filter((t) => left.has(t.code)).map((t) => t.title);
  names.push(...(titles.length > 2 ? [`${titles.length} chủ đề`] : titles));
  const parts = [names.join(", ") || "Mọi chủ đề"];
  if (levels.length) parts.push(`mức ${levels.map((l) => LEVELS[l].toLowerCase()).join(", ")}`);
  if (status !== "tat_ca") parts.push(`câu ${STATUSES[status].toLowerCase()}`);
  return parts.join("; ");
}

async function byQuestion(query) {
  const tree = await branches();
  // Giá trị lạ trên địa chỉ được coi như không lọc.
  const known = (name, list, other) => (list.includes(query.get(name)) ? query.get(name) : other);
  const value = {
    nhanh: known("nhanh", tree.map((b) => b.code), ""), "chu-de": query.get("chu-de") || "",
    muc: known("muc", Object.keys(LEVELS), ""), "tinh-trang": known("tinh-trang", Object.keys(STATUSES), "tat_ca"),
  };
  const branch = tree.find((b) => b.code === value.nhanh);
  const inBranch = branch ? branch.topics : tree.flatMap((b) => b.topics);
  const topic = inBranch.some((t) => t.code === value["chu-de"]) ? value["chu-de"] : "";
  const filter = {
    topics: topic ? [topic] : branch ? branch.topics.map((t) => t.code) : [],
    levels: value.muc ? [value.muc] : [], status: value["tinh-trang"],
  };
  const titles = new Map(tree.flatMap((b) => b.topics).map((t) => [t.code, t.title]));
  const { questions } = await get(`/questions?${filterQuery(filter)}`);

  const change = (event) => {
    const next = new URLSearchParams({ xem: "cau" });
    const all = { ...value, "chu-de": topic, [event.target.name]: event.target.value };
    if (event.target.name === "nhanh") all["chu-de"] = "";
    Object.entries(all).forEach(([k, v]) => { if (v && v !== "tat_ca") next.set(k, v); });
    sessionStorage.setItem("loc-vua-doi", event.target.id);
    location.hash = `#/lich-su?${next}`;
  };
  const select = (name, label, pairs, now) => h("label", { class: "truong", for: `loc-${name}` }, label,
    h("select", { id: `loc-${name}`, name, onchange: change }, pairs.map(([v, t]) => h("option", { value: v, selected: v === now }, t))));

  return {
    title: "Lịch sử theo câu",
    node: h("div", {}, h("h1", {}, "Lịch sử"), tabs("cau"),
      h("div", { class: "hang-truong bo-loc" },
        select("nhanh", "Nhánh", [["", "Tất cả"], ...tree.map((b) => [b.code, b.name])], value.nhanh),
        select("chu-de", "Chủ đề", [["", "Tất cả"], ...inBranch.map((t) => [t.code, t.title])], topic),
        select("muc", "Mức độ", [["", "Tất cả"], ...Object.entries(LEVELS)], value.muc),
        select("tinh-trang", "Tình trạng", Object.entries(STATUSES), value["tinh-trang"])),
      h("p", { class: "dem", role: "status" }, `${questions.length} câu`),
      questions.length === 0
        ? h("div", { class: "trong" }, h("p", {}, "Không có câu nào khớp bộ lọc."), h("a", { class: "nut", href: "#/lich-su?xem=cau" }, "Bỏ bộ lọc"))
        : h("div", { class: "cuon" }, h("table", { class: "bang" },
          h("thead", {}, h("tr", {}, ["Câu", "Đề bài", "Mức độ", "5 lần gần nhất", "Đúng", "Sai", "Tình trạng"].map((t) => h("th", { scope: "col" }, t)))),
          h("tbody", {}, questions.map((q) => questionRow(q, titles.get(q.topic))))))),
    ready() {
      const id = sessionStorage.getItem("loc-vua-doi");
      sessionStorage.removeItem("loc-vua-doi");
      const box = id && document.getElementById(id);
      if (box) box.focus();
    },
  };
}

function questionRow(q, topicTitle) {
  return h("tr", {},
    h("th", { scope: "row" }, h("a", { href: `#/lich-su/${q.code}` }, q.code)),
    h("td", { class: "cot-de" }, q.prompt, h("span", { class: "phu" }, topicTitle)),
    h("td", {}, q.level_name),
    h("td", { class: "cot-lan" }, q.recent.length ? q.recent.map((ok) => h("span", { class: ok ? "dung" : "sai" }, ok ? "✓" : "✗", h("span", { class: "an" }, ok ? "đúng " : "sai "))) : ""),
    h("td", { class: "so-lieu" }, q.right), h("td", { class: "so-lieu" }, q.wrong),
    h("td", {}, h("span", { class: `nhan ${q.status}` }, q.status_name), q.often_wrong && h("span", { class: "nhan sai" }, "Hay sai")));
}

export async function questionHistory(code) {
  const q = await get(`/questions/${code}`);
  const tried = q.attempts.length;
  return {
    title: `Câu ${code}`,
    node: h("div", { class: "mot-cau" },
      h("h1", {}, `Câu ${code}`),
      h("p", {}, h("span", { class: `nhan ${q.status}` }, q.status_name), q.often_wrong && h("span", { class: "nhan sai" }, "Hay sai"),
        tried ? ` Đã làm ${tried} lần: đúng ${q.right}, sai ${q.wrong}.` : " Bạn chưa làm câu này."),
      h("div", { class: "cau" }, h("p", { class: "ten-cau" }, h("span", {}, q.level_name), h("a", { href: `#/ly-thuyet/${q.topic}` }, q.topic_title)), rich(q.prompt, "de-bai"),
        q.revealed ? options(q.options.map((o) => ({ ...o, letter: "" })))
          : h("p", { class: "luu-y" }, q.in_open_session ? "Câu này nằm trong phiên bạn đang làm. Đáp án mở lại khi phiên kết thúc." : "Đáp án mở sau khi bạn làm câu này."),
        q.revealed && h("section", { class: "doi-chieu" }, h("h3", {}, "Ý chính"), h("ul", {}, q.key_points.map((p) => h("li", { html: p })))),
        q.revealed && sourceLine(q.source)),
      h("div", { class: "hang-nut" },
        h("button", { type: "button", class: "nut chinh", onclick: once(() => startSession({ topics: [q.topic], count: 8 })) }, "Làm 8 câu của chủ đề này"),
        h("a", { class: "nut", href: `#/ly-thuyet/${q.topic}` }, "Đọc bài lý thuyết")),
      tried > 0 && h("section", {}, h("h2", {}, "Các lần đã làm"),
        h("ol", { class: "cac-lan" }, q.attempts.map((a) => h("li", {},
          h("a", { href: `#/phien/${a.session}` }, when(a.at)), h("span", {}, a.mode),
          h("span", { class: a.correct ? "dung" : "sai" }, a.correct ? "✓ Đúng" : a.blank ? "✗ Bỏ trống" : "✗ Sai"),
          a.choice && h("span", {}, "Bạn chọn: ", h("span", { html: a.choice })),
          a.complete === false && h("span", { class: "phu" }, "Giải thích còn thiếu ý"),
          a.changed && h("span", { class: "phu" }, "Câu đã được sửa sau lần làm này")))))),
  };
}
