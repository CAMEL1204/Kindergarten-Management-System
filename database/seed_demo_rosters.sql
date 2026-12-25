-- Bổ sung phân công chủ nhiệm và hồ sơ học sinh cho bản demo tương tác.
BEGIN IMMEDIATE;

-- Chỉ chuyển kịch bản PA01/PA02 gốc một lần. Nếu đã chỉnh phân công
-- sau khi dựng CSDL, giữ lịch do người dùng lập.
CREATE TEMP TABLE demo_schedule_upgrade AS
SELECT p.id AS plan_id
FROM PHUONG_AN_PHAN_CONG p
JOIN PHUONG_AN_PHAN_CONG q ON q.id=2 AND q.ma='PA02' AND q.trang_thai='Đã duyệt'
WHERE p.id=1 AND p.ma='PA01' AND p.trang_thai='Đã duyệt'
  AND NOT EXISTS (SELECT 1 FROM LOP WHERE ma='C')
  AND EXISTS (SELECT 1 FROM LOP WHERE id=1 AND ma='A' AND nam_hoc='2026-2027')
  AND EXISTS (SELECT 1 FROM LOP WHERE id=2 AND ma='B' AND nam_hoc='2026-2027')
  AND EXISTS (SELECT 1 FROM DON_NGHI WHERE id=1 AND nhanSu=3 AND quyet_dinh='Đã duyệt'
              AND tu_ngay='2026-10-16' AND den_ngay='2026-10-17')
  AND (SELECT count(*) FROM PHAN_CONG) = 4
  AND EXISTS (SELECT 1 FROM PHAN_CONG WHERE id=1 AND phuongAn=p.id
              AND lop=1 AND giaoVien=1 AND tu_ngay='2026-09-01' AND den_ngay='2026-10-15')
  AND EXISTS (SELECT 1 FROM PHAN_CONG WHERE id=2 AND phuongAn=q.id
              AND lop=1 AND giaoVien=3 AND thayThe=1 AND tu_ngay='2026-10-15' AND den_ngay IS NULL)
  AND EXISTS (SELECT 1 FROM PHAN_CONG WHERE id=3 AND phuongAn=q.id
              AND lop=2 AND giaoVien=1 AND tu_ngay='2026-10-15' AND den_ngay IS NULL)
  AND EXISTS (SELECT 1 FROM PHAN_CONG WHERE id=4 AND thayCho=2 AND giaoVien=4
              AND trang_thai='Đã duyệt' AND donNghi=1 AND tu_ngay='2026-10-16' AND den_ngay='2026-10-17');

INSERT INTO LOP (ma, nam_hoc, nhom_tuoi, namHoc, nhomTuoi)
SELECT 'C', nam_hoc, nhom_tuoi, namHoc, nhomTuoi FROM LOP
WHERE id=2 AND nam_hoc='2026-2027' AND EXISTS (SELECT 1 FROM demo_schedule_upgrade);

INSERT INTO HIEU_LUC_LOP (lop, chi_tieu, trang_thai, tu_ngay, quyet_dinh)
SELECT id, 25, 'Hoạt động', '2026-09-01', 'QĐ01'
FROM LOP WHERE ma='C' AND EXISTS (SELECT 1 FROM demo_schedule_upgrade);

-- Mai đã có lớp C cả ngày, nên chuyển dòng dạy thay mẫu sang trạng thái từ chối.
-- Giữ đơn nghỉ đã duyệt của Hà để màn hình vẫn thể hiện ngoại lệ vắng mặt.
UPDATE PHAN_CONG SET trang_thai='Từ chối'
WHERE id=4 AND EXISTS (SELECT 1 FROM demo_schedule_upgrade);
UPDATE PHAN_CONG SET lop=2, thayThe=NULL
WHERE id=2 AND EXISTS (SELECT 1 FROM demo_schedule_upgrade);
UPDATE PHAN_CONG SET lop=2
WHERE id=4 AND EXISTS (SELECT 1 FROM demo_schedule_upgrade);
UPDATE PHAN_CONG SET lop=1, thayThe=1
WHERE id=3 AND EXISTS (SELECT 1 FROM demo_schedule_upgrade);

