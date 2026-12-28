"""Vẽ biểu đồ lớp bằng TikZ từ docs/design/uml-lop-he-thong.mmd: một trang tổng và năm trang chi tiết.

Vị trí ô lớp đặt trong FIGURES, đường nối tự tìm lối đi vuông góc. build.py gọi draw(), chỉ vẽ lại
khi nguồn hoặc tệp này đổi.

    python -X utf8 docs/report/uml.py --force
"""
import hashlib
import heapq
import math
import re
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "docs/design/uml-lop-he-thong.mmd"
G = 0.15        # bước lưới, cm
STUB = 3        # số ô lưới mà đường nối đi thẳng khi rời hoặc vào ô lớp (trang tổng dùng 2)
FILL = {"#eeeeee": "nenxam", "#fff4cc": "chung", "#dcecff": "tvmot", "#e0f5e4": "tvhai"}

# Mã hình: (rộng, cao, [(tâm cột, bề rộng ô, [lớp từ trên xuống])], các lớp chỉ ghi tên).
# Trang tổng chỉ ghi tên lớp; mỗi lớp được vẽ đủ ở đúng một trang chi tiết.
FIGURES = {
    "tong": (25.5, 14.4, [
        (1.60, 3.2, ["RevenueMetric", "_SqlMetric", "ClassSizeMetric", "BillingRepository", "CreditRefund",
                     "AdjustmentVoucher", "ChargeAdjustment"]),
        (6.06, 3.2, ["CatalogRepository", "ReportMetric", "ReportRepository", "MealReconciliation", "Ledger",
                     "PaymentRepository", "VoucherFactory", "ReportApproval", "BillApproval"]),
        (10.52, 3.2, ["EnrollmentDirectory", "ReportFreshness", "ReportService", "CatalogQuery", "BillingService",
                     "PaymentService", "VoucherApproval", "ApprovalWorkflow", "Actor"]),
        (14.98, 3.2, ["PlacementRepository", "EnrollmentQuery", "SourceDataChanged", "DomainEvent", "EventBus",
                     "AppScope", "AdjustmentApproval", "PlacementApproval", "ClassCapacity"]),
        (19.44, 3.2, ["TripRecord", "HandoffService", "AttendanceRecorder", "AttendanceQuery", "AttendanceService",
                     "DailyAttendance", "PlacementService", "Application", "Database"]),
        (23.90, 3.2, ["ChildRepository", "CustodyQuery", "HandoffRepository", "TripQuery", "AttendanceEvaluator",
                     "AttendanceRepository", "ActionCatalog", "ActionSpec"]),
    ], None),
    "loi": (25.5, 14.7, [
        (2.6, 5.0, ["Application", "ActionCatalog", "ActionSpec"]),
        (9.7, 3.6, ["Database", "PlacementService", "AttendanceService", "HandoffService", "AppScope", "BillingService",
                    "PaymentService", "ReportService"]),
        (16.2, 4.6, ["SourceDataChanged", "DomainEvent", "EventBus", "ApprovalWorkflow"]),
        (23.1, 4.6, ["PlacementApproval", "AdjustmentApproval", "BillApproval", "VoucherApproval", "ReportApproval", "Actor"]),
    ], ["PlacementService", "AttendanceService", "HandoffService", "BillingService", "PaymentService", "ReportService",
        "PlacementApproval", "AdjustmentApproval", "BillApproval", "VoucherApproval", "ReportApproval"]),
    "tvmot": (25.5, 14.7, [
        (2.6, 5.0, ["ClassCapacity", "PlacementApproval", "PlacementService", "ApprovalWorkflow", "AdjustmentApproval"]),
        (9.4, 5.0, ["DailyAttendance", "AttendanceService", "AttendanceEvaluator", "SourceDataChanged", "EventBus"]),
        (16.2, 5.0, ["AttendanceRecorder", "AttendanceQuery", "TripQuery", "AttendanceRepository", "PlacementRepository"]),
        (22.9, 5.0, ["CatalogQuery", "CatalogRepository", "EnrollmentDirectory", "EnrollmentQuery"]),
    ], ["ApprovalWorkflow", "SourceDataChanged", "EventBus", "AttendanceRecorder", "TripQuery", "CatalogQuery"]),
    "dontra": (25.5, 11.6, [
        (3.0, 5.6, ["TripRecord", "HandoffRepository"]),
        (11.0, 5.4, ["EnrollmentQuery", "HandoffService", "TripQuery"]),
        (20.0, 5.8, ["CustodyQuery", "ChildRepository", "AttendanceRecorder", "AttendanceService"]),
    ], ["EnrollmentQuery", "AttendanceService"]),
    "hocphi": (25.5, 14.7, [
        (2.65, 5.1, ["MealReconciliation", "BillingRepository", "BillApproval", "ApprovalWorkflow"]),
        (9.4, 5.0, ["CatalogQuery", "AttendanceQuery", "BillingService", "EnrollmentQuery", "VoucherApproval"]),
        (16.2, 5.0, ["Ledger", "PaymentRepository", "EventBus", "PaymentService"]),
        (22.9, 5.0, ["ChargeAdjustment", "CreditRefund", "AdjustmentVoucher", "VoucherFactory"]),
    ], ["AttendanceQuery", "EnrollmentQuery", "EventBus", "ApprovalWorkflow"]),
    "baocao": (25.5, 11.6, [
        (2.7, 5.2, ["ReportRepository", "ApprovalWorkflow", "ReportApproval"]),
        (9.6, 5.2, ["EnrollmentQuery", "CatalogQuery", "ReportService", "ReportFreshness"]),
        (16.9, 4.7, ["ReportMetric", "SourceDataChanged"]),
        (23.1, 4.7, ["RevenueMetric", "_SqlMetric", "ClassSizeMetric"]),
    ], ["EnrollmentQuery", "CatalogQuery", "SourceDataChanged", "ApprovalWorkflow"]),
}

