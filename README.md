# Kindergarten-Management-System

Hệ thống thông tin quản lý trường mầm non: hồ sơ trẻ, xếp lớp, điểm danh, đón trả trẻ, nhân sự, phân công giáo viên, học phí, suất ăn và báo cáo. Đề tài bài tập lớn HTTTQL, nhóm 02 người.

## Thành viên và phạm vi

| Thành viên | Nhánh | Nghiệp vụ phụ trách | Màn hình |
| --- | --- | --- | --- |
| TV1: *(202418896 – Mai Đức Hiếu)* | `survey/member-1`, `docs/analysis/member-1` | F1.0 tài khoản, danh mục, cấu hình; 01 Hồ sơ trẻ, 02 Xếp lớp, 03 Điểm danh, 07 Suất ăn | MH-01, 02, 03, 04, 05, 09, 10, 11 |
| TV2: *(202418960 – Phạm Anh Phú)* | `survey/member-2`, `docs/analysis/member-2`, `code/member-2` | 04 Nhân sự, 05 Phân công giáo viên, 06 Học phí, 08 Đón trả trẻ, 09 Báo cáo | MH-06, 07, 08, 12, 13, 14 |

## Tài liệu

| Tài liệu | Vị trí |
| --- | --- |
| Tổng quan khảo sát, phân chia hệ thống con, BFD và ma trận phân quyền | [docs/survey/README.md](docs/survey/README.md) |
| Khảo sát nghiệp vụ 01 đến 09 | [docs/survey/](docs/survey/) |
| Phân tích: use case, BFD, DFD, ERD, truy vết | [docs/analysis/README.md](docs/analysis/README.md) |
| Thiết kế màn hình | [docs/design/screen-map.md](docs/design/screen-map.md) |
| Thiết kế lớp, sơ đồ tuần tự, trạng thái và gói | [UML lớp](docs/design/uml-lop-he-thong.md), [sơ đồ hành vi](docs/design/so-do-hanh-vi.md), [sơ đồ gói](docs/design/so-do-goi.md) |
| Kiểm thử: ma trận ca, kịch bản nghiệm thu, bảng tính tay | [docs/testing/](docs/testing/), [tests/README.md](tests/README.md) |
| Video demo 4 phút 30 giây, có phụ đề | [docs/video/video-demo.mp4](docs/video/video-demo.mp4) |
| Hướng dẫn xây dựng HTTTQL và checklist chấm bài | `HuongdanXDHTTTQLv1_1 (1).pdf`, `Checklist_BTL_HTTTQL_v2026 (1).xlsx` |

## Cài đặt và chạy

Cần Python 3.10 trở lên (đã chạy trên 3.11). Hệ thống chỉ dùng thư viện chuẩn, không cần `pip install`.

```powershell
python prototype/server.py
```

Mở `http://127.0.0.1:8000/`: trang gốc là form đăng nhập. Lần chạy đầu tự dựng `database/kindergarten_demo.db` từ `schema_sqlite.sql`, `seed_demo.sql`, `seed_demo_rosters.sql` và `seed_demo_history.sql` (trọn tháng 9/2026 của lớp C, [bảng đối chứng](docs/testing/doi-chung-bao-cao.md)). Mỗi lần chạy, máy chủ bổ sung Email/SĐT giả và mật khẩu ban đầu cho tài khoản còn thiếu (không tạo trùng, không đặt lại mật khẩu đã đổi), sinh tệp đăng nhập cục bộ `database/demo-logins.local.md` (nằm trong `.gitignore`), rồi ghi bù bản bàn giao sáng nếu đã qua mốc. Đổi cổng bằng `--port 8080`, dùng cấu hình khác bằng `--config đường_dẫn.json`. Đổi ngày giờ nghiệp vụ bằng `--day 2026-10-14 --time 08:30` rồi mở lại máy chủ; màn hình chỉ hiển thị ngày giờ này và máy chủ bỏ qua `?date=`, `?time=` trên địa chỉ.

Lệnh sau **xóa và dựng lại CSDL demo mặc định**. Chỉ dùng để làm mới dữ liệu mẫu sau khi sao lưu. Để giữ dữ liệu hiện có, xem phần chuyển đổi bên dưới.

