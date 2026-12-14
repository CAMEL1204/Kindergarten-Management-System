# Sơ đồ phân rã chức năng (BFD) toàn hệ thống

Cây gồm **3 cấp**. Cấp 1 là hệ thống, cấp 2 gồm **7 nhánh chức năng** và cấp 3 gồm **14 lá**. Mỗi lá diễn đạt một chức năng chương trình bằng cụm động từ và có một form tương ứng trong bảng truy vết.

Mã nhánh cấp 2 nhận diện vị trí trong cây BFD. Các mã xử lý khảo sát `F1.x.y` trong bảng truy vết liên kết đặc tả 4W+1H, DFD, Use Case và UAT. [Checklist nhóm 02 người](../../../Checklist_BTL_HTTTQL_v2026%20%281%29.xlsx) · [Hướng dẫn, trang 9–11 và 18–20](../../../HuongdanXDHTTTQLv1_1%20%281%29.pdf) · [Bản đồ màn hình](../../design/screen-map.md)

## 1. Cây chức năng cấp 1 → cấp 2 → cấp 3

```mermaid
flowchart TB
    F1["F1 · Hệ thống quản lý trường mầm non"]
    F1 --> G1["F1.1 · Quản trị hệ thống"]
    F1 --> G2["F1.2 · Quản lý thông tin danh mục"]
    F1 --> G3["F1.3 · Quản lý trẻ và lớp học"]
    F1 --> G4["F1.4 · Quản lý nhân sự"]
    F1 --> G5["F1.5 · Báo cáo thống kê"]
    F1 --> G6["F1.6 · Quản lý học phí"]
    F1 --> G7["F1.7 · Quản lý bữa ăn"]
    G1 --> L01["Quản trị tài khoản"]
    G1 --> L03["Thiết lập cấu hình vận hành"]
    G2 --> L02["Cập nhật danh mục dùng chung"]
    G3 --> L04["Quản lý hồ sơ trẻ"]
    G3 --> L05["Quản lý xếp lớp"]
    G3 --> L08["Quản lý giao nhận trẻ"]
    G3 --> L09["Quản lý chuyên cần"]
    G4 --> L06["Quản lý hồ sơ nhân sự"]
    G4 --> L07["Quản lý phân công giảng dạy"]
    G5 --> L14["Quản lý báo cáo"]
    G6 --> L12["Lập bảng phải thu"]
    G6 --> L13["Quản lý thanh toán học phí"]
    G7 --> L10["Quản lý thực đơn"]
    G7 --> L11["Quản lý suất ăn"]
```

## 2. Truy vết chức năng theo form

| Nhánh cấp 2 | Chủ trì nhánh | Lá cấp 3 và nhãn menu | Form | Phụ trách form | Mã xử lý khảo sát | Use Case |
| --- | --- | --- | --- | --- | --- | --- |
| F1.1 Quản trị hệ thống | TV1 | Quản trị tài khoản | MH-01 | TV1 | F1.0.1 | UC-01 |
| F1.1 Quản trị hệ thống | TV1 | Thiết lập cấu hình vận hành | MH-03 | TV1 | F1.0.3 | UC-03 |
| F1.2 Quản lý thông tin danh mục | TV1 | Cập nhật danh mục dùng chung | MH-02 | TV1 | F1.0.2, F1.6.1 | UC-02 |
| F1.3 Quản lý trẻ và lớp học | TV1 | Quản lý hồ sơ trẻ | MH-04 | TV1 | F1.1.1–F1.1.5 | UC-11, UC-16 |
| F1.3 Quản lý trẻ và lớp học | TV1 | Quản lý xếp lớp | MH-05 | TV1 | F1.2.1–F1.2.4 | UC-12, UC-17 |
| F1.3 Quản lý trẻ và lớp học | TV1 | Quản lý giao nhận trẻ | MH-08 | TV2 | F1.8.1–F1.8.6 | UC-08, UC-09 |
| F1.3 Quản lý trẻ và lớp học | TV1 | Quản lý chuyên cần | MH-09 | TV1 | F1.3.1–F1.3.4 | UC-13, UC-14 |
| F1.4 Quản lý nhân sự | TV2 | Quản lý hồ sơ nhân sự | MH-06 | TV2 | F1.4.1–F1.4.4 | UC-04 |
| F1.4 Quản lý nhân sự | TV2 | Quản lý phân công giảng dạy | MH-07 | TV2 | F1.5.1–F1.5.4 | UC-05 |
| F1.5 Báo cáo thống kê | TV2 | Quản lý báo cáo | MH-14 | TV2 | F1.9.1–F1.9.4 | UC-10 |
| F1.6 Quản lý học phí | TV2 | Lập bảng phải thu | MH-12 | TV2 | F1.6.2 | UC-06 |
| F1.6 Quản lý học phí | TV2 | Quản lý thanh toán học phí | MH-13 | TV2 | F1.6.3–F1.6.5 | UC-07 |
| F1.7 Quản lý bữa ăn | TV1 | Quản lý thực đơn | MH-10 | TV1 | F1.7.1–F1.7.2 | UC-18 |
| F1.7 Quản lý bữa ăn | TV1 | Quản lý suất ăn | MH-11 | TV1 | F1.7.3–F1.7.4 | UC-15 |

