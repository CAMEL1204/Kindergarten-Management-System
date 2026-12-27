# Nhật ký kiểm tra

## 2026-12-25 · Kiểm thử trang ôn tập (`on-tap/`)

### Phạm vi

- Chỉ trang ôn tập cá nhân. `src/`, `prototype/`, `database/` không đổi.
- Chạy lại 430 test, thử sự cố máy chủ và thao tác lạ trên Chrome, rồi cố ý làm hỏng 36 chỗ trên bản sao để đo bộ test. Sau khi bù test, 35 chỗ bị bắt; chỗ còn lại (`lowest` trong `share`) không làm đổi kết quả.
- Kết quả: 462 test đạt. Các test lưu bài được lặp 24 lần.

### Lỗi tìm thấy, đã sửa

| Lỗi | Test |
| --- | --- |
| Lần lưu cũ hỏng được thử lại sau và đè lên chữ mới đã lưu | `test_newest_text_wins_when_an_older_save_fails` |
| Kiểm tra câu ở thẻ thứ hai làm mất phần giải thích viết ở thẻ thứ nhất | `test_check_keeps_text_written_in_another_tab` |
| Đánh dấu ý chính rồi đóng thẻ ngay thì mất dấu cuối | `test_closing_at_once_still_saves_key_points` |
| Chưa lưu được mà đóng thẻ thì không được hỏi lại | `test_closing_asks_only_when_saving_failed` |
| COMMIT bị khóa để lại giao dịch mở, mọi lần ghi sau đều hỏng | `test_locked_file_is_reported_and_writing_works_again` |
| `--db` trỏ vào CSDL khác thì tạo bảng trong đó | `test_database_of_another_program_is_left_alone` |
| Chuỗi dài không dấu cách làm trang tràn ngang | `test_long_text_without_spaces_fits_phone` |
| Bộ lọc lạ trên địa chỉ làm hỏng trang lịch sử | `test_history_ignores_unknown_filter` |
| Cổng sai hoặc tệp lịch sử hỏng thì in lỗi thô | `test_start.py` |
| Trang kết quả có nhiều phần tử trùng `id` | `test_result_page_has_no_duplicate_ids` |

### Ca biên đã kiểm

- Cổng: -1, 0, 65535 cộng 1, rỗng, chữ, số thập phân, chữ số lạ, cổng bận.
- Tệp lịch sử: rỗng, thư mục, tệp rác, thiếu một bảng, của chương trình khác, chỉ đọc, bị giữ để đọc, bị giữ để ghi, đường dẫn có dấu.
- Máy chủ: tắt đột ngột giữa lúc ghi, hai máy chủ một tệp, 60 kết nối treo, 150 yêu cầu, 400 phiên với 40.000 câu đã làm (mỗi trang không quá 0,6 giây).
- Trình duyệt: đổi đáp án 40 lần, bấm Enter dồn dập, đóng hoặc tải lại ngay sau khi gõ, Back và Forward, hai thẻ, máy chủ tắt rồi bật lại, hết giờ thi khi đang gõ, thẻ HTML và emoji trong phần giải thích.

### Chưa kiểm chứng

- Firefox, Safari, điện thoại thật và trình đọc màn hình.
- Ổ đĩa đầy.
- Phần chữ gõ trong khoảng 0,6 giây cuối trước khi hết giờ thi có thể không kịp lưu.

## 2026-12-25 · Sửa E03 đến E16

### Phạm vi

- Máy chủ: `12/bill_decide` bắt buộc `y_kien` khi trả lại, lưu ở cột mới `BANG_PHAI_THU.y_kien` (CSDL cũ được bổ sung cột khi mở lại). Bỏ quyền `02/catalog` của văn phòng theo UC-02. API màn hình trả thêm `tinh_trang` của từng lớp theo ngày.
- Giao diện: hộp xác nhận đón nhóm, câu lỗi mạng tiếng Việt, nút Thử lại, nhãn tiếng Việt cho mọi cột, nút Nhập danh mục hàng loạt, bộ lọc mặc định `Chưa đón`, nút Xóa bộ lọc, câu báo danh sách trống, ô chọn lớp chỉ có lớp dùng được, thanh bên thu dưới 1024 px.
- E03 và E11 cùng một nguyên nhân: bảng tên tab viết tắt áp dụng cho mọi màn hình.
- Kết quả: E2E 1.122 ca, `tests_backend/` 18.017 ca, đạt hết. Danh sách lỗi và test ở `docs/test-report-e2e.md`.

### Ca biên đã kiểm

| Nhóm | Ca |
| --- | --- |
| Ý kiến trả bảng thu | Thiếu, rỗng, chỉ khoảng trắng, `null`, có chữ; trình lại rồi duyệt không kèm ý kiến; CSDL cũ chưa có cột |
| Đón nhóm | 1, 8, 34, 35, 36 trẻ; quay lại, Esc; mất mạng rồi thử lại; bấm hai lần; tên có thẻ HTML; một trẻ lỗi trong nhóm |
| Lọc `Chưa đón` | Chưa ai đến, một phần, đủ lớp; dòng vừa ghi; xóa bộ lọc |
| Tình trạng lớp | Nháp, chờ mở, đang mở, ngày cuối còn mở, ngày ngừng, ở MH-05 và MH-07 |
| Danh sách trống | Không có dữ liệu, kỳ thu trống, tìm không khớp |
| Bề ngang | 375, 768, 769, 900, 1023, 1024, 1440 px |
| Lỗi mạng | Khi lưu, khi đăng nhập, khi tải, khi tải lại sau lúc đã lưu; phản hồi không phải JSON |

### Chưa kiểm chứng

- Nội dung tệp nhập danh mục qua giao diện (máy chủ đã kiểm ở `tests_backend/`).
- Sửa một dòng cũ đang trỏ tới lớp đã ngừng: mã giữ lại lớp đó trong ô chọn, chưa có test riêng.
- Trình duyệt khác Chrome và thiết bị thật.

## 2026-12-25 · Sửa E01 và E02

### Phạm vi

- E01: `WebServer` trong `src/presentation/http_server.py` có hàng chờ 128 kết nối thay cho 5; `prototype/shared/bootstrap.js` báo lỗi kèm nút Thử lại khi tệp giao diện không tải được.
- E02: `prototype/shared/api-ui.js` để trống `ly_do` và `y_kien` khi mở biểu mẫu từ ngăn chi tiết. Lúc sửa tìm thêm một ca cùng nguyên nhân: quyết định phương án phân công đã từng bị trả lại.
- `tests_e2e/` chạy bằng đúng lớp `WebServer`, không còn nới hàng chờ riêng. Thêm 4 ca hồi quy, đều đỏ trước khi sửa và xanh sau khi sửa.
- Kết quả: E2E 1.085 ca, 30 đỏ, đều là lỗi còn mở E03 đến E16. `tests_backend/`: 17.986 ca, đạt hết.

### Ca biên đã kiểm

| Nhóm | Ca |
| --- | --- |
| Mở trang cùng lúc | 1, 2, 4, 8, 13, 30 người trên máy chủ thật, tổng 320 lượt, 0 trang kẹt |
| Tệp giao diện hỏng | Thiếu `navigation.js`, `excel.js`, `api-ui.js`, rồi thử lại |
| Ô lý do | 53 biểu mẫu có ô lý do, ý kiến, căn cứ hoặc ghi chú; từ chối không nhập lý do; quyết định lại sau khi bị trả lại |

### Chưa kiểm chứng

- Hơn 30 người cùng lúc; tải kéo dài; `bootstrap.js` hoặc tệp CSS không tải được.

## 2026-12-24 · Kiểm thử E2E trên trình duyệt

### Phạm vi

- Thêm bộ test `tests_e2e/` (Chrome thật, `pytest-playwright`, Page Object cho đăng nhập và 14 màn hình). Không sửa `src/`, `prototype/`, `database/`, `config/`; mã băm bốn thư mục này được so trước và sau mỗi lần chạy.
- Tìm thấy 16 lỗi E01 đến E16: 2 Cao, 8 Trung bình, 6 Thấp. Bước tái hiện, mong đợi, thực tế và test tương ứng ở `docs/test-report-e2e.md`. Chưa sửa lỗi nào.

### Ca biên đã kiểm

| Nhóm | Ca |
| --- | --- |
| Mốc giờ | Trả 07:30, 07:31, 16:30, 16:31; đón 07:00, 08:29, 08:30, 08:59, 09:00; khóa ngày 08:59, 09:00; chốt trưa 09:14, 09:15; quá giờ trả 17:29, 17:30; phiên 479, 480 phút |
| Số lượng | Nhóm đón 0, 1, 8, 34, 35, 36; trần lớp bốn nhóm tuổi, bằng trần và hơn 1; chỉ tiêu còn 1 và hết; suất xin 2 xác nhận 0, 1, 2, 3; giảm vừa hết và quá 1; tệp báo cáo 1, 5, 6; tệp 0 byte, 1 MiB, 1 MiB + 1 |
| Ngày | Nghỉ ngắn 1, 5, 6 ngày, ngày ngược, chỉ cuối tuần, hai đơn liền nhau; tạm nghỉ 5, 6 ngày; ủy quyền trước, đúng, sau ngày cuối; chuyển lớp và đổi chủ nhiệm ngày D−1, D; dạy thay trước, đầu, cuối, sau; hạn báo cáo 05, 06; chứng chỉ 31, 30 ngày |
| Tiền | Thiếu 1 đồng, vừa đủ, thừa 1 đồng, thừa 300.000 đồng; 0, âm, số lẻ, chữ; hoàn quanh giới hạn |
| Ô nhập | Mọi ô của các biểu mẫu với giá trị rỗng, chỉ khoảng trắng, 2.001 ký tự, 0, −1, 1,5, 10^12, ngày, giờ, tháng sai |
| Trạng thái | Bấm hai lần, hai máy cùng lưu, quyết định lại hồ sơ đã quyết định, thu hồi quyền và khóa tài khoản khi biểu mẫu đang mở, dữ liệu nền đổi giữa xem trước và xác nhận |
| Giao diện | 375, 768, 769, 1023, 1024, 1440 px; mất mạng rồi thử lại; máy chủ lỗi; thẻ HTML; tab hoặc bản ghi không tồn tại |

### Chưa kiểm chứng

- Trình duyệt khác Chrome, điện thoại thật, trình đọc màn hình, tương phản màu.
- Tổ hợp nhiều ô sai cùng lúc; giá trị lớn nhất còn hợp lệ của từng ô.
- Trang để mở qua mốc giờ mà không tải lại, vì đồng hồ nghiệp vụ là cố định theo cấu hình.
- Hơn 13 máy cùng lúc và tải kéo dài.
- Qua giao diện: học phí khi chuyển lớp hoặc nghỉ giữa kỳ, đối soát sau điều chỉnh hồi tố, mở lớp năm học tới ngày hiệu lực, nội dung tệp nhập hồ sơ trẻ, xếp lớp và danh mục.

## 2026-12-01 · MH-04 hồ sơ tiếp nhận: lưu nháp, bổ sung, trình duyệt; nhập lô cùng cách làm

### Phạm vi và thay đổi

- Lệnh `intake` đổi từ "Trình đợt tiếp nhận" (ghi thẳng `Chờ duyệt`, không có giám hộ và giấy tờ) thành "Lưu nháp hồ sơ tiếp nhận"; thêm `intake_submit`. Cả hai nhận một biểu mẫu ba phần: thông tin trẻ và đợt, giám hộ, danh sách giấy tờ (`RowsField`).
- `IntakeChecklist` (domain) là nguồn duy nhất của "mục còn thiếu": dùng khi lưu nháp, khi trình duyệt, khi BGH duyệt (`IntakeApproval`), trên dòng trẻ và dòng đợt của MH-04, và trong xem trước tệp nhập. Quy tắc giữ đúng `papers_complete` cũ: cần ít nhất một giấy tờ đến hạn, mọi giấy tờ đến hạn đã đối chiếu và có ngày nhận; trẻ tái nhập đã có đợt duyệt không bắt buộc.
- Nhập lô `intakes` gọi `ChildService.save_intake` thay vì tự ghi: hồ sơ thiếu vẫn lưu `Nháp`, có cột giấy tờ, dòng cùng mã đợt bổ sung cùng hồ sơ (kể cả lần nhập sau), lỗi dịch vụ trả về đúng cột nhờ `AppError.field`.
- `api-ui.js`: nút Tạo hồ sơ tiếp nhận, biểu mẫu ba phần, Lưu nháp (Enter) và Trình duyệt, nút Mở hồ sơ để bổ sung trên dòng trẻ/đợt `Nháp`, dòng "Còn thiếu" trong bảng.

### Ca biên đã kiểm

| Nhóm | Ca | Bằng chứng |
| --- | --- | --- |
| Tạo hồ sơ | Thiếu từng trường bắt buộc (mã trẻ, họ tên, ngày sinh, mã đợt, kênh, ngày dự kiến) báo đúng trường; ngày sinh = ngày nghiệp vụ nhận, +1 ngày chặn | `test_creation_needs_child_and_intake_fields` |
| Giám hộ | Điền hai trên bốn ô bị chặn, không lưu trẻ; người đầu tiên là giám hộ chính | `test_partial_guardian_and_unreceived_paper_are_rejected`, `test_draft_missing_items_reopen_supplement_and_submit` |
| Giấy tờ | Đã đối chiếu thiếu ngày nhận bị chặn; giấy cùng loại (khác hoa thường) cập nhật, không thêm dòng; danh sách 0, 2, 3 dòng với giới hạn 2 | `test_draft_edits_new_child_and_paper_of_same_kind`, `RowsFieldLimits` |
| Trạng thái | Trình duyệt khi thiếu: hoàn tác cả yêu cầu, không tạo trẻ; bổ sung hồ sơ đã `Chờ duyệt` báo `StaleState`; trình một bước khi đủ | `test_failed_submit_keeps_nothing`, `test_complete_record_submits_in_one_step` |
| Trùng | Mỗi trẻ một hồ sơ `Nháp`/`Chờ duyệt`; mã đợt trùng không phân biệt hoa thường; tái nhập kèm họ tên khác hồ sơ gốc | `test_one_open_record_per_child_and_unique_codes` |
| Nhập lô | Dòng sau cùng mã đợt khác mã trẻ, khác họ tên; một trẻ hai mã đợt; giám hộ thiếu cột; giấy tờ thiếu mốc nộp; thiếu kênh; nhập lại hồ sơ đã trình | `IntakeBulkDrafts` |
| Giao diện | Tạo nháp, dòng hiện "Còn thiếu: Giám hộ chính; Giấy tờ", mở lại, trình khi giấy còn Thiếu báo lỗi giữ biểu mẫu, trình khi đủ chuyển `Chờ duyệt`; chế độ tái nhập tắt ô trẻ mới | Chạy tay trên `prototype/server.py` với CSDL tạm, vai Văn phòng |

- `python -m unittest discover -s tests -t .`: 181/181 đạt. `database/test_constraints.py`: ALL PASS. `node --check prototype/shared/api-ui.js`: đạt.

### Chưa kiểm chứng

- Chưa thử tải tệp nhập thật qua giao diện (chỉ kiểm qua `Application.import_batch`), chưa thử Excel.
- Phần giám hộ không lưu được khi chỉ có một phần thông tin vì `NGUOI_LIEN_HE` bắt buộc đủ cột; muốn giữ nháp từng ô cần đổi schema.
- Bản demo mở bằng tệp (`mh-04/app.js`) giữ luồng "Lập đợt tiếp nhận" cũ. Ảnh `docs/slides/img/mh-04.png` chụp trước khi có nút mới.
- Không xóa được giấy tờ hay giám hộ nhập nhầm trong hồ sơ nháp; chỉ sửa được.

## 2026-11-30 · Audit toàn dự án sau merge `4ff8d80`

### Phạm vi

- Đã kiểm kê toàn bộ `src/`, `database/`, `tests/`, `prototype/`, `config/`, `docs/`, README, CLAUDE và các tệp tham chiếu trong kho.
- Đã đọc các báo cáo audit trước để giữ nguyên các finding lịch sử và các mục còn mở.
- Hai báo cáo tổng hợp mới là `docs/AUDIT_REPORT.md` và `docs/AUDIT_COVERAGE.md`.

### Ba lượt kiểm tra

| Nhóm | Lượt 1 | Lượt 2 | Lượt 3 | Bằng chứng |
| --- | --- | --- | --- | --- |
| Mã Python, config, test | Đã kiểm tra cú pháp, nhánh, exception và input/output | Đã đối chiếu module, contract, transaction, API và test | Đã chạy ca biên, rollback, quyền và dữ liệu sai | `compileall`, `test_architecture.py`, toàn bộ `tests/` |
| Schema, seed, database | Đã kiểm tra bảng, FK, CHECK, UNIQUE, index, trigger | Đã đối chiếu ERD, DFD, repositories và seed | Đã chạy duplicate, missing FK, date/amount/state boundary | `database/test_constraints.py` |
| Prototype và thiết kế | Đã kiểm tra 14 màn hình, shared JS, action keys và HTML | Đã đối chiếu screen-map, scenario, API và roles | Đã dùng các ca UI đã ghi ở các entry trước, giữ các giới hạn chưa xác nhận | `node --check`, các entry C-01–C-29 |
| Survey, UC, BFD, DFD, ERD, traceability, forms | Đã kiểm tra element-level theo tài liệu hiện có | Đã đối chiếu mã, luồng, store, schema và code | Đã thử boundary nghiệp vụ và ghi ambiguity | Các entry A-01–A-20, B-01–B-16 |

### Kết quả

- `python -I database/build_demo_db.py`: đạt.
- `python -I database/test_constraints.py`: đạt toàn bộ.
- `python -m unittest discover -s tests -t .`: **163/163 đạt**.
- `python -m compileall -q src tests database prototype`: đạt.
- `node --check` trên mọi JavaScript: đạt.
- HTTP integration localhost: đạt sau khi môi trường cho phép socket localhost.
- Seed hiện có 54 bảng vật lý, 133 dòng, 52 bảng có dữ liệu.
- Không phát hiện defect mới đã xác nhận trong code/schema/test sau regression. Các mục A-09, A-10, A-11, A-12, A-15, A-16, A-18, A-19, A-20 vẫn mở và không được đánh dấu đã sửa.

### Chưa kiểm chứng

- Chưa benchmark tải lớn hoặc profiling.
- Chưa xác nhận screen reader thật, máy in thật, Excel thật sau export và toàn bộ viewport.
- Các ambiguity tài liệu/model cần chủ sở hữu nghiệp vụ hoặc giảng viên chốt trước khi sửa.

Mỗi lần kiểm tra ghi phạm vi, phần tử đã soát, các lượt đã làm, ca biên đã xét, bằng chứng và phần chưa kiểm chứng. Lần kiểm tra trước sạch không phải là bằng chứng.

## 2026-11-29 · DFD và ERD của TV1

### Phạm vi

- `docs/analysis/diagrams/dfd-he-thong.md` (926 dòng) và `docs/analysis/diagrams/erd-he-thong.md` (190 dòng) tại `origin/main` commit `1608d4b` (tác giả TV1). Hai file **không có** trên `docs/analysis/member-1`; chúng được commit thẳng vào `main`.
- Phụ thuộc đã đọc: `bfd-toan-he-thong.md`, `docs/analysis/README.md`, `traceability.md` phần 5, survey `README.md` §3–§8, các dòng quy tắc QT-HS-03–06, QT-XL-01–05, QT-DD-02–07, QT-PC-01–06, QT-HP-01–07, QT-SA-01–06, QT-DT-01–07, QT-BC-04–06, UC-02, UC-06, UC-07, UC-09, UC-12, UC-13, UC-14, UC-15, UC-18 (luồng, dữ liệu giao dịch, ca kiểm thử).
- Không có lần kiểm tra trước trong nhật ký này.

### Phần tử đã soát và lượt đã làm

| Thành phần | Phần tử | Lượt 1 | Lượt 2 | Lượt 3 |
| --- | --- | --- | --- | --- |
| DFD mức ngữ cảnh | 11 nút, 17 cạnh, 17 dòng bảng gói | Có | Có | Có |
| DFD mức đỉnh | 10 hình, 184 cạnh (179 cạnh phân biệt), 10 kho | Có | Có | Có |
| DFD mức dưới | 10 hình, 206 cạnh, 43 xử lý, 10 bảng lá → F → UC | Có | Có | Có |
| DFD §4, §5 | 5 dòng quy tắc, 11 dòng gói, câu đếm, danh sách thực thể ứng viên | Có | Có | Có |
| ERD | 47 thực thể, 4 hình, 69 FK, 5 ràng buộc và 3 đoạn bổ sung | Có | Có | Có |

