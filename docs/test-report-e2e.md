# Báo cáo kiểm thử E2E trên trình duyệt

Ngày 24/12/2026. Nhánh `ui-ux`, gốc `8ed3ff8` cộng thay đổi chưa commit. Bộ test ở [tests_e2e/](../tests_e2e/README.md). Không sửa mã nguồn, giao diện, CSDL gốc hay cấu hình.

## 1. Kết luận

**Cả 16 lỗi E01 đến E16 đã sửa ngày 25/12/2026.** Bộ test không còn ca đỏ. Không tìm thấy lỗi làm sai số tiền, giao nhầm trẻ hoặc vượt quyền trong các ca đã kiểm.

| Tổng ca | Đạt | Đỏ | Lỗi dựng | Bỏ qua | Thời gian |
| --- | --- | --- | --- | --- | --- |
| 1.122 | 1.122 | 0 | 0 | 0 | 5 phút 04 giây (8 tiến trình, chạy một mình) |

Bảng trên là lượt chạy sau khi sửa cả 16 lỗi. Trước khi sửa: 1.081 ca, 35 đỏ. Các mục "Tái hiện" và "Thực tế" bên dưới mô tả hệ thống trước khi sửa.

| Mức | Số lỗi | Nghĩa |
| --- | --- | --- |
| Cao | 2 (đã sửa) | Người dùng không làm việc được, hoặc hồ sơ quyết định bị ghi sai |
| Trung bình | 8 (đã sửa) | Thiếu bước hoặc nút mà tài liệu yêu cầu, thông báo người dùng không hiểu |
| Thấp | 6 (đã sửa) | Sai mặc định, sai lời nhắc, sai bố cục, còn cách làm khác |

Môi trường: Windows 11, Google Chrome đã cài, Python với Playwright 1.66.1, pytest 9.2.0. Các lỗi E03 đến E07, E11, E12 và E14 còn được tái hiện bằng một kịch bản riêng trên `prototype/server.py` chạy ở tiến trình khác; E01 được đo riêng cũng trên máy chủ đó.

## 2. Lỗi Cao

### E01. Nhiều người mở trang cùng lúc thì trang kẹt ở khung trống (đã sửa)

- **Tái hiện:** chạy `python prototype/server.py`. Cho 13 máy đã đăng nhập mở `/mh-04/index.html` cùng một lúc.
- **Mong đợi:** cả 13 máy thấy dữ liệu.
- **Thực tế trước khi sửa:** một số tệp bị từ chối kết nối (`ERR_CONNECTION_REFUSED`). Nếu tệp hỏng là `bootstrap.js`, `excel.js` hoặc `api-ui.js` thì trang đứng ở khung trống, không báo lỗi, phải tự tải lại. Đo trên máy chủ thật:

| Số người mở cùng lúc | Lượt mở | Trang kẹt |
| --- | --- | --- |
| 1 | 39 | 0 |
| 2 | 28 | 1 |
| 4 | 8 | 3 |
| 8 | 24 | 8 |
| 13 | 26 | 12 |

- **Nguyên nhân:** `ThreadingHTTPServer` giữ hàng chờ kết nối mặc định là 5, trong khi mỗi trang mở nhiều kết nối. Khi máy đang tải nặng, một người mở cũng gặp (1 trong 4 lần chạy toàn bộ).
- **Đã sửa:** lớp `WebServer` ở [http_server.py](../src/presentation/http_server.py) nhận hàng chờ 128 kết nối. [bootstrap.js](../prototype/shared/bootstrap.js) báo "Trang chưa tải xong" kèm nút **Thử lại** khi `navigation.js`, `excel.js` hoặc `api-ui.js` không tải được.
- **Đo lại trên máy chủ thật:** 1, 2, 4, 8, 13 và 30 người cùng lúc, tổng 320 lượt mở, không trang nào kẹt và không tệp nào bị từ chối.
- **Còn lại:** nếu chính `bootstrap.js` hoặc tệp CSS không tải được thì trang vẫn chưa tự báo lỗi.
- **Test:** `test_everyone_can_open_the_system_at_the_same_time`, `test_page_whose_script_failed_says_so_and_can_retry` (3 ca).

