"""Đăng nhập, phiên, đổi mật khẩu, quên mật khẩu bằng OTP (UC-01, ma trận chức năng F1.0.1).

Test dùng `fresh` có máy chủ riêng vì chúng làm hỏng phiên, OTP hoặc đồng hồ phiên.
"""
import re
import threading

import pytest

from harness import OWNED, PASSWORD

NEW = "Mat-khau-moi-2"
ACCOUNTS = sorted(OWNED)
FAILED = "Sai tên đăng nhập hoặc mật khẩu."


def login(api, username, password=PASSWORD):
    return api.http("POST", "/api/login", {"ten_dang_nhap": username, "mat_khau": password})


def whoami(api, token):
    return api.http("GET", "/api/demo", headers={"X-Session-Token": token})


def contact_of(api, username, column):
    """Email hoặc SĐT gắn với tài khoản, đọc từ CSDL."""
    if column in {c["name"] for c in api.rows("PRAGMA table_info(TAI_KHOAN)")}:
        return api.value(f"SELECT {column} FROM TAI_KHOAN WHERE ten_dang_nhap=?", username)
    return api.value(f"SELECT n.{column} FROM NHAN_SU n JOIN TAI_KHOAN t ON t.nhanSu=n.id WHERE t.ten_dang_nhap=?", username)


# ---------------------------------------------------------------- đăng nhập
@pytest.mark.parametrize("username", ACCOUNTS)
def test_dang_nhap_dung(api, username):
    reply = login(api, username)
    assert reply.status == 200
    assert len(reply.json["token"]) >= 32
    assert reply.json["account"] == api.value("SELECT id FROM TAI_KHOAN WHERE ten_dang_nhap=?", username)
    assert set(whoami(api, reply.json["token"]).json["roles"]) == OWNED[username]
    assert "mat_khau" not in str(reply.json)


def test_moi_lan_dang_nhap_mot_token(api):
    tokens = {login(api, "vp.ngoc").json["token"] for _ in range(5)}
    assert len(tokens) == 5
    assert all(whoami(api, token).status == 200 for token in tokens)


@pytest.mark.parametrize("password", ["sai", PASSWORD[:-1], PASSWORD + "x", PASSWORD.lower(), PASSWORD.upper(), " " + PASSWORD,
                                      PASSWORD + " ", "", " ", "' OR 1=1 --", "x" * 10_000, "mật khẩu"])
def test_sai_mat_khau(api, password):
    reply = login(api, "vp.ngoc", password)
    assert (reply.status, reply.error) == (401, FAILED), reply


@pytest.mark.parametrize("username", ["khong.co", "", " ", "vp", "vp.ngoc'--", "' OR 1=1 --", "VP.NGOC%", "x" * 5000])
def test_sai_ten_dang_nhap_bao_giong_sai_mat_khau(api, username):
    reply = login(api, username)
    assert (reply.status, reply.error) == (401, FAILED), reply


@pytest.mark.parametrize("value", [None, 1, 1.5, True, [], {}, ["vp.ngoc"]])
@pytest.mark.parametrize("field", ["ten_dang_nhap", "mat_khau"])
def test_dang_nhap_sai_kieu(api, field, value):
    body = {"ten_dang_nhap": "vp.ngoc", "mat_khau": PASSWORD, field: value}
    assert api.http("POST", "/api/login", body).status == 400


@pytest.mark.parametrize("body", [{}, {"ten_dang_nhap": "vp.ngoc"}, {"mat_khau": PASSWORD}])
def test_dang_nhap_thieu_truong(api, body):
    assert api.http("POST", "/api/login", body).status == 400


def test_mat_khau_chi_luu_dang_bam(api):
    hashes = [r["mat_khau_bam"] for r in api.rows("SELECT mat_khau_bam FROM TAI_KHOAN")]
    assert len(set(hashes)) == len(hashes), "Cùng mật khẩu phải khác chuỗi băm (có muối)"
    assert all(re.fullmatch(r"scrypt\$[0-9a-f]{32}\$[0-9a-f]{64,}", h) for h in hashes)
    assert PASSWORD.encode() not in api.snapshot()


