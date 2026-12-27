"""Đổi Markdown rút gọn sang HTML. Mọi chữ đều được thoát ký tự trước khi ghép thẻ.

Hỗ trợ: tiêu đề `##` và `###`, đoạn, danh sách một cấp, bảng, khối mã, trích dẫn `>`,
**đậm**, *nghiêng*, `mã`, liên kết `#/…` hoặc `https://…`, hình trong `images/`.
"""
import re
from html import escape

INLINE = re.compile(
    r"(?P<code>`+)(?P<code_text>.+?)(?P=code)"
    r"|!\[(?P<alt>[^\]]*)\]\((?P<image>images/[\w.-]+)\)"
    r"|\[(?P<label>[^\]]+)\]\((?P<href>(?:#/|https://)[^\s)]*)\)"
    r"|\*\*(?P<bold>.+?)\*\*"
    r"|(?<![\w*])\*(?P<italic>[^\s*](?:[^*]*[^\s*])?)\*(?![\w*])"
)
BULLET = re.compile(r"[-*] +(.*)")
NUMBER = re.compile(r"\d+\. +(.*)")
HEADING = re.compile(r"(#{2,3}) +(.*)")
RULE_CELL = re.compile(r":?-+:?")


def inline(text):
    out, last = [], 0
    for m in INLINE.finditer(text):
        out.append(escape(text[last:m.start()], quote=False))
        last = m.end()
        if m["code"]:
            out.append(f"<code>{escape(m['code_text'].strip() if len(m['code']) > 1 else m['code_text'], quote=False)}</code>")
        elif m["image"]:
            out.append(f'<img src="/content/{m["image"]}" alt="{escape(m["alt"])}">')
        elif m["href"]:
            out.append(f'<a href="{escape(m["href"])}">{inline(m["label"])}</a>')
        elif m["bold"]:
            out.append(f"<strong>{inline(m['bold'])}</strong>")
        else:
            out.append(f"<em>{inline(m['italic'])}</em>")
    out.append(escape(text[last:], quote=False))
    return "".join(out)


def cells(line):
    parts = re.split(r"(?<!\\)\|", line.strip().removeprefix("|").removesuffix("|"))
    return [p.strip().replace("\\|", "|") for p in parts]


def starts_block(line):
    return bool(not line.strip() or line.startswith(("```", "|", ">"))
                or HEADING.fullmatch(line) or BULLET.fullmatch(line) or NUMBER.fullmatch(line))


def render(text):
    """Trả về `(html, mục lục)`, mục lục là danh sách `{"id", "title"}` của các tiêu đề `##`."""
    lines = text.replace("\r\n", "\n").strip("\n").split("\n")
    out, toc, i = [], [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):
            lang = re.sub(r"[^\w-]", "", line[3:])
            end = next((k for k in range(i + 1, len(lines)) if lines[k].rstrip() == "```"), len(lines))
            body = escape("\n".join(lines[i + 1:end]), quote=False)
            out.append(f'<pre><code class="language-{lang or "text"}">{body}</code></pre>')
            i = end + 1
        elif m := HEADING.fullmatch(line):
            tag = f"h{len(m[1])}"
            if tag == "h2":
                anchor = f"muc-{len(toc) + 1}"
                toc.append({"id": anchor, "title": plain(m[2])})
                out.append(f'<h2 id="{anchor}">{inline(m[2])}</h2>')
            else:
                out.append(f"<h3>{inline(m[2])}</h3>")
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            out.append(_table(rows))
        elif line.startswith(">"):
            quoted = []
            while i < len(lines) and lines[i].startswith(">"):
                quoted.append(lines[i][1:].removeprefix(" "))
                i += 1
            out.append(f"<blockquote>{render(chr(10).join(quoted))[0]}</blockquote>")
        elif (kind := BULLET if BULLET.fullmatch(line) else NUMBER).fullmatch(line):
            items = []
            while i < len(lines) and lines[i].strip():
                if m := kind.fullmatch(lines[i]):
                    items.append(m[1])
                elif lines[i].startswith("  "):
                    items[-1] += " " + lines[i].strip()
                else:
                    break
                i += 1
            tag = "ul" if kind is BULLET else "ol"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(t)}</li>" for t in items) + f"</{tag}>")
        else:
            paragraph = [line.strip()]
            i += 1
            while i < len(lines) and not starts_block(lines[i]):
                paragraph.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(paragraph))}</p>")
    return "\n".join(out), toc


def _table(rows):
    head = body = ""
    if len(rows) > 1 and all(RULE_CELL.fullmatch(c) for c in rows[1]):
        head = "<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr></thead>"
        rows = rows[2:]
    for row in rows:
        body += "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>"
    return f"<table>{head}<tbody>{body}</tbody></table>"


def plain(text):
    """Bỏ dấu Markdown trong một dòng, dùng cho danh sách câu và mục lục."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"`+|\*\*", "", text).strip()


def excerpt(text, limit=140):
    """Dòng chữ đầu tiên của đề bài, bỏ khối mã."""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = " ".join(plain(line) for line in text.split("\n") if line.strip())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"
