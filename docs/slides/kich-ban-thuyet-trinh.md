# Kịch bản thuyết trình · Hệ thống thông tin quản lý trường mầm non

Kịch bản đi kèm [slide-bao-cao.html](slide-bao-cao.html) (39 slide). Phần lời nói viết theo văn nói, xưng "em/chúng em" với thầy cô. Không cần đọc thuộc từng chữ, chỉ cần giữ ý và con số.

## 1. Phân công và thời lượng

| Phần | Slide | Người nói | Thời lượng |
| --- | --- | --- | ---: |
| Mở đầu | 1–2 | TV1 · Mai Đức Hiếu | 0:50 |
| 01 Khảo sát | 3–7 | TV1 | 3:25 |
| 01 Khảo sát | 8–10 | TV2 · Phạm Anh Phú | 1:50 |
| 01 → 02 Từ khảo sát sang phân tích | 11–12 | TV2 | 1:40 |
| 02 Phân tích · BFD | 13–14 · 15 | TV1 · TV2 | 1:55 |
| 02 Phân tích · Sơ đồ lớp | 16–18 · 19–20 | TV1 · TV2 | 3:35 |
| 03 Thiết kế giao diện · 14 màn hình | 21–24, 26–27 · 24–25, 27–28 | TV1 · TV2 | 4:40 |
| 04 Cài đặt | 29–30 · 31–32 | TV1 · TV2 | 2:45 |
| 05 Kiểm thử | 33 · 34 | TV1 · TV2 | 1:15 |
| 06 Rà soát checklist | 35–36 · 37–39 | TV1 · TV2 | 2:45 |
| **Trình bày** | | | **≈ 25 phút** |
| Demo trực tiếp | mục 3 | Cả hai | ≈ 7 phút |

Mỗi thành viên trình bày phần mình sở hữu và giải thích một mẫu thiết kế, vì checklist chấm hỏi chéo từng người. Slide 24 và 27 có hai người nói, mỗi người nói màn hình của mình. Nếu thời gian ngắn, bỏ slide 6, 9, 21, 32, 35, nói lướt slide 14–15 và chỉ đọc tên màn hình ở slide 22–28, mỗi slide khoảng 10 giây (còn khoảng 18 phút).

**Câu chuyển lượt** đã ghi ở cuối slide trước mỗi lần đổi người. Người không nói đứng cạnh máy, bấm chuyển slide.

## 2. Lời nói theo từng slide

### Slide 1 · Trang bìa · TV1 · 0:20

> Chúng em chào thầy cô. Nhóm em gồm hai thành viên: em là Mai Đức Hiếu, TV1, và bạn Phạm Anh Phú, TV2. Đề tài của nhóm là hệ thống thông tin quản lý trường mầm non. Hôm nay chúng em báo cáo lần 1, đi qua đủ năm bước từ khảo sát tới kiểm thử, và tự đánh giá theo checklist.

### Slide 2 · Sáu yêu cầu · TV1 · 0:30

> Bài báo cáo đi theo đúng sáu yêu cầu của thầy cô. Ở phần khảo sát, chúng em bổ sung phần hiện trạng và làm rõ bốn output được dùng thế nào khi phân tích. Ở phần phân tích, tên chức năng trong BFD đều là động từ, và ERD được vẽ lại dưới dạng sơ đồ lớp UML.
>
> Trường trong đề tài là trường giả định. Biểu mẫu và số liệu là mô phỏng, giảng viên đã cho phép dùng thay biểu mẫu thu tại cơ sở.

### Slide 3 · Bối cảnh và 4W+1H · TV1 · 0:40

> Cơ sở giả định là Trường Mầm non Hoa Hướng Dương: 135 trẻ, 5 lớp từ Nhà trẻ 20 trẻ đến Lá 35 trẻ, 18 nhân sự. Chúng em khảo sát 9 nghiệp vụ.
>
> Chúng em đặt câu hỏi theo 4W+1H. Ai làm: năm bộ phận là Ban giám hiệu, văn phòng, giáo viên, kế toán, bếp. Làm gì: 9 nghiệp vụ từ tiếp nhận hồ sơ tới báo cáo. Khi nào: theo các mốc trong ngày 07:30, 08:30, 09:00 và theo kỳ thu. Còn câu "bằng cách nào" thì hiện tại trường dùng sổ giấy, Excel, Zalo. Câu trả lời này dẫn sang slide hiện trạng.

*Chỉ vào:* dòng How ở cuối bảng.

### Slide 4 · Một ngày theo cách làm hiện tại · TV1 · 0:50

> Đây là một ngày ở trường theo cách làm hiện tại. Sáng giáo viên ghi giờ đón vào sổ giao nhận, phụ huynh báo nghỉ qua Zalo. 08:30 giáo viên đếm trẻ rồi gọi bếp báo cơm. Trong ngày điểm danh trên sổ lớp in sẵn, dạy thay thì xếp qua tin nhắn. Chiều trả trẻ thì giáo viên nhận người đón theo trí nhớ. Cuối tháng kế toán cộng sổ điểm danh, tính tiền ăn bằng Excel.
>
> Mỗi mũi tên là một lần chép lại bằng tay. Bảng dưới cho thấy mỗi bộ phận lưu ở đâu và phải chép gì sang bộ phận khác.