# ---------------------------------------------------------------- khóa tài khoản
def test_khoa_tai_khoan_mat_phien_ngay(fresh):
    token = fresh.token("bep")
    fresh.ok("bgh", "01", "account_state", {"id": 6, "trang_thai": "Khóa", "ly_do": "Tạm nghỉ"})
    assert whoami(fresh, token).status == 401
    before = fresh.snapshot()
    assert fresh.do("bep", "10", "menu", {"tuan": "2026-10-19"}, token=token).status == 401
    assert fresh.snapshot() == before
    reply = login(fresh, "bep.thu")
    assert reply.status == 401 and "token" not in reply.json
    fresh.ok("bgh", "01", "account_state", {"id": 6, "trang_thai": "Hoạt động", "ly_do": "Trở lại"})
    assert login(fresh, "bep.thu").status == 200
    assert whoami(fresh, token).status == 401, "Phiên cũ không được sống lại sau khi mở khóa"


def test_tai_khoan_khoa_sai_mat_khau_khong_lo_trang_thai(fresh):
    fresh.ok("bgh", "01", "account_state", {"id": 6, "trang_thai": "Khóa", "ly_do": "Tạm nghỉ"})
    assert login(fresh, "bep.thu", "sai").error == FAILED


# ---------------------------------------------------------------- phiên
@pytest.mark.parametrize("seconds, status", [(0, 200), (240 * 60, 200), (480 * 60 - 1, 200), (480 * 60, 401),
                                             (480 * 60 + 1, 401), (10 ** 7, 401)])
def test_phien_het_han_sau_480_phut(fresh, seconds, status):
    now = [1000.0]
    fresh.app.sessions.clock = lambda: now[0]
    token = fresh.login("vp.ngoc")
    now[0] += seconds
    assert whoami(fresh, token).status == status
    assert fresh.screen("vp", "04", token=token).status == status


def test_dang_xuat_chi_dong_dung_phien(fresh):
    first, second = fresh.login("vp.ngoc"), fresh.login("vp.ngoc")
    assert fresh.http("POST", "/api/logout", headers={"X-Session-Token": first}).status == 200
    assert whoami(fresh, first).status == 401
    assert whoami(fresh, second).status == 200
    before = fresh.snapshot()
    assert fresh.do("vp", "04", "recipient", {"ho_ten": "A", "quan_he": "B", "sdt": "1", "dinh_danh": "2"},
                    token=first).status == 401
    assert fresh.snapshot() == before


def test_dang_xuat_lap_lai(fresh):
    token = fresh.login("vp.ngoc")
    for _ in range(2):
        assert fresh.http("POST", "/api/logout", headers={"X-Session-Token": token}).status == 200
    assert fresh.http("POST", "/api/logout").status == 200


# ---------------------------------------------------------------- đổi mật khẩu
def change(api, token, current=PASSWORD, new=NEW):
    return api.http("POST", "/api/password", {"mat_khau_hien_tai": current, "mat_khau_moi": new},
                    {"X-Session-Token": token} if token else {})


def test_doi_mat_khau(fresh):
    token, other = fresh.login("vp.ngoc"), fresh.login("vp.ngoc")
    bystander = fresh.login("kt.minh")
    reply = change(fresh, token)
    assert reply.status == 200
    assert whoami(fresh, token).status == 401 and whoami(fresh, other).status == 401
    assert whoami(fresh, reply.json["token"]).json["username"] == "vp.ngoc"
    assert whoami(fresh, bystander).status == 200, "Phiên của người khác không bị ảnh hưởng"
    assert login(fresh, "vp.ngoc").status == 401
    assert login(fresh, "vp.ngoc", NEW).status == 200


