# Submission #1 — Đặc tả yêu cầu

**Smart E-Mobility Hub — VeloHub**  
Công nghệ Phần mềm CO3001 · HK261 · Trường Đại học Bách Khoa, ĐHQG-HCM  
Lớp: **TN01** · Giảng viên: **TS. Nguyễn Thành Công** · Thành viên: **Võ Lưu Thiên Phú (2412693), Trần Minh Thuật (2413393), Trần Quốc Trung (2413715), Hoàng Minh Hải (2410898)**  
Phiên bản 2.2, ngày 02/12/2026. Đây là bản đặc tả đã đồng bộ với mã nguồn **VeloHub** hiện hành; nhóm rà soát và điền thông tin thành viên trước khi nộp.

## 1. Bối cảnh, các bên liên quan và phạm vi

Khu đô thị ĐHQG-HCM có Metro, ký túc xá, thư viện và các khu trường. Nhu cầu tiếp nối hành trình bằng xe điện dùng chung tạo ra bài toán phân bổ đồng thời xe, chỗ đỗ và cổng sạc. Xe có thể còn pin nhưng đã được giữ; Hub có cổng rảnh nhưng không còn chỗ đỗ; một mô phỏng có thể cho kết quả đẹp nhưng không hợp lệ nếu làm thay đổi dữ liệu vận hành. Hệ thống tập trung giải quyết các tương tác trạng thái đó.

| Bên liên quan | Vai trò và kỳ vọng |
|---|---|
| Sinh viên | Tìm xe đủ pin, giữ xe theo giờ, nhận/trả minh bạch; đặt đỗ/sạc cho xe cá nhân; theo dõi trạng thái của mình trên điện thoại |
| Operator | Nắm tình hình mạng lưới, bảo trì tài nguyên, xử lý hàng sạc/sự cố và điều phối xe |
| Supervisor | Có quyền Operator và quyền duyệt/từ chối kế hoạch; kiểm tra rủi ro trước khi giữ tài nguyên |
| Đơn vị quản lý khuôn viên | Khai thác tài nguyên hợp lý, truy vết được thay đổi và không cấp trùng tài nguyên |
| Nhóm phát triển / giảng viên | Có đặc tả nhất quán, mô hình kiến trúc/thiết kế, demo tái hiện được và giải thích được quyết định |

Mục tiêu MVP: hoàn thành các hành trình chính từ UI qua API đến SQLite; không cấp trùng cùng tài nguyên trong lịch chồng; đặt đỗ+sạc nguyên tử; lập lịch sạc có ưu tiên; xử lý điều chuyển và mô phỏng độc lập. Dữ liệu thiết bị và nhu cầu là giả lập theo đề bài, không kết nối IoT thật.

Trong phạm vi: đăng nhập, tự đăng ký Student, quản lý phiên; danh mục Hub và **bản đồ Leaflet 2D tương tác** (chuyển khu vực ĐHQG-HCM / Quận 10, popup sức chứa, ước tính khoảng cách từ vị trí người dùng); quản lý xe/chỗ; đặt xe theo giờ & đặt nhanh, thanh đếm ngược hạn nhận/chuyến đi trực tiếp, nhận/trả xe và ước tính CO₂ tiết kiệm; đỗ xe cá nhân; sạc tức thời/lịch/hàng chờ/failover; dashboard/sự cố (bao gồm báo sự cố nhanh từ Student)/tra cứu danh bạ người dùng chỉ đọc/điều chuyển; năm kịch bản What-if; so sánh A/B; tạo draft; Smart Hub Redirect; Demo Lab; Command Palette (`Ctrl+K`) & Light/Dark mode; audit. Ngoài phạm vi: thanh toán, khóa xe vật lý, GPS tracking liên tục, email xác minh/quên mật khẩu, quản trị tạo/sửa/xóa tài khoản staff, bản đồ dẫn đường theo lượt (turn-by-turn)/3D, ML, HA và hệ thống đa tiến trình phân tán thật.

