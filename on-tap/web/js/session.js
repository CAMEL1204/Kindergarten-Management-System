// Một phiên: đang làm thì hiện từng câu và phiếu trả lời, đã xong thì hiện kết quả.
import { get, post } from "./api.js";
import { ask, clock, h, notify } from "./dom.js";
import { gradedQuestion, heading, openQuestion } from "./question.js";
import { results } from "./results.js";
import { Saver } from "./saver.js";
import { answerSheet } from "./sheet.js";
import { once } from "./start.js";

const TYPING_MS = 600;
const WARN_SECONDS = 300;
const LETTERS = ["A", "B", "C", "D"];

export async function session(id, query, { refresh }) {
  const data = await get(`/sessions/${id}`);
  return data.state === "da_xong" ? results(data, query) : running(data, query, refresh);
}

function running(data, query, refresh) {
  const exam = data.mode === "thi_thu";
  const { answers } = data;
  const byOrder = new Map(answers.map((a) => [a.order, a]));
  // Đồng hồ máy người học có thể lệch, nên đếm theo giờ máy chủ.
  const ahead = data.now - Date.now() / 1000;
  const undone = (a) => (exam ? !a.choice : !a.graded);
  let current = byOrder.has(Number(query.get("cau"))) ? Number(query.get("cau")) : (answers.find(undone) || answers[0]).order;
  let busy = false;
  let closed = false;

  const position = h("strong", {});
  const saveState = h("span", { class: "phu trang-thai-luu", role: "status" });
  const timer = h("span", { class: "dong-ho", role: "timer" });
  const alarm = h("span", { class: "an", role: "status" });
  const summary = h("summary", {});
  const question = h("div", { class: "cau" });
  const sheet = answerSheet(answers, current, show);
  const panel = h("details", { class: "ben-phieu" }, summary, h("h2", {}, "Phiếu trả lời"), sheet.node);

  const saver = new Saver(data.id, (state) => {
    saveState.textContent = { "dang-luu": "Đang lưu…", "da-luu": "Đã lưu", hong: "Chưa lưu được, đang thử lại" }[state];
    saveState.classList.toggle("sai", state === "hong");
  }, (error) => {
    if (closed) return;
    notify(error.message);
    refresh();
  });

  const finishButton = h("button", { type: "button", class: "nut", onclick: once(finish) }, exam ? "Nộp bài" : "Kết thúc");
  const node = h("div", { class: "phien" },
    h("div", { class: "dau-phien" }, h("h1", {}, data.mode_name), position, exam && timer, alarm, saveState, finishButton),
    question, panel);

  function redraw(a) {
    sheet.update(a, current);
    const done = answers.filter((x) => !undone(x)).length;
    summary.textContent = `Phiếu trả lời, ${done}/${answers.length} câu`;
  }

  function show(order, focus = true) {
    const before = byOrder.get(current);
    current = order;
    if (before.order !== order) redraw(before);
    draw();
    remember();
    if (wide.matches === false) panel.open = false;
    if (focus) {
      question.querySelector(".ten-cau").focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
  }

  /** Giữ câu đang xem trên địa chỉ để tải lại trang không mất chỗ. Cách này không gọi lại điều hướng. */
  function remember() {
    window.history.replaceState(null, "", `#/phien/${data.id}?cau=${current}`);
  }

  function draw() {
    const a = byOrder.get(current);
    position.textContent = `Câu ${current}/${answers.length}`;
    const title = heading(a, { showTopic: !exam });
    title.tabIndex = -1;
    const flag = h("button", { type: "button", class: "nut nho", id: "danh-dau", "aria-pressed": String(a.flagged), onclick: toggleFlag },
      a.flagged ? "Bỏ đánh dấu" : "Đánh dấu");
    const body = a.graded ? gradedQuestion(a, data.id, (next) => byOrder.set(next.order, Object.assign(a, next)))
      : a.removed ? h("p", { class: "trong-cau" }, "Câu này đã bị bỏ khỏi ngân hàng câu hỏi. Hãy sang câu khác.")
        : openQuestion(a, {
          onChoose: (letter) => choose(letter),
          onText: (text) => { a.explanation = text; a.written = true; saver.later(a.order, { explanation: text }, TYPING_MS); },
        });
    question.replaceChildren(h("div", { class: "dau-cau" }, title, flag), body, actions(a));
    redraw(a);
  }

  function actions(a) {
    const at = answers.indexOf(a);
    const previous = answers[at - 1];
    const next = answers[at + 1];
    const left = answers.filter(undone);
    const buttons = [];
    if (previous) buttons.push(h("button", { type: "button", class: "nut", onclick: () => show(previous.order) }, "Câu trước"));
    if (!exam && !a.graded && !a.removed) {
      if (next) buttons.push(h("button", { type: "button", class: "nut", onclick: () => show(next.order) }, "Để sau"));
      buttons.push(h("button", { type: "button", class: "nut chinh", id: "kiem-tra", disabled: !a.choice, onclick: check }, "Kiểm tra"));
    } else if (next) {
      buttons.push(h("button", { type: "button", class: "nut chinh", id: "cau-sau", onclick: () => show(next.order) }, "Câu tiếp theo"));
    } else if (left.length && !(left.length === 1 && left[0] === a)) {
      buttons.push(h("button", { type: "button", class: "nut chinh", id: "cau-sau", onclick: () => show(left[0].order) },
        exam ? "Về câu chưa chọn" : "Về câu chưa kiểm tra"));
    } else {
      buttons.push(h("button", { type: "button", class: "nut chinh", id: "cau-sau", onclick: once(finish) }, exam ? "Nộp bài" : "Xem kết quả"));
    }
    return h("div", { class: "hang-nut lam-bai" }, buttons,
      h("p", { class: "phim phu" }, a.graded ? "Phím Enter: câu tiếp theo. F: đánh dấu."
        : `Phím A đến D: chọn. Enter: ${exam ? "câu tiếp theo" : "kiểm tra"}. F: đánh dấu.`));
  }

  function choose(letter) {
    const a = byOrder.get(current);
    if (a.graded || a.removed || a.choice === letter) return;
    a.choice = letter;
    const radio = question.querySelector(`input[value="${letter}"]`);
    if (radio) radio.checked = true;
    const button = question.querySelector("#kiem-tra");
    if (button) button.disabled = false;
    saver.later(a.order, { choice: letter });
    redraw(a);
    if (exam) question.querySelector(".lam-bai").replaceWith(actions(a));
  }

  function toggleFlag() {
    const a = byOrder.get(current);
    a.flagged = !a.flagged;
    const flag = question.querySelector("#danh-dau");
    flag.setAttribute("aria-pressed", String(a.flagged));
    flag.textContent = a.flagged ? "Bỏ đánh dấu" : "Đánh dấu";
    saver.later(a.order, { flagged: a.flagged });
    redraw(a);
  }

  /** Kiểm tra sẽ gửi đáp án và giải thích, nên phần chờ của câu chỉ còn cần dấu "xem lại". */
  function keepFlagOnly(a) {
    const waiting = saver.take(a.order);
    if ("flagged" in waiting) saver.later(a.order, { flagged: waiting.flagged });
  }

  async function check() {
    const a = byOrder.get(current);
    if (busy || a.graded || !a.choice) return;
    busy = true;
    const button = question.querySelector("#kiem-tra");
    button.disabled = true;
    keepFlagOnly(a);
    await saver.flush();
    // Chỉ gửi phần giải thích khi đã gõ ở thẻ này, để không xóa phần viết ở một thẻ khác.
    const answer = { choice: a.choice, ...(a.written && { explanation: a.explanation }) };
    try {
      Object.assign(a, await post(`/sessions/${data.id}/answers/${a.order}/check`, answer));
      if (closed) return;
      saveState.textContent = "";
      keepFlagOnly(a);
      if (current === a.order) {
        draw();
        const verdict = question.querySelector(".ket-luan");
        verdict.focus({ preventScroll: true });
        verdict.scrollIntoView({ block: "nearest" });
      } else {
        redraw(a);
      }
    } catch (error) {
      if (closed) return;
      notify(error.message);
      if (error.status === 409) return refresh();
      saver.later(a.order, answer, TYPING_MS);
      button.disabled = false;
    } finally {
      busy = false;
    }
  }

  async function finish() {
    const blank = answers.filter((a) => !a.choice).length;
    const flagged = answers.filter((a) => a.flagged).length;
    const open = answers.filter((a) => !a.graded).length;
    const text = exam
      ? [blank ? `Còn ${blank} câu bỏ trống, sẽ tính là chưa đúng.` : "Bạn đã chọn đáp án cho mọi câu.",
        flagged ? `Có ${flagged} câu bạn đã đánh dấu để xem lại.` : ""].filter(Boolean).join(" ")
      : `Còn ${open} câu chưa kiểm tra, sẽ không tính vào lịch sử.`;
    if (exam || open) {
      const yes = await ask(exam ? "Nộp bài?" : "Kết thúc phiên?", text,
        [["co", exam ? "Nộp bài" : "Kết thúc", "chinh"], ["khong", "Làm tiếp"]]);
      if (yes !== "co" || closed) return;
    }
    await saver.flush();
    if (saver.unsaved) return notify("Còn đáp án chưa lưu được. Hãy kiểm tra máy chủ rồi thử lại.");
    try {
      await post(`/sessions/${data.id}/finish`);
      window.history.replaceState(null, "", `#/phien/${data.id}`);
      refresh();
    } catch (error) {
      notify(error.message);
    }
  }

  function keys(event) {
    if (document.querySelector("dialog[open]") || event.altKey || event.metaKey) return;
    const { target } = event;
    const typing = target.matches("textarea, select, input:not([type=radio]):not([type=checkbox])");
    if (event.key === "Enter") {
      if (event.isComposing || event.repeat) return;
      // Trong ô viết, Enter xuống dòng; Ctrl+Enter mới là kiểm tra hoặc sang câu.
      if (typing ? !event.ctrlKey : target.closest("button, a, summary")) return;
      const main = question.querySelector("#kiem-tra, #cau-sau");
      if (main && !main.disabled) {
        event.preventDefault();
        main.click();
      }
      return;
    }
    if (typing || event.ctrlKey || event.shiftKey || event.repeat) return;
    // Dùng mã phím vật lý để bộ gõ tiếng Việt không làm đổi chữ.
    const digit = event.code.match(/^(?:Digit|Numpad)([1-4])$/);
    const letter = event.code.match(/^Key([A-D])$/);
    if (digit || letter) {
      event.preventDefault();
      choose(digit ? LETTERS[digit[1] - 1] : letter[1]);
    } else if (event.code === "KeyF") {
      event.preventDefault();
      toggleFlag();
    }
  }

  let ticking = null;
  let warned = false;
  function tick() {
    const left = Math.ceil(data.deadline - (Date.now() / 1000 + ahead));
    timer.textContent = `Còn ${clock(left)}`;
    timer.classList.toggle("sap-het", left <= WARN_SECONDS);
    if (left <= WARN_SECONDS && left > 0 && !warned) {
      warned = true;
      alarm.textContent = `Còn ${Math.ceil(left / 60)} phút.`;
    }
    if (left <= 2 && saver.unsaved) saver.flush();
    if (left <= 0) {
      clearInterval(ticking);
      notify("Hết giờ. Bài đã được nộp với các đáp án đã lưu.");
      document.querySelectorAll("dialog[open]").forEach((box) => box.close());
      saver.stop();
      setTimeout(() => { if (!closed) refresh(); }, 600);
    }
  }

  const wide = matchMedia("(min-width: 62rem)");
  const fit = () => { panel.open = wide.matches; };
  const warn = (event) => { if (saver.failed) event.preventDefault(); };
  const leave = () => { if (document.visibilityState === "hidden") saver.flush(true); };
  fit();
  draw();
  return {
    title: data.mode_name,
    node,
    ready() {
      remember();
      document.addEventListener("keydown", keys);
      document.addEventListener("visibilitychange", leave);
      window.addEventListener("beforeunload", warn);
      wide.addEventListener("change", fit);
      if (exam) {
        ticking = setInterval(tick, 500);
        tick();
      }
    },
    cleanup() {
      closed = true;
      clearInterval(ticking);
      document.removeEventListener("keydown", keys);
      document.removeEventListener("visibilitychange", leave);
      window.removeEventListener("beforeunload", warn);
      wide.removeEventListener("change", fit);
      saver.flush(true);
      saver.stop();
    },
  };
}
