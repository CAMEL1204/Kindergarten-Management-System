# Nhật ký kiểm tra

Mỗi lần kiểm tra ghi phạm vi, phần tử đã soát, các lượt đã làm, ca biên đã xét, bằng chứng và phần chưa kiểm chứng. Lần kiểm tra trước sạch không phải là bằng chứng.

## 2026-11-29 · DFD và ERD của TV1

### Phạm vi

- `docs/analysis/diagrams/dfd-he-thong.md` (926 dòng) và `docs/analysis/diagrams/erd-he-thong.md` (190 dòng) tại `origin/main` commit `1608d4b` (tác giả TV1). Hai file **không có** trên `docs/analysis/member-1`; chúng được commit thẳng vào `main`.
- Phụ thuộc đã đọc: `bfd-toan-he-thong.md`, `docs/analysis/README.md`, `traceability.md` phần 5, survey `README.md` §3–§8, các dòng quy tắc QT-HS-03–06, QT-XL-01–05, QT-DD-02–07, QT-PC-01–06, QT-HP-01–07, QT-SA-01–06, QT-DT-01–07, QT-BC-04–06, UC-02, UC-06, UC-07, UC-09, UC-12, UC-13, UC-14, UC-15, UC-18 (luồng, dữ liệu giao dịch, ca kiểm thử).
- Không có lần kiểm tra trước trong nhật ký này.

### Phần tử đã soát và lượt đã làm

| Thành phần | Phần tử | Lượt 1 | Lượt 2 | Lượt 3 |
| --- | --- | --- | --- | --- |
| DFD mức ngữ cảnh | 11 nút, 17 cạnh, 17 dòng bảng gói | Có | Có | Có |
| DFD mức đỉnh | 10 hình, 184 cạnh (179 cạnh phân biệt), 10 kho | Có | Có | Có |
| DFD mức dưới | 10 hình, 206 cạnh, 43 xử lý, 10 bảng lá → F → UC | Có | Có | Có |
| DFD §4, §5 | 5 dòng quy tắc, 11 dòng gói, câu đếm, danh sách thực thể ứng viên | Có | Có | Có |
| ERD | 47 thực thể, 4 hình, 69 FK, 5 ràng buộc và 3 đoạn bổ sung | Có | Có | Có |

### Bằng chứng tự động (script trong scratchpad, không đưa vào repo)

- Phân tích cú pháp 21 khối mermaid DFD: không có nút chưa khai báo, nút thừa, cạnh trùng, mã nút đổi tên giữa các hình.
- Ngữ cảnh ↔ mức đỉnh: 17 gói khớp đủ 86 luồng tác nhân, không thừa, không thiếu.
- Mức đỉnh ↔ mức dưới: thay lá bằng cha và gộp 11 gói §5, khôi phục đúng 179 cạnh; cạnh giữa hai tiến trình có mặt ở cả hai hình.
- 43 lá đều có ít nhất một vào và một ra. Tên lá, mã F và UC khớp 43/43 với `bfd-toan-he-thong.md` §3.
- Mỗi kho D1–D10 chỉ có một tiến trình ghi (D1←1.0, D2←2.0, …, D10←10.0).
- ERD: 47 dòng bảng, số thực thể theo kho 8, 8, 1, 3, 3, 2, 8, 7, 2, 5 đúng như khai báo. 69 FK trong bảng khớp 69 cạnh trong hình, cùng bảng cha, cùng tính tùy chọn (`?` ↔ `|o`).

### Lỗi tìm thấy

Mức độ: **Cao** làm sai nghiệp vụ hoặc không lưu được dữ liệu mà UC yêu cầu; **Vừa** thiếu luồng, ràng buộc hoặc lệch quy ước; **Thấp** chuẩn hóa, đặt tên.

