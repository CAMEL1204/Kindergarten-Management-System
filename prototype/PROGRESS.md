# Tiến độ prototype

## Quy chuẩn dùng lại khi tiếp tục

- Mở [danh sách màn hình](index.html) khi đã có trang mục lục. Mỗi màn ở `prototype/mh-XX/` với HTML và JS riêng. Mọi màn dùng `shared/base.css` cho token và component gốc, `shared/styles.css` cho phần mở rộng chung. Các kiểu riêng của MH-04 và MH-09 nằm trong `shared/styles.css` và được giới hạn bằng `data-screen`.
- Sidebar 248 px theo nhóm Hồ sơ & lớp, Vận hành trong ngày, Nhân sự & lịch, Học phí, Báo cáo, Quản trị. Dưới 1024 px mở bằng Menu. Topbar chọn vai trò; sau tiêu đề là ngữ cảnh, tab, bộ lọc, bảng và drawer. Ưu tiên nhãn tiếng Việt, không có dữ liệu thật.
- Be Vietnam Pro, nền #F8FAFC, panel trắng, xanh ngọc #0F766E, focus #1D4ED8. Dùng lớp badge neutral/info/pending/success/warning/danger/locked; trạng thái luôn có chữ. Form 44 px, drawer native modal khoảng 560 px, tiêu đề và footer cố định, nội dung cuộn, trả focus khi đóng.
- Ngày dd/MM/yyyy, giờ HH:mm, kỳ MM/yyyy, tiền nguyên VND. Thông báo kiểm tra hợp lệ của trình duyệt (bắt buộc, min/max, bước, định dạng) được `shared/navigation.js` thay bằng tiếng Việt có tên ô, không phụ thuộc ngôn ngữ máy. Giữ tab/ngữ cảnh khi đóng drawer. Quyền theo vai trò, trạng thái và phạm vi; kiểm tra lại ở thao tác. GV giới hạn lớp; BGH và người được giao quyền có điều kiện riêng. Các vai trò: BGH, VP, GV, KT, bếp, trực NV08 và người được giao duyệt theo nghiệp vụ.
- Dữ liệu demo ưu tiên seed SQLite; thêm dữ liệu giả để trình diễn các nhánh. Dùng tham chiếu nghiệp vụ cho điều hướng chéo. Dữ liệu và quyền demo phía trình duyệt, chưa nối SQLite. Kiểm tra cú pháp JS, hành vi cốt lõi và đường dẫn từng màn trước khi đánh dấu.
- Khi nhận `continue`, đọc tệp này và mở đúng dòng màn kế tiếp trong screen map nếu cần chi tiết. Sau mỗi màn, đánh dấu và ghi ca kiểm thử rồi mới chuyển màn khác.

## Danh sách và ca cần có

- [x] MH-01 · Tài khoản & phân quyền. Tài khoản hoạt động/khóa, cấp/thu hồi quyền trực, duyệt nhận hộ, duyệt hủy trả, duyệt chuyên cần độc lập; lớp/ca/hiệu lực; lịch sử khóa/mở theo biến động nhân sự; hạn chế nghỉ ngắn. Qua kiểm tra vai trò, tab và drawer bằng Node.
- [x] MH-02 · Danh mục dùng chung. Tab trường, lớp, biểu phí & miễn giảm. Phiên nháp → trình → duyệt, ngừng/hết hiệu lực; biểu phí đã dùng tạo phiên mới; trần sĩ số, đổi lịch nghỉ; danh mục báo cáo; miễn giảm tiền/% theo trẻ/kỳ, từ chối/thu hồi, người lập không tự duyệt. Qua kiểm tra vai trò, tab và drawer bằng Node.
- [x] MH-03 · Cấu hình vận hành. Phiên hiệu lực, mốc đón/trả, bàn giao, khóa, chốt sáng/trưa/xế; nguồn và định mức từng bữa; kiểm thứ tự, giữ phiên đã gắn với ngày phát sinh; chốt sáng demo 07:45. Qua kiểm tra các phiên và ngữ cảnh ngày bằng Node.
- [x] MH-04 · Hồ sơ trẻ & tiếp nhận. Đã có prototype riêng; rà soát, nối Sidebar. T01 giữ mã khi tái nhập, TN01/TN02; hồ sơ trùng, giấy tờ và đủ điều kiện đi học tách khỏi duyệt; quyền sửa/duyệt ngày sinh, giám hộ và lưu ý. Ủy quyền nhập/hiện ngày hết hạn bao gồm ngày cuối, lưu ngày kế tiếp; thu hồi hết hiệu lực tức thì. Đã nối Sidebar và bổ sung ghi/thu hồi giấy ủy quyền. Trẻ có ngày thôi học sau thời điểm mẫu vẫn "Đang học" ở lớp cũ (T06 lớp A ngày 13/10) và chưa tái nhập được; trẻ đã thôi học hiện "Đã rời lớp X", lọc riêng khỏi "Chưa xếp".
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
- Các luồng liên màn và kết quả kiểm tra trình duyệt được ghi ở mục “Đồng bộ phiên và kiểm tra trình duyệt” bên dưới.
- Danh sách đã hoàn thành, hiện không có mục dở để tiếp tục.