SQLite là lựa chọn của nhóm để có dữ liệu persistent và demo gọn. Đề bài trang 4 không bắt buộc DB, cũng không bắt buộc đăng nhập. Đăng nhập là phần mở rộng nhóm lựa chọn để phân biệt quyền và chủ sở hữu; không trình bày như yêu cầu bắt buộc của giảng viên.

## 2. Ranh giới hệ thống và tác nhân

Ba tác nhân người dùng: Student, Operator, Supervisor. Supervisor chuyên biệt hóa Operator. Người chưa đăng nhập được đăng ký/đăng nhập, chưa truy cập nghiệp vụ riêng tư. Worker/clock demo là thành phần trong hệ thống, không vẽ như hệ thống IoT độc lập bên ngoài. Khi có thiết bị thật trong tương lai cần bổ sung adapter và giao thức riêng.

Phân hệ P1 quản lý tài nguyên và khả dụng; P2 quản lý tài khoản/đặt xe/chuyến/đỗ; P3 quản lý lịch/hàng sạc/phiên/cổng; P4 quản lý điều hành/sự cố/điều chuyển/mô phỏng. Một transaction có thể đi qua nhiều phân hệ để giữ bất biến toàn hệ thống.

Sơ đồ toàn hệ thống: [UC-SYSTEM.puml](diagrams/plantuml/UC-SYSTEM.puml) và [UC-SYSTEM.mmd](diagrams/mermaid/UC-SYSTEM.mmd). Mermaid dùng flowchart để biểu diễn cùng ngữ nghĩa tác nhân/use case, tương thích bộ render 10.9.3 đã chọn; bản PlantUML là sơ đồ use-case UML. `include` trỏ từ use case gốc đến hành vi bắt buộc; `extend` trỏ từ hành vi bổ sung đến use case cơ sở với điều kiện mở rộng. Đăng nhập là tiền điều kiện chung, không phải mọi use case đều `include` đăng nhập lại.

![Sơ đồ Use Case toàn hệ thống — VeloHub](diagrams/plantuml/UC-SYSTEM.png)

## 3. Yêu cầu chức năng tương tác

