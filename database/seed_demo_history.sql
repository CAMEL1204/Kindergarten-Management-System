-- Dữ liệu mẫu trọn tháng 9/2026 của lớp C, chạy một lần khi dựng CSDL demo mới (sau seed_demo_rosters.sql).
-- Số liệu tính tay để đối chứng: docs/testing/doi-chung-bao-cao.md. Đổi dữ liệu ở đây thì tính lại bảng đó.
BEGIN IMMEDIATE;

-- Nghỉ Quốc khánh 01–02/9 nên tháng 9/2026 có 20 ngày học. den_ngay là ngày đầu tiên đi học lại.
INSERT INTO DANH_MUC (loai, ma, gia_tri, tu_ngay, den_ngay, trang_thai) VALUES
    ('Lịch nghỉ', 'QK-2026', 'Nghỉ lễ Quốc khánh', '2026-09-01', '2026-09-03', 'Đã duyệt');

CREATE TEMP TABLE thang_9 AS
WITH RECURSIVE days(ngay) AS (
    VALUES ('2026-09-03') UNION ALL SELECT date(ngay, '+1 day') FROM days WHERE ngay<'2026-09-30'
)
SELECT ngay FROM days WHERE strftime('%w', ngay) NOT IN ('0', '6');

-- Sáu trẻ lớp C: giờ đón thường ngày, căn cứ xếp lớp và giám hộ.
CREATE TEMP TABLE tre_c AS
SELECT t.id AS tre, t.ma, x.id AS xepLop, x.lop, h.id AS giamHo, h.nguoi,
       '07:' || substr('0' || (20 + 5 * (CAST(substr(t.ma, -2) AS INTEGER) - 19)), -2) AS gio_don
FROM TRE t JOIN LICH_SU_XEP_LOP x ON x.tre=t.id JOIN LOP l ON l.id=x.lop AND l.ma='C'
JOIN GIAM_HO h ON h.tre=t.id AND h.chinh=1
WHERE t.ma BETWEEN 'DEMO-HS-19' AND 'DEMO-HS-24';

-- Chín lượt vắng: HS-20 hai ngày, HS-21 một ngày không phép, HS-22 năm ngày, HS-24 một ngày.
CREATE TEMP TABLE vang (ma TEXT, tu_ngay TEXT, den_ngay TEXT, ly_do TEXT, co_phep INTEGER);
INSERT INTO vang VALUES
    ('DEMO-HS-20', '2026-09-08', '2026-09-10', 'Về quê có việc gia đình', 1),
    ('DEMO-HS-21', '2026-09-15', '2026-09-16', NULL, 0),
    ('DEMO-HS-22', '2026-09-21', '2026-09-26', 'Sốt, nghỉ theo dõi tại nhà', 1),
    ('DEMO-HS-24', '2026-09-30', '2026-10-01', 'Đi khám sức khỏe', 1);

INSERT INTO BAO_NGHI (tre, tu_ngay, den_ngay, ly_do, luc_tiep_nhan, kenh, nguoi_bao, nguoi_ghi)
SELECT c.tre, v.tu_ngay, v.den_ngay, v.ly_do, date(v.tu_ngay, '-1 day') || ' 18:00', 'Điện thoại', 'Mẹ', 4
FROM vang v JOIN tre_c c ON c.ma=v.ma WHERE v.co_phep=1;

CREATE TEMP TABLE di_hoc AS
SELECT c.*, d.ngay,
       -- HS-23 đến muộn hai ngày 10/9 và 17/9, trước giờ khóa ngày 09:00.
       CASE WHEN c.ma='DEMO-HS-23' AND d.ngay IN ('2026-09-10', '2026-09-17') THEN '08:45' ELSE c.gio_don END AS gio
FROM tre_c c CROSS JOIN thang_9 d
WHERE NOT EXISTS (SELECT 1 FROM vang v WHERE v.ma=c.ma AND d.ngay>=v.tu_ngay AND d.ngay<v.den_ngay);

