# Kế hoạch kiểm thử API backend

Trạng thái: **đã duyệt và thực hiện xong ngày 23/12/2026**. Bộ test ở `tests_backend/`, kết quả và lỗi ở [báo cáo kiểm thử](test-report-api.md). Mục 1–4 giữ nguyên như lúc khảo sát.

Quyết định khi duyệt: H1 giáo viên ghi lượt đón sau khóa thì chuyên cần đổi ngay; H2 tài liệu đúng; H3 là lỗi, có test riêng. Test phải bao trùm mọi trường hợp. Test cũ chỉ giữ hàm nào chứng minh được là đúng: 146 trên 362 hàm, lý do từng hàm ở `tests_backend/OLD_TESTS.md`.

Mục tiêu là tìm lỗi. Test đỏ do hệ thống sai được giữ đỏ và ghi vào báo cáo lỗi, không dùng `skip` hay `xfail` để che.

## 1. Hệ thống được kiểm thử

| Mục | Kết quả khảo sát |
|---|---|
| Framework | Không dùng framework web. `http.server.ThreadingHTTPServer` của Python 3.11, bộ định tuyến tự viết trong `src/presentation/http_server.py` |
| CSDL | SQLite, bảng `STRICT`, có `CHECK`, `UNIQUE`, trigger và 3 view công nợ. Dựng từ `database/schema_sqlite.sql`, `seed_demo.sql`, `seed_demo_rosters.sql` |
| Xác thực | `POST /api/login` trả token. Các lệnh sau gửi token ở header `X-Session-Token`. Phiên giữ trong bộ nhớ, hết hạn sau 480 phút |
| Phân quyền | 8 vai cơ bản gắn với tài khoản, có thể cấp thêm hệ thống con cho người kiêm nhiệm; 5 vai được cấp thêm theo lớp và thời gian. Header `X-Demo-Role` chọn vai trong số vai của tài khoản. MH-04, 08, 09, 10, 11 giới hạn theo lớp |
| Ngày nghiệp vụ | Lấy từ tham số `?date=` và `?time=` do phía gọi gửi lên |
| Quy mô | 17 tuyến HTTP, 109 thao tác, 459 trường đầu vào, 4 loại nhập lô |

Viết tắt vai: `gv*` = ba tài khoản giáo viên `gv`, `gv2`, `gv3`; `truc` nhân sự trực; `nh` duyệt nhận trẻ hộ; `hy` duyệt hủy lượt trả; `cc` duyệt chuyên cần; `td` duyệt thực đơn.

## 2. Bảng endpoint

### 2.1. Tuyến HTTP

Mọi tuyến còn có thể trả 403 khi `Host` hoặc `Origin` không hợp lệ. Lỗi có dạng `{"error": ..., "field": ...?}`.

| # | Phương thức | Đường dẫn | Quyền | Đầu vào | Mã trả về |
|---|---|---|---|---|---|
| 1 | GET | `/api/health` | Công khai | – | 200, 503 |
| 2 | GET | `/api/demo` | Công khai, token tùy chọn | `date`, `time` | 200, 400, 401 |
| 3 | POST | `/api/login` | Công khai | `ten_dang_nhap`, `mat_khau` | 200, 400, 401, 415 |
| 4 | POST | `/api/logout` | Không kiểm token | – | 200 |
| 5 | POST | `/api/password` | Có token | `mat_khau_hien_tai`, `mat_khau_moi` | 200, 400, 401, 403, 415 |
| 6 | POST | `/api/password/forgot` | Công khai | `dinh_danh` | 200, 400, 415 |
| 7 | POST | `/api/password/reset` | Công khai | `dinh_danh`, `otp`, `mat_khau_moi` | 200, 400, 409, 415 |
| 8 | GET | `/api/inbox` | Mọi vai | `date`, `time` | 200, 401, 403 |
| 9 | GET | `/api/inbox/export` | Mọi vai | `format=xlsx\|csv` | 200, 400, 401, 403 |
| 10 | GET | `/api/screens/{NN}` | Theo bảng 2.2 | `date`, `time`, `group`, `status` | 200, 400, 401, 403, 404 |
| 11 | GET | `/api/screens/{NN}/export` | Theo bảng 2.2 | `panel`, `format`, bộ lọc | 200, 400, 401, 403, 404 |
| 12 | GET | `/api/screens/08/pickup/{id}/cccd` | `gv*`, `truc` có quyền `DOI_CHIEU_CCCD` tại lớp, đúng ngày | `id` | 200, 401, 403, 404 |
| 13 | GET | `/api/screens/{NN}/imports/{kind}/template` | Vai nhập lô | `format` | 200, 400, 401, 403, 404 |
| 14 | POST | `/api/screens/{NN}/imports/{kind}/preview` | Vai nhập lô | Tệp ≤ 1 MiB, ≤ 500 dòng | 200, 400, 401, 403, 404, 415 |
| 15 | POST | `/api/screens/{NN}/imports/{kind}/commit` | Vai nhập lô | Như trên | 200, 400, 401, 403, 404, 409, 415 |
| 16 | POST | `/api/screens/{NN}/actions/{key}` | Theo bảng 2.3 | JSON ≤ 32.768 byte; `report`, `report_edit` thêm chỗ cho 5 tệp 1 MiB | 200, 400, 401, 403, 404, 409, 415 |
| 17 | GET | `/api/screens/14/files/{id}` | Người lập phiên; BGH sau khi phiên đã gửi | `id` | 200, 401, 403, 404 |

Loại nhập lô: `intakes` (MH-04, `vp`), `placements` (MH-05, `vp`), `catalog` (MH-02, `bgh`, `deputy`, `kt`), `holidays` (MH-03, `bgh`, `deputy`). PUT, PATCH, DELETE, OPTIONS trả 405.

### 2.2. Quyền mở màn hình

