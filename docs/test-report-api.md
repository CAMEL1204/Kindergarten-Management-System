# Báo cáo kiểm thử API backend

Kiểm thử ngày 23/12/2026, sửa lỗi ngày 24/12/2026. Nhánh `ui-ux`, gốc `8ed3ff8` cộng thay đổi chưa commit. Bước tái hiện và dòng mã ở mỗi lỗi là của bản trước khi sửa.

## 1. Kết luận

**Đạt tiêu chí phát hành về mức lỗi, với các giới hạn ở mục 8.** Đã sửa cả 6 lỗi Nghiêm trọng (L01–L06), cả 9 lỗi Cao (L07–L15), cả 19 lỗi Trung bình (L16–L34) và cả 5 lỗi Thấp (L35–L39). Cả 39 lỗi tìm thấy đều đã sửa, đúng tiêu chí trong [kế hoạch](test-plan-api.md). Còn các phần chưa kiểm ở mục 8.

| Bộ test | Tổng | Đạt | Đỏ | Lỗi dựng | Bỏ qua | Thời gian |
|---|---|---|---|---|---|---|
| Bộ mới `tests_backend/`, trước khi sửa | 16.432 | 16.244 | 188 | 0 | 0 | 107 giây |
| Bộ mới `tests_backend/`, sau khi sửa L01–L06, L09, L13 | 16.490 | 16.423 | 67 | 0 | 0 | 154 giây |
| Bộ mới `tests_backend/`, sau khi sửa hết lỗi Cao và L32 | 16.698 | 16.654 | 44 | 0 | 0 | 183 giây |
| Bộ mới `tests_backend/`, sau khi sửa L20 | 16.734 | 16.691 | 43 | 0 | 0 | 234 giây (8 tiến trình, máy chạy thêm việc khác) |
| Bộ mới `tests_backend/`, sau khi sửa L16, L26 | 16.796 | 16.755 | 41 | 0 | 0 | 173 giây (11 tiến trình) |
| Bộ mới `tests_backend/`, sau khi sửa L18, L19 | 16.951 | 16.913 | 38 | 0 | 0 | 211 giây (9 tiến trình, chạy cùng việc khác) |
| Bộ mới `tests_backend/`, sau khi sửa L17 | 17.059 | 17.039 | 20 | 0 | 0 | 171 giây (9 tiến trình) |
| Bộ mới `tests_backend/`, sau khi sửa L23, L24, L29, L31 | 17.165 | 17.151 | 14 | 0 | 0 | 165 giây (chạy hai phần cùng lúc, mỗi phần 4 tiến trình) |
| Bộ mới `tests_backend/`, sau khi sửa L22, L27, L28 | 17.315 | 17.304 | 11 | 0 | 0 | 156 giây (11 tiến trình) |
| Bộ mới `tests_backend/`, sau khi sửa L21, L25, L30, L35–L39 | 17.487 | 17.485 | 2 | 0 | 0 | 270 giây (8 tiến trình, chạy cùng việc khác; một ca thêm sau, chạy riêng) |
| Bộ mới `tests_backend/`, sau khi sửa L33 | 17.771 | 17.770 | 1 | 0 | 0 | 205 giây (8 tiến trình, chạy cùng các bộ khác) |
| Bộ mới `tests_backend/`, sau khi sửa L34 | 17.986 | 17.986 | 0 | 0 | 0 | 187 giây (7 tiến trình, chạy cùng bộ khác) |
| Test cũ được giữ lại (146 hàm) | 404 | 404 | 0 | 0 | 0 | 64 giây |

188 ca đỏ ban đầu gom thành 39 lỗi. Đợt một: 121 ca chuyển xanh. Đợt hai: 23 ca nữa chuyển xanh. Đợt ba (L20): 1 ca. Đợt bốn (L16, L26): 2 ca. Đợt năm (L18, L19): 3 ca. Đợt sáu (L17): 18 ca. Đợt bảy (L23, L24, L29, L31): 6 ca. Đợt tám (L22, L27, L28): 3 ca. Đợt chín (L21, L25, L30, L35–L39): 9 ca. Đợt mười (L33): 1 ca. Đợt mười một (L34): 1 ca. Không đợt nào có ca chuyển đỏ. Không còn ca đỏ. Dòng mã gây ra từng lỗi và kết quả thử giả thuyết nằm ở [nguyên nhân gốc](root-cause-api.md). Mỗi ca đã được đối chiếu với tài liệu. Test viết sai thì đã sửa test. Không dùng `skip`, `xfail` và không nới khẳng định.

| Mức | Số lỗi tìm thấy | Số ca đỏ ban đầu | Còn lại | Nghĩa |
|---|---|---|---|---|
| Nghiêm trọng | 6 | 108 | 0 | Sai tiền, lộ dữ liệu, giao nhầm trẻ, chiếm tài khoản |
| Cao | 9 | 34 | 0 | Sai số liệu đã chốt, vượt quyền, hoặc nghiệp vụ bắt buộc không làm được |
| Trung bình | 19 | 40 | 0 | Sai quy tắc, còn cách xử lý khác hoặc phạm vi hẹp |
| Thấp | 5 | 6 | 0 | Thông báo, mã trạng thái, thiếu trường ít dùng |

Số ca lớn không có nghĩa là mọi ca nặng như nhau: 11.841 ca là kiểm tra đầu vào sinh tự động từ 433 trường, 2.168 ca là bảng quyền. Phần nghiệp vụ nằm ở `test_13` đến `test_31`.

## 2. Cách chạy lại

Chạy toàn bộ bộ mới:

```powershell
python -X utf8 tests_backend/run.py -n 11 -v
```

Chạy riêng các ca của một lỗi, thay tên tệp và tên hàm ở dòng **Test**:

```powershell
python -X utf8 tests_backend/run.py test_20_billing.py -v -k test_vi_du_trong_tai_lieu
```

Chạy phần test cũ được giữ:

```powershell
python -X utf8 -m pytest "@tests_backend/old_kept.txt" -p no:cacheprovider -q
```

Mỗi test dùng một bản CSDL tạm riêng và tự xóa. Bộ chạy so mã băm của `src/` và `database/` ở đầu và cuối phiên.

Quy ước trong các bước tái hiện: `NN/tên` là `POST /api/screens/NN/actions/tên`, gửi kèm `X-Session-Token`. Đồng hồ là ngày giờ nghiệp vụ của máy chủ. "Đồng hồ 14/10 10:00" nghĩa là đặt ngày giờ máy chủ, không phải gửi `?date=`.

## 3. Lỗi Nghiêm trọng

### L01. Quên mật khẩu trả luôn mã OTP cho người chưa đăng nhập (17 ca) · **Đã sửa**

- **Căn cứ:** quyết định H3 của nhóm; NFR bảo mật.
- **Tái hiện:** gọi tuyến quên mật khẩu với email hoặc số điện thoại của `bgh.lan`, không cần token.
- **Mong đợi:** phản hồi không chứa mã và giống nhau dù tài khoản có tồn tại hay không.
- **Thực tế:** 200, thân có `"otp_demo": "488253"`. Dùng mã này là đặt lại được mật khẩu, tức chiếm tài khoản Ban giám hiệu chỉ bằng một email. Email không tồn tại thì không có trường này, nên còn dò được tài khoản.
- **Gợi ý sửa:** `src/tv1/services/accounts.py:166`, `src/app.py:64`, `config/appsettings.json` (`demo.show_demo_otp: true`). Bỏ mã khỏi phản hồi, gửi qua email hoặc SMS. Nếu cần cho demo thì ghi mã ra nhật ký máy chủ và đặt mặc định là tắt.
- **Test:** `test_13_auth.py` `test_phan_hoi_quen_mat_khau_khong_duoc_chua_otp`, `test_quen_mat_khau_khong_cho_do_tai_khoan`.
- **Đã sửa 24/12/2026:** `AuthService.request_reset` không còn trả mã. Mã chỉ ghi ra cửa sổ máy chủ khi `demo.show_demo_otp` bật. Trang quên mật khẩu bỏ phần hiện mã. Commit đưa lỗi vào: `0eef2d6`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 18 ca đỏ lại. Test thêm: `test_32_fixes.py` `test_ma_otp_chi_nam_trong_nhat_ky_may_chu`.

### L02. Phía gọi tự chọn ngày giờ nghiệp vụ qua `?date=`, `?time=` (73 ca) · **Đã sửa**

- **Căn cứ:** quyết định H3; QT-DD-03, QT-DT-05, QT-SA mốc chốt suất, UC-10.
- **Tái hiện:** (a) đồng hồ 14/10 08:59, giáo viên gọi `09/lock?time=09:00`. (b) đồng hồ 14/10 20:00, giáo viên gọi `08/trip?time=17:00`. (c) kế toán gọi `13/receipt?date=2026-09-30`. (d) quyền của nhân sự trực hết hạn 12/10, mở màn hình 08 với `?date=2026-10-05`.
- **Mong đợi:** máy chủ dùng đồng hồ của mình. (a) 409, (b) 403, (c) ngày thu là ngày máy chủ, (d) 403.
- **Thực tế:** cả bốn trả 200. 60 trên 104 thao tác đổi kết quả hoặc ghi ngày bịa vào CSDL. Có thể khóa sớm, ghi lùi giờ, xóa cờ trễ hạn báo cáo, dùng lại quyền đã hết hạn.
- **Gợi ý sửa:** `src/app.py:134-135`, `:240`, `:327-328`; `src/presentation/http_server.py:154`. Lấy ngày giờ từ máy chủ. Nếu cần giả lập khi demo, đặt sau một cờ cấu hình mặc định tắt. Giao diện đang gửi hai tham số này nên phải sửa cùng.
- **Test:** `test_14_clock.py`, 10 hàm.
- **Đã sửa 24/12/2026:** `http_server.py` bỏ `date` và `time` khỏi tham số. Ngày giờ lấy từ cấu hình, hoặc từ `--day`, `--time` khi khởi động máy chủ. Nút đồng hồ trên giao diện chỉ còn xem. Commit đưa lỗi vào: `8210c89`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 74 ca đỏ lại. Test thêm: `test_32_fixes.py` hai hàm `test_dong_ho_dong_lenh_…`.

### L03. Giám hộ phụ được nhận trẻ (1 ca) · **Đã sửa**

