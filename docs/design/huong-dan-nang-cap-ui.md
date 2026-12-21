# Đặc tả thiết kế UI/UX, Phân quyền & Chuẩn hóa 14 màn hình (`MH-01` – `MH-14`)

Tài liệu này là nguồn chuẩn duy nhất để đồng bộ giao diện, luồng thao tác thông minh và phân quyền hiển thị theo cấu trúc **BFD 3 cấp (7 nhánh – 14 lá)**, giữ nguyên **ERD 48 thực thể**, kiến trúc backend và bộ kiểm thử tích hợp hiện hành.

---

## 1. Bốn nguyên tắc cốt lõi (Bắt buộc tuân thủ)

1. **Ánh xạ 1–1 tuyệt đối với BFD (7 nhánh · 14 lá):**
   - Tên tiêu đề màn hình, tên mục trên thanh điều hướng trái (Sidebar) và thẻ trên trang chủ điều hướng (Hub — *"Màn hình được mở"*, *"Hàng đợi"*) phải trùng khớp 1–1 về tên gọi (cụm động từ) và thứ tự của 14 lá thuộc 7 nhánh cấp 2 (`F1.1` → `F1.7`).
   - Tự động ẩn tiêu đề nhóm cấp 2 trên Sidebar nếu vai trò đang đăng nhập không được cấp màn hình nào thuộc nhóm đó.

2. **Phân quyền 2 lớp chặt chẽ (UI Visibility + Service RBAC):**
   - Sidebar và Hub chỉ hiển thị các màn hình nằm trong phạm vi thao tác chính của từng vai trò (Mục 2).
   - Các nút thao tác không thuộc quyền của vai trò phải được ẩn hoặc vô hiệu hóa rõ ràng trên UI; đồng thời tầng `Application` / `Service` vẫn kiểm tra quyền (`Phụ lục A`) và phạm vi lớp/ngày/ca/trạng thái trước khi xử lý.

3. **Trải nghiệm thao tác thông minh, tinh gọn, đúng trọng tâm (Task-Oriented UX):**
   - **Nhìn thấy ngay việc cần làm:** Mở màn hình lên phải thấy ngay thông số/trạng thái đang áp dụng (KPI, cấu hình hiện hành, hàng đợi chờ duyệt, sĩ số lớp) thay vì bảng trống hoặc thông tin thô.
   - **Giảm thao tác thừa & gợi ý thông minh:** Điền sẵn giá trị mặc định hợp lý (ngày/ca hiện tại, lớp phụ trách, người bàn giao, dữ liệu kế thừa), hỗ trợ chọn nhanh / thao tác hàng loạt cho tác vụ lặp lại, hạn chế chuyển trang hoặc mở nhiều tầng modal.
   - **Phản hồi tức thì & an toàn:** Lọc/tìm kiếm nhanh theo trạng thái, lớp, ngày; kiểm tra dữ liệu hiển thị lỗi ngay dưới từng trường và tự động focus vào ô lỗi đầu tiên.

4. **Đồng bộ hiển thị & tương thích thiết bị:**
   - Định dạng ngày thống nhất `dd/MM/yyyy`, giờ thống nhất `HH:mm`.
   - Giao diện đáp ứng tốt cả màn hình máy tính và điện thoại (`390 × 844 px`), giữ vùng chạm đủ rộng và phím `Escape` để đóng modal/ngăn chi tiết.
5. **Chủ động đề xuất cải tiến UX trong phạm vi an toàn:**
   - Trong quá trình rà soát từng màn hình, agent được chủ động bổ sung các cải tiến nhỏ về hiển thị và trải nghiệm thao tác (như gom nhóm thông tin trực quan, cảnh báo trạng thái, gợi ý giá trị mặc định, phím tắt, tối ưu khoảng cách/độ rộng cột) nếu giúp người dùng thao tác nhanh hơn.
   - **Ràng buộc:** Mọi đề xuất chỉ được áp dụng ở tầng UI/UX trên dữ liệu hiện có — tuyệt đối không tự ý thêm thực thể/cột DB ngoài ERD 48 thực thể, không đổi tên action ở Phụ lục A và không làm sai lệch luồng nghiệp vụ đã chốt; các ý tưởng vượt phạm vi hãy liệt kê riêng ở cuối báo cáo để người dùng duyệt trước.
