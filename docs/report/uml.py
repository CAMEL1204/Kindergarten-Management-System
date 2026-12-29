"""Vẽ biểu đồ lớp bằng TikZ từ docs/design/uml-lop-he-thong.mmd: một trang tổng và năm trang chi tiết.

Vị trí ô lớp và khung phân vùng đặt trong FIGURES/ZONES, đường nối tự tìm lối đi vuông góc bo nhẹ.
build.py gọi draw(), chỉ vẽ lại khi nguồn hoặc tệp này đổi.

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
STUB = 2        # số ô lưới đi thẳng khi rời/vào ô lớp (giảm xuống 1 cho nối thẳng gần nhau)

# Ánh xạ mã màu trong .mmd sang bộ token màu trong main.tex: (header, border, stub, zone).
THEME = {
    "#eeeeee": ("umlrootH", "umlrootB", "umlrootS", "umlrootZ"),
    "#fff4cc": ("umlcoreH", "umlcoreB", "umlcoreS", "umlcoreZ"),
    "#dcecff": ("umltv1H", "umltv1B", "umltv1S", "umltv1Z"),
    "#e0f5e4": ("umltv2H", "umltv2B", "umltv2S", "umltv2Z"),
}

# Định dạng cột: (tâm_x, rộng_ô, danh_sách_ô [, (y_đáy, y_đỉnh)]).
# Mỗi phần tử trong danh_sách_ô là tên lớp hoặc tuple (tên_lớp, y_đỉnh_cố_định) để căn hàng chủ động.
FIGURES = {
    "tong": (25.2, 14.4, [
        # Phân hệ TV1 (14 lớp: nội bộ cột 1, lớp biên cột 2)
        (1.90, 3.10, [
            "ClassSizeMetric", "CatalogRepository", "PlacementRepository",
            "DailyAttendance", "AttendanceEvaluator", "AttendanceRepository", "ClassCapacity",
        ], (0.28, 13.40)),
        (5.85, 3.10, [
            "_SqlMetric", "ChildRepository", "EnrollmentDirectory",
            "AttendanceService", "AdjustmentApproval", "PlacementApproval", "PlacementService",
        ], (0.28, 13.40)),
        # Lõi chung (12 lớp: hợp đồng giao tiếp + khung sự kiện & duyệt)
        (10.60, 3.10, [
            "ReportMetric", "CustodyQuery", "CatalogQuery",
            "EnrollmentQuery", "AttendanceRecorder", "AttendanceQuery",
        ], (4.60, 13.40)),
        (14.55, 3.10, [
            "TripQuery", "SourceDataChanged", "DomainEvent",
            "EventBus", "ApprovalWorkflow", "Actor",
        ], (4.60, 13.40)),
        # Gốc ghép nối (5 lớp, đặt gọn dưới lõi chung)
        (10.60, 3.10, ["Database", "Application", "ActionCatalog"], (0.28, 3.70)),
        (14.55, 3.10, ["AppScope", "ActionSpec"], (0.28, 3.70)),
        # Phân hệ TV2 (20 lớp: dịch vụ/duyệt cột 5, kho/miền/chứng từ cột 6)
        (19.30, 3.10, [
            "RevenueMetric", "ReportService", "ReportFreshness", "HandoffService",
            "BillingService", "PaymentService", "ReportApproval", "BillApproval",
            "VoucherApproval", "VoucherFactory",
        ], (0.28, 13.40)),
        (23.25, 3.10, [
            "ReportRepository", "TripRecord", "HandoffRepository", "MealReconciliation",
            "BillingRepository", "Ledger", "PaymentRepository", "ChargeAdjustment",
            "AdjustmentVoucher", "CreditRefund",
        ], (0.28, 13.40)),
    ], None),

    "loi": (25.2, 14.5, [
        (2.35, 4.5, [("Application", 13.70), ("ActionCatalog", 7.80), ("ActionSpec", 4.70)]),
        (7.75, 3.0, [
            ("Database", 13.70),
            ("PlacementService", 10.65),
            ("AttendanceService", 9.05),
            ("HandoffService", 7.45),
            ("BillingService", 5.85),
            ("PaymentService", 4.25),
            ("ReportService", 2.65),
        ]),
        (12.25, 2.5, [("AppScope", 8.65)]),
        (17.15, 4.2, [
            ("SourceDataChanged", 13.70),
            ("DomainEvent", 11.45),
            ("EventBus", 9.35),
            ("ApprovalWorkflow", 5.80),
        ]),
        (23.15, 4.0, [
            ("PlacementApproval", 13.70),
            ("AdjustmentApproval", 12.10),
            ("BillApproval", 10.50),
            ("VoucherApproval", 8.90),
            ("ReportApproval", 7.30),
            ("Actor", 5.80),
        ]),
    ], ["PlacementService", "AttendanceService", "HandoffService", "BillingService", "PaymentService", "ReportService",
        "PlacementApproval", "AdjustmentApproval", "BillApproval", "VoucherApproval", "ReportApproval"]),

    "tvmot": (25.2, 14.5, [
        (2.65, 5.0, [
            ("ClassCapacity", 14.45),
            ("PlacementApproval", 11.80),
            ("PlacementService", 7.85),
            ("ApprovalWorkflow", 4.50),
            ("AdjustmentApproval", 3.15),
        ]),
        (9.35, 5.1, [
            ("DailyAttendance", 14.40),
            ("AttendanceEvaluator", 10.95),
            ("AttendanceService", 8.40),
            ("SourceDataChanged", 3.55),
            ("EventBus", 1.75),
        ]),
        (16.05, 4.9, [
            ("AttendanceRecorder", 14.25),
            ("AttendanceQuery", 12.25),
            ("TripQuery", 9.75),
            ("AttendanceRepository", 7.70),
            ("PlacementRepository", 3.80),
        ]),
        (22.55, 4.9, [
            ("CatalogQuery", 14.25),
            ("CatalogRepository", 11.85),
            ("EnrollmentDirectory", 8.30),
            ("EnrollmentQuery", 4.20),
        ]),
    ], ["ApprovalWorkflow", "SourceDataChanged", "EventBus", "AttendanceRecorder", "TripQuery", "CatalogQuery"]),

    "dontra": (25.2, 12.6, [
        (3.35, 6.0, [("TripRecord", 10.75), ("HandoffRepository", 4.65)]),
        (12.60, 6.0, [("EnrollmentQuery", 12.05), ("HandoffService", 9.65), ("TripQuery", 4.15)]),
        (21.85, 6.0, [
            ("CustodyQuery", 12.05),
            ("ChildRepository", 9.45),
            ("AttendanceRecorder", 5.75),
            ("AttendanceService", 2.15),
        ]),
    ], ["EnrollmentQuery", "AttendanceService"]),

    "hocphi": (25.2, 14.5, [
        (2.65, 5.1, [
            ("MealReconciliation", 14.20),
            ("BillingRepository", 9.15),
            ("BillApproval", 5.65),
            ("ApprovalWorkflow", 1.75),
        ]),
        (9.35, 5.1, [
            ("AttendanceQuery", 14.20),
            ("CatalogQuery", 12.35),
            ("BillingService", 9.15),
            ("EnrollmentQuery", 5.15),
            ("VoucherApproval", 3.35),
        ]),
        (16.05, 4.85, [
            ("Ledger", 14.20),
            ("PaymentRepository", 10.65),
            ("EventBus", 6.10),
            ("PaymentService", 4.15),
        ]),
        (22.75, 4.7, [
            ("ChargeAdjustment", 14.20),
            ("AdjustmentVoucher", 11.45),
            ("CreditRefund", 7.80),
            ("VoucherFactory", 4.15),
        ]),
    ], ["AttendanceQuery", "EnrollmentQuery", "EventBus", "ApprovalWorkflow"]),

    "baocao": (25.2, 12.6, [
        (2.60, 4.9, [("ReportRepository", 11.95), ("ReportApproval", 7.55), ("ApprovalWorkflow", 3.25)]),
        (9.35, 5.1, [
            ("EnrollmentQuery", 11.95),
            ("CatalogQuery", 10.05),
            ("ReportService", 7.75),
            ("ReportFreshness", 3.35),
        ]),
        (16.65, 4.6, [("ReportMetric", 8.65), ("SourceDataChanged", 2.80)]),
        (22.65, 4.9, [("RevenueMetric", 11.95), ("_SqlMetric", 7.75), ("ClassSizeMetric", 3.10)]),
    ], ["EnrollmentQuery", "CatalogQuery", "SourceDataChanged", "ApprovalWorkflow"]),
}

# Khung phân vùng nền cho trang tổng và chi tiết 1 (x0, y0, x1, y1, nhãn, màu_zone, màu_viền).
ZONES = {
    "tong": [
        (0.12, 0.12, 7.64, 14.28, "Phân hệ TV1 (14 lớp)", "umltv1Z", "umltv1B"),
        (8.82, 4.45, 16.34, 14.28, "Lõi chung — hợp đồng & khung (12 lớp)", "umlcoreZ", "umlcoreB"),
        (8.82, 0.12, 16.34, 4.22, "Gốc ghép nối (5 lớp)", "umlrootZ", "umlrootB"),
        (17.52, 0.12, 25.04, 14.28, "Phân hệ TV2 (20 lớp)", "umltv2Z", "umltv2B"),
    ],
    "loi": [
        (0.00, 0.15, 13.72, 14.32, "Gốc ghép nối và sáu dịch vụ được tiêm", "umlrootZ", "umlrootB"),
        (14.80, 0.15, 25.30, 14.32, "Lõi chung: sự kiện miền và khung duyệt", "umlcoreZ", "umlcoreB"),
    ],
}

# Bề rộng ký tự của Latin Modern Sans, phần nghìn cỡ chữ. Chỉ để ngắt dòng, không cần có phông trên máy.
WIDE = {**dict.fromkeys("mwMW", 860), **dict.fromkeys("ABCDEFGHJKLNOPQRSTUVXYZ_", 700), **dict.fromkeys("iIjl.,:;'", 280),
        **dict.fromkeys("frt()[]- ", 385), **dict.fromkeys("+<>=", 826)}
TEX = {"_": r"\_", "&": r"\&", "%": r"\%", "#": r"\#", "$": r"\$"}
MEMBER, LEAD = 6.9, 0.285   # cỡ chữ thành viên (pt), khoảng cách dòng (cm)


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
        classes[name]["theme"] = THEME[fill]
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


def box_metrics(name, info, wide, is_overview, is_stub):
    if is_overview:
        return (0.82 if info["stereo"] else 0.72), None
    if is_stub:
        return 0.88, None
    rows = [[], []]
    for i, group in enumerate(("fields", "methods")):
        for member in info[group]:
            mark = member[-1] if member[-1] in "*$" else ""
            rows[i] += [(line, mark) for line in wrap(member.rstrip("*$"), wide - 0.34)]
    head = 0.48 + (0.24 if info["stereo"] else 0)
    body = sum(len(r) * LEAD + 0.16 for r in rows if r)
    if body == 0:
        body = 0.22  # giữ thân trống gọn cho lớp đánh dấu như DomainEvent
    return head + body + 0.04, rows


def layout(key, classes):
    total_w, total_h, columns, stubs = FIGURES[key]
    boxes = {}
    for col in columns:
        center, wide, items = col[0], col[1], col[2]
        y_lo, y_hi = col[3] if len(col) > 3 else (0.15, total_h - 0.15)
        explicit = any(isinstance(it, tuple) for it in items)
        x0, x1 = round((center - wide / 2) / G), round((center + wide / 2) / G)
        if explicit:
            for item in items:
                name, y_top = item
                is_stub = stubs is not None and name in stubs
                high, rows = box_metrics(name, classes[name], wide, stubs is None, is_stub)
                top = round(y_top / G)
                low = top - math.ceil(high / G - 0.01)
                boxes[name] = (x0, low, x1, top, rows, is_stub)
        else:
            heights = []
            for name in items:
                is_stub = stubs is not None and name in stubs
                high, rows = box_metrics(name, classes[name], wide, stubs is None, is_stub)
                heights.append((name, high, rows, is_stub))
            free = (y_hi - y_lo) - sum(h for _, h, _, _ in heights)
            gap = free / len(heights)
            y = y_hi - gap / 2
            for name, high, rows, is_stub in heights:
                top = round(y / G)
                low = top - math.ceil(high / G - 0.01)
                boxes[name] = (x0, low, x1, top, rows, is_stub)
                y -= high + gap
    return boxes


def route(boxes, links, size, stub=STUB, merge=False):
    """Tìm đường vuông góc cho từng liên kết: tránh ô lớp, không đi chồng, ít cắt và ít gấp khúc."""
    cols, rows = size
    # Vùng cấm chỉ cách mép ô lớp đúng 1 bước lưới (0.15 cm) để không chặn các nối thẳng gần nhau.
    blocked = set()
    box_cells = {}
    for name, (x0, y0, x1, y1, *_) in boxes.items():
        cells_b = {(x, y) for x in range(x0 - 1, x1 + 2) for y in range(y0 - 1, y1 + 2)}
        box_cells[name] = cells_b
        blocked.update(cells_b)
    # Bên trong chính ô lớp luôn bị cấm đi xuyên qua.
    interior = {
        (x, y)
        for x0, y0, x1, y1, *_ in boxes.values()
        for x in range(x0, x1 + 1)
        for y in range(y0, y1 + 1)
    }

    flat, tall, used = {}, {}, {}
    paths = {}

    def ports(name):
        x0, y0, x1, y1, *_ = boxes[name]
        for y in range(y0 + 1, y1):
            yield (x1, y), (1, 0), abs(2 * y - y0 - y1) / max(y1 - y0, 1)
            yield (x0, y), (-1, 0), abs(2 * y - y0 - y1) / max(y1 - y0, 1)
        for x in range(x0 + 2, x1 - 1):
            yield (x, y1), (0, 1), abs(2 * x - x0 - x1) / max(x1 - x0, 1)
            yield (x, y0), (0, -1), abs(2 * x - x0 - x1) / max(x1 - x0, 1)

    def share(i, others):
        """Các mũi tên kế thừa/hiện thực về cùng đích nhập chung; trang tổng nhập mọi đường cùng loại, cùng gốc/đích."""
        a, b, kind = links[i][:3]
        if kind in ("comp", "agg"):
            return merge and all(links[j][0] == a and links[j][2] == kind for j in others)
        return (merge or kind in ("gen", "real")) and all(links[j][1] == b and links[j][2] == kind for j in others)

    def port_free(i, port, dx, dy):
        near = (port,) if merge else (port, (port[0] + dy, port[1] + dx), (port[0] - dy, port[1] - dx))
        taken = [j for q in near for j in used.get(q, ()) if j != i]
        return not taken or share(i, taken)

    def find(i):
        a, b = links[i][:2]
        # Cho phép đi sát biên ngoài 1 ô của chính hai ô đầu-cuối để nối thẳng được khi hai ô gần nhau.
        local_blocked = (blocked - box_cells[a] - box_cells[b]) | interior
        # Vẫn chặn chạy dọc sát tường của a hoặc b trừ điểm xuất phát/đích.
        goal, heap, best, back = {}, [], {}, {}

        # Kiểm tra trước đường thẳng tắp mặt-đối-mặt giữa a và b (chi phí thấp nhất nếu thông thoáng).
        ax0, ay0, ax1, ay1, *_ = boxes[a]
        bx0, by0, bx1, by1, *_ = boxes[b]

        def register_endpoints(step_out):
            for port, (dx, dy), off in ports(b):
                if not port_free(i, port, dx, dy):
                    continue
                p_out = (port[0] + dx * step_out, port[1] + dy * step_out)
                if p_out in local_blocked:
                    continue
                # Kiểm tra đoạn stub không đi qua ô khác
                if any((port[0] + dx * k, port[1] + dy * k) in interior for k in range(1, step_out + 1)):
                    continue
                key = (*p_out, -dx, -dy)
                pen = 2.0 * off + (0.6 if step_out == 1 else 0.0)
                if key not in goal or pen < goal[key][1]:
                    goal[key] = (port, pen)

            def rest(x, y):
                return max(bx0 - x, 0, x - bx1) + max(by0 - y, 0, y - by1)

            for port, (dx, dy), off in ports(a):
                if not port_free(i, port, dx, dy):
                    continue
                p_out = (port[0] + dx * step_out, port[1] + dy * step_out)
                if p_out in local_blocked:
                    continue
                if any((port[0] + dx * k, port[1] + dy * k) in interior for k in range(1, step_out + 1)):
                    continue
                state = (*p_out, dx, dy)
                cost0 = 2.0 * off + (0.6 if step_out == 1 else 0.0)
                if cost0 < best.get(state, 1e9):
                    best[state] = cost0
                    back[state] = port
                    heapq.heappush(heap, (cost0 + rest(*p_out), cost0, state))

        register_endpoints(stub)
        if stub > 1:
            register_endpoints(1)

        def rest(x, y):
            return max(bx0 - x, 0, x - bx1) + max(by0 - y, 0, y - by1)

        # Kiểm tra lối đi thẳng 1 đoạn ngắn (khi 2 ô đối diện nhau cách nhau 2..5 ô lưới).
        direct_best = None
        for port_a, (dx, dy), off_a in ports(a):
            if not port_free(i, port_a, dx, dy):
                continue
            for dist in range(2, 6):
                target = (port_a[0] + dx * dist, port_a[1] + dy * dist)
                # Điểm đích phải nằm đúng trên cạnh đối diện của b
                on_b = (
                    (dx == 1 and target[0] == bx0 and by0 < target[1] < by1)
                    or (dx == -1 and target[0] == bx1 and by0 < target[1] < by1)
                    or (dy == 1 and target[1] == by0 and bx0 + 1 < target[0] < bx1 - 1)
                    or (dy == -1 and target[1] == by1 and bx0 + 1 < target[0] < bx1 - 1)
                )
                if not on_b:
                    continue
                if not port_free(i, target, -dx, -dy):
                    break
                mids = [(port_a[0] + dx * k, port_a[1] + dy * k) for k in range(1, dist)]
                if any(m in local_blocked for m in mids):
                    break
                along, across = (flat, tall) if dx else (tall, flat)
                if any(
                    [j for j in along.get(m, ()) if j != i] and not share(i, [j for j in along.get(m, ()) if j != i])
                    for m in mids
                ):
                    break
                cross_pen = sum(
                    12 for m in mids
                    if [j for j in across.get(m, ()) if j != i]
                    and not share(i, [j for j in across.get(m, ()) if j != i])
                )
                off_b = (
                    abs(2 * target[1] - by0 - by1) / max(by1 - by0, 1)
                    if dx else abs(2 * target[0] - bx0 - bx1) / max(bx1 - bx0, 1)
                )
                sc = dist + 2.0 * (off_a + off_b) + cross_pen
                if direct_best is None or sc < direct_best[0]:
                    direct_best = (sc, [port_a] + mids + [target])
                break

        while heap:
            _, cost, state = heapq.heappop(heap)
            if direct_best is not None and cost >= direct_best[0]:
                return direct_best
            if cost > best[state]:
                continue
            if state in goal:
                path = [goal[state][0]]
                while len(state) == 4:
                    path.append(state[:2])
                    state = back[state]
                full_path = [state] + path[::-1]
                return cost, full_path
            x, y, dx, dy = state
            for nx, ny in ((dx, dy), (dy, dx), (-dy, -dx)):
                p = (x + nx, y + ny)
                if not (0 <= p[0] <= cols and 0 <= p[1] <= rows):
                    continue
                state2 = (*p, nx, ny)
                if p in local_blocked:
                    continue
                # Không cho rẽ sát tường hộp trừ khi tiến thẳng vào cổng đích.
                if (p in box_cells[a] or p in box_cells[b]) and state2 not in goal:
                    continue
                along, across = (flat, tall) if nx else (tall, flat)
                same = [j for j in along.get(p, ()) if j != i]
                step = 1.0
                if same:
                    if not share(i, same):
                        continue
                    step = 0.35
                other = [j for j in across.get(p, ()) if j != i]
                if other and not share(i, other):
                    step += 12
                if (nx, ny) != (dx, dy):
                    here = [j for j in (*flat.get((x, y), ()), *tall.get((x, y), ())) if j != i]
                    if here and not share(i, here):
                        continue
                    step += 4.5
                side = [
                    j for q in ((p[0] + ny, p[1] + nx), (p[0] - ny, p[1] - nx))
                    for j in along.get(q, ()) if j != i
                ]
                if side and not share(i, side):
                    step += 1.6
                total = cost + step + (goal[state2][1] if state2 in goal else 0)
                if total < best.get(state2, 1e9):
                    best[state2], back[state2] = total, state
                    heapq.heappush(heap, (total + 0.45 * rest(*p), total, state2))
        return direct_best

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
    for _ in range(4):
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
    """Đặt nhãn lên đoạn thẳng thoáng nhất của chính đường nối mang nhãn, tránh góc gấp và đè đường khác."""
    done, out = [], []
    for i in sorted(paths, key=lambda k: len(paths[k])):
        label = links[i][3]
        if not label:
            continue
        text = label + (f" [{links[i][4]}]" if links[i][4] else "")
        w, h, best = width(text, 6.2) + 0.14, 0.27, None
        path = paths[i]
        seg_corners = corners(path)
        bend_pts = set(seg_corners[1:-1])
        # Gom điểm ứng viên: trung điểm hình học từng đoạn thẳng + các điểm lưới dọc đường.
        candidates = []
        for (ax, ay), (bx, by) in zip(seg_corners, seg_corners[1:]):
            mx, my = (ax + bx) * G / 2, (ay + by) * G / 2
            candidates.append((mx, my, 0.0, False, 0.5))
            if ay == by:
                candidates += [(mx, my + 0.22, 0.4, False, 0.5), (mx, my - 0.22, 0.5, False, 0.5)]
            else:
                candidates += [(mx + w / 2 + 0.09, my, 0.9, False, 0.5), (mx - w / 2 - 0.09, my, 0.9, False, 0.5)]
        for n, (x, y) in enumerate(path):
            px0, py0 = x * G, y * G
            pos_ratio = abs(2 * n - len(path)) / max(len(path), 1)
            is_bend = (x, y) in bend_pts
            candidates.append((px0, py0, 0.2, is_bend, pos_ratio))
            if 0 < n < len(path) - 1:
                dx = path[n + 1][0] - path[n - 1][0]
                dy = path[n + 1][1] - path[n - 1][1]
                if dx == 0 and dy != 0:
                    candidates += [
                        (px0 + w / 2 + 0.09, py0, 1.1, is_bend, pos_ratio),
                        (px0 - w / 2 - 0.09, py0, 1.1, is_bend, pos_ratio),
                    ]
                elif dy == 0 and dx != 0:
                    candidates += [
                        (px0, py0 + 0.22, 0.5, is_bend, pos_ratio),
                        (px0, py0 - 0.22, 0.6, is_bend, pos_ratio),
                    ]
        for px, py, offset_pen, is_bend, pos_ratio in candidates:
            area = (px - w / 2, py - h / 2, px + w / 2, py + h / 2)
            cost = offset_pen + 1.4 * pos_ratio + (8.0 if is_bend else 0.0)
            for x0, y0, x1, y1, *_ in boxes.values():
                if area[0] < x1 * G + .06 and area[2] > x0 * G - .06 and area[1] < y1 * G + .06 and area[3] > y0 * G - .06:
                    cost += 120
            for other in done:
                if area[0] < other[2] + .05 and area[2] > other[0] - .05 and area[1] < other[3] + .05 and area[3] > other[1] - .05:
                    cost += 85
            for end in (path[0], path[-1]):
                if area[0] - .34 < end[0] * G < area[2] + .34 and area[1] - .34 < end[1] * G < area[3] + .34:
                    cost += 26
            for cx in range(int(area[0] / G), int(area[2] / G) + 2):
                for cy in range(int(area[1] / G), int(area[3] / G) + 2):
                    if area[0] <= cx * G <= area[2] and area[1] <= cy * G <= area[3]:
                        others = (flat.get((cx, cy), set()) | tall.get((cx, cy), set())) - {i}
                        if others:
                            cost += 20 * len(others)
            if best is None or cost < best[0]:
                best = (cost, area, px, py)
        if best[0] > 60:
            print("Nhãn bị đè:", links[i], f"(cost={best[0]:.1f})")
        done.append(best[1])
        out.append(rf"\node[ulabel] at ({best[2]:.2f},{best[3]:.2f}) {{{tex(text)}}};")
    return out


def format_member(raw, mark):
    stripped = raw.strip()
    if stripped and stripped[0] in "+-#":
        vis, rest = stripped[0], stripped[1:]
        body = rf"\textcolor{{black!48}}{{{vis}}}{tex(rest)}"
    else:
        body = tex(stripped)
    if mark == "*":
        return rf"\textit{{{body}}}"
    if mark == "$":
        return rf"\underline{{{body}}}"
    return body


def draw_box(name, info, box):
    x0, y0, x1, y1, rows, stub = (*box[:4], *box[4:])
    left, low, right, top = x0 * G, y0 * G, x1 * G, y1 * G
    mid = (left + right) / 2
    hdr_col, bdr_col, stub_col, _ = info["theme"]
    title = rf"\textbf{{\itshape {tex(name)}}}" if info["stereo"] else rf"\textbf{{{tex(name)}}}"
    out = []

    if rows is None and stub:
        # Ô tham chiếu (vẽ đủ ở hình khác): nền nhẹ, viền nét đứt đồng màu, không đổ bóng để lùi về nền.
        out.append(
            rf"\fill[{stub_col},rounded corners=2.2pt] ({left:.2f},{low:.2f}) rectangle ({right:.2f},{top:.2f});"
        )
        out.append(
            rf"\draw[draw={bdr_col}!75,line width=.5pt,dash pattern=on 2.6pt off 1.8pt,rounded corners=2.2pt] "
            rf"({left:.2f},{low:.2f}) rectangle ({right:.2f},{top:.2f});"
        )
        note = rf"\\{{\fontsize{{6.0}}{{7}}\selectfont\itshape\color{{black!55}}xem Hình \ref{{fig:uml-{home(name)}}}}}"
        out.append(rf"\node[ustub] at ({mid:.2f},{(low + top) / 2:.2f}) {{{title}{note}}};")
        return out

    if rows is None:
        # Ô gọn trên trang tổng: bóng nhẹ + nền dải màu sáng + thanh nhấn mép trái + stereotype nhỏ nếu có.
        out.append(
            rf"\fill[black!6,rounded corners=2.0pt] ({left + .04:.2f},{low - .04:.2f}) "
            rf"rectangle ({right + .04:.2f},{top - .04:.2f});"
        )
        out.append(
            rf"\fill[{hdr_col}!80!white,rounded corners=2.0pt] ({left:.2f},{low:.2f}) rectangle ({right:.2f},{top:.2f});"
        )
        out.append(
            rf"\begin{{scope}}\clip[rounded corners=2.0pt] ({left:.2f},{low:.2f}) rectangle ({right:.2f},{top:.2f});"
            rf"\fill[{bdr_col}!80] ({left:.2f},{low:.2f}) rectangle ({left + .09:.2f},{top:.2f});\end{{scope}}"
        )
        out.append(
            rf"\draw[draw={bdr_col}!90,line width=.5pt,rounded corners=2.0pt] "
            rf"({left:.2f},{low:.2f}) rectangle ({right:.2f},{top:.2f});"
        )
        if info["stereo"]:
            out.append(
                rf"\node[ustereo,text={bdr_col}!85!black] at ({mid + .03:.2f},{top - .20:.2f}) "
                rf"{{\guillemotleft {info['stereo']}\guillemotright}};"
            )
            out.append(rf"\node[ushort] at ({mid + .03:.2f},{low + .27:.2f}) {{{title}}};")
        else:
            out.append(rf"\node[ushort] at ({mid + .03:.2f},{(low + top) / 2:.2f}) {{{title}}};")
        return out

    # Ô đầy đủ trên các trang chi tiết: bóng mềm + thân trắng + dải tiêu đề màu bo trên + viền cùng tông.
    head_h = 0.48 + (0.24 if info["stereo"] else 0)
    hdr_y = top - head_h
    out.append(
        rf"\fill[black!6,rounded corners=2.4pt] ({left + .045:.2f},{low - .045:.2f}) "
        rf"rectangle ({right + .045:.2f},{top - .045:.2f});"
    )
    out.append(rf"\fill[white,rounded corners=2.4pt] ({left:.2f},{low:.2f}) rectangle ({right:.2f},{top:.2f});")
    out.append(
        rf"\begin{{scope}}\clip[rounded corners=2.4pt] ({left:.2f},{low:.2f}) rectangle ({right:.2f},{top:.2f});"
        rf"\fill[{hdr_col}] ({left:.2f},{hdr_y:.2f}) rectangle ({right:.2f},{top:.2f});\end{{scope}}"
    )
    out.append(
        rf"\draw[draw={bdr_col},line width=.55pt,rounded corners=2.4pt] "
        rf"({left:.2f},{low:.2f}) rectangle ({right:.2f},{top:.2f});"
    )
    out.append(rf"\draw[draw={bdr_col}!55,line width=.38pt] ({left:.2f},{hdr_y:.2f}) -- ({right:.2f},{hdr_y:.2f});")

    if info["stereo"]:
        out.append(
            rf"\node[ustereo,text={bdr_col}!85!black] at ({mid:.2f},{top - .19:.2f}) "
            rf"{{\guillemotleft {info['stereo']}\guillemotright}};"
        )
        out.append(rf"\node[uname] at ({mid:.2f},{top - .49:.2f}) {{{title}}};")
    else:
        out.append(rf"\node[uname] at ({mid:.2f},{top - .24:.2f}) {{{title}}};")

    y = hdr_y
    first_group = True
    for group in rows:
        if not group:
            continue
        if not first_group:
            out.append(rf"\draw[draw={bdr_col}!30,line width=.32pt] ({left:.2f},{y:.2f}) -- ({right:.2f},{y:.2f});")
        first_group = False
        y -= 0.07
        for text, mark in group:
            y -= LEAD
            indent = 0.34 if text.startswith("   ") else 0
            out.append(
                rf"\node[umember] at ({left + .14 + indent:.2f},{y + .08:.2f}) {{{format_member(text, mark)}}};"
            )
        y -= 0.09
    return out


def draw_zones(key):
    bg, titles = [], []
    for x0, y0, x1, y1, title, fill_col, bdr_col in ZONES.get(key, ()):
        bg.append(
            rf"\fill[{fill_col},rounded corners=3.5pt] ({x0:.2f},{y0:.2f}) rectangle ({x1:.2f},{y1:.2f});"
        )
        bg.append(
            rf"\draw[draw={bdr_col}!42,line width=.5pt,dash pattern=on 3.5pt off 2.2pt,rounded corners=3.5pt] "
            rf"({x0:.2f},{y0:.2f}) rectangle ({x1:.2f},{y1:.2f});"
        )
        titles.append(
            rf"\node[uzone,fill={fill_col},fill opacity=.94,text opacity=1,rounded corners=2pt,inner sep=2pt,"
            rf"text={bdr_col}!85!black,anchor=north west] at ({x0 + .16:.2f},{y1 - .07:.2f}) {{{tex(title)}}};"
        )
    return bg, titles


def home(name):
    """Trang chi tiết vẽ đủ lớp này."""
    return next(key for key, (_, _, columns, stubs) in FIGURES.items()
                if stubs is not None and name not in stubs
                and any(name == (it[0] if isinstance(it, tuple) else it) for col in columns for it in col[2]))


STYLE = [
    r"\begin{tikzpicture}[",
    r"uname/.style={font=\sffamily\fontsize{7.8}{8.6}\selectfont,inner sep=0pt,align=center,text=umlink},",
    r"ustub/.style={font=\sffamily\fontsize{7.4}{8.2}\selectfont,inner sep=0pt,align=center,text=umlink!85},",
    r"ushort/.style={font=\sffamily\fontsize{7.6}{8.4}\selectfont,inner sep=0pt,text=umlink},",
    r"ustereo/.style={font=\sffamily\fontsize{6.0}{6.8}\selectfont,inner sep=0pt},",
    r"umember/.style={font=\sffamily\fontsize{6.9}{7.8}\selectfont,inner sep=0pt,anchor=base west,text=black!86},",
    r"ulabel/.style={font=\sffamily\fontsize{6.2}{6.8}\selectfont,inner sep=1.2pt,rounded corners=1.2pt,fill=white,fill opacity=.94,text opacity=1,text=umlink!85},",
    r"uzone/.style={font=\sffamily\bfseries\fontsize{6.9}{7.6}\selectfont,inner sep=1pt},",
    r"uleg/.style={font=\sffamily\fontsize{6.7}{7.4}\selectfont,inner sep=0pt,text=black!80},",
    r"uedge/.style={line width=.52pt,rounded corners=2.8pt},",
    r"gen/.style={uedge,draw=umlink!85,line width=.58pt,{Triangle[open,fill=white,length=2.3mm,width=2.1mm]}-},",
    r"real/.style={gen,dash pattern=on 2.5pt off 1.6pt},",
    r"assoc/.style={uedge,draw=umledge,{Straight Barb[length=1.5mm,width=1.8mm]}-},",
    r"dep/.style={uedge,draw=umldep,dash pattern=on 2.5pt off 1.6pt,{Straight Barb[length=1.5mm,width=1.8mm]}-},",
    r"comp/.style={uedge,draw=umlink,line width=.58pt,{Diamond[length=2.7mm,width=1.55mm]}-},",
    r"agg/.style={uedge,draw=umlink,line width=.58pt,{Diamond[open,fill=white,length=2.7mm,width=1.55mm]}-}]",
]


def legend(width_cm, has_stubs):
    y = -0.44
    rels = [
        ("gen", "kế thừa", 2.15),
        ("real", "hiện thực hóa", 2.72),
        ("comp", "hợp thành", 2.40),
        ("agg", "kết tập", 2.05),
        ("assoc", "liên kết", 2.05),
        ("dep", "phụ thuộc", 2.35),
    ]
    swatches = [
        ("umlrootH", "umlrootB", "Gốc ghép nối", False, 2.35),
        ("umlcoreH", "umlcoreB", "Lõi chung", False, 1.95),
        ("umltv1H", "umltv1B", "TV1", False, 1.25),
        ("umltv2H", "umltv2B", "TV2", False, 1.25),
    ]
    if has_stubs:
        swatches.append(("umlrootS", "umlrootB", "Vẽ đủ ở hình khác", True, 2.75))
    total = sum(w for *_, w in rels) + 0.45 + sum(w for *_, w in swatches)
    pad = 0.35
    x0 = (width_cm - total) / 2 - pad
    x1 = (width_cm + total) / 2 + pad
    out = [
        rf"\fill[black!2,rounded corners=3pt] ({x0:.2f},{y - .26:.2f}) rectangle ({x1:.2f},{y + .26:.2f});",
        rf"\draw[draw=black!16,line width=.4pt,rounded corners=3pt] ({x0:.2f},{y - .26:.2f}) rectangle ({x1:.2f},{y + .26:.2f});",
    ]
    x = x0 + pad
    for style, text, w in rels:
        out.append(rf"\draw[{style}] ({x:.2f},{y:.2f}) -- ++(.82,0); \node[uleg,anchor=west] at ({x + .92:.2f},{y:.2f}) {{{text}}};")
        x += w
    out.append(rf"\draw[draw=black!18,line width=.4pt] ({x + .05:.2f},{y - .16:.2f}) -- ({x + .05:.2f},{y + .16:.2f});")
    x += 0.45
    for fill_col, bdr_col, text, dashed, w in swatches:
        dash = ",dash pattern=on 2pt off 1.3pt" if dashed else ""
        out.append(
            rf"\fill[{fill_col},rounded corners=1.2pt] ({x:.2f},{y - .12:.2f}) rectangle ++(.40,.24);"
            rf"\draw[draw={bdr_col},line width=.45pt{dash},rounded corners=1.2pt] ({x:.2f},{y - .12:.2f}) rectangle ++(.40,.24);"
            rf"\node[uleg,anchor=west] at ({x + .50:.2f},{y:.2f}) {{{text}}};"
        )
        x += w
    return out


def figure(key, classes, links):
    total_w, total_h, _, stubs = FIGURES[key]
    boxes = layout(key, classes)
    shown = [k for k in links if k[0] in boxes and k[1] in boxes
             and (stubs is None or k[0] not in stubs or (k[1] not in stubs and k[2] in ("gen", "real")))]
    paths, flat, tall = route(boxes, shown, (round(total_w / G), round(total_h / G)), STUB, stubs is None)
    zone_bg, zone_titles = draw_zones(key)
    out = list(STYLE) + zone_bg
    for i, path in paths.items():
        # Vẽ từ đầu mũi tên để nét đứt của các đường nhập chung trùng nhịp.
        line = " -- ".join(f"({x * G:.2f},{y * G:.2f})" for x, y in
                           corners(path if shown[i][2] in ("comp", "agg") else path[::-1]))
        out.append(rf"\draw[{shown[i][2]}] {line};")
    out += zone_titles
    for name, box in boxes.items():
        out += draw_box(name, classes[name], box)
    if stubs is not None:
        out += place_labels(shown, paths, flat, tall, boxes)
    return "\n".join(out + legend(total_w, stubs is not None) + [r"\end{tikzpicture}"]), shown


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
        names = [it[0] if isinstance(it, tuple) else it for col in columns for it in col[2]]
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
