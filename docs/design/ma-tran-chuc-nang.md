# Ma trận chức năng theo vai trò

Ma trận phủ đủ **43 mã xử lý khảo sát** thuộc các nhóm `F1.0`–`F1.9`. [BFD](../analysis/diagrams/bfd-toan-he-thong.md) có 7 nhánh cấp 2 và 14 lá cấp 3. Mỗi dòng ma trận gắn mã xử lý, [màn hình tương ứng](screen-map.md) và [ca nghiệm thu](../UAT-feat-ui-prototype.md).

Sidebar và Hàng đợi dùng **Phụ lục B** để đối chiếu quyền mở màn hình. Sidebar chỉ hiện nhóm BFD có ít nhất một mục được cấp. Hàng đợi chỉ hiện nhóm có việc chờ xử lý trong phạm vi của vai trò đang dùng. Tiêu đề màn hình và tên mục điều hướng dùng cùng tên lá BFD. `Application.screen_data` kiểm quyền mở màn hình. `Application.run_action` kiểm vai trò đang hiệu lực và quyền chạy lệnh theo **Phụ lục A** trước khi gọi dịch vụ. Dịch vụ kiểm phạm vi lớp, ngày, ca và trạng thái theo nghiệp vụ. `tests/integration/test_tv1_permission_matrix.py` đối chiếu hai phụ lục, tên màn hình và thứ tự BFD với mã.

## Quy ước

- Mỗi ô ghi thao tác, điều kiện lớp/ca/thời điểm và trạng thái đáp ứng. `—` là vai ngoài phạm vi.
- **Đáp ứng đủ** = có đường thực thi qua server và bằng chứng (test hoặc chạy qua trình duyệt) cho thao tác ghi trong ô. **Một phần** = chạy được một phần, phần còn thiếu ghi ngay sau. **Thiếu** = chưa có đường thực thi. **Chưa kiểm chứng** = có mã nhưng chưa đủ bằng chứng cho toàn bộ kỳ vọng của ca UAT.
- Chức năng có nhiều mức đáp ứng được tách thành nhiều dòng theo thao tác.
- Vai trò: Hiệu trưởng (`bgh`), Phó hiệu trưởng chuyên môn (`deputy`), Văn phòng (`vp`), Giáo viên (`gv`, `gv2`, `gv3`), Kế toán (`kt`), Bếp (`bep`). Quyền cấp riêng có thời hạn tại MH-01: Trực NV08 (`truc`), Duyệt nhận trẻ hộ (`nh`), Duyệt hủy lượt trả (`hy`), Duyệt chuyên cần (`cc`), Duyệt thực đơn (`td`).
- "Lớp/ca" nghĩa là chỉ trên lớp, ngày và khung giờ có phân công đã duyệt (kể cả dạy thay), không trong đơn nghỉ hoặc tạm nghỉ (`TeachingScope.is_teaching`). Quyền cấp riêng chỉ dùng trong lớp và khoảng thời gian được cấp.

## F1.0 Quản trị hệ thống

| Mã · chức năng | MH · UAT | Hiệu trưởng | Phó HT chuyên môn | Văn phòng | Giáo viên | Kế toán | Bếp | Quyền cấp riêng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1.0.1 Quản lý tài khoản, vai trò và phân quyền trực | MH-01 · QT01, QT02 | Tạo, khóa/mở, đặt lại mật khẩu, cấp/thu hồi hệ thống con kiêm nhiệm, cấp/thu hồi quyền theo lớp và khung giờ · **Đáp ứng đủ** | Xem tài khoản, quyền, nhật ký · **Đáp ứng đủ** | Cung cấp biến động nhân sự ở MH-06 làm căn cứ khóa/mở · **Đáp ứng đủ** | — | — | — | Quyền chỉ hiệu lực trong lớp và khoảng giờ được cấp, hết hạn hoặc thu hồi thì mất ngay · **Đáp ứng đủ** |
| F1.0.1 Đăng nhập và điểm vào theo vai *(bổ sung)* | Trang gốc · QT09 | Đăng nhập → Việc hôm nay, có hàng đợi duyệt · **Đáp ứng đủ** | Đăng nhập → Việc hôm nay, có hàng đợi duyệt · **Đáp ứng đủ** | Đăng nhập → Việc hôm nay, mở nhanh MH-04 · **Đáp ứng đủ** | Đăng nhập → Việc hôm nay, mở nhanh MH-08 · **Đáp ứng đủ** | Đăng nhập → Việc hôm nay, mở nhanh MH-13 · **Đáp ứng đủ** | Đăng nhập → Việc hôm nay, mở nhanh MH-11 · **Đáp ứng đủ** | Vai được cấp xuất hiện trong ô đổi vai khi quyền còn hiệu lực · **Đáp ứng đủ** |
| F1.0.1 Đổi mật khẩu cá nhân *(bổ sung)* | Thanh đầu trang, trang gốc · QT09 | Trong phiên, xác nhận mật khẩu hiện tại · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | — |
| F1.0.1 Quên mật khẩu bằng OTP giả lập *(bổ sung)* | Trang gốc · QT09 | Email/SĐT gắn tài khoản → OTP ở cửa sổ máy chủ (hạn 5 phút, 5 lần thử, dùng một lần) · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | — |
| F1.0.2 Quản lý danh mục dùng chung | MH-02 · QT03, QT04, BC01 | Lập, trình, duyệt, ngừng, hủy nháp mọi loại danh mục; duyệt, ngừng lớp · **Chưa kiểm chứng** | như HT · **Chưa kiểm chứng** | Lập lớp, lập kỳ chỉ tiêu mới, hủy kỳ nháp · **Chưa kiểm chứng** | — | Lập, trình, hủy nháp biểu phí và loại miễn giảm · **Chưa kiểm chứng** | — | — |
| F1.0.3 Cấu hình khung giờ vận hành, bữa ăn và mốc chốt | MH-03 · QT06 | Áp dụng phiên cấu hình mới, xác nhận ảnh hưởng lịch · **Chưa kiểm chứng** | như HT · **Chưa kiểm chứng** | — | — | — | — | — |