| Màn hình | Vai được mở |
|---|---|
| MH-01 | bgh |
| MH-02 | bgh, deputy, vp, kt |
| MH-03 | bgh, deputy |
| MH-04 | bgh, deputy, vp, gv* |
| MH-05 | bgh, deputy, vp |
| MH-06 | bgh, deputy, vp |
| MH-07 | bgh, deputy, vp, gv* |
| MH-08 | vp, gv*, truc, nh, hy |
| MH-09 | gv*, cc |
| MH-10 | bgh, deputy, bep, gv*, td |
| MH-11 | bep, gv* |
| MH-12 | bgh, deputy, kt |
| MH-13 | bgh, deputy, kt |
| MH-14 | bgh, deputy, vp, kt, bep, gv* |

### 2.3. 109 thao tác (tuyến 16)

Dấu `?` là trường không bắt buộc. Mã chung: 200 thành công, 400 sai dữ liệu, 401 thiếu hoặc sai token, 403 sai vai, sai lớp hoặc tự duyệt, 404 không có bản ghi, 409 vi phạm quy tắc hoặc trạng thái đã đổi.

Cột vai đọc từ mã nguồn, chỉ dùng để khảo sát. Khi viết test, vai mong đợi được chép tay từ tài liệu phân tích rồi so với cột này.