# Bề rộng ký tự của Latin Modern Sans, phần nghìn cỡ chữ. Chỉ để ngắt dòng, không cần có phông trên máy.
WIDE = {**dict.fromkeys("mwMW", 860), **dict.fromkeys("ABCDEFGHJKLNOPQRSTUVXYZ_", 700), **dict.fromkeys("iIjl.,:;'", 280),
        **dict.fromkeys("frt()[]- ", 385), **dict.fromkeys("+<>=", 826)}
TEX = {"_": r"\_", "&": r"\&", "%": r"\%", "#": r"\#", "$": r"\$"}
MEMBER, LEAD = 7.0, 0.295   # cỡ chữ thành viên (pt), khoảng cách dòng (cm)


def width(text, size=MEMBER):
    """Bề rộng tính bằng cm."""
    plain = unicodedata.normalize("NFD", text.replace("đ", "d"))
    return sum(WIDE.get(c, 535) for c in plain if not unicodedata.combining(c)) / 1000 * size * 0.03515


def tex(text):
    return "".join(TEX.get(c, c) for c in text)


def parse(text):
    classes, links = {}, []
    for name, body in re.findall(r"^ *class (\w+)(?: \{(.*?)\n *\})?", text, re.S | re.M):
        lines = [line.strip() for line in (body or "").split("\n") if line.strip()]
        stereo = next((line[2:-2] for line in lines if line.startswith("<<")), "")
        members = [line for line in lines if not line.startswith("<<")]
        classes[name] = {"stereo": stereo, "fields": [m for m in members if "(" not in m],
                         "methods": [m for m in members if "(" in m]}
    for name, fill in re.findall(r"^ *style (\w+) fill:(#\w+)", text, re.M):
        classes[name]["fill"] = FILL[fill]
    kinds = {"--|>": "gen", "..|>": "real", "*--": "comp", "o--": "agg", "-->": "assoc", "..>": "dep"}
    for a, op, many, b, label in re.findall(
            r'^ *(\w+) (--\|>|\.\.\|>|\*--|o--|-->|\.\.>) (?:"([^"]+)" )?(\w+)(?: : (.+))?$', text, re.M):
        links.append((a, b, kinds[op], label.strip(), many))
    return classes, links


