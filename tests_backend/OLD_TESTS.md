# Rà từng test cũ trong `tests_api/`

Đã đọc 362 hàm test. Giữ 146, loại 216. Tệp cũ được để nguyên, chưa xóa.

Điều kiện giữ: mong đợi có căn cứ ngoài mã nguồn, chỉ nhận đúng một kết quả, không dựa vào hành vi đã xác định là lỗi, chạy độc lập và đang đạt.

Chạy riêng phần được giữ:

```powershell
python -X utf8 -m pytest "@tests_backend/old_kept.txt" -p no:cacheprovider -q
```


## test_00_smoke.py

| Test | Kết luận | Lý do |
| --- | --- | --- |
| `test_health_ok` | Giữ |  |
| `test_login_known_password` | Giữ |  |
| `test_db_is_isolated_between_tests_a` | Giữ |  |
| `test_db_is_isolated_between_tests_b` | Giữ |  |

## test_01_http_boundary.py

| Test | Kết luận | Lý do |
| --- | --- | --- |
| `test_unknown_get_path_is_404` | Giữ |  |
| `test_post_on_get_only_route_is_404` | Loại | Mong đợi 404 chép từ hành vi mã; chuẩn HTTP là 405, tài liệu không quy định. |
| `test_get_on_post_only_route_is_404` | Loại | Mong đợi 404 chép từ hành vi mã; chuẩn HTTP là 405, tài liệu không quy định. |
| `test_unsupported_methods_rejected_without_change` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_head_options_on_api_do_not_crash` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_health_has_security_headers` | Giữ |  |
| `test_screen_id_accepts_mh_prefix_and_case` | Loại | Chấp nhận hai giá trị `screen` khác nhau. |
| `test_screen_out_of_range_is_404` | Giữ |  |
| `test_foreign_host_header_is_403` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_local_host_header_allowed` | Giữ |  |
| `test_missing_host_header_is_rejected` | Giữ |  |
| `test_foreign_origin_rejected_on_get_and_post` | Giữ |  |
| `test_same_origin_allowed` | Giữ |  |
| `test_origin_forged_request_does_not_change_data` | Giữ |  |
| `test_wrong_content_type_is_415` | Giữ |  |
| `test_json_content_type_variants_accepted` | Giữ |  |
| `test_malformed_json_is_400` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_non_object_json_body_is_400` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_deeply_nested_json_does_not_crash_server` | Giữ |  |
| `test_deeply_nested_object_json` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_body_size_limit_boundary` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_zero_content_length_is_400` | Giữ |  |
| `test_bad_content_length_never_500` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_content_length_shorter_than_body_is_400_or_401` | Giữ |  |
| `test_duplicate_json_keys_last_wins_and_no_crash` | Giữ |  |
| `test_unicode_and_emoji_payload` | Giữ |  |
| `test_extra_unknown_json_fields_ignored` | Giữ |  |
| `test_invalid_business_date_or_time_rejected` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_blank_query_values_fall_back_to_business_defaults` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_valid_extreme_business_dates_accepted` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_valid_business_time_boundaries` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_invalid_group_param_is_400` | Giữ |  |
| `test_unknown_or_huge_group_not_500` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_too_many_query_fields_is_400` | Giữ |  |
| `test_duplicate_query_param_last_wins` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_invalid_status_filter_on_screen_04` | Giữ |  |
| `test_static_path_traversal_does_not_leak` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_favicon_is_204` | Giữ |  |
| `test_static_root_serves_index` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_error_responses_hide_internals` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_all_error_bodies_are_json_with_error_key` | Giữ |  |
| `test_business_date_param_defaults_to_config_day` | Giữ |  |

## test_02_auth.py

| Test | Kết luận | Lý do |
| --- | --- | --- |
| `test_protected_get_without_token_is_401` | Giữ |  |
| `test_action_without_token_is_401_and_changes_nothing` | Giữ |  |
| `test_import_without_token_is_401` | Loại | Gọi mẫu nhập `intake` không tồn tại (đúng là `intakes`), nên không kiểm được đường nhập thật. |
| `test_garbage_token_is_401` | Giữ |  |
| `test_public_endpoints_work_without_token_in_strict_mode` | Giữ |  |
| `test_demo_with_token_lists_only_own_roles` | Giữ |  |
| `test_demo_with_bad_token_is_401` | Giữ |  |
| `test_role_header_alone_never_grants_access_in_strict_mode` | Giữ |  |
| `test_demo_role_header_mode_works_without_token` | Loại | Chỉ đúng khi bật chế độ demo `allow_role_header`; cấu hình thật phải trả 401. |
| `test_default_config_disables_role_header` | Giữ |  |
| `test_token_works_with_own_default_role` | Giữ |  |
| `test_token_cannot_assume_another_accounts_role` | Giữ |  |
| `test_token_with_unknown_role_is_403` | Giữ |  |
| `test_every_account_logs_in_and_sees_its_own_role` | Giữ |  |
| `test_login_success_response_shape` | Giữ |  |
| `test_login_tokens_are_unique_and_independent` | Giữ |  |
| `test_login_failure_is_401_with_generic_message` | Giữ |  |
| `test_login_does_not_reveal_whether_user_exists` | Giữ |  |
| `test_login_username_is_trimmed` | Giữ |  |
| `test_login_with_missing_or_wrong_type_fields_is_400_or_401` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_login_locked_account_is_rejected_and_no_token` | Giữ |  |
| `test_locking_account_kills_existing_sessions` | Giữ |  |
| `test_unlocked_account_can_login_again` | Giữ |  |
| `test_login_does_not_write_database` | Giữ |  |
| `test_password_stored_as_scrypt_hash_not_plaintext` | Giữ |  |
| `test_same_password_has_different_salts` | Giữ |  |
| `test_session_expires_exactly_at_lifetime` | Giữ |  |
| `test_change_password_requires_token` | Giữ |  |
| `test_change_password_role_header_is_not_enough` | Giữ |  |
| `test_change_password_full_flow` | Giữ |  |
| `test_change_password_wrong_current_is_400_and_no_change` | Giữ |  |
| `test_change_password_length_boundary` | Loại | Coi mật khẩu gồm 8 dấu cách là hợp lệ, không có căn cứ trong tài liệu. |
| `test_change_password_same_as_current_rejected` | Giữ |  |
| `test_change_password_current_wrong_type` | Giữ |  |
| `test_change_password_missing_fields` | Giữ |  |
| `test_very_long_password_is_handled_quickly` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_change_password_of_one_user_does_not_affect_another` | Giữ |  |
| `test_old_password_rejected_after_change_and_locked_account_cannot_change` | Giữ |  |
| `test_forgot_known_and_unknown_look_identical_except_demo_otp` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_forgot_demo_otp_is_shown_only_when_enabled` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_forgot_invalid_identifier_is_400` | Giữ |  |
| `test_forgot_accepts_equivalent_identifiers_and_issues_otp` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_reset_full_flow_and_otp_single_use` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_reset_by_phone_after_forgot_by_email` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_reset_otp_format_is_400` | Giữ |  |
| `test_reset_without_forgot_is_409` | Giữ |  |
| `test_reset_unknown_account_looks_like_no_code` | Giữ |  |
| `test_otp_attempts_boundary_four_wrong_then_correct_succeeds` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_otp_burned_after_five_wrong_attempts` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_new_otp_invalidates_previous` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_otp_expires_exactly_at_limit` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_otp_of_one_account_does_not_work_for_another` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_reset_short_new_password_is_400_and_keeps_otp_usable` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_reset_invalid_new_password` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_locked_account_cannot_get_or_use_otp` | Giữ |  |
| `test_locking_account_discards_pending_otp` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_duplicate_contact_between_accounts_gives_no_otp` | Loại | Lấy mã OTP từ phản hồi của máy chủ, chính là lỗi H3. |
| `test_failed_reset_never_changes_any_password` | Giữ |  |
| `test_account_ids_match_expected` | Giữ |  |

