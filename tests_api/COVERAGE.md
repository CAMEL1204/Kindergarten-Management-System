# Độ phủ của bộ test API (`tests_api/`)

Bộ test này thay thế hoàn toàn bộ test cũ trong `tests/`. Mỗi test chạy trên một bản sao CSDL riêng dựng từ `database/build_demo_db.py`, với máy chủ HTTP thật cổng ngẫu nhiên. Không test nào ghi vào `database/` hoặc `src/`.

Chạy: `python -I -m pytest tests_api -p no:cacheprovider` (khoảng 4,5 phút). Đo coverage: `python -I -m coverage run --branch --source=src -m pytest tests_api -p no:cacheprovider`.

## Kết quả lần chạy cuối

| Chỉ số | Giá trị |
|---|---|
| Tổng số test | 2.257 |
| Đạt | 2.257 |
| Lỗi | 0 (10 lỗi hệ thống đã sửa, xem docs/AUDIT_LOG.md) |
| Bỏ qua | 0 |

8 trong 10 lỗi được sửa ở mã nguồn mà giữ nguyên test. Hai test đổi kỳ vọng và đã ghi rõ lý do ở `docs/AUDIT_LOG.md`: lỗi 2 (giáo viên ghi lượt đón sau khóa là thiết kế chủ ý) và lỗi 9 (giờ trả phải sau giờ đón, khớp trigger CSDL).

## Phủ theo lớp

| Lớp | Tệp | Nội dung |
|---|---|---|
| L0 | `test_00_smoke.py` | Máy chủ lên, đăng nhập, CSDL cô lập |
| L1 | `test_01_http_boundary.py` | Phương thức, đường dẫn, Host/Origin, Content-Type, JSON hỏng/lồng sâu, thân 32768/32769 byte, Content-Length, tham số truy vấn, đường dẫn tĩnh |
| L2 | `test_02_auth.py` | 401 ở chế độ token, giả vai, đăng nhập sai, hết hạn phiên, đổi mật khẩu, quên mật khẩu, OTP (hết hạn đúng mốc, 5 lần thử) |
| L3 | `test_03_rbac_matrix.py` | 14 màn hình × 13 vai, 104 thao tác × vai, quyền trực theo cửa sổ thời gian, thao tác không tồn tại |
| L4 | `test_04_validation.py` | Mọi trường của 104 thao tác: thiếu/null/rỗng, sai kiểu, biên giá trị, trường thừa, ID tùy ý không gây 500, thao tác lỗi không để lại dữ liệu dở dang, chèn SQL/HTML |
| L5a | `test_05_money.py` | Biên lai, phân bổ theo thứ tự, số dư có, cấn trừ, chứng từ điều chỉnh, kỳ thu, bảng thu, đồng thời; kiểm bất biến sổ cái |
| L5b | `test_06_personal_data.py` | CCCD, phạm vi lớp của giáo viên, rò rỉ băm mật khẩu, quản trị tài khoản |
| L5c | `test_07_domain.py` | Lượt đón/trả, đi trễ, đón theo nhóm, báo nghỉ, nhận trẻ, khóa 09:00, nghỉ ngắn ngày, xếp lớp và sĩ số |
| L5d | `test_08_config_waiver.py` | Mốc giờ MH-03 (thứ tự, biên từng cặp, dời ngày hiệu lực), miễn giảm (1..100%, mức tiền, chồng nhiều khoản, kỳ, thu hồi) và ảnh hưởng tới bảng thu |
| L5e | `test_09_export_import.py` | Xuất CSV/XLSX mọi bảng, chặn công thức, thẻ XML; mẫu nhập; xem trước/ghi; tệp rỗng, hỏng, quá 500 dòng, quá 1 MiB, XLSX độc hại |
| L5f | `test_10_staff_reports.py` | Hồ sơ nhân sự, biến động (biên 5/6 ngày làm việc), báo cáo từ nháp tới duyệt, phiên mới, trễ hạn, cờ "Cần cập nhật" |
| L5g | `test_11_opening.py` | Mở lớp năm mới MH-05: tạo, dòng chuyển tiếp, chỉ tiêu, hai quyết định liên kết với MH-07, kích hoạt, giữ lịch sử |