INSERT INTO LUOT_GIAO_NHAN (xepLop, nguoi, giamHo, nguoiGhi, loai, luc_thuc_te, luc_ghi, trang_thai)
SELECT xepLop, nguoi, giamHo, 4, 'Đón', ngay || ' ' || gio, ngay || ' ' || gio, 'Hợp lệ' FROM di_hoc ORDER BY ngay, gio;
-- HS-21 được nhận muộn ngày 10/9, các lượt khác trong khung 16:00–17:30.
INSERT INTO LUOT_GIAO_NHAN (xepLop, nguoi, giamHo, nguoiGhi, loai, luc_thuc_te, luc_ghi, trang_thai)
SELECT xepLop, nguoi, giamHo, 4, 'Trả', ngay || ' ' || gio_tra, ngay || ' ' || gio_tra, 'Hợp lệ' FROM (
    SELECT *, CASE WHEN ma='DEMO-HS-21' AND ngay='2026-09-10' THEN '17:50' ELSE '16:' || substr(gio_don, 4) END AS gio_tra
    FROM di_hoc) ORDER BY ngay, gio_tra;
INSERT INTO THEO_DOI_TRA_MUON (luotDon, nhanSu, phuong_an, nguoi_ghi, luc_ghi)
SELECT g.id, 4, 'Cô Mai ở lại cùng trẻ, đã gọi mẹ hẹn 17:50', 4, '2026-09-10 17:35'
FROM LUOT_GIAO_NHAN g JOIN tre_c c ON c.xepLop=g.xepLop
WHERE c.ma='DEMO-HS-21' AND g.loai='Đón' AND date(g.luc_thuc_te)='2026-09-10';

INSERT INTO NGAY_LOP (lop, cauHinh, ngay_hoc, luc_ban_giao, trang_thai, luc_khoa_ngay, luc_tao_ban_giao)
SELECT l.id, 1, d.ngay, d.ngay || ' 08:30', 'Khóa ngày', d.ngay || ' 09:00', d.ngay || ' 08:30'
FROM thang_9 d JOIN LOP l ON l.ma='C';

INSERT INTO CHUYEN_CAN_NGAY (ngayLop, xepLop, luotDon, tre, ngay_hoc, ket_qua, den_muon, co_mat_moc_sang, ban_giao)
SELECT n.id, d.xepLop, g.id, d.tre, d.ngay, 'Có mặt', d.gio>='08:30', d.gio<='07:45',
       CASE WHEN d.gio<='08:30' THEN 'Có mặt' ELSE 'Chưa ghi nhận' END
FROM di_hoc d JOIN NGAY_LOP n ON n.lop=d.lop AND n.ngay_hoc=d.ngay
JOIN LUOT_GIAO_NHAN g ON g.xepLop=d.xepLop AND g.loai='Đón' AND date(g.luc_thuc_te)=d.ngay
ORDER BY d.ngay, d.ma;
INSERT INTO CHUYEN_CAN_NGAY (ngayLop, xepLop, baoNghi, tre, ngay_hoc, ket_qua, ban_giao, ket_luan_vang, can_cu_ket_luan,
                             nguoi_ket_luan, luc_ket_luan)
SELECT n.id, c.xepLop, b.id, c.tre, d.ngay, k.ket_qua, CASE WHEN v.co_phep THEN 'Báo nghỉ' ELSE 'Chưa ghi nhận' END, k.ket_qua,
       CASE WHEN v.co_phep THEN 'Đối chiếu báo nghỉ của phụ huynh' ELSE 'Gọi phụ huynh hai lần, không liên lạc được' END,
       4, d.ngay || ' 08:40'
FROM vang v JOIN tre_c c ON c.ma=v.ma JOIN thang_9 d ON d.ngay>=v.tu_ngay AND d.ngay<v.den_ngay
JOIN (SELECT 1 AS co_phep, 'Vắng có phép' AS ket_qua UNION ALL SELECT 0, 'Vắng không phép') k ON k.co_phep=v.co_phep
JOIN NGAY_LOP n ON n.lop=c.lop AND n.ngay_hoc=d.ngay
LEFT JOIN BAO_NGHI b ON b.tre=c.tre AND b.tu_ngay=v.tu_ngay
ORDER BY d.ngay, c.ma;

-- Mỗi ngày học chốt bữa trưa và bữa xế theo đúng số trẻ có mặt.
INSERT INTO CHOT_SUAT (bua, ngayLop, luc_chot, nguoi_chot, so_ban_dau, trang_thai)
SELECT b.id, n.id, n.ngay_hoc || CASE b.bua WHEN 'Trưa' THEN ' 09:15' ELSE ' 14:00' END, 4,
       (SELECT count(*) FROM CHUYEN_CAN_NGAY c WHERE c.ngayLop=n.id AND c.ket_qua='Có mặt'), 'Đã bàn giao'
