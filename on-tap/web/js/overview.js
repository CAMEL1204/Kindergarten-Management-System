// Màn Tổng quan: việc nên làm tiếp và phiếu của toàn bộ 296 câu.
import { LEVELS, branchName, get, post } from "./api.js";
import { ask, h, notify } from "./dom.js";
import { goTo, once, startSession } from "./start.js";

const ROUND = 20;

export async function overview(_query, { refresh }) {
  const [data, all] = await Promise.all([get("/overview"), get("/questions")]);
  const byTopic = Map.groupBy ? Map.groupBy(all.questions, (q) => q.topic) : group(all.questions);
  const sheets = data.branches.map((b) => sheet(b, byTopic));
  return {
    title: "Tổng quan",
    node: h("div", { class: "tong-quan" },
      lead(data, all.questions.length, refresh),
      legend(),
      h("div", { class: "hai-to" },
        h("div", {}, sheets[0]),
        h("div", {}, sheets.slice(1)))),
  };
}

function group(questions) {
  const map = new Map();
  questions.forEach((q) => map.set(q.topic, [...(map.get(q.topic) || []), q]));
  return map;
}

function lead(data, total, refresh) {
  const { suggestion, due, often_wrong: often, open_session: running } = data;
  const review = h("button", {
    type: "button", class: `nut ${running ? "" : "chinh"}`, onclick: once(() => startSession({ status: "can_on", count: Math.min(due, ROUND) })),
  }, `Ôn ${Math.min(due, ROUND)} câu cần ôn`);
  const dueText = `${due} câu cần ôn${often ? `, trong đó ${often} câu hay sai` : ""}`;

  if (running) {
    const exam = running.mode === "thi_thu";
    const stop = async () => {
      const yes = await ask(exam ? "Nộp bài thi thử này?" : "Kết thúc phiên luyện tập này?",
        exam ? `Còn ${running.total - running.answered} câu chưa chọn, sẽ tính là bỏ trống.` : "Câu chưa kiểm tra sẽ không tính vào lịch sử.",
        [["co", exam ? "Nộp bài" : "Kết thúc", "chinh"], ["khong", "Quay lại"]]);
      if (yes !== "co") return;
      try {
        await post(`/sessions/${running.id}/finish`);
        goTo(running.id);
      } catch (error) {
        notify(error.message);
        refresh();
      }
    };
    return h("section", { class: "mo-dau" },
      h("h1", {}, `Bạn đang làm dở ${running.mode_name.toLowerCase()}, ${running.answered}/${running.total} câu`),
      exam && h("p", {}, "Đồng hồ vẫn chạy khi bạn rời trang."),
      due > 0 && h("p", {}, `Ngoài ra còn ${dueText}.`),
      h("div", { class: "hang-nut" },
        h("a", { class: "nut chinh", href: `#/phien/${running.id}` }, "Làm tiếp"),
        h("button", { type: "button", class: "nut", onclick: stop }, exam ? "Nộp bài" : "Kết thúc phiên này")));
  }
  if (due) {
    return h("section", { class: "mo-dau" },
      h("h1", {}, dueText.charAt(0).toUpperCase() + dueText.slice(1)),
      h("p", {}, "Câu sai nhiều lần được đưa lên trước."),
      h("div", { class: "hang-nut" }, review, h("a", { class: "nut", href: "#/bai-tap" }, "Chọn bài khác")));
  }
  const topic = suggestion.topic && data.branches.flatMap((b) => b.topics).find((t) => t.code === suggestion.topic);
  const [title, text, action] = {
    read: () => [`Học tiếp: ${topic.title}`, `Đọc bài lý thuyết, rồi làm ${topic.total} câu của chủ đề.`,
      h("a", { class: "nut chinh", href: `#/ly-thuyet/${topic.code}` }, "Đọc bài")],
    practice: () => [`Làm bài tập: ${topic.title}`, `Còn ${topic.counts.chua_lam} câu bạn chưa làm trong chủ đề này.`,
      h("button", { type: "button", class: "nut chinh", onclick: once(() => startSession({ topics: [topic.code], count: topic.total })) }, `Làm ${topic.total} câu`)],
    exam: () => [`Bạn đã nắm cả ${total} câu`, "Làm một đề thi thử để giữ nhịp.",
      h("a", { class: "nut chinh", href: "#/bai-tap?che-do=thi_thu" }, "Tạo đề thi thử")],
  }[suggestion.action]();
  return h("section", { class: "mo-dau" }, h("h1", {}, title), h("p", {}, text),
    h("div", { class: "hang-nut" }, action, h("a", { class: "nut", href: "#/bai-tap" }, "Chọn bài khác")));
}

const MARK = { sai: "✗", chua_lam: "", dang_on: "", da_nam: "" };

function legend() {
  const item = (cls, text, mark = "") => h("li", {}, h("span", { class: `o ${cls}`, "aria-hidden": "true" }, mark), text);
  return h("ul", { class: "chu-thich", "aria-label": "Cách đọc phiếu" },
    item("da_nam", "Đã nắm"), item("dang_on", "Đang ôn"), item("sai", "Sai", "✗"), item("chua_lam", "Chưa làm"),
    h("li", {}, h("span", { class: "vach da-doc", "aria-hidden": "true" }), "Đã đọc bài"));
}

function sheet(branch, byTopic) {
  const levels = Object.keys(LEVELS);
  return h("section", { class: "to-phieu" },
    h("table", {},
      h("caption", {}, h("h2", {}, branchName(branch)), h("span", {}, branch.mastery)),
      h("thead", {}, h("tr", {},
        h("th", { scope: "col" }, "Chủ đề"),
        levels.map((l) => h("th", { scope: "col", class: "cot-muc" }, LEVELS[l])),
        h("th", { scope: "col", class: "cot-thao" }, "Mức"))),
      h("tbody", {}, branch.topics.map((t) => row(t, byTopic.get(t.code) || []))),
      h("tfoot", {}, h("tr", {},
        h("th", { scope: "row" }, "Số câu đã nắm"),
        branch.levels.map((l) => h("td", { class: "cot-muc" }, `${l.mastered}/${l.total}`)),
        h("td", {})))));
}

function row(topic, questions) {
  return h("tr", {},
    h("th", { scope: "row", class: topic.read_at ? "vach da-doc" : "vach" },
      h("a", { href: `#/ly-thuyet/${topic.code}` }, topic.title),
      topic.read_at && h("span", { class: "an" }, " (đã đọc)")),
    Object.keys(LEVELS).map((l) => h("td", { class: "cot-muc" }, questions.filter((q) => q.level === Number(l)).map((q) =>
      h("a", {
        class: `o ${q.status}`, href: `#/lich-su/${q.code}`,
        title: `${q.code}, ${q.status_name.toLowerCase()}`, "aria-label": `Câu ${q.code}, ${q.status_name.toLowerCase()}`,
      }, MARK[q.status])))),
    h("td", { class: "cot-thao" }, topic.mastery));
}
