"""NV03 - Truy cập NGAY_LOP, CAU_HINH, CHUYEN_CAN_NGAY, DE_NGHI_DIEU_CHINH (kho D4)."""
import json

from ...shared.dates import previous_day
from ...shared.errors import rule
from ...shared.statuses import ApprovalStatus
from ..domain.attendance import LOCKED, OPEN, PRESENT, UNVERIFIED, AttendancePeriod


class AttendanceRepository:
    def __init__(self, sql):
        self.sql = sql

    def class_day(self, group, day):
        return self.sql.row("SELECT * FROM NGAY_LOP WHERE lop=? AND ngay_hoc=?", (group, day))

    def day(self, day_id):
        return self.sql.get("NGAY_LOP", day_id)

    def config_for(self, group, day):
        """Cấu hình đã gắn với ngày lớp, nếu chưa có thì phiên đang hiệu lực tại ngày."""
        row = self.sql.row("""
            SELECT c.* FROM CAU_HINH c WHERE c.id=coalesce(
                (SELECT cauHinh FROM NGAY_LOP WHERE lop=? AND ngay_hoc=?),
                (SELECT id FROM CAU_HINH WHERE tu_ngay<=? AND (den_ngay IS NULL OR ?<den_ngay)
                 ORDER BY tu_ngay DESC LIMIT 1))
        """, (group, day, day, day))
        rule(row, "Chưa có cấu hình áp dụng cho ngày này.")
        return row

    def config(self, config_id):
        return self.sql.get("CAU_HINH", config_id)

    def add_class_day(self, group, day, config):
        return self.sql.insert("NGAY_LOP", lop=group, ngay_hoc=day, cauHinh=config["id"],
                               luc_ban_giao=day + " " + config["ban_giao"], trang_thai=OPEN)

    def copy_lock_state(self, day_id, source):
        self.sql.update("NGAY_LOP", day_id, trang_thai=source["trang_thai"], luc_khoa_ngay=source["luc_khoa_ngay"],
                        luc_khoa_ky=source["luc_khoa_ky"])

    def lock_day(self, day_id, stamp):
        self.sql.update("NGAY_LOP", day_id, trang_thai=LOCKED, luc_khoa_ngay=stamp)

    def mark_handover(self, day_id, stamp, late):
        self.sql.update("NGAY_LOP", day_id, luc_tao_ban_giao=stamp, tao_bu=int(late))

    def record_for(self, child, day):
        return self.sql.row("SELECT * FROM CHUYEN_CAN_NGAY WHERE tre=? AND ngay_hoc=? AND trang_thai_dong='Hiệu lực'",
                            (child, day))

    def record(self, record_id):
        return self.sql.get("CHUYEN_CAN_NGAY", record_id)

    def add_record(self, **values):
        return self.sql.insert("CHUYEN_CAN_NGAY", **values)

    def update_record(self, record_id, **values):
        self.sql.update("CHUYEN_CAN_NGAY", record_id, **values)

    def add_adjustment(self, **values):
        return self.sql.insert("DE_NGHI_DIEU_CHINH", **values)

    def adjustment(self, adjustment_id):
        return self.sql.get("DE_NGHI_DIEU_CHINH", adjustment_id)

    def decide_adjustment(self, adjustment_id, **values):
        self.sql.update("DE_NGHI_DIEU_CHINH", adjustment_id, **values)

    def absence_protected(self, notice, start, day, hour):
        """Báo nghỉ đã gắn chuyên cần ngày khác hoặc đã tới mốc khóa, hay ngày lớp của trẻ trong khoảng nghỉ đã khóa."""
        return self.sql.exists("""SELECT 1 FROM CHUYEN_CAN_NGAY c JOIN NGAY_LOP n ON n.id=c.ngayLop
            JOIN CAU_HINH h ON h.id=n.cauHinh WHERE c.baoNghi=? AND c.ngay_hoc>=?
              AND (c.ngay_hoc<>? OR n.trang_thai<>'Mở' OR ?>=h.khoa_ngay OR c.trang_thai_dong<>'Hiệu lực')
            UNION ALL SELECT 1 FROM NGAY_LOP n JOIN LICH_SU_XEP_LOP x ON x.lop=n.lop AND x.tre=?
            WHERE n.ngay_hoc>=? AND n.ngay_hoc<? AND n.trang_thai<>'Mở' AND x.quyet_dinh='Đã duyệt'
              AND x.dien_di_hoc=1 AND x.tu_ngay<=n.ngay_hoc AND (x.den_ngay IS NULL OR x.den_ngay>n.ngay_hoc)""",
            (notice["id"], start, day, hour, notice["tre"], start, notice["den_ngay"]))

    def closing_time(self, group, day):
        return self.sql.scalar("""SELECT h.tra_den FROM NGAY_LOP n JOIN CAU_HINH h ON h.id=n.cauHinh
                                  WHERE n.lop=? AND n.ngay_hoc=?""", (group, day))

    def affected_by_move(self, child, start):
        """Chuyên cần hiệu lực từ ngày start trở đi thuộc các khoảng xếp lớp bắt đầu trước start."""
        return self.sql.rows("""
            SELECT c.*,n.lop FROM CHUYEN_CAN_NGAY c JOIN NGAY_LOP n ON n.id=c.ngayLop
            JOIN LICH_SU_XEP_LOP x ON x.id=c.xepLop WHERE c.tre=? AND c.trang_thai_dong='Hiệu lực'
              AND x.tu_ngay<? AND c.ngay_hoc>=? AND (x.den_ngay IS NULL OR c.ngay_hoc<x.den_ngay)
            ORDER BY c.ngay_hoc
        """, (child, start, start))

    def is_settled(self, child, day, group):
        """Ngày đã khóa và không còn đề nghị chờ duyệt làm đổi Có mặt hoặc đổi lớp."""
        return self.sql.exists("""
            SELECT 1 FROM NGAY_LOP n JOIN CHUYEN_CAN_NGAY c ON c.ngayLop=n.id
            WHERE n.ngay_hoc=? AND n.lop=? AND n.trang_thai<>'Mở' AND c.tre=? AND c.trang_thai_dong='Hiệu lực'
              AND NOT EXISTS (SELECT 1 FROM DE_NGHI_DIEU_CHINH a WHERE a.chuyenCan=c.id
                  AND a.trang_thai='Chờ duyệt' AND (a.loai='Ghi đúng lớp' OR (a.truoc='Có mặt')<>(a.sau='Có mặt')))
        """, (day, group, child))