## F1.1 Quản lý hồ sơ trẻ

| Mã · chức năng | MH · UAT | Hiệu trưởng | Phó HT chuyên môn | Văn phòng | Giáo viên | Kế toán | Bếp | Quyền cấp riêng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1.1.1 Tiếp nhận, đối chiếu trùng và duyệt hồ sơ trẻ | MH-04 · HS01, QT08 | Quyết định tiếp nhận · **Đáp ứng đủ** | Xem · **Đáp ứng đủ** | Lưu nháp, trình duyệt, nhập hàng loạt theo mã đợt · **Đáp ứng đủ** | Xem trẻ lớp/ca · **Đáp ứng đủ** | — | — | — |
| F1.1.2 Theo dõi bổ sung giấy tờ và bàn giao danh sách chờ xếp lớp | MH-04, MH-05 · HS02 | Xem · **Chưa kiểm chứng** | Xem · **Chưa kiểm chứng** | Bổ sung giấy tờ, xem Còn thiếu, bàn giao Chờ xếp · **Chưa kiểm chứng** | — | — | — | — |
| F1.1.3 Cập nhật thông tin nhân thân, giám hộ chính và lịch sử hồ sơ | MH-04 · HS03 | Quyết định sửa ngày sinh, đổi giám hộ chính · **Chưa kiểm chứng** | Xem · **Chưa kiểm chứng** | Sửa hồ sơ, liên hệ, giám hộ; đề nghị sửa ngày sinh/giám hộ chính · **Chưa kiểm chứng** | Xem trẻ lớp/ca · **Chưa kiểm chứng** | — | — | — |
| F1.1.4 Quản lý ủy quyền cố định nhận trẻ | MH-04, MH-08 · HS04 | Xem · **Đáp ứng đủ** | Xem · **Đáp ứng đủ** | Ghi, gia hạn/thay thế, thu hồi; "Đến ngày" tính cả ngày cuối · **Đáp ứng đủ** | Dùng làm căn cứ khi trả, kiểm theo giờ trả · **Đáp ứng đủ** | — | — | Trực NV08 dùng làm căn cứ khi trả · **Đáp ứng đủ** |
| F1.1.5 Đề nghị, ghi nhận và xác nhận lưu ý chăm sóc | MH-04, MH-10 · HS05 | Xem · **Chưa kiểm chứng** | Xác nhận, từ chối · **Chưa kiểm chứng** | Ghi, kết thúc sớm · **Chưa kiểm chứng** | Đề nghị cho trẻ lớp/ca, chuyển phản hồi dị ứng · **Chưa kiểm chứng** | — | Xem cảnh báo theo bữa · **Chưa kiểm chứng** | — |

## F1.2 Xếp lớp và sĩ số

| Mã · chức năng | MH · UAT | Hiệu trưởng | Phó HT chuyên môn | Văn phòng | Giáo viên | Kế toán | Bếp | Quyền cấp riêng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1.2.1 Xếp lớp ban đầu và quản lý danh sách chờ | MH-05 · XL01 | Quyết định xếp lớp · **Chưa kiểm chứng** | như HT · **Chưa kiểm chứng** | Trình xếp lớp, xếp lớp hàng loạt · **Chưa kiểm chứng** | — | — | — | — |
| F1.2.1 Mở lớp năm học mới, chuyển tiếp danh sách trẻ *(bổ sung)* | MH-05 · XL05 | Quyết định mở lớp kèm số QĐ (quyết định thứ nhất) · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | Lập hồ sơ nối lớp năm trước, xử lý chuyển lớp/bảo lưu/thôi học, trình cùng phương án GVCN · **Đáp ứng đủ** | GVCN theo khóa sang lớp mới từ ngày hiệu lực · **Đáp ứng đủ** | — | — | — |
| F1.2.2 Chuyển lớp và giữ lịch sử hai đầu | MH-05 · XL02 | Quyết định · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | Trình chuyển lớp · **Đáp ứng đủ** | — | — | — | — |
| F1.2.3 Quản lý nghỉ dài ngày, bảo lưu, thôi học và quay lại | MH-05 · XL03 | Quyết định · **Chưa kiểm chứng** | như HT · **Chưa kiểm chứng** | Trình biến động · **Chưa kiểm chứng** | — | — | — | — |
| F1.2.4 Tra cứu danh sách theo ngày, đối chiếu hồi tố và tổng hợp sĩ số | MH-05 · XL04 | Xem, xuất · **Một phần** (chỉ tiêu SS tính số cuối kỳ) | như HT · **Một phần** | Tra cứu, xuất, đối chiếu hồi tố · **Một phần** | — | — | — | — |

