# Chức năng và giao diện theo vai trò

Đối chiếu nhánh `feat/ui-prototype` tại `cc52ad9` trên đường chạy HTTP qua `python prototype/server.py`. Bảng dưới đây dựa vào quyền mở màn hình, quyền thực hiện thao tác ở server, giao diện gọi API và bằng chứng trong UAT. Bản mở HTML trực tiếp là bản mô phỏng. Các trạng thái phản ánh đối chiếu mã nguồn, chưa phải kết quả nghiệm thu trên trình duyệt.

| Trạng thái | Cách đọc |
| --- | --- |
| **Đáp ứng đủ** | Mã nguồn và bằng chứng kiểm thử bao phủ phạm vi nêu trong dòng. |
| **Một phần** | Đã có thao tác sử dụng được và còn thiếu một bước hoặc đầu ra trong đặc tả. |
| **Thiếu** | Chưa có đường thực thi qua server cho chức năng nêu trong dòng. |
| **Chưa kiểm chứng** | Có màn hình hoặc thao tác, cần chạy ca nghiệp vụ để xác nhận đủ kết quả. |

## Ban giám hiệu

| Màn hình | Chức năng | Trạng thái và hiện trạng |
| --- | --- | --- |
| MH-01 | Tạo tài khoản nhân sự, đặt lại mật khẩu, khóa/mở, cấp và thu hồi quyền | **Đáp ứng đủ**. Màn mở cho cả hai vai BGH, các lệnh quản trị này dành cho Hiệu trưởng. Quyền trực và quyền duyệt tách riêng, có phạm vi và thời hạn (QT01–02). |
| MH-02, MH-03 | Duyệt danh mục, lớp, biểu phí và miễn giảm; áp dụng phiên mốc giờ và bữa ăn | **Chưa kiểm chứng**. Đã có lệnh, cần đối chiếu hiệu lực theo ngày, kỳ thu và màn hình sử dụng (QT03–06, BC01). |
| MH-04 | Quyết định tiếp nhận, kể cả tái nhập | **Đáp ứng đủ**. Hiệu trưởng duyệt hồ sơ được trình; code hiện tại kiểm tra mục còn thiếu khi trình và khi duyệt (HS01, HS02). |
| MH-04 | Duyệt đổi ngày sinh hoặc giám hộ chính; xác nhận lưu ý chăm sóc | **Chưa kiểm chứng**. Hiệu trưởng xử lý thay đổi nhân thân/giám hộ chính, Phó hiệu trưởng chuyên môn xử lý lưu ý chăm sóc. Cần so lịch sử, quyền hiển thị và cảnh báo ở màn nhận dữ liệu (HS03, HS05). |
| MH-05 | Duyệt chuyển lớp | **Đáp ứng đủ**. Có kiểm thử cập nhật đồng thời hai lớp và giữ nguyên khi thao tác thất bại (XL02). |
| MH-05 | Duyệt xếp lớp, nghỉ dài, bảo lưu, thôi học và quay lại | **Chưa kiểm chứng**. Cần xác nhận đủ cảnh báo sức chứa, nhóm tuổi, định mức và ảnh hưởng sang chuyên cần/học phí (XL01, XL03). |
| MH-06 | Xác nhận hồ sơ và biến động nhân sự | **Một phần**. Lệnh xác nhận dành cho biến động; chưa có bước xác nhận hồ sơ mới riêng. Cần đối chiếu tác động của biến động đến lịch và tài khoản (NS01–03). |
| MH-07 | Duyệt hoặc trả lại phương án phân công | **Chưa kiểm chứng**. Có vòng trình–duyệt; cần chạy các nhánh xung đột và cảnh báo (PC01). |
| MH-07 | Duyệt đơn nghỉ ngắn và phiếu dạy thay | **Đáp ứng đủ**. Có bằng chứng kiểm tra căn cứ và quyền theo lớp/thời gian (PC02). |
| MH-08 | Tra cứu giao nhận toàn trường, quyết định nhận hộ và hủy lượt trả | **Đáp ứng đủ** đối với quyết định nhận hộ/hủy lượt trả. Báo cáo thống kê giao nhận riêng vẫn thiếu ở MH-14 (DT03, DT06, BC14). |
| MH-09, MH-10 | Duyệt điều chỉnh chuyên cần sau khóa và duyệt/trả lại thực đơn | **Chưa kiểm chứng**. Có lệnh quyết định, cần kiểm tra xung đột phiên, thay đổi đầu ra và vòng thông báo lại (CC02, SA01). |
| MH-12, MH-13 | Duyệt bảng phải thu, tra công nợ và quyết định chứng từ điều chỉnh/hoàn | **Chưa kiểm chứng** với vòng bảng thu có nhiều căn cứ tính (HP01). **Đáp ứng đủ** với quyết định chứng từ điều chỉnh/hoàn trong phạm vi HP05–06. |
| MH-14 | Xem báo cáo đã gửi, phản hồi, yêu cầu bổ sung, duyệt và xuất tổng hợp | **Một phần**. Có lịch sử phản hồi, phiên đã duyệt và xuất bảng; còn thiếu tổng hợp chỉ tiêu toàn trường theo Mẫu 05, cờ đầy đủ theo kỳ và kênh báo riêng cho người lập (BC03–04). |