| Mã | Yêu cầu và điều kiện nghiệm thu |
|---|---|
| FR-AUTH-01 | Đăng ký Student với email/MSSV duy nhất; client không thể chọn role staff |
| FR-AUTH-02 | Đăng nhập email/MSSV, phiên cookie được kiểm tra ở backend; logout thu hồi được token |
| FR-AUTH-03 | Student chỉ xem/thao tác đơn, chuyến, xe cá nhân và lượt sạc của mình; chỉ Supervisor duyệt kế hoạch |
| FR-P1-01 | Danh mục 12 Hub (khu vực ĐHQG-HCM & Quận 10) có tên, địa chỉ, tọa độ và trạng thái active; tìm theo tên/địa chỉ, lọc theo khu vực và hiển thị trên bản đồ Leaflet 2D tương tác kèm ước tính khoảng cách tùy chọn |
| FR-P1-02 | Hiển thị usable capacity, Occupied/Reserved/Available/Unavailable, tỷ lệ physical/effective và chỗ nhận thực tế trên bảng chi tiết và popup bản đồ |
| FR-P1-03 | Tra cứu ID, loại, pin và trạng thái xe; đánh dấu pin yếu <= 25% |
| FR-P1-04 | Danh sách chỗ đỗ và trạng thái/xe đang chiếm; hiển thị tài nguyên trên giao diện vận hành |
| FR-P1-05 | Lọc loại xe và kiểm tra khả dụng theo khoảng giờ; pin > 25%, không bị lịch/phiên/hold chặn |
| FR-P1-06 | Operator bảo trì/khôi phục xe và chỗ trống hợp lệ, bắt buộc lý do và audit |
| FR-P1-07 | Smart Hub Redirect gợi ý tối đa 2 Hub cho pickup/return/charging; giải thích khoảng cách và tài nguyên, không tự giữ |
| FR-P2-01 | Tìm xe theo Hub, loại và khoảng `[start,end)`; lịch chạm biên không xung đột |
| FR-P2-02 | Tạo booking RESERVED (hỗ trợ đặt theo giờ và đặt nhanh); một Student tối đa một booking/chuyến đang hoạt động; hiển thị thanh đếm ngược hạn nhận trên topbar; recheck/version trong transaction |
| FR-P2-03 | Xem lịch sử và hủy đơn chưa pickup; giải phóng đúng quyền giữ và giữ các lịch khác |
| FR-P2-04 | Pickup đúng chủ/Hub/giờ trước deadline; tạo Rental ACTIVE, xe In Use và nhả chỗ nguồn |
| FR-P2-05 | Return có chỗ nhận; kết thúc rental/booking, ghi thời lượng, cập nhật occupant, tính KPI ước tính CO₂ tiết kiệm và xử lý sạc pin yếu |
| FR-P2-06 | Khai báo xe cá nhân, giữ chỗ theo giờ, check-in/check-out; lịch và occupant nhất quán |
| FR-P2-07 | Resume sau đỗ tạm giữa chuyến: dừng/hủy sạc và nhả chỗ; rental vẫn ACTIVE |
| FR-P3-01 | Xem cổng và lịch/hàng chờ; dữ liệu người khác ẩn danh với Student |
| FR-P3-02 | Yêu cầu sạc FLEET/RENTAL/PRIVATE đúng ngữ cảnh; cấp cổng hoặc QUEUED; không tạo trùng lượt đang chờ/sạc |
| FR-P3-03 | Đặt lịch sạc PRIVATE kèm chỗ đỗ nguyên tử; thiếu một tài nguyên rollback toàn bộ |
| FR-P3-04 | Xem pin, phiên, vị trí chờ, lý do ưu tiên và ETA; ETA null khi chưa thể phục vụ |
| FR-P3-05 | Hủy QUEUED/SCHEDULED hoặc dừng ACTIVE; giữ chỗ đã check-in đến checkout |
| FR-P3-06 | Operator thấy pin yếu và cổng lỗi; return xe chung pin yếu tự tạo sạc |
| FR-P3-07 | Xếp hàng theo khẩn cấp, lịch nhận gần, bậc pin, FIFO; Operator bật/bỏ override |
| FR-P3-08 | Fault/repair cổng; giữ pin và request khi failover, chuyển hoặc cảnh báo lịch bị ảnh hưởng |
| FR-P4-01 | Dashboard toàn mạng/cụ thể Hub trên một DB; tổng xe vẫn gồm xe đang đi/đang điều chuyển |
| FR-P4-02 | Tạo, gộp trùng, phân công, ghi chú và chuyển vòng đời Incident đúng thứ tự; Student gửi báo cáo sự cố nhanh (`/operations/student-incidents`, mặc định MEDIUM) |
| FR-P4-03 | Phân tích dư/thiếu theo profile và tạo đề xuất giữ dự trữ nguồn, còn chỗ đích |
| FR-P4-04 | Supervisor approve giữ xe/chỗ; dispatch recheck; item ARRIVED đổi vị trí xe/chỗ nguyên tử; tất cả đến mới hoàn tất |
| FR-P4-05 | Chạy đủ 5 kịch bản trên snapshot; ghi KPI, timeline, tác động Hub và giả định |
| FR-P4-06 | So sánh baseline/scenario, giải thích KPI, lưu và xuất JSON kết quả |
| FR-P4-07 | A/B dùng cùng snapshot/cấu hình nền, chỉ khác pre-transfers; cảnh báo so sánh không công bằng |
| FR-P4-08 | Tạo DRAFT từ B đã áp dụng đầy đủ can thiệp; lặp lời gọi không tạo trùng, chưa giữ xe/chỗ |
| FR-P4-09 | Operator/Supervisor tra cứu danh bạ người dùng và hoạt động hiện tại (đặt xe/chuyến đi/đỗ/sạc) chỉ đọc để hỗ trợ xử lý sự cố |
| FR-UI-01 | Điều hướng nhanh bằng Command Palette (`Ctrl+K` / `Cmd+K`), chuyển đổi giao diện Sáng/Tối (Light/Dark mode) lưu theo trình duyệt và nhận diện đồng bộ VeloHub (favicon SVG + theme Electric Blue) |
| FR-DEMO-01 | Staff tăng campus clock có summary/event; race 2 kết nối độc lập có đúng một winner; reset có xác nhận |

