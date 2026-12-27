# Bộ kiểm thử

| Thư mục | Nội dung | Lệnh chạy từ gốc repo |
| --- | --- | --- |
| `unit/`, `integration/` | Quy tắc nghiệp vụ, hợp đồng giữa hai phân hệ, giao dịch trên CSDL tạm | `python -m unittest discover -s tests -t .` |
| `test_architecture.py`, `test_test_matrix.py` | Ranh giới tầng, ma trận ca khớp test đang có | Chạy cùng lệnh trên |
| `ui/` | Khung ứng dụng và ô ngày giờ, chạy trên Microsoft Edge | `node tests/ui/sidebar.test.js`, `node tests/ui/business-clock.test.js` |
| `api/` | Mọi thao tác qua HTTP: đầu vào, quyền, trạng thái, tiền, luồng liên phân hệ | `python -X utf8 tests/api/run.py -n 8` |
| `e2e/` | Thao tác thật trên Chrome theo Page Object | `python -X utf8 -m pytest tests/e2e -c tests/e2e/pytest.ini -n 8` |

Ràng buộc của CSDL được kiểm riêng bằng `python -I database/test_constraints.py`.

- Bộ `api/` cần `pytest`. Bộ `e2e/` cần thêm các gói ghi trong [e2e/README.md](e2e/README.md). Các bộ còn lại chỉ dùng thư viện chuẩn.
- Mỗi bộ dựng CSDL tạm riêng, không đụng CSDL demo.
- Chạy `api/` và `e2e/` lần lượt, không chạy cùng lúc. Không sửa `src/`, `prototype/`, `database/`, `config/` khi đang chạy.
- Ca kiểm thử theo nghiệp vụ: [ma trận ca](../docs/testing/ma-tran-kiem-thu.md), [kịch bản nghiệm thu](../docs/testing/uat.md), [bảng tính tay báo cáo](../docs/testing/doi-chung-bao-cao.md).