FROM NGAY_LOP n JOIN LOP l ON l.id=n.lop AND l.ma='C'
JOIN BUA_AN b ON b.ngay=n.ngay_hoc AND b.bua IN ('Trưa', 'Xế')
JOIN THUC_DON t ON t.id=b.thucDon AND t.trang_thai='Đã duyệt'
WHERE n.ngay_hoc<'2026-10-01' ORDER BY n.ngay_hoc, b.bua;
INSERT INTO CHI_TIET_SUAT (bangChot, chuyenCan, co_suat, ly_do_loai)
SELECT s.id, c.id, c.ket_qua='Có mặt', CASE WHEN c.ket_qua<>'Có mặt' THEN c.ket_qua END
FROM CHOT_SUAT s JOIN NGAY_LOP n ON n.id=s.ngayLop JOIN LOP l ON l.id=n.lop AND l.ma='C'
JOIN CHUYEN_CAN_NGAY c ON c.ngayLop=n.id;
INSERT INTO PHIEU_GIAO_NHAN_SUAT (bangChot, can_giao, thuc_giao, thuc_nhan, ly_do_lech, ben_giao, ben_nhan, trang_thai)
SELECT s.id, s.so_ban_dau, s.so_ban_dau, s.so_ban_dau-h.hong, CASE WHEN h.hong THEN 'Một suất bị đổ khi đưa lên lớp' END,
       6, 4, CASE WHEN h.hong THEN 'Chênh lệch' ELSE 'Khớp' END
FROM CHOT_SUAT s JOIN NGAY_LOP n ON n.id=s.ngayLop JOIN LOP l ON l.id=n.lop AND l.ma='C' JOIN BUA_AN b ON b.id=s.bua
JOIN (SELECT 0 AS hong UNION ALL SELECT 1) h ON h.hong=(n.ngay_hoc='2026-09-18' AND b.bua='Xế');
INSERT INTO THONG_BAO_THUC_DON (thucDon, lop, nguoi_ghi, luc_ghi)
SELECT t.id, l.id, 4, date(t.tuan, '-3 days') || ' 16:00' FROM THUC_DON t JOIN LOP l ON l.ma='C'
WHERE t.trang_thai='Đã duyệt' AND t.tuan BETWEEN '2026-08-31' AND '2026-09-28';

-- Kỳ thu 9/2026: học phí cả tháng và tạm thu 20 ngày ăn. HS-24 được giảm 50% học phí.
INSERT INTO KY_THU (ma, tu_ngay, den_ngay, han_nop) VALUES ('2026-09', '2026-09-01', '2026-10-01', '2026-09-10');
INSERT INTO MIEN_GIAM_TRE (tre, loai, ty_le, khoan_ap_dung, can_cu, tu_ky, nguoi_lap, nguoi_duyet, luc_duyet, trang_thai)
SELECT c.tre, d.id, 50, 'Học phí', 'Giấy xác nhận con chính sách', '2026-09', 5, 2, '2026-08-28 10:00', 'Đã duyệt'
FROM tre_c c JOIN DANH_MUC d ON d.loai='Miễn giảm' AND d.ma='MG-CS' WHERE c.ma='DEMO-HS-24';
INSERT INTO BANG_PHAI_THU (ky, tre, trang_thai, luc_phat_hanh, nguoi_lap, nguoi_trinh)
SELECT k.id, c.tre, 'Đã duyệt', '2026-09-03 08:00', 5, 5 FROM tre_c c JOIN KY_THU k ON k.ma='2026-09' ORDER BY c.ma;

-- Kỳ 10/2026 của lớp C đang lập: một bảng đã duyệt chờ phát hành, một bảng chờ duyệt, một bảng nháp.
CREATE TEMP TABLE bang_10 (ma TEXT, trang_thai TEXT, nguoi_trinh INTEGER);
INSERT INTO bang_10 VALUES ('DEMO-HS-19', 'Đã duyệt', 5), ('DEMO-HS-20', 'Chờ duyệt', 5), ('DEMO-HS-22', 'Nháp', NULL);
INSERT INTO BANG_PHAI_THU (ky, tre, trang_thai, nguoi_lap, nguoi_trinh)
SELECT k.id, c.tre, m.trang_thai, 5, m.nguoi_trinh FROM bang_10 m JOIN tre_c c ON c.ma=m.ma JOIN KY_THU k ON k.ma='2026-10';

