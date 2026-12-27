// Phiếu trả lời: mỗi câu một dòng bốn ô A B C D, ô đã chọn được tô chì.
import { h } from "./dom.js";

const LETTERS = ["A", "B", "C", "D"];

function describe(a, current) {
  const parts = [`Câu ${a.order}`];
  if (a.graded) parts.push(a.correct ? "đúng" : a.choice ? "sai" : "bỏ trống");
  else parts.push(a.choice ? `đã chọn ${a.choice}` : "chưa chọn");
  if (a.flagged) parts.push("có đánh dấu");
  if (a.order === current) parts.push("đang xem");
  return parts.join(", ");
}

export function sheetRow(a, current, onOpen) {
  const mark = a.graded ? (a.correct ? "✓" : "✗") : "";
  return h("button", {
    type: "button", class: "dong-phieu", "aria-label": describe(a, current), "aria-current": a.order === current ? "true" : null,
    "data-cau": a.order, onclick: () => onOpen(a.order),
  },
  h("span", { class: `so ${a.flagged ? "co-dau" : ""}` }, a.order),
  LETTERS.map((l) => h("span", { class: `o ${a.choice === l ? "to" : ""} ${a.graded && a.right_letter === l ? "la-dung" : ""}` }, a.choice === l ? "" : l)),
  h("span", { class: `dau ${a.correct ? "dung" : "sai"}` }, mark));
}

/** Phiếu tự vẽ lại từng dòng khi câu đổi, để không mất chỗ đang cuộn. */
export function answerSheet(answers, current, onOpen) {
  const list = h("div", { class: `phieu ${answers.length > 20 ? "hai-cot" : ""}` }, answers.map((a) => sheetRow(a, current, onOpen)));
  return {
    node: list,
    update(a, now) {
      const old = list.querySelector(`[data-cau="${a.order}"]`);
      const focused = old === document.activeElement;
      const next = sheetRow(a, now, onOpen);
      old.replaceWith(next);
      if (focused) next.focus();
    },
  };
}