## Hiệu chỉnh đối soát MH-11 và MH-12

- MH-11 đối chiếu thực nhận với số cần giao, yêu cầu lý do nếu thiếu hoặc thừa và hiện bên giao/bên nhận xác nhận. Trạng thái bảng chốt và kết quả phiếu giao nhận được hiển thị riêng.
- MH-12 giữ nội dung bảng đã duyệt/phát hành. Đối soát lại chỉ đưa chênh lệch còn lại sau các lần bù đã phát hành sang kỳ xử lý, kèm kỳ gốc. Nhãn Đã phát hành lấy từ `luc_phat_hanh`.
- Đã kiểm tra bằng Node ca cần 1/giao 0/nhận 0, ca nhận thừa, ca chạy lại cùng căn cứ không bù hai lần và ca đổi căn cứ sau phát hành.

## Hiệu chỉnh phân công, nhận trẻ hộ và ghi thu

- MH-07 kiểm tra khoảng hiệu lực giao nhau khi lập, trình và duyệt phương án. Dạy thay đối chiếu lịch thường, lịch dạy thay, người thay và căn cứ vắng của đúng lớp/ca. Phương án thay thế chỉ kết thúc dòng lịch thường được chọn.
- MH-08 dùng ngày/giờ của quyết định duyệt mô phỏng để kiểm tra lượt trả. Tra cứu chỉ hiện đuôi CCCD cho tài khoản có quyền đối chiếu đúng hồ sơ; số đầy đủ chỉ mở chủ động trong ngăn chi tiết.
- MH-13 bổ sung ngày thu, người nộp và mã giao dịch. Chuyển khoản chỉ được phân bổ và cấp số biên lai sau khi Kế toán nhập căn cứ sao kê, mã giao dịch và số tiền khớp. Hồ sơ chờ đối chiếu, người nộp và căn cứ sao kê hiện lưu trong dữ liệu mô phỏng.
- Đã kiểm tra bằng Node các ca chồng ca khác ngày bắt đầu, thay lịch hợp lệ, trả ngay trước và đúng giờ duyệt, che CCCD theo quyền, chuyển khoản thiếu/sai căn cứ và phân bổ sau xác nhận.

## Rà điểm giao SQLite

