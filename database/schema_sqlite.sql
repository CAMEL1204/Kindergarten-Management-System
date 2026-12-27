PRAGMA foreign_keys = ON;

BEGIN;

-- D1

CREATE TABLE LOP (
    id INTEGER PRIMARY KEY,
    ma TEXT NOT NULL UNIQUE,
    nam_hoc TEXT NOT NULL,
    nhom_tuoi TEXT NOT NULL,
    namHoc INTEGER REFERENCES DANH_MUC(id),
    nhomTuoi INTEGER REFERENCES DANH_MUC(id),
    UNIQUE(ma,nam_hoc)
) STRICT;


CREATE TABLE HIEU_LUC_LOP (
    id INTEGER PRIMARY KEY,
    lop INTEGER NOT NULL,
    chi_tieu INTEGER NOT NULL CHECK (chi_tieu >= 0),
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('Hoạt động', 'Ngừng')),
    tu_ngay TEXT NOT NULL,
    den_ngay TEXT,
    quyet_dinh TEXT NOT NULL,
    CHECK (tu_ngay < den_ngay),
    FOREIGN KEY (lop) REFERENCES LOP(id)
) STRICT;
CREATE INDEX idx_hieu_luc_lop_lop ON HIEU_LUC_LOP (lop);
CREATE INDEX idx_hieu_luc_lop_trang_thai ON HIEU_LUC_LOP (trang_thai);
CREATE INDEX idx_hieu_luc_lop_tu_ngay ON HIEU_LUC_LOP (tu_ngay);
CREATE INDEX idx_hieu_luc_lop_den_ngay ON HIEU_LUC_LOP (den_ngay);

CREATE TABLE TAI_KHOAN (
    id INTEGER PRIMARY KEY,
    nhanSu INTEGER NOT NULL UNIQUE,
    ten_dang_nhap TEXT NOT NULL UNIQUE,
    -- Chuỗi băm do backend tạo; giá trị bắt đầu bằng '!' nghĩa là chưa đặt mật khẩu.
    mat_khau_bam TEXT NOT NULL CHECK (length(mat_khau_bam) > 0),
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('Hoạt động', 'Khóa')),
    vai_tro_co_ban TEXT CHECK (vai_tro_co_ban IN ('bgh','deputy','vp','gv','gv2','gv3','kt','bep')),
    FOREIGN KEY (nhanSu) REFERENCES NHAN_SU(id)
) STRICT;
CREATE INDEX idx_tai_khoan_trang_thai ON TAI_KHOAN (trang_thai);

CREATE TABLE QUYEN (
    id INTEGER PRIMARY KEY,
    ma TEXT NOT NULL UNIQUE,
    he_thong_con TEXT NOT NULL,
    thao_tac TEXT NOT NULL
) STRICT;


CREATE TABLE CAP_QUYEN (
    id INTEGER PRIMARY KEY,
    taiKhoan INTEGER NOT NULL,
    quyen INTEGER NOT NULL,
    lop INTEGER,
    vai_tro TEXT NOT NULL,
    pham_vi TEXT NOT NULL,
    tu_luc TEXT NOT NULL,
    den_luc TEXT,
    nguoi_cap INTEGER NOT NULL,
    luc_thu_hoi TEXT,
    CHECK (tu_luc <= den_luc),
    FOREIGN KEY (taiKhoan) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (quyen) REFERENCES QUYEN(id),
    FOREIGN KEY (lop) REFERENCES LOP(id),
    FOREIGN KEY (nguoi_cap) REFERENCES TAI_KHOAN(id)
) STRICT;
CREATE INDEX idx_cap_quyen_taiKhoan ON CAP_QUYEN (taiKhoan);
CREATE INDEX idx_cap_quyen_quyen ON CAP_QUYEN (quyen);
CREATE INDEX idx_cap_quyen_lop ON CAP_QUYEN (lop);
CREATE INDEX idx_cap_quyen_nguoi_cap ON CAP_QUYEN (nguoi_cap);

-- Hệ thống con cấp thêm cho người kiêm nhiệm; hệ thống con chính nằm ở TAI_KHOAN.vai_tro_co_ban.
CREATE TABLE CAP_HE_THONG_CON (
    id INTEGER PRIMARY KEY,
    taiKhoan INTEGER NOT NULL,
    vai_tro TEXT NOT NULL CHECK (vai_tro IN ('bgh','deputy','vp','gv','kt','bep')),
    ly_do TEXT NOT NULL,
    nguoi_cap INTEGER NOT NULL,
    luc_cap TEXT NOT NULL,
    nguoi_thu_hoi INTEGER,
    luc_thu_hoi TEXT,
    ly_do_thu_hoi TEXT,
    CHECK ((luc_thu_hoi IS NULL AND nguoi_thu_hoi IS NULL AND ly_do_thu_hoi IS NULL)
        OR (luc_thu_hoi IS NOT NULL AND nguoi_thu_hoi IS NOT NULL AND ly_do_thu_hoi IS NOT NULL)),
    FOREIGN KEY (taiKhoan) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_cap) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_thu_hoi) REFERENCES TAI_KHOAN(id)
) STRICT;
CREATE UNIQUE INDEX idx_cap_he_thong_con_hieu_luc ON CAP_HE_THONG_CON (taiKhoan, vai_tro) WHERE luc_thu_hoi IS NULL;
CREATE INDEX idx_cap_he_thong_con_taiKhoan ON CAP_HE_THONG_CON (taiKhoan);
CREATE INDEX idx_cap_he_thong_con_nguoi_cap ON CAP_HE_THONG_CON (nguoi_cap);
CREATE INDEX idx_cap_he_thong_con_nguoi_thu_hoi ON CAP_HE_THONG_CON (nguoi_thu_hoi);

CREATE TABLE NHAT_KY_TAI_KHOAN (
    id INTEGER PRIMARY KEY,
    taiKhoan INTEGER NOT NULL,
    thao_tac TEXT NOT NULL CHECK (thao_tac IN ('Mở', 'Khóa')),
    luc_ghi TEXT NOT NULL,
    nguoi_thuc_hien INTEGER NOT NULL,
    ly_do TEXT NOT NULL,
    FOREIGN KEY (taiKhoan) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_thuc_hien) REFERENCES TAI_KHOAN(id)
) STRICT;
CREATE INDEX idx_nhat_ky_tai_khoan_taiKhoan ON NHAT_KY_TAI_KHOAN (taiKhoan);
CREATE INDEX idx_nhat_ky_tai_khoan_nguoi_thuc_hien ON NHAT_KY_TAI_KHOAN (nguoi_thuc_hien);

CREATE TABLE DANH_MUC (
    id INTEGER PRIMARY KEY,
    loai TEXT NOT NULL,
    ma TEXT NOT NULL,
    phien INTEGER NOT NULL DEFAULT 1 CHECK (phien > 0),
    gia_tri TEXT NOT NULL,
    tu_ngay TEXT NOT NULL,
    den_ngay TEXT,
    trang_thai TEXT NOT NULL DEFAULT 'Nháp' CHECK (trang_thai IN ('Nháp', 'Chờ duyệt', 'Đã duyệt')),
    chi_tieu TEXT,
    bo_phan TEXT,
    pham_vi TEXT,
    ky TEXT,
    han_gui TEXT,
    CHECK (tu_ngay < den_ngay),
    UNIQUE(loai,ma,phien)
) STRICT;
CREATE INDEX idx_danh_muc_tu_ngay ON DANH_MUC (tu_ngay);
CREATE INDEX idx_danh_muc_den_ngay ON DANH_MUC (den_ngay);
CREATE INDEX idx_danh_muc_trang_thai ON DANH_MUC (trang_thai);
CREATE INDEX idx_danh_muc_ky ON DANH_MUC (ky);

CREATE TRIGGER bieu_phi_insert BEFORE INSERT ON DANH_MUC
WHEN NEW.loai='Biểu phí'
BEGIN
    SELECT RAISE(ABORT, 'Đơn giá phải là số nguyên không âm, tối đa 12 chữ số')
      WHERE length(NEW.gia_tri) NOT BETWEEN 1 AND 12 OR NEW.gia_tri GLOB '*[^0-9]*';
    SELECT RAISE(ABORT, 'Biểu phí chồng khoảng hiệu lực')
      WHERE NEW.trang_thai='Đã duyệt' AND EXISTS (
        SELECT 1 FROM DANH_MUC d WHERE d.loai=NEW.loai AND d.ma=NEW.ma COLLATE NOCASE AND d.trang_thai='Đã duyệt'
          AND (d.den_ngay IS NULL OR d.den_ngay>NEW.tu_ngay) AND (NEW.den_ngay IS NULL OR d.tu_ngay<NEW.den_ngay)
      );
END;

CREATE TRIGGER bieu_phi_update BEFORE UPDATE ON DANH_MUC
WHEN NEW.loai='Biểu phí' OR OLD.loai='Biểu phí'
BEGIN
    SELECT RAISE(ABORT, 'Đơn giá phải là số nguyên không âm, tối đa 12 chữ số')
      WHERE NEW.loai='Biểu phí' AND (length(NEW.gia_tri) NOT BETWEEN 1 AND 12 OR NEW.gia_tri GLOB '*[^0-9]*');
    SELECT RAISE(ABORT, 'Biểu phí chồng khoảng hiệu lực')
      WHERE NEW.loai='Biểu phí' AND NEW.trang_thai='Đã duyệt' AND EXISTS (
        SELECT 1 FROM DANH_MUC d WHERE d.id<>OLD.id AND d.loai=NEW.loai AND d.ma=NEW.ma COLLATE NOCASE
          AND d.trang_thai='Đã duyệt' AND (d.den_ngay IS NULL OR d.den_ngay>NEW.tu_ngay)
          AND (NEW.den_ngay IS NULL OR d.tu_ngay<NEW.den_ngay)
      );
    SELECT RAISE(ABORT, 'Biểu phí đã dùng phải giữ nguyên căn cứ của kỳ thu')
      WHERE OLD.loai='Biểu phí' AND EXISTS (
        SELECT 1 FROM KHOAN_PHAI_THU k JOIN KY_THU y ON y.id=k.kyGoc WHERE k.bieuPhi=OLD.id
          AND (NEW.loai<>OLD.loai OR NEW.ma<>OLD.ma OR NEW.gia_tri<>OLD.gia_tri OR NEW.tu_ngay<>OLD.tu_ngay
               OR NEW.trang_thai<>OLD.trang_thai OR (NEW.den_ngay IS NOT NULL AND NEW.den_ngay<=y.tu_ngay))
      );
END;

CREATE TABLE CAU_HINH (
    id INTEGER PRIMARY KEY,
    phien INTEGER NOT NULL UNIQUE DEFAULT 1 CHECK (phien > 0),
    don_tu TEXT NOT NULL,
    don_den TEXT NOT NULL,
    tra_tu TEXT NOT NULL,
    tra_den TEXT NOT NULL,
    ban_giao TEXT NOT NULL,
    khoa_ngay TEXT NOT NULL,
    chot_sang TEXT NOT NULL,
    chot_trua TEXT NOT NULL,
    chot_xe TEXT NOT NULL,
    nguon_sang TEXT NOT NULL DEFAULT 'Có mặt tại mốc chốt' CHECK (nguon_sang IN ('Có mặt tại mốc chốt', 'Bản bàn giao')),
    nguon_trua TEXT NOT NULL DEFAULT 'Bản bàn giao' CHECK (nguon_trua IN ('Có mặt tại mốc chốt', 'Bản bàn giao')),
    nguon_xe TEXT NOT NULL DEFAULT 'Bản bàn giao' CHECK (nguon_xe IN ('Có mặt tại mốc chốt', 'Bản bàn giao')),
    dinh_muc_sang TEXT NOT NULL,
    dinh_muc_trua TEXT NOT NULL,
    dinh_muc_xe TEXT NOT NULL,
    tu_ngay TEXT NOT NULL,
    den_ngay TEXT,
    nguoi_duyet INTEGER NOT NULL,
    CHECK (don_tu < don_den AND ban_giao <= khoa_ngay AND tra_tu < tra_den),
    CHECK (tu_ngay < den_ngay),
    FOREIGN KEY (nguoi_duyet) REFERENCES TAI_KHOAN(id)
) STRICT;
CREATE INDEX idx_cau_hinh_tu_ngay ON CAU_HINH (tu_ngay);
CREATE INDEX idx_cau_hinh_den_ngay ON CAU_HINH (den_ngay);
CREATE INDEX idx_cau_hinh_nguoi_duyet ON CAU_HINH (nguoi_duyet);

-- D2

CREATE TABLE TRE (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    ma TEXT NOT NULL UNIQUE,
    ho_ten TEXT NOT NULL,
    ngay_sinh TEXT NOT NULL,
    dinh_danh TEXT UNIQUE
) STRICT;


CREATE TABLE DOT_TIEP_NHAN (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    tre INTEGER NOT NULL,
    ma TEXT NOT NULL UNIQUE,
    kenh TEXT NOT NULL,
    ngay_dang_ky TEXT NOT NULL,
    doi_chieu TEXT NOT NULL,
    ngay_du_kien TEXT NOT NULL,
    trang_thai TEXT NOT NULL DEFAULT 'Nháp' CHECK (trang_thai IN ('Nháp', 'Chờ duyệt', 'Đã duyệt', 'Từ chối')),
    ly_do TEXT,
    nguoi_duyet INTEGER,
    luc_duyet TEXT,
    -- Người lập và người trình không được tự duyệt, kể cả khi kiêm hệ thống con Ban giám hiệu.
    nguoi_lap INTEGER REFERENCES TAI_KHOAN(id),
    nguoi_trinh INTEGER REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (tre) REFERENCES TRE(id),
    FOREIGN KEY (nguoi_duyet) REFERENCES TAI_KHOAN(id)
) STRICT;
CREATE INDEX idx_dot_tiep_nhan_tre ON DOT_TIEP_NHAN (tre);
CREATE INDEX idx_dot_tiep_nhan_trang_thai ON DOT_TIEP_NHAN (trang_thai);
CREATE INDEX idx_dot_tiep_nhan_nguoi_duyet ON DOT_TIEP_NHAN (nguoi_duyet);

CREATE TABLE GIAY_TO_TIEP_NHAN (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    dot INTEGER NOT NULL,
    loai TEXT NOT NULL,
    moc_nop TEXT NOT NULL,
    doi_chieu TEXT NOT NULL,
    hen_bo_sung TEXT,
    ngay_nhan TEXT,
    FOREIGN KEY (dot) REFERENCES DOT_TIEP_NHAN(id)
) STRICT;
CREATE INDEX idx_giay_to_tiep_nhan_dot ON GIAY_TO_TIEP_NHAN (dot);

CREATE TABLE LICH_SU_HO_SO (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    tre INTEGER NOT NULL,
    doi_tuong TEXT NOT NULL,
    khoa_ban_ghi INTEGER NOT NULL,
    truong TEXT NOT NULL,
    gia_tri_truoc TEXT,
    gia_tri_de_nghi TEXT NOT NULL,
    can_cu TEXT NOT NULL,
    nguoi_de_nghi INTEGER NOT NULL,
    nguoi_thuc_hien INTEGER,
    nguoi_duyet INTEGER,
    luc_de_nghi TEXT NOT NULL,
    luc_thuc_hien TEXT,
    luc_duyet TEXT,
    ket_qua TEXT NOT NULL CHECK (ket_qua IN ('Chờ duyệt', 'Đã duyệt', 'Từ chối')),
    ly_do TEXT,
    FOREIGN KEY (tre) REFERENCES TRE(id),
    FOREIGN KEY (nguoi_de_nghi) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_thuc_hien) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_duyet) REFERENCES TAI_KHOAN(id)
) STRICT;
CREATE INDEX idx_lich_su_ho_so_tre ON LICH_SU_HO_SO (tre);
CREATE INDEX idx_lich_su_ho_so_nguoi_de_nghi ON LICH_SU_HO_SO (nguoi_de_nghi);
CREATE INDEX idx_lich_su_ho_so_nguoi_thuc_hien ON LICH_SU_HO_SO (nguoi_thuc_hien);
CREATE INDEX idx_lich_su_ho_so_nguoi_duyet ON LICH_SU_HO_SO (nguoi_duyet);

CREATE TABLE NGUOI_LIEN_HE (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    ho_ten TEXT NOT NULL,
    quan_he TEXT NOT NULL,
    sdt TEXT NOT NULL,
    dinh_danh TEXT NOT NULL
) STRICT;

CREATE TABLE LICH_SU_LIEN_HE (
    id INTEGER PRIMARY KEY,
    nguoi INTEGER NOT NULL REFERENCES NGUOI_LIEN_HE(id),
    truong TEXT NOT NULL,
    gia_tri_truoc TEXT NOT NULL,
    gia_tri_sau TEXT NOT NULL,
    can_cu TEXT NOT NULL,
    nguoi_thuc_hien INTEGER NOT NULL REFERENCES TAI_KHOAN(id),
    luc_thuc_hien TEXT NOT NULL
) STRICT;


CREATE TABLE GIAM_HO (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    tre INTEGER NOT NULL,
    nguoi INTEGER NOT NULL,
    quan_he TEXT NOT NULL,
    chinh INTEGER NOT NULL DEFAULT 0 CHECK (chinh IN (0, 1)),
    tu_ngay TEXT NOT NULL,
    den_ngay TEXT,
    CHECK (tu_ngay < den_ngay),
    FOREIGN KEY (tre) REFERENCES TRE(id),
    FOREIGN KEY (nguoi) REFERENCES NGUOI_LIEN_HE(id)
) STRICT;
CREATE INDEX idx_giam_ho_tre ON GIAM_HO (tre);
CREATE INDEX idx_giam_ho_nguoi ON GIAM_HO (nguoi);
CREATE INDEX idx_giam_ho_tu_ngay ON GIAM_HO (tu_ngay);
CREATE INDEX idx_giam_ho_den_ngay ON GIAM_HO (den_ngay);