**Ưu tiên hiển thị** · Hộp việc chờ duyệt theo mức khẩn, mở trước ngoại lệ nhận hộ/hủy lượt trả, sau đó là hồ sơ, phân công, bảng thu và báo cáo. Trên mỗi việc hiện người lập, lớp hoặc kỳ, căn cứ và ảnh hưởng trước khi quyết định.

**Thu gọn hoặc ẩn** · Thu gọn cấu hình, danh mục và lịch sử duyệt. Ẩn lệnh tạo tài khoản, cấp quyền và duyệt nhân thân đối với Phó hiệu trưởng; ẩn lệnh xác nhận lưu ý chăm sóc đối với Hiệu trưởng theo quyền hiện có. Chỉ hiện thao tác duyệt phù hợp với từng bản ghi.

## Văn phòng

| Màn hình | Chức năng | Trạng thái và hiện trạng |
| --- | --- | --- |
| MH-02 | Lập lớp và kỳ chỉ tiêu mới | **Chưa kiểm chứng**. Có lệnh lập và sửa hiệu lực; cần kiểm tra danh sách lớp ở MH-05/MH-07 theo ngày (QT04). |
| MH-04 | Tiếp nhận, lưu nháp, bổ sung, trình duyệt và xử lý tái nhập | **Đáp ứng đủ** với vòng nháp → bổ sung → trình và tái nhập cùng mã trẻ. Code hiện tại cho mở lại nháp, chỉ rõ mục thiếu và nhập lô vào nháp. **Chưa kiểm chứng** với nhắc quá hạn và bàn giao sang danh sách chờ xếp (HS01–02, QT08). |
| MH-04, MH-08 | Ghi, gia hạn và thu hồi ủy quyền nhận trẻ | **Đáp ứng đủ**. Có xử lý hạn đến hết ngày, thu hồi và kiểm tra quyền khi trả (HS04). |
| MH-04 | Cập nhật hồ sơ, đề nghị đổi nhân thân/giám hộ chính và ghi lưu ý chăm sóc | **Chưa kiểm chứng**. Có thao tác cập nhật và trình; cần kiểm tra lịch sử, quyền xem và liên kết phản hồi với đúng hồ sơ (HS03, HS05). |
| MH-05 | Trình chuyển lớp, xếp lớp và biến động đi học; tra sĩ số | **Đáp ứng đủ** với chuyển lớp (XL02). **Chưa kiểm chứng** với đủ cảnh báo khi xếp và tác động nghỉ dài/bảo lưu/thôi học/quay lại (XL01, XL03). **Một phần** với báo cáo biến động hồi tố sang MH-14 (XL04, BC08). |
| MH-06 | Lập, sửa và bổ sung hồ sơ nhân sự; trình biến động | **Một phần**. Có thao tác hồ sơ, văn bằng, giấy tờ và trình biến động; chưa có vòng xác nhận hồ sơ mới riêng. Cần kiểm tra cảnh báo chứng chỉ và ảnh hưởng của biến động (NS01–03). |
| MH-07 | Lập, chỉnh và trình phương án; lập dạy thay theo căn cứ | **Đáp ứng đủ** với căn cứ và phạm vi dạy thay (PC02). **Chưa kiểm chứng** với đầy đủ cảnh báo phương án và tổng hợp ca theo tháng (PC01, PC03). |
| MH-08 | Ghi/hủy báo nghỉ và tra giao nhận | **Chưa kiểm chứng** với tác động của báo nghỉ sang chuyên cần, suất ăn (DT01). **Một phần** với tra cứu kết hợp thống kê giao nhận (DT05, BC14). |
| MH-14 | Lập và gửi báo cáo sĩ số | **Một phần**. Có nháp/gửi và số cuối kỳ; còn thiếu đầu kỳ và tăng/giảm (BC02, BC08). |
| MH-14 | Báo cáo tuyển sinh, hồ sơ thiếu giấy tờ, nhân sự, phân công và giao nhận | **Thiếu** các chỉ tiêu tương ứng (BC07, BC09–10, BC14). |

