# Bước 2b · Thiết kế hệ thống ôn tập

Đầu vào là [phân tích](02-phan-tich.md). Tài liệu này là căn cứ để viết mã ở bước 3.

## 1. Quyết định chung

| Vấn đề | Quyết định | Lý do và cái giá phải trả |
| --- | --- | --- |
| Vị trí | Thư mục `on-tap/`, không import gì từ `src/` | Hỏng trang ôn tập không ảnh hưởng bài tập lớn |
| Chạy | `python on-tap/server.py`, mở `http://127.0.0.1:8100/` | Chỉ nghe trên máy cá nhân. Cần Python 3.11 trở lên vì dùng `tomllib` có sẵn. |
| Nội dung | Tệp văn bản trong `on-tap/content/`, đưa lên git | Sửa câu hỏi bằng trình soạn thảo, xem được lịch sử sửa. Đổi lại không có màn hình soạn câu. |
| Tiến độ | SQLite `on-tap/data/on-tap.db`, không đưa lên git | Tách khỏi nội dung, nên cập nhật câu hỏi không làm mất lịch sử. Muốn sao lưu thì chép tệp này. |
| Tình trạng câu, điểm, mức thành thạo | Tính lại từ lịch sử mỗi lần đọc, không lưu thành cột | Không bao giờ lệch với lịch sử. Với 296 câu, việc tính lại rất nhẹ. |
| Ngôn ngữ trong câu hỏi | Nhánh Chung dùng C#, nhánh BTL dùng Python | Đúng với bài giảng và với mã của nhóm. Mã C# được biên dịch khi soạn, trang ôn tập không cần C# để chạy. |
| Giao diện | HTML, CSS, JS thuần, một trang, điều hướng bằng `#/` | Không cần bước build, không cần mạng |

## 2. Kiến trúc

```mermaid
flowchart TB
    WEB["web/ · giao diện"] -->|"HTTP JSON"| HTTP["http_server.py"]
    HTTP --> APP["app.py · gốc ghép nối"]
    APP --> SVC["services/ · nghiệp vụ"]
    APP --> DATA["data/ · SQLite, tệp nội dung"]
    SVC --> DOM["domain/ · quy tắc thuần"]
    DATA --> DOM
```

```text
on-tap/
  server.py                 Điểm chạy
  ontap/
    domain/                 Quy tắc thuần, không SQL, không đọc tệp
      errors.py             Cây ngoại lệ kèm mã HTTP
      content.py            Question, Topic, Lesson, Catalog
      session.py            Session, Answer
      mastery.py            Tình trạng câu, mức thành thạo
      modes.py              SessionMode, PracticeMode, ExamMode
      picking.py            Chọn câu cho phiên
      ports.py              SessionStore, ContentSource, Clock (lớp trừu tượng)
    data/
      content_files.py      Đọc và kiểm tra tệp nội dung
      sqlite_store.py       Cài SessionStore
      schema.sql
    services/
      study.py              Lý thuyết, tổng quan
      practice.py           Tạo phiên, trả lời, kiểm tra, nộp, đối chiếu
      history.py            Lịch sử theo lần và theo câu
      markdown.py           Đổi Markdown rút gọn sang HTML an toàn
    http_server.py          Định tuyến, JSON, tệp tĩnh
    app.py                  Ghép nối phụ thuộc
  content/
    tree.toml               Cây nhánh, chủ đề, danh sách 16 bài giảng
    lessons/C01.md …        37 bài
    questions/C01.toml …    37 tệp, mỗi tệp 8 câu
    images/                 Sơ đồ SVG dùng trong bài
  web/                      Giao diện, máy chủ phục vụ nguyên tệp, không cần build
    index.html, style.css, icon.svg, fonts/
    js/app.js               Điều hướng theo phần sau dấu #
    js/api.js, dom.js       Gọi máy chủ; tạo phần tử, tô màu mã, hộp hỏi
    js/start.js             Tạo phiên, hỏi khi đang có phiên dở
    js/overview.js, study.js, setup.js, history.js   Một tệp cho mỗi nhóm màn hình
    js/session.js, results.js                        Đang làm và kết quả
    js/question.js, sheet.js, saver.js               Câu hỏi, phiếu trả lời, tự lưu và thử lại
  tools/check_content.py    Kiểm tra nội dung và chạy mã C#, chỉ dùng khi soạn
  tests/
  data/                     Tạo khi chạy
```

