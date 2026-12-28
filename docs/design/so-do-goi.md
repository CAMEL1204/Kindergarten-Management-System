# Sơ đồ gói và ranh giới hai phân hệ

Sơ đồ vẽ theo câu lệnh `import` trong `src/`. Mũi tên A → B nghĩa là có tệp trong A import B. [UML lớp](uml-lop-he-thong.md) · [Sơ đồ hành vi](so-do-hanh-vi.md)

## 1. Sơ đồ gói

```mermaid
flowchart TB
    subgraph P["Tầng giao tiếp · src/presentation"]
        HTTP["http_server<br/>HTTP, JSON, tệp tĩnh"]
    end
    subgraph C["Gốc ghép nối"]
        APP["app<br/>Application, AppScope"]
        BULK["bulk<br/>nhập theo lô"]
    end
    subgraph V["Mô hình đọc · src/views"]
        VIEW["screen_view, export_view, inbox<br/>mô hình đọc cho màn hình"]
    end
    subgraph T1["Phân hệ TV1 · src/tv1"]
        S1["services<br/>điều phối nghiệp vụ"]
        D1["domain<br/>quy tắc thuần"]
        R1["data<br/>SQL của TV1"]
    end
    subgraph T2["Phân hệ TV2 · src/tv2"]
        S2["services<br/>điều phối nghiệp vụ"]
        D2["domain<br/>quy tắc thuần"]
        R2["data<br/>SQL của TV2"]
    end
    subgraph K["Lõi chung · src/shared"]
        SH["contracts, events, approval, commands,<br/>security, errors, dates, config"]
    end
    subgraph I["Hạ tầng · src/infrastructure"]
        INF["database, schema,<br/>exporters, importers"]
    end
    HTTP --> APP
    HTTP --> INF
    VIEW --> D2
    APP --> VIEW
    APP --> BULK
    APP --> INF
    APP --> S1
    APP --> S2
    APP --> D1
    APP --> R1
    APP --> R2
    BULK --> S1
    BULK --> D1
    BULK --> INF
    S1 --> D1
    S2 --> D2
    R1 --> D1
    R2 --> D2
    S1 --> SH
    S2 --> SH
    D1 --> SH
    D2 --> SH
    R1 --> SH
    R2 --> SH
    INF --> SH
```

`http_server`, các mô hình đọc, `app` và `bulk` cũng import `shared`. Bốn mũi tên này được lược để hình dễ đọc. Mô hình đọc của hộp việc chờ duyệt chỉ dùng Enum trạng thái trong `tv2.domain`.

## 2. Trách nhiệm và điều cấm

| Gói | Trách nhiệm | Không được chứa |
| --- | --- | --- |
| `presentation` | Nhận HTTP, trả JSON hoặc tệp | Quy tắc nghiệp vụ |
| `views` | Dựng khung bảng, lọc xuất tệp, tổng hợp hộp việc chờ duyệt | Quy tắc nghiệp vụ, phụ thuộc `http_server` |
| `app`, `bulk` | Mở giao dịch, tạo đối tượng và tiêm qua hàm khởi tạo | Quy tắc nghiệp vụ |
| `tv1.services`, `tv2.services` | Điều phối một ca sử dụng, gọi domain, kho và hợp đồng | SQL, `sqlite3`, giao diện |
| `tv1.domain`, `tv2.domain` | Quy tắc thuần, kiểm tra trong hàm khởi tạo và phương thức | SQL, giao diện, tầng data hoặc services |
| `tv1.data`, `tv2.data` | Câu lệnh SQL và truy vấn dựng màn hình | Gọi ngược lên services, đọc hoặc ghi bảng nội bộ của phân hệ kia |
| `shared` | Hợp đồng, sự kiện, khung duyệt, lỗi và ngữ cảnh người dùng | Import bất kỳ gói nào khác |
| `infrastructure` | Kết nối SQLite, dựng lược đồ, đọc và ghi tệp | Quy tắc nghiệp vụ |

`services` không import `data`. Kho dữ liệu được `AppScope` tạo rồi tiêm vào. Tầng `data` cũng không import `infrastructure`, vì nhận `SqlGateway` qua hàm khởi tạo.

## 3. Hai phân hệ gặp nhau ở đâu

`tv1` và `tv2` không import nhau. Chúng giao tiếp qua `src/shared/contracts.py` và `src/shared/events.py`, còn `src/app.py` nối lớp cài đặt với nơi dùng.

- **Kiểm tra nghiệp vụ** cần dữ liệu của phân hệ kia thì gọi phương thức trong hợp đồng.
- **Câu dựng màn hình** đọc view `XEM_...` do phân hệ sở hữu công bố (mục 3.2). Nhờ đó một màn hình vẫn dùng một câu nối bảng, không phải hỏi từng trẻ.

### 3.1. Hợp đồng