## test_03_rbac_matrix.py

| Test | Kết luận | Lý do |
| --- | --- | --- |
| `test_screen_access_matrix` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_screen_denied_for_missing_or_unknown_role` | Loại | Chỉ đúng khi bật chế độ demo `allow_role_header`; cấu hình thật phải trả 401. |
| `test_business_invariant_roles_cannot_open_screen` | Giữ |  |
| `test_screen_response_actions_match_catalog_for_each_role` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_granted_role_denied_before_grant_starts` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_granted_role_allowed_from_grant_start_minute` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_granted_role_boundary_just_before_start` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_demo_roles_hide_inactive_granted_roles` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_revoked_grant_removes_role_immediately` | Giữ |  |
| `test_grant_end_date_is_inclusive_and_expires_next_day` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_action_role_matrix` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_action_unknown_or_missing_role_is_403` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_action_by_granted_role_denied_before_grant` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_unknown_action_is_404` | Giữ |  |
| `test_action_catalog_has_no_duplicate_and_is_nonempty` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_action_path_accepts_mh_prefix_with_same_permissions` | Giữ |  |
| `test_inbox_only_lists_screens_role_may_open` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_inbox_requires_a_valid_role` | Loại | Chỉ đúng khi bật chế độ demo `allow_role_header`; cấu hình thật phải trả 401. |
| `test_inbox_export_formats` | Giữ |  |
| `test_inbox_export_bad_format_is_400` | Giữ |  |

