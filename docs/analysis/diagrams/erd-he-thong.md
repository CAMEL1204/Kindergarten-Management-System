# Sơ đồ thực thể liên kết hệ thống quản lý nhà trẻ

ERD đích gồm **48 thực thể logic** thuộc các kho của [DFD hệ thống](dfd-he-thong.md). Các hình thể hiện liên kết nghiệp vụ chính. Bảng thuộc tính kèm theo liệt kê cả các FK tác nhân. Một thực thể xuất hiện ở nhiều hình vẫn dùng cùng một PK. [BFD ba cấp](bfd-toan-he-thong.md) · [Ma trận truy vết](../traceability.md) · [Tác động UC và màn hình](../../design/screen-map.md#3-tác-động-của-erd-48-thực-thể) · [Hướng dẫn, trang 12 và 16–17](../../../HuongdanXDHTTTQLv1_1%20%281%29.pdf)

| Kho | Tiến trình quản lý | Use Case | Dữ liệu chịu trách nhiệm |
| --- | --- | --- | --- |
| D1 | 1.0 | UC-01–03 | Tài khoản, quyền, lớp, danh mục và cấu hình có hiệu lực |
| D2 | 2.0 · NV01 | UC-11, UC-16 | Hồ sơ, giám hộ, ủy quyền và lưu ý |
| D3 | 3.0 · NV02 | UC-12, UC-17 | Khoảng xếp lớp và diện đi học |
| D4 | 4.0 · NV03 | UC-13–14 | Bàn giao, chuyên cần, khóa và điều chỉnh |
| D5 | 5.0 · NV04 | UC-04 | Hồ sơ, văn bằng và biến động nhân sự |
| D6 | 6.0 · NV05 | UC-05 | Phương án, dòng phân công, nghỉ và dạy thay |
| D7 | 7.0 · NV06 | UC-02, UC-06–07 | Miễn giảm theo trẻ, phải thu, quyết toán, thu, số dư có và công nợ |
| D8 | 8.0 · NV07 | UC-15, UC-18 | Thực đơn, chốt suất và giao nhận |
| D9 | 9.0 · NV08 | UC-08–09 | Báo nghỉ, lượt đón/trả, yêu cầu nhận trẻ hộ và căn cứ nhận trẻ |
| D10 | 10.0 · NV09 | UC-10 | Phiên bản, số liệu lúc gửi và quyết định duyệt |

Số thực thể D1–D10 lần lượt là **7, 8, 1, 3, 3, 3, 10, 6, 3, 4**. [Lược đồ nền](../../../database/schema_sqlite.sql) có 65 bảng. Sau khi tạo CSDL mới, [bước gộp](../../../src/infrastructure/merged_schema.py) đưa dữ liệu về 60 bảng vật lý (48 thực thể nghiệp vụ và 12 bảng triển khai). Bốn phép gộp loại 5 bảng vì D8 tiếp nhận cả dòng giao chờ nhận. Các tên cũ trở thành view chỉ đọc. Lược đồ còn 14 view `XEM_...` để hai phân hệ dựng màn hình từ dữ liệu của nhau ([sơ đồ gói, mục 3.2](../../design/so-do-goi.md)). View không lưu dữ liệu nên không tính vào số bảng và số thực thể. Riêng `QUYEN` biểu diễn bộ mã cố định, còn `CAP_QUYEN.ma_quyen` lưu mã trên mỗi lần cấp. Cột sinh `quyen` và `soDu` duy trì các phép nối cũ. D7 dùng mã phiếu nguồn làm định danh dư có mới, giữ mã dư cũ trên phiếu để đối chiếu. D8 giữ mã và phiên giao nhận để truy vết ảnh chụp báo cáo.

Trong các bảng triển khai, MO_LOP và DONG_MO_LOP phục vụ hồ sơ mở lớp trên MH-05. CAP_HE_THONG_CON giữ các hệ thống con kiêm nhiệm của một tài khoản. GHI_CHU_DONG_BAO_CAO và TEP_BAO_CAO (`phien` → PHIEN_BAN_BAO_CAO) giữ ghi chú dòng và tệp của từng phiên báo cáo, vì bản nháp chưa có ANH_CHUP và một phiên có nhiều tệp.

CSDL phiên bản 2 được nhận diện bằng `PRAGMA user_version`. CSDL demo cũ vẫn đọc và ghi theo cấu trúc ban đầu. Xem [hướng dẫn chuyển trên bản sao](../../../README.md#chuyển-csdl-demo-sang-phiên-bản-2). Nếu một phiên có nhiều quyết định hoặc trạng thái giao nhận không khớp số liệu, giao dịch dừng để đối chiếu lịch sử.

## Bốn phép gộp và ánh xạ SQLite

| Kho | Bảng SQLite trước khi gộp | Thực thể đích | Khóa và quy tắc |
| --- | --- | --- | --- |
| D1 | `QUYEN` | `CAP_QUYEN` | Đổi FK số sang `ma_quyen` thuộc bộ mã quyền cố định. Khi chuyển dữ liệu, lấy `QUYEN.ma` theo FK hiện hành. Nhãn và thao tác lấy từ bộ mã. Giữ nguyên tài khoản, lớp, thời hạn, người cấp và thu hồi. |
| D7 | `SO_DU_CO` | `PHIEU_THU` | `SO_DU_CO.phieuNguon` là FK duy nhất. Chuyển tiền nộp thừa ban đầu thành thuộc tính của phiếu, mặc định 0. Đổi `SU_DUNG_SO_DU_CO.soDu` thành FK `phieuNguon` theo ánh xạ từ số dư sang phiếu. Giữ từng lần cấn trừ, hoàn và điều chỉnh. |
| D8 | `PHIEU_GIAO_NHAN_SUAT` | `CHOT_SUAT` | FK `bangChot` là duy nhất. Gom kết quả cuối và dữ liệu của `GIAO_SUAT_CHO_NHAN` theo cùng PK bảng chốt. Phiếu cuối ưu tiên khi ghép dữ liệu. Giữ giai đoạn bếp giao và giáo viên nhận, số cần giao lúc đối chiếu và người xác nhận từng bước. |
| D10 | `PHAN_HOI_DUYET` | `PHIEN_BAN_BAO_CAO` | Tối đa một quyết định trên phiên đã gửi. Đưa người quyết định, thời điểm, kết quả và nội dung về phiên. Mỗi lần nộp lại tạo phiên mới. Khi chuyển dữ liệu, rà các phiên có nhiều phản hồi để bảo toàn lịch sử trước khi áp dụng giới hạn một quyết định. |

**Quy ước.** PK của mỗi thực thể là `id`. FK có dấu `?` được để trống. Trong hình, `||` là đúng một, `o|` là không hoặc một, `o{` là không hoặc nhiều, `|{` là một hoặc nhiều. Các bản ghi D2–D9 có `phien_ghi` và `luc_cap_nhat` để truy vết báo cáo. Khoảng hiệu lực mặc định gồm ngày đầu và loại trừ ngày kết thúc.

## Hồ sơ và lớp

```mermaid
erDiagram
    TRE ||--o{ DOT_TIEP_NHAN : tre
    DOT_TIEP_NHAN ||--o{ GIAY_TO_TIEP_NHAN : dot
    TRE ||--o{ LICH_SU_HO_SO : tre
    TRE ||--o{ GIAM_HO : tre
    NGUOI_LIEN_HE ||--o{ GIAM_HO : nguoi
    GIAM_HO ||--o{ GIAY_UY_QUYEN : giamHo
    NGUOI_LIEN_HE ||--o{ GIAY_UY_QUYEN : nguoiNhan
    TRE ||--o{ LUU_Y : tre
    DANH_MUC ||--o{ LOP : namHoc
    DANH_MUC ||--o{ LOP : nhomTuoi
    LOP ||--o{ HIEU_LUC_LOP : lop
    TRE ||--o{ LICH_SU_XEP_LOP : tre
    LOP |o--o{ LICH_SU_XEP_LOP : lop
    NHAN_SU ||--o{ VAN_BANG : nhanSu
    NHAN_SU ||--o{ BIEN_DONG_NHAN_SU : nhanSu
    NHAN_SU ||--o{ DON_NGHI : nhanSu
    PHUONG_AN_PHAN_CONG |o--o{ PHAN_CONG : phuongAn
    NHAN_SU |o--o{ PHUONG_AN_PHAN_CONG : nguoiBanGiao
    LOP ||--o{ PHAN_CONG : lop
    NHAN_SU ||--o{ PHAN_CONG : giaoVien
    PHAN_CONG |o--o{ PHAN_CONG : thayCho
    PHAN_CONG |o--o{ PHAN_CONG : thayThe
    DON_NGHI |o--o{ PHAN_CONG : donNghi
    BIEN_DONG_NHAN_SU |o--o{ PHAN_CONG : bienDong
```

| Kho | Thực thể (PK: id) | Khóa ngoại | Thuộc tính chính |
| --- | --- | --- | --- |
| D2 | TRE | — | Mã trẻ duy nhất, họ tên, ngày sinh, số định danh nếu có |
| D2 | DOT_TIEP_NHAN | `tre` → TRE<br>`nguoi_lap` → TAI_KHOAN?<br>`nguoi_trinh` → TAI_KHOAN?<br>`nguoi_duyet` → TAI_KHOAN? | Mã đợt, kênh và ngày đăng ký, kết quả đối chiếu trùng, ngày dự kiến học, trạng thái, lý do, người và thời điểm duyệt |
| D2 | GIAY_TO_TIEP_NHAN | `dot` → DOT_TIEP_NHAN | Loại giấy tờ, mốc phải nộp, tình trạng đối chiếu, lịch hẹn bổ sung, ngày nhận |
| D2 | LICH_SU_HO_SO | `tre` → TRE<br>`nguoi_de_nghi` → TAI_KHOAN<br>`nguoi_thuc_hien` → TAI_KHOAN?<br>`nguoi_duyet` → TAI_KHOAN? | Đối tượng và khóa bản ghi thay đổi, trường, giá trị trước và giá trị đề nghị, căn cứ, người đề nghị/thực hiện/duyệt, thời điểm từng bước, kết quả, lý do quyết định |
| D2 | NGUOI_LIEN_HE | — | Họ tên, số điện thoại và định danh. Quan hệ với trẻ là thuộc tính của GIAM_HO hoặc giấy ủy quyền |
| D2 | GIAM_HO | `tre` → TRE<br>`nguoi` → NGUOI_LIEN_HE | Quan hệ với trẻ, giám hộ chính, từ ngày, đến ngày |
| D2 | GIAY_UY_QUYEN | `giamHo` → GIAM_HO<br>`nguoiNhan` → NGUOI_LIEN_HE | Số giấy, quan hệ của người nhận với trẻ, từ ngày, ngày kết thúc lưu cuối mở, thời điểm thu hồi và căn cứ |
| D2 | LUU_Y | `tre` → TRE<br>`nguoi_lap` → TAI_KHOAN? | Dị ứng hoặc chế độ chăm sóc, căn cứ, hiệu lực, trạng thái xác nhận |
| D1 | LOP | `namHoc` → DANH_MUC<br>`nhomTuoi` → DANH_MUC | Mã lớp duy nhất. Năm học và nhóm tuổi lấy từ hai FK danh mục đúng loại |
| D1 | HIEU_LUC_LOP | `lop` → LOP | Chỉ tiêu, trạng thái hoạt động, từ ngày, đến ngày, quyết định duyệt |
| D3 | LICH_SU_XEP_LOP | `nguoi_lap` → TAI_KHOAN?<br>`tre` → TRE<br>`lop` → LOP? | Loại biến động, diện đi học, từ ngày, đến ngày, lúc ghi, lý do, quyết định duyệt |
| D5 | NHAN_SU | — | Mã nhân sự, họ tên, ngày sinh, loại và số giấy tờ tùy thân, chức danh, loại nhân sự, loại hợp đồng, ngày tiếp nhận |
| D5 | VAN_BANG | `nhanSu` → NHAN_SU | Loại giấy tờ, số hiệu, ngày cấp, hạn dùng, tình trạng đối chiếu |
| D5 | BIEN_DONG_NHAN_SU | `nhanSu` → NHAN_SU<br>`nguoi_lap` → TAI_KHOAN?<br>`nguoi_xac_nhan` → TAI_KHOAN? | Trạng thái làm việc, điều kiện được đứng lớp và được dạy thay, khoảng hiệu lực, căn cứ, người xác nhận |
| D6 | DON_NGHI | `nhanSu` → NHAN_SU | Khoảng nghỉ, lý do, quyết định duyệt |
| D6 | PHUONG_AN_PHAN_CONG | `nguoi_ban_giao` → NHAN_SU?<br>`nguoi_lap` → TAI_KHOAN<br>`nguoi_quyet_dinh` → TAI_KHOAN? | Mã phương án duy nhất, năm học, ngày hiệu lực, trạng thái Nháp/Chờ duyệt/Đã duyệt, người lập, lúc trình, cảnh báo và lý do, người quyết định, lúc quyết định, ý kiến trả lại. Phương án đổi GVCN dài hạn ghi người bàn giao lớp |
| D6 | PHAN_CONG | `lop` → LOP<br>`giaoVien` → NHAN_SU<br>`phuongAn` → PHUONG_AN_PHAN_CONG?<br>`thayCho` → PHAN_CONG?<br>`thayThe` → PHAN_CONG?<br>`donNghi` → DON_NGHI?<br>`bienDong` → BIEN_DONG_NHAN_SU?<br>`nguoi_lap` → TAI_KHOAN?<br>`nguoi_duyet` → TAI_KHOAN? | Vai trò, ca, giờ bắt đầu/kết thúc, khoảng ngày. Dòng phương án lấy quyết định duyệt từ phương án. Dòng dạy thay độc lập giữ người lập/duyệt và trạng thái riêng, căn cứ vắng là đơn nghỉ đã duyệt hoặc tạm nghỉ đã xác nhận ở NV04 |

## Vận hành trong ngày

```mermaid
erDiagram
    TRE ||--o{ BAO_NGHI : tre
    LICH_SU_XEP_LOP ||--o{ LUOT_GIAO_NHAN : xepLop
    NGUOI_LIEN_HE |o--o{ LUOT_GIAO_NHAN : nguoi
    GIAM_HO |o--o{ LUOT_GIAO_NHAN : giamHo
    GIAY_UY_QUYEN |o--o{ LUOT_GIAO_NHAN : uyQuyen
    TAI_KHOAN ||--o{ LUOT_GIAO_NHAN : nguoiGhi
    YEU_CAU_NHAN_HO |o--o| LUOT_GIAO_NHAN : yeuCau
    LUOT_GIAO_NHAN ||--o{ YEU_CAU_NHAN_HO : luotDon
    TAI_KHOAN ||--o{ YEU_CAU_NHAN_HO : nguoiLap
    LOP ||--o{ NGAY_LOP : lop
    CAU_HINH ||--o{ NGAY_LOP : cauHinh
    NGAY_LOP ||--o{ CHUYEN_CAN_NGAY : ngayLop
    LICH_SU_XEP_LOP ||--o{ CHUYEN_CAN_NGAY : xepLop
    LUOT_GIAO_NHAN |o--o{ CHUYEN_CAN_NGAY : luotDon
    BAO_NGHI |o--o{ CHUYEN_CAN_NGAY : baoNghi
    CHUYEN_CAN_NGAY |o--o| CHUYEN_CAN_NGAY : thayThe
    TAI_KHOAN |o--o{ CHUYEN_CAN_NGAY : nguoi_ket_luan
    CHUYEN_CAN_NGAY |o--o{ DE_NGHI_DIEU_CHINH : chuyenCan
    LUOT_GIAO_NHAN |o--o{ DE_NGHI_DIEU_CHINH : luotCanCu
    NGAY_LOP |o--o{ DE_NGHI_DIEU_CHINH : ngayLopDich
    LICH_SU_XEP_LOP |o--o{ DE_NGHI_DIEU_CHINH : xepLopDich
    THUC_DON ||--o{ BUA_AN : thucDon
    TRE ||--o{ PHAN_HOI_BUA_AN : tre
    BUA_AN ||--o{ PHAN_HOI_BUA_AN : bua
    PHAN_HOI_BUA_AN |o--o{ CHI_TIET_SUAT : phanHoi
    BUA_AN ||--o{ CHOT_SUAT : bua
    NGAY_LOP ||--o{ CHOT_SUAT : ngayLop
    TAI_KHOAN |o--o{ CHOT_SUAT : ben_giao
    TAI_KHOAN |o--o{ CHOT_SUAT : ben_nhan
    CHOT_SUAT ||--o{ CHI_TIET_SUAT : bangChot
    CHUYEN_CAN_NGAY ||--o{ CHI_TIET_SUAT : chuyenCan
    CHOT_SUAT ||--o{ DIEU_CHINH_SUAT : bangChot
    CHI_TIET_SUAT |o--o{ DIEU_CHINH_SUAT : chiTiet
```

| Kho | Thực thể (PK: id) | Khóa ngoại | Thuộc tính chính |
| --- | --- | --- | --- |
| D9 | BAO_NGHI | `nguoi_huy` → TAI_KHOAN?<br>`tre` → TRE<br>`nguoi_ghi` → TAI_KHOAN | tu_ngay, den_ngay theo quy ước chung (ngày đầu tiên trẻ không còn nghỉ), lý do báo nghỉ, giờ tiếp nhận, kênh báo, người báo và người ghi |
| D9 | LUOT_GIAO_NHAN | `xepLop` → LICH_SU_XEP_LOP<br>`nguoi` → NGUOI_LIEN_HE?<br>`giamHo` → GIAM_HO?<br>`uyQuyen` → GIAY_UY_QUYEN?<br>`yeuCau` → YEU_CAU_NHAN_HO?<br>`nguoiGhi` → TAI_KHOAN<br>`nguoi_huy` → TAI_KHOAN?<br>`nguoi_duyet_huy` → TAI_KHOAN? | Loại đón/trả, thời điểm thực tế và lúc ghi, trạng thái hợp lệ/chờ duyệt hủy/đã hủy, người nhận thực tế với lượt trả, người hủy, thời điểm hủy, lý do hủy, người duyệt hủy lượt trả và lúc duyệt |
| D9 | YEU_CAU_NHAN_HO | `luotDon` → LUOT_GIAO_NHAN<br>`nguoiLap` → TAI_KHOAN<br>`nguoi_xac_minh` → TAI_KHOAN?<br>`nguoi_duyet` → TAI_KHOAN? | Họ tên, quan hệ, số điện thoại và số CCCD (che theo quyền) của người đến nhận; kênh, thời điểm và nội dung xác nhận của người giám hộ; kết quả đối chiếu CCCD, người và thời điểm xác minh; trạng thái chờ xác minh/chờ duyệt/đã duyệt/từ chối; mã duyệt, người duyệt, lúc duyệt, lý do |
| D4 | NGAY_LOP | `lop` → LOP<br>`cauHinh` → CAU_HINH | Ngày học, lúc bàn giao, lúc thực sự ghi bản bàn giao và cờ tạo bù (ghi sau mốc khi máy chủ mở lại), trạng thái khóa ngày/kỳ, thời điểm khóa ngày và thời điểm khóa kỳ |
| D4 | CHUYEN_CAN_NGAY | `ngayLop` → NGAY_LOP<br>`xepLop` → LICH_SU_XEP_LOP<br>`luotDon` → LUOT_GIAO_NHAN?<br>`baoNghi` → BAO_NGHI?<br>`thayThe` → CHUYEN_CAN_NGAY?<br>`nguoi_ket_luan` → TAI_KHOAN? | Kết quả có mặt/vắng/chờ xác minh, kết luận vắng kèm căn cứ và lúc ghi, kết quả bàn giao sáng, trạng thái hiệu lực/đã thay thế, phiên sửa. Trẻ và ngày lấy qua xepLop và ngayLop |
| D4 | DE_NGHI_DIEU_CHINH | `boBaoNghi` → BAO_NGHI?<br>`chuyenCan` → CHUYEN_CAN_NGAY?<br>`luotCanCu` → LUOT_GIAO_NHAN?<br>`ngayLopDich` → NGAY_LOP?<br>`xepLopDich` → LICH_SU_XEP_LOP?<br>`nguoi_de_nghi` → TAI_KHOAN<br>`nguoi_duyet` → TAI_KHOAN? | Loại đề nghị đổi kết quả/ghi đúng lớp có hiệu lực, giá trị trước/sau, kết luận vắng đề nghị, lý do, chứng cứ, người đề nghị/duyệt, thời điểm, trạng thái |
| D8 | THUC_DON | `nguoi_lap` → TAI_KHOAN?<br>`nguoi_trinh` → TAI_KHOAN? | Tuần, phiên, trạng thái duyệt, lúc duyệt và thông báo |
| D8 | BUA_AN | `thucDon` → THUC_DON | Ngày, mã bữa sáng/trưa/xế và văn bản nội dung thực đơn của bữa |
| D8 | PHAN_HOI_BUA_AN | `tre` → TRE<br>`bua` → BUA_AN<br>`nguoi_ghi` → TAI_KHOAN | Nội dung phản hồi, giờ dự kiến về, người ghi, lúc ghi, thời điểm thay thế hoặc hủy |
| D8 | CHOT_SUAT | `bua` → BUA_AN<br>`ngayLop` → NGAY_LOP<br>`nguoi_chot` → TAI_KHOAN<br>`ben_giao` → TAI_KHOAN?<br>`ben_nhan` → TAI_KHOAN? | Mốc chốt, số suất chốt ban đầu, trạng thái. Số thực giao, lúc giao, số thực nhận, số cần giao tại lúc đối chiếu, lúc nhận và lý do lệch. Duy nhất (bua, ngayLop) |
| D8 | CHI_TIET_SUAT | `bangChot` → CHOT_SUAT<br>`chuyenCan` → CHUYEN_CAN_NGAY<br>`phanHoi` → PHAN_HOI_BUA_AN? | Có suất lúc chốt, lý do loại |
| D8 | DIEU_CHINH_SUAT | `bangChot` → CHOT_SUAT<br>`chiTiet` → CHI_TIET_SUAT?<br>`nguoi_de_nghi` → TAI_KHOAN<br>`xac_nhan_bep` → TAI_KHOAN? | Chiều tăng/giảm, số suất đề nghị, số bếp xác nhận (0 khi từ chối, không vượt số đề nghị), lý do và thời điểm phát sinh, người đề nghị, người xác nhận của bếp, lúc xác nhận, trạng thái chờ/đã xác nhận/xác nhận một phần/từ chối. chiTiet ghi khi điều chỉnh gắn với một trẻ cụ thể |

## Học phí và công nợ

```mermaid
erDiagram
    KY_THU ||--o{ BANG_PHAI_THU : ky
    TRE ||--o{ BANG_PHAI_THU : tre
    TRE ||--o{ DOI_SOAT_TIEN_AN : tre
    KY_THU ||--o{ DOI_SOAT_TIEN_AN : kyGoc
    DOI_SOAT_TIEN_AN ||--o{ CAN_CU_NGAY : doiSoat
    CHUYEN_CAN_NGAY ||--o{ CAN_CU_NGAY : chuyenCan
    BANG_PHAI_THU ||--o{ KHOAN_PHAI_THU : bang
    KY_THU ||--o{ KHOAN_PHAI_THU : kyGoc
    DANH_MUC |o--o{ KHOAN_PHAI_THU : bieuPhi
    DOI_SOAT_TIEN_AN |o--o{ KHOAN_PHAI_THU : doiSoat
    TRE ||--o{ MIEN_GIAM_TRE : tre
    DANH_MUC ||--o{ MIEN_GIAM_TRE : loai
    MIEN_GIAM_TRE |o--o{ KHOAN_PHAI_THU : mienGiam
    KHOAN_PHAI_THU |o--o{ KHOAN_PHAI_THU : khoanApDung
    TRE ||--o{ PHIEU_THU : tre
    PHIEU_THU ||--o{ PHAN_BO_THANH_TOAN : phieu
    KHOAN_PHAI_THU ||--o{ PHAN_BO_THANH_TOAN : khoan
    TRE ||--o{ CHUNG_TU_DIEU_CHINH : tre
    KHOAN_PHAI_THU |o--o{ CHUNG_TU_DIEU_CHINH : khoanGoc
    PHIEU_THU |o--o{ CHUNG_TU_DIEU_CHINH : phieuGoc
    DOI_SOAT_TIEN_AN |o--o{ CHUNG_TU_DIEU_CHINH : doiSoat
    PHIEU_THU ||--o{ SU_DUNG_SO_DU_CO : phieuNguon
    KHOAN_PHAI_THU |o--o{ SU_DUNG_SO_DU_CO : khoanDich
    CHUNG_TU_DIEU_CHINH |o--o{ SU_DUNG_SO_DU_CO : chungTu
```

| Kho | Thực thể (PK: id) | Khóa ngoại | Thuộc tính chính |
| --- | --- | --- | --- |
| D7 | KY_THU | — | Mã kỳ, ngày đầu, ngày cuối, hạn nộp |
| D7 | BANG_PHAI_THU | `ky` → KY_THU<br>`tre` → TRE<br>`nguoi_lap` → TAI_KHOAN?<br>`nguoi_trinh` → TAI_KHOAN? | Trạng thái nháp/chờ duyệt/đã duyệt, thời điểm phát hành, ý kiến khi trả lại |
| D7 | DOI_SOAT_TIEN_AN | `tre` → TRE<br>`kyGoc` → KY_THU | Ngày dự kiến, tiền tạm thu, số ngày có mặt đã khóa, tiền quyết toán, trạng thái treo/đã đối soát, lý do, lần tính |
| D7 | CAN_CU_NGAY | `doiSoat` → DOI_SOAT_TIEN_AN<br>`chuyenCan` → CHUYEN_CAN_NGAY | Phiên sửa nguồn, giá trị lúc tính, đơn giá áp dụng |
| D7 | MIEN_GIAM_TRE | `nguoi_thu_hoi` → TAI_KHOAN?<br>`tre` → TRE<br>`loai` → DANH_MUC<br>`nguoi_lap` → TAI_KHOAN<br>`nguoi_duyet` → TAI_KHOAN? | Mức giảm theo số tiền hoặc tỷ lệ, khoản thu áp dụng, căn cứ đơn đề nghị, từ kỳ, đến kỳ (kỳ đầu tiên không còn áp dụng), người lập, người duyệt, lúc duyệt, trạng thái chờ duyệt/đã duyệt/từ chối/thu hồi |
| D7 | KHOAN_PHAI_THU | `bang` → BANG_PHAI_THU<br>`kyGoc` → KY_THU<br>`bieuPhi` → DANH_MUC?<br>`doiSoat` → DOI_SOAT_TIEN_AN?<br>`mienGiam` → MIEN_GIAM_TRE?<br>`khoanApDung` → KHOAN_PHAI_THU? | Loại khoản (học phí tháng, tạm thu tiền ăn, quyết toán tiền ăn, bù trừ, miễn giảm), số lượng, đơn giá, số tiền có dấu. Dòng miễn giảm mang số âm, trỏ quyết định miễn giảm và khoản được giảm. Cấn trừ số dư có ghi ở SU_DUNG_SO_DU_CO, không thành dòng khoản |
| D7 | PHIEU_THU | `tre` → TRE<br>`nguoi_thu` → TAI_KHOAN | Số biên lai, ngày thu, số tiền, phương thức, trạng thái, tiền nộp thừa ban đầu |
| D7 | PHAN_BO_THANH_TOAN | `phieu` → PHIEU_THU<br>`khoan` → KHOAN_PHAI_THU | Số tiền phân bổ, thời điểm ghi |
| D7 | CHUNG_TU_DIEU_CHINH | `tre` → TRE<br>`khoanGoc` → KHOAN_PHAI_THU?<br>`phieuGoc` → PHIEU_THU?<br>`doiSoat` → DOI_SOAT_TIEN_AN?<br>`nguoi_lap` → TAI_KHOAN<br>`nguoi_duyet` → TAI_KHOAN? | Loại điều chỉnh khoản/sửa biên lai/hoàn số dư có/hoàn chênh lệch khi thôi học, số tiền, lý do, người lập/duyệt, ngày hạch toán, trạng thái chờ duyệt/đã duyệt/từ chối, lý do từ chối |
| D7 | SU_DUNG_SO_DU_CO | `khoanDich` → KHOAN_PHAI_THU?<br>`chungTu` → CHUNG_TU_DIEU_CHINH?<br>`phieuNguon` → PHIEU_THU | Loại sử dụng cấn trừ kỳ sau hoặc hoàn/điều chỉnh giảm số dư, số tiền sử dụng và thời điểm hạch toán |

## Báo cáo và quản trị

```mermaid
erDiagram
    NHAN_SU ||--o| TAI_KHOAN : nhanSu
    TAI_KHOAN ||--o{ CAP_QUYEN : taiKhoan
    LOP |o--o{ CAP_QUYEN : lop
    TAI_KHOAN ||--o{ NHAT_KY_TAI_KHOAN : taiKhoan
    BAO_CAO ||--o{ PHIEN_BAN_BAO_CAO : baoCao
    TAI_KHOAN ||--o{ PHIEN_BAN_BAO_CAO : nguoiLap
    TAI_KHOAN |o--o{ PHIEN_BAN_BAO_CAO : nguoi_quyet_dinh
    PHIEN_BAN_BAO_CAO ||--o{ ANH_CHUP : phien
    ANH_CHUP ||--o{ NGUON_ANH_CHUP : dong
```

| Kho | Thực thể (PK: id) | Khóa ngoại | Thuộc tính chính |
| --- | --- | --- | --- |
| D1 | TAI_KHOAN | `nhanSu` → NHAN_SU | Tên đăng nhập duy nhất, mật khẩu đã băm (không lưu mật khẩu gốc), trạng thái hoạt động/khóa |
| D1 | CAP_QUYEN | `taiKhoan` → TAI_KHOAN<br>`lop` → LOP?<br>`nguoi_cap` → TAI_KHOAN | Mã quyền cố định `ma_quyen`, vai trò tại lần cấp, từ/đến thời điểm, lúc thu hồi. Lớp để trống nếu cấp toàn trường |
| D1 | NHAT_KY_TAI_KHOAN | `taiKhoan` → TAI_KHOAN<br>`nguoi_thuc_hien` → TAI_KHOAN | Thao tác khóa/mở, thời điểm, người thực hiện, lý do |
| D1 | DANH_MUC | — | Loại, mã nghiệp vụ, phiên, giá trị, khoảng hiệu lực, trạng thái duyệt. Với loại báo cáo: chỉ tiêu, bộ phận và phạm vi phải nộp, kỳ và hạn gửi |
| D1 | CAU_HINH | `nguoi_duyet` → TAI_KHOAN | Phiên cấu hình, giờ đón/trả, bàn giao, khóa ngày; với từng bữa: giờ chốt, nguồn lấy danh sách và định mức khẩu phần; khoảng hiệu lực, người duyệt |
| D10 | BAO_CAO | — | Mã báo cáo duy nhất, định kỳ hoặc đột xuất, loại, kỳ, bộ phận, phạm vi |
| D10 | PHIEN_BAN_BAO_CAO | `baoCao` → BAO_CAO<br>`nguoiLap` → TAI_KHOAN<br>`nguoi_quyet_dinh` → TAI_KHOAN? | Số phiên, trạng thái xử lý, lúc gửi, cờ trễ, ghi chú, tệp. Quyết định, nội dung phản hồi và thời điểm quyết định. Duy nhất (baoCao, so_phien) |
| D10 | ANH_CHUP | `phien` → PHIEN_BAN_BAO_CAO | Mã chỉ tiêu, chiều tổng hợp, giá trị tại lúc gửi, ghi chú dòng, loại nguồn và điều kiện lọc tại lúc gửi. Duy nhất (phien, chi_tieu, chieu) |
| D10 | NGUON_ANH_CHUP | `dong` → ANH_CHUP | Khóa và phiên bản ghi nguồn tại lúc gửi. Duy nhất (dong, khoa_nguon). Kiểm tra khóa theo loại nguồn của dòng ảnh chụp |

## Bảng lịch sử và chi tiết trong SQLite

Bảy bảng dưới đây thuộc nhóm 13 bảng của lược đồ nền phục vụ triển khai. Chúng giữ lịch sử thay đổi hoặc dòng chi tiết của thực thể đích, nên không tính vào 48 thực thể. Tên cột lấy theo [schema SQLite](../../../database/schema_sqlite.sql).

```mermaid
erDiagram
    NGUOI_LIEN_HE ||--o{ LICH_SU_LIEN_HE : nguoi
    TAI_KHOAN ||--o{ LICH_SU_LIEN_HE : nguoi_thuc_hien
    LUOT_GIAO_NHAN ||--o{ THEO_DOI_TRA_MUON : luotDon
    NHAN_SU ||--o{ THEO_DOI_TRA_MUON : nhanSu
    TAI_KHOAN ||--o{ THEO_DOI_TRA_MUON : nguoi_ghi
    NHAN_SU ||--o{ GIAY_TO_NHAN_SU : nhanSu
    NHAN_SU ||--o{ LICH_SU_NHAN_SU : nhanSu
    TAI_KHOAN ||--o{ LICH_SU_NHAN_SU : nguoi_thuc_hien
    THUC_DON ||--o{ THONG_BAO_THUC_DON : thucDon
    LOP ||--o{ THONG_BAO_THUC_DON : lop
    TAI_KHOAN ||--o{ THONG_BAO_THUC_DON : nguoi_ghi
    BANG_PHAI_THU ||--o{ LICH_SU_NHAC_NO : bang
    TAI_KHOAN ||--o{ LICH_SU_NHAC_NO : nguoi_nhac
    CHUNG_TU_DIEU_CHINH ||--o{ BUT_TOAN_PHAN_BO : chungTu
    PHIEU_THU ||--o{ BUT_TOAN_PHAN_BO : phieu
    KHOAN_PHAI_THU ||--o{ BUT_TOAN_PHAN_BO : khoan
```

| Bảng | Kho | Khóa ngoại | Thuộc tính và ràng buộc |
| --- | --- | --- | --- |
| LICH_SU_LIEN_HE | D2 | `nguoi` → NGUOI_LIEN_HE<br>`nguoi_thuc_hien` → TAI_KHOAN | Trường đã sửa, giá trị trước và sau, căn cứ, thời điểm |
| GIAY_TO_NHAN_SU | D5 | `nhanSu` → NHAN_SU | Loại giấy tờ, kết quả đối chiếu, ngày nhận. Đã đối chiếu thì phải có ngày nhận. Duy nhất (nhanSu, loai) |
| LICH_SU_NHAN_SU | D5 | `nhanSu` → NHAN_SU<br>`nguoi_thuc_hien` → TAI_KHOAN | Đối tượng và khóa bản ghi đã sửa, trường, giá trị trước và sau, căn cứ, thời điểm |
| BUT_TOAN_PHAN_BO | D7 | `chungTu` → CHUNG_TU_DIEU_CHINH<br>`phieu` → PHIEU_THU<br>`khoan` → KHOAN_PHAI_THU | Số tiền khác 0. Duy nhất (chungTu, phieu, khoan) |
| LICH_SU_NHAC_NO | D7 | `bang` → BANG_PHAI_THU<br>`nguoi_nhac` → TAI_KHOAN | Kênh nhắc, nội dung, số còn nợ lúc nhắc (lớn hơn 0), thời điểm nhắc. Chỉ thêm dòng, không sửa và không xóa |
| THONG_BAO_THUC_DON | D8 | `thucDon` → THUC_DON<br>`lop` → LOP<br>`nguoi_ghi` → TAI_KHOAN | Thời điểm ghi. Duy nhất (thucDon, lop) |
| THEO_DOI_TRA_MUON | D9 | `luotDon` → LUOT_GIAO_NHAN<br>`nhanSu` → NHAN_SU<br>`nguoi_ghi` → TAI_KHOAN | Nhân sự phụ trách, phương án xử lý (không để trống), thời điểm ghi |

## Chuẩn hóa 3NF, khóa nối và bản số

- Mỗi dòng có một PK và các thuộc tính nguyên tử mô tả đúng đối tượng hoặc giao dịch. Các bảng chi tiết nhiều dòng như GIAY_TO_TIEP_NHAN, CHI_TIET_SUAT và KHOAN_PHAI_THU giữ FK tới bản ghi chủ.
- Ba nhóm thuộc tính được gộp về bản ghi chủ phụ thuộc vào đúng một khóa `phieuNguon`, `bangChot` hoặc `phien` ở SQLite. Mã quyền có miền cố định. Tên quyền và tên lớp được tra theo mã hoặc FK, không lưu lặp trên lần cấp quyền. Trạng thái đối chiếu suất được tính từ số cần giao, thực giao và thực nhận. Số dư còn lại được tính từ tiền nộp thừa ban đầu và các lần sử dụng.
- Trẻ và ngày của CHUYEN_CAN_NGAY lấy qua hai FK; duy nhất một kết quả hiệu lực cho mỗi cặp trẻ và ngày kể cả khi đổi lớp. SQLite đang giữ cột sao chép và chỉ mục có điều kiện cho bất biến này. Khi triển khai đúng mô hình đích, kiểm tra cặp qua các FK trong giao dịch. Năm học và nhóm tuổi của lớp lấy từ DANH_MUC. Điều kiện lọc được giữ một lần trên ANH_CHUP, mỗi NGUON_ANH_CHUP chỉ giữ khóa và phiên nguồn. Ảnh chụp, đơn giá áp dụng và số tiền ghi nhận tại thời điểm nghiệp vụ là dữ kiện lịch sử.
- Các khóa nghiệp vụ bổ sung gồm `TAI_KHOAN(nhanSu)`, `NGAY_LOP(lop, ngay_hoc)`, `BANG_PHAI_THU(tre, ky)`, `CAN_CU_NGAY(doiSoat, chuyenCan)`, `CHOT_SUAT(bua, ngayLop)`, `CHI_TIET_SUAT(bangChot, chuyenCan)` và `PHIEN_BAN_BAO_CAO(baoCao, so_phien)`. Trong CHOT_SUAT, hai tài khoản xác nhận có thể trống trước khi tới bước tương ứng. Trong PHIEN_BAN_BAO_CAO, các trường quyết định có thể trống khi chưa có quyết định.

| Liên kết | PK/FK của bảng nối | Bản số và thuộc tính của liên kết |
| --- | --- | --- |
| TRE ↔ NGUOI_LIEN_HE | `GIAM_HO.id`, FK `tre`, `nguoi` | Mỗi đầu 1 → 0..n dòng giám hộ. Mỗi dòng cần đúng một trẻ và một người. Giữ quan hệ, cờ giám hộ chính và khoảng hiệu lực. |
| NHAN_SU ↔ LOP | `PHAN_CONG.id`, FK `giaoVien`, `lop` | Mỗi đầu 1 → 0..n phân công. Mỗi dòng cần đúng một giáo viên và một lớp. Giữ vai trò, ca, hiệu lực và căn cứ dạy thay. |
| PHIEU_THU ↔ KHOAN_PHAI_THU | `PHAN_BO_THANH_TOAN.id`, FK `phieu`, `khoan` | Mỗi đầu 1 → 0..n phân bổ. Mỗi dòng cần đúng một phiếu và một khoản cùng trẻ. Giữ số tiền phân bổ và lúc ghi. |

| FK liên phân hệ | Bản số | Ý nghĩa |
| --- | --- | --- |
| `CHUYEN_CAN_NGAY.luotDon` (TV1 · D4) → `LUOT_GIAO_NHAN.id` (TV2 · D9) | Một kết quả tham chiếu 0..1 lượt đón. Một lượt có thể được viện dẫn bởi 0..n dòng lịch sử, với tối đa một kết quả hiệu lực cho trẻ/ngày. | Chuyên cần có mặt phải có lượt đón hợp lệ. Giữ được căn cứ khi chỉnh sau khóa. |
| `CAN_CU_NGAY.chuyenCan` (TV2 · D7) → `CHUYEN_CAN_NGAY.id` (TV1 · D4) | Mỗi căn cứ có đúng một dòng chuyên cần. Một dòng có thể được dùng trong 0..n lần đối soát. | Đối soát tiền ăn theo kết quả có mặt đã khóa, giữ phiên và đơn giá tại lần tính. |

## Ràng buộc toàn vẹn và lịch sử tại năm điểm bàn giao

1. **Đón trẻ → chuyên cần** (QT-DT-01, QT-DD-03, QT-XL-05). Một NGAY_LOP cho mỗi lớp/ngày. Khóa duy nhất (mã trẻ, ngày học) trên các dòng chuyên cần ở trạng thái hiệu lực; hai giá trị này phải khớp xepLop và ngayLop khi ghi. Khoảng xếp lớp của dòng hiệu lực phải chứa ngày và cùng lớp với NGAY_LOP. Khi xếp lớp hoặc chuyển lớp hồi tố làm ngày đã khóa thuộc lớp khác, đề nghị loại ghi đúng lớp mang ngayLopDich và xepLopDich (chuyenCan để trống nếu trẻ chưa có dòng nào trong ngày). Khi duyệt, tạo dòng mới ở lớp đích với thayThe trỏ dòng cũ và chuyển dòng cũ sang đã thay thế trong cùng giao dịch; dòng đã thay thế giữ tham chiếu khoảng cũ làm lịch sử và không được đếm. Mỗi đề nghị phải có chuyenCan hoặc đủ ngayLopDich và xepLopDich. Kết quả Có mặt phải dẫn về lượt loại đón của cùng trẻ/ngày; báo nghỉ và lượt trả không tạo Có mặt. Giữ bản bàn giao 08:30 và kết quả khóa 09:00 theo phiên cấu hình ngày đó. Từ đúng mốc khóa, ghi hoặc hủy lượt làm thay đổi kết quả phải tạo đề nghị, giữ kết quả khóa đến khi duyệt. Kiểm tra lại lượt còn hợp lệ khi duyệt Có mặt. Lưu cả lượt hủy và các quyết định từ chối để giải thích chênh lệch giữa kết quả khóa và nguồn hiện hành.
2. **Hồ sơ → trả trẻ** (QT-HS-05, QT-DT-04). GIAM_HO nối trẻ với người liên hệ theo thời hạn, cho phép cùng một người là giám hộ của nhiều trẻ. Giấy ủy quyền phải do giám hộ của chính trẻ cấp, có đủ hai đầu thời hạn. Lượt trả thành công cần lượt đón hợp lệ trước đó và đúng một căn cứ trong ba FK giamHo, uyQuyen, yeuCau: giám hộ còn hiệu lực, giấy ủy quyền còn hiệu lực đúng người nhận, hoặc YEU_CAU_NHAN_HO đã duyệt của chính lượt đón đó. Yêu cầu nhận trẻ hộ được lập trước lượt trả, gắn với lượt đón của trẻ trong ngày, và chỉ dùng được cho một lượt trả. Danh tính người nhận hộ lưu trên yêu cầu thuộc D9, NV08 không ghi vào NGUOI_LIEN_HE của D2. Giữ yêu cầu chờ xác minh, bị từ chối hoặc hết khung trả. Hủy lượt trả cần người duyệt hủy khác rỗng (QT-DT-07); không hủy lượt đón khi còn lượt trả chưa hủy. Kiểm tra quyền ghi/duyệt theo lớp và ca tại thời điểm giao dịch.
3. **Xếp lớp ↔ phân công** (QT-PC-01, QT-PC-03). Dùng khoảng hiệu lực đầu đóng, cuối mở cho lịch sử lớp, phân công, giám hộ, báo nghỉ và miễn giảm. Giấy ủy quyền cũng lưu cuối mở bằng `Đến ngày` cộng một ngày, nên ủy quyền ghi đến hết 30/11 còn hiệu lực ngày 30/11 và hết hiệu lực ngày 01/12. Mỗi trẻ chỉ thuộc một lớp đang học tại một thời điểm. Khi chuyển, kết thúc khoảng cũ và mở khoảng mới trong cùng giao dịch. Sĩ số lấy từ các khoảng đã duyệt thuộc diện đi học. Kiểm tra lớp hoạt động, chỉ tiêu và định mức giáo viên tại ngày hiệu lực. PHAN_CONG nối nhân sự với lớp qua ca và vai trò; dòng dạy thay dẫn về dòng gốc và đúng một căn cứ vắng: đơn nghỉ đã duyệt (donNghi) hoặc tạm nghỉ đã xác nhận (bienDong). Tra giáo viên thực tế theo ca, loại thời gian nghỉ và kiểm tra xung đột giờ. Giữ thời điểm ghi bên cạnh ngày hiệu lực để nhận diện hồi tố.
4. **Diện đi học, chuyên cần, suất ăn và công nợ** (QT-DD-07, QT-SA-04, QT-SA-05, QT-HP-02, QT-HP-03, QT-HP-05, QT-HP-06, QT-HP-07).
   - UC-18 ghi phản hồi ngay khi đã có trẻ và bữa trên thực đơn. UC-15 chọn phản hồi cùng trẻ/bữa còn hiệu lực tại mốc chốt và lưu tham chiếu trên chi tiết suất. Bữa sáng xét giờ đến tại mốc chốt; trưa/xế dùng bàn giao sáng, đối chiếu lưu ý và giờ về trước bữa. Mỗi lớp/bữa có một bảng chốt, mỗi trẻ có tối đa một chi tiết trên bảng. Giữ số chốt ban đầu. Điều chỉnh sau chốt thuộc bảng chốt, có thể gắn hoặc không gắn một trẻ, và giữ riêng số đề nghị với số bếp xác nhận. Số cần giao bằng số chốt cộng tổng số bếp xác nhận có dấu. Khi bếp xác nhận một điều chỉnh giảm, số xác nhận không vượt số cần giao hiện tại, nên số cần giao luôn không âm. Theo giả định khảo sát NV07 và Mẫu 03, mỗi bảng chốt có tối đa một phiếu bàn giao cuối cùng; đối chiếu riêng số cần giao, thực giao và thực nhận.
   - Tiền ăn tạm tính theo ngày dự kiến thuộc diện đi học. Cuối kỳ, CAN_CU_NGAY ghi từng ngày Có mặt đã khóa của cùng trẻ, cùng kỳ gốc, duy nhất theo lần đối soát và ngày chuyên cần. Treo đối soát riêng trẻ còn ngày chưa khóa hoặc đề nghị chờ duyệt có thể đổi Có mặt. Hồi tố tạo lần tính mới, chỉ ghi phần chênh sau các bù trừ đã phát hành; khi thôi học xử lý điều chỉnh/hoàn theo quyết định.
   - Mỗi trẻ/kỳ có một bảng phải thu. Khoản bù trừ ghi trên bảng kỳ xử lý nhưng giữ FK kỳ gốc. Nợ cũ hiển thị từ khoản gốc. PHAN_BO_THANH_TOAN nối M–N giữa phiếu và khoản, cho phép thu nhiều lần hoặc thu nhiều kỳ trên một phiếu. Chỉ phân bổ trong cùng trẻ, tổng phân bổ không vượt tiền thu hoặc dư nợ tương ứng. Phần thu thừa ghi trên PHIEU_THU và mỗi lần dùng ghi một SU_DUNG_SO_DU_CO trỏ phiếu nguồn (mục Số dư có học phí). Số dư còn lại không lưu thành cột mà tính bằng tiền nộp thừa ban đầu trừ tổng các lần sử dụng; giá trị này không âm. Chứng từ hoàn số dư có chỉ cần trẻ và phiếu nguồn, không cần khoản gốc, và không vượt số dư còn lại tại lúc duyệt. Chứng từ điều chỉnh một khoản giữ khoản gốc, kỳ gốc tra qua khoản đó; mọi chứng từ có cùng trẻ với khoản hoặc phiếu được tham chiếu. Chứng từ bị từ chối giữ lý do và không hạch toán. Giữ nguyên biên lai đã phát hành.
   - Miễn giảm chỉ áp dụng khi MIEN_GIAM_TRE đã duyệt và kỳ thu nằm trong khoảng từ kỳ, đến kỳ (QT-HP-03). Mỗi quyết định tạo tối đa một dòng miễn giảm trên mỗi khoản được giảm. Khi trẻ có nhiều miễn giảm, tổng các dòng miễn giảm của một khoản không vượt số tiền khoản đó, nên số phải thu sau miễn giảm không âm.
5. **Nguồn → phiên báo cáo** (QT-BC-02, QT-BC-04, QT-BC-05). Theo QT-BC-06, chỉ báo cáo định kỳ duy nhất theo loại/kỳ/bộ phận/phạm vi. Mỗi sự việc đột xuất có mã báo cáo riêng. Số phiên duy nhất trong từng báo cáo. Người lập lưu và mở lại phiên Nháp cùng ghi chú dòng và tệp. D1 xác định bộ phận phải nộp và hạn gửi theo loại/kỳ. Khi gửi, lưu phiên, các dòng ảnh chụp và nguồn trong cùng giao dịch. Mỗi ANH_CHUP giữ loại nguồn và điều kiện lọc, kể cả khi không có bản ghi khớp. Kho suy ra từ loại nguồn, kỳ và phạm vi lấy theo báo cáo cùng chiều tổng hợp. Mỗi NGUON_ANH_CHUP giữ khóa và phiên của một bản ghi khớp. Máy chủ kiểm tra khóa theo loại nguồn. Khi gửi, lưu khóa và `phiên` của mọi bản ghi khớp điều kiện lọc của dòng chỉ tiêu. Mỗi lần ghi nghiệp vụ tại D2–D9, kể cả đóng ngày kết thúc của một khoảng hoặc đặt dấu hủy, tăng `phiên` của bản ghi và cập nhật `lúc ghi`. Bản ghi có `lúc ghi` sau lúc gửi trong kho nguồn kích hoạt việc chạy lại điều kiện lọc đã lưu: khóa mới khớp, khóa đã lưu không còn khớp hoặc `phiên` khác đều là thay đổi ảnh hưởng phiên báo cáo. Cách so này không cần lưu riêng phạm vi trước và sau. Vì điều kiện lọc được lưu cùng dòng chỉ tiêu, cách so trên phát hiện cả bản ghi mới và hồi tố chuyển lớp, kể cả khi số liệu ban đầu bằng 0. Với Đã gửi, cảnh báo người lập và chuyển BGH xem xét Yêu cầu bổ sung. Với Đã duyệt, chuyển Cần cập nhật và giữ quyết định duyệt cũ. Lần gửi lại có số phiên mới. Tổng hợp lấy ảnh của phiên gần nhất từng được duyệt, đánh dấu đang cập nhật hoặc chưa đầy đủ theo tình trạng bộ phận.

**Tiếp nhận và cập nhật.** Khi trẻ quay lại, mở đợt mới trên cùng mã trẻ và giữ giấy tờ, lịch hẹn, quyết định của từng đợt. Mỗi đề nghị sửa tạo lịch sử riêng. Nếu bị từ chối, giữ giá trị hiện hành và lưu giá trị đề nghị cùng quyết định từ chối.

**Đối chiếu theo ngày.** Một báo nghỉ bao phủ mọi ngày d có tu_ngay ≤ d < den_ngay, và den_ngay phải sau tu_ngay. Báo nghỉ một ngày 14/10 lưu tu_ngay 14/10, den_ngay 15/10. Yêu cầu nhận trẻ hộ giữ kết quả xác minh và quyết định từ chối dù không phát sinh lượt trả. Khi tiếp nhận nhân sự, ghi điều kiện đứng lớp và dạy thay ban đầu trong lịch sử hiệu lực.

**Quản trị hiệu lực.** Mỗi nhân sự có tối đa một tài khoản. Người kiêm nhiệm dùng một tài khoản có hệ thống con chính và các hệ thống con cấp thêm. SQLite lưu mỗi lần cấp thêm và thu hồi là một dòng CAP_HE_THONG_CON (`taiKhoan`, `nguoi_cap`, `nguoi_thu_hoi` → TAI_KHOAN), tối đa một dòng còn hiệu lực cho mỗi cặp tài khoản và hệ thống con. Người lập và người trình được lưu để chặn tự duyệt khi một người giữ cả hai vai. CAP_QUYEN lưu từng lần cấp và thu hồi. Duyệt ngoại lệ, điều chỉnh sau khóa và thao tác ở lớp phải đối chiếu quyền tại thời điểm thực hiện. Danh mục, chỉ tiêu lớp, biểu phí và cấu hình đã sử dụng được giữ theo phiên; các khoảng đã duyệt của cùng mã và phạm vi không chồng lấn. Các trường người lập, ghi, xác nhận và duyệt trong bảng thuộc tính tham chiếu tài khoản thực hiện. Giữ chứng từ và phiên đã được viện dẫn khi kết thúc hiệu lực.

## Ràng buộc bổ sung theo Use Case

### Phương án phân công (UC-05)

Một phương án có thể chưa có dòng khi lưu Nháp. Mỗi dòng phân công chính thức thuộc đúng một phương án, kể cả khi đang ở bản nháp. Dòng dạy thay độc lập để trống `phuongAn`, tham chiếu dòng gốc qua `thayCho` và có đúng một căn cứ vắng: `donNghi` trỏ đơn nghỉ ngắn ngày đã duyệt, hoặc `bienDong` trỏ biến động tạm nghỉ đã xác nhận của chính giáo viên dòng gốc (UC-05, PDT-2026-10-01). Khoảng dạy thay nằm trong khoảng vắng của căn cứ. Dòng phương án để trống cả hai căn cứ. Với dòng điều chỉnh giữa năm, `thayThe` xác định dòng cũ bị kết thúc hiệu lực.

Khi trình, phương án chuyển từ Nháp sang Chờ duyệt và khóa các dòng. Ban giám hiệu có thể trả về Nháp kèm ý kiến. Người duyệt phải khác người lập. Khi duyệt, kiểm tra lại nhân sự, lớp, trùng ca và chủ nhiệm trên lịch dự kiến sau thay đổi. Lưu cảnh báo định mức để Ban giám hiệu quyết định. Chốt phương án, kích hoạt toàn bộ dòng mới từ ngày hiệu lực và kết thúc các dòng cũ được thay tại cùng mốc trong một giao dịch. Các dòng cũ vẫn có hiệu lực trước mốc đó theo khoảng đầu đóng, cuối mở. Nếu giao dịch thất bại, lịch đã duyệt trước đó vẫn có hiệu lực. NV03 và NV08 chỉ tra phương án đã duyệt theo ngày hiệu lực và dòng dạy thay đã duyệt còn hiệu lực.

### Số dư có học phí (UC-06, UC-07, QT-HP-07)

Khi ghi thu, phân bổ vào các khoản còn nợ theo kỳ cũ trước. Ghi tiền nộp thừa ban đầu trên PHIEU_THU trong cùng giao dịch phát hành biên lai và khóa thuộc tính này sau khi phát hành. Số còn dùng được của mỗi nguồn bằng tiền nộp thừa ban đầu trừ tổng SU_DUNG_SO_DU_CO đã hạch toán. Tổng hợp các nguồn của cùng trẻ để ra số dư có hiện hành.

Mỗi dòng SU_DUNG_SO_DU_CO có đúng một đích:

- **Cấn trừ kỳ sau:** Gắn `khoanDich` thuộc bảng phải thu của cùng trẻ khi bảng được duyệt và phát hành. Dòng cấn trừ giảm số còn phải nộp trên khoản đích, không ghi thành lần thu tiền mới.
- **Hoàn hoặc điều chỉnh giảm số dư:** Gắn `chungTu` đã duyệt. Với chứng từ xử lý phần thu thừa, `khoanGoc` để trống và `phieuGoc` là phiếu nguồn của các dòng sử dụng. Nếu yêu cầu hoàn lấy từ nhiều phiếu nguồn, mỗi phiếu có chứng từ riêng. Tổng các dòng sử dụng bằng số tiền chứng từ hạch toán. Với chứng từ điều chỉnh khoản phải thu hoặc quyết toán tiền ăn, `khoanGoc` bắt buộc theo nghiệp vụ.

Số tiền sử dụng phải dương, không vượt số dư còn lại của nguồn và, khi cấn trừ, không vượt số còn phải nộp của khoản đích. Kiểm tra các giới hạn và ghi dòng sử dụng trong cùng giao dịch phát hành bảng phải thu hoặc hạch toán chứng từ. Mỗi lần phát hành hoặc hạch toán chỉ ghi một lần, kể cả khi xử lý lại.

### Phát hiện nguồn đổi (UC-10, QT-BC-04)

Không có bảng lịch sử phiên nguồn riêng. D10 chỉ do 10.0 ghi, nên 2.0–9.0 không ghi gì vào D10 khi cập nhật nguồn. Mỗi lần ghi ở D2–D9 chỉ tăng `phiên` và cập nhật `lúc ghi` trên chính bản ghi của kho đó. Khi gửi, chụp chỉ tiêu và dẫn chứng từ cùng một trạng thái nguồn nhất quán. 10.0 đọc các bản ghi có `lúc ghi` sau lúc gửi và chạy lại điều kiện lọc đã lưu theo ràng buộc 5. Với chuyển lớp hồi tố, cả khoảng cũ bị rút ngắn và khoảng mới được mở đều có `lúc ghi` mới, nên phạm vi trước và sau đều được xét mà không cần lưu riêng. Báo cáo đã duyệt bị ảnh hưởng chuyển Cần cập nhật, giữ ảnh chụp và quyết định duyệt của phiên cũ. Khi gửi lại, tạo phiên báo cáo và ảnh chụp mới.

## Ca đối chiếu mô hình

| Ca | Dấu vết dữ liệu và kết quả |
| --- | --- |
| Nộp 4.000.000 đồng, phân bổ 3.700.000 đồng, cấn trừ kỳ sau | Phiếu thu ghi 300.000 đồng nộp thừa ban đầu. Khi phát hành bảng kỳ sau có khoản còn phải nộp ít nhất 300.000 đồng, ghi SU_DUNG_SO_DU_CO 300.000 đồng tới khoản đó. Số còn phải nộp giảm 300.000 đồng, số dư còn lại bằng 0 và biên lai gốc giữ nguyên. |
| Cùng số dư ban đầu 300.000 đồng, hoàn khi thôi học | Trong nhánh này số dư chưa được cấn trừ. Ghi chứng từ hoàn đã duyệt 300.000 đồng mang `tre`, trỏ phiếu thu gốc, bỏ trống `khoanGoc`, và ghi dòng sử dụng trỏ chứng từ. Số dư còn lại bằng 0, biên lai gốc giữ nguyên. Nếu chứng từ bị từ chối, không ghi dòng sử dụng và số dư vẫn là 300.000 đồng. |
| Duyệt phương án thay giáo viên từ ngày 15/10 | Bản nháp và bản chờ duyệt chưa đổi lịch. Khi duyệt thành công, dòng cũ kết thúc tại 15/10, dòng mới có hiệu lực từ 15/10. Nếu duyệt thất bại, cả hai thay đổi đều không được ghi. |
| Dạy thay khi tạm nghỉ (PDT-2026-10-01) | Trần Thu Trang có biến động tạm nghỉ đã xác nhận 19/10–02/11. Dòng dạy thay của Trịnh Thị Nga ở Mầm 2 có `thayCho` là dòng gốc, `bienDong` là biến động đó, `donNghi` trống, khoảng 19/10–31/10 (cuối mở, tức dạy đến hết 30/10). |
| Báo cáo sĩ số lớp B đã duyệt có chỉ tiêu cuối tháng 10 bằng 0, sau đó ghi chuyển trẻ từ lớp A sang lớp B hồi tố từ 20/10 | Ảnh chụp phiên 1 giữ giá trị 0 và có dòng truy vấn cho lớp B tại cuối kỳ. Khoảng xếp lớp mới ở D3 có `lúc ghi` sau lúc gửi; chạy lại điều kiện lọc cho một khóa mới khớp dù phiên 1 không có dẫn chứng bản ghi. Chỉ tiêu hiện hành tăng lên 1, báo cáo chuyển Cần cập nhật. Phiên 1 giữ giá trị 0 và quyết định duyệt. Khi gửi lại, phiên 2 chụp giá trị 1. |
