PRAGMA foreign_keys = ON;
BEGIN;

INSERT INTO NHAN_SU (id, ma, ho_ten, ngay_sinh, loai_giay, so_giay, chuc_danh, loai_nhan_su, hop_dong, ngay_tiep_nhan) VALUES
    (1, 'GV01', 'An', '1993-03-01', 'CCCD', 'NS01', 'Giáo viên', 'Giáo viên', 'Dài hạn', '2025-08-01'),
    (2, 'BG01', 'Lan', '1985-09-10', 'CCCD', 'NS02', 'Hiệu trưởng', 'Quản lý', 'Dài hạn', '2025-08-01'),
    (3, 'GV02', 'Hà', '1992-02-04', 'CCCD', 'NS03', 'Giáo viên', 'Giáo viên', 'Dài hạn', '2025-08-01'),
    (4, 'GV03', 'Mai', '1995-02-04', 'CCCD', 'NS04', 'Giáo viên', 'Giáo viên', 'Dài hạn', '2025-08-01'),
    (5, 'KT01', 'Minh', '1991-02-04', 'CCCD', 'NS05', 'Kế toán', 'Nhân viên', 'Dài hạn', '2025-08-01'),
    (6, 'BE01', 'Thu', '1990-02-04', 'CCCD', 'NS06', 'Bếp trưởng', 'Nhân viên', 'Dài hạn', '2025-08-01');

INSERT INTO LOP (id, ma, nam_hoc, nhom_tuoi) VALUES
    (1, 'A', '2026-2027', '4-5 tuổi'),
    (2, 'B', '2026-2027', '4-5 tuổi'),
    (3, 'Mầm', '2025-2026', '3-4 tuổi');

-- '!chua-dat' là giá trị khóa: chưa đặt mật khẩu, backend sẽ ghi chuỗi băm khi lập trình.
INSERT INTO TAI_KHOAN (id, nhanSu, ten_dang_nhap, mat_khau_bam, trang_thai) VALUES
    (1, 1, 'gv.an', '!chua-dat', 'Hoạt động'),
    (2, 2, 'bgh.lan', '!chua-dat', 'Hoạt động'),
    (3, 3, 'gv.ha', '!chua-dat', 'Hoạt động'),
    (4, 4, 'gv.mai', '!chua-dat', 'Hoạt động'),
    (5, 5, 'kt.minh', '!chua-dat', 'Hoạt động'),
    (6, 6, 'bep.thu', '!chua-dat', 'Hoạt động');

INSERT INTO QUYEN (id, ma, he_thong_con, thao_tac) VALUES
    (1, 'GN', 'Đưa đón', 'Ghi lượt'),
    (2, 'DUYET', 'Điều hành', 'Duyệt ngoại lệ');

INSERT INTO CAP_QUYEN (id, taiKhoan, quyen, lop, vai_tro, pham_vi, tu_luc, den_luc, nguoi_cap, luc_thu_hoi) VALUES
    (1, 1, 1, 1, 'Giáo viên', 'A', '2026-09-01', NULL, 2, NULL),
    (2, 2, 2, NULL, 'Ban giám hiệu', 'Toàn trường', '2026-08-01', NULL, 2, NULL);

INSERT INTO NHAT_KY_TAI_KHOAN (id, taiKhoan, thao_tac, luc_ghi, nguoi_thuc_hien, ly_do) VALUES
    (1, 1, 'Mở', '2026-09-01', 2, 'Bắt đầu năm học');

INSERT INTO DANH_MUC (id, loai, ma, phien, gia_tri, tu_ngay, den_ngay, trang_thai, chi_tieu, bo_phan, pham_vi, ky, han_gui) VALUES
    (1, 'Biểu phí', 'HP', 1, '3700000', '2026-09-01', NULL, 'Đã duyệt', NULL, NULL, NULL, NULL, NULL),
    (2, 'Báo cáo', 'SS', 1, 'Sĩ số cuối tháng', '2026-09-01', NULL, 'Đã duyệt', 'SS', 'Giáo vụ', 'B', '2026-10', '2026-11-02'),
    (3, 'Miễn giảm', 'MG-CS', 1, 'Con chính sách giảm 50% học phí', '2026-09-01', NULL, 'Đã duyệt', NULL, NULL, NULL, NULL, NULL),
    (4, 'Biểu phí', 'TA', 1, '30000', '2026-09-01', NULL, 'Đã duyệt', NULL, NULL, NULL, NULL, NULL),
    (5, 'Năm học', '2026-2027', 1, '2026–2027', '2026-08-01', '2027-08-01', 'Đã duyệt', NULL, NULL, NULL, NULL, NULL),
    (6, 'Năm học', '2025-2026', 1, '2025–2026', '2025-08-01', '2026-08-01', 'Đã duyệt', NULL, NULL, NULL, NULL, NULL),
    (7, 'Nhóm tuổi', '4-5 tuổi', 1, '30', '2025-08-01', NULL, 'Đã duyệt', NULL, NULL, NULL, NULL, NULL),
    (8, 'Nhóm tuổi', '3-4 tuổi', 1, '25', '2025-08-01', NULL, 'Đã duyệt', NULL, NULL, NULL, NULL, NULL),
    (9, 'Nhóm tuổi', 'Nhà trẻ', 1, '20', '2025-08-01', NULL, 'Đã duyệt', NULL, NULL, NULL, NULL, NULL),
    (10, 'Nhóm tuổi', '5-6 tuổi', 1, '35', '2025-08-01', NULL, 'Đã duyệt', NULL, NULL, NULL, NULL, NULL);

