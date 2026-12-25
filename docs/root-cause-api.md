# Nguyên nhân gốc của 39 lỗi backend

Ngày làm: 23/12/2026. Tài liệu này đi kèm [báo cáo kiểm thử](test-report-api.md), nơi có bước tái hiện, mong đợi và thực tế của từng lỗi. Ở đây chỉ trả lời: **lỗi nằm ở dòng nào và vì sao**.

Ngày 24/12/2026 đã sửa cả 39 lỗi trong mã nguồn. Cách sửa và bằng chứng nằm ở báo cáo kiểm thử, mục từng lỗi và mục 7. Số dòng trong tài liệu này là của bản trước khi sửa.

## 1. Cách xác định

| Bước | Đã làm | Kết quả |
|---|---|---|
| Tái hiện | Chạy lại 16.432 ca | 188 ca đỏ, lần nào cũng đúng các ca đó |
| Thay đổi gần đây | Chạy cùng bộ test trên bản đã commit `8ed3ff8` | 187 trên 188 ca đã đỏ sẵn. Ca còn lại thuộc L02, chỉ lộ ra khi dữ liệu mẫu có thêm GV04. Các thay đổi chưa commit không gây ra lỗi nào |
| Truy luồng dữ liệu | Đi ngược từ kết quả sai về nơi giá trị sai sinh ra | Cột "Dòng gốc" bên dưới |
| So với đoạn đang đúng | Tìm đoạn tương tự trong cùng dự án | Cột "Đoạn đang đúng" |
| Thử giả thuyết | Mỗi lỗi một bản sao, chỉ sửa đúng chỗ nghi ngờ, chạy các tệp test liên quan | 34 lỗi: 183 ca đỏ chuyển xanh |

Năm lỗi L15, L25, L33, L34, L38 (5 ca) là chức năng chưa có. Không có dòng sai để thử, nên chỉ chứng minh bằng việc không tìm thấy đoạn mã nào làm việc đó.

## 2. Tám nguyên nhân chung

Phần lớn lỗi không đứng riêng lẻ. Sửa theo nhóm sẽ ít sót hơn.

| Nhóm | Nguyên nhân | Lỗi |
|---|---|---|
| A | Tin dữ liệu của phía gọi, hoặc trả ra ngoài thứ chỉ máy chủ được biết | L01, L02, L18 |
| B | Tiền chỉ tính theo khoản gốc, không tính miễn giảm, bù trừ, dư có, số ngày của kỳ | L04, L05, L06, L08, L26 |
| C | Trạng thái làm việc của nhân sự không được hỏi ở nơi cần hỏi | L07, L10, L11, L32 |
| D | "Vắng" chỉ suy ra từ có hay không có báo nghỉ, thiếu bước giáo viên kết luận; nghỉ dài ngày bị coi như rời lớp | L09, L15, L20 |
| E | Điều kiện "đúng ngày hôm nay" đặt nhầm vào bước duyệt | L13 (đang được L02 che) |
| F | Kiểm trên những gì người dùng đã nhập, không kiểm phần còn thiếu | L14, L30 |
| G | So trùng bằng khóa quá hẹp hoặc chưa chuẩn hóa | L12, L22, L24, L27, L28, L36 |
| H | Đã có hàm kiểm đúng nhưng nhánh này không gọi | L03, L29, L31, L35, L39 |

Các lỗi còn lại đứng riêng: L16, L17, L19, L21, L23, L25, L33, L34, L37, L38.

## 3. Lỗi Nghiêm trọng

### L01. OTP nằm trong phản hồi

- **Luồng:** `config/appsettings.json` `demo.show_demo_otp: true` → `src/app.py:63-64` → `AuthService.request_reset`.
- **Dòng gốc:** `src/tv1/services/accounts.py:159-168`. Khi tài khoản khớp và cờ bật, hàm gắn thêm `otp_demo`. Chú thích của chính hàm nói phản hồi giống nhau dù khớp hay không, nhưng trường này phá điều đó.
- **Vì sao:** tính năng cho buổi demo được bật ở cấu hình mặc định.
- **Thử:** đổi cờ thành `false`. 17/17 ca xanh.

### L02. Phía gọi tự đặt ngày giờ

