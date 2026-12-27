# Bước 2a · Phân tích hệ thống ôn tập

Đầu vào là [khảo sát B1](01-khao-sat.md) với 12 yêu cầu YC-OT-01 đến YC-OT-12. Đầu ra là chức năng, use case, quy tắc và cây nội dung. Phần kỹ thuật nằm ở [thiết kế](03-thiet-ke.md).

## 1. Phạm vi

| Có | Không có |
| --- | --- |
| Đọc lý thuyết theo cây chủ đề | Đăng nhập, nhiều người dùng trên một máy |
| Luyện tập, thi thử, làm lại câu sai | Giáo viên giao bài, chấm bài |
| Ô tự viết giải thích và tự đối chiếu ý chính | Chấm tự động phần viết |
| Lịch sử từng lần làm, từng câu | Đồng bộ giữa nhiều máy |
| Mức thành thạo theo chủ đề và mức độ | Soạn câu hỏi trên giao diện (câu hỏi sửa trong tệp) |

Tác nhân duy nhất là **Người học**. Đồng hồ máy là tác nhân phụ, dùng để đóng bài thi thử khi hết giờ.

## 2. Cây chức năng (BFD)

```mermaid
flowchart TB
    F["Hệ thống ôn tập"]
    F --> A["1 · Lý thuyết"]
    F --> B["2 · Bài tập"]
    F --> C["3 · Kết quả"]
    A --> A1["1.1 Xem cây chủ đề"]
    A --> A2["1.2 Đọc bài và đánh dấu đã đọc"]
    B --> B1["2.1 Luyện tập theo chủ đề, mức độ"]
    B --> B2["2.2 Làm lại câu cần ôn"]
    B --> B3["2.3 Thi thử có giờ"]
    B --> B4["2.4 Tự viết và đối chiếu giải thích"]
    C --> C1["3.1 Xem mức thành thạo"]
    C --> C2["3.2 Xem lại từng lần làm"]
    C --> C3["3.3 Tra lịch sử từng câu"]
```

## 3. Cây nội dung

Lý thuyết và bài tập dùng chung cây này. Mỗi chủ đề có một bài lý thuyết và 8 câu, gồm 2 câu cho mỗi mức độ.