INSERT INTO KHOAN_PHAI_THU (bang, kyGoc, bieuPhi, loai, so_luong, don_gia, so_tien)
SELECT b.id, k.id, d.id, CASE d.ma WHEN 'HP' THEN 'Học phí' ELSE 'Tạm thu tiền ăn' END, m.so_luong, CAST(d.gia_tri AS INTEGER),
       m.so_luong*CAST(d.gia_tri AS INTEGER)
FROM BANG_PHAI_THU b JOIN tre_c c ON c.tre=b.tre JOIN KY_THU k ON k.id=b.ky
JOIN DANH_MUC d ON d.loai='Biểu phí' AND d.trang_thai='Đã duyệt'
JOIN (SELECT '2026-09' AS ky, 'HP' AS ma, 1 AS so_luong UNION ALL SELECT '2026-09', 'TA', 20
      UNION ALL SELECT '2026-10', 'HP', 1 UNION ALL SELECT '2026-10', 'TA', 22) m ON m.ky=k.ma AND m.ma=d.ma
ORDER BY b.id, d.ma;
INSERT INTO KHOAN_PHAI_THU (bang, kyGoc, mienGiam, khoanApDung, loai, so_luong, don_gia, so_tien)
SELECT k.bang, k.kyGoc, m.id, k.id, 'Miễn giảm', 1, 1850000, -1850000
FROM KHOAN_PHAI_THU k JOIN BANG_PHAI_THU b ON b.id=k.bang JOIN tre_c c ON c.tre=b.tre AND c.ma='DEMO-HS-24'
JOIN MIEN_GIAM_TRE m ON m.tre=c.tre WHERE k.loai='Học phí';

-- Biên lai tháng 9: đủ (HS-19, HS-22, HS-24), thừa 200.000 (HS-20), thiếu (HS-21, HS-23).
CREATE TEMP TABLE thu_9 (so TEXT, ma TEXT, ngay TEXT, so_tien INTEGER, phuong_thuc TEXT, hoc_phi INTEGER, tien_an INTEGER);
INSERT INTO thu_9 VALUES
    ('BL-0926-01', 'DEMO-HS-19', '2026-09-04', 4300000, 'Chuyển khoản', 3700000, 600000),
    ('BL-0926-02', 'DEMO-HS-20', '2026-09-08', 4500000, 'Chuyển khoản', 3700000, 600000),
    ('BL-0926-03', 'DEMO-HS-21', '2026-09-09', 3000000, 'Tiền mặt', 3000000, 0),
    ('BL-0926-04', 'DEMO-HS-22', '2026-09-10', 4000000, 'Tiền mặt', 3700000, 300000),
    ('BL-0926-05', 'DEMO-HS-24', '2026-09-10', 2450000, 'Chuyển khoản', 1850000, 600000),
    ('BL-0926-06', 'DEMO-HS-23', '2026-09-28', 2000000, 'Tiền mặt', 2000000, 0);
INSERT INTO PHIEU_THU (tre, so_bien_lai, ngay_thu, so_tien, phuong_thuc, nguoi_thu, trang_thai)
SELECT c.tre, m.so, m.ngay, m.so_tien, m.phuong_thuc, 5, 'Đã phát hành' FROM thu_9 m JOIN tre_c c ON c.ma=m.ma ORDER BY m.so;
INSERT INTO PHAN_BO_THANH_TOAN (phieu, khoan, so_tien, luc_ghi)
SELECT p.id, k.id, CASE k.loai WHEN 'Học phí' THEN m.hoc_phi ELSE m.tien_an END, m.ngay || ' 10:00'
FROM thu_9 m JOIN PHIEU_THU p ON p.so_bien_lai=m.so JOIN BANG_PHAI_THU b ON b.tre=p.tre JOIN KY_THU y ON y.id=b.ky AND y.ma='2026-09'
JOIN KHOAN_PHAI_THU k ON k.bang=b.id AND k.loai IN ('Học phí', 'Tạm thu tiền ăn')
WHERE CASE k.loai WHEN 'Học phí' THEN m.hoc_phi ELSE m.tien_an END>0;
INSERT INTO SO_DU_CO (phieuNguon, so_tien) SELECT id, 200000 FROM PHIEU_THU WHERE so_bien_lai='BL-0926-02';