CREATE TABLE GIAY_UY_QUYEN (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    giamHo INTEGER NOT NULL,
    nguoiNhan INTEGER NOT NULL,
    so_giay TEXT NOT NULL UNIQUE,
    tu_ngay TEXT NOT NULL,
    den_ngay TEXT NOT NULL,
    luc_thu_hoi TEXT,
    can_cu TEXT NOT NULL,
    luc_hieu_luc TEXT,
    CHECK (tu_ngay < den_ngay),
    FOREIGN KEY (giamHo) REFERENCES GIAM_HO(id),
    FOREIGN KEY (nguoiNhan) REFERENCES NGUOI_LIEN_HE(id)
) STRICT;
CREATE INDEX idx_giay_uy_quyen_giamHo ON GIAY_UY_QUYEN (giamHo);
CREATE INDEX idx_giay_uy_quyen_nguoiNhan ON GIAY_UY_QUYEN (nguoiNhan);
CREATE INDEX idx_giay_uy_quyen_tu_ngay ON GIAY_UY_QUYEN (tu_ngay);
CREATE INDEX idx_giay_uy_quyen_den_ngay ON GIAY_UY_QUYEN (den_ngay);

CREATE TABLE LUU_Y (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    tre INTEGER NOT NULL,
    noi_dung TEXT NOT NULL,
    can_cu TEXT NOT NULL,
    tu_ngay TEXT NOT NULL,
    den_ngay TEXT,
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('Chờ xác nhận', 'Đã xác nhận')),
    ly_do_tu_choi TEXT,
    nguoi_lap INTEGER REFERENCES TAI_KHOAN(id),
    CHECK (tu_ngay < den_ngay),
    FOREIGN KEY (tre) REFERENCES TRE(id)
) STRICT;
CREATE INDEX idx_luu_y_tre ON LUU_Y (tre);
CREATE INDEX idx_luu_y_tu_ngay ON LUU_Y (tu_ngay);
CREATE INDEX idx_luu_y_den_ngay ON LUU_Y (den_ngay);
CREATE INDEX idx_luu_y_trang_thai ON LUU_Y (trang_thai);

-- D3

CREATE TABLE LICH_SU_XEP_LOP (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    tre INTEGER NOT NULL,
    lop INTEGER,
    loai TEXT NOT NULL,
    dien_di_hoc INTEGER NOT NULL DEFAULT 0 CHECK (dien_di_hoc IN (0, 1)),
    tu_ngay TEXT NOT NULL,
    den_ngay TEXT,
    luc_ghi TEXT NOT NULL,
    ly_do TEXT NOT NULL,
    quyet_dinh TEXT NOT NULL,
    nguoi_lap INTEGER REFERENCES TAI_KHOAN(id),
    CHECK (tu_ngay < den_ngay),
    FOREIGN KEY (tre) REFERENCES TRE(id),
    FOREIGN KEY (lop) REFERENCES LOP(id)
) STRICT;
CREATE INDEX idx_lich_su_xep_lop_tre ON LICH_SU_XEP_LOP (tre);
CREATE INDEX idx_lich_su_xep_lop_lop ON LICH_SU_XEP_LOP (lop);
CREATE INDEX idx_lich_su_xep_lop_tu_ngay ON LICH_SU_XEP_LOP (tu_ngay);
CREATE INDEX idx_lich_su_xep_lop_den_ngay ON LICH_SU_XEP_LOP (den_ngay);

-- Bảng triển khai của NV02: hồ sơ mở lớp năm học mới, nối lớp năm trước cùng khóa.
-- Lớp vào vận hành khi có quyết định mở lớp (trang_thai) và quyết định GVCN (phương án ở MH-07);
-- lúc đó danh sách trẻ được ghi vào LICH_SU_XEP_LOP từ ngay_hieu_luc (luc_kich_hoat).
CREATE TABLE MO_LOP (
    id INTEGER PRIMARY KEY,
    ma TEXT NOT NULL UNIQUE,
    lop INTEGER NOT NULL UNIQUE REFERENCES LOP(id),
    lopNguon INTEGER REFERENCES LOP(id),
    hieuLuc INTEGER NOT NULL REFERENCES HIEU_LUC_LOP(id),
    ngay_hieu_luc TEXT NOT NULL,
    gvcn INTEGER REFERENCES NHAN_SU(id),
    phuongAn INTEGER REFERENCES PHUONG_AN_PHAN_CONG(id),
    trang_thai TEXT NOT NULL DEFAULT 'Nháp' CHECK (trang_thai IN ('Nháp', 'Chờ duyệt', 'Đã duyệt')),
    nguoi_lap INTEGER NOT NULL REFERENCES TAI_KHOAN(id),
    luc_lap TEXT NOT NULL,
    luc_trinh TEXT,
    nguoi_duyet INTEGER REFERENCES TAI_KHOAN(id),
    luc_duyet TEXT,
    so_quyet_dinh TEXT,
    ly_do TEXT,
    y_kien TEXT,
    luc_kich_hoat TEXT,
    CHECK (lopNguon IS NULL OR lopNguon <> lop),
    CHECK (nguoi_duyet IS NULL OR nguoi_duyet <> nguoi_lap),
    CHECK (trang_thai <> 'Đã duyệt' OR (nguoi_duyet IS NOT NULL AND luc_duyet IS NOT NULL
                                       AND so_quyet_dinh IS NOT NULL)),
    CHECK (luc_kich_hoat IS NULL OR trang_thai = 'Đã duyệt')
) STRICT;
CREATE INDEX idx_mo_lop_lopNguon ON MO_LOP (lopNguon);
CREATE INDEX idx_mo_lop_phuongAn ON MO_LOP (phuongAn);

CREATE TABLE DONG_MO_LOP (
    id INTEGER PRIMARY KEY,
    moLop INTEGER NOT NULL REFERENCES MO_LOP(id),
    tre INTEGER NOT NULL REFERENCES TRE(id),
    xepLopNguon INTEGER REFERENCES LICH_SU_XEP_LOP(id),
    xu_ly TEXT NOT NULL DEFAULT 'Chuyển tiếp' CHECK (xu_ly IN ('Chuyển tiếp', 'Chuyển lớp', 'Bảo lưu', 'Thôi học')),
    lopDich INTEGER REFERENCES LOP(id),
    ghi_chu TEXT,
    xepLop INTEGER REFERENCES LICH_SU_XEP_LOP(id),
    UNIQUE (moLop, tre),
    CHECK ((xu_ly = 'Chuyển lớp') = (lopDich IS NOT NULL)),
    CHECK (xu_ly = 'Chuyển tiếp' OR length(trim(ghi_chu)) > 0)
) STRICT;
CREATE INDEX idx_dong_mo_lop_tre ON DONG_MO_LOP (tre);

-- D4

CREATE TABLE NGAY_LOP (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    lop INTEGER NOT NULL,
    cauHinh INTEGER NOT NULL,
    ngay_hoc TEXT NOT NULL,
    luc_ban_giao TEXT NOT NULL,
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('Mở', 'Khóa ngày', 'Khóa kỳ')),
    luc_khoa_ngay TEXT,
    luc_khoa_ky TEXT,
    -- Lúc hệ thống thực sự ghi bản bàn giao sáng; tao_bu=1 khi ghi sau mốc (máy chủ tắt qua mốc).
    luc_tao_ban_giao TEXT,
    tao_bu INTEGER NOT NULL DEFAULT 0 CHECK (tao_bu IN (0, 1)),
    CHECK (tao_bu = 0 OR luc_tao_ban_giao > luc_ban_giao),
    FOREIGN KEY (lop) REFERENCES LOP(id),
    FOREIGN KEY (cauHinh) REFERENCES CAU_HINH(id),
    UNIQUE(lop,ngay_hoc)
) STRICT;
CREATE INDEX idx_ngay_lop_lop ON NGAY_LOP (lop);
CREATE INDEX idx_ngay_lop_cauHinh ON NGAY_LOP (cauHinh);
CREATE INDEX idx_ngay_lop_ngay_hoc ON NGAY_LOP (ngay_hoc);
CREATE INDEX idx_ngay_lop_trang_thai ON NGAY_LOP (trang_thai);

CREATE TABLE CHUYEN_CAN_NGAY (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    ngayLop INTEGER NOT NULL,
    xepLop INTEGER NOT NULL,
    luotDon INTEGER,
    baoNghi INTEGER,
    thayThe INTEGER,
    -- Sao chép từ xepLop.tre và ngayLop.ngay_hoc để khai báo khóa duy nhất trẻ/ngày.
    tre INTEGER NOT NULL,
    ngay_hoc TEXT NOT NULL,
    ket_qua TEXT NOT NULL CHECK (ket_qua IN ('Có mặt', 'Vắng có phép', 'Vắng không phép', 'Chờ xác minh')),
    den_muon INTEGER NOT NULL DEFAULT 0 CHECK (den_muon IN (0, 1)),
    co_mat_moc_sang INTEGER NOT NULL DEFAULT 0 CHECK (co_mat_moc_sang IN (0, 1)),
    ban_giao TEXT NOT NULL,
    trang_thai_dong TEXT NOT NULL DEFAULT 'Hiệu lực' CHECK (trang_thai_dong IN ('Hiệu lực', 'Đã thay thế')),
    phien INTEGER NOT NULL DEFAULT 1 CHECK (phien > 0),
    -- Kết luận xác minh vắng của giáo viên (QT-DD-02), giữ lại khi trẻ có lượt đón để hủy lượt thì quay về.
    ket_luan_vang TEXT CHECK (ket_luan_vang IN ('Vắng có phép', 'Vắng không phép')),
    can_cu_ket_luan TEXT,
    nguoi_ket_luan INTEGER REFERENCES TAI_KHOAN(id),
    luc_ket_luan TEXT,
    FOREIGN KEY (ngayLop) REFERENCES NGAY_LOP(id),
    FOREIGN KEY (xepLop) REFERENCES LICH_SU_XEP_LOP(id),
    FOREIGN KEY (luotDon) REFERENCES LUOT_GIAO_NHAN(id),
    FOREIGN KEY (baoNghi) REFERENCES BAO_NGHI(id),
    FOREIGN KEY (thayThe) REFERENCES CHUYEN_CAN_NGAY(id),
    FOREIGN KEY (tre) REFERENCES TRE(id),
    CHECK (co_mat_moc_sang = 0 OR ket_qua = 'Có mặt'),
    UNIQUE(ngayLop,xepLop)
) STRICT;
CREATE INDEX idx_chuyen_can_ngay_ngayLop ON CHUYEN_CAN_NGAY (ngayLop);
CREATE INDEX idx_chuyen_can_ngay_xepLop ON CHUYEN_CAN_NGAY (xepLop);
CREATE INDEX idx_chuyen_can_ngay_luotDon ON CHUYEN_CAN_NGAY (luotDon);
CREATE INDEX idx_chuyen_can_ngay_baoNghi ON CHUYEN_CAN_NGAY (baoNghi);
CREATE INDEX idx_chuyen_can_ngay_thayThe ON CHUYEN_CAN_NGAY (thayThe);
CREATE UNIQUE INDEX uq_chuyen_can_tre_ngay ON CHUYEN_CAN_NGAY (tre, ngay_hoc)
WHERE trang_thai_dong = 'Hiệu lực';

CREATE TABLE THEO_DOI_TRA_MUON (
    id INTEGER PRIMARY KEY,
    luotDon INTEGER NOT NULL REFERENCES LUOT_GIAO_NHAN(id),
    nhanSu INTEGER NOT NULL REFERENCES NHAN_SU(id),
    phuong_an TEXT NOT NULL CHECK (length(trim(phuong_an)) > 0),
    nguoi_ghi INTEGER NOT NULL REFERENCES TAI_KHOAN(id),
    luc_ghi TEXT NOT NULL
) STRICT;

CREATE TABLE DE_NGHI_DIEU_CHINH (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    chuyenCan INTEGER,
    luotCanCu INTEGER,
    boBaoNghi INTEGER REFERENCES BAO_NGHI(id),
    -- Có giá trị khi giáo viên đề nghị một kết luận vắng sau mốc khóa (UC-14).
    ket_luan_vang TEXT CHECK (ket_luan_vang IN ('Vắng có phép', 'Vắng không phép')),
    ngayLopDich INTEGER,
    xepLopDich INTEGER,
    loai TEXT NOT NULL DEFAULT 'Đổi kết quả' CHECK (loai IN ('Đổi kết quả', 'Ghi đúng lớp')),
    phien_goc INTEGER CHECK (phien_goc > 0),
    truoc TEXT NOT NULL,
    sau TEXT NOT NULL,
    ly_do TEXT NOT NULL,
    chung_cu TEXT NOT NULL,
    nguoi_de_nghi INTEGER NOT NULL,
    nguoi_duyet INTEGER,
    luc_de_nghi TEXT NOT NULL,
    luc_duyet TEXT,
    ly_do_tu_choi TEXT,
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('Chờ duyệt', 'Đã duyệt', 'Từ chối')),
    FOREIGN KEY (chuyenCan) REFERENCES CHUYEN_CAN_NGAY(id),
    FOREIGN KEY (luotCanCu) REFERENCES LUOT_GIAO_NHAN(id),
    FOREIGN KEY (ngayLopDich) REFERENCES NGAY_LOP(id),
    FOREIGN KEY (xepLopDich) REFERENCES LICH_SU_XEP_LOP(id),
    FOREIGN KEY (nguoi_de_nghi) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_duyet) REFERENCES TAI_KHOAN(id),
    CHECK (chuyenCan IS NOT NULL OR (ngayLopDich IS NOT NULL AND xepLopDich IS NOT NULL)),
    CHECK (loai <> 'Ghi đúng lớp' OR (ngayLopDich IS NOT NULL AND xepLopDich IS NOT NULL)),
    CHECK (trang_thai = 'Chờ duyệt' OR (nguoi_duyet IS NOT NULL AND luc_duyet IS NOT NULL))
) STRICT;
CREATE INDEX idx_de_nghi_dieu_chinh_chuyenCan ON DE_NGHI_DIEU_CHINH (chuyenCan);
CREATE INDEX idx_de_nghi_dieu_chinh_luotCanCu ON DE_NGHI_DIEU_CHINH (luotCanCu);
CREATE INDEX idx_de_nghi_dieu_chinh_ngayLopDich ON DE_NGHI_DIEU_CHINH (ngayLopDich);
CREATE INDEX idx_de_nghi_dieu_chinh_xepLopDich ON DE_NGHI_DIEU_CHINH (xepLopDich);
CREATE INDEX idx_de_nghi_dieu_chinh_nguoi_de_nghi ON DE_NGHI_DIEU_CHINH (nguoi_de_nghi);
CREATE INDEX idx_de_nghi_dieu_chinh_nguoi_duyet ON DE_NGHI_DIEU_CHINH (nguoi_duyet);
CREATE INDEX idx_de_nghi_dieu_chinh_trang_thai ON DE_NGHI_DIEU_CHINH (trang_thai);

-- D5

CREATE TABLE NHAN_SU (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    ma TEXT NOT NULL UNIQUE,
    ho_ten TEXT NOT NULL,
    ngay_sinh TEXT NOT NULL,
    loai_giay TEXT NOT NULL,
    so_giay TEXT NOT NULL UNIQUE,
    chuc_danh TEXT NOT NULL,
    loai_nhan_su TEXT NOT NULL,
    hop_dong TEXT NOT NULL,
    ngay_tiep_nhan TEXT NOT NULL,
    sdt TEXT,
    email TEXT,
    dia_chi TEXT,
    gioi_tinh TEXT
) STRICT;


CREATE TABLE VAN_BANG (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    nhanSu INTEGER NOT NULL,
    loai TEXT NOT NULL,
    so_hieu TEXT NOT NULL,
    ngay_cap TEXT NOT NULL,
    han_dung TEXT,
    doi_chieu TEXT NOT NULL,
    ten TEXT,
    chuyen_nganh TEXT,
    FOREIGN KEY (nhanSu) REFERENCES NHAN_SU(id)
) STRICT;
CREATE INDEX idx_van_bang_nhanSu ON VAN_BANG (nhanSu);

CREATE TABLE GIAY_TO_NHAN_SU (
    id INTEGER PRIMARY KEY,
    nhanSu INTEGER NOT NULL REFERENCES NHAN_SU(id),
    loai TEXT NOT NULL,
    doi_chieu TEXT NOT NULL CHECK (doi_chieu IN ('Thiếu', 'Đã đối chiếu')),
    ngay_nhan TEXT,
    CHECK (doi_chieu<>'Đã đối chiếu' OR ngay_nhan IS NOT NULL),
    UNIQUE (nhanSu,loai)
) STRICT;

CREATE TABLE LICH_SU_NHAN_SU (
    id INTEGER PRIMARY KEY,
    nhanSu INTEGER NOT NULL REFERENCES NHAN_SU(id),
    doi_tuong TEXT NOT NULL,
    khoa_ban_ghi INTEGER NOT NULL,
    truong TEXT NOT NULL,
    gia_tri_truoc TEXT,
    gia_tri_sau TEXT,
    can_cu TEXT NOT NULL,
    nguoi_thuc_hien INTEGER NOT NULL REFERENCES TAI_KHOAN(id),
    luc_thuc_hien TEXT NOT NULL
) STRICT;

