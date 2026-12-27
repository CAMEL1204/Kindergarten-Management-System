// Tạo phần tử, định dạng chữ, hộp thoại. Không biết gì về dữ liệu ôn tập.

/** h("button", {class: "nut", onclick: f}, "Chữ"). Chữ luôn được chèn dạng văn bản; HTML chỉ vào qua `html`. */
export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(props || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (name === "html") node.innerHTML = value;
    else if (name.startsWith("on")) node.addEventListener(name.slice(2), value);
    else if (["value", "checked", "disabled", "open", "selected"].includes(name)) node[name] = value;
    else node.setAttribute(name, value === true ? "" : value);
  }
  node.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

/** Nội dung máy chủ đã đổi sang HTML: tô màu mã, cho bảng và mã cuộn ngang riêng. */
export function rich(html, className = "") {
  const node = h("div", { class: `bai ${className}`.trim(), html });
  node.querySelectorAll("pre").forEach((pre) => {
    pre.tabIndex = 0;
    const code = pre.querySelector("code");
    if (code) paint(code);
  });
  node.querySelectorAll("table").forEach((table) => {
    const box = h("div", { class: "cuon", tabindex: "0", role: "region", "aria-label": "Bảng" });
    table.replaceWith(box);
    box.append(table);
  });
  return node;
}

const KEYWORDS = {
  csharp: "abstract as base bool break case catch char class const continue decimal default delegate do double else enum event explicit false finally float for foreach get if implicit in int interface internal is long namespace new null object operator out override params private protected public readonly ref return sealed set static string struct switch this throw true try typeof using value virtual void while yield",
  python: "and as assert break class continue def del elif else except False finally for from if import in is lambda None not or pass raise return self True try while with yield",
  sql: "SELECT FROM WHERE CREATE TABLE UNIQUE INDEX ON PRIMARY KEY FOREIGN REFERENCES CHECK NOT NULL AND OR INSERT INTO VALUES UPDATE SET DELETE JOIN GROUP BY ORDER TRIGGER VIEW INTEGER TEXT DEFAULT BEFORE AFTER BEGIN END WHEN IN",
};

function paint(code) {
  const lang = (code.className.match(/language-(\w+)/) || [])[1];
  if (!KEYWORDS[lang]) return;
  const words = new Set(KEYWORDS[lang].split(" "));
  const comment = { csharp: "\\/\\/.*|\\/\\*[\\s\\S]*?\\*\\/", python: "#.*", sql: "--.*" }[lang];
  const parts = new RegExp(`(${comment})|("""[\\s\\S]*?"""|"(?:\\\\.|[^"\\\\\\n])*"|'(?:\\\\.|[^'\\\\\\n])*')|([A-Za-z_]\\w*)`, "g");
  const text = code.textContent;
  const out = [];
  let last = 0;
  for (const m of text.matchAll(parts)) {
    const kind = m[1] ? "ma-ghi-chu" : m[2] ? "ma-chuoi" : words.has(m[3]) ? "ma-tu-khoa" : null;
    if (!kind) continue;
    out.push(text.slice(last, m.index), h("span", { class: kind }, m[0]));
    last = m.index + m[0].length;
  }
  code.replaceChildren(...out, text.slice(last));
}

const TIME = new Intl.DateTimeFormat("vi-VN", { hour: "2-digit", minute: "2-digit", hour12: false });
const pad = (n) => String(n).padStart(2, "0");

/** Giây Unix thành "18/12 lúc 20:15", kèm năm nếu khác năm nay. */
export function when(seconds) {
  const d = new Date(seconds * 1000);
  const year = d.getFullYear() === new Date().getFullYear() ? "" : `/${d.getFullYear()}`;
  return `${pad(d.getDate())}/${pad(d.getMonth() + 1)}${year} lúc ${TIME.format(d)}`;
}

export function day(seconds) {
  const d = new Date(seconds * 1000);
  return `${pad(d.getDate())}/${pad(d.getMonth() + 1)}`;
}

export function clock(seconds) {
  const s = Math.max(0, seconds);
  const hours = Math.floor(s / 3600);
  return `${hours ? `${hours}:` : ""}${pad(Math.floor((s % 3600) / 60))}:${pad(s % 60)}`;
}

export const decimal = (n) => String(n).replace(".", ",");

let hide;
export function notify(text) {
  const box = document.getElementById("thong-bao");
  clearTimeout(hide);
  box.textContent = text;
  box.classList.add("hien");
  hide = setTimeout(() => { box.classList.remove("hien"); box.textContent = ""; }, 6000);
}

/** Hộp hỏi. `choices` là [giá trị, chữ trên nút, kiểu nút]. Bấm Esc trả về null. */
export function ask(title, text, choices) {
  return new Promise((resolve) => {
    const from = document.activeElement;
    const box = h("dialog", { class: "hop-hoi", "aria-labelledby": "hoi-ten", "aria-describedby": "hoi-chu" },
      h("h2", { id: "hoi-ten" }, title),
      h("p", { id: "hoi-chu" }, text),
      h("div", { class: "hang-nut" }, choices.map(([value, label, kind]) =>
        h("button", { type: "button", class: `nut ${kind || ""}`.trim(), onclick: () => box.close(value) }, label))));
    box.addEventListener("close", () => {
      box.remove();
      if (from && from.isConnected) from.focus();
      resolve(box.returnValue || null);
    });
    document.body.append(box);
    box.showModal();
  });
}