-- HS-22 nộp 4.300.000 nhưng biên lai ghi 4.000.000: chứng từ sửa biên lai thu thêm 300.000.
INSERT INTO CHUNG_TU_DIEU_CHINH (tre, phieuGoc, loai, so_tien, ly_do, nguoi_lap, nguoi_duyet, ngay_hach_toan, trang_thai,
                                 chenh_lech_thu)
SELECT tre, id, 'Sửa biên lai', 300000, 'Ghi thiếu tiền, đối chiếu phiếu nộp có chữ ký', 5, 2, '2026-09-11', 'Đã duyệt', 300000
FROM PHIEU_THU WHERE so_bien_lai='BL-0926-04';
INSERT INTO BUT_TOAN_PHAN_BO (chungTu, phieu, khoan, so_tien)
SELECT c.id, p.id, k.id, 300000 FROM PHIEU_THU p JOIN CHUNG_TU_DIEU_CHINH c ON c.phieuGoc=p.id
JOIN BANG_PHAI_THU b ON b.tre=p.tre JOIN KY_THU y ON y.id=b.ky AND y.ma='2026-09'
JOIN KHOAN_PHAI_THU k ON k.bang=b.id AND k.loai='Tạm thu tiền ăn' WHERE p.so_bien_lai='BL-0926-04';

-- Hai bảng quá hạn còn nợ: HS-21 nợ 1.300.000, HS-23 nợ 2.300.000 sau lần thu 28/9.
INSERT INTO LICH_SU_NHAC_NO (bang, kenh, noi_dung, so_con_no, nguoi_nhac, luc_nhac)
SELECT b.id, m.kenh, m.noi_dung, m.no, 5, m.luc
FROM (SELECT 'DEMO-HS-21' AS ma, 'Điện thoại' AS kenh, 'Mẹ hẹn nộp phần còn lại trong tháng 9' AS noi_dung, 1300000 AS no, '2026-09-15 10:00' AS luc
      UNION ALL SELECT 'DEMO-HS-23', 'Tin nhắn', 'Nhắc nộp học phí tháng 9', 4300000, '2026-09-15 10:10'
      UNION ALL SELECT 'DEMO-HS-23', 'Trực tiếp', 'Phụ huynh xin nộp nốt giữa tháng 10', 2300000, '2026-10-05 16:40') m
JOIN tre_c c ON c.ma=m.ma JOIN BANG_PHAI_THU b ON b.tre=c.tre JOIN KY_THU y ON y.id=b.ky AND y.ma='2026-09' ORDER BY m.luc;

-- Đối soát tiền ăn tháng 9 vào bảng tháng 10: tiền theo ngày có mặt trừ 600.000 đã tạm thu.
INSERT INTO DOI_SOAT_TIEN_AN (tre, kyGoc, ngay_du_kien, tien_tam_thu, ngay_co_mat, tien_quyet_toan, trang_thai, ly_do)
SELECT c.tre, y.id, 20, 600000, m.ngay, m.ngay*30000, 'Đã đối soát', 'Căn cứ chuyên cần đã khóa'
FROM (SELECT 'DEMO-HS-19' AS ma, 20 AS ngay UNION ALL SELECT 'DEMO-HS-20', 18 UNION ALL SELECT 'DEMO-HS-22', 15) m
JOIN tre_c c ON c.ma=m.ma JOIN KY_THU y ON y.ma='2026-09' ORDER BY c.ma;
INSERT INTO CAN_CU_NGAY (doiSoat, chuyenCan, phien_nguon, gia_tri, don_gia)
SELECT s.id, n.id, n.phien_ghi, CASE n.ket_qua WHEN 'Có mặt' THEN '1' ELSE '0' END, 30000
FROM DOI_SOAT_TIEN_AN s JOIN KY_THU y ON y.id=s.kyGoc AND y.ma='2026-09'
JOIN CHUYEN_CAN_NGAY n ON n.tre=s.tre AND n.ngay_hoc BETWEEN '2026-09-01' AND '2026-09-30';
INSERT INTO KHOAN_PHAI_THU (bang, kyGoc, doiSoat, loai, so_luong, don_gia, so_tien)
SELECT b.id, s.kyGoc, s.id, 'Quyết toán tiền ăn', 1, 600000-s.tien_quyet_toan, s.tien_quyet_toan-600000
FROM DOI_SOAT_TIEN_AN s JOIN KY_THU g ON g.id=s.kyGoc AND g.ma='2026-09' JOIN KY_THU y ON y.ma='2026-10'
JOIN BANG_PHAI_THU b ON b.tre=s.tre AND b.ky=y.id WHERE s.tien_quyet_toan<>600000;