| Nhánh | Mã | Chủ đề | Nguồn đối chiếu chính |
| --- | --- | --- | --- |
| **1. Chung** | C01 | Từ lập trình thủ tục đến hướng đối tượng. Lớp, đối tượng, sáu đặc trưng | BG01 slide 15–54 |
| | C02 | Kiểu giá trị và kiểu tham chiếu, boxing, `ref`/`out`, struct, enum | BG03 slide 28–41, BG02 slide 49–51 |
| | C03 | Xây dựng lớp: thuộc tính, phương thức, phạm vi truy cập, namespace | BG02 slide 12–37, BG08 slide 2–12 |
| | C04 | Vòng đời đối tượng: hàm khởi tạo, `this`, giá trị mặc định, hàm hủy | BG02 slide 38–43 và 52–69, BG16 trang 5 |
| | C05 | Nạp chồng phương thức, nạp chồng toán tử, thành viên tĩnh và hằng | BG02 slide 44–48 và 70–80 |
| | C06 | Đóng gói: che giấu thông tin, property, indexer | BG01 slide 39–43, BG02 slide 81–102 |
| | C07 | Kế thừa: `is-a`, `protected`, `base`, thứ tự khởi tạo, `sealed` | BG05, BG04 slide 3–8 |
| | C08 | Ghi đè: `virtual`, `override`, `new` | BG06 trang 4–15, BG04 slide 9–15 |
| | C09 | Lớp trừu tượng và interface | BG06 trang 17–39, BG16 trang 7–8 |
| | C10 | Đa hình, upcasting và downcasting, liên kết tĩnh và liên kết động | BG07 |
| | C11 | Đối tượng tương tác: thông điệp, delegate, event, publisher và subscriber | BG09, BG10 |
| | C12 | Ngoại lệ: `try`/`catch`/`finally`, ngoại lệ tự định nghĩa | BG08 slide 13–30 |
| | C13 | Collection và generic | BG11 |
| | C14 | Quan hệ giữa các lớp và biểu đồ lớp UML: kế thừa, kết tập, kết hợp | BG02 slide 103–107, BG05 trang 16–20, BG16 trang 7 |
| | C15 | SOLID và tiêm phụ thuộc | BG01 slide 14, BG16 trang 5 và 8, *phần bổ sung* |
| | C16 | Mẫu thiết kế | BG01 slide 14, *phần bổ sung* |
| | C17 | Lập trình hướng sự kiện với WinForms: control, bàn phím, chuột, GDI+ | BG12, BG13, BG14, BG15 |
| **2a. BTL · Mã nguồn** | M01 | Kiến trúc tầng và chiều phụ thuộc | `src/tv1/`, `src/tv2/`, `src/shared/`, `src/infrastructure/` |
| | M02 | Gốc ghép nối và tiêm phụ thuộc | `src/app.py` |
| | M03 | Hợp đồng giữa TV1 và TV2 | `src/shared/contracts.py` |
| | M04 | Command: khai báo thao tác màn hình | `src/shared/commands.py` |
| | M05 | Template Method: khung duyệt | `src/shared/approval.py` |
| | M06 | Observer: bus sự kiện và báo cáo cần cập nhật | `src/shared/events.py`, `src/tv2/services/reports.py` |
| | M07 | Strategy, Factory, Adapter | `src/infrastructure/exporters.py`, `src/tv2/domain/payments.py`, `src/tv1/services/placement.py` |
| | M08 | Lớp miền giữ bất biến | `src/tv1/domain/`, `src/tv2/domain/` |
| | M09 | Ngoại lệ, giao dịch và toàn vẹn dữ liệu | `src/shared/errors.py`, `src/infrastructure/database.py` |
| | M10 | Xác thực và phân quyền | `src/shared/security.py`, `src/tv1/domain/accounts.py` |
| **2b. BTL · Phân tích và thiết kế** | T01 | Khảo sát 4W+1H, biểu mẫu, yêu cầu | `docs/survey/` |
| | T02 | Sơ đồ phân rã chức năng | `docs/analysis/diagrams/bfd-toan-he-thong.md` |
| | T03 | Use case và đặc tả | `docs/analysis/use-cases/` |
| | T04 | Sơ đồ luồng dữ liệu | `docs/analysis/diagrams/dfd-he-thong.md` |
| | T05 | ERD, chuẩn 3NF, khoảng hiệu lực | `docs/analysis/diagrams/erd-he-thong.md` |
| | T06 | Biểu đồ lớp và quan hệ | `docs/analysis/diagrams/bieu-do-lop-he-thong.md` |
| | T07 | Quy tắc nghiệp vụ và nơi cài đặt | `docs/survey/`, `src/*/domain/` |
| | T08 | Luồng liên phân hệ: đón trẻ, chuyên cần, suất ăn, học phí, báo cáo | `docs/analysis/README.md` |
| | T09 | Thiết kế màn hình và ma trận quyền | `docs/design/` |
| | T10 | Truy vết và đổi yêu cầu | `docs/analysis/traceability.md` |

Tổng: 37 chủ đề, 37 bài lý thuyết, **296 câu** (chung 136, mã nguồn 80, phân tích và thiết kế 80), mỗi mức độ 74 câu.

### Bài giảng dùng cho nhánh Chung