| Mã | Mức | Vị trí | Lỗi | Bằng chứng |
| --- | --- | --- | --- | --- |
| A-01 | Cao | ERD:107 | `DIEU_CHINH_SUAT` bắt buộc gắn một `CHI_TIET_SUAT` (một trẻ), trong khi UC-15 điều chỉnh theo số tổng của bảng chốt và bếp xác nhận một phần. Không lưu được ca "giảm 23", "giảm 20 rồi giảm tiếp 5", cũng không có chỗ cho cả số đề nghị và số bếp xác nhận. | UC-15:24–25, 44–45 |
| A-02 | Cao | ERD:98, 177 | Yêu cầu nhận trẻ hộ bị gộp vào `LUOT_GIAO_NHAN`. UC-09 có hồ sơ xác minh riêng (`Chờ xác minh` → `Chờ duyệt` → duyệt/từ chối, mã duyệt) có trước lượt trả. Người nhận hộ không thuộc `NGUOI_LIEN_HE` (D2, chủ là NV01) nên hoặc NV08 phải ghi vào D2 (phạm nguyên tắc một chủ dữ liệu), hoặc không lưu được danh tính. Thiếu người duyệt hủy lượt trả (QT-DT-07). DFD §5 còn liệt kê "Phiếu duyệt ngoại lệ" nhưng ERD không có. | UC-09:24–28, 38, 50; QT-DT-07; DFD:925 |
| A-03 | Cao | ERD:100–101, 176 | Chuyển lớp hồi tố làm dòng `CHUYEN_CAN_NGAY` đã khóa vi phạm ràng buộc "khoảng xếp lớp khớp lớp và ngày". `DE_NGHI_DIEU_CHINH` chỉ có giá trị trước/sau, không trỏ được lớp hoặc `NGAY_LOP` đích như UC-14 yêu cầu. Ràng buộc "một dòng mỗi trẻ/ngày" đặt trên thuộc tính suy ra qua hai FK (`xepLop.tre`, `ngayLop.ngày`) nên không khai báo được bằng khóa duy nhất. | UC-14:25; UC-12:44 |
| A-04 | Cao | ERD:138 | Không có thực thể miễn giảm đã duyệt theo trẻ và khoảng hiệu lực. `KHOAN_PHAI_THU` chỉ có một thuộc tính "miễn giảm", không biểu diễn được ca hai loại miễn giảm cùng lúc. | QT-HP-03; UC-06:20, 54 |
| A-05 | Cao | ERD:141 | `CHUNG_TU_DIEU_CHINH.khoanGoc` bắt buộc nên không hoàn được số dư có (phần thu thừa không phân bổ vào khoản nào). Số dư có không được biểu diễn ở đâu. | QT-HP-07; UC-07:24, 58 |
| A-06 | Cao | ERD:183 | Ràng buộc 5 đòi mỗi lần ghi ở D2–D9 tạo số phiên theo khóa nguồn và phạm vi trước/sau, nhưng chỉ `CHUYEN_CAN_NGAY` có "phiên sửa". Không thực thể nào lưu nhật ký phiên và phạm vi đó, nên `NGUON_ANH_CHUP` không có gì để so. | ERD:100, 171, 183 |
| A-07 | Cao | ERD:97, 187 | `BAO_NGHI.den_ngay` "bao gồm hai đầu" tạo ngoại lệ thứ hai cho quy ước ngày kết thúc, trong khi survey §3 nói QT-HS-05 là ngoại lệ duy nhất. | survey README:90 |
| A-08 | Vừa | ERD:54, 178 | `GIAY_UY_QUYEN` ghi "từ ngày, đến ngày" và ràng buộc 3 nói "ngày cuối ghi trên giấy vẫn có giá trị hết ngày" mà không nói giá trị lưu là `Đến ngày + 1`. Dễ lệch một ngày so với UC-16. | UC-16:23; traceability:86 |
| A-09 | Vừa | ERD:103–106 | `BUA_AN` thuộc một phiên `THUC_DON`. Khi thực đơn được sửa và duyệt lại (UC-18), phản hồi và bảng chốt bám phiên cũ; "mỗi lớp/bữa một bảng chốt" không được bảo đảm qua `(bua, ngayLop)`; không có ràng buộc `BUA_AN.ngày = NGAY_LOP.ngày`. | UC-18:23, 39 |
| A-10 | Vừa | ERD:103 | "Danh sách món" là thuộc tính đa trị (vi phạm 1NF) và không có cấu trúc món để đối chiếu dị ứng. | YC-SA-02 |
| A-11 | Vừa | ERD:53 | Thiếu ràng buộc tối đa một giám hộ chính có hiệu lực cho mỗi trẻ tại một ngày; NV06 và NV08 đều đọc "giám hộ chính". | survey README:150, 194 |
| A-12 | Vừa | DFD:48, 319, 741 | "Xác nhận lịch đón về trước bữa" dùng "đón" cho chiều về, trái thuật ngữ survey §3. | survey README:83–84 |
| A-13 | Cao | DFD toàn bộ | Người duyệt không bao giờ nhận yêu cầu: BGH-ra chỉ có 5 thành phần trong khi BGH-vào có 21 quyết định; DC, DX, TR không có luồng ra; 10.3 "Xem, phản hồi, duyệt" không có luồng phiên bản tới BGH; bếp gửi "Xác nhận điều chỉnh" ở 8.4 mà không nhận đề nghị điều chỉnh; 8.4 không ghi điều chỉnh vào D8. | DFD:24–61, 752–755, 860–865 |
| A-14 | Cao | DFD mức dưới | Xử lý thiếu luồng đọc để kiểm tra quy tắc: 3.2 và 3.3 không đọc D1 (chỉ tiêu, trần Điều 15, lớp hoạt động); 6.3 không đọc D1 (lịch học để đếm ≤5 ngày làm việc), D5 (đủ điều kiện dạy thay), D6 (QT-PC-02); 2.4 không đọc D2 (giám hộ của chính trẻ); 9.1 không đọc gì; 7.3 không đọc D2 (giám hộ chính trên biên lai); 7.4 không đọc D7 (khoản gốc, số dư có); 8.1 không đọc D1 (danh mục bữa). | DFD:528–542, 650–653, 489–490, 787–790, 697–700, 701–703, 735–737; UC-07:48; UC-18:9 |
| A-15 | Vừa | DFD:174, 539 | "Định mức giáo viên khi trẻ quay lại" đọc từ D6, nhưng định mức thuộc D1 (UC-02). 6.1 cũng không đọc định mức D1 cho QT-PC-03. | UC-02:14 |
| A-16 | Vừa | DFD:573–577 | 4.1 không ghi D4; D4 chỉ nhận "Bản bàn giao và bảng chuyên cần đã khóa". Danh sách có mặt đến 07:30 mà 8.3 đọc từ D4 không được luồng nào ghi trước. | UC-13:17; UC-15:14 |
| A-17 | Thấp | ERD:13; DFD:110 | Biểu phí, miễn giảm và lớp nằm trong D1 do 1.0 ghi, trong khi survey §6 và UC-02 nói Kế toán và Văn phòng (NV02) là chủ. Bảng kho ERD còn ghi UC-02 cho D7 dù UC-02 không ghi D7. | survey README:187, 191; UC-02:16 |
| A-18 | Thấp | ERD:164 | RBAC không có thực thể vai trò; "vai trò" là thuộc tính của `CAP_QUYEN`. | Checklist ≥3 vai trò |
| A-19 | Thấp | ERD:189 | Các trường người lập/ghi/duyệt là FK ẩn tới `TAI_KHOAN`, không có trong cột FK hay hình; `LUU_Y` thiếu hẳn các trường này. | ERD:55, 189 |
| A-20 | Thấp | ERD:56, 63, 98 | Phụ thuộc bắc cầu: `LOP` giữ năm học, nhóm tuổi dạng chữ thay vì FK danh mục; `PHAN_CONG` giữ cả ca và giờ; `LUOT_GIAO_NHAN.nguoi` trùng với `giamHo.nguoi` hoặc `uyQuyen.nguoiNhan`. | — |

