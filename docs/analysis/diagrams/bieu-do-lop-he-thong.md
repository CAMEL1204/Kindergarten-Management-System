# Biểu đồ lớp hệ thống quản lý trường mầm non

Biểu đồ lớp miền nghiệp vụ ở mức phân tích, dựa trên [ERD hệ thống](erd-he-thong.md) và dùng cùng tên cho 52 lớp tương ứng với các thực thể. Bốn hình là bốn góc nhìn của cùng một mô hình. Lớp xuất hiện ở nhiều hình đại diện cho cùng một khái niệm.

Mỗi lớp có thuộc tính định danh `id` và một số thuộc tính nghiệp vụ tiêu biểu. Nhãn trên đường liên kết cho biết vai trò của quan hệ. Bội số `1` là đúng một, `0..1` là tùy chọn tối đa một, `0..*` là có thể có nhiều. Xem ERD để tra đầy đủ thuộc tính, khóa và ràng buộc.

## 1. Hồ sơ và lớp

```mermaid
classDiagram
    direction LR
    class TRE {
        id
        maTre
        hoTen
        ngaySinh
    }
    class DOT_TIEP_NHAN {
        id
        maDot
        ngayDangKy
        trangThai
    }
    class GIAY_TO_TIEP_NHAN {
        id
        loaiGiayTo
        hanNop
        ngayNhan
    }
    class LICH_SU_HO_SO {
        id
        truong
        giaTriTruoc
        giaTriDeNghi
    }
    class GIAM_HO {
        id
        quanHe
        giamHoChinh
        tuNgay
        denNgay
    }
    class NGUOI_LIEN_HE {
        id
        hoTen
        soDienThoai
    }
    class GIAY_UY_QUYEN {
        id
        soGiay
        tuNgay
        denNgay
    }
    class LUU_Y {
        id
        noiDung
        trangThaiXacNhan
    }
    class LOP {
        id
        maLop
        namHoc
        nhomTuoi
    }
    class HIEU_LUC_LOP {
        id
        chiTieu
        trangThai
        tuNgay
        denNgay
    }
    class LICH_SU_XEP_LOP {
        id
        loaiBienDong
        dienDiHoc
        tuNgay
        denNgay
    }
    class NHAN_SU {
        id
        maNhanSu
        hoTen
        chucDanh
    }
    class VAN_BANG {
        id
        loaiGiayTo
        soHieu
        ngayCap
    }
    class BIEN_DONG_NHAN_SU {
        id
        trangThai
        tuNgay
        denNgay
    }
    class DON_NGHI {
        id
        tuNgay
        denNgay
        lyDo
    }
    class PHUONG_AN_PHAN_CONG {
        id
        maPhuongAn
        ngayHieuLuc
        trangThai
        nguoiBanGiao
    }
    class PHAN_CONG {
        id
        vaiTro
        ca
        tuNgay
        denNgay
    }
    TRE "1" -- "0..*" DOT_TIEP_NHAN : tre
    DOT_TIEP_NHAN "1" -- "0..*" GIAY_TO_TIEP_NHAN : dot
    TRE "1" -- "0..*" LICH_SU_HO_SO : tre
    TRE "1" -- "0..*" GIAM_HO : tre
    NGUOI_LIEN_HE "1" -- "0..*" GIAM_HO : nguoi
    GIAM_HO "1" -- "0..*" GIAY_UY_QUYEN : giamHo
    NGUOI_LIEN_HE "1" -- "0..*" GIAY_UY_QUYEN : nguoiNhan
    TRE "1" -- "0..*" LUU_Y : tre
    LOP "1" -- "0..*" HIEU_LUC_LOP : lop
    TRE "1" -- "0..*" LICH_SU_XEP_LOP : tre
    LOP "0..1" -- "0..*" LICH_SU_XEP_LOP : lop
    NHAN_SU "1" -- "0..*" VAN_BANG : nhanSu
    NHAN_SU "1" -- "0..*" BIEN_DONG_NHAN_SU : nhanSu
    NHAN_SU "1" -- "0..*" DON_NGHI : nhanSu
    PHUONG_AN_PHAN_CONG "0..1" -- "0..*" PHAN_CONG : phuongAn
    NHAN_SU "0..1" -- "0..*" PHUONG_AN_PHAN_CONG : nguoiBanGiao
    LOP "1" -- "0..*" PHAN_CONG : lop
    NHAN_SU "1" -- "0..*" PHAN_CONG : giaoVien
    PHAN_CONG "0..1" -- "0..*" PHAN_CONG : thayCho
    PHAN_CONG "0..1" -- "0..*" PHAN_CONG : thayThe
    DON_NGHI "0..1" -- "0..*" PHAN_CONG : donNghi
    BIEN_DONG_NHAN_SU "0..1" -- "0..*" PHAN_CONG : bienDong
```

