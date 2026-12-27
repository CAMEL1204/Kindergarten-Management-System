# Ma trận ca kiểm thử

Bảng này nối mỗi ca kiểm thử với người phụ trách, ca sử dụng, quy tắc nghiệp vụ và test tự động. Nguồn quy tắc là [docs/survey](../survey/README.md) và [các ca sử dụng](../analysis/README.md). Cách chạy từng bộ nằm ở [tests/README.md](../../tests/README.md).

## 1. Cách đọc

- Mã ca là `TC-<nhóm>-<số>`. Nhóm TK, DM, CH thuộc nền tảng. HS, XL, DD, SA, NS, PC, HP, DT, BC trùng tiền tố của quy tắc. LN là ca tích hợp và liên phân hệ.
- Cột Phụ trách ghi phân hệ sở hữu nghiệp vụ. Người phụ trách phải giải thích được đầu vào, kết quả và lý do chọn ca. Cột này không nói ai đã viết dòng mã. Tác giả thật xem bằng `git blame`.
- Minh chứng lấy từ `tests/unit/`, `tests/integration/` và hai tệp ở gốc `tests/`, nơi lịch sử Git có phần viết của cả hai thành viên. `tests/api/` và `tests/e2e/` đứng tên một người trong Git nên không dùng để tính số ca của từng thành viên.
- Giá trị trong bảng là giá trị trong test. Một số ca đơn vị dùng mốc giờ riêng, khác cấu hình mẫu của trường, để chứng minh mốc đến từ cấu hình.

| Kỹ thuật | Cách chọn ca |
| --- | --- |
| Phân vùng tương đương | Chia đầu vào thành nhóm được xử lý như nhau, mỗi nhóm lấy một đại diện |
| Phân tích biên | Lấy giá trị ngay trước, đúng và ngay sau mốc |
| Chuyển trạng thái | Kiểm tra bước chuyển được phép và bước bị chặn |
| Ngoại lệ | Sai quyền, thiếu dữ liệu, bên kia báo lỗi. Kiểm tra không ghi dở |

## 2. Ca đơn vị của TV1