UPDATE LOP SET namHoc=(SELECT id FROM DANH_MUC WHERE loai='Năm học' AND ma=LOP.nam_hoc),
               nhomTuoi=(SELECT id FROM DANH_MUC WHERE loai='Nhóm tuổi' AND ma=LOP.nhom_tuoi);

INSERT INTO CAU_HINH (id, phien, don_tu, don_den, tra_tu, tra_den, ban_giao, khoa_ngay, chot_sang, chot_trua, chot_xe, nguon_sang, nguon_trua, nguon_xe, dinh_muc_sang, dinh_muc_trua, dinh_muc_xe, tu_ngay, den_ngay, nguoi_duyet) VALUES
    (1, 1, '07:00', '08:30', '16:00', '17:30', '08:30', '09:00', '07:45', '09:15', '14:00', 'Có mặt tại mốc chốt', 'Bản bàn giao', 'Bản bàn giao', '1 suất sáng chuẩn', '1 suất trưa chuẩn', '1 suất xế chuẩn', '2026-09-01', NULL, 2);

INSERT INTO HIEU_LUC_LOP (id, lop, chi_tieu, trang_thai, tu_ngay, den_ngay, quyet_dinh) VALUES
    (1, 1, 25, 'Hoạt động', '2026-08-01', NULL, 'QĐ01'),
    (2, 2, 25, 'Hoạt động', '2026-08-01', NULL, 'QĐ01'),
    (3, 3, 20, 'Hoạt động', '2025-09-01', '2026-06-30', 'QĐ năm trước');

INSERT INTO VAN_BANG (id, nhanSu, loai, so_hieu, ngay_cap, han_dung, doi_chieu) VALUES
    (1, 1, 'Sư phạm mầm non', 'SP01', '2016-06-01', NULL, 'Đã đối chiếu');

INSERT INTO BIEN_DONG_NHAN_SU (id, nhanSu, trang_thai, dung_lop, day_thay, tu_ngay, den_ngay, can_cu, nguoi_xac_nhan) VALUES
    (1, 1, 'Đang làm', 1, 1, '2025-08-01', NULL, 'Hồ sơ nhân sự', 2),
    (2, 3, 'Đang làm', 1, 1, '2025-08-01', NULL, 'Hồ sơ nhân sự', 2),
    (3, 4, 'Đang làm', 1, 1, '2025-08-01', NULL, 'Hồ sơ nhân sự', 2);

INSERT INTO TRE (id, ma, ho_ten, ngay_sinh, dinh_danh) VALUES
    (1, 'T01', 'Bảo An', '2022-03-12', NULL),
    (2, 'T02', 'Minh Anh', '2022-07-10', NULL);

INSERT INTO DOT_TIEP_NHAN (id, tre, ma, kenh, ngay_dang_ky, doi_chieu, ngay_du_kien, trang_thai, ly_do, nguoi_duyet, luc_duyet) VALUES
    (1, 1, 'TN01', 'Trực tiếp', '2026-04-01', 'Trẻ mới', '2026-04-06', 'Đã duyệt', NULL, 2, '2026-04-02'),
    (2, 1, 'TN02', 'Trực tuyến', '2026-08-25', 'Trùng mã T01 đã nghỉ', '2026-09-01', 'Đã duyệt', 'Tái nhập', 2, '2026-08-26'),
    (3, 2, 'TN03', 'Trực tiếp', '2026-08-25', 'Trẻ mới', '2026-09-01', 'Đã duyệt', NULL, 2, '2026-08-26');

