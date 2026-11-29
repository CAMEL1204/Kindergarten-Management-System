# Tiến độ prototype

## Quy chuẩn dùng lại khi tiếp tục

- Mở [danh sách màn hình](index.html) khi đã có trang mục lục. Mỗi màn ở `prototype/mh-XX/` với HTML và JS riêng. Mọi màn dùng `shared/base.css` cho token và component gốc, `shared/styles.css` cho phần mở rộng chung. Các kiểu riêng của MH-04 và MH-09 nằm trong `shared/styles.css` và được giới hạn bằng `data-screen`.
- Sidebar 248 px theo nhóm Hồ sơ & lớp, Vận hành trong ngày, Nhân sự & lịch, Học phí, Báo cáo, Quản trị. Dưới 1024 px mở bằng Menu. Topbar chọn vai trò; sau tiêu đề là ngữ cảnh, tab, bộ lọc, bảng và drawer. Ưu tiên nhãn tiếng Việt, không có dữ liệu thật.
- Be Vietnam Pro, nền #F8FAFC, panel trắng, xanh ngọc #0F766E, focus #1D4ED8. Dùng lớp badge neutral/info/pending/success/warning/danger/locked; trạng thái luôn có chữ. Form 44 px, drawer native modal khoảng 560 px, tiêu đề và footer cố định, nội dung cuộn, trả focus khi đóng.
- Ngày dd/MM/yyyy, giờ HH:mm, kỳ MM/yyyy, tiền nguyên VND. Giữ tab/ngữ cảnh khi đóng drawer. Quyền theo vai trò, trạng thái và phạm vi; kiểm tra lại ở thao tác. GV giới hạn lớp; BGH và người được giao quyền có điều kiện riêng. Các vai trò: BGH, VP, GV, KT, bếp, trực NV08 và người được giao duyệt theo nghiệp vụ.
- Dữ liệu demo ưu tiên seed SQLite; thêm dữ liệu giả để trình diễn các nhánh. Dùng tham chiếu nghiệp vụ cho điều hướng chéo. Dữ liệu và quyền demo phía trình duyệt, chưa nối SQLite. Kiểm tra cú pháp JS, hành vi cốt lõi và đường dẫn từng màn trước khi đánh dấu.
- Khi nhận `continue`, đọc tệp này và mở đúng dòng màn kế tiếp trong screen map nếu cần chi tiết. Sau mỗi màn, đánh dấu và ghi ca kiểm thử rồi mới chuyển màn khác.

## Danh sách và ca cần có