**Ưu tiên hiển thị** · Mở MH-04 với nút **Tạo hồ sơ tiếp nhận**, danh sách nháp/còn thiếu và việc cần bổ sung. Đặt lối tắt đến danh sách chờ xếp, hồ sơ nhân sự sắp hết hạn và ca cần dạy thay theo phần việc được giao.

**Thu gọn hoặc ẩn** · Thu gọn lịch sử, nhập/xuất và danh mục ít dùng. Ở MH-02 đưa tab Lớp lên trước. Ẩn các nút duyệt và phân hệ học phí; ở MH-08 chỉ hiện quyền ghi báo nghỉ và tra cứu cho vai Văn phòng cơ bản. Quyền duyệt nhận hộ/hủy lượt trả chỉ hiện khi được cấp riêng.

## Giáo viên

| Màn hình | Chức năng | Trạng thái và hiện trạng |
| --- | --- | --- |
| MH-04, MH-10 | Xem và ghi lưu ý chăm sóc theo lớp; ghi phản hồi/dị ứng và lịch về sớm | **Chưa kiểm chứng**. Có thao tác và cảnh báo, cần xác nhận liên kết với đúng hồ sơ và bữa ăn (HS05, SA02). |
| MH-07 | Xem lịch của mình và gửi đơn nghỉ ngắn | **Đáp ứng đủ** với gửi đơn và quyền khi có dạy thay (PC02). **Chưa kiểm chứng** với lịch sử và tổng ca tháng (PC03). |
| MH-08 | Ghi đón từng trẻ/theo nhóm, lập và xác minh yêu cầu nhận hộ, hủy đón hoặc xin hủy trả | **Đáp ứng đủ** ở các nhánh đón, xác minh và hủy đã đối chiếu. Giao diện hiện tại bổ sung thao tác theo dòng và thông tin phân công trong ngày (DT02–03, DT06). |
| MH-08 | Trả trẻ theo căn cứ; tra cứu và ghi phương án trả muộn | **Một phần**. Có trả từng trẻ và chọn người nhận theo tên ở code hiện tại, có ghi phương án trả muộn. Chưa có trả nhóm qua server và chỉ tiêu thống kê giao nhận (DT04–05). |
| MH-08 | Ghi hoặc hủy báo nghỉ | **Chưa kiểm chứng** với tác động sang MH-09/MH-11 trước và sau khóa (DT01). |
| MH-09 | Rà soát ngày, chốt ngày, tổng hợp và xuất chuyên cần | **Một phần**. Có chốt ngày bằng thao tác và xuất bảng; chưa có tự chốt theo đồng hồ hoặc khóa cả kỳ (CC01, CC03). |
| MH-09 | Gửi đề nghị điều chỉnh sau khóa | **Chưa kiểm chứng** với xung đột phiên và đầu ra liên phân hệ sau duyệt (CC02). |
| MH-10, MH-11 | Ghi đã thông báo thực đơn, rà soát lưu ý và chốt suất theo bữa | **Chưa kiểm chứng** với thông báo lại và đối chiếu dị ứng/về sớm đến số chốt (SA01–02). |
| MH-11 | Đề nghị điều chỉnh suất và ghi số thực nhận | **Đáp ứng đủ** trong luồng điều chỉnh, giao và nhận đã đối chiếu (SA03). |
| MH-14 | Lập và gửi báo cáo chuyên cần lớp | **Một phần**. Báo cáo đếm lượt có mặt đã khóa; thiếu mẫu số, tỷ lệ và phân loại vắng/muộn (BC02, BC05). |
| MH-14 | Báo cáo tình hình trẻ, sức khỏe, sự việc và theo tuần | **Thiếu** chỉ tiêu tương ứng và lọc nguồn theo tuần (BC06, BC15). |