INSERT INTO GIAY_TO_TIEP_NHAN (id, dot, loai, moc_nop, doi_chieu, hen_bo_sung, ngay_nhan) VALUES
    (1, 1, 'Khai sinh', '2026-04-06', 'Đã đối chiếu', NULL, '2026-04-01'),
    (2, 2, 'Phiếu tái nhập', '2026-09-01', 'Đã đối chiếu', NULL, '2026-08-25'),
    (3, 3, 'Khai sinh', '2026-09-01', 'Đã đối chiếu', NULL, '2026-08-25');

INSERT INTO LICH_SU_HO_SO (id, tre, doi_tuong, khoa_ban_ghi, truong, gia_tri_truoc, gia_tri_de_nghi, can_cu, nguoi_de_nghi, nguoi_thuc_hien, nguoi_duyet, luc_de_nghi, luc_thuc_hien, luc_duyet, ket_qua, ly_do) VALUES
    (1, 1, 'TRE', 1, 'ho_ten', 'Bao An', 'Bảo An', 'Khai sinh', 1, 1, 2, '2026-09-02', '2026-09-03', '2026-09-03', 'Đã duyệt', 'Khớp bản chính'),
    (2, 1, 'TRE', 1, 'ngay_sinh', '2022-03-12', '2022-03-21', 'Đề nghị miệng', 1, NULL, 2, '2026-09-04', NULL, '2026-09-05', 'Từ chối', 'Thiếu căn cứ');

INSERT INTO NGUOI_LIEN_HE (id, ho_ten, quan_he, sdt, dinh_danh) VALUES
    (1, 'Linh', 'Mẹ', '0900000001', 'DEMO01'),
    (2, 'Vân', 'Dì', '0900000002', 'DEMO02'),
    (3, 'Hải', 'Cậu', '0900000003', 'DEMO03');

INSERT INTO GIAM_HO (id, tre, nguoi, quan_he, chinh, tu_ngay, den_ngay) VALUES
    (1, 1, 1, 'Mẹ', 1, '2026-04-01', NULL);

INSERT INTO GIAY_UY_QUYEN (id, giamHo, nguoiNhan, so_giay, tu_ngay, den_ngay, luc_thu_hoi, can_cu) VALUES
    -- Giấy ghi đến hết 12/10/2026, lưu den_ngay = 13/10 (QT-HS-05).
    (1, 1, 2, 'UQ01', '2026-09-01', '2026-10-13', NULL, 'Giấy ký bởi mẹ');

INSERT INTO LUU_Y (id, tre, noi_dung, can_cu, tu_ngay, den_ngay, trang_thai) VALUES
    (1, 1, 'Dị ứng tôm', 'Phiếu phụ huynh', '2026-09-01', NULL, 'Đã xác nhận');

INSERT INTO LICH_SU_XEP_LOP (id, tre, lop, loai, dien_di_hoc, tu_ngay, den_ngay, luc_ghi, ly_do, quyet_dinh) VALUES
    (1, 1, NULL, 'Nghỉ học', 0, '2026-06-01', '2026-09-01', '2026-05-30', 'Gia đình chuyển nhà', 'Đã duyệt'),
    (2, 1, 1, 'Tái nhập', 1, '2026-09-01', NULL, '2026-08-28', 'Quay lại trường', 'Đã duyệt'),
    (3, 2, 1, 'Xếp mới', 1, '2026-09-01', '2026-11-01', '2026-08-28', 'Nhập học', 'Đã duyệt'),
    (4, 2, NULL, 'Thôi học', 0, '2026-11-01', NULL, '2026-11-01', 'Gia đình xin thôi', 'Đã duyệt'),
    (6, 1, 3, 'Xếp mới', 1, '2026-04-06', '2026-06-01', '2026-04-03', 'Đợt đầu', 'Đã duyệt');

INSERT INTO DON_NGHI (id, nhanSu, tu_ngay, den_ngay, ly_do, quyet_dinh) VALUES
    -- Nghỉ đúng ngày 16/10: cuối mở, lưu đến 17/10.
    (1, 3, '2026-10-16', '2026-10-17', 'Nghỉ phép', 'Đã duyệt');

INSERT INTO PHUONG_AN_PHAN_CONG (id, ma, nam_hoc, ngay_hieu_luc, trang_thai, nguoi_lap, luc_trinh, canh_bao, ly_do, nguoi_quyet_dinh, luc_quyet_dinh, y_kien) VALUES
    (1, 'PA01', '2026-2027', '2026-09-01', 'Đã duyệt', 1, '2026-08-27', NULL, NULL, 2, '2026-08-28', NULL),
    (2, 'PA02', '2026-2027', '2026-10-15', 'Chờ duyệt', 1, '2026-10-12', NULL, NULL, NULL, NULL, NULL);