## F1.3 Điểm danh và chuyên cần

| Mã · chức năng | MH · UAT | Hiệu trưởng | Phó HT chuyên môn | Văn phòng | Giáo viên | Kế toán | Bếp | Quyền cấp riêng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1.3.1 Tạo bảng điểm danh và tự động ghi nhận nghỉ dài ngày | MH-09 · CC01 | Xem · **Một phần** | Xem · **Một phần** | — | Danh sách lấy từ lượt đón và báo nghỉ; trẻ nghỉ dài ngày vẫn trong danh sách lớp, tự ghi Vắng có phép và có ô đếm riêng · **Một phần** | — | — | Duyệt chuyên cần: xem lớp được cấp · **Một phần** |
| F1.3.2 Bàn giao sáng theo mốc, tạo bù khi máy chủ mở lại | MH-09 · CC04 | Xem mốc, lúc ghi và nhãn Tạo bù · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | — | Hệ thống ghi theo mốc cấu hình từ dữ liệu có tại mốc · **Đáp ứng đủ** | — | — | — |
| F1.3.2 Chốt điểm danh một lần ở mốc khóa | MH-09 · CC01, CC04 | Xem · **Đáp ứng đủ** | Xem · **Đáp ứng đủ** | — | Lời nhắc tại mốc khóa và nút chốt một chạm cho lớp/ca · **Đáp ứng đủ** | — | — | — |
| F1.3.2 Xác minh và kết luận trẻ vắng trước mốc khóa | MH-09 · CC01 | Xem · **Đáp ứng đủ** | Xem · **Đáp ứng đủ** | — | Bảng Trẻ chưa đến kèm báo nghỉ; kết luận Vắng có phép hoặc Vắng không phép, ghi căn cứ, rút lại khi ghi nhầm; sau mốc khóa đưa kết luận vào đề nghị điều chỉnh · **Đáp ứng đủ** | — | — | — |
| F1.3.3 Đề nghị và duyệt điều chỉnh chuyên cần sau khóa | MH-09 · CC02 | Quyết định · **Chưa kiểm chứng** | như HT · **Chưa kiểm chứng** | — | Đề nghị cho lớp/ca, đúng ngày · **Chưa kiểm chứng** | — | — | Duyệt chuyên cần: quyết định trong lớp được cấp · **Chưa kiểm chứng** |
| F1.3.4 Tổng hợp và xuất chuyên cần | MH-09 · CC03 | Xem, xuất · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | — | Xem, xuất lớp/ca · **Đáp ứng đủ** | Đọc ngày đã khóa qua MH-12 · **Đáp ứng đủ** | — | — |
| F1.3.4 Khóa kỳ chuyên cần | MH-09 · CC03 | — | — | — | Bảng Khóa kỳ chuyên cần: kỳ tự khóa khi qua mốc khóa của ngày học cuối kỳ (QT-DD-07), không có lệnh khóa. Nêu số ngày chưa chốt, lượt chờ xác minh và đề nghị chờ duyệt · **Đáp ứng đủ** | — | — | Duyệt chuyên cần: xem như GV trong lớp được cấp, được nhắc duyệt trước ngày học đầu kỳ sau (YC-DD-05) · **Đáp ứng đủ** |

## F1.4 Quản lý nhân sự

| Mã · chức năng | MH · UAT | Hiệu trưởng | Phó HT chuyên môn | Văn phòng | Giáo viên | Kế toán | Bếp | Quyền cấp riêng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1.4.1 Lập hồ sơ nhân sự | MH-06 · NS01 | Xem · **Một phần** (xác nhận chỉ áp dụng cho biến động) | Xem · **Một phần** | Thêm, sửa hồ sơ, giấy tờ · **Một phần** | — | — | — | — |
| F1.4.2 Quản lý bằng cấp, chứng chỉ, giấy tờ | MH-06 · NS02 | Xem · **Chưa kiểm chứng** | Xem · **Chưa kiểm chứng** | Ghi, sửa văn bằng và giấy tờ · **Chưa kiểm chứng** | — | — | — | — |
| F1.4.3 Ghi nhận biến động nhân sự | MH-06 · NS03 | Xác nhận biến động · **Chưa kiểm chứng** | như HT · **Chưa kiểm chứng** | Trình biến động; tạm nghỉ làm căn cứ dạy thay ở MH-07 · **Chưa kiểm chứng** | — | — | — | — |
| F1.4.4 Tra cứu và xuất danh sách nhân sự | MH-06 · NS02 | Xem, xuất · **Chưa kiểm chứng** | như HT · **Chưa kiểm chứng** | Tra cứu, xuất · **Chưa kiểm chứng** | — | — | — | — |

## F1.5 Phân công giáo viên