Services chỉ biết lớp trừu tượng trong `ports.py`. Nhờ vậy kiểm thử được bằng kho trong bộ nhớ và đồng hồ giả. Đây cũng là cách bài tập lớn đang làm, nên đọc mã trang này là một lần ôn thêm.

## 3. Biểu đồ lớp

```mermaid
classDiagram
    direction LR
    class Topic {
        +code
        +branch
        +title
    }
    class Lesson {
        +sections
    }
    class Question {
        +code
        +level
        +prompt
        +options
        +explanation
        +key_points
        +source
        +expect
        +fingerprint()
    }
    class Option {
        +text
        +reason
    }
    class SessionMode {
        <<abstract>>
        +deadline(start, minutes)*
        +can_edit(session, answer)*
        +can_check(session, answer)*
        +grades_blank()*
        +can_reveal(answer)
        +closing_time(session, now)
        +expired(session, now)
    }
    class PracticeMode
    class ExamMode
    class Session {
        +id
        +started_at
        +deadline
        +finished_at
    }
    class Answer {
        +order
        +option_order
        +choice
        +explanation
        +graded_at
        +covered_points
        +is_correct()
    }
    class QuestionHistory {
        +status()
        +wrong_count()
        +often_wrong()
    }
    class MasteryLevel {
        +of(statuses)
    }
    class SessionStore {
        <<interface>>
    }
    class SqliteStore
    class PracticeService
    Topic "1" *-- "1" Lesson
    Topic "1" *-- "8" Question
    Question "1" *-- "4" Option
    Session "1" *-- "1..*" Answer
    Answer "0..*" --> "1" Question : mã câu
    Session --> SessionMode
    SessionMode <|-- PracticeMode
    SessionMode <|-- ExamMode
    QuestionHistory "1" o-- "0..*" Answer
    MasteryLevel ..> QuestionHistory
    SessionStore <|.. SqliteStore
    PracticeService --> SessionStore
    PracticeService ..> SessionMode
```

`SessionMode` là chỗ duy nhất hai chế độ khác nhau. Service không hỏi "đang là chế độ nào", nên thêm chế độ mới chỉ cần thêm một lớp con.

## 4. Cơ sở dữ liệu

Bốn bảng và một view. Nội dung câu hỏi không nằm trong CSDL, chỉ lưu mã câu.

```mermaid
erDiagram
    PHIEN_LAM ||--|{ CAU_TRA_LOI : gom
    CAU_TRA_LOI ||--o{ Y_DA_DAT : "da neu duoc"
    PHIEN_LAM |o--o{ PHIEN_LAM : "lam lai tu"
    PHIEN_LAM {
        integer id PK
        text che_do
        text trang_thai
        text bo_loc
        integer phien_goc FK
        integer bat_dau
        integer han_nop
        integer ket_thuc
    }
    CAU_TRA_LOI {
        integer phien PK,FK
        integer thu_tu PK
        text ma_cau
        text ban_cau
        text thu_tu_pa
        integer lua_chon
        text giai_thich
        integer danh_dau
        integer so_y
        integer cham_luc
        integer doi_chieu_luc
    }
    Y_DA_DAT {
        integer phien PK,FK
        integer thu_tu PK,FK
        integer y PK
    }
    BAI_DA_DOC {
        text ma_chu_de PK
        integer doc_luc
    }
```

