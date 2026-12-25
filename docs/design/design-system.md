# Bước 2 · Design System cho Web App quản lý trường mầm non

Dùng cho 14 màn hình nội bộ của BGH, văn phòng, giáo viên, kế toán, bếp và nhân sự trực. Chọn giao diện sáng, nền trung tính, xanh ngọc đậm cho điều hướng và thao tác chính. Họ tên, lớp, ngày và trạng thái luôn dễ tìm khi thao tác nhanh trên bảng. Dùng tên trường hoặc chữ “Quản lý mầm non” ở đầu sidebar. Quy tắc nghiệp vụ và phạm vi thao tác lấy từ [Bước 1 · Bản đồ màn hình](screen-map.md).

## 1. Nhận diện và token

### Màu sắc

Token nguyên thủy giữ giá trị màu, kích thước và khoảng cách. Token ngữ nghĩa mô tả mục đích. Token component tham chiếu token ngữ nghĩa. Ví dụ `teal.700` → `action.primary.bg` → `button.primary.bg`, `space.4` → `layout.control.gap` → `filter.gap`. Component chỉ dùng tên token.

| Token ngữ nghĩa | Giá trị | Dùng cho |
| --- | --- | --- |
| `surface.page` / `surface.panel` | `#F8FAFC` / `#FFFFFF` | Nền trang / nền sidebar, bảng, form và ngăn chi tiết |
| `surface.subtle` / `surface.selected` | `#F1F5F9` / `#E6F5F2` | Đầu bảng, hover nhẹ / menu hiện tại, hàng được chọn |
| `text.primary` / `text.secondary` | `#172B2A` / `#475569` | Nội dung / mô tả, thời điểm, thông tin phụ |
| `border.subtle` / `border.control` | `#E2E8F0` / `#64748B` | Đường phân cách / viền ô nhập và nút viền |
| `action.primary.bg` / `action.primary.fg` | `#0F766E` / `#FFFFFF` | Nút chính. Hover `#115E59`, nhấn `#134E4A` |
| `action.link` / `focus.ring` | `#115E59` / `#1D4ED8` | Liên kết gạch chân trong nội dung / vòng focus 2 px, cách 2 px, có nền đệm trắng khi cần |
| `action.danger.bg` / `action.danger.fg` | `#B91C1C` / `#FFFFFF` | Xác nhận hủy lượt hoặc thao tác chấm dứt hiệu lực. Hover `#991B1B`, nhấn `#7F1D1D` |
| `action.disabled.bg` / `action.disabled.fg` | `#F1F5F9` / `#475569` | Nút tạm khóa, có lý do bằng chữ khi người dùng cần biết |
| `overlay.scrim` | `rgb(15 23 42 / 40%)` | Lớp phủ khi mở hộp thoại hoặc ngăn dạng modal |

Màu trạng thái dùng cặp chữ/nền ở mục 4. Mục tiêu cho chữ thường là tối thiểu 4,5:1. Viền điều khiển thiết yếu và chỉ báo focus cần tối thiểu 3:1 so với màu kề. Hàng đang chọn có checkbox hoặc dấu chọn, tab hiện tại có gạch chỉ báo và tên, badge luôn có nhãn chữ.

### Chữ, kích thước và bề mặt

Dùng **Source Serif 4** (600, 700) cho tiêu đề trang và tiêu đề khu vực, **IBM Plex Sans** (400–700) cho giao diện, bảng và form. Cả hai đã tải về `prototype/shared/fonts/` (bộ ký tự latin, latin-ext và vietnamese, khai báo ở `shared/fonts.css`), không phụ thuộc mạng. Font dự phòng `"Segoe UI", system-ui, sans-serif`.

**Bản làm lại giao diện (12/2026).** Bảng màu ngữ nghĩa ở đầu mục này được thay bằng mực tím `#4B3F9E` (nút chính, mục đang chọn), nền `#F4F5FA`, chữ `#1D1B2E`, mực đỏ `#B42318` (con trỏ giờ hiện tại, lỗi), phấn vàng `#F2C14E` (mốc kế tiếp, số đếm việc chờ), lá non `#2F7D4F`. Màu "khóa" chuyển sang xám xanh `#334155`. Giá trị thật nằm ở `shared/base.css`. Điểm nhấn duy nhất là **dải mốc trong ngày** ở MH-08, MH-09, MH-11 (`drawRail` trong `shared/api-ui.js`), vẽ từ các mốc cấu hình MH-03: 07:00, 07:45, 08:30, 09:00, 09:15, 14:00, 16:00, 17:30. Giáo viên không đọc được MH-03 nên danh sách mốc đang đặt cố định trong `dayMilestones`. Cột tiền, giờ, số lượng và phần trăm dùng chữ số đồng độ rộng khi font hỗ trợ và căn phải để đối chiếu.