CREATE TABLE BIEN_DONG_NHAN_SU (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    nhanSu INTEGER NOT NULL,
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('Đang làm', 'Nghỉ', 'Tạm nghỉ')),
    dung_lop INTEGER NOT NULL DEFAULT 0 CHECK (dung_lop IN (0, 1)),
    day_thay INTEGER NOT NULL DEFAULT 0 CHECK (day_thay IN (0, 1)),
    tu_ngay TEXT NOT NULL,
    den_ngay TEXT,
    can_cu TEXT NOT NULL,
    -- NULL đến khi BGH xác nhận biến động do văn phòng lập.
    nguoi_xac_nhan INTEGER,
    nguoi_lap INTEGER REFERENCES TAI_KHOAN(id),
    CHECK (tu_ngay < den_ngay),
    FOREIGN KEY (nhanSu) REFERENCES NHAN_SU(id),
    FOREIGN KEY (nguoi_xac_nhan) REFERENCES TAI_KHOAN(id)
) STRICT;
CREATE INDEX idx_bien_dong_nhan_su_nhanSu ON BIEN_DONG_NHAN_SU (nhanSu);
CREATE INDEX idx_bien_dong_nhan_su_trang_thai ON BIEN_DONG_NHAN_SU (trang_thai);
CREATE INDEX idx_bien_dong_nhan_su_tu_ngay ON BIEN_DONG_NHAN_SU (tu_ngay);
CREATE INDEX idx_bien_dong_nhan_su_den_ngay ON BIEN_DONG_NHAN_SU (den_ngay);
CREATE INDEX idx_bien_dong_nhan_su_nguoi_xac_nhan ON BIEN_DONG_NHAN_SU (nguoi_xac_nhan);

-- D6

CREATE TABLE DON_NGHI (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    nhanSu INTEGER NOT NULL,
    tu_ngay TEXT NOT NULL,
    den_ngay TEXT NOT NULL,
    ly_do TEXT NOT NULL,
    quyet_dinh TEXT NOT NULL,
    CHECK (tu_ngay < den_ngay),
    FOREIGN KEY (nhanSu) REFERENCES NHAN_SU(id)
) STRICT;
CREATE INDEX idx_don_nghi_nhanSu ON DON_NGHI (nhanSu);
CREATE INDEX idx_don_nghi_tu_ngay ON DON_NGHI (tu_ngay);
CREATE INDEX idx_don_nghi_den_ngay ON DON_NGHI (den_ngay);

CREATE TABLE PHUONG_AN_PHAN_CONG (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    ma TEXT NOT NULL UNIQUE,
    nam_hoc TEXT NOT NULL,
    ngay_hieu_luc TEXT NOT NULL,
    trang_thai TEXT NOT NULL DEFAULT 'Nháp' CHECK (trang_thai IN ('Nháp', 'Chờ duyệt', 'Đã duyệt')),
    nguoi_lap INTEGER NOT NULL,
    luc_trinh TEXT,
    canh_bao TEXT,
    ly_do TEXT,
    nguoi_quyet_dinh INTEGER,
    luc_quyet_dinh TEXT,
    y_kien TEXT,
    -- Đổi GVCN dài hạn: người bàn giao lớp (GVCN cũ hoặc người BGH chỉ định).
    nguoi_ban_giao INTEGER REFERENCES NHAN_SU(id),
    FOREIGN KEY (nguoi_lap) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_quyet_dinh) REFERENCES TAI_KHOAN(id),
    CHECK(nguoi_lap <> nguoi_quyet_dinh),
    CHECK(trang_thai <> 'Đã duyệt' OR (nguoi_quyet_dinh IS NOT NULL AND luc_quyet_dinh IS NOT NULL))
) STRICT;
CREATE INDEX idx_phuong_an_phan_cong_ngay_hieu_luc ON PHUONG_AN_PHAN_CONG (ngay_hieu_luc);
CREATE INDEX idx_phuong_an_phan_cong_trang_thai ON PHUONG_AN_PHAN_CONG (trang_thai);
CREATE INDEX idx_phuong_an_phan_cong_nguoi_lap ON PHUONG_AN_PHAN_CONG (nguoi_lap);
CREATE INDEX idx_phuong_an_phan_cong_nguoi_quyet_dinh ON PHUONG_AN_PHAN_CONG (nguoi_quyet_dinh);

CREATE TABLE PHAN_CONG (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    lop INTEGER NOT NULL,
    giaoVien INTEGER NOT NULL,
    phuongAn INTEGER,
    thayCho INTEGER,
    thayThe INTEGER,
    donNghi INTEGER,
    bienDong INTEGER,
    vai_tro TEXT NOT NULL,
    ca TEXT NOT NULL,
    bat_dau TEXT NOT NULL,
    ket_thuc TEXT NOT NULL,
    tu_ngay TEXT NOT NULL,
    den_ngay TEXT,
    nguoi_lap INTEGER,
    nguoi_duyet INTEGER,
    trang_thai TEXT CHECK (trang_thai IN ('Chờ duyệt', 'Đã duyệt', 'Từ chối')),
    CHECK (tu_ngay < den_ngay),
    FOREIGN KEY (lop) REFERENCES LOP(id),
    FOREIGN KEY (giaoVien) REFERENCES NHAN_SU(id),
    FOREIGN KEY (phuongAn) REFERENCES PHUONG_AN_PHAN_CONG(id),
    FOREIGN KEY (thayCho) REFERENCES PHAN_CONG(id),
    FOREIGN KEY (thayThe) REFERENCES PHAN_CONG(id),
    FOREIGN KEY (donNghi) REFERENCES DON_NGHI(id),
    FOREIGN KEY (bienDong) REFERENCES BIEN_DONG_NHAN_SU(id),
    FOREIGN KEY (nguoi_lap) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_duyet) REFERENCES TAI_KHOAN(id),
    CHECK(bat_dau < ket_thuc),
    -- Dòng phương án không có căn cứ vắng; dòng dạy thay có đúng một căn cứ: đơn nghỉ hoặc tạm nghỉ.
    CHECK((phuongAn IS NOT NULL AND thayCho IS NULL AND donNghi IS NULL AND bienDong IS NULL AND trang_thai IS NULL)
       OR (phuongAn IS NULL AND thayCho IS NOT NULL AND thayThe IS NULL AND trang_thai IS NOT NULL
           AND (donNghi IS NOT NULL) + (bienDong IS NOT NULL) = 1)),
    CHECK(trang_thai IS NULL OR trang_thai = 'Chờ duyệt' OR (nguoi_duyet IS NOT NULL AND nguoi_duyet <> nguoi_lap))
) STRICT;
CREATE INDEX idx_phan_cong_bienDong ON PHAN_CONG (bienDong);
CREATE INDEX idx_phan_cong_lop ON PHAN_CONG (lop);
CREATE INDEX idx_phan_cong_giaoVien ON PHAN_CONG (giaoVien);
CREATE INDEX idx_phan_cong_phuongAn ON PHAN_CONG (phuongAn);
CREATE INDEX idx_phan_cong_thayCho ON PHAN_CONG (thayCho);
CREATE INDEX idx_phan_cong_thayThe ON PHAN_CONG (thayThe);
CREATE INDEX idx_phan_cong_donNghi ON PHAN_CONG (donNghi);
CREATE INDEX idx_phan_cong_tu_ngay ON PHAN_CONG (tu_ngay);
CREATE INDEX idx_phan_cong_den_ngay ON PHAN_CONG (den_ngay);
CREATE INDEX idx_phan_cong_nguoi_lap ON PHAN_CONG (nguoi_lap);
CREATE INDEX idx_phan_cong_nguoi_duyet ON PHAN_CONG (nguoi_duyet);
CREATE INDEX idx_phan_cong_trang_thai ON PHAN_CONG (trang_thai);

-- D7

CREATE TABLE KY_THU (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    ma TEXT NOT NULL UNIQUE,
    tu_ngay TEXT NOT NULL,
    den_ngay TEXT NOT NULL,
    han_nop TEXT NOT NULL,
    dang_mo INTEGER NOT NULL DEFAULT 1 CHECK (dang_mo IN (0, 1)),
    CHECK (tu_ngay <= den_ngay)
) STRICT;
CREATE INDEX idx_ky_thu_tu_ngay ON KY_THU (tu_ngay);
CREATE INDEX idx_ky_thu_den_ngay ON KY_THU (den_ngay);

CREATE TABLE BANG_PHAI_THU (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    ky INTEGER NOT NULL,
    tre INTEGER NOT NULL,
    trang_thai TEXT NOT NULL DEFAULT 'Nháp' CHECK (trang_thai IN ('Nháp', 'Chờ duyệt', 'Đã duyệt')),
    luc_phat_hanh TEXT,
    nguoi_lap INTEGER REFERENCES TAI_KHOAN(id),
    nguoi_trinh INTEGER REFERENCES TAI_KHOAN(id),
    -- Ý kiến của lần quyết định gần nhất, bắt buộc khi trả lại (UC-06 bước 10).
    y_kien TEXT,
    FOREIGN KEY (ky) REFERENCES KY_THU(id),
    FOREIGN KEY (tre) REFERENCES TRE(id),
    UNIQUE(tre,ky)
) STRICT;
CREATE INDEX idx_bang_phai_thu_ky ON BANG_PHAI_THU (ky);
CREATE INDEX idx_bang_phai_thu_tre ON BANG_PHAI_THU (tre);
CREATE INDEX idx_bang_phai_thu_trang_thai ON BANG_PHAI_THU (trang_thai);

CREATE TRIGGER ky_thu_mo_insert BEFORE INSERT ON BANG_PHAI_THU
WHEN EXISTS (SELECT 1 FROM KY_THU WHERE id=NEW.ky AND dang_mo=0)
BEGIN
    SELECT RAISE(ABORT, 'Kỳ thu đã đóng');
END;

CREATE TABLE DOI_SOAT_TIEN_AN (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    tre INTEGER NOT NULL,
    kyGoc INTEGER NOT NULL,
    ngay_du_kien INTEGER NOT NULL CHECK (ngay_du_kien >= 0),
    tien_tam_thu INTEGER NOT NULL CHECK (tien_tam_thu >= 0),
    ngay_co_mat INTEGER NOT NULL CHECK (ngay_co_mat >= 0),
    tien_quyet_toan INTEGER NOT NULL CHECK (tien_quyet_toan >= 0),
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('Treo', 'Đã đối soát')),
    ly_do TEXT,
    lan_tinh INTEGER NOT NULL DEFAULT 1 CHECK (lan_tinh > 0),
    FOREIGN KEY (tre) REFERENCES TRE(id),
    FOREIGN KEY (kyGoc) REFERENCES KY_THU(id),
    UNIQUE(tre,kyGoc,lan_tinh)
) STRICT;
CREATE INDEX idx_doi_soat_tien_an_tre ON DOI_SOAT_TIEN_AN (tre);
CREATE INDEX idx_doi_soat_tien_an_kyGoc ON DOI_SOAT_TIEN_AN (kyGoc);
CREATE INDEX idx_doi_soat_tien_an_trang_thai ON DOI_SOAT_TIEN_AN (trang_thai);

CREATE TABLE CAN_CU_NGAY (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    doiSoat INTEGER NOT NULL,
    chuyenCan INTEGER NOT NULL,
    phien_nguon INTEGER NOT NULL DEFAULT 1 CHECK (phien_nguon > 0),
    gia_tri TEXT NOT NULL,
    don_gia INTEGER NOT NULL CHECK (don_gia >= 0),
    FOREIGN KEY (doiSoat) REFERENCES DOI_SOAT_TIEN_AN(id),
    FOREIGN KEY (chuyenCan) REFERENCES CHUYEN_CAN_NGAY(id),
    UNIQUE(doiSoat,chuyenCan)
) STRICT;
CREATE INDEX idx_can_cu_ngay_doiSoat ON CAN_CU_NGAY (doiSoat);
CREATE INDEX idx_can_cu_ngay_chuyenCan ON CAN_CU_NGAY (chuyenCan);

CREATE TABLE MIEN_GIAM_TRE (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    tre INTEGER NOT NULL,
    loai INTEGER NOT NULL,
    muc_tien INTEGER CHECK (muc_tien > 0),
    ty_le INTEGER CHECK (ty_le > 0 AND ty_le <= 100),
    khoan_ap_dung TEXT NOT NULL,
    can_cu TEXT NOT NULL,
    tu_ky TEXT NOT NULL,
    den_ky TEXT,
    nguoi_lap INTEGER NOT NULL,
    nguoi_duyet INTEGER,
    luc_duyet TEXT,
    trang_thai TEXT NOT NULL DEFAULT 'Chờ duyệt' CHECK (trang_thai IN ('Chờ duyệt', 'Đã duyệt', 'Từ chối', 'Thu hồi')),
    nguoi_thu_hoi INTEGER REFERENCES TAI_KHOAN(id),
    luc_thu_hoi TEXT,
    ly_do_thu_hoi TEXT,
    FOREIGN KEY (tre) REFERENCES TRE(id),
    FOREIGN KEY (loai) REFERENCES DANH_MUC(id),
    FOREIGN KEY (nguoi_lap) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_duyet) REFERENCES TAI_KHOAN(id),
    CHECK ((muc_tien IS NOT NULL) + (ty_le IS NOT NULL) = 1),
    CHECK (den_ky IS NULL OR tu_ky < den_ky),
    CHECK (trang_thai = 'Chờ duyệt' OR (nguoi_duyet IS NOT NULL AND luc_duyet IS NOT NULL AND nguoi_duyet <> nguoi_lap))
) STRICT;
CREATE INDEX idx_mien_giam_tre_tre ON MIEN_GIAM_TRE (tre);
CREATE INDEX idx_mien_giam_tre_loai ON MIEN_GIAM_TRE (loai);
CREATE INDEX idx_mien_giam_tre_trang_thai ON MIEN_GIAM_TRE (trang_thai);

CREATE TABLE KHOAN_PHAI_THU (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    bang INTEGER NOT NULL,
    kyGoc INTEGER NOT NULL,
    bieuPhi INTEGER,
    doiSoat INTEGER,
    mienGiam INTEGER,
    khoanApDung INTEGER,
    loai TEXT NOT NULL CHECK (loai IN ('Học phí', 'Tạm thu tiền ăn', 'Quyết toán tiền ăn', 'Bù trừ', 'Miễn giảm')),
    so_luong INTEGER NOT NULL CHECK (so_luong >= 0),
    don_gia INTEGER NOT NULL CHECK (don_gia >= 0),
    so_tien INTEGER NOT NULL,
    FOREIGN KEY (bang) REFERENCES BANG_PHAI_THU(id),
    FOREIGN KEY (kyGoc) REFERENCES KY_THU(id),
    FOREIGN KEY (bieuPhi) REFERENCES DANH_MUC(id),
    FOREIGN KEY (doiSoat) REFERENCES DOI_SOAT_TIEN_AN(id),
    FOREIGN KEY (mienGiam) REFERENCES MIEN_GIAM_TRE(id),
    FOREIGN KEY (khoanApDung) REFERENCES KHOAN_PHAI_THU(id),
    -- Dòng miễn giảm mang số âm, trỏ quyết định và khoản được giảm; dòng khác không trỏ.
    CHECK ((loai = 'Miễn giảm' AND mienGiam IS NOT NULL AND khoanApDung IS NOT NULL AND so_tien < 0)
        OR (loai <> 'Miễn giảm' AND mienGiam IS NULL AND khoanApDung IS NULL)),
    UNIQUE(mienGiam, khoanApDung)
) STRICT;
CREATE INDEX idx_khoan_phai_thu_bang ON KHOAN_PHAI_THU (bang);
CREATE INDEX idx_khoan_phai_thu_kyGoc ON KHOAN_PHAI_THU (kyGoc);
CREATE INDEX idx_khoan_phai_thu_bieuPhi ON KHOAN_PHAI_THU (bieuPhi);
CREATE INDEX idx_khoan_phai_thu_doiSoat ON KHOAN_PHAI_THU (doiSoat);
CREATE INDEX idx_khoan_phai_thu_mienGiam ON KHOAN_PHAI_THU (mienGiam);
CREATE INDEX idx_khoan_phai_thu_khoanApDung ON KHOAN_PHAI_THU (khoanApDung);

CREATE TABLE PHIEU_THU (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    tre INTEGER NOT NULL,
    so_bien_lai TEXT NOT NULL UNIQUE,
    ngay_thu TEXT NOT NULL,
    so_tien INTEGER NOT NULL CHECK (so_tien > 0),
    phuong_thuc TEXT NOT NULL,
    nguoi_thu INTEGER NOT NULL,
    trang_thai TEXT NOT NULL DEFAULT 'Nháp' CHECK (trang_thai IN ('Nháp', 'Đã phát hành')),
    FOREIGN KEY (tre) REFERENCES TRE(id),
    FOREIGN KEY (nguoi_thu) REFERENCES TAI_KHOAN(id)
) STRICT;
CREATE INDEX idx_phieu_thu_tre ON PHIEU_THU (tre);
CREATE INDEX idx_phieu_thu_nguoi_thu ON PHIEU_THU (nguoi_thu);
CREATE INDEX idx_phieu_thu_trang_thai ON PHIEU_THU (trang_thai);

-- Lịch sử nhắc nợ theo bảng phải thu đã quá hạn (F1.6.5, YC-HP-04). so_con_no là số còn nợ lúc nhắc.
CREATE TABLE LICH_SU_NHAC_NO (
    id INTEGER PRIMARY KEY,
    bang INTEGER NOT NULL REFERENCES BANG_PHAI_THU(id),
    kenh TEXT NOT NULL CHECK (kenh IN ('Điện thoại', 'Tin nhắn', 'Trực tiếp', 'Giấy báo')),
    noi_dung TEXT NOT NULL CHECK (length(trim(noi_dung)) > 0),
    so_con_no INTEGER NOT NULL CHECK (so_con_no > 0),
    nguoi_nhac INTEGER NOT NULL REFERENCES TAI_KHOAN(id),
    luc_nhac TEXT NOT NULL
) STRICT;
CREATE INDEX idx_lich_su_nhac_no_bang ON LICH_SU_NHAC_NO (bang);
CREATE INDEX idx_lich_su_nhac_no_nguoi_nhac ON LICH_SU_NHAC_NO (nguoi_nhac);
CREATE TRIGGER giu_lich_su_nhac_no_update BEFORE UPDATE ON LICH_SU_NHAC_NO
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;
CREATE TRIGGER giu_lich_su_nhac_no_delete BEFORE DELETE ON LICH_SU_NHAC_NO
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;