```powershell
python -I database/build_demo_db.py
```

## Cấu hình

Mọi giá trị thay đổi được nằm trong một tệp duy nhất [config/appsettings.json](config/appsettings.json): đường dẫn CSDL, cổng, chu kỳ kiểm tra mốc bàn giao, ngày giờ nghiệp vụ của máy chủ, mật khẩu demo ban đầu, đường dẫn tệp đăng nhập cục bộ, bật/tắt ghi mã OTP ra cửa sổ máy chủ, độ dài mật khẩu tối thiểu, hạn OTP (5 phút), số lần thử OTP (5), số chữ số OTP (6), trần sĩ số lớp (35), giới hạn nghỉ ngắn (5 ngày làm việc), số trẻ tối đa khi đón theo nhóm (35), độ dài văn bản tối đa. Biến môi trường `KMS_CONFIG` trỏ sang tệp cấu hình khác.

## Vai trò và đăng nhập

Sidebar dùng 7 nhóm BFD và một mục cho mỗi màn hình MH-01–MH-14. Nhóm rỗng sau khi lọc quyền theo vai trò được ẩn. Khi mở HTML trực tiếp, tham số `scenario=1` bật công cụ minh họa lịch mẫu của MH-06 và biến động báo cáo mẫu của MH-14.

Sau đăng nhập, **Việc hôm nay** tổng hợp công việc và lối tắt theo vai trò. Liên kết trực tiếp vẫn mở đúng màn hình nếu được cấp quyền. Dùng **Ctrl+K** để tìm nhanh chức năng, tên trẻ hoặc thông tin người giám hộ trong phạm vi được xem. **Gần đây** lưu tham chiếu trong phiên của thẻ trình duyệt. Lời nhắc được kiểm tra lại mỗi phút khi mở trang, theo ngày giờ của hệ thống.

| Vai trò demo | Tài khoản | Màn hình nghiệp vụ | Ghi chú |
| --- | --- | --- | --- |
| Hiệu trưởng (`bgh`), Phó hiệu trưởng (`deputy`) | 2 `bgh.lan`, 8 `bgh.huong` | Hàng đợi duyệt | Duyệt, cấu hình, tổng hợp toàn trường |
| Văn phòng (`vp`) | 7 `vp.ngoc` | MH-04 | Hồ sơ trẻ, xếp lớp, mở lớp năm học, nhân sự, phân công |
| Giáo viên An, Hà, Mai (`gv`, `gv2`, `gv3`) | 1 `gv.an`, 3 `gv.ha`, 4 `gv.mai` | MH-08 | Chỉ thấy lớp và ca được phân công |
| Kế toán (`kt`), Bếp (`bep`) | 5 `kt.minh`, 6 `bep.thu` | MH-13, MH-11 | Học phí; thực đơn và suất ăn |
| Vai trò theo lần cấp quyền (`truc`, `nh`, `hy`, `cc`, `td`) | 4, 7, 7, 3, 8 | Theo vai cơ bản | Chỉ dùng được khi quyền còn hiệu lực |

Mọi tài khoản demo dùng chung một mật khẩu ban đầu (`demo.initial_password`); CSDL chỉ lưu chuỗi băm scrypt có muối. Email/SĐT giả của từng tài khoản và mật khẩu đang dùng (ban đầu hay đã đổi) ở tệp cục bộ `database/demo-logins.local.md`. Ma trận chức năng theo vai: [docs/design/ma-tran-chuc-nang.md](docs/design/ma-tran-chuc-nang.md).

- **Đăng nhập:** trang gốc `POST /api/login` (`ten_dang_nhap`, `mat_khau`), mã phiên gửi trong header `X-Session-Token`. Link trực tiếp khi chưa đăng nhập quay về form kèm đích, đăng nhập xong được đưa lại đích nếu vai được mở màn hình đó.
- **Đổi mật khẩu:** nút trên thanh đầu trang, `POST /api/password` (`mat_khau_hien_tai`, `mat_khau_moi`), đóng các phiên cũ và trả mã phiên mới. Hiệu trưởng vẫn đặt lại mật khẩu ở MH-01.
- **Quên mật khẩu:** `POST /api/password/forgot` (`dinh_danh` là Email hoặc SĐT) sinh OTP giả lập lưu tạm trong máy chủ; phản hồi và giao diện không chứa mã. Cấu hình demo ghi mã ra cửa sổ đang chạy máy chủ, không gửi SMTP/SMS. `POST /api/password/reset` (`dinh_danh`, `otp`, `mat_khau_moi`): mã dùng một lần, hết hạn theo cấu hình, sai quá số lần thử thì phải xin mã mới, xin mã mới làm mã cũ hết hiệu lực.
- **Việc chờ duyệt:** `GET /api/inbox` gom các hàng đợi duyệt của MH-01–MH-14 theo đúng phạm vi vai đang dùng.