| Hợp đồng | Bên cài | Lớp cài đặt | Bên dùng |
| --- | --- | --- | --- |
| `AccountDirectory`, `GrantQuery` | TV1 | `AccountRepository` | Ngữ cảnh người dùng (`app`) |
| `EnrollmentQuery` | TV1 | `EnrollmentDirectory` | Đón trả, phân công, học phí, thu tiền, báo cáo |
| `AttendanceRecorder` | TV1 | `AttendanceService` | Đón trả |
| `AttendanceQuery` | TV1 | `AttendanceService` | Học phí, đón trả |
| `CustodyQuery` | TV1 | `ChildRepository` | Đón trả |
| `CatalogQuery` | TV1 | `CatalogRepository` | Học phí, báo cáo |
| `ClassOpeningRecorder` | TV1 | `OpeningService` | Phân công |
| `TripQuery` | TV2 | `HandoffRepository` | Chuyên cần, suất ăn, hồ sơ trẻ |
| `StaffDirectory` | TV2 | `StaffRepository` | Tài khoản, đăng nhập |
| `TeachingScope` | TV2 | `ScheduleRepository` | Ngữ cảnh người dùng (`app`), danh mục |
| `FeeUsageQuery` | TV2 | `BillingRepository` | Danh mục, cấu hình mốc giờ |
| `HomeroomQuery` | TV2 | `ScheduleRepository` | Mở lớp năm học |
| `HomeroomPlanner` | TV2 | `ScheduleService` | Mở lớp năm học |
| `ReportMetric` | Cả hai | `ClassSizeMetric`, `AttendanceMetric`, `MealMetric` (TV1), `RevenueMetric`, `DebtMetric` (TV2) | Báo cáo |
| `SourceDataChanged` | Cả hai cùng phát | `EventBus` | `ReportFreshness` (TV2) |

### 3.2. View công bố

View nằm ở cuối [schema_sqlite.sql](../../database/schema_sqlite.sql). Mỗi view chỉ đọc bảng của bên công bố và chỉ đưa ra cột mà bên kia cần. Đổi cấu trúc bảng nội bộ thì chỉ sửa view, không sửa mã của phân hệ kia.

| View | Bên công bố | Nội dung |
| --- | --- | --- |
| `XEM_TRE` | TV1 | Mã và tên trẻ |
| `XEM_LOP`, `XEM_LOP_HOAT_DONG` | TV1 | Mã, nhóm tuổi và khoảng hoạt động của lớp |
| `XEM_XEP_LOP` | TV1 | Xếp lớp đã duyệt |
| `XEM_GIAM_HO`, `XEM_UY_QUYEN` | TV1 | Người giám hộ và người được ủy quyền nhận trẻ |
| `XEM_CHUYEN_CAN`, `XEM_GIO_TRA` | TV1 | Kết quả ngày và giờ cuối khung trả |
| `XEM_MIEN_GIAM` | TV1 | Miễn giảm theo trẻ |
| `XEM_TAI_KHOAN` | TV1 | Tài khoản thuộc nhân sự nào |
| `XEM_KE_HOACH_BAO_CAO` | TV1 | Loại báo cáo, kỳ, phạm vi, hạn gửi |
| `XEM_NHAN_SU` | TV2 | Mã, tên, chức danh, liên hệ của nhân sự |
| `XEM_BAO_NGHI` | TV2 | Khoảng báo nghỉ của trẻ |
| `XEM_PHUONG_AN` | TV2 | Mã và trạng thái phương án phân công |

Danh sách này khai báo ở `PUBLISHED_VIEWS` trong [schema.py](../../src/infrastructure/schema.py). Máy chủ tự thêm hoặc cập nhật view khi mở CSDL cũ.

## 4. Kết quả kiểm tra

| Kiểm tra | Kết quả |
| --- | --- |
| Import giữa `tv1` và `tv2` | 0 |
| Vòng import giữa các module và giữa các gói | 0 |
| SQL trong `domain`, `services`, `presentation`, `views` | 0 |
| `shared` import gói khác | 0 |
| Câu SQL của phân hệ này nhắc bảng nội bộ của phân hệ kia | 0 |

Năm dòng trên được dò tự động bằng [tests/test_architecture.py](../../tests/test_architecture.py) (gồm cả kiểm tra 0 vòng ở mức module và mức gói). Test giữ danh sách bảng của từng phân hệ. Bảng mới chưa có chủ, hoặc view công bố đọc bảng không thuộc bên công bố, cũng làm test đỏ. Domain và services chạy được không cần giao diện: `python -m unittest discover -s tests/unit`.

## 5. Đánh đổi và điểm chưa trọn

| Điểm | Lý do hoặc hướng xử lý |
| --- | --- |
| `views` tách riêng khỏi `presentation` | Loại bỏ hoàn toàn cạnh hai chiều giữa `app` và `presentation`; mọi cạnh giữa các gói trong `src/` đều một chiều (DAG). |
| `bulk` import `tv1.services` và `tv1.domain` | `bulk` nằm ở gốc ghép nối vì nhập lô dùng lại dịch vụ của TV1. |
| `Application.health` có một câu `SELECT 1 FROM TRE` | Chỉ để kiểm tra CSDL còn đọc được. |
| Hai phân hệ đọc màn hình qua view chung trong cùng một CSDL | View giữ được một câu truy vấn cho mỗi bảng, còn phương thức hợp đồng sẽ phải hỏi từng trẻ. Đổi lại, phụ thuộc vào tên và cột của view nằm trong câu SQL nên không hiện ở sơ đồ gói. Nhóm cần hỏi giảng viên xem view có được tính là hợp đồng ở mục 4.5 của checklist không. |
| `presentation`, `bulk` và `app` không nằm trong phạm vi quét bảng | Ba gói này thuộc gốc ghép nối, không thuộc phân hệ nào. |