- **Căn cứ:** QT-HS-05, QT-DT-04: chỉ giám hộ chính, người có ủy quyền còn hạn hoặc yêu cầu đã duyệt.
- **Tái hiện:** trẻ có thêm một giám hộ phụ, đã đón buổi sáng. Giáo viên gọi `08/trip` loại `Trả`, `giamHo` là ID giám hộ phụ.
- **Mong đợi:** 409.
- **Thực tế:** 200, ghi lượt trả.
- **Gợi ý sửa:** `src/tv2/domain/handoff.py:37` (`ensure_guardian`) mới kiểm trẻ và hiệu lực. Với lượt trả, kiểm thêm `row["chinh"]`.
- **Test:** `test_26_handoff.py` `test_giam_ho_phu_khong_duoc_nhan`.
- **Đã sửa 24/12/2026:** `TripRecord.ensure_recipient` từ chối giám hộ phụ ở lượt trả. Danh sách người nhận chỉ còn giám hộ chính và người có ủy quyền hoặc yêu cầu đã duyệt. Commit đưa lỗi vào: `1d87ab9`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 3 ca đỏ lại. Test thêm: `test_32_fixes.py` `test_danh_sach_nguoi_nhan_khong_co_giam_ho_phu`, `test_doi_giam_ho_chinh_thi_nguoi_moi_duoc_nhan`.

### L04. Học phí luôn thu đủ tháng dù trẻ vào hoặc rời giữa kỳ (15 ca) · **Đã sửa**

- **Căn cứ:** QT-HP-06, UC-06 bước 4.
- **Tái hiện:** ví dụ của UC-06: đơn giá 2.500.000, kỳ 20 ngày học, trẻ vào học ngày thứ ba, còn 18 ngày. Kế toán gọi `12/bill`.
- **Mong đợi:** 2.250.000.
- **Thực tế:** 2.500.000. Trẻ thôi học hoặc bảo lưu sau 8 trên 22 ngày bị thu 3.700.000 thay vì 1.345.000.
- **Gợi ý sửa:** `src/tv2/domain/billing.py:52-55` và `src/tv2/services/billing.py:66-70`. Truyền thêm số ngày học của kỳ, tính đơn giá × ngày thuộc diện ÷ ngày của kỳ, làm tròn đến nghìn đồng.
- **Test:** `test_20_billing.py` `test_vao_hoc_giua_ky_tinh_theo_ty_le`, `test_roi_lop_giua_ky_tinh_theo_ty_le`, `test_vi_du_trong_tai_lieu`.
- **Đã sửa 24/12/2026:** `BillPlan.tuition` tính đơn giá × ngày thuộc diện ÷ ngày học của kỳ, làm tròn đến nghìn đồng. Commit đưa lỗi vào: `1d87ab9`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 17 ca đỏ lại. Test thêm: `test_32_fixes.py` `test_hoc_phi_ty_le_tru_ngay_nghi_le`; `tests/unit/test_tv2_finance.py` `test_tuition_is_prorated_when_child_attends_part_of_period`.

### L05. Đối soát tiền ăn bỏ qua miễn giảm (1 ca) · **Đã sửa**

- **Căn cứ:** QT-HP-03, QT-HP-05: chênh lệch tính trên tiền đã tạm tính.
- **Tái hiện:** trẻ miễn 100% tiền ăn, kỳ có 3 ngày học, trẻ vắng cả ba. Lập bảng kỳ sau rồi gọi `12/reconcile`.
- **Mong đợi:** không có khoản giảm trừ vì phụ huynh chưa nộp đồng tiền ăn nào.
- **Thực tế:** ghi dòng quyết toán −90.000, tức trường trả lại tiền chưa từng thu.
- **Gợi ý sửa:** `src/tv2/data/billing.py:53` (`meal_estimate`): cộng cả dòng miễn giảm gắn với khoản tạm thu. Tính tiền theo ngày có mặt cũng phải áp cùng mức giảm.
- **Test:** `test_20_billing.py` `test_doi_soat_co_mien_giam_tien_an`.
- **Đã sửa 24/12/2026:** `MealReconciliation` áp miễn giảm của kỳ gốc cho cả tiền tạm thu và tiền theo ngày có mặt. Commit đưa lỗi vào: `1d87ab9`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 16 ca đỏ lại. Test thêm: `test_32_fixes.py` ba hàm `test_doi_soat_…`.

### L06. Khoản bù trừ âm không được trừ khi thu tiền (1 ca) · **Đã sửa**

- **Căn cứ:** QT-HP-05 "số âm giảm trừ", UC-06.
- **Tái hiện:** bảng kỳ sau có dòng quyết toán −60.000. Phụ huynh nộp đúng tổng hai kỳ ghi trên thông báo (`13/receipt`), sau đó nộp thêm 100.000.
- **Mong đợi:** sau lần nộp đầu hết nợ, lần sau dư có đủ 100.000.
- **Thực tế:** dư có chỉ 40.000. Hệ thống coi phụ huynh còn nợ 60.000.
- **Gợi ý sửa:** `src/tv2/data/payments.py:12` (`open_charges`) chỉ lấy khoản còn nợ dương. Trừ dòng quyết toán âm vào các khoản cùng bảng trước khi phân bổ.
- **Test:** `test_20_billing.py` `test_khoan_giam_tien_an_duoc_tru_khi_thu`.
- **Đã sửa 24/12/2026:** View mới `KHOAN_GIAM_TRU` trừ dòng quyết toán âm vào các khoản cùng bảng, tiền ăn trước. `KHOAN_HIEU_LUC` đọc view này. CSDL cũ tự được thay view khi máy chủ mở. Commit đưa lỗi vào: `1d87ab9`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 6 ca đỏ lại. Test thêm: `test_32_fixes.py` ba hàm `test_bu_tru_…`, `test_nop_quanh_tong_thong_bao`, `test_nang_cap_csdl_cu_thay_view_cong_no`.

## 4. Lỗi Cao

### L07. Nhân sự tạm nghỉ hoặc nghỉ việc vẫn đăng nhập được (6 ca) · **Đã sửa**

- **Căn cứ:** YC-NS-05, QT-NS-03, NFR-02.
- **Tái hiện:** xác nhận `Nghỉ` cho kế toán KT01 từ 19/10. Đồng hồ 19/10, đăng nhập `kt.minh`.
- **Mong đợi:** không đăng nhập được, phiên đang mở trả 401 hoặc 403.
- **Thực tế:** đăng nhập 200. Phiên mở từ trước vẫn đọc được màn hình thanh toán. Chỉ có dòng nhắc cho Ban giám hiệu khóa tay.
- **Gợi ý sửa:** `src/tv1/services/accounts.py:132` và `_actor` trong `src/app.py`: kiểm trạng thái làm việc tại ngày nghiệp vụ ở mỗi yêu cầu.
- **Test:** `test_25_staff.py` `test_tam_nghi_khong_dang_nhap_duoc`, `test_nghi_viec_khong_dang_nhap_duoc`, `test_phien_dang_mo_het_hieu_luc_khi_nghi_viec`.
- **Đã sửa 24/12/2026:** Thêm một hàm duy nhất trả trạng thái làm việc tại ngày (`status_on`, `StaffDirectory.work_status`). Đăng nhập, đổi mật khẩu, quên mật khẩu và mọi yêu cầu trong phiên đều hỏi hàm này; người đang nghỉ nhận 401. Hết tạm nghỉ thì dùng lại được ngay. Commit đưa lỗi vào: `b875544`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 13 ca đỏ lại. Test thêm: `test_33_high_fixes.py` bảy hàm phần L07.

### L08. Không đối soát lại được khi điểm danh đổi sau lần đầu (1 ca) · **Đã sửa**

- **Căn cứ:** QT-HP-05.
- **Tái hiện:** `12/reconcile` lần một, duyệt điều chỉnh một ngày vắng thành `Có mặt`, rồi `12/reconcile` lần hai trên cùng bảng nháp.
- **Mong đợi:** lần hai chỉ ghi phần chênh lệch còn lại, tổng quyết toán −30.000.
- **Thực tế:** 409 "Kỳ gốc đã có dòng quyết toán."
- **Gợi ý sửa:** `src/tv2/domain/billing.py:88`. Bỏ chặn, trừ tổng đã quyết toán khỏi chênh lệch mới.
- **Test:** `test_20_billing.py` `test_doi_soat_lai_chi_ghi_phan_con_lai`.
- **Đã sửa 24/12/2026:** Bỏ chặn lần hai. `MealReconciliation` trừ tổng các dòng quyết toán đã ghi cho kỳ gốc ở mọi bảng, chỉ ghi phần còn lại. Chạy lại cùng dữ liệu không sinh thêm dòng. Commit đưa lỗi vào: `1d87ab9`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 4 ca đỏ lại. Test thêm: `test_33_high_fixes.py` bốn hàm `test_doi_soat_…`.

### L09. Trẻ nghỉ dài ngày bị coi như rời lớp (6 ca) · **Đã sửa**

- **Căn cứ:** QT-XL-04, QT-DD-06, QT-HP-02, YC-DD-05.
- **Tái hiện:** duyệt `Nghỉ dài ngày` 13/10–16/10 cho một trẻ lớp A.
- **Mong đợi:** vẫn trong sĩ số; ngày nghỉ ghi `Vắng có phép`; trẻ tới trường thì vẫn đón được; hết nghỉ tự học lại; tiền ăn tạm thu đủ kỳ.
- **Thực tế:** sĩ số giảm 1; không có dòng chuyên cần; `08/trip` trả 409 "Trẻ chưa có lớp hiệu lực trong ngày."; từ 19/10 vẫn không có trong lớp. Với khoảng nghỉ 19/10–30/10, tiền ăn tạm thu 12 ngày thay vì 22.
- **Gợi ý sửa:** `src/tv1/domain/placement.py:5-16`. `Nghỉ dài ngày` đang ghi `dien_di_hoc=0` và `src/tv1/services/placement.py:78` đóng xếp lớp cũ. Giữ nguyên xếp lớp, và cho phần chuyên cần (`src/tv1/services/attendance.py:30`, `src/tv1/domain/attendance.py:84`) biết khoảng nghỉ để ghi `Vắng có phép`.
- **Test:** `test_24_placement.py` `test_si_so_sau_bien_dong`; `test_20_billing.py` `test_nghi_dai_ngay_tien_an_tam_thu`; `test_26_handoff.py` ba hàm `test_nghi_dai_ngay_…`, `test_het_nghi_dai_ngay_tro_lai_lop`.
- **Đã sửa 24/12/2026:** Nghỉ dài ngày thành dòng độc lập, không đóng xếp lớp. Chuyên cần đọc khoảng nghỉ để ghi `Vắng có phép`. Nhập hàng loạt (`src/bulk.py`) dùng cùng luật. Commit đưa lỗi vào: `b875544`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 17 ca đỏ lại. Test thêm: `test_32_fixes.py` tám hàm về nghỉ dài ngày.