| Mã ca | Phụ trách | UC, quy tắc | Kỹ thuật | Đầu vào và kết quả mong đợi | Test tự động |
| --- | --- | --- | --- | --- | --- |
| TC-TK-01 | TV1 | UC-01 | Phân tích biên | Mật khẩu 7 ký tự bị từ chối, 8 ký tự được băm và kiểm tra lại đúng | `test_length_boundary_and_round_trip` ở [test_tv1_platform.py](../../tests/unit/test_tv1_platform.py) |
| TC-TK-02 | TV1 | UC-01 | Chuyển trạng thái | Khóa tài khoản đang hoạt động rồi mở lại được. Mở tài khoản đang mở hoặc tự khóa chính mình bị từ chối | `test_account_state_transitions` ở [test_tv1_platform.py](../../tests/unit/test_tv1_platform.py) |
| TC-TK-03 | TV1 | UC-01 | Phân tích biên | Phiên 1 phút: ở giây 59,9 còn dùng được, đúng giây 60 thì hết hạn | `test_expiry_boundary` ở [test_tv1_platform.py](../../tests/unit/test_tv1_platform.py) |
| TC-TK-04 | TV1 | UC-01, QT-NS-03 | Phân vùng tương đương | Giả lập `StaffDirectory`: nhân sự `Đang làm` đăng nhập được, `Tạm nghỉ` và `Nghỉ` bị từ chối | `test_staff_on_leave_cannot_log_in` ở [test_tv1_platform.py](../../tests/unit/test_tv1_platform.py) |
| TC-DM-01 | TV1 | UC-02 | Ngoại lệ | Kế toán lập lịch nghỉ hoặc văn phòng lập biểu phí đều bị từ chối quyền | `test_who_may_create_catalog_entries` ở [test_tv1_platform.py](../../tests/unit/test_tv1_platform.py) |
| TC-DM-02 | TV1 | UC-02, QT-XL-01 | Phân tích biên | Trần 35: chỉ tiêu 0 và 35 hợp lệ, -1 và 36 bị từ chối | `test_class_target_cap` ở [test_tv1_platform.py](../../tests/unit/test_tv1_platform.py) |
| TC-CH-01 | TV1 | UC-03 | Phân vùng tương đương | Bộ mốc giờ đúng thứ tự được nhận. Bốn bộ sai thứ tự (chốt xế, đón, khóa ngày, trả) bị từ chối | `test_operating_config_time_order` ở [test_tv1_platform.py](../../tests/unit/test_tv1_platform.py) |
| TC-HS-01 | TV1 | UC-11, QT-HS-02 | Phân vùng tương đương | Trẻ mới đủ mã, tên, ngày sinh được nhận. Thiếu một trong ba thì từ chối. Trẻ cũ quay lại được ghi `Tái nhập` | `test_intake_new_child_needs_identity` ở [test_tv1_children_placement.py](../../tests/unit/test_tv1_children_placement.py) |
| TC-HS-02 | TV1 | UC-16, QT-HS-05 | Phân tích biên | Ủy quyền một ngày 12/10 lưu mốc kết thúc 13/10, đến hết 31/12 lưu 01/01. Ngày cuối trước ngày đầu bị từ chối | `test_standing_authorization_inclusive_end_stored_plus_one` ở [test_tv1_children_placement.py](../../tests/unit/test_tv1_children_placement.py) |
| TC-HS-03 | TV1 | UC-16, QT-HS-04 | Ngoại lệ | Giáo viên ghi lưu ý cho trẻ ngoài lớp được giao: từ chối quyền, không ghi dòng nào | `test_teacher_care_note_requires_child_in_assigned_class` ở [test_tv1_children_placement.py](../../tests/unit/test_tv1_children_placement.py) |
| TC-XL-01 | TV1 | UC-17, QT-XL-01 | Phân tích biên | Trần 35: lớp có 34 trẻ còn nhận được, 35 và 36 thì không | `test_class_capacity_boundary` ở [test_tv1_children_placement.py](../../tests/unit/test_tv1_children_placement.py) |
| TC-XL-02 | TV1 | UC-12, QT-XL-03 | Chuyển trạng thái | Khoảng học cũ kết thúc đúng ngày bắt đầu khoảng mới. Hai biến động cùng ngày bị từ chối | `test_timeline` ở [test_tv1_children_placement.py](../../tests/unit/test_tv1_children_placement.py) |
| TC-XL-03 | TV1 | UC-17, QT-XL-02 | Phân tích biên | Khoảng nghỉ 12/10 đến 14/10 không tính ngày cuối. Trẻ đổi lớp 15/10 thì từ ngày đó tính cho lớp mới | `test_holiday_range_is_end_exclusive_and_class_change` ở [test_tv1_children_placement.py](../../tests/unit/test_tv1_children_placement.py) |
| TC-DD-01 | TV1 | UC-13, QT-DT-06 | Phân tích biên | Mốc bàn giao 08:45: đến 08:44 không muộn, đến 08:45 là muộn | `test_present_late_and_morning_flag_boundaries` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |
| TC-DD-02 | TV1 | UC-13, QT-DD-02 | Phân vùng tương đương | Tám tổ hợp lượt đón, báo nghỉ, nghỉ dài ngày, kết luận: lượt đón thắng, báo nghỉ đơn lẻ vẫn là `Chờ xác minh` | `test_teacher_conclusion_order` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |
| TC-DD-03 | TV1 | UC-13, QT-DD-03 | Phân tích biên | Mốc khóa 09:00: lúc 08:59 còn sửa trực tiếp, đúng 09:00 thì không | `test_editable_until_lock_minute` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |
| TC-DD-04 | TV1 | UC-13, QT-DD-03 | Chuyển trạng thái | Ngày `Mở` khóa được từ 09:00. Khóa lúc 08:59 hoặc khóa ngày đã khóa bị từ chối | `test_lock_only_at_or_after_lock_time_and_once` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |
| TC-DD-05 | TV1 | UC-13, QT-DD-07 | Chuyển trạng thái | Kỳ 10/2026 là `Chưa khóa` lúc 08:59 ngày 30/10, thành `Đã khóa` đúng 09:00 | `test_state_flips_at_the_lock_hour_of_the_last_school_day` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |
| TC-DD-06 | TV1 | UC-14, QT-DD-03 | Ngoại lệ | Duyệt đề nghị lập trên phiên cũ hoặc khi ngày còn mở: từ chối | `test_adjustment_review_guards` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |
| TC-DD-07 | TV1 | UC-08, UC-13, QT-DD-05 | Chuyển trạng thái | Giả lập `TripQuery`: có lượt đón trước mốc khóa thì kết quả thành `Có mặt`, không sinh đề nghị | `test_before_lock_updates_record_directly` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |
| TC-DD-08 | TV1 | UC-14, QT-DD-05 | Chuyển trạng thái | Giả lập `TripQuery`: giáo viên ghi đón 09:05 sau khóa, `Chờ xác minh` thành `Có mặt`, bản bàn giao sáng giữ nguyên | `test_teacher_arrival_after_lock_updates_result_and_keeps_snapshot` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |
| TC-DD-09 | TV1 | UC-12, UC-13 | Ngoại lệ | Giả lập `TripQuery`: dòng chuyên cần đang thuộc lớp khác thì báo lỗi | `test_record_in_other_class_is_blocked` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |
| TC-SA-01 | TV1 | UC-15, QT-SA-04 | Phân tích biên | Chốt sáng 08:30: đón 08:30 có suất, 08:31 không. Hủy lượt đón đúng 08:30 thì mất suất, hủy 08:31 vẫn còn | `test_cutoff_presence` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |
| TC-SA-02 | TV1 | UC-15, QT-SA-03 | Phân tích biên | Bữa xế 15:00: về 15:00 không có suất, về 15:01 có suất | `test_early_leave_boundary` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |
| TC-SA-03 | TV1 | UC-15, QT-SA-04 | Phân vùng tương đương | Đề nghị 3 suất: bếp nhận 0 là `Từ chối`, 2 là `Xác nhận một phần`, 3 là `Đã xác nhận`, 4 bị từ chối | `test_counts_and_confirmations` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |
| TC-SA-04 | TV1 | UC-15, QT-SA-05 | Ngoại lệ | Nhận 23 trên 24 mà không ghi lý do, nhận nhiều hơn số giao, nhận khi chưa giao: từ chối | `test_handover` ở [test_tv1_attendance_meals.py](../../tests/unit/test_tv1_attendance_meals.py) |