### Bằng chứng tự động (script trong scratchpad, không đưa vào repo)

- Phân tích cú pháp 21 khối mermaid DFD: không có nút chưa khai báo, nút thừa, cạnh trùng, mã nút đổi tên giữa các hình.
- Ngữ cảnh ↔ mức đỉnh: 17 gói khớp đủ 86 luồng tác nhân, không thừa, không thiếu.
- Mức đỉnh ↔ mức dưới: thay lá bằng cha và gộp 11 gói §5, khôi phục đúng 179 cạnh; cạnh giữa hai tiến trình có mặt ở cả hai hình.
- 43 lá đều có ít nhất một vào và một ra. Tên lá, mã F và UC khớp 43/43 với `bfd-toan-he-thong.md` §3.
- Mỗi kho D1–D10 chỉ có một tiến trình ghi (D1←1.0, D2←2.0, …, D10←10.0).
- ERD: 47 dòng bảng, số thực thể theo kho 8, 8, 1, 3, 3, 2, 8, 7, 2, 5 đúng như khai báo. 69 FK trong bảng khớp 69 cạnh trong hình, cùng bảng cha, cùng tính tùy chọn (`?` ↔ `|o`).

### Lỗi tìm thấy

Mức độ: **Cao** làm sai nghiệp vụ hoặc không lưu được dữ liệu mà UC yêu cầu; **Vừa** thiếu luồng, ràng buộc hoặc lệch quy ước; **Thấp** chuẩn hóa, đặt tên.

| Mã | Mức | Vị trí | Lỗi | Bằng chứng |
| --- | --- | --- | --- | --- |
| A-01 | Cao | ERD:107 | `DIEU_CHINH_SUAT` bắt buộc gắn một `CHI_TIET_SUAT` (một trẻ), trong khi UC-15 điều chỉnh theo số tổng của bảng chốt và bếp xác nhận một phần. Không lưu được ca "giảm 23", "giảm 20 rồi giảm tiếp 5", cũng không có chỗ cho cả số đề nghị và số bếp xác nhận. | UC-15:24–25, 44–45 |
| A-02 | Cao | ERD:98, 177 | Yêu cầu nhận trẻ hộ bị gộp vào `LUOT_GIAO_NHAN`. UC-09 có hồ sơ xác minh riêng (`Chờ xác minh` → `Chờ duyệt` → duyệt/từ chối, mã duyệt) có trước lượt trả. Người nhận hộ không thuộc `NGUOI_LIEN_HE` (D2, chủ là NV01) nên hoặc NV08 phải ghi vào D2 (phạm nguyên tắc một chủ dữ liệu), hoặc không lưu được danh tính. Thiếu người duyệt hủy lượt trả (QT-DT-07). DFD §5 còn liệt kê "Phiếu duyệt ngoại lệ" nhưng ERD không có. | UC-09:24–28, 38, 50; QT-DT-07; DFD:925 |
| A-03 | Cao | ERD:100–101, 176 | Chuyển lớp hồi tố làm dòng `CHUYEN_CAN_NGAY` đã khóa vi phạm ràng buộc "khoảng xếp lớp khớp lớp và ngày". `DE_NGHI_DIEU_CHINH` chỉ có giá trị trước/sau, không trỏ được lớp hoặc `NGAY_LOP` đích như UC-14 yêu cầu. Ràng buộc "một dòng mỗi trẻ/ngày" đặt trên thuộc tính suy ra qua hai FK (`xepLop.tre`, `ngayLop.ngày`) nên không khai báo được bằng khóa duy nhất. | UC-14:25; UC-12:44 |
| A-04 | Cao | ERD:138 | Không có thực thể miễn giảm đã duyệt theo trẻ và khoảng hiệu lực. `KHOAN_PHAI_THU` chỉ có một thuộc tính "miễn giảm", không biểu diễn được ca hai loại miễn giảm cùng lúc. | QT-HP-03; UC-06:20, 54 |
| A-05 | Cao | ERD:141 | `CHUNG_TU_DIEU_CHINH.khoanGoc` bắt buộc nên không hoàn được số dư có (phần thu thừa không phân bổ vào khoản nào). Số dư có không được biểu diễn ở đâu. | QT-HP-07; UC-07:24, 58 |
| A-06 | Cao | ERD:183 | Ràng buộc 5 đòi mỗi lần ghi ở D2–D9 tạo số phiên theo khóa nguồn và phạm vi trước/sau, nhưng chỉ `CHUYEN_CAN_NGAY` có "phiên sửa". Không thực thể nào lưu nhật ký phiên và phạm vi đó, nên `NGUON_ANH_CHUP` không có gì để so. | ERD:100, 171, 183 |
| A-07 | Cao | ERD:97, 187 | `BAO_NGHI.den_ngay` "bao gồm hai đầu" tạo ngoại lệ thứ hai cho quy ước ngày kết thúc, trong khi survey §3 nói QT-HS-05 là ngoại lệ duy nhất. | survey README:90 |
| A-08 | Vừa | ERD:54, 178 | `GIAY_UY_QUYEN` ghi "từ ngày, đến ngày" và ràng buộc 3 nói "ngày cuối ghi trên giấy vẫn có giá trị hết ngày" mà không nói giá trị lưu là `Đến ngày + 1`. Dễ lệch một ngày so với UC-16. | UC-16:23; traceability:86 |
| A-09 | Vừa | ERD:103–106 | `BUA_AN` thuộc một phiên `THUC_DON`. Khi thực đơn được sửa và duyệt lại (UC-18), phản hồi và bảng chốt bám phiên cũ; "mỗi lớp/bữa một bảng chốt" không được bảo đảm qua `(bua, ngayLop)`; không có ràng buộc `BUA_AN.ngày = NGAY_LOP.ngày`. | UC-18:23, 39 |
| A-10 | Vừa | ERD:103 | "Danh sách món" là thuộc tính đa trị (vi phạm 1NF) và không có cấu trúc món để đối chiếu dị ứng. | YC-SA-02 |
| A-11 | Vừa | ERD:53 | Thiếu ràng buộc tối đa một giám hộ chính có hiệu lực cho mỗi trẻ tại một ngày; NV06 và NV08 đều đọc "giám hộ chính". | survey README:150, 194 |
| A-12 | Vừa | DFD:48, 319, 741 | "Xác nhận lịch đón về trước bữa" dùng "đón" cho chiều về, trái thuật ngữ survey §3. | survey README:83–84 |
| A-13 | Cao | DFD toàn bộ | Người duyệt không bao giờ nhận yêu cầu: BGH-ra chỉ có 5 thành phần trong khi BGH-vào có 21 quyết định; DC, DX, TR không có luồng ra; 10.3 "Xem, phản hồi, duyệt" không có luồng phiên bản tới BGH; bếp gửi "Xác nhận điều chỉnh" ở 8.4 mà không nhận đề nghị điều chỉnh; 8.4 không ghi điều chỉnh vào D8. | DFD:24–61, 752–755, 860–865 |
| A-14 | Cao | DFD mức dưới | Xử lý thiếu luồng đọc để kiểm tra quy tắc: 3.2 và 3.3 không đọc D1 (chỉ tiêu, trần Điều 15, lớp hoạt động); 6.3 không đọc D1 (lịch học để đếm ≤5 ngày làm việc), D5 (đủ điều kiện dạy thay), D6 (QT-PC-02); 2.4 không đọc D2 (giám hộ của chính trẻ); 9.1 không đọc gì; 7.3 không đọc D2 (giám hộ chính trên biên lai); 7.4 không đọc D7 (khoản gốc, số dư có); 8.1 không đọc D1 (danh mục bữa). | DFD:528–542, 650–653, 489–490, 787–790, 697–700, 701–703, 735–737; UC-07:48; UC-18:9 |
| A-15 | Vừa | DFD:174, 539 | "Định mức giáo viên khi trẻ quay lại" đọc từ D6, nhưng định mức thuộc D1 (UC-02). 6.1 cũng không đọc định mức D1 cho QT-PC-03. | UC-02:14 |
| A-16 | Vừa | DFD:573–577 | 4.1 không ghi D4; D4 chỉ nhận "Bản bàn giao và bảng chuyên cần đã khóa". Danh sách có mặt đến 07:30 mà 8.3 đọc từ D4 không được luồng nào ghi trước. | UC-13:17; UC-15:14 |
| A-17 | Thấp | ERD:13; DFD:110 | Biểu phí, miễn giảm và lớp nằm trong D1 do 1.0 ghi, trong khi survey §6 và UC-02 nói Kế toán và Văn phòng (NV02) là chủ. Bảng kho ERD còn ghi UC-02 cho D7 dù UC-02 không ghi D7. | survey README:187, 191; UC-02:16 |
| A-18 | Thấp | ERD:164 | RBAC không có thực thể vai trò; "vai trò" là thuộc tính của `CAP_QUYEN`. | Checklist ≥3 vai trò |
| A-19 | Thấp | ERD:189 | Các trường người lập/ghi/duyệt là FK ẩn tới `TAI_KHOAN`, không có trong cột FK hay hình; `LUU_Y` thiếu hẳn các trường này. | ERD:55, 189 |
| A-20 | Thấp | ERD:56, 63, 98 | Phụ thuộc bắc cầu: `LOP` giữ năm học, nhóm tuổi dạng chữ thay vì FK danh mục; `PHAN_CONG` giữ cả ca và giờ; `LUOT_GIAO_NHAN.nguoi` trùng với `giamHo.nguoi` hoặc `uyQuyen.nguoiNhan`. | — |

### Ca biên đã xét

- Ngày: QT-HS-05 `Đến ngày + 1` (A-08), báo nghỉ một ngày `tu_ngay = den_ngay` (A-07), chuyển lớp hiệu lực ngày 15 nhập ngày 18 khi 15–17 đã khóa (A-03).
- Mốc giờ: đến đúng 07:30 có suất sáng, đúng 08:30 gắn cờ đến muộn, đúng 09:00 tạo đề nghị. ERD và DFD không mâu thuẫn với các mốc này; chưa có thuộc tính lưu ảnh 07:30 (A-16).
- Số lượng: số cần giao không âm, giảm vượt số cần giao (A-01); hai miễn giảm vượt tổng khoản (A-04); thu thừa 300.000 rồi hoàn khi thôi học (A-05).
- Sĩ số: chuyển vào lớp đã đủ trần (Lá 1 = 35) không kiểm được ở 3.2 vì thiếu luồng đọc D1 (A-14).
- Trạng thái: yêu cầu nhận trẻ hộ bị từ chối, hủy lượt trả cần duyệt (A-02); thực đơn trả lại rồi duyệt phiên mới sau khi đã có phản hồi hoặc đã chốt (A-09).

### Kết quả sửa (cùng ngày, nhánh `docs/analysis/member-2` sau khi fast-forward lên `main` `1608d4b`)

Đã sửa 9 lỗi mức Cao. Lỗi mức Vừa và Thấp giữ nguyên, trừ hai lỗi được sửa kèm vì nằm cùng dòng.

| Mã | Kết quả | Cách sửa |
| --- | --- | --- |
| A-01 | Đã sửa | `DIEU_CHINH_SUAT` thuộc `CHOT_SUAT`, `chiTiet` tùy chọn, lưu riêng số đề nghị và số bếp xác nhận. Ràng buộc 4 nêu cách tính số cần giao và chặn giảm vượt. |
| A-02 | Đã sửa | Thêm `YEU_CAU_NHAN_HO` (D9) giữ danh tính người nhận hộ, xác minh và duyệt. `LUOT_GIAO_NHAN.yeuCau` là căn cứ thứ ba, thêm người duyệt hủy lượt trả. Ràng buộc 2 cấm NV08 ghi vào `NGUOI_LIEN_HE`. |
| A-03 | Đã sửa | `CHUYEN_CAN_NGAY` có khóa duy nhất (mã trẻ, ngày) trên dòng hiệu lực, trạng thái dòng và `thayThe`. `DE_NGHI_DIEU_CHINH` có `ngayLopDich`, `xepLopDich`, `chuyenCan` tùy chọn. |
| A-04 | Đã sửa | Thêm `MIEN_GIAM_TRE` (D7). Dòng miễn giảm trên `KHOAN_PHAI_THU` mang số âm, trỏ quyết định và khoản được giảm. DFD 7.1 ghi D7, 7.2 đọc lại. UC-02 bước 3 và dữ liệu giao dịch nêu đơn miễn giảm theo trẻ. |
| A-05 | Đã sửa | `CHUNG_TU_DIEU_CHINH` có `tre`, `khoanGoc` tùy chọn. Ràng buộc 4 định nghĩa số dư có là giá trị tính, không âm, và cho hoàn số dư có không cần khoản gốc. |
| A-06 | Đã sửa | D2–D9 có thuộc tính chung `phiên`, `lúc ghi`. Ràng buộc 5 và DFD §4 phát hiện thay đổi bằng cách chạy lại điều kiện lọc đã lưu, so khóa và phiên. |
| A-07 | Đã sửa | `BAO_NGHI.den_ngay` theo quy ước chung; báo nghỉ một ngày 14/10 lưu đến 15/10. |
| A-08 | Đã sửa kèm | `GIAY_UY_QUYEN` và ràng buộc 3 nói rõ lưu `Đến ngày + 1`. |
| A-13 | Đã sửa | Thêm 13 luồng yêu cầu chờ duyệt ở mức đỉnh tới BGH, DC, DX và bếp, gói mới DC-ra, DX-ra, 6 gói mới ở §5, và luồng 8.4 ghi điều chỉnh vào D8. TR và GV vẫn chưa có luồng danh sách làm việc (không phải người duyệt). |
| A-14 | Đã sửa | Thêm luồng đọc: D1→3.2, 3.3, 6.3, 8.1; D5, D6→6.3; D2→2.4, 7.1, 7.3; D3, D6→9.1; D7→7.4. |
| A-17 | Một phần | D7 có `MIEN_GIAM_TRE` do UC-02 (F1.6.1) ghi, nên dòng UC-02 của D7 nay đúng. Biểu phí và lớp vẫn ở D1. |

Kiểm tra lại sau khi sửa (script):

- DFD: 19 gói ngữ cảnh ↔ 101 luồng tác nhân, mức dưới khôi phục đủ 199 cạnh phân biệt, 37 thành phần gói, 43 lá đều có vào và ra, tên lá và UC vẫn khớp BFD 43/43, mỗi kho vẫn một tiến trình ghi.
- ERD: 49 thực thể, theo kho 8, 8, 1, 3, 3, 2, 9, 7, 3, 5; 81 FK khớp 81 cạnh, cùng bảng cha và tính tùy chọn.
- Đã cập nhật số đếm ở `docs/analysis/README.md` (199 cạnh, 49 thực thể) và `CLAUDE.md`.
- File giữ UTF-8 không BOM, CRLF.

Còn mở: A-09, A-10, A-11, A-12, A-15, A-16 (ERD đã có thuộc tính có mặt tại mốc chốt bữa sáng, DFD chưa có luồng ghi), A-18, A-19, A-20. Chưa xem hình mermaid đã render.

### Chưa kiểm chứng

- Chưa đối chiếu từng giá trị trong Mẫu 01–08 với thuộc tính ERD.
- Chưa soát UC-01, 03, 04, 05, 08, 10, 11, 16, 17 ở mức từng bước so với DFD; chỉ đối chiếu qua bảng lá và grep.
- Chưa xét đổi cấu hình mốc giờ có hiệu lực ngay trong ngày sau khi `NGAY_LOP` đã tạo.
- Chưa xét trẻ có hai lượt đón và hai lượt trả trong cùng ngày (ghép cặp lượt trả với lượt đón không có FK).
- `bfd-tv1.md` chỉ được grep, chưa đọc toàn bộ.

## 2026-11-29 · Đối chiếu DFD/ERD giữa `docs/analysis/member-2` và `origin/main`

### Phạm vi

- `docs/analysis/member-2` tại `5931152` và `origin/main` tại `06672e0`. Gốc chung `1608d4b`. Sau gốc, `main` có `b44358f` (cập nhật ERD), `b64b314` (schema SQLite, seed, test) và `06672e0` (siết ràng buộc). Nhánh này có `5931152` (sửa A-01–A-08, A-13, A-14).
- Đã đọc: diff ERD và `docs/analysis/README.md` của hai phía từ gốc chung, DFD hai phía (grep luồng D6, D7, D9, D10 và §4–§5), danh sách bảng và các bảng `BAO_NGHI`, `GIAY_UY_QUYEN`, `CHUYEN_CAN_NGAY`, `DIEU_CHINH_SUAT`, `LUOT_GIAO_NHAN`, `SO_DU_CO`, `PHIEN_NGUON_BAO_CAO` trong `database/schema_sqlite.sql` của `main`.
- `git merge-tree HEAD origin/main`: xung đột nội dung ở `erd-he-thong.md` và `docs/analysis/README.md`. `dfd-he-thong.md` không xung đột về git vì `main` không sửa DFD sau gốc.

### Hai bản ERD tách nhau

| Nội dung | `origin/main` | `docs/analysis/member-2` |
| --- | --- | --- |
| Số thực thể | 51 (8, 8, 1, 3, 3, 3, 10, 7, 2, 6) | 49 (8, 8, 1, 3, 3, 2, 9, 7, 3, 5) |
| D6 | Thêm `PHUONG_AN_PHAN_CONG`, `PHAN_CONG.phuongAn`, `thayThe` | Không đổi |
| D7 số dư có (A-05) | Lưu `SO_DU_CO` theo phiếu và `SU_DUNG_SO_DU_CO` | Không lưu, tính từ phiếu, phân bổ, dòng trừ số dư và chứng từ hoàn; `CHUNG_TU_DIEU_CHINH.tre` |
| D7 miễn giảm (A-04) | Không có thực thể, `KHOAN_PHAI_THU.mien_giam` | `MIEN_GIAM_TRE`, dòng miễn giảm số âm |
| D9 nhận trẻ hộ (A-02) | Không có | `YEU_CAU_NHAN_HO`, `LUOT_GIAO_NHAN.yeuCau` |
| D4, D8 (A-01, A-03) | Như gốc | `CHUYEN_CAN_NGAY.thayThe`, khóa (mã trẻ, ngày); `DIEU_CHINH_SUAT.bangChot` |
| Ngày kết thúc (A-07, A-08) | `BAO_NGHI` bao gồm hai đầu; schema `tu_ngay <= den_ngay` | Cuối mở, `den_ngay > tu_ngay`; ủy quyền lưu `Đến ngày + 1` |
| Phiên nguồn báo cáo (A-06) | `PHIEN_NGUON_BAO_CAO` tại D10, lưu phạm vi trước/sau | Thuộc tính chung `phiên`, `lúc ghi` trên D2–D9, chạy lại điều kiện lọc, ghi rõ không cần lưu phạm vi trước/sau |

### Lỗi tìm thấy