- **Luồng:** `?date=`, `?time=` → `src/presentation/http_server.py:154` đưa cả chuỗi truy vấn vào `context` → `src/app.py:134-135` `context.get("date", business_day)` → `actor.day`, `actor.hour`, `actor.stamp` → mọi quy tắc mốc giờ.
- **Dòng gốc:** `src/app.py:134-135`, thêm `:327-328`. Đồng hồ máy chủ chỉ là giá trị dự phòng.
- **Đoạn đang đúng:** `capture_handover`, `src/app.py:184-190`, lấy ngày giờ từ cấu hình máy chủ.
- **Thử:** bỏ hai tham số ở `http_server.py`. 73/73 ca xanh.

### L03. Giám hộ phụ được nhận trẻ

- **Luồng:** `08/trip` loại `Trả` → `src/tv2/services/handoff.py:142-145` → `ensure_guardian`.
- **Dòng gốc:** `src/tv2/domain/handoff.py:37`. Hàm chỉ hỏi "có phải giám hộ của trẻ này, còn hiệu lực không", không đọc cột `chinh`. Hàm lại dùng chung cho lượt đón và lượt trả, trong khi chỉ lượt trả mới giới hạn người.
- **Thử:** với lượt trả, thêm điều kiện `chinh`. 1/1 ca xanh, không ca nào đỏ thêm.

### L04. Học phí luôn đủ tháng

- **Luồng:** `12/bill` → `src/tv2/services/billing.py:66-70` đếm ngày học của trẻ → `BillPlan.lines(days, …)`.
- **Dòng gốc:** `src/tv2/domain/billing.py:55`, `ChargeLine(TUITION, 1, tuition_price)`. Số lượng ghi cứng là 1. Hàm cũng không nhận số ngày của kỳ nên không thể chia tỷ lệ.
- **Đoạn đang đúng:** khoản tiền ăn trên cùng dòng đó, dùng `len(school_days)`.
- **Thử:** truyền số ngày của kỳ và tính tỷ lệ. 15/15 ca xanh.
- **Phụ thuộc:** nếu chỉ sửa L04, học phí trẻ nghỉ dài ngày tụt từ 3.700.000 xuống 2.018.000, vì L09 làm mất ngày thuộc diện. Sửa cả hai thì đúng. **Phải sửa L09 trước hoặc cùng lúc.**

### L05. Đối soát bỏ qua miễn giảm

- **Luồng:** `12/reconcile` → `meal_estimate` → lấy tiền thực ăn trừ tiền tạm tính → dòng quyết toán.
- **Dòng gốc:** `src/tv2/data/billing.py:53-57`. Câu truy vấn chỉ cộng `loai='Tạm thu tiền ăn'`. Dòng `Miễn giảm` nằm riêng, nối bằng `khoanApDung`, nên bị bỏ.
- **Đoạn đang đúng:** view `KHOAN_HIEU_LUC.phai_thu` cộng khoản gốc với các dòng miễn giảm.
- **Thử:** cộng dòng miễn giảm vào. 1/1 ca xanh.
- **Lưu ý khi sửa:** tiền thực ăn cũng phải áp cùng mức giảm. Test hiện chỉ có ca miễn 100%, chưa phân biệt được hai cách tính khi miễn một phần.

### L06. Khoản bù trừ âm không được trừ khi thu

- **Luồng:** `13/receipt` → `open_charges` → phân bổ tiền.
- **Dòng gốc:** `src/tv2/data/payments.py:12-19`, điều kiện `h.con_no>0`. Dòng quyết toán âm có `con_no<0` nên bị lọc ra, và không nơi nào trừ nó vào khoản khác.
- **Đoạn đang đúng:** dòng miễn giảm cũng âm nhưng được view trừ vào khoản gốc qua `khoanApDung`.
- **Thử:** cho view trừ dòng quyết toán âm vào khoản tiền ăn cùng bảng. 1/1 ca xanh.

## 4. Lỗi Cao

### L07. Người đã nghỉ vẫn đăng nhập

- **Dòng gốc:** `src/tv1/services/accounts.py:132-138` (`login`) và `src/shared/security.py:146-154` (`session_roles`). Cả hai chỉ đọc `TAI_KHOAN.trang_thai`. Biến động nhân sự nằm ở `BIEN_DONG_NHAN_SU` và không nơi nào nối hai bảng, trừ một danh sách nhắc.
- **Thử:** hỏi thêm biến động đang hiệu lực ở cả hai nơi. 6/6 ca xanh.