### E02. Lý do quyết định bị điền sẵn bằng lời của người đề nghị (đã sửa)

- **Tái hiện:** kế toán lập chứng từ điều chỉnh ở MH-13, lý do "Tính nhầm". Hiệu trưởng mở chứng từ, bấm quyết định, chọn **Từ chối**, không gõ gì thêm rồi bấm lưu.
- **Mong đợi:** ô lý do trống, hệ thống yêu cầu nhập lý do từ chối.
- **Thực tế trước khi sửa:** ô đã có sẵn "Tính nhầm". Lưu thành công, và "Tính nhầm" được ghi thành lý do từ chối của Hiệu trưởng. Máy chủ có chặn lý do trống, nhưng giao diện làm điều kiện đó mất tác dụng.
- **Cũng xảy ra ở:** quyết định điều chỉnh chuyên cần ở MH-09 (điền sẵn "Báo nghỉ sai"), hủy báo nghỉ ở MH-08 (điền sẵn "Về quê"), và quyết định phương án phân công ở MH-07 khi phương án từng bị trả lại (điền sẵn ý kiến lần trước, tìm thấy lúc sửa).
- **Nguyên nhân:** nút thao tác trong ngăn chi tiết truyền cả bản ghi cũ vào biểu mẫu, nên ô trùng tên với một cột thì nhận giá trị cũ.
- **Đã sửa:** chỗ mở biểu mẫu đó ở [api-ui.js](../prototype/shared/api-ui.js) luôn để trống `ly_do` và `y_kien`, áp dụng cho mọi thao tác. Ngoại lệ riêng cho `subsystem_revoke` không còn cần nên đã bỏ.
- **Test:** `test_reason_of_a_decision_is_typed_by_the_decider` (3 ca), `test_rejected_voucher_needs_a_reason`, `test_old_opinion_is_not_offered_for_the_next_decision`.

## 3. Lỗi Trung bình

### E03. Hàng đợi của Hiệu trưởng mở nhầm danh sách trống (đã sửa)

- **Tái hiện:** văn phòng gửi đề nghị sửa ngày sinh ở MH-04. Hiệu trưởng vào **Việc chờ duyệt**, bấm "Đề nghị sửa ngày sinh, giám hộ chính · 1".
- **Mong đợi:** mở danh sách có đề nghị đó.
- **Thực tế:** mở "Hồ sơ trẻ" với dòng "Không có mục nào khớp". Đề nghị vẫn nằm ở tab **Chờ quyết định**, người duyệt phải tự tìm.
- **Đã sửa:** bảng tên tab viết tắt ở `api-ui.js` đổi `history` thành `roster` cho mọi màn hình; nay chỉ áp dụng ở MH-08, và tên tắt `fees` đã bỏ. Nguyên nhân ghi lúc đầu (thiếu tab trong bố cục) không đúng. Chỗ sửa này hết luôn E11.
- **Test:** `test_every_queue_link_opens_the_waiting_items[bgh]`.

### E04. Trả lại bảng phải thu không có chỗ ghi ý kiến (đã sửa)

- **Tái hiện:** kế toán trình bảng thu. Hiệu trưởng mở ở MH-12, bấm quyết định, chọn **Từ chối**.
- **Mong đợi:** có ô ý kiến (UC-06, bước 10: "Ban giám hiệu trả lại kèm ý kiến").
- **Thực tế:** biểu mẫu chỉ có ô quyết định. Bảng về `Nháp` mà kế toán không biết phải sửa gì.
- **Đã sửa:** `12/bill_decide` có thêm `y_kien`, bắt buộc khi trả lại (409 nếu trống), lưu ở cột mới `BANG_PHAI_THU.y_kien`. Kế toán thấy ý kiến ngay trên dòng và trong chi tiết. Duyệt không kèm ý kiến thì ý kiến cũ được xóa.
- **Test:** `test_returning_a_bill_asks_for_an_opinion`, `test_bill_is_not_returned_without_an_opinion` (2 ca), `test_accountant_reads_the_opinion_and_the_next_decision_starts_empty`, `test_bang_thu_tra_lai_phai_co_y_kien` ở `tests_backend/`.