*Chỉ vào:* các nhãn công cụ màu vàng.

### Slide 5 · Hạn chế và hướng giải quyết · TV1 · 0:45

> Từ hiện trạng, chúng em rút ra sáu hạn chế chính. Ví dụ dòng đầu: đón và điểm danh ghi ở hai sổ nên trẻ đã đón vẫn bị ghi vắng. Hệ thống mới giải quyết bằng quy tắc QT-DT-01: lượt đón là nguồn duy nhất của "Có mặt". Hay dòng ba: người nhận trẻ dựa vào trí nhớ, hệ thống mới kiểm giám hộ và ủy quyền còn hiệu lực.
>
> Mỗi hạn chế thành một yêu cầu YC và một quy tắc QT. Tổng cộng khảo sát có 55 quy tắc và 48 yêu cầu. Mỗi quy tắc ghi rõ loại: hiện trạng, hiện trạng có bổ sung, hoặc đề xuất.

### Slide 6 · Bốn output · TV1 · 0:30

> Theo hướng dẫn, khảo sát phải ra bốn output. Thứ nhất, 8 biểu mẫu. Thứ hai, 5 báo cáo, trong đó BC-05 là báo cáo tổng hợp toàn trường. Thứ ba, 23 nhóm dữ liệu dùng chung, mỗi nhóm ghi rõ ai tạo, ai duyệt, ai dùng. Thứ tư, 9 quy trình, mỗi quy trình đủ 9 mục.
>
> Các mẫu dùng chung mã trẻ và số liệu. Ví dụ trẻ HS2026-042 có mặt ở năm mẫu với cùng ngày vào lớp và cùng số ngày vắng, nên đối chiếu chéo được.

### Slide 7 · Output 1 · Biểu mẫu · TV1 · 0:40

> Đây là trích Mẫu 02, sổ điểm danh và giao nhận lớp Mầm 1 ngày 14/10. Thầy cô nhìn dòng HS2026-042: lúc 08:30 trẻ đang "vắng có phép", nhưng 08:50 bà ngoại đưa đến, nên cuối ngày là "có mặt, đến muộn". Dòng HS2026-061 lúc khóa là "chờ xác minh", sau khi phụ huynh xác nhận thì thành "vắng không phép".
>
> Những tình huống này là ca biên mà phần phân tích và kiểm thử dùng lại. Trong 8 mẫu có 4 mẫu dạng chính – chi tiết: 02, 03, 04, 05.
>
> Phần báo cáo, dữ liệu và quy trình do bạn Phú trình bày.

### Slide 8 · Output 2 · Báo cáo · TV2 · 0:35

> Em xin trình bày tiếp. Đây là Mẫu 05, báo cáo tổng hợp tháng 09. Mỗi chỉ tiêu lấy từ một bản nguồn đã duyệt: văn phòng cho sĩ số 135 trẻ, giáo viên cho chuyên cần 94,6%, bếp cho 7.238 suất, kế toán cho số còn phải thu 7,3 triệu.
>
> BC-05 là báo cáo liên phân hệ: lấy BC-01, BC-04 của TV1 và BC-02, BC-03 của TV2. Ban giám hiệu không tự tính lại, nên mỗi con số có bộ phận đứng tên.

### Slide 9 · Output 3 · Dữ liệu · TV2 · 0:35

> Output thứ ba là dữ liệu và chủ sở hữu. Nguyên tắc là mỗi loại dữ liệu chỉ có một nơi tạo và sửa, bộ phận khác chỉ đọc số đã chốt. Ví dụ lượt đón do giáo viên tạo, điểm danh và suất ăn chỉ đọc. Bảng phải thu do kế toán tạo, báo cáo chỉ đọc.
>
> Ma trận Tạo, Duyệt, Xem của năm bộ phận trên chín nghiệp vụ sau này thành bảng phân quyền RBAC.

### Slide 10 · Output 4 · Quy trình · TV2 · 0:40

> Output thứ tư là 9 quy trình. Ví dụ này đi qua cả hai thành viên. Bước 1 là NV08 của em: giáo viên ghi lượt đón. Bước 2 là NV03 của TV1: lượt đón tạo "có mặt", số lúc 08:30 là bản bàn giao cho bếp. Bước 3: 09:00 khóa ngày, sau đó muốn sửa phải đề nghị và được duyệt. Bước 4: bếp và kế toán dùng số đã chốt.
>
> TV1 làm 4 quy trình, TV2 làm 5. Mỗi quy trình có các nhánh ngoại lệ như nhận trẻ hộ, đón sau 09:00, chuyển lớp hồi tố.

### Slide 11 · Bốn output dùng thế nào khi phân tích · TV2 · 0:50

