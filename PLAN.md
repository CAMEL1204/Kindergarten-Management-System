# Kế hoạch triển khai 

## 1. Ma trận chức năng theo vai trò

- Bao phủ đủ **43 mã xử lý khảo sát** thuộc các nhóm mã `F1.0`–`F1.9`, truy vết đến 14 form trong 7 nhánh BFD. Mỗi dòng gắn mã xử lý, màn hình `MH-01`–`MH-14` và ca UAT liên quan.
- Dùng các cột Hiệu trưởng, Phó hiệu trưởng chuyên môn, Văn phòng, Giáo viên, Kế toán, Bếp và các quyền được cấp riêng. Mỗi ô ghi thao tác, điều kiện lớp/ca/thời điểm và trạng thái **Đáp ứng đủ**, **Một phần**, **Thiếu** hoặc **Chưa kiểm chứng**. Dùng `—` cho vai ngoài phạm vi. Ghi riêng từng thao tác nếu một chức năng có nhiều mức đáp ứng.
- Ghi đổi mật khẩu cá nhân và quên mật khẩu là yêu cầu bổ sung thuộc nhóm quản trị tài khoản. Ghi nhận phụ huynh hiện chưa có tài khoản và việc mở tài khoản phụ huynh thuộc phạm vi mở rộng sau. Trả nhóm theo UC-09 vẫn xuất hiện trong ma trận và được xếp vào đợt sau.

## 2. Mở lớp năm học mới và chuyển tiếp GVCN

1. Văn phòng tạo hồ sơ mở lớp mới theo năm học và nối với lớp năm trước cùng khóa. Hệ thống đưa danh sách trẻ còn học và GVCN hiện tại vào bản nháp.
2. Văn phòng rà soát danh sách, xử lý các trường hợp chuyển lớp, bảo lưu hoặc thôi học rồi trình BGH. Hồ sơ thể hiện lớp nguồn, lớp đích, danh sách chuyển tiếp, ngoại lệ và GVCN đề xuất.
3. Giữ **hai quyết định liên kết** gồm duyệt mở lớp và danh sách trẻ, cùng duyệt phân công GVCN tại MH-07. Lớp chỉ đi vào vận hành khi có cả hai quyết định và đến ngày hiệu lực. Giữ lịch sử sĩ số và phân công từng năm.
4. GVCN theo cùng khóa đến khi tốt nghiệp rồi mới nhận khóa mới. Khi vắng có thời hạn và dự kiến quay lại, giữ GVCN và giao người đứng lớp hoặc trực thay đúng lớp, ngày và ca. Giữ giới hạn 5 ngày làm việc liên tục của đơn nghỉ ngắn. Đợt vắng dài hơn có thể dùng biến động tạm nghỉ ở MH-06 làm căn cứ dạy thay ở MH-07.
5. Khi GVCN nghỉ việc, nghỉ kéo dài hoặc chưa rõ ngày trở lại, BGH có thể duyệt đổi GVCN dài hạn và ghi lý do, người bàn giao, ngày hiệu lực. Khoảng một tháng đến một học kỳ là mốc tham khảo để xem xét.

## 3. Đăng nhập và tài khoản demo

- Mở trang gốc qua server vào form đăng nhập, rồi điều hướng theo quyền tài khoản. Điểm vào dự kiến là BGH → việc chờ duyệt, Văn phòng → MH-04, Giáo viên → MH-08, Kế toán → MH-13, Bếp → MH-11. Giữ đích của link trực tiếp và kiểm tra quyền trước khi quay lại.
- Nới form lên khoảng 480–520 px trên desktop, co trên điện thoại và cho cuộn khi bàn phím mở. Giữ autofill, tách hàng nút khỏi vùng nhập và kiểm tra thao tác bằng Tab/Enter, màn hình nhỏ và trình quản lý mật khẩu.
- Khởi tạo tài khoản theo vai với **một mật khẩu demo ban đầu dùng chung**. Mỗi tài khoản có Email và SĐT giả riêng. Cơ sở dữ liệu demo lưu mật khẩu đã băm. Tệp đăng nhập sinh cục bộ chứa thông tin demo và có đường dẫn riêng trong `.gitignore`. Chạy lại tránh tạo trùng và giữ mật khẩu đã đổi.

