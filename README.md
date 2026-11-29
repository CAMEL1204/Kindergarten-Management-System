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
| Nhật ký rà soát | [docs/AUDIT_LOG.md](docs/AUDIT_LOG.md) |
| Hướng dẫn xây dựng HTTTQL và checklist chấm bài | `HuongdanXDHTTTQLv1_1 (1).pdf`, `Checklist_BTL_HTTTQL_v2026 (1).xlsx` |

## Cài đặt và chạy

Cần Python 3.10 trở lên (đã chạy trên 3.11). Hệ thống chỉ dùng thư viện chuẩn, không cần `pip install`.

```powershell
python prototype/server.py
```

Mở `http://127.0.0.1:8000/`. Lần chạy đầu tự dựng `database/kindergarten_demo.db` từ `schema_sqlite.sql` và `seed_demo.sql`. Đổi cổng bằng `--port 8080`, dùng cấu hình khác bằng `--config đường_dẫn.json`.

Dựng lại CSDL demo sau khi sửa schema hoặc seed (tệp `.db` không đưa lên git):

```powershell
python -I database/build_demo_db.py
```

## Cấu hình

Mọi giá trị thay đổi được nằm trong một tệp duy nhất [config/appsettings.json](config/appsettings.json): đường dẫn CSDL, cổng, ngày giờ demo, độ dài mật khẩu tối thiểu, trần sĩ số lớp (35), giới hạn nghỉ ngắn (5 ngày làm việc), số trẻ tối đa khi đón theo nhóm (35), độ dài văn bản tối đa. Biến môi trường `KMS_CONFIG` trỏ sang tệp cấu hình khác.

## Vai trò và đăng nhập

| Vai trò demo | Tài khoản | Ghi chú |
| --- | --- | --- |
| Hiệu trưởng (`bgh`), Phó hiệu trưởng (`deputy`) | 2, 8 | Duyệt, cấu hình, tổng hợp toàn trường |
| Văn phòng (`vp`) | 7 `vp.ngoc` | Hồ sơ trẻ, xếp lớp, nhân sự, phân công |
| Giáo viên An, Hà, Mai (`gv`, `gv2`, `gv3`) | 1, 3, 4 | Chỉ thấy lớp và ca được phân công |
| Kế toán (`kt`), Bếp (`bep`) | 5, 6 | Học phí; thực đơn và suất ăn |
| Vai trò theo lần cấp quyền (`truc`, `nh`, `hy`, `cc`, `td`) | 4, 7, 7, 3, 8 | Chỉ dùng được khi quyền còn hiệu lực |

Giao diện demo chọn vai trò ở góc trên (header `X-Demo-Role`). Đăng nhập thật: Hiệu trưởng đặt mật khẩu cho tài khoản ở MH-01 (thao tác "Đặt lại mật khẩu", mật khẩu được băm scrypt có muối), rồi gọi `POST /api/login` với `ten_dang_nhap`, `mat_khau`; gửi mã phiên nhận được trong header `X-Session-Token`. Đặt `"allow_role_header": false` trong cấu hình để bắt buộc đăng nhập.

## Kiến trúc

```text
src/
  shared/          Lõi dùng chung: ngoại lệ, ngày giờ, cấu hình, RBAC, hợp đồng TV1-TV2, Command, Template Method, Observer
  infrastructure/  SQLite (giao dịch, câu lệnh có tham số), dựng CSDL, xuất Excel/CSV
  tv1/             domain/ (quy tắc thuần) -> data/ (SQL) <- services/ (nghiệp vụ, lệnh màn hình)
  tv2/             domain/ -> data/ <- services/
  presentation/    Máy chủ HTTP, mô hình đọc màn hình
  app.py           Gốc ghép nối: nơi duy nhất biết lớp cụ thể của cả TV1 và TV2
prototype/         Giao diện HTML/JS (MH-01 đến MH-14) gọi API JSON
```

- TV1 và TV2 không import lẫn nhau. Hai bên chỉ gặp nhau qua lớp trừu tượng trong `src/shared/contracts.py` và sự kiện trong `src/shared/events.py`; lớp cụ thể được tiêm qua hàm khởi tạo tại `src/app.py`.
- `domain/` và `services/` không có SQL. `tests/test_architecture.py` đọc import và nội dung tệp để kiểm tra các quy tắc này.
- Mỗi yêu cầu ghi chạy trong một giao dịch `BEGIN IMMEDIATE`; lỗi ở bất kỳ bước nào (kể cả ở phân hệ kia) hoàn tác toàn bộ.

| Hợp đồng | Bên cài | Bên dùng |
| --- | --- | --- |
| `AccountDirectory`, `GrantQuery`, `CatalogQuery` | TV1 (F1.0) | Actor (RBAC), NV06, NV09 |
| `EnrollmentQuery`, `CustodyQuery` | TV1 (NV02, NV01) | NV06, NV08, NV09 |
| `AttendanceRecorder`, `AttendanceQuery` | TV1 (NV03) | NV08 báo lượt đón, NV06 đối soát tiền ăn |
| `TeachingScope`, `TripQuery` | TV2 (NV05, NV08) | Phạm vi giáo viên, chuyên cần, chốt suất |
| `ReportMetric` | TV2 định nghĩa; TV1 cài SS, CC, SUAT; TV2 cài THU | NV09 |

## Mẫu thiết kế

| Mẫu | Nhóm | Ở đâu | Ghi chú |
| --- | --- | --- | --- |
| Command | Hành vi | `src/shared/commands.py`, `ACTIONS` của mỗi dịch vụ | Mỗi thao tác màn hình là một đối tượng lệnh |
| Template Method | Hành vi | `src/shared/approval.py` | 14 lớp duyệt của TV1 và TV2 dùng chung một thứ tự kiểm tra |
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
```

| Nhóm | TV1 | TV2 | Nội dung |
| --- | --- | --- | --- |
| Unit test (AAA, mock hợp đồng phân hệ kia) | 45 | 76 | Giá trị dưới, tại và trên biên; mock chéo `TripQuery`, `CatalogQuery`, `EnrollmentQuery`, `AttendanceRecorder`, `Ledger` |
| Test tích hợp trên CSDL demo | 22 | 14 | RBAC 13 vai trò x 14 màn hình, đăng nhập, rollback tiêm lỗi xuyên phân hệ, báo cáo khớp số tính tay, xuất Excel, HTTP biên |
| Kiến trúc | 6 | | Không import chéo, không SQL ngoài tầng data |

Tổng 163 test. Khi máy chỉ có phần của một thành viên, test tích hợp được bỏ qua kèm lý do thay vì báo lỗi.

Quy ước làm việc giữ nguyên: mỗi thành viên làm trên nhánh riêng, gộp vào `main` qua pull request có người còn lại xem xét; mã quy tắc `QT-<nghiệp vụ>-<số>`, mã yêu cầu `YC-<nghiệp vụ>-<số>`, mã chức năng BFD `F1.x.y`.
