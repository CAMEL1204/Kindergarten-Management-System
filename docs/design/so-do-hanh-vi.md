# Sơ đồ hành vi: tuần tự và trạng thái

Sáu sơ đồ ở mức thiết kế, mỗi thành viên phụ trách ba sơ đồ. Tên lớp, tên hàm và thứ tự gọi lấy từ mã trong `src/`. Mỗi mũi tên là một lời gọi hàm có thật, tham số được rút gọn. [UML lớp](uml-lop-he-thong.md) · [Sơ đồ gói](so-do-goi.md) · [Đặc tả use case](../analysis/README.md)

| Mã | Sơ đồ | Loại | Phụ trách | Gọi sang phân hệ kia | Use case |
| --- | --- | --- | --- | --- | --- |
| HV-01 | [Ghi lượt đón và cập nhật chuyên cần](#hv-01-ghi-lượt-đón-và-cập-nhật-chuyên-cần) | Tuần tự | TV2 | TV2 → TV1 → TV2 | UC-08, UC-13 |
| HV-02 | [Đối soát tiền ăn](#hv-02-đối-soát-tiền-ăn) | Tuần tự | TV2 | TV2 → TV1 | UC-06 |
| HV-03 | [Chốt điểm danh ngày](#hv-03-chốt-điểm-danh-ngày) | Tuần tự | TV1 | TV1 → TV2 | UC-13 |
| HV-04 | [Duyệt điều chỉnh sau khóa](#hv-04-duyệt-điều-chỉnh-sau-khóa) | Tuần tự | TV1 | TV1 → TV2 → TV1 | UC-14, UC-10 |
| HV-05 | [Hồ sơ tiếp nhận trẻ](#hv-05-hồ-sơ-tiếp-nhận-trẻ) | Trạng thái | TV1 | Không | UC-11 |
| HV-06 | [Phiên báo cáo bộ phận](#hv-06-phiên-báo-cáo-bộ-phận) | Trạng thái | TV2 | Nhận sự kiện từ TV1 | UC-10 |

**Phần chung của bốn sơ đồ tuần tự.** `ApiHandler.route` nhận yêu cầu rồi gọi `Application.run_action`. Hàm này mở một giao dịch, tạo `AppScope`, kiểm tra vai trò và làm sạch dữ liệu nhập, sau đó mới gọi dịch vụ. Dịch vụ chạy xong thì giao dịch được ghi. Có lỗi ở bất kỳ bước nào, kể cả ở phân hệ kia, thì toàn bộ được hoàn tác.

## HV-01. Ghi lượt đón và cập nhật chuyên cần

Phụ trách: TV2. Màn hình MH-08, lệnh `08/trip`. TV2 ghi lượt đón, TV1 đổi kết quả chuyên cần trong cùng một giao dịch.

```mermaid
sequenceDiagram
    autonumber
    actor GV as Giáo viên hoặc người trực
    participant App as Application
    box TV2
        participant HS as HandoffService
        participant HR as HandoffRepository
        participant RF as ReportFreshness
    end
    box TV1
        participant ED as EnrollmentDirectory
        participant CR as ChildRepository
        participant AS as AttendanceService
        participant AR as AttendanceRepository
    end
    participant EB as EventBus
    GV->>App: run_action("08", "trip", role, context, data)
    Note over App: Mở giao dịch, kiểm tra vai trò
    App->>HS: record_trip(actor, data)
    HS->>ED: active_placement(child, day)
    HS->>ED: school_days(child, day, next_day)
    HS->>HR: latest_trip(child, day, "Đón")
    HS->>HS: TripRecord.ensure_first_of_kind(existing)
    HS->>HS: TripRecord.ensure_basis(arrival, guardian, authorization, request)
    opt Có chọn giám hộ
        HS->>CR: guardian(guardian_id)
        HS->>HS: TripRecord.ensure_guardian(row, child, day)
    end
    HS->>AS: ensure_class_day(group, day)
    HS->>HR: add_trip(xepLop, loai, luc_thuc_te, ...)
    HR-->>HS: ID lượt đón
    HS->>AS: sync_after_trip(actor, placement, trip_id, reason)
    AS->>HR: latest_trip(child, day, "Đón")
    AS->>HR: absence_notice(child, day)
    AS->>AS: AttendanceEvaluator.evaluate(day, trip, notice_id, config)
    alt Ngày còn mở và chưa tới mốc khóa
        AS->>AR: update_record(record_id, ket_qua, phien + 1)
    else Đã tới mốc khóa, giáo viên tự ghi lượt này
        AS->>AS: AdjustmentReview.keep_morning_flag(current, record)
        AS->>AR: update_record(record_id, ket_qua, phien + 1)
    else Đã tới mốc khóa, người trực ghi và kết quả đổi
        AS->>AR: add_adjustment(chuyenCan, truoc, sau, "Chờ duyệt")
    end
    AS->>EB: publish(SourceDataChanged)
    EB->>RF: refresh(event)
    HS-->>App: ID lượt đón
    Note over App: Ghi giao dịch, có lỗi thì hoàn tác cả lượt đón và chuyên cần
    App-->>GV: Kết quả
```

- `AttendanceService` hỏi lại lượt đón qua hợp đồng `TripQuery`, không nhận kết quả do TV2 tính sẵn. Vì vậy "Có mặt" chỉ có một nguồn (QT-DT-01, QT-DD-05).
- Lượt trả dùng chung `record_trip` nhưng bắt buộc đúng một căn cứ trả và không gọi `sync_after_trip`.

## HV-02. Đối soát tiền ăn

Phụ trách: TV2. Màn hình MH-12, lệnh `12/reconcile`. TV2 đọc ngày đi học, biểu phí và chuyên cần đã khóa của TV1.

```mermaid
sequenceDiagram
    autonumber
    actor KT as Kế toán
    participant App as Application
    box TV2
        participant BS as BillingService
        participant BR as BillingRepository
    end
    box TV1
        participant ED as EnrollmentDirectory
        participant CA as CatalogRepository
        participant AS as AttendanceService
        participant AR as AttendanceRepository
    end
    KT->>App: run_action("12", "reconcile", role, context, data)
    App->>BS: reconcile(actor, data)
    BS->>BR: bill(bill_id)
    BS->>BR: period(period_id)
    BS->>ED: school_days(child, tu_ngay, den_ngay)
    BS->>BR: first_draft_after(child, day)
    BS->>BS: MealReconciliation.ensure_target(bill, prior, period, first_draft_id, planned_days)
    BS->>CA: fee("TA", day)
    loop Mỗi ngày trẻ đi học trong kỳ gốc
        BS->>AS: settled_record(child, day, group)
        AS->>AR: is_settled(child, day, group)
        alt Ngày đã khóa, không còn đề nghị chờ duyệt
            AS->>AR: record_for(child, day)
            AS-->>BS: Dòng chuyên cần
        else Chưa chốt
            AS-->>BS: None
        end
    end
    BS->>BR: meal_estimate(child, period_id)
    BS->>BR: meal_waivers(child, period_id)
    opt Kỳ gốc chưa tạm thu
        BS->>CA: approved_waivers(child, charge_kind, period_code)
    end
    BS->>BR: settled_amount(child, prior_id)
    BS->>BR: add_reconciliation(tre, kyGoc, trang_thai, ...)
    loop Mỗi dòng chuyên cần đã chốt
        BS->>BR: add_basis(doiSoat, chuyenCan, phien_nguon)
    end
    opt Đủ ngày đã chốt và có chênh lệch
        BS->>BR: add_charge(bang, doiSoat, so_tien)
    end
    BS-->>App: ID lần đối soát
    App-->>KT: Kết quả
```

- Còn ngày chưa chốt thì lần đối soát được lưu ở trạng thái treo và chưa sinh khoản thu (QT-DD-07, QT-HP-05).
- `phien_nguon` giữ phiên của dòng chuyên cần đã dùng. Chuyên cần đổi về sau thì lần đối soát kế tiếp chỉ ghi phần chênh lệch còn lại.

## HV-03. Chốt điểm danh ngày

Phụ trách: TV1. Màn hình MH-09, lệnh `09/lock`. TV1 đọc lượt đón và báo nghỉ của TV2 qua `TripQuery`.

```mermaid
sequenceDiagram
    autonumber
    actor GV as Giáo viên
    participant App as Application
    box TV1
        participant AS as AttendanceService
        participant AR as AttendanceRepository
        participant PR as PlacementRepository
    end
    participant EB as EventBus
    box TV2
        participant HR as HandoffRepository
        participant RF as ReportFreshness
    end
    GV->>App: run_action("09", "lock", role, context, data)
    App->>AS: lock(actor, data)
    AS->>AS: ensure_class_day(group, day)
    AS->>AR: config(config_id)
    AS->>AS: DailyAttendance.ensure_lockable()
    Note right of AS: Chưa tới mốc khóa hoặc ngày đã khóa: lỗi 409
    AS->>AS: capture_handover(group, day, now)
    opt Chưa có bản bàn giao sáng
        AS->>PR: roster(group, day)
        loop Mỗi trẻ của lớp
            AS->>AR: record_for(child, day)
            AS->>HR: absence_known_at(child, day, cutoff)
            AS->>HR: arrival_known_at(child, day, cutoff)
            alt Trẻ đã có dòng chuyên cần
                AS->>AR: update_record(record_id, ban_giao)
            else Chưa có dòng
                AS->>AS: evaluate(placement, day_row)
                AS->>AR: add_record(ngayLop, tre, ket_qua, ban_giao)
            end
        end
        AS->>AR: mark_handover(day_id, now, late)
    end
    AS->>PR: roster(group, day)
    AS->>AR: day(day_id)
    AS->>AR: lock_day(day_id, stamp)
    AS->>EB: publish(SourceDataChanged)
    EB->>RF: refresh(event)
    AS-->>App: ID ngày lớp
    App-->>GV: Kết quả
```

- Bản bàn giao chỉ dùng dữ liệu đã biết tại mốc bàn giao. Lượt đón ghi sau mốc không làm đổi bản này.
- Dòng đã có chỉ được cập nhật khi nhãn bàn giao khác nhãn tại mốc.
- Sau `roster` lần hai, trẻ nào vẫn chưa có dòng chuyên cần thì được đánh giá và thêm dòng như trong vòng lặp. Sơ đồ lược bước này.

## HV-04. Duyệt điều chỉnh sau khóa

Phụ trách: TV1. Màn hình MH-09, lệnh `09/attendance_decide`. Sơ đồ thể hiện Template Method (`ApprovalWorkflow.decide`) và Observer nối hai phân hệ.

```mermaid
sequenceDiagram
    autonumber
    actor QL as Người duyệt
    participant App as Application
    box TV1
        participant AS as AttendanceService
        participant AA as AdjustmentApproval
        participant AR as AttendanceRepository
        participant AM as AttendanceMetric
    end
    participant EB as EventBus
    box TV2
        participant HR as HandoffRepository
        participant RF as ReportFreshness
        participant RR as ReportRepository
    end
    QL->>App: run_action("09", "attendance_decide", role, context, data)
    App->>AS: decide(actor, data)
    AS->>AA: decide(actor, record_id, decision, reason)
    AA->>AA: load(record_id)
    AA->>AR: adjustment(adjustment_id)
    AA->>AA: check_scope(actor, request)
    AA->>AA: creators(request)
    Note over AA: Người đề nghị tự duyệt: 403. Từ chối thiếu lý do hoặc đã quyết định: 409
    alt Duyệt
        AA->>AA: before_approve(actor, request)
        AA->>AA: AdjustmentReview.ensure_applicable(record, request, day_row)
        AA->>AA: save(actor, request, "Đã duyệt", reason)
        AA->>AR: decide_adjustment(adjustment_id, trang_thai)
        AA->>AA: after_decision(actor, request, approved)
        AA->>AS: evaluate(placement, day_row)
        AS->>HR: latest_trip(child, day, "Đón")
        AA->>AA: AdjustmentReview.ensure_same_result(current, requested)
        AA->>AR: update_record(record_id, ket_qua, phien + 1)
    else Từ chối
        AA->>AA: save(actor, request, "Từ chối", reason)
        AA->>AR: decide_adjustment(adjustment_id, trang_thai)
    end
    AS->>EB: publish(SourceDataChanged)
    EB->>RF: refresh(event)
    RF->>RR: snapshots()
    loop Mỗi ảnh chụp của phiên Đã duyệt
        RF->>RF: diff(snapshot)
        RF->>AM: calculate(start, end, class_code)
        opt Giá trị hoặc dòng nguồn đã đổi
            RF->>RR: update_version(version_id, "Cần cập nhật")
        end
    end
    AS-->>App: ID đề nghị
    App-->>QL: Kết quả
```

- Thứ tự các bước nằm trong lớp cha. `AdjustmentApproval` chỉ cài các bước móc.
- `ReportFreshness` của TV2 gọi `calculate` qua kiểu cha `ReportMetric`. Sơ đồ vẽ `AttendanceMetric` của TV1, là lớp chạy khi ảnh chụp có chỉ tiêu chuyên cần.
- Nhánh duyệt trong sơ đồ là loại "Đổi kết quả". Loại "Ghi đúng lớp" thay dòng cũ bằng một dòng mới ở lớp đích.

## HV-05. Hồ sơ tiếp nhận trẻ

Phụ trách: TV1. Trường `DOT_TIEP_NHAN.trang_thai`, màn hình MH-04.

```mermaid
stateDiagram-v2
    state "Nháp" as Nhap
    state "Chờ duyệt" as Cho
    state "Đã duyệt" as Duyet
    state "Từ chối" as TuChoi
    [*] --> Nhap: save_intake
    [*] --> Cho: submit_intake [đủ mục bắt buộc]
    Nhap --> Cho: submit_intake [đủ mục bắt buộc]
    Cho --> Duyet: decide_intake [khác người lập và người trình, đủ mục bắt buộc]
    Cho --> TuChoi: decide_intake [khác người lập và người trình, có lý do]
    Duyet --> [*]
    TuChoi --> [*]
    note left of Nhap: save_intake bổ sung hồ sơ,<br/>vẫn là Nháp
```

| Chuyển trạng thái bị cấm | Nơi chặn | Kết quả |
| --- | --- | --- |
| Quyết định hồ sơ còn Nháp | `ApprovalWorkflow.decide` so `status_field` với `pending_status` | 409, "Trạng thái đã đổi. Tải lại danh sách." |
| Trình khi thiếu giấy tờ | `ChildService.submit_intake`, `IntakeChecklist.complete` | 409, nêu các mục còn thiếu, hồ sơ vẫn là Nháp |
| Sửa hoặc trình lại khi Chờ duyệt | `ChildService._draft` | 409, "Chỉ hồ sơ nháp được bổ sung." |
| Từ chối không ghi lý do | `ApprovalWorkflow.reject_needs_reason` | 409, "Cần lý do từ chối." |
| Người lập hoặc người trình tự duyệt | `IntakeApproval.creators` | 403, "Người lập không được tự duyệt." |
| Quyết định lần hai | `ApprovalWorkflow.decide` | 409, "Trạng thái đã đổi. Tải lại danh sách." |

## HV-06. Phiên báo cáo bộ phận

Phụ trách: TV2. Trường `PHIEN_BAN_BAO_CAO.trang_thai`, màn hình MH-14. Mỗi vòng đời dưới đây là của **một phiên**. Lập phiên mới tạo một dòng khác, phiên cũ giữ nguyên trạng thái.

```mermaid
stateDiagram-v2
    state "Nháp" as Nhap
    state "Đã gửi" as Gui
    state "Đã duyệt" as Duyet
    state "Yêu cầu bổ sung" as BoSung
    state "Cần cập nhật" as CanCapNhat
    [*] --> Nhap: save_draft
    Nhap --> Gui: send [đúng người lập], khóa ảnh chụp
    Gui --> Duyet: decide [khác người lập]
    Gui --> BoSung: decide [khác người lập, có nội dung yêu cầu]
    Duyet --> CanCapNhat: SourceDataChanged [nguồn khác ảnh chụp]
    BoSung --> [*]: edit_draft tạo phiên mới
    Duyet --> [*]: edit_draft tạo phiên mới
    CanCapNhat --> [*]: edit_draft tạo phiên mới
    note left of Nhap: edit_draft sửa ghi chú,<br/>vẫn là Nháp
```

| Chuyển trạng thái bị cấm | Nơi chặn | Kết quả |
| --- | --- | --- |
| Duyệt phiên Nháp, Đã duyệt hoặc Cần cập nhật | `ReportApproval.pending_status` | 409, "Chỉ duyệt phiên đã gửi." |
| Sửa khi Đã gửi | `ReportVersioning.next_step` | 409, "Phiên đang chờ duyệt." |
| Gửi lại phiên Đã gửi | `ReportVersioning.ensure_sendable` | 409, "Chỉ gửi bản nháp." |
| Yêu cầu bổ sung không có nội dung | `ApprovalWorkflow.reject_needs_reason` | 409, "Ghi yêu cầu bổ sung." |
| Sửa ảnh chụp đã lưu | Trigger `giu_ANH_CHUP_UPDATE`, `giu_ANH_CHUP_DELETE` | CSDL hủy câu lệnh |

## Điểm đặt breakpoint khi vấn đáp

| Sơ đồ | Đặt breakpoint tại | Call stack cần thấy, từ ngoài vào trong |
| --- | --- | --- |
| HV-01 | `AttendanceService.sync_after_trip` | `Application.run_action` → `HandoffService.record_trip` → `AttendanceService.sync_after_trip` |
| HV-01 | `HandoffRepository.absence_notice` | … → `sync_after_trip` → `_open_record` → `evaluate` → `HandoffRepository.absence_notice` |
| HV-02 | `AttendanceRepository.is_settled` | `run_action` → `BillingService.reconcile` → `AttendanceService.settled_record` → `is_settled` |
| HV-03 | `HandoffRepository.arrival_known_at` | `run_action` → `AttendanceService.lock` → `capture_handover` → `arrival_known_at` |
| HV-04 | `ReportFreshness.refresh` | `run_action` → `AttendanceService.decide` → `EventBus.publish` → `refresh` |

Python 3.11 hiện thêm một khung `<listcomp>` giữa `reconcile` và `settled_record` ở HV-02.