ACTIVE = "x.dien_di_hoc=1 AND x.quyet_dinh='Đã duyệt' AND x.tu_ngay<=:day AND (x.den_ngay IS NULL OR :day<x.den_ngay)"
CONFIG_OF_DAY = """coalesce((SELECT h.{0} FROM CAU_HINH h WHERE h.id=n.cauHinh),
                   (SELECT h.{0} FROM CAU_HINH h WHERE h.tu_ngay<=:day AND (h.den_ngay IS NULL OR :day<h.den_ngay)
                    ORDER BY h.tu_ngay DESC LIMIT 1))"""


def config_at(alias, day, column):
    """Giá trị cấu hình của một ngày: phiên đã gắn với ngày lớp, nếu chưa có thì phiên hiệu lực tại ngày đó."""
    return CONFIG_OF_DAY.format(column).replace("n.cauHinh", alias + ".cauHinh").replace(":day", day)


class AttendanceScreen:
    """MH-09 (menu Điểm danh): tình hình đi học trong ngày, khóa ngày, tổng hợp kỳ, điều chỉnh sau khóa."""

    def __init__(self, calendar):
        self.calendar = calendar

    def render(self, view):
        schedule = self.remind(view)
        view.panel("days", "Khóa ngày", """SELECT n.id,l.ma,n.ngay_hoc,n.trang_thai,n.luc_ban_giao,n.luc_tao_ban_giao,
                   CASE WHEN n.luc_tao_ban_giao IS NULL THEN 'Chưa tới mốc'
                        WHEN n.tao_bu=1 THEN 'Tạo bù' ELSE 'Đúng mốc' END AS ban_giao_ghi_nhan,
                   n.luc_khoa_ngay,n.lop AS _lop FROM NGAY_LOP n JOIN LOP l ON l.id=n.lop WHERE n.ngay_hoc=:day""",
                   scoped=True)
        view.panel("attendance", "Trong ngày", """SELECT c.id,t.ma,t.ho_ten,l.ma AS lop,c.ngay_hoc,c.ket_qua,c.den_muon,c.ban_giao,
                   c.co_mat_moc_sang,c.can_cu_ket_luan,c.trang_thai_dong,c.phien,n.lop AS _lop
                   FROM CHUYEN_CAN_NGAY c JOIN NGAY_LOP n ON n.id=c.ngayLop JOIN TRE t ON t.id=c.tre
                   JOIN LOP l ON l.id=n.lop WHERE n.ngay_hoc=:day ORDER BY t.ma,c.id""", scoped=True)
        if view.actor.is_teacher:
            # Đối chiếu với danh sách lớp mà không tạo kết quả điểm danh khi chỉ mở màn hình.
            panel = view.find_panel("attendance")
            panel["schedule"] = schedule
            panel["roster"] = view.scoped_rows(f"""
                SELECT DISTINCT x.lop AS _lop,l.ma AS lop,t.ma,t.ho_ten
                FROM LICH_SU_XEP_LOP x JOIN TRE t ON t.id=x.tre JOIN LOP l ON l.id=x.lop
                WHERE {ACTIVE} AND (EXISTS (SELECT 1 FROM CHUYEN_CAN_NGAY c WHERE c.tre=t.id AND c.ngay_hoc=:day
                  AND c.trang_thai_dong='Hiệu lực') OR NOT EXISTS (SELECT 1 FROM LICH_SU_XEP_LOP k WHERE k.tre=t.id
                  AND k.loai='Nghỉ dài ngày' AND k.quyet_dinh='Đã duyệt' AND k.tu_ngay<=:day
                  AND (k.den_ngay IS NULL OR :day<k.den_ngay))) ORDER BY l.ma,t.ho_ten,t.ma""")
        # Trẻ thuộc diện điểm danh chưa có lượt đón: danh sách để giáo viên xác minh và kết luận (UC-13 bước 3).
        view.panel("not_arrived", "Trẻ chưa đến", f"""SELECT t.id,t.ma,t.ho_ten,l.ma AS lop,x.lop AS _lop,
                   coalesce(c.ket_qua,'Chờ xác minh') AS ket_qua,c.can_cu_ket_luan,
                   (SELECT b.ly_do FROM XEM_BAO_NGHI b WHERE b.tre=t.id AND b.tu_ngay<=:day AND :day<b.den_ngay
                    AND (b.luc_huy IS NULL OR :day<substr(b.luc_huy,1,10)) ORDER BY b.id DESC LIMIT 1) AS bao_nghi
                   FROM LICH_SU_XEP_LOP x JOIN TRE t ON t.id=x.tre JOIN LOP l ON l.id=x.lop
                   LEFT JOIN CHUYEN_CAN_NGAY c ON c.tre=t.id AND c.ngay_hoc=:day AND c.trang_thai_dong='Hiệu lực'
                   WHERE {ACTIVE} AND coalesce(c.ket_qua,'Chờ xác minh')<>'Có mặt' AND NOT EXISTS (
                   SELECT 1 FROM LICH_SU_XEP_LOP k WHERE k.tre=t.id AND k.loai='Nghỉ dài ngày' AND k.quyet_dinh='Đã duyệt'
                   AND k.tu_ngay<=:day AND (k.den_ngay IS NULL OR :day<k.den_ngay)) ORDER BY l.ma,t.ma""", scoped=True)
        # Dòng nghỉ dài ngày không ghi lớp; lớp lấy từ khoảng đi học còn hiệu lực. Trẻ vẫn đến trường thì không tính.
        # da_ghi: số trẻ đã có dòng Vắng có phép trong bảng "Trong ngày", để màn hình không đếm hai lần.
        view.panel("long_leave", "Nghỉ dài ngày", f"""SELECT l.ma AS lop,count(DISTINCT x.tre) AS so_tre,
                   count(DISTINCT c.tre) AS da_ghi,x.lop AS _lop
                   FROM LICH_SU_XEP_LOP k JOIN LICH_SU_XEP_LOP x ON x.tre=k.tre JOIN LOP l ON l.id=x.lop
                   LEFT JOIN CHUYEN_CAN_NGAY c ON c.tre=k.tre AND c.ngay_hoc=:day AND c.trang_thai_dong='Hiệu lực'
                   WHERE {ACTIVE} AND k.loai='Nghỉ dài ngày' AND k.quyet_dinh='Đã duyệt' AND k.tu_ngay<=:day
                   AND (k.den_ngay IS NULL OR :day<k.den_ngay) AND coalesce(c.ket_qua,'Vắng có phép')='Vắng có phép'
                   GROUP BY x.lop,l.ma""", scoped=True)
        summary = view.panel("period", "Tổng hợp kỳ", """SELECT c.tre,t.ma,t.ho_ten,c.ngay_hoc,n.lop AS _lop,
                   c.ngay_hoc AS _ngay,c.ket_qua,n.trang_thai,(SELECT count(*) FROM DE_NGHI_DIEU_CHINH a
                     WHERE a.chuyenCan=c.id AND a.trang_thai='Chờ duyệt') AS cho_duyet
                   FROM CHUYEN_CAN_NGAY c JOIN NGAY_LOP n ON n.id=c.ngayLop
                   JOIN TRE t ON t.id=c.tre WHERE substr(c.ngay_hoc,1,7)=substr(:day,1,7)
                   AND c.trang_thai_dong='Hiệu lực'""", scoped=True)
        view.replace_last_rows(period_totals(summary))
        calendar = self.calendar()
        self.period_status(view, calendar)
        def can_view_adjustment(row):
            return (view.actor.role != "cc" or row["_lop_dich"] is None or
                    view.allows(row["_lop_dich"]))

        requests = view.panel("adjustments", "Điều chỉnh sau khóa", """SELECT a.id,t.ma,c.ngay_hoc,n.lop AS _lop,
                   d.lop AS _lop_dich,a.loai,a.truoc,
                   a.sau,a.ly_do,a.chung_cu,a.trang_thai,a.ly_do_tu_choi FROM DE_NGHI_DIEU_CHINH a
                   JOIN CHUYEN_CAN_NGAY c ON c.id=a.chuyenCan JOIN TRE t ON t.id=c.tre
                   JOIN NGAY_LOP n ON n.id=c.ngayLop LEFT JOIN NGAY_LOP d ON d.id=a.ngayLopDich
                   WHERE n.ngay_hoc=:day OR (n.ngay_hoc<:day AND a.trang_thai='Chờ duyệt')
                   ORDER BY c.ngay_hoc,a.id""", scoped=True, row_filter=can_view_adjustment)
        self.set_deadlines(view, requests, calendar)

    @staticmethod
    def period_status(view, calendar):
        """Trạng thái khóa của kỳ đang chạy và kỳ liền trước, mỗi lớp một dòng (QT-DD-07, YC-DD-04)."""
        month = view.actor.day[:7]
        rows = []
        for month in (month, previous_day(month + "-01")[:7]):
            period = AttendancePeriod(month, calendar)
            for row in view.scoped_rows(f"""
                    SELECT l.id AS _lop,l.ma,{config_at("e", ":last", "khoa_ngay")} AS khoa_ngay,
                      (SELECT count(*) FROM json_each(:due) d WHERE
                         (d.value<:day OR :hour>={config_at("h", ":day", "khoa_ngay")})
                         AND EXISTS (SELECT 1 FROM LICH_SU_XEP_LOP x WHERE x.lop=l.id AND {ACTIVE.replace(":day", "d.value")})
                         AND NOT EXISTS (SELECT 1 FROM NGAY_LOP k WHERE k.lop=l.id AND k.ngay_hoc=d.value
                                         AND k.trang_thai<>'Mở')) AS ngay_chua_chot,
                      (SELECT count(*) FROM CHUYEN_CAN_NGAY c JOIN NGAY_LOP k ON k.id=c.ngayLop WHERE k.lop=l.id
                         AND substr(k.ngay_hoc,1,7)=:month AND c.trang_thai_dong='Hiệu lực'
                         AND c.ket_qua='Chờ xác minh' AND (k.trang_thai<>'Mở' OR k.ngay_hoc<:day)) AS cho_xac_minh,
                      (SELECT count(*) FROM DE_NGHI_DIEU_CHINH a JOIN CHUYEN_CAN_NGAY c ON c.id=a.chuyenCan
                         JOIN NGAY_LOP k ON k.id=c.ngayLop WHERE k.lop=l.id AND substr(k.ngay_hoc,1,7)=:month
                         AND a.trang_thai='Chờ duyệt') AS de_nghi_cho
                    FROM LOP l LEFT JOIN NGAY_LOP e ON e.lop=l.id AND e.ngay_hoc=:last
                    LEFT JOIN NGAY_LOP h ON h.lop=l.id AND h.ngay_hoc=:day
                    WHERE EXISTS (SELECT 1 FROM LICH_SU_XEP_LOP x WHERE x.lop=l.id AND x.dien_di_hoc=1
                      AND x.quyet_dinh='Đã duyệt' AND substr(x.tu_ngay,1,7)<=:month
                      AND (x.den_ngay IS NULL OR x.den_ngay>:month||'-01')) ORDER BY l.ma""",
                    month=month, last=period.last_day or month + "-01", hour=view.actor.hour,
                    due=json.dumps([day for day in period.days if day <= view.actor.day])):
                rows.append({"ky": month, "lop": row["ma"], "trang_thai": period.status(row["khoa_ngay"], view.actor.stamp),
                             "luc_khoa_ky": period.lock_stamp(row["khoa_ngay"]), "ngay_chua_chot": row["ngay_chua_chot"],
                             "cho_xac_minh": row["cho_xac_minh"], "de_nghi_cho": row["de_nghi_cho"],
                             "han_duyet": period.decide_before})
        view.add_panel("period_status", "Khóa kỳ chuyên cần", rows, PERIOD_COLUMNS)

    @staticmethod
    def set_deadlines(view, requests, calendar):
        """Ghi hạn duyệt cho đề nghị còn chờ và nhắc người duyệt theo từng kỳ (YC-DD-05)."""
        periods, waiting = {}, {}
        for row in requests:
            month = row["ngay_hoc"][:7]
            if month not in periods:
                periods[month] = AttendancePeriod(month, calendar)
            row["han_duyet"] = periods[month].decide_before if row["trang_thai"] == ApprovalStatus.PENDING else None
            waiting[month] = waiting.get(month, 0) + (row["trang_thai"] == ApprovalStatus.PENDING)
        view.find_panel("adjustments")["columns"].append("han_duyet")
        if view.actor.is_teacher:
            return
        for month, count in sorted(waiting.items()):
            deadline = periods[month].decide_before
            if not count or not deadline:
                continue
            name = f"Tháng {month[5:]}/{month[:4]}: còn {count} đề nghị điều chỉnh chờ duyệt."
            shown = "/".join(reversed(deadline.split("-")))
            if view.actor.day < deadline:
                view.notice(f"{name} Cần quyết định trước ngày {shown}, là ngày kế toán lập bảng phải thu kỳ sau.")
            else:
                view.notice(f"{name} Đã tới hạn {shown}. Tiền ăn của các trẻ này chưa đối soát được.", "warning")

    @staticmethod
    def remind(view):
        """Nhắc theo mốc của từng lớp đang có trẻ: bàn giao sáng và chốt điểm danh một lần ở mốc khóa."""
        rows = view.scoped_rows(f"""
            SELECT l.id AS _lop,l.ma,n.trang_thai,n.luc_khoa_ngay,n.luc_tao_ban_giao,n.tao_bu,
                   {CONFIG_OF_DAY.format("tra_tu")} AS tra_tu,{CONFIG_OF_DAY.format("tra_den")} AS tra_den,
                   {CONFIG_OF_DAY.format("khoa_ngay")} AS khoa_ngay,{CONFIG_OF_DAY.format("ban_giao")} AS ban_giao,
                   (SELECT count(*) FROM CHUYEN_CAN_NGAY c WHERE c.ngayLop=n.id AND c.trang_thai_dong='Hiệu lực'
                      AND c.ket_qua='Chờ xác minh') AS cho_xac_minh
            FROM LOP l LEFT JOIN NGAY_LOP n ON n.lop=l.id AND n.ngay_hoc=:day
            WHERE EXISTS (SELECT 1 FROM LICH_SU_XEP_LOP x WHERE x.lop=l.id AND {ACTIVE}) ORDER BY l.ma""")
        hour = view.actor.hour
        for row in rows:
            name = "Lớp " + row["ma"]
            if row["luc_tao_ban_giao"]:
                made = row["luc_tao_ban_giao"][11:16]
                view.notice(f"{name}: bản bàn giao sáng " + (f"tạo bù lúc {made} từ dữ liệu có tại mốc {row['ban_giao']}."
                            if row["tao_bu"] else f"ghi lúc {made}."))
            if row["trang_thai"] and row["trang_thai"] != OPEN:
                view.notice(f"{name}: đã chốt điểm danh lúc {(row['luc_khoa_ngay'] or '')[11:16]}.")
            elif row["khoa_ngay"] and hour >= row["khoa_ngay"]:
                waiting = f" Còn {row['cho_xac_minh']} trẻ chờ xác minh." if row["cho_xac_minh"] else ""
                view.notice(f"{name}: đã tới mốc khóa {row['khoa_ngay']}. Rà danh sách rồi bấm chốt một lần.{waiting}",
                            "warning", {"key": "lock", "label": f"Chốt điểm danh {name}", "data": {"lop": row["_lop"]}})
            elif row["khoa_ngay"]:
                view.notice(f"{name}: bàn giao sáng lúc {row['ban_giao']}, khóa ngày lúc {row['khoa_ngay']}.")
        return rows