### E05. Đón cả nhóm lưu ngay, không có hộp xác nhận (đã sửa)

- **Tái hiện:** giáo viên mở MH-08, tab Đón, đánh dấu vài trẻ, bấm nút đón nhóm.
- **Mong đợi:** hộp xác nhận liệt kê trẻ đã chọn, cho ghi người đưa trẻ và ghi chú, rồi mới lưu (UC-08 bước 4, `design-system.md`, `screen-map.md`).
- **Thực tế:** bấm một lần là lưu. Chọn nhầm trẻ thì phải hủy từng lượt.
- **Nguyên nhân:** `saveGroup` ở [api-ui.js:1757](../prototype/shared/api-ui.js) gửi thẳng.
- **Đã sửa:** nút đón nhóm mở hộp xác nhận liệt kê tên, mã, lớp của trẻ, giờ đón và ô ghi người đưa trẻ kèm ghi chú. Chỉ ghi khi bấm **Xác nhận đón N trẻ**. Mất mạng thì hộp giữ nguyên nội dung để thử lại.
- **Test:** `test_group_arrival_asks_for_confirmation_with_the_list` và năm ca `test_group_*` mới: quay lại, ghi chú, tên có thẻ HTML, mất mạng, bấm hai lần.

### E06. MH-02 không có nút nhập danh mục hàng loạt (đã sửa)

- **Tái hiện:** Hiệu trưởng mở MH-02 tab Danh mục hệ thống; kế toán mở tab Biểu phí.
- **Mong đợi:** có nút nhập tệp (UAT QT08 gồm F1.0.2 và F1.6.1). Máy chủ đã hỗ trợ và có trả về hồ sơ nhập này cho hai vai.
- **Thực tế:** nút được tạo nhưng luôn bị ẩn, vì bố cục MH-02 không khai báo `imports` ([api-ui.js:138](../prototype/shared/api-ui.js) và dòng 1384).
- **Đã sửa:** có nút **Nhập danh mục hàng loạt** ở tab Danh mục hệ thống và tab Biểu phí.
- **Test:** `test_import_button_is_where_the_role_needs_it` (2 ca).

### E07. Văn phòng không có nút lập mục danh mục (đã sửa)

- **Tái hiện:** văn phòng mở MH-02.
- **Mong đợi:** lập được mục danh mục (ma trận chức năng, F1.0.2 và Phụ lục A dòng `catalog`).
- **Thực tế:** chỉ có tab lớp học và tab năm học, nhóm tuổi; nút duy nhất là **Lập lớp**. Máy chủ vẫn cho phép thao tác này.
- **Tài liệu mâu thuẫn:** UC-02 bước 2 chỉ giao văn phòng danh mục lớp.
- **Đã sửa:** người dùng chọn theo UC-02 ngày 25/12/2026. Đã bỏ quyền `catalog` của văn phòng ở máy chủ và sửa ma trận chức năng; văn phòng chỉ lập danh mục lớp.
- **Test:** `test_import_button_says_what_it_imports_and_only_where_it_applies`; `tests_backend/` kiểm văn phòng bị từ chối theo Phụ lục A.

### E08. Mất mạng hoặc máy chủ trả trang lỗi thì hiện câu tiếng Anh kỹ thuật (đã sửa)