---

## 2. Bảng ánh xạ 1–1 BFD & Phân quyền hiển thị màn hình theo vai trò

Ký hiệu vai trò:
- **`bgh`**: Hiệu trưởng (HT)
- **`deputy`**: Phó hiệu trưởng chuyên môn (PHT)
- **`vp`**: Văn phòng (VP)
- **`gv`**: Giáo viên (`gv`, `gv2`, `gv3`)
- **`kt`**: Kế toán (KT)
- **`bep`**: Bếp
- **Quyền chuyên trách có thời hạn (cấp tại `MH-01`)**: `truc` (Trực NV08), `nh` (Duyệt nhận trẻ hộ), `hy` (Duyệt hủy lượt trả), `cc` (Duyệt chuyên cần), `td` (Duyệt thực đơn).

| Nhánh cấp 2 (BFD) | Mã MH | Tên lá BFD (Hiển thị 1–1 trên Menu & Hub) | `bgh` (HT) | `deputy` (PHT) | `vp` (VP) | `gv` (GV) | `kt` (KT) | `bep` (Bếp) | Quyền chuyên trách (khi còn hiệu lực) |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **F1.1 Quản trị hệ thống** | `MH-01` | Quản trị tài khoản | **Mở** | — | — | — | — | — | — |
| | `MH-03` | Thiết lập cấu hình vận hành | **Mở** | **Mở** | — | — | — | — | — |
| **F1.2 Quản lý thông tin danh mục** | `MH-02` | Cập nhật danh mục dùng chung | **Mở** | **Mở** | **Mở** | — | **Mở** | — | — |
| **F1.3 Quản lý trẻ và lớp học** | `MH-04` | Quản lý hồ sơ trẻ | **Mở** | **Mở** | **Mở** | **Mở** | — | — | — |
| | `MH-05` | Quản lý xếp lớp | **Mở** | **Mở** | **Mở** | — | — | — | — |
| | `MH-08` | Quản lý giao nhận trẻ | — | — | **Mở** | **Mở** | — | — | `truc`, `nh`, `hy` |
| | `MH-09` | Quản lý chuyên cần | — | — | — | **Mở** | — | — | `cc` |
| **F1.4 Quản lý nhân sự** | `MH-06` | Quản lý hồ sơ nhân sự | **Mở** | **Mở** | **Mở** | — | — | — | — |
| | `MH-07` | Quản lý phân công giảng dạy | **Mở** | **Mở** | **Mở** | **Mở** | — | — | — |
| **F1.5 Báo cáo thống kê** | `MH-14` | Quản lý báo cáo | **Mở** | **Mở** | **Mở** | **Mở** | **Mở** | **Mở** | — |
| **F1.6 Quản lý học phí** | `MH-12` | Lập bảng phải thu | **Mở** | **Mở** | — | — | **Mở** | — | — |
| | `MH-13` | Quản lý thanh toán học phí | **Mở** | **Mở** | — | — | **Mở** | — | — |
| **F1.7 Quản lý bữa ăn** | `MH-10` | Quản lý thực đơn | **Mở** | **Mở** | — | **Mở** | — | **Mở** | `td` |
| | `MH-11` | Quản lý suất ăn | — | — | — | **Mở** | — | **Mở** | — |

> **Lưu ý đồng bộ:** Cập nhật đồng thời `Phụ lục B` trong `ma-tran-chuc-nang.md`, cấu hình điều hướng trên code và bộ test `tests/integration/test_tv1_permission_matrix.py`. Hiệu trưởng (`bgh`) bắt buộc mở được `MH-01 · Quản trị tài khoản` và thực hiện đầy đủ các tác vụ quản trị tài khoản/cấp quyền.

---

## 3. Thiết kế chi tiết & Tối ưu thao tác cho từng màn hình (`MH-01` – `MH-14`)