### L10. Phân công được người không đủ điều kiện đứng lớp (6 ca) · **Đã sửa**

- **Căn cứ:** QT-NS-02, QT-PC-01, UC-04.
- **Tái hiện:** lập phương án, thêm dòng `07/assignment` cho kế toán KT01, trình và duyệt.
- **Mong đợi:** 409 ở một trong ba bước.
- **Thực tế:** cả ba bước 200. Tương tự với người chưa được xác nhận làm việc, không có bằng cao đẳng sư phạm mầm non, đang tạm nghỉ, đã nghỉ việc, và với lớp đã đóng.
- **Gợi ý sửa:** `src/tv2/services/scheduling.py:137-150`. Kiểm nhân sự và lớp tại ngày hiệu lực khi thêm dòng, kiểm lại khi duyệt.
- **Test:** `test_25_staff.py`, năm hàm `test_phan_cong_…`.
- **Đã sửa 24/12/2026:** `PostCheck` kiểm trạng thái làm việc, bằng cấp và lớp còn hoạt động tại ngày bắt đầu của dòng. Kiểm khi thêm, khi sửa, khi đổi giáo viên chủ nhiệm, khi lập dạy thay và kiểm lại lúc duyệt. Danh sách chọn giáo viên chỉ còn người đủ điều kiện. Dữ liệu mẫu được bổ sung xác nhận làm việc và bằng cấp; CSDL demo cũ được bổ sung khi nâng cấp. Commit đưa lỗi vào: `1d87ab9`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 16 ca đỏ lại; chỉ gỡ phần kiểm lại lúc duyệt thì 3 ca đỏ lại. Test thêm: `test_33_high_fixes.py` sáu hàm phần L10.

### L11. Tạo hoặc mở tài khoản cho người chưa xác nhận hoặc đã nghỉ việc (3 ca) · **Đã sửa**

- **Căn cứ:** UC-01 bước 1.
- **Tái hiện:** KT01 nghỉ việc từ 13/10, tài khoản đã khóa. Đồng hồ 14/10, gọi `01/account_state` trạng thái `Hoạt động`.
- **Mong đợi:** bị chặn.
- **Thực tế:** 200. `01/account` cho người chưa xác nhận hoặc đã nghỉ cũng 200.
- **Gợi ý sửa:** `src/tv1/services/accounts.py:15` và `:27`: kiểm trạng thái làm việc đã xác nhận.
- **Test:** `test_28_platform.py` `test_khong_tao_tai_khoan_cho_nhan_su_chua_xac_nhan`, `test_khong_kich_hoat_tai_khoan_cua_nguoi_da_nghi_viec`.
- **Đã sửa 24/12/2026:** `AccountService._ensure_working` chặn tạo và mở tài khoản khi nhân sự chưa được xác nhận hoặc đang nghỉ. Khóa tài khoản luôn được phép. Commit đưa lỗi vào: `b875544`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 7 ca đỏ lại. Test thêm: `test_33_high_fixes.py` bốn hàm phần L11.

### L12. Hai thực đơn cùng tuần làm một lớp chốt hai lần một bữa (1 ca) · **Đã sửa**

- **Căn cứ:** QT-SA-02.
- **Tái hiện:** chốt bữa trưa 14/10 cho lớp A. Lập và duyệt thực đơn thứ hai cho cùng tuần, có bữa trưa 14/10. Chốt bữa mới.
- **Mong đợi:** 409.
- **Thực tế:** 200, có hai bảng chốt, số suất tính gấp đôi.
- **Gợi ý sửa:** `src/tv1/services/meals.py`: chặn theo lớp, ngày, tên bữa thay vì ID bữa; khi duyệt thực đơn mới thì thay bản cũ của tuần.
- **Test:** `test_27_meals.py` `test_hai_phien_thuc_don_khong_chot_hai_lan`.
- **Đã sửa 24/12/2026:** Bảng chốt được tìm theo lớp, ngày và tên bữa, không theo mã dòng thực đơn. Lời nhắc chốt suất chỉ lấy phiên thực đơn đã duyệt mới nhất nên không nhắc hai lần. Commit đưa lỗi vào: `0eef2d6`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 3 ca đỏ lại. Test thêm: `test_33_high_fixes.py` `test_phien_moi_khong_chan_bua_khac_lop_khac`, `test_loi_nhac_mot_lan_cho_moi_bua`.

### L13. Đề nghị điều chỉnh chuyên cần chỉ quyết định được trong đúng ngày (7 ca) · **Đã sửa**

- **Căn cứ:** QT-DD-07, QT-XL-05, UC-12, UC-14: hạn là trước ngày học đầu tiên của kỳ kế tiếp.
- **Tái hiện:** ngày 14/10 sau khóa, nhân sự trực ghi lượt đón, sinh đề nghị chờ duyệt. Đồng hồ 15/10 08:00, `bgh.lan` gọi `09/attendance_decide`.
- **Mong đợi:** duyệt hoặc từ chối được.
- **Thực tế:** 409 "Hãy mở đúng ngày chuyên cần." cho cả duyệt và từ chối. Đề nghị bị kẹt và treo đối soát tiền ăn của trẻ. Chuyển lớp hồi tố duyệt sau vài ngày cũng kẹt. Cách duy nhất hiện nay là gửi `?date=`, tức dựa vào lỗi L02. Sửa L02 mà không sửa lỗi này thì nghiệp vụ dừng hẳn.
- **Gợi ý sửa:** `src/tv1/services/attendance.py:198`: bỏ điều kiện trùng ngày, thay bằng kiểm tra kỳ còn mở. Xem lại điều kiện tương tự khi lập đề nghị ở `:157`.
- **Test:** `test_31_cross.py` `test_quyet_dinh_de_nghi_den_het_han`, `test_duyet_doi_chieu_hoi_to_ghi_dung_lop`.
- **Đã sửa 24/12/2026:** `AdjustmentApproval.check_scope` cho quyết định từ ngày học trở đi. Quá ngày học đầu của kỳ kế tiếp vẫn quyết định được, vì UC-14 chỉ treo đối soát của trẻ đó chứ không khóa đề nghị. Bảng MH-09 và Việc chờ duyệt vẫn hiện đề nghị còn chờ của ngày trước. Commit đưa lỗi vào: `b875544`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 9 ca đỏ lại. Test thêm: `test_32_fixes.py` `test_de_nghi_con_cho_van_hien_o_cac_ngay_sau`, `test_de_nghi_ngay_mai_chua_duyet_duoc_hom_nay`.

### L14. Trình duyệt hồ sơ tiếp nhận khi thiếu giấy tờ bắt buộc (3 ca) · **Đã sửa**

- **Căn cứ:** QT-HS-01, UC-11 bước 3.
- **Tái hiện:** gọi `04/intake_submit`, không liệt kê giấy khai sinh trong `giay_to`.
- **Mong đợi:** bị chặn, báo thiếu khai sinh.
- **Thực tế:** 200, `con_thieu: []`. Khai là `Thiếu` thì bị chặn, bỏ hẳn dòng thì qua. Giống nhau với phiếu đăng ký và thỏa thuận.
- **Gợi ý sửa:** `src/tv1/domain/children.py:57-70`: so với danh sách giấy tờ bắt buộc của mốc, không chỉ các dòng đã nhập.
- **Test:** `test_23_children.py` `test_thieu_giay_to_moc_duyet_thi_khong_trinh_duoc`.
- **Đã sửa 24/12/2026:** `IntakeChecklist` so với ba loại bắt buộc (Phiếu đăng ký, Khai sinh, Thỏa thuận nhập học) và nêu tên giấy còn thiếu. Tên giấy được so không phân biệt hoa thường và dấu. Hẹn nộp sau không làm giấy bắt buộc thành không bắt buộc. Commit đưa lỗi vào: `55782ea`, chưa từng đúng nên không phải lỗi tái phát. Gỡ bản sửa thì 7 ca đỏ lại. Ba test cũ trong `tests/integration/test_tv1_intake_drafts.py` coi khai sinh là đủ, trái UC-11 bước 3, nên đã sửa test. Test thêm: `test_33_high_fixes.py` bốn hàm phần L14.

### L15. Không có cách kết luận `Vắng không phép` (1 ca) · **Đã sửa**

- **Căn cứ:** QT-DD-02, UC-13 bước 3, UC-14 ca "Xác minh sau mốc khóa".
- **Tái hiện:** khóa ngày, mở màn hình 09 bằng giáo viên lớp.
- **Mong đợi:** có thao tác kết luận hoặc đề nghị `Vắng không phép`.
- **Thực tế:** không màn hình hay thao tác nào ghi giá trị này; mã chỉ có ba kết quả còn lại. Báo cáo chuyên cần không bao giờ có vắng không phép.
- **Gợi ý sửa:** `src/tv1/domain/attendance.py:10`: thêm kết quả và thao tác xác minh trước khóa; sau khóa đi qua đề nghị.
- **Test:** `test_26_handoff.py` `test_giao_vien_ket_luan_vang_khong_phep`.
- **Đã sửa 24/12/2026:** Thêm thao tác `09/absence_conclude` (Kết luận trẻ vắng) cho giáo viên của lớp trước mốc khóa, kèm căn cứ, người và giờ ghi; chọn `Chờ xác minh` để rút lại. Sau khóa, `09/attendance_request` nhận thêm kết luận và phải được duyệt. Thứ tự ưu tiên: lượt đón, nghỉ dài ngày, kết luận, báo nghỉ. Bản bàn giao sáng chỉ dùng kết luận có tại mốc. MH-09 có bảng Trẻ chưa đến. Đây là chức năng chưa có nên không có commit đưa lỗi vào. Bỏ kết luận khỏi phép tính thì 19 ca đỏ lại. Test thêm: `test_33_high_fixes.py` mười tám hàm phần L15.