> Slide này trả lời câu hỏi bốn output được dùng thế nào ở bước phân tích.
>
> Biểu mẫu: mỗi cột thành một thuộc tính, mã trên mẫu thành khóa, phần chính – chi tiết thành hai lớp nối 1–n, số liệu mẫu thành ca kiểm thử. Báo cáo: mỗi chỉ tiêu cho biết cần nguồn nào, ai lập, ai duyệt, từ đó ra nhóm chức năng F1.9 và UC-10. Dữ liệu: bên nào tạo thì bên đó là tiến trình duy nhất được ghi vào kho dữ liệu, ra 10 kho D1 đến D10 của DFD. Quy trình: cột "làm gì" của bảng 4W+1H thành động từ của chức năng BFD, cột "ai" thành tác nhân, quy tắc thành ràng buộc.
>
> Ma trận truy vết nối các thứ này theo hai chiều, không chức năng lá nào thiếu use case.

### Slide 12 · Ví dụ một dòng sổ đi vào mô hình · TV2 · 0:50

> Đây là ví dụ cụ thể. Bên trái là các cột của Mẫu 02. Cột "mã trẻ" thành `TRE.ma`. Cột "đón vào" thành `luc_thuc_te` của lượt giao nhận loại Đón. "Tình trạng 08:30" thành `ban_giao` của chuyên cần ngày. "Ghi chú xác minh" thành đề nghị điều chỉnh có giá trị trước và sau.
>
> Bên phải là chuỗi từ quy trình. Ở NV08, giáo viên ghi giờ đón. Thành chức năng F1.8.2 "Đón trẻ và chuyển lượt đón sang NV03". Thành UC-08 "Đón trẻ theo nhóm", tối đa 35 trẻ một lần. Trong DFD là tiến trình 9.2 ghi kho D9. Cuối cùng là lớp `LUOT_GIAO_NHAN`, màn hình MH-08 và `HandoffService` trong code.
>
> Phần BFD xin mời bạn Hiếu.

### Slide 13 · BFD ba cấp · TV1 · 0:45

> BFD có 3 cấp: hệ thống, 7 nhánh cấp 2 và 14 lá. Mỗi lá là một chức năng chương trình và có đúng một form, từ `MH-01` đến `MH-14`. Tên lá theo dạng động từ cộng đối tượng, vì BFD trả lời câu hỏi hệ thống làm gì.
>
> TV1 chủ trì 4 nhánh: hệ thống, danh mục, trẻ và lớp học, bữa ăn. TV2 chủ trì 3 nhánh: nhân sự, báo cáo, học phí. Form giao nhận trẻ nằm trong nhánh trẻ và lớp học nhưng do TV2 làm.

### Slide 14 · Chức năng chi tiết · Nền tảng và TV1 · TV1 · 0:35

> Khảo sát tách 14 lá thành 43 chức năng chi tiết, mã F1.0 đến F1.9 theo số nghiệp vụ. Đây là 20 chức năng của nền tảng và TV1. Ví dụ nhóm Điểm danh: tạo bảng điểm danh, tiếp nhận lượt đón và chốt theo mốc 07:30, 08:30, 09:00, đề nghị và duyệt điều chỉnh sau khóa, tổng hợp và khóa kỳ. Mỗi chức năng đều bắt đầu bằng một động từ và thuộc ít nhất một use case.

### Slide 15 · Chức năng chi tiết · TV2 · TV2 · 0:35

> Phần TV2 có 23 chức năng. Nhóm Đón trả trẻ có 6, nhiều nhất hệ thống: ghi nhận báo nghỉ, đón trẻ, xác minh và duyệt nhận trẻ hộ, trả trẻ, tra cứu, hủy lượt ghi nhầm.
>
> Ở dưới là các luồng liên phân hệ. Quan trọng nhất là F1.8 sang F1.3: lượt đón tạo "có mặt", và F1.3 sang F1.6: kế toán dùng ngày có mặt đã khóa.

### Slide 16 · Từ ERD sang sơ đồ lớp · TV1 · 0:45

> Phần ERD chúng em vẽ lại bằng ký hiệu sơ đồ lớp UML. Bảng bên trái là quy tắc chuyển: thực thể thành lớp có ngăn tên và ngăn thuộc tính, thuộc tính có kiểu, khóa ngoại thành liên kết có bội số, liên kết n–n có thuộc tính thành lớp liên kết, thực thể phụ thuộc vòng đời thành quan hệ hợp thành.
>
> Mô hình lúc phân tích có 52 lớp, 88 liên kết, chia 10 gói theo kho dữ liệu. Sau đó chúng em gộp bốn lớp quan hệ 1–1, hiện còn 48 thực thể. Ở dưới là ánh xạ sang code: ví dụ `GIAM_HO` ứng với lớp `GuardianLink`, `CHUYEN_CAN_NGAY` ứng với `DailyAttendance`. Các lớp domain này giữ quy tắc nghiệp vụ.

### Slide 17 · Sơ đồ lớp 1 · Hồ sơ, lớp, nhân sự · TV1 · 0:45