```sql
CREATE TABLE PHIEN_LAM (
    id         INTEGER PRIMARY KEY,
    che_do     TEXT NOT NULL CHECK (che_do IN ('luyen_tap', 'thi_thu')),
    trang_thai TEXT NOT NULL DEFAULT 'dang_lam' CHECK (trang_thai IN ('dang_lam', 'da_xong')),
    bo_loc     TEXT NOT NULL CHECK (json_valid(bo_loc)),
    phien_goc  INTEGER REFERENCES PHIEN_LAM(id),
    bat_dau    INTEGER NOT NULL,
    han_nop    INTEGER,
    ket_thuc   INTEGER,
    CHECK ((che_do = 'thi_thu') = (han_nop IS NOT NULL)),
    CHECK ((trang_thai = 'da_xong') = (ket_thuc IS NOT NULL)),
    CHECK (han_nop IS NULL OR han_nop > bat_dau),
    CHECK (ket_thuc IS NULL OR ket_thuc >= bat_dau),
    CHECK (ket_thuc IS NULL OR han_nop IS NULL OR ket_thuc <= han_nop)
);

-- QT-OT-04: tối đa một phiên đang làm.
CREATE UNIQUE INDEX MOT_PHIEN_DANG_LAM ON PHIEN_LAM(trang_thai) WHERE trang_thai = 'dang_lam';

CREATE TABLE CAU_TRA_LOI (
    phien         INTEGER NOT NULL REFERENCES PHIEN_LAM(id),
    thu_tu        INTEGER NOT NULL CHECK (thu_tu >= 1),
    ma_cau        TEXT NOT NULL,
    ban_cau       TEXT NOT NULL,
    thu_tu_pa     TEXT NOT NULL CHECK (length(thu_tu_pa) = 4 AND thu_tu_pa GLOB '[0-3][0-3][0-3][0-3]'),
    lua_chon      INTEGER CHECK (lua_chon BETWEEN 0 AND 3),
    giai_thich    TEXT NOT NULL DEFAULT '' CHECK (length(giai_thich) <= 2000),
    danh_dau      INTEGER NOT NULL DEFAULT 0 CHECK (danh_dau IN (0, 1)),
    so_y          INTEGER NOT NULL CHECK (so_y BETWEEN 2 AND 3),
    cham_luc      INTEGER,
    doi_chieu_luc INTEGER,
    PRIMARY KEY (phien, thu_tu),
    UNIQUE (phien, ma_cau),
    CHECK (doi_chieu_luc IS NULL OR cham_luc IS NOT NULL)
);
CREATE INDEX CAU_TRA_LOI_THEO_MA ON CAU_TRA_LOI(ma_cau, cham_luc);

CREATE TABLE Y_DA_DAT (
    phien  INTEGER NOT NULL,
    thu_tu INTEGER NOT NULL,
    y      INTEGER NOT NULL CHECK (y BETWEEN 0 AND 2),
    PRIMARY KEY (phien, thu_tu, y),
    FOREIGN KEY (phien, thu_tu) REFERENCES CAU_TRA_LOI(phien, thu_tu)
);

CREATE TABLE BAI_DA_DOC (
    ma_chu_de TEXT PRIMARY KEY,
    doc_luc   INTEGER NOT NULL
);

-- Mỗi dòng là một lần câu được chấm. Đúng hay sai được suy ra, không lưu.
CREATE VIEW KET_QUA_CAU AS
SELECT c.phien, c.thu_tu, c.ma_cau, c.ban_cau, c.lua_chon, c.cham_luc,
       (c.lua_chon IS 0) AS dung,
       CASE WHEN c.doi_chieu_luc IS NULL THEN NULL
            ELSE (SELECT count(*) FROM Y_DA_DAT y WHERE y.phien = c.phien AND y.thu_tu = c.thu_tu) = c.so_y
       END AS du_y
FROM CAU_TRA_LOI c
WHERE c.cham_luc IS NOT NULL;
```

| Điểm cần chú ý | Giải thích |
| --- | --- |
| `lua_chon` | Số thứ tự phương án trong tệp nội dung. Phương án đúng luôn là 0. Số này không bao giờ gửi ra giao diện trước khi chấm. |
| `thu_tu_pa` | Thứ tự đã trộn. `2031` nghĩa là A hiển thị phương án 2, B là phương án 0, C là 3, D là 1. Giao diện chỉ gửi A, B, C, D. |
| `ban_cau` | Dấu vân tay nội dung câu lúc làm. Khác với dấu hiện tại thì hiện ghi chú của QT-OT-12. |
| `phien_goc` | Phiên làm lại trỏ về phiên trước để so hai kết quả |
| Thời gian | Lưu số giây Unix. Giao diện đổi sang giờ địa phương. |
| Giới hạn của CSDL | `CHECK` trên `thu_tu_pa` chỉ kiểm tra dạng. Việc bốn số khác nhau do lớp `Answer` bảo đảm. |

## 5. Vòng đời phiên

