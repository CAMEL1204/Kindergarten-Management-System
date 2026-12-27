# UML lớp hệ thống ở mức thiết kế

Một biểu đồ lớp chung cho cả hai phân hệ, vẽ theo lớp có thật trong `src/`. Biểu đồ có 51 lớp và đủ sáu loại quan hệ. [Biểu đồ lớp miền](../analysis/diagrams/bieu-do-lop-he-thong.md) ở giai đoạn phân tích mô tả dữ liệu, còn biểu đồ này mô tả lớp chạy trong chương trình. [Sơ đồ hành vi](so-do-hanh-vi.md) · [Sơ đồ gói](so-do-goi.md) · [ERD](../analysis/diagrams/erd-he-thong.md)

Biểu đồ chọn các lớp nằm trên luồng chính và luồng nối hai phân hệ: xếp lớp, chuyên cần, đón trả, học phí, thu tiền và báo cáo. Các dịch vụ còn lại (tài khoản, danh mục, hồ sơ trẻ, suất ăn, nhân sự, phân công) có cùng cấu trúc dịch vụ, khung duyệt và kho dữ liệu nên được lược.

## 1. Quy ước

| Ký hiệu | Quan hệ | Dấu hiệu trong mã |
| --- | --- | --- |
| `--\|>` | Kế thừa | Lớp con kế thừa lớp có sẵn phần cài đặt |
| `..\|>` | Hiện thực hóa | Lớp cài một hợp đồng trừu tượng (`ABC`) |
| `*--` | Hợp thành | Lớp chứa tự tạo đối tượng trong `__init__` và giữ đến hết vòng đời của mình |
| `o--` | Kết tập | Lớp chứa giữ một nhóm đối tượng được tạo ở nơi khác |
| `-->` | Liên kết | Lớp giữ tham chiếu nhận qua tham số của `__init__` |
| `..>` | Phụ thuộc | Lớp chỉ dùng trong thân hàm hoặc nhận qua tham số, không lưu lại |

- Nhãn trên đường hợp thành, kết tập và liên kết là tên thuộc tính trong mã. Thuộc tính đã có đường nối không ghi lại trong ô lớp. `AppScope` còn giữ các dịch vụ khác, được lược như nêu trên.
- Thuộc tính công khai của lớp miền chỉ đọc. `@immutable` ở [src/shared/immutable.py](../../src/shared/immutable.py) chặn gán lại và xóa sau `__init__`. Trạng thái là Enum ở [src/shared/statuses.py](../../src/shared/statuses.py) hoặc ở domain của nghiệp vụ.
- `+` là công khai. `-` là tên bắt đầu bằng `_`, theo quy ước nội bộ của Python.
- Phương thức mang tên lớp là hàm khởi tạo `__init__`. Phương thức in nghiêng là trừu tượng, gạch chân là phương thức lớp hoặc phương thức tĩnh. Danh sách tham số dài được rút gọn bằng `...`. Mỗi lớp chỉ vẽ các phương thức chính.
- Python không khai báo kiểu tham số, nên kiểu của mỗi đường nối được xác định từ đối tượng mà `AppScope` thực sự tiêm vào.
- Mọi kho `…Repository` và lớp chỉ tiêu SQL đều nhận `SqlGateway`. Các đường nối này được lược để hình dễ đọc.

## 2. Biểu đồ lớp chung

![UML lớp hệ thống, gồm 51 lớp của hai phân hệ, lõi chung và gốc ghép nối](uml-lop-he-thong.png)

Mở [ảnh gốc](uml-lop-he-thong.png) để phóng to. Nguồn Mermaid để sửa hình: [uml-lop-he-thong.mmd](uml-lop-he-thong.mmd), dùng bộ dàn trang ELK.

| Màu | Nhóm lớp |
| --- | --- |
| Xám | Gốc ghép nối và hạ tầng (`src/app.py`, `src/shared/commands.py`, `src/infrastructure`) |
| Vàng | Lõi chung (`src/shared`): hợp đồng, sự kiện, khung duyệt |
| Xanh dương | TV1 (`src/tv1`) |
| Xanh lá | TV2 (`src/tv2`) |

## 3. Đối chiếu ngược từ mã