-- Hồ sơ mở lớp C từ khóa lớp Mầm năm trước; cả sáu trẻ của khóa cũ đã thôi học trong hè.
INSERT INTO MO_LOP (ma, lop, lopNguon, hieuLuc, ngay_hieu_luc, gvcn, phuongAn, trang_thai, nguoi_lap, luc_lap, luc_trinh,
                    nguoi_duyet, luc_duyet, so_quyet_dinh, luc_kich_hoat)
SELECT 'ML-C-2026', l.id, m.id, h.id, '2026-09-01', 4, 1, 'Đã duyệt', 7, '2026-08-25 09:00', '2026-08-26 09:00',
       2, '2026-08-27 10:00', 'QĐ01', '2026-08-28 10:00'
FROM LOP l JOIN HIEU_LUC_LOP h ON h.lop=l.id JOIN LOP m ON m.ma='Mầm' AND m.nam_hoc='2025-2026' WHERE l.ma='C';
INSERT INTO DONG_MO_LOP (moLop, tre, xepLopNguon, xu_ly, ghi_chu)
SELECT o.id, x.tre, x.id, 'Thôi học', 'Gia đình không đăng ký học tiếp' FROM MO_LOP o JOIN LICH_SU_XEP_LOP x ON x.lop=o.lopNguon
JOIN TRE t ON t.id=x.tre WHERE t.ma GLOB 'DEMO-HS-1[3-8]' ORDER BY t.ma;

-- Hồ sơ nhân sự, liên hệ và quyền phân hệ đã thu hồi.
INSERT INTO GIAY_TO_NHAN_SU (nhanSu, loai, doi_chieu, ngay_nhan)
SELECT id, CASE ma WHEN 'GV04' THEN 'Sơ yếu lý lịch' ELSE 'Giấy khám sức khỏe' END,
       CASE ma WHEN 'GV04' THEN 'Thiếu' ELSE 'Đã đối chiếu' END, CASE ma WHEN 'GV04' THEN NULL ELSE '2026-08-20' END
FROM NHAN_SU ORDER BY id;
INSERT INTO LICH_SU_NHAN_SU (nhanSu, doi_tuong, khoa_ban_ghi, truong, gia_tri_truoc, gia_tri_sau, can_cu, nguoi_thuc_hien, luc_thuc_hien)
SELECT id, 'NHAN_SU', id, 'sdt', '0901000060', sdt, 'Nhân viên báo đổi số', 7, '2026-09-08 10:00' FROM NHAN_SU WHERE ma='BE01';
INSERT INTO LICH_SU_LIEN_HE (nguoi, truong, gia_tri_truoc, gia_tri_sau, can_cu, nguoi_thuc_hien, luc_thuc_hien)
SELECT id, 'sdt', '0900900190', sdt, 'Mẹ báo đổi số tại văn phòng', 7, '2026-09-16 09:00' FROM NGUOI_LIEN_HE WHERE dinh_danh='DEMO-PH-19';
INSERT INTO CAP_HE_THONG_CON (taiKhoan, vai_tro, ly_do, nguoi_cap, luc_cap, nguoi_thu_hoi, luc_thu_hoi, ly_do_thu_hoi) VALUES
    (7, 'kt', 'Hỗ trợ thu học phí đầu năm', 2, '2026-09-03 08:00', 2, '2026-09-11 17:00', 'Hết đợt thu đầu năm');