Máy chủ cục bộ mặc định yêu cầu đăng nhập bằng tài khoản và mật khẩu. Dữ liệu trong `database/seed_demo_rosters.sql` được áp dụng khi máy chủ khởi động, kể cả với CSDL demo đã có. `database/seed_demo_history.sql` chỉ nạp một lần khi dựng CSDL mới. Trong năm học 2026–2027, An phụ trách lớp A, Hà phụ trách lớp B và Mai phụ trách lớp C. Ca chủ nhiệm là 07:00–17:30. Ngày 16/10/2026 vẫn hiển thị Hà nghỉ phép theo đơn đã duyệt.

## Kiến trúc

Xem hình tại [sơ đồ gói](docs/design/so-do-goi.md) và [UML lớp](docs/design/uml-lop-he-thong.md).

```text
src/
  shared/          Lõi dùng chung: ngoại lệ, ngày giờ, cấu hình, RBAC, hợp đồng TV1-TV2, Command, Template Method, Observer
  infrastructure/  SQLite (giao dịch, câu lệnh có tham số), dựng CSDL, xuất Excel/CSV
  tv1/             domain/ (quy tắc thuần) -> data/ (SQL) <- services/ (nghiệp vụ, lệnh màn hình)
  tv2/             domain/ -> data/ <- services/
  presentation/    Máy chủ HTTP, mô hình đọc màn hình
  app.py           Gốc ghép nối: nơi duy nhất biết lớp cụ thể của cả TV1 và TV2
prototype/         Giao diện HTML/JS (MH-01 đến MH-14) gọi API JSON
database/          Lược đồ, dữ liệu mẫu, công cụ dựng và sao lưu CSDL
config/            Cấu hình demo và cấu hình vận hành
tests/             unit/, integration/, ui/, api/, e2e/
docs/              survey/, analysis/, design/, testing/, slides/
```

- TV1 và TV2 không import lẫn nhau. Hai bên chỉ gặp nhau qua lớp trừu tượng trong `src/shared/contracts.py` và sự kiện trong `src/shared/events.py`; lớp cụ thể được tiêm qua hàm khởi tạo tại `src/app.py`.
- Không phân hệ nào viết tên bảng nội bộ của phân hệ kia trong câu SQL. Kiểm tra nghiệp vụ gọi hợp đồng, câu dựng màn hình đọc view `XEM_...` do bên sở hữu công bố ([sơ đồ gói, mục 3.2](docs/design/so-do-goi.md)).
- `domain/` và `services/` không có SQL. `tests/test_architecture.py` đọc import và nội dung tệp để kiểm tra các quy tắc này.
- Mỗi yêu cầu ghi chạy trong một giao dịch `BEGIN IMMEDIATE`; lỗi ở bất kỳ bước nào (kể cả ở phân hệ kia) hoàn tác toàn bộ.