> Sơ đồ thứ nhất là hồ sơ, lớp và nhân sự. Có ba lớp liên kết n–n màu vàng. `GIAM_HO` nối trẻ với người liên hệ. `LICH_SU_XEP_LOP` nối trẻ với lớp. `PHAN_CONG` nối nhân sự với lớp. Cả ba đều có từ ngày, đến ngày, nên tra được trẻ học lớp nào hay giáo viên nào phụ trách vào một ngày bất kỳ.
>
> Hai chi tiết: `LICH_SU_XEP_LOP` có bội số 0..1 ở phía lớp, vì dòng thôi học không có lớp đích. `GIAY_UY_QUYEN` lưu ngày kết thúc bằng "đến ngày" cộng 1, theo quy tắc QT-HS-05.

### Slide 18 · Sơ đồ lớp 2 · Vận hành trong ngày · TV1 · 0:50

> Sơ đồ thứ hai là vận hành trong ngày, chỗ hai phân hệ gặp nhau nhiều nhất. Các đường màu đỏ là liên kết liên phân hệ.
>
> `CHUYEN_CAN_NGAY` của TV1 trỏ tới `LUOT_GIAO_NHAN` của TV2, bội số 0..1, đó là quy tắc lượt đón là nguồn của "có mặt". Nó cũng trỏ tới báo nghỉ của TV2 làm căn cứ vắng có phép. Liên kết tự thân `thayThe` giữ dòng cũ khi chuyên cần được điều chỉnh. Phía dưới là suất ăn: bảng chốt suất hợp thành các dòng chi tiết suất, mỗi dòng gắn với chuyên cần của một trẻ.
>
> Hai sơ đồ còn lại bạn Phú trình bày.

### Slide 19 · Sơ đồ lớp 3 · Học phí · TV2 · 0:40

> Sơ đồ thứ ba là học phí. Bảng phải thu hợp thành các khoản phải thu. Phiếu thu phân bổ vào nhiều khoản qua lớp liên kết `PHAN_BO_THANH_TOAN`, vì một lần nộp có thể trả nhiều khoản và một khoản có thể trả nhiều lần.
>
> Đường đỏ bên phải là điểm nối với TV1: mỗi dòng `CAN_CU_NGAY` của đối soát tiền ăn trỏ về một dòng chuyên cần đã khóa. Nhờ vậy kế toán giải thích được từng đồng tiền ăn.

### Slide 20 · Sơ đồ lớp 4 · Báo cáo và phân quyền · TV2 · 0:35

> Sơ đồ cuối là báo cáo và phân quyền. Báo cáo hợp thành các phiên bản, mỗi phiên hợp thành ảnh chụp số liệu, mỗi ảnh chụp giữ nguồn và điều kiện lọc. Nhờ vậy khi nguồn đổi, hệ thống chạy lại điều kiện để biết phiên đã duyệt còn đúng không.
>
> Phía dưới là phân quyền: tài khoản được cấp quyền qua lớp liên kết `CAP_QUYEN`, có phạm vi lớp và thời hạn.
>
> Phần thiết kế giao diện xin mời bạn Hiếu.

### Slide 21 · Khung dùng chung và 14 màn hình · TV1 · 0:35

> Hai phân hệ dùng chung một khung điều hướng và 14 màn hình, chia thành năm nhóm menu. Menu và nút thao tác hiện theo quyền đang có hiệu lực, giáo viên chỉ thấy các nhóm được cấp.
>
> Mỗi màn hình có cùng bố cục: bộ lọc ngày, giờ, lớp, rồi tab danh sách, rồi ngăn chi tiết. Ngày hiện dd/mm/yyyy, tiền có dấu chấm. Kiểm tra hai lớp: form báo lỗi tiếng Việt, tầng nghiệp vụ và CSDL kiểm lại.

### Slide 22 · MH-01, MH-02 · Tài khoản và danh mục · TV1 · 0:35

> Từ slide này chúng em đi qua đủ 14 màn hình, ảnh chụp từ hệ thống chạy thật với dữ liệu demo. Nhóm Quản trị có MH-01 tài khoản và phân quyền: hiệu trưởng khóa, mở tài khoản, cấp và thu hồi quyền theo lớp và thời hạn. MH-02 là danh mục dùng chung: văn phòng lập danh mục lớp, kế toán lập biểu phí, ban giám hiệu duyệt, người lập không được tự duyệt.

### Slide 23 · MH-03, MH-04 · Cấu hình và hồ sơ trẻ · TV1 · 0:35

> MH-03 là cấu hình vận hành: các mốc đón, chốt bữa, bàn giao 08:30, khóa 09:00 có phiên hiệu lực, nhập sai thứ tự mốc thì bị chặn. MH-04 là hồ sơ trẻ của văn phòng, có các tab đợt tiếp nhận, giấy tờ, giám hộ, ủy quyền, lưu ý chăm sóc. Ô "đến ngày" của ủy quyền hiện đúng như trên giấy, không hiện giá trị cộng 1 đã lưu.

### Slide 24 · MH-05, MH-06 · Xếp lớp và nhân sự · TV1 → TV2 · 0:35

> **TV1:** MH-05 là xếp lớp và sĩ số. Văn phòng trình, ban giám hiệu duyệt. Xếp vượt trần sĩ số thì bị chặn, chuyển lớp hồi tố hiện ngày bị ảnh hưởng.
>
> **TV2:** MH-06 là hồ sơ nhân sự của em: hồ sơ, bằng cấp, biến động. Chứng chỉ sắp hết hạn có cảnh báo, tạm nghỉ thì khóa tài khoản. Thầy cô có thể thấy hai màn hình của hai thành viên dùng chung một khung.

