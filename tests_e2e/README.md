# Bộ test E2E trên trình duyệt

Test viết bằng Python với `pytest-playwright`, theo Page Object Model. Mọi thao tác cần kiểm được làm trên Chrome thật, gọi máy chủ HTTP thật và ghi vào CSDL SQLite thật.

## Chạy

```powershell
python -m pip install pytest pytest-playwright pytest-xdist openpyxl
```

```powershell
python -X utf8 -m pytest tests_e2e -c tests_e2e/pytest.ini -n 8
```

Bộ test dùng Google Chrome đã cài trên máy (`--browser-channel=chrome`), không tải thêm trình duyệt. Chọn theo mức rủi ro bằng `-m p0` tới `-m p3`, chọn theo tên bằng `-k`. Thêm `--headed` để xem trình duyệt chạy.

Test đỏ là lỗi thật đã ghi trong [báo cáo](../docs/test-report-e2e.md). Không nới test để chuyển xanh.

## An toàn dữ liệu

- Mỗi tiến trình có một máy chủ riêng trên `127.0.0.1` (cổng ngẫu nhiên) và một CSDL trong thư mục tạm. CSDL được khôi phục trước mỗi test.
- Bộ test so mã băm của `src/`, `prototype/`, `database/`, `config/` lúc bắt đầu và lúc kết thúc. Có thay đổi thì cả lần chạy báo lỗi, nên không sửa các thư mục này khi đang chạy.
- Tài khoản và dữ liệu đều là dữ liệu mẫu. Mã OTP đọc từ nhật ký máy chủ.
- Ảnh chụp khi đỏ nằm ở `artifacts/playwright/`, không đưa lên git và bị xóa ở lần chạy sau.

## Cấu trúc

| Tệp | Nội dung |
| --- | --- |
| `conftest.py` | Máy chủ, CSDL, trình duyệt cho từng vai; tự báo đỏ khi trang có lỗi JavaScript hoặc máy chủ trả mã 5xx |
| `pages/entry.py`, `screen.py`, `drawer.py`, `screens.py` | Page Object: đăng nhập, khung màn hình, ngăn kéo, 14 màn hình |
| `test_00_server.py` | Nhiều máy mở hệ thống cùng lúc |
| `test_01_actions.py` | Mọi thao tác trong Phụ lục A chạy đúng; mọi vai được phép đều có nút |
| `test_02_login.py`, `test_03_roles.py` | Đăng nhập, mật khẩu, phiên; ma trận vai × màn hình, thu hồi quyền, tự duyệt |
| `test_04_fields.py` | Giá trị sai và rỗng trên từng ô của từng biểu mẫu |
| `test_10_handoff.py`, `test_11_fees.py` | Đón trả; học phí |
| `test_20` đến `test_24` | Chuyên cần, suất ăn, hồ sơ trẻ, nhân sự, báo cáo, trình tự nhiều bước |
| `test_30_catalog.py` | Danh mục, mốc giờ, thực đơn, nhập và xuất tệp |
| `test_40_ui.py` | Tìm, lọc, bàn phím, màn hẹp, mất mạng, ký tự HTML |
| `test_50_flows.py` | Luồng nối nhiều màn hình |

## Quy ước khi thêm test

- Kết quả mong đợi lấy từ `docs/`, không lấy từ `src/`.
- Dựng bối cảnh bằng `tests_backend/cases.py`; bước cần kiểm thì làm trên trình duyệt qua Page Object.
- Không dùng `skip`, `xfail`, `sleep`, `wait_for_timeout`. Chờ bằng `expect(...)` hoặc chờ đúng phản hồi HTTP.
- Đổi ngày giờ bằng `api.at(ngày, giờ)`, không qua địa chỉ trang.
- Test cố ý ngắt mạng dùng fixture `allow_offline`; cố ý cho máy chủ lỗi dùng `allow_5xx`.