Mỗi màn hình tổ chức theo bố cục **3 tầng nhất quán**:
1. **Đầu trang & Ngữ cảnh:** Tên lá BFD, mô tả ngắn, bộ lọc ngữ cảnh (Năm học / Kỳ thu / Lớp / Ngày nghiệp vụ) và nút hành động chính (Primary CTA).
2. **Thẻ thông số / Trạng thái hiện hành:** Hiển thị các chỉ số sống hoặc cấu hình đang áp dụng để người dùng nắm bắt ngay tình hình.
3. **Vùng thao tác chính & Danh sách chi tiết:** Tab phân loại trạng thái, tìm kiếm/lọc nhanh, bảng dữ liệu rõ badge trạng thái và thao tác một chạm.

---

### Nhánh F1.1 · Quản trị hệ thống

#### `MH-01` · Quản trị tài khoản
- **Vai trò sử dụng:** Hiệu trưởng (`bgh`).
- **Thông tin hiển thị ngay:** Tổng số tài khoản đang hoạt động, số tài khoản bị khóa, số quyền chuyên trách có thời hạn đang hiệu lực.
- **Tối ưu thao tác:**
  - Tách 2 tab rõ ràng: **Tài khoản người dùng** và **Quyền cấp riêng có thời hạn** (`truc`, `nh`, `hy`, `cc`, `td`).
  - Lọc nhanh theo vai trò (`bgh`, `deputy`, `vp`, `gv`, `kt`, `bep`) và trạng thái (*Đang hoạt động / Đã khóa*).
  - Thao tác nhanh ngay trên dòng: **Khóa/Mở khóa**, **Đặt lại mật khẩu**, **Thu hồi quyền**; form cấp quyền gợi ý sẵn danh sách lớp và khung giờ hiệu lực.

#### `MH-03` · Thiết lập cấu hình vận hành
- **Vai trò sử dụng:** Hiệu trưởng (`bgh`), Phó HT chuyên môn (`deputy`).
- **Thông tin hiển thị ngay (Khắc phục tình trạng trống ở bản cũ):**
  - Đưa khối **Thông số cấu hình đang áp dụng** lên đầu trang dạng thẻ trực quan: Phiên hiện hành, ngày hiệu lực (`dd/MM/yyyy`), các khung giờ vận hành (đón sáng, trả chiều), mốc bữa ăn, mốc chốt điểm danh/suất ăn và ngày/giờ giả lập demo.
- **Tối ưu thao tác:**
  - Chia 2 tab rõ ràng: **Phiên cấu hình** (xem thông số hiện tại + lịch sử phiên + tạo/áp dụng phiên mới) và **Lịch nghỉ & Cấu hình ngày** (thêm lịch nghỉ hàng loạt theo khoảng ngày).
  - Khi bấm **Áp dụng phiên cấu hình mới**, tự động kế thừa giá trị từ phiên hiện hành để chỉ cần sửa đúng thông số thay đổi, kèm cảnh báo ảnh hưởng trước khi xác nhận.

---

### Nhánh F1.2 · Quản lý thông tin danh mục

#### `MH-02` · Cập nhật danh mục dùng chung
- **Vai trò sử dụng:** `bgh`, `deputy` (duyệt/quản lý toàn bộ), `vp` (lập lớp, kỳ chỉ tiêu, danh mục chung), `kt` (lập biểu phí, miễn giảm).
- **Thông tin hiển thị ngay:** Số mục *Chờ duyệt*, số mục *Đang áp dụng*, tổng chỉ tiêu tuyển sinh hiện hành.
- **Tối ưu thao tác:**
  - Phân tab theo nhóm nghiệp vụ: **Lớp học & Chỉ tiêu**, **Biểu phí**, **Chế độ miễn giảm**, **Danh mục hệ thống**.
  - Lọc nhanh theo trạng thái (*Nháp / Chờ duyệt / Đang áp dụng / Ngừng áp dụng*).
  - Nút hành động theo ngữ cảnh trạng thái: dòng *Nháp* hiện nút **Trình duyệt / Hủy nháp**; dòng *Chờ duyệt* hiện nút **Duyệt / Từ chối** cho BGH ngay trên bảng.