| Token chữ | Cỡ / chiều cao dòng | Độ đậm | Dùng cho |
| --- | --- | --- | --- |
| `type.page` | 28 / 36 px | 700 | Tiêu đề màn hình. Màn hình hẹp dùng 24 / 32 px |
| `type.section` | 20 / 28 px | 600 | Tiêu đề khu vực, modal, drawer |
| `type.body` | 16 / 24 px | 400–600 | Form, nội dung chính, thông báo |
| `type.table` | 14 / 20 px | 400–600 | Bảng dữ liệu, nhãn nút và bộ lọc |
| `type.meta` | 12 / 18 px | 500–600 | Thời điểm, mã tham chiếu phụ và badge |

| Nhóm | Token và giá trị | Cách dùng |
| --- | --- | --- |
| Khoảng cách | `space.1–8` lần lượt 4, 8, 12, 16, 20, 24, 28, 32 px | 4 giữa nhãn và chú thích, 8 giữa icon và chữ, 12 giữa bộ lọc, 16 cho lề trong chuẩn, 24 giữa khối, 32 giữa phần lớn |
| Bo góc | `radius.control` 8 px, `radius.panel` 12 px, `radius.dialog` 16 px, `radius.badge` 999 px | Dùng đúng loại bề mặt. Drawer áp sát mép, bo 12 px ở cạnh trong trên desktop |
| Đổ bóng | `shadow.panel` `0 1px 2px rgb(15 23 42 / 6%)`, `shadow.overlay` `0 12px 32px rgb(15 23 42 / 16%)` | Bảng dùng viền, chỉ dùng bóng nhẹ cho khối tách nền. Overlay dùng bóng cho lớp nổi |
| Kích thước tương tác | `size.control` tối thiểu 44 px chiều cao, vùng bấm icon tối thiểu 44 × 44 px | Ô nhập, nút, tab và ô chọn hàng. Badge tĩnh cao tối thiểu 24 px, cho phép xuống dòng |
| Chuyển động | `motion.feedback` 120 ms, `motion.overlay` 180 ms | Phản hồi hover hoặc mở ngăn. Bỏ chuyển động dịch chuyển khi bật giảm chuyển động |

Dùng tiếng Việt ngắn, nêu hành động và đối tượng trên nút, ví dụ **Gửi duyệt**, **Duyệt điều chỉnh**, **Xác nhận hủy lượt đón**. Định dạng ngày `dd/MM/yyyy`, giờ 24 giờ `HH:mm`, kỳ tháng `MM/yyyy`, tiền `300.000 đ`. Dùng **0** cho giá trị đã xác định bằng không, **Chưa ghi** cho dữ liệu chưa có và **Không áp dụng** khi chỉ tiêu không tính được.

## 2. Component và bố cục chung