### Slide 25 · MH-07, MH-08 · Phân công và đón trả · TV2 · 0:35

> MH-07 là phân công và lịch: phương án đi từ nháp, chờ duyệt tới đã duyệt, có đơn nghỉ ngắn và dạy thay, trùng ca bị chặn. Phân công này quyết định giáo viên được thao tác lớp nào ở MH-08. MH-08 là đón trả, đăng nhập bằng giáo viên An: bốn tab đón, trả, báo nghỉ, tra cứu. Giáo viên tích chọn tới 35 trẻ rồi bấm Ghi đón, bấm Trả trên dòng của trẻ và chọn người nhận theo tên. Nhận trẻ hộ phải xác minh và duyệt.
>
> Hai màn hình tiếp theo xin mời bạn Hiếu.

### Slide 26 · MH-09, MH-10 · Chuyên cần và thực đơn · TV1 · 0:35

> MH-09 là chuyên cần của giáo viên: khóa ngày, theo ngày, tổng hợp kỳ, điều chỉnh sau khóa. Kết quả "có mặt" ở đây lấy từ lượt đón của MH-08. MH-10 là thực đơn tuần, đăng nhập bằng bộ phận bếp. Thầy cô để ý menu bên trái: bếp chỉ thấy thực đơn, suất ăn và báo cáo, không thấy màn hình điểm danh, đúng nguyên tắc chia hệ thống con theo bộ phận.

### Slide 27 · MH-11, MH-12 · Suất ăn và phải thu · TV1 → TV2 · 0:35

> **TV1:** MH-11 là suất ăn theo bữa: giáo viên chốt suất, điều chỉnh sau chốt phải có bếp xác nhận, cuối cùng là phiếu giao nhận.
>
> **TV2:** MH-12 là bảng phải thu của kế toán, dạng chính – chi tiết: bảng theo kỳ rồi đến từng khoản. Ngày có mặt để tính tiền ăn đọc từ MH-09, kế toán không nhập tay.

### Slide 28 · MH-13, MH-14 · Thu tiền và báo cáo · TV2 · 0:35

> MH-13 là thu tiền, biên lai và công nợ: tiền nộp được phân bổ vào khoản cũ trước, phần thừa thành số dư có, điều chỉnh và hoàn tiền đi qua chứng từ có duyệt. MH-14 là báo cáo, đăng nhập bằng hiệu trưởng. BC01 phiên 1 đang "cần cập nhật" vì chuyển lớp XL01 làm đổi sĩ số sau khi đã duyệt. Lát nữa trong demo chúng em sẽ làm lại đúng tình huống này.
>
> Phần cài đặt xin mời bạn Hiếu.

### Slide 29 · Kiến trúc phân tầng · TV1 · 0:35

> Ứng dụng viết bằng Python thư viện chuẩn và SQLite, chia ba tầng: giao diện, dịch vụ với domain, và dữ liệu. TV1 và TV2 không import nhau. Hai phân hệ nói chuyện qua hợp đồng trong `contracts.py` hoặc qua sự kiện. Chỉ `app.py` biết lớp cụ thể của cả hai.
>
> Hai ô màu vàng là vị trí của hai mẫu thiết kế. Test kiến trúc chặn import chéo, chặn SQL trong domain và chặn khối `except` rỗng.

### Slide 30 · Template Method · TV1 · 0:50

> Mẫu thứ nhất là Template Method. Hệ thống có 16 luồng duyệt: xếp lớp, điều chỉnh chuyên cần, thực đơn, phương án phân công, bảng phải thu, báo cáo... Nếu mỗi luồng tự viết thì dễ quên một bước, ví dụ quên cấm người lập tự duyệt.
>
> Lớp trừu tượng `ApprovalWorkflow` có phương thức khuôn mẫu `decide`. Thứ tự cố định: nạp bản ghi, kiểm phạm vi, cấm tự duyệt, từ chối phải có lý do, bản ghi còn chờ duyệt, kiểm riêng khi duyệt, rồi ghi. Lớp con chỉ cài `load`, `save` và các bước móc.
>
> Ví dụ `PlacementApproval` của em chỉ cài `before_approve` để kiểm lớp còn hoạt động và trần sĩ số. Mỗi phân hệ có 8 lớp con. Thêm luồng duyệt mới chỉ cần thêm một lớp con.
>
> Mẫu thứ hai xin mời bạn Phú.

### Slide 31 · Observer · TV2 · 0:50