---

### Nhánh F1.3 · Quản lý trẻ và lớp học

#### `MH-04` · Quản lý hồ sơ trẻ
- **Vai trò sử dụng:** `vp` (lập, cập nhật, bổ sung giấy tờ, ủy quyền), `bgh` (duyệt tiếp nhận, duyệt sửa ngày sinh/giám hộ chính), `deputy` (xác nhận lưu ý chăm sóc, xem), `gv` (xem hồ sơ trẻ lớp mình, đề nghị lưu ý chăm sóc).
- **Thông tin hiển thị ngay:** Số hồ sơ *Chờ duyệt tiếp nhận*, số hồ sơ *Còn thiếu giấy tờ*, số trẻ có *Lưu ý chăm sóc/dị ứng*.
- **Tối ưu thao tác:**
  - Lọc nhanh theo lớp, trạng thái hồ sơ (*Nháp / Chờ duyệt / Chờ xếp lớp / Đang học*) và cờ cảnh báo (*Thiếu giấy tờ*, *Có dị ứng*).
  - Trong ngăn chi tiết hồ sơ chia tab gọn: **Thông tin chung & Giám hộ**, **Giấy tờ hồ sơ**, **Ủy quyền nhận trẻ**, **Lưu ý chăm sóc**.
  - Hỗ trợ kiểm tra trùng tự động khi nhập hồ sơ mới và nhập hàng loạt theo mã đợt.

#### `MH-05` · Quản lý xếp lớp
- **Vai trò sử dụng:** `vp` (lập danh sách xếp lớp, chuyển lớp, biến động, mở lớp năm học mới), `bgh` & `deputy` (quyết định duyệt).
- **Thông tin hiển thị ngay:** Bảng tổng hợp sĩ số từng lớp dạng `Sĩ số hiện tại / Chỉ tiêu` (cảnh báo màu khi vượt chỉ tiêu) và số trẻ *Chờ xếp lớp*.
- **Tối ưu thao tác:**
  - Hỗ trợ **Xếp lớp hàng loạt** từ danh sách chờ vào lớp còn chỗ trống.
  - Luồng **Mở lớp năm học mới**: tự động kế thừa danh sách trẻ còn học và GVCN từ lớp năm trước vào bản nháp; hỗ trợ xử lý nhanh từng trẻ (*Lên lớp / Chuyển lớp / Bảo lưu / Thôi học*) ngay trên một bảng.
  - Tra cứu sĩ số theo ngày và đối chiếu biến động hai đầu khi chuyển lớp.

#### `MH-08` · Quản lý giao nhận trẻ
- **Vai trò sử dụng:** `gv`, `truc` (đón/trả, báo nghỉ, lập & xác minh nhận hộ), `vp` (ghi báo nghỉ toàn trường, xem), `bgh`/`deputy`/`nh`/`hy` (duyệt nhận hộ, duyệt hủy lượt trả).
- **Thông tin hiển thị ngay:** Thẻ đếm nhanh theo thời gian thực: *Tổng sĩ số*, *Chưa đến*, *Đã đón*, *Đã trả*, *Báo nghỉ*, *Chờ duyệt nhận hộ*.
- **Tối ưu thao tác:**
  - Giáo viên đăng nhập tự động mở sẵn lớp và ca đang phụ trách; hỗ trợ **Đón theo nhóm** (tối đa 35 trẻ) bằng chọn nhanh checkbox.
  - Khi ghi báo nghỉ: gợi ý sẵn tên người báo từ danh sách giám hộ và người được ủy quyền của trẻ.
  - Khi trả trẻ: mặc định để trống người nhận để bắt buộc chọn đúng người có quyền/ủy quyền hoặc mở nhanh yêu cầu **Nhận trẻ hộ** ngay tại dòng của trẻ (trẻ giữ trạng thái *Đã đón* trong lúc chờ duyệt).
  - Hàng hiển thị gọn trên mobile (`390 × 844 px`), giữ phím `Escape` đóng ngăn thao tác.