| Mã · chức năng | MH · UAT | Hiệu trưởng | Phó HT chuyên môn | Văn phòng | Giáo viên | Kế toán | Bếp | Quyền cấp riêng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1.5.1 Lập phương án phân công | MH-07 · PC01 | Xem · **Chưa kiểm chứng** | Xem · **Chưa kiểm chứng** | Lập, thêm/sửa dòng nháp, trình · **Chưa kiểm chứng** | — | — | — | — |
| F1.5.2 Duyệt phân công | MH-07 · PC01 | Duyệt hoặc trả lại có ý kiến · **Chưa kiểm chứng** | như HT · **Chưa kiểm chứng** | — | — | — | — | — |
| F1.5.2 Duyệt GVCN lớp mới (quyết định thứ hai) *(bổ sung)* | MH-07 · XL05 | Duyệt phương án GVCN do hồ sơ mở lớp trình; đủ hai quyết định thì lớp vào vận hành · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | Phương án được trình cùng hồ sơ mở lớp · **Đáp ứng đủ** | — | — | — | — |
| F1.5.2 Đổi GVCN dài hạn *(bổ sung)* | MH-07 · PC04 | Duyệt, ghi lý do, người bàn giao, ngày hiệu lực · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | Đề nghị đổi GVCN; cảnh báo khi GVCN chỉ nghỉ ngắn · **Đáp ứng đủ** | — | — | — | — |
| F1.5.3 Xử lý đơn nghỉ ngắn ngày và phân công dạy thay | MH-07 · PC02, PC04 | Duyệt đơn nghỉ, duyệt dạy thay · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | Lập dạy thay theo đơn nghỉ (≤ 5 ngày làm việc) hoặc tạm nghỉ MH-06 · **Đáp ứng đủ** | Gửi đơn nghỉ; GVCN giữ lớp, người dạy thay chỉ có quyền đúng lớp, ngày, ca · **Đáp ứng đủ** | — | — | — |
| F1.5.4 Tra cứu lịch sử và tổng hợp ca | MH-07 · PC03 | Xem · **Chưa kiểm chứng** | Xem · **Chưa kiểm chứng** | Tra cứu, xuất · **Chưa kiểm chứng** | Xem lịch của mình · **Chưa kiểm chứng** | — | — | — |

## F1.6 Học phí

| Mã · chức năng | MH · UAT | Hiệu trưởng | Phó HT chuyên môn | Văn phòng | Giáo viên | Kế toán | Bếp | Quyền cấp riêng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1.6.1 Quản lý biểu phí và miễn giảm | MH-02 · QT05, QT07 | Duyệt biểu phí, quyết định và thu hồi miễn giảm · **Chưa kiểm chứng** | như HT · **Chưa kiểm chứng** | — | — | Lập biểu phí, trình miễn giảm · **Chưa kiểm chứng** | — | — |
| F1.6.2 Lập bảng phải thu | MH-12 · HP01, HP02 | Duyệt hoặc trả lại · **Chưa kiểm chứng** | như HT · **Chưa kiểm chứng** | — | — | Tạo/sửa/đóng kỳ thu. Lập bảng từ biểu phí và miễn giảm đã duyệt, đối soát tiền ăn từ ngày đã khóa, trình và phát hành · **Chưa kiểm chứng** | — | — |
| F1.6.3 Thu tiền và in biên lai | MH-13 · HP03 | Xem · **Chưa kiểm chứng** | Xem · **Chưa kiểm chứng** | — | — | Ghi thu, phân bổ, in và xuất biên lai · **Chưa kiểm chứng** | — | — |
| F1.6.3 Đối chiếu chuyển khoản chờ sao kê | MH-13 · HP04 | — | — | — | — | Chuyển khoản chỉ ghi thu khi đã chọn Đã đối chiếu sao kê; chưa đối chiếu hoặc chưa xác định được trẻ thì máy chủ từ chối, nợ giữ nguyên và chưa có biên lai (UC-07 bước 1) · **Đáp ứng đủ** | — | — |
| F1.6.4 Điều chỉnh và hoàn tiền | MH-13 · HP05, HP06 | Quyết định và hạch toán chứng từ · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | — | — | Cấn trừ dư, trình chứng từ điều chỉnh/hoàn · **Đáp ứng đủ** | — | — |
| F1.6.5 Theo dõi công nợ | MH-13 · HP07 | Xem công nợ, nợ quá hạn và lịch sử nhắc · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | — | — | Tra cứu nợ theo trẻ/kỳ. Danh sách Nợ quá hạn lọc theo lớp, kỳ, trạng thái nhắc và xuất được tệp. Ghi từng lần nhắc kèm kênh, nội dung và số còn nợ lúc nhắc · **Đáp ứng đủ** | — | — |

## F1.7 Thực đơn và suất ăn

| Mã · chức năng | MH · UAT | Hiệu trưởng | Phó HT chuyên môn | Văn phòng | Giáo viên | Kế toán | Bếp | Quyền cấp riêng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1.7.1 Lập và duyệt thực đơn theo ngày, bữa | MH-10 · SA01 | Duyệt hoặc trả lại có ghi chú · **Chưa kiểm chứng** | như HT · **Chưa kiểm chứng** | — | Xem · **Chưa kiểm chứng** | — | Lập phiên, thêm bữa, sửa món nháp, trình · **Chưa kiểm chứng** | Duyệt thực đơn: duyệt toàn trường trong thời hạn · **Chưa kiểm chứng** |
| F1.7.2 Thông báo thực đơn tuần, đối chiếu dị ứng và ghi lịch về sớm | MH-10 · SA01, SA02 | Xem · **Chưa kiểm chứng** | Xem · **Chưa kiểm chứng** | — | Ghi đã thông báo, phản hồi, lịch về sớm cho lớp/ca · **Chưa kiểm chứng** | — | Xem cảnh báo dị ứng · **Chưa kiểm chứng** | — |
| F1.7.3 Chốt danh sách và số suất ăn theo bữa | MH-11 · SA02, CC04 | — | — | — | Lời nhắc tại từng mốc bữa, nút chốt một chạm; chốt một lần mỗi bữa · **Đáp ứng đủ** | — | Thấy số cần giao sau khi lớp chốt, cảnh báo lớp chưa chốt sau mốc · **Đáp ứng đủ** | — |
| F1.7.4 Điều chỉnh suất sau chốt và đối chiếu giao nhận | MH-11 · SA03 | — | — | — | Đề nghị điều chỉnh, ghi thực nhận · **Đáp ứng đủ** | — | Xác nhận điều chỉnh, ghi thực giao · **Đáp ứng đủ** | — |