## 4. Quy tắc và chức năng tự động

| Mã | Kích hoạt | Quy tắc / kết quả |
|---|---|---|
| NIFR-P1-01 | Đổi chỗ/đỗ/return | Cảnh báo khi `(Occupied+Reserved)/usable >=80%`, usable=0 trả null; không chia 0 |
| NIFR-P2-01 | Worker hoặc trước lệnh ghi | No-show tại `now >= min(start+15 phút,end)`; chỉ thu hồi RESERVED, không hủy chuyến đã pickup |
| NIFR-CHG-01 | Đổi hàng chờ / mốc thời gian | Critical trước lịch nhận <=60 phút, tiếp đến bậc pin và FIFO; từ 45 phút bucket=-1 trong tầng tương ứng |
| NIFR-CHG-02 | Nhả/khôi phục cổng hoặc lịch bắt đầu/hết hạn | Cấp đúng lượt hợp lệ; bảo vệ khoảng lịch, no-show nhả cặp tài nguyên |
| NIFR-CHG-03 | Cổng Faulty | Pin giữ nguyên mức đã nạp; cùng request requeue critical/failover; lịch có thông báo nếu không tìm được cổng |
| NIFR-CHG-04 | Return pin <=25% | Auto-request FLEET; pin cao đang QUEUED vẫn có thể thuê và hủy queue nguyên tử |
| NIFR-CHG-05 | Thực sự ACTIVE | +1 điểm pin/phút, tối đa 100; hoàn tất/nhả cổng đúng thời điểm và không cộng hai lần |
| NIFR-P4-01 | Tín hiệu sự cố / mỗi 30 phút chưa xử lý | Gộp resource+type chưa CLOSED, tăng severity theo thời gian đến CRITICAL |
| NIFR-P4-02 | Chạy mô phỏng | Sao chép snapshot; engine không truy cập DB, kiểm chứng checksum và bảo toàn danh tính xe |
| NIFR-SYS-01 | Thay đổi nghiệp vụ | Ghi audit trước/sau cùng transaction; app/trigger từ chối sửa/xóa audit |

Trạng thái chi tiết, công thức ETA/redirect, hold điều chuyển và chính sách transaction xem [Contract 2.0](APPENDIX_RULES.md). Khi sạc giữa chuyến, Rental vẫn ACTIVE; khi PRIVATE sạc đầy, chỗ vẫn Occupied; đóng sự cố không repair thiết bị. Đây là ba phân biệt phải nhất quán giữa mô hình và code.

## 5. Use case chi tiết theo từng thành viên

### P1 — Người 1

Sơ đồ phạm vi: [UC-P1](diagrams/plantuml/UC-P1.puml), [Mermaid](diagrams/mermaid/UC-P1.mmd).

![Sơ đồ Use Case Phân hệ P1 — Hub, xe và khả dụng](diagrams/plantuml/UC-P1.png)