CREATE TABLE PHAN_BO_THANH_TOAN (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    phieu INTEGER NOT NULL,
    khoan INTEGER NOT NULL,
    so_tien INTEGER NOT NULL CHECK (so_tien > 0),
    luc_ghi TEXT NOT NULL,
    FOREIGN KEY (phieu) REFERENCES PHIEU_THU(id),
    FOREIGN KEY (khoan) REFERENCES KHOAN_PHAI_THU(id)
) STRICT;
CREATE INDEX idx_phan_bo_thanh_toan_phieu ON PHAN_BO_THANH_TOAN (phieu);
CREATE INDEX idx_phan_bo_thanh_toan_khoan ON PHAN_BO_THANH_TOAN (khoan);

CREATE TABLE CHUNG_TU_DIEU_CHINH (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    tre INTEGER NOT NULL,
    khoanGoc INTEGER,
    phieuGoc INTEGER,
    doiSoat INTEGER,
    loai TEXT NOT NULL CHECK (loai IN ('Điều chỉnh khoản', 'Sửa biên lai', 'Hoàn số dư có', 'Hoàn chênh lệch thôi học')),
    so_tien INTEGER NOT NULL CHECK (so_tien > 0),
    ly_do TEXT NOT NULL,
    nguoi_lap INTEGER NOT NULL,
    nguoi_duyet INTEGER,
    ngay_hach_toan TEXT,
    trang_thai TEXT NOT NULL DEFAULT 'Nháp' CHECK (trang_thai IN ('Nháp', 'Chờ duyệt', 'Đã duyệt', 'Từ chối')),
    ly_do_tu_choi TEXT,
    chieu_dieu_chinh TEXT CHECK (chieu_dieu_chinh IS NULL OR
                               (loai='Điều chỉnh khoản' AND chieu_dieu_chinh IN ('Tăng', 'Giảm'))),
    chenh_lech_thu INTEGER CHECK (chenh_lech_thu IS NULL OR loai='Sửa biên lai'),
    giam_chua_thu INTEGER CHECK (giam_chua_thu IS NULL OR
                                 (loai='Hoàn chênh lệch thôi học' AND giam_chua_thu >= 0)),
    FOREIGN KEY (tre) REFERENCES TRE(id),
    FOREIGN KEY (khoanGoc) REFERENCES KHOAN_PHAI_THU(id),
    FOREIGN KEY (phieuGoc) REFERENCES PHIEU_THU(id),
    FOREIGN KEY (doiSoat) REFERENCES DOI_SOAT_TIEN_AN(id),
    FOREIGN KEY (nguoi_lap) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_duyet) REFERENCES TAI_KHOAN(id),
    CHECK(khoanGoc IS NOT NULL OR phieuGoc IS NOT NULL),
    -- Hoàn số dư có không cần khoản gốc nhưng phải có phiếu nguồn.
    CHECK(loai <> 'Hoàn số dư có' OR (khoanGoc IS NULL AND phieuGoc IS NOT NULL)),
    CHECK(loai <> 'Điều chỉnh khoản' OR khoanGoc IS NOT NULL),
    CHECK(trang_thai <> 'Đã duyệt' OR (nguoi_duyet IS NOT NULL AND ngay_hach_toan IS NOT NULL)),
    CHECK(trang_thai <> 'Từ chối' OR (nguoi_duyet IS NOT NULL AND length(trim(ly_do_tu_choi)) > 0)),
    CHECK(nguoi_duyet IS NULL OR nguoi_duyet <> nguoi_lap)
) STRICT;
CREATE INDEX idx_chung_tu_dieu_chinh_tre ON CHUNG_TU_DIEU_CHINH (tre);
CREATE INDEX idx_chung_tu_dieu_chinh_khoanGoc ON CHUNG_TU_DIEU_CHINH (khoanGoc);
CREATE INDEX idx_chung_tu_dieu_chinh_phieuGoc ON CHUNG_TU_DIEU_CHINH (phieuGoc);
CREATE INDEX idx_chung_tu_dieu_chinh_doiSoat ON CHUNG_TU_DIEU_CHINH (doiSoat);
CREATE INDEX idx_chung_tu_dieu_chinh_nguoi_lap ON CHUNG_TU_DIEU_CHINH (nguoi_lap);
CREATE INDEX idx_chung_tu_dieu_chinh_nguoi_duyet ON CHUNG_TU_DIEU_CHINH (nguoi_duyet);
CREATE INDEX idx_chung_tu_dieu_chinh_trang_thai ON CHUNG_TU_DIEU_CHINH (trang_thai);

CREATE TABLE SO_DU_CO (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    phieuNguon INTEGER NOT NULL UNIQUE,
    so_tien INTEGER NOT NULL CHECK (so_tien > 0),
    FOREIGN KEY (phieuNguon) REFERENCES PHIEU_THU(id)
) STRICT;


CREATE TABLE SU_DUNG_SO_DU_CO (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    soDu INTEGER NOT NULL,
    khoanDich INTEGER,
    chungTu INTEGER,
    loai TEXT NOT NULL CHECK (loai IN ('Cấn trừ', 'Hoàn', 'Điều chỉnh')),
    so_tien INTEGER NOT NULL CHECK (so_tien > 0),
    luc_hach_toan TEXT NOT NULL,
    FOREIGN KEY (soDu) REFERENCES SO_DU_CO(id),
    FOREIGN KEY (khoanDich) REFERENCES KHOAN_PHAI_THU(id),
    FOREIGN KEY (chungTu) REFERENCES CHUNG_TU_DIEU_CHINH(id),
    CHECK((loai='Cấn trừ' AND khoanDich IS NOT NULL AND chungTu IS NULL) OR (loai<>'Cấn trừ' AND khoanDich IS NULL AND chungTu IS NOT NULL)),
    UNIQUE(soDu,khoanDich),
    UNIQUE(soDu,chungTu)
) STRICT;
CREATE INDEX idx_su_dung_so_du_co_soDu ON SU_DUNG_SO_DU_CO (soDu);
CREATE INDEX idx_su_dung_so_du_co_khoanDich ON SU_DUNG_SO_DU_CO (khoanDich);
CREATE INDEX idx_su_dung_so_du_co_chungTu ON SU_DUNG_SO_DU_CO (chungTu);

-- D8

CREATE TABLE THUC_DON (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    tuan TEXT NOT NULL,
    phien INTEGER NOT NULL DEFAULT 1 CHECK (phien > 0),
    trang_thai TEXT NOT NULL DEFAULT 'Nháp' CHECK (trang_thai IN ('Nháp', 'Chờ duyệt', 'Đã duyệt')),
    luc_duyet TEXT,
    luc_thong_bao TEXT,
    ghi_chu_duyet TEXT,
    nguoi_lap INTEGER REFERENCES TAI_KHOAN(id),
    nguoi_trinh INTEGER REFERENCES TAI_KHOAN(id),
    UNIQUE(tuan,phien)
) STRICT;
CREATE INDEX idx_thuc_don_trang_thai ON THUC_DON (trang_thai);

CREATE TABLE THONG_BAO_THUC_DON (
    id INTEGER PRIMARY KEY,
    thucDon INTEGER NOT NULL REFERENCES THUC_DON(id),
    lop INTEGER NOT NULL REFERENCES LOP(id),
    nguoi_ghi INTEGER NOT NULL REFERENCES TAI_KHOAN(id),
    luc_ghi TEXT NOT NULL,
    UNIQUE(thucDon,lop)
) STRICT;

CREATE TABLE BUA_AN (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    thucDon INTEGER NOT NULL,
    ngay TEXT NOT NULL,
    bua TEXT NOT NULL CHECK (bua IN ('Sáng', 'Trưa', 'Xế')),
    mon TEXT NOT NULL,
    FOREIGN KEY (thucDon) REFERENCES THUC_DON(id),
    UNIQUE(thucDon,ngay,bua)
) STRICT;
CREATE INDEX idx_bua_an_thucDon ON BUA_AN (thucDon);

CREATE TABLE PHAN_HOI_BUA_AN (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    tre INTEGER NOT NULL,
    bua INTEGER NOT NULL,
    noi_dung TEXT NOT NULL,
    gio_ve TEXT,
    nguoi_ghi INTEGER NOT NULL,
    luc_ghi TEXT NOT NULL,
    luc_thay_the TEXT,
    FOREIGN KEY (tre) REFERENCES TRE(id),
    FOREIGN KEY (bua) REFERENCES BUA_AN(id),
    FOREIGN KEY (nguoi_ghi) REFERENCES TAI_KHOAN(id)
) STRICT;
CREATE INDEX idx_phan_hoi_bua_an_tre ON PHAN_HOI_BUA_AN (tre);
CREATE INDEX idx_phan_hoi_bua_an_bua ON PHAN_HOI_BUA_AN (bua);
CREATE INDEX idx_phan_hoi_bua_an_nguoi_ghi ON PHAN_HOI_BUA_AN (nguoi_ghi);

CREATE TABLE CHOT_SUAT (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    bua INTEGER NOT NULL,
    ngayLop INTEGER NOT NULL,
    luc_chot TEXT NOT NULL,
    nguoi_chot INTEGER NOT NULL,
    so_ban_dau INTEGER NOT NULL CHECK (so_ban_dau >= 0),
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('Đã chốt', 'Đã bàn giao')),
    FOREIGN KEY (bua) REFERENCES BUA_AN(id),
    FOREIGN KEY (ngayLop) REFERENCES NGAY_LOP(id),
    FOREIGN KEY (nguoi_chot) REFERENCES TAI_KHOAN(id),
    UNIQUE(bua,ngayLop)
) STRICT;
CREATE INDEX idx_chot_suat_bua ON CHOT_SUAT (bua);
CREATE INDEX idx_chot_suat_ngayLop ON CHOT_SUAT (ngayLop);
CREATE INDEX idx_chot_suat_nguoi_chot ON CHOT_SUAT (nguoi_chot);
CREATE INDEX idx_chot_suat_trang_thai ON CHOT_SUAT (trang_thai);

CREATE TABLE CHI_TIET_SUAT (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    bangChot INTEGER NOT NULL,
    chuyenCan INTEGER NOT NULL,
    phanHoi INTEGER,
    co_suat INTEGER NOT NULL DEFAULT 0 CHECK (co_suat IN (0, 1)),
    ly_do_loai TEXT,
    FOREIGN KEY (bangChot) REFERENCES CHOT_SUAT(id),
    FOREIGN KEY (chuyenCan) REFERENCES CHUYEN_CAN_NGAY(id),
    FOREIGN KEY (phanHoi) REFERENCES PHAN_HOI_BUA_AN(id),
    UNIQUE(bangChot,chuyenCan)
) STRICT;
CREATE INDEX idx_chi_tiet_suat_bangChot ON CHI_TIET_SUAT (bangChot);
CREATE INDEX idx_chi_tiet_suat_chuyenCan ON CHI_TIET_SUAT (chuyenCan);
CREATE INDEX idx_chi_tiet_suat_phanHoi ON CHI_TIET_SUAT (phanHoi);

CREATE TABLE DIEU_CHINH_SUAT (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    bangChot INTEGER NOT NULL,
    chiTiet INTEGER,
    chieu TEXT NOT NULL CHECK (chieu IN ('Tăng', 'Giảm')),
    so_de_nghi INTEGER NOT NULL CHECK (so_de_nghi > 0),
    so_xac_nhan INTEGER CHECK (so_xac_nhan >= 0),
    ly_do TEXT NOT NULL,
    luc_phat_sinh TEXT NOT NULL,
    nguoi_de_nghi INTEGER NOT NULL,
    xac_nhan_bep INTEGER,
    luc_xac_nhan TEXT,
    trang_thai TEXT NOT NULL DEFAULT 'Chờ xác nhận' CHECK (trang_thai IN ('Chờ xác nhận', 'Đã xác nhận', 'Xác nhận một phần', 'Từ chối')),
    FOREIGN KEY (bangChot) REFERENCES CHOT_SUAT(id),
    FOREIGN KEY (chiTiet) REFERENCES CHI_TIET_SUAT(id),
    FOREIGN KEY (nguoi_de_nghi) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (xac_nhan_bep) REFERENCES TAI_KHOAN(id),
    -- Số bếp xác nhận khớp trạng thái và không vượt số đề nghị.
    CHECK ((trang_thai = 'Chờ xác nhận' AND so_xac_nhan IS NULL)
        OR (trang_thai = 'Đã xác nhận' AND so_xac_nhan = so_de_nghi)
        OR (trang_thai = 'Xác nhận một phần' AND so_xac_nhan > 0 AND so_xac_nhan < so_de_nghi)
        OR (trang_thai = 'Từ chối' AND so_xac_nhan = 0)),
    CHECK (trang_thai = 'Chờ xác nhận' OR (xac_nhan_bep IS NOT NULL AND luc_xac_nhan IS NOT NULL))
) STRICT;
CREATE INDEX idx_dieu_chinh_suat_bangChot ON DIEU_CHINH_SUAT (bangChot);
CREATE INDEX idx_dieu_chinh_suat_chiTiet ON DIEU_CHINH_SUAT (chiTiet);
CREATE INDEX idx_dieu_chinh_suat_nguoi_de_nghi ON DIEU_CHINH_SUAT (nguoi_de_nghi);
CREATE INDEX idx_dieu_chinh_suat_xac_nhan_bep ON DIEU_CHINH_SUAT (xac_nhan_bep);

CREATE TABLE PHIEU_GIAO_NHAN_SUAT (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    bangChot INTEGER NOT NULL UNIQUE,
    can_giao INTEGER NOT NULL CHECK (can_giao >= 0),
    thuc_giao INTEGER NOT NULL CHECK (thuc_giao >= 0),
    thuc_nhan INTEGER NOT NULL CHECK (thuc_nhan >= 0),
    ly_do_lech TEXT,
    ben_giao INTEGER NOT NULL,
    ben_nhan INTEGER NOT NULL,
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('Khớp', 'Chênh lệch')),
    FOREIGN KEY (bangChot) REFERENCES CHOT_SUAT(id),
    FOREIGN KEY (ben_giao) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (ben_nhan) REFERENCES TAI_KHOAN(id)
) STRICT;
CREATE INDEX idx_phieu_giao_nhan_suat_ben_giao ON PHIEU_GIAO_NHAN_SUAT (ben_giao);
CREATE INDEX idx_phieu_giao_nhan_suat_ben_nhan ON PHIEU_GIAO_NHAN_SUAT (ben_nhan);
CREATE INDEX idx_phieu_giao_nhan_suat_trang_thai ON PHIEU_GIAO_NHAN_SUAT (trang_thai);

-- D9

CREATE TABLE BAO_NGHI (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    tre INTEGER NOT NULL,
    tu_ngay TEXT NOT NULL,
    den_ngay TEXT NOT NULL,
    ly_do TEXT NOT NULL,
    luc_tiep_nhan TEXT NOT NULL,
    kenh TEXT NOT NULL,
    nguoi_bao TEXT NOT NULL,
    nguoi_ghi INTEGER NOT NULL,
    luc_huy TEXT,
    nguoi_huy INTEGER REFERENCES TAI_KHOAN(id),
    ly_do_huy TEXT,
    CHECK (tu_ngay < den_ngay),
    FOREIGN KEY (tre) REFERENCES TRE(id),
    FOREIGN KEY (nguoi_ghi) REFERENCES TAI_KHOAN(id)
) STRICT;
CREATE INDEX idx_bao_nghi_tre ON BAO_NGHI (tre);
CREATE INDEX idx_bao_nghi_tu_ngay ON BAO_NGHI (tu_ngay);
CREATE INDEX idx_bao_nghi_den_ngay ON BAO_NGHI (den_ngay);
CREATE INDEX idx_bao_nghi_nguoi_ghi ON BAO_NGHI (nguoi_ghi);

CREATE TABLE LUOT_GIAO_NHAN (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    xepLop INTEGER NOT NULL,
    nguoi INTEGER,
    giamHo INTEGER,
    uyQuyen INTEGER,
    yeuCau INTEGER,
    nguoiGhi INTEGER NOT NULL,
    loai TEXT NOT NULL CHECK (loai IN ('Đón', 'Trả')),
    luc_thuc_te TEXT NOT NULL,
    luc_ghi TEXT NOT NULL,
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('Hợp lệ', 'Chờ duyệt hủy', 'Đã hủy')),
    ghi_chu TEXT,
    nguoi_huy INTEGER,
    luc_huy TEXT,
    ly_do_huy TEXT,
    nguoi_duyet_huy INTEGER,
    luc_duyet_huy TEXT,
    FOREIGN KEY (xepLop) REFERENCES LICH_SU_XEP_LOP(id),
    FOREIGN KEY (nguoi) REFERENCES NGUOI_LIEN_HE(id),
    FOREIGN KEY (giamHo) REFERENCES GIAM_HO(id),
    FOREIGN KEY (uyQuyen) REFERENCES GIAY_UY_QUYEN(id),
    FOREIGN KEY (yeuCau) REFERENCES YEU_CAU_NHAN_HO(id),
    FOREIGN KEY (nguoiGhi) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_huy) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_duyet_huy) REFERENCES TAI_KHOAN(id),
    CHECK(trang_thai = 'Hợp lệ' OR (nguoi_huy IS NOT NULL AND luc_huy IS NOT NULL AND ly_do_huy IS NOT NULL AND length(trim(ly_do_huy)) > 0)),
    -- QT-DT-07: hủy lượt trả cần người duyệt hủy khác người đề nghị; lượt đón không dùng hai trường này.
    CHECK(loai <> 'Trả' OR trang_thai <> 'Đã hủy' OR (nguoi_duyet_huy IS NOT NULL AND luc_duyet_huy IS NOT NULL AND nguoi_duyet_huy <> nguoi_huy)),
    CHECK(loai = 'Trả' OR trang_thai <> 'Chờ duyệt hủy'),
    CHECK(loai = 'Trả' OR (uyQuyen IS NULL AND yeuCau IS NULL AND nguoi_duyet_huy IS NULL)),
    -- Lượt trả có đúng một căn cứ: giám hộ, giấy ủy quyền hoặc yêu cầu nhận trẻ hộ đã duyệt.
    CHECK(loai <> 'Trả' OR ((giamHo IS NOT NULL) + (uyQuyen IS NOT NULL) + (yeuCau IS NOT NULL) = 1)),
    CHECK(yeuCau IS NULL OR nguoi IS NULL)
) STRICT;
CREATE INDEX idx_luot_giao_nhan_xepLop ON LUOT_GIAO_NHAN (xepLop);
CREATE INDEX idx_luot_giao_nhan_nguoi ON LUOT_GIAO_NHAN (nguoi);
CREATE INDEX idx_luot_giao_nhan_giamHo ON LUOT_GIAO_NHAN (giamHo);
CREATE INDEX idx_luot_giao_nhan_uyQuyen ON LUOT_GIAO_NHAN (uyQuyen);
CREATE INDEX idx_luot_giao_nhan_nguoiGhi ON LUOT_GIAO_NHAN (nguoiGhi);
CREATE INDEX idx_luot_giao_nhan_luc_thuc_te ON LUOT_GIAO_NHAN (luc_thuc_te);
CREATE INDEX idx_luot_giao_nhan_trang_thai ON LUOT_GIAO_NHAN (trang_thai);
CREATE INDEX idx_luot_giao_nhan_nguoi_huy ON LUOT_GIAO_NHAN (nguoi_huy);
CREATE INDEX idx_luot_giao_nhan_nguoi_duyet_huy ON LUOT_GIAO_NHAN (nguoi_duyet_huy);
-- Một yêu cầu nhận trẻ hộ chỉ dùng cho một lượt trả chưa hủy.
CREATE UNIQUE INDEX uq_luot_giao_nhan_yeu_cau ON LUOT_GIAO_NHAN (yeuCau)
WHERE yeuCau IS NOT NULL AND trang_thai <> 'Đã hủy';