| Hợp đồng | Bên cài | Bên dùng |
| --- | --- | --- |
| `AccountDirectory`, `GrantQuery`, `CatalogQuery` | TV1 (F1.0) | Actor (RBAC), NV06, NV09 |
| `EnrollmentQuery`, `CustodyQuery` | TV1 (NV02, NV01) | NV06, NV08, NV09 |
| `AttendanceRecorder`, `AttendanceQuery` | TV1 (NV03) | NV08 báo lượt đón và hủy báo nghỉ, NV06 đối soát tiền ăn |
| `TeachingScope`, `TripQuery` | TV2 (NV05, NV08) | Phạm vi giáo viên, chuyên cần, chốt suất, bản bàn giao sáng (dữ liệu có tại mốc) |
| `StaffDirectory` | TV2 (NV04) | Đăng nhập, tài khoản, danh sách đủ điều kiện đứng lớp |
| `FeeUsageQuery` | TV2 (NV06) | F1.0 không sửa biểu phí và lịch nghỉ đã dùng lập phải thu |
| `HomeroomQuery`, `HomeroomPlanner` | TV2 (NV05) | NV02 mở lớp năm học: GVCN hiện tại, trình phương án GVCN lớp mới |
| `ClassOpeningRecorder` | TV1 (NV02) | NV05 báo phương án GVCN đã duyệt để lớp mới vào vận hành |
| `ReportMetric` | TV2 định nghĩa; TV1 cài SS, CC, SUAT; TV2 cài THU, CONGNO | NV09 |

## Mẫu thiết kế

| Mẫu | Nhóm | Ở đâu | Ghi chú |
| --- | --- | --- | --- |
| Command | Hành vi | `src/shared/commands.py`, `ACTIONS` của mỗi dịch vụ | Mỗi thao tác màn hình là một đối tượng lệnh |
| Template Method | Hành vi | `src/shared/approval.py` | 16 lớp duyệt của TV1 và TV2 dùng chung một thứ tự kiểm tra |
| Observer | Hành vi | `src/shared/events.py`, `ReportFreshness` | Cầu nối: TV1 phát `SourceDataChanged`, báo cáo TV2 tự đánh dấu "Cần cập nhật" |
| Strategy | Hành vi | `ReportMetric`, `TableExporter` | Cầu nối: chỉ tiêu của TV1 chạy trong dịch vụ báo cáo của TV2 |
| Factory | Khởi tạo | `VoucherFactory`, `ExporterFactory` | Thêm loại chứng từ, định dạng xuất chỉ cần thêm lớp con |
| Adapter | Cấu trúc | `EnrollmentDirectory` | Gom kho xếp lớp và lịch nghỉ thành `EnrollmentQuery` |

## Quy tắc nghiệp vụ trong mã

| Quy tắc | Lớp | Phân hệ |
| --- | --- | --- |
| QT-XL-01 trần sĩ số lớp | `ClassTerm`, `ClassCapacity` | TV1 |
| QT-HS-05 ủy quyền "Đến hết ngày" lưu +1 ngày | `StandingAuthorization` | TV1 |
| QT-DD-05 sửa trực tiếp trước 09:00, sau đó qua đề nghị | `DailyAttendance`, `AdjustmentApproval` | TV1 |
| QT-SA-01 suất ăn theo chuyên cần tại mốc chốt | `MealCount` | TV1 |
| Bản bàn giao sáng theo mốc, tạo bù khi máy chủ mở lại | `HandoverSnapshot` | TV1 |
| Mở lớp năm học: hai quyết định liên kết, GVCN theo khóa | `ClassOpening`, `OpeningApproval`, `AssignmentLine.carries_over` | Liên phân hệ |
| Đổi GVCN dài hạn có lý do, người bàn giao | `HomeroomChange` | TV2 |
| OTP giả lập: hạn, số lần thử, dùng một lần | `OneTimeCode`, `OneTimeCodes` | TV1 |
| QT-NS-03 / QT-PC-06 tạm nghỉ > 5 ngày làm việc, nghỉ ngắn ≤ 5 ngày | `StaffChange`, `LeaveRequest` | TV2 |
| QT-HP-03 miễn giảm không làm phải thu âm | `WaiverCalculator` | TV2 |
| QT-HP-04 biên lai không sửa, điều chỉnh qua chứng từ | `AdjustmentVoucher` và 4 lớp con | TV2 |
| QT-BC-04, QT-BC-05 ảnh chụp nguồn, tổng hợp từ phiên đã duyệt | `SnapshotDiff`, `ReportFreshness` | TV2 |
| QT-DT-01 lượt đón là nguồn duy nhất của "Có mặt" | `HandoffService` -> `AttendanceRecorder` | Liên phân hệ |
| QT-HP-05, QT-DD-07 đối soát tiền ăn từ chuyên cần đã khóa | `BillingService` -> `AttendanceQuery` | Liên phân hệ |