-- Năm báo cáo tháng 9 đã duyệt, mỗi chỉ tiêu một bộ phận lập. Giá trị và dẫn chứng lấy lại từ dữ liệu phía trên.
CREATE TEMP TABLE bao_cao_9 (chi_tieu TEXT, bo_phan TEXT, pham_vi TEXT, ten TEXT, nguoi INTEGER, kho TEXT, nguon TEXT, dieu_kien TEXT);
INSERT INTO bao_cao_9 VALUES
    ('SS', 'Giáo vụ', 'Toàn trường', 'Sĩ số · Toàn trường', 7, 'D3', 'LICH_SU_XEP_LOP', 'Đang học tại ngày 2026-09-30'),
    ('CC', 'Giáo viên', 'C', 'Chuyên cần · Lớp C', 4, 'D4', 'CHUYEN_CAN_NGAY', 'Có mặt đã khóa từ 2026-09-01 đến 2026-09-30'),
    ('SUAT', 'Bếp', 'Toàn trường', 'Suất ăn · Toàn trường', 6, 'D8', 'PHIEU_GIAO_NHAN_SUAT', 'Suất thực giao từ 2026-09-01 đến 2026-09-30'),
    ('THU', 'Kế toán', 'Toàn trường', 'Thu học phí · Toàn trường', 5, 'D7', 'PHIEU_THU', 'Biên lai đã phát hành từ 2026-09-01 đến 2026-09-30'),
    ('CONGNO', 'Kế toán', 'Toàn trường', 'Công nợ học phí · Toàn trường', 5, 'D7', 'KHOAN_PHAI_THU', 'Bảng phải thu đã phát hành của kỳ thu 2026-09');
CREATE TEMP TABLE nguon_9 AS
SELECT 'SS' AS chi_tieu, id AS khoa, phien_ghi AS phien, 1 AS gia_tri FROM LICH_SU_XEP_LOP
WHERE lop IS NOT NULL AND dien_di_hoc=1 AND quyet_dinh='Đã duyệt' AND tu_ngay<='2026-09-30' AND (den_ngay IS NULL OR den_ngay>'2026-09-30')
UNION ALL SELECT 'CC', id, phien_ghi, 1 FROM CHUYEN_CAN_NGAY WHERE ket_qua='Có mặt' AND ngay_hoc BETWEEN '2026-09-01' AND '2026-09-30'
UNION ALL SELECT 'SUAT', g.id, g.phien_ghi, g.thuc_giao FROM PHIEU_GIAO_NHAN_SUAT g JOIN CHOT_SUAT s ON s.id=g.bangChot
    JOIN NGAY_LOP n ON n.id=s.ngayLop WHERE n.ngay_hoc BETWEEN '2026-09-01' AND '2026-09-30'
UNION ALL SELECT 'THU', p.id, p.phien_ghi, h.so_thu FROM PHIEU_THU p JOIN PHIEU_HIEU_LUC h ON h.id=p.id
    WHERE p.ngay_thu BETWEEN '2026-09-01' AND '2026-09-30'
UNION ALL SELECT 'CONGNO', k.id, k.phien_ghi+(SELECT count(*) FROM PHAN_BO_THANH_TOAN p WHERE p.khoan=k.id)
    +(SELECT count(*) FROM BUT_TOAN_PHAN_BO p WHERE p.khoan=k.id), max(h.con_no,0)
    FROM KHOAN_PHAI_THU k JOIN KHOAN_HIEU_LUC h ON h.id=k.id JOIN BANG_PHAI_THU b ON b.id=k.bang
    JOIN KY_THU y ON y.id=b.ky WHERE y.ma='2026-09' AND k.loai<>'Miễn giảm';

INSERT INTO DANH_MUC (loai, ma, gia_tri, tu_ngay, trang_thai, chi_tieu, bo_phan, pham_vi, ky, han_gui)
SELECT 'Loại báo cáo', chi_tieu || '-2026-09', ten, '2026-09-01', 'Đã duyệt', chi_tieu, bo_phan, pham_vi, '2026-09', '2026-10-05' FROM bao_cao_9;
INSERT INTO BAO_CAO (ma, hinh_thuc, loai, ky, bo_phan, pham_vi, ten_bao_cao)
SELECT 'BC-' || chi_tieu || '-202609', 'Định kỳ', chi_tieu, '2026-09', bo_phan, pham_vi, ten FROM bao_cao_9;
INSERT INTO PHIEN_BAN_BAO_CAO (baoCao, nguoiLap, ghi_chu_nhap)
SELECT b.id, m.nguoi, 'Chốt tháng 9' FROM BAO_CAO b JOIN bao_cao_9 m ON b.ma='BC-' || m.chi_tieu || '-202609' ORDER BY b.id;
CREATE TEMP TABLE phien_9 AS
SELECT v.id, m.* FROM PHIEN_BAN_BAO_CAO v JOIN BAO_CAO b ON b.id=v.baoCao JOIN bao_cao_9 m ON b.ma='BC-' || m.chi_tieu || '-202609';