Biểu phí và miễn giảm thuộc F1.6.1 và dùng form danh mục MH-02. MH-02 có một mục menu. Kế toán dùng chức năng biểu phí và miễn giảm trong cùng màn hình. [Chi tiết TV1](bfd-tv1.md) · [Chi tiết TV2](bfd-tv2.md) · [Ma trận truy vết](../traceability.md)

## 3. Danh mục mã chi tiết cho DFD và UAT

| Mã | Chức năng chi tiết | Thực hiện / duyệt | Use case |
| --- | --- | --- | --- |
| F1.0.1 | Quản lý tài khoản, vai trò và phân quyền trực | Ban giám hiệu. | UC-01 |
| F1.0.2 | Quản lý danh mục dùng chung | Ban giám hiệu lập và duyệt. Văn phòng lập danh mục lớp. Kế toán lập biểu phí, miễn giảm. | UC-02 |
| F1.0.3 | Cấu hình khung giờ vận hành, bữa ăn và mốc chốt | Ban giám hiệu. | UC-03 |
| F1.1.1 | Tiếp nhận, đối chiếu trùng và duyệt hồ sơ trẻ | Văn phòng lập. Ban giám hiệu duyệt. | UC-11 |
| F1.1.2 | Theo dõi bổ sung giấy tờ và bàn giao danh sách chờ xếp lớp | Văn phòng. | UC-11 |
| F1.1.3 | Cập nhật thông tin nhân thân, giám hộ chính và lịch sử hồ sơ | Văn phòng. Hiệu trưởng duyệt sửa ngày sinh, giám hộ chính. | UC-16 |
| F1.1.4 | Quản lý ủy quyền cố định nhận trẻ | Văn phòng. | UC-16 |
| F1.1.5 | Đề nghị, ghi nhận và xác nhận lưu ý chăm sóc | Giáo viên đề nghị. Văn phòng ghi. Phó hiệu trưởng chuyên môn xác nhận. | UC-16 |
| F1.2.1 | Xếp lớp ban đầu và quản lý danh sách chờ | Văn phòng lập. Ban giám hiệu duyệt. | UC-17 |
| F1.2.2 | Chuyển lớp và giữ lịch sử hai đầu | Văn phòng lập. Ban giám hiệu duyệt. | UC-12 |
| F1.2.3 | Quản lý nghỉ dài ngày, bảo lưu, thôi học và quay lại | Văn phòng lập. Ban giám hiệu duyệt. | UC-17 |
| F1.2.4 | Tra cứu danh sách theo ngày, đối chiếu hồi tố và tổng hợp sĩ số | Văn phòng. | UC-12, UC-17 |
| F1.3.1 | Tạo bảng điểm danh và tự động ghi nhận nghỉ dài ngày | Giáo viên. | UC-13 |
| F1.3.2 | Tiếp nhận lượt đón/trả, xác minh vắng và chốt theo các mốc có hiệu lực (mặc định 07:30, 08:30, 09:00) | Hệ thống lấy bản bàn giao sáng theo mốc. Giáo viên rà soát rồi bấm chốt ngày. | UC-13 |
| F1.3.3 | Đề nghị và duyệt điều chỉnh chuyên cần sau khóa | Giáo viên đề nghị. Ban giám hiệu hoặc người được phân quyền duyệt. | UC-14 |
| F1.3.4 | Tổng hợp, khóa kỳ và xuất chuyên cần | Giáo viên. | UC-13 |
| F1.4.1 | Lập hồ sơ nhân sự | Văn phòng lập. Ban giám hiệu xác nhận. | UC-04 |
| F1.4.2 | Quản lý bằng cấp, chứng chỉ, giấy tờ | Văn phòng. | UC-04 |
| F1.4.3 | Ghi nhận biến động nhân sự | Văn phòng ghi. Ban giám hiệu xác nhận. | UC-04 |
| F1.4.4 | Tra cứu và xuất danh sách nhân sự | Văn phòng. Ban giám hiệu xem. | UC-04 |
| F1.5.1 | Lập phương án phân công | Người phân công (Văn phòng). | UC-05 |
| F1.5.2 | Duyệt phân công | Ban giám hiệu. | UC-05 |
| F1.5.3 | Xử lý đơn nghỉ ngắn ngày và phân công dạy thay | Giáo viên gửi đơn. Người phân công xếp dạy thay. Ban giám hiệu duyệt. | UC-05 |
| F1.5.4 | Tra cứu lịch sử và tổng hợp ca | Người phân công. Giáo viên xem lịch mình. Ban giám hiệu xem. | UC-05 |
| F1.6.1 | Quản lý biểu phí và miễn giảm | Kế toán lập. Ban giám hiệu duyệt. | UC-02 |
| F1.6.2 | Lập bảng phải thu | Kế toán lập. Ban giám hiệu duyệt. | UC-06 |
| F1.6.3 | Thu tiền và in biên lai | Kế toán. | UC-07 |
| F1.6.4 | Điều chỉnh và hoàn tiền | Kế toán lập. Ban giám hiệu duyệt. | UC-07 |
| F1.6.5 | Theo dõi công nợ | Kế toán. Ban giám hiệu xem. | UC-07 |
| F1.7.1 | Lập và duyệt thực đơn theo ngày, bữa | Bộ phận bếp lập. Ban giám hiệu duyệt. | UC-18 |
| F1.7.2 | Thông báo thực đơn tuần, đối chiếu dị ứng và ghi lịch về sớm | Giáo viên. | UC-18 |
| F1.7.3 | Chốt danh sách và số suất ăn theo bữa | Giáo viên chốt. Bộ phận bếp nhận số chốt. | UC-15 |
| F1.7.4 | Điều chỉnh suất sau chốt và đối chiếu giao nhận | Giáo viên đề nghị. Bộ phận bếp xác nhận và giao. | UC-15 |
| F1.8.1 | Ghi nhận báo nghỉ | Giáo viên (lớp mình) hoặc Văn phòng. | UC-08 |
| F1.8.2 | Đón trẻ và chuyển lượt đón sang NV03 | Giáo viên phụ trách lớp hoặc nhân sự trực được cấp quyền. | UC-08 |
| F1.8.3 | Xác minh và duyệt nhận trẻ hộ | Giáo viên hoặc nhân sự trực xác minh. Ban giám hiệu hoặc người được giao quyền duyệt. | UC-09 |
| F1.8.4 | Trả trẻ | Giáo viên phụ trách lớp hoặc nhân sự trực được cấp quyền. | UC-09 |
| F1.8.5 | Tra cứu đón trả | Giáo viên (lớp mình). Văn phòng (toàn trường). Ban giám hiệu. | UC-08, UC-09 |
| F1.8.6 | Hủy lượt giao nhận ghi nhầm | Giáo viên phụ trách lớp hoặc người đã ghi. Ban giám hiệu hoặc người được giao duyệt hủy lượt trả. | UC-08, UC-09 |
| F1.9.1 | Lập và ghi chú báo cáo | Người lập báo cáo của bộ phận. | UC-10 |
| F1.9.2 | Gửi báo cáo | Người lập. | UC-10 |
| F1.9.3 | Xem, phản hồi, duyệt | Ban giám hiệu. | UC-10 |
| F1.9.4 | Tổng hợp toàn trường | Ban giám hiệu. | UC-10 |