```mermaid
stateDiagram-v2
    [*] --> DangLam : tạo phiên
    DangLam --> DangLam : lưu đáp án, giải thích, đánh dấu
    DangLam --> DangLam : kiểm tra một câu [luyện tập]
    DangLam --> DaXong : kết thúc hoặc nộp bài
    DangLam --> DaXong : tới hạn nộp [thi thử]
    DaXong --> DaXong : đối chiếu ý chính
    DaXong --> [*]
```

| Thao tác | Luyện tập, câu chưa kiểm tra | Luyện tập, câu đã kiểm tra | Thi thử, trước hạn | Phiên đã xong |
| --- | --- | --- | --- | --- |
| Chọn đáp án, viết giải thích | Được | 409 | Được | 409 |
| Đánh dấu câu | Được | Được | Được | 409 |
| Kiểm tra câu | Được, cần có đáp án | 409 | 409 | 409 |
| Xem đáp án | Không gửi | Được | Không gửi | Được với câu đã chấm |
| Đối chiếu ý chính | 409 | Được | 409 | Được với câu đã chấm |

## 6. Luồng kiểm tra một câu khi luyện tập

```mermaid
sequenceDiagram
    actor N as Người học
    participant W as Giao diện
    participant H as HTTP
    participant P as PracticeService
    participant M as PracticeMode
    participant S as SessionStore
    N->>W: Chọn B, viết giải thích, bấm Kiểm tra
    W->>H: POST /api/sessions/12/answers/3/check
    H->>P: check(12, 3, "B", giải thích)
    P->>S: đọc phiên và câu
    P->>M: can_check(phiên, câu)
    alt câu đã khóa
        M-->>P: không
        P-->>H: StateConflict 409
    else được kiểm tra
        P->>S: ghi đáp án và lúc chấm trong một giao dịch
        P->>S: đọc các lần làm trước của câu
        P-->>H: đáp án, lý do, ý chính, nguồn, lịch sử câu
        H-->>W: 200
        W-->>N: Hiện đúng hoặc sai, ý chính để đối chiếu
    end
```

## 7. Chọn câu cho phiên

**Luyện tập.** Lọc theo chủ đề, mức độ, tình trạng. Xếp nhóm ưu tiên `Sai` → `Chưa làm` → `Đang ôn` → `Đã nắm`. Trong nhóm `Sai`, câu sai nhiều lần đứng trước. Các câu ngang nhau thì trộn ngẫu nhiên. Lấy đủ số câu yêu cầu. Thứ tự hiển thị đi từ mức 1 đến mức 4.

**Thi thử.** Chia số câu cho các nhánh đã chọn, chênh nhau không quá 1 câu. Phần dư của nhánh thiếu câu chuyển sang nhánh còn câu. Trong mỗi nhánh lấy lần lượt từng chủ đề để không dồn vào một chủ đề. Trộn thứ tự cả đề. Tình trạng câu không ảnh hưởng, để điểm phản ánh đúng sức.

**Giới hạn.** Số câu từ 1 đến số câu phù hợp, tối đa 100. Thời gian thi thử từ 1 đến 180 phút. Giá trị điền sẵn là 30 câu, 45 phút. Đây là con số tạm vì chưa biết đề thật.

## 8. API

Mọi phản hồi là JSON. Lỗi có dạng `{"error": "câu tiếng Việt", "field": "tên trường nếu có"}`.