@pytest.mark.parametrize("current", ["sai", "", None, 5, [], PASSWORD + " "])
def test_doi_mat_khau_sai_mat_khau_hien_tai(fresh, current):
    token = fresh.login("vp.ngoc")
    before = fresh.snapshot()
    reply = change(fresh, token, current)
    assert (reply.status, reply.field) == (400, "mat_khau_hien_tai"), reply
    assert fresh.snapshot() == before and whoami(fresh, token).status == 200


@pytest.mark.parametrize("new", ["", "1234567", None, 12345678, [], {}, PASSWORD],
                         ids=["rỗng", "7_ký_tự", "null", "số", "danh_sách", "đối_tượng", "trùng_cũ"])
def test_doi_mat_khau_moi_khong_hop_le(fresh, new):
    token = fresh.login("vp.ngoc")
    before = fresh.snapshot()
    assert change(fresh, token, new=new).status == 400
    assert fresh.snapshot() == before and login(fresh, "vp.ngoc").status == 200


@pytest.mark.parametrize("new", ["12345678", "123456789", "M" * 128, "mật khẩu có dấu", "8 dấu ☃ "])
def test_doi_mat_khau_tren_bien(fresh, new):
    assert change(fresh, fresh.login("vp.ngoc"), new=new).status == 200
    assert login(fresh, "vp.ngoc", new).status == 200


@pytest.mark.parametrize("token", [None, "rac"])
def test_doi_mat_khau_khi_chua_dang_nhap(fresh, token):
    before = fresh.snapshot()
    assert change(fresh, token).status == 401
    assert fresh.snapshot() == before


# ---------------------------------------------------------------- quên mật khẩu
def forgot(api, contact):
    return api.http("POST", "/api/password/forgot", {"dinh_danh": contact})


def reset(api, contact, otp, new=NEW):
    return api.http("POST", "/api/password/reset", {"dinh_danh": contact, "otp": otp, "mat_khau_moi": new})


VP = "vp.ngoc@demo.mamnon.test"


def code_for(api, account=7):
    """Lấy mã từ kho OTP phía máy chủ, thay cho hộp thư hoặc SMS của người dùng."""
    return api.app.codes.issue(account)


@pytest.mark.parametrize("username", ACCOUNTS)
@pytest.mark.parametrize("column", ["email", "sdt"])
def test_phan_hoi_quen_mat_khau_khong_duoc_chua_otp(fresh, username, column):
    """H3: người chưa đăng nhập không được nhận OTP của tài khoản khác ngay trong phản hồi."""
    value = contact_of(fresh, username, column)
    assert value, "Tài khoản mẫu phải có Email và SĐT"
    reply = forgot(fresh, value)
    assert reply.status == 200
    assert not re.search(r"(?<!\d)\d{6}(?!\d)", reply.raw.decode()), f"Lộ OTP: {reply.json}"


def test_quen_mat_khau_khong_cho_do_tai_khoan(fresh):
    """Phản hồi giống hệt nhau dù Email có gắn với tài khoản hay không."""
    known, unknown = forgot(fresh, VP), forgot(fresh, "khong.co@demo.mamnon.test")
    assert known.status == unknown.status == 200
    assert known.json == unknown.json


@pytest.mark.parametrize("contact", ["", " ", None, 5, [], "abc", "a@", "@b.vn", "a@b", "a b@c.vn", "12345", "1901000001",
                                     "09010000011111", "0901-abc"])
def test_quen_mat_khau_dinh_danh_sai(fresh, contact):
    reply = forgot(fresh, contact)
    assert (reply.status, reply.field) == (400, "dinh_danh"), reply


@pytest.mark.parametrize("contact", [VP, VP.upper(), f"  {VP} "])
def test_dat_lai_mat_khau(fresh, contact):
    session = fresh.login("vp.ngoc")
    reply = reset(fresh, contact, code_for(fresh))
    assert reply.status == 200 and reply.json["ten_dang_nhap"] == "vp.ngoc"
    assert whoami(fresh, session).status == 401, "Phiên cũ phải đóng"
    assert login(fresh, "vp.ngoc").status == 401 and login(fresh, "vp.ngoc", NEW).status == 200