| Màn | Cập nhật prototype |
| --- | --- |
| MH-01 | Tạo tài khoản theo hồ sơ nhân sự mẫu; đọc biến động đã xác nhận từ MH-06 theo ngày hiệu lực và chặn mở/cấp quyền khi tài khoản bị khóa bởi biến động. |
| MH-02 | DM02 lưu riêng người lập và người quyết định; hai tài khoản BGH mẫu kiểm tra phân tách quyền trình và duyệt. |
| MH-03 | CH00 là phiên 1, CH01 là phiên 2. Ngày đã gắn phiên giữ nguyên căn cứ, phiên mới chỉ nhận ngày hiệu lực tương lai. |
| MH-04 | Đối chiếu mã trẻ/định danh hoặc họ tên–ngày sinh; tái nhập giữ mã cũ khi đủ căn cứ. Giấy ủy quyền theo người liên hệ, thời hạn và thời điểm thu hồi. Văn phòng tiếp nhận phản hồi chăm sóc từ MH-10. |
| MH-05 | Kiểm tra trạng thái/lớp tại ngày hiệu lực của biến động, kiểm tra lại khi duyệt và chặn ghi đè lịch sử đã duyệt. |
| MH-06 · MH-07 | Biến động nhân sự có hiệu lực theo ngày, chia sẻ với MH-01 và MH-07. Nghỉ ngắn tính theo lịch làm việc mẫu có ngoại lệ do BGH xác nhận. |
| MH-08 | Kiểm tra giấy ủy quyền từ MH-04 tại giờ trả; ghi rõ cách mô phỏng từ chối hủy trả, hủy báo nghỉ và duyệt yêu cầu nhận hộ mới sau khi hủy lượt cũ. |
| MH-09 | Lưu riêng căn cứ bàn giao và cờ mốc sáng với kết quả chính thức/phiên điều chỉnh; lọc, khóa kỳ và xuất CSV tổng hợp theo UC-13. |
| MH-10 · MH-11 | Duyệt và thông báo cả phiên tuần `THUC_DON`; tạo phiên sửa từ nguyên tuần. Đường về MH-10 mở đúng `returnRecord`. Phản hồi dị ứng qua MH-04, có trạng thái tiếp nhận và xác nhận mẫu. |
| MH-13 | Hồ sơ chuyển khoản chờ sao kê tách khỏi phiếu thu. Chỉ phân bổ/cấp số biên lai khi đối chiếu khớp. Tab Chứng từ phân biệt hoàn số dư có với các nhánh điều chỉnh khác còn chờ mô phỏng. |
| MH-14 | Báo cáo có chỉ tiêu và đơn vị theo loại, bộ lọc phạm vi, phiên và căn cứ nguồn; giữ bản đã duyệt trong lúc xử lý phiên mới. |

- Cần chốt cách lưu căn cứ mốc sáng khi kết quả chuyên cần điều chỉnh khác `Có mặt`, vì `CHECK` hiện gắn hai trường trong cùng một bản ghi. Cần thống nhất nơi lưu mốc khóa kỳ và phiên tổng hợp.
- Cần chốt thực thể/trường lưu giao dịch chờ, người nộp, mã chuyển khoản và căn cứ sao kê. `PHIEU_THU` hiện có trạng thái Nháp và Đã phát hành. Các nhánh sửa biên lai, điều chỉnh khoản và hoàn chênh lệch thôi học vẫn cần thao tác riêng trên prototype.
- Cần chốt chỗ lưu quyết định từ chối hủy trả và phạm vi người xem; cách lưu trạng thái, người và giờ hủy báo nghỉ; có yêu cầu xác minh/duyệt lại khi dùng yêu cầu nhận hộ sau lượt đã hủy hay không. Prototype đang yêu cầu duyệt yêu cầu mới.
- Cần đối chiếu cách chuyển lịch ca lặp của quyền mẫu thành các khoảng `tu_luc`/`den_luc`, hồ sơ phản hồi dị ứng trước khi cập nhật dữ liệu chăm sóc, và cách đặt mã báo cáo duy nhất qua các phiên của cùng một chỉ tiêu/sự kiện.
- Liên màn chia sẻ các hồ sơ demo nêu trên trong cùng tab, khi chạy từ cùng nguồn trang. Chỉ tiêu MH-14 vẫn lấy từ dữ liệu mẫu; chưa có đồng bộ nguồn thực, giao dịch SQLite hoặc phân quyền phía máy chủ.

## Đồng bộ phiên và kiểm tra trình duyệt