| Component | Đặc tả sử dụng |
| --- | --- |
| **Sidebar** | Rộng 248 px trên màn hình từ 1024 px. Nhóm menu theo cây ở Bước 1. Chỉ hiện mục/tab có quyền hiệu lực của vai đang dùng. Tài khoản kiêm nhiệm đổi vai ở trang chủ, menu các vai không gộp vào nhau. Mục hiện tại có nền `surface.selected`, chỉ báo cạnh và trạng thái `aria-current`. Các lối tắt đến cùng màn hình trỏ đúng tab. Hàng đợi duyệt nằm trong từng nghiệp vụ, số đếm chỉ lấy hồ sơ thực sự thuộc quyền xử lý. |
| **Khung trang và thanh ngữ cảnh** | Thứ tự tiêu đề và tác vụ chính → lớp/ngày/ca, tuần hoặc kỳ/bữa → tab/bộ lọc → dữ liệu. Chỉ hiện trường liên quan, ví dụ MH-09 dùng lớp/ngày hoặc kỳ theo tab, MH-11 dùng lớp/ngày/bữa, MH-12 dùng kỳ thu. Mặc định lớp/ngày từ phạm vi hợp lệ và ngày làm việc đang xem. Nếu chỉ có một lớp hợp lệ, hiện giá trị cố định. Khi đổi ngữ cảnh, làm mới quyền và dữ liệu, bỏ chọn hàng của ngữ cảnh cũ. Hiện mốc đang áp dụng cạnh ngày ở các màn hình vận hành. |
| **Tabs, bộ lọc và liên kết chéo** | Tab thể hiện chế độ làm việc, bộ lọc thu hẹp dữ liệu trong tab. Có **Xóa bộ lọc** và số kết quả. Khi mở chi tiết hoặc đi sang màn hình liên quan, giữ tab, bộ lọc và vị trí có thể khôi phục khi quay lại. Liên kết chỉ mang tham chiếu nghiệp vụ cần thiết, kiểm tra quyền ở đích và dùng thông báo chung khi đích không truy cập được. |
| **Data Table** | Dùng bảng có tiêu đề cột và trạng thái sắp xếp đọc được. Đưa tên/mã và trạng thái chính về đầu hàng, tác vụ hàng ở cuối. Hàng mặc định tối thiểu 48 px, hàng thu gọn 44 px khi nội dung đủ chỗ. Có phân trang 25 dòng mặc định, tổng kết quả, thanh thao tác nhóm ghi rõ số dòng đã chọn. Checkbox chọn tất cả phải nói rõ phạm vi trang. Ở MH-08, giới hạn tổng số đã chọn trong một nhóm là 35. Mở chi tiết bằng tên hoặc nút rõ nghĩa. |
| **Form** | Nhãn luôn hiện trên trường, có chỉ báo bắt buộc, chú thích ngắn và lỗi cạnh trường. Lỗi khi gửi có tóm tắt và đưa focus tới lỗi đầu. Xem lại dữ liệu và ảnh hưởng trước khi gửi duyệt, hủy hoặc phát hành. Trong lúc gửi, giữ nhãn kèm trạng thái đang xử lý và chặn gửi lặp. Khi lỗi, giữ phần đã nhập hợp lệ và cho thử lại. Khi bản ghi đã đổi, hiện yêu cầu tải lại và đối chiếu trước khi gửi lại. |
| **Modal** | Hộp thoại 480 px cho xác nhận ngắn, 640 px cho form ngắn, thu theo khung nhìn. Tiêu đề là hành động, tiếp theo là đối tượng, lý do và ảnh hưởng. Nút đóng dùng **Quay lại** khi tác vụ chính là hủy lượt. Với xác nhận hủy, focus ban đầu ở lựa chọn quay lại. |
| **Drawer** | Ngăn bên phải rộng khoảng 560 px, có thể dùng 680 px cho so sánh trước/sau. Tiêu đề cố định, nội dung cuộn, footer giữ tác vụ hiện hành và không che trường khi focus. Thứ tự nhận diện đối tượng → trạng thái và căn cứ → tác vụ → lịch sử. Trên màn hình hẹp dùng toàn chiều rộng. |
| **Button, Badge, Alert** | Một nút chính cho mỗi vùng tác vụ, nút phụ dạng viền, liên kết cho điều hướng, đỏ cho xác nhận hủy. Badge là nhãn tĩnh, bộ lọc là điều khiển có trạng thái riêng. Cảnh báo cần xử lý đặt gần hàng hoặc trường liên quan. Thông báo thành công có thể dùng toast, còn lỗi ảnh hưởng quyết định và kết quả ghi nhóm hiển thị cố định trong vùng thao tác. |
| **Trạng thái dữ liệu** | Tải dữ liệu dùng skeleton theo kích thước bảng. Phân biệt **Chưa có dữ liệu** theo ngữ cảnh với **Không có kết quả** theo bộ lọc. Lỗi tải hiện nút **Thử lại**. Khi đổi lớp/ngày/kỳ, chỉ bật thao tác sau khi tải xong ngữ cảnh mới. |

**Màn hình hẹp và bàn phím.** Dưới 1024 px, sidebar mở từ nút **Menu**. Dưới 768 px, điều khiển lớp/ngày xếp lại theo hàng, bộ lọc phụ mở từ nút **Bộ lọc**, lề trang 16 px. Với bảng rộng, giữ cột nhận diện và trạng thái dễ thấy, cho cuộn trong vùng bảng và đưa chi tiết ít dùng vào drawer. Trang không cuộn ngang. Tab, nút và liên kết thao tác được bằng bàn phím. Modal và drawer dạng modal giữ focus trong vùng mở, hỗ trợ Escape theo quy tắc dữ liệu chưa lưu, rồi trả focus về nút mở hoặc vùng thao tác phù hợp. Nếu xác nhận hủy mở từ drawer, chỉ lớp trên cùng nhận focus và Escape. Icon đứng một mình có tên truy cập, lỗi liên kết với trường và kết quả cập nhật được thông báo cho trình đọc màn hình.

## 3. Áp dụng cho 14 màn hình