| Ký hiệu | Tệp trong `OOP_Bai08(vi)` | Ngôn ngữ | Số slide hoặc trang |
| --- | --- | --- | --- |
| BG01 | `1_OOP_Tuan01_v4.ppt` | Việt | 58 |
| BG02 | `OOP_Tuan02_v3.pptx` | Việt, Anh | 108 |
| BG03 | `2_Session 1_TP 1_v2.ppt` | Anh | 49 |
| BG04 | `Session3_Module6-7_Class_Inheritance_Polymorphism.ppt` | Anh | 15 |
| BG05 | `OOP_Bai06_v2.pdf` | Việt | 39 |
| BG06 | `OOP_Bai07(vi).pdf` | Việt | 41 |
| BG07 | `OOP_Bai08(vi).pdf` | Việt | 26 |
| BG08 | `3_Session5_Module10-11_Namespace_Exception.ppt` | Anh | 30 |
| BG09 | `3_Event_tương tác giữa các object.pdf` | Việt | 5 |
| BG10 | `4_Session6_Module12_DelegateEvent_updated.pptx` | Anh | 31 |
| BG11 | `2_Session7_8_Collections_Ex.pptx` | Việt, Anh | 33 |
| BG12 | `Chapter2 _ Winform Basic.ppt` | Anh | 23 |
| BG13 | `4_KeyboardEvent.ppt` | Anh | 3 |
| BG14 | `5_ Mouse Event.ppt` | Anh | 1 |
| BG15 | `6_GDIProgramming.ppt` | Anh | 26 |
| BG16 | `2_CSharpCheatSheetV2.2.pdf` | Anh | 12 |

Số trang của tệp PDF tính theo thứ tự trang trong tệp, không theo số in ở chân trang.

- **Cách dùng.** Bài lý thuyết viết lại bằng tiếng Việt, giữ thuật ngữ tiếng Anh trong ngoặc. Ví dụ dùng C#. Mỗi bài có mục "Trong bài của nhóm" chỉ ra chỗ tương ứng trong mã Python.
- **Phần bổ sung.** Bài giảng chỉ nêu tên "5 nguyên lý SOLID" và "10 mẫu thiết kế" ở BG01 slide 14, không giảng chi tiết. BG16 có nói về nguyên lý mở/đóng và tiêm phụ thuộc. Phần còn lại của C15 và C16 lấy từ kiến thức chuẩn, có nhãn "Ngoài bài giảng". C16 tập trung vào sáu mẫu nhóm đã dùng.
- **Kiểm thử.** Chỉ có một mục ngắn trong C15, dựa vào BG16 trang 8: interface giúp thay phần phụ thuộc bằng lớp giả. Tối đa một câu hỏi. Không có câu nào về mã kiểm thử của nhóm.

### Chỗ slide khác với C# khi chạy thật

Một số slide chuyển từ Java sang C# nên cú pháp chưa khớp. Các dòng dưới đây đã được biên dịch thử bằng trình biên dịch C# có sẵn trên máy.

| Slide ghi | C# thật | Chủ đề |
| --- | --- | --- |
| Lớp không ghi phạm vi thì giống `private` (BG02 slide 31) | Lớp ngoài cùng mặc định là `internal`. Thành viên của lớp mới mặc định là `private`. | C03 |
| Biến `int i;` tự có giá trị mặc định (BG02 slide 53) | Chỉ đúng với thuộc tính của lớp. Biến cục bộ chưa gán mà dùng thì lỗi CS0165. | C04 |
| Đọc thành viên tĩnh qua đối tượng `obj1.iStatic` (BG02 slide 74) | Lỗi CS0176. Phải gọi qua tên lớp. | C05 |
| Khai báo `static const` (BG02 slide 80) | Lỗi CS0504. `const` vốn đã là tĩnh. | C05 |
| Gọi `base(...)` ở dòng đầu thân hàm khởi tạo (BG05 trang 34, 38) | Viết sau dấu hai chấm: `public B() : base(1) { }` | C07 |
| Khi ghi đè được nới phạm vi truy cập (BG06 trang 12, theo Java) | Phải giữ nguyên phạm vi, nếu không thì lỗi CS0507. BG04 slide 9 ghi đúng. | C08 |
| Muốn ghi đè thì thêm `new` (BG04 slide 14) | `new` chỉ che phương thức cũ. Ghi đè cần `virtual` và `override`. | C08 |
| Lớp trừu tượng cần ít nhất một phương thức trừu tượng (BG06 trang 21) | Không bắt buộc | C09 |
| Interface chứa được thuộc tính hằng (BG06 trang 28, theo Java) | Không có trường dữ liệu: lỗi CS0525. Có thể khai báo property. | C09 |
| `Dictionary` không nhận `null` (BG11 slide 29) | Khóa không được `null`. Giá trị thì được. | C13 |