Khi chuyển lớp, hệ thống kết thúc bản ghi `LICH_SU_XEP_LOP` của lớp cũ và mở bản ghi cho lớp mới. Một trẻ có thể có nhiều bản ghi theo thời gian. Một bản ghi có thể chưa gắn với lớp khi nghiệp vụ chỉ ghi nhận biến động về diện đi học.

## 2. Vận hành trong ngày

```mermaid
classDiagram
    direction LR
    class TRE {
        id
        maTre
        hoTen
        ngaySinh
    }
    class BAO_NGHI {
        id
        tuNgay
        denNgay
        lyDo
    }
    class LICH_SU_XEP_LOP {
        id
        loaiBienDong
        dienDiHoc
        tuNgay
        denNgay
    }
    class LUOT_GIAO_NHAN {
        id
        loai
        thoiDiemThucTe
        trangThai
    }
    class NGUOI_LIEN_HE {
        id
        hoTen
        soDienThoai
    }
    class GIAM_HO {
        id
        quanHe
        giamHoChinh
        tuNgay
        denNgay
    }
    class GIAY_UY_QUYEN {
        id
        soGiay
        tuNgay
        denNgay
    }
    class TAI_KHOAN {
        id
        tenDangNhap
        matKhauBam
        trangThai
    }
    class YEU_CAU_NHAN_HO {
        id
        trangThai
        maDuyet
    }
    class LOP {
        id
        maLop
        namHoc
        nhomTuoi
    }
    class NGAY_LOP {
        id
        ngayHoc
        trangThaiKhoa
        lucTaoBanGiao
        taoBu
    }
    class CAU_HINH {
        id
        phien
        gioDon
        gioTra
        gioBanGiao
        gioKhoaNgay
    }
    class CHUYEN_CAN_NGAY {
        id
        ketQua
        denMuon
        phienSua
    }
    class DE_NGHI_DIEU_CHINH {
        id
        loai
        giaTriTruoc
        giaTriSau
        trangThai
    }
    class THUC_DON {
        id
        tuan
        phien
        trangThai
    }
    class BUA_AN {
        id
        ngay
        bua
        danhSachMon
    }
    class PHAN_HOI_BUA_AN {
        id
        noiDung
        gioDuKienVe
    }
    class CHI_TIET_SUAT {
        id
        coSuatLucChot
        lyDoLoai
    }
    class CHOT_SUAT {
        id
        mocChot
        soSuatBanDau
        trangThai
    }
    class DIEU_CHINH_SUAT {
        id
        soSuatDeNghi
        soSuatXacNhan
        trangThai
    }
    class PHIEU_GIAO_NHAN_SUAT {
        id
        soCanGiao
        soThucGiao
        soThucNhan
    }
    TRE "1" -- "0..*" BAO_NGHI : tre
    LICH_SU_XEP_LOP "1" -- "0..*" LUOT_GIAO_NHAN : xepLop
    NGUOI_LIEN_HE "0..1" -- "0..*" LUOT_GIAO_NHAN : nguoi
    GIAM_HO "0..1" -- "0..*" LUOT_GIAO_NHAN : giamHo
    GIAY_UY_QUYEN "0..1" -- "0..*" LUOT_GIAO_NHAN : uyQuyen
    TAI_KHOAN "1" -- "0..*" LUOT_GIAO_NHAN : nguoiGhi
    YEU_CAU_NHAN_HO "0..1" -- "0..*" LUOT_GIAO_NHAN : yeuCau
    LUOT_GIAO_NHAN "1" -- "0..*" YEU_CAU_NHAN_HO : luotDon
    TAI_KHOAN "1" -- "0..*" YEU_CAU_NHAN_HO : nguoiLap
    LOP "1" -- "0..*" NGAY_LOP : lop
    CAU_HINH "1" -- "0..*" NGAY_LOP : cauHinh
    NGAY_LOP "1" -- "0..*" CHUYEN_CAN_NGAY : ngayLop
    LICH_SU_XEP_LOP "1" -- "0..*" CHUYEN_CAN_NGAY : xepLop
    LUOT_GIAO_NHAN "0..1" -- "0..*" CHUYEN_CAN_NGAY : luotDon
    BAO_NGHI "0..1" -- "0..*" CHUYEN_CAN_NGAY : baoNghi
    CHUYEN_CAN_NGAY "0..1" -- "0..1" CHUYEN_CAN_NGAY : thayThe
    CHUYEN_CAN_NGAY "0..1" -- "0..*" DE_NGHI_DIEU_CHINH : chuyenCan
    LUOT_GIAO_NHAN "0..1" -- "0..*" DE_NGHI_DIEU_CHINH : luotCanCu
    NGAY_LOP "0..1" -- "0..*" DE_NGHI_DIEU_CHINH : ngayLopDich
    LICH_SU_XEP_LOP "0..1" -- "0..*" DE_NGHI_DIEU_CHINH : xepLopDich
    THUC_DON "1" -- "0..*" BUA_AN : thucDon
    TRE "1" -- "0..*" PHAN_HOI_BUA_AN : tre
    BUA_AN "1" -- "0..*" PHAN_HOI_BUA_AN : bua
    PHAN_HOI_BUA_AN "0..1" -- "0..*" CHI_TIET_SUAT : phanHoi
    BUA_AN "1" -- "0..*" CHOT_SUAT : bua
    NGAY_LOP "1" -- "0..*" CHOT_SUAT : ngayLop
    CHOT_SUAT "1" -- "0..*" CHI_TIET_SUAT : bangChot
    CHUYEN_CAN_NGAY "1" -- "0..*" CHI_TIET_SUAT : chuyenCan
    CHOT_SUAT "1" -- "0..*" DIEU_CHINH_SUAT : bangChot
    CHI_TIET_SUAT "0..1" -- "0..*" DIEU_CHINH_SUAT : chiTiet
    CHOT_SUAT "1" -- "0..1" PHIEU_GIAO_NHAN_SUAT : bangChot
```