| Mã | Mức | Vị trí | Lỗi | Bằng chứng |
| --- | --- | --- | --- | --- |
| B-01 | Cao | ERD hai nhánh | Hai cách sửa A-05 loại trừ nhau: `main` lưu số dư có thành bảng, nhánh này nói số dư có "không lưu thành cột". Gộp nguyên văn sẽ có hai nguồn sự thật cho cùng một số. | ERD main §Số dư có; ERD member-2 ràng buộc 4 |
| B-02 | Cao | ERD hai nhánh | Hai cách sửa A-06 loại trừ nhau: `PHIEN_NGUON_BAO_CAO` lưu phạm vi trước/sau, nhánh này nói không cần lưu. DFD §4 của mỗi nhánh khớp với ERD của chính nhánh đó (main: "đối chiếu phạm vi cũ/mới"; member-2: "chạy lại điều kiện lọc"). | DFD main:903; DFD member-2:967 |
| B-03 | Cao | ERD `main` × DFD | `PHIEN_NGUON_BAO_CAO` thuộc D10 nhưng được ghi "cùng giao dịch với cập nhật nguồn" D2–D9, tức do 2.0–9.0 ghi. DFD không có luồng nào từ 2.0–9.0 vào D10, và quy ước "kho Dk chỉ do k.0 ghi" bị phá. Lỗi này có ngay trong `main`, độc lập với nhánh này. | ERD main §Lịch sử phiên nguồn; DFD: D10 chỉ nhận từ 10.x |
| B-04 | Vừa | ERD `main` × DFD | `PHUONG_AN_PHAN_CONG` lưu bản Nháp/Chờ duyệt trong D6, nhưng ở DFD (cả hai nhánh) 6.1 "Lập phương án phân công" chỉ đọc D6, chỉ 6.2 ghi "Lịch phân công có hiệu lực". Thiếu luồng 6.1 → D6 cho bản nháp. | DFD member-2:688, 701 |
| B-05 | Vừa | DFD member-2 × ERD `main` | DFD nhánh này có luồng "Miễn giảm theo trẻ đã duyệt" vào D7 và "Yêu cầu nhận trẻ hộ chờ duyệt" ở 9.3, thực thể ứng viên có Yêu cầu nhận trẻ hộ, Miễn giảm theo trẻ. ERD và schema `main` không có thực thể nào lưu các luồng này. | DFD member-2:291, 735, 861, 995 |
| B-06 | Vừa | Schema `main` | Schema dựng theo ERD 51 thực thể nên mang lại các lỗi A-01, A-02, A-03, A-07 đã sửa ở nhánh này: `DIEU_CHINH_SUAT.chiTiet NOT NULL`, `muc IN (-1,1)`; không có yêu cầu nhận hộ; `CHUYEN_CAN_NGAY UNIQUE(ngayLop, xepLop)` không chặn hai dòng cùng trẻ/ngày ở hai lớp; `BAO_NGHI CHECK (tu_ngay <= den_ngay)` theo kiểu bao gồm hai đầu. | schema main:299–313, 709–720, 746–758, 765–790 |
| B-07 | Thấp | `docs/analysis/README.md` | Số thực thể 51 và 49 xung đột cùng dòng. Số cạnh mức đỉnh trên `main` vẫn là 179, nhánh này là 199. `CLAUDE.md` đang ghi 49. | README:29, 49 |

### Ca biên đã xét

- Thu thừa 300.000 rồi hoàn khi thôi học, và cấn trừ kỳ sau: cả hai cách đều biểu diễn được, nhưng không thể dùng cả hai cùng lúc (B-01).
- Chuyển lớp hồi tố khi chỉ tiêu ban đầu bằng 0: cả hai cách đều phát hiện được; cách của `main` cần quyền ghi D10 từ 3.0 (B-03).
- Báo nghỉ một ngày 14/10: `main` lưu 14/10–14/10, nhánh này lưu 14/10–15/10. Gộp schema `main` với ERD nhánh này sẽ đếm lệch một ngày.

### Chưa kiểm chứng

- Chưa đọc toàn bộ schema, seed và `test_constraints.py` của `main`; chưa chạy test.
- Chưa so từng FK của ERD `main` với hình mermaid của nó (chỉ đọc diff).
- Chưa đọc `bfd-tv1.md`, UC-05, UC-06, UC-07, UC-10 để xem UC nào đòi phương án phân công hoặc số dư có lưu riêng.

## 2026-11-29 · Gộp `main`, sửa B-01–B-07 và ảnh hưởng tới giao diện

### Phạm vi

- Nhánh `docs/analysis/member-2` sau `git merge --no-commit origin/main` (`06672e0`). Xung đột ở `erd-he-thong.md` và `docs/analysis/README.md` được gộp tay theo các quyết định bên dưới.
- Tài liệu giao diện `docs/design/screen-map.md` và `docs/design/design-system.md` lấy từ bản RAR `Kindergarten-Management-System 2.rar` (bản sao `main` tại `06672e0`, thư mục `docs/design/` chưa commit). Hai file được chép vào repo trên nhánh này và sửa tại đây.
- Đã đọc toàn bộ: ERD sau gộp, `database/schema_sqlite.sql`, `seed_demo.sql`, `test_constraints.py`, hai file thiết kế, DFD 6.0 (mức đỉnh và mức dưới) và §4–§5. Đọc theo dòng có grep: UC-01, UC-03, UC-04, UC-05, UC-06, UC-08, UC-09, UC-13, UC-14 (các bước về tạm nghỉ, `Chờ xác minh`, mật khẩu, nguồn và định mức bữa).
- Lần trước ghi "chưa đọc toàn bộ schema, chưa chạy test". Lần này đã đọc và chạy. B-17, B-18 dưới đây nằm ngoài phạm vi lần trước, không phải bị bỏ sót.

### Quyết định cho B-01–B-07

| Mã | Quyết định | Lý do |
| --- | --- | --- |
| B-01 | Giữ `SO_DU_CO` và `SU_DUNG_SO_DU_CO` của `main`. Số dư còn lại vẫn là giá trị tính (ban đầu trừ các lần dùng), không lưu thành cột. Bỏ loại khoản "trừ số dư có" của nhánh này để cấn trừ chỉ có một nơi ghi. | Sổ phát sinh cho UI MH-13 lịch sử dùng dư có mà không có hai nguồn sự thật. Schema `main` đã có trigger giới hạn. |
| B-02, B-03 | Bỏ `PHIEN_NGUON_BAO_CAO`. Dùng `phien_ghi`, `luc_cap_nhat` trên mọi bảng D2–D9 và chạy lại điều kiện lọc. | Bảng của `main` thuộc D10 nhưng do 2.0–9.0 ghi, phá quy ước một kho một tiến trình ghi (B-03). |
| B-04 | Giữ `PHUONG_AN_PHAN_CONG`. Thêm luồng 6.1 → D6 "Phương án phân công nháp và chờ duyệt" ở cả mức đỉnh và mức dưới. | UC-05 bước 1, 4, 5 và nhánh trả lại cần bản nháp/chờ duyệt theo phương án; MH-07 dựa vào nó. |
| B-05 | Giữ `YEU_CAU_NHAN_HO` và `MIEN_GIAM_TRE` của nhánh này, đưa vào schema. | DFD có luồng lưu hai loại dữ liệu này. |
| B-06 | Sửa schema theo A-01, A-02, A-03, A-07 (xem B-15 và bảng sửa). | — |
| B-07 | ERD 52 thực thể (8, 8, 1, 3, 3, 3, 11, 7, 3, 5), DFD 201 cạnh phân biệt. Đã sửa README và `CLAUDE.md`. | — |

### Ảnh hưởng giao diện và lỗi mới tìm thấy

| Mã | Mức | Vị trí | Lỗi | Kết quả |
| --- | --- | --- | --- | --- |
| B-08 | Cao | MH-07 × ERD member-2 | Luồng duyệt phương án (Nháp → Chờ duyệt → Đã duyệt, chặn tự duyệt) cần `PHUONG_AN_PHAN_CONG`, ERD nhánh này không có. | Đã sửa theo B-04. |
| B-09 | Vừa | MH-12, MH-13 | Màn hình dùng `SO_DU_CO`, `SU_DUNG_SO_DU_CO`. | Giữ theo B-01, ghi rõ dư còn dùng là số tính. |
| B-10 | Vừa | MH-14 | Ma trận màn hình liệt kê `PHIEN_NGUON_BAO_CAO`. | Bỏ khỏi ma trận, mô tả ngăn nguồn theo điều kiện lọc và phiên ghi. |
| B-11 | Vừa | MH-02, MH-12 | Đơn miễn giảm theo trẻ có luồng duyệt nhưng không có màn hình nào giữ. | Đặt ở tab miễn giảm MH-02, MH-12 đọc. |
| B-12 | Vừa | MH-08 Báo nghỉ, MH-04 ủy quyền | Ngày kết thúc lưu cuối mở, form nhập theo ngày ghi trên giấy. Không quy định cách chuyển sẽ lệch một ngày. | Form nhập kiểu bao gồm, hệ thống cộng một ngày khi lưu. |
| B-13 | Vừa | MH-09 | Chưa có đề nghị loại "Ghi đúng lớp" và dòng `Đã thay thế` của A-03. | Đã thêm vào screen-map và design-system. |
| B-14 | Vừa | ERD hai nhánh, schema | Dạy thay do tạm nghỉ NV04 (UC-05 PDT-2026-10-01) không có căn cứ: `PHAN_CONG` chỉ có `donNghi`, schema bắt buộc `donNghi`. | `PHAN_CONG.bienDong`, CHECK đúng một căn cứ, trigger kiểm giáo viên và khoảng. |
| B-15 | Cao | Schema `main` | `CHUYEN_CAN_NGAY.ket_qua` thiếu `Chờ xác minh` (UC-13 khóa cả dòng `Chờ xác minh`). `DIEU_CHINH_SUAT`, `LUOT_GIAO_NHAN`, `BAO_NGHI` theo bản gốc (A-01, A-02, A-07). | Đã sửa, xem bảng dưới. |
| B-16 | Thấp | ERD, schema | `TAI_KHOAN` không có mật khẩu băm (UC-01 nhập mật khẩu); `CAU_HINH` không có nguồn danh sách và định mức từng bữa (UC-03 bước 3). | Đã thêm. Seed dùng giá trị khóa `!chua-dat`. |
| B-17 | Vừa | Schema `main` | ERD nói mọi thực thể D2–D9 có `phiên`, `lúc ghi`, schema không có, nên không phát hiện được nguồn đổi sau khi bỏ `PHIEN_NGUON_BAO_CAO`. | 39 bảng có `phien_ghi`, `luc_cap_nhat` và trigger tự tăng. |
| B-18 | Vừa | Schema `main` | Chín bảng khoảng hiệu lực cuối mở (`HIEU_LUC_LOP`, `DANH_MUC`, `CAU_HINH`, `GIAM_HO`, `GIAY_UY_QUYEN`, `LUU_Y`, `BIEN_DONG_NHAN_SU`, `DON_NGHI`, `BAO_NGHI`) dùng `tu_ngay <= den_ngay`, cho phép khoảng rỗng. | Đổi thành `<`. `KY_THU` giữ `<=` vì lưu ngày cuối bao gồm. |
| B-19 | Thấp | Seed `main` | `DON_NGHI` 16/10–16/10, `BAO_NGHI` 12/10–13/10, `GIAY_UY_QUYEN` đến 12/10 lưu kiểu bao gồm. | Lưu 16/10–17/10, 12/10–14/10, đến 13/10. |

### Sửa trong schema, seed và test

- Bảng mới: `YEU_CAU_NHAN_HO`, `MIEN_GIAM_TRE`. Bỏ `PHIEN_NGUON_BAO_CAO` và hai trigger giữ lịch sử của nó. `NGUON_ANH_CHUP` thay `phienNguon` bằng `khoa_nguon`, `phien_nguon` (cùng trống hoặc cùng có).
- `CHUYEN_CAN_NGAY`: `tre`, `ngay_hoc` sao chép, chỉ mục duy nhất (trẻ, ngày) trên dòng `Hiệu lực`, `thayThe`, `trang_thai_dong`, `co_mat_moc_sang`, `Chờ xác minh`. `DE_NGHI_DIEU_CHINH`: `loai`, `ngayLopDich`, `xepLopDich`, `chuyenCan` tùy chọn. Trigger `giu_xep_lop_da_diem_danh` cho rút ngắn khoảng khi ngày bị ảnh hưởng đã có đề nghị ghi đúng lớp chưa bị từ chối.
- `LUOT_GIAO_NHAN`: `yeuCau`, `Chờ duyệt hủy`, người duyệt hủy khác người đề nghị, đúng một căn cứ trả; trigger kiểm lượt đón trước đó, hiệu lực giám hộ/ủy quyền (cuối mở, thu hồi tức thời) và yêu cầu đã duyệt; chặn hủy đón khi còn lượt trả.
- `DIEU_CHINH_SUAT`: `bangChot`, `chiTiet` tùy chọn, số đề nghị/xác nhận, bốn trạng thái, trigger chặn số cần giao âm. `CHUNG_TU_DIEU_CHINH`: `tre`, loại cố định, `Từ chối` kèm lý do, chặn tự duyệt. `KHOAN_PHAI_THU`: bỏ cột `mien_giam`, thêm dòng `Miễn giảm` số âm với trigger kiểm đơn đã duyệt, kỳ và số còn phải nộp không âm; trigger phân bổ và cấn trừ tính cả miễn giảm.
- Test: 84 kiểm tra PASS (`python -I database/build_demo_db.py`, rồi `python -I database/test_constraints.py`).

### Bằng chứng tự động

- ERD: 52 dòng bảng, theo kho 8, 8, 1, 3, 3, 3, 11, 7, 3, 5; 88 FK trong bảng khớp 88 cạnh hình, cùng bảng cha và tính tùy chọn; không còn dấu xung đột.
- DFD: mức đỉnh 206 cạnh, 201 phân biệt; thay lá bằng cha và gộp gói §5 khôi phục đúng 201 cạnh, không thừa, không thiếu.
- Schema dựng từ đầu cùng seed không lỗi; 52 bảng khớp đúng tên ERD; mọi kho có dữ liệu; `PRAGMA integrity_check` và `foreign_key_check` sạch.
- Mọi tên bảng trong ma trận màn hình có trong schema (trừ `PHIEN_NGUON_BAO_CAO` ở bảng lịch sử đối chiếu).

### Ca biên đã xét (có test)

- Ủy quyền ghi đến hết 12/10: trả ngày 12/10 được (seed), trả ngày 13/10 bị chặn; sai người nhận bị chặn; khoảng rỗng `tu = den` bị chặn.
- Báo nghỉ 12/10–13/10 lưu đến 14/10: phủ 12/10 và 13/10, không phủ 14/10; báo nghỉ khoảng rỗng bị chặn.
- Suất ăn: cần giao 1, giảm xác nhận 1 về đúng 0 được, giảm 2 bị chặn; một phần bằng số đề nghị, từ chối có số xác nhận > 0 bị chặn; điều chỉnh nhóm không gắn trẻ được.
- Miễn giảm: đơn chờ duyệt bị chặn; khoản còn 3.400.000 (đã cấn 300.000): giảm 3.400.000 về đúng 0 được, 3.400.001 bị chặn; dòng dương bị chặn; kỳ chưa tới bị chặn; `tu_ky = den_ky` bị chặn.
- Nhận trẻ hộ: dùng lại yêu cầu, yêu cầu chưa duyệt, duyệt khi chưa xác minh, yêu cầu gắn lượt đón đã hủy đều bị chặn. Trả khi chưa có lượt đón trong ngày, trả có hai căn cứ bị chặn.
- Hủy lượt trả thiếu người duyệt hoặc tự duyệt bị chặn; hủy lượt đón khi còn lượt trả bị chặn.
- Dạy thay: hai căn cứ, căn cứ của giáo viên khác, vượt khoảng tạm nghỉ, tự duyệt bị chặn; dạy thay 19/10–02/11 theo tạm nghỉ 19/10–02/11 được.
- Hồi tố A-03: T02 có dòng `Chờ xác minh` đã khóa ở lớp A ngày 14/10, chuyển sang lớp B từ 14/10. Rút ngắn khoảng không có đề nghị bị chặn; có đề nghị ghi đúng lớp thì được; dòng thay thế ở lớp B được, còn đúng một dòng hiệu lực; mở lại dòng cũ bị chặn.
- Phiên ghi: dòng xếp lớp bị rút ngắn có `phien_ghi` 2, dòng mới có 1.

### Chưa kiểm chứng

- Chưa xem hình mermaid đã render.
- Chưa có test cho chuyển trạng thái `Chờ duyệt` → `Đã duyệt` của phương án qua trigger `duyet_phuong_an` sau khi thêm `bienDong` (test cũ vẫn PASS qua seed).
- `luc_cap_nhat` lấy giờ máy khi chạy seed, nên ca so `lúc ghi` với `luc_gui` không có test cố định.
- So sánh kỳ miễn giảm dùng chuỗi mã kỳ `YYYY-MM`; mã kỳ khác định dạng sẽ so sai.
- Seed có 117 dòng, dưới mức ≥120 của checklist.
- Còn mở từ lần đầu: A-09, A-10, A-11 (tối đa một giám hộ chính), A-12, A-15, A-16, A-18, A-19, A-20.
- Bản `docs/design/` trong RAR vẫn là bản cũ; nếu tiếp tục sửa ở đó sẽ lệch với repo.
- `traceability.md` và các UC không nêu tên thực thể nên không đổi; chưa đọc lại toàn bộ UC-07, UC-10 sau quyết định B-01, B-02.

## 2026-11-29 · Giao diện prototype của TV1 (`origin/feat/ui-prototype`)

### Phạm vi

- Nhánh `docs/analysis/member-1` (`00c59e8`) không có giao diện. Giao diện của TV1 nằm ở `origin/feat/ui-prototype` (`98e71dd`, CAMEL1204), thư mục `prototype/`: `index.html`, `shared/` (base.css, styles.css, navigation.js, screen.js) và 14 màn `mh-01`–`mh-14`.
- Đọc toàn bộ JS và HTML của 14 màn, `PROGRESS.md`, `docs/design/screen-map.md` của nhánh đó. Đối chiếu dữ liệu mẫu giữa các màn và với `database/seed_demo.sql` của cùng nhánh.
- Chạy prototype bằng `python -m http.server` trong một worktree tách riêng (scratchpad) và kiểm tra trong trình duyệt tích hợp. Không sửa file nào trên nhánh của TV1.
- Đã làm cả ba lượt: từng màn, liên màn (màn ↔ màn ↔ seed ↔ screen-map) và ca biên.

### Bằng chứng tự động (script trong trình duyệt, không đưa vào repo)

- 14 màn × mọi vai trò mẫu, khổ 375 px và 1280 px: không lỗi JS, không phần tử tràn khung ngoài bảng cuộn, không chuỗi `undefined`/`NaN` trong danh sách hay ngăn chi tiết.
- Các lỗi ghi "đã chạy" dưới đây được tái hiện bằng thao tác thật trên màn (mở ngăn, chọn thao tác, điền form, gửi).

### Lỗi tìm thấy