| Quan hệ | Ví dụ | Vị trí trong mã |
| --- | --- | --- |
| Kế thừa | `AdjustmentApproval` → `ApprovalWorkflow` | [src/tv1/services/attendance.py](../../src/tv1/services/attendance.py), khai báo lớp |
| Hiện thực hóa | `HandoffRepository` → `TripQuery` | [src/tv2/data/handoff.py](../../src/tv2/data/handoff.py), khai báo lớp |
| Hợp thành | `BillingService` ◆ `BillApproval` | [src/tv2/services/billing.py](../../src/tv2/services/billing.py), `self.approval = BillApproval(billing)` |
| Kết tập | `ReportService` ◇ `ReportMetric` | [src/app.py](../../src/app.py) tạo năm chỉ tiêu rồi truyền từ điển `metrics`. Hình không vẽ `DebtMetric` vì lớp này cùng vị trí với `RevenueMetric` |
| Liên kết | `HandoffService` → `AttendanceRecorder` | [src/tv2/services/handoff.py](../../src/tv2/services/handoff.py), tham số `attendance` |
| Phụ thuộc | `HandoffService` ⇢ `TripRecord` | Cùng tệp, biến cục bộ `record` trong `record_trip` |

Đa hình xuyên phân hệ: `ReportService.send` và `ReportFreshness.diff` của TV2 gọi `metric.calculate(...)`. Đối tượng thật có thể là `ClassSizeMetric` của TV1 hoặc `RevenueMetric` của TV2, bên gọi không kiểm tra kiểu.

## 4. Khóa ngoại nối hai phân hệ

CSDL phiên bản 2 có 60 bảng và 165 khóa ngoại (lược đồ nền trước bước gộp: 65 bảng, 171 khóa ngoại). Có 45 khóa ngoại nối bảng của hai phân hệ, bước gộp không làm đổi số này. TV2 trỏ sang TV1 bằng 38 khóa, gồm 25 khóa ghi người thao tác về `TAI_KHOAN` và 13 khóa nghiệp vụ. TV1 trỏ sang TV2 bằng 7 khóa.

| Bảng con | Khóa ngoại | Bảng cha |
| --- | --- | --- |
| **TV2 → TV1** | | |
| `LUOT_GIAO_NHAN` | `xepLop`, `nguoi`, `giamHo`, `uyQuyen` | `LICH_SU_XEP_LOP`, `NGUOI_LIEN_HE`, `GIAM_HO`, `GIAY_UY_QUYEN` |
| `BAO_NGHI`, `BANG_PHAI_THU`, `PHIEU_THU`, `CHUNG_TU_DIEU_CHINH`, `DOI_SOAT_TIEN_AN` | `tre` | `TRE` |
| `KHOAN_PHAI_THU` | `bieuPhi`, `mienGiam` | `DANH_MUC`, `MIEN_GIAM_TRE` |
| `CAN_CU_NGAY` | `chuyenCan` | `CHUYEN_CAN_NGAY` |
| `PHAN_CONG` | `lop` | `LOP` |
| **TV1 → TV2** | | |
| `CHUYEN_CAN_NGAY` | `luotDon`, `baoNghi` | `LUOT_GIAO_NHAN`, `BAO_NGHI` |
| `DE_NGHI_DIEU_CHINH` | `luotCanCu`, `boBaoNghi` | `LUOT_GIAO_NHAN`, `BAO_NGHI` |
| `TAI_KHOAN` | `nhanSu` | `NHAN_SU` |
| `MO_LOP` | `gvcn`, `phuongAn` | `NHAN_SU`, `PHUONG_AN_PHAN_CONG` |

**Xóa bản ghi cha.** Không khóa ngoại nào khai báo xóa dây chuyền, và kết nối luôn bật `PRAGMA foreign_keys = ON`. Xóa một trẻ đã có bảng phải thu, một dòng xếp lớp đã có lượt đón, hoặc một lượt đón đã là căn cứ chuyên cần đều bị CSDL từ chối với lỗi `FOREIGN KEY constraint failed`. Chương trình không xóa các bản ghi này mà kết thúc hiệu lực hoặc đổi trạng thái để giữ lịch sử.