| Màn hình | Bố cục và component | Dữ liệu/cảnh báo nổi bật |
| --- | --- | --- |
| `MH-01` Tài khoản & phân quyền | Bảng tài khoản, drawer cấp/thu hồi và nhật ký khóa/mở | Trạng thái tài khoản và hiệu lực cấp quyền ở hai trường. Hiện lớp, ca, khoảng giờ, biến động ảnh hưởng quyền và quyền trực/duyệt ngoại lệ/duyệt hủy/duyệt chuyên cần theo từng dòng. |
| `MH-02` Danh mục dùng chung | Tab danh mục trường, lớp, biểu phí & miễn giảm. Drawer phiên bản và trình/duyệt | Hiện đồng thời trạng thái duyệt và hiệu lực. Cảnh báo trần sĩ số, ngày nghỉ đổi, biểu phí đã dùng cần phiên mới. Danh mục báo cáo có bộ phận, kỳ, hạn và chỉ tiêu. Tab miễn giảm có thêm bảng đơn theo trẻ: mức (số tiền hoặc %), từ kỳ, đến hết kỳ, trạng thái duyệt. |
| `MH-03` Cấu hình vận hành | Form theo nhóm mốc đón/trả, khóa, bữa ăn và bàn giao. Drawer phiên hiệu lực | Hiện nguồn danh sách, định mức và thứ tự mốc. Ngày đã phát sinh dữ liệu hiện phiên gắn với ngày. Ví dụ ngày demo có mốc chốt sáng 07:45 khi cấu hình ngày áp dụng mốc đó. |
| `MH-04` Hồ sơ trẻ & tiếp nhận | Bảng trẻ, tab đợt tiếp nhận, giấy tờ, giám hộ/ủy quyền, lưu ý, lịch sử. Modal đối chiếu trùng | `Tái nhập` giữ mã T01, hiện TN01/TN02 riêng. Tách quyết định tiếp nhận, điều kiện đi học, giấy tờ và lịch hẹn. Hiện giá trị đang dùng cạnh đề nghị sửa. Nêu hết hạn/thu hồi ủy quyền và lưu ý dị ứng `Chờ xác nhận` theo quyền. |
| `MH-05` Xếp lớp & sĩ số | Tab chờ xếp, theo ngày, biến động, tổng hợp kỳ. Modal xếp/chuyển và drawer hồi tố | Hiện điều kiện đi học, sĩ số đầu/tăng/giảm/cuối kỳ và chuyển nội bộ. Chặn vượt trần, cảnh báo vượt chỉ tiêu, lệch tuổi hoặc thiếu GV. Liên kết đối chiếu sang MH-09, MH-12, MH-14 theo ngày/kỳ bị ảnh hưởng. |
| `MH-06` Hồ sơ nhân sự | Bảng nhân sự, drawer hồ sơ/chứng chỉ/biến động | Hiện nghi trùng, lịch sử nhân sự quay lại, thiếu giấy tờ, hạn chứng chỉ, đủ điều kiện đứng lớp theo ngày và ảnh hưởng lớp/tài khoản. Nghỉ tối đa 5 ngày làm việc liên tục dẫn sang luồng đơn nghỉ MH-07. |
| `MH-07` Phân công & lịch | Tab phương án, lịch hiệu lực, đơn nghỉ, dạy thay, lịch của tôi | Khóa sửa khi chờ và chặn tự duyệt phương án. Chặn trùng ca/chủ nhiệm, cảnh báo thiếu GV hoặc người thay. Hiện dòng dạy thay 16/10 (PDT01, căn cứ đơn nghỉ) và 19/10–30/10 (PDT02, căn cứ tạm nghỉ BD01) có căn cứ và luồng duyệt riêng. Chặn chọn giáo viên chưa đủ điều kiện đứng lớp. Form dạy thay có chọn căn cứ **Đơn nghỉ** hoặc **Tạm nghỉ NV04** (một trong hai), chỉ liệt kê căn cứ của giáo viên dòng gốc. |
| `MH-08` Đón trả & báo nghỉ | Tab **Đón**, **Trả**, **Báo nghỉ**, **Tra cứu**. Bảng chọn nhóm, drawer ngoại lệ, modal xác nhận/hủy | Hiện trạng thái của trẻ, của lượt và của yêu cầu ở các trường riêng. Cảnh báo đến/trả muộn, trẻ còn ở trường cuối khung trả, báo nghỉ hoặc nghỉ dài ngày. Chi tiết luồng ở dưới. |
| `MH-09` Chuyên cần | Tab theo ngày, tổng hợp kỳ, điều chỉnh sau khóa. Drawer so sánh và duyệt | Tách bản bàn giao sáng, kết quả chính thức và đề nghị. Một kết quả hiệu lực/trẻ/ngày kể cả chuyển lớp; dòng `Đã thay thế` chỉ hiện trong lịch sử. Đề nghị có hai loại **Đổi kết quả** và **Ghi đúng lớp**. Hiện mốc khóa, chứng cứ, xung đột phiên và `Không áp dụng` khi mẫu số bằng 0. Ghi/hủy lượt đón từ mốc khóa tạo đề nghị, kể cả giờ đến thực tế sớm hơn. |
| `MH-10` Thực đơn tuần | Bảng tuần, drawer duyệt/thông báo/phản hồi/về sớm theo trẻ, ngày, bữa | Hiện phiên đã thông báo, thay đổi cần liên hệ lại, dị ứng/chế độ ăn và giờ về sớm. Bữa đã chốt dẫn tới MH-11 để lập đề nghị theo quyền. |
| `MH-11` Suất ăn theo bữa | Thanh lớp/ngày/bữa, bảng suất, drawer chốt/điều chỉnh/giao nhận | Hiện số chốt gốc, đề nghị, mức bếp xác nhận, số cần giao, thực giao, thực nhận. Số chốt 0 vẫn hợp lệ. Chặn số chốt/giao vượt sĩ số và thực nhận vượt thực giao. Cảnh báo thực giao lệch số cần giao, giảm vượt số cần giao và phân biệt giảm đã xác nhận với thiếu suất khi nhận. Hiện phiếu giao nhận cuối cùng của bảng chốt. |
| `MH-12` Bảng phải thu & đối soát tiền ăn | Bảng theo kỳ, drawer căn cứ từng ngày, trình/duyệt/phát hành | Hiện kỳ gốc và kỳ xử lý, tạm tính, ngày có mặt đã khóa (đọc từ MH-09, không nhập tay), quyết toán tiền ăn, miễn giảm (dòng số âm dưới khoản được giảm) và dư có (tự cấn khi phát hành, phần còn lại cấn ở MH-13). Bảng đã trình không sửa được. Nợ cũ có tham chiếu riêng. Hiện lý do `Treo` theo trẻ, gỡ khi hết cả nguyên nhân chưa khóa và đề nghị có thể đổi `Có mặt` đang chờ. Chặn thiếu biểu phí hoặc trùng trẻ/kỳ. |
| `MH-13` Thu tiền, biên lai & công nợ | Bảng theo trẻ/kỳ, modal ghi thu, drawer phân bổ và chứng từ | Hiện thu thiếu, thu gộp, chuyển khoản chờ đối chiếu, nợ quá hạn, biên lai phát hành, dư còn dùng và lịch sử. Chứng từ điều chỉnh/hoàn có quyết định riêng; từ chối bắt buộc lý do. |
| `MH-14` Báo cáo | Tab của tôi/đã nhận/tổng hợp, drawer phiên và ảnh chụp | Nháp chỉ hiện với người lập. Khi sửa nháp, người lập chọn dòng số liệu để ghi chú và đính kèm tệp. Hiện kỳ và phạm vi, hạn gửi, bộ phận thiếu, phản hồi theo phiên. Hiện phiên đang dùng trong tổng hợp và cờ nguồn đã đổi. Ngăn nguồn liệt kê điều kiện lọc và bản ghi mới khớp, không còn khớp hoặc đổi phiên ghi. |