**UC-P1-04 — Tìm/lọc xe khả dụng trên bản đồ và danh sách.** Tác nhân Student; kích hoạt chọn khu vực (ĐHQG-HCM / Quận 10), chọn Hub trên bản đồ Leaflet hoặc danh sách và nhập khoảng giờ. Tiền điều kiện đã đăng nhập, Hub active, `end > start` và khoảng chưa quá hạn. Luồng chính: (1) nhập Hub/loại/giờ (có thể định vị tùy chọn để xem khoảng cách); (2) backend đọc xe/lịch/phiên/hold; (3) loại xe pin <= 25%, bảo trì/đang dùng/sạc hoặc lịch trùng; (4) trả khả dụng và lý do cho xe không chọn được; (5) Student chọn một xe để chuyển sang UC-P2-02. Ngoại lệ: giờ sai trả 422; Hub ngừng trả 409; thiếu cung trả danh sách rỗng kèm gợi ý Smart Hub Redirect nếu có. Hậu điều kiện không thay đổi tài nguyên. FR-P1-01/03/05/07, FR-P2-01.

**UC-P1-06 — Cập nhật bảo trì.** Tác nhân Operator/Supervisor; kích hoạt phát hiện xe/chỗ cần ngưng khai thác. Tiền điều kiện staff, tài nguyên tồn tại, xe Available chưa bị giữ hoặc chỗ Available không có occupant/hold. Luồng chính: chọn tài nguyên, nhập lý do; backend bắt đầu transaction, lock/recheck; hủy queue FLEET nếu là xe; đổi trạng thái và version phù hợp; ghi audit; commit và tải lại UI. Ngoại lệ: Student 403, lịch/occupant/hold xung đột 409, thiếu lý do 422; rollback toàn bộ. Hậu điều kiện trạng thái và audit đồng nhất. Khôi phục là chiều ngược hợp lệ. FR-P1-06.

### P2 — Người 2

Sơ đồ phạm vi: [UC-P2](diagrams/plantuml/UC-P2.puml), [Mermaid](diagrams/mermaid/UC-P2.mmd).

![Sơ đồ Use Case Phân hệ P2 — Đặt xe và hành trình](diagrams/plantuml/UC-P2.png)

**UC-P2-02 — Đặt xe.** Tác nhân Student; kích hoạt chọn xe sau tra cứu (hoặc nhấn Đặt nhanh). Tiền điều kiện đăng nhập Student, chưa có đơn/chuyến đang hoạt động. Luồng chính: gửi vehicle ID, khoảng giờ và version; bắt đầu transaction; khóa Student/xe theo adapter; kiểm tra lại pin, Hub, lịch, phiên và hold; hủy queue FLEET; tạo Booking RESERVED với deadline `start + 15` phút; đổi xe/version; ghi audit, commit; UI hiện xe/Hub/giờ/hạn nhận và thanh đếm ngược trên topbar. Ngoại lệ: request cạnh tranh hoặc version cũ 409; lịch sai 422; danh sách UI cũ không bảo đảm đặt thành công. Hậu điều kiện đúng một quyền giữ trong lịch chồng; lỗi không để lại booking hoặc hủy queue dở dang. FR-P2-02/03, NFR-SYS-03.

**UC-P2-05 — Trả xe.** Tác nhân Student; tiền điều kiện sở hữu Rental ACTIVE. Luồng chính: chọn Hub, khai báo pin nếu không sạc; lock xe/chỗ; kiểm tra Hub active và chỗ nhận (hoặc dùng chỗ đỗ tạm cùng Hub); ghi occupant xe; kết thúc rental/booking và thời lượng; cập nhật chỉ số ước tính CO₂ tiết kiệm; chuyển request RENTAL hiện có sang FLEET, hoặc auto-request khi pin <= 25%; sync trạng thái xe, capacity warning và audit; commit. Ngoại lệ: Hub đầy 409 và gợi ý Hub khác; sai chủ 403; không ghi đè pin của phiên ACTIVE; lỗi bất kỳ rollback cả return. Hậu điều kiện xe ở đúng một chỗ, chuyến hoàn tất và sạc tiếp nếu cần. FR-P2-05, NIFR-CHG-04.