## 5. Lỗi Trung bình

### L16. Không hoàn được số dư khi phụ huynh đề nghị (1 ca) · **Đã sửa**

- **Căn cứ:** QT-HP-07: hoàn khi phụ huynh đề nghị **hoặc** trẻ thôi học.
- **Tái hiện:** trẻ đang học có dư 300.000. Lập chứng từ `Hoàn số dư có`, duyệt `13/voucher_decide`.
- **Mong đợi:** 200, dư còn 0. **Thực tế:** 409 "Chưa có quyết định thôi học hiệu lực."
- **Gợi ý sửa:** `src/tv2/services/payments.py:34`: cho phép khi có căn cứ đề nghị của phụ huynh.
- **Test:** `test_21_payments.py` `test_hoan_du_khi_phu_huynh_de_nghi`.
- **Đã sửa 24/12/2026:** chứng từ `Hoàn số dư có` không còn đòi quyết định thôi học. Căn cứ là lý do bắt buộc trên chứng từ và quyết định của Ban giám hiệu. `Hoàn chênh lệch thôi học` vẫn cần quyết định thôi học. Gỡ bản sửa thì 7 ca đỏ lại.

### L17. Nhận giờ kèm múi giờ (18 ca) · **Đã sửa**

- **Căn cứ:** hợp đồng đầu vào giờ `HH:MM`.
- **Tái hiện:** `03/config` với `khoa_ngay` là `07:30+07:00`; tương tự mọi trường giờ khác.
- **Mong đợi:** 400 đúng trường. **Thực tế:** qua bước kiểm định dạng. Chuỗi này so sánh chữ với mốc giờ sẽ sai.
- **Gợi ý sửa:** `src/shared/dates.py:26-34`: kiểm bằng biểu thức `[0-9]{2}:[0-9]{2}` trước khi phân tích.
- **Test:** `test_10_input.py` `test_gia_tri_sai_bi_tu_choi`, nhãn `múi_giờ`.
- **Đo thêm trước khi sửa:** khi các trường khác hợp lệ, giờ sai được ghi thật. Ví dụ `08/group_arrival` với `gio` là `07:35+07:00` trả 200 và ghi lượt đón cho cả ba trẻ.
- **Đã sửa 24/12/2026:** `parse_time` chỉ nhận đúng `HH:MM` từ 00:00 đến 23:59, theo cách `parse_month` đang dùng. Cả 18 trường giờ, đồng hồ trong tệp cấu hình và tham số `--time` dùng chung hàm này.
- **Kiểm:** gỡ bản sửa thì 69 trong 108 ca của `test_37_time.py` đỏ lại.

### L18. Tải được mã nguồn máy chủ `/server.py` (1 ca) · **Đã sửa**

- **Căn cứ:** không phục vụ mã nguồn qua web.
- **Tái hiện:** `GET /server.py`, không cần đăng nhập.
- **Mong đợi:** 404. **Thực tế:** 200, trả nội dung `prototype/server.py`.
- **Gợi ý sửa:** chuyển `server.py` ra ngoài `static_root`, hoặc chỉ phục vụ danh sách đuôi cho phép trong `src/presentation/http_server.py`.
- **Test:** `test_12_http.py` `test_khong_tai_duoc_ma_nguon_va_du_lieu`.
- **Đã sửa 24/12/2026:** máy chủ chỉ phát tệp `.html`, `.js`, `.css`, `.woff2` trong thư mục giao diện. Loại khác trả 404, kể cả khi viết đường dẫn kiểu `/server.py.`, `/server.py::$DATA` hay `/SERVER.PY`.
- **Sửa kèm vì cùng nguyên nhân:** `/shared/` và `/shared/fonts/` trước đây hiện danh sách tệp, nay trả 404. `PROGRESS.md` cũng không tải được nữa.
- **Kiểm:** gỡ bản sửa thì 61 ca đỏ lại. Test thêm ở `test_36_output.py`.

### L19. Chặn công thức CSV sót ký tự tab và xuống dòng (2 ca) · **Đã sửa**

- **Căn cứ:** NFR bảo mật dữ liệu xuất.
- **Tái hiện:** tên trẻ bắt đầu bằng tab rồi `=1+1`, xuất CSV màn hình 04. Test ghi thẳng tên này vào CSDL.
- **Mong đợi:** ô được vô hiệu hóa. **Thực tế:** giữ nguyên.
- **Gợi ý sửa:** `src/infrastructure/exporters.py`, `CsvExporter.safe`: thêm `\t`, `\r` vào danh sách ký tự đầu.
- **Test:** `test_22_privacy.py` `test_tep_csv_khong_chua_cong_thuc`.
- **Đã sửa 24/12/2026:** ô chữ bắt đầu bằng tab hoặc xuống dòng, hoặc có `=`, `+`, `-`, `@` ngay sau khoảng trắng đầu ô, được thêm dấu `'` ở đầu. Nội dung còn lại giữ nguyên, số âm vẫn là số. Tệp Excel ghi ô kiểu chữ nên không cần đổi.
- **Kiểm:** gỡ bản sửa thì 48 ca đỏ lại. Test thêm ở `test_36_output.py`.

### L20. Hủy lượt đón trước khóa thì tự ghi `Vắng có phép` (1 ca) · **Đã sửa**

- **Căn cứ:** QT-DD-02, UC-08 "Hủy trước mốc khóa".
- **Tái hiện:** trẻ đã báo nghỉ, giáo viên ghi đón 07:40 rồi `08/cancel` lúc 08:05.
- **Mong đợi:** `Chờ xác minh`. **Thực tế:** `Vắng có phép`, dù chưa ai kết luận.
- **Gợi ý sửa:** `src/tv1/domain/attendance.py:65`. Sửa cùng L15.
- **Test:** `test_26_handoff.py` `test_huy_truoc_khoa_khi_da_bao_nghi`.
- **Phạm vi thật rộng hơn mô tả ban đầu:** máy chủ chạy qua 08:30 như ngày thường thì mọi trẻ có báo nghỉ đều tự thành `Vắng có phép`, không cần có lượt đón nào bị hủy. Bộ test cũ không thấy vì các ca đó chỉ lập bảng lúc chốt 09:00.
- **Đã sửa 24/12/2026** (nhóm đồng ý đổi cách làm): báo nghỉ chỉ được gắn làm căn cứ. Chưa có kết luận thì kết quả là `Chờ xác minh`; chỉ nghỉ dài ngày đã xác nhận mới tự ghi `Vắng có phép`. Bản bàn giao 08:30 vẫn ghi "Báo nghỉ". Sau khóa, gửi đề nghị mà không chọn kết luận thì bị từ chối kèm hướng dẫn, trừ khi bỏ căn cứ báo nghỉ. Dữ liệu mẫu có thêm người và căn cứ kết luận cho hai dòng vắng có phép. Gỡ bản sửa thì 25 ca đỏ lại; gỡ riêng từng phần, phần nào cũng có ca đỏ. Test thêm: `test_34_notice.py` (36 ca).

### L21. Đến đúng 08:30 không bị đánh dấu muộn (1 ca) · **Đã sửa**

- **Căn cứ:** QT-DT-06: từ mốc bàn giao 08:30.
- **Tái hiện:** `08/trip` loại `Đón`, giờ 08:30. **Mong đợi:** `den_muon = 1`. **Thực tế:** 0. Giờ 08:31 thì đúng.
- **Gợi ý sửa:** `src/tv1/domain/attendance.py:67`: đổi `arrived > don_den` thành `arrived >= ban_giao`.
- **Test:** `test_26_handoff.py` `test_co_den_muon_tu_moc_ban_giao`.
- **Đã sửa 24/12/2026:** đến từ mốc bàn giao của cấu hình ngày đó trở đi là đến muộn. Giờ hết khung đón không còn quyết định cờ này. Công thức dựng dữ liệu mẫu sửa theo. Hai test cũ lấy mốc `don_den` trái tài liệu (`test_28` `test_moc_den_muon_theo_cau_hinh`, `tests/unit/test_tv1_attendance_meals.py`) đã sửa. Dòng chuyên cần đã ghi trước đó không được tính lại. Test thêm: `test_40_remaining.py`.

### L22. Phạm vi báo cáo `a` và `A` thành hai báo cáo cùng kỳ (1 ca) · **Đã sửa**

- **Căn cứ:** QT-BC-06.
- **Tái hiện:** lập báo cáo định kỳ lớp `A`, lập lại với `a`. **Mong đợi:** bị chặn. **Thực tế:** 200, có báo cáo thứ hai.
- **Gợi ý sửa:** `src/tv2/services/reports.py:88-108`: đổi mã lớp về mã trong CSDL trước khi kiểm trùng.
- **Test:** `test_29_reports.py` `test_pham_vi_viet_khac_khong_tao_bao_cao_thu_hai`.
- **Đã sửa 24/12/2026:** phạm vi được đổi về đúng mã lớp trong danh mục, hoặc `Toàn trường`, trước khi kiểm trùng và lưu. Áp dụng cho MH-14 và kế hoạch báo cáo nhập bằng tệp. Test thêm: `test_39_duplicates.py`.

### L23. Lớp đã duyệt có thể duyệt lại (1 ca) · **Đã sửa**

- **Căn cứ:** chuyển trạng thái, mỗi lớp chỉ duyệt một lần.
- **Tái hiện:** `02/class_approve` với số quyết định gõ là `Chưa duyệt`, rồi duyệt lại bằng `QĐ-2`.
- **Mong đợi:** lần đầu bị chặn hoặc lần hai 409. **Thực tế:** cả hai 200.
- **Gợi ý sửa:** `src/tv1/services/catalog.py:125`: lưu trạng thái ở cột riêng, hoặc từ chối giá trị trùng tên trạng thái.
- **Test:** `test_28_platform.py` `test_lop_chi_duyet_mot_lan`.
- **Đã sửa 24/12/2026:** số quyết định trùng tên trạng thái `Chưa duyệt` bị từ chối (400), kể cả khi đổi hoa thường, thêm khoảng trắng hoặc gõ dấu tổ hợp. Áp dụng cho duyệt lớp, duyệt kỳ chỉ tiêu mới (MH-02) và duyệt mở lớp (MH-05).
- **Kiểm:** gỡ phép kiểm ở MH-02 thì 7 ca của `test_38_guards.py` đỏ lại, ở MH-05 thì 6 ca, so nguyên văn thì 6 ca.

