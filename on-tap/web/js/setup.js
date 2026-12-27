// Màn Bài tập: chọn phạm vi rồi tạo phiên.
import { LEVELS, STATUSES, branches, filterQuery, get } from "./api.js";
import { h } from "./dom.js";
import { once, startSession } from "./start.js";

const DEFAULTS = { luyen_tap: 20, thi_thu: 30 };
const MINUTES = 45;
const MAX_COUNT = 100;
const MAX_MINUTES = 180;

export async function setup(query) {
  const tree = await branches();
  const wanted = (query.get("chu-de") || "").split(",").filter(Boolean);
  let mode = query.get("che-do") === "thi_thu" ? "thi_thu" : "luyen_tap";
  let available = null;
  let turn = 0;

  const count = h("input", { type: "number", id: "so-cau", min: "1", max: String(MAX_COUNT), step: "1", required: true, value: DEFAULTS[mode] });
  const minutes = h("input", { type: "number", id: "so-phut", min: "1", max: String(MAX_MINUTES), step: "1", required: true, value: MINUTES });
  const status = h("select", { id: "tinh-trang" }, ["tat_ca", "chua_lam", "can_on", "sai", "hay_sai"].map((s) =>
    h("option", { value: s, selected: s === query.get("tinh-trang") }, STATUSES[s])));
  const found = h("p", { class: "dem", "aria-live": "polite" });
  const problem = h("p", { class: "loi", role: "alert" });
  const go = h("button", { type: "submit", class: "nut chinh lon" });

  const groups = tree.map((b) => {
    const boxes = b.topics.map((t) => h("input", {
      type: "checkbox", name: "chu-de", value: t.code, checked: !wanted.length || wanted.includes(t.code),
    }));
    const all = h("input", { type: "checkbox" });
    const how = h("span", { class: "phu" });
    const sync = () => {
      const on = boxes.filter((x) => x.checked).length;
      all.checked = on === boxes.length;
      all.indeterminate = on > 0 && on < boxes.length;
      how.textContent = `${on}/${boxes.length} chủ đề`;
    };
    all.addEventListener("change", () => { boxes.forEach((x) => { x.checked = all.checked; }); update(); });
    return {
      boxes, sync,
      node: h("div", { class: "nhanh" },
        h("label", { class: "chon ca-nhanh" }, all, h("span", {}, b.name), how),
        h("details", { open: wanted.length > 0 && boxes.some((x) => x.checked) },
          h("summary", {}, "Chọn từng chủ đề"),
          h("div", { class: "ds-chon" }, b.topics.map((t, i) => h("label", { class: "chon" }, boxes[i], h("span", {}, t.title)))))),
    };
  });
  const levelBoxes = Object.keys(LEVELS).map((l) => h("input", { type: "checkbox", value: l, checked: true }));

  const picked = (boxes) => {
    const on = boxes.filter((x) => x.checked).map((x) => x.value);
    return on.length === boxes.length ? [] : on;
  };
  const topicBoxes = groups.flatMap((g) => g.boxes);
  const noneOf = (boxes) => !boxes.some((x) => x.checked);
  const exam = () => mode === "thi_thu";
  const form = () => ({
    topics: picked(topicBoxes),
    levels: exam() ? [] : picked(levelBoxes).map(Number),
    status: exam() ? "tat_ca" : status.value,
  });
  const whole = (input, max) => /^\d+$/.test(input.value) && Number(input.value) >= 1 && Number(input.value) <= max;

  function trouble() {
    if (noneOf(topicBoxes)) return "Chọn ít nhất một chủ đề.";
    if (!exam() && noneOf(levelBoxes)) return "Chọn ít nhất một mức độ.";
    if (available === 0) return "Không có câu nào phù hợp. Hãy chọn thêm chủ đề, mức độ hoặc đổi tình trạng.";
    if (!whole(count, MAX_COUNT)) return `Số câu phải là số nguyên từ 1 đến ${MAX_COUNT}.`;
    if (exam() && !whole(minutes, MAX_MINUTES)) return `Số phút phải là số nguyên từ 1 đến ${MAX_MINUTES}.`;
    return "";
  }

  function draw() {
    groups.forEach((g) => g.sync());
    const text = trouble();
    problem.textContent = text;
    go.disabled = Boolean(text) || available === null;
    const n = available === null ? Number(count.value) : Math.min(Number(count.value), available);
    const less = !text && available !== null && available < Number(count.value);
    found.textContent = available === null || noneOf(topicBoxes) || (!exam() && noneOf(levelBoxes)) ? ""
      : `${available} câu phù hợp.${less ? ` Phiên sẽ có ${available} câu.` : ""}`;
    go.textContent = text ? (exam() ? "Bắt đầu thi thử" : "Bắt đầu luyện tập")
      : exam() ? `Bắt đầu thi thử ${n} câu trong ${minutes.value} phút` : `Bắt đầu luyện ${n} câu`;
    count.setAttribute("aria-invalid", String(!whole(count, MAX_COUNT)));
    minutes.setAttribute("aria-invalid", String(exam() && !whole(minutes, MAX_MINUTES)));
    node.classList.toggle("la-thi", exam());
  }

  async function update() {
    const mine = ++turn;
    available = null;
    draw();
    if (noneOf(topicBoxes) || (!exam() && noneOf(levelBoxes))) return;
    try {
      const { count: n } = await get(`/pool?${filterQuery(form())}`);
      if (mine !== turn) return;
      available = n;
      draw();
    } catch (error) {
      if (mine === turn) problem.textContent = error.message;
    }
  }

  const modeRadio = (value, name, text) => h("label", { class: "chon-che-do" },
    h("input", {
      type: "radio", name: "che-do", value, checked: mode === value,
      onchange: () => {
        // Chỉ đổi số câu khi người học chưa tự sửa.
        if (Number(count.value) === DEFAULTS[mode]) count.value = DEFAULTS[value];
        mode = value;
        update();
      },
    }),
    h("span", {}, h("strong", {}, name), h("span", { class: "phu" }, text)));

  const node = h("form", {
    class: "chon-bai-tap", novalidate: true,
    onsubmit: (event) => { event.preventDefault(); },
  },
  h("h1", {}, "Bài tập"),
  h("fieldset", { class: "che-do" }, h("legend", { class: "an" }, "Chế độ"),
    modeRadio("luyen_tap", "Luyện tập", "Xem đáp án sau từng câu, không giới hạn giờ"),
    modeRadio("thi_thu", "Thi thử", "Có đồng hồ, xem đáp án sau khi nộp")),
  h("fieldset", {}, h("legend", {}, "Chủ đề"), groups.map((g) => g.node)),
  h("fieldset", { class: "chi-luyen" }, h("legend", {}, "Mức độ"),
    h("div", { class: "hang-chon" }, levelBoxes.map((box, i) => h("label", { class: "chon" }, box, h("span", {}, LEVELS[i + 1]))))),
  h("div", { class: "hang-truong" },
    h("label", { class: "truong chi-luyen", for: "tinh-trang" }, "Tình trạng câu", status),
    h("label", { class: "truong", for: "so-cau" }, "Số câu", count),
    h("label", { class: "truong chi-thi", for: "so-phut" }, "Số phút", minutes)),
  h("div", { class: "bat-dau" }, found, problem, go));

  go.addEventListener("click", once(async () => {
    if (trouble()) return;
    await startSession({ mode, ...form(), count: Number(count.value), minutes: exam() ? Number(minutes.value) : null });
  }));
  [...topicBoxes, ...levelBoxes, status].forEach((x) => x.addEventListener("change", update));
  [count, minutes].forEach((x) => x.addEventListener("input", draw));
  update();
  return { title: "Bài tập", node };
}
