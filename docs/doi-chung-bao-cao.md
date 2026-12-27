# Bảng đối chứng số liệu tổng hợp toàn trường

Bảng này tính tay từ dữ liệu mẫu tháng 9/2026 trong [seed_demo_history.sql](../database/seed_demo_history.sql). Màn hình MH-14, mục "Tổng hợp toàn trường", phải cho đúng các số ở cột cuối của mục 1. Test tự động: `tests_backend/test_45_sample_month.py`.

Dữ liệu là kịch bản mô phỏng. Đổi dữ liệu mẫu thì tính lại bảng này trước, rồi mới sửa số trong test.

## 1. Kết quả

| Mã | Chỉ tiêu | Nguồn của | Phạm vi | Cách tính | Kết quả |
|---|---|---|---|---|---:|
| SS | Sĩ số ngày 30/9 | TV1 | Toàn trường | Lớp A 8 + lớp B 6 + lớp C 6 | 20 |
| CC | Lượt có mặt trong ngày đã khóa | TV1 | Lớp C | 6 trẻ × 20 ngày − 9 lượt vắng | 111 |
| SUAT | Suất thực giao | TV1 | Toàn trường | 111 suất trưa + 111 suất xế | 222 |
| THU | Số thu của biên lai trong tháng | TV2 | Toàn trường | Tổng mục 4 | 20.550.000 |
| CONGNO | Số còn nợ của kỳ thu tháng 9 | TV2 | Toàn trường | 1.300.000 + 2.300.000, xem mục 5 | 3.600.000 |

Riêng lớp C có dữ liệu trọn tháng, nên CC lập theo lớp C. Các lớp khác chưa có ngày điểm danh trong tháng 9.

## 2. Ngày học

Tháng 9/2026 có 22 ngày từ thứ hai đến thứ sáu. Trừ 01/9 và 02/9 nghỉ Quốc khánh còn **20 ngày học**: 2 + 5 + 5 + 5 + 3 theo từng tuần.

## 3. Chuyên cần lớp C

| Mã trẻ | Vắng | Lý do | Có mặt | Tiền ăn thực tế (× 30.000) | Quyết toán so với 600.000 tạm thu |
|---|---:|---|---:|---:|---:|
| DEMO-HS-19 | 0 | | 20 | 600.000 | 0 |
| DEMO-HS-20 | 2 | 08–09/9, có phép | 18 | 540.000 | −60.000 |
| DEMO-HS-21 | 1 | 15/9, không phép | 19 | 570.000 | −30.000, chưa đối soát |
| DEMO-HS-22 | 5 | 21–25/9, có phép | 15 | 450.000 | −150.000 |
| DEMO-HS-23 | 0 | Đến muộn 10/9 và 17/9 | 20 | 600.000 | 0, chưa đối soát |
| DEMO-HS-24 | 1 | 30/9, có phép | 19 | 570.000 | −30.000, chưa đối soát |
| **Tổng** | **9** | | **111** | | |

Mỗi trẻ có mặt được một suất trưa và một suất xế. Bữa xế 18/9 giao đủ 6 suất nhưng lớp nhận 5 vì đổ một suất. SUAT tính số thực giao nên vẫn là 222.

## 4. Thu tiền tháng 9

Mỗi trẻ phải nộp 3.700.000 học phí và 600.000 tạm thu tiền ăn, tổng 4.300.000. DEMO-HS-24 giảm 50% học phí, còn 2.450.000.

| Biên lai | Mã trẻ | Phải thu | Đã thu | Còn nợ | Dư |
|---|---|---:|---:|---:|---:|
| BL-0926-01 | DEMO-HS-19 | 4.300.000 | 4.300.000 | 0 | 0 |
| BL-0926-02 | DEMO-HS-20 | 4.300.000 | 4.500.000 | 0 | 200.000 |
| BL-0926-03 | DEMO-HS-21 | 4.300.000 | 3.000.000 | 1.300.000 | 0 |
| BL-0926-04 | DEMO-HS-22 | 4.300.000 | 4.000.000 + 300.000 sửa biên lai | 0 | 0 |
| BL-0926-05 | DEMO-HS-24 | 2.450.000 | 2.450.000 | 0 | 0 |
| BL-0926-06 | DEMO-HS-23 | 4.300.000 | 2.000.000 | 2.300.000 | 0 |
| **Tổng** | | **23.950.000** | **20.550.000** | **3.600.000** | **200.000** |

Kiểm tra chéo: 23.950.000 − 3.600.000 + 200.000 = 20.550.000.

## 5. Công nợ kỳ thu tháng 9

Báo cáo CONGNO chụp bốn số từ các bảng phải thu đã phát hành của kỳ thu 2026-09.

| Số liệu | Cách tính | Kết quả |
|---|---|---:|
| Phải thu | 5 trẻ × 4.300.000 + 2.450.000 | 23.950.000 |
| Đã thu và cấn trừ | 20.550.000 đã thu − 200.000 dư chưa dùng | 20.350.000 |
| Còn nợ | 23.950.000 − 20.350.000 | 3.600.000 |
| Quá hạn cuối kỳ | Hạn nộp 10/9 trước ngày 30/9 nên cả hai khoản nợ đều quá hạn | 3.600.000 |

Khoản quyết toán tiền ăn tháng 9 nằm ở bảng tháng 10 nên không tính vào kỳ thu tháng 9.
