"""Kiểm tra hạ tầng và các điểm vào cơ bản."""


def test_health_ok(c):
    r = c.get("/api/health")
    assert r.status == 200
    assert r.json == {"ok": True, "foreign_keys": True}


def test_login_known_password(c):
    r = c.login("kt.minh")
    assert r.status == 200 and r.json["account"] == 5 and len(r.json["token"]) >= 32


def test_db_is_isolated_between_tests_a(h):
    h.client.act("12", "period_add", "kt", {"ma": "2027-01", "tu_ngay": "2027-01-01", "den_ngay": "2027-01-31",
                                             "han_nop": "2027-01-10"})
    assert h.db.scalar("SELECT count(*) FROM KY_THU WHERE ma='2027-01'") == 1


def test_db_is_isolated_between_tests_b(h):
    assert h.db.scalar("SELECT count(*) FROM KY_THU WHERE ma='2027-01'") == 0