## 4. Luồng dữ liệu liên phân hệ theo mã khảo sát

Bảng dùng mã nghiệp vụ khảo sát `F1.0`–`F1.9` của DFD để tóm tắt các luồng liên phân hệ. Bên nhận đọc dữ liệu đã chốt. Chi tiết điều kiện và cách xử lý khi dữ liệu đổi ở phần 5 của [ma trận truy vết](../traceability.md).

| Từ | Đến | Dữ liệu | Quy tắc |
| --- | --- | --- | --- |
| F1.0 | Mọi nhánh | Tài khoản, quyền, danh mục dùng chung, mốc giờ có hiệu lực | QT-DT-05, QT-PC-03, QT-DD-03 |
| F1.1 | F1.2 | Hồ sơ đã duyệt, cùng mã trẻ | QT-HS-03 |
| F1.1 | F1.6 | Định danh, giám hộ chính. Kế toán không xem lưu ý chăm sóc và ủy quyền nhận trẻ | QT-HS-04 |
| F1.1 | F1.8 | Giám hộ chính, ủy quyền cố định nhận trẻ còn hiệu lực | QT-HS-05, QT-DT-04 |
| F1.1 | F1.7 | Lưu ý dị ứng, chế độ ăn, cảnh báo chờ xác nhận | QT-HS-06 |
| F1.2 | F1.3, F1.5, F1.6, F1.8 | Lớp đang hoạt động, sĩ số, diện đi học theo ngày, khoảng nghỉ dài ngày đã xác nhận | QT-DD-01, QT-DD-06, QT-PC-01, QT-HP-02, QT-HP-06 |
| F1.4 | F1.5, F1.0 | Nhân sự đủ điều kiện đứng lớp, biến động khóa và mở tài khoản | QT-NS-02, QT-NS-03 |
| F1.5 | F1.3, F1.7, F1.8 | Giáo viên phụ trách lớp theo ngày, gồm dạy thay | QT-PC-06, QT-DT-05 |
| F1.8 | F1.3 | Lượt đón là nguồn duy nhất của `Có mặt`, báo nghỉ là căn cứ xác minh, lượt trả và giờ về thực tế | QT-DT-01, QT-DT-07 |
| F1.8 | F1.7 | Báo nghỉ, giờ về thực tế | QT-SA-04 |
| F1.3 | F1.7 | Danh sách có mặt theo mốc chốt bữa sáng, bản bàn giao buổi sáng | QT-SA-01 |
| F1.3 | F1.6 | Số ngày `Có mặt` đã khóa, treo và gỡ treo đối soát | QT-DD-07, QT-HP-05 |
| Mọi nhánh | F1.9 | Số liệu đã chốt của từng bộ phận | QT-BC-02, QT-BC-04 |