| MH | Thao tác | Tên | Vai | Đầu vào | Ưu tiên |
|---|---|---|---|---|---|
| 01 | `account` | Tạo tài khoản | bgh | `nhanSu`:số, `ten_dang_nhap`:chữ, `password`:mật khẩu, `vai_tro_co_ban`?:chọn | P0 |
| 01 | `account_state` | Khóa hoặc mở tài khoản | bgh | `id`:số, `trang_thai`:chọn, `ly_do`:chữ | P0 |
| 01 | `grant` | Cấp quyền | bgh | `taiKhoan`:số, `quyen`:số, `lop`?:số, `vai_tro`:chữ, `tu_ngay`:ngày, `bat_dau`?:giờ, `den_ngay`?:ngày, `ket_thuc`?:giờ | P0 |
| 01 | `password` | Đặt lại mật khẩu | bgh | `id`:số, `password`:mật khẩu | P0 |
| 01 | `revoke` | Thu hồi quyền | bgh | `id`:số | P0 |
| 01 | `subsystem_grant` | Cấp thêm hệ thống con | bgh | `taiKhoan`:số, `vai_tro`:chọn, `ly_do`:chữ | P0 |
| 01 | `subsystem_revoke` | Thu hồi hệ thống con | bgh | `id`:số, `ly_do`:chữ | P0 |
| 02 | `catalog` | Lập mục danh mục | bgh, deputy, kt | `loai`:chọn, `ma`:chữ, `gia_tri`:chữ, `tu_ngay`:ngày, `den_ngay`?:ngày, `chi_tieu`?:chọn, `bo_phan`?:chọn, `pham_vi`?:chữ, `ky`?:tháng, `han_gui`?:ngày (năm trường cuối bắt buộc với `Loại báo cáo`) | P0 |
| 02 | `catalog_approve` | Duyệt mục danh mục | bgh, deputy | `id`:số, `xac_nhan`?:chọn | P0 |
| 02 | `catalog_cancel` | Hủy nháp danh mục | bgh, deputy, kt | `id`:số | P1 |
| 02 | `catalog_end` | Ngừng áp dụng danh mục | bgh, deputy | `id`:số, `den_ngay`:ngày, `xac_nhan`?:chọn | P0 |
| 02 | `catalog_submit` | Trình mục danh mục | bgh, deputy, kt | `id`:số | P1 |
| 02 | `class` | Lập lớp | bgh, deputy, vp | `ma`:chữ, `nam_hoc`:chữ, `nhom_tuoi`:chữ, `chi_tieu`:số, `tu_ngay`:ngày, `den_ngay`?:ngày | P1 |
| 02 | `class_approve` | Duyệt hiệu lực lớp | bgh, deputy | `id`:số, `quyet_dinh`:chữ | P1 |
| 02 | `class_cancel` | Hủy hiệu lực lớp nháp | bgh, deputy, vp | `id`:số | P1 |
| 02 | `class_end` | Ngừng lớp | bgh, deputy | `id`:số, `den_ngay`:ngày | P1 |
| 02 | `class_revise` | Lập kỳ chỉ tiêu mới | bgh, deputy, vp | `lop`:số, `chi_tieu`:số, `tu_ngay`:ngày, `den_ngay`?:ngày | P1 |
| 02 | `waiver` | Trình miễn giảm theo trẻ | kt | `tre`:số, `loai`:số, `muc_tien`?:số, `ty_le`?:số, `khoan_ap_dung`:chọn, `can_cu`:chữ, `tu_ky`:tháng, `den_ky`?:tháng | P0 |
| 02 | `waiver_decide` | Quyết định miễn giảm | bgh, deputy | `id`:số, `quyet_dinh`:chọn | P0 |
| 02 | `waiver_revoke` | Thu hồi miễn giảm | bgh, deputy | `id`:số, `ly_do`:chữ | P0 |
| 03 | `config` | Áp dụng phiên cấu hình mới | bgh, deputy | `tu_ngay`:ngày, `xac_nhan`?:chọn, `don_tu`:giờ, `don_den`:giờ, `tra_tu`:giờ, `tra_den`:giờ, `ban_giao`:giờ, `khoa_ngay`:giờ, `chot_sang`:giờ, `chot_trua`:giờ, `chot_xe`:giờ, `nguon_sang`:chọn, `nguon_trua`:chọn, `nguon_xe`:chọn, `dinh_muc_sang`:chữ, `dinh_muc_trua`:chữ, `dinh_muc_xe`:chữ | P1 |
| 04 | `authorization` | Ghi ủy quyền cố định | vp | `giamHo`:số, `nguoiNhan`:số, `so_giay`:chữ, `tu_ngay`:ngày, `den_ngay`:ngày, `can_cu`:chữ | P0 |
| 04 | `authorization_replace` | Gia hạn hoặc thay thế ủy quyền | vp | `id`:số, `giamHo`:số, `nguoiNhan`:số, `so_giay`:chữ, `tu_ngay`:ngày, `den_ngay`:ngày, `can_cu`:chữ | P0 |
| 04 | `authorization_revoke` | Thu hồi ủy quyền | vp | `id`:số, `can_cu`?:chữ | P0 |
| 04 | `birthdate_decide` | Quyết định sửa ngày sinh | bgh | `id`:số, `quyet_dinh`:chọn, `ly_do`?:chữ | P0 |
| 04 | `birthdate_request` | Đề nghị sửa ngày sinh | vp | `tre`:số, `ngay_sinh`:ngày, `can_cu`:chữ | P0 |
| 04 | `care` | Ghi lưu ý chăm sóc | vp, gv* | `tre`:số, `noi_dung`:chữ, `can_cu`:chữ, `tu_ngay`:ngày, `den_ngay`?:ngày | P0 |
| 04 | `care_confirm` | Xác nhận lưu ý chăm sóc | deputy | `id`:số | P0 |
| 04 | `care_end` | Kết thúc sớm lưu ý chăm sóc | vp | `id`:số, `den_ngay`:ngày, `ly_do`:chữ | P0 |
| 04 | `care_reject` | Từ chối lưu ý chăm sóc | deputy | `id`:số, `ly_do`:chữ | P0 |
| 04 | `child_edit` | Sửa hồ sơ trẻ | vp | `id`:số, `ho_ten`:chữ, `dinh_danh`?:chữ, `khac_tre`?:chữ, `can_cu`:chữ | P0 |
| 04 | `contact_edit` | Sửa người liên hệ | vp | `id`:số, `ho_ten`:chữ, `quan_he`:chữ, `sdt`:chữ, `dinh_danh`?:chữ, `can_cu`:chữ | P0 |
| 04 | `guardian` | Thêm giám hộ | vp | `tre`:số, `ho_ten`:chữ, `quan_he`:chữ, `sdt`:chữ, `dinh_danh`:chữ, `chinh`:số≥0, `tu_ngay`:ngày | P0 |
| 04 | `guardian_edit` | Sửa quan hệ giám hộ | vp | `id`:số, `quan_he`:chữ, `can_cu`:chữ | P0 |
| 04 | `guardian_main_decide` | Quyết định đổi giám hộ chính | bgh | `id`:số, `quyet_dinh`:chọn, `ly_do`?:chữ | P0 |
| 04 | `guardian_main_request` | Đề nghị đổi giám hộ chính | vp | `id`:số, `can_cu`:chữ | P0 |
| 04 | `intake` | Lưu nháp hồ sơ tiếp nhận | vp | `dot`?:số, `tre`?:số, `ma_tre`?:chữ, `ho_ten`?:chữ, `ngay_sinh`?:ngày, `dinh_danh`?:chữ, `khac_tre`?:chữ, `ma`?:chữ, `kenh`?:chọn, `ngay_du_kien`?:ngày, `ho_ten_giam_ho`?:chữ, `quan_he`?:chữ, `sdt`?:chữ, `dinh_danh_giam_ho`?:chữ, `giay_to`[`id`?:số, `loai`:chữ, `moc_nop`:ngày, `doi_chieu`:chọn, `hen_bo_sung`?:ngày, `ngay_nhan`?:ngày; ≤20 dòng]? | P0 |
| 04 | `intake_decide` | Quyết định tiếp nhận | bgh | `id`:số, `quyet_dinh`:chọn, `ly_do`?:chữ | P0 |
| 04 | `intake_submit` | Trình duyệt hồ sơ tiếp nhận | vp | `dot`?:số, `tre`?:số, `ma_tre`?:chữ, `ho_ten`?:chữ, `ngay_sinh`?:ngày, `dinh_danh`?:chữ, `khac_tre`?:chữ, `ma`?:chữ, `kenh`?:chọn, `ngay_du_kien`?:ngày, `ho_ten_giam_ho`?:chữ, `quan_he`?:chữ, `sdt`?:chữ, `dinh_danh_giam_ho`?:chữ, `giay_to`[`id`?:số, `loai`:chữ, `moc_nop`:ngày, `doi_chieu`:chọn, `hen_bo_sung`?:ngày, `ngay_nhan`?:ngày; ≤20 dòng]? | P0 |
| 04 | `paper` | Bổ sung giấy tờ | vp | `dot`:số, `loai`:chữ, `moc_nop`:ngày, `doi_chieu`:chọn, `hen_bo_sung`?:ngày, `ngay_nhan`?:ngày | P0 |
| 04 | `paper_edit` | Sửa giấy tờ | vp | `id`:số, `loai`:chữ, `moc_nop`:ngày, `doi_chieu`:chọn, `hen_bo_sung`?:ngày, `ngay_nhan`?:ngày, `can_cu`:chữ | P0 |
| 04 | `recipient` | Thêm người được ủy quyền | vp | `ho_ten`:chữ, `quan_he`:chữ, `sdt`:chữ, `dinh_danh`:chữ | P0 |
| 05 | `opening` | Lập hồ sơ mở lớp năm học | vp | `ma`:chữ, `ma_lop`:chữ, `nam_hoc`:chữ, `nhom_tuoi`:chữ, `chi_tieu`:số, `ngay_hieu_luc`:ngày, `lopNguon`?:số, `gvcn`?:số, `ly_do`?:chữ | P1 |
| 05 | `opening_decide` | Quyết định mở lớp | bgh, deputy | `id`:số, `quyet_dinh`:chọn, `so_quyet_dinh`?:chữ, `y_kien`?:chữ | P1 |
| 05 | `opening_line` | Xử lý trẻ trong danh sách chuyển tiếp | vp | `id`:số, `xu_ly`:chọn, `lopDich`?:số, `ghi_chu`?:chữ | P1 |
| 05 | `opening_submit` | Trình mở lớp và GVCN | vp | `id`:số | P1 |
| 05 | `placement` | Trình xếp lớp hoặc biến động | vp | `tre`:số, `lop`?:số, `loai`:chọn, `tu_ngay`:ngày, `den_ngay`?:ngày, `ly_do`:chữ | P1 |
| 05 | `placement_decide` | Quyết định xếp lớp | bgh, deputy | `id`:số, `quyet_dinh`:chọn | P1 |
| 06 | `credential` | Ghi văn bằng | vp | `nhanSu`:số, `so_hieu`:chữ, `loai`:chữ, `ten`?:chữ, `chuyen_nganh`?:chữ, `ngay_cap`:ngày, `han_dung`?:ngày, `doi_chieu`:chữ | P1 |
| 06 | `credential_edit` | Sửa thông tin văn bằng | vp | `id`:số, `loai`:chữ, `ten`?:chữ, `chuyen_nganh`?:chữ, `ngay_cap`:ngày, `han_dung`?:ngày, `doi_chieu`:chữ, `so_hieu`?:chữ, `can_cu`:chữ | P1 |
| 06 | `staff` | Thêm hồ sơ nhân sự | vp | `ma`:chữ, `ho_ten`:chữ, `so_giay`:chữ, `ngay_sinh`:ngày, `loai_giay`:chữ, `chuc_danh`:chữ, `loai_nhan_su`:chữ, `hop_dong`:chữ, `ngay_tiep_nhan`:ngày, `sdt`?:chữ, `email`?:chữ, `dia_chi`?:chữ, `gioi_tinh`?:chữ | P1 |
| 06 | `staff_change` | Trình biến động nhân sự | vp | `nhanSu`:số, `trang_thai`:chọn, `tu_ngay`:ngày, `den_ngay`?:ngày, `can_cu`:chữ | P1 |
| 06 | `staff_confirm` | Xác nhận biến động | bgh, deputy | `id`:số | P1 |
| 06 | `staff_edit` | Sửa hồ sơ nhân sự | vp | `id`:số, `ho_ten`:chữ, `ngay_sinh`:ngày, `loai_giay`:chữ, `chuc_danh`:chữ, `loai_nhan_su`:chữ, `hop_dong`:chữ, `ngay_tiep_nhan`:ngày, `sdt`?:chữ, `email`?:chữ, `dia_chi`?:chữ, `gioi_tinh`?:chữ, `so_giay`?:chữ, `can_cu`:chữ | P1 |
| 06 | `staff_paper` | Bổ sung giấy tờ nhân sự | vp | `nhanSu`:số, `loai`:chữ, `doi_chieu`:chọn, `ngay_nhan`?:ngày | P1 |
| 06 | `staff_paper_edit` | Sửa giấy tờ nhân sự | vp | `id`:số, `loai`:chữ, `doi_chieu`:chọn, `ngay_nhan`?:ngày, `can_cu`:chữ | P1 |
| 07 | `assignment` | Thêm dòng phân công hoặc dạy thay | vp | `lop`:số, `giaoVien`:số, `phuongAn`?:số, `thayThe`?:số, `thayCho`?:số, `donNghi`?:số, `bienDong`?:số, `vai_tro`:chọn, `ca`:chữ, `bat_dau`:giờ, `ket_thuc`:giờ, `tu_ngay`:ngày, `den_ngay`?:ngày | P1 |
| 07 | `assignment_edit` | Sửa hoặc bỏ dòng nháp | vp | `id`:số, `xu_ly`:chọn, `lop`?:số, `giaoVien`?:số, `ca`?:chữ, `bat_dau`?:giờ, `ket_thuc`?:giờ | P1 |
| 07 | `homeroom_change` | Đề nghị đổi GVCN dài hạn | vp | `lop`:số, `giaoVien`:số, `tu_ngay`:ngày, `nguoiBanGiao`?:số, `ly_do`:chữ | P1 |
| 07 | `leave` | Gửi đơn nghỉ ngắn | gv* | `tu_ngay`:ngày, `den_ngay`:ngày, `ly_do`:chữ | P1 |
| 07 | `leave_decide` | Quyết định đơn nghỉ | bgh, deputy | `id`:số, `quyet_dinh`:chọn | P1 |
| 07 | `plan` | Lập phương án | vp | `ma`:chữ, `nam_hoc`:chữ, `ngay_hieu_luc`:ngày, `ly_do`?:chữ | P1 |
| 07 | `plan_decide` | Duyệt hoặc trả lại phương án | bgh, deputy | `id`:số, `quyet_dinh`:chọn, `y_kien`?:chữ | P1 |
| 07 | `plan_submit` | Trình phương án | vp | `id`:số | P1 |
| 07 | `substitute_decide` | Quyết định dạy thay | bgh, deputy | `id`:số, `quyet_dinh`:chọn | P1 |
| 08 | `absence` | Ghi báo nghỉ | vp, gv* | `tre`:số, `tu_ngay`:ngày, `den_ngay`:ngày, `ly_do`:chữ, `kenh`:chọn, `nguoi_bao`:chữ | P0 |
| 08 | `absence_cancel` | Hủy báo nghỉ | vp, gv* | `id`:số, `ly_do`:chữ | P0 |
| 08 | `cancel` | Hủy lượt đón hoặc xin hủy lượt trả | gv*, truc | `id`:số, `ly_do`:chữ | P0 |
| 08 | `cancel_decide` | Quyết định hủy lượt trả | bgh, deputy, hy | `id`:số, `quyet_dinh`:chọn | P0 |
| 08 | `group_arrival` | Ghi đón theo nhóm | gv*, truc | `ds_tre`:chữ, `gio`?:giờ, `ghi_chu`?:chữ | P0 |
| 08 | `group_departure` | Ghi trả theo nhóm | gv*, truc | `ds_tra`:danh sách trẻ, mỗi dòng gồm `tre`:số, `gio`?:giờ, `giamHo`?:số, `uyQuyen`?:số, `yeuCau`?:số, `ghi_chu`?:chữ | P0 |
| 08 | `late_pickup_note` | Ghi người tiếp tục trông và phương án | gv*, truc | `id`:số, `nhanSu`:số, `phuong_an`:chữ | P0 |
| 08 | `pickup_decide` | Quyết định nhận trẻ hộ | bgh, deputy, nh | `id`:số, `quyet_dinh`:chọn, `ly_do`?:chữ | P0 |
| 08 | `pickup_request` | Lập yêu cầu nhận trẻ hộ | gv*, truc | `luotDon`:số, `ho_ten`:chữ, `quan_he`:chữ, `sdt`:chữ, `cccd`:chữ | P0 |
| 08 | `pickup_verify` | Xác minh người nhận hộ | gv*, truc | `id`:số, `kenh_xac_nhan`:chữ, `noi_dung_xac_nhan`:chữ, `cccd`:chữ | P0 |
| 08 | `trip` | Ghi lượt đón hoặc trả | gv*, truc | `tre`:số, `loai`:chọn, `gio`?:giờ, `giamHo`?:số, `uyQuyen`?:số, `yeuCau`?:số, `ghi_chu`?:chữ | P0 |
| 09 | `attendance_decide` | Quyết định điều chỉnh sau khóa | bgh, deputy, cc | `id`:số, `quyet_dinh`:chọn, `ly_do`?:chữ | P0 |
| 09 | `absence_conclude` | Kết luận trẻ vắng | gv* | `tre`:số, `ket_qua`:chọn, `can_cu`:chữ | P0 |
| 09 | `attendance_request` | Đề nghị điều chỉnh hoặc bỏ căn cứ báo nghỉ | gv* | `id`:số, `ly_do`:chữ, `chung_cu`:chữ, `ket_qua`?:chọn | P0 |
| 09 | `lock` | Chốt điểm danh ngày | gv* | `lop`:số | P0 |
| 10 | `announce` | Ghi đã thông báo thực đơn | gv* | `id`:số, `lop`:số | P2 |
| 10 | `dish_edit` | Sửa món trong thực đơn nháp | bep | `id`:số, `mon`:chữ | P2 |
| 10 | `meal` | Thêm bữa ăn vào thực đơn | bep | `thucDon`:số, `ngay`:ngày, `bua`:chọn, `mon`:chữ | P2 |
| 10 | `meal_feedback` | Ghi phản hồi hoặc lịch về sớm | gv* | `tre`:số, `bua`:số, `noi_dung`:chữ, `gio_ve`?:giờ, `di_ung`?:chọn | P2 |
| 10 | `menu` | Lập phiên thực đơn | bep | `tuan`:ngày | P2 |
| 10 | `menu_decide` | Quyết định thực đơn | bgh, deputy, td | `id`:số, `quyet_dinh`:chọn, `ghi_chu`?:chữ | P2 |
| 10 | `menu_submit` | Trình thực đơn | bep | `id`:số | P2 |
| 11 | `meal_adjust` | Đề nghị điều chỉnh suất | gv* | `bangChot`:số, `chiTiet`?:số, `chieu`:chọn, `so_de_nghi`:số, `ly_do`:chữ | P1 |
| 11 | `meal_confirm` | Xác nhận điều chỉnh suất | bep | `id`:số, `so_xac_nhan`:số≥0 | P1 |
| 11 | `meal_count` | Chốt suất theo chuyên cần | gv* | `lop`:số, `bua`:số | P1 |
| 11 | `meal_receive` | Ghi số thực nhận | gv* | `bangChot`:số, `thuc_nhan`:số≥0, `ly_do_lech`?:chữ | P1 |
| 11 | `meal_send` | Ghi số thực giao của bếp | bep | `bangChot`:số, `thuc_giao`:số≥0 | P1 |
| 12 | `bill` | Lập bảng phải thu | kt | `tre`:số, `ky`:số | P0 |
| 12 | `bill_decide` | Duyệt hoặc trả lại bảng thu | bgh, deputy | `id`:số, `quyet_dinh`:chọn, `y_kien`?:chữ (bắt buộc khi trả lại) | P0 |
| 12 | `bill_publish` | Phát hành bảng phải thu | kt | `id`:số | P0 |
| 12 | `bill_submit` | Trình bảng phải thu | kt | `id`:số | P0 |
| 12 | `period_add` | Tạo kỳ thu | kt | `ma`:tháng, `tu_ngay`:ngày, `den_ngay`:ngày, `han_nop`:ngày | P0 |
| 12 | `period_close` | Đóng kỳ thu | kt | `id`:số | P0 |
| 12 | `period_edit` | Cập nhật kỳ thu | kt | `id`:số, `ma`:tháng, `tu_ngay`:ngày, `den_ngay`:ngày, `han_nop`:ngày | P0 |
| 12 | `reconcile` | Đối soát tiền ăn vào bảng nháp | kt | `id`:số, `kyGoc`:số | P0 |
| 13 | `credit` | Cấn trừ dư kỳ sau | kt | `soDu`:số, `khoanDich`:số, `so_tien`:số | P0 |
| 13 | `debt_reminder` | Ghi lần nhắc nợ | kt | `bang`:số, `kenh`:chọn, `noi_dung`:chữ | P0 |
| 13 | `receipt` | Ghi thu và phát hành biên lai | kt | `tre`:số, `so_bien_lai`:chữ, `so_tien`:số, `phuong_thuc`:chọn, `doi_chieu`?:chọn | P0 |
| 13 | `voucher` | Trình chứng từ điều chỉnh hoặc hoàn | kt | `tre`:số, `loai`:chọn, `khoanGoc`?:số, `phieuGoc`?:số, `chieu_dieu_chinh`?:chọn, `so_tien`:số, `giam_chua_thu`?:số≥0, `ly_do`:chữ | P0 |
| 13 | `voucher_decide` | Quyết định và hạch toán chứng từ | bgh, deputy | `id`:số, `quyet_dinh`:chọn, `ly_do`?:chữ | P0 |
| 14 | `report` | Lập báo cáo | vp, kt, bep, gv* | `loai`:chọn, `ten_bao_cao`?:chữ, `hinh_thuc`:chọn, `ky`:tháng, `pham_vi`:chữ, `ma_su_viec`?:chữ, `su_viec`?:chữ, `han_rieng`?:ngày, `tiep_nhan`?:chọn, `ghi_chu`?:chữ, `ghi_chu_dong`?:danh sách ≤ 100, `dinh_kem`?:danh sách ≤ 5 | P1 |
| 14 | `report_decide` | Duyệt hoặc yêu cầu bổ sung | bgh, deputy | `id`:số, `quyet_dinh`:chọn, `noi_dung`?:chữ | P1 |
| 14 | `report_edit` | Cập nhật nháp hoặc lập phiên mới | vp, kt, bep, gv* | `id`:số, `ghi_chu`?:chữ, `ghi_chu_dong`?:danh sách ≤ 100, `dinh_kem`?:danh sách ≤ 5, `bo_dinh_kem`?:danh sách ≤ 5 | P1 |
| 14 | `report_send` | Gửi và khóa ảnh chụp | vp, kt, bep, gv* | `id`:số | P1 |