| Mã | Mức | Vị trí | Lỗi | Kiểm chứng |
| --- | --- | --- | --- | --- |
| C-01 | Cao | MH-05 `app.js:34,75` | Kiểm trần sĩ số chỉ tại ngày hiệu lực của biến động. Duyệt T01 sang B từ 19/10, rồi duyệt T04 xếp vào B từ 13/10: lớp B ngày 19/10 thành 30/29. | Đã chạy |
| C-02 | Cao | MH-08 `app.js:424–447` | Ghi lượt đón cho ngày tương lai (20/10) và giờ ngoài khung (03:00) đều được. Không kiểm giờ với khung đón 07:00–08:30 hay giờ hiện tại. | Đã chạy |
| C-03 | Cao | MH-12 `app.js:34–41,56–63` | KT tự gõ số ngày có mặt và tự chọn "Đã khóa hết", "Đã xử lý" để gỡ treo. Trái QT-HP-05, screen-map luồng 5 (lấy từ MH-09) và quy tắc một chủ dữ liệu. Sửa được khi bảng đang `Chờ duyệt` (PT02 3.850.000 → 4.275.000 đ). Kỳ xử lý 08/2026 sớm hơn kỳ gốc 10/2026 vẫn nhận. | Đã chạy |
| C-04 | Cao | MH-09 `app.js:25–29` ↔ MH-08 `app.js:62` | T01 ngày 13/10: GN-04 ghi lúc 09:03 sau mốc khóa nhưng kết quả `Có mặt` phiên 1, không có đề nghị nào. Screen-map MH-09 yêu cầu tạo đề nghị `Đổi kết quả`. MH-08 lại hiện "Chờ duyệt điều chỉnh" cho GN-04; seed ghi `phien` 2. | Đã chạy |
| C-05 | Cao | MH-04, 05, 08, 09, 12 | Dữ liệu trẻ và lớp lệch giữa các màn. T04 là Thiên Phúc (MH-04, 05) hay Khánh Linh (MH-08, 09). T03 chưa đủ điều kiện, chưa xếp lớp, học từ 19/10 (MH-04, 05) nhưng có lượt đón 13/10 (MH-08) và bảng phải thu 10/2026 (MH-12). T06 thôi học từ 12/10 ở lớp B (MH-05), có đón/trả ở LA1 ngày 13/10 (MH-08), thuộc lớp B (MH-09). T05 bảo lưu (MH-05), đón 09:04 (MH-08), bàn giao `Có mặt` (MH-09). Lớp A/B "4–5 tuổi" (MH-02, 05, seed) nhưng MH-08 gọi "Lá 1 · A", "Lá 2 · B". MH-09 T03 có lượt đón đã hủy GN-M01, MH-08 có GN-06 hợp lệ. MH-09 T04 `Chờ xác minh`, MH-08 có GN-07 đón 08:12. T04 `Chờ duyệt` ở MH-04 nhưng "đã đủ điều kiện" và xếp lớp được ở MH-05. | Đọc mã |
| C-06 | Cao | MH-08 `app.js:28` | Lớp LA1 ngày 16/10 có 36 trẻ, vượt mức 35 của Điều 15 Điều lệ và giới hạn chọn nhóm 35. | Đã chạy |
| C-07 | Cao | MH-07 `app.js:22–25` | Kiểm trùng ca chỉ so phương án có cùng ngày bắt đầu. Lập và duyệt GV01 chủ nhiệm lớp B ca sáng từ 05/10 khi GV01 đang ở lớp A ca sáng đến 14/10: được. | Đã chạy |
| C-08 | Vừa | MH-01, 06, 07, 08, seed | Người nghỉ ngày 16/10: GV01 (MH-01, MH-08), GV03 (MH-07), GV02 (seed). BD01 `Chờ xác nhận` ở MH-06 nhưng là căn cứ `Đã duyệt` ở MH-07. GV04 chứng chỉ hết hạn, thiếu giấy khám (MH-06 "Chưa đủ điều kiện") vẫn được chọn dạy thay PDT01. LC01 kết thúc 14/10 trong khi PA02 còn chờ duyệt. | Đọc mã |
| C-09 | Vừa | MH-02, 12, 13, seed | Học phí 3.500.000 (MH-12) và 3.700.000 (MH-02, MH-13, seed). Miễn giảm T01: 10% chờ duyệt (MH-02), 5% đã áp (MH-12), 50% từ 12/2026 chờ duyệt (seed); screen-map đòi đơn đã duyệt. PT02 là T02 kỳ 10 ở MH-12 nhưng kỳ 09 ở MH-13. PT01 còn `Nháp` ở MH-12 nhưng đã được BL01 phân bổ ở MH-13. Dư 300.000 đ cấn được ở cả MH-12 và MH-13, hai nơi không chung số liệu. BL01 tiền mặt (UI) và chuyển khoản (seed). T02 có BL02 4.000.000 đ trong seed, MH-13 hiện mọi khoản của T02 chưa thu. | Đọc mã |
| C-10 | Vừa | MH-02 `app.js:35` | Màn hiện ngày kết thúc đã cộng 1: DM01 "Đến 01/01/2027", DM03 "Đến 01/09/2026" trong khi giá trị ghi "Kết thúc 31/08". Trái quy ước không cho người dùng thấy ngày lưu +1. | Đã chạy |
| C-11 | Vừa | MH-11 `app.js:65–76` | Chốt 999 suất được (không so sĩ số). Thực nhận 5 > thực giao 2 được, không cảnh báo. Thực giao 2 < cần giao 999 không cảnh báo. Không hiện lưu ý dị ứng khi chốt (screen-map luồng 4). | Đã chạy |
| C-12 | Vừa | MH-04 `app.js:399–406` | Trẻ có đợt duy nhất bị từ chối, lập lại thì đợt mới mang nhãn `Tái nhập`. Mã trẻ mới sinh là T06, trùng T06 Hoàng Minh ở MH-05, MH-08. | Đã chạy |
| C-13 | Vừa | MH-05 `app.js:27–37` | `Quay lại` nhận cả trẻ đang học, đổi sang lớp khác (một lần chuyển lớp đội tên khác). Không chặn biến động trùng trạng thái (Thôi học khi đã thôi học). | Đã chạy |
| C-14 | Vừa | MH-09 `app.js:80` ↔ MH-08 `app.js:7` | GV lớp A xem và thao tác MH-09 ngày 16/10, ngày GV đó nghỉ ngắn theo MH-01, MH-08. Liên kết MH-09 → MH-08 ngày 16/10 mở trang "ngoài phạm vi", bảng trống. | Đã chạy |
| C-15 | Vừa | MH-08 `app.js:582` | Duyệt nhận trẻ hộ đặt giờ hiệu lực bằng giờ giám hộ xác nhận, không phải giờ duyệt (seed NH-01 dùng giờ duyệt 16:18). Lượt trả ghi trước lúc duyệt vẫn qua kiểm tra. | Đọc mã |
| C-16 | Vừa | MH-10 `app.js:56` | Trạng thái `Đã thông báo` của lớp A ghi lên dòng thực đơn chung, nên lớp B cũng thấy đã thông báo. Dòng cũ bị thay thế vẫn hiện cùng tên với phiên mới. | Đọc mã |
| C-17 | Vừa | MH-03 `app.js:16–24`, seed | Phiên mới không kết thúc phiên cũ; phiên từ ngày ≤ 13/10 nhận `Đã duyệt` trong khi CH01 vẫn `Đang áp dụng`. Cho lập phiên hồi tố trước ngày đã gắn. Chốt trưa/xế 10:00/13:30, seed 09:15/14:00. | Đọc mã |
| C-18 | Vừa | MH-02, MH-05, seed | Chỉ tiêu và sĩ số lớp lệch: A chỉ tiêu 28 (MH-02), 27 (MH-05), 25 (seed). B sĩ số 29 trần 30 (MH-02), sĩ số 28 trần 29 (MH-05). | Đọc mã |
| C-19 | Vừa | Nhiều màn | Mỗi màn dùng một "hôm nay": 13/10 (MH-04, 06, 08, 09), ngày ghi 16/10 (MH-05), 31/10 (MH-13), sau 03/11 (MH-14). Báo cáo mới có hạn mặc định 03/11 bị gắn `Trễ hạn` ngay. | Đọc mã |
| C-20 | Thấp | MH-01 `app.js:36` | Hai quyền cùng loại, lớp, giờ bắt đầu có cùng nhãn nút "Thu hồi · Trực NV08 · A · 07:00"; bấm nút nào cũng thu hồi quyền đầu tiên. Cấp quyền trùng ngày nghỉ ngắn không cảnh báo. | Đã chạy |
| C-21 | Thấp | MH-08, MH-01, 03, 04, 05, 06, 07, 10 | Ô ngày kiểu `date` hiện theo locale máy (thấy "10/13/2026"), không theo quy ước dd/MM/yyyy. | Đã chạy |
| C-22 | Thấp | `shared/screen.js:207` | Ngăn lập mới mọi màn đều có tiêu đề "Tạo hồ sơ" (lập phương án, ghi nhận thu, lập báo cáo…). | Đọc mã |
| C-23 | Thấp | MH-02 `app.js:43–46` | "Mở phiên mới" bấm lặp được, sinh nhiều phiên 2 nháp; phiên mới chép tóm tắt giá cũ "3.700.000 đ/tháng"; phiên cũ không kết thúc. BGH tự duyệt danh mục do chính mình lập (cần chốt). | Đọc mã |
| C-24 | Thấp | MH-11 `app.js:30` | Cảnh báo "bảng chốt được tham chiếu nằm ngoài ngữ cảnh" còn mãi sau khi người dùng tự đổi ngày/bữa. | Đọc mã |
| C-25 | Thấp | MH-14, seed | Nguồn hồi tố BC01 là `XL-B-T05`, seed là T01 chuyển sang B từ 20/10. | Đọc mã |
| C-26 | Thấp | MH-06 `app.js:39–43` | Chứng chỉ hết hạn đúng hôm nay hiện "hết hạn trong 0 ngày" và vẫn "Đủ điều kiện". Chưa chốt ngày hết hạn tính bao gồm hay không. | Đọc mã |

### Ca biên đã xét

- Trần sĩ số tại và sau ngày hiệu lực, hai biến động khác ngày cùng vào một lớp (C-01). Nhóm chọn tối đa 35 và lớp 36 trẻ (C-06).
- Ngày tương lai, giờ trước khung đón, đúng mốc 09:00 (GN-14 coi là sau khóa), 08:30 không tính đến muộn (C-02, C-04).
- Ủy quyền đến hết 12/10: dùng được 12/10, hết từ 13/10, hiển thị ngày bao gồm. Báo nghỉ lưu cuối mở. Hai chỗ này đúng.
- Nghỉ ngắn đúng 5 ngày làm việc (về MH-07) và 6 ngày (tạm nghỉ MH-06): đúng. Đơn nghỉ chỉ rơi vào cuối tuần (0 ngày) bị chặn: đúng.
- Giảm suất bằng đúng số cần giao được, vượt bị chặn: đúng. Thực nhận lớn hơn thực giao, chốt vượt sĩ số: lỗi (C-11).
- Phân bổ thu theo kỳ cũ trước, dư có trừ phần đang chờ hoàn, hoàn vượt dư còn bị chặn: đúng (MH-13).
- Báo cáo đổi nguồn sau duyệt: tổng hợp giữ phiên duyệt cũ, phiên 2 gửi lại: đúng (MH-14).
- Đơn đã từ chối rồi lập lại, mã sinh mới trùng màn khác (C-12). Trạng thái chờ duyệt rồi sửa số liệu (C-03).

### Chưa kiểm chứng

- Thao tác bàn phím, bẫy focus và trả focus khi đóng ngăn, trình đọc màn hình. Khổ 768 px.
- Bản in biên lai MH-13 (`window.print`) và file CSV MH-14 chưa mở ra xem.
- Font Be Vietnam Pro tải từ Google Fonts; chưa thử khi không có mạng.
- Chưa chạy hết mọi tổ hợp vai trò × thao tác; các lỗi ghi "Đọc mã" chưa tái hiện trên màn.
- Prototype chưa nối SQLite (theo `PROGRESS.md`), nên chưa có lỗi nào trong số này đi qua ràng buộc của schema.

### Kết quả sửa (cùng ngày, nhánh `docs/analysis/member-2`)

- Đã merge `origin/feat/ui-prototype` vào `docs/analysis/member-2` (không đổi nhánh của TV1). Phần schema, seed, ERD, DFD, `docs/design/` trên nhánh đó trùng từng byte với phần đang chờ commit của nhánh này, nên merge chỉ thêm `prototype/` và một dòng `.gitignore`.
- Nguyên nhân chung của C-05, C-08, C-09, C-18, C-19: mỗi màn tự khai báo dữ liệu mẫu. Đã thêm `prototype/shared/scenario.js` làm nguồn duy nhất (trẻ, lớp theo ngày, nhân sự, biểu phí, miễn giảm, báo nghỉ, nghỉ dài, chuyên cần) và thời điểm mẫu riêng từng màn, hiện dưới tiêu đề.

| Mã | Cách sửa | Kiểm chứng trên trình duyệt |
| --- | --- | --- |
| C-01 | Kiểm trần tại ngày hiệu lực và mọi ngày có biến động đã duyệt sau đó (`peak`), cả lúc lập và lúc duyệt. | T01 sang B từ 19/10 được (30/30); T16 xếp B từ 19/10 và T15 quay lại B từ 14/10 bị chặn. |
| C-02 | Ngày sau thời điểm mẫu chỉ ghi được báo nghỉ; giờ đón 07:00–17:30, giờ trả ≤ 19:00, giờ ≤ thời điểm mẫu trong ngày. | 20/10 ẩn nút ghi lượt, báo nghỉ vẫn ghi được; 03:00 và 18:00 bị chặn. |
| C-03 | Số ngày có mặt đọc từ chuyên cần đã khóa; treo khi kỳ chưa hết, còn ngày mở hoặc còn đề nghị chờ; nút "Đối soát lại" chỉ tính lại. Không sửa bảng đã trình. Quyết toán vào bảng nháp đầu tiên sau kỳ gốc. | Kỳ 10 treo với đủ lý do; kỳ 09 đã đối soát 1 ngày, quyết toán 30.000 đ vào kỳ 11; PT02 chờ duyệt không còn thao tác của KT. |
| C-04 | T01 13/10 ở phiên 2 có đề nghị `Đổi kết quả` đã duyệt từ GN-04; MH-08 hiện trạng thái điều chỉnh theo từng lượt. | Ngăn chi tiết hiện phiên 2; tab đề nghị có DC đã duyệt. |
| C-05 | Thống nhất mã: T04 Thiên Phúc, T12 Khánh Linh, T13 Phương Linh, T11 Quang Minh; T03/T04/T16 chưa vào lớp; T05 sang B từ 13/10; T06 thôi học từ 14/10; lớp A/B 4–5 tuổi. GN-06 là lượt đã hủy, T12 không có lượt đón và có báo nghỉ BN-02, T05 bàn giao `Chưa ghi nhận`. | Danh sách MH-04, 05, 08, 09 khớp mã, tên, lớp. |
| C-06 | Sĩ số theo lớp và ngày từ dữ liệu chung. | Lớp A 13/10 có 25, 16/10 có 24; lớp B 29 (có phân trang). |
| C-07 | Kiểm trùng theo khoảng hiệu lực của lịch, không theo ngày bắt đầu. | GV01 lớp B ca sáng từ 05/10 bị chặn. |
| C-08 | GV01 nghỉ 16/10 ở mọi màn; GV05 Trịnh Thị Nga dạy thay (PDT01 16/10, PDT02 19–30/10 theo BD01 đã xác nhận); MH-07 chặn giáo viên chưa đủ điều kiện. | GV04 bị chặn; PDT02 duyệt được. |
| C-09 | Học phí 3.700.000 đ ở mọi màn; MG01 theo seed (50% từ 12/2026, chờ duyệt), MG02 10% kỳ 10 cho T02 đã duyệt; mã và số PT00, PT01, PT02, PT11 khớp MH-12 ↔ MH-13; dư có chỉ cấn ở MH-13. | MH-12: PT01 3.700.000, PT02 3.330.000, PT11 3.730.000; MH-13 cùng số. |
| C-10 | Hiện "Hết ngày" là ngày lưu − 1, "Hết kỳ" là kỳ lưu − 1. | DM01 hết 31/12/2026, DM03 hết 31/08/2026. |
| C-11 | Chặn chốt/giao vượt sĩ số, thực nhận vượt thực giao, điều chỉnh tăng vượt sĩ số; cảnh báo thực giao lệch số cần giao; hiện lưu ý dị ứng. | +4 bị chặn, +1 được; giao 22/24 có cảnh báo; nhận 30 bị chặn. |
| C-12 | `Tái nhập` chỉ khi trẻ đã thôi học; trẻ bảo lưu dùng Quay lại; mã mới nối tiếp T16/TN06. | Lập lại sau từ chối ra TN08 `Nhập mới`, mã T17; T14 ra `Tái nhập`; T15 bị chặn. |
| C-13 | Bảng trạng thái được phép cho từng loại biến động; ngày hiệu lực phải sau biến động đã duyệt gần nhất. | Quay lại khi đang học và thôi học lặp bị chặn. |
| C-14 | Giáo viên lớp A không xem/thao tác MH-09 ngày nghỉ 16/10. | Bảng 16/10 báo ngoài phạm vi. |
| C-15 | Giờ hiệu lực nhận trẻ hộ là thời điểm duyệt (16:40). | Trả 16:30 bị chặn, 16:40 được. |
| C-16 | Thông báo ghi theo lớp; phiên cũ còn hiện tới khi phiên điều chỉnh được duyệt. | Lớp B thấy `Đã duyệt`, lớp A `Đã thông báo`; GV thấy phiên cũ tới khi BUA11 duyệt. |
| C-17 | Phiên mới chỉ từ sau thời điểm mẫu, kết thúc phiên cũ; mốc chốt trưa/xế 09:15/14:00 theo seed. | Ngày 10/10 bị chặn; CH01 hết 18/10, CH02 sắp áp dụng. |
| C-18 | Chỉ tiêu 25 (seed), trần 30, sĩ số tính từ dữ liệu chung ở MH-02 và MH-05. | Khớp giữa hai màn. |
| C-19 | Thời điểm mẫu từng màn trong `scenario.js`, hiện dưới tiêu đề; hạn gửi báo cáo mặc định theo kỳ; `Trễ hạn` khi quá hạn mà chưa gửi phiên nào. | BC04 kỳ 09 trễ hạn; báo cáo kỳ 11 hạn 03/12 không trễ. |
| C-20 | Nhãn thu hồi có khoảng ngày và ca; chặn cấp quyền trùng ngày nghỉ. | Hai ca Trực NV08 có nhãn khác nhau; cấp 15–17/10 cho TK01 bị chặn. |
| C-21 | Ô ngày/kỳ dạng chữ dd/mm/yyyy, mm/yyyy, kiểm ngày có thật. | 31/02/2026 bị chặn. |
| C-22 | Tiêu đề ngăn lập mới lấy theo tên thao tác. | "Lập phương án". |
| C-23 | Mở phiên mới một lần, kỳ sau kỳ đang thu, tóm tắt theo giá mới; duyệt phiên mới đặt ngày kết thúc phiên cũ. BGH tự duyệt danh mục do BGH lập vẫn giữ (cần nhóm chốt). | BP11 3.900.000 đ phiên 2; nút mở phiên mới ẩn. |
| C-24 | Cảnh báo tham chiếu chỉ hiện khi ngữ cảnh chưa bị người dùng đổi. | Đọc mã. |
| C-25 | BC01 đổi thành "Biến động sĩ số lớp B", nguồn XL01 (T05 sang B 13/10) khớp MH-05, MH-09. | Mô phỏng XL01 làm BC01 `Cần cập nhật`. |
| C-26 | Hạn chứng chỉ tính bao gồm ngày ghi; ngày cuối hiện "hết hạn hôm nay". | Đọc mã. |

- Quét tự động sau khi sửa: 14 màn × mọi vai trò × khổ 375/1280 px (80 lượt tải, mở mọi tab và tới 40 ngăn mỗi tab): không lỗi JS, không tràn khung, không chữ `undefined`/`NaN`/`null`. `node --check` sạch mọi tệp JS.
- Còn lệch có chủ ý với seed (seed là bộ tối thiểu): tên nhân sự (seed GV01 An, GV02 Hà, GV03 Mai), người nghỉ 16/10 (seed GV02), câu chuyện T01 sang lớp B từ 20/10 ghi 03/11, BL02 của T02 trong seed. Cần thống nhất khi nối SQLite.
- Mới thấy khi sửa, chưa sửa: MH-04 hiện lớp cũ (Lớp B) cho trẻ đã thôi học T14; kiểm tra hợp lệ dạng số của trình duyệt (min/max) hiện thông báo theo ngôn ngữ máy.

## 2026-11-29 · Gộp bản cập nhật `52827ff` của TV1 và kiểm các mục còn mở

### Phạm vi

- TV1 đẩy `52827ff` lên `origin/feat/ui-prototype` (19 tệp `prototype/`, khoảng 1.000 dòng): đồng bộ liên màn bằng `sessionStorage`, MH-13 đối chiếu sao kê, MH-09 xuất CSV, MH-14 loại chỉ tiêu và đơn vị, MH-07 kiểm khoảng giao nhau, MH-08 giờ duyệt mô phỏng, MH-11 đối chiếu thực nhận với số cần giao, MH-02 hai tài khoản BGH.
- `git merge origin/feat/ui-prototype` xung đột ở 16 tệp vì hai bên sửa cùng tệp theo hai hướng. Không gộp từng dòng; chọn theo màn:
  - MH-02, MH-03, MH-12: giữ bản member-2 (không dùng `sessionStorage`), thêm hai tài khoản BGH của TV1 vào MH-02.
  - MH-01, MH-04–MH-11, MH-13, MH-14, `shared/`: giữ bản TV1, vá lại những lỗi C-xx bản TV1 còn có.
- Câu chuyện nhân sự theo TV1 và seed: GV03 chủ nhiệm lớp A từ 15/10 (PA02 đã duyệt), nghỉ ngắn 16/10 (DN01), tạm nghỉ 19/10–30/10 (BD01 đã xác nhận); GV05 dạy thay. Tên theo TV1: T04 là Khánh Linh, nên trẻ lớp A trước mang tên này đổi thành T12 Gia Bảo.
- Khóa `sessionStorage` đổi hậu tố `-v2` để phiên cũ của dữ liệu mẫu trước không lẫn vào.

### Lỗi C-xx còn trong bản TV1 và cách vá