INSERT INTO PHAN_CONG (id, lop, giaoVien, phuongAn, thayCho, thayThe, donNghi, bienDong, vai_tro, ca, bat_dau, ket_thuc, tu_ngay, den_ngay, nguoi_lap, nguoi_duyet, trang_thai) VALUES
    (1, 1, 1, 1, NULL, NULL, NULL, NULL, 'Chủ nhiệm', 'Ngày', '07:00', '17:30', '2026-09-01', NULL, NULL, NULL, NULL),
    (2, 1, 3, 2, NULL, 1, NULL, NULL, 'Chủ nhiệm', 'Ngày', '07:00', '17:30', '2026-10-15', NULL, NULL, NULL, NULL),
    (3, 2, 1, 2, NULL, NULL, NULL, NULL, 'Chủ nhiệm', 'Ngày', '07:00', '17:30', '2026-10-15', NULL, NULL, NULL, NULL),
    (4, 1, 4, NULL, 2, NULL, 1, NULL, 'Dạy thay', 'Ngày', '07:00', '17:30', '2026-10-16', '2026-10-17', 1, 2, 'Đã duyệt');

-- Chốt tất cả dòng của PA02 và đóng dòng bị thay trong cùng giao dịch.
UPDATE PHUONG_AN_PHAN_CONG SET trang_thai='Đã duyệt', nguoi_quyet_dinh=2,
    luc_quyet_dinh='2026-10-14' WHERE id=2;

INSERT INTO BAO_NGHI (id, tre, tu_ngay, den_ngay, ly_do, luc_tiep_nhan, kenh, nguoi_bao, nguoi_ghi) VALUES
    -- Nghỉ 12/10 và 13/10: cuối mở, lưu đến 14/10.
    (1, 2, '2026-10-12', '2026-10-14', 'Về quê', '2026-10-11 18:30', 'Điện thoại', 'Mẹ Minh Anh', 1);

INSERT INTO LUOT_GIAO_NHAN (id, xepLop, nguoi, giamHo, uyQuyen, yeuCau, nguoiGhi, loai, luc_thuc_te, luc_ghi, trang_thai, ghi_chu, nguoi_huy, luc_huy, ly_do_huy, nguoi_duyet_huy, luc_duyet_huy) VALUES
    (1, 2, 1, 1, NULL, NULL, 1, 'Đón', '2026-10-12 07:40', '2026-10-12 07:41', 'Hợp lệ', 'Mẹ giao trẻ', NULL, NULL, NULL, NULL, NULL),
    (2, 2, 2, NULL, 1, NULL, 1, 'Trả', '2026-10-12 16:10', '2026-10-12 16:11', 'Hợp lệ', 'Giấy UQ01 còn hiệu lực', NULL, NULL, NULL, NULL, NULL),
    (3, 2, 1, 1, NULL, NULL, 1, 'Đón', '2026-10-13 08:31', '2026-10-13 08:32', 'Đã hủy', 'Sai giờ nhập', 1, '2026-10-13 09:02', 'Đối chiếu sổ trực', NULL, NULL),
    (4, 2, 1, 1, NULL, NULL, 1, 'Đón', '2026-10-13 08:29', '2026-10-13 09:03', 'Hợp lệ', 'Sổ trực có chữ ký', NULL, NULL, NULL, NULL, NULL);

-- Nhận trẻ hộ đột xuất: danh tính người nhận lưu trên yêu cầu (D9), không ghi vào NGUOI_LIEN_HE.
INSERT INTO YEU_CAU_NHAN_HO (id, luotDon, nguoiLap, ho_ten, quan_he, sdt, cccd, kenh_xac_nhan, luc_xac_nhan, noi_dung_xac_nhan, ket_qua_doi_chieu, nguoi_xac_minh, luc_xac_minh, trang_thai, ma_duyet, nguoi_duyet, luc_duyet, ly_do) VALUES
    (1, 4, 1, 'Hải', 'Cậu', '0900000003', 'DEMO03', 'Điện thoại', '2026-10-13 16:05', 'Mẹ xác nhận cậu Hải nhận trẻ hộ', 'Khớp CCCD', 1, '2026-10-13 16:10', 'Đã duyệt', 'NH-2026-10-13-01', 2, '2026-10-13 16:18', 'Mẹ ủy quyền riêng cho lần trả này');

INSERT INTO LUOT_GIAO_NHAN (id, xepLop, nguoi, giamHo, uyQuyen, yeuCau, nguoiGhi, loai, luc_thuc_te, luc_ghi, trang_thai, ghi_chu, nguoi_huy, luc_huy, ly_do_huy, nguoi_duyet_huy, luc_duyet_huy) VALUES
    (5, 2, NULL, NULL, NULL, 1, 1, 'Trả', '2026-10-13 16:20', '2026-10-13 16:20', 'Hợp lệ', 'Theo yêu cầu NH-2026-10-13-01', NULL, NULL, NULL, NULL, NULL);