## 4. Đổi và quên mật khẩu

- Thêm **Đổi mật khẩu** trong phiên đăng nhập, yêu cầu xác nhận mật khẩu hiện tại. Hiệu trưởng tiếp tục có thể đặt lại mật khẩu tại MH-01.
- Với **Quên mật khẩu**, người dùng nhập Email hoặc SĐT đã gắn với tài khoản mẫu. Server sinh OTP giả lập, lưu tạm kèm hạn sử dụng và giới hạn số lần thử.
- Trong cấu hình demo, hiển thị mã với nhãn **OTP demo** và ghi vào console trình duyệt. Luồng dùng server cục bộ và không tích hợp SMTP/SMS.
- Người dùng nhập OTP và mật khẩu mới. Mã hết hiệu lực sau khi dùng thành công. Xin mã mới làm mã trước hết hiệu lực. Kiểm thử mã đúng, sai, hết hạn, đã dùng và xin lại mã.

## 5. Luồng làm việc của giáo viên

| Bước | Hành vi đã chốt |
| --- | --- |
| Đón sáng và báo nghỉ · MH-08 | Mở đúng lớp/ca, giữ đón từng trẻ và đón nhóm. Báo nghỉ ghi Điện thoại, Zalo hoặc Đơn phụ huynh, người báo, khoảng nghỉ và nội dung. Đính kèm minh chứng để sau. |
| Bàn giao sáng · MH-09 | Hệ thống ghi nhận theo mốc cấu hình. Nếu server tắt qua mốc, khi mở lại tạo bù một lần từ dữ liệu có tại mốc và ghi thời điểm tạo bù. |
| Điểm danh · MH-09 | Menu dùng **Điểm danh**, màn hình dùng **Tình hình đi học trong ngày**. Lấy danh sách từ lượt đón và báo nghỉ, nhắc giáo viên rà và bấm chốt một lần ở mốc khóa ngày. |
| Chốt suất và báo bếp · MH-11 | Nhắc tại từng mốc bữa để giáo viên kiểm tra và xác nhận. Bếp thấy số cần giao sau khi chốt. Phát sinh sau chốt đi qua đề nghị điều chỉnh. |
| Trả từng trẻ · MH-08 | Hiện tên người đủ điều kiện, để ô chọn trống và kiểm tra căn cứ tại giờ trả. **Lựa chọn khác** mở yêu cầu xác minh và duyệt nhận hộ. Trẻ giữ trạng thái **Đã đón** trong khi chờ duyệt. |

## 6. Thứ tự triển khai và nghiệm thu

1. Hoàn thiện ma trận và đối chiếu quyền qua server.
2. Triển khai mở lớp theo năm học, chuyển tiếp danh sách trẻ và GVCN.
3. Hoàn thiện đăng nhập, khởi tạo tài khoản demo, đổi và quên mật khẩu.
4. Cập nhật luồng đón, báo nghỉ, bàn giao, điểm danh, suất ăn và trả từng trẻ.
5. Kiểm thử xuyên suốt qua server. Các ca trọng tâm gồm lớp còn thiếu một quyết định, GVCN vắng và quyền dạy thay hết hạn, đăng nhập có autofill, OTP hết hiệu lực, server mở lại sau mốc bàn giao và người nhận hộ chưa được duyệt.
6. Trong các luồng trên, hãy chủ động đề xuất các điểm tối ưu thao tác (giảm số lần bấm, kế thừa dữ liệu sẵn có, tự động hóa bước trung gian hoặc rút gọn luồng nhập liệu) miễn là giữ đúng nghiệp vụ và không làm phình phạm vi đợt triển khai này.