## 3. Vì sao không dùng lại `tests_api/`

Đã đọc mã và danh sách test của bộ cũ, chưa chạy lại.

| # | Điểm yếu | Bằng chứng |
|---|---|---|
| 1 | Kết quả mong đợi lấy từ chính mã đang kiểm. Mã sai thì test vẫn xanh | `tests_api/spec.py` đọc vai và trường từ `src/`; `test_03` và `test_04` dùng lại để so |
| 2 | Số lượng lớn nhưng dồn vào kiểm tra kiểu dữ liệu và vai | `test_03` + `test_04` có 1.290/2.257 test (57%). Tiền có 110, nghiệp vụ NV02, 03, 05, 08 có 101 |
| 3 | Test khóa hành vi sai tài liệu | `test_07_domain.py:41` khẳng định đến đúng 08:30 là không muộn. QT-DT-06, UC-08 bước 6, UC-13 bước 2 ghi từ 08:30 là đến muộn |
| 4 | Test không kiểm điều tên nó nói | `test_07_domain.py:266` tên là luồng nhận hộ đầy đủ nhưng thiếu trường bắt buộc `cccd` khi xác minh, chấp nhận cả 200 lẫn 400, và dừng trước bước duyệt và trả trẻ |
| 5 | Khẳng định luôn đúng | `test_04_validation.py:167` so số trẻ với chính nó |
| 6 | Khẳng định lỏng | Nhiều chỗ nhận một trong 3–5 mã trạng thái, ví dụ `(200, 400, 409)`, `(200, 400, 403, 404, 409)` |
| 7 | Phần lớn chạy ở chế độ không cần token, khác cấu hình phát hành | `conftest.py:44` bật `allow_role_header`; chỉ khoảng 33 hàm test dùng fixture chế độ token |
| 8 | Dùng chung CSDL trong một module, kể cả test gửi dữ liệu hợp lệ | Fixture `shared` ở `test_04` (`test_valid_boundary...`, `test_optional_fields...`) |
| 9 | Đối soát tiền ăn không có ca thành công | `test_05_money.py:605` chỉ có một mã 409 và hai mã 404, không kiểm số tiền nào |
| 10 | Chưa có nghiệp vụ suất ăn, tiếp nhận hồ sơ, thực đơn, dạy thay, nhập lô ba loại | `tests_api/COVERAGE.md`, mục "Chưa phủ" |

