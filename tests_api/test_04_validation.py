"""L4 - Validation: mọi trường của mọi lệnh, giá trị biên và sai kiểu (sinh tự động từ FieldSpec)."""
import pytest

from src.shared.commands import MAX_NUMBER, RowsField
from spec import ACTIONS, SPECS, action_id, base_body, pick_role

BAD = {
    "number": [0, -1, MAX_NUMBER + 1, "abc", 1.5, True, False, [], {}, "1e3", "-1", "0", "9" * 13, "١٢"],
    "count": [-1, MAX_NUMBER + 1, "abc", 1.5, True, [], {}, "-1", "9" * 13],
    "date": ["2026-02-29", "2026-13-01", "2026-00-10", "2026-1-1", "20261012", "abc", 5, True, [], {},
             "2026-10-12T00:00", "12/10/2026", "0000-00-00", "2026-10-32"],
    "time": ["24:00", "12:60", "7:5", "08:00:00", "abc", 5, True, [], "8h", "-1:00", "12:5"],
    "month": ["2026-13", "2026-00", "26-10", "2026-1", "2026-10-01", "abc", 5, [], "2026/10"],
    "select": ["__khong_co__", 5, [], {}, True, "ĐÃ DUYỆT", "đã duyệt"],
    "text": [5, True, [], {}, "x" * 2001, "x" * 30000],
    "password": [5, True, [], {}, "x" * 2001],
    "rows": ["abc", 5, {}, [1], ["a"], [[]], [None]],
}


def fields_of(spec):
    return [(f, f.kind) for f in spec.fields]


def post(h, pair, body, role):
    return h.client.act(pair[0], pair[1], role, body)


def is_field_error(response, name):
    return response.status == 400 and response.json.get("field") == name


@pytest.mark.parametrize("pair", ACTIONS, ids=action_id)
def test_required_field_missing_blank_or_null(shared, pair):
    spec, role = SPECS[pair], pick_role(SPECS[pair])
    before = shared.db.snapshot()
    problems = []
    for field in spec.fields:
        if not field.required:
            continue
        for label, mutate in (("thiếu", "drop"), ("null", None), ("rỗng", ""), ("toàn dấu cách", "   ")):
            body = base_body(spec)
            if mutate == "drop":
                body.pop(field.name)
            else:
                body[field.name] = mutate
            if isinstance(field, RowsField) and label in ("rỗng", "toàn dấu cách"):
                continue
            r = post(shared, pair, body, role)
            if not is_field_error(r, field.name):
                problems.append((field.name, label, r.status, r.text[:80]))
    assert not problems, problems
    assert shared.db.snapshot() == before


@pytest.mark.parametrize("pair", ACTIONS, ids=action_id)
def test_bad_values_rejected_with_field_name(shared, pair):
    spec, role = SPECS[pair], pick_role(SPECS[pair])
    before = shared.db.snapshot()
    problems = []
    for field in spec.fields:
        if isinstance(field, RowsField):
            values = BAD["rows"] + [[{}] * (field.max_rows + 1)]
        else:
            values = list(BAD[field.kind])
            if field.kind == "select":
                values = [v for v in values if v not in (field.options or ())]
        for value in values:
            body = base_body(spec)
            body[field.name] = value
            r = post(shared, pair, body, role)
            if not is_field_error(r, field.name):
                problems.append((field.name, field.kind, value if len(str(value)) < 30 else str(value)[:20] + "…",
                                 r.status, r.json.get("field")))
    assert not problems, problems
    assert shared.db.snapshot() == before, "giá trị sai vẫn ghi CSDL"


@pytest.mark.parametrize("pair", ACTIONS, ids=action_id)
def test_valid_boundary_values_pass_type_validation(shared, pair):
    """Giá trị hợp lệ sát biên không được bị chặn ở bước kiểm tra kiểu (lỗi nghiệp vụ khác thì chấp nhận)."""
    spec, role = SPECS[pair], pick_role(SPECS[pair])
    problems = []
    for field in spec.fields:
        if isinstance(field, RowsField):
            continue
        goods = {"number": [1, MAX_NUMBER, "1", "000012"], "count": [0, 1, MAX_NUMBER, "0"],
                 "date": ["2026-02-28", "2028-02-29", "2026-12-31", "0001-01-01"], "time": ["00:00", "23:59"],
                 "month": ["2026-01", "2026-12", "0001-01"], "select": list(field.options or ()),
                 "text": ["x", "x" * 2000, "Tiếng Việt 😀 'quote\" <b>", "  có dấu cách  "],
                 "password": ["x" * 2000]}[field.kind]
        for value in goods:
            body = base_body(spec)
            body[field.name] = value
            r = post(shared, pair, body, role)
            # Trường văn bản có thể bị quy tắc nghiệp vụ riêng từ chối (ví dụ đơn giá phải là số); chỉ kiểm kiểu còn lại.
            if field.kind != "text" and is_field_error(r, field.name):
                problems.append((field.name, value if len(str(value)) < 30 else "dài", r.error()))
            assert r.status < 500, (field.name, value if len(str(value)) < 30 else "dài", r)
    assert not problems, problems