### L08. Không đối soát lần hai được

- **Dòng gốc:** `src/tv2/domain/billing.py:88`, `rule(not already_settled, …)`.
- **Vì sao:** thiết kế có hỗ trợ nhiều lần (`next_reconciliation_round`, cột `lan_tinh`) nhưng dòng này chặn từ lần hai. Phần tính chênh lệch cũng chỉ so với tiền tạm tính, chưa trừ số đã quyết toán.
- **Thử:** bỏ chặn và trừ số đã quyết toán. 1/1 ca xanh. Chỉ bỏ chặn là chưa đủ, vì sẽ giảm trừ hai lần.

### L09. Nghỉ dài ngày bị coi như rời lớp

Có hai chỗ, phải sửa cả hai.

- **Dòng gốc 1:** `src/tv1/services/placement.py:78`. Khi duyệt, `close_previous` đóng khoảng xếp lớp cũ của trẻ với mọi loại biến động. Mọi truy vấn sĩ số, danh sách lớp, ngày học đều dựa vào khoảng này, nên trẻ biến mất khỏi lớp và không trở lại.
- **Dòng gốc 2:** `src/tv1/services/attendance.py:30-34` không hỏi trẻ có đang nghỉ dài ngày không, và `src/tv1/domain/attendance.py:84-87` (`initial`) ép `Chờ xác minh` khi dòng được tạo từ mốc khóa.
- **Thử:** chỉ sửa chỗ 1 thì 5/6 ca xanh. Sửa cả hai thì 6/6.

### L10. Phân công người không đủ điều kiện

- **Dòng gốc:** `src/tv2/services/scheduling.py:137-150` (`add_line`) và `:36` (`before_approve`). Cả hai chỉ kiểm trùng ca. Không nơi nào đọc văn bằng, biến động nhân sự hay hiệu lực lớp.
- **Thử:** thêm kiểm ba điều kiện khi thêm dòng. 6/6 ca xanh.

### L11. Mở tài khoản cho người đã nghỉ

- **Dòng gốc:** `src/tv1/services/accounts.py:15-20` (`create`) và `:27-34` (`change_status`). Không đọc trạng thái làm việc. Cùng nguyên nhân với L07.
- **Thử:** thêm kiểm ở hai hàm. 3/3 ca xanh.

### L12. Chốt hai lần một bữa

- **Dòng gốc:** `src/tv1/services/meals.py:119` gọi `batch_of(meal["id"], day["id"])` (`src/tv1/data/meals.py:22`). Khóa so trùng là ID của bữa trong một thực đơn. Thực đơn thứ hai của tuần sinh ID mới, nên không còn trùng.
- **Thử:** so theo tên bữa và ngày lớp. 1/1 ca xanh.

### L13. Đề nghị chỉ duyệt được trong ngày

- **Dòng gốc:** `src/tv1/services/attendance.py:198`, `rule(actor.day == record["ngay_hoc"], …)`. `check_scope` chạy trước cả duyệt và từ chối, nên cả hai đều kẹt.
- **Vì sao chưa ai thấy:** người dùng gửi `?date=` là qua được, tức L02 đang che lỗi này.
- **Thử:** bỏ điều kiện ở `:198`. 7/7 ca xanh. Bản sửa thật cần thay bằng kiểm tra kỳ còn mở. Dòng `:157` có điều kiện giống vậy khi lập đề nghị, cần xem lại.

### L14. Trình hồ sơ thiếu giấy bắt buộc

- **Dòng gốc:** `src/tv1/domain/children.py:57-70` (`IntakeChecklist`). Hàm chỉ duyệt những giấy đã nhập và hỏi từng tờ đã đủ chưa. Trong mã không có danh sách giấy bắt buộc, nên giấy không khai thì không bị hỏi.
- **Thử:** so với ba loại giấy của mốc duyệt. 3/3 ca xanh.

### L15. Không có `Vắng không phép`

- **Dòng gốc:** `src/tv1/domain/attendance.py:10` và `:64`. Mã chỉ biết ba kết quả. Schema cho phép giá trị thứ tư nhưng không dòng nào trong `src/` ghi nó.
- **Vì sao:** thiếu hẳn bước giáo viên kết luận. L20 cũng do đó.

