"""Hồi quy quanh L17: giờ nghiệp vụ chỉ nhận đúng HH:MM, không nhận múi giờ.

Ca tái hiện gốc là test_10 `test_gia_tri_sai_bi_tu_choi`, nhãn `múi_giờ`. Ở đó các trường khác là giá trị mẫu.
Ở đây mọi trường khác đều hợp lệ, nên giờ sai mà lọt qua thì thao tác được ghi thật.
"""
import argparse
import json

import pytest

from cases import CASES
from contract import ACTIONS
from harness import ROOT

ZONES = ["+07:00", "-07:00", "+00:01", "-00:01", "+23:59", "-23:59", "+07:00:30", "+07:00:00.000001"]
BAD = [*("07:30" + zone for zone in ZONES), "00:00+07:00", "23:59-07:00", "07:30Z", "07:30+00:00", "07:30-00:00",
       "07:30+0700", "07:30+07", "07:30 +07:00", "T07:30", "07:30:00", "07:30:00+07:00", "07:30.5", "07:30\n", " 07:30",
       "07:30 ", "7:30", "07:3", "007:30", "24:00", "23:60", "-1:00", "0730", "07", "07.30", "07-30", ":", "", " ",
       "٠٧:٣٠", "０７:３０", "sáng", None, 730, 7.5, True, [], {}, b"07:30"]


def parse(value):
    from src.shared.dates import parse_time
    return parse_time(value)


def rejected(value):
    from src.shared.errors import ValidationError
    with pytest.raises(ValidationError, match="Giờ phải có dạng HH:MM."):
        parse(value)


@pytest.mark.parametrize("value", BAD, ids=repr)
def test_gio_sai_dang(value):
    rejected(value)


def test_du_1440_phut_trong_ngay():
    """Mọi phút trong ngày được nhận và giữ nguyên; mọi cặp số khác trong 00:00-99:99 thì không."""
    accepted = 0
    for number in range(10_000):
        value = f"{number // 100:02}:{number % 100:02}"
        if number // 100 < 24 and number % 100 < 60:
            assert parse(value) == value
            accepted += 1
        else:
            rejected(value)
    assert accepted == 1440


TIMES = [pytest.param(action, field.name, id=f"{action.id}-{field.name}")
         for action in ACTIONS for field in action.fields if field.kind == "h"]


def test_con_du_truong_gio():
    assert len(TIMES) == 18


@pytest.mark.parametrize("zone", ["+07:00", "-07:00", "+07:00:30"])
@pytest.mark.parametrize("action, name", TIMES)
def test_than_hop_le_chi_sai_gio(api, action, name, zone):
    role, body = CASES[action.screen, action.key](api)
    valid = body.get(name) or "07:30"
    api.refused(400, role, action.screen, action.key, {**body, name: valid + zone}, field=name)


@pytest.mark.parametrize("value", ["07:30+07:00", "07:30-07:00", "07:30:00"])
def test_dong_ho_dong_lenh_khong_nhan_mui_gio(value):
    """Gọi thẳng bước kiểm tham số: gọi main thì bản chưa sửa sẽ mở máy chủ thật."""
    from src.presentation.http_server import clock_argument
    with pytest.raises(argparse.ArgumentTypeError):
        clock_argument(parse)(value)


@pytest.mark.parametrize("value, valid", [("07:30", True), ("07:30+07:00", False), ("07:30-07:00", False)])
def test_dong_ho_trong_tep_cau_hinh(tmp_path, value, valid):
    from src.shared.config import load_settings
    from src.shared.errors import AppError
    data = json.loads((ROOT / "config" / "appsettings.json").read_text(encoding="utf-8"))
    data["demo"]["business_time"] = value
    path = tmp_path / "appsettings.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    if valid:
        assert load_settings(path).demo.business_time == value
    else:
        with pytest.raises(AppError):
            load_settings(path)