INSERT INTO PHAN_CONG (lop, giaoVien, phuongAn, vai_tro, ca, bat_dau, ket_thuc, tu_ngay, den_ngay)
SELECT 2, 3, plan_id, 'Chủ nhiệm', 'Ngày', '07:00', '17:30', '2026-09-01', '2026-10-15'
FROM demo_schedule_upgrade
UNION ALL
SELECT l.id, 4, u.plan_id, 'Chủ nhiệm', 'Ngày', '07:00', '17:30', '2026-09-01', NULL
FROM demo_schedule_upgrade u JOIN LOP l ON l.ma='C';

UPDATE PHAN_CONG SET thayThe=(
    SELECT p.id FROM PHAN_CONG p JOIN demo_schedule_upgrade u ON u.plan_id=p.phuongAn
    WHERE p.lop=2 AND p.giaoVien=3 AND p.den_ngay='2026-10-15'
)
WHERE id=2 AND EXISTS (SELECT 1 FROM demo_schedule_upgrade);

DROP TABLE demo_schedule_upgrade;

CREATE TEMP TABLE demo_roster (
    ma TEXT PRIMARY KEY,
    ho_ten TEXT,
    ngay_sinh TEXT,
    lop_ma TEXT,
    nam_hoc TEXT,
    tu_ngay TEXT,
    den_ngay TEXT
);

INSERT INTO demo_roster VALUES
    ('DEMO-HS-01', 'Nguyễn Gia Hân', '2022-02-12', 'A', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-02', 'Trần Đức Minh', '2022-03-13', 'A', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-03', 'Lê Khánh Linh', '2022-04-14', 'A', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-04', 'Phạm Hoàng Nam', '2022-05-15', 'A', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-05', 'Vũ Tuệ Nhi', '2022-06-16', 'A', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-06', 'Đỗ Bảo Khang', '2022-07-17', 'A', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-07', 'Bùi Minh Châu', '2022-02-12', 'B', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-08', 'Đặng Gia Bảo', '2022-03-13', 'B', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-09', 'Hoàng Phương Anh', '2022-04-14', 'B', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-10', 'Phan Nhật Minh', '2022-05-15', 'B', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-11', 'Ngô Hà My', '2022-06-16', 'B', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-12', 'Hồ Anh Khoa', '2022-07-17', 'B', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-13', 'Nguyễn An Nhiên', '2022-02-12', 'Mầm', '2025-2026', '2025-09-01', '2026-06-30'),
    ('DEMO-HS-14', 'Trần Tuấn Kiệt', '2022-03-13', 'Mầm', '2025-2026', '2025-09-01', '2026-06-30'),
    ('DEMO-HS-15', 'Lê Bảo Ngọc', '2022-04-14', 'Mầm', '2025-2026', '2025-09-01', '2026-06-30'),
    ('DEMO-HS-16', 'Phạm Thiên Ân', '2022-05-15', 'Mầm', '2025-2026', '2025-09-01', '2026-06-30'),
    ('DEMO-HS-17', 'Vũ Minh Khang', '2022-06-16', 'Mầm', '2025-2026', '2025-09-01', '2026-06-30'),
    ('DEMO-HS-18', 'Đỗ Quỳnh Chi', '2022-07-17', 'Mầm', '2025-2026', '2025-09-01', '2026-06-30'),
    ('DEMO-HS-19', 'Tạ Ngọc Hà', '2022-02-15', 'C', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-20', 'Lý Quốc Bảo', '2022-03-16', 'C', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-21', 'Phạm Thanh Trúc', '2022-04-17', 'C', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-22', 'Nguyễn Nhật An', '2022-05-18', 'C', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-23', 'Trần Thiên Phúc', '2022-06-19', 'C', '2026-2027', '2026-09-01', NULL),
    ('DEMO-HS-24', 'Võ Hồng Anh', '2022-07-20', 'C', '2026-2027', '2026-09-01', NULL);

-- Mã hồ sơ ổn định để khởi động lại không ghi đè hồ sơ hoặc lịch sử xếp lớp.
DELETE FROM demo_roster AS r
WHERE EXISTS (SELECT 1 FROM TRE t WHERE t.ma=r.ma)
   OR NOT EXISTS (SELECT 1 FROM LOP l WHERE l.ma=r.lop_ma AND l.nam_hoc=r.nam_hoc);