## 3. Học phí và công nợ

```mermaid
classDiagram
    direction LR
    class KY_THU {
        id
        maKy
        ngayDau
        ngayCuoi
        hanNop
    }
    class BANG_PHAI_THU {
        id
        trangThai
        lucPhatHanh
    }
    class TRE {
        id
        maTre
        hoTen
        ngaySinh
    }
    class DOI_SOAT_TIEN_AN {
        id
        tienTamThu
        soNgayCoMat
        tienQuyetToan
        trangThai
    }
    class CAN_CU_NGAY {
        id
        phienNguon
        giaTriLucTinh
        donGia
    }
    class CHUYEN_CAN_NGAY {
        id
        ketQua
        denMuon
        phienSua
    }
    class KHOAN_PHAI_THU {
        id
        loai
        soLuong
        donGia
        soTien
    }
    class DANH_MUC {
        id
        loai
        maNghiepVu
        phien
        giaTri
        trangThai
    }
    class MIEN_GIAM_TRE {
        id
        mucGiam
        trangThai
    }
    class PHIEU_THU {
        id
        soBienLai
        ngayThu
        soTien
        trangThai
    }
    class PHAN_BO_THANH_TOAN {
        id
        soTien
        lucGhi
    }
    class CHUNG_TU_DIEU_CHINH {
        id
        loai
        soTien
        ngayHachToan
        trangThai
    }
    class SO_DU_CO {
        id
        soTienNopThua
    }
    class SU_DUNG_SO_DU_CO {
        id
        loai
        soTien
        lucHachToan
    }
    KY_THU "1" -- "0..*" BANG_PHAI_THU : ky
    TRE "1" -- "0..*" BANG_PHAI_THU : tre
    TRE "1" -- "0..*" DOI_SOAT_TIEN_AN : tre
    KY_THU "1" -- "0..*" DOI_SOAT_TIEN_AN : kyGoc
    DOI_SOAT_TIEN_AN "1" -- "0..*" CAN_CU_NGAY : doiSoat
    CHUYEN_CAN_NGAY "1" -- "0..*" CAN_CU_NGAY : chuyenCan
    BANG_PHAI_THU "1" -- "0..*" KHOAN_PHAI_THU : bang
    KY_THU "1" -- "0..*" KHOAN_PHAI_THU : kyGoc
    DANH_MUC "0..1" -- "0..*" KHOAN_PHAI_THU : bieuPhi
    DOI_SOAT_TIEN_AN "0..1" -- "0..*" KHOAN_PHAI_THU : doiSoat
    TRE "1" -- "0..*" MIEN_GIAM_TRE : tre
    DANH_MUC "1" -- "0..*" MIEN_GIAM_TRE : loai
    MIEN_GIAM_TRE "0..1" -- "0..*" KHOAN_PHAI_THU : mienGiam
    KHOAN_PHAI_THU "0..1" -- "0..*" KHOAN_PHAI_THU : khoanApDung
    TRE "1" -- "0..*" PHIEU_THU : tre
    PHIEU_THU "1" -- "0..*" PHAN_BO_THANH_TOAN : phieu
    KHOAN_PHAI_THU "1" -- "0..*" PHAN_BO_THANH_TOAN : khoan
    TRE "1" -- "0..*" CHUNG_TU_DIEU_CHINH : tre
    KHOAN_PHAI_THU "0..1" -- "0..*" CHUNG_TU_DIEU_CHINH : khoanGoc
    PHIEU_THU "0..1" -- "0..*" CHUNG_TU_DIEU_CHINH : phieuGoc
    DOI_SOAT_TIEN_AN "0..1" -- "0..*" CHUNG_TU_DIEU_CHINH : doiSoat
    PHIEU_THU "1" -- "0..1" SO_DU_CO : phieuNguon
    SO_DU_CO "1" -- "0..*" SU_DUNG_SO_DU_CO : soDu
    KHOAN_PHAI_THU "0..1" -- "0..*" SU_DUNG_SO_DU_CO : khoanDich
    CHUNG_TU_DIEU_CHINH "0..1" -- "0..*" SU_DUNG_SO_DU_CO : chungTu
```