INSERT INTO NGAY_LOP (id, lop, cauHinh, ngay_hoc, luc_ban_giao, trang_thai, luc_khoa_ngay, luc_khoa_ky) VALUES
    (1, 1, 1, '2026-10-12', '2026-10-12 08:30', 'Khóa ngày', '2026-10-12 09:00', NULL),
    (2, 1, 1, '2026-10-13', '2026-10-13 08:30', 'Khóa ngày', '2026-10-13 09:00', NULL);

INSERT INTO CHUYEN_CAN_NGAY (id, ngayLop, xepLop, luotDon, baoNghi, tre, ngay_hoc, ket_qua, den_muon, co_mat_moc_sang, ban_giao, phien) VALUES
    (1, 1, 2, 1, NULL, 1, '2026-10-12', 'Có mặt', 0, 1, 'Có mặt', 1),
    (2, 1, 3, NULL, 1, 2, '2026-10-12', 'Vắng có phép', 0, 0, 'Báo nghỉ', 1),
    (3, 2, 2, 4, NULL, 1, '2026-10-13', 'Có mặt', 0, 0, 'Chưa ghi nhận', 2),
    (4, 2, 3, NULL, 1, 2, '2026-10-13', 'Vắng có phép', 0, 0, 'Báo nghỉ', 1);

INSERT INTO DE_NGHI_DIEU_CHINH (id, chuyenCan, luotCanCu, truoc, sau, ly_do, chung_cu, nguoi_de_nghi, nguoi_duyet, luc_de_nghi, luc_duyet, trang_thai) VALUES
    (1, 3, 4, 'Có mặt, đến muộn', 'Có mặt, đúng giờ', 'Sửa giờ đến', 'Sổ trực 08:29', 1, 2, '2026-10-13 09:05', '2026-10-13 09:10', 'Đã duyệt');

INSERT INTO THUC_DON (id, tuan, phien, trang_thai, luc_duyet, luc_thong_bao) VALUES
    (1, '2026-10-12', 1, 'Đã duyệt', '2026-10-08 14:00', '2026-10-08 16:00');

INSERT INTO BUA_AN (id, thucDon, ngay, bua, mon) VALUES
    (1, 1, '2026-10-12', 'Trưa', 'Cơm thịt gà');

INSERT INTO PHAN_HOI_BUA_AN (id, tre, bua, noi_dung, gio_ve, nguoi_ghi, luc_ghi, luc_thay_the) VALUES
    (1, 1, 1, 'Xin về trước bữa trưa', '10:45', 1, '2026-10-09 15:00', '2026-10-12 09:45');

INSERT INTO CHOT_SUAT (id, bua, ngayLop, luc_chot, nguoi_chot, so_ban_dau, trang_thai) VALUES
    (1, 1, 1, '2026-10-12 09:15', 1, 0, 'Đã bàn giao');

INSERT INTO CHI_TIET_SUAT (id, bangChot, chuyenCan, phanHoi, co_suat, ly_do_loai) VALUES
    (1, 1, 1, 1, 0, 'Về trước bữa'),
    (2, 1, 2, NULL, 0, 'Vắng có phép');

INSERT INTO DIEU_CHINH_SUAT (id, bangChot, chiTiet, chieu, so_de_nghi, so_xac_nhan, ly_do, luc_phat_sinh, nguoi_de_nghi, xac_nhan_bep, luc_xac_nhan, trang_thai) VALUES
    (1, 1, 1, 'Tăng', 1, 1, 'Mẹ báo hủy về sớm, thực đơn phù hợp', '2026-10-12 09:45', 1, 6, '2026-10-12 09:50', 'Đã xác nhận');

INSERT INTO PHIEU_GIAO_NHAN_SUAT (id, bangChot, can_giao, thuc_giao, thuc_nhan, ly_do_lech, ben_giao, ben_nhan, trang_thai) VALUES
    (1, 1, 1, 1, 1, NULL, 6, 1, 'Khớp');

INSERT INTO KY_THU (id, ma, tu_ngay, den_ngay, han_nop) VALUES
    (1, '2026-10', '2026-10-01', '2026-11-01', '2026-10-10'),
    (2, '2026-11', '2026-11-01', '2026-12-01', '2026-11-10');