### L24. Hai đơn nghỉ 5 ngày liền nhau vượt giới hạn 5 ngày (1 ca) · **Đã sửa**

- **Căn cứ:** QT-PC-06, QT-NS-03: từ 6 ngày làm việc liên tục là tạm nghỉ.
- **Tái hiện:** `07/leave` 19–23/10, rồi 26–30/10. **Mong đợi:** đơn thứ hai bị chặn. **Thực tế:** 200, nghỉ 10 ngày liên tục mà tài khoản không khóa.
- **Gợi ý sửa:** `src/tv2/services/scheduling.py`, `submit_leave`: cộng các đơn nối tiếp qua cuối tuần và ngày lễ.
- **Test:** `test_25_staff.py` `test_hai_don_lien_nhau_qua_5_ngay`.
- **Đã sửa 24/12/2026:** khi gửi, hệ thống cộng các đơn chờ duyệt và đã duyệt nối liền ở cả hai phía, kể cả chuỗi nhiều đơn. Hai đơn chỉ cách nhau cuối tuần hoặc ngày nghỉ đã duyệt của trường vẫn là liền nhau. Tổng 5 ngày làm việc thì nhận, 6 ngày thì từ chối và hướng dẫn ghi tạm nghỉ tại MH-06. Lúc duyệt kiểm lại với các đơn đã duyệt, nên đơn cũ còn chờ cũng bị chặn.
- **Kiểm:** gỡ phép kiểm lúc gửi thì 26 ca của `test_38_guards.py` đỏ lại, lúc duyệt thì 2 ca, bỏ phần ngày nghỉ của trường thì 2 ca.

### L25. Kế toán không thấy giám hộ chính (1 ca) · **Đã sửa**

- **Căn cứ:** UC-16: NV01 cung cấp giám hộ chính cho NV06.
- **Tái hiện:** mở mọi màn hình bằng `kt.minh`, tìm tên giám hộ chính. **Mong đợi:** có họ tên, quan hệ, điện thoại. **Thực tế:** không màn hình nào có.
- **Gợi ý sửa:** thêm giám hộ chính vào bảng công nợ ở `src/tv2/data/billing.py` hoặc `payments.py`.
- **Test:** `test_22_privacy.py` `test_ke_toan_thay_giam_ho_chinh`.
- **Đã sửa 24/12/2026:** MH-12 và MH-13 có bảng "Người giám hộ chính" chỉ đọc: họ tên, quan hệ, điện thoại của giám hộ chính đang hiệu lực. Chi tiết công nợ, bảng phải thu và biên lai hiện hai dòng này. Không có định danh, giám hộ phụ hay lưu ý chăm sóc. Test thêm: `test_40_remaining.py`.

### L26. Số dư có không tự trừ vào kỳ kế tiếp (1 ca) · **Đã sửa**

- **Căn cứ:** QT-HP-07.
- **Tái hiện:** trẻ dư 300.000, lập, duyệt và phát hành bảng tháng 11. **Mong đợi:** còn nợ 4.030.000. **Thực tế:** 4.330.000, kế toán phải nhớ bấm cấn trừ.
- **Gợi ý sửa:** cấn trừ tự động trong bước phát hành ở `src/tv2/services/billing.py:119`.
- **Test:** `test_20_billing.py` `test_so_du_co_tu_tru_khi_lap_bang`.
- **Đã sửa 24/12/2026:** phát hành bảng thì dư có được trừ ngay trong cùng giao dịch, phiếu cũ trước, chỉ vào bảng vừa phát hành, không vượt số phải nộp. Nút cấn trừ tay còn dùng cho nợ phát sinh sau khi phát hành.
- **Sửa kèm vì cùng đường đi:**
  - Tiền thừa thu trong tháng, trước lúc phát hành bảng tháng đó, trước đây bị trigger chặn cả khi cấn tay. Nay trừ được.
  - Khoản đã trả bằng dư có trước đây không giảm được và không hoàn được khi trẻ thôi học (409). Tự cấn trừ sẽ biến việc này thành chuyện thường gặp, nên đã sửa: phần đã trừ trở lại dư có của biên lai nguồn.
  - Sửa giảm một biên lai ghi thừa thì nợ hiện lại ở kỳ mới nhất đã được trừ, không ở kỳ cũ. Đây là thay đổi cách tính theo thứ tự trả kỳ cũ trước của QT-HP-07.
- **Kiểm:** gỡ riêng từng phần thì đỏ lại từ 1 đến 44 ca. Test thêm: `test_35_credit.py` (62 ca).

### L27. Kiểm trùng trẻ bỏ sót tên gõ bằng dấu tổ hợp (1 ca) · **Đã sửa**

- **Căn cứ:** YC-HS-01.
- **Tái hiện:** lập hồ sơ "Phan Gia Bảo Ngọc", lập lại cùng ngày sinh với tên ở dạng Unicode tổ hợp. **Mong đợi:** 409. **Thực tế:** 200.
- **Gợi ý sửa:** `src/tv1/data/children.py:21-23`: chuẩn hóa NFC và gộp khoảng trắng trước khi so.
- **Test:** `test_23_children.py` `test_canh_bao_trung_ho_so`.
- **Đã sửa 24/12/2026:** mọi chỗ so tên trẻ dùng chung `plain` (`src/shared/text.py`): gộp dấu tổ hợp, khoảng trắng và hoa thường. Test thêm: `test_39_duplicates.py`.

### L28. Không lập được hồ sơ cho hai trẻ khác nhau trùng tên và ngày sinh (1 ca) · **Đã sửa**

- **Căn cứ:** QT-HS-02.
- **Tái hiện:** trẻ thứ hai có số định danh và giám hộ khác. **Mong đợi:** lập được sau khi đối chiếu. **Thực tế:** 409 "Nghi trùng hồ sơ", không có lựa chọn xác nhận khác người.
- **Gợi ý sửa:** `src/tv1/services/children.py:101`, `:238`: cho qua khi số định danh khác nhau, hoặc thêm trường xác nhận kèm căn cứ.
- **Test:** `test_23_children.py` `test_hai_tre_khac_nhau_trung_ten_va_ngay_sinh`.
- **Đã sửa 24/12/2026:** trùng họ tên và ngày sinh vẫn bị chặn (409, trường `khac_tre`), trừ khi hai số định danh khác nhau hoặc văn phòng ghi căn cứ vào trường mới `khac_tre`. Khi cho qua, hệ thống trả `warning`, ghi kết quả vào `doi_chieu` của đợt tiếp nhận và lưu nguyên văn căn cứ, người, giờ vào lịch sử hồ sơ (`doi_chieu_trung`). Áp dụng cho lập, bổ sung nháp, trình duyệt và sửa hồ sơ trẻ. Test thêm: `test_39_duplicates.py`.

### L29. Đề nghị sửa ngày sinh nhận ngày tương lai (2 ca) · **Đã sửa**

- **Căn cứ:** QT-HS-04; ngày này đã bị chặn khi lập hồ sơ.
- **Tái hiện:** `04/birthdate_request` với 13/10/2026 (ngày mai) hoặc 31/12/2099. **Mong đợi:** bị chặn. **Thực tế:** 200.
- **Gợi ý sửa:** `src/tv1/services/children.py:383`: kiểm `ngay_sinh <= actor.day`.
- **Test:** `test_23_children.py` `test_de_nghi_ngay_sinh_tuong_lai`.
- **Đã sửa 24/12/2026:** đề nghị ngày sinh sau ngày nghiệp vụ bị từ chối (400), dùng chung phép kiểm với lập hồ sơ. Lúc duyệt kiểm lại, nên đề nghị cũ có ngày tương lai chỉ từ chối được.
- **Kiểm:** gỡ phép kiểm lúc gửi thì 4 ca của `test_38_guards.py` đỏ lại, lúc duyệt thì 1 ca.

### L30. Hồ sơ đã duyệt còn hẹn nộp giấy tờ không vào danh sách thiếu (1 ca) · **Đã sửa**

- **Căn cứ:** QT-HS-01, QT-HS-03.
- **Tái hiện:** duyệt hồ sơ có sổ tiêm chủng `Thiếu`, mốc nộp 19/10. Mở màn hình 04. **Mong đợi:** `con_thieu` có sổ tiêm chủng. **Thực tế:** rỗng cho tới ngày đến hạn.
- **Gợi ý sửa:** `src/tv1/data/children.py:192`: đang chỉ tính cho hồ sơ `Nháp` và `Chờ duyệt`. Tính cả hồ sơ đã duyệt, kể cả giấy tờ chưa đến hạn.
- **Test:** `test_23_children.py` `test_da_duyet_con_thieu_giay_van_ban_giao`.
- **Đã sửa 24/12/2026:** hồ sơ đã duyệt ghi mọi giấy tờ chưa đối chiếu của đợt, kể cả chưa đến mốc nộp, cho tới khi đối chiếu xong. Hồ sơ nháp và chờ duyệt giữ quy tắc cũ. Hồ sơ bị từ chối không ghi. Test thêm: `test_40_remaining.py`.

### L31. Chuyển lớp cho trẻ đã thôi học hoặc vào chính lớp đang học (2 ca) · **Đã sửa**

- **Căn cứ:** QT-XL-03.
- **Tái hiện:** trẻ thôi học 14/10, trình và duyệt `Chuyển lớp` sang B từ 19/10. **Mong đợi:** 409. **Thực tế:** 200, trẻ thôi học trở lại lớp mà không qua tái nhập. Chuyển từ A sang A cũng 200.
- **Gợi ý sửa:** `src/tv1/services/placement.py:60` (`before_approve`): cần lớp nguồn có hiệu lực và khác lớp đích.
- **Test:** `test_24_placement.py` `test_chuyen_lop_khi_khong_thuoc_lop_nao`, `test_chuyen_vao_chinh_lop_dang_hoc`.
- **Đã sửa 24/12/2026:** `Chuyển lớp` cần lớp nguồn có hiệu lực tại ngày chuyển và khác lớp đích, kiểm cả lúc trình lẫn lúc duyệt. Trẻ nghỉ dài ngày vẫn chuyển được theo UC-12. Dòng `Chuyển lớp` trong hồ sơ mở lớp không được trỏ về chính lớp nguồn. Lớp năm cũ kết thúc đúng ngày lớp mới bắt đầu thì chuyển tiếp vẫn vận hành.
- **Kiểm:** gỡ phép kiểm lúc trình thì 13 ca của `test_38_guards.py` đỏ lại, lúc duyệt thì 3 ca, ba phần của hồ sơ mở lớp mỗi phần 1 ca.