## F1.8 Đón trả và báo nghỉ

| Mã · chức năng | MH · UAT | Hiệu trưởng | Phó HT chuyên môn | Văn phòng | Giáo viên | Kế toán | Bếp | Quyền cấp riêng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1.8.1 Ghi nhận báo nghỉ | MH-08 · DT01, DT07 | Xem · **Đáp ứng đủ** | Xem · **Đáp ứng đủ** | Ghi, hủy báo nghỉ toàn trường; kênh Điện thoại/Zalo/Đơn phụ huynh, người báo, khoảng nghỉ, nội dung · **Đáp ứng đủ** | như VP cho trẻ lớp/ca · **Đáp ứng đủ**; đính kèm minh chứng · **Thiếu** (đợt sau) | — | — | — |
| F1.8.2 Đón trẻ và chuyển lượt đón sang NV03 | MH-08 · DT02 | Xem · **Đáp ứng đủ** | Xem · **Đáp ứng đủ** | Xem toàn trường · **Đáp ứng đủ** | Đón từng trẻ, đón nhóm tới 35 trẻ, mở đúng lớp/ca · **Đáp ứng đủ** | — | — | Trực NV08: đón trong lớp, khung giờ được cấp · **Đáp ứng đủ** |
| F1.8.3 Xác minh và duyệt nhận trẻ hộ | MH-08 · DT03, DT07 | Quyết định nhận trẻ hộ · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | Xem · **Đáp ứng đủ** | Lựa chọn khác mở yêu cầu, xác minh khi có quyền đối chiếu CCCD; trẻ giữ Đã đón khi chờ · **Đáp ứng đủ** | — | — | Trực NV08: lập, xác minh; Duyệt nhận hộ: quyết định trong lớp được cấp · **Đáp ứng đủ** |
| F1.8.4 Trả từng trẻ | MH-08 · DT04, DT07 | Xem · **Đáp ứng đủ** | Xem · **Đáp ứng đủ** | Xem · **Đáp ứng đủ** | Ô người nhận để trống, chọn theo tên giám hộ/ủy quyền/nhận hộ đã duyệt, kiểm căn cứ tại giờ trả · **Đáp ứng đủ** | — | — | Trực NV08 như GV · **Đáp ứng đủ** |
| F1.8.4 Trả nhóm theo UC-09 | MH-08 · DT04 | — | — | — | Trả tới 35 trẻ một lần, mỗi trẻ có người nhận và giờ giao riêng, ô người nhận để trống; dòng thiếu căn cứ bị chặn riêng và nêu lý do · **Đáp ứng đủ** | — | — | Trực NV08 như GV · **Đáp ứng đủ** |
| F1.8.5 Tra cứu đón trả | MH-08 · DT05 | Tra cứu toàn trường · **Một phần** (MH-14 chưa có chỉ tiêu giao nhận) | như HT · **Một phần** | Tra cứu toàn trường · **Một phần** | Tra cứu lớp/ca, ghi người trông và phương án sau khung trả · **Một phần** | — | — | Trực NV08 như GV · **Một phần** |
| F1.8.6 Hủy lượt giao nhận ghi nhầm | MH-08 · DT06 | Quyết định hủy lượt trả · **Đáp ứng đủ** | như HT · **Đáp ứng đủ** | — | Hủy lượt đón, xin hủy lượt trả · **Đáp ứng đủ** | — | — | Trực NV08 như GV; Duyệt hủy lượt trả: quyết định · **Đáp ứng đủ** |

## F1.9 Báo cáo

| Mã · chức năng | MH · UAT | Hiệu trưởng | Phó HT chuyên môn | Văn phòng | Giáo viên | Kế toán | Bếp | Quyền cấp riêng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1.9.1 Lập và ghi chú báo cáo | MH-14 · BC01, BC02 | Xem bản đã gửi · **Một phần** | như HT · **Một phần** | Lập nháp báo cáo bộ phận · **Một phần** | Lập báo cáo lớp · **Một phần** | Lập báo cáo thu và báo cáo công nợ · **Một phần** | Lập báo cáo suất ăn · **Một phần** | — |
| F1.9.2 Gửi báo cáo | MH-14 · BC02 | — | — | Gửi, khóa ảnh chụp · **Một phần** | như VP · **Một phần** | như VP · **Một phần** | như VP · **Một phần** | — |
| F1.9.3 Xem, phản hồi, duyệt | MH-14 · BC03 | Duyệt hoặc yêu cầu bổ sung, so nguồn khi đổi · **Một phần** | như HT · **Một phần** | — | — | — | — | — |
| F1.9.4 Tổng hợp toàn trường | MH-14 · BC04 | Tổng hợp phiên duyệt mới nhất, xem tiến độ theo kỳ, xuất Excel/CSV, in hoặc lưu PDF · **Một phần** | như HT · **Một phần** | — | — | — | — | — |