### MH-08 · Giao nhận, ngoại lệ và hủy lượt

1. **Đón / Trả.** Bảng theo lớp/ngày, chọn tối đa 35 trẻ. Modal hiển thị danh sách đã chọn, giờ thực tế và điều kiện từng dòng. Ở tab Trả, ô người nhận ban đầu để trống. Hiện căn cứ **Giám hộ**, **Ủy quyền cố định** hoặc **Nhận trẻ hộ đã duyệt cho lượt này**, kèm hiệu lực. Sau xác nhận, báo từng dòng **Đã ghi** hoặc **Chưa ghi · lý do**. Giữ các dòng chưa ghi để người dùng xem và xử lý.
2. **Báo nghỉ / Tra cứu.** Báo nghỉ dùng form trẻ, **Từ ngày**, **Đến ngày** (bao gồm, đúng như phụ huynh báo), lý do và kênh nhận tin. Chú thích dưới trường ghi "Trẻ đi học lại từ ngày …" để người nhập kiểm tra; hệ thống tự lưu ngày đi học lại làm ngày kết thúc. Báo nghỉ một ngày nhập Từ = Đến. Hiện báo nghỉ như căn cứ, kết quả chuyên cần truy cập tại MH-09 theo quyền. Tra cứu có bộ lọc trẻ, lớp, ngày và người nhận, kèm cờ muộn/hủy và nhật ký theo quyền.
3. **Drawer nhận trẻ hộ.** Đầu ngăn hiện trẻ, lớp/ngày, người xin nhận, lượt dự kiến và trạng thái trẻ. Phần xác minh hiện kênh đã đăng ký, thời điểm/nội dung xác nhận của giám hộ, kết quả đối chiếu CCCD và người xác minh. Khi thiếu căn cứ, yêu cầu ở `Chờ xác minh`, trẻ vẫn `Đã đón`. Khi đủ căn cứ, người ghi gửi duyệt. Người có quyền duyệt đúng hồ sơ xem căn cứ và quyết định, từ chối kèm lý do. Khi duyệt, mở người nhận cho đúng trẻ/người/lượt. Trạng thái `Đã trả` chỉ xuất hiện sau khi ghi lượt trả thành công. Đề nghị chuyên cần đang chờ vẫn hiển thị riêng, trẻ có thể được trả khi đủ căn cứ giao nhận.
4. **Modal hủy lượt đón.** Hiện mã lượt, trẻ, thời điểm và lý do bắt buộc. Nếu còn lượt trả chưa hủy, chặn và giải thích. Người có quyền xác nhận hủy, hệ thống giữ lượt với nhãn `Đã hủy` và trả trạng thái trẻ về `Chưa đón`. Trước khóa, hiển thị chuyên cần sẽ được đối chiếu lại từ căn cứ còn lại. Từ mốc khóa, hiện liên kết đề nghị MH-09 và giữ kết quả đang dùng đến khi được duyệt.
5. **Modal hủy lượt trả.** Người có quyền đề nghị nhập lý do và xác nhận trẻ thực tế còn ở trường. Nút **Gửi duyệt hủy lượt trả** dành cho người lập, lượt chuyển sang **Lượt · Chờ duyệt hủy**. **Duyệt hủy lượt trả** và **Từ chối** chỉ hiện cho người có quyền quyết định và không hiện cho chính người đề nghị. Khi duyệt thành công, giữ lượt `Đã hủy` trong lịch sử và trả trạng thái trẻ về `Đã đón`. Bản bàn giao sáng giữ giá trị đã bàn giao.