## Độ phủ mã nguồn (đo bằng coverage 7.18, có nhánh)

Số đo lấy từ lần chạy trước khi thêm `test_10` và `test_11`, nên `reports.py`, `staff.py`, `opening.py` thực tế đã cao hơn con số dưới đây.

Tổng thể: **78%** câu lệnh và nhánh (5.266 câu lệnh, 959 chưa chạy).

| Tệp có độ phủ thấp (lúc đo) | Phủ | Ghi chú |
|---|---|---|
| `tv1/services/opening.py` | 27% | nay có `test_11` |
| `infrastructure/schema.py` | 28% | dựng CSDL từ đầu, ít liên quan API |
| `presentation/export_view.py` | 33% | nay có `test_09` bổ sung một phần |
| `tv1/domain/children.py`, `tv1/services/children.py` | 53%, 60% | luồng tiếp nhận hồ sơ trẻ MH-04 mới phủ ở mức xác thực đầu vào |
| `bulk.py` | 55% | nhập lô cho `intakes`, `placements`, `catalog` mới phủ phần mẫu và kiểm tra tệp |
| `tv2/services/scheduling.py` | 55% | phân công, phương án, kế hoạch |
| `tv1/domain/meals.py`, `tv1/services/meals.py` | 66%, 73% | suất ăn, chốt, bàn giao, điều chỉnh |
| `tv1/services/attendance.py` | 66% | chốt chuyên cần và điều chỉnh sau khóa |

## Chưa phủ (nói rõ để không hiểu nhầm là đã kiểm)

1. **Suất ăn (MH-10, MH-11)**: chưa có test nghiệp vụ riêng cho chốt suất đúng giờ chốt, số suất không vượt sĩ số, điều chỉnh, bàn giao, nhận (nhận không vượt giao). Mới phủ ở mức quyền và xác thực đầu vào (L3, L4).
2. **Tiếp nhận hồ sơ trẻ (MH-04)**: luồng duyệt, sửa sau duyệt, trùng hồ sơ, tuổi tối thiểu/tối đa theo nhóm.
3. **Thực đơn (MH-09)**: tuần, thông báo, phản hồi bữa ăn.
4. **Phân công và kế hoạch (MH-07)**: chồng ca, dạy thay, đổi GVCN. Chỉ phủ nghỉ ngắn ngày và phê duyệt phương án GVCN trong luồng mở lớp.
5. **Nhập lô `intakes`, `placements`, `catalog`**: chỉ chạy đầy đủ xem trước/ghi cho `holidays`; các loại còn lại mới có mẫu tệp và kiểm quyền.
6. **Dữ liệu mẫu**: đã thêm nhân sự GV04 (id 9) chưa có tài khoản vào `database/seed_demo.sql` để chạy 13 test cấp tài khoản; chưa kiểm khóa/mở tài khoản theo biến động của nhân sự này.
7. **Tải đồng thời**: chỉ có kiểm tra đồng thời với biên lai và số biên lai trùng; chưa có thử tải, khóa CSDL kéo dài, hay nhiều phiên đăng nhập song song ở quy mô lớn.
8. **Hiệu năng, giao diện, trình duyệt**: ngoài phạm vi bộ test API.
9. **Bất biến ghi nhật ký (`NHAT_KY_*`)**: chưa kiểm có đủ bản ghi cho mọi thao tác nhạy cảm.
10. **Chạy lại sau khi sửa lỗi**: các test lỗi hiện đang đỏ có chủ đích; chưa đo coverage lần hai sau khi thêm `test_10`, `test_11`.