**Ưu tiên hiển thị** · Mở MH-08 theo lớp/ca đang phụ trách, với nút **Đón**, **Báo nghỉ**, **Trả** trên từng dòng. Khi trả, hiện tên và căn cứ của người nhận sau khi chọn, giữ lựa chọn trống lúc mở. Đặt lối tắt tới **Chốt ngày**, **Chốt suất** và **Lịch của tôi**.

**Thu gọn hoặc ẩn** · Thu gọn lịch sử và báo cáo tháng. Ẩn lớp ngoài phạm vi, thông tin giám hộ ngoài nhu cầu giao nhận, quyền duyệt và các phân hệ quản trị, tài chính. Khi có quyền duyệt được cấp riêng, đặt lối vào riêng có nhãn lớp và thời hạn.

## Kế toán

| Màn hình | Chức năng | Trạng thái và hiện trạng |
| --- | --- | --- |
| MH-02 | Lập, trình biểu phí và đề nghị miễn giảm theo trẻ | **Chưa kiểm chứng** với chuyển phiên giá, giới hạn miễn giảm và căn cứ kỳ cũ (QT05). |
| MH-12 | Tạo/sửa/đóng kỳ; lập, trình và phát hành bảng phải thu | **Chưa kiểm chứng**. Có lệnh theo vòng đời; cần xác nhận kỳ đóng và cách tính khi có thay đổi giữa kỳ, miễn giảm và nợ cũ (QT07, HP01). |
| MH-12 | Đối soát tiền ăn và rà nguyên nhân treo | **Chưa kiểm chứng**. Có đối soát vào bảng nháp; cần thử ca đồng thời có ngày chưa khóa, đề nghị chờ và bù hồi tố ở kỳ sau (HP02). |
| MH-13 | Ghi thu thiếu/gộp kỳ, phân bổ và in/tải biên lai | **Chưa kiểm chứng** đối với bản in/tệp thực tế; đã có lệnh phát hành và kiểm thử phân bổ/dư (HP03). |
| MH-13 | Ghi nhận chuyển khoản chờ và xác nhận khớp sao kê | **Thiếu** bước chờ và xác nhận qua server. Luồng đang chạy ghi thu và phát hành trong cùng thao tác (HP04). |
| MH-13 | Cấn dư, trình hoàn dư và trình điều chỉnh khoản/biên lai | **Đáp ứng đủ** trong các ca cấn dư và chứng từ được duyệt, có lịch sử và chặn dùng lại số dư (HP05–06). |
| MH-13 | Tra công nợ, theo dõi và nhắc nợ | **Một phần**. Có bảng công nợ; chưa có thao tác nhắc nợ kèm lịch sử (HP07). |
| MH-14 | Lập và gửi báo cáo thu, công nợ, miễn giảm và hoàn tiền | **Một phần** với thực thu; thiếu phải thu, còn nợ và quá hạn trong bộ chỉ tiêu báo cáo. **Thiếu** báo cáo miễn giảm/hoàn riêng (BC11–12). |

**Ưu tiên hiển thị** · Mở MH-13 với tìm trẻ, số còn nợ, nút **Ghi thu** và đường mở/in biên lai. Trên MH-12 đặt kỳ đang mở, bảng chờ phát hành và hồ sơ treo đối soát ở đầu. Khi ghi thu, hiện số nộp, phân bổ từng kỳ và dư trước xác nhận.