CREATE TABLE YEU_CAU_NHAN_HO (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1 CHECK (phien_ghi > 0),
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    luotDon INTEGER NOT NULL,
    nguoiLap INTEGER NOT NULL,
    ho_ten TEXT NOT NULL,
    quan_he TEXT NOT NULL,
    sdt TEXT NOT NULL,
    cccd TEXT NOT NULL,
    kenh_xac_nhan TEXT,
    luc_xac_nhan TEXT,
    noi_dung_xac_nhan TEXT,
    ket_qua_doi_chieu TEXT,
    nguoi_xac_minh INTEGER,
    luc_xac_minh TEXT,
    trang_thai TEXT NOT NULL DEFAULT 'Chờ xác minh' CHECK (trang_thai IN ('Chờ xác minh', 'Chờ duyệt', 'Đã duyệt', 'Từ chối')),
    ma_duyet TEXT UNIQUE,
    nguoi_duyet INTEGER,
    luc_duyet TEXT,
    ly_do TEXT,
    FOREIGN KEY (luotDon) REFERENCES LUOT_GIAO_NHAN(id),
    FOREIGN KEY (nguoiLap) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_xac_minh) REFERENCES TAI_KHOAN(id),
    FOREIGN KEY (nguoi_duyet) REFERENCES TAI_KHOAN(id),
    -- Chỉ trình duyệt sau khi đã xác minh với giám hộ và đối chiếu CCCD.
    CHECK(trang_thai IN ('Chờ xác minh', 'Từ chối') OR (luc_xac_nhan IS NOT NULL AND ket_qua_doi_chieu IS NOT NULL AND nguoi_xac_minh IS NOT NULL AND luc_xac_minh IS NOT NULL)),
    CHECK(trang_thai <> 'Đã duyệt' OR (ma_duyet IS NOT NULL AND nguoi_duyet IS NOT NULL AND luc_duyet IS NOT NULL)),
    CHECK(trang_thai <> 'Từ chối' OR (nguoi_duyet IS NOT NULL AND luc_duyet IS NOT NULL AND length(trim(ly_do)) > 0))
) STRICT;
CREATE INDEX idx_yeu_cau_nhan_ho_luotDon ON YEU_CAU_NHAN_HO (luotDon);
CREATE INDEX idx_yeu_cau_nhan_ho_nguoiLap ON YEU_CAU_NHAN_HO (nguoiLap);
CREATE INDEX idx_yeu_cau_nhan_ho_trang_thai ON YEU_CAU_NHAN_HO (trang_thai);

-- D10

CREATE TABLE BAO_CAO (
    id INTEGER PRIMARY KEY,
    ma TEXT NOT NULL UNIQUE,
    hinh_thuc TEXT NOT NULL CHECK (hinh_thuc IN ('Định kỳ', 'Đột xuất')),
    loai TEXT NOT NULL,
    ky TEXT NOT NULL,
    bo_phan TEXT NOT NULL,
    pham_vi TEXT NOT NULL,
    ten_bao_cao TEXT,
    ma_su_viec TEXT,
    su_viec TEXT,
    han_rieng TEXT
) STRICT;
CREATE INDEX idx_bao_cao_ky ON BAO_CAO (ky);

CREATE TABLE PHIEN_BAN_BAO_CAO (
    id INTEGER PRIMARY KEY,
    baoCao INTEGER NOT NULL,
    nguoiLap INTEGER NOT NULL,
    so_phien INTEGER NOT NULL DEFAULT 1 CHECK (so_phien > 0),
    trang_thai TEXT NOT NULL DEFAULT 'Nháp' CHECK (trang_thai IN ('Nháp', 'Đã gửi', 'Đã duyệt', 'Cần cập nhật', 'Yêu cầu bổ sung')),
    luc_gui TEXT,
    luc_duyet TEXT,
    tre_han INTEGER NOT NULL DEFAULT 0 CHECK (tre_han IN (0, 1)),
    ghi_chu TEXT,
    ghi_chu_nhap TEXT,
    tep TEXT,
    FOREIGN KEY (baoCao) REFERENCES BAO_CAO(id),
    FOREIGN KEY (nguoiLap) REFERENCES TAI_KHOAN(id),
    UNIQUE(baoCao,so_phien)
) STRICT;
CREATE INDEX idx_phien_ban_bao_cao_baoCao ON PHIEN_BAN_BAO_CAO (baoCao);
CREATE INDEX idx_phien_ban_bao_cao_nguoiLap ON PHIEN_BAN_BAO_CAO (nguoiLap);
CREATE INDEX idx_phien_ban_bao_cao_trang_thai ON PHIEN_BAN_BAO_CAO (trang_thai);

CREATE TABLE ANH_CHUP (
    id INTEGER PRIMARY KEY,
    phien INTEGER NOT NULL,
    chi_tieu TEXT NOT NULL,
    chieu TEXT NOT NULL,
    gia_tri INTEGER NOT NULL,
    ghi_chu TEXT,
    FOREIGN KEY (phien) REFERENCES PHIEN_BAN_BAO_CAO(id),
    UNIQUE(phien,chi_tieu,chieu)
) STRICT;
CREATE INDEX idx_anh_chup_phien ON ANH_CHUP (phien);

-- Dòng mô tả điều kiện lọc để trống khoa_nguon và phien_nguon. Dòng dẫn chứng lưu khóa và
-- phien_ghi của bản ghi nguồn tại lúc gửi. Không có FK vì nguồn thuộc nhiều bảng ở D2–D9.
CREATE TABLE NGUON_ANH_CHUP (
    id INTEGER PRIMARY KEY,
    dong INTEGER NOT NULL,
    kho TEXT NOT NULL CHECK (kho IN ('D2','D3','D4','D5','D6','D7','D8','D9')),
    loai_nguon TEXT NOT NULL,
    ky TEXT NOT NULL,
    pham_vi TEXT NOT NULL,
    dieu_kien TEXT NOT NULL,
    khoa_nguon INTEGER,
    phien_nguon INTEGER CHECK (phien_nguon > 0),
    FOREIGN KEY (dong) REFERENCES ANH_CHUP(id),
    CHECK ((khoa_nguon IS NULL) = (phien_nguon IS NULL))
) STRICT;
CREATE INDEX idx_nguon_anh_chup_dong ON NGUON_ANH_CHUP (dong);
CREATE INDEX idx_nguon_anh_chup_ky ON NGUON_ANH_CHUP (ky);
CREATE INDEX idx_nguon_anh_chup_khoa ON NGUON_ANH_CHUP (loai_nguon, khoa_nguon);

-- Ghi chú của người lập cho một dòng số liệu (một lớp, một trẻ hoặc một khoản còn nợ).
-- Tên dòng và giá trị là bản chụp để người duyệt đọc đúng nội dung lúc gửi.
CREATE TABLE GHI_CHU_DONG_BAO_CAO (
    id INTEGER PRIMARY KEY,
    phien INTEGER NOT NULL,
    ma_dong TEXT NOT NULL,
    ten_dong TEXT NOT NULL,
    don_vi TEXT NOT NULL,
    gia_tri INTEGER,
    ghi_chu TEXT NOT NULL,
    FOREIGN KEY (phien) REFERENCES PHIEN_BAN_BAO_CAO(id),
    UNIQUE(phien,ma_dong)
) STRICT;

CREATE TABLE TEP_BAO_CAO (
    id INTEGER PRIMARY KEY,
    phien INTEGER NOT NULL,
    ten TEXT NOT NULL,
    loai TEXT NOT NULL,
    kich_thuoc INTEGER NOT NULL CHECK (kich_thuoc BETWEEN 1 AND 1048576),
    noi_dung BLOB NOT NULL CHECK (length(noi_dung) = kich_thuoc),
    nguoi_tai INTEGER NOT NULL,
    luc_tai TEXT NOT NULL,
    FOREIGN KEY (phien) REFERENCES PHIEN_BAN_BAO_CAO(id),
    FOREIGN KEY (nguoi_tai) REFERENCES TAI_KHOAN(id),
    UNIQUE(phien,ten)
) STRICT;
CREATE INDEX idx_tep_bao_cao_nguoi_tai ON TEP_BAO_CAO (nguoi_tai);

CREATE TRIGGER giu_ghi_chu_dong_insert BEFORE INSERT ON GHI_CHU_DONG_BAO_CAO
WHEN EXISTS (SELECT 1 FROM PHIEN_BAN_BAO_CAO v WHERE v.id=NEW.phien AND v.trang_thai<>'Nháp')
BEGIN
    SELECT RAISE(ABORT, 'Phiên báo cáo đã gửi, không đổi ghi chú dòng');
END;
CREATE TRIGGER giu_ghi_chu_dong_update BEFORE UPDATE ON GHI_CHU_DONG_BAO_CAO
WHEN EXISTS (SELECT 1 FROM PHIEN_BAN_BAO_CAO v WHERE v.id IN (OLD.phien, NEW.phien) AND v.trang_thai<>'Nháp')
BEGIN
    SELECT RAISE(ABORT, 'Phiên báo cáo đã gửi, không đổi ghi chú dòng');
END;
CREATE TRIGGER giu_ghi_chu_dong_delete BEFORE DELETE ON GHI_CHU_DONG_BAO_CAO
WHEN EXISTS (SELECT 1 FROM PHIEN_BAN_BAO_CAO v WHERE v.id=OLD.phien AND v.trang_thai<>'Nháp')
BEGIN
    SELECT RAISE(ABORT, 'Phiên báo cáo đã gửi, không đổi ghi chú dòng');
END;

CREATE TRIGGER giu_tep_bao_cao_insert BEFORE INSERT ON TEP_BAO_CAO
WHEN EXISTS (SELECT 1 FROM PHIEN_BAN_BAO_CAO v WHERE v.id=NEW.phien AND v.trang_thai<>'Nháp')
BEGIN
    SELECT RAISE(ABORT, 'Phiên báo cáo đã gửi, không đổi tệp đính kèm');
END;
CREATE TRIGGER giu_tep_bao_cao_update BEFORE UPDATE ON TEP_BAO_CAO
WHEN EXISTS (SELECT 1 FROM PHIEN_BAN_BAO_CAO v WHERE v.id IN (OLD.phien, NEW.phien) AND v.trang_thai<>'Nháp')
BEGIN
    SELECT RAISE(ABORT, 'Phiên báo cáo đã gửi, không đổi tệp đính kèm');
END;
CREATE TRIGGER giu_tep_bao_cao_delete BEFORE DELETE ON TEP_BAO_CAO
WHEN EXISTS (SELECT 1 FROM PHIEN_BAN_BAO_CAO v WHERE v.id=OLD.phien AND v.trang_thai<>'Nháp')
BEGIN
    SELECT RAISE(ABORT, 'Phiên báo cáo đã gửi, không đổi tệp đính kèm');
END;


CREATE TABLE PHAN_HOI_DUYET (
    id INTEGER PRIMARY KEY,
    phien INTEGER NOT NULL,
    nguoiDuyet INTEGER NOT NULL,
    quyet_dinh TEXT NOT NULL,
    noi_dung TEXT NOT NULL,
    luc_ghi TEXT NOT NULL,
    FOREIGN KEY (phien) REFERENCES PHIEN_BAN_BAO_CAO(id),
    FOREIGN KEY (nguoiDuyet) REFERENCES TAI_KHOAN(id)
) STRICT;
CREATE INDEX idx_phan_hoi_duyet_phien ON PHAN_HOI_DUYET (phien);
CREATE INDEX idx_phan_hoi_duyet_nguoiDuyet ON PHAN_HOI_DUYET (nguoiDuyet);
CREATE UNIQUE INDEX uq_bao_cao_dinh_ky ON BAO_CAO(loai, ky, bo_phan, pham_vi)
WHERE hinh_thuc = 'Định kỳ';

CREATE TRIGGER kiem_tra_phan_bo BEFORE INSERT ON PHAN_BO_THANH_TOAN
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM PHIEU_THU p JOIN BANG_PHAI_THU b ON b.tre=p.tre
        JOIN KHOAN_PHAI_THU k ON k.bang=b.id
        WHERE p.id=NEW.phieu AND k.id=NEW.khoan AND b.trang_thai='Đã duyệt'
          AND k.loai <> 'Miễn giảm' AND (SELECT phai_thu FROM KHOAN_HIEU_LUC WHERE id=k.id)>0
          AND NEW.so_tien <= p.so_tien
            - COALESCE((SELECT SUM(so_tien) FROM PHAN_BO_THANH_TOAN WHERE phieu=p.id),0)
            - COALESCE((SELECT so_tien FROM SO_DU_CO WHERE phieuNguon=p.id),0)
          AND NEW.so_tien <= (SELECT con_no FROM KHOAN_HIEU_LUC WHERE id=k.id)
          AND NEW.so_tien <= (SELECT du_con_lai FROM PHIEU_HIEU_LUC WHERE id=p.id)
    ) THEN RAISE(ABORT, 'Phân bổ sai trẻ hoặc vượt hạn mức') END;
END;

CREATE TRIGGER kiem_tra_so_du BEFORE INSERT ON SO_DU_CO
WHEN NEW.so_tien <> (SELECT du_con_lai FROM PHIEU_HIEU_LUC WHERE id=NEW.phieuNguon)
BEGIN
    SELECT RAISE(ABORT, 'Số dư khác phần chưa phân bổ');
END;

CREATE TRIGGER duyet_phuong_an AFTER UPDATE OF trang_thai ON PHUONG_AN_PHAN_CONG
WHEN NEW.trang_thai = 'Đã duyệt' AND OLD.trang_thai = 'Chờ duyệt'
BEGIN
    UPDATE PHAN_CONG SET den_ngay = NEW.ngay_hieu_luc
    WHERE id IN (SELECT thayThe FROM PHAN_CONG WHERE phuongAn = NEW.id);
END;

CREATE TRIGGER kiem_tra_su_dung BEFORE INSERT ON SU_DUNG_SO_DU_CO
BEGIN
    SELECT CASE WHEN NEW.so_tien > (
        SELECT h.du_con_lai FROM SO_DU_CO s JOIN PHIEU_HIEU_LUC h ON h.id=s.phieuNguon WHERE s.id=NEW.soDu
    )
    THEN RAISE(ABORT, 'Vượt số dư nguồn') END;
    SELECT CASE WHEN NEW.khoanDich IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM SO_DU_CO s JOIN PHIEU_THU p ON p.id=s.phieuNguon
        JOIN BANG_PHAI_THU b ON b.tre=p.tre JOIN KHOAN_PHAI_THU k ON k.bang=b.id
        JOIN KY_THU ky ON ky.id=b.ky
        WHERE s.id=NEW.soDu AND k.id=NEW.khoanDich AND b.trang_thai='Đã duyệt'
          AND b.luc_phat_hanh <= NEW.luc_hach_toan
          AND (ky.tu_ngay > p.ngay_thu OR b.luc_phat_hanh >= p.ngay_thu)
          AND k.loai <> 'Miễn giảm'
          AND NEW.so_tien <= (SELECT con_no FROM KHOAN_HIEU_LUC WHERE id=k.id)
    ) THEN RAISE(ABORT, 'Khoản đích không hợp lệ') END;
    SELECT CASE WHEN NEW.chungTu IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM CHUNG_TU_DIEU_CHINH c JOIN SO_DU_CO s ON s.phieuNguon=c.phieuGoc
        JOIN PHIEU_THU p ON p.id=s.phieuNguon
        WHERE c.id=NEW.chungTu AND s.id=NEW.soDu AND c.khoanGoc IS NULL
          AND c.loai='Hoàn số dư có' AND c.tre=p.tre
          AND c.trang_thai='Đã duyệt' AND c.so_tien=NEW.so_tien
    ) THEN RAISE(ABORT, 'Chứng từ hoàn không khớp') END;