## 4. Điểm nghi có lỗi

Đây là **giả thuyết từ đọc mã, chưa chạy thử**. Mỗi điểm sẽ có test riêng ở Giai đoạn 2.

| # | Mức dự kiến | Nghi vấn | Căn cứ mong đợi |
|---|---|---|---|
| N1 | Cao | Học phí luôn thu đủ tháng, không tính tỷ lệ khi trẻ vào, thôi hoặc bảo lưu giữa kỳ (`tv2/domain/billing.py:55`) | QT-HP-06, UC-06 bước 4 |
| N2 | Cao | Đối soát tiền ăn dùng số tạm thu trước miễn giảm. Trẻ được giảm tiền ăn có thể bị trừ thừa (`tv2/data/billing.py:53`) | QT-HP-03, QT-HP-05 |
| N3 | Cao | Dòng quyết toán âm không được trừ khi thu tiền, vì chỉ lấy khoản có nợ > 0 (`tv2/data/payments.py:17`). Phụ huynh có thể trả nhiều hơn số phải thu | QT-HP-05 "số âm giảm trừ" |
| N4 | Cao | Đối soát lần hai bị chặn sau khi đã có dòng quyết toán, nên không bù được khi điểm danh đổi hồi tố | QT-HP-05 "đối soát lại" |
| N5 | Trung bình | Số dư có không tự trừ khi lập bảng kỳ sau, kế toán phải cấn trừ tay | QT-HP-07, UC-07 |
| N6 | Cao | Phía gọi tự gửi `date`, `time` nên có thể lùi giờ để sửa điểm danh sau 09:00 hoặc dùng quyền đã hết hạn | QT-DD-03, QT-DT-05 |
| N7 | Cao | Quên mật khẩu trả luôn mã OTP trong phản hồi. Ai biết email là chiếm được tài khoản | NFR bảo mật |
| N8 | Trung bình | Không giới hạn số lần đăng nhập sai; xin OTP mới làm mới lượt thử | NFR bảo mật |
| N9 | Trung bình | Đến đúng 08:30 không bị đánh dấu đến muộn, và mã so với mốc kết thúc đón thay vì mốc bàn giao (`tv1/domain/attendance.py:67`) | QT-DT-06, UC-03 |
| N10 | Trung bình | Có báo nghỉ là tự ghi `Vắng có phép`. Không có thao tác nào ghi `Vắng không phép` | QT-DD-02, UC-13 bước 3 |
| N11 | Trung bình | Báo nghỉ ghi trong khoảng 08:30–09:00 không cập nhật dòng điểm danh đã tạo | QT-DD-02 |
| N12 | Trung bình | Phân công không kiểm tra bằng cao đẳng sư phạm mầm non | QT-NS-02, QT-PC-01 |
| N13 | Trung bình | Xác minh nhận hộ cho thử CCCD không giới hạn; xem CCCD đầy đủ không ghi nhật ký | QT-DT-04, QT-NS-04 |
| N14 | Trung bình | Đề nghị sửa ngày sinh nhận ngày trong tương lai; kiểm trùng trẻ bỏ sót tên Unicode dạng tổ hợp | QT-HS-02, QT-HS-04 |
| N15 | Trung bình | Sửa hồ sơ nhân sự mà bỏ trống trường không bắt buộc thì xóa mất số điện thoại, email cũ | QT-NS-04 |
| N16 | Trung bình | Hai thực đơn đã duyệt cho cùng tuần có thể làm một lớp chốt cùng bữa hai lần | QT-SA-02 |
| N17 | Trung bình | Phạm vi báo cáo viết khác hoa thường cho số liệu 0 hoặc tạo hai báo cáo định kỳ trùng | QT-BC-06 |
| N18 | Thấp | Hai đơn nghỉ 5 ngày liền kề vượt giới hạn 5 ngày liên tục | QT-PC-06 |
| N19 | Thấp | Mã kỳ thu không khớp khoảng ngày, hạn nộp trước ngày bắt đầu vẫn được nhận | QT-HP-01 |
| N20 | Thấp | GET tới tuyến thao tác trả 404 thay vì 405 | Quy ước HTTP |