**Thu gọn hoặc ẩn** · Thu gọn biểu phí cũ, lịch sử chứng từ và quản lý kỳ. Ở MH-02 mở thẳng Biểu phí & miễn giảm; ẩn nút duyệt, hồ sơ lớp và thông tin chăm sóc. Chỉ hiện thông tin người liên hệ cần cho nghiệp vụ thu.

## Bộ phận bếp

| Màn hình | Chức năng | Trạng thái và hiện trạng |
| --- | --- | --- |
| MH-10 | Lập thực đơn tuần, thêm bữa, sửa món nháp và trình duyệt | **Chưa kiểm chứng** với toàn bộ vòng trả lại, duyệt và thay phiên sau thông báo (SA01). |
| MH-10, MH-11 | Đối chiếu dị ứng/chế độ ăn, theo dõi dự kiến và số cần giao theo bữa | **Chưa kiểm chứng** với ảnh hưởng giờ về sớm và trả thực tế lên từng bữa (SA02). |
| MH-11 | Xác nhận toàn phần/một phần hoặc từ chối điều chỉnh, ghi số thực giao và đối chiếu số nhận | **Đáp ứng đủ** trong luồng điều chỉnh và giao nhận đã đối chiếu (SA03). |
| MH-14 | Lập và gửi báo cáo suất ăn, theo dõi chênh lệch và tổng hợp tuần | **Một phần** với báo cáo tổng số thực giao; thiếu phân rã theo bữa và chênh lệch. **Thiếu** báo cáo theo tuần (BC13, BC15). |

**Ưu tiên hiển thị** · Mở MH-11 theo bữa gần nhất. Đặt đề nghị chờ xác nhận, cảnh báo dị ứng liên quan đến bữa và số cần giao theo lớp lên đầu. Hiện số chốt, số điều chỉnh, thực giao và thực nhận cạnh nhau.

**Thu gọn hoặc ẩn** · Thu gọn lịch sử tuần và báo cáo. Ẩn hồ sơ đầy đủ của trẻ, học phí, nút duyệt thực đơn, nút chốt suất và nút ghi thực nhận dành cho giáo viên.

## Quản trị và quyền được cấp thêm

Quản trị là nhóm màn hình của BGH, chưa có vai Quản trị độc lập. Thao tác quản trị chính tại MH-01 và phạm vi cấu hình tại MH-02/MH-03 được nêu trong phần Ban giám hiệu.

| Quyền | Màn hình và chức năng | Trạng thái |
| --- | --- | --- |
| Nhân sự trực | MH-08 · Ghi đón/trả, xác minh nhận hộ, lập yêu cầu hủy trả theo phạm vi | **Đáp ứng đủ** với giới hạn lớp/thời gian và các thao tác đã đối chiếu; **Một phần** với trả nhóm (QT02, DT02–04, DT06). |
| Duyệt nhận hộ hoặc duyệt hủy trả | MH-08 · Quyết định đúng loại yêu cầu đã được cấp | **Đáp ứng đủ** với quyền tách riêng và kiểm tra người duyệt (QT02, DT03, DT06). |
| Duyệt chuyên cần hoặc duyệt thực đơn | MH-09 hoặc MH-10 · Quyết định điều chỉnh sau khóa hoặc thực đơn | **Chưa kiểm chứng** toàn bộ vòng tác nghiệp theo quyền ủy quyền (CC02, SA01). |

**Ưu tiên hiển thị** · Mở thẳng danh sách đúng loại việc của quyền đang dùng. Hiện phạm vi, thời hạn và trạng thái quyền. Ẩn các hàng chờ khác và các mục ngoài quyền.

## Tài khoản phụ huynh

Hiện chưa có tài khoản, vai trò đăng nhập hoặc màn hình dành cho phụ huynh. Phụ huynh, giám hộ và người nhận trẻ tham gia qua nhân sự nhà trường. Văn phòng ghi hồ sơ và ủy quyền tại MH-04; Văn phòng/Giáo viên ghi báo nghỉ và Giáo viên hoặc Nhân sự trực xử lý giao nhận tại MH-08; Giáo viên ghi đã thông báo thực đơn, phản hồi và lịch về sớm tại MH-10. Kế toán xử lý khoản thu và biên lai tại MH-12/MH-13.