| Mã | Bản TV1 | Vá |
| --- | --- | --- |
| C-01 | Kiểm trần một ngày | `peak` ở MH-05 cho lập và duyệt |
| C-02 | Ghi lượt ngày tương lai, giờ ngoài khung | Chặn ngày sau thời điểm mẫu (trừ báo nghỉ), giờ 07:00–17:30, giờ sau 16:40; giờ duyệt nhận hộ không sau thời điểm mẫu |
| C-03, C-09 | MH-12 nhập tay số ngày, học phí 3.500.000, miễn giảm 5% | Giữ MH-12 của member-2; MH-13 cùng mã, số tiền, BL01 chuyển khoản có mã giao dịch và sao kê |
| C-04, C-05, C-06 | Lớp "Lá 1" 36 trẻ, T03/T04/T06 lệch giữa màn | MH-08, MH-09 lấy trẻ, lớp, chuyên cần từ `scenario.js`; biến động mẫu XL01–XL04 dùng chung qua `Scenario.moves` |
| C-08 | GV04 dạy thay, BD01 chờ xác nhận ở MH-06 nhưng đã duyệt ở MH-07, GV01 nghỉ ở MH-01 | GV05 dạy thay, kiểm đủ điều kiện, BD01 đã xác nhận, nghỉ 16/10 của GV03 ở mọi màn |
| C-10, C-17, C-23 | MH-02/MH-03 | Đã có trong bản member-2 giữ lại |
| C-11 | Chốt/giao không giới hạn, thực nhận vượt thực giao | Giới hạn theo sĩ số, chặn thực nhận vượt thực giao, cảnh báo giao lệch, hiện lưu ý dị ứng; CS01 chốt 23 |
| C-14 | Giáo viên thao tác MH-09 ngày nghỉ | Chặn ngày 16/10 |
| C-16 | Lớp B thấy "Đã thông báo" | Trạng thái theo lớp đang xem |
| C-18, C-19 | Chỉ tiêu 27/28, trần 29; mỗi màn một "hôm nay" | Chỉ tiêu 25, trần 30; thời điểm mẫu từng màn; hạn và trễ hạn báo cáo theo thời điểm mẫu, BC04 kỳ 09 trễ hạn |
| C-20 | Nhãn thu hồi trùng | Nhãn có khoảng ngày và ca; chặn cấp quyền trùng ngày nghỉ |
| C-21, C-22 | Ô `date` theo máy | Ô dd/mm/yyyy ở mọi màn (MH-04, MH-08 riêng và `screen.js`) |
| C-24 | Cảnh báo tham chiếu còn mãi | Chỉ hiện khi ngữ cảnh chưa đổi |
| C-25 | BC01 "Sĩ số lớp B" với nguồn XL-B-T05 | Loại chỉ tiêu "Biến động sĩ số", nguồn XL01 |
| C-12, C-13, C-07, C-15 | TV1 đã sửa (chế độ đối chiếu tái nhập, bảng chuyển trạng thái, khoảng giao nhau, giờ duyệt) | Giữ; thêm mã trẻ/đợt mới nối tiếp T16/TN07 để không trùng |

### Lỗi mới thấy khi gộp và đã sửa

- Lệnh thay chuỗi gộp nhiều dòng làm mất `stamp`, `isLocked` (MH-08) và `status` (MH-10); quét trình duyệt bắt được lỗi `status is not a function` ở MH-10 và thiếu định nghĩa `moves` ở MH-14. Đã thêm lại; rà toàn bộ chú thích không có dòng mã theo sau.
- Bản in biên lai MH-13 in cả khối trạng thái/lịch sử, không có tiêu đề và chỗ ký, trẻ chỉ ghi mã. Đã ẩn khối đó khi in, thêm tiêu đề, chỗ ký và tên trẻ.
- CSV MH-09 (của TV1) không đặt ô trong ngoặc kép, không chặn công thức, kỳ ghi ISO. Đã sửa theo cách của MH-14, kỳ MM/yyyy, tỷ lệ dấu phẩy.

### Kiểm chứng trên trình duyệt

- Quét tự động 14 màn × mọi vai trò × khổ 375/768/1280 px (120 lượt tải, phiên trống mỗi lượt): không lỗi JS, không tràn khung trang hoặc ngăn chi tiết, không chữ `undefined`/`NaN`/`null`. Quét lại MH-08, 09, 10, 13 sau lần sửa cuối: sạch.
- Ca tái hiện C-01, C-02, C-07, C-08, C-10, C-11, C-13, C-14, C-15, C-16, C-17, C-19, C-20, C-22, C-24, C-25, C-26 đều cho kết quả đúng. C-24 và C-26 trước chỉ đọc mã, nay đã chạy: đổi ngày thì cảnh báo mất; chứng chỉ hết hạn đúng ngày hiện "hết hạn hôm nay" và vẫn đủ điều kiện.
- Bàn phím (phím thật): Tab đầu vào liên kết "Đến nội dung", Enter chuyển focus vào `main`; mũi tên/Home/End chuyển tab ở MH-12 và tab chi tiết MH-04; Enter mở ngăn, focus vào tiêu đề hoặc nút đóng, Tab 12 lần vẫn trong ngăn; Escape đóng và trả focus về đúng nút mở (MH-12, MH-04); MH-08 phím cách chọn trẻ, Enter mở hộp thoại nhóm, Escape trả focus về nút chính.
- Trình đọc màn hình (kiểm cấu trúc bằng script ở 14 màn, ngăn chi tiết, form thao tác và form lập mới): mọi ô nhập, nút, liên kết, tab có tên truy cập; không trùng id; `lang="vi"`; bảng có `th`. 13 cảnh báo `aria-labelledby` trỏ tới tiêu đề của hộp thoại đang đóng (dựng khi mở), không phải lỗi.
- In biên lai: `window.print` được gọi; áp quy tắc `@media print` thì chỉ còn nội dung biên lai BL01 (đã chụp màn hình).
- CSV: MH-14 có BOM UTF-8 (EF BB BF), tên `BC01-phien-1.csv`, ô trong ngoặc kép; MH-09 xuất 27 dòng cho lớp A kỳ 10/2026.

### Chưa kiểm chứng

- Chưa thử với trình đọc màn hình thật (NVDA/VoiceOver); chỉ kiểm cấu trúc ARIA bằng script.
- Hộp thoại in của trình duyệt thật và mở CSV bằng Excel chưa thử.
- Liên màn qua `sessionStorage` sau nhiều thao tác nối tiếp (ví dụ duyệt biến động ở MH-05 rồi mở MH-08, MH-09) mới thử ở mức dữ liệu mẫu ban đầu.
- Còn lệch có chủ ý với seed: tên nhân sự, câu chuyện T01 sang lớp B từ 20/10, BL02 của T02.

## 2026-11-29 · Sửa hai lỗi prototype còn mở và kiểm lại nhánh TV1

### Phạm vi

- Hai mục ghi "mới thấy khi sửa, chưa sửa" ở lần kiểm tra giao diện: MH-04 hiện lớp cũ cho T14 đã thôi học; thông báo min/max của trình duyệt theo ngôn ngữ máy.
- Nhánh TV1: sau `git fetch`, `origin/docs/analysis/member-1` (`00c59e8`) và `origin/feat/ui-prototype` (`52827ff`) đều là tổ tiên của `docs/analysis/member-2`. Không có commit mới cần gộp.
- Đã đọc: `mh-04/app.js` (dữ liệu trẻ, trạng thái, lớp, bộ lọc, lập đợt tiếp nhận), `mh-05/app.js` (danh sách chờ xếp), `shared/screen.js` (form ngăn chi tiết), `shared/navigation.js`, `scenario.js` (`spans`, `moves`, `clocks`), mọi ô `type="number"`, `required`, `pattern` trong `prototype/`.

### Lỗi tìm thấy

| Mã | Mức | Vị trí | Lỗi | Kiểm chứng |
| --- | --- | --- | --- | --- |
| C-27 | Vừa | MH-04 `app.js:45–46, 98` | Lỗi T14 đã được sửa ở lần gộp `52827ff` (hiện "Chưa xếp"), nhưng cùng chỗ còn lỗi khác: MH-04 lấy cờ `enrolled:false` cố định, nên ngày 13/10 T06 hiện "Thôi học · Chưa xếp" trong khi XL02 thôi học có hiệu lực từ 14/10 (cuối mở) và MH-05 cùng ngày hiện "Đang học · Lớp A". Giáo viên lớp A không thấy T06. Bộ lọc "Chưa xếp" gộp trẻ đã thôi học với trẻ chờ xếp. Lập tái nhập T06 từ 20/10 khi trẻ vẫn đang học được chấp nhận. | Đã chạy |
| C-28 | Thấp | MH-05 `app.js:10` | Tóm tắt T16 ghi đợt "TN06", trong khi MH-04 dùng TN06 cho T06 và TN07 cho T16. | Đọc mã, thấy trên màn |
| C-29 | Thấp | `screen.js:50`, MH-04, MH-08, MH-09 | Ô số (`min`, `max`, `step`), ô bắt buộc và ô ngày có `pattern` dùng kiểm tra của trình duyệt, thông báo theo ngôn ngữ máy. | Đã chạy |

Lần trước ghi lỗi T14 nhưng chưa xét trẻ có ngày thôi học sau thời điểm mẫu. Kiểm tra bổ sung: với mỗi trẻ có `ended`, so ngày đó với `Scenario.clock` của màn và với `Scenario.moves`.

### Cách sửa

| Mã | Cách sửa |
| --- | --- |
| C-27 | `enrolledNow`: trẻ còn học khi ngày mẫu trước ngày thôi học. `profileState` dùng `enrolledNow`; lớp lấy theo `Scenario.groupOn` khi hồ sơ không ghi lớp; trẻ "Thôi học" (kể cả theo biến động đã duyệt) không còn lớp, hiện "Đã rời lớp X" theo khoảng xếp lớp cuối. Bộ lọc lớp thêm "Đã rời lớp". Tái nhập bị chặn khi trẻ còn học. |
| C-28 | Đổi thành TN07. |
| C-29 | `navigation.js` bắt sự kiện `invalid` ở mọi màn, đặt thông báo tiếng Việt có tên ô (trống, chọn giá trị, số không hợp lệ, nhỏ nhất, lớn nhất, số nguyên/bước, dạng ngày dd/mm/yyyy, kỳ mm/yyyy, độ dài); xóa thông báo khi người dùng sửa ô. |

### Ca biên đã xét

- Ngày thôi học đúng ngày mẫu + 1 (T06: 14/10 so 13/10): còn học, lớp A, giáo viên lớp A thấy. Ngày thôi học trước ngày mẫu (T14: 01/10): "Thôi học", "Đã rời lớp B". Bảo lưu (T15) giữ "Lớp B · Bảo lưu" như MH-05.
- Tái nhập: T06 còn học bị chặn; T14 đã thôi học lập được đợt nháp.
- Ô số MH-11 "Ghi thực giao" (tối đa 26): trống, −1, 25/27 vượt, 2.5 (bước 1), đúng 24/26. Thông báo tiếng Việt hiện trong bong bóng trình duyệt (đã chụp màn hình); sửa về 23 thì lưu được ("Đã lưu · Ghi thực giao").
- Ô thử dựng trong trang (cùng thuộc tính với ô thật): bước 0,1 nhập 0.15 → "Giá trị phải theo bước 0,1."; ô ngày nhập `2026-10-13` → "Ngày phải theo dạng dd/mm/yyyy."; ô kỳ nhập `10-2026` → "Kỳ phải theo dạng mm/yyyy.".

### Bằng chứng

- `node --check` sạch mọi tệp JS trong `prototype/`.
- Quét 14 màn × mọi vai trò (khổ 1280 px, phiên trống): không lỗi console, không chữ `undefined`/`NaN`/`null`.
- MH-04 vai Văn phòng: lọc "Chưa xếp" còn T03, T04, T16; lọc "Đã rời lớp" chỉ T14; vai Giáo viên có T06.

### Chưa kiểm chứng

- Chưa quét khổ 375/768 px sau lần sửa này (không đổi CSS).
- Bước 0,1 và dạng ngày mới chạy trên ô thử, chưa chạy trên form thật của MH-03 và ô ngày MH-08.
- Còn mở từ các lần trước: A-09, A-10, A-11, A-12, A-15, A-16, A-18, A-19, A-20; seed 117 dòng, dưới mức ≥120.

## 2026-11-29 · Tái cấu trúc mã SQLite theo phiếu chấm (nhánh `code/member-2`)

### Phạm vi

- Bản nối SQLite với giao diện trong `Kindergarten-Management-System 3.rar` (gốc `ef03c4d`): `src/` 6 tệp, 1.870 dòng (`workflows.py` 1.006 dòng, 74 hàm), `database/test_service.py` 12 test, thay đổi chưa commit ở schema, seed, `test_constraints.py`, 14 `index.html`, `api-ui.js`, `bootstrap.js`, `styles.css`, `prototype/server.py`.
- Đối chiếu với sheet "Nhóm 02 người" mục 1.2–1.4, 2.2–2.4, 3.2–3.3, 4.1–4.6, 5.1–5.3.
- Kết quả: `src/` viết lại thành `shared/`, `infrastructure/`, `tv1/{domain,data,services}`, `tv2/{domain,data,services}`, `presentation/`, `app.py`; cấu hình ngoài `config/appsettings.json`; 163 test trong `tests/`. Phần TV1 (41 tệp, 2.184 dòng mã, 772 dòng test) chuyển thành tài liệu ngoài repo để TV1 tự tạo lại; repo giữ phần TV2.

### Lượt đã làm

| Lượt | Cách làm | Kết quả |
| --- | --- | --- |
| 1. Từng phần tử | Đọc từng hàm của bản cũ (74 lệnh, 14 mô hình đọc, `finance.py`, `reports.py`), ghi lại thứ tự kiểm tra và câu báo lỗi trước khi viết lại | Mỗi quy tắc cũ có một lớp domain hoặc bước Template Method tương ứng |
| 2. Quan hệ | Bộ so vi sai: cùng 99 thao tác (24 thành công, 75 nhánh lỗi), 480 lượt mở màn hình (14 màn × mọi vai trò × 6 ngày, thêm phạm vi lớp B), toàn bộ bảng CSDL, chạy trên mã cũ và mã mới | Khớp tuyệt đối sau khi bỏ `luc_cap_nhat` (giờ máy) và lệnh mới "Đặt lại mật khẩu" |
| 3. Biên và ngoại lệ | Unit test giá trị dưới, tại, trên biên; tiêm lỗi vào hợp đồng phân hệ kia; kiểm tra khứ hồi tài liệu TV1 | Xem các mục dưới |

### Lỗi tìm thấy

| Mã | Mức | Vị trí | Lỗi | Nguồn gốc | Cách sửa |
| --- | --- | --- | --- | --- | --- |
| D-01 | Cao | `src/server.py` cũ, `print` khi khởi động | Console Windows dùng cp1252: dòng in tiếng Việt làm máy chủ dừng ngay (`UnicodeEncodeError`), trong khi test không phát hiện vì test không gọi `main()` | Có từ bản RAR, bị bỏ sót vì chỉ chạy test, chưa chạy lệnh khởi động trên console mặc định | `http_server.main` đặt stdout, stderr UTF-8 `errors="replace"`. Kiểm bằng `preview_start` |
| D-02 | Vừa | Bản cũ chỉ làm mới cờ báo cáo sau thao tác MH-05, 09, 11, 13 | Lượt đón MH-08 đổi chuyên cần (D4) nhưng không làm mới cờ "Cần cập nhật" của báo cáo CC đã duyệt | Có từ bản RAR | Chuyên cần phát `SourceDataChanged("D4")` mỗi lần ghi; bộ so vi sai không đổi vì seed chưa có báo cáo CC đã duyệt bị ảnh hưởng |
| D-03 | Thấp | `dates.py`, `http_server.py` mới | Khối `except ...: pass` (phiếu chấm 2.2 cấm khối bắt lỗi rỗng) | Do lần viết lại này | Viết lại không cần `pass`; `tests/test_architecture.py` quét mọi khối except |
| D-04 | Thấp | Docstring `contracts.py`, `tv1/domain/attendance.py`, `tv2/domain/reports.py` | Trích QT-DD-01 cho "lượt đón là nguồn duy nhất của Có mặt" (đúng là QT-DT-01, QT-DD-05) và QT-BC-03 cho cờ nguồn đổi (đúng là QT-BC-04) | Do lần viết lại này | Sửa; grep mọi `QT-` trong `src/` và đối chiếu bảng quy tắc ở `docs/survey/0N-*.md` |
| D-05 | Thấp | Bản cũ | Một số dữ liệu sai chỉ bị CSDL chặn (409 "vi phạm ràng buộc"): ủy quyền, lưu ý, báo nghỉ có ngày cuối trước ngày đầu; miễn giảm có cả mức tiền lẫn tỷ lệ; lần cấp quyền kết thúc trước khi bắt đầu | Có từ bản RAR | Lớp domain kiểm trước, trả 400 với câu báo rõ. Các thao tác trong bộ so vi sai không chạm ca này nên vẫn khớp |

### Ca biên đã xét (có test)

- Ngày giờ: 29/02 năm nhuận và không nhuận, `2026-1-5`, `24:00`, `09:00:00`, kỳ `2026-00`/`2026-13`, 31/12 sang năm mới, khoảng ngày rỗng và đảo ngược.
- Trường nhập: số 0/1/999.999.999.999/10^12, chuỗi `"007"`, `True`, số thực, văn bản đúng và vượt giới hạn, ô tùy chọn chỉ có khoảng trắng.
- Mốc giờ: đến 08:30 (không muộn) và 08:31; sửa trực tiếp 08:59 và 09:00; bàn giao 08:44/08:45; chốt suất đúng mốc, lượt hủy đúng phút chốt, về sớm đúng giờ phục vụ; giờ thực tế bằng và sau giờ ghi.
- Giới hạn: lớp 34/35/36 trẻ, chỉ tiêu 35/36; nghỉ ngắn 0, 1, 5, 6 ngày làm việc và khoảng 9 ngày lịch có 5 ngày làm việc; tạm nghỉ đúng 5 ngày bị chặn; đón nhóm 35/36 trẻ, trùng, `01`, ô trống; miễn giảm 0/1/100/101 %, làm tròn 0,4/0,5/2,5; phân bổ thu đúng, thiếu, thừa 1 đồng; rút phân bổ đúng bằng và vượt 1 đồng; điều chỉnh suất về 0 và lên bằng sĩ số; hạn gửi báo cáo đúng ngày và sau 1 ngày; phiên đăng nhập đúng giây hết hạn.
- Trạng thái: duyệt lại bản ghi đã duyệt, tự duyệt, từ chối không lý do, trả lại về Nháp, quyền đã thu hồi, tài khoản khóa, vai trò không thuộc phiên đăng nhập.
- Xuyên phân hệ: chuyên cần (TV1) lỗi khi NV08 ghi lượt đón → lượt đón không được lưu; bên nhận sự kiện báo cáo (TV2) lỗi khi duyệt xếp lớp hoặc thu tiền → quyết định, biên lai, phân bổ, dư có đều hoàn tác; đón nhóm có một trẻ lỗi → chỉ trẻ đó hoàn tác.
- HTTP: Host lạ, Origin lạ, thân rỗng, JSON hỏng, thân 40 KB, sai Content-Type, mảng thay cho đối tượng, đường dẫn và màn hình không tồn tại.

### Bằng chứng

- `python -m unittest discover -s tests -t .`: 163 test OK (unit TV1 45, TV2 76; tích hợp TV1 22, TV2 14; kiến trúc 6). `python -I database/test_constraints.py`: ALL PASS.
- Bộ so vi sai (script trong scratchpad, không đưa vào repo): 99/99 thao tác, 480/480 màn hình, mọi bảng CSDL khớp với mã cũ.
- Khứ hồi tài liệu TV1: xóa 41 tệp TV1 trên bản sao repo → 90 test, 76 pass, 14 test tích hợp bỏ qua kèm lý do; dựng lại 41 tệp chỉ từ tài liệu → 163 test OK, mọi tệp `.py` giống repo từng byte.
- Trình duyệt (`python prototype/server.py`): MH-13 vai Kế toán, nút "Xuất Excel" gọi `/api/screens/13/export` trả 200; MH-08 vai Giáo viên An chỉ có lớp A; không lỗi console.
- `tests/test_architecture.py`: tv1 không import tv2 và ngược lại; `domain/`, `services/` không có SQL; không khối except rỗng.

### Chưa kiểm chứng