## 5. Kế hoạch test

### 5.1. Nguyên tắc

- Mỗi test có một CSDL tạm riêng, chép từ bản mẫu dựng một lần, xóa khi xong. Không mở `database/kindergarten_demo.db`. Đầu và cuối phiên chạy so mã băm của `src/` và `database/` để chứng minh không bị đổi.
- Chạy qua máy chủ HTTP thật với cấu hình phát hành: bắt buộc token, đăng nhập bằng mật khẩu.
- Kết quả mong đợi lấy từ tài liệu (`docs/survey/`, `docs/analysis/`). Mỗi test ghi mã `QT-…` hoặc `UC-…`. Bảng quyền chép tay từ tài liệu. Số tiền tính tay, ghi sẵn thành số.
- Mỗi test khẳng định đúng một mã trạng thái, nội dung phản hồi và dữ liệu trong CSDL. Lệnh bị từ chối phải để CSDL nguyên vẹn.
- Dữ liệu tạo bằng hàm dựng, không gắn cứng ID của dữ liệu mẫu.
- Không gọi mã trong `src/` để tính kết quả mong đợi.

### 5.2. Từ biên đến trung tâm

Mỗi trường có miền giá trị được thử đủ 7 điểm: `min−1`, `min`, `min+1`, giữa miền, `max−1`, `max`, `max+1`, cộng các lớp giá trị sai.