> Mẫu thứ hai là Observer, dùng làm cầu nối từ TV1 sang TV2. Vấn đề là báo cáo đã duyệt của em phải biết khi dữ liệu nguồn đổi, ví dụ TV1 duyệt chuyển lớp. Nếu dịch vụ xếp lớp gọi thẳng dịch vụ báo cáo thì TV1 phụ thuộc TV2.
>
> Cách làm: `EventBus` là Subject. Dịch vụ của hai phân hệ phát sự kiện `SourceDataChanged` sau khi ghi, có 14 chỗ phát. `ReportFreshness` của em là Observer, đăng ký một lần trong `app.py`. Khi nhận sự kiện, nó chạy lại chỉ tiêu và chuyển phiên đã duyệt bị lệch sang "cần cập nhật".
>
> Sự kiện phát trong cùng giao dịch SQLite. Nếu bên nhận lỗi thì cả yêu cầu hoàn tác, nên dữ liệu nguồn và cờ báo cáo luôn khớp.

### Slide 32 · Đánh giá hai mẫu · TV2 · 0:30

> Tóm lại hai mẫu đều thuộc nhóm hành vi. Template Method gom năm kiểm tra chung về một chỗ, nhược điểm là thứ tự cố định, duyệt nhiều cấp phải thêm móc. Observer giúp TV1 không phụ thuộc TV2, nhược điểm là lời gọi ngầm khó lần vết, và bên nhận chạy đồng bộ nên kéo dài giao dịch.
>
> Ngoài hai mẫu chính, code còn có Strategy cho chỉ tiêu báo cáo, Command cho thao tác màn hình và Factory cho chứng từ.
>
> Phần kiểm thử xin mời bạn Hiếu.

### Slide 33 · Checklist kiểm thử · TV1 · 0:40

> Checklist kiểm thử có 15 ca, chọn theo phân lớp tương đương và giá trị biên. Ví dụ ca 4: trần lớp là 35, lớp đang 34 thì thêm được, đang 35 hay 36 thì bị chặn. Ca 5: ủy quyền ghi "đến hết 12/10" thì ngày 12 trả được, ngày 13 bị chặn. Ca 7: tạm nghỉ 5 ngày làm việc bị chặn vì phải dùng đơn nghỉ ngắn, 6 ngày thì hợp lệ.
>
> Các ca cuối là liên phân hệ và hoàn tác: lỗi ở bên nhận báo cáo thì quyết định xếp lớp cũng bị hoàn tác. Mỗi ca đều có test tự động đang đạt.

### Slide 34 · Kết quả chạy lại · TV2 · 0:35

> Chúng em dựng lại CSDL demo bằng một lệnh rồi chạy toàn bộ. Kết quả 303 trên 303 test đạt trong chưa đến một phút: 165 unit, 126 tích hợp, 12 kiểm kiến trúc và ma trận ca. Script kiểm ràng buộc SQLite cũng đạt hết.
>
> Ngoài ra có checklist UAT 62 ca. Đối chiếu code: 23 ca đáp ứng đủ, 10 một phần, 7 thiếu, 22 chưa kiểm chứng. Chúng em chưa chạy tay đủ 62 ca. Hai bộ kiểm thử lớn qua API và trình duyệt có 18.302 và 1.141 ca, đều chạy tự động.
>
> Phần rà soát checklist xin mời bạn Hiếu.

### Slide 35 · Tự kê khai khối lượng · TV1 · 0:30

> Đây là dòng tự kê khai của phiếu chấm. Các hạng mục đều vượt ngưỡng nhóm hai người: 7 nhánh BFD, 18 use case, 14 màn hình, 6 báo cáo, 48 thực thể, 60 bảng, 1.352 dòng dữ liệu demo, 303 test.
>
> Git có 108 commit tính đến 27/12, tỷ lệ 55/45 nằm trong khoảng 40–60%, rải từ 26/11 đến 27/12. Chúng em nói rõ là 93 commit nằm trong năm ngày đầu.

### Slide 36 · Trục I · TV1 · 0:40

> Trục I chấm hoàn thiện sản phẩm. Mức trên slide là tự chấm lần 1, cột giữa là tình trạng hiện nay. Mức A cho phạm vi chức năng, UI đồng nhất và độ ổn định. Các mục B về báo cáo, seed và hiệu năng đã được bổ sung: có bản in PDF, đủ ba kỳ thu, có test chặn truy vấn tăng theo số trẻ. Tên màn hình vẫn là MH-NN, chưa theo frm_dm_, frm_nv_. Mục đóng gói còn thiếu video. Lần 1 trục I được 3,25 trên 4.

### Slide 37 · Trục II · TV2 · 0:40

> Trục II chấm độ hiểu sâu. Mức A cho quy tắc nghiệp vụ và RBAC, cho hợp đồng giữa hai phân hệ, cho test tích hợp. Ba mục C của lần 1 là UML lớp code, sơ đồ động và vấn đáp. Hai mục đầu đã làm: UML 51 lớp đủ 6 loại quan hệ, 4 sơ đồ tuần tự và 2 sơ đồ trạng thái. Trạng thái nghiệp vụ nay là Enum, đối tượng miền không sửa được sau khi tạo. Lần 1 trục II được 4,5 trên 6.

### Slide 38 · Kết quả lần 1 · TV2 · 0:40