## 5. Lỗi Trung bình và Thấp

| Lỗi | Dòng gốc | Vì sao sai | Đoạn đang đúng hoặc bằng chứng | Thử |
|---|---|---|---|---|
| L16 | `src/tv2/domain/payments.py:178` | `CreditRefund.needs_withdrawal = True` đòi thôi học cho mọi lần hoàn dư | Lớp cha để `False` ở `:109` | 1/1 xanh |
| L17 | `src/shared/dates.py:26-34` | `time.fromisoformat` nhận cả `07:30+07:00`, `isoformat` trả lại y nguyên nên phép so `result != value` luôn qua | `parse_month` dùng biểu thức khuôn dạng | 18/18 xanh |
| L18 | `src/presentation/http_server.py`, `serve_static` | Thư mục tĩnh `prototype/` chứa cả `server.py`, và mọi tệp trong đó đều được phục vụ | – | 1/1 xanh |
| L19 | `src/infrastructure/exporters.py:66` | Danh sách ký tự đầu chỉ có `= + - @`, thiếu tab và xuống dòng | – | 2/2 xanh |
| L20 | `src/tv1/domain/attendance.py:64` | Có báo nghỉ là ghi ngay `Vắng có phép`, trong khi báo nghỉ chỉ là căn cứ | Nhánh `initial` sau mốc khóa đã ghi `Chờ xác minh` | 1/1 xanh |
| L21 | `src/tv1/domain/attendance.py:67` | So `>` với mốc `don_den`, tài liệu là từ mốc `ban_giao` trở đi (`>=`) | – | 1/1 xanh |
| L22 | `src/tv2/services/reports.py:79-107` | Tìm lớp không phân biệt hoa thường nhưng lưu và so trùng bằng chữ người dùng gõ | – | 1/1 xanh |
| L23 | `src/tv1/services/catalog.py:125` | Cột `quyet_dinh` vừa là trạng thái `Chưa duyệt`, vừa là số quyết định gõ tự do | – | 1/1 xanh |
| L24 | `src/tv2/services/scheduling.py:185` | Giới hạn 5 ngày tính trên từng đơn; `leave_overlap` chỉ bắt đơn chồng nhau, không bắt đơn nối tiếp | – | 1/1 xanh |
| L25 | Không có mã | Không màn hình nào của kế toán đọc bảng `GIAM_HO` | – | Chưa có chức năng |
| L26 | `src/tv2/services/billing.py:119-123` | Phát hành bảng không gọi `use_credit`; chỉ có nút cấn trừ tay `13/credit` | `services/payments.py:65-67` | 1/1 xanh |
| L27 | `src/tv1/data/children.py:21-23` | So tên chỉ bằng `casefold`, không chuẩn hóa Unicode | `same_name` ở `domain/children.py:8` có chuẩn hóa NFC | 1/1 xanh |
| L28 | `src/tv1/services/children.py:237-241` | Trùng tên và ngày sinh là chặn, không xét hai số định danh khác nhau | – | 1/1 xanh |
| L29 | `src/tv1/services/children.py:385` | `BirthdateChange` chỉ hỏi "khác ngày cũ", không hỏi "có ở tương lai" | `_check_new_child` ở `:233` có kiểm | 2/2 xanh |
| L30 | `src/tv1/data/children.py:192` | Cột `con_thieu` chỉ tính cho hồ sơ `Nháp` và `Chờ duyệt`, bỏ qua hồ sơ đã duyệt | – | 1/1 xanh |
| L31 | `src/tv1/services/placement.py:60-68` | Chỉ `Xếp mới` và `Tái nhập` có điều kiện riêng; `Chuyển lớp` không kiểm lớp nguồn | Nhánh `Xếp mới` ngay bên trên | 2/2 xanh |
| L32 | `src/tv2/data/staff.py:34-38`, `:50-52`; `src/tv1/data/accounts.py:88` | Duyệt tạm nghỉ thì đóng dòng `Đang làm`, hết tạm nghỉ không còn dòng nào hiệu lực. Danh sách nhắc lại tìm trạng thái `Hết tạm nghỉ`, giá trị không nơi nào ghi | – | 2/2 xanh |
| L33 | `database/schema_sqlite.sql:34-42` | `TAI_KHOAN.nhanSu` là `UNIQUE` và chỉ có một cột `vai_tro_co_ban` | Quyền cấp thêm (`CAP_QUYEN`) cho phép nhiều dòng | Cần đổi schema |
| L34 | Không có mã | Báo cáo chỉ có một ô `ghi_chu` | – | Chưa có chức năng |
| L35 | `src/tv2/services/scheduling.py:137-150` | `has_conflict` chỉ được gọi lúc duyệt, không gọi khi lưu dòng | `before_approve` ở `:36` | 1/1 xanh |
| L36 | `src/tv2/services/staff.py:11-13` | Thêm nhân sự không tìm người trùng | `find_duplicate` của hồ sơ trẻ | 1/1 xanh |
| L37 | `src/tv2/data/reports.py:173-179` | Chỉ đếm báo cáo `Đã duyệt`; `Cần cập nhật` đã biết ở bước trước nhưng không đưa vào dòng kỳ | – | 1/1 xanh |
| L38 | Thao tác `02/catalog` | Không khai báo trường hạn gửi, dù bảng `DANH_MUC` có cột `han_gui` | Nhập bằng tệp có trường này | Chưa có chức năng |
| L39 | `src/tv1/services/meals.py:61` | `submit` hỏi "có bữa chưa" trước khi hỏi "có thực đơn này không" | Các thao tác khác đọc bản ghi trước | 2/2 xanh |

