"""Kho SQLite, tệp nội dung và bộ đổi Markdown."""
import sqlite3

import pytest

from ontap.data.content_files import ContentFiles, stale_sources
from ontap.data.sqlite_store import SqliteStore
from ontap.domain.errors import ContentError, StoreError
from ontap.domain.session import Answer
from ontap.services.markdown import excerpt, plain, render

SESSION = "INSERT INTO PHIEN_LAM (che_do, trang_thai, bo_loc, bat_dau, han_nop, ket_thuc) VALUES (?, ?, ?, ?, ?, ?)"
ANSWER = "INSERT INTO CAU_TRA_LOI (phien, thu_tu, ma_cau, ban_cau, thu_tu_pa, lua_chon, giai_thich, so_y, cham_luc, doi_chieu_luc) VALUES (1, ?, ?, 'h', ?, ?, ?, ?, ?, ?)"


@pytest.fixture
def store():
    s = SqliteStore(":memory:")
    yield s
    s.close()


# --- Ràng buộc của CSDL ---------------------------------------------------------------

@pytest.mark.parametrize("row, ok", [
    (("luyen_tap", "dang_lam", "{}", 10, None, None), True),
    (("thi_thu", "dang_lam", "{}", 10, 11, None), True),
    (("thi_thu", "da_xong", "{}", 10, 20, 20), True),
    (("luyen_tap", "da_xong", "{}", 10, None, 10), True),
    (("la", "dang_lam", "{}", 10, None, None), False),
    (("luyen_tap", "la", "{}", 10, None, None), False),
    (("thi_thu", "dang_lam", "{}", 10, None, None), False),
    (("luyen_tap", "dang_lam", "{}", 10, 20, None), False),
    (("thi_thu", "dang_lam", "{}", 10, 10, None), False),
    (("luyen_tap", "da_xong", "{}", 10, None, None), False),
    (("luyen_tap", "dang_lam", "{}", 10, None, 11), False),
    (("luyen_tap", "da_xong", "{}", 10, None, 9), False),
    (("thi_thu", "da_xong", "{}", 10, 20, 21), False),
    (("luyen_tap", "dang_lam", "không phải json", 10, None, None), False),
])
def test_session_constraints(store, row, ok):
    if ok:
        store.db.execute(SESSION, row)
    else:
        with pytest.raises(sqlite3.IntegrityError):
            store.db.execute(SESSION, row)


@pytest.mark.parametrize("row, ok", [
    ((1, "a", "0123", None, "", 2, None, None), True), ((1, "a", "3210", 3, "x" * 2000, 3, 5, 6), True),
    ((0, "a", "0123", None, "", 2, None, None), False), ((1, "a", "0124", None, "", 2, None, None), False),
    ((1, "a", "012", None, "", 2, None, None), False), ((1, "a", "0123", 4, "", 2, None, None), False),
    ((1, "a", "0123", -1, "", 2, None, None), False), ((1, "a", "0123", 0, "x" * 2001, 2, None, None), False),
    ((1, "a", "0123", 0, "", 1, None, None), False), ((1, "a", "0123", 0, "", 4, None, None), False),
    ((1, "a", "0123", 0, "", 2, None, 6), False),
])
def test_answer_constraints(store, row, ok):
    store.db.execute(SESSION, ("luyen_tap", "dang_lam", "{}", 10, None, None))
    if ok:
        store.db.execute(ANSWER, row)
        with pytest.raises(sqlite3.IntegrityError):
            store.db.execute(ANSWER, (2, *row[1:]))
    else:
        with pytest.raises(sqlite3.IntegrityError):
            store.db.execute(ANSWER, row)


def test_only_one_running_session_in_database(store):
    row = ("luyen_tap", "dang_lam", "{}", 10, None, None)
    store.db.execute(SESSION, row)
    with pytest.raises(sqlite3.IntegrityError):
        store.db.execute(SESSION, row)


def test_failed_write_rolls_back(store):
    with pytest.raises(sqlite3.IntegrityError):
        store.create("luyen_tap", {}, 10, None, [Answer(1, "a", "h", (0, 1, 2, 3), 2), Answer(2, "a", "h", (0, 1, 2, 3), 2)])
    assert store.all() == []
    sid = store.create("luyen_tap", {}, 10, None, [Answer(1, "a", "h", (0, 1, 2, 3), 2)])
    store.check(sid, 1, 0, "", 11)
    store.set_points(sid, 1, [0], 12)
    with pytest.raises(sqlite3.IntegrityError):
        store.set_points(sid, 1, [1, 5], 13)
    assert store.get(sid).answers[0].covered == (0,) and store.get(sid).answers[0].checked_at == 12


def test_store_grades_an_answer_once(store):
    """Kho tự chặn chấm lần hai, phòng khi hai máy chủ cùng mở một tệp."""
    sid = store.create("luyen_tap", {}, 10, None, [Answer(1, "a", "h", (0, 1, 2, 3), 2)])
    assert store.check(sid, 1, 0, "lần đầu", 11)
    assert not store.check(sid, 1, 2, "lần hai", 12)
    assert not store.save_answer(sid, 1, 2, "sửa", True)
    answer = store.get(sid).answers[0]
    assert (answer.choice, answer.explanation, answer.graded_at) == (0, "lần đầu", 11)