@pytest.mark.parametrize("style", ["{0}", "{a} {b} {c}", "{a}.{b}.{c}", "{a}-{b}-{c}", "+84{1}", "+84 {1}"])
def test_dat_lai_bang_so_dien_thoai(fresh, style):
    phone = contact_of(fresh, "vp.ngoc", "sdt")
    text = style.format(phone, phone[1:], a=phone[:4], b=phone[4:7], c=phone[7:])
    assert reset(fresh, text, code_for(fresh)).status == 200


def test_otp_chi_dung_mot_lan(fresh):
    code = code_for(fresh)
    assert reset(fresh, VP, code).status == 200
    before = fresh.snapshot()
    assert reset(fresh, VP, code, "Mat-khau-khac-3").status == 409
    assert fresh.snapshot() == before


def test_otp_moi_lam_ma_cu_het_hieu_luc(fresh):
    old = code_for(fresh)
    new = code_for(fresh)
    while new == old:
        new = code_for(fresh)
    assert reset(fresh, VP, old).status == 400
    assert reset(fresh, VP, new).status == 200


@pytest.mark.parametrize("seconds, status", [(0, 200), (150, 200), (299, 200), (300, 409), (301, 409)])
def test_otp_het_han_sau_5_phut(fresh, seconds, status):
    now = [1000.0]
    fresh.app.codes.clock = lambda: now[0]
    code = code_for(fresh)
    now[0] += seconds
    before = fresh.snapshot()
    assert reset(fresh, VP, code).status == status
    assert (fresh.snapshot() == before) == (status != 200)


def wrong(code):
    return f"{(int(code) + 1) % 1_000_000:06d}"


@pytest.mark.parametrize("failures, status", [(1, 200), (3, 200), (4, 200), (5, 409), (6, 409)])
def test_otp_toi_da_5_lan_thu(fresh, failures, status):
    code = code_for(fresh)
    for turn in range(failures):
        assert reset(fresh, VP, wrong(code)).status == (400 if turn < 5 else 409)
    assert reset(fresh, VP, code).status == status


@pytest.mark.parametrize("otp", ["", "12345", "1234567", "abcdef", "12 456", "-12345", None, 123456, [], "١٢٣٤٥٦"])
def test_otp_sai_dinh_dang(fresh, otp):
    code_for(fresh)
    before = fresh.snapshot()
    reply = reset(fresh, VP, otp)
    assert (reply.status, reply.field) == (400, "otp"), reply
    assert fresh.snapshot() == before


def test_otp_cua_nguoi_khac(fresh):
    mine = code_for(fresh, 7)
    other = code_for(fresh, 5)
    while other == mine:
        other = code_for(fresh, 5)
    assert reset(fresh, VP, other).status == 400
    assert login(fresh, "vp.ngoc").status == 200


def test_dat_lai_khi_chua_xin_ma(fresh):
    assert reset(fresh, VP, "123456").status == 409
    assert reset(fresh, "khong.co@demo.mamnon.test", "123456").status == 409


@pytest.mark.parametrize("new", ["", "1234567", None, 5])
def test_dat_lai_mat_khau_ngan(fresh, new):
    code = code_for(fresh)
    before = fresh.snapshot()
    assert reset(fresh, VP, code, new).status == 400
    assert fresh.snapshot() == before
    assert reset(fresh, VP, code).status == 200, "Mật khẩu ngắn không được làm mất mã còn hạn"


def test_tai_khoan_khoa_khong_dat_lai_duoc(fresh):
    code = code_for(fresh, 6)
    fresh.ok("bgh", "01", "account_state", {"id": 6, "trang_thai": "Khóa", "ly_do": "Nghỉ"})
    assert reset(fresh, "bep.thu@demo.mamnon.test", code).status == 409


def test_dat_lai_song_song_chi_mot_yeu_cau_thang(fresh):
    code, results = code_for(fresh), []
    threads = [threading.Thread(target=lambda n=n: results.append(reset(fresh, VP, code, f"Mat-khau-{n}xx").status))
               for n in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(results) == 8 and results.count(200) == 1, results