| Phương thức và đường dẫn | Việc | Lỗi chính |
| --- | --- | --- |
| `GET /api/overview` | Mức thành thạo theo nhánh, chủ đề, mức độ. Số câu cần ôn. Phiên đang dở. Gợi ý. | |
| `GET /api/topics/{mã}` | Bài lý thuyết đã đổi sang HTML, mục lục, tình trạng câu của chủ đề | 404 |
| `PUT /api/topics/{mã}/read` | Đánh dấu hoặc bỏ dấu đã đọc: `{"read": true}` | 400, 404 |
| `GET /api/pool?topics=&levels=&status=` | Đếm số câu phù hợp bộ lọc. `topics`, `levels` nhận nhiều giá trị cách nhau bằng dấu phẩy, để trống là lấy tất cả. | 400 |
| `POST /api/sessions` | Tạo phiên: `mode`, `topics`, `levels`, `status`, `count`, `minutes` | 400, 409 kèm `open_session` |
| `GET /api/sessions` | Danh sách phiên, mới trước, kèm số câu đúng và điểm | |
| `GET /api/sessions/{id}` | Một phiên và các câu. Che đáp án theo QT-OT-06. | 404 |
| `PUT /api/sessions/{id}/answers/{n}` | Lưu `choice`, `explanation`, `flagged` | 400, 404, 409 |
| `POST /api/sessions/{id}/answers/{n}/check` | Kiểm tra câu khi luyện tập | 400, 409 |
| `PUT /api/sessions/{id}/answers/{n}/points` | Đối chiếu: `{"covered": [0, 2]}` | 400, 409 |
| `POST /api/sessions/{id}/finish` | Kết thúc hoặc nộp bài. Gọi lại lần hai trả cùng kết quả. | 404 |
| `POST /api/sessions/{id}/retry` | Phiên luyện tập mới từ phiên cũ: `{"only_wrong": true}` | 400, 409 |
| `GET /api/questions?topics=&levels=&status=` | Bảng câu với lần gần nhất, số lần đúng, số lần sai | 400 |
| `GET /api/questions/{mã}` | Mọi lần đã làm của một câu. Chỉ kèm đáp án khi câu đã được chấm ít nhất một lần và không nằm trong phiên đang dở. | 404 |

`mode` nhận `luyen_tap` hoặc `thi_thu`. `status` nhận `tat_ca`, `can_on`, `hay_sai`, `chua_lam`, `sai`, `dang_on` hoặc `da_nam`.

Lỗi chung cho mọi đường dẫn: 403 khi yêu cầu đến từ trang khác, 405 khi sai phương thức, 413 khi thân quá lớn, 415 khi thân không phải JSON.

**An toàn.** Máy chủ chỉ nghe `127.0.0.1`. Khi dừng, máy chủ chờ yêu cầu đang chạy xong rồi mới đóng CSDL. Không ghi được tệp lịch sử thì trả 503 để giao diện giữ bài và thử lại. Tệp `--db` của chương trình khác bị từ chối, không thêm gì vào đó. Yêu cầu ghi phải có `Content-Type: application/json` và tiêu đề `Host` là địa chỉ máy, để trang web khác không ghi vào được. Thân yêu cầu tối đa 64 KB. Phần người học viết luôn được hiện dưới dạng chữ, không chạy như HTML.

## 9. Định dạng nội dung

Hai câu mẫu dưới đây để bạn duyệt văn phong và độ sâu.

**Câu mẫu của nhánh BTL**, trong `content/questions/M05.toml`:

````toml
[[question]]
code = "M05-05"
level = 3
prompt = """
Một bản ghi đang `Chờ duyệt`. Chính người lập gọi `decide` với quyết định `Từ chối` và không nhập lý do.
Lớp duyệt có `creators` trả về người lập. Lỗi nào được báo?

```python
def decide(self, actor, record_id, decision, reason=None):
    record = self.load(record_id)
    self.check_scope(actor, record)
    allowed(actor.id not in self.creators(record), self.self_approval_message)
    approve = decision == APPROVED
    rule(approve or not self.reject_needs_reason or reason, self.reason_message)
    rule(record[self.status_field] == self.pending_status, self.stale_message)
```
"""
answer = "`PermissionDenied` (403): người lập không được tự duyệt"
explanation = """
`decide` kiểm tra theo thứ tự cố định. Bước cấm tự duyệt đứng trước bước đòi lý do, nên lỗi quyền được báo trước.
Các bước phía sau không chạy nữa.
"""
key_points = [
  "Template Method cố định thứ tự kiểm tra ở lớp cha",
  "Kiểm tra người lập đứng trước kiểm tra lý do",
  "`allowed` báo 403, `rule` báo 409",
]
source = { file = "src/shared/approval.py", contains = "allowed(actor.id not in self.creators(record)" }

[[question.wrong]]
text = "`BusinessRuleViolation` (409): cần lý do từ chối"
reason = "Lỗi này có thật nhưng nằm ở bước sau. Nó chỉ xảy ra khi người từ chối không phải người lập."

[[question.wrong]]
text = "`ValidationError` (400): thiếu trường bắt buộc"
reason = "`decide` không gọi `valid`. Lý do là điều kiện nghiệp vụ, không phải lỗi định dạng."

