// Kết quả của một phiên đã xong.
import { get } from "./api.js";
import { decimal, h, rich, when } from "./dom.js";
import { gradedQuestion, heading } from "./question.js";
import { answerSheet } from "./sheet.js";
import { once, retrySession } from "./start.js";

export async function results(data, query) {
  const exam = data.mode === "thi_thu";
  const { answers } = data;
  const wrong = answers.filter((a) => a.graded && !a.correct).length;
  const skipped = data.total - data.graded;
  const before = data.source_id ? await get(`/sessions/${data.source_id}`).catch(() => null) : null;

  const items = new Map();
  const list = h("div", { class: "ds-cau" }, answers.map((a) => {
    const item = card(a, data.id);
    items.set(a.order, item);
    return item;
  }));
  const open = (order) => {
    const item = items.get(order);
    if (item.hidden) filter("tat_ca");
    item.open = true;
    item.scrollIntoView({ block: "start" });
    item.querySelector("summary").focus({ preventScroll: true });
  };

  const kinds = [["tat_ca", "Tất cả", () => true], ["sai", "Câu sai", (a) => a.graded && !a.correct], ["dau", "Có đánh dấu", (a) => a.flagged]]
    .map(([key, name, keep]) => ({ key, name, keep, count: answers.filter(keep).length }));
  const buttons = kinds.map((k) => h("button", { type: "button", class: "loc", onclick: () => filter(k.key), disabled: k.count === 0 }, `${k.name} (${k.count})`));
  function filter(key) {
    kinds.forEach((k, i) => {
      buttons[i].setAttribute("aria-pressed", String(k.key === key));
      if (k.key === key) answers.forEach((a) => { items.get(a.order).hidden = !k.keep(a); });
    });
  }
  filter("tat_ca");

  const facts = [
    exam && `Đúng ${data.correct} trong ${data.total} câu${data.blank ? `, bỏ trống ${data.blank} câu` : ""}.`,
    !exam && skipped > 0 && `${skipped} câu chưa kiểm tra nên không tính.`,
    before && before.graded > 0 && `Lần trước cùng các câu này: đúng ${sameQuestions(before, answers)}.`,
    data.points.total > 0 && `Phần tự giải thích: nêu được ${data.points.covered}/${data.points.total} ý.`,
  ].filter(Boolean);

  return {
    title: `Kết quả ${data.mode_name.toLowerCase()}`,
    node: h("div", { class: "phien ket-qua" },
      h("section", { class: "mo-dau" },
        h("h1", {}, exam ? `${decimal(data.score)} điểm` : data.graded ? `Đúng ${data.correct}/${data.graded} câu` : "Chưa kiểm tra câu nào"),
        h("p", {}, facts.join(" ")),
        h("p", { class: "phu" }, `${data.mode_name}, bắt đầu ${when(data.started_at)}, xong ${when(data.finished_at)}.`),
        h("div", { class: "hang-nut" },
          wrong > 0 && h("button", { type: "button", class: "nut chinh", onclick: once(() => retrySession(data.id, true)) }, `Làm lại ${wrong} câu sai`),
          h("button", { type: "button", class: "nut", onclick: once(() => retrySession(data.id, false)) }, "Làm lại cả bài"),
          h("a", { class: "nut", href: "#/" }, "Về Tổng quan"))),
      h("section", { class: "xem-lai" },
        h("div", { class: "hang-loc", role: "group", "aria-label": "Lọc câu" }, buttons), list),
      h("aside", { class: "ben-phieu co-dinh" }, h("h2", {}, "Phiếu trả lời"), answerSheet(answers, null, open).node)),
    ready() {
      const order = Number(query.get("cau"));
      if (items.has(order)) open(order);
    },
  };
}

/** Kết quả lần trước, chỉ tính các câu có trong phiên này. */
function sameQuestions(before, answers) {
  const codes = new Set(answers.map((a) => a.code));
  const same = before.answers.filter((a) => a.graded && codes.has(a.code));
  return `${same.filter((a) => a.correct).length}/${same.length} câu`;
}

function card(a, sessionId) {
  const verdict = !a.graded ? "Chưa kiểm tra" : a.correct ? "✓ Đúng" : a.choice ? "✗ Sai" : "✗ Bỏ trống";
  const kind = !a.graded ? "" : a.correct ? "dung" : "sai";
  const box = h("details", { class: "the-cau" },
    h("summary", {}, h("span", { class: "so" }, `Câu ${a.order}`), h("span", { class: "trich" }, a.removed ? a.code : firstWords(a.prompt)),
      a.flagged && h("span", { class: "nhan" }, "Đã đánh dấu"), h("span", { class: `nhan ${kind}` }, verdict)));
  // Chỉ vẽ phần chi tiết khi mở, vì một phiên có thể có 100 câu.
  box.addEventListener("toggle", () => {
    if (!box.open || box.children.length > 1) return;
    box.append(h("div", { class: "cau" }, heading(a), a.graded ? gradedQuestion(a, sessionId)
      : a.removed ? h("p", {}, "Câu này đã bị bỏ khỏi ngân hàng câu hỏi.")
        : h("div", {}, rich(a.prompt, "de-bai"), h("p", { class: "phu" }, "Bạn chưa kiểm tra câu này nên đáp án chưa mở."))));
  });
  return box;
}

function firstWords(html) {
  const holder = h("div", { html });
  holder.querySelectorAll("pre, table").forEach((x) => x.remove());
  return holder.textContent.trim().replace(/\s+/g, " ");
}