INSERT INTO BANG_PHAI_THU (id, ky, tre, trang_thai, luc_phat_hanh) VALUES
    (1, 1, 1, 'Đã duyệt', '2026-10-01'),
    (2, 1, 2, 'Đã duyệt', '2026-10-01'),
    (3, 2, 1, 'Đã duyệt', '2026-11-01');

INSERT INTO DOI_SOAT_TIEN_AN (id, tre, kyGoc, ngay_du_kien, tien_tam_thu, ngay_co_mat, tien_quyet_toan, trang_thai, ly_do, lan_tinh) VALUES
    (1, 1, 1, 0, 0, 2, 60000, 'Đã đối soát', 'Hai ngày có mặt đã khóa', 1);

INSERT INTO CAN_CU_NGAY (id, doiSoat, chuyenCan, phien_nguon, gia_tri, don_gia) VALUES
    (1, 1, 1, 1, 'Có mặt', 30000),
    (2, 1, 3, 2, 'Có mặt', 30000);

-- Đơn miễn giảm của T01 từ kỳ 2026-12 đang chờ duyệt nên chưa sinh dòng miễn giảm nào.
INSERT INTO MIEN_GIAM_TRE (id, tre, loai, muc_tien, ty_le, khoan_ap_dung, can_cu, tu_ky, den_ky, nguoi_lap, nguoi_duyet, luc_duyet, trang_thai) VALUES
    (1, 1, 3, NULL, 50, 'Học phí', 'Đơn đề nghị và giấy xác nhận chính sách', '2026-12', NULL, 5, NULL, NULL, 'Chờ duyệt');

INSERT INTO KHOAN_PHAI_THU (id, bang, kyGoc, bieuPhi, doiSoat, mienGiam, khoanApDung, loai, so_luong, don_gia, so_tien) VALUES
    (1, 1, 1, 1, NULL, NULL, NULL, 'Học phí', 1, 3700000, 3700000),
    (2, 2, 1, 1, NULL, NULL, NULL, 'Học phí', 1, 3700000, 3700000),
    (3, 3, 2, 1, NULL, NULL, NULL, 'Học phí', 1, 3700000, 3700000),
    (4, 3, 1, NULL, 1, NULL, NULL, 'Quyết toán tiền ăn', 2, 30000, 60000);

INSERT INTO PHIEU_THU (id, tre, so_bien_lai, ngay_thu, so_tien, phuong_thuc, nguoi_thu, trang_thai) VALUES
    (1, 1, 'BL01', '2026-10-05', 4000000, 'Chuyển khoản', 5, 'Đã phát hành'),
    (2, 2, 'BL02', '2026-10-06', 4000000, 'Tiền mặt', 5, 'Đã phát hành');

INSERT INTO PHAN_BO_THANH_TOAN (id, phieu, khoan, so_tien, luc_ghi) VALUES
    (1, 1, 1, 3700000, '2026-10-05'),
    (2, 2, 2, 3700000, '2026-10-06');

INSERT INTO SO_DU_CO (id, phieuNguon, so_tien) VALUES
    (1, 1, 300000),
    (2, 2, 300000);

INSERT INTO CHUNG_TU_DIEU_CHINH (id, tre, khoanGoc, phieuGoc, doiSoat, loai, so_tien, ly_do, nguoi_lap, nguoi_duyet, ngay_hach_toan, trang_thai, ly_do_tu_choi) VALUES
    (1, 2, NULL, 2, NULL, 'Hoàn số dư có', 300000, 'Thôi học, hoàn tiền chưa phân bổ', 5, 2, '2026-11-02', 'Đã duyệt', NULL);

INSERT INTO SU_DUNG_SO_DU_CO (id, soDu, khoanDich, chungTu, loai, so_tien, luc_hach_toan) VALUES
    (1, 1, 3, NULL, 'Cấn trừ', 300000, '2026-11-01'),
    (2, 2, NULL, 1, 'Hoàn', 300000, '2026-11-02');

INSERT INTO BAO_CAO (id, ma, hinh_thuc, loai, ky, bo_phan, pham_vi) VALUES
    (1, 'BC01', 'Định kỳ', 'SS', '2026-10', 'Giáo vụ', 'B'),
    (2, 'BC02', 'Đột xuất', 'SS', '2026-10', 'Giáo vụ', 'B'),
    (3, 'BC03', 'Đột xuất', 'SS', '2026-10', 'Giáo vụ', 'B');