- [x] MH-01 · Tài khoản & phân quyền. Tài khoản hoạt động/khóa, cấp/thu hồi quyền trực, duyệt nhận hộ, duyệt hủy trả, duyệt chuyên cần độc lập; lớp/ca/hiệu lực; lịch sử khóa/mở theo biến động nhân sự; hạn chế nghỉ ngắn. Qua kiểm tra vai trò, tab và drawer bằng Node.
- [x] MH-02 · Danh mục dùng chung. Tab trường, lớp, biểu phí & miễn giảm. Phiên nháp → trình → duyệt, ngừng/hết hiệu lực; biểu phí đã dùng tạo phiên mới; trần sĩ số, đổi lịch nghỉ; danh mục báo cáo; miễn giảm tiền/% theo trẻ/kỳ, từ chối/thu hồi, người lập không tự duyệt. Qua kiểm tra vai trò, tab và drawer bằng Node.
- [x] MH-03 · Cấu hình vận hành. Phiên hiệu lực, mốc đón/trả, bàn giao, khóa, chốt sáng/trưa/xế; nguồn và định mức từng bữa; kiểm thứ tự, giữ phiên đã gắn với ngày phát sinh; chốt sáng demo 07:45. Qua kiểm tra các phiên và ngữ cảnh ngày bằng Node.
- [x] MH-04 · Hồ sơ trẻ & tiếp nhận. Đã có prototype riêng; rà soát, nối Sidebar. T01 giữ mã khi tái nhập, TN01/TN02; hồ sơ trùng, giấy tờ và đủ điều kiện đi học tách khỏi duyệt; quyền sửa/duyệt ngày sinh, giám hộ và lưu ý. Ủy quyền nhập/hiện ngày hết hạn bao gồm ngày cuối, lưu ngày kế tiếp; thu hồi hết hiệu lực tức thì. Đã nối Sidebar và bổ sung ghi/thu hồi giấy ủy quyền.
- [x] MH-05 · Xếp lớp & sĩ số. Chờ xếp, danh sách ngày, biến động, tổng hợp kỳ; xếp/chuyển/quay lại, nghỉ dài/bảo lưu/thôi học; vượt trần chặn, lệch nhóm tuổi/vượt chỉ tiêu/thiếu GV cảnh báo; hồ sơ thiếu điều kiện bị chặn; hồi tố có ngày ghi/hiệu lực, lý do, liên kết MH-09/MH-12/MH-14. Qua kiểm tra danh sách, vai trò và drawer bằng Node.
- [x] MH-06 · Hồ sơ nhân sự. Hồ sơ, giấy tờ, văn bằng và biến động; nghi trùng/quay lại, hạn chứng chỉ 30 ngày, đủ điều kiện đứng lớp; xác nhận tạm/nghỉ việc theo hiệu lực, ảnh hưởng tài khoản và lịch; nghỉ ngắn tối đa 5 ngày sang MH-07. Qua kiểm tra danh sách, điều hướng và drawer bằng Node.
- [x] MH-07 · Phân công & lịch. Phương án, lịch hiệu lực, lịch tôi, đơn nghỉ, dạy thay; lập/trình/duyệt/trả lại; trùng ca hoặc chủ nhiệm chặn; thiếu định mức cảnh báo. PA02 hiệu lực 15/10. Dạy thay có đúng một căn cứ đơn nghỉ hoặc tạm nghỉ NV04, đúng giáo viên/khoảng vắng, chặn tự duyệt. Qua kiểm tra lịch, tab vai trò và drawer bằng Node.
- [x] MH-08 · Đón trả & báo nghỉ. Đã có nghiệp vụ. Chỉ tích hợp Sidebar/điều hướng, giữ nguyên luật và thao tác hiện có. Đã tích hợp Sidebar chung.
- [x] MH-09 · Chuyên cần. Đã có prototype riêng; rà soát, nối Sidebar. Theo ngày/tổng hợp kỳ/điều chỉnh, mốc 08:30/09:00, bản bàn giao giữ nguyên, nguồn GN/BN, đổi kết quả hoặc ghi đúng lớp, giữ một dòng hiệu lực, kiểm xung đột phiên. Đã nối Sidebar và chuyển ngữ cảnh chuyên cần/giao nhận.
- [x] MH-10 · Thực đơn tuần. Lập/trình/duyệt/trả lại/phát thông báo; dị ứng, chế độ ăn, về sớm theo trẻ/ngày/bữa; đổi sau thông báo cảnh báo liên hệ lại. Chuyển đúng lớp/ngày/bữa/mã chốt sang MH-11 rồi quay về bối cảnh gốc. Có luồng trình/duyệt/thông báo và truyền ngữ cảnh đến MH-11.
- [x] MH-11 · Suất ăn theo bữa. GV chốt/lập điều chỉnh/ghi nhận; bếp xác nhận đủ/một phần/từ chối và ghi giao. Chốt 0 → +1 → cần/giao/nhận 1. Chặn giảm quá số cần, phân biệt giảm được duyệt và thiếu thực nhận, một phiếu cuối mỗi bảng chốt. Có ca chốt 0 → điều chỉnh +1 và một phiếu giao nhận; đã thử drawer chuyển từ MH-10 qua tham số.
- [x] MH-12 · Bảng phải thu & đối soát tiền ăn. KT lập/đối soát/trình/phát hành; BGH duyệt/trả lại. Kỳ gốc/xử lý, giá biểu phí, miễn giảm âm và hiệu lực, ngày có mặt đã khóa, treo theo trẻ, nghỉ dài thu đủ, nợ cũ riêng, cấn dư có tách khỏi khoản thu; kiểm trùng trẻ/kỳ. Qua kiểm tra các tab, phạm vi vai trò và căn cứ đối soát bằng Node.
- [x] MH-13 · Thu tiền, biên lai & công nợ. KT ghi thu/in; thiếu/gộp kỳ/quá hạn/CK chờ đối chiếu; 4.000.000 → 3.700.000 phân bổ + 300.000 dư; cấn kỳ sau hoặc hoàn khi thôi học, phiếu nguồn và không khoản gốc, giữ biên lai; BGH duyệt/từ chối có lý do, lịch sử và dư còn tính từ sử dụng. Có luồng ghi thu, đối chiếu, cấn và hoàn dư có; qua kiểm tra các tab và drawer bằng Node.
- [x] MH-14 · Báo cáo. Của tôi/đã nhận/tổng hợp; đúng bộ phận/quyền, nháp riêng người lập; gửi, yêu cầu bổ sung, duyệt, xuất. BC01 phiên 1 sĩ số B=0, nguồn đổi thành 1, giữ bản duyệt/cờ cập nhật, gửi phiên 2; so điều kiện lọc, khóa và phiên nguồn. Kiểm trùng định kỳ; đột xuất có mã riêng. Qua kiểm tra hộp báo cáo, tổng hợp và drawer bằng Node.