## Ngoài phạm vi đợt này

| Nội dung | Ghi nhận |
| --- | --- |
| Tài khoản phụ huynh | Phụ huynh chưa có tài khoản; trao đổi qua nhân sự nhà trường (báo nghỉ qua Điện thoại, Zalo, Đơn phụ huynh). Mở tài khoản phụ huynh thuộc phạm vi mở rộng sau. |
| Minh chứng đính kèm báo nghỉ | Đợt sau. |
| Gửi OTP qua SMTP/SMS | Không tích hợp; Mã OTP chỉ ghi ra cửa sổ máy chủ, không hiện trên màn hình. |

## Tối ưu thao tác

Đã áp dụng trong đợt này, giữ nguyên nghiệp vụ:

| Luồng | Tối ưu | Cách giữ đúng nghiệp vụ |
| --- | --- | --- |
| Đăng nhập | Vào Việc hôm nay của vai, quay lại link trực tiếp sau đăng nhập | Trang gốc kiểm tra vai được mở màn hình trước khi quay lại |
| Mở lớp năm học | Kế thừa trẻ còn học và GVCN lớp năm trước vào bản nháp; lúc trình tự bổ sung trẻ mới vào lớp nguồn; trình hồ sơ đồng thời trình phương án GVCN | Hai quyết định vẫn tách: BGH duyệt mở lớp ở MH-05 và duyệt GVCN ở MH-07 |
| Đổi GVCN dài hạn | Một lệnh tạo phương án Chờ duyệt có dòng thay GVCN, người bàn giao mặc định là GVCN hiện tại | BGH vẫn duyệt; cảnh báo khi GVCN chỉ nghỉ ngắn |
| MH-08 | Mở sẵn lớp khi giáo viên chỉ được giao một lớp; người báo nghỉ gợi ý từ giám hộ và người được ủy quyền; Lựa chọn khác mở thẳng yêu cầu nhận hộ cho đúng lượt đón | Phạm vi lớp/ca vẫn do máy chủ kiểm tra; trẻ giữ Đã đón khi chờ duyệt |
| MH-09 | Bản bàn giao do hệ thống ghi theo mốc; lời nhắc tại mốc khóa có nút chốt một chạm | Chốt vẫn do giáo viên bấm một lần; bản bàn giao chỉ dùng dữ liệu có tại mốc |
| MH-11 | Lời nhắc từng mốc bữa có nút chốt một chạm; bếp thấy số cần giao ngay sau khi lớp chốt | Mỗi bữa chốt một lần, phát sinh sau chốt qua đề nghị điều chỉnh |

Đề xuất cho đợt sau (chưa làm để không mở rộng phạm vi):

- Gợi ý sẵn mã hồ sơ và mã lớp mới từ lớp nguồn và năm học khi lập hồ sơ mở lớp.
- Từ Việc chờ duyệt mở thẳng bản ghi đầu hàng đợi thay vì chỉ mở tab.
- Báo nghỉ một lần cho nhiều trẻ cùng giám hộ (anh chị em) khi phụ huynh báo một tin.
- Giới hạn tần suất xin OTP theo tài khoản khi chuyển sang gửi SMS thật.

## Phụ lục A. Thao tác và vai được chạy (máy chủ kiểm tra)

Viết tắt: HT = Hiệu trưởng, PHT = Phó HT chuyên môn, VP = Văn phòng, GV = Giáo viên, KT = Kế toán, Bếp, Trực = Trực NV08, NH = Duyệt nhận trẻ hộ, HY = Duyệt hủy lượt trả, CC = Duyệt chuyên cần, TD = Duyệt thực đơn. Vai mở được màn hình nhưng không có trong cột cuối thì chỉ xem.