### L32. Hết tạm nghỉ, nhân sự không trở lại "Đang làm" và không có nhắc mở tài khoản (2 ca) · **Đã sửa**

- **Căn cứ:** QT-NS-03, YC-NS-05.
- **Tái hiện:** tạm nghỉ 19/10–30/10, khóa tài khoản. Đồng hồ 02/11. **Mong đợi:** trạng thái `Đang làm`, có dòng nhắc mở. **Thực tế:** trạng thái rỗng, danh sách nhắc trống.
- **Gợi ý sửa:** `src/tv1/data/accounts.py:80`: câu truy vấn chỉ tìm biến động đang hiệu lực, và chờ trạng thái `Hết tạm nghỉ` mà không nơi nào ghi. Bổ sung trường hợp tạm nghỉ đã hết hạn.
- **Test:** `test_25_staff.py` `test_trang_thai_theo_ngay_hieu_luc`, `test_nhac_khoa_va_mo_tai_khoan`.
- **Đã sửa 24/12/2026:** Sửa cùng L07 vì dùng chung hàm trạng thái. MH-01 nhắc `Xem xét khóa` khi người đó đang nghỉ và `Xem xét mở` khi đã trở lại mà tài khoản còn khóa. Gỡ nhánh hết tạm nghỉ thì 11 ca đỏ lại.

### L33. Không cấp được hai hệ thống con cho một người (1 ca) · **Đã sửa**

- **Căn cứ:** UC-01 bước 2, ca "Kiêm nhiệm".
- **Tái hiện:** `01/account` cho VP01 với vai kế toán khi đã có tài khoản văn phòng. **Mong đợi:** có cách cấp cả hai. **Thực tế:** 409, và danh sách quyền cấp thêm không có vai cơ bản.
- **Gợi ý sửa:** cho gắn nhiều vai cơ bản vào một tài khoản. `X-Demo-Role` đã chọn được vai theo từng yêu cầu.
- **Test:** `test_28_platform.py` `test_kiem_nhiem_hai_he_thong_con`.
- **Đã sửa 24/12/2026:** một tài khoản giữ một hệ thống con chính và nhiều hệ thống con kiêm nhiệm. Bảng mới `CAP_HE_THONG_CON` giữ người cấp, thời điểm, lý do của mỗi lần cấp và thu hồi. Không chọn cách mở hai tài khoản vì ERD quy định mỗi nhân sự có tối đa một tài khoản.
  - Hai thao tác mới trên MH-01, chỉ Ban giám hiệu dùng: `subsystem_grant`, `subsystem_revoke`. Có hiệu lực ngay với phiên đang mở.
  - Mỗi yêu cầu vẫn chạy bằng đúng một vai, nên quyền của các hệ thống con không cộng lại. Người kiêm Văn phòng và Kế toán chỉ thấy báo cáo của bộ phận đang làm việc.
  - Rà mọi luồng duyệt. Bảy chỗ trước đây dựa vào việc hai vai là hai người, nay chặn theo tài khoản (403): hồ sơ tiếp nhận, thực đơn, bảng phải thu, lưu ý chăm sóc, biến động nhân sự, đơn nghỉ, điều chỉnh suất. Bên giao và bên nhận suất phải là hai người. Đề nghị sửa ngày sinh và đổi giám hộ chính trước đây trả 409 khi tự duyệt, nay trả 403 như các luồng khác.
  - Test cũ đòi mở tài khoản thứ hai cho cùng một người. Nay test cấp thêm hệ thống con rồi kiểm hai vai dùng được và không lẫn nhau. Mở tài khoản thứ hai vẫn bị từ chối, có test riêng.

### L34. Báo cáo không có tệp đính kèm (1 ca) · **Đã sửa**

- **Căn cứ:** UC-10 bước 3, YC-BC-01.
- **Tái hiện:** xem các trường của thao tác `14/report`. **Mong đợi:** có đính kèm và ghi chú theo dòng. **Thực tế:** chỉ có một ô ghi chú chung.
- **Gợi ý sửa:** bổ sung bảng tệp và ghi chú theo dòng; nếu ngoài phạm vi môn học thì sửa UC-10.
- **Test:** `test_29_reports.py` `test_ghi_chu_theo_dong_va_tep_dinh_kem`, giữ nguyên. Thêm `test_42_report_notes.py`.
- **Đã sửa 24/12/2026:** xây chức năng theo UC-10, không thu hẹp đặc tả. Hai bảng mới: `GHI_CHU_DONG_BAO_CAO`, `TEP_BAO_CAO`.
  - Dòng số liệu do máy chủ tính từ kỳ và phạm vi của báo cáo: lớp và sĩ số (SS), trẻ và số ngày vắng (CC), khoản còn nợ (THU), lớp và suất thực giao (SUAT). Không ghi chú được cho dòng ngoài phạm vi. Tài liệu không định nghĩa "dòng", nên cách chia này suy từ hai ví dụ ở khảo sát NV09: trẻ vắng nhiều, khoản còn nợ.
  - Tệp nhận PDF, PNG, JPG, DOCX, XLSX, tối đa 1 MiB mỗi tệp và 5 tệp mỗi phiên. Kiểm tên, đuôi và nội dung. Các mức này do người sửa chọn vì tài liệu không quy định.
  - Gửi xong thì ghi chú và tệp khóa ở cả dịch vụ lẫn trigger CSDL. Phiên mới chép tệp của phiên trước, phiên trước giữ nguyên. Người nhận bàn giao có đủ ghi chú dòng và tệp.
  - Tải tệp qua tuyến mới `GET /api/screens/14/files/{id}`: người lập, và Ban giám hiệu sau khi gửi. Ngoài phạm vi thì trả 404 như tệp không có.

## 6. Lỗi Thấp · **Đã sửa hết 24/12/2026**

| Mã | Lỗi và cách tái hiện | Mong đợi | Thực tế | Gợi ý sửa | Test |
|---|---|---|---|---|---|
| L35 (1 ca) | `07/assignment` xếp GV01 vào lớp B trùng ca lớp A | Chặn ngay khi lưu, nêu ca trùng (UC-05 bước 3) | Lưu được, chỉ chặn khi duyệt phương án | Gọi `has_conflict` khi thêm dòng, `src/tv2/services/scheduling.py` | `test_25_staff.py` `test_trung_ca_bi_chan_khi_luu` |
| L36 (1 ca) | `06/staff` trùng họ tên và ngày sinh | Có cảnh báo (YC-NS-01) | 200, không cảnh báo | `src/tv2/services/staff.py:11`: trả cảnh báo như hồ sơ trẻ | `test_25_staff.py` `test_canh_bao_trung_ten_va_ngay_sinh` |
| L37 (1 ca) | Kỳ có báo cáo `Cần cập nhật` | Đánh dấu "đang cập nhật" (QT-BC-05) | Hiện `Chưa đủ` như kỳ thiếu báo cáo | `src/tv2/data/reports.py:179`: tách trạng thái | `test_29_reports.py` `test_ky_co_bao_cao_can_cap_nhat_duoc_danh_dau` |
| L38 (1 ca) | Lập loại báo cáo ở `02/catalog` | Nhập được hạn gửi (YC-BC-05) | Không có trường, chỉ nhập được bằng tệp | Thêm trường vào thao tác | `test_30_import.py` `test_lap_loai_bao_cao_tren_man_hinh_co_han_gui` |
| L39 (2 ca) | `10/menu_submit` với ID 777777 | 404 như các thao tác khác | 409 "Cần có ít nhất một bữa." | `src/tv1/services/meals.py`, `submit`: đọc bản ghi trước khi kiểm bữa | `test_10_input.py` `test_id_khong_ton_tai` |

Cách đã sửa, ca thêm ở `test_40_remaining.py`:

- **L35:** thêm hoặc sửa dòng phân công, kể cả dạy thay, mà trùng ca hoặc trùng chủ nhiệm thì bị từ chối (409), nêu tên người, lớp, ca và giờ đang trùng. Trình phương án kiểm lại mọi dòng, duyệt vẫn kiểm như cũ. Ngoại lệ: hai lớp đổi chủ nhiệm cho nhau thì dòng nhập trước được lưu kèm cảnh báo; chưa có dòng còn lại thì không trình được. Đã ghi vào UC-05.
- **L36:** thêm nhân sự trùng họ tên và ngày sinh, hoặc sửa thành trùng, vẫn lưu và trả `warning` nêu mã hồ sơ đã có. So tên không phụ thuộc hoa thường, khoảng trắng, dấu tổ hợp.
- **L37:** kỳ báo cáo có cột mới `so_lieu` = `Đang cập nhật` khi tổng hợp có báo cáo `Cần cập nhật`. Cột mức hoàn tất giữ nguyên. MH-14 hiện nhãn "Số liệu đang cập nhật".
- **L38:** MH-02 có năm trường cho `Loại báo cáo`: chỉ tiêu, bộ phận lập, phạm vi, kỳ, hạn gửi. Thiếu trường nào báo trường đó. Bộ phận phải đúng với chỉ tiêu (QT-BC-02). Khoảng hiệu lực phải gồm ngày đầu kỳ, vì nếu không mục sẽ không bao giờ vào kế hoạch. Nhập tệp dùng chung quy tắc.
- **L39:** trình thực đơn không tồn tại trả 404.

## 7. Bằng chứng sửa lỗi và thứ tự sửa tiếp

| Việc kiểm | Kết quả |
|---|---|
| Trước khi sửa, chạy 10 lượt các tệp liên quan | 128 ca đỏ, 10 lượt giống nhau |
| Sau khi sửa, chạy 10 lượt 854 ca liên quan | 9 ca đỏ của lỗi khác, 10 lượt giống nhau |
| Gỡ riêng từng bản sửa trên bản sao | Ca của đúng lỗi đó đỏ lại, từ 3 đến 74 ca mỗi lỗi |
| Chạy toàn bộ | 16.490 ca, 67 đỏ, không ca nào mới đỏ |
| Test cũ được giữ, `tests/`, test giao diện | 404, 246 và 9 ca, đều đạt |
| Nâng cấp bản sao CSDL demo đang dùng | View được thay, số dòng mọi bảng giữ nguyên |