Sau khi đóng modal/drawer, quay lại tab và giữ bộ lọc lớp/ngày. Khi chuyển từ modal chọn người nhận sang xác minh, giữ ngữ cảnh giao nhận và kiểm tra lại các dòng trước khi ghi.

### MH-10 → MH-11 · Điều chỉnh suất sau chốt

Tại MH-10, khi bữa đã chốt và người dùng có quyền truy cập dữ liệu đích, hiện **Mở đề nghị điều chỉnh suất**. Chuyển lớp, ngày, bữa và mã bảng chốt nếu đã có. Khi đến MH-11, tải đúng bảng chốt, đặt focus vào tiêu đề ngữ cảnh, mở vùng điều chỉnh và chỉ hiện nút **Lập đề nghị** nếu người dùng còn quyền lập. Người chỉ được xem thấy trạng thái và thông tin trong phạm vi quyền. Nếu bảng chốt thay đổi, hiển thị ngữ cảnh hiện hành để kiểm tra lại trước khi gửi. Khi quay về MH-10, khôi phục tuần, lớp, bữa và vùng phản hồi đã mở.

## 4. Badge và ca biên

Cột trạng thái ưu tiên một badge cho trạng thái chính của đối tượng. Hiện cờ phụ có ảnh hưởng tới thao tác ngay cạnh đó, phần còn lại đưa vào chi tiết có tên nhóm. Ví dụ MH-08 hiện **Trẻ · Đã đón** và **Yêu cầu · Chờ xác minh**. MH-14 hiện **Quyết định · Đã duyệt** và **Nguồn · Cần cập nhật**. Cùng một nhãn có thể xuất hiện trên nhiều đối tượng, kèm tên đối tượng khi dễ nhầm.

| Token | Chữ / nền | Nhãn áp dụng |
| --- | --- | --- |
| `status.neutral` | `#334155` / `#F1F5F9` | Nháp, Dự kiến, Chưa đón, Chờ xếp, Đã hủy, Hết hiệu lực, Ngừng áp dụng, Không áp dụng |
| `status.info` | `#1E40AF` / `#EFF6FF` | Đã gửi, Đã thông báo, Sắp áp dụng, Tái nhập, Dạy thay, Dư có, Mở, Đang cập nhật |
| `status.pending` | `#854D0E` / `#FFFBEB` | Chờ duyệt, Chờ xác minh, Chờ xác nhận, Chờ duyệt hủy, Chờ đủ điều kiện bắt đầu học, Chờ đối chiếu chuyển khoản |
| `status.success` | `#166534` / `#F0FDF4` | Đã duyệt, Hoạt động, Có hiệu lực, Đang học, Có mặt, Đã đón, Đã trả, Đã chốt, Đã bàn giao, Đã phát hành, Đã đối soát, Khớp |
| `status.warning` | `#9A3412` / `#FFF7ED` | Cần cập nhật, Yêu cầu bổ sung, Cần đối chiếu hồi tố, Chênh lệch, Treo, Đến muộn, Trả muộn, Thiếu giấy tờ, Sắp hết hạn, Còn nợ, Vắng có phép |
| `status.danger` | `#991B1B` / `#FEF2F2` | Từ chối, Quá hạn, vượt trần bị chặn, cảnh báo dị ứng có ảnh hưởng tới bữa, người nhận không đủ điều kiện, Vắng không phép |
| `status.locked` | `#4C1D95` / `#F5F3FF` | Khóa tài khoản, Khóa ngày, Khóa kỳ, Thu hồi. Hiện biểu tượng khóa nếu thao tác liên quan bị khóa. |

