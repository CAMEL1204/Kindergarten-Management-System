"""Dữ liệu mẫu tháng 9/2026: tổng hợp toàn trường khớp bảng tính tay docs/testing/doi-chung-bao-cao.md."""
import pytest

# Mọi số dưới đây chép từ bảng tính tay, không lấy từ mã nguồn.
SCHOOL = {("SS", "Toàn trường"): 20, ("CC", "C"): 111, ("SUAT", "Toàn trường"): 222, ("THU", "Toàn trường"): 20_550_000,
          ("CONGNO", "Toàn trường"): 3_600_000}
DEBT_PARTS = {"Phải thu": 23_950_000, "Đã thu và cấn trừ": 20_350_000, "Quá hạn cuối kỳ": 3_600_000}
PRESENT = {"DEMO-HS-19": 20, "DEMO-HS-20": 18, "DEMO-HS-21": 19, "DEMO-HS-22": 15, "DEMO-HS-23": 20, "DEMO-HS-24": 19}
DEBT = {"DEMO-HS-21": 1_300_000, "DEMO-HS-23": 2_300_000}
MEMBER_TABLES = ("CAP_HE_THONG_CON", "LICH_SU_LIEN_HE", "MO_LOP", "DONG_MO_LOP", "THEO_DOI_TRA_MUON", "GIAY_TO_NHAN_SU",
                 "LICH_SU_NHAN_SU", "THONG_BAO_THUC_DON", "GHI_CHU_DONG_BAO_CAO", "TEP_BAO_CAO", "BUT_TOAN_PHAN_BO",
                 "LICH_SU_NHAC_NO")
MONTH = "c.ngay_hoc BETWEEN '2026-09-01' AND '2026-09-30'"


def september(api):
    return [row for row in api.panel("bgh", "14", "school") if row["ky"] == "2026-09"]


def test_school_summary_matches_the_hand_table(api):
    rows = september(api)
    assert {(row["loai"], row["pham_vi"]): row["gia_tri"] for row in rows} == SCHOOL
    assert {row["trang_thai"] for row in rows} == {"Đã duyệt"}  # Tính lại từ nguồn vẫn khớp ảnh chụp.


def test_recalculated_sources_match_the_hand_table(api):
    snapshots = {(row["chi_tieu"], row["pham_vi"]): row for row in api.panel("bgh", "14", "snapshots")
                 if "2026-09" in row["dieu_kien"]}
    expected = {**SCHOOL, **{(name, "Toàn trường"): value for name, value in DEBT_PARTS.items()}}
    assert {key: row["gia_tri"] for key, row in snapshots.items()} == expected
    assert {key: row["gia_tri_hien_tai"] for key, row in snapshots.items()} == expected


def test_september_plan_is_complete(api):
    periods = {row["ky"]: row for row in api.panel("bgh", "14", "report_periods")}
    assert (periods["2026-09"]["bat_buoc"], periods["2026-09"]["da_duyet"], periods["2026-09"]["trang_thai"]) == (5, 5, "Đã đủ")


def test_class_c_attendance_covers_every_school_day(api):
    assert api.rows("SELECT DISTINCT count(*) AS so FROM CHUYEN_CAN_NGAY c WHERE " + MONTH + " GROUP BY tre") == [{"so": 20}]
    present = api.rows(f"""SELECT t.ma,count(*) AS so FROM CHUYEN_CAN_NGAY c JOIN TRE t ON t.id=c.tre
                           WHERE c.ket_qua='Có mặt' AND {MONTH} GROUP BY t.id""")
    assert {row["ma"]: row["so"] for row in present} == PRESENT


@pytest.mark.parametrize("kind", ["Đón", "Trả"])
def test_every_present_day_has_one_trip_each_way(api, kind):
    trips = api.rows("""SELECT t.ma,date(g.luc_thuc_te) AS ngay,count(*) AS so FROM LUOT_GIAO_NHAN g
                        JOIN LICH_SU_XEP_LOP x ON x.id=g.xepLop JOIN TRE t ON t.id=x.tre
                        WHERE g.loai=? AND g.trang_thai='Hợp lệ' AND g.luc_thuc_te<'2026-10-01' GROUP BY 1,2""", kind)
    days = api.rows(f"""SELECT t.ma,c.ngay_hoc AS ngay,1 AS so FROM CHUYEN_CAN_NGAY c JOIN TRE t ON t.id=c.tre
                        WHERE c.ket_qua='Có mặt' AND {MONTH}""")
    key = lambda row: (row["ma"], row["ngay"])
    assert sorted(trips, key=key) == sorted(days, key=key)


@pytest.mark.parametrize("meal", ["Trưa", "Xế"])
def test_meal_sheets_match_attendance_each_day(api, meal):
    rows = api.rows("""SELECT c.ngay_hoc,sum(c.ket_qua='Có mặt') AS co_mat,s.so_ban_dau,s.can_giao,s.thuc_giao,
                         (SELECT sum(co_suat) FROM CHI_TIET_SUAT d WHERE d.bangChot=s.id) AS suat
                       FROM CHOT_SUAT s JOIN BUA_AN b ON b.id=s.bua JOIN CHUYEN_CAN_NGAY c ON c.ngayLop=s.ngayLop
                       WHERE b.bua=? AND c.ngay_hoc<'2026-10-01' GROUP BY s.id""", meal)
    assert len(rows) == 20
    assert all(len({row[key] for key in ("co_mat", "so_ban_dau", "can_giao", "thuc_giao", "suat")}) == 1 for row in rows)


def test_overdue_debt_matches_the_hand_table(api):
    assert {row["ma"]: row["con_no"] for row in api.panel("kt", "13", "overdue")} == DEBT


def test_credit_from_the_overpaid_receipt(api):
    assert api.rows("""SELECT p.so_bien_lai,h.du_con_lai FROM PHIEU_HIEU_LUC h JOIN PHIEU_THU p ON p.id=h.id
                       WHERE p.ngay_thu<'2026-10-01' AND h.du_con_lai<>0""") == [{"so_bien_lai": "BL-0926-02", "du_con_lai": 200_000}]


def test_meal_settlement_of_september(api):
    rows = api.rows("""SELECT t.ma,k.so_tien FROM KHOAN_PHAI_THU k JOIN BANG_PHAI_THU b ON b.id=k.bang JOIN TRE t ON t.id=b.tre
                       JOIN KY_THU y ON y.id=k.kyGoc WHERE k.loai='Quyết toán tiền ăn' AND y.ma='2026-09'""")
    assert {row["ma"]: row["so_tien"] for row in rows} == {"DEMO-HS-20": -60_000, "DEMO-HS-22": -150_000}


def test_seed_covers_bill_states_and_three_periods(api):
    assert {row["ma"] for row in api.rows("SELECT ma FROM KY_THU")} == {"2026-09", "2026-10", "2026-11"}
    states = {row["trang_thai"] for row in api.rows("SELECT DISTINCT trang_thai FROM BANG_PHAI_THU")}
    assert states == {"Nháp", "Chờ duyệt", "Đã duyệt"}


def test_no_empty_table_except_runtime_ones(api):
    assert [name for name in MEMBER_TABLES if not api.rows(f"SELECT 1 FROM {name} LIMIT 1")] == []


def test_attached_sample_file_downloads(api):
    file_id = api.panel("bgh", "14", "report_files")[0]["id"]
    reply = api.http("GET", f"/api/screens/14/files/{file_id}", headers=api.headers("bgh"))
    assert reply.status == 200 and reply.raw.startswith(b"%PDF-")