INSERT INTO GHI_CHU_DONG_BAO_CAO (phien, ma_dong, ten_dong, don_vi, gia_tri, ghi_chu)
SELECT v.id, t.ma, t.ma || ' · ' || t.ho_ten, 'Số ngày vắng', 5, 'Sốt, có báo nghỉ của phụ huynh'
FROM phien_9 v JOIN TRE t ON t.ma='DEMO-HS-22' WHERE v.chi_tieu='CC';
INSERT INTO TEP_BAO_CAO (phien, ten, loai, kich_thuoc, noi_dung, nguoi_tai, luc_tai)
SELECT v.id, 'Bien-ban-doi-chieu-thu-thang-9.pdf', 'application/pdf', length(f.noi_dung), f.noi_dung, 5, '2026-10-01 15:00'
FROM phien_9 v JOIN (SELECT CAST('%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 420 595]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj
4 0 obj<</Length 74>>stream
BT /F1 14 Tf 40 540 Td (Doi chieu thu thang 9/2026: 20.550.000 dong) Tj ET
endstream endobj
5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj
trailer<</Root 1 0 R>>
%%EOF' AS BLOB) AS noi_dung) f WHERE v.chi_tieu='THU';

INSERT INTO ANH_CHUP (phien, chi_tieu, chieu, gia_tri, ghi_chu)
SELECT v.id, v.chi_tieu, v.pham_vi, (SELECT sum(gia_tri) FROM nguon_9 n WHERE n.chi_tieu=v.chi_tieu), v.dieu_kien FROM phien_9 v ORDER BY v.id;
-- Số thành phần của báo cáo công nợ. Hạn nộp 10/9 đã qua nên toàn bộ số còn nợ là quá hạn.
INSERT INTO ANH_CHUP (phien, chi_tieu, chieu, gia_tri, ghi_chu)
SELECT v.id, m.ten, v.pham_vi, m.so, v.dieu_kien FROM phien_9 v JOIN (
    SELECT 1 AS thu_tu, 'Phải thu' AS ten, sum(max(h.phai_thu,0)) AS so FROM nguon_9 n JOIN KHOAN_HIEU_LUC h ON h.id=n.khoa WHERE n.chi_tieu='CONGNO'
    UNION ALL SELECT 2, 'Đã thu và cấn trừ', sum(max(h.phai_thu,0)-n.gia_tri) FROM nguon_9 n JOIN KHOAN_HIEU_LUC h ON h.id=n.khoa WHERE n.chi_tieu='CONGNO'
    UNION ALL SELECT 3, 'Quá hạn cuối kỳ', sum(gia_tri) FROM nguon_9 WHERE chi_tieu='CONGNO') m
WHERE v.chi_tieu='CONGNO' ORDER BY m.thu_tu;
INSERT INTO NGUON_ANH_CHUP (dong, kho, loai_nguon, ky, pham_vi, dieu_kien, khoa_nguon, phien_nguon)
SELECT a.id, v.kho, v.nguon, '2026-09', v.pham_vi, v.dieu_kien, n.khoa, n.phien
FROM phien_9 v JOIN ANH_CHUP a ON a.phien=v.id AND a.chi_tieu=v.chi_tieu
JOIN (SELECT chi_tieu, NULL AS khoa, NULL AS phien FROM bao_cao_9 UNION ALL SELECT chi_tieu, khoa, phien FROM nguon_9) n ON n.chi_tieu=v.chi_tieu
ORDER BY a.id, n.khoa;
UPDATE PHIEN_BAN_BAO_CAO SET trang_thai='Đã duyệt', luc_gui='2026-10-01 16:00', luc_duyet='2026-10-02 09:00',
       ghi_chu=ghi_chu_nhap WHERE id IN (SELECT id FROM phien_9);
INSERT INTO PHAN_HOI_DUYET (phien, nguoiDuyet, quyet_dinh, noi_dung, luc_ghi)
SELECT id, 2, 'Đã duyệt', 'Khớp dữ liệu đã khóa', '2026-10-02 09:00' FROM phien_9 ORDER BY id;

DROP TABLE phien_9;
DROP TABLE nguon_9;
DROP TABLE bao_cao_9;
DROP TABLE thu_9;
DROP TABLE bang_10;
DROP TABLE di_hoc;
DROP TABLE vang;
DROP TABLE tre_c;
DROP TABLE thang_9;
COMMIT;