`Yêu cầu bổ sung` hoặc trả lại về `Nháp` dùng đúng nhãn nghiệp vụ của màn hình, kèm ý kiến và bước tiếp theo. Trạng thái đời sống hồ sơ như **Nghỉ dài ngày**, **Bảo lưu**, **Thôi học** và **Tạm nghỉ** dùng nhãn trung tính kèm ngày hiệu lực. Ngày đã khóa hay ca đã bàn giao vẫn có thể có đề nghị điều chỉnh riêng. Badge `Dư có` đi cạnh số tiền còn dùng, khoản nợ hiển thị ở dòng riêng.

## 5. Phân quyền, dữ liệu nhạy cảm và lịch sử

### Hiển thị tác vụ duyệt

| Điều kiện ở bản ghi đang xem | UI |
| --- | --- |
| Có thẩm quyền BGH đúng chức danh/phạm vi, hoặc có quyền được giao/ủy quyền còn hiệu lực cho đúng thao tác, và hồ sơ đủ điều kiện | Hiện nút với tên quyết định cụ thể. Drawer có thể ghi nguồn quyền **Theo chức danh** hoặc **Được giao đến …** cho chính người xử lý. |
| Có quyền xem, lập hoặc xác minh, thiếu quyền quyết định | Ẩn **Duyệt**, **Từ chối** và **Trả lại** dưới dạng tác vụ quyết định. Hiện trạng thái và bước tiếp theo, ví dụ **Đang chờ người có thẩm quyền duyệt**. |
| Có quyền quyết định nhưng hồ sơ thiếu căn cứ, đã đổi trạng thái, hoặc là phương án do chính mình lập ở MH-07 | Thay tác vụ quyết định bằng lý do ngay trong vùng xử lý, ví dụ **Cần hoàn tất xác minh** hoặc **Người lập phương án không được tự duyệt**. |
| Quyền hết hạn hoặc dữ liệu thay đổi trong lúc mở ngăn | Khi gửi, máy chủ kiểm tra lại thao tác, bản ghi, lớp/bộ phận, ngày, ca, hiệu lực quyền và trạng thái. UI tải trạng thái mới, bỏ tác vụ đã mất quyền và hiển thị kết quả thực tế. |

Bốn quyền cần hiển thị riêng khi cấp/thực hiện là duyệt nhận trẻ hộ, duyệt hủy lượt trả, duyệt điều chỉnh chuyên cần và duyệt thực đơn. Với MH-04, sửa ngày sinh/giám hộ chính theo thẩm quyền hiệu trưởng, lưu ý chăm sóc theo thẩm quyền phó hiệu trưởng chuyên môn như Bước 1. Quyền duyệt một hồ sơ và quyền xem đầy đủ CCCD được đánh giá độc lập.

### CCCD và dữ liệu theo vai trò

- Danh sách, tìm kiếm, tra cứu, modal chọn người nhận, in và xuất thông thường dùng giá trị che hoặc nhãn **Đã ẩn** theo phạm vi. Khi được phép thấy đuôi để phân biệt, hiển thị dạng `•••• •••• 1234`. Tìm kiếm thông thường dùng tên hoặc mã nội bộ.
- Chỉ mục **Đối chiếu CCCD** trong drawer được mở số đầy đủ, theo thao tác chủ động của tài khoản có quyền đối chiếu cho đúng hồ sơ. Máy chủ chỉ trả số đầy đủ khi kiểm tra quyền thành công. Ẩn lại khi đóng ngăn, đổi trẻ/ngữ cảnh hoặc mất quyền. Nhật ký đối chiếu lưu người xem, thời điểm và mã hồ sơ, với số CCCD nằm ngoài nội dung nhật ký và thông báo.
- Số đầy đủ vắng mặt trong tải dữ liệu danh sách, URL, DOM của giao diện đã che và dữ liệu lưu trình duyệt. Người duyệt có thể thấy kết quả đối chiếu và căn cứ trong phạm vi được phép. Bếp thấy lưu ý liên quan tới ăn uống theo bữa, kế toán thấy thông tin định danh cần cho thu phí. Trường ngoài phạm vi được loại khỏi dữ liệu trả về lẫn giao diện.

### Phiên bản, hồi tố và chứng từ