Nếu mở rộng, ưu tiên kích hoạt tài khoản qua lời mời sau khi trường xác minh tư cách giám hộ, liên kết từng trẻ, xử lý nhiều con hoặc nhiều giám hộ và thu hồi truy cập khi quan hệ thay đổi. Giai đoạn đầu có thể cho xem thực đơn và thông báo của con, gửi báo nghỉ/lịch về sớm để trường xác nhận và theo dõi trạng thái. Các bước sau có thể cho xem khoản thu, tải biên lai và gửi yêu cầu ủy quyền nhận trẻ qua quy trình xác minh hiện hành. Giới hạn quyền ở từng trẻ và từng thông tin, lưu dấu xác nhận và kiểm thử truy cập chéo giữa các gia đình.

## Đề xuất luồng đăng nhập và tối ưu giao diện

### Đăng nhập và mở đúng khu vực làm việc

Hiện trang gốc là danh sách 14 màn hình demo. Trên các màn hình qua HTTP, ứng dụng có hộp thoại đăng nhập và lọc menu theo vai. Cấu hình demo hiện cho phép chọn vai mẫu; có thể đặt `allow_role_header: false` để thử luồng bắt buộc đăng nhập.

1. Mở trang đăng nhập từ trang gốc trong chế độ bắt buộc đăng nhập. Nếu người dùng mở đường dẫn tới một việc cụ thể, giữ đích nội bộ và kiểm tra quyền trước khi quay lại việc đó.
2. Tài khoản chỉ có một vai hợp lệ vào thẳng màn hình mặc định. Tài khoản có quyền bổ sung vẫn vào vai chính; nút đổi vai liệt kê các quyền còn hiệu lực và hiển thị rõ phạm vi. Khi hết quyền, phiên hết hạn hoặc lớp không còn được giao, giải thích lý do và đưa người dùng về mục có quyền hoặc trang đăng nhập.
3. Giữ lớp/ngày/bữa, trẻ, kỳ thu hoặc phiên báo cáo khi đi qua các bước liên quan và quay lại. Khi đổi vai, kiểm tra lại phạm vi và bỏ bộ lọc hoặc bản ghi đã mất quyền. Tiếp tục kiểm tra quyền tại server cho xem, ghi, duyệt và xuất.
4. Dùng ngày/giờ hiện tại làm mặc định khi vận hành. Đưa bộ chỉnh ngày giờ mô phỏng vào chế độ demo; khi cần tra quá khứ, dùng bộ lọc ngày được ghi nhãn rõ.

| Vị trí | Điểm vào đề xuất | Thao tác nên nằm trong tầm tay |
| --- | --- | --- |
| Ban giám hiệu | MH-14 · Việc chờ duyệt | Mở ngoại lệ nhận hộ/hủy trả ở MH-08, đối chiếu báo cáo đã gửi, duyệt theo từng việc. |
| Văn phòng | MH-04 · Hồ sơ đang xử lý | Tạo/mở nháp, lọc còn thiếu, chuyển tới MH-05; truy cập nhanh MH-06/MH-07 theo phần việc. |
| Giáo viên | MH-08 · Lớp và ca đang phụ trách | Đón, trả, báo nghỉ; chuyển sang MH-09/MH-11 với cùng lớp và ngày. |
| Kế toán | MH-13 · Thu tiền và công nợ | Tìm trẻ, ghi thu, in lại biên lai; chuyển MH-12 để xử lý bảng thu và đối soát theo kỳ. |
| Bộ phận bếp | MH-11 · Bữa sắp giao | Xác nhận điều chỉnh và ghi thực giao; mở MH-10 để chỉnh tuần. |
| Nhân sự được cấp quyền | MH-08, MH-09 hoặc MH-10 tùy quyền | Mở đúng lớp, ca và loại hàng chờ; hiện thời hạn quyền. |

### Khung đăng nhập và autofill

Mã hiện tại đặt chiều rộng hộp thoại tối đa 440 px, dùng các thuộc tính `autocomplete="username"` và `autocomplete="current-password"`. Hiện tượng autofill che nút cần được xác nhận trên trình duyệt và trình quản lý mật khẩu thực tế.