def wrap(member, room):
    """Ngắt danh sách tham số dài, dòng sau thụt vào."""
    lines, current = [], ""
    for part in re.split(r"(?<=[ (])", member):
        if current.strip() and width(current + part.rstrip()) > room:
            lines.append(current.rstrip())
            current = "   " + part
        else:
            current += part
    return lines + [current.rstrip()]


def layout(key, classes):
    total_w, total_h, columns, stubs = FIGURES[key]
    boxes = {}
    for center, wide, names in columns:
        heights = []
        for name in names:
            info = classes[name]
            if stubs is None:
                high, rows = 0.75, None
            elif name in stubs:
                high, rows = 0.9, None
            else:
                rows = [[], []]
                for i, group in enumerate(("fields", "methods")):
                    for member in info[group]:
                        mark = member[-1] if member[-1] in "*$" else ""
                        rows[i] += [(line, mark) for line in wrap(member.rstrip("*$"), wide - 0.24)]
                high = 0.42 + (0.27 if info["stereo"] else 0) + sum(len(r) * LEAD + 0.16 for r in rows if r) + 0.03
            heights.append((name, high, rows))
        free = total_h - sum(h for _, h, _ in heights)
        gap = free / len(heights)
        y = total_h - gap / 2
        for name, high, rows in heights:
            x0, x1 = round((center - wide / 2) / G), round((center + wide / 2) / G)
            top = round(y / G)
            low = top - math.ceil(high / G - 0.01)
            boxes[name] = (x0, low, x1, top, rows, name in (stubs or ()))
            y -= high + gap
    return boxes