## 6. Thứ tự sửa theo phụ thuộc

Cả sáu mục đã làm xong ngày 24/12/2026.

1. **L13 trước hoặc cùng L02.** Sửa L02 trước thì không còn cách nào duyệt đề nghị của ngày hôm trước.
2. **Giao diện cùng L02.** Màn hình đang gửi hai tham số này.
3. **L09 trước hoặc cùng L04.** Lý do ở mục L04.
4. **L15 cùng L20.** Khi báo nghỉ không còn tự thành `Vắng có phép`, giáo viên phải có thao tác kết luận.
5. **L07, L10, L11, L32** dùng chung một hàm "trạng thái làm việc tại ngày".
6. **L08, L26** sửa trên nền L05, L06 đã sửa, chạy lại `test_20` và `test_21`.

## 7. Chỉnh lại so với báo cáo kiểm thử

- **L30:** nguyên nhân đầu tiên là bộ lọc trạng thái ở `:192`, không phải cách tính giấy chưa đến hạn.
- **L09:** thêm chỗ thứ hai trong phần chuyên cần.
- **L32:** thêm nhánh `Hết tạm nghỉ` không bao giờ chạy.
- **Bốn test được sửa phần dựng dữ liệu, một test sửa cách đọc kết quả.** Nếu để nguyên, chúng vẫn đỏ hoặc thành đỏ sau khi mã đã sửa đúng:
  - `test_co_tre_han_bao_cao_theo_may_chu`: thiếu kế hoạch có hạn gửi.
  - `test_pho_hieu_truong_co_bang_duoc_day_thay`: phó hiệu trưởng chưa được xác nhận `Đang làm`.
  - `decide_line` trong `test_25_staff.py`: giả định dòng trùng ca luôn lưu được.
  - `credited` và `test_can_tru_khong_vuot_no_cua_khoan`: giả định số dư không tự cấn trừ khi phát hành.
  - `test_ky_co_bao_cao_can_cap_nhat_duoc_danh_dau`: bắt buộc dấu nằm ở đúng một cột, trong khi kỳ có thể vừa thiếu báo cáo vừa đang cập nhật.
- Sau khi sửa test, chạy lại toàn bộ: 16.244 đạt, 188 đỏ, không ca nào đổi trạng thái.

## 8. Giới hạn

- Mỗi giả thuyết được thử riêng và chỉ chạy các tệp test liên quan, chưa chạy cả bộ. Chưa thử gộp tất cả các sửa đổi, trừ cặp L04 và L09.
- Đoạn sửa dùng để thử là bản tối thiểu để xác nhận nguyên nhân, không phải bản sửa hoàn chỉnh. Ví dụ L24 mới nối đơn qua cuối tuần, chưa qua ngày lễ.
- Năm chức năng chưa có (L15, L25, L33, L34, L38) không thử giả thuyết được. Chúng đã được xây và kiểm khi sửa.