| Màn hình | Thao tác | Tên | Vai được chạy |
| --- | --- | --- | --- |
| MH-01 | `account` | Tạo tài khoản | HT |
| MH-01 | `password` | Đặt lại mật khẩu | HT |
| MH-01 | `account_state` | Khóa hoặc mở tài khoản | HT |
| MH-01 | `subsystem_grant` | Cấp hệ thống con kiêm nhiệm | HT |
| MH-01 | `subsystem_revoke` | Thu hồi hệ thống con | HT |
| MH-01 | `grant` | Cấp quyền | HT |
| MH-01 | `revoke` | Thu hồi quyền | HT |
| MH-02 | `catalog` | Lập mục danh mục | HT, PHT, KT |
| MH-02 | `class` | Lập lớp | HT, PHT, VP |
| MH-02 | `class_approve` | Duyệt hiệu lực lớp | HT, PHT |
| MH-02 | `catalog_submit` | Trình mục danh mục | HT, PHT, KT |
| MH-02 | `catalog_approve` | Duyệt mục danh mục | HT, PHT |
| MH-02 | `catalog_end` | Ngừng áp dụng danh mục | HT, PHT |
| MH-02 | `catalog_cancel` | Hủy nháp danh mục | HT, PHT, KT |
| MH-02 | `class_revise` | Lập kỳ chỉ tiêu mới | HT, PHT, VP |
| MH-02 | `class_end` | Ngừng lớp | HT, PHT |
| MH-02 | `class_cancel` | Hủy hiệu lực lớp nháp | HT, PHT, VP |
| MH-02 | `waiver` | Trình miễn giảm theo trẻ | KT |
| MH-02 | `waiver_decide` | Quyết định miễn giảm | HT, PHT |
| MH-02 | `waiver_revoke` | Thu hồi miễn giảm | HT, PHT |
| MH-03 | `config` | Áp dụng phiên cấu hình mới | HT, PHT |
| MH-04 | `child_edit` | Sửa hồ sơ trẻ | VP |
| MH-04 | `contact_edit` | Sửa người liên hệ | VP |
| MH-04 | `guardian_edit` | Sửa quan hệ giám hộ | VP |
| MH-04 | `guardian_main_request` | Đề nghị đổi giám hộ chính | VP |
| MH-04 | `guardian_main_decide` | Quyết định đổi giám hộ chính | HT |
| MH-04 | `paper_edit` | Sửa giấy tờ | VP |
| MH-04 | `authorization_replace` | Gia hạn hoặc thay thế ủy quyền | VP |
| MH-04 | `care_reject` | Từ chối lưu ý chăm sóc | PHT |
| MH-04 | `care_end` | Kết thúc sớm lưu ý chăm sóc | VP |
| MH-04 | `intake` | Lưu nháp hồ sơ tiếp nhận | VP |
| MH-04 | `intake_submit` | Trình duyệt hồ sơ tiếp nhận | VP |
| MH-04 | `intake_decide` | Quyết định tiếp nhận | HT |
| MH-04 | `paper` | Bổ sung giấy tờ | VP |
| MH-04 | `authorization` | Ghi ủy quyền cố định | VP |
| MH-04 | `authorization_revoke` | Thu hồi ủy quyền | VP |
| MH-04 | `care` | Ghi lưu ý chăm sóc | VP, GV |
| MH-04 | `care_confirm` | Xác nhận lưu ý chăm sóc | PHT |
| MH-04 | `guardian` | Thêm giám hộ | VP |
| MH-04 | `recipient` | Thêm người được ủy quyền | VP |
| MH-04 | `birthdate_request` | Đề nghị sửa ngày sinh | VP |
| MH-04 | `birthdate_decide` | Quyết định sửa ngày sinh | HT |
| MH-05 | `placement` | Trình xếp lớp hoặc biến động | VP |
| MH-05 | `placement_decide` | Quyết định xếp lớp | HT, PHT |
| MH-05 | `opening` | Lập hồ sơ mở lớp năm học | VP |
| MH-05 | `opening_line` | Xử lý trẻ trong danh sách chuyển tiếp | VP |
| MH-05 | `opening_submit` | Trình mở lớp và GVCN | VP |
| MH-05 | `opening_decide` | Quyết định mở lớp | HT, PHT |
| MH-06 | `staff` | Thêm hồ sơ nhân sự | VP |
| MH-06 | `credential` | Ghi văn bằng | VP |
| MH-06 | `staff_edit` | Sửa hồ sơ nhân sự | VP |
| MH-06 | `credential_edit` | Sửa thông tin văn bằng | VP |
| MH-06 | `staff_paper` | Bổ sung giấy tờ nhân sự | VP |
| MH-06 | `staff_paper_edit` | Sửa giấy tờ nhân sự | VP |
| MH-06 | `staff_change` | Trình biến động nhân sự | VP |
| MH-06 | `staff_confirm` | Xác nhận biến động | HT, PHT |
| MH-07 | `plan` | Lập phương án | VP |
| MH-07 | `assignment` | Thêm dòng phân công hoặc dạy thay | VP |
| MH-07 | `assignment_edit` | Sửa hoặc bỏ dòng nháp | VP |
| MH-07 | `plan_submit` | Trình phương án | VP |
| MH-07 | `homeroom_change` | Đề nghị đổi GVCN dài hạn | VP |
| MH-07 | `plan_decide` | Duyệt hoặc trả lại phương án | HT, PHT |
| MH-07 | `leave` | Gửi đơn nghỉ ngắn | GV |
| MH-07 | `leave_decide` | Quyết định đơn nghỉ | HT, PHT |
| MH-07 | `substitute_decide` | Quyết định dạy thay | HT, PHT |
| MH-08 | `late_pickup_note` | Ghi người tiếp tục trông và phương án | GV, Trực |
| MH-08 | `absence_cancel` | Hủy báo nghỉ | VP, GV |
| MH-08 | `absence` | Ghi báo nghỉ | VP, GV |
| MH-08 | `trip` | Ghi lượt đón hoặc trả | GV, Trực |
| MH-08 | `group_arrival` | Ghi đón theo nhóm | GV, Trực |
| MH-08 | `group_departure` | Ghi trả theo nhóm | GV, Trực |
| MH-08 | `cancel` | Hủy lượt đón hoặc xin hủy lượt trả | GV, Trực |
| MH-08 | `cancel_decide` | Quyết định hủy lượt trả | HT, PHT, HY |
| MH-08 | `pickup_request` | Lập yêu cầu nhận trẻ hộ | GV, Trực |
| MH-08 | `pickup_verify` | Xác minh người nhận hộ | GV, Trực |
| MH-08 | `pickup_decide` | Quyết định nhận trẻ hộ | HT, PHT, NH |
| MH-09 | `lock` | Chốt điểm danh ngày | GV |
| MH-09 | `absence_conclude` | Kết luận trẻ vắng | GV |
| MH-09 | `attendance_request` | Đề nghị điều chỉnh hoặc bỏ căn cứ báo nghỉ | GV |
| MH-09 | `attendance_decide` | Quyết định điều chỉnh sau khóa | HT, PHT, CC |
| MH-10 | `dish_edit` | Sửa món trong thực đơn nháp | Bếp |
| MH-10 | `menu` | Lập phiên thực đơn | Bếp |
| MH-10 | `meal` | Thêm bữa ăn vào thực đơn | Bếp |
| MH-10 | `menu_submit` | Trình thực đơn | Bếp |
| MH-10 | `menu_decide` | Quyết định thực đơn | HT, PHT, TD |
| MH-10 | `announce` | Ghi đã thông báo thực đơn | GV |
| MH-10 | `meal_feedback` | Ghi phản hồi hoặc lịch về sớm | GV |
| MH-11 | `meal_count` | Chốt suất theo chuyên cần | GV |
| MH-11 | `meal_adjust` | Đề nghị điều chỉnh suất | GV |
| MH-11 | `meal_confirm` | Xác nhận điều chỉnh suất | Bếp |
| MH-11 | `meal_send` | Ghi số thực giao của bếp | Bếp |
| MH-11 | `meal_receive` | Ghi số thực nhận | GV |
| MH-12 | `period_add` | Tạo kỳ thu | KT |
| MH-12 | `period_edit` | Cập nhật kỳ thu | KT |
| MH-12 | `period_close` | Đóng kỳ thu | KT |
| MH-12 | `bill` | Lập bảng phải thu | KT |
| MH-12 | `reconcile` | Đối soát tiền ăn vào bảng nháp | KT |
| MH-12 | `bill_submit` | Trình bảng phải thu | KT |
| MH-12 | `bill_decide` | Duyệt hoặc trả lại bảng thu | HT, PHT |
| MH-12 | `bill_publish` | Phát hành bảng phải thu | KT |
| MH-13 | `receipt` | Ghi thu và phát hành biên lai | KT |
| MH-13 | `credit` | Cấn trừ dư kỳ sau | KT |
| MH-13 | `debt_reminder` | Ghi lần nhắc nợ cho bảng quá hạn còn nợ | KT |
| MH-13 | `voucher` | Trình chứng từ điều chỉnh hoặc hoàn | KT |
| MH-13 | `voucher_decide` | Quyết định và hạch toán chứng từ | HT, PHT |
| MH-14 | `report` | Lập hồ sơ báo cáo. Chỉ GV có phân công phù hợp được tiếp nhận bàn giao định kỳ | VP, GV, KT, Bếp |
| MH-14 | `report_edit` | Cập nhật nháp hoặc lập phiên mới của hồ sơ đang phụ trách, gồm ghi chú theo dòng và tệp đính kèm | VP, GV, KT, Bếp |
| MH-14 | `report_send` | Gửi và khóa ảnh chụp | VP, GV, KT, Bếp |
| MH-14 | `report_decide` | Duyệt hoặc yêu cầu bổ sung | HT, PHT |