> Tổng điểm thô là 7,75. Cả hai cổng chặn đều đạt. Theo công thức làm tròn bước 0,5 của phiếu chấm, kết quả tự đánh giá lần 1 là 8,0.
>
> So với kế hoạch nêu ở lần 1, chúng em đã đồng bộ tên BFD, vẽ UML lớp code và Package Diagram, thêm sơ đồ Sequence/State, làm bản in PDF và tăng dữ liệu mẫu. Việc còn lại là chạy tay các ca UAT chưa kiểm chứng, quay video, tập Live OCP và debug.

### Slide 39 · Cảm ơn · TV2 · 0:15

> Phần trình bày của nhóm em đến đây là hết. Chúng em xin mời thầy cô xem demo trực tiếp.

## 3. Kịch bản demo · khoảng 7 phút

**Chuẩn bị trước buổi báo cáo** (không làm trước mặt thầy cô):

1. `git pull`, sau đó chạy `python -I database/build_demo_db.py` để có dữ liệu sạch. Mỗi vai đăng nhập bằng tài khoản riêng: `gv.an`, `kt.minh`, `vp.ngoc`, `bgh.lan`. Mật khẩu ở tệp cục bộ `database/demo-logins.local.md`.
2. Mở sẵn một cửa sổ terminal ở thư mục dự án và một trình duyệt.
3. Mở sẵn trong editor: `src/shared/approval.py`, `src/shared/events.py`, `src/tv2/services/reports.py`, `src/tv1/services/placement.py`.

| Bước | Người làm | Thao tác | Nói gì · thấy gì |
| --- | --- | --- | --- |
| 1 | TV1 | Chạy `python prototype/server.py`, mở `http://127.0.0.1:8000/` | "Hệ thống chạy bằng một lệnh, không cần cài thư viện ngoài." |
| 2 | TV2 | Đăng nhập **Giáo viên An**, mở **Đón trả & báo nghỉ** (MH-08) | Menu chỉ có các nhóm được cấp. Dòng phạm vi ghi Giáo viên An phụ trách lớp A. Bảo An đón 07:40, trả 16:10. |
| 3 | TV1 | Vẫn vai Giáo viên An, mở **Chuyên cần** (MH-09), tab Trong ngày | Bảo An "Có mặt" do lượt đón tạo ra, Minh Anh "Vắng có phép" do báo nghỉ. Đây là luồng liên phân hệ NV08 → NV03. |
| 4 | TV2 | Đăng nhập **Kế toán**, mở **Bảng phải thu** (MH-12), xem tab Căn cứ chuyên cần | Ngày có mặt đọc từ MH-09, kế toán không nhập tay. Giáo viên không thấy màn hình này. |
| 5 | TV2 | Dừng máy chủ, chạy lại `python prototype/server.py --day 2026-11-05 --time 16:15`. Đăng nhập **Hiệu trưởng**, mở **Báo cáo** (MH-14), tab Ảnh chụp & thay đổi nguồn. Trên phiên 2 của BC01 (ID phiên 4) chọn **Duyệt hoặc yêu cầu bổ sung** → Yêu cầu bổ sung, phản hồi "Lập lại sĩ số lớp B" | Ngày giờ nghiệp vụ do máy chủ giữ, màn hình không tự đổi được. Phiên 2 chụp số 1, nguồn hiện tại là 7, nên hiệu trưởng trả lại. |
| 6 | TV2 | Đăng nhập **Văn phòng**, **Cập nhật nháp hoặc lập phiên mới** từ phiên 4, rồi **Gửi và khóa ảnh chụp**. Đăng nhập lại **Hiệu trưởng**, duyệt phiên vừa gửi | Tab Tổng hợp toàn trường dùng phiên 3, số 7, trạng thái "Đã duyệt". Người lập là văn phòng nên hiệu trưởng duyệt được. |
| 7 | TV1 | Mở `approval.py`, chỉ vào `decide` | "Bước 6 vừa đi qua khuôn mẫu này: kiểm phạm vi, cấm tự duyệt, từ chối cần lý do, còn chờ duyệt." |
| 8 | TV1 | Đăng nhập **Văn phòng**, mở **Xếp lớp & sĩ số** (MH-05), thao tác **Trình xếp lớp hoặc biến động**: trẻ ID 1 (Bảo An), lớp đích ID 1 (lớp A), loại Chuyển lớp, từ ngày 30/10/2026, lý do "Hiệu lực hồi tố" | Biến động mới ở trạng thái chờ duyệt. Văn phòng không có nút quyết định. |
| 9 | TV1 | Đăng nhập **Hiệu trưởng**, **Quyết định xếp lớp** → Đã duyệt trên biến động vừa trình | Dịch vụ xếp lớp của TV1 phát `SourceDataChanged("D3")` sau khi ghi. |
| 10 | TV2 | Mở lại **Báo cáo** (MH-14), tab Tổng hợp toàn trường | BC01 vừa duyệt ở bước 6 đã chuyển **"Cần cập nhật"**, vì sĩ số lớp B cuối tháng 10 từ 7 còn 6. "TV1 không gọi code của em. `ReportFreshness` nghe sự kiện qua `EventBus`." Mở `reports.py` và dòng `freshness.subscribe` trong `app.py`. |
| 11 | Cả hai | Chạy `python -m unittest discover -s tests -t .` | 303 test, OK, chưa đến một phút. Luồng báo cáo ở bước 6–10 có test `test_bc01_retains_snapshot_and_catches_source_change`. |