PERIOD_COLUMNS = ["ky", "lop", "trang_thai", "luc_khoa_ky", "ngay_chua_chot", "cho_xac_minh", "de_nghi_cho", "han_duyet"]


def period_totals(rows):
    """Tỷ lệ chuyên cần chỉ tính trên ngày đã khóa; chưa có ngày khóa thì ghi Không áp dụng.

    Lượt chờ xác minh của ngày đã khóa và đề nghị chờ duyệt được tách riêng (QT-DD-04, YC-DD-04).
    """
    totals = {}
    for row in rows:
        subject = totals.setdefault(row["tre"], {"id": row["tre"], "ma": row["ma"], "ho_ten": row["ho_ten"],
                                                 "ngay_da_khoa": 0, "ngay_co_mat": 0, "ty_le": "Không áp dụng",
                                                 "cho_xac_minh": 0, "de_nghi_cho": 0})
        subject["de_nghi_cho"] += row["cho_duyet"]
        if row["trang_thai"] != OPEN:
            subject["ngay_da_khoa"] += 1
            subject["ngay_co_mat"] += row["ket_qua"] == PRESENT
            subject["cho_xac_minh"] += row["ket_qua"] == UNVERIFIED
            subject["ty_le"] = f"{100 * subject['ngay_co_mat'] / subject['ngay_da_khoa']:.0f}%"
    return list(totals.values())