def test_reopening_file_keeps_data(tmp_path):
    path = tmp_path / "moi" / "a.db"
    first = SqliteStore(path)
    first.set_read("C01", 5)
    first.close()
    second = SqliteStore(path)
    assert second.lessons_read() == {"C01": 5}
    second.close()


# --- Tệp nội dung ---------------------------------------------------------------------------

TREE = '[[lecture]]\ncode = "BG01"\nfile = "a.ppt"\npages = 58\nunit = "slide"\n[[branch]]\ncode = "chung"\ntitle = "Chung"\n[[branch.topic]]\ncode = "C01"\ntitle = "Một"\n'


def item(n, **change):
    fields = {"code": f'"C01-{n:02}"', "level": str((n + 1) // 2), "prompt": '"Đề"', "answer": '"Đúng"', "explanation": '"Vì"',
              "key_points": '["a", "b"]', "source": '{ lecture = "BG01", at = "58" }', **change}
    wrong = fields.pop("wrong", "".join(f'[[question.wrong]]\ntext = "Sai {i}"\nreason = "Lý do"\n' for i in range(3)))
    return "[[question]]\n" + "".join(f"{k} = {v}\n" for k, v in fields.items() if v) + wrong


def write(folder, first=None, lesson="Bài", tree=TREE, count=8):
    for name in ("lessons", "questions", "images"):
        (folder / name).mkdir(exist_ok=True)
    (folder / "tree.toml").write_text(tree, encoding="utf-8")
    (folder / "lessons" / "C01.md").write_text(lesson, encoding="utf-8")
    text = "".join([first or item(1), *(item(n) for n in range(2, count + 1))])
    (folder / "questions" / "C01.toml").write_text(text, encoding="utf-8")
    return ContentFiles(folder)


def test_valid_content(tmp_path):
    catalog = write(tmp_path).load()
    q = catalog.question("C01-01")
    assert q.options[0].text == "Đúng" and len(q.options) == 4 and q.source.lecture == "BG01"
    assert catalog.topic("C01").lesson.text == "Bài"


@pytest.mark.parametrize("change, message", [
    ({"code": '"C02-01"'}, "mã phải có dạng"), ({"code": '"C01-02"'}, "bị trùng"), ({"level": "5"}, "mức độ"),
    ({"level": "2"}, "mỗi mức phải có 2 câu"), ({"prompt": '" "'}, "đề bài"), ({"answer": ""}, "đáp án"),
    ({"explanation": ""}, "giải thích"), ({"key_points": '["a"]'}, "ý chính"), ({"key_points": '["a","b","c","d"]'}, "ý chính"),
    ({"key_points": '["a"," "]'}, "ý chính"), ({"answer": '"sai 1"'}, "giống nhau"), ({"la": "1"}, "trường lạ"),
    ({"wrong": '[[question.wrong]]\ntext = "Sai"\nreason = "x"\n'}, "3 phương án sai"),
    ({"wrong": "".join(f'[[question.wrong]]\ntext = "S{i}"\nreason = ""\n' for i in range(3))}, "thiếu chữ hoặc lý do"),
    ({"source": '{ lecture = "BG99", at = "1" }'}, "không có bài giảng"), ({"source": '{ lecture = "BG01", at = "59" }'}, "chỉ có 58"),
    ({"source": '{ lecture = "BG01", at = "0" }'}, "chỉ có 58"), ({"source": '{ lecture = "BG01", at = "đầu" }'}, "chỉ có 58"),
    ({"source": '{ file = "a.py" }'}, "nguồn phải là"), ({"source": '{ file = "a.py", contains = " " }'}, "thiếu đoạn"),
    ({"source": ""}, "nguồn phải là"), ({"source": "{ outside = false }"}, "nguồn phải là"),
])
def test_bad_question_is_reported(tmp_path, change, message):
    with pytest.raises(ContentError) as error:
        write(tmp_path, item(1, **change)).load()
    assert message in str(error.value)


@pytest.mark.parametrize("change, message", [
    ({"count": 7}, "mỗi mức phải có"), ({"lesson": "  "}, "Thiếu bài lý thuyết"), ({"lesson": "![a](images/x.svg)"}, "thiếu hình"),
    ({"tree": ""}, "không có nhánh"), ({"tree": "x = ["}, "tree.toml"), ({"first": "[[question"}, "C01.toml"),
])
def test_bad_files_are_reported(tmp_path, change, message):
    with pytest.raises(ContentError) as error:
        write(tmp_path, **change).load()
    assert message in str(error.value)


def test_outside_source_is_allowed(tmp_path):
    assert write(tmp_path, item(1, source="{ outside = true }")).load().question("C01-01").source.outside


def test_stale_sources(tmp_path):
    (tmp_path / "ma.py").write_text("def f():\r\n    pass\n", encoding="utf-8", newline="")
    for contains, count in ((r"def f():\n    pass", 0), ("def g()", 1)):
        folder = tmp_path / f"n{count}"
        folder.mkdir()
        catalog = write(folder, item(1, source=f'{{ file = "ma.py", contains = "{contains}" }}')).load()
        assert len(stale_sources(catalog, tmp_path)) == count
    assert "không có tệp" in stale_sources(catalog, tmp_path / "n1")[0]


# --- Markdown -----------------------------------------------------------------------------------

@pytest.mark.parametrize("text, html", [
    ("", ""), ("một\nhai", "<p>một hai</p>"), ("một\n\nhai", "<p>một</p>\n<p>hai</p>"),
    ("- a\n- b\n  tiếp", "<ul><li>a</li><li>b tiếp</li></ul>"), ("1. a\n2. b", "<ol><li>a</li><li>b</li></ol>"),
    ("| a | b |\n| --- | :-: |\n| `x\\|y` | z |", "<table><thead><tr><th>a</th><th>b</th></tr></thead><tbody><tr><td><code>x|y</code></td><td>z</td></tr></tbody></table>"),
    ("```python\nif a < b:\n\n    # **x**\n```", '<pre><code class="language-python">if a &lt; b:\n\n    # **x**</code></pre>'),
    ("```\nchưa đóng", '<pre><code class="language-text">chưa đóng</code></pre>'),
    ("> chú ý\n> - a", "<blockquote><p>chú ý</p>\n<ul><li>a</li></ul></blockquote>"),
    ("**đậm `a*b*c`** *nghiêng* 2*3*4", "<p><strong>đậm <code>a*b*c</code></strong> <em>nghiêng</em> 2*3*4</p>"),
    ("`` `x` ``", "<p><code>`x`</code></p>"), ("### Nhỏ", "<h3>Nhỏ</h3>"), ("#không phải", "<p>#không phải</p>"),
    ("[bài](#/ly-thuyet/C01)", '<p><a href="#/ly-thuyet/C01">bài</a></p>'), ("`List<T>`", "<p><code>List&lt;T&gt;</code></p>"),
])
def test_markdown(text, html):
    assert render(text)[0] == html


@pytest.mark.parametrize("text", [
    "<script>alert(1)</script>", "[x](javascript:alert(1))", "![x](https://la/a.png)", "**<img src=x onerror=1>**",
    "`<script>`", "```\n</code><script>\n```", "| <script> |", "## <script>", '[x](https://a"onclick=1)', '![" onerror="1](images/a.svg)',
])
def test_markdown_is_safe(text):
    html = render(text)[0]
    assert "<script" not in html and "<img src=x" not in html and "href=\"javascript" not in html
    assert '"onclick' not in html and '" onerror' not in html


def test_headings_make_toc():
    html, toc = render("## Một `a`\nchữ\n## Hai")
    assert toc == [{"id": "muc-1", "title": "Một a"}, {"id": "muc-2", "title": "Hai"}] and 'id="muc-2"' in html


def test_excerpt_skips_code_and_cuts():
    assert excerpt("Đoạn `C#` sau:\n\n```csharp\nint x;\n```\nin gì?") == "Đoạn C# sau: in gì?"
    assert len(excerpt("a" * 141)) == 140 and excerpt("a" * 140) == "a" * 140
    assert plain("**a** [b](#/x)") == "a b"


# --- Tệp lịch sử bị chương trình khác giữ -----------------------------------------------------

@pytest.mark.parametrize("held", ["ghi", "doc"])
def test_locked_file_is_reported_and_writing_works_again(tmp_path, held):
    """Bị giữ để ghi thì hỏng ở BEGIN, bị giữ để đọc thì hỏng ở COMMIT. Cả hai không được để lại giao dịch mở."""
    store = SqliteStore(tmp_path / "a.db")
    store.set_read("C01", 5)
    store.db.execute("PRAGMA busy_timeout = 50")
    other = sqlite3.connect(tmp_path / "a.db", isolation_level=None)
    other.execute("BEGIN IMMEDIATE" if held == "ghi" else "BEGIN")
    other.execute("SELECT * FROM BAI_DA_DOC").fetchall()
    with pytest.raises(StoreError, match="Chưa ghi được"):
        store.set_read("C02", 6)
    assert not store.db.in_transaction and store.lessons_read() == {"C01": 5}
    other.execute("ROLLBACK")
    other.close()
    store.set_read("C02", 7)
    assert store.lessons_read() == {"C01": 5, "C02": 7}
    store.close()


def test_file_missing_one_table_is_refused(tmp_path):
    first = SqliteStore(tmp_path / "a.db")
    first.db.execute("DROP TABLE BAI_DA_DOC")
    first.close()
    with pytest.raises(StoreError, match="không phải tệp lịch sử"):
        SqliteStore(tmp_path / "a.db")