def route(boxes, links, size, stub=STUB, merge=False):
    """Tìm đường vuông góc cho từng liên kết: tránh ô lớp, không đi chồng, ít cắt và ít gấp khúc."""
    cols, rows = size
    blocked = set()
    for x0, y0, x1, y1, *_ in boxes.values():
        for x in range(x0 - stub + 1, x1 + stub):
            blocked.update((x, y) for y in range(y0 - stub + 1, y1 + stub))
    flat, tall, used = {}, {}, {}      # ô lưới -> các đường đi ngang, đi dọc qua đó; cổng -> đường đang dùng
    paths = {}

    def ports(name):
        x0, y0, x1, y1, *_ = boxes[name]
        for y in range(y0 + 1, y1):
            yield (x1, y), (1, 0), abs(2 * y - y0 - y1) / (y1 - y0)
            yield (x0, y), (-1, 0), abs(2 * y - y0 - y1) / (y1 - y0)
        for x in range(x0 + 2, x1 - 1):
            yield (x, y1), (0, 1), abs(2 * x - x0 - x1) / (x1 - x0)
            yield (x, y0), (0, -1), abs(2 * x - x0 - x1) / (x1 - x0)

    def share(i, others):
        """Các mũi tên kế thừa về cùng lớp cha nhập chung một đường; trang tổng nhập mọi đường cùng loại, cùng gốc."""
        a, b, kind = links[i][:3]
        if kind in ("comp", "agg"):
            return merge and all(links[j][0] == a and links[j][2] == kind for j in others)
        return (merge or kind in ("gen", "real")) and all(links[j][1] == b and links[j][2] == kind for j in others)

    def find(i):
        a, b = links[i][:2]
        goal, heap, best, back = {}, [], {}, {}
        for port, (dx, dy), off in ports(b):
            taken = [j for q in (port, (port[0] + dy, port[1] + dx), (port[0] - dy, port[1] - dx))
                     for j in used.get(q, ()) if j != i]
            if taken and not share(i, taken):
                continue
            goal[(port[0] + dx * stub, port[1] + dy * stub, -dx, -dy)] = (port, 1.5 * off)
        x0, y0, x1, y1, *_ = boxes[b]

        def rest(x, y):
            return max(x0 - x, 0, x - x1) + max(y0 - y, 0, y - y1)

        for port, (dx, dy), off in ports(a):
            near = [port, (port[0] + dy, port[1] + dx), (port[0] - dy, port[1] - dx)]
            taken = [j for q in near for j in used.get(q, ()) if j != i]
            if taken and not share(i, taken):
                continue
            state = (port[0] + dx * stub, port[1] + dy * stub, dx, dy)
            best[state] = 1.5 * off
            back[state] = port
            heapq.heappush(heap, (best[state] + rest(*state[:2]), best[state], state))
        while heap:
            _, cost, state = heapq.heappop(heap)
            if cost > best[state]:
                continue
            if state in goal:
                path = [goal[state][0]]
                while len(state) == 4:
                    path.append(state[:2])
                    state = back[state]
                return cost, path[::-1] and [state] + path[::-1]
            x, y, dx, dy = state
            for nx, ny in ((dx, dy), (dy, dx), (-dy, -dx)):
                p = (x + nx, y + ny)
                if not (0 <= p[0] <= cols and 0 <= p[1] <= rows) or p in blocked:
                    continue
                along, across = (flat, tall) if nx else (tall, flat)
                same = [j for j in along.get(p, ()) if j != i]
                step = 1.0
                if same:
                    if not share(i, same):
                        continue
                    step = 0.4
                other = [j for j in across.get(p, ()) if j != i]
                if other and not share(i, other):
                    step += 7
                if (nx, ny) != (dx, dy):
                    here = [j for j in (*flat.get((x, y), ()), *tall.get((x, y), ())) if j != i]
                    if here and not share(i, here):
                        continue
                    step += 5
                side = [j for q in ((p[0] + ny, p[1] + nx), (p[0] - ny, p[1] - nx)) for j in along.get(q, ()) if j != i]
                if side and not share(i, side):
                    step += 0.8
                state2 = (*p, nx, ny)
                total = cost + step + (goal[state2][1] if state2 in goal else 0)
                if total < best.get(state2, 1e9):
                    best[state2], back[state2] = total, state
                    heapq.heappush(heap, (total + 0.4 * rest(*p), total, state2))
        return None

    def cells(path):
        for (ax, ay), (bx, by) in zip(path, path[1:]):
            n = max(abs(bx - ax), abs(by - ay))
            dx, dy = (bx > ax) - (bx < ax), (by > ay) - (by < ay)
            for k in range(n + 1):
                yield (ax + dx * k, ay + dy * k), flat if dx else tall

    def put(i, path):
        paths[i] = path
        for cell, layer in cells(path):
            layer.setdefault(cell, set()).add(i)
        for port in (path[0], path[-1]):
            used.setdefault(port, set()).add(i)

    def lift(i):
        for cell, layer in cells(paths[i]):
            layer[cell].discard(i)
        for port in (paths[i][0], paths[i][-1]):
            used[port].discard(i)
        del paths[i]

    def distance(i):
        a, b = boxes[links[i][0]], boxes[links[i][1]]
        return abs(a[0] + a[2] - b[0] - b[2]) + abs(a[1] + a[3] - b[1] - b[3])

    order = sorted(range(len(links)), key=distance)
    for turn in range(4):
        for i in order:
            if i in paths:
                lift(i)
            found = find(i)
            if found:
                put(i, found[1])
    missing = [links[i][:3] for i in order if i not in paths]
    if missing:
        print("Chưa tìm được đường:", missing)
    return paths, flat, tall


def corners(path):
    out = [path[0]]
    for a, b, c in zip(path, path[1:], path[2:]):
        if (b[0] - a[0]) * (c[1] - b[1]) != (b[1] - a[1]) * (c[0] - b[0]):
            out.append(b)
    return out + [path[-1]]