END;
CREATE TRIGGER giu_ANH_CHUP_UPDATE BEFORE UPDATE ON ANH_CHUP
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;
CREATE TRIGGER giu_ANH_CHUP_DELETE BEFORE DELETE ON ANH_CHUP
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;
CREATE TRIGGER giu_NGUON_ANH_CHUP_UPDATE BEFORE UPDATE ON NGUON_ANH_CHUP
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;
CREATE TRIGGER giu_NGUON_ANH_CHUP_DELETE BEFORE DELETE ON NGUON_ANH_CHUP
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;
CREATE TRIGGER giu_SU_DUNG_SO_DU_CO_UPDATE BEFORE UPDATE ON SU_DUNG_SO_DU_CO
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;
CREATE TRIGGER giu_SU_DUNG_SO_DU_CO_DELETE BEFORE DELETE ON SU_DUNG_SO_DU_CO
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;
CREATE TRIGGER giu_SO_DU_CO_UPDATE BEFORE UPDATE ON SO_DU_CO
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;
CREATE TRIGGER giu_SO_DU_CO_DELETE BEFORE DELETE ON SO_DU_CO
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;
CREATE TRIGGER giu_PHIEU_THU_UPDATE BEFORE UPDATE ON PHIEU_THU
WHEN OLD.trang_thai='Đã phát hành'
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;
CREATE TRIGGER giu_PHIEU_THU_DELETE BEFORE DELETE ON PHIEU_THU
WHEN OLD.trang_thai='Đã phát hành'
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;
-- Kiểm tra ngữ cảnh liên bảng khi ghi hoặc đổi dữ liệu nguồn của dòng.
CREATE TRIGGER ngu_canh_chuyen_can_ngay_insert
AFTER INSERT ON CHUYEN_CAN_NGAY
WHEN NEW.trang_thai_dong = 'Hiệu lực'
BEGIN
    SELECT RAISE(ABORT, 'Mã trẻ hoặc ngày học không khớp xếp lớp và ngày lớp')
    WHERE NEW.tre <> (SELECT tre FROM LICH_SU_XEP_LOP WHERE id = NEW.xepLop)
       OR NEW.ngay_hoc <> (SELECT ngay_hoc FROM NGAY_LOP WHERE id = NEW.ngayLop);
    SELECT RAISE(ABORT, 'Xếp lớp không khớp ngày chuyên cần')
    WHERE NOT EXISTS (
        SELECT 1 FROM NGAY_LOP n JOIN LICH_SU_XEP_LOP x ON x.lop = n.lop
        WHERE n.id = NEW.ngayLop AND x.id = NEW.xepLop
          AND x.dien_di_hoc = 1 AND x.quyet_dinh = 'Đã duyệt'
          AND n.ngay_hoc >= x.tu_ngay
          AND (x.den_ngay IS NULL OR n.ngay_hoc < x.den_ngay)
    );
    SELECT RAISE(ABORT, 'Lượt đón không khớp chuyên cần')
    WHERE (NEW.ket_qua = 'Có mặt' AND NEW.luotDon IS NULL)
       OR (NEW.luotDon IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM LUOT_GIAO_NHAN l JOIN LICH_SU_XEP_LOP x ON x.id = l.xepLop
        JOIN NGAY_LOP n ON n.id = NEW.ngayLop
        WHERE l.id = NEW.luotDon AND l.loai = 'Đón'
          AND x.tre = NEW.tre AND date(l.luc_thuc_te) = n.ngay_hoc
          AND (x.lop = n.lop OR EXISTS (
              SELECT 1 FROM DE_NGHI_DIEU_CHINH d
              WHERE d.chuyenCan = NEW.thayThe AND d.luotCanCu = l.id
                AND d.ngayLopDich = NEW.ngayLop AND d.xepLopDich = NEW.xepLop
                AND d.loai = 'Ghi đúng lớp' AND d.trang_thai = 'Đã duyệt'
          ))
          AND (NEW.ket_qua <> 'Có mặt' OR l.trang_thai = 'Hợp lệ')
    ));
    -- Báo nghỉ cuối mở: phủ ngày d khi tu_ngay <= d < den_ngay.
    SELECT RAISE(ABORT, 'Báo nghỉ không khớp chuyên cần')
    WHERE NEW.baoNghi IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM BAO_NGHI b
        WHERE b.id = NEW.baoNghi AND b.tre = NEW.tre
          AND NEW.ngay_hoc >= b.tu_ngay AND NEW.ngay_hoc < b.den_ngay
          AND (b.luc_huy IS NULL OR NEW.ngay_hoc<substr(b.luc_huy,1,10))
    );
    SELECT RAISE(ABORT, 'Dòng thay thế phải cùng trẻ, cùng ngày và đã chuyển sang Đã thay thế')
    WHERE NEW.thayThe IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM CHUYEN_CAN_NGAY c
        WHERE c.id = NEW.thayThe AND c.tre = NEW.tre AND c.ngay_hoc = NEW.ngay_hoc
          AND c.trang_thai_dong = 'Đã thay thế'
    );
END;

CREATE TRIGGER ngu_canh_chuyen_can_ngay_update
AFTER UPDATE OF ngayLop, xepLop, luotDon, baoNghi, ket_qua, tre, ngay_hoc, thayThe, trang_thai_dong ON CHUYEN_CAN_NGAY
WHEN NEW.trang_thai_dong = 'Hiệu lực'
BEGIN
    SELECT RAISE(ABORT, 'Không mở lại dòng đã thay thế')
    WHERE OLD.trang_thai_dong = 'Đã thay thế';
    SELECT RAISE(ABORT, 'Mã trẻ hoặc ngày học không khớp xếp lớp và ngày lớp')
    WHERE NEW.tre <> (SELECT tre FROM LICH_SU_XEP_LOP WHERE id = NEW.xepLop)
       OR NEW.ngay_hoc <> (SELECT ngay_hoc FROM NGAY_LOP WHERE id = NEW.ngayLop);
    SELECT RAISE(ABORT, 'Xếp lớp không khớp ngày chuyên cần')
    WHERE NOT EXISTS (
        SELECT 1 FROM NGAY_LOP n JOIN LICH_SU_XEP_LOP x ON x.lop = n.lop
        WHERE n.id = NEW.ngayLop AND x.id = NEW.xepLop
          AND x.dien_di_hoc = 1 AND x.quyet_dinh = 'Đã duyệt'
          AND n.ngay_hoc >= x.tu_ngay
          AND (x.den_ngay IS NULL OR n.ngay_hoc < x.den_ngay)
    );
    SELECT RAISE(ABORT, 'Lượt đón không khớp chuyên cần')
    WHERE (NEW.ket_qua = 'Có mặt' AND NEW.luotDon IS NULL)
       OR (NEW.luotDon IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM LUOT_GIAO_NHAN l JOIN LICH_SU_XEP_LOP x ON x.id = l.xepLop
        JOIN NGAY_LOP n ON n.id = NEW.ngayLop
        WHERE l.id = NEW.luotDon AND l.loai = 'Đón'
          AND x.tre = NEW.tre AND date(l.luc_thuc_te) = n.ngay_hoc
          AND (x.lop = n.lop OR EXISTS (
              SELECT 1 FROM DE_NGHI_DIEU_CHINH d
              WHERE d.chuyenCan = NEW.thayThe AND d.luotCanCu = l.id
                AND d.ngayLopDich = NEW.ngayLop AND d.xepLopDich = NEW.xepLop
                AND d.loai = 'Ghi đúng lớp' AND d.trang_thai = 'Đã duyệt'
          ))
          AND (NEW.ket_qua <> 'Có mặt' OR l.trang_thai = 'Hợp lệ')
    ));
    SELECT RAISE(ABORT, 'Báo nghỉ không khớp chuyên cần')
    WHERE NEW.baoNghi IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM BAO_NGHI b
        WHERE b.id = NEW.baoNghi AND b.tre = NEW.tre
          AND NEW.ngay_hoc >= b.tu_ngay AND NEW.ngay_hoc < b.den_ngay
          AND (b.luc_huy IS NULL OR NEW.ngay_hoc<substr(b.luc_huy,1,10))
    );
END;

CREATE TRIGGER ngu_canh_de_nghi_dieu_chinh_insert
AFTER INSERT ON DE_NGHI_DIEU_CHINH
BEGIN
    SELECT RAISE(ABORT, 'Lượt căn cứ không khớp chuyên cần')
    WHERE NEW.luotCanCu IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM LUOT_GIAO_NHAN l JOIN LICH_SU_XEP_LOP lx ON lx.id = l.xepLop
        JOIN NGAY_LOP n ON n.id = COALESCE(NEW.ngayLopDich, (SELECT ngayLop FROM CHUYEN_CAN_NGAY WHERE id = NEW.chuyenCan))
        JOIN LICH_SU_XEP_LOP x ON x.id = COALESCE(NEW.xepLopDich, (SELECT xepLop FROM CHUYEN_CAN_NGAY WHERE id = NEW.chuyenCan))
        WHERE l.id = NEW.luotCanCu AND l.loai = 'Đón'
          AND lx.tre = x.tre AND date(l.luc_thuc_te) = n.ngay_hoc
          AND (NEW.loai = 'Ghi đúng lớp' OR lx.lop = n.lop)
    );
    SELECT RAISE(ABORT, 'Lớp đích không khớp ngày đích hoặc trẻ')
    WHERE NEW.ngayLopDich IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM NGAY_LOP n JOIN LICH_SU_XEP_LOP x ON x.lop = n.lop
        WHERE n.id = NEW.ngayLopDich AND x.id = NEW.xepLopDich
          AND n.ngay_hoc >= x.tu_ngay AND (x.den_ngay IS NULL OR n.ngay_hoc < x.den_ngay)
          AND (NEW.chuyenCan IS NULL OR x.tre = (SELECT tre FROM CHUYEN_CAN_NGAY WHERE id = NEW.chuyenCan))
    );
END;

CREATE TRIGGER ngu_canh_de_nghi_dieu_chinh_update
AFTER UPDATE OF chuyenCan, luotCanCu, ngayLopDich, xepLopDich ON DE_NGHI_DIEU_CHINH
BEGIN
    SELECT RAISE(ABORT, 'Lượt căn cứ không khớp chuyên cần')
    WHERE NEW.luotCanCu IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM LUOT_GIAO_NHAN l JOIN LICH_SU_XEP_LOP lx ON lx.id = l.xepLop
        JOIN NGAY_LOP n ON n.id = COALESCE(NEW.ngayLopDich, (SELECT ngayLop FROM CHUYEN_CAN_NGAY WHERE id = NEW.chuyenCan))
        JOIN LICH_SU_XEP_LOP x ON x.id = COALESCE(NEW.xepLopDich, (SELECT xepLop FROM CHUYEN_CAN_NGAY WHERE id = NEW.chuyenCan))
        WHERE l.id = NEW.luotCanCu AND l.loai = 'Đón'
          AND lx.tre = x.tre AND date(l.luc_thuc_te) = n.ngay_hoc
          AND (NEW.loai = 'Ghi đúng lớp' OR lx.lop = n.lop)
    );
    SELECT RAISE(ABORT, 'Lớp đích không khớp ngày đích hoặc trẻ')
    WHERE NEW.ngayLopDich IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM NGAY_LOP n JOIN LICH_SU_XEP_LOP x ON x.lop = n.lop
        WHERE n.id = NEW.ngayLopDich AND x.id = NEW.xepLopDich
          AND n.ngay_hoc >= x.tu_ngay AND (x.den_ngay IS NULL OR n.ngay_hoc < x.den_ngay)
          AND (NEW.chuyenCan IS NULL OR x.tre = (SELECT tre FROM CHUYEN_CAN_NGAY WHERE id = NEW.chuyenCan))
    );
END;

CREATE TRIGGER ngu_canh_chot_suat_insert
AFTER INSERT ON CHOT_SUAT
BEGIN
    SELECT RAISE(ABORT, 'Ngày bữa ăn không khớp ngày lớp')
    WHERE NOT EXISTS (
        SELECT 1 FROM BUA_AN b JOIN NGAY_LOP n ON n.ngay_hoc = b.ngay
        WHERE b.id = NEW.bua AND n.id = NEW.ngayLop
    );
END;

CREATE TRIGGER ngu_canh_chot_suat_update
AFTER UPDATE OF bua, ngayLop ON CHOT_SUAT
BEGIN
    SELECT RAISE(ABORT, 'Ngày bữa ăn không khớp ngày lớp')
    WHERE NOT EXISTS (
        SELECT 1 FROM BUA_AN b JOIN NGAY_LOP n ON n.ngay_hoc = b.ngay
        WHERE b.id = NEW.bua AND n.id = NEW.ngayLop
    );
END;

CREATE TRIGGER ngu_canh_chi_tiet_suat_insert
AFTER INSERT ON CHI_TIET_SUAT
BEGIN
    SELECT RAISE(ABORT, 'Chi tiết suất không khớp bảng chốt hoặc phản hồi')
    WHERE NOT EXISTS (
        SELECT 1 FROM CHOT_SUAT s JOIN CHUYEN_CAN_NGAY c ON c.ngayLop = s.ngayLop
        JOIN LICH_SU_XEP_LOP x ON x.id = c.xepLop
        WHERE s.id = NEW.bangChot AND c.id = NEW.chuyenCan
          AND (NEW.phanHoi IS NULL OR EXISTS (
            SELECT 1 FROM PHAN_HOI_BUA_AN f
            WHERE f.id = NEW.phanHoi AND f.tre = x.tre AND f.bua = s.bua
              AND f.luc_ghi <= s.luc_chot
              AND (f.luc_thay_the IS NULL OR f.luc_thay_the > s.luc_chot)
          ))
    );
END;

CREATE TRIGGER ngu_canh_chi_tiet_suat_update
AFTER UPDATE OF bangChot, chuyenCan, phanHoi ON CHI_TIET_SUAT
BEGIN
    SELECT RAISE(ABORT, 'Chi tiết suất không khớp bảng chốt hoặc phản hồi')
    WHERE NOT EXISTS (
        SELECT 1 FROM CHOT_SUAT s JOIN CHUYEN_CAN_NGAY c ON c.ngayLop = s.ngayLop
        JOIN LICH_SU_XEP_LOP x ON x.id = c.xepLop
        WHERE s.id = NEW.bangChot AND c.id = NEW.chuyenCan
          AND (NEW.phanHoi IS NULL OR EXISTS (
            SELECT 1 FROM PHAN_HOI_BUA_AN f
            WHERE f.id = NEW.phanHoi AND f.tre = x.tre AND f.bua = s.bua
              AND f.luc_ghi <= s.luc_chot
              AND (f.luc_thay_the IS NULL OR f.luc_thay_the > s.luc_chot)
          ))
    );
END;

CREATE TRIGGER ngu_canh_can_cu_ngay_insert
AFTER INSERT ON CAN_CU_NGAY
BEGIN
    SELECT RAISE(ABORT, 'Ngày chuyên cần không khớp trẻ hoặc kỳ đối soát')
    WHERE NOT EXISTS (
        SELECT 1 FROM DOI_SOAT_TIEN_AN d JOIN KY_THU k ON k.id = d.kyGoc
        JOIN CHUYEN_CAN_NGAY c ON c.id = NEW.chuyenCan
        JOIN LICH_SU_XEP_LOP x ON x.id = c.xepLop
        JOIN NGAY_LOP n ON n.id = c.ngayLop
        WHERE d.id = NEW.doiSoat AND x.tre = d.tre
          AND n.ngay_hoc BETWEEN k.tu_ngay AND k.den_ngay
    );
END;

CREATE TRIGGER ngu_canh_can_cu_ngay_update
AFTER UPDATE OF doiSoat, chuyenCan ON CAN_CU_NGAY
BEGIN
    SELECT RAISE(ABORT, 'Ngày chuyên cần không khớp trẻ hoặc kỳ đối soát')
    WHERE NOT EXISTS (
        SELECT 1 FROM DOI_SOAT_TIEN_AN d JOIN KY_THU k ON k.id = d.kyGoc
        JOIN CHUYEN_CAN_NGAY c ON c.id = NEW.chuyenCan
        JOIN LICH_SU_XEP_LOP x ON x.id = c.xepLop
        JOIN NGAY_LOP n ON n.id = c.ngayLop
        WHERE d.id = NEW.doiSoat AND x.tre = d.tre
          AND n.ngay_hoc BETWEEN k.tu_ngay AND k.den_ngay
    );
END;

CREATE TRIGGER ngu_canh_khoan_phai_thu_insert
AFTER INSERT ON KHOAN_PHAI_THU
BEGIN
    SELECT RAISE(ABORT, 'Khoản phải thu không khớp trẻ hoặc kỳ gốc đối soát')
    WHERE NEW.doiSoat IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM DOI_SOAT_TIEN_AN d JOIN BANG_PHAI_THU b ON b.tre = d.tre
        WHERE d.id = NEW.doiSoat AND b.id = NEW.bang AND d.kyGoc = NEW.kyGoc
    );
    -- QT-HP-03: miễn giảm đã duyệt, cùng trẻ, kỳ trong khoảng, khoản cùng bảng, tổng không vượt khoản.
    SELECT RAISE(ABORT, 'Miễn giảm chưa duyệt, sai trẻ, sai kỳ hoặc vượt khoản')
    WHERE NEW.loai = 'Miễn giảm' AND NOT EXISTS (
        SELECT 1 FROM MIEN_GIAM_TRE m JOIN BANG_PHAI_THU b ON b.id = NEW.bang
        JOIN KY_THU k ON k.id = b.ky JOIN KHOAN_PHAI_THU a ON a.id = NEW.khoanApDung
        WHERE m.id = NEW.mienGiam AND m.trang_thai = 'Đã duyệt' AND m.tre = b.tre
          AND k.ma >= m.tu_ky AND (m.den_ky IS NULL OR k.ma < m.den_ky)
          AND a.bang = NEW.bang AND a.loai <> 'Miễn giảm'
          AND a.so_tien + (SELECT SUM(so_tien) FROM KHOAN_PHAI_THU WHERE khoanApDung = a.id)
              - COALESCE((SELECT SUM(so_tien) FROM PHAN_BO_THANH_TOAN WHERE khoan = a.id), 0)
              - COALESCE((SELECT SUM(so_tien) FROM SU_DUNG_SO_DU_CO WHERE khoanDich = a.id), 0) >= 0
    );