## 3. Ca đơn vị của TV2

| Mã ca | Phụ trách | UC, quy tắc | Kỹ thuật | Đầu vào và kết quả mong đợi | Test tự động |
| --- | --- | --- | --- | --- | --- |
| TC-NS-01 | TV2 | UC-04, QT-NS-03 | Phân tích biên | Nghỉ đúng 5 ngày làm việc phải dùng đơn nghỉ ngắn, 6 ngày mới lập `Tạm nghỉ` | `test_temporary_leave_must_exceed_short_leave_limit` ở [test_tv2_staff_scheduling.py](../../tests/unit/test_tv2_staff_scheduling.py) |
| TC-NS-02 | TV2 | UC-04, QT-NS-03 | Chuyển trạng thái | `Tạm nghỉ` lưu đến 31/10: ngày 30/10 còn nghỉ, ngày 31/10 trở lại `Đang làm` | `test_leave_ends_on_its_end_date` ở [test_tv2_staff_scheduling.py](../../tests/unit/test_tv2_staff_scheduling.py) |
| TC-NS-03 | TV2 | UC-04, QT-NS-02 | Phân vùng tương đương | 11 loại bằng: cao đẳng và đại học sư phạm mầm non đạt. Trung cấp, ngành khác, thiếu đối chiếu, cấp sau ngày xét không đạt | `test_teaching_degree` ở [test_tv2_staff_scheduling.py](../../tests/unit/test_tv2_staff_scheduling.py) |
| TC-NS-04 | TV2 | UC-04, QT-NS-03 | Ngoại lệ | Người lập tự xác nhận biến động bị từ chối. Xác nhận lần hai cũng bị từ chối | `test_confirm_closes_previous_then_confirms` ở [test_tv2_staff_scheduling.py](../../tests/unit/test_tv2_staff_scheduling.py) |
| TC-PC-01 | TV2 | UC-05, QT-PC-06 | Phân tích biên | Đơn nghỉ 1 và 5 ngày làm việc hợp lệ. 0 ngày, 6 ngày và khoảng đảo ngược bị từ chối | `test_working_day_limits` ở [test_tv2_staff_scheduling.py](../../tests/unit/test_tv2_staff_scheduling.py) |
| TC-PC-02 | TV2 | UC-05, QT-PC-04 | Phân tích biên | Ca 07:00 đến 07:01 hợp lệ, 07:00 đến 07:00 bị từ chối | `test_time_order_boundary` ở [test_tv2_staff_scheduling.py](../../tests/unit/test_tv2_staff_scheduling.py) |
| TC-PC-03 | TV2 | UC-05, QT-PC-01 | Ngoại lệ | Giả lập `EnrollmentQuery`: lớp không hoạt động thì không lưu dòng phân công và không duyệt phương án | `test_ineligible_line_is_neither_saved_nor_approved` ở [test_tv2_staff_scheduling.py](../../tests/unit/test_tv2_staff_scheduling.py) |
| TC-PC-04 | TV2 | UC-05 | Chuyển trạng thái | Phương án `Chờ duyệt` bị trả lại phải có ý kiến, rồi về `Nháp` | `test_plan_return_needs_comment_and_goes_back_to_draft` ở [test_tv2_staff_scheduling.py](../../tests/unit/test_tv2_staff_scheduling.py) |
| TC-HP-01 | TV2 | UC-06, QT-HP-03 | Phân tích biên | Miễn giảm làm tròn nửa lên: 2,5 thành 3; 0,5 thành 1; 0,4 thành 0. Giảm 100% bằng đúng học phí | `test_percent_rounds_half_up` ở [test_tv2_finance.py](../../tests/unit/test_tv2_finance.py) |
| TC-HP-02 | TV2 | UC-06, QT-HP-06 | Phân vùng tương đương | Học phí đủ kỳ, một phần kỳ (18/20 ngày) và phần lẻ quanh nghìn đồng đều đúng số tính tay | `test_tuition_is_prorated_when_child_attends_part_of_period` ở [test_tv2_finance.py](../../tests/unit/test_tv2_finance.py) |
| TC-HP-03 | TV2 | UC-06, QT-HP-05 | Phân vùng tương đương | Quyết toán tiền ăn ra số âm, bằng không, dương. Còn ngày chưa có kết quả thì `Treo` | `test_reconciliation_pending_and_settlement_sign` ở [test_tv2_finance.py](../../tests/unit/test_tv2_finance.py) |
| TC-HP-04 | TV2 | UC-07 | Phân tích biên | Hạn nộp 10/10: trong ngày 10 chưa nhắc nợ, nhắc được từ 00:00 ngày 11. Còn nợ 1 đồng vẫn nhắc, 0 đồng thì không | `test_due_day_debt_and_publication_boundaries` ở [test_tv2_finance.py](../../tests/unit/test_tv2_finance.py) |
| TC-HP-05 | TV2 | UC-07, QT-HP-07 | Phân tích biên | Nợ 100 và 50: thu 150 trả vừa đủ, thu 151 còn dư 1. Khoản cũ được trả trước | `test_allocate_oldest_first_with_remainder` ở [test_tv2_finance.py](../../tests/unit/test_tv2_finance.py) |
| TC-HP-06 | TV2 | UC-07, QT-HP-07 | Chuyển trạng thái | Phát hành bảng mới tiêu dư có theo biên lai cũ nhất trước, đến khi hết nợ của bảng | `test_oldest_credit_first_within_the_published_bill` ở [test_tv2_finance.py](../../tests/unit/test_tv2_finance.py) |
| TC-HP-07 | TV2 | UC-06, QT-HP-03 | Phân vùng tương đương | Giả lập `EnrollmentQuery` và `CatalogQuery`: 3 ngày học, miễn 50% cho ra học phí 3.700.000, giảm 1.850.000, tiền ăn 90.000 | `test_bill_writes_charges_and_waiver_against_tuition` ở [test_tv2_finance.py](../../tests/unit/test_tv2_finance.py) |
| TC-HP-08 | TV2 | UC-06 | Ngoại lệ | Giả lập `EnrollmentQuery`: không có hồ sơ trẻ hoặc trẻ không có ngày học thì không lập bảng | `test_unknown_child_and_no_school_days` ở [test_tv2_finance.py](../../tests/unit/test_tv2_finance.py) |
| TC-DT-01 | TV2 | UC-09, QT-DT-03 | Phân tích biên | Đón 16:00 thì trả lúc 16:00 bị từ chối. Đón 15:59 thì trả 16:00 được nhận | `test_departure_basis` ở [test_tv2_handoff.py](../../tests/unit/test_tv2_handoff.py) |
| TC-DT-02 | TV2 | UC-09, QT-DT-04, QT-HS-05 | Phân tích biên | Giám hộ hiệu lực 01/10, hết hiệu lực 15/10: ngày 01 và 14 được nhận trẻ, ngày 30/9 và 15/10 thì không | `test_guardian_validity_window_is_end_exclusive` ở [test_tv2_handoff.py](../../tests/unit/test_tv2_handoff.py) |
| TC-DT-03 | TV2 | UC-08, UC-09, QT-DT-07 | Chuyển trạng thái | Hủy lượt đón thành `Đã hủy`. Hủy lượt trả thành `Chờ duyệt hủy`. Đã có lượt trả thì không hủy được lượt đón | `test_cancellation_flow` ở [test_tv2_handoff.py](../../tests/unit/test_tv2_handoff.py) |
| TC-DT-04 | TV2 | UC-08, QT-DT-03 | Phân tích biên | Đón theo nhóm nhận từ 1 đến 35 trẻ. Danh sách rỗng, 36 trẻ, mã trùng hoặc sai dạng bị từ chối | `test_list_size_and_format` ở [test_tv2_handoff.py](../../tests/unit/test_tv2_handoff.py) |
| TC-DT-05 | TV2 | UC-08, QT-DT-01 | Phân vùng tương đương | Giả lập `AttendanceRecorder`: một lượt đón gọi cập nhật chuyên cần đúng một lần | `test_arrival_syncs_attendance_once` ở [test_tv2_handoff.py](../../tests/unit/test_tv2_handoff.py) |
| TC-DT-06 | TV2 | UC-09, QT-DT-03 | Ngoại lệ | Giả lập `CustodyQuery`: nhóm 3 trẻ, trẻ thiếu người nhận bị chặn riêng, hai trẻ kia vẫn được trả | `test_group_departure_gives_each_child_its_own_recipient_and_time` ở [test_tv2_handoff.py](../../tests/unit/test_tv2_handoff.py) |
| TC-BC-01 | TV2 | UC-10, QT-BC-03 | Chuyển trạng thái | Sau `Yêu cầu bổ sung` hoặc `Đã duyệt` thì lập phiên mới. `Đã gửi` thì không sửa được | `test_next_step_by_last_status` ở [test_tv2_reports_export.py](../../tests/unit/test_tv2_reports_export.py) |
| TC-BC-02 | TV2 | UC-10, QT-BC-06 | Phân tích biên | Hạn 05/11: gửi ngày 05 đúng hạn, ngày 06 trễ hạn | `test_late_flag_boundary` ở [test_tv2_reports_export.py](../../tests/unit/test_tv2_reports_export.py) |
| TC-BC-03 | TV2 | UC-10, QT-BC-02 | Ngoại lệ | Văn phòng lập báo cáo thu, giáo viên lập báo cáo toàn trường: từ chối quyền | `test_scope_by_department` ở [test_tv2_reports_export.py](../../tests/unit/test_tv2_reports_export.py) |