def place_labels(links, paths, flat, tall, boxes):
    """Đặt nhãn lên chỗ thoáng nhất của chính đường nối mang nhãn."""
    done, out = [], []
    for i in sorted(paths, key=lambda k: len(paths[k])):
        label = links[i][3]
        if not label:
            continue
        text = label + (f" [{links[i][4]}]" if links[i][4] else "")
        w, h, best = width(text, 6.2) + 0.08, 0.24, None
        path = paths[i]
        points = [(c, n) for n, c in enumerate(path)]
        for (x, y), n in points:
            px, py = x * G, y * G
            area = (px - w / 2, py - h / 2, px + w / 2, py + h / 2)
            cost = abs(2 * n - len(path)) / len(path)
            for x0, y0, x1, y1, *_ in boxes.values():
                if area[0] < x1 * G + .02 and area[2] > x0 * G - .02 and area[1] < y1 * G + .02 and area[3] > y0 * G - .02:
                    cost += 100
            for other in done:
                if area[0] < other[2] and area[2] > other[0] and area[1] < other[3] and area[3] > other[1]:
                    cost += 60
            for end in (path[0], path[-1]):
                if area[0] - .3 < end[0] * G < area[2] + .3 and area[1] - .3 < end[1] * G < area[3] + .3:
                    cost += 12
            for cx in range(int(area[0] / G), int(area[2] / G) + 2):
                for cy in range(int(area[1] / G), int(area[3] / G) + 2):
                    if area[0] <= cx * G <= area[2] and area[1] <= cy * G <= area[3]:
                        cost += 1.2 * len((flat.get((cx, cy), set()) | tall.get((cx, cy), set())) - {i})
            if best is None or cost < best[0]:
                best = (cost, area, px, py)
        if best[0] > 50:
            print("Nhãn bị đè:", links[i])
        done.append(best[1])
        out.append(rf"\node[ulabel] at ({best[2]:.2f},{best[3]:.2f}) {{{tex(text)}}};")
    return out


def draw_box(name, info, box):
    x0, y0, x1, y1, rows, stub = (*box[:4], *box[4:])
    left, low, right, top = x0 * G, y0 * G, x1 * G, y1 * G
    mid, title = (left + right) / 2, rf"\textbf{{{tex(name)}}}"
    if info["stereo"]:
        title = rf"\textbf{{\itshape {tex(name)}}}"
    out = [rf"\draw[ubox,fill={info['fill']}{',dashed' if stub else ''}] ({left:.2f},{low:.2f}) rectangle ({right:.2f},{top:.2f});"]
    if rows is None:
        size = "uname" if stub else "ushort"
        note = rf"\\{{\fontsize{{6.2}}{{7}}\selectfont\itshape xem Hình \ref{{fig:uml-{home(name)}}}}}" if stub else ""
        return out + [rf"\node[{size}] at ({mid:.2f},{(low + top) / 2:.2f}) {{{title}{note}}};"]
    y = top - 0.21
    if info["stereo"]:
        out.append(rf"\node[ustereo] at ({mid:.2f},{y:.2f}) {{\guillemotleft {info['stereo']}\guillemotright}};")
        y -= 0.27
    out.append(rf"\node[uname] at ({mid:.2f},{y:.2f}) {{{title}}};")
    y -= 0.21
    for group in rows:
        if not group:
            continue
        out.append(rf"\draw[uline] ({left:.2f},{y:.2f}) -- ({right:.2f},{y:.2f});")
        y -= 0.07
        for text, mark in group:
            y -= LEAD
            indent = 0.36 if text.startswith("   ") else 0
            body = tex(text.strip())
            body = rf"\textit{{{body}}}" if mark == "*" else rf"\underline{{{body}}}" if mark == "$" else body
            out.append(rf"\node[umember] at ({left + .08 + indent:.2f},{y + .085:.2f}) {{{body}}};")
        y -= 0.09
    return out


def home(name):
    """Trang chi tiết vẽ đủ lớp này."""
    return next(key for key, (_, _, columns, stubs) in FIGURES.items()
                if stubs is not None and name not in stubs and any(name in names for _, _, names in columns))


STYLE = [
    r"\begin{tikzpicture}[ubox/.style={draw=black!65,line width=.45pt},uline/.style={draw=black!45,line width=.3pt},",
    r"uname/.style={font=\sffamily\fontsize{7.6}{8.4}\selectfont,inner sep=0pt,align=center},",
    r"ushort/.style={font=\sffamily\fontsize{8.4}{9}\selectfont,inner sep=0pt},",
    r"ustereo/.style={font=\sffamily\fontsize{6.2}{7}\selectfont,inner sep=0pt},",
    r"umember/.style={font=\sffamily\fontsize{7}{8}\selectfont,inner sep=0pt,anchor=base west},",
    r"ulabel/.style={font=\sffamily\fontsize{6.2}{6.8}\selectfont,inner sep=.9pt,fill=white,text=black!85},",
    r"uedge/.style={draw=black!80,line width=.45pt},",
    r"gen/.style={uedge,{Triangle[open,length=2.2mm,width=2.2mm]}-},real/.style={gen,dash pattern=on 2.2pt off 1.4pt},",
    r"assoc/.style={uedge,{Straight Barb[length=1.3mm,width=1.7mm]}-},dep/.style={assoc,dash pattern=on 2.2pt off 1.4pt},",
    r"comp/.style={uedge,{Diamond[length=2.6mm,width=1.5mm]}-},agg/.style={uedge,{Diamond[open,length=2.6mm,width=1.5mm]}-}]",
]