Tài khoản/đăng ký, hủy/pickup, parking-only và resume là các hành vi hỗ trợ được đặc tả trong bảng FR và Contract; Người 2 chịu trách nhiệm giải thích quyền sở hữu và mối liên kết Booking–Rental–Vehicle.

### P3 — Người 3

Sơ đồ phạm vi: [UC-P3](diagrams/plantuml/UC-P3.puml), [Mermaid](diagrams/mermaid/UC-P3.mmd).

![Sơ đồ Use Case Phân hệ P3 — Sạc, lịch và hàng chờ](diagrams/plantuml/UC-P3.png)

**UC-CHG-01 — Gửi yêu cầu sạc tức thời.** Tác nhân Student hoặc staff; kích hoạt pin chưa đầy và cần sạc. Tiền điều kiện: FLEET là xe đang đỗ Hub, RENTAL thuộc chuyến ACTIVE của Student và có chỗ tạm, PRIVATE có ParkingBooking CHECKED_IN đúng xe/Hub; chưa có request QUEUED/ACTIVE. Luồng chính: xác định context, kiểm tra pin/xe/chỗ, tạo QUEUED, tính priority, allocate nếu có pool, tạo Session ACTIVE và Point In use; ghi audit, commit; trả vị trí/ETA hoặc phiên. Ngoại lệ: không có cổng thì vẫn QUEUED; không có chỗ tạm/khác chủ/trùng lượt thì rollback. Hậu điều kiện không kết thúc Rental; một xe có tối đa một lượt hoạt động. FR-P3-02/04.

**UC-CHG-02 — Đặt lịch sạc và chỗ PRIVATE.** Student chọn xe cá nhân, Hub, giờ và pin dự kiến. Tiền điều kiện đúng chủ, khoảng hợp lệ, chưa có lịch đỗ/sạc chồng. Luồng chính: transaction tạo/giữ ParkingBooking; tìm/giữ Point không Faulty và không trùng lịch; tạo request SCHEDULED liên kết parking; audit và commit. Ngoại lệ: thiếu cổng sau khi chọn chỗ phải rollback cả parking/audit; lịch chạm biên được phép; check-in/no-show được xử lý đúng deadline. Hậu điều kiện cả hai tài nguyên cùng được giữ hoặc cùng không đổi. FR-P3-03, NFR-SYS-04.

**UC-CHG-03 — Xếp hàng và can thiệp ưu tiên.** Operator xem danh sách đã xếp; mỗi dòng có reason, waited và ETA. Tiền điều kiện request QUEUED nếu đổi override. Luồng chính: chọn lượt, bật/bỏ override; backend kiểm tra staff và trạng thái; lưu cờ; sắp khóa ưu tiên đã định nghĩa; cấp cổng nếu có; audit; UI cập nhật. Ngoại lệ: Student403; lượt đã active409; không có cổng tiếp tục xếp hàng. Mốc >=45 phút tự thăng bucket; không vượt tier critical/upcoming. Hậu điều kiện thứ tự tất định và có lý do giải thích. FR-P3-07, NIFR-CHG-01.

**UC-CHG-04 — Xử lý cổng hỏng.** Operator chọn cổng Available/In use và xác nhận Faulty. Luồng chính: reconcile pin đến hiện tại; đóng phiên INTERRUPTED nếu có; cùng request trở lại QUEUED, gắn interrupted; đánh dấu point Faulty; chuyển các lịch sang cổng phù hợp hoặc có cảnh báo; ghi/gộp Incident; allocate cổng thay thế; audit, commit. Ngoại lệ: không có cổng giữ queue và mức pin; trạng thái chuyển không hợp lệ409; lỗi bất kỳ rollback. Hậu điều kiện không còn phiên ACTIVE trên cổng Faulty, không mất pin đã nạp; repair là thao tác khác. FR-P3-08, NIFR-CHG-03.

### P4 — Người 4

Sơ đồ phạm vi: [UC-P4](diagrams/plantuml/UC-P4.puml), [Mermaid](diagrams/mermaid/UC-P4.mmd).

