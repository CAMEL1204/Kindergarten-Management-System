-- Tiến độ học. Nội dung câu hỏi nằm trong content/, ở đây chỉ lưu mã câu.

CREATE TABLE PHIEN_LAM (
    id         INTEGER PRIMARY KEY,
    che_do     TEXT NOT NULL CHECK (che_do IN ('luyen_tap', 'thi_thu')),
    trang_thai TEXT NOT NULL DEFAULT 'dang_lam' CHECK (trang_thai IN ('dang_lam', 'da_xong')),
    bo_loc     TEXT NOT NULL CHECK (json_valid(bo_loc)),
    phien_goc  INTEGER REFERENCES PHIEN_LAM(id),
    bat_dau    INTEGER NOT NULL,
    han_nop    INTEGER,
    ket_thuc   INTEGER,
    CHECK ((che_do = 'thi_thu') = (han_nop IS NOT NULL)),
    CHECK ((trang_thai = 'da_xong') = (ket_thuc IS NOT NULL)),
    CHECK (han_nop IS NULL OR han_nop > bat_dau),
    CHECK (ket_thuc IS NULL OR ket_thuc >= bat_dau),
    CHECK (ket_thuc IS NULL OR han_nop IS NULL OR ket_thuc <= han_nop)
);

-- QT-OT-04: tối đa một phiên đang làm.
CREATE UNIQUE INDEX MOT_PHIEN_DANG_LAM ON PHIEN_LAM(trang_thai) WHERE trang_thai = 'dang_lam';

CREATE TABLE CAU_TRA_LOI (
    phien         INTEGER NOT NULL REFERENCES PHIEN_LAM(id),
    thu_tu        INTEGER NOT NULL CHECK (thu_tu >= 1),
    ma_cau        TEXT NOT NULL,
    ban_cau       TEXT NOT NULL,
    thu_tu_pa     TEXT NOT NULL CHECK (length(thu_tu_pa) = 4 AND thu_tu_pa GLOB '[0-3][0-3][0-3][0-3]'),
    lua_chon      INTEGER CHECK (lua_chon BETWEEN 0 AND 3),
    giai_thich    TEXT NOT NULL DEFAULT '' CHECK (length(giai_thich) <= 2000),
    danh_dau      INTEGER NOT NULL DEFAULT 0 CHECK (danh_dau IN (0, 1)),
    so_y          INTEGER NOT NULL CHECK (so_y BETWEEN 2 AND 3),
    cham_luc      INTEGER,
    doi_chieu_luc INTEGER,
    PRIMARY KEY (phien, thu_tu),
    UNIQUE (phien, ma_cau),
    CHECK (doi_chieu_luc IS NULL OR cham_luc IS NOT NULL)
);
CREATE INDEX CAU_TRA_LOI_THEO_MA ON CAU_TRA_LOI(ma_cau, cham_luc);

CREATE TABLE Y_DA_DAT (
    phien  INTEGER NOT NULL,
    thu_tu INTEGER NOT NULL,
    y      INTEGER NOT NULL CHECK (y BETWEEN 0 AND 2),
    PRIMARY KEY (phien, thu_tu, y),
    FOREIGN KEY (phien, thu_tu) REFERENCES CAU_TRA_LOI(phien, thu_tu)
);

CREATE TABLE BAI_DA_DOC (
    ma_chu_de TEXT PRIMARY KEY,
    doc_luc   INTEGER NOT NULL
);

-- Mỗi dòng là một lần câu được chấm. Đúng hay sai được suy ra, không lưu.
CREATE VIEW KET_QUA_CAU AS
SELECT c.phien, c.thu_tu, c.ma_cau, c.ban_cau, c.lua_chon, c.cham_luc,
       (c.lua_chon IS 0) AS dung,
       CASE WHEN c.doi_chieu_luc IS NULL THEN NULL
            ELSE (SELECT count(*) FROM Y_DA_DAT y WHERE y.phien = c.phien AND y.thu_tu = c.thu_tu) = c.so_y
       END AS du_y
FROM CAU_TRA_LOI c
WHERE c.cham_luc IS NOT NULL;
