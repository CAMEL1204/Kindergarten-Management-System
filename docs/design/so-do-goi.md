# Sơ đồ gói và ranh giới hai phân hệ

Sơ đồ vẽ theo câu lệnh `import` trong `src/`. Mũi tên A → B nghĩa là có tệp trong A import B. [UML lớp](uml-lop-he-thong.md) · [Sơ đồ hành vi](so-do-hanh-vi.md)

## 1. Sơ đồ gói

```mermaid
flowchart TB
    subgraph P["Tầng giao tiếp · src/presentation"]
        HTTP["http_server<br/>HTTP, JSON, tệp tĩnh"]
        VIEW["screen_view, export_view, inbox<br/>mô hình đọc cho màn hình"]
    end
    subgraph C["Gốc ghép nối"]
        APP["app<br/>Application, AppScope"]
        BULK["bulk<br/>nhập theo lô"]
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

`http_server`, các mô hình đọc, `app` và `bulk` cũng import `shared`. Bốn mũi tên này được lược để hình dễ đọc.

## 2. Trách nhiệm và điều cấm

| Gói | Trách nhiệm | Không được chứa |
| --- | --- | --- |
| `presentation` | Nhận HTTP, trả JSON hoặc tệp, dựng khung bảng cho màn hình | Quy tắc nghiệp vụ |
| `app`, `bulk` | Mở giao dịch, tạo đối tượng và tiêm qua hàm khởi tạo | Quy tắc nghiệp vụ |
| `tv1.services`, `tv2.services` | Điều phối một ca sử dụng, gọi domain, kho và hợp đồng | SQL, `sqlite3`, giao diện |
| `tv1.domain`, `tv2.domain` | Quy tắc thuần, kiểm tra trong hàm khởi tạo và phương thức | SQL, giao diện, tầng data hoặc services |
| `tv1.data`, `tv2.data` | Câu lệnh SQL và truy vấn dựng màn hình | Gọi ngược lên services |
| `shared` | Hợp đồng, sự kiện, khung duyệt, lỗi và ngữ cảnh người dùng | Import bất kỳ gói nào khác |
| `infrastructure` | Kết nối SQLite, dựng lược đồ, đọc và ghi tệp | Quy tắc nghiệp vụ |

`services` không import `data`. Kho dữ liệu được `AppScope` tạo rồi tiêm vào. Tầng `data` cũng không import `infrastructure`, vì nhận `SqlGateway` qua hàm khởi tạo.

## 3. Hai phân hệ gặp nhau ở đâu

`tv1` và `tv2` không import nhau. Chúng giao tiếp qua `src/shared/contracts.py` và `src/shared/events.py`, còn `src/app.py` nối lớp cài đặt với nơi dùng.

| Hợp đồng | Bên cài | Lớp cài đặt | Bên dùng |
| --- | --- | --- | --- |
| `EnrollmentQuery` | TV1 | `EnrollmentDirectory` | Đón trả, phân công, học phí, thu tiền, báo cáo |
| `AttendanceRecorder` | TV1 | `AttendanceService` | Đón trả |
| `AttendanceQuery` | TV1 | `AttendanceService` | Học phí |
| `CustodyQuery` | TV1 | `ChildRepository` | Đón trả |
| `CatalogQuery` | TV1 | `CatalogRepository` | Học phí, báo cáo |
| `ClassOpeningRecorder` | TV1 | `OpeningService` | Phân công |
| `TripQuery` | TV2 | `HandoffRepository` | Chuyên cần, suất ăn |
| `StaffDirectory` | TV2 | `StaffRepository` | Tài khoản, đăng nhập |
| `HomeroomQuery` | TV2 | `ScheduleRepository` | Mở lớp năm học |
| `HomeroomPlanner` | TV2 | `ScheduleService` | Mở lớp năm học |
| `ReportMetric` | Cả hai | `ClassSizeMetric`, `AttendanceMetric`, `MealMetric` (TV1), `RevenueMetric` (TV2) | Báo cáo |
| `SourceDataChanged` | Cả hai cùng phát | `EventBus` | `ReportFreshness` (TV2) |

## 4. Kết quả kiểm tra

| Kiểm tra | Kết quả |
| --- | --- |
| Import giữa `tv1` và `tv2` | 0 |
| Vòng import giữa các module | 0 |
| SQL trong `domain`, `services`, `presentation` | 0 |
| `shared` import gói khác | 0 |

Bốn dòng trên được dò trên mã nguồn. [tests/test_architecture.py](../../tests/test_architecture.py) kiểm lại các quy tắc phân tầng, trừ vòng import. Domain và services chạy được không cần giao diện: `python -m unittest discover -s tests/unit`.

## 5. Đánh đổi và điểm chưa trọn

| Điểm | Lý do hoặc hướng xử lý |
| --- | --- |
| `app` import các mô hình đọc của `presentation`, còn `http_server` lại import `app` | Không có vòng ở mức module, nhưng xét cả gói `presentation` thì có hai chiều. Có thể tách `screen_view`, `export_view`, `inbox` thành gói riêng. |
| `bulk` import `tv1.services` và `tv1.domain` | `bulk` nằm ở gốc ghép nối vì nhập lô dùng lại dịch vụ của TV1. |
| `Application.health` có một câu `SELECT 1 FROM TRE` | Chỉ để kiểm tra CSDL còn đọc được. |
| Tầng `data` của phân hệ này còn đọc thẳng một số bảng của phân hệ kia | TV2 đọc 13 bảng của TV1, TV1 đọc 8 bảng của TV2, chủ yếu để dựng màn hình. Không bên nào ghi vào bảng của bên kia. Sơ đồ gói không thể hiện phụ thuộc này vì nó nằm trong câu SQL. Mục 4.5 của checklist cấm truy vấn thẳng, nên cần chuyển sang hợp đồng đọc hoặc view dùng chung. |