END;

CREATE TRIGGER ngu_canh_khoan_phai_thu_update
AFTER UPDATE OF doiSoat, bang, kyGoc, mienGiam, khoanApDung, so_tien, loai ON KHOAN_PHAI_THU
BEGIN
    SELECT RAISE(ABORT, 'Khoản phải thu không khớp trẻ hoặc kỳ gốc đối soát')
    WHERE NEW.doiSoat IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM DOI_SOAT_TIEN_AN d JOIN BANG_PHAI_THU b ON b.tre = d.tre
        WHERE d.id = NEW.doiSoat AND b.id = NEW.bang AND d.kyGoc = NEW.kyGoc
    );
    SELECT RAISE(ABORT, 'Miễn giảm chưa duyệt, sai trẻ, sai kỳ hoặc vượt khoản')
    WHERE NEW.loai = 'Miễn giảm' AND NOT EXISTS (
        SELECT 1 FROM MIEN_GIAM_TRE m JOIN BANG_PHAI_THU b ON b.id = NEW.bang
        JOIN KY_THU k ON k.id = b.ky JOIN KHOAN_PHAI_THU a ON a.id = NEW.khoanApDung
        WHERE m.id = NEW.mienGiam AND m.trang_thai = 'Đã duyệt' AND m.tre = b.tre
          AND k.ma >= m.tu_ky AND (m.den_ky IS NULL OR k.ma < m.den_ky)
          AND a.bang = NEW.bang AND a.loai <> 'Miễn giảm'
          AND a.so_tien + (SELECT SUM(so_tien) FROM KHOAN_PHAI_THU WHERE khoanApDung = a.id)
              - COALESCE((SELECT SUM(so_tien) FROM PHAN_BO_THANH_TOAN WHERE khoan = a.id), 0)
              - COALESCE((SELECT SUM(so_tien) FROM SU_DUNG_SO_DU_CO WHERE khoanDich = a.id), 0) >= 0
    );
    SELECT RAISE(ABORT, 'Miễn giảm vượt khoản')
    WHERE NEW.loai <> 'Miễn giảm'
      AND NEW.so_tien + COALESCE((SELECT SUM(so_tien) FROM KHOAN_PHAI_THU WHERE khoanApDung = NEW.id), 0) < 0;
END;

CREATE TRIGGER ngu_canh_chung_tu_insert
AFTER INSERT ON CHUNG_TU_DIEU_CHINH
BEGIN
    SELECT RAISE(ABORT, 'Chứng từ khác trẻ của khoản hoặc phiếu được tham chiếu')
    WHERE (NEW.khoanGoc IS NOT NULL AND NEW.tre <> (
              SELECT b.tre FROM KHOAN_PHAI_THU k JOIN BANG_PHAI_THU b ON b.id = k.bang WHERE k.id = NEW.khoanGoc))
       OR (NEW.phieuGoc IS NOT NULL AND NEW.tre <> (SELECT tre FROM PHIEU_THU WHERE id = NEW.phieuGoc));
END;

CREATE TRIGGER ngu_canh_chung_tu_update
AFTER UPDATE OF tre, khoanGoc, phieuGoc ON CHUNG_TU_DIEU_CHINH
BEGIN
    SELECT RAISE(ABORT, 'Chứng từ khác trẻ của khoản hoặc phiếu được tham chiếu')
    WHERE (NEW.khoanGoc IS NOT NULL AND NEW.tre <> (
              SELECT b.tre FROM KHOAN_PHAI_THU k JOIN BANG_PHAI_THU b ON b.id = k.bang WHERE k.id = NEW.khoanGoc))
       OR (NEW.phieuGoc IS NOT NULL AND NEW.tre <> (SELECT tre FROM PHIEU_THU WHERE id = NEW.phieuGoc));
END;

-- Dạy thay: căn cứ vắng thuộc giáo viên của dòng gốc và bao trọn khoảng dạy thay (cuối mở).
CREATE TRIGGER ngu_canh_day_thay_insert
AFTER INSERT ON PHAN_CONG
WHEN NEW.thayCho IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'Căn cứ dạy thay không khớp giáo viên vắng hoặc khoảng nghỉ')
    WHERE NOT EXISTS (
        SELECT 1 FROM PHAN_CONG g
        LEFT JOIN DON_NGHI d ON d.id = NEW.donNghi
        LEFT JOIN BIEN_DONG_NHAN_SU v ON v.id = NEW.bienDong
        WHERE g.id = NEW.thayCho AND g.lop = NEW.lop AND g.giaoVien <> NEW.giaoVien
          AND ((d.id IS NOT NULL AND d.nhanSu = g.giaoVien AND d.quyet_dinh = 'Đã duyệt'
                AND NEW.tu_ngay >= d.tu_ngay AND NEW.den_ngay IS NOT NULL AND NEW.den_ngay <= d.den_ngay)
            OR (v.id IS NOT NULL AND v.nhanSu = g.giaoVien AND v.trang_thai = 'Tạm nghỉ'
                AND NEW.tu_ngay >= v.tu_ngay AND NEW.den_ngay IS NOT NULL
                AND (v.den_ngay IS NULL OR NEW.den_ngay <= v.den_ngay)))
    );
END;

CREATE TRIGGER ngu_canh_day_thay_update
AFTER UPDATE OF thayCho, donNghi, bienDong, giaoVien, lop, tu_ngay, den_ngay ON PHAN_CONG
WHEN NEW.thayCho IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'Căn cứ dạy thay không khớp giáo viên vắng hoặc khoảng nghỉ')
    WHERE NOT EXISTS (
        SELECT 1 FROM PHAN_CONG g
        LEFT JOIN DON_NGHI d ON d.id = NEW.donNghi
        LEFT JOIN BIEN_DONG_NHAN_SU v ON v.id = NEW.bienDong
        WHERE g.id = NEW.thayCho AND g.lop = NEW.lop AND g.giaoVien <> NEW.giaoVien
          AND ((d.id IS NOT NULL AND d.nhanSu = g.giaoVien AND d.quyet_dinh = 'Đã duyệt'
                AND NEW.tu_ngay >= d.tu_ngay AND NEW.den_ngay IS NOT NULL AND NEW.den_ngay <= d.den_ngay)
            OR (v.id IS NOT NULL AND v.nhanSu = g.giaoVien AND v.trang_thai = 'Tạm nghỉ'
                AND NEW.tu_ngay >= v.tu_ngay AND NEW.den_ngay IS NOT NULL
                AND (v.den_ngay IS NULL OR NEW.den_ngay <= v.den_ngay)))
    );
END;

-- Điều chỉnh suất: chi tiết thuộc đúng bảng chốt; giảm đã xác nhận không làm số cần giao âm.
CREATE TRIGGER ngu_canh_dieu_chinh_suat_insert
AFTER INSERT ON DIEU_CHINH_SUAT
BEGIN
    SELECT RAISE(ABORT, 'Chi tiết suất không thuộc bảng chốt')
    WHERE NEW.chiTiet IS NOT NULL
      AND NEW.bangChot <> (SELECT bangChot FROM CHI_TIET_SUAT WHERE id = NEW.chiTiet);
    SELECT RAISE(ABORT, 'Giảm vượt số cần giao hiện tại')
    WHERE (SELECT s.so_ban_dau + COALESCE(SUM(CASE d.chieu WHEN 'Tăng' THEN d.so_xac_nhan ELSE -d.so_xac_nhan END), 0)
           FROM CHOT_SUAT s LEFT JOIN DIEU_CHINH_SUAT d ON d.bangChot = s.id AND d.so_xac_nhan IS NOT NULL
           WHERE s.id = NEW.bangChot GROUP BY s.id) < 0;
END;

CREATE TRIGGER ngu_canh_dieu_chinh_suat_update
AFTER UPDATE OF bangChot, chiTiet, chieu, so_xac_nhan ON DIEU_CHINH_SUAT
BEGIN
    SELECT RAISE(ABORT, 'Chi tiết suất không thuộc bảng chốt')
    WHERE NEW.chiTiet IS NOT NULL
      AND NEW.bangChot <> (SELECT bangChot FROM CHI_TIET_SUAT WHERE id = NEW.chiTiet);
    SELECT RAISE(ABORT, 'Giảm vượt số cần giao hiện tại')
    WHERE (SELECT s.so_ban_dau + COALESCE(SUM(CASE d.chieu WHEN 'Tăng' THEN d.so_xac_nhan ELSE -d.so_xac_nhan END), 0)
           FROM CHOT_SUAT s LEFT JOIN DIEU_CHINH_SUAT d ON d.bangChot = s.id AND d.so_xac_nhan IS NOT NULL
           WHERE s.id = NEW.bangChot GROUP BY s.id) < 0;
END;

-- Yêu cầu nhận trẻ hộ gắn với lượt đón hợp lệ.
CREATE TRIGGER ngu_canh_yeu_cau_nhan_ho_insert
AFTER INSERT ON YEU_CAU_NHAN_HO
BEGIN
    SELECT RAISE(ABORT, 'Yêu cầu nhận hộ phải gắn lượt đón hợp lệ')
    WHERE NOT EXISTS (
        SELECT 1 FROM LUOT_GIAO_NHAN WHERE id = NEW.luotDon AND loai = 'Đón' AND trang_thai = 'Hợp lệ'
    );
END;

-- Lượt trả: có lượt đón hợp lệ trước đó cùng trẻ, cùng ngày; căn cứ còn hiệu lực tại ngày trả.
CREATE TRIGGER ngu_canh_luot_tra_insert
AFTER INSERT ON LUOT_GIAO_NHAN
WHEN NEW.loai = 'Trả' AND NEW.trang_thai = 'Hợp lệ'
BEGIN
    SELECT RAISE(ABORT, 'Chưa có lượt đón hợp lệ trong ngày')
    WHERE NOT EXISTS (
        SELECT 1 FROM LUOT_GIAO_NHAN d JOIN LICH_SU_XEP_LOP dx ON dx.id = d.xepLop
        JOIN LICH_SU_XEP_LOP tx ON tx.id = NEW.xepLop
        WHERE d.loai = 'Đón' AND d.trang_thai = 'Hợp lệ' AND dx.tre = tx.tre
          AND date(d.luc_thuc_te) = date(NEW.luc_thuc_te) AND d.luc_thuc_te < NEW.luc_thuc_te
    );
    SELECT RAISE(ABORT, 'Giám hộ không còn hiệu lực hoặc khác trẻ')
    WHERE NEW.giamHo IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM GIAM_HO g JOIN LICH_SU_XEP_LOP x ON x.id = NEW.xepLop
        WHERE g.id = NEW.giamHo AND g.tre = x.tre AND g.nguoi IS NEW.nguoi
          AND date(NEW.luc_thuc_te) >= g.tu_ngay AND (g.den_ngay IS NULL OR date(NEW.luc_thuc_te) < g.den_ngay)
    );
    -- QT-HS-05: den_ngay lưu bằng Đến ngày + 1; thu hồi có hiệu lực ngay.
    SELECT RAISE(ABORT, 'Giấy ủy quyền hết hạn, đã thu hồi hoặc sai người nhận')
    WHERE NEW.uyQuyen IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM GIAY_UY_QUYEN u JOIN GIAM_HO g ON g.id = u.giamHo
        JOIN LICH_SU_XEP_LOP x ON x.id = NEW.xepLop
        WHERE u.id = NEW.uyQuyen AND g.tre = x.tre AND u.nguoiNhan IS NEW.nguoi
          AND date(NEW.luc_thuc_te) >= u.tu_ngay AND date(NEW.luc_thuc_te) < u.den_ngay
          AND (u.luc_hieu_luc IS NULL OR NEW.luc_thuc_te >= u.luc_hieu_luc)
          AND (u.luc_thu_hoi IS NULL OR NEW.luc_thuc_te < u.luc_thu_hoi)
    );
    SELECT RAISE(ABORT, 'Yêu cầu nhận hộ chưa duyệt hoặc thuộc lượt đón khác')
    WHERE NEW.yeuCau IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM YEU_CAU_NHAN_HO y JOIN LUOT_GIAO_NHAN d ON d.id = y.luotDon
        JOIN LICH_SU_XEP_LOP dx ON dx.id = d.xepLop JOIN LICH_SU_XEP_LOP tx ON tx.id = NEW.xepLop
        WHERE y.id = NEW.yeuCau AND y.trang_thai = 'Đã duyệt' AND y.luc_duyet <= NEW.luc_thuc_te
          AND dx.tre = tx.tre AND date(d.luc_thuc_te) = date(NEW.luc_thuc_te)
    );
END;

-- Không hủy lượt đón khi còn lượt trả chưa hủy trong cùng ngày.
CREATE TRIGGER giu_luot_don_con_luot_tra
BEFORE UPDATE OF trang_thai ON LUOT_GIAO_NHAN
WHEN NEW.loai = 'Đón' AND NEW.trang_thai = 'Đã hủy' AND OLD.trang_thai = 'Hợp lệ'
BEGIN
    SELECT RAISE(ABORT, 'Còn lượt trả chưa hủy')
    WHERE EXISTS (
        SELECT 1 FROM LUOT_GIAO_NHAN t JOIN LICH_SU_XEP_LOP tx ON tx.id = t.xepLop
        JOIN LICH_SU_XEP_LOP dx ON dx.id = OLD.xepLop
        WHERE t.loai = 'Trả' AND t.trang_thai <> 'Đã hủy' AND tx.tre = dx.tre
          AND date(t.luc_thuc_te) = date(OLD.luc_thuc_te)
    );
END;

-- Bảo vệ khóa trẻ/ngày khi sửa bảng cha; vẫn cho phép kết thúc khoảng xếp lớp.
CREATE TRIGGER giu_ngay_lop_da_diem_danh
BEFORE UPDATE OF lop, ngay_hoc ON NGAY_LOP
WHEN (NEW.lop <> OLD.lop OR NEW.ngay_hoc <> OLD.ngay_hoc)
 AND (EXISTS (SELECT 1 FROM CHUYEN_CAN_NGAY WHERE ngayLop = OLD.id)
      OR EXISTS (SELECT 1 FROM CHOT_SUAT WHERE ngayLop = OLD.id))
BEGIN
    SELECT RAISE(ABORT, 'Ngày lớp đã có chuyên cần hoặc bảng chốt');
END;

CREATE TRIGGER giu_xep_lop_da_diem_danh
BEFORE UPDATE OF tre, lop, dien_di_hoc, quyet_dinh, tu_ngay, den_ngay ON LICH_SU_XEP_LOP
WHEN EXISTS (
    SELECT 1 FROM CHUYEN_CAN_NGAY c JOIN NGAY_LOP n ON n.id = c.ngayLop
    WHERE c.xepLop = OLD.id AND c.trang_thai_dong = 'Hiệu lực'
      AND (NEW.tre <> OLD.tre OR NEW.lop IS NOT n.lop
           OR NEW.dien_di_hoc <> 1 OR NEW.quyet_dinh <> 'Đã duyệt'
           OR n.ngay_hoc < NEW.tu_ngay
           OR (NEW.den_ngay IS NOT NULL AND n.ngay_hoc >= NEW.den_ngay))
      -- Hồi tố: cho rút ngắn khoảng khi ngày bị ảnh hưởng đã có đề nghị ghi đúng lớp chưa bị từ chối.
      AND NOT (NEW.tre = OLD.tre AND NEW.lop IS OLD.lop AND EXISTS (
           SELECT 1 FROM DE_NGHI_DIEU_CHINH d
           WHERE d.chuyenCan = c.id AND d.loai = 'Ghi đúng lớp' AND d.trang_thai <> 'Từ chối'))
)
BEGIN
    SELECT RAISE(ABORT, 'Đổi xếp lớp làm sai ngữ cảnh chuyên cần');
END;