### Ca biên đã xét

- Ngày: QT-HS-05 `Đến ngày + 1` (A-08), báo nghỉ một ngày `tu_ngay = den_ngay` (A-07), chuyển lớp hiệu lực ngày 15 nhập ngày 18 khi 15–17 đã khóa (A-03).
- Mốc giờ: đến đúng 07:30 có suất sáng, đúng 08:30 gắn cờ đến muộn, đúng 09:00 tạo đề nghị. ERD và DFD không mâu thuẫn với các mốc này; chưa có thuộc tính lưu ảnh 07:30 (A-16).
- Số lượng: số cần giao không âm, giảm vượt số cần giao (A-01); hai miễn giảm vượt tổng khoản (A-04); thu thừa 300.000 rồi hoàn khi thôi học (A-05).
- Sĩ số: chuyển vào lớp đã đủ trần (Lá 1 = 35) không kiểm được ở 3.2 vì thiếu luồng đọc D1 (A-14).
- Trạng thái: yêu cầu nhận trẻ hộ bị từ chối, hủy lượt trả cần duyệt (A-02); thực đơn trả lại rồi duyệt phiên mới sau khi đã có phản hồi hoặc đã chốt (A-09).

### Kết quả sửa (cùng ngày, nhánh `docs/analysis/member-2` sau khi fast-forward lên `main` `1608d4b`)

Đã sửa 9 lỗi mức Cao. Lỗi mức Vừa và Thấp giữ nguyên, trừ hai lỗi được sửa kèm vì nằm cùng dòng.