Bảng trên là đợt một (L01–L06, L09, L13). Đợt hai (L07, L08, L10, L11, L12, L14, L15, L32):

| Việc kiểm | Kết quả |
|---|---|
| Chạy test hiện tại trên bản mã trước đợt hai | Trong 752 ca liên quan có 92 ca đỏ thêm so với bản đã sửa |
| Sau khi sửa, chạy 10 lượt 752 ca liên quan | 13 ca đỏ của lỗi khác, 10 lượt giống nhau |
| Gỡ riêng từng bản sửa trên bản sao | Ca của đúng lỗi đó đỏ lại, từ 3 đến 19 ca mỗi lỗi |
| Chạy toàn bộ | 16.698 ca, 44 đỏ, không ca nào mới đỏ |
| Test cũ được giữ, `tests/`, test giao diện, ràng buộc CSDL | 404, 255, 9 ca và 84 phép kiểm, đều đạt |
| Nâng cấp hai lần bản sao CSDL demo đang dùng | Thêm 6 dòng xác nhận làm việc, 4 bằng, 5 cột; lần hai không đổi gì |
| Thử trên trình duyệt với CSDL riêng | MH-09 kết luận trước khóa, bị chặn sau 09:00, gửi đề nghị sau khóa; MH-01, MH-04, MH-07 và đăng nhập hiển thị đúng |

Đợt ba (L20):

| Việc kiểm | Kết quả |
|---|---|
| Chạy `test_34_notice.py` trên mã trước khi sửa | 23 trong 34 ca đầu đỏ (hai ca thêm sau) |
| Sau khi sửa, chạy 10 lượt 184 ca liên quan | Đạt cả 10 lượt |
| Gỡ riêng từng phần bản sửa trên bản sao | Đỏ lại từ 1 đến 24 ca mỗi phần |
| Chạy toàn bộ | 16.734 ca, 43 đỏ, không ca nào mới đỏ |
| Test cũ được giữ, `tests/`, test giao diện, ràng buộc CSDL | 404, 255, 9 ca và 84 phép kiểm, đều đạt |
| Thử trên trình duyệt với CSDL riêng | Ghi báo nghỉ 08:20, qua mốc 08:30 vẫn `Chờ xác minh` kèm nhãn Báo nghỉ, kết luận xong mới thành `Vắng có phép` |

Đợt bốn (L16, L26):

| Việc kiểm | Kết quả |
|---|---|
| Chạy `test_35_credit.py` trên mã trước khi sửa | 48 trong 62 ca đỏ |
| Sau khi sửa, chạy 10 lượt 267 ca của `test_20`, `test_21`, `test_35` | Đạt cả 10 lượt |
| Gỡ riêng từng phần bản sửa trên bản sao, chạy 473 ca | Đỏ lại từ 1 đến 44 ca mỗi phần, gỡ hết thì 50 ca |
| Chạy toàn bộ | 16.796 ca, 41 đỏ, không ca nào mới đỏ |
| Test cũ được giữ, `tests/`, test giao diện, ràng buộc CSDL | 404, 256, 9 ca và 84 phép kiểm, đều đạt |
| Nâng cấp hai lần bản sao CSDL demo đang dùng | Hai trigger và hai view được thay, công nợ và biên lai giữ nguyên, lần hai không đổi gì |
| Thử trên trình duyệt với CSDL riêng | MH-12 phát hành thì khoản học phí giảm 300.000 đồng; MH-13 lập phiếu hoàn cho trẻ đang học, duyệt xong dư về 0. Bước duyệt gọi qua API |

Đợt năm (L18, L19):

| Việc kiểm | Kết quả |
|---|---|
| Chạy `test_36_output.py` trên mã trước khi sửa | 106 trong 155 ca đỏ |
| Sau khi sửa, chạy 10 lượt 155 ca | Đạt cả 10 lượt |
| Gỡ riêng từng phần bản sửa trên bản sao, chạy 179 ca | Đỏ lại từ 6 đến 61 ca mỗi phần |
| Chạy toàn bộ | 16.951 ca, 38 đỏ, không ca nào mới đỏ |
| Test cũ được giữ, `tests/`, test giao diện, ràng buộc CSDL | Đều đạt |
| Thử trên trình duyệt với CSDL riêng | Đăng nhập, MH-04 tải đủ tệp và phông chữ. Nút Xuất CSV ghi tên trẻ chứa tab và `=1+1` thành chữ |

Đợt sáu (L17):

| Việc kiểm | Kết quả |
|---|---|
| Chạy `test_37_time.py` trên mã trước khi sửa | 69 trong 108 ca đỏ |
| Sau khi sửa, chạy 10 lượt 108 ca | Đạt cả 10 lượt |
| Gỡ bản sửa trên bản sao | 69 ca đỏ lại |
| Chạy toàn bộ | 17.059 ca, 20 đỏ, không ca nào mới đỏ |
| Test cũ được giữ, `tests/`, test giao diện, ràng buộc CSDL | 404, 256, 9 ca và các phép kiểm ràng buộc, đều đạt |
| Quét chỉ đọc CSDL demo đang dùng | Không có giá trị giờ nào kèm múi giờ |

Đợt bảy (L23, L24, L29, L31):

| Việc kiểm | Kết quả |
|---|---|
| Chạy `test_38_guards.py` trên mã trước khi sửa | 64 trong 106 ca đỏ |
| Sau khi sửa, chạy 10 lượt 106 ca | Đạt cả 10 lượt |
| Gỡ riêng từng phần trên bản sao, 13 lần | Lần nào cũng có ca đỏ, từ 1 đến 26 ca |
| Chạy toàn bộ | 17.165 ca, 14 đỏ, không ca nào mới đỏ, 6 ca chuyển xanh |
| Test cũ được giữ, `tests/`, test giao diện, ràng buộc CSDL | 404, 256, 9 ca và các phép kiểm ràng buộc, đều đạt |
| Thử trên trình duyệt với CSDL riêng | Gửi đơn nghỉ 19–23/10 được, đơn 26/10 bị từ chối kèm lý do. Ba lỗi còn lại không thử trên trình duyệt |
| Quét chỉ đọc CSDL demo đang dùng | Không có dữ liệu sai do bốn lỗi này |

Đợt tám (L22, L27, L28):

| Việc kiểm | Kết quả |
|---|---|
| Chạy toàn bộ | 17.315 ca, 11 đỏ, không ca nào mới đỏ, 3 ca chuyển xanh |
| `test_39_duplicates.py` | 75 ca, đều đạt. Chạy lặp 10 lượt trên bản trước lần chỉnh cuối: đạt cả 10 |
| Gỡ riêng từng phần của bản cuối trên bản sao, 20 lần | Lần nào cũng có ca đỏ, từ 1 đến 34 ca |
| Test cũ được giữ, `tests/`, test giao diện, ràng buộc CSDL | 404, 256, 9 ca và các phép kiểm ràng buộc, đều đạt |
| Thử trên trình duyệt với CSDL riêng | MH-04: lập mới, mở lại nháp và sửa hồ sơ trẻ đều báo trùng, hiện ô căn cứ, ghi căn cứ thì lưu được kèm cảnh báo; lịch sử hồ sơ hiện dòng "Đối chiếu trùng" |
| Quét chỉ đọc CSDL demo đang dùng | Không có trẻ trùng, không có phạm vi báo cáo viết khác |

Đợt chín (L21, L25, L30, L35–L39):

| Việc kiểm | Kết quả |
|---|---|
| Chạy toàn bộ | 17.486 ca, 2 đỏ, không ca nào mới đỏ, 9 ca chuyển xanh. Sau đó thêm 1 ca đổi chủ nhiệm, chỉ chạy lại các tệp liên quan |
| `test_40_remaining.py` | 85 ca, đều đạt |
| Gỡ riêng từng phần trên bản sao, 29 lần | Lần nào cũng có ca đỏ, từ 1 đến 19 ca |
| Test cũ được giữ, `tests/`, test giao diện, ràng buộc CSDL | 404, 256, 9 ca và các phép kiểm ràng buộc, đều đạt |
| Thử trên trình duyệt với CSDL riêng | MH-02 lập loại báo cáo, MH-04 ghi thiếu sổ tiêm chủng cho hồ sơ đã duyệt, MH-06 cảnh báo trùng, MH-07 báo trùng ca ngay ô giáo viên, MH-12 và MH-13 hiện giám hộ chính, MH-14 hiện nhãn đang cập nhật. Đổi chéo chủ nhiệm chỉ kiểm qua API |
| Quét chỉ đọc CSDL demo đang dùng | Không có nhân sự trùng, chưa có loại báo cáo, không có phương án chưa duyệt |

Đợt mười (L33):

| Việc kiểm | Kết quả |
|---|---|
| Chạy toàn bộ | 17.771 ca, 1 đỏ (L34), không ca nào mới đỏ, 1 ca chuyển xanh |
| Gỡ riêng từng phần trên bản sao, 27 lần | Lần nào cũng có ca đỏ, từ 1 đến 21 ca |
| Test cũ được giữ, `tests/`, test giao diện, ràng buộc CSDL | 404, 256, 9 ca và các phép kiểm ràng buộc, đều đạt. Một unit test dùng bản ghi giả thiếu cột `nguoi_lap` nên đã bổ sung cột và ca tự xác nhận |
| Nâng cấp hai lần bản sao CSDL demo đang dùng | Thêm bảng `CAP_HE_THONG_CON` và các cột người lập, người trình. Lần hai không đổi gì, khóa ngoại toàn vẹn |
| Thử trên trình duyệt với CSDL riêng | MH-01 cấp, báo trùng ngay tại ô, xem chi tiết, thu hồi; `vp.ngoc` chuyển sang Kế toán ở trang chủ, mở MH-13; bị thu hồi thì về màn hình Văn phòng kèm lý do. Lúc thử phát hiện và sửa hai lỗi của màn hình mới: hiện số nội bộ, điền sẵn lý do cấp vào ô lý do thu hồi |

Đợt mười một (L34):