#### `MH-09` · Quản lý chuyên cần
- **Vai trò sử dụng:** `gv` (chốt điểm danh, đề nghị điều chỉnh), `cc` (duyệt điều chỉnh theo phạm vi), `bgh`/`deputy` (duyệt điều chỉnh sau khóa, xem tổng hợp).
- **Thông tin hiển thị ngay:** Trạng thái bảng điểm danh ngày (*Chưa chốt / Đã chốt lúc HH:mm / Có yêu cầu điều chỉnh*), mốc bàn giao sáng và tỷ lệ chuyên cần (*Có mặt / Nghỉ có phép / Nghỉ không phép / Nghỉ dài ngày*).
- **Tối ưu thao tác:**
  - Tự động tổng hợp danh sách từ dữ liệu đón trẻ và báo nghỉ tại `MH-08` — giáo viên không phải chấm lại từ đầu.
  - Hiển thị lời nhắc tại mốc khóa với **nút Chốt điểm danh một chạm** cho cả lớp.
  - Sau khi khóa, cho phép gửi yêu cầu điều chỉnh trực tiếp trên từng trẻ kèm lý do để BGH duyệt nhanh.

---

### Nhánh F1.4 · Quản lý nhân sự

#### `MH-06` · Quản lý hồ sơ nhân sự
- **Vai trò sử dụng:** `vp` (lập, cập nhật hồ sơ, văn bằng, giấy tờ, trình biến động), `bgh` & `deputy` (xác nhận biến động, xem).
- **Thông tin hiển thị ngay:** Tổng nhân sự, số đang công tác, số đang tạm nghỉ/nghỉ phép, số biến động chờ xác nhận.
- **Tối ưu thao tác:**
  - Lọc nhanh theo chức danh/vai trò và trạng thái công tác.
  - Chi tiết nhân sự tách gọn 3 phần: **Hồ sơ cá nhân**, **Bằng cấp & Giấy tờ**, **Lịch sử biến động** (tạm nghỉ làm căn cứ gợi ý dạy thay sang `MH-07`).

#### `MH-07` · Quản lý phân công giảng dạy
- **Vai trò sử dụng:** `vp` (lập phương án phân công, dạy thay, đề nghị đổi GVCN), `gv` (gửi đơn nghỉ ngắn ngày, xem lịch dạy), `bgh` & `deputy` (duyệt phương án, duyệt đơn nghỉ, duyệt dạy thay, duyệt đổi GVCN).
- **Thông tin hiển thị ngay:** Số lớp đã đủ giáo viên, số lớp thiếu phân công, số đơn nghỉ/dạy thay đang chờ duyệt.
- **Tối ưu thao tác:**
  - Hiển thị phân công theo ma trận Lớp × Ca trực quan để phát hiện ngay ca trống hoặc trùng lịch.
  - **Đổi GVCN dài hạn:** Tự động điền sẵn người bàn giao là GVCN hiện tại, cảnh báo nếu giáo viên chỉ đang nghỉ ngắn ngày (`≤ 5 ngày làm việc`).
  - **Phân công dạy thay:** Gợi ý tự động từ đơn nghỉ đã duyệt hoặc trạng thái tạm nghỉ tại `MH-06`.

---

### Nhánh F1.5 · Báo cáo thống kê

#### `MH-14` · Quản lý báo cáo
- **Vai trò sử dụng:** Tất cả 6 vai trò chính (`vp`, `gv`, `kt`, `bep` lập & gửi báo cáo bộ phận; `bgh`, `deputy` xem, phản hồi, duyệt và tổng hợp toàn trường).
- **Thông tin hiển thị ngay:** Trạng thái nộp báo cáo theo kỳ/ngày của từng bộ phận (*Chưa lập / Nháp / Đã gửi / Cần bổ sung / Đã duyệt*) và chỉ số sĩ số gửi so với sĩ số hiện tại.
- **Tối ưu thao tác:**
  - Tự động tổng hợp số liệu nguồn từ hệ thống vào bản nháp báo cáo, hiển thị nhãn tiếng Việt dễ đọc (đẩy dữ liệu kỹ thuật/mã nguồn vào phần mở rộng).
  - Khóa ảnh chụp dữ liệu ngay khi bấm **Gửi báo cáo**; BGH có thể duyệt hoặc yêu cầu bổ sung trực tiếp kèm ghi chú.