INSERT INTO PHIEN_BAN_BAO_CAO (id, baoCao, nguoiLap, so_phien, trang_thai, luc_gui, luc_duyet, tre_han, ghi_chu, ghi_chu_nhap, tep) VALUES
    (1, 1, 1, 1, 'Đã duyệt', '2026-11-01 08:00', '2026-11-01 10:00', 0, 'Chốt tháng 10', NULL, NULL),
    (2, 2, 1, 1, 'Nháp', NULL, NULL, 0, 'Kiểm tra phòng học', NULL, NULL),
    (3, 3, 1, 1, 'Nháp', NULL, NULL, 0, 'Rà soát nhân lực', NULL, NULL);

INSERT INTO ANH_CHUP (id, phien, chi_tieu, chieu, gia_tri, ghi_chu)
SELECT 1,1,'SS','B',COUNT(*),'Cuối tháng 10'
FROM LICH_SU_XEP_LOP WHERE lop=2 AND dien_di_hoc=1 AND quyet_dinh='Đã duyệt'
AND tu_ngay <= '2026-10-31' AND (den_ngay IS NULL OR den_ngay > '2026-10-31');

INSERT INTO NGUON_ANH_CHUP (id, dong, kho, loai_nguon, ky, pham_vi, dieu_kien, khoa_nguon, phien_nguon) VALUES
    (1, 1, 'D3', 'LICH_SU_XEP_LOP', '2026-10', 'B', 'Đang học tại ngày 2026-10-31', NULL, NULL);

INSERT INTO PHAN_HOI_DUYET (id, phien, nguoiDuyet, quyet_dinh, noi_dung, luc_ghi) VALUES
    (1, 1, 2, 'Đã duyệt', 'Đủ căn cứ lúc gửi', '2026-11-01 10:00');

-- Ghi nhận chuyển lớp ngày 03/11, hiệu lực hồi tố ngày 20/10.
-- Rút ngắn khoảng cũ tăng phien_ghi của dòng 2; khoảng mới có phien_ghi 1. 10.0 chạy lại điều kiện lọc.
UPDATE LICH_SU_XEP_LOP SET den_ngay='2026-10-20' WHERE id=2;
INSERT INTO LICH_SU_XEP_LOP (id, tre, lop, loai, dien_di_hoc, tu_ngay, den_ngay, luc_ghi, ly_do, quyet_dinh) VALUES
 (5,1,2,'Chuyển lớp',1,'2026-10-20',NULL,'2026-11-03','Bổ sung quyết định chuyển lớp','Đã duyệt');
-- So sánh lại chỉ tiêu theo điều kiện lọc đã lưu, kể cả khi ảnh cũ không có dẫn chứng.
UPDATE PHIEN_BAN_BAO_CAO AS v SET trang_thai='Cần cập nhật'
WHERE trang_thai='Đã duyệt' AND EXISTS (
    SELECT 1 FROM ANH_CHUP a JOIN NGUON_ANH_CHUP n ON n.dong=a.id
    JOIN LOP l ON l.ma=n.pham_vi
    WHERE a.phien=v.id AND a.chi_tieu='SS' AND n.khoa_nguon IS NULL
      AND n.loai_nguon='LICH_SU_XEP_LOP' AND a.gia_tri <> (
        SELECT COUNT(*) FROM LICH_SU_XEP_LOP x WHERE x.lop=l.id
        AND x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt'
        AND x.tu_ngay < date(n.ky||'-01','+1 month')
        AND (x.den_ngay IS NULL OR x.den_ngay >= date(n.ky||'-01','+1 month'))
      )
);
INSERT INTO PHIEN_BAN_BAO_CAO VALUES
 (4,1,1,2,'Đã gửi','2026-11-04 08:00',NULL,1,'Gửi lại sau chuyển lớp hồi tố',NULL,NULL);
INSERT INTO ANH_CHUP
 SELECT 2,4,'SS','B',COUNT(*),'Cuối tháng 10 sau hồi tố' FROM LICH_SU_XEP_LOP
 WHERE lop=2 AND dien_di_hoc=1 AND quyet_dinh='Đã duyệt'
 AND tu_ngay <= '2026-10-31' AND (den_ngay IS NULL OR den_ngay > '2026-10-31');
INSERT INTO NGUON_ANH_CHUP (id, dong, kho, loai_nguon, ky, pham_vi, dieu_kien, khoa_nguon, phien_nguon) VALUES
 (2,2,'D3','LICH_SU_XEP_LOP','2026-10','B','Đang học tại ngày 2026-10-31',NULL,NULL),
 (3,2,'D3','LICH_SU_XEP_LOP','2026-10','B','Khoảng mới của T01',5,(SELECT phien_ghi FROM LICH_SU_XEP_LOP WHERE id=5));