| Việc kiểm | Kết quả |
|---|---|
| Chạy toàn bộ | 17.986 ca, không ca nào đỏ |
| Gỡ riêng từng phần trên bản sao, 29 lần | Lần nào cũng có ca đỏ, từ 1 đến 16 ca |
| Test cũ được giữ, `tests/`, test giao diện, ràng buộc CSDL | 404, 256, 9 ca và các phép kiểm ràng buộc, đều đạt. Một unit test dùng kho giả đã bổ sung ghi chú dòng |
| Nâng cấp hai lần bản sao CSDL demo đang dùng | Thêm hai bảng, lần hai không đổi gì, khóa ngoại toàn vẹn |
| Thử trên trình duyệt với CSDL riêng | Giáo viên lập báo cáo kèm tệp, bị báo đúng khi tệp quá lớn, rỗng, quá số lượng, giả đuôi; ghi chú một trẻ vắng; gửi. Hiệu trưởng đọc ghi chú, tải tệp, yêu cầu bổ sung. Giáo viên lập phiên 2, bỏ một tệp. Khung 390 px không tràn ngang |

Điều kiện để chạy lại giống nhau: mỗi ca dùng bản CSDL riêng, đồng hồ máy chủ đặt bằng `api.at(ngày, giờ)`, không gọi mạng ngoài, không dùng số ngẫu nhiên. Môi trường: Windows 11, Python 3.11.9, SQLite 3.45.1.

Cả 39 lỗi đã sửa.

## 8. Phần chưa phủ

### 8.1. Có trong tài liệu nhưng hệ thống chưa có chức năng để kiểm

- Khóa kỳ chuyên cần (F1.3.4), đối chiếu ngân hàng, trả trẻ theo nhóm.
- Tệp minh chứng khi báo nghỉ, gửi OTP qua email hoặc SMS.
- Ban giám hiệu trả lại biến động nhân sự (UC-04).

### 8.2. Chưa kiểm hoặc mới kiểm một phần

- Độ phủ `src/` là 92% dòng và nhánh, đo trước khi thêm `test_31_cross.py`, chưa đo lại. Thấp nhất: nâng cấp CSDL cũ `schema.py` 28%, `export_view.py` 43% (đã viết bù sau lần đo), tạo tài khoản mẫu `demo_accounts.py` 60%, cấu hình hỏng `config.py` 79%, `http_server.py` 80%.
- Giá trị hợp lệ tại biên và giữa miền sinh tự động trong `test_10_input.py` chỉ khẳng định "không bị báo sai định dạng và không lỗi máy chủ", vì kết quả còn phụ thuộc nghiệp vụ. Mã trạng thái chính xác được khẳng định ở các tệp nghiệp vụ, không phải cho mọi trường.
- Không kiểm tổ hợp của mọi trường với nhau.
- Đồng thời: chỉ vài yêu cầu song song cho thu tiền, cấn trừ, duyệt, chốt suất. Chưa thử tải, chạy dài, mất điện giữa giao dịch.
- Tệp Excel xuất ra chỉ đọc bằng thư viện, chưa mở bằng Excel. Giao diện trình duyệt ngoài phạm vi.
- Cột `luc_cap_nhat` do trigger ghi theo giờ thật của máy, không theo đồng hồ nghiệp vụ. Mới ghi nhận, chưa có test.

### 8.3. Giới hạn của các bản sửa

- Tệp đính kèm chưa được quét mã độc. Hệ thống chỉ đối chiếu đuôi với phần đầu hoặc mục lục của tệp, và luôn trả về dạng tải xuống.
- Mỗi phiên báo cáo giữ bản tệp riêng trong CSDL, nên nhiều phiên cùng tệp thì CSDL lớn theo.
- Bản xuất Excel, CSV của báo cáo chưa có ghi chú theo dòng và danh sách tệp.
- Báo cáo lập trước bản sửa L34 không có ghi chú dòng. Muốn bổ sung phải lập phiên mới.
- Màn hình chỉ làm việc với ngày của máy chủ. Muốn xem hoặc khóa bù một ngày cũ phải khởi động lại máy chủ với `--day`.
- Nghỉ dài ngày hồi tố, trùng ngày đã có dòng chuyên cần, vẫn bị từ chối.
- Khoản giảm trừ lớn hơn tổng các khoản của bảng thì phần thừa nằm lại ở dòng âm, chưa chuyển sang kỳ sau.
- Bảng đã thu đủ trước khi nâng cấp mà có quyết toán âm thì dòng tiền ăn có thể hiện nợ âm.
- Giám hộ phụ không còn được gợi ý làm người báo nghỉ. Vẫn gõ tay được.
- Chưa có kênh gửi mã OTP thật. Người dùng phải hỏi người quản trị máy chủ.
- Điều kiện bằng cấp đọc từ chữ trong loại, tên, chuyên ngành của văn bằng. Bằng ghi tắt (ví dụ `CĐSPMN`) không được nhận ra. Hồ sơ nhân sự chưa có trường "được giao đứng lớp" nên chưa kiểm điều kiện này.
- Tên giấy tờ bắt buộc cũng nhận theo chữ. Viết tắt hoặc tên khác hẳn bị coi là thiếu.
- CSDL thật đang dùng mà nhân sự chưa có biến động `Đang làm` được xác nhận thì người đó vẫn đăng nhập được, nhưng không được phân công và không mở lại được tài khoản đã khóa. Chỉ dữ liệu mẫu được tự bổ sung.
- Các dòng `Vắng có phép` đã ghi từ báo nghỉ trước bản sửa L20 được giữ nguyên, không có tên người kết luận. Đề nghị cũ còn chờ duyệt với kết quả `Vắng có phép` theo báo nghỉ sẽ không duyệt được, phải từ chối và lập lại kèm kết luận.
- Sau khóa, kết luận đã duyệt đổi được sang loại vắng khác nhưng không rút về `Chờ xác minh` được.
- Bảng đã phát hành trước bản sửa L26 không được trừ lùi. Kế toán cấn trừ tay hoặc để dư sang bảng sau.
- Phiếu hoàn còn chờ duyệt không giữ chỗ số dư. Phát hành bảng trước khi duyệt thì dư bị trừ hết và phiếu hoàn không duyệt được, phải từ chối.
- Một biên lai nguồn chỉ cấn trừ tay vào một khoản được một lần (ràng buộc duy nhất của CSDL). Khoản đã trừ, bị giảm rồi lại tăng thì lần cấn tay thứ hai từ cùng biên lai bị từ chối 409; dư vẫn trừ được vào bảng sau hoặc hoàn lại.
- Nhập hồ sơ bằng tệp vẫn từ chối trẻ trùng họ tên và ngày sinh, kể cả khi khác số định danh. Trẻ đó phải lập trên MH-04.
- Duyệt đề nghị sửa ngày sinh không kiểm trùng trẻ.
- Báo cáo và kế hoạch đã lưu trước bản sửa L22 với phạm vi viết khác không được đổi lại.
- Đơn nghỉ ngắn liền với một đợt tạm nghỉ (MH-06) không cộng vào nhau; tài liệu chưa quy định.
- Đơn chờ duyệt cũng được tính. Đơn trước bị từ chối thì giáo viên gửi lại đơn sau.
- Lịch nghỉ của trường được duyệt sau khi hai đơn đã duyệt thì hệ thống không rà lại hai đơn đó.
- Dòng chuyên cần đã ghi trước bản sửa L21 giữ nguyên cờ đến muộn cũ.
- Đổi chéo ba chủ nhiệm trở lên (A sang B, B sang C, C sang A) dùng chung ngoại lệ đổi chéo nhưng chưa có test.
- Mở lớp năm học và đề nghị đổi chủ nhiệm vẫn chỉ cảnh báo trùng lịch khi lập, chặn khi duyệt.
- Nhập tệp vẫn không có hồ sơ nhân sự nên không có cảnh báo trùng ở đó.
- Biên lai chưa có trường người nộp và mã giao dịch, dù UC-07 bước 3 có nêu. Kế toán xem được giám hộ chính nhưng chưa ghi được người nộp khác.
- Chưa đổi được hệ thống con chính của một tài khoản. Chỉ cấp thêm và thu hồi phần cấp thêm.
- Hồ sơ lập trước bản sửa L33 không có tên người lập, người trình nên không chặn tự duyệt được. Hồ sơ đó vẫn duyệt được bình thường.
- Người chỉ sửa một bản nháp bảng phải thu hoặc thực đơn mà không lập, không trình thì không bị coi là người lập.
- Ban giám hiệu vẫn tự duyệt được danh mục và lớp do mình lập (câu hỏi H7 trong kế hoạch, nhóm chưa chốt).
- Chưa kiểm: phản hồi về sớm ghi trên phiên thực đơn cũ có chuyển sang phiên mới cùng bữa hay không.

### 8.4. Tài liệu chưa quy định, chỉ là khuyến nghị

- Khóa tạm sau nhiều lần đăng nhập sai; giới hạn số lần thử và ghi nhật ký khi xem CCCD đầy đủ.
- Định dạng điện thoại, CCCD; độ dài tối đa của mật khẩu; người lập tự duyệt danh mục và tự xác nhận nhân sự.
- Mã kỳ thu không khớp khoảng ngày vẫn được nhận.
- Sửa nhân sự mà bỏ trống trường tùy chọn thì xóa giá trị cũ.
- Khóa điểm danh vào cuối tuần hoặc ngày nghỉ.
- `GET` vào tuyến thao tác trả 404 thay vì 405.
- Báo cáo tháng 10 bị đánh dấu `Cần cập nhật` khi trẻ thôi học từ 01/11.

### 8.5. Tài liệu còn mâu thuẫn

Nhóm đã chốt: giáo viên ghi lượt đón sau 09:00 thì chuyên cần đổi ngay. QT-DD-03, QT-DD-05, QT-DT-06 và bảng ca kiểm thử của UC-14 vẫn ghi phải chờ duyệt. Test theo quyết định đã chốt. Cần sửa tài liệu cho khớp.

## 9. Test cũ trong `tests_api/`

Đã đọc 362 hàm. Giữ 146 hàm (404 ca), loại 216 hàm. Lý do từng hàm nằm ở `tests_backend/OLD_TESTS.md`. Nguyên nhân loại nhiều nhất: dựa vào `?date=`, `?time=` (lỗi L02), nhận nhiều mã trạng thái cùng lúc, lấy kết quả mong đợi từ `src/`. Tệp cũ còn nguyên, chưa xóa.