## Kiểm thử

```powershell
python -I database/test_constraints.py
python -m unittest discover -s tests -t .
node tests/ui/sidebar.test.js
node tests/ui/business-clock.test.js
```

| Nhóm | TV1 | TV2 | Nội dung |
| --- | --- | --- | --- |
| Unit test (AAA, mock hợp đồng phân hệ kia) | 61 | 76 | Giá trị dưới, tại và trên biên; mock chéo `TripQuery`, `CatalogQuery`, `EnrollmentQuery`, `AttendanceRecorder`, `Ledger`; Email/SĐT, OTP, mốc bàn giao, dòng mở lớp, GVCN theo khóa |
| Lõi dùng chung | 28 | | Lệnh, ngày giờ, sự kiện, RBAC, Enum trạng thái khớp ràng buộc CSDL, lớp miền không sửa được sau khi tạo |
| Test tích hợp trên CSDL demo | 60 | 32 | RBAC đối chiếu ma trận chức năng (mọi cặp thao tác × vai không được phép), đăng nhập, đổi và quên mật khẩu, mở lớp năm học, bàn giao sáng tạo bù, nhắc chốt, rollback tiêm lỗi xuyên phân hệ, báo cáo khớp số tính tay, xuất Excel, HTTP biên |
| Tích hợp chung và liên phân hệ | 34 | | Luồng hồi quy, hợp đồng đọc giữa hai phân hệ, số câu SQL không tăng theo số trẻ, gộp và nâng cấp CSDL, đăng nhập bắt buộc |
| Kiến trúc và ma trận ca | 12 | | Không import chéo, không SQL ngoài tầng data, không đọc bảng nội bộ của phân hệ kia, [ma trận ca kiểm thử](docs/testing/ma-tran-kiem-thu.md) khớp test đang có |

Tổng 303 test Python và 10 test JavaScript. Hai bộ lớn chạy riêng: `tests/api/` (18.302 ca qua HTTP) và `tests/e2e/` (1.141 ca trên Chrome). Cách chạy từng bộ ghi trong [tests/README.md](tests/README.md). Đặt `EDGE_PATH` nếu Edge nằm ngoài thư mục cài đặt mặc định. Khi máy chỉ có phần của một thành viên, test tích hợp được bỏ qua kèm lý do.

Mỗi thành viên làm trên nhánh riêng và gộp vào `main` qua pull request do thành viên còn lại xem xét. Quy ước mã gồm `QT-<nghiệp vụ>-<số>` cho quy tắc, `YC-<nghiệp vụ>-<số>` cho yêu cầu và `F1.x.y` cho xử lý chi tiết theo khảo sát.


## Sao lưu và thử phục hồi

Chạy từ thư mục gốc. Công cụ dùng SQLite Backup API, tạo tệp mới và kiểm tra toàn vẹn cùng khóa ngoại. Thay đường dẫn nguồn nếu cấu hình dùng CSDL khác. Đặt bản sao trong thư mục riêng có giới hạn truy cập, bên ngoài thư mục phục vụ web. Tệp có chứa dữ liệu cá nhân và chưa được mã hóa.

```powershell
python -I database/copy_verified.py database/kindergarten_demo.db database/backup-01.db
python -I database/copy_verified.py database/backup-01.db database/restored-01.db
```

Lệnh thứ hai tạo bản phục hồi độc lập. Công cụ từ chối ghi đè. Để thử bản phục hồi, dừng máy chủ và dùng một bản cấu hình riêng trỏ `database.path` tới tệp vừa phục hồi. Khởi động với `python prototype/server.py --config <đường-dẫn-cấu-hình>`, kiểm tra hồ sơ, công nợ và báo cáo trước khi quyết định chuyển sang bản phục hồi. Giữ lại CSDL gốc.

## Kiểm tra tự động

Workflow `.github/workflows/check.yml` chạy kiểm tra ràng buộc SQLite, unittest và các test Node/Edge trên Windows khi push hoặc mở pull request. Test trình duyệt dùng CSDL tạm. Các tình huống kiểm tra gồm xác nhận đón nhóm, lỗi tải lại sau khi ghi, chuyển kỳ thu, xem trước phân bổ, cảnh báo đóng form và tìm kiếm theo định dạng tiếng Việt.