![Sơ đồ Use Case Phân hệ P4 — Giám sát vận hành, Điều chuyển và Mô phỏng What-if](diagrams/plantuml/UC-P4.png)

**UC-P4-02 — Báo cáo và xử lý sự cố vận hành.** Tác nhân Student (báo cáo sự cố nhanh trong chuyến đi qua `/operations/student-incidents`, mặc định mức `MEDIUM`) và Operator/Supervisor (tạo mới, tiếp nhận và xử lý vòng đời). Tiền điều kiện đã đăng nhập đúng vai trò. Luồng chính: nhập type/severity/Hub/resource/mô tả; backend kiểm tra resource, gộp nếu cùng khóa chưa CLOSED hoặc tạo NEW; staff tiếp nhận ACKNOWLEDGED; phân công và điều tra INVESTIGATING; ghi tóm tắt để RESOLVED; xác nhận CLOSED; mỗi bước thêm timeline và audit. Ngoại lệ: Student gọi thao tác xử lý staff trả 403; thiếu summary 422, bước nhảy trạng thái 409, resource sai Hub 422; sự cố chưa xử lý tăng mức mỗi 30 phút. Hậu điều kiện có lịch sử đầy đủ; không tự đổi trạng thái tài nguyên gốc. FR-P4-02.

**UC-P4-05 — Mô phỏng và đánh giá A/B.** Operator/Supervisor chọn kịch bản/Hub/horizon/step/tham số. Luồng chính: reconcile/capture snapshot+model; chuẩn hóa input; chạy baseline/scenario trên hai bản sao; tính KPI/timeline và kiểm tra checksum/ID; lưu Run/report; UI xem kết quả; dùng cùng snapshot và cấu hình làm B chỉ thêm pre-transfers; compare và hiển thị cảnh báo công bằng; có thể tạo DRAFT để review. Ngoại lệ: tham số thiếu/số lượng vượt tài nguyên 422; engine lỗi lưu FAILED và không sửa live; khác snapshot/cấu hình vẫn có kết quả compare nhưng `fair=false`; can thiệp không APPLIED thì không tạo draft. Hậu điều kiện engine không ghi dữ liệu live; draft không tự thực thi. FR-P4-05..08, NFR-SYS-05.

**UC-P4-09 — Tra cứu danh bạ người dùng (hỗ trợ vận hành).** Tác nhân Operator/Supervisor; dùng khi cần xác minh trạng thái đặt xe/chuyến đi/đỗ/sạc hiện tại của sinh viên để hỗ trợ xử lý sự cố mà không chỉnh sửa dữ liệu tài khoản. FR-P4-09.

## 6. Yêu cầu phi chức năng và cách kiểm chứng