-- Tài khoản và quyền chuyên trách cho prototype.
INSERT INTO NHAN_SU (id, ma, ho_ten, ngay_sinh, loai_giay, so_giay, chuc_danh, loai_nhan_su, hop_dong, ngay_tiep_nhan) VALUES (7, 'VP01', 'Ngọc', '1991-05-12', 'CCCD', 'NS07', 'Văn phòng', 'Nhân viên', 'Dài hạn', '2025-08-01');
INSERT INTO NHAN_SU (id, ma, ho_ten, ngay_sinh, loai_giay, so_giay, chuc_danh, loai_nhan_su, hop_dong, ngay_tiep_nhan) VALUES (8, 'BG02', 'Hương', '1988-02-10', 'CCCD', 'NS08', 'Phó hiệu trưởng chuyên môn', 'Quản lý', 'Dài hạn', '2025-08-01');
INSERT INTO TAI_KHOAN (id, nhanSu, ten_dang_nhap, mat_khau_bam, trang_thai) VALUES (7, 7, 'vp.ngoc', '!chua-dat', 'Hoạt động');
INSERT INTO TAI_KHOAN (id, nhanSu, ten_dang_nhap, mat_khau_bam, trang_thai) VALUES (8, 8, 'bgh.huong', '!chua-dat', 'Hoạt động');
INSERT INTO QUYEN (id, ma, he_thong_con, thao_tac) VALUES (3, 'TRUC_NV08', 'Đón trả', 'Trực NV08');
INSERT INTO QUYEN (id, ma, he_thong_con, thao_tac) VALUES (4, 'DOI_CHIEU_CCCD', 'Đón trả', 'Đối chiếu CCCD');
INSERT INTO QUYEN (id, ma, he_thong_con, thao_tac) VALUES (5, 'DUYET_HUY_TRA', 'Đón trả', 'Duyệt hủy lượt trả');
INSERT INTO QUYEN (id, ma, he_thong_con, thao_tac) VALUES (6, 'DUYET_CHUYEN_CAN', 'Chuyên cần', 'Duyệt điều chỉnh chuyên cần');
INSERT INTO QUYEN (id, ma, he_thong_con, thao_tac) VALUES (7, 'DUYET_THUC_DON', 'Thực đơn', 'Duyệt thực đơn');
INSERT INTO CAP_QUYEN (id, taiKhoan, quyen, lop, vai_tro, pham_vi, tu_luc, den_luc, nguoi_cap, luc_thu_hoi) VALUES (3, 4, 3, 1, 'Nhân sự trực', 'A', '2026-10-01', NULL, 2, NULL);
INSERT INTO CAP_QUYEN (id, taiKhoan, quyen, lop, vai_tro, pham_vi, tu_luc, den_luc, nguoi_cap, luc_thu_hoi) VALUES (4, 4, 4, 1, 'Nhân sự trực', 'A', '2026-10-01', NULL, 2, NULL);
INSERT INTO CAP_QUYEN (id, taiKhoan, quyen, lop, vai_tro, pham_vi, tu_luc, den_luc, nguoi_cap, luc_thu_hoi) VALUES (5, 1, 4, 1, 'Giáo viên', 'A', '2026-10-01', NULL, 2, NULL);
INSERT INTO CAP_QUYEN (id, taiKhoan, quyen, lop, vai_tro, pham_vi, tu_luc, den_luc, nguoi_cap, luc_thu_hoi) VALUES (6, 7, 2, 1, 'Duyệt nhận trẻ hộ', 'A', '2026-10-01', NULL, 2, NULL);
INSERT INTO CAP_QUYEN (id, taiKhoan, quyen, lop, vai_tro, pham_vi, tu_luc, den_luc, nguoi_cap, luc_thu_hoi) VALUES (7, 7, 5, 1, 'Duyệt hủy lượt trả', 'A', '2026-10-01', NULL, 2, NULL);
INSERT INTO CAP_QUYEN (id, taiKhoan, quyen, lop, vai_tro, pham_vi, tu_luc, den_luc, nguoi_cap, luc_thu_hoi) VALUES (8, 3, 6, 1, 'Duyệt chuyên cần', 'A', '2026-10-01', NULL, 2, NULL);
INSERT INTO CAP_QUYEN (id, taiKhoan, quyen, lop, vai_tro, pham_vi, tu_luc, den_luc, nguoi_cap, luc_thu_hoi) VALUES (9, 8, 7, NULL, 'Duyệt thực đơn', 'Toàn trường', '2026-10-01', NULL, 2, NULL);

UPDATE PHIEN_BAN_BAO_CAO SET nguoiLap=7
WHERE nguoiLap=1 AND baoCao IN (SELECT id FROM BAO_CAO WHERE ma IN ('BC01','BC02','BC03'));

COMMIT;