| Loại | Điểm thử |
|---|---|
| Số, tiền (1 … 999.999.999.999) | 0, 1, 2, 3.700.000, max−1, max, max+1; −1; 1,5; chuỗi; `true`; `null` |
| Số cho phép 0 | −1, 0, 1, giữa, max−1, max, max+1 |
| Tỷ lệ miễn giảm (1 … 100) | 0, 1, 2, 50, 99, 100, 101 |
| Chữ (1 … 2.000 ký tự) | rỗng, toàn dấu cách, 1, 2, 1.000, 1.999, 2.000, 2.001; tiếng Việt dựng sẵn và tổ hợp; ký tự điều khiển |
| Mật khẩu (từ 8 ký tự) | 7, 8, 9, 20, dài |
| OTP (5 phút, 5 lần) | phút 4:59, 5:00, 5:01; lần sai 4, 5, 6 |
| Phiên (480 phút) | 479, 480, 481 phút |
| Mốc giờ 07:45, 08:30, 09:00, 09:15, 14:00, 16:00, 17:30 | trước 1 phút, đúng mốc, sau 1 phút, giữa hai mốc |
| Ngày hiệu lực | trước ngày đầu, ngày đầu, giữa, ngày cuối, sau ngày cuối; 28/02, 29/02, 31/12, 01/01, cuối tuần, ngày nghỉ lễ |
| Sĩ số theo nhóm tuổi (20, 25, 30, 35) | 0, 1, giữa, chỉ tiêu −1, đúng chỉ tiêu, chỉ tiêu +1 |
| Nghỉ ngắn (1 … 5 ngày làm việc) | 0, 1, 2, 3, 4, 5, 6 |
| Danh sách, nhập lô | 0, 1, 2, giữa, max−1, max, max+1 (35 trẻ, 20 dòng, 500 dòng) |
| Kích thước | thân 32.767, 32.768, 32.769 byte; tệp 1 MiB −1, đúng, +1 byte |

Khi nhiều điều kiện tác động nhau, thử từng điều kiện sai riêng lẻ và các tổ hợp dễ gây lỗi.

### 5.3. Thứ tự ưu tiên