INSERT INTO TRE (ma, ho_ten, ngay_sinh)
SELECT ma, ho_ten, ngay_sinh FROM demo_roster;

INSERT INTO LICH_SU_XEP_LOP
    (tre, lop, loai, dien_di_hoc, tu_ngay, den_ngay, luc_ghi, ly_do, quyet_dinh)
SELECT t.id, l.id, 'Xếp mới', 1, r.tu_ngay, r.den_ngay, r.tu_ngay, 'Xếp lớp đầu năm', 'Đã duyệt'
FROM demo_roster r
JOIN TRE t ON t.ma=r.ma
JOIN LOP l ON l.ma=r.lop_ma AND l.nam_hoc=r.nam_hoc;

DROP TABLE demo_roster;

-- Liên hệ giả cho trẻ mẫu chưa có giám hộ, để thử luồng ghi trả.
CREATE TEMP TABLE demo_guardians AS
SELECT t.id AS tre, t.ho_ten, 'DEMO-PH-' || replace(t.ma, 'DEMO-HS-', '') AS dinh_danh,
       '09009000' || CASE WHEN t.ma='T02' THEN '00' ELSE substr(t.ma, -2) END AS sdt,
       min(x.tu_ngay) AS tu_ngay
FROM TRE t JOIN LICH_SU_XEP_LOP x ON x.tre=t.id AND x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt'
WHERE (t.ma='T02' OR t.ma GLOB 'DEMO-HS-[0-9][0-9]')
  AND NOT EXISTS (SELECT 1 FROM GIAM_HO h WHERE h.tre=t.id)
  AND NOT EXISTS (SELECT 1 FROM NGUOI_LIEN_HE n WHERE n.dinh_danh='DEMO-PH-' || replace(t.ma, 'DEMO-HS-', ''))
GROUP BY t.id;

INSERT INTO NGUOI_LIEN_HE (ho_ten, quan_he, sdt, dinh_danh)
SELECT 'Phụ huynh của ' || ho_ten, 'Mẹ', sdt, dinh_danh FROM demo_guardians;

INSERT INTO GIAM_HO (tre, nguoi, quan_he, chinh, tu_ngay)
SELECT g.tre, n.id, 'Mẹ', 1, g.tu_ngay
FROM demo_guardians g JOIN NGUOI_LIEN_HE n ON n.dinh_danh=g.dinh_danh;

DROP TABLE demo_guardians;

-- Áp dụng quy tắc mới cho các đề nghị tự sinh từ lượt đón còn hợp lệ của giáo viên.
CREATE TEMP TABLE demo_confirmed_arrivals AS
SELECT a.id AS adjustment_id, c.id AS attendance_id, g.id AS trip_id,
       (substr(g.luc_thuc_te,12,5)>=cfg.ban_giao) AS den_muon
FROM DE_NGHI_DIEU_CHINH a
JOIN CHUYEN_CAN_NGAY c ON c.id=a.chuyenCan
JOIN LUOT_GIAO_NHAN g ON g.id=a.luotCanCu AND g.xepLop=c.xepLop
JOIN NGAY_LOP d ON d.id=c.ngayLop
JOIN CAU_HINH cfg ON cfg.id=d.cauHinh
JOIN TAI_KHOAN t ON t.id=g.nguoiGhi AND t.id=a.nguoi_de_nghi
WHERE a.trang_thai='Chờ duyệt' AND a.loai='Đổi kết quả' AND a.boBaoNghi IS NULL
  AND a.phien_goc=c.phien AND a.truoc=c.ket_qua AND a.sau='Có mặt'
  AND a.chung_cu='Lượt giao nhận #' || g.id AND a.luc_de_nghi=g.luc_ghi
  AND c.trang_thai_dong='Hiệu lực' AND t.vai_tro_co_ban IN ('gv','gv2','gv3')
  AND g.loai='Đón' AND g.trang_thai='Hợp lệ' AND date(g.luc_thuc_te)=c.ngay_hoc;