def legend(width_cm):
    out, x = [], 0.3
    for style, text in (("gen", "kế thừa"), ("real", "hiện thực hóa"), ("comp", "hợp thành"), ("agg", "kết tập"),
                        ("assoc", "liên kết"), ("dep", "phụ thuộc")):
        out.append(rf"\draw[{style}] ({x:.2f},-.35) -- ++(1,0); \node[ustereo,anchor=west] at ({x + 1.1:.2f},-.35) {{{text}}};")
        x += 2.75
    for fill, text in (("nenxam", "gốc ghép nối"), ("chung", "lõi chung"), ("tvmot", "TV1"), ("tvhai", "TV2")):
        out.append(rf"\draw[ubox,fill={fill}] ({x:.2f},-.47) rectangle ++(.42,.24); \node[ustereo,anchor=west] at ({x + .5:.2f},-.35) {{{text}}};")
        x += 2.5 if text == "gốc ghép nối" else 2.1
    return out


def figure(key, classes, links):
    total_w, total_h, _, stubs = FIGURES[key]
    boxes = layout(key, classes)
    shown = [k for k in links if k[0] in boxes and k[1] in boxes
             and (stubs is None or k[0] not in stubs or (k[1] not in stubs and k[2] in ("gen", "real")))]
    paths, flat, tall = route(boxes, shown, (round(total_w / G), round(total_h / G)), 2 if stubs is None else STUB,
                              stubs is None)
    out = list(STYLE)
    for i, path in paths.items():
        # Vẽ từ đầu mũi tên để nét đứt của các đường nhập chung trùng nhịp.
        line = " -- ".join(f"({x * G:.2f},{y * G:.2f})" for x, y in
                           corners(path if shown[i][2] in ("comp", "agg") else path[::-1]))
        out.append(rf"\draw[{shown[i][2]}] {line};")
    for name, box in boxes.items():
        out += draw_box(name, classes[name], box)
    if stubs is not None:
        out += place_labels(shown, paths, flat, tall, boxes)
    return "\n".join(out + legend(total_w) + [r"\end{tikzpicture}"]), shown


def draw(write, force=False):
    text = SOURCE.read_text(encoding="utf-8").replace("\r\n", "\n")
    code = Path(__file__).read_text(encoding="utf-8").replace("\r\n", "\n")
    stamp = "% " + hashlib.sha256((text + code).encode()).hexdigest()[:16]
    targets = {key: HERE / f"figures/uml-{key}.tex" for key in FIGURES}
    if not force and all(p.exists() and p.read_text(encoding="utf-8").startswith(stamp) for p in targets.values()):
        return
    classes, links = parse(text)
    full, seen = [], set()
    with ProcessPoolExecutor(3) as pool:
        drawn = dict(zip(targets, pool.map(figure, targets, [classes] * len(targets), [links] * len(targets))))
    for key, target in targets.items():
        source, shown = drawn[key]
        write(target, stamp + "\n" + source)
        _, _, columns, stubs = FIGURES[key]
        names = [n for _, _, column in columns for n in column]
        if stubs is None:
            assert sorted(names) == sorted(classes) and len(shown) == len(links), "Trang tổng thiếu lớp hoặc quan hệ"
        else:
            full += [n for n in names if n not in stubs]
            seen.update(shown)
    assert sorted(full) == sorted(classes), "Mỗi lớp phải được vẽ đủ ở đúng một trang chi tiết"
    assert seen == set(links), f"Trang chi tiết thiếu quan hệ: {set(links) - seen}"
    print(f"Biểu đồ lớp: {len(classes)} lớp, {len(links)} quan hệ")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    from build import write as write_file
    draw(write_file, "--force" in sys.argv)