- **Tái hiện:** điền một biểu mẫu, ngắt mạng, bấm lưu.
- **Mong đợi:** câu tiếng Việt cho biết chưa lưu được và cách làm tiếp.
- **Thực tế:** hiện `Failed to fetch`. Khi máy chủ trả trang lỗi không phải JSON thì hiện `Unexpected token '<', "<h1>Bad Gateway</h1>" is not valid JSON`. Dữ liệu đã nhập vẫn còn, có mạng lại thì lưu được đúng một lần.
- **Nguyên nhân:** hàm `api` ở [api-ui.js:227](../prototype/shared/api-ui.js) không bắt lỗi của `fetch` và `response.json()`.
- **Đã sửa:** mọi lời gọi máy chủ đi qua `DemoNav.requestJSON` ở [navigation.js](../prototype/shared/navigation.js), kể cả đăng nhập và xuất tệp. Câu báo là "Không kết nối được máy chủ. Kiểm tra mạng rồi thử lại." hoặc "Máy chủ đang gặp sự cố. Thử lại sau ít phút."
- **Test:** `test_lost_connection_is_explained_in_vietnamese`, `test_broken_server_reply_is_explained_in_vietnamese`, `test_sign_in_without_connection_is_explained_in_vietnamese`.

### E09. Tải dữ liệu lỗi thì không có nút Thử lại (đã sửa)

- **Tái hiện:** cho `/api/screens/04` trả lỗi 500 rồi mở MH-04.
- **Mong đợi:** có nút **Thử lại** (`design-system.md`, mục Trạng thái dữ liệu).
- **Thực tế:** chỉ có câu báo lỗi, người dùng phải tự tải lại trang.
- **Đã sửa:** câu báo lỗi tải có nút **Thử lại**. Khi đã lưu xong mà chỉ bước tải lại danh sách bị lỗi, câu báo nói rõ việc đã lưu, để người dùng không nhập lại lần nữa.
- **Test:** `test_failed_loading_offers_a_retry_button`, `test_saved_work_is_reported_even_if_the_list_cannot_reload`.

### E10. Nhãn là tên cột CSDL, có cả trên biên lai in cho phụ huynh (đã sửa)

- **Tái hiện:** ở MH-13, mở một biên lai rồi bấm **In biên lai**. Ở màn hình khác, mở chi tiết một dòng.
- **Mong đợi:** nhãn tiếng Việt có dấu.
- **Thực tế:** biên lai in ra có "ngay thu", "phuong thuc", "nguoi thu". Chi tiết ở MH-01 đến MH-13 có các nhãn như "dinh danh", "hieu luc", "han nop", "luc phat hanh". MH-14 không có.
- **Nguyên nhân:** hàm `label` ở [api-ui.js:49](../prototype/shared/api-ui.js) dùng tên cột khi thiếu bản dịch.
- **Đã sửa:** thêm nhãn cho mọi cột còn thiếu. Đối chiếu bằng cách gọi API trước và sau cả 107 thao tác với các vai liên quan: không còn cột nào hiện tên thô.
- **Test:** `test_print_shows_no_raw_column_names`, `test_detail_labels_are_vietnamese` (13 ca, mỗi ca in đủ danh sách nhãn thiếu).

## 4. Lỗi Thấp (đã sửa)

| Mã | Tái hiện | Mong đợi | Thực tế | Test |
| --- | --- | --- | --- | --- |
| E11 | Mở `/mh-02/index.html?tab=fees` | Tab Biểu phí | Mở Danh mục hệ thống, vì [api-ui.js:94](../prototype/shared/api-ui.js) đổi `fees` thành `catalog` | `test_link_to_a_tab_opens_that_tab[MH02]` |
| E12 | Mở MH-08 tab Đón khi đã có trẻ đến | Lọc sẵn `Chưa đón` (UC-08 bước 2) | Hiện tất cả, trẻ đã đón lẫn trong danh sách | `test_arrival_list_starts_with_the_children_not_yet_arrived` |
| E13 | Lập lớp mới chưa duyệt, rồi mở biểu mẫu chuyển lớp ở MH-05 | Lớp chưa duyệt không có trong ô chọn (UAT QT03, QT04) | Vẫn chọn được; máy chủ từ chối lúc lưu và nói rõ lý do | `test_draft_class_cannot_be_chosen_until_approved` |
| E14 | Mở MH-05 khi không có trẻ chờ xếp, chưa tìm hay lọc gì | Báo chưa có dữ liệu | "Không có mục nào khớp. Xóa ô tìm kiếm hoặc đổi bộ lọc để xem thêm." | `test_empty_list_is_not_called_a_failed_search` |
| E15 | Tìm một từ không khớp | Có nút **Xóa bộ lọc** (`design-system.md`) | Không có, phải tự xóa từng ô | `test_filters_can_be_cleared_with_one_button` |
| E16 | Mở ở bề ngang 769 đến 1023 px | Thanh bên thu vào nút Menu (dưới 1024 px) | Thanh bên vẫn chiếm chỗ; chỉ thu từ 768 px trở xuống | `test_sidebar_becomes_a_menu_button_below_1024` (2 ca) |