-- Thuộc tính chung D2–D9: mỗi lần ghi tăng phien_ghi và cập nhật luc_cap_nhat.
CREATE TRIGGER phien_tre AFTER UPDATE ON TRE
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE TRE SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_dot_tiep_nhan AFTER UPDATE ON DOT_TIEP_NHAN
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE DOT_TIEP_NHAN SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_giay_to_tiep_nhan AFTER UPDATE ON GIAY_TO_TIEP_NHAN
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE GIAY_TO_TIEP_NHAN SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_lich_su_ho_so AFTER UPDATE ON LICH_SU_HO_SO
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE LICH_SU_HO_SO SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_nguoi_lien_he AFTER UPDATE ON NGUOI_LIEN_HE
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE NGUOI_LIEN_HE SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_giam_ho AFTER UPDATE ON GIAM_HO
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE GIAM_HO SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_giay_uy_quyen AFTER UPDATE ON GIAY_UY_QUYEN
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE GIAY_UY_QUYEN SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_luu_y AFTER UPDATE ON LUU_Y
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE LUU_Y SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_lich_su_xep_lop AFTER UPDATE ON LICH_SU_XEP_LOP
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE LICH_SU_XEP_LOP SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_nhan_su AFTER UPDATE ON NHAN_SU
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE NHAN_SU SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_van_bang AFTER UPDATE ON VAN_BANG
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE VAN_BANG SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_bien_dong_nhan_su AFTER UPDATE ON BIEN_DONG_NHAN_SU
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE BIEN_DONG_NHAN_SU SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_don_nghi AFTER UPDATE ON DON_NGHI
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE DON_NGHI SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_phuong_an_phan_cong AFTER UPDATE ON PHUONG_AN_PHAN_CONG
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE PHUONG_AN_PHAN_CONG SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_phan_cong AFTER UPDATE ON PHAN_CONG
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE PHAN_CONG SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_bao_nghi AFTER UPDATE ON BAO_NGHI
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE BAO_NGHI SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_luot_giao_nhan AFTER UPDATE ON LUOT_GIAO_NHAN
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE LUOT_GIAO_NHAN SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_yeu_cau_nhan_ho AFTER UPDATE ON YEU_CAU_NHAN_HO
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE YEU_CAU_NHAN_HO SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_ngay_lop AFTER UPDATE ON NGAY_LOP
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE NGAY_LOP SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_chuyen_can_ngay AFTER UPDATE ON CHUYEN_CAN_NGAY
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE CHUYEN_CAN_NGAY SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_de_nghi_dieu_chinh AFTER UPDATE ON DE_NGHI_DIEU_CHINH
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE DE_NGHI_DIEU_CHINH SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_thuc_don AFTER UPDATE ON THUC_DON
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE THUC_DON SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_bua_an AFTER UPDATE ON BUA_AN
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE BUA_AN SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_phan_hoi_bua_an AFTER UPDATE ON PHAN_HOI_BUA_AN
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE PHAN_HOI_BUA_AN SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_chot_suat AFTER UPDATE ON CHOT_SUAT
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE CHOT_SUAT SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_chi_tiet_suat AFTER UPDATE ON CHI_TIET_SUAT
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE CHI_TIET_SUAT SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_dieu_chinh_suat AFTER UPDATE ON DIEU_CHINH_SUAT
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE DIEU_CHINH_SUAT SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_phieu_giao_nhan_suat AFTER UPDATE ON PHIEU_GIAO_NHAN_SUAT
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE PHIEU_GIAO_NHAN_SUAT SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_ky_thu AFTER UPDATE ON KY_THU
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE KY_THU SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_bang_phai_thu AFTER UPDATE ON BANG_PHAI_THU
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE BANG_PHAI_THU SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_doi_soat_tien_an AFTER UPDATE ON DOI_SOAT_TIEN_AN
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE DOI_SOAT_TIEN_AN SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_can_cu_ngay AFTER UPDATE ON CAN_CU_NGAY
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE CAN_CU_NGAY SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_mien_giam_tre AFTER UPDATE ON MIEN_GIAM_TRE
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE MIEN_GIAM_TRE SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_khoan_phai_thu AFTER UPDATE ON KHOAN_PHAI_THU
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE KHOAN_PHAI_THU SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_phieu_thu AFTER UPDATE ON PHIEU_THU
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE PHIEU_THU SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_phan_bo_thanh_toan AFTER UPDATE ON PHAN_BO_THANH_TOAN
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE PHAN_BO_THANH_TOAN SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_chung_tu_dieu_chinh AFTER UPDATE ON CHUNG_TU_DIEU_CHINH
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE CHUNG_TU_DIEU_CHINH SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_so_du_co AFTER UPDATE ON SO_DU_CO
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE SO_DU_CO SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;
CREATE TRIGGER phien_su_dung_so_du_co AFTER UPDATE ON SU_DUNG_SO_DU_CO
WHEN NEW.phien_ghi = OLD.phien_ghi
BEGIN
    UPDATE SU_DUNG_SO_DU_CO SET phien_ghi = OLD.phien_ghi + 1,
        luc_cap_nhat = strftime('%Y-%m-%d %H:%M:%S', 'now') WHERE id = NEW.id;
END;

-- Sổ bút toán bổ sung cho các chứng từ đã duyệt.
CREATE TABLE BUT_TOAN_PHAN_BO (
    id INTEGER PRIMARY KEY,
    phien_ghi INTEGER NOT NULL DEFAULT 1,
    luc_cap_nhat TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')),
    chungTu INTEGER NOT NULL REFERENCES CHUNG_TU_DIEU_CHINH(id),
    phieu INTEGER NOT NULL REFERENCES PHIEU_THU(id),
    khoan INTEGER NOT NULL REFERENCES KHOAN_PHAI_THU(id),
    so_tien INTEGER NOT NULL CHECK (so_tien <> 0),
    UNIQUE(chungTu, phieu, khoan)
) STRICT;

CREATE INDEX idx_but_toan_phieu ON BUT_TOAN_PHAN_BO(phieu);

CREATE INDEX idx_but_toan_khoan ON BUT_TOAN_PHAN_BO(khoan);

CREATE VIEW PHAN_BO_HIEU_LUC AS
SELECT phieu,khoan,sum(so_tien) AS so_tien FROM (
    SELECT phieu,khoan,so_tien FROM PHAN_BO_THANH_TOAN
    UNION ALL SELECT phieu,khoan,so_tien FROM BUT_TOAN_PHAN_BO
) GROUP BY phieu,khoan;

-- Khoản giảm trừ (quyết toán tiền ăn âm) giảm số phải thu của các khoản khác trong cùng bảng, tiền ăn trước
-- (QT-HP-05). Phần đã trừ được cộng lại vào chính dòng giảm trừ nên tổng của bảng không đổi. Dòng giảm trừ
-- chỉ còn âm khi bảng không đủ khoản để trừ.
CREATE VIEW KHOAN_GIAM_TRU AS
WITH dong AS (
    SELECT k.id, k.bang, k.so_tien<0 AS la_giam, k.loai<>'Tạm thu tiền ăn' AS uu_tien,
           abs(k.so_tien+coalesce((SELECT sum(m.so_tien) FROM KHOAN_PHAI_THU m WHERE m.khoanApDung=k.id),0)) AS muc
    FROM KHOAN_PHAI_THU k WHERE k.loai<>'Miễn giảm' AND k.bang IN (
        SELECT g.bang FROM KHOAN_PHAI_THU g WHERE g.loai<>'Miễn giảm' AND g.so_tien<0)
), cong AS (
    SELECT id, la_giam, muc,
           sum(muc) OVER (PARTITION BY bang,la_giam ORDER BY uu_tien,id
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)-muc AS truoc,
           sum(CASE WHEN la_giam THEN 0 ELSE muc END) OVER (PARTITION BY bang) AS tong_thu,
           sum(CASE WHEN la_giam THEN muc ELSE 0 END) OVER (PARTITION BY bang) AS tong_giam
    FROM dong
)
SELECT id, CASE WHEN la_giam THEN 1 ELSE -1 END
           * max(0,min(muc,CASE WHEN la_giam THEN tong_thu ELSE tong_giam END-truoc)) AS so_tien
FROM cong;

CREATE VIEW KHOAN_HIEU_LUC AS
SELECT src.*, src.phai_thu-src.da_phan_bo-src.da_can_tru AS con_no FROM (
    SELECT k.id, k.so_tien
      + coalesce(g.so_tien,0)
      + coalesce((SELECT sum(m.so_tien) FROM KHOAN_PHAI_THU m WHERE m.khoanApDung=k.id),0)
      + coalesce((SELECT sum(CASE WHEN c.loai='Điều chỉnh khoản' AND c.chieu_dieu_chinh='Tăng'
                                 THEN c.so_tien ELSE -c.so_tien-coalesce(c.giam_chua_thu,0) END)
                  FROM CHUNG_TU_DIEU_CHINH c WHERE c.khoanGoc=k.id AND c.trang_thai='Đã duyệt'
                    AND (c.loai='Hoàn chênh lệch thôi học' OR
                        (c.loai='Điều chỉnh khoản' AND c.chieu_dieu_chinh IS NOT NULL))),0) AS phai_thu,
      coalesce((SELECT sum(max(p.so_tien,0)) FROM PHAN_BO_HIEU_LUC p WHERE p.khoan=k.id),0) AS da_phan_bo,
      coalesce((SELECT sum(u.so_tien) FROM SU_DUNG_SO_DU_CO u WHERE u.khoanDich=k.id),0)
      + coalesce((SELECT sum(min(p.so_tien,0)) FROM PHAN_BO_HIEU_LUC p WHERE p.khoan=k.id),0) AS da_can_tru
    FROM KHOAN_PHAI_THU k LEFT JOIN KHOAN_GIAM_TRU g ON g.id=k.id
) src;

CREATE VIEW PHIEU_HIEU_LUC AS
SELECT src.*, src.so_thu-src.da_hoan_chenh_lech-src.da_phan_bo-src.da_su_dung_du AS du_con_lai
FROM (
    SELECT p.id, p.so_tien + coalesce((SELECT sum(c.chenh_lech_thu) FROM CHUNG_TU_DIEU_CHINH c
        WHERE c.phieuGoc=p.id AND c.loai='Sửa biên lai' AND c.trang_thai='Đã duyệt'),0) AS so_thu,
      coalesce((SELECT sum(c.so_tien) FROM CHUNG_TU_DIEU_CHINH c
        WHERE c.phieuGoc=p.id AND c.loai='Hoàn chênh lệch thôi học' AND c.trang_thai='Đã duyệt'),0) AS da_hoan_chenh_lech,
      coalesce((SELECT sum(max(a.so_tien,0)) FROM PHAN_BO_HIEU_LUC a WHERE a.phieu=p.id),0) AS da_phan_bo,
      coalesce((SELECT sum(u.so_tien) FROM SU_DUNG_SO_DU_CO u JOIN SO_DU_CO s ON s.id=u.soDu
        WHERE s.phieuNguon=p.id),0)
      + coalesce((SELECT sum(min(a.so_tien,0)) FROM PHAN_BO_HIEU_LUC a WHERE a.phieu=p.id),0) AS da_su_dung_du
    FROM PHIEU_THU p
) src;

CREATE TRIGGER giu_but_toan_phan_bo_update BEFORE UPDATE ON BUT_TOAN_PHAN_BO
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;

CREATE TRIGGER giu_but_toan_phan_bo_delete BEFORE DELETE ON BUT_TOAN_PHAN_BO
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;

CREATE TRIGGER kiem_tra_but_toan_phan_bo BEFORE INSERT ON BUT_TOAN_PHAN_BO
BEGIN
    SELECT RAISE(ABORT, 'Bút toán không khớp chứng từ đã duyệt')
    WHERE NOT EXISTS (
        SELECT 1 FROM CHUNG_TU_DIEU_CHINH c JOIN PHIEU_THU p ON p.id=NEW.phieu
        JOIN KHOAN_PHAI_THU k ON k.id=NEW.khoan JOIN BANG_PHAI_THU b ON b.id=k.bang
        WHERE c.id=NEW.chungTu AND c.trang_thai='Đã duyệt'
          AND p.tre=c.tre AND b.tre=c.tre AND p.trang_thai='Đã phát hành'
          AND b.luc_phat_hanh IS NOT NULL AND k.loai<>'Miễn giảm'
          AND ((c.loai='Sửa biên lai' AND p.id=c.phieuGoc AND
                ((c.chenh_lech_thu>0 AND NEW.so_tien>0) OR (c.chenh_lech_thu<0 AND NEW.so_tien<0)))
            OR (c.loai='Điều chỉnh khoản' AND c.chieu_dieu_chinh='Giảm' AND c.khoanGoc=k.id AND NEW.so_tien<0)
            OR (c.loai='Hoàn chênh lệch thôi học' AND c.khoanGoc=k.id AND c.phieuGoc=p.id AND NEW.so_tien=-c.so_tien))
    );
    SELECT RAISE(ABORT, 'Bút toán vượt công nợ hoặc phân bổ nguồn')
    WHERE (NEW.so_tien>0 AND (NEW.so_tien>(SELECT con_no FROM KHOAN_HIEU_LUC WHERE id=NEW.khoan)
                         OR NEW.so_tien>(SELECT du_con_lai FROM PHIEU_HIEU_LUC WHERE id=NEW.phieu)))
       OR (NEW.so_tien<0 AND -NEW.so_tien>coalesce(
           (SELECT so_tien FROM PHAN_BO_HIEU_LUC WHERE phieu=NEW.phieu AND khoan=NEW.khoan),0)
         + coalesce((SELECT sum(u.so_tien) FROM SU_DUNG_SO_DU_CO u JOIN SO_DU_CO s ON s.id=u.soDu
                     WHERE s.phieuNguon=NEW.phieu AND u.khoanDich=NEW.khoan),0));
END;

CREATE TRIGGER giu_chung_tu_da_hach_toan_delete
BEFORE DELETE ON CHUNG_TU_DIEU_CHINH
WHEN OLD.trang_thai='Đã duyệt' AND (OLD.chieu_dieu_chinh IS NOT NULL OR OLD.chenh_lech_thu IS NOT NULL
    OR EXISTS (SELECT 1 FROM BUT_TOAN_PHAN_BO WHERE chungTu=OLD.id))
BEGIN
    SELECT RAISE(ABORT, 'Giữ nguyên lịch sử đã ghi');
END;

CREATE TRIGGER giu_chung_tu_da_hach_toan
BEFORE UPDATE OF trang_thai,tre,khoanGoc,phieuGoc,doiSoat,loai,so_tien,chieu_dieu_chinh,chenh_lech_thu,
                 giam_chua_thu,nguoi_lap,nguoi_duyet,ngay_hach_toan,ly_do,ly_do_tu_choi ON CHUNG_TU_DIEU_CHINH
WHEN OLD.trang_thai='Đã duyệt' AND (OLD.chieu_dieu_chinh IS NOT NULL OR OLD.chenh_lech_thu IS NOT NULL
    OR EXISTS (SELECT 1 FROM BUT_TOAN_PHAN_BO WHERE chungTu=OLD.id))
BEGIN
    SELECT RAISE(ABORT, 'Chứng từ đã hạch toán; lập chứng từ mới để điều chỉnh');
END;

COMMIT;

-- Ghi nhận số bếp giao trước khi giáo viên xác nhận số thực nhận.
CREATE TABLE GIAO_SUAT_CHO_NHAN (
    bangChot INTEGER PRIMARY KEY REFERENCES CHOT_SUAT(id),
    thuc_giao INTEGER NOT NULL CHECK (thuc_giao >= 0),
    ben_giao INTEGER NOT NULL REFERENCES TAI_KHOAN(id),
    luc_giao TEXT NOT NULL
) STRICT;

-- ---------------------------------------------------------------------------
-- View công bố: phân hệ sở hữu bảng định nghĩa, phân hệ kia chỉ đọc view, không đọc bảng nội bộ
-- (docs/design/so-do-goi.md mục 3). Chỉ đưa ra cột và dòng bên kia cần; mọi view đều chỉ đọc.
-- ---------------------------------------------------------------------------

-- TV1 công bố cho TV2.
CREATE VIEW XEM_TRE AS SELECT id,ma,ho_ten FROM TRE;

CREATE VIEW XEM_LOP AS SELECT id,ma,nhom_tuoi FROM LOP;

CREATE VIEW XEM_LOP_HOAT_DONG AS SELECT lop,tu_ngay,den_ngay FROM HIEU_LUC_LOP WHERE trang_thai='Hoạt động';

-- Chỉ xếp lớp đã duyệt: dòng chờ duyệt hoặc bị từ chối không ra khỏi NV02.
CREATE VIEW XEM_XEP_LOP AS SELECT id,tre,lop,loai,dien_di_hoc,tu_ngay,den_ngay FROM LICH_SU_XEP_LOP
WHERE quyet_dinh='Đã duyệt';

CREATE VIEW XEM_GIAM_HO AS SELECT h.id,h.tre,n.ho_ten,h.quan_he,n.sdt,h.chinh,h.tu_ngay,h.den_ngay
FROM GIAM_HO h JOIN NGUOI_LIEN_HE n ON n.id=h.nguoi;

CREATE VIEW XEM_UY_QUYEN AS SELECT u.id,u.giamHo,h.tre,n.ho_ten,n.quan_he,u.tu_ngay,u.den_ngay,u.luc_hieu_luc,u.luc_thu_hoi
FROM GIAY_UY_QUYEN u JOIN GIAM_HO h ON h.id=u.giamHo JOIN NGUOI_LIEN_HE n ON n.id=u.nguoiNhan;

CREATE VIEW XEM_GIO_TRA AS SELECT n.lop,n.ngay_hoc,h.tra_den FROM NGAY_LOP n JOIN CAU_HINH h ON h.id=n.cauHinh;

CREATE VIEW XEM_CHUYEN_CAN AS SELECT id,tre,ngay_hoc,ket_qua,phien_ghi FROM CHUYEN_CAN_NGAY;

CREATE VIEW XEM_MIEN_GIAM AS SELECT id,tre,muc_tien,ty_le,luc_thu_hoi FROM MIEN_GIAM_TRE;

CREATE VIEW XEM_TAI_KHOAN AS SELECT id,nhanSu FROM TAI_KHOAN;

-- Kế hoạch báo cáo định kỳ đã duyệt: mỗi kỳ, chỉ tiêu, bộ phận, phạm vi lấy phiên danh mục mới nhất phủ đầu kỳ.
CREATE VIEW XEM_KE_HOACH_BAO_CAO AS SELECT id,ma,chi_tieu,bo_phan,pham_vi,ky,han_gui FROM (
    SELECT d.id,d.ma,d.chi_tieu,d.bo_phan,d.pham_vi,d.ky,d.han_gui,
           row_number() OVER (PARTITION BY d.ky,d.chi_tieu,d.bo_phan,d.pham_vi ORDER BY d.phien DESC,d.id DESC) AS thu_tu
    FROM DANH_MUC d WHERE d.loai IN ('Loại báo cáo','Báo cáo') AND d.trang_thai='Đã duyệt'
      AND d.ky IS NOT NULL AND d.chi_tieu IS NOT NULL AND d.bo_phan IS NOT NULL
      AND d.pham_vi IS NOT NULL AND d.han_gui IS NOT NULL AND d.tu_ngay<=d.ky || '-01'
      AND (d.den_ngay IS NULL OR d.ky || '-01'<d.den_ngay)
) WHERE thu_tu=1;

-- TV2 công bố cho TV1.
CREATE VIEW XEM_NHAN_SU AS SELECT id,ma,ho_ten,chuc_danh,sdt,email FROM NHAN_SU;

CREATE VIEW XEM_BAO_NGHI AS SELECT id,tre,tu_ngay,den_ngay,ly_do,luc_huy FROM BAO_NGHI;

CREATE VIEW XEM_PHUONG_AN AS SELECT id,ma,trang_thai FROM PHUONG_AN_PHAN_CONG;