## test_04_validation.py

| Test | Kết luận | Lý do |
| --- | --- | --- |
| `test_required_field_missing_blank_or_null` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_bad_values_rejected_with_field_name` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_valid_boundary_values_pass_type_validation` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_optional_fields_may_be_omitted_or_null` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_unknown_extra_fields_are_ignored_and_body_must_be_object` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_no_server_error_with_valid_typed_but_arbitrary_ids` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_failed_action_is_atomic` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_injection_in_text_field_is_stored_inertly_or_rejected` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |

## test_05_money.py

| Test | Kết luận | Lý do |
| --- | --- | --- |
| `test_seed_money_baseline_is_as_documented` | Giữ |  |
| `test_receipt_partial_payment_updates_response_and_database` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_exact_open_debt_leaves_no_credit` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_one_dong_over_debt_becomes_credit_of_one` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_one_dong_under_debt_leaves_one_owed_on_last_charge` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_amount_boundaries` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_max_amount_credit_arithmetic_is_exact` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_duplicate_number_rejected_without_side_effects` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_number_may_not_reuse_seed_number` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_number_boundaries` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_transfer_without_reconciliation_is_rejected` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_bad_payment_method_is_400` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_for_unknown_child_never_creates_record` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_before_bill_is_published_goes_to_credit_not_future_bill` | Giữ |  |
| `test_receipt_allocates_older_charge_first` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_for_other_child_never_touches_this_childs_debt` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_conserves_money_over_many_receipts` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_failure_is_atomic` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_concurrent_same_number_exactly_one_wins` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_concurrent_never_overallocates_debt` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_listed_on_screen_13_and_exportable` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_credit_offsets_later_charge` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_credit_amount_boundary_against_balance` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_credit_cannot_be_used_beyond_balance_across_two_charges` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_credit_cannot_pay_another_childs_charge` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_credit_cannot_exceed_target_charge_outstanding` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_credit_cannot_pay_charge_of_unpublished_bill` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_credit_cannot_pay_fully_paid_charge` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_credit_with_unknown_references` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_credit_same_pair_twice_is_rejected_cleanly` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_charge_reduction_on_paid_charge_releases_money_to_receipt_balance` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_charge_reduction_boundary_against_amount_after_offset` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_charge_increase_voucher_raises_receivable` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_two_reductions_together_cannot_exceed_charge` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_voucher_for_another_childs_charge_is_rejected` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_voucher_decide_twice_and_reject_rules` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_voucher_approved_twice_applies_once` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_voucher_decide_unknown_id_is_404` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_voucher_decision_by_deputy_allowed_and_recorded` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_voucher_submit_invalid_combinations_rejected_without_record` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_correction_down_releases_allocation` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_correction_cannot_release_more_than_allocated` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_receipt_correction_up_allocates_to_open_debt` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_credit_refund_requires_withdrawal_decision` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_credit_refund_for_withdrawn_child_and_balance_boundary` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_voucher_on_unpublished_charge_cannot_be_approved` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_period_create_and_end_date_is_stored_exclusive` | Giữ |  |
| `test_period_overlap_boundaries` | Giữ |  |
| `test_period_duplicate_code_rejected` | Giữ |  |
| `test_period_edit_used_period_only_allows_due_date` | Giữ |  |
| `test_period_close_rules` | Giữ |  |
| `test_bill_create_unknown_child_and_unknown_period` | Giữ |  |
| `test_bill_duplicate_for_same_child_and_period_rejected` | Giữ |  |
| `test_bill_in_closed_period_rejected` | Giữ |  |
| `test_bill_lifecycle_and_wrong_order` | Giữ |  |
| `test_published_bill_lets_receipt_allocate_exact_amounts` | Giữ |  |
| `test_bill_actions_on_unknown_bill_are_404` | Giữ |  |
| `test_approved_bill_cannot_be_submitted_again` | Giữ |  |
| `test_period_with_draft_bill_cannot_be_closed` | Giữ |  |
| `test_reconcile_requires_draft_bill_of_later_period` | Giữ |  |

## test_06_personal_data.py

| Test | Kết luận | Lý do |
| --- | --- | --- |
| `test_cccd_reveal_for_granted_teacher_on_the_trip_day` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_cccd_reveal_for_duty_staff_with_grant` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_cccd_reveal_denied_for_everyone_else` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_cccd_reveal_only_on_the_day_of_the_trip` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_cccd_reveal_without_valid_role_or_token` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_cccd_reveal_revoked_grant_is_denied` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_cccd_reveal_other_class_grant_does_not_apply` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_cccd_reveal_bad_ids` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_cccd_reveal_is_read_only` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_full_cccd_never_present_on_screen_08` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_cccd_never_in_screen_08_exports` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_teacher_cannot_open_other_class_via_group_param` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_teacher_group_list_contains_only_assigned_class` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_teacher_children_list_contains_only_own_class` | Giữ |  |
| `test_teacher_cannot_see_guardian_contacts_of_other_classes` | Loại | Có khẳng định luôn đúng (`len(gv) < len(vp) + 100`). |
| `test_teacher_never_sees_guardian_identity_numbers` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_teacher_cannot_export_personal_data_tables` | Giữ |  |
| `test_teacher_allowed_export_is_limited_to_own_class` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_teacher_export_other_class_via_group_param_is_denied` | Giữ |  |
| `test_teacher_cannot_write_care_note_for_child_of_other_class` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_teacher_class_actions_on_foreign_class_are_403` | Giữ |  |
| `test_teacher_cannot_record_trip_or_absence_for_child_of_other_class` | Giữ |  |
| `test_no_screen_leaks_password_hashes` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_no_export_leaks_password_hashes` | Loại | Tìm chuỗi băm trong tệp xlsx đã nén nên không bao giờ thấy; bảng `logs` không tồn tại nên bị bỏ qua. |
| `test_accounts_panel_never_lists_hash_columns` | Giữ |  |
| `test_create_account_and_login_with_it` | Loại | Mong đợi tạo được tài khoản cho nhân sự chưa xác nhận (GV04), trái UC-01 bước 1. |
| `test_create_account_password_boundary` | Loại | Mong đợi tạo được tài khoản cho nhân sự chưa xác nhận (GV04), trái UC-01 bước 1. |
| `test_create_account_duplicate_username_and_duplicate_staff` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_create_account_invalid_base_role` | Loại | Mong đợi tạo được tài khoản cho nhân sự chưa xác nhận (GV04), trái UC-01 bước 1. |
| `test_cannot_lock_own_account_and_state_transitions` | Loại | Có khẳng định luôn đúng (`log == [] or len(log) >= 1`). |
| `test_locked_account_cannot_be_used_via_role_header_either` | Loại | Chỉ đúng khi bật chế độ demo `allow_role_header`; cấu hình thật phải trả 401. |
| `test_set_password_by_admin_replaces_hash_and_closes_sessions` | Giữ |  |
| `test_grant_rules` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_revoke_unknown_and_twice` | Giữ |  |
| `test_deputy_and_other_roles_cannot_manage_accounts` | Giữ |  |