- Dùng form một cột rộng khoảng 480–520 px trên desktop, lề ngoài tối thiểu 16 px ở màn hình hẹp, ô nhập cao tối thiểu 44 px. Giữ nhãn phía trên trường và dành chỗ cho thông báo lỗi để nút ít bị dồn khi có phản hồi.
- Giữ các thuộc tính autofill hiện có. Tách hàng **Đăng nhập** khỏi vùng nhập, chừa khoảng trống dưới ô mật khẩu và cho trang cuộn theo chiều cao hiển thị khi mở bàn phím. Nếu vẫn dùng hộp thoại, cho thân cuộn và giữ hàng nút trong luồng bố cục của hộp thoại. Gợi ý autofill do trình duyệt vẽ có thể phủ lên giao diện, nên cần kiểm tra vị trí nút bằng thao tác thật.
- Cho gửi bằng Enter khi đã chọn xong gợi ý, đặt trạng thái **Đang đăng nhập…** trong khi chờ, giữ tên tài khoản khi báo lỗi và hỗ trợ Tab theo thứ tự tên tài khoản → mật khẩu → nút đăng nhập. Nếu thêm nút hiện mật khẩu, dành vị trí riêng để tránh trùng biểu tượng của trình quản lý mật khẩu.
- Nghiệm thu với autofill bật/tắt, tên tài khoản dài, đăng nhập sai và gửi lại; thử bằng Tab/Enter, màn hình rộng 320 px, zoom 200% và bàn phím điện thoại. Ca đạt khi người dùng có thể nhìn thấy và kích hoạt nút sau khi chọn hoặc đóng gợi ý, kể cả khi phải cuộn.

### Giao diện thao tác hằng ngày

- **BGH và Văn phòng** · Dùng bộ lọc theo trạng thái công việc. Mở chi tiết trong ngăn bên để xem căn cứ hoặc hồ sơ, rồi quay về đúng dòng và bộ lọc. Ghi rõ mục cần bổ sung hoặc lý do trả lại.
- **Giáo viên và Nhân sự trực** · Trên điện thoại ưu tiên danh sách theo trẻ, nút lớn và xác nhận rõ tên người nhận. Với đón nhóm, giữ lựa chọn các dòng bị lỗi để sửa. Đặt cảnh báo nhận hộ chưa duyệt và trẻ còn ở trường sát thao tác trả.
- **Kế toán** · Giữ cột còn nợ và nút ghi thu cạnh nhau. Cho xem trước phân bổ; giữ kỳ đang chọn khi chuyển giữa bảng thu và chứng từ. Khi bước chờ sao kê được triển khai, hiện trạng thái riêng trước khi cho phát hành.
- **Bếp** · Dùng bộ lọc bữa và lớp với số dễ đọc trên máy tính bảng. Cho nhập số giao nhanh và nêu số chênh ngay trên dòng. Chỉ dùng màu kèm nhãn chữ cho dị ứng, chờ xác nhận và chênh lệch.

## Nguồn đối chiếu

- [UAT feat/ui-prototype](UAT-feat-ui-prototype.md) · Ca QT, HS, XL, NS, PC, DT, CC, SA, HP và BC. UAT ghi mốc `5cb7a96`; các nhận định mới về nháp tiếp nhận và thao tác theo dòng giao nhận dựa vào code tại `cc52ad9`.
- [Bản đồ màn hình](design/screen-map.md), [ma trận truy vết](analysis/traceability.md), [UC-01–18](analysis/use-cases) và [sơ đồ use case toàn hệ thống](analysis/diagrams/use-case-toan-he-thong.md) · Phạm vi vai trò, luồng bàn giao và nghiệp vụ đặc tả.
- [Khảo sát báo cáo](survey/09-reporting.md) và [Mẫu 05](survey/forms/mau-05-bao-cao-thang.md) · Các chỉ tiêu và đầu ra tổng hợp.
- [Quyền màn hình và phạm vi](../src/shared/security.py), [xử lý phiên và thao tác](../src/app.py), [nghiệp vụ TV1](../src/tv1/services), [nghiệp vụ TV2](../src/tv2/services) và [giao diện qua API](../prototype/shared/api-ui.js) · Đối chiếu quyền và đường thực thi hiện tại.