[[question.wrong]]
text = "Không có lỗi, vì từ chối thì không cần kiểm tra người lập"
reason = "Bước cấm tự duyệt chạy cho cả duyệt lẫn từ chối."
````

**Câu mẫu của nhánh Chung**, trong `content/questions/C08.toml`:

````toml
[[question]]
code = "C08-06"
level = 3
prompt = """
Đoạn C# sau in ra gì?

```csharp
class Nguoi {
    public virtual string Ten() { return "Nguoi"; }
    public string Vai() { return "chung"; }
}
class SinhVien : Nguoi {
    public override string Ten() { return "SinhVien"; }
    public new string Vai() { return "hoc"; }
}
// Main
Nguoi n = new SinhVien();
Console.WriteLine(n.Ten() + ", " + n.Vai());
```
"""
expect = "SinhVien, chung"
answer = "`SinhVien, chung`"
explanation = """
`Ten` là `virtual` và được `override`, nên chương trình chọn bản theo đối tượng thật lúc chạy.
`Vai` chỉ bị che bằng `new`, nên trình biên dịch chọn bản theo kiểu khai báo của biến là `Nguoi`.
"""
key_points = [
  "`override` đi với liên kết động, xét kiểu thật của đối tượng",
  "`new` che phương thức, xét kiểu khai báo của biến",
]
source = { lecture = "BG04", at = "9–14" }

[[question.wrong]]
text = "`SinhVien, hoc`"
reason = "Đúng nếu biến được khai báo kiểu `SinhVien`. Ở đây biến có kiểu `Nguoi`."

[[question.wrong]]
text = "`Nguoi, chung`"
reason = "Bỏ qua `override`. Kết quả này chỉ có khi `Ten` cũng bị che bằng `new`."

[[question.wrong]]
text = "`Nguoi, hoc`"
reason = "Đảo ngược vai trò của `override` và `new`."
````

Trường `expect` chứa kết quả in ra, hoặc mã lỗi biên dịch như `CS0144`. Phần sau dòng `// Main` được đặt vào hàm `Main` khi biên dịch.

Bài lý thuyết là tệp Markdown rút gọn: tiêu đề `##`, đoạn, danh sách, bảng, mã, chữ đậm, hình SVG. Khung mỗi bài: ý chính trong 2–3 câu, các mục nhỏ kèm mã, "Trong bài của nhóm" (với nhánh Chung), "Dễ nhầm".

**Kiểm tra tự động khi nạp nội dung**

| Kiểm tra | Mục đích |
| --- | --- |
| Đủ 37 chủ đề, mỗi chủ đề 8 câu, mỗi mức 2 câu | Đúng cây nội dung |
| Mã câu không trùng, 4 phương án khác nhau, đủ lý do, 2–3 ý chính | QT-OT-01 |
| Nhánh BTL: tệp nguồn tồn tại và chứa đoạn đã ghi | QT-OT-02. Phát hiện mã đổi làm câu hỏi lỗi thời. |
| Nhánh Chung: ký hiệu bài giảng có trong danh sách, số slide không vượt quá số slide của tệp | QT-OT-02. Tệp bài giảng nằm ngoài kho mã nên không kiểm tra chữ bên trong. |
| Mã C# có `expect` biên dịch và in đúng kết quả đã ghi | QT-OT-13. Chạy riêng bằng `tools/check_content.py`. |
| Phương án đúng dài nhất ở không quá 40% số câu | Tránh đoán đáp án theo độ dài |

Máy chủ dừng và báo tệp, mã câu bị lỗi nếu cấu trúc sai, tức hai dòng đầu hoặc ký hiệu bài giảng. Các kiểm tra còn lại chỉ chạy khi soạn nội dung.

## 10. Giao diện

**Ý tưởng.** Lấy hình ảnh phiếu trả lời trắc nghiệm giấy: ô tròn A B C D, tô bằng bút chì. Phiếu là thành phần xuất hiện xuyên suốt: bản đồ câu trong phiên, lịch sử của câu, mức độ khó. Phần còn lại giữ yên tĩnh để đọc lâu.

