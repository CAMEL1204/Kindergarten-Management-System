# Báo cáo audit toàn dự án

## 1. Phạm vi và trạng thái

- Dự án: `Kindergarten-Management`.
- Commit được kiểm tra: `4ff8d80` trên nhánh `main`.
- Phạm vi gồm `src/`, `database/`, `tests/`, `prototype/`, `config/`, toàn bộ `docs/`, `README.md`, `CLAUDE.md`, tệp seed/schema và các tài liệu hướng dẫn được lưu trong kho.
- Audit đã thực hiện ba lượt kiểm tra cho các thành phần có thể thực thi và đối chiếu chéo cho tài liệu, sơ đồ, schema, seed và test.
- Trạng thái cuối: **HOÀN TẤT CÓ GIỚI HẠN ĐÃ GHI NHẬN**.

Trạng thái này có bằng chứng thực thi đầy đủ cho phần ứng dụng hiện có. Một số yêu cầu học vụ và hành vi giao diện chỉ có thể xác nhận qua phê duyệt nghiệp vụ hoặc trình duyệt/trình đọc màn hình thật. Các giới hạn đó được liệt kê ở mục 9.

## 2. Kiểm kê thành phần

| Thành phần | Phạm vi đã kiểm kê | Kết quả |
| --- | ---: | --- |
| Mã Python trong `src/` | 131 tệp | Đã kiểm tra cú pháp, kiến trúc, lớp domain/data/service, composition root và HTTP |
| Test Python | 22 tệp | Đã chạy toàn bộ |
| Schema và dữ liệu SQLite | 54 bảng vật lý, 52 thực thể logic, trigger, index, seed | Đã dựng lại và kiểm tra ràng buộc |
| Prototype | 14 màn hình, JS dùng chung và riêng màn hình | Đã kiểm tra cú pháp và các đường gọi API |
| Tài liệu phân tích | BFD, DFD, ERD, 18 UC, traceability, survey, forms | Đã đọc và đối chiếu với schema/code/test |
| Tài liệu thiết kế | `screen-map.md`, `design-system.md` | Đã đối chiếu màn hình, trạng thái và luồng |
| Cấu hình và hướng dẫn | `appsettings.json`, README, CLAUDE, PDF/XLSX tham chiếu | Đã kiểm tra cấu hình và cách chạy |

Technology stack là Python 3.10+, thư viện chuẩn, SQLite, HTTP server chuẩn Python, HTML/CSS/JavaScript thuần và Mermaid trong Markdown.

## 3. Phương pháp

### Pass 1. Đúng cục bộ

Đã kiểm tra cú pháp Python bằng `python -m compileall`, cú pháp JavaScript bằng `node --check`, cấu hình bằng bộ phân tích cấu hình, schema bằng SQLite và các domain rule bằng unit test.

### Pass 2. Tích hợp

Đã kiểm tra composition root, hợp đồng TV1-TV2, giao dịch rollback, EventBus làm mới báo cáo, RBAC, mapping screen-action, API JSON, export và sự khớp giữa ERD, schema, seed, use case, traceability và test.

### Pass 3. Đối kháng và biên

Đã chạy các ca biên trong bộ test hiện có gồm ngày giờ, khoảng hiệu lực, giới hạn sĩ số, nghỉ ngắn, nhóm đón, số tiền, miễn giảm, phân bổ, hoàn dư, khóa chuyên cần, hồi tố, dữ liệu thiếu/sai kiểu, giới hạn thân HTTP, Host/Origin và quyền truy cập.

## 4. Kết quả thực thi

| Lệnh | Kết quả |
| --- | --- |
| `python -I database/build_demo_db.py` | Đạt |
| `python -I database/test_constraints.py` | Đạt toàn bộ kiểm tra integrity, foreign key, 52 thực thể và các ca ràng buộc |
| `python -m unittest discover -s tests -t .` | **163/163 đạt** |
| `python -m compileall -q src tests database prototype` | Đạt |
| `node --check` trên mọi tệp `.js` | Đạt |
| `git diff --check` | Đạt |