**Nếu demo gặp sự cố:** dừng server, chạy lại `python -I database/build_demo_db.py` rồi khởi động lại. Nếu vẫn lỗi, chạy riêng test `python -m unittest tests.integration.test_regression_flows` để chứng minh luồng BC01.

## 4. Câu hỏi dự kiến và cách trả lời

Checklist chấm hỏi chéo: mỗi người phải trả lời được câu về phần của bạn. Hai người nên tập đổi vai cho nhau.

| Câu hỏi | Người trả lời chính | Ý trả lời |
| --- | --- | --- |
| Vì sao lượt đón là nguồn duy nhất của "Có mặt"? | TV2, TV1 bổ sung | Tránh ghi hai nơi rồi lệch nhau (hạn chế dòng 1 của slide 5). Quy tắc QT-DT-01. Trong sơ đồ lớp là liên kết `CHUYEN_CAN_NGAY.luotDon`. |
| Đón trẻ lúc 09:05 thì sao? | TV1 | Sau mốc khóa, giáo viên ghi lượt đón thì chuyên cần chuyển sang "Có mặt" ngay. Bản bàn giao sáng giữ nguyên để so lại. Test `test_teacher_arrival_after_lock_updates_result_and_keeps_snapshot`. |
| Muốn thêm một luồng duyệt mới thì sửa gì? (Live OCP) | Cả hai | Viết một lớp con của `ApprovalWorkflow`, cài `load`, `save`, móc cần dùng. Không sửa `approval.py` và các lớp duyệt khác. |
| Muốn báo cáo nhận thêm một nguồn mới? | TV2 | Dịch vụ nguồn phát `SourceDataChanged` sau khi ghi. `ReportFreshness` không phải sửa. Muốn thêm bên nhận khác thì thêm một lệnh `subscribe` trong `app.py`. |
| Muốn thêm chỉ tiêu báo cáo mới? | TV1 hoặc TV2 | Viết lớp con `ReportMetric` (Strategy), đăng ký trong `app.py`. Hợp đồng LSP: `calculate` không ghi dữ liệu, giá trị không âm. |
| Nếu bên nhận sự kiện báo lỗi thì dữ liệu ra sao? | TV2 | Sự kiện phát trong cùng giao dịch, lỗi thì toàn bộ yêu cầu hoàn tác. Test `test_placement_decision_rolls_back_when_report_listener_fails`. |
| TV1 có gọi thẳng code của TV2 không? | TV1 | Không. TV1 chỉ thấy lớp trừu tượng trong `contracts.py` và sự kiện. `test_architecture.py` chặn import chéo. |
| Unit test của TV1 chạy được khi chưa có code TV2 không? | TV1 | Được. Hợp đồng của TV2 được giả lập bằng `create_autospec`, không cần CSDL. |
| Vì sao ủy quyền lưu "đến ngày + 1"? | TV1 | Mọi khoảng hiệu lực dùng quy ước ngày kết thúc là ngày đầu tiên hết hiệu lực. Ủy quyền là ngoại lệ duy nhất vì phụ huynh ký "có giá trị đến hết ngày". Màn hình không bao giờ hiện giá trị +1. |
| Nghỉ ngắn và tạm nghỉ khác nhau thế nào? | TV2 | Nghỉ tối đa 5 ngày làm việc là đơn nghỉ ở NV05, không khóa tài khoản. Từ 6 ngày là tạm nghỉ ở NV04, khóa tài khoản trong thời gian nghỉ. |
| Một phiếu thu trả nhiều khoản thì lưu thế nào? | TV2 | Qua lớp liên kết `PHAN_BO_THANH_TOAN`, phân bổ khoản cũ trước, không vượt số còn nợ. Tiền thừa thành số dư có. |
| Sĩ số tối đa lấy ở đâu, có hard-code không? | TV1 | Trần sĩ số `class_size_cap` và số trẻ tối đa mỗi lần đón `group_arrival_max` nằm trong `config/appsettings.json`, được tiêm vào dịch vụ tại `app.py`. Chỉ tiêu từng lớp không được vượt mức tối đa theo nhóm tuổi của Điều 15 Điều lệ. |
| Vì sao tự chấm 8,0 mà vẫn có mục C? | TV2 | 8,0 là điểm tự chấm lần 1. Ba mục C lúc đó là Git dồn 5 ngày, thiếu sơ đồ động, chưa có UML lớp code. Sơ đồ và UML đã làm xong, commit đã rải hơn 4 tuần, còn thiếu video. Tình trạng từng mục ở slide 38. |
| Đối tượng miền có bị sửa sau khi tạo không? | Cả hai | Không. `@immutable` trong `src/shared/immutable.py` chặn gán lại và xóa thuộc tính, `read_only` chặn sửa dòng dữ liệu bên trong. `Account` và `OneTimeCode` có trạng thái đổi được nhưng chỉ đổi qua phương thức của lớp. Test `test_domain_guards.py` quét mọi lớp. |