| Đợt | Nhóm | Nội dung chính |
|---|---|---|
| P0-1 | Tiền: MH-12, MH-13, miễn giảm MH-02 | Lập bảng, tỷ lệ theo ngày, miễn giảm, đối soát, thu và phân bổ kỳ cũ trước, dư có, chứng từ, hoàn tiền, thu đồng thời. Sau mỗi chuỗi: tổng thu = phân bổ + dư + hoàn; phải thu không âm |
| P0-2 | Dữ liệu cá nhân: MH-04, CCCD, xuất tệp | Che số, phạm vi lớp, đổi ID để xem trẻ lớp khác, mật khẩu băm không lộ, tiếp nhận, giám hộ, ủy quyền, lưu ý dị ứng |
| P0-3 | Xác thực và phân quyền: MH-01 | 401, 403, phiên, OTP, đổi mật khẩu, giả vai, quyền theo thời gian, tự duyệt, tài khoản bị khóa giữa phiên, 109 thao tác theo vai |
| P0-4 | An toàn trẻ: MH-08, MH-09 | Đón, trả, báo nghỉ, nhận hộ đủ luồng, hủy lượt, khóa 09:00, điều chỉnh sau khóa, hồi tố khi đổi lớp |
| P1-1 | Xếp lớp, nhân sự, phân công: MH-05, 06, 07 | Sĩ số, chuyển lớp, mở lớp, biến động, dạy thay, trùng ca, đơn nghỉ |
| P1-2 | Suất ăn, báo cáo, cấu hình, danh mục: MH-11, 14, 03, 02 | Chốt, điều chỉnh, giao nhận; nháp đến duyệt, phiên bản, "Cần cập nhật"; mốc giờ; hiệu lực danh mục |
| P2 | Thực đơn MH-10, nhập và xuất, lớp HTTP | Thực đơn, dị ứng, nhập lô đến bước ghi, chặn công thức CSV, JSON hỏng, Host và Origin |
| Chung | Chuỗi liên phân hệ | Tiếp nhận → xếp lớp → đón → khóa → suất ăn → tính tiền → thu → báo cáo; làm sai thứ tự; lặp lại; thử lại sau lỗi |

Số test không đặt trước. Bộ đã viết có 17.986 ca.

Mỗi thao tác có ít nhất: một ca thành công kiểm CSDL, thiếu từng trường bắt buộc, 401, 403, và nếu có thì 404, trùng, sai trạng thái, sai lớp, tự duyệt.

### 5.4. Tổ chức

Thư mục mới `tests_backend/`, tách khỏi `tests/` và `tests_api/`. Không nhập mã từ hai bộ đó. Chạy bằng `python -X utf8 tests_backend/run.py -n 11`.

### 5.5. Xử lý test đỏ và báo cáo

1. Chạy lại riêng test đó để loại lỗi do môi trường.
2. So với tài liệu. Test sai thì sửa test và ghi lý do. Hệ thống sai thì giữ test đỏ, tạo mục lỗi.
3. Mỗi lỗi ghi: mức độ, bước tái hiện, mong đợi, thực tế, gợi ý sửa. Không sửa mã nguồn.
4. Báo cáo cuối: tổng số đạt và lỗi, phần chưa phủ, kết luận đủ điều kiện phát hành hay chưa.

Mức độ: **Nghiêm trọng** mất tiền, lộ dữ liệu, giao nhầm trẻ, chiếm tài khoản; **Cao** sai số liệu đã chốt hoặc vượt quyền; **Trung bình** sai quy tắc có cách xử lý tay; **Thấp** thông báo, mã trạng thái.

Đề xuất tiêu chí phát hành: không còn lỗi Nghiêm trọng và Cao.

### 5.6. Ngoài phạm vi

Giao diện trình duyệt, thử tải quy mô lớn, hiệu năng, triển khai. Có kiểm tra đồng thời ở mức vài yêu cầu cho thu tiền, cấn trừ, duyệt và chốt suất.

## 6. Chỗ yêu cầu chưa rõ

Mỗi mục có mặc định. Nếu không có ý kiến khác, test viết theo mặc định.

| # | Câu hỏi | Mâu thuẫn | Mặc định đề xuất |
|---|---|---|---|
| **H1** | Giáo viên ghi lượt đón sau khóa 09:00 thì điểm danh đổi ngay hay phải chờ duyệt? | QT-DD-03, QT-DD-05, QT-DT-01, QT-DT-06, `traceability.md` và ca kiểm thử trong UC-14 ghi phải chờ duyệt. Mã, UC-08 bước 7 (vừa sửa, chưa commit) và CLAUDE.md ghi đổi ngay; `AUDIT_LOG.md` ngày 22/12/2026 ghi thiết kế này đã được xác nhận giữ. Kết quả này ảnh hưởng tiền ăn | Theo khảo sát: phải chờ duyệt. Mã hiện tại sẽ bị báo lỗi |
| **H2** | Khi mã khác tài liệu, bên nào đúng? | N1, N5, N9, N10, N12 đều là tài liệu có mà mã không có | Tài liệu đúng, mã bị báo lỗi |
| **H3** | `?date=`, `?time=` và OTP hiện trong phản hồi là tính năng demo hay lỗi khi phát hành? | Cấu hình phát hành và demo đang dùng chung một tệp | Lỗi Nghiêm trọng nếu triển khai thật, chấp nhận được nếu chỉ demo. Báo cáo ghi cả hai |
| H4 | Đăng nhập sai bao nhiêu lần thì khóa? | Tài liệu không nêu | Không đòi khóa. Ghi thành khuyến nghị |
| H5 | Định dạng số điện thoại, CCCD, độ dài tối đa của mật khẩu? | Tài liệu không nêu, dữ liệu mẫu dùng `DEMO01` | Chỉ kiểm rỗng và quá dài. Ghi thành khuyến nghị |
| H6 | Mã kỳ thu có phải khớp tháng, hạn nộp có phải nằm trong kỳ? | Tài liệu không nêu rõ | Mã khớp tháng của ngày đầu kỳ; hạn nộp không trước ngày đầu kỳ |
| H7 | Người lập danh mục có được tự duyệt danh mục của mình? | Các luồng khác cấm tự duyệt, danh mục thì không | Ghi nhận, chưa coi là lỗi |
| H8 | Trẻ nhiều miễn giảm phần trăm: tính trên giá gốc hay trên phần còn lại? | QT-HP-03 chỉ nói kết quả không âm; mã tính trên giá gốc | Trên giá gốc, tổng giảm không vượt khoản |