| Mã | Yêu cầu đo được | Cách kiểm chứng / giới hạn |
|---|---|---|
| NFR-SYS-01 | Mục tiêu đọc API trung bình <= 500ms với 50 client đồng thời trên mạng lưới >= 10 Hub | Fixture mặc định có 12 Hub (11 active: 7 khu vực ĐHQG-HCM + 4 Quận 10); benchmark dùng seed mở rộng 50 client đồng thời kèm cấu hình máy và ghi rõ mean/p95/max |
| NFR-SYS-02 | Sắp xếp 100 yêu cầu sạc <= 100ms | Đo hàm priority thuần tách chi phí SQL/UI; báo kết quả thực, không lấy thời gian giả |
| NFR-SYS-03 | Đúng một winner khi 2 request trùng xe/lịch | Hai kết nối SQLite độc lập; BEGIN IMMEDIATE + recheck/version; xác nhận 1 winner (200/201), 1 xung đột (409) và dữ liệu sau commit |
| NFR-SYS-04 | Atomic cho đỗ+sạc và return/arrival | Cố ý gây lỗi sau một phần thay đổi, xác nhận rollback cả trạng thái và audit |
| NFR-SYS-05 | Engine mô phỏng không mutate snapshot/live | Hash input trước/sau, kiểm tra ID/occupant/session và engine failure; phân biệt live đổi bởi request ngoài demo |
| NFR-SYS-06 | Đổi DB chủ yếu tại tầng hạ tầng | Service/models/rules không import framework/SQL; ports dùng được với adapter khác; migration PostgreSQL chưa được xác nhận |
| NFR-SYS-07 | Responsive, hỗ trợ Light/Dark mode và điều hướng bàn phím | Kiểm tra desktop 1440px, mobile 390px/320px; tương phản màu chuẩn ở cả Light/Dark mode (bộ màu Electric Blue), phím tắt `Ctrl+K`/`Escape`, focus ring, modal, loading/error/empty, nhãn form; bảng rộng cuộn ngang độc lập |
| NFR-SYS-08 | Audit chỉ thêm (append-only) | Repository và SQLite trigger từ chối update/delete, audit nằm cùng transaction; reset Demo Lab không xóa audit |
| NFR-SYS-09 | Dữ liệu và phiên persistent, bảo mật cơ bản | Đóng/mở app vẫn giữ booking/account; cookie `HttpOnly`, mật khẩu salted hash; logout thu hồi token không dùng lại được |

## 7. Truy vết đề bài và thay đổi có chủ đích

| Nội dung đề bài | Yêu cầu | Màn hình / kiểm chứng |
|---|---|---|
| Mô hình Hub/xe/chỗ/cổng và trạng thái gần thời gian thực | P1-01..06, P3-01, NIFR-CHG-05 | Khám phá (bản đồ Leaflet + danh sách) / Tổng quan / Điều phối sạc |
| Tìm/đặt/nhận/trả xe | P2-01..05, P1-05 | Khám phá → Chuyến đi; test journey/race/no-show |
| Xe cá nhân đỗ/sạc theo lịch | P2-06, P3-03..05 | Đỗ xe & sạc; test paired rollback/occupancy |
| Ưu tiên pin thấp/lịch gần | P3-07, NIFR-CHG-01 | Hàng chờ; test priority boundary/failover |
| Giám sát/sự cố/điều chuyển | P4-01..04, P4-09 | Tổng quan → Sự cố / Người dùng / Điều chuyển; test guards/arrival |
| What-if và gợi ý | P4-05..08, P1-07 | What-if A/B; test isolation/draft/compare |
| Dấu ấn nhóm bổ sung | AUTH-01..03, UI-01, DEMO-01 | Login/Student registration / Command Palette & Dark mode / Demo Lab |

Bản hiện hành được cập nhật từ Submission #1 cũ, giữ cấu trúc bốn phân hệ và các UC chính. Sửa các điểm thiếu nhất quán: SQLite không dùng khóa dòng; lịch khả dụng không chỉ dựa nhãn Available; điều kiện no-show dùng >=; worker nằm trong hệ thống; mô phỏng độc lập khác với cấm mọi nghiệp vụ live; dashboard một DB không giả trạng thái ba nguồn độc lập. Các quy tắc chi tiết nằm trong [phụ lục nghiệp vụ](APPENDIX_RULES.md).

Nguồn: đề bài `BTL_SoftwareEngineering_HK261 (1).pdf`, trang 1–6; Submission #1 và contract ban đầu do nhóm cung cấp; ba file của nhóm tham khảo được dùng để xem cấu trúc báo cáo/UI, không sao chép tác giả, kết quả kiểm thử hay ảnh minh chứng của họ. Mức sử dụng AI và phần nhóm phải tự làm được khai báo trong Submission final.


Cấu trúc triển khai tương ứng: `backend/mobility` phụ trách P1; `backend/reservation` phụ trách tài khoản và P2; `backend/charging` phụ trách P3; `backend/operations` và `backend/simulation` phụ trách P4. Tái cấu trúc thư mục không thay đổi các điều kiện nghiệm thu bên trên.