## Phụ lục B. Màn hình được mở theo vai (máy chủ kiểm tra)

Vai trò dùng mã hiện hành. HT = `bgh`, PHT = `deputy`, VP = `vp`, GV = `gv`/`gv2`/`gv3`, KT = `kt`, Bếp = `bep`. Các quyền chuyên trách `truc`, `nh`, `hy`, `cc`, `td` chỉ dùng được trong thời gian hiệu lực. HT phụ trách các thao tác quản trị tài khoản.

Bảng theo thứ tự lá của BFD và áp dụng cho điều hướng, mở màn hình và đọc dữ liệu màn hình. Quyền thực hiện lệnh áp dụng theo Phụ lục A.

| Màn hình | Lá BFD trên menu | Vai mở được |
| --- | --- | --- |
| MH-01 | Quản trị tài khoản | HT |
| MH-03 | Thiết lập cấu hình vận hành | HT, PHT |
| MH-02 | Cập nhật danh mục dùng chung | HT, PHT, VP, KT |
| MH-04 | Quản lý hồ sơ trẻ | HT, PHT, VP, GV |
| MH-05 | Quản lý xếp lớp | HT, PHT, VP |
| MH-08 | Quản lý giao nhận trẻ | VP, GV, Trực, NH, HY |
| MH-09 | Quản lý chuyên cần | GV, CC |
| MH-06 | Quản lý hồ sơ nhân sự | HT, PHT, VP |
| MH-07 | Quản lý phân công giảng dạy | HT, PHT, VP, GV |
| MH-14 | Quản lý báo cáo | HT, PHT, VP, GV, KT, Bếp |
| MH-12 | Lập bảng phải thu | HT, PHT, KT |
| MH-13 | Quản lý thanh toán học phí | HT, PHT, KT |
| MH-10 | Quản lý thực đơn | HT, PHT, GV, Bếp, TD |
| MH-11 | Quản lý suất ăn | GV, Bếp |