Bài lý thuyết ghi cả hai cách, để bạn biết thầy viết gì và chạy thật ra sao. Câu hỏi tránh lấy những chỗ này làm đáp án phân biệt đúng sai, trừ khi đề nói rõ "khi biên dịch bằng C#".

### Bốn mức độ

| Mức | Người học phải làm gì | Dạng câu |
| --- | --- | --- |
| 1 · Nhận biết | Nhớ khái niệm, chỉ ra tên gọi | "Lớp nào giữ vai trò Subject?" |
| 2 · Thông hiểu | Giải thích, phân biệt, đọc đoạn mã ngắn | "Vì sao `domain/` không được import `sqlite3`?" |
| 3 · Vận dụng | Dự đoán kết quả chạy, chọn cách cài đúng | "Gọi `decide` với dữ liệu này thì lỗi nào được báo?" |
| 4 · Vận dụng cao | Xử lý yêu cầu mới, phản biện đánh đổi, truy vết ngược từ mã về thiết kế | "Thêm loại chứng từ thứ năm thì sửa ở đâu?" |

## 4. Use case

```mermaid
flowchart LR
    N(["Người học"])
    DH(["Đồng hồ máy"])
    N --- U1(("UC-1 Học lý thuyết"))
    N --- U2(("UC-2 Luyện tập"))
    N --- U3(("UC-3 Làm lại câu cần ôn"))
    N --- U4(("UC-4 Thi thử"))
    N --- U5(("UC-5 Đối chiếu giải thích"))
    N --- U6(("UC-6 Xem lịch sử"))
    N --- U7(("UC-7 Xem mức thành thạo"))
    DH --- U4
    U3 -. "là trường hợp riêng của" .-> U2
    U2 -. "mở rộng" .-> U5
    U4 -. "mở rộng" .-> U5
```

### UC-1 · Học lý thuyết

| Thuộc tính | Đặc tả |
| --- | --- |
| Điều kiện trước | Nội dung đã nạp hợp lệ |
| Luồng chính | 1. Người học chọn nhánh, chọn chủ đề. 2. Hệ thống hiện bài, mục lục, tình trạng câu hỏi của chủ đề. 3. Người học bấm "Đánh dấu đã đọc". 4. Người học bấm "Làm bài tập chủ đề này" để sang UC-2 với chủ đề chọn sẵn. |
| Ngoại lệ | Mã chủ đề không có: báo không tìm thấy và dẫn về cây chủ đề. |
| Điều kiện sau | Lưu thời điểm đọc. Đánh dấu lại không tạo dòng trùng. |

### UC-2 · Luyện tập

| Thuộc tính | Đặc tả |
| --- | --- |
| Điều kiện trước | Không có phiên nào đang làm dở |
| Luồng chính | 1. Người học chọn chủ đề, mức độ, tình trạng câu (tất cả, chưa làm, cần ôn) và số câu. 2. Hệ thống hiện số câu phù hợp. 3. Hệ thống chọn câu, trộn phương án, tạo phiên. 4. Người học chọn đáp án, có thể viết giải thích, bấm "Kiểm tra". 5. Hệ thống khóa câu, hiện đáp án, lý do từng phương án, ý chính, nguồn, các lần làm trước của câu đó. 6. Lặp đến câu cuối hoặc bấm "Kết thúc". 7. Hệ thống hiện tổng kết. |
| Ngoại lệ | Bước 1: có phiên dở thì cho chọn "Làm tiếp" hoặc "Kết thúc phiên cũ". Bước 2: 0 câu phù hợp thì không cho bắt đầu. Ít hơn số yêu cầu thì lấy hết và nói rõ số câu thực tế. Bước 4: chưa chọn đáp án thì không cho kiểm tra. Bước 5: gửi kiểm tra lần hai thì từ chối, kết quả lần đầu giữ nguyên. |
| Điều kiện sau | Câu đã kiểm tra được tính vào lịch sử. Câu chưa kiểm tra không tính. |

### UC-3 · Làm lại câu cần ôn

Giống UC-2 với tình trạng câu đặt sẵn là "cần ôn". Có ba lối vào: trang Tổng quan (mọi câu cần ôn), trang chủ đề (câu cần ôn của chủ đề), trang kết quả một phiên ("Làm lại câu sai của lần này"). Hệ thống xếp câu sai nhiều lần lên trước.