## 5. Đối chiếu checklist

| Tiêu chí | Yêu cầu | Kết quả |
| --- | --- | --- |
| Số nhánh cấp 2 | ≥6 cho nhóm, ≥3 mỗi thành viên | 7 nhánh. TV1 chủ trì F1.1, F1.2, F1.3, F1.7. TV2 chủ trì F1.4, F1.5, F1.6 và phụ trách form giao nhận trẻ trong F1.3. |
| Form | ≥9 form nghiệp vụ, ≥4 mỗi TV và ≥4 Master–Detail | TV1 có MH-04, MH-05, MH-09, MH-10, MH-11. TV2 có MH-06, MH-07, MH-08, MH-12, MH-13, MH-14. Bốn ứng viên Master–Detail là MH-04, MH-11, MH-06 và MH-12. MH-01–03 là form dùng chung. |
| Truy vết hai chiều | Chức năng ↔ form ↔ Use Case | 14 lá khớp 14 mã MH. Bảng mục 2 phủ đủ 18 UC và 43 mã chi tiết. [Ma trận chức năng](../../design/ma-tran-chuc-nang.md) nối tiếp đến thao tác và UAT. |
| Luồng liên phân hệ TV1↔TV2 | ≥2 | TV1 → TV2: F1.1 → F1.6, F1.8. F1.2 → F1.5, F1.6, F1.8. F1.3 → F1.6. TV2 → TV1: F1.5 → F1.3, F1.7. F1.8 → F1.3, F1.7. |