## 4. Ca tích hợp và liên phân hệ

| Mã ca | Phụ trách | UC, quy tắc | Kỹ thuật | Đầu vào và kết quả mong đợi | Test tự động |
| --- | --- | --- | --- | --- | --- |
| TC-LN-01 | TV1 | UC-01 | Phân vùng tương đương | Mọi cặp vai trò và màn hình khớp bảng quyền, cặp ngoài bảng bị từ chối | `test_every_role_on_every_screen` ở [test_tv1_integration.py](../../tests/integration/test_tv1_integration.py) |
| TC-LN-02 | TV1 | UC-10, UC-17 | Ngoại lệ | Báo cáo (TV2) lỗi khi TV1 duyệt xếp lớp: quyết định xếp lớp cũng không được lưu | `test_placement_decision_rolls_back_when_report_listener_fails` ở [test_tv1_integration.py](../../tests/integration/test_tv1_integration.py) |
| TC-LN-03 | TV1 | UC-02, QT-XL-01 | Phân tích biên | Lập lớp qua thao tác thật với chỉ tiêu đúng trần và vượt trần | `test_class_target_boundary_through_action` ở [test_tv1_integration.py](../../tests/integration/test_tv1_integration.py) |
| TC-LN-04 | TV1 | UC-08, UC-13, UC-17 | Chuyển trạng thái | Xếp lớp hồi tố giữ lượt đón và thay dòng chuyên cần sang lớp đúng | `test_retro_placement_retains_arrival_and_replaces_attendance` ở [test_regression_flows.py](../../tests/integration/test_regression_flows.py) |
| TC-LN-05 | TV2 | UC-08, UC-13 | Ngoại lệ | Chuyên cần (TV1) lỗi khi TV2 ghi lượt đón: lượt đón và ngày lớp đều không được lưu | `test_trip_rolls_back_when_attendance_contract_fails` ở [test_tv2_integration.py](../../tests/integration/test_tv2_integration.py) |
| TC-LN-06 | TV2 | UC-07, UC-10 | Ngoại lệ | Báo cáo lỗi khi thu tiền: biên lai, phân bổ, dư có đều không còn | `test_payment_rolls_back_when_report_listener_fails` ở [test_tv2_integration.py](../../tests/integration/test_tv2_integration.py) |
| TC-LN-07 | TV2 | UC-10 | Phân vùng tương đương | Số sĩ số trong báo cáo bằng số đếm thẳng từ dữ liệu xếp lớp | `test_class_size_report_equals_direct_count` ở [test_tv2_integration.py](../../tests/integration/test_tv2_integration.py) |
| TC-LN-08 | TV2 | UC-10, QT-BC-05 | Chuyển trạng thái | Tổng hợp toàn trường chỉ hiện phiên đã duyệt mới nhất | `test_school_summary_shows_only_latest_approved_version` ở [test_tv2_integration.py](../../tests/integration/test_tv2_integration.py) |
| TC-LN-09 | TV1, TV2 | UC-02, UC-06 | Phân tích biên | Hợp đồng `FeeUsageQuery`: kỳ đã tạm thu tiền ăn được tính theo khoảng có ngày cuối không bao gồm | `test_prepaid_periods_uses_half_open_ranges` ở [test_cross_contracts.py](../../tests/integration/test_cross_contracts.py) |
| TC-LN-10 | TV1, TV2 | UC-02, UC-05, QT-PC-01 | Phân tích biên | Hợp đồng `TeachingScope`: lớp còn phân công thì chưa ngừng được trước ngày kết thúc phân công | `test_class_assigned_counts_drafts_only_without_a_date` ở [test_cross_contracts.py](../../tests/integration/test_cross_contracts.py) |

## 5. Đối chiếu yêu cầu

| Yêu cầu | TV1 | TV2 |
| --- | --- | --- |
| Ca đơn vị (từ 9 mỗi người) | 26 | 25 |
| Phân vùng tương đương | 5 | 5 |
| Phân tích biên | 10 | 10 |
| Chuyển trạng thái | 6 | 5 |
| Ngoại lệ | 5 | 5 |
| Ca giả lập phân hệ kia (từ 2 mỗi người) | 4: TC-TK-04, TC-DD-07, TC-DD-08, TC-DD-09 | 5: TC-PC-03, TC-HP-07, TC-HP-08, TC-DT-05, TC-DT-06 |

Ca giả lập dùng `create_autospec` hoặc `Mock` thay cho hợp đồng trong [contracts.py](../../src/shared/contracts.py). Nhờ đó phân hệ này kiểm tra được khi phân hệ kia chưa chạy.

## 6. Chạy lại

```powershell
python -X utf8 -m pytest tests -q -p no:cacheprovider
```

[test_test_matrix.py](../../tests/test_test_matrix.py) đọc bảng này. Nó báo lỗi khi một test không còn tồn tại, khi mã UC hoặc quy tắc không có trong tài liệu, hoặc khi số ca ở mục 5 sai.