### UC-4 · Thi thử

| Thuộc tính | Đặc tả |
| --- | --- |
| Điều kiện trước | Không có phiên nào đang làm dở |
| Luồng chính | 1. Người học chọn nhánh, số câu, số phút. 2. Hệ thống chia đều số câu cho các nhánh và chủ đề, tạo phiên có hạn nộp. 3. Người học chọn và đổi đáp án tùy ý, viết giải thích, đánh dấu câu cần xem lại. Mỗi thay đổi được lưu ngay. 4. Người học nộp bài. 5. Hệ thống chấm tất cả, hiện điểm thang 10 và đáp án từng câu. |
| Ngoại lệ | Bước 3: hết giờ thì hệ thống tự nộp với các đáp án đã lưu, từ chối thay đổi đến sau. Tắt trình duyệt rồi mở lại trước hạn thì làm tiếp, giờ vẫn chạy. Mở lại sau hạn thì thấy bài đã nộp. Bước 4: còn câu trống thì hỏi lại và nêu số câu trống. |
| Điều kiện sau | Mọi câu đều được tính. Câu bỏ trống tính là chưa đúng và ghi rõ "Bỏ trống". |

### UC-5 · Đối chiếu giải thích

Chỉ mở sau khi câu đã được chấm. Hệ thống đặt phần người học viết cạnh 2–3 ý chính của giải thích mẫu. Người học đánh dấu ý mình đã nêu được. Có thể sửa lại dấu. Không viết gì thì vẫn xem được ý chính và không bắt buộc đánh dấu.

### UC-6 · Xem lịch sử

Hai góc nhìn:

- **Theo lần làm.** Danh sách phiên: ngày giờ, chế độ, phạm vi, số câu đúng, điểm. Mở một phiên để xem từng câu: đã chọn gì, đúng hay sai, phần tự viết, ý đã đạt. Từ đây làm lại cả bộ hoặc chỉ các câu sai.
- **Theo câu.** Bảng mọi câu với kết quả lần gần nhất, số lần đúng, số lần sai. Lọc theo nhánh, chủ đề, mức độ, tình trạng. Mở một câu để xem toàn bộ các lần đã làm.

### UC-7 · Xem mức thành thạo

Trang Tổng quan hiện mức thành thạo theo nhánh và chủ đề, bảng nhánh × mức độ, số câu cần ôn, phiên đang làm dở và gợi ý việc nên làm tiếp.

## 5. Quy tắc

| Mã | Quy tắc |
| --- | --- |
| QT-OT-01 | Mỗi câu có đúng 4 phương án, đúng một phương án đúng, một giải thích, lý do cho từng phương án sai và 2–3 ý chính. |
| QT-OT-02 | Câu thuộc nhánh 2a, 2b phải ghi tệp nguồn và một đoạn chữ có thật trong tệp đó. Nguồn đổi làm đoạn chữ mất thì bước kiểm tra nội dung báo lỗi. Câu thuộc nhánh Chung ghi bài giảng và số slide, hoặc nhãn "Ngoài bài giảng". |
| QT-OT-03 | Thứ tự phương án được trộn riêng cho mỗi câu trong mỗi phiên và giữ nguyên khi mở lại phiên. |
| QT-OT-04 | Tại một thời điểm có tối đa một phiên đang làm. |
| QT-OT-05 | Luyện tập: câu đã kiểm tra thì khóa đáp án và phần viết. Thi thử: sửa tùy ý trước hạn nộp. |
| QT-OT-06 | Máy chủ không gửi đáp án, giải thích, ý chính của câu chưa được chấm. |
| QT-OT-07 | Hạn nộp tính theo giờ máy chủ. Thay đổi trước hạn được nhận, từ đúng hạn trở đi bị từ chối. Bài quá hạn được nộp ở lần truy cập kế tiếp, thời điểm kết thúc ghi đúng bằng hạn nộp. |
| QT-OT-08 | Điểm thi thử = số câu đúng / tổng số câu × 10, làm tròn 2 chữ số. Phần tự đối chiếu hiện riêng, không cộng vào điểm. |
| QT-OT-09 | **Tình trạng câu** suy ra từ các lần đã chấm, theo thứ tự thời gian: xem bảng dưới. |
| QT-OT-10 | **Danh sách cần ôn** gồm câu `Sai` và câu `Đang ôn`. Câu có tổng số lần sai từ 3 trở lên có thêm nhãn "Hay sai". |
| QT-OT-11 | **Mức thành thạo** của một nhóm câu dựa trên tỷ lệ câu `Đã nắm` trên tổng số câu: chưa câu nào được chấm là `Chưa học`, dưới 50% là `Mới học`, từ 50% đến dưới 80% là `Khá`, từ 80% là `Vững`. Mức có thể giảm khi làm sai. |
| QT-OT-12 | Lịch sử không bị sửa. Khi nội dung câu thay đổi sau lần làm, lần cũ giữ kết quả cũ và có ghi chú "Câu đã được sửa sau lần làm này". Câu đã bỏ khỏi ngân hàng vẫn còn trong lịch sử nhưng không tính vào mức thành thạo. |
| QT-OT-13 | Câu có đoạn mã C# hỏi kết quả chạy hoặc lỗi biên dịch phải được biên dịch thật để đối chiếu đáp án. Chỗ bài giảng khác C# thật thì phần giải thích nêu cả hai. |