- Dùng `sessionStorage` trong cùng tab và cùng nguồn trang. Để dùng thử, chạy `python -m http.server 8765 --bind 127.0.0.1 --directory prototype` từ thư mục dự án và mở `http://127.0.0.1:8765/`. Các màn dùng bộ dựng chung và MH-08/MH-09 giữ bộ lọc, tab và trang hiện tại khi dùng Back. Khi một trang được khôi phục từ bộ nhớ trình duyệt sau khi dữ liệu dùng chung đã đổi, trang đọc lại dữ liệu phiên.
- Quyền cấp/thu hồi ở MH-01 dùng cho các vai trò được giao quyền ở MH-08/MH-09/MH-10, với tài khoản mẫu GV01. CCCD cần cả quyền trực và quyền đối chiếu riêng. MH-08 kiểm khung giờ thao tác khi ghi lượt hoặc duyệt nhận hộ. MH-09 dùng mốc demo 09:00 và MH-10 dùng 12:00 đầu tuần để kiểm tra ca duyệt. Biến động nhân sự đã xác nhận ảnh hưởng tài khoản và căn cứ phân công; liên kết từ MH-06 đến MH-01 mở ngày hiệu lực.
- MH-05 đọc điều kiện tiếp nhận từ MH-04. Biến động đã duyệt cập nhật lớp vận hành của trẻ ở MH-08, giữ lớp gốc của lượt giao nhận trong tra cứu, và bổ sung căn cứ cho dòng chuyên cần hiện có ở MH-09. Biến động MH-08 bổ sung căn cứ giao nhận/báo nghỉ để MH-09 đối chiếu; kết quả đã khóa vẫn theo luồng điều chỉnh. Giấy ủy quyền có hiệu lực theo giờ trả, kể cả khi bị thu hồi trong cùng ngày.
- MH-10 ↔ MH-11 giữ đúng bữa/phiên theo `returnRecord`; MH-10 ↔ MH-04 mở đúng hồ sơ phản hồi và quay về đúng bữa. Phiên cũng giữ các bước đang xử lý như giao nhận, điều chỉnh chuyên cần, phân công, bảng chốt suất và hồ sơ chuyển khoản chờ.
- Đã kiểm tra trong trình duyệt với chiều cao 667 px. Cả 14 màn tải được ở cả 4 mốc, tổng 56 tổ hợp; không phát hiện tràn ngang toàn trang trong các trạng thái khởi tạo đã thử.

| Chiều rộng | Kết quả kiểm tra |
| --- | --- |
| 375 px | Sidebar mở bằng Menu; MH-02/MH-09/MH-12/MH-13 giữ thông tin cột phụ ngay trong dòng; bảng MH-08 cuộn ngang bằng phím. |
| 768 px | Menu thu gọn; cột phụ hiển thị trong bảng; Drawer và Modal hoạt động. |
| 1024 px | Sidebar cố định; bảng và Drawer nằm trong khung màn hình. |
| 1440 px | Cột phụ hiển thị một lần; nội dung dài ở Drawer MH-12/MH-13 có vùng cuộn riêng. |

- Ở cả 4 mốc đã thử focus khi mở Drawer, trả focus sau Escape, cuộn Modal MH-04, phân trang, lọc rỗng và xóa tìm kiếm ở MH-08. Ca liên màn đã thử trong trình duyệt gồm thu hồi/cấp lại CCCD, MH-06 → MH-01, MH-05 → MH-08/MH-09, MH-10 ↔ MH-11 và MH-10 ↔ MH-04.
- Khi nối SQLite, cần thay tài khoản, ca duyệt, lịch và dữ liệu mẫu bằng dữ liệu theo người dùng thật; thống nhất timestamp và ngày hiệu lực, cơ chế khóa/phiên, cùng các mô hình lưu lịch sử hủy, phản hồi dị ứng, giao dịch chờ đối chiếu và phiên báo cáo đã nêu ở mục trước. MH-12/MH-14 vẫn dùng bộ số liệu mẫu riêng.

## Gộp với nhánh member-2 (29/11/2026, AUDIT_LOG C-01–C-26)