| Token | Giá trị | Dùng cho |
| --- | --- | --- |
| Nền | `#F5F7FA` | Nền trang |
| Giấy | `#FFFFFF` | Vùng đọc và làm bài |
| Chì | `#23272F` | Chữ chính, ô đã tô |
| Mực phiếu | `#2450A6` | Đường kẻ phiếu, liên kết, nút chính |
| Đúng | `#1B7A48` | Luôn đi kèm dấu ✓ |
| Sai | `#B4282D` | Luôn đi kèm dấu ✗ |
| Đang ôn | `#8A5A00` | Nhãn cần ôn |
| Chữ | IBM Plex Sans, dùng lại tệp phông có sẵn của nhóm, chép vào `on-tap/web/fonts/` | Toàn trang |
| Chữ mã | Cascadia Mono, Consolas | Đoạn mã |

Đoạn văn rộng tối đa khoảng 70 ký tự. Có chế độ tối theo cài đặt máy. Dùng được bằng bàn phím: phím `A`–`D` hoặc `1`–`4` chọn đáp án, `Enter` kiểm tra hoặc sang câu sau, `F` đánh dấu. Trong ô viết giải thích, `Enter` xuống dòng còn `Ctrl+Enter` mới kiểm tra.

**Tự lưu.** Đáp án lưu ngay, phần viết lưu sau 0,6 giây ngừng gõ và khi rời trang. Mất kết nối thì giữ thay đổi và thử lại mỗi 5 giây. Còn thay đổi chưa lưu thì không cho nộp bài, và trang hỏi lại trước khi đóng nếu lần lưu gần nhất hỏng. Phần chờ chỉ được lấy ra đúng lúc gửi, để lần thử lại không đè chữ cũ lên chữ mới. Khi kiểm tra, phần giải thích chỉ gửi nếu đã gõ ở chính thẻ đó.

**Phiếu trả lời.** Khi làm bài, mỗi câu là một dòng bốn ô A B C D, ô đã chọn được tô chì. Ở Tổng quan, mỗi chủ đề là một dòng 8 ô xếp theo 4 mức độ, mỗi ô mở lịch sử của câu đó. Vạch đậm ở mép trái nghĩa là đã đọc bài.

**Điểm khác với bản phác.** Thi thử không hiện tên chủ đề vì đó là gợi ý. Bảng nhánh × mức độ được gộp vào dòng cuối của phiếu. Lịch sử một câu có trang riêng `#/lich-su/M05-05`.

### Các màn hình

| Đường dẫn | Màn hình | Use case |
| --- | --- | --- |
| `#/` | Tổng quan | UC-7, UC-3 |
| `#/ly-thuyet`, `#/ly-thuyet/M05` | Cây chủ đề, bài lý thuyết | UC-1 |
| `#/bai-tap` | Chọn bài: luyện tập hoặc thi thử | UC-2, UC-4 |
| `#/phien/12` | Đang làm, hoặc kết quả nếu đã xong | UC-2, UC-4, UC-5 |
| `#/lich-su` | Theo lần làm, theo câu | UC-6 |

**Tổng quan**

```text
┌ Tổng quan   Lý thuyết   Bài tập   Lịch sử ───────────────────────────┐
│ Đang làm dở: Luyện tập · 7/20 câu                    [Làm tiếp]      │
│ 23 câu cần ôn, trong đó 4 câu hay sai            [Làm lại câu cần ôn]│
│                                                                      │
│ Mức thành thạo        Nhận biết  Thông hiểu  Vận dụng  Vận dụng cao  │
│ Chung                   25/34      17/34       8/34       3/34       │
│ BTL · Mã nguồn           9/20       4/20       1/20       0/20       │
│ BTL · Phân tích, TK      0/20       0/20       0/20       0/20       │
│                                                                      │
│ Chủ đề          Đã đọc   Đã nắm / Đang ôn / Sai / Chưa làm    Mức    │
│ C01 Lớp, đối tượng ✓     ●●●●●●○○                             Khá    │
└──────────────────────────────────────────────────────────────────────┘
```

**Bài lý thuyết**

```text
┌ Cây chủ đề ─────┬ M05 · Template Method: khung duyệt ────┬ Trong bài ┐
│ 1 Chung         │ Ý chính …                              │ Khung cố  │
│ 2 BTL của nhóm  │ ```python … ```                        │  định     │
│  2a Mã nguồn    │ Nguồn: src/shared/approval.py          │ Bước móc  │
│   M05 ◀         │                                        │ Dễ nhầm   │
│  2b Phân tích…  │ [Đánh dấu đã đọc] [Làm 8 câu chủ đề này]│           │
└─────────────────┴────────────────────────────────────────┴───────────┘
```