### Tình trạng câu (QT-OT-09)

| Tình trạng | Điều kiện, xét từ trên xuống |
| --- | --- |
| `Chưa làm` | Chưa có lần nào được chấm |
| `Sai` | Lần gần nhất sai hoặc bỏ trống |
| `Đang ôn` | Lần gần nhất đúng, nhưng thuộc một trong hai trường hợp: đã từng sai và mới đúng 1 lần liên tiếp; hoặc lần gần nhất đã tự đối chiếu và còn thiếu ý |
| `Đã nắm` | Các trường hợp còn lại |

| Chuỗi kết quả (cũ → mới) | Tình trạng |
| --- | --- |
| (trống) | Chưa làm |
| Đ | Đã nắm |
| Đ, tự đối chiếu thiếu ý | Đang ôn |
| S | Sai |
| S Đ | Đang ôn |
| S Đ Đ | Đã nắm |
| S Đ Đ S | Sai, nhãn chưa bật vì mới sai 2 lần |
| S S S Đ Đ | Đã nắm, vẫn có nhãn "Hay sai" |

## 6. Truy vết yêu cầu

| Yêu cầu | Chức năng | Use case | Quy tắc |
| --- | --- | --- | --- |
| YC-OT-01 Hai phần, chung một cây | 1.1, 2.1 | UC-1, UC-2 | Mục 3 |
| YC-OT-02 Bốn mức độ | 2.1 | UC-2 | Mục 3 |
| YC-OT-03 Giải thích từng phương án | 2.1, 3.2 | UC-2, UC-4 | QT-OT-01, 06 |
| YC-OT-04 Tự viết giải thích | 2.4 | UC-5 | QT-OT-09 |
| YC-OT-05 Lưu mọi lần làm | 3.2, 3.3 | UC-6 | QT-OT-12 |
| YC-OT-06 Làm lại câu sai | 2.2 | UC-3 | QT-OT-09, 10 |
| YC-OT-07 Luyện tập và thi thử | 2.1, 2.3 | UC-2, UC-4 | QT-OT-05, 07, 08 |
| YC-OT-08 Mức thành thạo | 3.1 | UC-7 | QT-OT-11 |
| YC-OT-09 Ghi nguồn trong bài nhóm | 1.2, 2.1 | UC-1, UC-2 | QT-OT-02, 13 |
| YC-OT-10 Lý thuyết nối bài tập | 1.2 | UC-1, UC-2 | |
| YC-OT-11 Làm tiếp phiên dở | 2.1, 2.3 | UC-2, UC-4 | QT-OT-03, 04, 07 |
| YC-OT-12 Chạy trên máy cá nhân | | | [Thiết kế, mục 1](03-thiet-ke.md) |