| Tình huống | Hiện ở danh sách | Hiện trong chi tiết |
| --- | --- | --- |
| **Phiên danh mục/cấu hình** · MH-02, MH-03, MH-07, MH-10 | Phiên đang áp dụng tại ngày đang xem, và cờ có phiên sắp áp dụng nếu liên quan | Số phiên, hiệu lực từ/đến, người và thời điểm duyệt. Có so sánh các trường thay đổi. Hiện rõ nhãn **Đang áp dụng**, **Sắp áp dụng**, **Hết hiệu lực** theo ngày chọn. Khi xem ngày đã phát sinh dữ liệu, lấy phiên đã gắn với ngày. |
| **Hồi tố, điều chỉnh chuyên cần** · MH-05, MH-09, MH-12 | Badge **Cần đối chiếu hồi tố** hoặc trạng thái đề nghị, kèm ngày hoặc kỳ ảnh hưởng | Hai mốc **Ngày ghi** và **Ngày hiệu lực**, lý do, trước/sau, căn cứ, người duyệt và liên kết đúng ngữ cảnh. Hiện giá trị đang dùng trong khi đề nghị chờ duyệt. Ở MH-12, hiện kỳ gốc/kỳ xử lý, lý do treo và căn cứ từng ngày. |
| **Điều chỉnh suất** · MH-11 | Trạng thái chốt/giao nhận và cờ chênh lệch | Hiện **Chốt gốc → Điều chỉnh được xác nhận → Cần giao → Thực giao → Thực nhận**, kèm số đề nghị và mức bếp chấp nhận toàn phần/một phần hoặc từ chối. Ví dụ chốt 23 và xác nhận +1 thì cần giao 24, thực giao 24, thực nhận 24 là **Khớp**. |
| **Dư có và chứng từ** · MH-12, MH-13 | Dư còn dùng, nợ và trạng thái chứng từ có trường riêng | Ví dụ nộp 4.000.000 đ, phân bổ 3.700.000 đ, dư 300.000 đ. **Cấn trừ** dẫn đến khoản phải thu kỳ sau và giữ số lần thu. **Hoàn** khi phụ huynh đề nghị hoặc trẻ thôi học dẫn đến phiếu thu nguồn, khoản gốc có thể để trống theo nghiệp vụ. Hiện số tiền, nguồn, đích, lý do, kỳ, trạng thái duyệt và số dư sau xử lý. Biên lai gốc luôn xem được theo quyền. |
| **Báo cáo và ảnh chụp** · MH-14 | Phiên dùng trong tổng hợp, trạng thái duyệt, cờ **Cần cập nhật** khi nguồn của phiên đã duyệt đổi | Mỗi phiên có thời điểm chụp, nguồn, số liệu và phản hồi riêng. BC01 (biến động sĩ số lớp B) phiên 1 đã duyệt có giá trị 0. Biến động XL01 làm nguồn thành 1, phiên 1 vẫn được dùng và có cờ. Phiên 2 gửi lại chụp 1, được dùng cho tổng hợp khi đã duyệt. Nếu nguồn của bản đang **Đã gửi** đổi, BGH xem căn cứ để yêu cầu bổ sung. |

Chi tiết lịch sử mặc định thu gọn. Khi mở, sắp theo thời gian, nêu rõ bản đang áp dụng/đang tổng hợp, bản đang xem và bản đang chờ. Mỗi trạng thái nêu ở đây đã có cột hoặc giá trị CHECK tương ứng trong schema SQLite; bảng đối chiếu ở [Bước 1](screen-map.md#đối-chiếu-với-schema-sqlite). Khi dựng prototype, dùng dữ liệu demo trong `database/seed_demo.sql`. Prototype hiện lấy mọi mã trẻ, nhân sự, lớp, biểu phí và chuyên cần mẫu từ `prototype/shared/scenario.js`; mỗi màn ghi rõ thời điểm mẫu của nó. Khi nối dữ liệu thật, trạng thái hiển thị phải lấy từ dữ liệu và quy tắc nghiệp vụ tương ứng.

## 6. Tiêu chí kiểm tra khi dựng giao diện

- Kiểm tra ở 375, 768, 1024 và 1440 px. Rà chữ dài có dấu, bảng rộng, zoom, thứ tự Tab, focus khi mở/đóng lớp phủ, và tương phản chữ trên nền trạng thái.
- Kiểm tra người chỉ xem, BGH đúng/sai thẩm quyền, từng quyền được giao trong/ngoài phạm vi và quyền vừa hết hiệu lực khi đang mở ngăn. Kiểm tra cả liên kết trực tiếp, gửi form và xuất dữ liệu.
- Chạy MH-08 với một nhóm có dòng hợp lệ và dòng bị chặn, ngoại lệ thiếu căn cứ, hủy đón có lượt trả và hủy trả cần duyệt. Kiểm tra khôi phục tab/bộ lọc và cách che CCCD theo quyền.
- Chạy điều hướng MH-10 → MH-11 với đúng lớp/ngày/bữa, ca chốt 0 rồi xác nhận +1, cùng hai nhánh dùng/hoàn dư có và báo cáo hồi tố từ 0 lên 1. Đối chiếu trạng thái, ảnh hưởng và căn cứ ở từng màn hình.