| Mã | Kết quả | Cách sửa |
| --- | --- | --- |
| A-01 | Đã sửa | `DIEU_CHINH_SUAT` thuộc `CHOT_SUAT`, `chiTiet` tùy chọn, lưu riêng số đề nghị và số bếp xác nhận. Ràng buộc 4 nêu cách tính số cần giao và chặn giảm vượt. |
| A-02 | Đã sửa | Thêm `YEU_CAU_NHAN_HO` (D9) giữ danh tính người nhận hộ, xác minh và duyệt. `LUOT_GIAO_NHAN.yeuCau` là căn cứ thứ ba, thêm người duyệt hủy lượt trả. Ràng buộc 2 cấm NV08 ghi vào `NGUOI_LIEN_HE`. |
| A-03 | Đã sửa | `CHUYEN_CAN_NGAY` có khóa duy nhất (mã trẻ, ngày) trên dòng hiệu lực, trạng thái dòng và `thayThe`. `DE_NGHI_DIEU_CHINH` có `ngayLopDich`, `xepLopDich`, `chuyenCan` tùy chọn. |
| A-04 | Đã sửa | Thêm `MIEN_GIAM_TRE` (D7). Dòng miễn giảm trên `KHOAN_PHAI_THU` mang số âm, trỏ quyết định và khoản được giảm. DFD 7.1 ghi D7, 7.2 đọc lại. UC-02 bước 3 và dữ liệu giao dịch nêu đơn miễn giảm theo trẻ. |
| A-05 | Đã sửa | `CHUNG_TU_DIEU_CHINH` có `tre`, `khoanGoc` tùy chọn. Ràng buộc 4 định nghĩa số dư có là giá trị tính, không âm, và cho hoàn số dư có không cần khoản gốc. |
| A-06 | Đã sửa | D2–D9 có thuộc tính chung `phiên`, `lúc ghi`. Ràng buộc 5 và DFD §4 phát hiện thay đổi bằng cách chạy lại điều kiện lọc đã lưu, so khóa và phiên. |
| A-07 | Đã sửa | `BAO_NGHI.den_ngay` theo quy ước chung; báo nghỉ một ngày 14/10 lưu đến 15/10. |
| A-08 | Đã sửa kèm | `GIAY_UY_QUYEN` và ràng buộc 3 nói rõ lưu `Đến ngày + 1`. |
| A-13 | Đã sửa | Thêm 13 luồng yêu cầu chờ duyệt ở mức đỉnh tới BGH, DC, DX và bếp, gói mới DC-ra, DX-ra, 6 gói mới ở §5, và luồng 8.4 ghi điều chỉnh vào D8. TR và GV vẫn chưa có luồng danh sách làm việc (không phải người duyệt). |
| A-14 | Đã sửa | Thêm luồng đọc: D1→3.2, 3.3, 6.3, 8.1; D5, D6→6.3; D2→2.4, 7.1, 7.3; D3, D6→9.1; D7→7.4. |
| A-17 | Một phần | D7 có `MIEN_GIAM_TRE` do UC-02 (F1.6.1) ghi, nên dòng UC-02 của D7 nay đúng. Biểu phí và lớp vẫn ở D1. |

Kiểm tra lại sau khi sửa (script):

- DFD: 19 gói ngữ cảnh ↔ 101 luồng tác nhân, mức dưới khôi phục đủ 199 cạnh phân biệt, 37 thành phần gói, 43 lá đều có vào và ra, tên lá và UC vẫn khớp BFD 43/43, mỗi kho vẫn một tiến trình ghi.
- ERD: 49 thực thể, theo kho 8, 8, 1, 3, 3, 2, 9, 7, 3, 5; 81 FK khớp 81 cạnh, cùng bảng cha và tính tùy chọn.
- Đã cập nhật số đếm ở `docs/analysis/README.md` (199 cạnh, 49 thực thể) và `CLAUDE.md`.
- File giữ UTF-8 không BOM, CRLF.

Còn mở: A-09, A-10, A-11, A-12, A-15, A-16 (ERD đã có thuộc tính có mặt tại mốc chốt bữa sáng, DFD chưa có luồng ghi), A-18, A-19, A-20. Chưa xem hình mermaid đã render.

### Chưa kiểm chứng

- Chưa đối chiếu từng giá trị trong Mẫu 01–08 với thuộc tính ERD.
- Chưa soát UC-01, 03, 04, 05, 08, 10, 11, 16, 17 ở mức từng bước so với DFD; chỉ đối chiếu qua bảng lá và grep.
- Chưa xét đổi cấu hình mốc giờ có hiệu lực ngay trong ngày sau khi `NGAY_LOP` đã tạo.
- Chưa xét trẻ có hai lượt đón và hai lượt trả trong cùng ngày (ghép cặp lượt trả với lượt đón không có FK).
- `bfd-tv1.md` chỉ được grep, chưa đọc toàn bộ.