UPDATE CHUYEN_CAN_NGAY AS c
SET ket_qua='Có mặt', luotDon=a.trip_id, baoNghi=NULL, den_muon=a.den_muon, phien=c.phien+1
FROM demo_confirmed_arrivals a WHERE a.attendance_id=c.id;

DELETE FROM DE_NGHI_DIEU_CHINH WHERE id IN (SELECT adjustment_id FROM demo_confirmed_arrivals);
DROP TABLE demo_confirmed_arrivals;

-- Hoàn thiện thực đơn mẫu 12–18/10, giữ các món đã có trong phiên gốc.
WITH demo_meals(ngay, bua, mon) AS (
    VALUES ('2026-10-12', 'Xế', 'Cháo bí đỏ · Chuối'),
           ('2026-10-13', 'Trưa', 'Cơm · Cá sốt cà chua · Canh rau ngót'),
           ('2026-10-13', 'Xế', 'Bánh bao nhân thịt · Sữa'),
           ('2026-10-14', 'Trưa', 'Cơm · Thịt heo kho củ cải · Canh bí xanh'),
           ('2026-10-14', 'Xế', 'Chè đậu xanh · Thanh long'),
           ('2026-10-15', 'Trưa', 'Cơm · Trứng hấp thịt · Canh cải ngọt'),
           ('2026-10-15', 'Xế', 'Nui nấu thịt bằm · Đu đủ'),
           ('2026-10-16', 'Trưa', 'Cơm · Gà hầm rau củ · Canh mồng tơi'),
           ('2026-10-16', 'Xế', 'Bánh flan · Cam'),
           ('2026-10-17', 'Trưa', 'Cơm · Thịt viên sốt cà · Canh bí đỏ'),
           ('2026-10-17', 'Xế', 'Cháo đậu xanh · Dưa hấu'),
           ('2026-10-18', 'Trưa', 'Cơm · Cá hấp gừng · Canh bắp cải'),
           ('2026-10-18', 'Xế', 'Sữa chua · Xoài chín')
)
INSERT INTO BUA_AN (thucDon, ngay, bua, mon)
SELECT t.id, d.ngay, d.bua, d.mon
FROM demo_meals d JOIN THUC_DON t ON t.tuan='2026-10-12' AND t.phien=1 AND t.trang_thai='Đã duyệt'
WHERE 1
ON CONFLICT(thucDon, ngay, bua) DO NOTHING;

-- Bổ sung các tuần lịch sử còn trống, luân phiên món trong bộ thực đơn mẫu.
CREATE TEMP TABLE demo_past_weeks AS
WITH RECURSIVE weeks(tuan, rotation) AS (
    VALUES ('2026-08-31', 1)
    UNION ALL
    SELECT date(tuan, '+7 days'), rotation + 1 FROM weeks WHERE tuan<'2026-10-05'
)
SELECT w.tuan, w.rotation FROM weeks w
WHERE NOT EXISTS (SELECT 1 FROM THUC_DON t WHERE t.tuan=w.tuan);

INSERT INTO THUC_DON (tuan, phien, trang_thai, luc_duyet)
SELECT tuan, 1, 'Đã duyệt', date(tuan, '-3 days') || ' 14:00'
FROM demo_past_weeks
WHERE EXISTS (
    SELECT 1 FROM THUC_DON WHERE tuan='2026-10-12' AND phien=1 AND trang_thai='Đã duyệt'
);

INSERT INTO BUA_AN (thucDon, ngay, bua, mon)
SELECT target.id,
       date(w.tuan, '+' || ((CAST(julianday(b.ngay)-julianday(source.tuan) AS INTEGER) + w.rotation) % 7) || ' days'),
       b.bua, b.mon
FROM demo_past_weeks w JOIN THUC_DON target ON target.tuan=w.tuan
JOIN THUC_DON source ON source.tuan='2026-10-12' AND source.phien=1
JOIN BUA_AN b ON b.thucDon=source.id
WHERE b.ngay BETWEEN source.tuan AND date(source.tuan, '+6 days') AND b.bua IN ('Trưa', 'Xế');

DROP TABLE demo_past_weeks;
COMMIT;