---

### Nhánh F1.6 · Quản lý học phí

#### `MH-12` · Lập bảng phải thu
- **Vai trò sử dụng:** `kt` (tạo kỳ thu, lập bảng, đối soát tiền ăn, trình duyệt, phát hành), `bgh` & `deputy` (duyệt hoặc trả lại bảng thu).
- **Thông tin hiển thị ngay:** Kỳ thu đang chọn, trạng thái kỳ (*Đang lập / Chờ duyệt / Đã phát hành / Đã đóng*), tổng số trẻ được tính phí và tổng số tiền phải thu dự kiến.
- **Tối ưu thao tác:**
  - Đầu trang thu gọn trên cả desktop và mobile; luồng thao tác đi theo đúng trình tự 4 bước rõ ràng: **1. Tạo bảng từ biểu phí & miễn giảm** → **2. Đối soát tiền ăn từ chuyên cần** → **3. Trình duyệt** → **4. Phát hành**.
  - Hiển thị chi tiết từng khoản thu (học phí chính, tiền ăn, bán trú, khoản giảm trừ) trên từng dòng trẻ để kế toán kiểm tra nhanh trước khi trình.

#### `MH-13` · Quản lý thanh toán học phí
- **Vai trò sử dụng:** `kt` (ghi thu, in biên lai, cấn trừ dư, trình chứng từ điều chỉnh/hoàn), `bgh` & `deputy` (duyệt chứng từ điều chỉnh/hoàn, xem công nợ).
- **Thông tin hiển thị ngay:** Tổng phải thu trong kỳ, Tổng đã thu, Tổng dư nợ chưa thu và Tổng số dư cấn trừ.
- **Tối ưu thao tác:**
  - Lọc nhanh danh sách trẻ theo trạng thái thanh toán (*Chưa nộp / Nộp một phần / Đã hoàn thành / Có số dư*).
  - Thao tác **Ghi thu & Phát hành biên lai** ngay tại dòng của trẻ, tự động gợi ý đúng số tiền còn nợ và cho phép **Cấn trừ dư kỳ sau** một chạm.
  - Tách riêng tab **Chứng từ điều chỉnh / Hoàn tiền** để trình và duyệt minh bạch.

---

### Nhánh F1.7 · Quản lý bữa ăn

#### `MH-10` · Quản lý thực đơn
- **Vai trò sử dụng:** `bep` (lập phiên thực đơn, sửa món, trình duyệt), `bgh`/`deputy`/`td` (duyệt hoặc trả lại thực đơn), `gv` (xem thực đơn, ghi đã thông báo, ghi phản hồi & lịch về sớm).
- **Thông tin hiển thị ngay:** Trạng thái thực đơn tuần/ngày (*Nháp / Chờ duyệt / Đã duyệt*), cảnh báo tổng hợp trẻ có dị ứng thực phẩm cần lưu ý.
- **Tối ưu thao tác:**
  - Hiển thị thực đơn dạng lưới theo **Ngày × Bữa ăn** (Sáng, Trưa, Xế) để nhìn toàn cảnh tuần học.
  - Tự động đối chiếu và gắn cờ cảnh báo nếu món ăn trùng với lưu ý dị ứng của trẻ đã ghi nhận ở `MH-04`.
  - Giáo viên có nút **Ghi đã thông báo thực đơn** một chạm và ghi nhanh lịch trẻ về sớm ảnh hưởng bữa chiều.