- Phần TV1 chưa có trong repo cho tới khi TV1 tạo lại từ tài liệu; test tích hợp trên nhánh này đang ở trạng thái bỏ qua.
- Giao diện chưa có màn đăng nhập (API `/api/login` có test, giao diện vẫn chọn vai trò demo).
- Chưa có sơ đồ UML lớp, Sequence/State, Package trong `docs/design/` (phiếu chấm 4.1–4.3); chưa có slide, video (1.4).
- Seed 133 dòng nhưng chuyên cần và biên lai chỉ có kỳ 10/2026, bảng phải thu chỉ có trạng thái "Đã duyệt" (phiếu chấm 1.3 cần 2–3 kỳ và đủ trạng thái hủy, quá hạn, công nợ). Sửa seed phải sửa cùng ERD, DFD, schema, `screen-map.md`.
- Quy ước đặt tên `frm_dm_`, `frm_nv_` của hướng dẫn (dành cho C#/WinForms) chưa áp dụng; cần hỏi giảng viên về việc dùng Python.
- Chưa đo hiệu năng: mỗi sự kiện nguồn đổi chạy lại toàn bộ ảnh chụp đã duyệt (ít dòng trong seed). `SessionStore` giữ phiên trong bộ nhớ, mất khi khởi động lại.

## Kiểm thử API độc lập (`tests_api/`, 22/12/2026)

Bộ test mới 2.254 test (không dùng bộ `tests/` cũ): 2.227 đạt, 27 lỗi, 0 bỏ qua (đã thêm nhân sự mẫu GV04 chưa có tài khoản để chạy 13 test cấp tài khoản). Mỗi test dùng bản sao CSDL riêng. Chi tiết phạm vi và phần chưa phủ ở `tests_api/COVERAGE.md`. Độ phủ mã `src/` lúc đo: 78% (có nhánh).

### Lỗi hệ thống tìm được (27 test lỗi, 10 lỗi)

| # | Mức | Mô tả | Test |
|---|---|---|---|
| 1 | Trung bình | JSON lồng sâu (32.000 dấu `[` hoặc 5.000 đối tượng lồng) gây `RecursionError` chưa bắt, kết nối bị ngắt không có phản hồi. Không cần đăng nhập | `test_01::test_deeply_nested_*` |
| 2 | Trung bình | Giáo viên ghi lượt đón muộn làm ngày đã khóa chuyển thành "Có mặt" mà không qua điều chỉnh được duyệt (`sync_after_trip`) | `test_07::test_arrival_after_lock_does_not_change_locked_attendance` |
| 3 | Thấp đến trung bình | Đăng nhập thiếu hoặc sai kiểu trường trả 403 thay vì 400/401 | `test_02::test_login_with_missing_or_wrong_type_fields_is_400_or_401` (8) |
| 4 | Thấp đến trung bình | Hai đơn nghỉ ngắn ngày của cùng một giáo viên chồng ngày đều được nhận | `test_07::test_overlapping_leave_of_same_teacher_is_rejected` |
| 5 | Thấp đến trung bình | `GET /%00` (tệp tĩnh) gây `ValueError`, kết nối bị ngắt | `test_01::test_static_path_traversal_does_not_leak[/%00]` |
| 6 | Thấp | PUT, PATCH, DELETE, OPTIONS trên `/api/*` trả 501 kèm trang HTML thay vì 404/405 JSON | `test_01` (10 test) |
| 7 | Thấp | Tham số `?group=٣` (chữ số Ả Rập) được chấp nhận do dùng `isdecimal()` | `test_01::test_invalid_group_param_is_400` |
| 8 | Thấp | Lượt đón thứ bảy (2026-10-17) được ghi dù không phải ngày học | `test_07::test_trip_on_weekend_is_rejected_or_harmless` |
| 9 | Thấp | Giờ trả bằng giờ đón: tầng nghiệp vụ cho phép, trigger CSDL từ chối 409 "Chưa có lượt đón hợp lệ" | `test_07::test_departure_at_same_minute_as_arrival_...` |
| 10 | Thấp | Xuất bảng rỗng (MH-14, vai kế toán: `snapshots`, `reviews` chưa có dòng) trả 400 "Bảng không có cột để xuất" dù bảng nằm trong `export_panels`; nên trả tệp chỉ có dòng tiêu đề | `test_09::test_every_exportable_panel_exports_as_csv_and_xlsx[14]` |

### Biên đã kiểm

- HTTP: thân 32.768 và 32.769 byte, Content-Length sai, JSON hỏng/lồng, Host và Origin lạ, tham số lặp.
- Xác thực: OTP hết hạn đúng tại `now >= hết hạn`, lần thử thứ 5 và 6, phiên hết hạn đúng mốc, mật khẩu 7 và 8 ký tự.
- Tiền: 0, 1, 999.999.999.999, 10^12; phân bổ vượt số còn nợ 1 đồng; số biên lai trùng; đồng thời.
- Mốc giờ MH-03: từng cặp liền kề tại mốc, trước 1 phút, sau 1 phút; khung đón và trả.
- Sĩ số lớp: 8 và 9 (chỉ tiêu 8); chỉ tiêu mở lớp 5, 6, 30, 36.
- Nghỉ: 5 và 6 ngày làm việc; ngày kết thúc cuối tuần; ngày hiệu lực tại biên năm học (2027-07-31 bị từ chối, 2027-08-01 được nhận).
- Giờ khóa 09:00: 08:59, 09:00, 09:01; ca giáo viên 06:59, 07:00, 17:29, 17:30.
- Nhập lô: 500 và 501 dòng; tệp đúng 1 MiB và quá 1 byte; XLSX có DOCTYPE, công thức, ô ngoài phạm vi.
- Xuất: công thức bắt đầu bằng `= + - @`, thẻ XML và ký tự điều khiển.

### Biên chưa kiểm hoặc chỉ kiểm một phần

- Chốt suất ăn tại giờ chốt, số suất so với sĩ số, nhận không vượt giao.
- Tuổi tối thiểu và tối đa theo nhóm khi tiếp nhận hồ sơ trẻ.
- Chồng ca và dạy thay trong phân công.
- Ngày 29/02 và chuyển năm ở kỳ báo cáo; kỳ thu sát ngày cuối năm.
- Nhập lô ba loại `intakes`, `placements`, `catalog` đến bước ghi.
- Tải lớn và tranh chấp khóa CSDL kéo dài.
- Chưa có coverage sau khi thêm `test_10` và `test_11`.

### Đã sửa và hồi quy (22/12/2026)

Kết quả sau sửa: `tests_api` 2.257 test đạt, 0 lỗi; `tests/` (unittest) 245 test OK; `database/test_constraints.py` ALL PASS.

| # | Cách sửa | Tệp |
|---|---|---|
| 1 | Bắt `RecursionError` khi đọc JSON, trả 400 | `src/presentation/http_server.py` |
| 2 | Giữ nguyên: giáo viên tự ghi lượt đón sau khóa cập nhật kết quả ngay là thiết kế chủ ý (có test đơn vị và tích hợp). Test API đổi để khẳng định đúng hợp đồng: bản bàn giao sáng và cờ mốc sáng không đổi, không phát sinh đề nghị, vai không phải giáo viên bị 403. Đã xác nhận giữ thiết kế; UC-08 bước 7 đã sửa cho khớp | `src/tv1/services/attendance.py` (chú thích), `tests_api/test_07_domain.py` |
| 3 | Đăng nhập thiếu hoặc sai kiểu trường trả 400 | `src/tv1/services/accounts.py` |
| 4 | Chặn đơn nghỉ chờ duyệt hoặc đã duyệt trùng ngày của cùng giáo viên (409) | `src/tv2/data/scheduling.py`, `src/tv2/services/scheduling.py` |
| 5 | Đường dẫn tĩnh có ký tự NUL trả 404 | `src/presentation/http_server.py` |
| 6 | PUT, PATCH, DELETE, OPTIONS trả 405 JSON kèm `Allow` | `src/presentation/http_server.py` |
| 7 | `?group=` chỉ nhận chữ số ASCII | `src/app.py` |
| 8 | Ghi lượt đón, trả chỉ trong ngày đi học (không cuối tuần, không lịch nghỉ) | `src/tv2/services/handoff.py` |
| 9 | Giờ trả phải sau giờ đón, khớp trigger CSDL; cùng phút trả 409 bằng thông báo nghiệp vụ | `src/tv2/domain/handoff.py` |
| 10 | Bảng rỗng vẫn xuất được tệp chỉ có tiêu đề (bảng báo cáo khai báo cột cố định) | `src/presentation/screen_view.py`, `src/tv2/data/reports.py` |

Test cũ đã cập nhật theo hành vi mới: `tests/unit/test_tv1_platform.py` (đăng nhập sai kiểu là lỗi dữ liệu), `test_tv2_handoff.py` (cùng phút bị từ chối, giả lập `school_days`), `test_tv2_staff_scheduling.py` (giả lập `leave_overlap`).

## Kiểm thử backend bộ mới (`tests_backend/`, 23/12/2026)

Viết lại từ tài liệu, không dùng kết quả của `src/`. Chi tiết 39 lỗi ở `docs/test-report-api.md`. Không sửa mã nguồn.

### Kết quả

| Bộ | Tổng | Đạt | Đỏ |
|---|---|---|---|
| `tests_backend/` | 16.432 | 16.244 | 188 |
| Test cũ giữ lại (146/362 hàm) | 404 | 404 | 0 |

188 ca đỏ thuộc 39 lỗi hệ thống: 6 Nghiêm trọng, 9 Cao, 19 Trung bình, 5 Thấp. Chưa lỗi nào được sửa.

### Biên đã kiểm

- 433 trường của 104 thao tác: thiếu, rỗng, `null`, sai kiểu, min−1, min, min+1, giữa miền, max−1, max, max+1, ID không tồn tại.
- 104 thao tác × vai: 401, 403, đúng vai, hết hạn quyền, sai lớp.
- Mốc giờ 07:45, 08:30, 09:00, 09:15, 14:00, 16:00: một phút trước và đúng mốc; một số mốc có thêm một phút sau.
- OTP 5 phút và phiên 480 phút: một giây trước, đúng, một giây sau hạn; số lần nhập sai OTP quanh mốc 5.
- Tiền: vào và rời lớp ở đầu, giữa, cuối kỳ; miễn giảm 0–101%; cấn trừ đúng số dư ±1 đồng; đối soát lần hai.
- Sĩ số chỉ tiêu −1, đúng, +1; đơn nghỉ 0–6 ngày; danh sách 0, 1, 35, 36 trẻ; nhập lô 500, 501 dòng.
- Trạng thái: lặp lại, sai thứ tự, tự duyệt, thử lại sau lỗi, yêu cầu song song.
- Quyết định đề nghị chuyên cần trong ngày, hôm sau, hai ngày sau, ngày học đầu kỳ sau.

### Biên chưa kiểm hoặc chỉ kiểm một phần

- Giá trị hợp lệ sinh tự động chỉ khẳng định không báo sai định dạng và không lỗi máy chủ; mã trạng thái chính xác nằm ở các tệp nghiệp vụ, không phải mọi trường.
- Mốc 17:30 mới kiểm ở thứ tự cấu hình và ca ngoài giờ 20:00.
- Tổ hợp mọi trường, thử tải, mất điện giữa giao dịch, nâng cấp CSDL cũ, cấu hình hỏng.
- Khóa kỳ chuyên cần, đối chiếu ngân hàng, trả theo nhóm: hệ thống chưa có chức năng.
- Độ phủ 92% dòng và nhánh đo trước khi thêm `test_31_cross.py`, chưa đo lại.

## Truy nguyên nhân gốc 39 lỗi backend (23/12/2026)

Kết quả ở `docs/root-cause-api.md`. Không sửa mã nguồn.

- So với bản đã commit `8ed3ff8`: 187/188 ca đỏ đã có sẵn. Ca còn lại thuộc L02.
- Thử giả thuyết trên bản sao, mỗi lỗi một sửa đổi: 34 lỗi (183 ca) chuyển xanh. L15, L25, L33, L34, L38 (5 ca) là chức năng chưa có, chưa thử.
- Phụ thuộc tìm được khi thử: sửa L04 mà chưa sửa L09 thì học phí trẻ nghỉ dài ngày sai.
- Sửa 5 chỗ trong `tests_backend/` (`test_14`, `test_21`, `test_25`, `test_29`) vì dữ liệu dựng hoặc cách đọc kết quả sẽ báo đỏ nhầm sau khi sửa mã. Chạy lại toàn bộ: 16.432 ca, 188 đỏ, không ca nào đổi trạng thái.
- Tệp `AUDIT_LOG.md` này từng bị một lệnh sửa làm mất hết xuống dòng cùng ngày. Đã khôi phục, đối chiếu đủ 504 dòng của bản đã commit và 538 dòng của bản lưu 01/12.

Chưa kiểm: chạy cả bộ test cho từng giả thuyết, gộp mọi sửa đổi, miễn giảm tiền ăn một phần khi đối soát (L05), đơn nghỉ nối tiếp qua ngày lễ (L24).

## Sửa lỗi nghiêm trọng L01–L06, L09, L13 (24/12/2026)

Cách sửa và bằng chứng từng lỗi ở `docs/test-report-api.md`. Chưa commit.

### Kết quả

| Bộ | Trước | Sau |
|---|---|---|
| `tests_backend/` | 16.432 ca, 188 đỏ | 16.490 ca, 67 đỏ, không ca nào mới đỏ |
| Test cũ giữ lại | 404 đạt | 404 đạt |
| `tests/` và test giao diện | 245 và 9 | 246 và 9, đều đạt |

- Gỡ riêng từng bản sửa: L01 18, L02 74, L03 3, L04 17, L05 16, L06 6, L09 17, L13 9 ca đỏ lại.
- Lần chạy toàn bộ đầu tiên lộ 3 ca đỏ mới: nhập xếp lớp hàng loạt gọi hàm cũ thiếu tham số sau khi sửa L09. Đã sửa `src/bulk.py`, chạy lại đạt.
- Một ca của bộ test cũ (`test_login_tokens_are_unique_and_independent`) đứt kết nối cục bộ một lần khi ba bộ test chạy song song. Chạy lại riêng 5 lần và cả bộ một lần đều đạt.
- Test cũ trong `tests/` đổi theo hành vi mới: lấy mã OTP từ nhật ký máy chủ, đặt ngày giờ ở máy chủ thay vì trên địa chỉ, tính học phí theo số ngày của kỳ.

### Biên đã kiểm

- Đối soát: miễn 1, 50, 99, 100% với 0–3 ngày có mặt; miễn số tiền cố định, không xuống âm; kỳ gốc chưa tạm thu.
- Bù trừ: nhỏ hơn, bằng, lớn hơn tiền ăn; lớn hơn cả bảng; nộp thiếu 1 đồng, đúng, thừa 1 đồng.
- Học phí: 1 ngày, thiếu 1 ngày, đủ kỳ, có lịch nghỉ giữa kỳ, làm tròn nghìn đồng.
- Nghỉ dài ngày: ngày trước, đầu, cuối, sau khoảng nghỉ; chuyển lớp, thôi học, bảo lưu trong khoảng nghỉ; trẻ vẫn tới trường.
- Đề nghị chuyên cần: trước ngày học, đúng ngày, hôm sau, kỳ sau.
- Đồng hồ: ngày không tồn tại, sai dạng, rỗng, 24:00. View công nợ với 4.860 khoản: 0,011 giây.

### Chưa kiểm

- Nghỉ dài ngày hồi tố đè lên ngày đã có chuyên cần (hiện bị từ chối), hai khoảng nghỉ dài ngày nối nhau.
- Giảm trừ thừa chuyển sang kỳ sau, bảng cũ đã thu đủ có quyết toán âm.
- Độ phủ dòng và nhánh chưa đo lại. Giao diện chỉ thử bằng mắt ở quên mật khẩu, MH-04, MH-08, MH-09.

## Sửa lỗi Cao L07, L08, L10, L11, L12, L14, L15 và L32 (24/12/2026)

Cách sửa và bằng chứng từng lỗi ở `docs/test-report-api.md`. Chưa commit.

### Kết quả

| Bộ | Trước | Sau |
|---|---|---|
| `tests_backend/` | 16.490 ca, 67 đỏ | 16.698 ca, 44 đỏ, không ca nào mới đỏ |
| Test cũ giữ lại | 404 đạt | 404 đạt |
| `tests/` và test giao diện | 246 và 9 | 255 và 9, đều đạt |
| `database/test_constraints.py` | 84 phép kiểm đạt | 84 phép kiểm đạt |

- Gỡ riêng từng bản sửa: L07 13, L08 4, L10 16, L11 7, L12 3, L14 7, L15 19, L32 11 ca đỏ lại.
- Lỗi do chính đợt sửa gây ra, đã bắt được và sửa: `render_openings` còn là hàm tĩnh nhưng dùng `self` (26 ca đỏ).
- `database/test_constraints.py` chèn biến động nhân sự với mã cố định 4, trùng dữ liệu mẫu mới. Đổi mã thử sang 90, điều kiện kiểm giữ nguyên.
- Ba test trong `test_tv1_intake_drafts.py` coi khai sinh là đủ để trình duyệt, trái UC-11 bước 3. Đã sửa test theo tài liệu.
- Trang đăng nhập gợi ý "Kiểm tra chữ hoa" cả khi tài khoản tạm ngừng vì nhân sự nghỉ. Nay chỉ hiện khi sai tên hoặc mật khẩu.

### Biên đã kiểm

- Tạm nghỉ 19/10–30/10: ngày trước, ngày đầu, giữa kỳ, ngày cuối, ngày trở lại; cho phiên đang mở, quên mật khẩu, mở tài khoản, phân công, lời nhắc. Biến động chưa xác nhận, nghỉ việc có ghi ngày kết thúc, nghỉ ngắn ngày.
- Bằng cấp: cao đẳng, cử nhân, thạc sĩ, trung cấp, sai ngành, chứng chỉ, chưa đối chiếu. Hồ sơ hoặc lớp đổi giữa lúc trình và lúc duyệt.
- Đối soát: ba lần 0 → 1 → 3 ngày có mặt, về đúng 0 đồng; chạy lại không đổi; dòng cũ đã phát hành; đang treo; trẻ khác.
- Hai phiên thực đơn: cùng bữa, khác bữa, khác lớp; lời nhắc của giáo viên và bếp.
- Giấy tờ: khác hoa thường, khác dấu, có thêm chữ, hẹn nộp sau, không có giấy nào, giấy bị trả lại sau khi trình.
- Kết luận vắng: 00:00, 08:29, 08:30, 08:45, 08:59, 09:00, 16:00; trước và sau mốc bàn giao; đổi, lặp, rút; đón rồi hủy đón; hủy báo nghỉ; nghỉ dài ngày; sáu vai; duyệt, từ chối, trẻ đến trong lúc chờ duyệt; chuyển lớp hồi tố; đối soát không bị treo.
- CSDL demo cũ: nâng cấp hai lần, không nhân đôi, không đè dòng người dùng đã nhập.

### Chưa kiểm

- Bằng và giấy tờ viết tắt; hai kỳ tạm nghỉ nối nhau; hợp đồng `Đang làm` có ngày kết thúc qua giao diện API (mới có unit test).
- Phản hồi về sớm khi thực đơn có phiên mới. Hai giáo viên kết luận cùng một trẻ cùng lúc.
- Độ phủ dòng và nhánh chưa đo lại. Giao diện chỉ thử ở đăng nhập, MH-01, MH-04, MH-07, MH-09, khổ máy tính.

## Sửa L20: báo nghỉ chỉ là căn cứ xác minh (24/12/2026)

Phạm vi: `src/tv1/domain/attendance.py`, `src/tv1/services/attendance.py`, dòng chuyên cần trong `database/seed_demo.sql`, hai nhãn ở `prototype/shared/api-ui.js`. Căn cứ: QT-DD-02, QT-DD-06, UC-08, UC-13, UC-14. Chưa commit.

### Kết quả

| Bộ | Trước | Sau |
|---|---|---|
| `tests_backend/` | 16.698 ca, 44 đỏ | 16.734 ca, 43 đỏ, không ca nào mới đỏ |
| Test cũ giữ lại, `tests/`, giao diện, ràng buộc CSDL | 404, 255, 9, 84 | 404, 255, 9, 84, đều đạt |

- Lỗi rộng hơn báo cáo ban đầu: chỉ cần máy chủ chụp bản bàn giao đúng 08:30 là trẻ có báo nghỉ tự thành `Vắng có phép`.
- Lần chạy toàn bộ đầu tiên có 22 ca đỏ mới, đều do hàm dựng `adjustment` trong `cases.py`. Hàm này mang tên "bỏ căn cứ báo nghỉ" nhưng trên mã cũ lại tạo đề nghị `Chờ xác minh → Vắng có phép`, tức dựa vào chính lỗi L20. Đã sửa hàm dựng, không đổi kỳ vọng.
- Bốn test đổi kỳ vọng vì trái QT-DD-02: `test_xac_minh_vang_co_phep_sau_khoa_roi_bo_can_cu`, `test_bo_can_cu_bao_nghi_van_nhu_cu` và unit test `test_notice_and_unknown`, `test_teacher_conclusion_order`. `test_ket_luan_truoc_moc_khoa` chỉ đếm kết luận của ngày đang thử vì dữ liệu mẫu nay có hai kết luận.

### Biên đã kiểm

- Hủy lượt đón của trẻ có báo nghỉ: 07:01, 08:05, 08:29, 08:30, 08:59, 09:20. Hủy báo nghỉ: 08:29, 08:30, 08:59.
- Khoảng báo nghỉ: hết hôm trước, ngày cuối, đúng một ngày, ngày đầu, ở giữa, từ hôm sau. Nhiều ngày thì mỗi ngày cần kết luận riêng.
- Báo nghỉ kèm: hai loại kết luận, rút kết luận, lượt đón, nghỉ dài ngày bắt đầu hôm sau, chuyển lớp hồi tố.
- Sau khóa: để trống kết luận, chọn từng loại, bỏ căn cứ một lần và hai lần, nhân sự trực ghi rồi hủy lượt đón, dòng cũ không có người kết luận.
- Lời nhắc chốt đếm cả trẻ có báo nghỉ; không tạo suất ăn; dòng lập sau khi đã bàn giao.

- Đề nghị cũ còn chờ duyệt, lập theo báo nghỉ trước bản sửa: duyệt bị chặn, từ chối rồi lập lại kèm kết luận thì được. Thử một lần trên bản sao, không đưa vào bộ test. CSDL demo hiện không có đề nghị nào như vậy.

### Chưa kiểm

- Bản mở bằng tệp `mh-09/app.js` và `scenario.js` vẫn tự ghi `Vắng có phép` từ báo nghỉ; đây là bản trình diễn tĩnh cũ.
- Giao diện chỉ thử MH-08, MH-09 ở khổ máy tính.

## Sửa L16 và L26: hoàn dư theo đề nghị, tự trừ dư khi phát hành (24/12/2026)

Phạm vi: `src/tv2/domain/payments.py`, `src/tv2/services/billing.py`, `src/tv2/data/payments.py`, `src/app.py`, `src/infrastructure/schema.py`, hai trigger và hai view trong `database/schema_sqlite.sql`, một dòng nhắc ở hộp phát hành trong `prototype/shared/api-ui.js`. Căn cứ: QT-HP-04, QT-HP-05, QT-HP-07, UC-06, UC-07, mục Số dư có học phí của ERD. Chưa commit.

### Kết quả

| Bộ | Trước | Sau |
|---|---|---|
| `tests_backend/` | 16.734 ca, 43 đỏ | 16.796 ca, 41 đỏ, không ca nào mới đỏ |
| Test cũ giữ lại, `tests/`, giao diện, ràng buộc CSDL | 404, 255, 9, 84 | 404, 256, 9, 84, đều đạt |

- Đo trước khi sửa cho thấy khoản trả bằng dư có không giảm và không hoàn được. Chỉ thêm tự cấn trừ sẽ làm mọi nhà đóng trước gặp lỗi này, nên sửa cùng lúc.
- Lần chạy toàn bộ đầu có 4 ca đỏ mới, đều do hàm dựng `13/credit` trong `cases.py` cấn tay ngay sau khi phát hành. Đã dựng lại bằng nợ phát sinh sau, không đổi khẳng định.
- `tests/integration/test_regression_flows.py` đổi kỳ vọng ở ca sửa giảm biên lai: nợ hiện lại ở tháng 11 (khoản đã trừ bằng dư) thay vì tháng 10, theo thứ tự trả kỳ cũ trước của QT-HP-07.

### Biên đã kiểm

- Số dư: 1 đồng; học phí trừ 1, bằng, cộng 1; cả bảng trừ 1, bằng, cộng 1; hai lần bảng; 999.999.999.999. Không có dư.
- Thời điểm: nháp, chờ duyệt, bị trả lại, đã duyệt, phát hành, phát hành lại, hai yêu cầu cùng lúc. Ngày thu 31/10, 01/11, 02/11 với bảng tháng 11.
- Nhiều biên lai, nhiều kỳ, trẻ khác, còn nợ kỳ cũ, miễn giảm 50% và 100%, quyết toán tiền ăn âm và dương.
- Khoản trả bằng dư: giảm 1 đồng, 200.000, hết, quá 1 đồng; trả một phần bằng dư; hoàn khi thôi học; sửa giảm biên lai nguồn; dùng tiếp phần dư trả lại.
- Hoàn theo đề nghị: 1 đồng, thiếu 1, bằng, quá 1; hai phiếu; thiếu lý do; từ chối; hoàn trước và sau khi phát hành; phiếu còn chờ lúc phát hành.
- CSDL cũ: thay view và trigger, chạy hai lần.

### Chưa kiểm

- Phát hành đồng thời với duyệt phiếu hoàn trên cùng biên lai. Trẻ bảo lưu hoặc nghỉ dài ngày đề nghị hoàn dư.
- Bản mở bằng tệp `mh-12/app.js`, `mh-13/app.js` không đổi. Giao diện chỉ thử ở khổ máy tính.
- Độ phủ dòng và nhánh chưa đo lại.

## Sửa L18 và L19: tệp tĩnh và ô CSV (24/12/2026)

Phạm vi: `src/presentation/http_server.py` (danh sách loại tệp được phát, không liệt kê thư mục), `src/infrastructure/exporters.py` (`CsvExporter.safe`), test mới `tests_backend/test_36_output.py`. Chưa commit.

### Kết quả

| Bộ | Trước | Sau |
|---|---|---|
| `tests_backend/` | 16.796 ca, 41 đỏ | 16.951 ca, 38 đỏ, không ca nào mới đỏ |
| Test cũ giữ lại, `tests/`, giao diện, ràng buộc CSDL | Đều đạt | Đều đạt |

Viết test cho L18 thì thấy thêm: thư mục không có trang chủ (`/shared/`) hiện danh sách tệp. Cùng nguyên nhân nên sửa cùng lúc.

### Biên đã kiểm

- Tệp: 4 loại được phát; mã nguồn, CSDL, SQL, JSON, Markdown, tệp ẩn, tệp sao lưu, tệp không đuôi. GET và HEAD.
- Cách viết đường dẫn: chữ hoa, dấu chấm hoặc cách ở cuối, `::$DATA`, mã hóa phần trăm, `..`, hai dấu gạch, tham số sau dấu hỏi.
- Thư mục có và không có trang chủ. 15 trang giao diện cùng mọi tệp và phông chữ được gọi tới. Quét toàn bộ thư mục `prototype/`.
- CSV: 4 dấu công thức nhân 10 kiểu khoảng trắng đầu ô; ô rỗng, chỉ có tab, số âm, số 0, ngày, công thức ở giữa ô, danh sách.

### Chưa kiểm

- Mở tệp CSV bằng Excel hay LibreOffice thật. Dấu công thức toàn khổ (`＝`, `＋`) không bị chặn.
- Tên ngắn kiểu 8.3 của Windows và liên kết tượng trưng trong thư mục giao diện.

## Sửa L17: giờ kèm múi giờ (24/12/2026)

Phạm vi: `parse_time` trong `src/shared/dates.py`, test mới `tests_backend/test_37_time.py`, thêm một giá trị vào `tests/unit/test_shared_kernel.py`. Chưa commit.

### Kết quả

| Bộ | Trước | Sau |
|---|---|---|
| `tests_backend/` | 16.951 ca, 38 đỏ | 17.059 ca, 20 đỏ, không ca nào mới đỏ |
| Test cũ giữ lại, `tests/`, giao diện, ràng buộc CSDL | Đều đạt | Đều đạt |

Lỗi nặng hơn mô tả ban đầu: với thân yêu cầu hợp lệ, giờ sai được ghi vào CSDL chứ không chỉ qua bước kiểm định dạng. CSDL demo đang dùng không có giá trị nào như vậy.

### Biên đã kiểm

- Đủ 10.000 chuỗi từ `00:00` đến `99:99`: nhận đúng 1.440 phút trong ngày, từ chối phần còn lại.
- Múi giờ dương, âm, bằng 0, nhỏ nhất 1 phút, lớn nhất 23:59, có giây, có phần triệu giây, `Z`.
- Giây, khoảng trắng, xuống dòng cuối chuỗi, chữ số Ả Rập và toàn khổ, sai kiểu dữ liệu, rỗng, null.
- 18 trường giờ của 7 thao tác, thân yêu cầu hợp lệ, mỗi trường 3 kiểu múi giờ: đều 400 đúng trường, CSDL không đổi.
- Đồng hồ trong tệp cấu hình và tham số `--time`.

### Chưa kiểm

- Không thử lại trên trình duyệt: ô nhập giờ của `api-ui.js` (`hourPattern`) vốn đã chặn đúng các chuỗi này trước khi gửi.

## Sửa L23, L24, L29, L31: bốn chỗ thiếu phép kiểm (24/12/2026)

Phạm vi: duyệt lớp và mở lớp, đơn nghỉ ngắn, đề nghị sửa ngày sinh, chuyển lớp. Test mới `tests_backend/test_38_guards.py`; `tests/unit/test_tv2_staff_scheduling.py` thêm một giá trị giả cho kho dữ liệu, không đổi khẳng định. Chưa commit.

### Kết quả

| Bộ | Trước | Sau |
|---|---|---|
| `tests_backend/` | 17.059 ca, 20 đỏ | 17.165 ca, 14 đỏ, không ca nào mới đỏ |
| Test cũ giữ lại, `tests/`, giao diện, ràng buộc CSDL | Đều đạt | Đều đạt |

Viết test cho L31 thì thấy thêm: dòng `Chuyển lớp` trong hồ sơ mở lớp trỏ được về chính lớp nguồn. Cùng nguyên nhân nên sửa cùng lúc.

### Biên đã kiểm

- Số quyết định: sáu cách viết `Chưa duyệt`; năm số gần giống vẫn nhận; duyệt lại, hủy sau khi duyệt; kỳ chỉ tiêu mới; mở lớp.
- Đơn nghỉ: tổng đúng 5 và 6 ngày; nối trước, nối sau, lấp giữa, chuỗi ba đơn; qua cuối tuần, qua ngày nghỉ của trường (nháp, chờ, đã duyệt), qua năm mới; cách nhau đúng một ngày làm việc; đơn bị từ chối, đơn của người khác; đơn cũ còn chờ.
- Ngày sinh: hôm qua, hôm nay, ngày mai, đổi ngày máy chủ, năm 9999; đề nghị cũ còn chờ.
- Chuyển lớp: trước, đúng và sau ngày thôi học hoặc bảo lưu; sau khi quay lại; chưa từng xếp lớp; lớp đích trùng lớp nguồn; nghỉ dài ngày; dòng xếp lớp có ngày cuối; trẻ rời lớp giữa lúc trình và lúc duyệt; hồ sơ mở lớp.

### Chưa kiểm

- `Quay lại` cho trẻ đã thôi học hoặc đang học bình thường.
- Đơn nghỉ ngắn liền với đợt tạm nghỉ. Hai đơn gửi cùng lúc.
- Trên trình duyệt chỉ thử đơn nghỉ.

## Sửa L22, L27, L28: so trùng sai (24/12/2026)

Phạm vi: phạm vi báo cáo, đối chiếu trùng trẻ khi lập, bổ sung, trình và sửa hồ sơ, nhập tệp. Test mới `tests_backend/test_39_duplicates.py`. Không đổi cấu trúc CSDL. Chưa commit.

### Kết quả

| Bộ | Trước | Sau |
|---|---|---|
| `tests_backend/` | 17.165 ca, 14 đỏ | 17.315 ca, 11 đỏ, không ca nào mới đỏ |
| Test cũ giữ lại, `tests/`, giao diện, ràng buộc CSDL | Đều đạt | Đều đạt |

Trong lúc sửa, bộ test đầu vào phát hiện căn cứ `khac_tre` bị bỏ lặng lẽ khi không có trẻ trùng. Nay căn cứ luôn được lưu nguyên văn vào lịch sử hồ sơ; gửi kèm khi tái nhập thì bị từ chối.

### Biên đã kiểm

- Tên trẻ: dấu tổ hợp, hoa thường, khoảng trắng. Ngày sinh lệch một ngày.
- Số định danh: khác nhau, giống nhau, chỉ khác cách viết, thiếu ở một hoặc hai bên.
- Căn cứ: có, không, rỗng, không có trẻ trùng, tái nhập; bổ sung nháp và sửa hồ sơ khi tên đổi và không đổi.
- Phạm vi báo cáo: mã lớp và `Toàn trường` viết khác, hai lớp có mã chỉ khác hoa thường, nhập kế hoạch bằng tệp.

### Chưa kiểm

- Hai yêu cầu lập cùng một trẻ gửi cùng lúc.
- Duyệt sửa ngày sinh làm hai trẻ thành trùng nhau: hệ thống không cảnh báo.
- Trên trình duyệt chưa thử nhập tệp và lập báo cáo.

## Sửa L21, L25, L30, L35–L39: các lỗi Trung bình và Thấp còn lại (24/12/2026)

Phạm vi: cờ đến muộn, giám hộ chính cho kế toán, giấy tờ còn thiếu của hồ sơ đã duyệt, trùng ca khi lưu, nhân sự nghi trùng, dấu số liệu đang cập nhật, loại báo cáo trên MH-02, trình thực đơn. Test mới `tests_backend/test_40_remaining.py`. Không đổi cấu trúc CSDL. Chưa commit. Còn L33 và L34.

### Kết quả

| Bộ | Trước | Sau |
|---|---|---|
| `tests_backend/` | 17.315 ca, 11 đỏ | 17.487 ca, 2 đỏ, không ca nào mới đỏ |
| Test cũ giữ lại, `tests/`, giao diện, ràng buộc CSDL | Đều đạt | Đều đạt |
| Gỡ riêng từng phần, 29 lần | – | Đỏ thêm từ 1 đến 19 ca mỗi lần |

Test sửa vì trái tài liệu hoặc theo quy tắc mới: hai test đến muộn dùng `don_den` thay cho `ban_giao`; test chủ sở hữu danh mục nay gửi đủ năm trường của `Loại báo cáo`.

### Biên đã kiểm

- Đến muộn: một phút trước, đúng và sau mốc bàn giao, với mốc sớm hơn và muộn hơn mặc định; đã hết khung đón nhưng chưa tới mốc.
- Giám hộ chính: ngày bắt đầu và kết thúc trùng hoặc lệch một ngày so với hôm nay, đổi người, có thêm giám hộ phụ, không có ai hiệu lực.
- Giấy tờ: mốc nộp đúng ngày học dự kiến và muộn hơn, nhiều giấy, nộp dần, hồ sơ nháp, bị từ chối.
- Trùng ca: hai ca chạm nhau, lệch một phút, lồng nhau; hai khoảng ngày chạm và lệch một ngày; dòng cùng phương án, phương án nháp khác, dạy thay, sửa dòng, trình, duyệt; đổi chéo đủ và thiếu dòng.
- Nhân sự: hoa thường, khoảng trắng, dấu tổ hợp, khác một chữ, lệch một ngày sinh, sửa thành trùng, sửa trường khác.
- Kỳ báo cáo: bật, giữ khi phiên mới chưa duyệt, tắt khi đã duyệt, không lan sang kỳ khác.
- Loại báo cáo: thiếu từng trường, 16 cặp chỉ tiêu và bộ phận, hiệu lực trước, đúng và sau ngày đầu kỳ, phạm vi viết khác.
- Thực đơn: ID không tồn tại, thực đơn chưa có bữa.

### Chưa kiểm

- Hai người cùng lúc lưu hai dòng trùng ca. Trình và duyệt vẫn chặn.
- Đổi chéo từ ba chủ nhiệm trở lên; đổi chéo trên trình duyệt.
- `tests_api/` có một test đến muộn theo `don_den` (`test_late_arrival_flag_boundary_at_0830`). Test này đỏ từ trước vì đặt giờ qua `?time=`; ca 08:30 của nó còn trái tài liệu. Không sửa vì bộ này không còn dùng.

## Sửa L33: một người giữ nhiều hệ thống con (24/12/2026)

Phạm vi: tài khoản và phân quyền (MH-01), chọn vai theo phiên, mọi luồng duyệt, báo cáo theo bộ phận. Test mới `tests_backend/test_41_subsystems.py`. Có đổi cấu trúc CSDL: bảng `CAP_HE_THONG_CON`, cột `nguoi_lap` ở năm bảng, `nguoi_trinh` ở ba bảng. Chưa commit. Còn L34.

### Kết quả

| Bộ | Trước | Sau |
|---|---|---|
| `tests_backend/` | 17.487 ca, 2 đỏ | 17.771 ca, 1 đỏ, không ca nào mới đỏ |
| Test cũ giữ lại, `tests/`, giao diện, ràng buộc CSDL | Đều đạt | Đều đạt |
| Gỡ riêng từng phần, 27 lần | – | Đỏ thêm từ 1 đến 21 ca mỗi lần |

Test sửa: `test_kiem_nhiem_hai_he_thong_con` đòi tài khoản thứ hai cho cùng một người, trái ERD, nay dùng thao tác cấp thêm và kiểm chặt hơn. Unit test xác nhận biến động thêm cột người lập và ca tự xác nhận.

### Biên đã kiểm

- Cấp: tám cặp vai chính và vai thêm; trùng vai chính, trùng vai đã cấp, `gv` cho tài khoản `gv2` và `gv3`; ba vai thêm cùng lúc; chín giá trị vai không hợp lệ; bốn yêu cầu cùng lúc chỉ một được ghi.
- Người nhận: nghỉ và tạm nghỉ bắt đầu đúng hôm nay và ngày mai; tài khoản không tồn tại.
- Thu hồi: phiên đang mở, thu hồi lần hai, cấp lại, giữ vai khác, tự thu hồi vai quản trị, khóa tài khoản, nghỉ việc.
- Không gộp quyền: đủ 107 thao tác và 14 màn hình với người giữ cả Văn phòng và Kế toán, xét từng vai.
- Tự duyệt: 20 quyết định, cùng một yêu cầu thì người lập bị 403 và người khác duyệt được; nhánh từ chối; người lập và người trình là hai người; vai lập đã thu hồi; quyền chuyên trách; hồ sơ cũ không có người lập.
- Nâng cấp CSDL cũ, chạy hai lần.

### Chưa kiểm

- Thu hồi đúng lúc người đó đang gửi một thao tác.
- Hai người lần lượt sửa một bản nháp rồi người sửa đi duyệt.
- Trên trình duyệt chưa thử tự duyệt bằng hai vai, chỉ kiểm qua API.

## Sửa L34: ghi chú theo dòng và tệp đính kèm của báo cáo (24/12/2026)

Phạm vi: lập, sửa, gửi, tiếp nhận và xem báo cáo (MH-14), trường nhập có tệp, giới hạn thân yêu cầu, tuyến tải tệp. Test mới `tests_backend/test_42_report_notes.py`. Có đổi cấu trúc CSDL: bảng `GHI_CHU_DONG_BAO_CAO`, `TEP_BAO_CAO`, sáu trigger khóa phiên đã gửi. Chưa commit. Cả 39 lỗi đã sửa.

### Kết quả

| Bộ | Trước | Sau |
|---|---|---|
| `tests_backend/` | 17.771 ca, 1 đỏ | 17.986 ca, không ca đỏ |
| Test cũ giữ lại, `tests/`, giao diện, ràng buộc CSDL | Đều đạt | Đều đạt |
| Gỡ riêng từng phần, 29 lần | – | Đỏ thêm từ 1 đến 16 ca mỗi lần |

Test sửa: unit test gửi báo cáo dùng kho giả, nay khai thêm ghi chú dòng. Ca đỏ của L34 giữ nguyên.

### Biên đã kiểm

- Kích thước tệp: 1 MiB trừ 1, đúng 1 MiB, cộng 1 và cộng 3 byte; tệp rỗng; năm tệp 1 MiB trong một lần gửi; mã hóa base64 hỏng.
- Loại tệp: sáu đuôi hợp lệ, chữ hoa; đuôi lạ, không đuôi, đuôi kép; nội dung khác đuôi, thiếu một byte chữ ký, gói zip hỏng hoặc thiếu mục lục.
- Tên tệp: 120 và 121 ký tự, đường dẫn, ký tự điều khiển, xuống dòng, ký tự đổi chiều chữ, ký tự ẩn, nửa cặp surrogate; trùng tên khác hoa thường và khác cách gõ dấu.
- Số tệp: 0 + 5, 4 + 1, 4 + 2, 5 + 1, 6 trong một lần; đủ năm rồi bỏ một thêm một; bỏ và thêm lại cùng tên.
- Ghi chú dòng: 100 và 101 dòng, 2.000 và 2.001 ký tự, thiếu trường, dòng trùng, dòng bịa, dòng của lớp khác, dòng không còn khớp khi gửi, khoản đã thu đủ, bảng chưa phát hành, ngày chưa khóa.
- Trạng thái: sửa sau khi gửi, phiên mới sau duyệt và sau yêu cầu bổ sung, bàn giao khi còn nháp và khi đã có quyết định, sai một phần thì không lưu gì; sửa thẳng CSDL bị trigger chặn.
- Phạm vi: đủ 13 vai tải tệp của nháp và của phiên đã duyệt; mã tệp lạ; bỏ tệp của báo cáo khác; chưa đăng nhập.
- Nâng cấp CSDL cũ, chạy hai lần.

### Chưa kiểm

- Hai yêu cầu cùng lúc thêm tệp vào một bản nháp.
- Báo cáo thu toàn trường có rất nhiều khoản nợ: chưa đo thời gian mở màn hình.
- Mở tệp tải về bằng phần mềm văn phòng thật.
- Chọn tệp bằng hộp thoại của trình duyệt. Khi thử, tệp được gán vào ô chọn bằng mã.

## Đối chiếu checklist nhóm 02 người (27/12/2026)

Phạm vi: sheet "Nhóm 02 người", 20 tiêu chí, trên nhánh `ui-ux` (`072201f`), có so với `origin/main` (`af3c0de`). Chỉ kiểm, không sửa mã. **Kết luận: chưa đáp ứng hoàn toàn.** Phần chạy được và kiểm thử đạt; hồ sơ thiết kế, đóng gói và dữ liệu mẫu còn thiếu.

### Điểm chưa đạt

| Tiêu chí | Thiếu | Căn cứ |
|---|---|---|
| 1.1, 3.1 | UC-09 đặc tả trả trẻ theo nhóm nhưng mã chỉ có `group_arrival`. Chưa có lệnh khóa kỳ chuyên cần (F1.3.4) và nhắc nợ (F1.6.5) | Danh sách `ACTIONS`, `ma-tran-chuc-nang.md` |
| 1.2 | Chỉ xuất XLSX và CSV, chưa có PDF | Gọi `export(..., "pdf")` bị từ chối |
| 1.3 | Seed 357 dòng nhưng 2 kỳ thu, 2 biên lai, 4 dòng chuyên cần; không có bảng thu nháp hay chờ duyệt. Tổng hợp toàn trường chỉ có 1 dòng, giá trị 0 | CSDL dựng mới từ bản sao sạch |
| 1.4 | `main` và `ui-ux` rẽ nhánh (4 và 3 commit riêng), gộp thử xung đột 11 tệp. 81/88 commit nằm trong 26/11–02/12. Chưa có video. Slide mới chưa commit | `git merge-tree`, `git log` |
| 2.3 | Truy vấn lặp theo số trẻ: MH-08 từ 21 lên 78 câu, MH-09 từ 22 lên 43, MH-10 từ 19 lên 38; Việc chờ duyệt 201 câu. Thời gian vẫn khoảng 10 ms mỗi màn | Đếm câu SQL trên seed nhỏ và seed 26 trẻ |
| 2.4 | Tên màn hình `mh-NN`, không theo `frm…_dm_`, `frm…_nv_` của tài liệu hướng dẫn | Trang 24 của PDF |
| 4.1 | Biểu đồ lớp là lớp phân tích theo bảng, không có phương thức, chỉ có liên kết thường. ERD thiếu 6 bảng, biểu đồ lớp thiếu 16 bảng so với schema | So tên bảng tự động |
| 4.2 | 2 sơ đồ trạng thái, đều của TV2; không có sơ đồ tuần tự, TV1 chưa có sơ đồ nào | Tìm trong `docs/` |
| 4.3 | Chưa có Package Diagram | Tìm trong `docs/` |
| 4.5 | Tầng data của TV2 đọc thẳng 13 bảng của TV1, TV1 đọc 8 bảng của TV2. Chỉ đọc, không ghi chéo. `test_architecture.py` chỉ kiểm import nên không thấy | Quét `FROM`/`JOIN` |
| 5.1 | Chưa có một ma trận mã ca kiểm thử chung ghi rõ TV1/TV2 | `docs/` |

### Biên và lỗi tiêm đã kiểm

Tám lỗi tiêm vào bản sao, chạy `tests/`: trần sĩ số `<` thành `<=`, khóa 09:00, nghỉ ngắn 5 ngày, giờ đón bằng giờ trả, đến muộn đúng mốc, tắt rollback, bỏ kiểm tra vai, cho tự duyệt. Cả 8 đều có test đỏ; bản đối chứng không sửa thì xanh.

### Kết quả chạy

- `tests_backend/`: 18.017/18.017.
- `tests/`, ràng buộc CSDL, test Node: đạt trên cả `ui-ux` (256 test Python) và `main` (252).
- `tests_e2e/`: 1.122/1.122, không ca bỏ qua.

### Chưa kiểm

- Bản gộp của `main` và `ui-ux`: chưa có nên chưa chạy.
- Máy không cài sẵn Python; mới thử bản sao sạch trên máy này.
- Mở tệp Excel bằng phần mềm thật.
- Phần vấn đáp: Live OCP, đặt breakpoint, hỏi chéo. Tài liệu và test không chứng minh được phần này.
- Review chéo trên GitHub (máy không có `gh`).

### Bổ sung sơ đồ (27/12/2026)

Đã vẽ [UML lớp](design/uml-lop-he-thong.md) (51 lớp, 71 quan hệ), [6 sơ đồ hành vi](design/so-do-hanh-vi.md) (4 tuần tự, 2 trạng thái, mỗi thành viên 3), [sơ đồ gói](design/so-do-goi.md) và bổ sung 6 bảng còn thiếu vào ERD. Ba dòng 4.1, 4.2, 4.3 và ý "ERD thiếu 6 bảng" ở bảng trên là tình trạng trước khi vẽ.

- UML: tên lớp, thuộc tính, phương thức lấy từ mã. Từng quan hệ được so với đối tượng do `AppScope` tạo ra hoặc với mã nguồn.
- Tuần tự: chạy 9 tình huống trên CSDL tạm và ghi lại lời gọi. Mọi mũi tên gọi hàm giữa các lớp đều xuất hiện, đúng thứ tự.
- Trạng thái: thử các bước chuyển bị cấm, đều bị chặn với mã 403 hoặc 409. Mốc khóa ngày: 08:59 bị từ chối, 09:00 được nhận, khóa lần hai bị từ chối.
- Đã đối chiếu lại sau khi gộp `main` vào `ui-ux`: sơ đồ lớp, tuần tự và gói vẫn khớp mã.
- Chưa kiểm: hiển thị trên GitHub.

## Gộp `main` vào `ui-ux` (27/12/2026)

Gộp `origin/main` (`af3c0de`) vào `ui-ux` (`aae8b1a`). Giữ chức năng của cả hai bên, giao diện theo bộ màu của `ui-ux`, đồng hồ chỉ lấy từ máy chủ.

### Lỗi tìm thấy khi gộp, đã sửa

| Lỗi | Test |
| --- | --- |
| Bếp ghi giao suất hai lần cho một bảng chốt vẫn được nhận, vì lược đồ gộp bỏ mất khóa chính cũ | Hai ca `meal_send` trong `tests_backend/` |
| CSDL phiên bản 2 đã có không được bổ sung bảng, cột, trigger mới | `test_older_merged_demo_is_upgraded_in_place`, `test_older_live_database_is_upgraded_and_keeps_its_rows` |
| Xem "Tất cả kỳ" thì không lập được bảng phải thu | `test_child_has_one_bill_per_period` |
| Có nhiều ô sai thì lỗi hiện ở ô cuối thay vì ô đầu | `test_every_field_stops_bad_values` |
| Màu riêng của `workday.css` đè lên bộ màu chung | Xem trên trình duyệt |
| Bảng bổ sung trong ERD làm bộ kiểm tra đếm 54 thay vì 48 thực thể (có từ `aae8b1a`) | `database/test_constraints.py` |

Các test trình duyệt đổi theo giao diện mới: đăng nhập vào Việc hôm nay, chốt điểm danh qua hộp xác nhận, nút chốt suất chỉ có từ mốc chốt, đóng biểu mẫu đang nhập thì hỏi lại.

### Kết quả chạy trên bản gộp

- `tests_backend/`: 18.017/18.017. `tests_e2e/`: 1.120/1.120.
- `tests/`: 265. Test Node: 10. `on-tap/tests`: 462. Test API cũ được giữ: 404. Ràng buộc CSDL: đạt.

### Biên đã kiểm

- Chốt điểm danh: 08:59, 09:00, 09:01, bấm đúp, người khác chốt trước, quay lại không ghi gì.
- Chốt suất trưa: 09:14, 09:15, máy khác còn mở biểu mẫu cũ.
- Nâng cấp CSDL: tệp do bản `main` tạo, thiếu bảng, thiếu cột, view và trigger cũ, chạy hai lần liên tiếp.
- Đóng biểu mẫu đang nhập: từ chối giữ nguyên chữ, đồng ý thì đóng, cả hai không ghi CSDL.

### Chưa kiểm

- Workflow `check.yml` trên GitHub, vì chưa đẩy.
- Chế độ vận hành với dữ liệu thật và nhiều người dùng cùng lúc.
- Trọn bộ `tests_api/` cũ.

## Sửa theo danh sách việc cần sửa (27/12/2026)

Phạm vi: việc 1–8 của [checklist-can-sua.md](checklist-can-sua.md), trên nhánh `ui-ux` (`8a571ed`). Các dòng 1.1, 1.2, 1.3, 2.3, 4.5, 5.1 ở mục "Đối chiếu checklist nhóm 02 người" là tình trạng trước lần sửa này.

### Lỗi tìm thấy khi sửa, đã sửa

| Lỗi | Test |
| --- | --- |
| Ngừng lớp (MH-02) vẫn được khi lớp còn phân công đã duyệt hoặc chờ duyệt. Dòng thuộc phương án để trống trạng thái, mã cũ chỉ xem trạng thái của dòng. Trái QT-PC-01 | `test_khong_ngung_lop_con_phan_cong`, `test_phuong_an_cho_duyet_giu_lop_ban_nhap_thi_khong`, `test_class_assigned_counts_drafts_only_without_a_date` |

### Biên đã kiểm

| Phần | Giá trị |
| --- | --- |
| Trả nhóm | 1, 35, 36, 100, 101 trẻ, danh sách rỗng, trẻ trùng. Giờ giao ngay trước, đúng, ngay sau giờ đón và giờ ghi. Ủy quyền hết hạn trước, đúng, sau ngày trả; thu hồi trước, đúng, sau giờ giao |
| Khóa kỳ | 08:59 và 09:00 của ngày học cuối, ngày cuối là ngày nghỉ hoặc cuối tuần, kỳ không có ngày học, kỳ còn đề nghị chờ |
| Nhắc nợ | Đúng hạn nộp, sau hạn 1 ngày, nợ 0 đồng và 1 đồng, nợ đã cấn trừ hết, trẻ thôi học, bảng chưa phát hành |
| Dữ liệu mẫu | Bốn chỉ tiêu, nợ, dư, quyết toán tiền ăn khớp bảng tính tay. Mỗi ngày có mặt có đúng một lượt đón, một lượt trả, một suất mỗi bữa |
| Truy vấn | Thêm 100 trẻ vào một lớp, số câu SQL của mọi màn hình và Việc chờ duyệt không đổi. Quyền vừa thu hồi có tác dụng ở lần mở kế tiếp |
| Hợp đồng đọc | Khoảng [từ, đến) của kỳ thu và phân công ở ngày trước, đúng, sau hai đầu. CSDL cũ thiếu view hoặc có view sai, nâng cấp hai lần |
| Ngừng lớp | Phân công đến hết 13/11: ngừng từ 12/11 và 13/11 bị từ chối, từ 14/11 được. Phương án nháp không giữ lớp, chờ duyệt thì giữ |
| Bản in | Có và không có dòng, theo bộ lọc, báo cáo nháp, ghi chú chứa thẻ HTML, trình duyệt chặn cửa sổ mới, dựng tệp PDF khổ dọc và ngang |

So màn hình trước và sau khi thay bảng bằng view: 488 lượt mở theo màn hình, vai, ngày, giờ. Dữ liệu giống hệt, số câu SQL bằng nhau.

### Kết quả chạy

- `tests_backend/`: 18.266. `tests_e2e/`: 1.140. `tests/`: 288.
- Test Node: 10. `on-tap/tests`: 462. Test API cũ được giữ: 404. Ràng buộc CSDL: đạt.
- Test API cũ được giữ từng đỏ 14 ca vì đếm số kỳ thu và số khoản của dữ liệu mẫu nhỏ. `tests_api/harness.py` nay dựng CSDL không có dữ liệu tháng 9, giống `tests/support.py`. Không sửa điều kiện kiểm tra nào.
- `test_real_lessons_render_on_phone` của trang ôn tập đỏ một lần khi chạy song song. Chạy riêng hai lần và chạy cả bộ thêm ba lần đều đạt. Chưa rõ nguyên nhân lần đỏ đó.

### Chưa kiểm

- In ra máy in thật và lưu PDF trên Edge, Firefox. Mới dựng PDF bằng Chrome.
- Báo cáo dài hơn một trang giấy.
- Trọn bộ `tests_api/` cũ.
- Hai người ghi nhắc nợ cho cùng một bảng cùng lúc.
- Giảng viên có chấp nhận view dùng chung là hợp đồng (4.5) và tên màn hình `MH-NN` (2.4) hay không.

## Enum trạng thái và đóng gói lớp miền (27/12/2026)

Phạm vi: phần còn thiếu của tiêu chí 2.4, 3.2, 4.4, 5.1 sau khi đối chiếu lại phiếu chấm, trên nhánh `ui-ux`.

### Đã sửa

| Việc | Kết quả |
| --- | --- |
| Trạng thái viết bằng chuỗi rải rác | Enum ở `src/shared/statuses.py` và ở domain của từng nghiệp vụ. Giá trị khớp ràng buộc `CHECK` của 11 cột |
| Thuộc tính công khai của lớp miền gán lại được | 29 lớp dùng `@immutable`. `Account`, `OneTimeCode` giữ trạng thái trong trường riêng tư |
| Ba hàm không nơi nào gọi | Đã bỏ `ExporterFactory.formats`, `DailyAttendance.lock_due`, `EventBus.handler_count` |
| Số liệu cũ trong slide và kịch bản thuyết trình | Lấy lại theo mã ngày 27/12. Mức tự chấm lần 1 giữ nguyên |
| Kịch bản demo dùng ô chọn vai và ngày trên màn hình, nay không còn | Viết lại theo đăng nhập và `--day`. Các thao tác ghi ở bước 5, 6, 8, 9 và kết quả bước 10 đã chạy thử qua API trên CSDL tạm |

### Biên đã kiểm

Trước đó đổi thử 40 phép so sánh trong mã, `tests/` bắt được 31. Trong chín chỗ lọt, ba chỗ không làm đổi kết quả nên không cần test. Sáu chỗ còn lại nay có test, đổi thử lại đều bị bắt:

| Phần | Giá trị |
| --- | --- |
| Mật khẩu | Độ dài tối thiểu 0 bị từ chối, 1 được nhận. `n` bằng 1 bị từ chối, 2 được nhận |
| Loại báo cáo | Hiệu lực bắt đầu đúng ngày đầu kỳ và muộn hơn một ngày. Hiệu lực kết thúc đúng ngày đầu kỳ và trước ngày đó |
| Mốc giờ vận hành | Hai mốc bằng nhau và lệch một phút ở từng cặp mốc |
| Nhận trẻ hộ | Duyệt đúng phút trả và sau một phút. Yêu cầu chưa duyệt, sai lượt đón, chưa có lượt đón |
| Sửa biên lai | Số thu sau sửa là 1, 0, -1 đồng |
| Tệp đính kèm báo cáo | Tên 120 và 121 ký tự. Gói Office thiếu từng phần bắt buộc |
| Lớp miền | Gán lại, xóa thuộc tính, sửa dòng dữ liệu bên trong, sửa dòng gốc sau khi tạo đối tượng |

### Kết quả chạy

- `tests/`: 301. `tests_backend/`: 18.266. `tests_e2e/`: 1.140. Test Node: 10.
- Test API cũ được giữ: 404. `on-tap/tests`: 462. Ràng buộc CSDL: đạt.
- Khi chạy `tests_e2e/`, máy chủ thử in một lần `database disk image is malformed`, không test nào đỏ. Bộ thử chép đè CSDL tạm giữa hai test, có thể trùng lúc trang cũ còn gửi yêu cầu. Chưa tái hiện riêng để xác nhận.

### Chưa kiểm

- Đổi thử phép so sánh ở tầng services, data và presentation. Mới làm ở các chỗ đã chọn.
- Các bước demo trên trình duyệt. Mới chạy thử qua API.
- Ảnh màn hình và hình vẽ sơ đồ lớp trong slide vẫn là bản cũ.

## Báo cáo công nợ và tên màn hình (27/12/2026)

Phạm vi: phần còn thiếu của tiêu chí 1.2 và 2.4, trên nhánh `ui-ux`.

### Đã sửa

| Việc | Kết quả |
| --- | --- |
| TV2 mới có một báo cáo riêng (THU) | Thêm chỉ tiêu `CONGNO` do Kế toán lập, đi qua lập, gửi, duyệt như các báo cáo khác. Chụp còn nợ, phải thu, đã thu và cấn trừ, quá hạn cuối kỳ |
| Phát hành bảng phải thu và sửa kỳ thu không báo cho báo cáo | `BillingService` phát `SourceDataChanged`. Báo cáo công nợ đã duyệt chuyển "Cần cập nhật" |
| Hộp việc chờ duyệt viết trạng thái bằng chuỗi, hai lệnh import thừa | Dùng `ConfirmationStatus`, `TripStatus`, `ReportStatus`. Đã bỏ import thừa |
| Tên màn hình khác mẫu `frm…_dm_`, `frm…_nv_` | Thêm bảng đối chiếu trong [screen-map.md](design/screen-map.md#đối-chiếu-tên-form-với-tài-liệu-hướng-dẫn). Mã nguồn vẫn dùng `MH-NN` |
| Slide ghi 10 nhánh BFD, tài liệu phân tích ghi 7 nhánh | Slide và kịch bản vẽ lại theo 7 nhánh, 14 lá. 43 mã khảo sát được gọi là chức năng chi tiết |
| Nút "Mở chi tiết" trong ngăn báo cáo bị bóp dọc | Sửa trong `styles.css` |

### Biên đã kiểm

| Phần | Giá trị |
| --- | --- |
| Kỳ thu | Kỳ không có bảng, kỳ thu khác, bảng ở từng bước nháp, chờ duyệt, đã duyệt, đã phát hành |
| Còn nợ | Chưa thu, còn đúng 1 đồng, thu đủ, thu thừa 1 đồng |
| Quá hạn | Hạn nộp trước ngày cuối kỳ một ngày, đúng ngày cuối kỳ, sau một ngày |
| Phạm vi | Từng lớp, tổng các lớp bằng toàn trường, trẻ chuyển lớp giữa kỳ, trẻ thôi học giữa kỳ còn nợ |
| Nguồn đổi sau duyệt | Thu 1 đồng, phát hành thêm bảng, duyệt điều chỉnh, sửa biên lai, cấn trừ dư có, dời hạn nộp. Hai thay đổi bù nhau làm tổng nợ không đổi vẫn bị phát hiện |
| Quyền | Bốn vai không duyệt được. Mỗi bộ phận chỉ lập được chỉ tiêu của mình |

### Kết quả chạy

- `tests/`: 303. `tests_backend/`: 18.302. `tests_e2e/`: 1.141. Hai tệp test Node: đạt.
- Test API cũ được giữ: 404. `on-tap/tests`: 462. Ràng buộc CSDL: đạt.
- Máy chủ thử của `tests_e2e/` in 12 lần `database disk image is malformed`, không test nào đỏ. Các lần đều ở yêu cầu GET. Bộ thử ghi đè tệp CSDL tạm giữa hai test (`harness.py`), ứng dụng không làm việc này. Chưa tái hiện riêng.

### Chưa kiểm

- Hai người cùng gửi báo cáo công nợ, hoặc thu tiền đúng lúc báo cáo đang được duyệt.
- CSDL demo tạo trước ngày này chưa có báo cáo công nợ tháng 9. Cần dựng lại bằng `python -I database/build_demo_db.py`.
- Ảnh màn hình trong slide và hình lớp UML vẫn là bản cũ. Hình không có `DebtMetric`.