Cách sửa:

- **E11:** sửa cùng E03.
- **E12:** tab Đón mở sẵn bộ lọc `Chưa đón`. Dòng vừa ghi vẫn hiện kèm kết quả tới lần ghi sau, trẻ lỗi trong nhóm vẫn thấy lý do. Đón hết thì báo "Không còn trẻ nào chưa đón."
- **E13:** API trả tình trạng từng lớp theo ngày (`Đang mở`, `Đã ngừng`, `Chờ mở`, `Nháp`). Ô chọn lớp chỉ có lớp đang mở; MH-07 có thêm lớp năm học mới chờ mở để phân giáo viên trước. Máy chủ vẫn kiểm lại lúc lưu.
- **E14:** tách "Chưa có dữ liệu" (nêu cả lớp hoặc kỳ thu đang chọn) với "Không có mục nào khớp" khi đang lọc.
- **E15:** nút **Xóa bộ lọc** hiện khi đang tìm hoặc lọc, xóa hết trong một lần bấm.
- **E16:** thanh bên thu vào nút Menu từ 1023 px trở xuống, ở cả trang chủ và 14 màn hình.

## 5. Phần đã phủ

| Nhóm | Nội dung |
| --- | --- |
| Thao tác | Cả 107 thao tác chạy đúng qua giao diện và CSDL có đổi; mọi vai được phép đều được kiểm có nút |
| Phân quyền | 13 vai × 14 màn hình: 61 cặp mở được, 121 cặp bị chặn và nêu lý do; thu hồi quyền, khóa tài khoản khi biểu mẫu đang mở; người lập không tự duyệt |
| Ô nhập | 92 biểu mẫu, 895 giá trị sai: rỗng, chỉ khoảng trắng, 2.001 ký tự, 0, −1, 1,5, 10^12, ngày, giờ, tháng sai. Mỗi lần đều kiểm lỗi hiện ra, CSDL không đổi, và sửa lại thì lưu được |
| Mốc giờ | 07:30/07:31, 08:29/08:30, 08:59/09:00, 09:14/09:15, 16:30/16:31, 17:29/17:30; phiên đăng nhập 479/480 phút |
| Số lượng | Nhóm đón 0/1/8/34/35/36; trần lớp từng nhóm tuổi, bằng và hơn 1; chỉ tiêu còn 1 và hết chỗ; tệp đính kèm 1/5/6; tệp 1 MiB và hơn 1 byte |
| Ngày | Nghỉ ngắn 5/6 ngày, hai đơn liền nhau; tạm nghỉ 5/6 ngày; ngày trước và đúng ngày hiệu lực; hạn báo cáo 05/06; chứng chỉ 31/30 ngày; cuối tuần |
| Tiền | Thu thiếu 1 đồng, vừa đủ, thừa 1 đồng, thừa 300.000 đồng; tự trừ số dư; hoàn tới giới hạn; số biên lai trùng; bấm hai lần |
| Luồng dài | Đón → khóa ngày → chốt, giao, nhận suất → đối soát → phát hành → thu tiền; tiếp nhận → duyệt → xếp lớp → đón ngày đầu |
| Giao diện | 14 màn hình ở 375, 768, 1024, 1440 px không tràn ngang; bàn phím; mất mạng; bấm hai lần; thẻ HTML trong tên trẻ |

## 6. Phần chưa phủ