## test_07_domain.py

| Test | Kết luận | Lý do |
| --- | --- | --- |
| `test_class_a_roster_matches_assumption` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_arrival_records_trip_and_attendance_consistently` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_late_arrival_flag_boundary_at_0830` | Loại | Khẳng định đến 08:30 không muộn, trái QT-DT-06; đồng thời dùng `?time=`. |
| `test_morning_snapshot_flag_boundary_at_0745` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_trip_hour_cannot_be_after_recording_time` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_trip_kind_is_validated` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_duplicate_arrival_is_rejected_and_keeps_first` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_departure_rules` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_departure_must_be_strictly_after_arrival_with_a_clean_domain_error` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_departure_by_standing_authorization_end_date_is_inclusive` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_departure_before_authorization_starts_is_rejected` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_trip_for_unknown_or_unplaced_child` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_trip_on_weekend_is_rejected_or_harmless` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_cancel_arrival_and_departure_workflow` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_group_arrival_records_each_child_and_reports_per_child_errors` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_group_arrival_bad_lists_rejected_without_change` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_group_arrival_unicode_digit_list_is_rejected` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_group_arrival_size_limit_boundary` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_group_arrival_children_of_other_class_get_row_errors_and_no_record` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_absence_create_and_dates_are_stored_exclusive` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_absence_date_order_boundary` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_absence_overlap_boundaries` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_absence_required_fields` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_absence_cancel_rules_and_effect_on_attendance` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_pickup_full_flow_and_departure_by_request` | Loại | Tên nói đủ luồng nhưng dừng ở bước xác minh và chấp nhận cả 200 lẫn 400. |
| `test_pickup_request_validation_and_duplicates` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_pickup_request_for_other_class_trip_denied` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_lock_day_time_boundary` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_lock_twice_and_state` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_lock_unknown_class_and_wrong_class` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_teacher_arrival_after_lock_updates_result_but_keeps_morning_snapshot` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_non_teacher_roles_cannot_record_arrival_after_lock` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_lock_preserves_present_result_for_arrived_children` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_short_leave_working_day_boundaries` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_short_leave_limit_follows_configuration` | Giữ |  |
| `test_overlapping_leave_of_same_teacher_is_rejected` | Giữ |  |
| `test_leave_decision_rules` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_non_teacher_cannot_submit_leave_and_gv_without_staff_ok` | Giữ |  |
| `test_placement_change_validation` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_placement_capacity_boundary_follows_configuration` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_placement_self_approval_and_double_decision` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_two_approved_changes_on_same_day_rejected` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_placement_decide_unknown_id` | Giữ |  |

## test_08_config_waiver.py

| Test | Kết luận | Lý do |
| --- | --- | --- |
| `test_configure_new_revision_closes_previous_and_records_approver` | Giữ |  |
| `test_configure_time_order_boundaries` | Loại | Nhiều ca chép thứ tự mốc từ điều kiện trong mã (chốt trưa, chốt xế), UC-03 không quy định. |
| `test_configure_format_errors` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_configure_start_in_the_past_is_moved_after_last_recorded_school_day` | Giữ |  |
| `test_configure_start_date_moves_after_recorded_school_days` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_deputy_may_configure` | Giữ |  |
| `test_configure_confirmation_value_is_validated` | Giữ |  |
| `test_waiver_submit_validation` | Giữ |  |
| `test_waiver_decision_flow` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_percent_waiver_reduces_tuition_exactly` | Giữ |  |
| `test_pending_or_rejected_waiver_does_not_apply` | Giữ |  |
| `test_fixed_amount_waiver_larger_than_charge_is_capped_at_charge` | Giữ |  |
| `test_stacked_waivers_never_make_charge_negative` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_waiver_outside_period_range_does_not_apply` | Giữ |  |
| `test_waiver_end_period_is_inclusive` | Giữ |  |
| `test_waiver_only_applies_to_its_child_and_charge_type` | Giữ |  |
| `test_revoked_waiver_stops_applying_to_new_bills` | Giữ |  |
| `test_catalog_entry_creation_permissions_by_kind` | Giữ |  |
| `test_catalog_duplicate_code_and_end_before_start` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_fee_gia_tri_must_be_number_like` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |

## test_09_export_import.py

| Test | Kết luận | Lý do |
| --- | --- | --- |
| `test_every_exportable_panel_exports_as_csv_and_xlsx` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_export_with_unknown_panel_or_format_fails_cleanly` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_export_denied_roles_get_403_and_no_file` | Giữ |  |
| `test_export_receipt_parameter_validation` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_export_receipt_filter_returns_only_that_receipt` | Giữ |  |
| `test_export_facet_filters_rows_and_rejects_unknown_facets` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_export_report_version_validation` | Giữ |  |
| `test_csv_export_neutralises_spreadsheet_formulas` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_xlsx_export_escapes_markup_and_control_characters` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_export_filename_is_ascii_safe_header` | Giữ |  |
| `test_money_columns_exported_as_numbers_in_xlsx` | Giữ |  |
| `test_import_templates_for_every_kind_and_format` | Giữ |  |
| `test_import_template_denied_for_other_roles` | Giữ |  |
| `test_import_template_unknown_kind_or_screen` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_import_template_bad_format_is_400` | Giữ |  |
| `test_import_preview_then_commit_saves_rows` | Giữ |  |
| `test_import_commit_requires_matching_preview` | Giữ |  |
| `test_import_preview_token_not_valid_for_another_role_or_changed_data` | Giữ |  |
| `test_import_commit_with_one_bad_row_saves_nothing` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_import_error_rows_name_the_column_and_row` | Giữ |  |
| `test_import_wrong_file_type_is_400` | Giữ |  |
| `test_import_malformed_payload_is_400` | Giữ |  |
| `test_import_empty_or_garbage_csv_is_400_without_change` | Giữ |  |
| `test_import_header_rules` | Giữ |  |
| `test_import_semicolon_delimiter_and_bom_accepted` | Giữ |  |
| `test_import_row_count_boundary_500_and_501` | Giữ |  |
| `test_import_file_size_boundary_one_mib` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_import_request_body_over_upload_limit_is_rejected` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_import_xlsx_valid_and_commit` | Giữ |  |
| `test_import_xlsx_hostile_inputs_are_rejected_cleanly` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_import_denied_roles_cannot_preview_or_commit` | Giữ |  |
| `test_import_duplicate_rows_inside_file_are_reported` | Giữ |  |
| `test_import_commit_twice_does_not_duplicate` | Loại | Chấp nhận cả trường hợp ghi trùng (`in (count, count + 2)`), trái với tên test. |

## test_10_staff_reports.py

| Test | Kết luận | Lý do |
| --- | --- | --- |
| `test_add_staff_stores_record_and_no_account` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_add_staff_duplicate_code_or_id_number_rejected` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_staff_birth_date_boundaries` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_staff_email_validation` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_staff_edit_requires_basis_and_keeps_history` | Loại | Giá trị mong đợi sinh ra từ `src/`, mã sai thì test cũng sai theo. |
| `test_staff_credential_and_paper_date_rules` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_temporary_leave_vs_short_leave_boundary` | Giữ |  |
| `test_staff_change_statuses_and_unknown_staff` | Loại | Chấp nhận nhiều mã trạng thái (`in (...)`, `< 500`, `!=`), không bắt được lỗi trả sai mã. |
| `test_staff_change_confirmation_flow` | Giữ |  |
| `test_confirmed_leave_removes_teaching_scope_of_that_teacher` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_confirmed_long_leave_is_flagged_for_account_follow_up` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_short_leave_approval_does_not_lock_account` | Giữ |  |
| `test_periodic_report_full_lifecycle` | Giữ |  |
| `test_report_duplicate_periodic_for_same_scope_is_rejected` | Giữ |  |
| `test_report_scope_by_department_and_class` | Giữ |  |
| `test_adhoc_report_requires_event_and_is_unique_per_event` | Giữ |  |
| `test_report_belongs_to_creator_and_unknown_ids` | Giữ |  |
| `test_report_send_flags_late_submission_after_deadline` | Giữ |  |
| `test_report_snapshot_value_matches_source_and_flags_stale_after_change` | Giữ |  |
| `test_report_cannot_be_approved_by_its_author` | Giữ |  |

## test_11_opening.py

| Test | Kết luận | Lý do |
| --- | --- | --- |
| `test_create_opening_copies_roster_and_creates_class` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_effective_date_after_business_day_and_inside_school_year` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_source_class_must_be_from_an_earlier_school_year` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_create_opening_without_source_has_empty_roster` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_other_homeroom_than_source_requires_reason` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_invalid_opening_fields_rejected_atomically` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_duplicate_opening_code_rejected` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_line_handling_rules` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_only_office_can_edit_lines_and_only_in_draft` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_submit_twice_and_capacity_boundary` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_child_no_longer_in_source_class_blocks_submission` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_decision_validation` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_cannot_decide_draft_or_unknown_or_without_permission` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_return_for_revision_needs_reason_and_goes_back_to_draft` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_opening_waits_for_homeroom_decision_then_activates_once` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_activation_keeps_previous_year_history_untouched` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_activation_with_mixed_line_kinds` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
| `test_opening_actions_denied_for_wrong_roles` | Loại | Chạy được nhờ `?date=`/`?time=` do người dùng gửi, chính là lỗi H3. Sửa lỗi này xong test sẽ sai. |