## Chốt tích hợp

- Đã ghép Sidebar theo vai trò cho 14 màn. Mở từ `prototype/index.html`, hoặc chọn từng mục có quyền trên Sidebar. MH-08 giữ luồng hiện có và nhận tham số tra cứu.
- MH-04 bổ sung lập đợt tiếp nhận nháp và ghi/thu hồi giấy ủy quyền. MH-09 bổ sung xác minh trong ngày mở và thao tác khóa ngày mẫu.
- Node đã kiểm tra cú pháp, khởi tạo, tab, drawer, vai trò, đường dẫn và luồng mẫu từng màn. Ca liên màn kiểm tra gồm MH-09 → MH-08 theo trẻ/lớp/ngày và MH-10 ↔ MH-11 theo lớp/ngày/bữa/bảng chốt. Ca số liệu gồm chốt 0 rồi tăng 1, cấn/hoàn 300.000 đ và BC01 đổi nguồn 0 → 1 mà giữ phiên duyệt cũ.
- Dữ liệu thay đổi lưu trong phiên của từng trang. Liên kết chéo truyền ngữ cảnh; các trang dùng dữ liệu mẫu độc lập, chưa nối SQLite. Bố cục và thao tác bàn phím còn cần rà trong trình duyệt thực.
- Danh sách đã hoàn thành, hiện không có mục dở để tiếp tục.

## Dữ liệu mẫu chung và thời điểm mẫu

- `shared/scenario.js` là nguồn duy nhất cho mã trẻ, nhân sự, lớp (chỉ tiêu 25, trần 30), biểu phí 3.700.000 đ, đơn miễn giảm, báo nghỉ, nghỉ dài ngày, lưu ý ăn uống và chuyên cần mẫu. Màn nào cần tên, lớp theo ngày hay sĩ số thì đọc từ đây, không khai báo lại.
- Lớp A có 26 trẻ, lớp B 28 trẻ (tính cả trẻ mẫu M01–M43). T05 sang lớp B từ 13/10 (XL01), T06 thôi học từ 14/10 (XL02), T09 nghỉ dài 12/10–16/10. T03, T04, T16 chưa vào lớp. Mã trẻ mới bắt đầu từ T17.
- Mỗi màn là ảnh chụp tại một thời điểm mẫu, hiện dưới tiêu đề: MH-08 lúc 16/10 16:40, MH-09 lúc 19/10 08:45 (ngày 19/10 còn mở), MH-11 lúc 13/10 07:40, MH-12 lúc 19/10, MH-13 lúc 31/10, MH-14 lúc 04/11, các màn còn lại 13/10. Kiểm tra ngày quá khứ, quá hạn, hồi tố đều so với thời điểm của màn đó.
- Ô ngày nhập và hiện theo dd/mm/yyyy (kỳ mm/yyyy) bằng `DemoNav.dateAttrs`, `DemoNav.convertDates`; không dùng ô `date` của trình duyệt vì định dạng theo máy.

## Sửa sau rà soát 29/11/2026 (AUDIT_LOG C-01–C-26)

- MH-05 kiểm trần tại mọi ngày từ ngày hiệu lực; chặn biến động sai trạng thái (quay lại khi đang học, thôi học lặp). MH-07 chặn một giáo viên đứng hai lớp cùng ca trong khoảng giao nhau và chặn giáo viên chưa đủ điều kiện. MH-08 không ghi lượt cho ngày chưa tới, giờ ngoài 07:00–17:30, giờ sau thời điểm mẫu; nhận trẻ hộ có hiệu lực từ lúc duyệt.
- MH-12 đọc ngày có mặt đã khóa từ chuyên cần, treo khi kỳ chưa hết, còn ngày mở hoặc còn đề nghị chờ; quyết toán vào bảng nháp đầu tiên sau kỳ gốc; bỏ nhập tay số ngày và bỏ cấn dư có (chỉ MH-13 cấn). MH-11 chặn chốt/giao vượt sĩ số và thực nhận vượt thực giao, hiện lưu ý dị ứng. MH-10 ghi thông báo theo lớp; phiên cũ còn dùng tới khi phiên điều chỉnh được duyệt.
- MH-02, MH-03 hiện ngày cuối còn hiệu lực, không hiện ngày lưu +1; phiên mới chỉ áp dụng từ sau thời điểm mẫu và kết thúc phiên cũ. MH-04 chỉ gắn `Tái nhập` cho trẻ đã thôi học. MH-01 thu hồi theo từng ca có ngày, chặn cấp quyền trùng ngày nghỉ.