## Chuyển CSDL demo sang phiên bản 2

CSDL mới chạy lược đồ nền và bước gộp D1, D7, D8, D10. Tổng số bảng vật lý sau gộp là 60. Năm view tương thích giữ các tên cũ. Bộ kiểm tra ràng buộc độc lập dùng lược đồ nền 65 bảng. Bộ unittest kiểm tra cả chuyển đổi, rollback, sao lưu và ghi nghiệp vụ trên lược đồ mới.

Với CSDL đã tồn tại, dừng máy chủ để tránh phát sinh giao dịch giữa lúc sao chép và chuyển cấu hình. Từ thư mục gốc, chạy:

```powershell
python -I -X utf8 database/copy_verified.py database/kindergarten_demo.db database/demo-v2.db --merge
```

Lệnh giữ nguyên tệp nguồn và từ chối ghi đè. Chỉ khi kiểm tra thành công mới đổi `database.path` trong cấu hình demo sang `database/demo-v2.db`. Kiểm tra quyền, dư có theo phiếu, số giao nhận suất, các phiên báo cáo và lịch sử duyệt. Nếu cần quay lại trước khi phát sinh giao dịch mới, dừng máy chủ và trỏ cấu hình về tệp cũ. Sau khi đã ghi giao dịch mới, sao lưu và đối soát phần phát sinh trước khi quay lại.

## Vận hành trên máy nội bộ

[Cấu hình vận hành](config/production.json) dùng tệp riêng `database/kindergarten.db`, giờ Việt Nam UTC+7, phiên đăng nhập 30 phút và mật khẩu tối thiểu 12 ký tự. Chế độ này không nạp seed, không cấp vai qua header khi thiếu phiên, không tạo tệp mật khẩu và không phát OTP thử nghiệm. Khi quên mật khẩu, liên hệ Hiệu trưởng để đặt lại qua MH-01.

1. Dùng thư mục chỉ người vận hành có quyền đọc và ghi. Chạy lệnh khởi tạo một lần trong terminal tương tác. Nhập hồ sơ Hiệu trưởng, hồ sơ nhân viên Văn phòng và mật khẩu riêng của Hiệu trưởng. Công cụ từ chối tệp đích đã tồn tại.

```powershell
python -I -X utf8 database/init_live.py --config config/production.json
python -X utf8 prototype/server.py --config config/production.json
```

2. Đăng nhập tại [máy cục bộ](http://127.0.0.1:8000/). Tại MH-01 cấp tài khoản cho hồ sơ Văn phòng vừa tạo và chọn vai trò Văn phòng. Nhân viên đó quản lý các hồ sơ tiếp theo tại MH-06. Kiểm tra cấu hình ban đầu ở MH-03, gồm giờ chốt sáng 07:30 và các mốc giao nhận. Thiết lập danh mục thực tế trước khi tiếp nhận trẻ.
3. Đối chiếu [tình trạng kết nối](http://127.0.0.1:8000/api/health) và [số liệu API](http://127.0.0.1:8000/api/metrics). Các bộ đếm tính từ khi khởi động tiến trình, gồm tổng yêu cầu, lỗi 4xx, lỗi 5xx, số yêu cầu từ 1 giây và độ trễ lớn nhất theo ms. Lỗi máy chủ và phản hồi chậm ghi cảnh báo vào stderr. Khi thấy lỗi 5xx tăng, kiểm tra dung lượng, quyền truy cập, tình trạng SQLite và bản sao gần nhất trước khi tiếp tục ghi.
4. Dùng công cụ sao lưu ở trên với nguồn `database/kindergarten.db`, không dùng tùy chọn gộp cho bản đã ở phiên bản 2. Kiểm tra bản phục hồi bằng cấu hình vận hành riêng. Bản sao chứa dữ liệu cá nhân và cần được bảo vệ như bản gốc.

Máy chủ chỉ nghe trên loopback. Không mở cổng này trực tiếp ra Internet. Cấu hình trong repo chưa cung cấp dịch vụ TLS, gửi cảnh báo ra ngoài, giám sát dài hạn hay cơ chế khôi phục mật khẩu qua nhà cung cấp Email/SMS.