#### `MH-11` · Quản lý suất ăn
- **Vai trò sử dụng:** `gv` (chốt suất theo chuyên cần, đề nghị điều chỉnh, ghi thực nhận), `bep` (xem số cần giao, xác nhận điều chỉnh, ghi thực giao).
- **Thông tin hiển thị ngay:** Trạng thái từng bữa trong ngày (*Chờ lớp chốt / Đã chốt / Đang giao / Đã nhận*), tổng số suất cần chuẩn bị và cảnh báo lớp chưa chốt sau mốc giờ.
- **Tối ưu thao tác:**
  - Tự động tính số suất đề xuất từ dữ liệu đón trẻ/báo nghỉ (`MH-08`) và chuyên cần (`MH-09`); giáo viên bấm **Chốt suất một chạm** tại mốc bữa.
  - Ẩn các mục không thuộc giai đoạn hiện tại để màn hình gọn, tập trung đúng vào bữa đang vận hành.
  - Hỗ trợ luồng **Đề nghị điều chỉnh sau chốt** và đối chiếu 2 chiều (**Bếp thực giao** ↔ **Giáo viên thực nhận**) ngay trên cùng một dòng bữa ăn.

---

## 4. Lệnh thực thi tổng hợp dành cho AI Agent

Copy nguyên khối dưới đây để giao cho AI Agent thực hiện đồng bộ toàn bộ tài liệu, phân quyền, giao diện và kiểm thử:

```text
Đọc toàn bộ đặc tả trong docs/design/huong-dan-nang-cap-ui.md và thực hiện đồng bộ toàn hệ thống theo đúng 4 phần của tài liệu, giữ nguyên ERD 48 thực thể, kiến trúc backend và các quy tắc nghiệp vụ cốt lõi:

1. Đồng bộ BFD 1–1 & Phân quyền hiển thị (Mục 1 & Mục 2):
   - Đảm bảo Sidebar bên trái và trang Hub ("Màn hình được mở" / "Hàng đợi") khớp 1–1 về tên gọi (cụm động từ) và thứ tự 14 lá thuộc 7 nhánh BFD (F1.1..F1.7); tự động ẩn tiêu đề nhóm cấp 2 trên Sidebar nếu vai trò hiện tại không có lá nào thuộc nhóm đó.
   - Cập nhật danh sách màn hình được mở theo vai trò trong Phụ lục B (docs/design/ma-tran-chuc-nang.md), cấu hình điều hướng trên code và tests/integration/test_tv1_permission_matrix.py theo đúng bảng Mục 2 (đặc biệt đảm bảo Hiệu trưởng bgh mở được MH-01 · Quản trị tài khoản).
   - Giữ nguyên kiểm tra RBAC 2 lớp (ẩn nút trên UI + chặn action ở tầng service/API theo Phụ lục A).

2. Nâng cấp UI/UX tinh gọn – thông minh cho từng màn hình MH-01..MH-14 (Mục 3):
   - Triển khai bố cục 3 tầng (Đầu trang & ngữ cảnh -> Thẻ thông số/trạng thái hiện hành -> Vùng thao tác & danh sách chi tiết) cho các màn hình, ưu tiên làm rõ MH-03 (hiển thị ngay bộ thông số cấu hình đang áp dụng) cùng các màn hình còn thô (MH-01, MH-02, MH-06, MH-10, MH-13), đồng thời giữ vững các tối ưu đã có ở MH-04, MH-05, MH-07, MH-08, MH-09, MH-11, MH-12, MH-14.
   - Đảm bảo các thao tác thông minh: mặc định sẵn lớp/ngày/ca/dữ liệu kế thừa, lọc nhanh theo trạng thái, thao tác hàng loạt/một chạm cho tác vụ lặp lại, định dạng dd/MM/yyyy & HH:mm, báo lỗi validation dưới từng trường + focus ô lỗi đầu tiên, và hiển thị gọn trên mobile (390x844 px).

3. Kiểm chứng & Báo cáo:
   - Cập nhật và chạy lại toàn bộ bộ test (bao gồm test_tv1_permission_matrix.py và toàn bộ test tích hợp/UI), đảm bảo 100% pass.
   - Báo cáo ngắn gọn danh sách file đã sửa, tóm tắt nâng cấp theo từng màn hình và kết quả chạy test.
```