## 4. Báo cáo và quản trị

```mermaid
classDiagram
    direction LR
    class NHAN_SU {
        id
        maNhanSu
        hoTen
        chucDanh
    }
    class TAI_KHOAN {
        id
        tenDangNhap
        matKhauBam
        trangThai
    }
    class CAP_QUYEN {
        id
        vaiTro
        phamVi
        tuThoiDiem
        denThoiDiem
    }
    class QUYEN {
        id
        maQuyen
        heThongCon
        thaoTac
    }
    class LOP {
        id
        maLop
        namHoc
        nhomTuoi
    }
    class NHAT_KY_TAI_KHOAN {
        id
        thaoTac
        thoiDiem
        lyDo
    }
    class BAO_CAO {
        id
        maBaoCao
        loai
        ky
        boPhan
        phamVi
    }
    class PHIEN_BAN_BAO_CAO {
        id
        soPhien
        trangThai
        lucGui
        lucDuyet
    }
    class ANH_CHUP {
        id
        maChiTieu
        chieuTongHop
        giaTriLucGui
    }
    class NGUON_ANH_CHUP {
        id
        khoNguon
        loaiNguon
        khoaNguon
        phienNguon
    }
    class PHAN_HOI_DUYET {
        id
        quyetDinh
        noiDung
        thoiDiem
    }
    class DANH_MUC {
        id
        loai
        maNghiepVu
        phien
        giaTri
        trangThai
    }
    class CAU_HINH {
        id
        phien
        gioDon
        gioTra
        gioBanGiao
        gioKhoaNgay
    }
    NHAN_SU "1" -- "0..1" TAI_KHOAN : nhanSu
    TAI_KHOAN "1" -- "0..*" CAP_QUYEN : taiKhoan
    QUYEN "1" -- "0..*" CAP_QUYEN : quyen
    LOP "0..1" -- "0..*" CAP_QUYEN : lop
    TAI_KHOAN "1" -- "0..*" NHAT_KY_TAI_KHOAN : taiKhoan
    BAO_CAO "1" -- "0..*" PHIEN_BAN_BAO_CAO : baoCao
    TAI_KHOAN "1" -- "0..*" PHIEN_BAN_BAO_CAO : nguoiLap
    PHIEN_BAN_BAO_CAO "1" -- "0..*" ANH_CHUP : phien
    ANH_CHUP "1" -- "0..*" NGUON_ANH_CHUP : dong
    PHIEN_BAN_BAO_CAO "1" -- "0..*" PHAN_HOI_DUYET : phien
    TAI_KHOAN "1" -- "0..*" PHAN_HOI_DUYET : nguoiDuyet
```