HTTP integration đã chạy thành công sau khi cho phép socket localhost. Các endpoint health, màn hình, route tĩnh, từ chối RBAC, đăng nhập, export, Host/Origin, Content-Type, JSON lỗi và giới hạn thân request đều đạt.

Seed hiện có 54 bảng vật lý, 133 dòng dữ liệu, 52 bảng có dữ liệu. Các ngưỡng volume trong test đều đạt.

## 5. Defect register

Audit không phát hiện defect mới đã xác nhận trong phần code/schema/test hiện tại sau khi chạy đầy đủ regression. Các defect lịch sử C-01 đến C-29 và D-01 đến D-05 đã được ghi trong `docs/AUDIT_LOG.md`. Những mục đã sửa có bằng chứng test hoặc kiểm tra giao diện tương ứng.

Các điểm còn mở từ audit tài liệu trước đây vẫn được giữ là giới hạn hoặc ambiguity, không đánh dấu đã sửa khi chưa có bằng chứng thay đổi. Nhóm chính gồm A-09, A-10, A-11, A-12, A-15, A-16, A-18, A-19, A-20 trong ERD/DFD và một số lệch giữa yêu cầu học vụ với mô hình trình bày.

## 6. Kết quả bảo mật và độ tin cậy

- Mật khẩu dùng scrypt có salt ngẫu nhiên và kiểm tra độ dài.
- Token phiên dùng `secrets.token_urlsafe`, có thời hạn và logout.
- RBAC được kiểm tra ở màn hình, action và phạm vi lớp.
- SQL dùng tham số. Tên bảng/cột động qua whitelist identifier.
- SQLite bật foreign key trong từng kết nối.
- Mọi thao tác ghi chạy trong `BEGIN IMMEDIATE`, rollback khi lỗi, gồm cả listener liên phân hệ.
- HTTP giới hạn Host/Origin, Content-Type, kích thước body và loại JSON. Response có `nosniff` và `no-store`.
- Export dùng dữ liệu đã lọc theo actor và panel được phép.

Không thực hiện benchmark tải lớn hoặc kiểm thử xâm nhập ngoài phạm vi local demo. Không có credential thật trong báo cáo.

## 7. Đối chiếu yêu cầu và tài liệu

18 use case, BFD, DFD, ERD, traceability, schema, seed, action catalog và test đã được đối chiếu theo mã nghiệp vụ và đường dữ liệu. Mô hình hiện tại ghi rõ 52 thực thể logic trong 10 kho, còn schema có thêm các bảng hỗ trợ vật lý cho hạch toán và phiên bản.

Các điểm chưa thể kết luận chỉ được ghi là ambiguity. Không tự suy diễn yêu cầu mới để làm cho tài liệu khớp code.

## 8. Regression gate

Sau khi chạy lại toàn bộ test, không có lỗi mới. Không có thay đổi mã nguồn được tạo trong phiên audit này. Hai báo cáo audit được bổ sung để lưu bằng chứng và phạm vi kiểm tra.

## 9. Giới hạn còn lại

- Chưa có kiểm thử tải đồng thời dài hạn, profiling hoặc benchmark truy vấn trên dữ liệu lớn.
- Chưa xác nhận bằng screen reader thật, Excel thật sau export, máy in thật hoặc nhiều kích thước viewport ngoài các kiểm tra đã ghi ở `AUDIT_LOG.md`.
- Một số ambiguity của ERD/DFD cần chủ sở hữu nghiệp vụ hoặc giảng viên chốt trước khi sửa, đặc biệt các mục A-09, A-10, A-11, A-12, A-15, A-16, A-18, A-19, A-20.
- Giao diện demo mặc định cho phép `X-Demo-Role` theo mục đích demo. Khi triển khai ngoài môi trường demo phải đặt `allow_role_header` thành `false` và dùng đăng nhập phiên.

Không có test bị đánh dấu Passed nếu chưa thực thi. Không có defect đã xác nhận nào bị đánh dấu Fixed khi chưa có bằng chứng.