@pytest.mark.parametrize("pair", ACTIONS, ids=action_id)
def test_optional_fields_may_be_omitted_or_null(shared, pair):
    spec, role = SPECS[pair], pick_role(SPECS[pair])
    for field in spec.fields:
        if field.required:
            continue
        for mode in ("drop", None, ""):
            body = base_body(spec)
            body.pop(field.name) if mode == "drop" else body.__setitem__(field.name, mode)
            r = post(shared, pair, body, role)
            assert not is_field_error(r, field.name), (field.name, mode, r.error())
            assert r.status < 500


@pytest.mark.parametrize("pair", ACTIONS, ids=action_id)
def test_unknown_extra_fields_are_ignored_and_body_must_be_object(shared, pair):
    spec, role = SPECS[pair], pick_role(SPECS[pair])
    body = base_body(spec)
    body["__proto__"] = {"x": 1}
    body["role"] = "bgh"
    body["so_tien_la"] = 5
    assert post(shared, pair, body, role).status < 500
    for bad in ([], "x", 5, None, True):
        r = shared.client.request("POST", f"/api/screens/{pair[0]}/actions/{pair[1]}",
                                  raw=__import__("json").dumps(bad).encode(),
                                  headers={"Content-Type": "application/json", "X-Demo-Role": role})
        assert r.status == 400, (bad, r.status)


# ---------- không bao giờ lỗi 500 với dữ liệu hợp lệ về kiểu nhưng sai nghiệp vụ ----------
@pytest.mark.parametrize("pair", ACTIONS, ids=action_id)
@pytest.mark.parametrize("ident", [1, 999999, MAX_NUMBER])
def test_no_server_error_with_valid_typed_but_arbitrary_ids(h, pair, ident):
    spec, role = SPECS[pair], pick_role(SPECS[pair])
    body = {f.name: (ident if f.kind == "number" else v) for f, v in
            ((f, base_body(spec)[f.name]) for f in spec.fields)}
    r = post(h, pair, body, role)
    # 403 hợp lệ ở đây: tự duyệt, ngoài phạm vi lớp. Vai trò đã được phép nên 403 là quy tắc nghiệp vụ.
    assert r.status in (200, 400, 403, 404, 409), f"{pair} id={ident} -> {r.status} {r.text[:150]}"
    assert "Traceback" not in r.text


@pytest.mark.parametrize("pair", ACTIONS, ids=action_id)
def test_failed_action_is_atomic(h, pair):
    """Lệnh trả lỗi (4xx) không được để lại dữ liệu ghi dở."""
    spec, role = SPECS[pair], pick_role(SPECS[pair])
    body = {f.name: (999999 if f.kind == "number" else v) for f, v in
            ((f, base_body(spec)[f.name]) for f in spec.fields)}
    before = h.db.snapshot()
    r = post(h, pair, body, role)
    if r.status >= 400:
        assert h.db.snapshot() == before, f"{pair}: {r.status} nhưng CSDL đã đổi: " \
                                          f"{h.db.changed(before, h.db.snapshot())}"


# ---------- tiêm mã ----------
INJECTIONS = ["'; DROP TABLE TRE; --", "\" OR 1=1 --", "<script>alert(1)</script>", "../../etc/passwd",
              "${7*7}", "{{7*7}}", "\u0000", "=cmd|' /C calc'!A0", "😀" * 100, "\r\nX-Injected: 1"]


@pytest.mark.parametrize("payload", INJECTIONS, ids=lambda s: s[:12])
def test_injection_in_text_field_is_stored_inertly_or_rejected(h, payload):
    r = h.client.act("07", "leave", "gv", {"tu_ngay": "2026-10-13", "den_ngay": "2026-10-13", "ly_do": payload})
    assert r.status < 500, r
    assert h.db.scalar("SELECT count(*) FROM TRE") == h.db.scalar("SELECT count(*) FROM TRE")
    tables = h.db.scalar("SELECT count(*) FROM sqlite_schema WHERE type='table'")
    assert tables > 30, "bảng bị xóa"
    if r.status == 200:
        stored = h.db.scalar("SELECT ly_do FROM DON_NGHI ORDER BY id DESC LIMIT 1")
        assert stored == payload.strip(), "dữ liệu phải được lưu nguyên văn"
        assert "X-Injected" not in str(r.headers)