**Đang làm bài** (luyện tập, sau khi kiểm tra)

```text
┌ Luyện tập · câu 3/20 ───────────────────────────┬ Phiếu trả lời ─────┐
│ M05-05 · Vận dụng                    [⚑ Đánh dấu]│  1 ✓  2 ✗  3 ✗  4  │
│ Chính người lập gọi decide với … Lỗi nào?       │  5    6    7    8  │
│ ✗ (A) BusinessRuleViolation (409)   bạn chọn    │                    │
│       Lỗi này có thật nhưng nằm ở bước sau…     │ Các lần trước      │
│ ✓ (B) PermissionDenied (403)                    │  12/12 ✗  18/12 ✓  │
│       decide kiểm tra theo thứ tự cố định…      │                    │
│ Bạn viết: "vì thiếu lý do nên báo lỗi"          │ [Kết thúc]         │
│ Bạn đã nêu được ý nào?                          │                    │
│  ☐ Template Method cố định thứ tự kiểm tra      │                    │
│  ☐ Kiểm tra người lập đứng trước lý do          │                    │
│ Nguồn: src/shared/approval.py · [Đọc lại bài M05]│                    │
│                                   [Câu tiếp theo]│                    │
└─────────────────────────────────────────────────┴────────────────────┘
```

Khi thi thử, cột phải có đồng hồ đếm ngược và nút "Nộp bài". Đáp án và các lần trước không hiện cho đến khi nộp.

**Lịch sử theo câu**

```text
│ Lọc: [Nhánh ▾] [Chủ đề ▾] [Mức độ ▾] [Tình trạng: Sai ▾]   12 câu    │
│ M05-05  Chính người lập gọi decide…   Vận dụng   ✗ ✓ ✗   Sai         │
│ C14-03  Quan hệ giữa HoaDon và…       Thông hiểu ✗ ✗ ✗   Sai · Hay sai│
```

Trên điện thoại, cột phải chuyển thành thanh mở được ở cuối màn hình. Cây chủ đề thành danh sách chọn.

## 11. Kiểm thử

| Nhóm | Nội dung chính |
| --- | --- |
| Miền | Bảng chuỗi kết quả của QT-OT-09. Biên 0%, dưới 50%, đúng 50%, dưới 80%, đúng 80%, 100%. Lần sai thứ 2 và thứ 3. Làm tròn điểm. |
| Chọn câu | 0 câu, 1 câu, đúng bằng số có, nhiều hơn số có. Chia dư cho 1, 2, 3 nhánh. Không trùng câu. |
| Phiên | Mọi ô trong bảng mục 5. Trước hạn 1 giây, đúng hạn, sau hạn. Nộp hai lần. Hai yêu cầu tạo phiên cùng lúc. |
| Che đáp án | Quét toàn bộ JSON của phiên chưa chấm, không có giải thích, lý do, ý chính hay số thứ tự phương án |
| CSDL | Từng ràng buộc `CHECK`, `UNIQUE`, khóa ngoại. Mở lại máy chủ vẫn còn phiên dở. |
| HTTP | Sai JSON, sai kiểu, thân quá lớn, `Host` lạ, đường dẫn thoát khỏi thư mục |
| Nội dung | Các kiểm tra ở mục 9 |
| Khởi động | `tests/test_start.py` chạy `server.py` thật: cổng lạ, cổng bận, tệp lịch sử hỏng hoặc của chương trình khác |
| Trình duyệt | `tests/test_ui.py` trên Chrome thật: UC-1 đến UC-7, bàn phím, mất kết nối, hai tab, hết giờ, 5 cỡ màn hình, đủ 37 bài và 296 câu. Chế độ tối xem bằng mắt và đo độ tương phản. |

## 12. Kế hoạch bước 3

| Đợt | Kết quả | Dừng để duyệt |
| --- | --- | --- |
| 3a · Backend | Toàn bộ `ontap/`, CSDL, API, kiểm thử, 37 bài lý thuyết và 296 câu | Có |
| 3b · Giao diện | Toàn bộ `web/`, kiểm thử trên trình duyệt | Có |

Đợt 3b chỉ bắt đầu khi 3a đã xong và được duyệt.