- `shared/scenario.js` là nguồn dữ liệu mẫu ban đầu cho mã/tên trẻ, lớp theo ngày (lớp A 26, lớp B 28 trẻ gồm trẻ mẫu M01–M43; chỉ tiêu 25, trần 30), nhân sự, học phí 3.700.000 đ, đơn miễn giảm MG01/MG02, báo nghỉ, nghỉ dài, lưu ý ăn uống và chuyên cần mẫu. `sessionStorage` vẫn giữ thay đổi trong phiên; các khóa đã đổi sang hậu tố `-v2` vì dữ liệu ban đầu thay đổi.
- Câu chuyện mẫu thống nhất: T04 Khánh Linh và T03, T16 chưa vào lớp; T05 sang lớp B từ 13/10 (XL01); T06 thôi học từ 14/10 (XL02); T09 nghỉ dài 12/10–16/10; T12 Gia Bảo báo nghỉ 13/10 (BN-02); T13 có lượt đón ghi nhầm GN-06 đã hủy lúc 09:20. GV03 Trần Thu Trang chủ nhiệm lớp A từ 15/10 (PA02 đã duyệt), nghỉ ngắn 16/10 (DN01), tạm nghỉ 19/10–30/10 (BD01 đã xác nhận); GV05 Trịnh Thị Nga dạy thay (PDT01 đã duyệt, PDT02 chờ duyệt); GV04 chưa đủ điều kiện đứng lớp.
- Mỗi màn là ảnh chụp tại một thời điểm mẫu hiện dưới tiêu đề (`Scenario.clocks`): MH-08 lúc 16/10 16:40, MH-09 lúc 19/10 08:45, MH-11 lúc 13/10 07:40, MH-12 lúc 19/10, MH-13 lúc 31/10, MH-14 lúc 04/11, các màn khác 13/10. Kiểm tra ngày quá khứ, quá hạn, hồi tố so với thời điểm của màn đó.
- Ô ngày nhập và hiện dd/mm/yyyy (kỳ mm/yyyy) qua `DemoNav.dateAttrs`, `DemoNav.convertDates`; không dùng ô `date` của trình duyệt.
- MH-02, MH-03, MH-12 dùng bản của member-2: MH-12 đọc ngày có mặt đã khóa từ chuyên cần mẫu, treo khi kỳ chưa hết, còn ngày mở hoặc đề nghị chờ, quyết toán vào bảng nháp đầu tiên sau kỳ gốc, không cấn dư có (chỉ MH-13 cấn). MH-02 giữ hai tài khoản BGH để chặn tự duyệt.

## Kế hoạch triển khai: đăng nhập, mở lớp năm học, luồng giáo viên (02/12/2026)

- Chạy qua server, trang gốc là form đăng nhập (`shared/entry.js`): điểm vào theo vai, quay lại link trực tiếp khi vai được mở màn hình, đổi và quên mật khẩu (OTP demo hiện trên màn hình và trong console). Mở bằng tệp vẫn là danh sách màn hình.
- Bản chạy server (`api-ui.js`): menu MH-09 là "Điểm danh", tiêu đề "Tình hình đi học trong ngày"; lời nhắc theo mốc ở MH-09/MH-11 có nút chốt một chạm; MH-05 có tab Mở lớp năm học và Danh sách chuyển tiếp; MH-08 có báo nghỉ theo kênh Điện thoại/Zalo/Đơn phụ huynh, Lựa chọn khác khi trả và nhãn chờ nhận hộ; giáo viên một lớp được mở sẵn lớp đó.
- Đã chạy trong trình duyệt ở 1024 px và 375 px: đăng nhập bằng bàn phím, phiên hết hạn quay về đăng nhập kèm đích, KT bị chuyển về MH-13 kèm lý do, quên mật khẩu bằng SĐT có khoảng trắng (mã sai rồi đúng), lập và trình hồ sơ mở lớp, báo nghỉ, ghi đón, Lựa chọn khác khi trả, chốt điểm danh một chạm, lời nhắc bếp.
- Bản mô phỏng mở bằng tệp chưa có các luồng này.