- **Trình duyệt và thiết bị:** chỉ chạy Chrome trên Windows. Chưa chạy Firefox, Safari, Edge, điện thoại thật, trình đọc màn hình; chưa đo tương phản màu.
- **Tổ hợp ô nhập:** mỗi lần chỉ làm sai một ô. Chưa thử mọi tổ hợp nhiều ô sai cùng lúc. Giá trị lớn nhất còn hợp lệ của từng ô chỉ kiểm ở các ô có quy tắc nghiệp vụ.
- **Ô chỉ hiện theo điều kiện:** năm ô của Loại báo cáo ở MH-02, ô trẻ và ô căn cứ trùng ở hồ sơ tiếp nhận, ô tiếp nhận báo cáo ở MH-14 không nằm trong lượt thử giá trị sai.
- **Tải:** chỉ tới 30 máy mở trang cùng lúc. Chưa thử nhiều người cùng lưu liên tục trong thời gian dài.
- **Đồng hồ:** ngày giờ nghiệp vụ là cố định theo cấu hình, nên chưa kiểm trang để mở qua mốc 08:30 hoặc 09:00 mà không tải lại.
- **Học phí:** chuyển lớp, nghỉ giữa kỳ, đối soát sau điều chỉnh hồi tố và các tổ hợp miễn giảm chỉ kiểm ở `tests_backend/`, chưa đi lại qua giao diện.
- **Mở lớp năm học:** mới kiểm lập, sửa dòng, trình, trả lại. Chưa kiểm trên giao diện việc cả danh sách chuyển lớp đúng ngày.
- **Nhập tệp:** kiểm kỹ với lịch nghỉ. Nhập hồ sơ trẻ, xếp lớp và danh mục mới kiểm có nút.
- **Bản mở bằng tệp (`file://`, `mh-NN/app.js`):** không thuộc phạm vi.
- **Chức năng tài liệu ghi là còn thiếu:** trả nhóm, khóa kỳ chuyên cần, nhắc nợ, chờ đối chiếu sao kê, đính kèm báo nghỉ. Không tính là lỗi mới.

## 7. Điều cần thống nhất trong tài liệu

- Phụ lục A cho Hiệu trưởng, Phó hiệu trưởng duyệt hủy lượt trả, nhận trẻ hộ và điều chỉnh chuyên cần, nhưng Phụ lục B không cho hai vai này mở MH-08, MH-09.
- Các quyết định xếp lớp, đơn nghỉ, dạy thay, miễn giảm, hủy lượt trả cho từ chối mà không cần lý do. Tài liệu chưa bắt buộc nên không tính là lỗi; nên thống nhất với các quyết định khác.

## 8. Ghi nhận, không tính là lỗi

- "Chọn tất cả" với 36 trẻ chỉ chọn 35 và hiện "35/35", không nói còn một trẻ chưa được chọn.
- Danh sách biên lai không hiện số biên lai và số tiền; phải mở chi tiết.
- Lập bảng thu lần hai cho cùng trẻ, cùng kỳ bị chặn đúng, nhưng câu báo chung chung: "Dữ liệu trùng, thiếu tham chiếu hoặc vi phạm ràng buộc nghiệp vụ."
- Đăng xuất từ một màn hình rồi người khác đăng nhập: trang nhớ màn hình cũ, người sau có thể thấy câu "không có quyền mở".
- Trước khi giao diện thật vẽ xong, `mh-NN/index.html` hiện thoáng qua bản mẫu tĩnh (có nút, bảng cũ). Bấm vào lúc đó không có tác dụng.
- `test_everyone_can_open_the_system_at_the_same_time[13]` có thể đỏ khi chạy cùng lúc với `tests_backend/` (đã gặp ở 2 trong 3 lượt chạy đủ gần nhất kiểu này). Đã tái hiện và đo: 13 trang vẽ xong sau 8 đến 16 giây, không tệp nào hỏng, máy chủ xử lý trung vị 4 ms mỗi tệp; phần còn lại là chờ CPU. Khi không có bộ kia, cả 13 trang xong trong khoảng 2 giây và ca này đạt ở mọi lượt. Vì vậy chạy hai bộ lần lượt, giữ nguyên mốc 10 giây.
