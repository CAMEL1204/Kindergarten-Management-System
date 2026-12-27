// Vẽ một câu hỏi: đang làm, đã chấm, và phần đối chiếu ý chính.
import { put } from "./api.js";
import { day, h, notify, rich } from "./dom.js";

export const MAX_TEXT = 2000;

/** Khi đang thi thử, tên chủ đề là một gợi ý nên không hiện. */
export function heading(a, { showTopic = true } = {}) {
  return h("p", { class: "ten-cau" },
    h("strong", {}, a.code), a.level_name && h("span", {}, a.level_name),
    showTopic && a.topic && h("a", { href: `#/ly-thuyet/${a.topic}` }, a.topic_title));
}

/** Câu còn sửa được: chọn A–D và viết giải thích. */
export function openQuestion(a, { onChoose, onText }) {
  const left = h("span", { class: "phu" });
  const area = h("textarea", { id: "giai-thich", rows: "3", maxlength: String(MAX_TEXT), value: a.explanation, "aria-describedby": "con-lai" });
  left.id = "con-lai";
  const count = () => { left.textContent = area.value.length > MAX_TEXT - 300 ? `Còn ${MAX_TEXT - area.value.length} ký tự` : ""; };
  area.addEventListener("input", () => { count(); onText(area.value); });
  count();
  return h("div", {},
    rich(a.prompt, "de-bai"),
    h("fieldset", { class: "phuong-an" }, h("legend", { class: "an" }, "Chọn một đáp án"),
      a.options.map((o) => h("label", {},
        h("input", { type: "radio", name: "dap-an", value: o.letter, checked: a.choice === o.letter, onchange: () => onChoose(o.letter) }),
        h("span", { class: "o-chu", "aria-hidden": "true" }, o.letter),
        h("span", { class: "chu-pa" }, h("span", { class: "an" }, `${o.letter}. `), h("span", { html: o.html }))))),
    h("label", { class: "truong viet", for: "giai-thich" }, "Vì sao bạn chọn đáp án này?", area), left);
}

/** Câu đã chấm: đáp án, lý do từng phương án, phần đối chiếu, nguồn, các lần trước. */
export function gradedQuestion(a, sessionId, onUpdate) {
  if (a.removed) return h("p", { class: "trong-cau" }, "Câu này đã bị bỏ khỏi ngân hàng câu hỏi. Kết quả cũ vẫn được giữ.");
  const verdict = a.correct ? "✓ Đúng" : a.choice ? "✗ Sai" : "✗ Bỏ trống";
  return h("div", {},
    a.changed && h("p", { class: "luu-y" }, "Câu đã được sửa sau lần làm này."),
    rich(a.prompt, "de-bai"),
    h("p", { class: `ket-luan ${a.correct ? "dung" : "sai"}`, tabindex: "-1" }, verdict),
    options(a.options.map((o) => ({ ...o, correct: o.letter === a.right_letter, chosen: o.letter === a.choice }))),
    compare(a, sessionId, onUpdate),
    sourceLine(a.source),
    a.previous.length > 0 && h("p", { class: "lan-truoc" }, "Các lần trước: ",
      a.previous.map((p) => h("a", { class: p.correct ? "dung" : "sai", href: `#/phien/${p.session}` },
        `${day(p.at)} ${p.correct ? "✓" : "✗"}`, h("span", { class: "an" }, p.correct ? " đúng" : " sai")))));
}

export function options(list) {
  return h("ul", { class: "phuong-an da-cham" }, list.map((o) =>
    h("li", { class: o.correct ? "dung" : o.chosen ? "sai" : "" },
      h("span", { class: `o-chu ${o.chosen ? "to" : ""}`, "aria-hidden": "true" }, o.letter || ""),
      h("div", { class: "chu-pa" },
        h("div", {}, o.letter && h("span", { class: "an" }, `${o.letter}. `), h("span", { html: o.html }),
          o.correct && h("span", { class: "nhan dung" }, "✓ Đáp án đúng"),
          o.chosen && h("span", { class: `nhan ${o.correct ? "dung" : "sai"}` }, o.correct ? "Bạn chọn" : "✗ Bạn chọn")),
        o.reason && rich(o.reason, "ly-do")))));
}

function compare(a, sessionId, onUpdate) {
  const said = h("div", {}, h("h3", {}, "Bạn viết"),
    a.explanation.trim() ? h("p", { class: "ban-viet" }, a.explanation) : h("p", { class: "phu" }, "Bạn chưa viết giải thích cho câu này."));
  const state = h("p", { class: "phu", role: "status" });
  const tell = (covered) => {
    state.textContent = covered === null ? "Đánh dấu là tùy chọn. Nếu còn thiếu ý, câu này sẽ nằm trong danh sách cần ôn."
      : `Đã nêu ${covered.length}/${a.key_points.length} ý.${covered.length < a.key_points.length ? " Câu này sẽ nằm trong danh sách cần ôn." : ""}`;
  };
  // Các lần bấm được gửi lần lượt, để dấu cuối cùng luôn là dấu được lưu.
  let waiting = null;
  let sending = false;
  const send = async () => {
    const covered = waiting;
    waiting = null;
    try {
      const next = await put(`/sessions/${sessionId}/answers/${a.order}/points`, { covered }, true);
      a.covered = next.covered;
      if (onUpdate) onUpdate(next);
    } catch (error) {
      notify(`Chưa lưu được phần đối chiếu. ${error.message}`);
    }
  };
  // Trang sắp đóng thì gửi ngay dấu đang chờ, không đợi lượt trước trả lời.
  const leave = () => { if (document.visibilityState === "hidden" && waiting) send(); };
  const save = async (covered) => {
    tell(covered);
    none.setAttribute("aria-pressed", String(covered.length === 0));
    waiting = covered;
    if (sending) return;
    sending = true;
    document.addEventListener("visibilitychange", leave);
    while (waiting) await send();
    document.removeEventListener("visibilitychange", leave);
    sending = false;
  };
  const boxes = a.key_points.map((_, i) => h("input", {
    type: "checkbox", checked: Boolean(a.covered && a.covered.includes(i)),
    onchange: () => save(boxes.flatMap((b, k) => (b.checked ? [k] : []))),
  }));
  const none = h("button", {
    type: "button", class: "lien-ket", "aria-pressed": String(Boolean(a.covered && !a.covered.length)),
    onclick: () => { boxes.forEach((b) => { b.checked = false; }); save([]); },
  }, "Chưa nêu được ý nào");
  tell(a.covered);
  return h("section", { class: "doi-chieu" }, said,
    h("fieldset", {}, h("legend", {}, "Bạn đã nêu được ý nào?"),
      a.key_points.map((p, i) => h("label", { class: "chon" }, boxes[i], h("span", { html: p }))), none, state));
}

export function sourceLine(source) {
  if (!source) return null;
  if (source.kind === "file") {
    return h("p", { class: "nguon" }, "Nguồn: ", h("code", {}, source.text), ", tìm đoạn ", h("code", {}, source.find));
  }
  return h("p", { class: "nguon" }, source.kind === "lecture" ? `Nguồn: ${source.text}` : "Nguồn: kiến thức ngoài bài giảng");
}
