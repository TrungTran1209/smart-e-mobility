# BÁO CÁO ĐẶC TẢ YÊU CẦU PHẦN MỀM (SUBMISSION #1)
## HỆ THỐNG ĐIỀU PHỐI PHƯƠNG TIỆN ĐIỆN KHU ĐÔ THỊ ĐHQG-HCM (SMART E-MOBILITY HUB)

**Môn học:** Công nghệ Phần mềm (Software Engineering — CO3001) · **Học kỳ:** HK261  
**Đơn vị:** Trường Đại học Bách Khoa — ĐHQG-HCM  
---

### 1. Giải thích tường minh các ký hiệu quan hệ trong Sơ đồ Use Case: `<<include>>` và `<<extend>>`
Trong sơ đồ Ca sử dụng (Use Case Diagram) theo chuẩn UML, các ký hiệu đặt trong cặp dấu ngoặc nhọn kép `<< >>` (gọi là *Stereotype*) thể hiện mối quan hệ liên kết giữa các ca sử dụng với nhau:

| Ký hiệu UML | Tên gọi tiếng Việt | Bản chất và Ý nghĩa kỹ thuật | Ví dụ thực tế trong hệ thống Smart E-Mobility Hub |
|---|---|---|---|
| **`<<include>>`** | **Bao hàm / Bắt buộc** | Ca sử dụng gốc **bắt buộc luôn luôn phải gọi** ca sử dụng con để hoàn thành nhiệm vụ. Nếu ca con thất bại thì ca gốc cũng không thể hoàn tất. | Khi Sinh viên thực hiện ca sử dụng **"Đặt xe dùng chung"**, hệ thống **bắt buộc phải `<<include>>`** ca sử dụng **"Lọc và kiểm tra tính khả dụng của xe"**. Không thể đặt xe nếu không qua bước kiểm tra xe còn trống và pin > 25%. |
| **`<<extend>>`** | **Mở rộng / Có điều kiện** | Ca sử dụng phụ chỉ được kích hoạt từ ca sử dụng chính **khi và chỉ khi thỏa mãn một điều kiện rẽ nhánh đặc biệt** (Extension Point). Ở luồng bình thường, ca phụ sẽ không chạy. | Khi Sinh viên thực hiện ca sử dụng **"Gửi yêu cầu sạc phương tiện"**, ở luồng bình thường nếu trạm còn cổng sạc trống thì xe vào sạc ngay. **Chỉ khi trạm đã hết cổng sạc trống (Điều kiện mở rộng)**, hệ thống mới **`<<extend>>`** sang ca sử dụng **"Xếp yêu cầu vào Hàng đợi ưu tiên động"**. |

---

## MỤC LỤC TỔNG THỂ BÁO CÁO

1. [Phần 1: Đặc tả Chi tiết Dự án (Project Details Specification — Group Work)](#phần-1-đặc-tả-chi-tiết-dự-án-project-details-specification--group-work)
   - 1.1. Bối cảnh dự án (Project Context)
   - 1.2. Các bên liên quan, vai trò và kỳ vọng (Stakeholders, Roles & Expectations)
   - 1.3. Phân loại Tác nhân hệ thống: Tác nhân chính & Tác nhân phụ tự động hóa (Primary & Secondary Actors)
   - 1.4. Mục tiêu và phạm vi hệ thống (Objectives & System Scope)
   - 1.5. Ranh giới hệ thống và phân định trách nhiệm phân hệ (System Boundaries)
   - 1.6. Quy tắc nghiệp vụ dùng chung (System-Wide Business Rules)
2. [Phần 2: Yêu cầu Chức năng Hệ thống (Functional Requirements)](#phần-2-yêu-cầu-chức-năng-hệ-thống-functional-requirements)
   - 2.1. Sơ đồ Ca sử dụng toàn hệ thống (System-Wide Use-Case Diagram — Chuẩn UML 2 phía Actors)
   - 2.2. Danh mục Yêu cầu chức năng tương tác (Interactive Functional Requirements)
   - 2.3. Danh mục Yêu cầu chức năng phi tương tác / Tự động hóa (Non-Interactive Functional Requirements — Bonus)
3. [Phần 3: Sơ đồ và Đặc tả Chi tiết Ca Sử Dụng Từng Phân Hệ (Use-Case Diagrams & Detailed Scenarios)](#phần-3-sơ-đồ-và-đặc-tả-chi-tiết-ca-sử-dụng-từng-phân-hệ-use-case-diagrams--detailed-scenarios)
   - 3.1. Phân hệ 1: Quản lý Trạm Hub & Phương tiện (Sơ đồ Use Case Phân hệ 1 & Kịch bản chi tiết)
   - 3.2. Phân hệ 2: Đặt chỗ & Hành trình Sinh viên (Sơ đồ Use Case Phân hệ 2 & Kịch bản chi tiết)
   - 3.3. Phân hệ 3: Quản lý & Điều phối Sạc thông minh (Sơ đồ Use Case Phân hệ 3 & Kịch bản chi tiết)
   - 3.4. Phân hệ 4: Giám sát Vận hành & Mô phỏng What-if (Sơ đồ Use Case Phân hệ 4 & Kịch bản chi tiết)
4. [Phần 4: Yêu cầu Phi chức năng Toàn hệ thống (General Non-Functional Requirements — Group Work)](#phần-4-yêu-cầu-phi-chức-năng-toàn-hệ-thống-general-non-functional-requirements--group-work)
   - 4.1. Hiệu năng và độ trễ phản hồi (Performance & Latency)
   - 4.2. Tính nhất quán giao dịch và chống xung đột (ACID & Concurrency Control)
   - 4.3. Tính cô lập trạng thái mô phỏng (Simulation State Isolation)
   - 4.4. Tính module hóa và khả năng bảo trì (Maintainability & Modularity)
   - 4.5. Tính khả dụng và an toàn thao tác (Usability & Safety)
5. [Phần 5: Ma trận Truy vết Yêu cầu (Traceability Matrix)](#phần-5-ma-trận-truy-vết-yêu-cầu-traceability-matrix)

---

# PHẦN 1: ĐẶC TẢ CHI TIẾT DỰ ÁN (PROJECT DETAILS SPECIFICATION — GROUP WORK)

## 1.1. Bối cảnh dự án (Project Context)
Khu đô thị Đại học Quốc gia TP.HCM (ĐHQG-HCM) là trung tâm giáo dục và nghiên cứu tập trung đa trường đại học thành viên, ký túc xá (KTX Khu A, KTX Khu B), hệ thống thư viện trung tâm, các khu liên hợp dịch vụ và trạm đầu mối giao thông công cộng. Với việc đưa vào vận hành thương mại tuyến Metro số 1 (Bến Thành – Suối Tiên) kết nối trực tiếp qua ga ĐHQG-HCM, lưu lượng sinh viên, giảng viên và cán bộ di chuyển từ trung tâm thành phố vào khuôn viên đại học dự kiến sẽ tăng đột biến theo các khung giờ cao điểm sáng và chiều.

Để giải quyết bài toán chặng cuối (last-mile connectivity) thân thiện với môi trường, sinh viên sẽ sử dụng các phương tiện di chuyển chạy điện cỡ nhỏ (xe đạp điện, xe máy điện dùng chung hoặc xe điện cá nhân) để đi lại giữa ga Metro, các giảng đường và ký túc xá. Điều này đặt ra một bài toán kỹ thuật phần mềm phức tạp:
- **Không chỉ quản lý danh mục xe đơn thuần**, mà phải **phối hợp đồng bộ giữa sức chứa chỗ đỗ (parking capacity), cơ sở hạ tầng cổng sạc giới hạn (charging points), và nhu cầu di chuyển biến động theo thời gian thực (dynamic mobility demand)**.
- Khi sinh viên đổ dồn về một Hub (như ga Metro vào buổi sáng), các Hub lân cận có nguy cơ cạn kiệt xe để thuê, trong khi Hub điểm đến (như khu ký túc xá, giảng đường) đối mặt với nguy cơ quá tải chỗ đỗ, ùn ứ xe và thiếu hụt cổng sạc.
- Do đó, cần có một hệ thống phần mềm tập trung — **Smart E-Mobility Hub** — đóng vai trò làm nền tảng điều phối thông minh, cung cấp tính năng tự phục vụ cho sinh viên và công cụ giám sát, điều phối, mô phỏng phản ứng tình huống cho người vận hành.

## 1.2. Các bên liên quan, vai trò và kỳ vọng (Stakeholders, Roles & Expectations)

| Bên liên quan (Stakeholder) | Đại diện / Actor | Vai trò trong hệ thống | Kỳ vọng cốt lõi |
|---|---|---|---|
| **Sinh viên ĐHQG-HCM** (Người dùng cuối) | `Student` (Kế thừa: Sinh viên đi xe dùng chung & Sinh viên đi xe cá nhân) | Sử dụng ứng dụng web để tìm kiếm trạm Hub, tra cứu mức pin/chỗ trống, đặt trước xe/chỗ đỗ, nhận/trả xe và đăng ký/theo dõi phiên sạc. | Tra cứu nhanh chóng, tính khả dụng thực tế cao (không bị giữ chỗ ảo), quy trình đặt xe và nhận sạc minh bạch, không phải chờ đợi sạc quá lâu không rõ lý do. |
| **Nhân viên vận hành mạng lưới** (Operations Staff) | `Operator` | Giám sát toàn diện mạng lưới qua Dashboard, xử lý sự cố logic (xe hỏng, cổng sạc lỗi), theo dõi cảnh báo quá tải Hub (≥ 80%) và kích hoạt điều chuyển xe (Redistribution). | Cảnh báo sớm các Hub sắp đầy hoặc cạn xe, công cụ tự động đề xuất phương án điều chuyển xe tối ưu, dễ dàng can thiệp ưu tiên sạc khi có trường hợp khẩn cấp. |
| **Cán bộ quản lý / Giám sát** (Operations Supervisor) | `Supervisor` | Xem báo cáo tổng thể, phê duyệt các kế hoạch điều phối phương tiện quy mô lớn, đánh giá kết quả mô phỏng What-if. | Đảm bảo an toàn tài chính/vận hành, các quyết định điều chuyển được thẩm định rõ ràng, có lưu vết kiểm toán (Audit Trail) bất biến. |
| **Giảng viên & Đánh giá viên** (Academic Evaluators) | `Lecturer` / `Reviewer` | Đánh giá kiến trúc, chất lượng đặc tả yêu cầu, tính toàn vẹn của mô hình trạng thái và năng lực demo MVP. | Tuân thủ chuẩn IEEE 830 / UML, phân định ranh giới module rõ ràng, logic lập lịch sạc và mô phỏng What-if chạy thực tế, không gian lận AI. |

## 1.3. Phân loại Tác nhân hệ thống: Tác nhân chính & Tác nhân phụ tự động hóa (Primary & Secondary Actors)


### 1.3.1. Tác nhân chính (Primary Actors — Nằm ở phía bên trái sơ đồ)
Là những người dùng trực tiếp tương tác với giao diện ứng dụng để thực hiện mục tiêu nghiệp vụ:
1. **Sinh viên (`Student`):**
   - *Sinh viên đi xe dùng chung (`Shared-Vehicle Student`):* Tìm kiếm xe, đặt xe, thực hiện nhận xe (`Pickup`), trả xe (`Return`) và gửi yêu cầu sạc bổ sung giữa hành trình.
   - *Sinh viên đi xe điện cá nhân (`Private-EV Student`):* Đặt lịch sạc kết hợp giữ chỗ đỗ trước tại Hub, hoặc mang xe đến sạc tức thời không đặt trước.
2. **Điều hành viên (`Operator`):** Nhân viên vận hành mạng lưới phụ trách theo dõi trạng thái trạm, kích hoạt bảo trì logic cho xe/chỗ đỗ, quản lý sự cố phần mềm (`Incident`), điều chỉnh độ ưu tiên sạc và chạy mô phỏng What-if.
3. **Giám sát viên (`Supervisor`):** Cấp quản lý phê duyệt các kế hoạch điều phối xe và đánh giá kết quả mô phỏng What-if trước khi thi hành.

### 1.3.2. Tác nhân phụ / Hệ thống hỗ trợ tự động hóa (Secondary Actors — Nằm ở phía bên phải sơ đồ)
Là các hệ thống phần mềm, cơ sở dữ liệu và tiến trình dịch vụ tự động hóa chạy nền hỗ trợ hoàn thành các ca sử dụng:
1. **Hệ thống Cơ sở dữ liệu (`Database System — PostgreSQL / SQLite`):** Đảm bảo lưu trữ dữ liệu ACID, thực thi khóa dòng tài nguyên (Row-level Locking) chống đặt trùng tài nguyên đồng thời và lưu nhật ký kiểm toán bất biến.
2. **Hệ thống Cảm biến & Giả lập IoT Telemetry (`IoT Telemetry & Sensor Simulator`):** Tiến trình phần mềm định kỳ phát sinh dữ liệu mức pin xe, trạng thái vị trí đỗ, và phát các tín hiệu sự cố cổng sạc ngẫu nhiên lên hệ thống.
3. **Dịch vụ Tự động & Định thời (`Automated Background Worker & Timer Service`):** Tiến trình chạy nền định kỳ thực hiện các tác vụ tự động:
   - Tự động đếm ngược và hủy đơn đặt quá 15 phút không nhận (`No-Show Reclamation`).
   - Tự động tính toán lại thứ tự Hàng đợi ưu tiên sạc mỗi 60 giây (`Anti-Starvation Scheduler`).
   - Tự động ngắt sạc khi pin đầy 100% và tự động kích hoạt sạc khi xe trả về có pin yếu (≤ 25%).
4. **Động cơ Mô phỏng Rời rạc (`What-if Discrete-Time Simulation Engine`):** Module thuật toán chạy mô phỏng giả định trên bản chụp bộ nhớ (Snapshot), tính toán các chỉ số KPI dự báo mà không tác động đến dữ liệu vận hành thật.

## 1.4. Mục tiêu và phạm vi hệ thống (Objectives & System Scope)
- **Trong phạm vi (In-Scope):**
  - Quản lý trạng thái logic, vòng đời và phân bổ của Hub, Xe, Chỗ đỗ, Cổng sạc, Phiên sạc, Đơn đặt chỗ, Sự cố vận hành.
  - Xử lý xung đột đồng thời (Concurrency Control) khi nhiều sinh viên cùng đặt một xe hoặc chỗ đỗ.
  - Thuật toán xếp lịch sạc thông minh (Smart Charging Scheduler) và cơ chế tự động xử lý sự cố cổng sạc (Failover).
  - Thuật toán tính toán nhu cầu điều chuyển xe (Redistribution Planning) cân bằng giữa Hub thừa và Hub thiếu xe.
  - Mô phỏng What-if chạy trên không gian bộ nhớ giả định (Isolated Hypothetical Space), tuyệt đối không làm biến đổi trạng thái vận hành thật.
  - Dữ liệu vận hành được cung cấp qua bộ sinh dữ liệu mô phỏng / IoT telemetry giả lập.
- **Ngoài phạm vi (Out-of-Scope):**
  - Không chế tạo phần cứng IoT thực tế (board mạch nhúng, cảm biến khóa vật lý, GPS tracker phần cứng).
  - Không xây dựng bản đồ số 3D phức tạp hoặc hệ thống dẫn đường turn-by-turn.
  - Không tích hợp cổng thanh toán ngân hàng thương mại (dùng tài khoản sinh viên nội bộ/mô phỏng).
  - Không xây dựng đội ngũ vận tải hoặc đội bảo trì vật lý ngoài đời thực (mọi tác vụ điều chuyển và bảo trì được trừu tượng hóa bằng trạng thái phần mềm).

## 1.5. Ranh giới hệ thống và phân định trách nhiệm 4 phân hệ (System Boundaries)
Hệ thống được tổ chức theo kiến trúc **Modular Monolith**, phân chia 4 phân hệ tương ứng với 4 mảng nghiệp vụ do 4 thành viên nhóm (P1 – P4) chủ trì:

| Tiêu chí phân định | Phân hệ 1: Quản lý Hub & Xe | Phân hệ 2: Đặt chỗ & Hành trình | Phân hệ 3: Điều phối Sạc | Phân hệ 4: Vận hành & Mô phỏng |
|---|---|---|---|---|
| **Thành viên chủ trì** | Thành viên P1 | Thành viên P2 | Thành viên P3 | Thành viên P4 |
| **Thực thể dữ liệu làm chủ** | `Hub`, `Vehicle`, `ParkingSpace` | `Reservation`, `RentalSession` | `ChargingPoint`, `ChargingRequest`, `ChargingSession` | `Incident`, `RedistributionPlan`, `SimulationScenario` |
| **Quyền cập nhật (Write)** | Cập nhật thông số Hub, chuyển trạng thái bảo trì xe/chỗ đỗ. | Tạo/hủy đặt chỗ, chuyển trạng thái xe khi Pickup/Return. | Chuyển trạng thái cổng sạc, quản lý hàng đợi và phiên sạc. | Mở/đóng incident, lập/phê duyệt điều chuyển, tạo snapshot giả định. |
| **Tích hợp đọc (Read)** | Cung cấp API tra cứu cho các phân hệ khác. | Đọc danh mục và tính khả dụng xe từ Phân hệ 1. | Đọc thông tin xe từ Phân hệ 1, phối hợp đặt chỗ với Phân hệ 2. | Đọc telemetry tổng hợp từ cả 3 phân hệ để hiển thị Dashboard và làm dữ liệu Snapshot. |

## 1.6. Quy tắc nghiệp vụ dùng chung (System-Wide Business Rules)
1. **BR-SYS-01 (Mã định danh duy nhất):** Mọi thực thể vật lý và nghiệp vụ (Hub, Xe, Chỗ đỗ, Cổng sạc, Đơn đặt chỗ, Phiên sạc, Sự cố) phải có mã định danh không trùng lặp toàn hệ thống.
2. **BR-SYS-02 (Chuẩn thời gian UTC+7):** Toàn bộ mốc thời gian lưu trữ dưới định dạng ISO-8601 kèm múi giờ; giao diện hiển thị giờ chuẩn Việt Nam (GMT+7).
3. **BR-SYS-03 (Ngưỡng cảnh báo pin yếu ≤ 25%):** Xe dùng chung có pin ≤ 25% bị đánh dấu `Low Battery`. Xe này không được cho sinh viên thuê mới, tự động được đưa vào luồng kích hoạt sạc ưu tiên sau khi trả xe.
4. **BR-SYS-04 (Điều kiện xe khả dụng cho thuê):** Một xe chỉ khả dụng khi thỏa mãn điều kiện kép: `(Status == Available) AND (Battery > 25%)`.
5. **BR-SYS-05 (Ngưỡng cảnh báo quá tải trạm ≥ 80%):** Khi chỉ số sử dụng hiệu dụng `Effective Utilization ≥ 80%`, Hub tự động kích hoạt cờ `Capacity Warning`.
6. **BR-SYS-06 (Thời hạn ân hạn nhận chỗ 15 phút):** Cả đặt xe dùng chung (Phân hệ 2) và đặt lịch sạc xe cá nhân (Phân hệ 3) đều áp dụng thời gian ân hạn nhận chỗ tối đa `T_grace = 15 phút`. Quá thời gian này mà người dùng không nhận xe/cổng, hệ thống tự động hủy đơn và giải phóng tài nguyên.
7. **BR-SYS-07 (Nguyên tắc cô lập mô phỏng What-if):** Mô phỏng kịch bản giả định chỉ thao tác trên bản chụp bộ nhớ (Snapshot Copy); tuyệt đối không ghi đè dữ liệu lên trạng thái vận hành thật (`S_operational_after ≡ S_operational_before`).

---

# PHẦN 2: YÊU CẦU CHỨC NĂNG HỆ THỐNG (FUNCTIONAL REQUIREMENTS)

## 2.1. Sơ đồ Ca sử dụng toàn hệ thống (System-Wide Use-Case Diagram — Chuẩn UML 2 phía Actors)

Sơ đồ thể hiện toàn bộ ranh giới hệ thống, với **Tác nhân con người (Primary Actors) ở phía bên trái** và **Hệ thống/Dịch vụ tự động hóa phụ trợ (Secondary Actors) ở phía bên phải**:

```mermaid
flowchart LR
    %% Primary Actors (Bên trái)
    subgraph PRIMARY ["Tác nhân chính (Primary Actors)"]
        Student["fa:fa-user Sinh viên (Student)<br/>(Kế thừa chung)"]
        SharedStudent["fa:fa-bicycle SV đi xe dùng chung"]
        PrivateStudent["fa:fa-motorcycle SV đi xe cá nhân"]
        Operator["fa:fa-user-tie Điều hành viên (Operator)"]
        Supervisor["fa:fa-user-shield Giám sát viên (Supervisor)"]
    end

    SharedStudent -->|Kế thừa| Student
    PrivateStudent -->|Kế thừa| Student

    %% System Boundary
    subgraph SYSTEM ["HỆ THỐNG SMART E-MOBILITY HUB"]
        subgraph P1 ["Phân hệ 1: Quản lý Trạm Hub & Phương tiện"]
            UC_P1_01(["Tra cứu danh sách & Sức chứa Hub"])
            UC_P1_02(["Giám sát danh mục xe & Pin"])
            UC_P1_03(["Xem tình trạng chỗ đỗ"])
            UC_P1_04(["Lọc xe khả dụng cho thuê"])
            UC_P1_06(["Cập nhật bảo trì xe/chỗ đỗ"])
        end

        subgraph P2 ["Phân hệ 2: Đặt chỗ & Hành trình Sinh viên"]
            UC_P2_01(["Tìm & Chọn xe hành trình"])
            UC_P2_02(["Đặt xe dùng chung (Hạn 15p)"])
            UC_P2_03(["Xem & Hủy đặt xe"])
            UC_P2_04(["Nhận xe tại Hub (Pickup)"])
            UC_P2_05(["Trả xe tại Hub (Return)"])
            UC_P2_06(["Đặt trước chỗ đỗ xe cá nhân"])
        end

        subgraph P3 ["Phân hệ 3: Quản lý & Điều phối Sạc thông minh"]
            UC_P3_01(["Gửi yêu cầu sạc phương tiện"])
            UC_P3_02(["Đặt lịch sạc & đỗ xe cá nhân"])
            UC_P3_03(["Theo dõi phiên sạc & hàng đợi"])
            UC_P3_04(["Hủy sạc / Ngắt sạc sớm"])
            UC_P3_06(["Quản lý hàng đợi thông minh"])
            UC_P3_07(["Báo cổng sạc hỏng / Khôi phục"])
        end

        subgraph P4 ["Phân hệ 4: Giám sát Vận hành & Mô phỏng What-if"]
            UC_P4_01(["Giám sát Dashboard toàn mạng"])
            UC_P4_02(["Quản lý & Xử lý sự cố (Incident)"])
            UC_P4_03(["Lập kế hoạch điều chuyển xe"])
            UC_P4_04(["Phê duyệt & Theo dõi điều chuyển"])
            UC_P4_05(["Thiết lập & Chạy mô phỏng What-if"])
            UC_P4_06(["Đánh giá mô phỏng & Ra quyết định"])
        end
    end

    %% Secondary Actors (Bên phải - Hoàn toàn là hệ thống phần mềm tự động hóa)
    subgraph SECONDARY ["Tác nhân phụ tự động hóa (Secondary Actors)"]
        DB[("fa:fa-database Hệ thống CSDL<br/>PostgreSQL")]
        IoTSim["fa:fa-microchip Cảm biến &<br/>Giả lập IoT Telemetry"]
        AutoWorker["fa:fa-clock Dịch vụ Tự động &<br/>Định thời Background"]
        SimEngine["fa:fa-cogs Động cơ Mô phỏng<br/>Rời rạc What-if"]
    end

    %% Tương tác Primary -> Use Cases
    Student --- UC_P1_01
    Student --- UC_P1_03
    Student --- UC_P1_04
    SharedStudent --- UC_P2_01
    SharedStudent --- UC_P2_02
    SharedStudent --- UC_P2_03
    SharedStudent --- UC_P2_04
    SharedStudent --- UC_P2_05
    PrivateStudent --- UC_P2_06
    Student --- UC_P3_01
    PrivateStudent --- UC_P3_02
    Student --- UC_P3_03
    Student --- UC_P3_04

    Operator --- UC_P1_02
    Operator --- UC_P1_06
    Operator --- UC_P3_06
    Operator --- UC_P3_07
    Operator --- UC_P4_01
    Operator --- UC_P4_02
    Operator --- UC_P4_03
    Operator --- UC_P4_05
    Operator --- UC_P4_06

    Supervisor --- UC_P4_01
    Supervisor --- UC_P4_04
    Supervisor --- UC_P4_06

    %% Tương tác Use Cases -> Secondary
    UC_P1_02 --- IoTSim
    UC_P3_07 --- IoTSim
    UC_P4_02 --- IoTSim

    UC_P2_02 --- DB
    UC_P2_04 --- DB
    UC_P2_05 --- DB
    UC_P3_02 --- DB
    UC_P3_06 --- DB
    UC_P4_02 --- DB
    UC_P4_04 --- DB

    UC_P2_02 --- AutoWorker
    UC_P3_02 --- AutoWorker
    UC_P3_06 --- AutoWorker
    UC_P2_05 --- AutoWorker

    UC_P4_05 --- SimEngine

    %% Include / Extend Relationships
    UC_P2_02 -.->|<<include>>| UC_P1_04
    UC_P3_02 -.->|<<include>>| UC_P2_06
    UC_P3_01 -.->|<<extend>>| UC_P3_06
    UC_P4_04 -.->|<<include>>| UC_P4_03
    UC_P4_06 -.->|<<include>>| UC_P4_05
```

## 2.2. Danh mục Yêu cầu chức năng tương tác (Interactive Functional Requirements)

### Phân hệ 1: Quản lý Trạm Hub & Phương tiện (Chủ trì: Thành viên P1)
- **FR-P1-01 (Quản lý danh mục Hub):** Hệ thống hiển thị danh sách các Mobility Hub gồm: ID, Tên, Địa chỉ, Tọa độ GPS, Sức chứa tối đa và Trạng thái hoạt động.
- **FR-P1-02 (Thông số chi tiết và sức chứa Hub):** Hệ thống tính toán và hiển thị cho mỗi Hub: Sức chứa khả dụng, Số chỗ Occupied, Số chỗ Reserved, Số chỗ Available để trả xe, Physical Occupancy (%) và Effective Utilization (%).
- **FR-P1-03 (Quản lý đội xe và pin):** Hệ thống cho phép tra cứu toàn bộ xe tại Hub, phân loại (e-bike, e-motorbike), mức pin %, trạng thái pin (bình thường / yếu ≤ 25%) và trạng thái vận hành (`Available`, `Reserved`, `In Use`, `Charging`, `Maintenance`).
- **FR-P1-04 (Tra cứu chỗ đỗ):** Hệ thống hiển thị sơ đồ và danh sách chỗ đỗ tại từng Hub kèm trạng thái (`Available`, `Reserved`, `Occupied`, `Unavailable`).
- **FR-P1-05 (Lọc xe khả dụng cho thuê):** Cung cấp bộ lọc tra cứu cho sinh viên; chỉ hiển thị xe thỏa mãn điều kiện kép: `Status == Available` VÀ `Battery > 25%`.
- **FR-P1-06 (Bảo trì tài nguyên phần mềm):** Cho phép Operator chuyển đổi trạng thái xe sang `Maintenance` (kèm lý do hư hỏng) và chuyển chỗ đỗ sang `Unavailable`, đồng thời khôi phục lại khi hoàn tất.

### Phân hệ 2: Đặt chỗ & Hành trình Sinh viên (Chủ trì: Thành viên P2)
- **FR-P2-01 (Tìm kiếm xe theo khung giờ):** Cho phép sinh viên nhập Hub xuất phát và khoảng thời gian dự kiến `[start_time, end_time)` để tìm danh sách xe phù hợp.
- **FR-P2-02 (Tạo đơn đặt xe dùng chung):** Cho phép sinh viên tạo một đơn đặt xe ở trạng thái `RESERVED`, khóa tài nguyên xe nguyên tử, thiết lập hạn ân hạn nhận xe là 15 phút kể từ `start_time`.
- **FR-P2-03 (Xem và hủy đơn đặt):** Sinh viên có thể xem lịch sử các đơn đặt của mình và chủ động hủy các đơn chưa nhận xe (`RESERVED → CANCELLED`), giải phóng ngay quyền giữ tài nguyên.
- **FR-P2-04 (Nhận xe - Pickup):** Sinh viên thực hiện thủ tục nhận xe tại Hub trong khung giờ hợp lệ; hệ thống xác thực người đặt, đổi trạng thái đơn sang `PICKED_UP` và cập nhật trạng thái xe thành `In Use`.
- **FR-P2-05 (Trả xe - Return):** Sinh viên trả xe tại một Hub đến; hệ thống xác thực chỗ trống tiếp nhận, hoàn tất chuyến đi (`COMPLETED`), tính toán thời gian sử dụng và tự động bàn giao xe cho Phân hệ 1 và 3 cập nhật trạng thái mới.
- **FR-P2-06 (Đặt trước chỗ đỗ xe cá nhân):** Sinh viên đi xe điện cá nhân chọn Hub và khoảng thời gian để giữ trước vị trí đỗ xe.

### Phân hệ 3: Quản lý & Điều phối Sạc thông minh (Chủ trì: Thành viên P3)
- **FR-P3-01 (Tra cứu trạng thái mạng sạc):** Sinh viên và Operator xem tình trạng các cổng sạc theo thời gian thực: tổng số cổng, số cổng Available, In use, Faulty, các khung giờ đã có lịch Scheduled và số lượng xe đang chờ trong Hàng đợi ưu tiên.
- **FR-P3-02 (Gửi yêu cầu sạc tức thời):** Sinh viên gửi yêu cầu sạc cho phương tiện có pin < 100% tại Hub (xe cá nhân không đặt trước hoặc xe dùng chung tạm dừng giữa hành trình); hệ thống cấp cổng ngay nếu còn chỗ, hoặc đưa vào Hàng đợi ưu tiên.
- **FR-P3-03 (Đặt lịch sạc kết hợp chỗ đỗ xe cá nhân):** Cho phép sinh viên xe cá nhân đặt trước đồng thời chỗ đỗ và cổng sạc trong khung giờ xác định; giao dịch thực hiện nguyên tử (từ chối hoàn toàn nếu 1 trong 2 tài nguyên bị trùng lịch).
- **FR-P3-04 (Theo dõi tiến độ sạc):** Sinh viên theo dõi phiên sạc: vị trí trong hàng đợi, lý do xếp hạng, thời gian chờ đã qua, trạng thái sạc hiện tại, mức pin nạp và thời gian dự kiến hoàn tất.
- **FR-P3-05 (Hủy / Kết thúc sạc sớm):** Cho phép sinh viên hủy yêu cầu khi đang chờ hoặc kết thúc sạc sớm khi pin đã đủ dùng để nhả cổng sạc cho xe khác.
- **FR-P3-06 (Giám sát trạm sạc & Cảnh báo pin thấp):** Dashboard Operator làm nổi bật các cổng sạc gặp lỗi và các xe dùng chung có pin ≤ 25% đang nằm chờ tại bãi.
- **FR-P3-07 (Quản lý hàng đợi và can thiệp ưu tiên):** Operator có quyền xem danh sách xếp hạng thông minh, bật cờ can thiệp khẩn cấp (`operator_override`) để đẩy xe lên đầu hàng đợi hoặc kích hoạt sạc dự phòng cho xe dùng chung.
- **FR-P3-08 (Báo cổng sạc hỏng và khôi phục):** Cho phép Operator đánh dấu cổng sạc thành `Faulty` khi có sự cố kỹ thuật hoặc chuyển về `Available` sau khi sửa xong.

### Phân hệ 4: Giám sát Vận hành & Mô phỏng What-if (Chủ trì: Thành viên P4)
- **FR-P4-01 (Network Overview Dashboard):** Màn hình điều hành tập trung hiển thị telemetry đa nguồn: số lượng Hub, tổng số xe khả dụng/đang sạc/bảo trì, tổng số sự cố mở, các Hub có cảnh báo quá tải (≥ 80%) và trạng thái kết nối nguồn dữ liệu (`FRESH`, `STALE`, `UNAVAILABLE`).
- **FR-P4-02 (Quản lý vòng đời sự cố vận hành):** Tiếp nhận sự cố từ người dùng, Operator hoặc tín hiệu IoT; quản lý chu trình: `NEW → ACKNOWLEDGED → INVESTIGATING → RESOLVED → CLOSED`; hỗ trợ phân công nhân sự và ghi nhận nhật ký xử lý.
- **FR-P4-03 (Tạo đề xuất điều chuyển xe - Redistribution):** Phân tích mất cân bằng mạng lưới, tự động tính toán số lượng xe cần chuyển từ Hub thừa sang Hub thiếu, kiểm tra điều kiện an toàn tại Hub đi và sức chứa tiếp nhận tại Hub đến.
- **FR-P4-04 (Phê duyệt và theo dõi điều phối):** Cho phép vai trò `Supervisor` phê duyệt kế hoạch điều phối; theo dõi tiến độ từng xe trong quá trình vận chuyển.
- **FR-P4-05 (Thiết lập và chạy mô phỏng What-if):** Hỗ trợ cấu hình 5 kịch bản căng thẳng điển hình: (1) Sinh viên tăng đột biến tại ga Metro giờ cao điểm, (2) Hub giảng đường đầy chỗ đỗ, (3) Nhu cầu sạc tăng vọt, (4) Hàng loạt cổng sạc bị hỏng, (5) Xe tập trung lệch tại một khu vực; chạy mô phỏng trên Snapshot bất biến.
- **FR-P4-06 (Đánh giá so sánh và xuất báo cáo mô phỏng):** So sánh các chỉ số KPI giữa phương án cơ sở (Baseline) và kịch bản can thiệp (Scenario); đưa ra khuyến nghị điều phối kèm giải thích định lượng.

## 2.3. Danh mục Yêu cầu chức năng phi tương tác / Tự động hóa (Non-Interactive Functional Requirements — Bonus)

| Mã yêu cầu | Phân hệ | Tên yêu cầu phi tương tác | Cơ chế kích hoạt và Quy tắc tự động |
|---|---|---|---|
| **NIFR-P1-01** | Phân hệ 1 | **Tự động kích hoạt Cờ cảnh báo Quá tải Hub** | Khi một giao dịch đặt chỗ hoặc xe trả về Hub làm chỉ số `Effective Utilization ≥ 80%`, hệ thống tự động gán cờ `capacity_warning = true` và phát thông điệp cảnh báo lên toàn mạng. |
| **NIFR-P2-01** | Phân hệ 2 | **Tự động thu hồi đặt xe quá hạn nhận (No-Show Reclamation)** | Định kỳ mỗi 60 giây, dịch vụ nền tự động quét các đơn đặt xe ở trạng thái `RESERVED`. Nếu `Thời gian hiện tại > start_time + 15 phút`, hệ thống tự động chuyển đơn sang `EXPIRED`, giải phóng tài nguyên xe về trạng thái `Available`. |
| **NIFR-CHG-01** | Phân hệ 3 | **Lập lịch Hàng đợi Ưu tiên Động đa tầng (Dynamic Priority Queue & Anti-Starvation)** | Khi số yêu cầu sạc vượt quá số cổng sạc trống, dịch vụ nền tự động đánh giá lại khóa sắp xếp theo chu kỳ mỗi phút qua 4 tầng tiêu chí:<br/>1. **Ưu tiên sự cố / Can thiệp khẩn cấp:** Cờ `is_critical = true` (xe bị ngắt sạc do cổng hỏng hoặc Operator ép quyền) → luôn ở đỉnh hàng đợi.<br/>2. **Bảo đảm lịch khách thuê:** Xe dùng chung có lịch khách đặt trong 60 phút tới (`has_upcoming_booking = true`) → xếp trước xe thông thường.<br/>3. **Phân bậc pin & Chống đói:**<br/>- *Chống đói tài nguyên:* Xe chờ quá 45 phút (`T_max_wait = 45`) bật `is_starving = true`, gán `EffectiveBucket = -1` → vượt lên trước mọi xe mới đến.<br/>- *Bậc pin 10%:* Xe chưa quá hạn chia nhóm `EffectiveBucket = floor(Battery / 10)` (bậc thấp xếp trước; triệt tiêu hiện tượng xe mới đến 30% cướp lượt xe 31% đã chờ 35 phút).<br/>4. **Tie-breaker FIFO:** Hai xe trùng tiêu chí so sánh thời điểm gửi yêu cầu sớm hơn.<br/>`SortKey = (not is_critical, not has_upcoming_booking, EffectiveBucket, t_submit)` |
| **NIFR-CHG-02** | Phân hệ 3 | **Tự động cấp phát cổng sạc và thu hồi lịch hẹn sạc quá hạn** | Ngay khi một cổng sạc chuyển sang `Available`, hệ thống tự động trích xuất xe đầu Hàng đợi ưu tiên để khởi tạo phiên sạc `Active`. Đồng thời, đối với lịch đặt sạc trước (`Scheduled`), nếu quá giờ hẹn 15 phút sinh viên không đến cắm sạc, lịch tự động bị hủy (`Cancelled`) và nhả cổng sạc cho hàng đợi. |
| **NIFR-CHG-03** | Phân hệ 3 | **Tự động xử lý sự cố cổng sạc (Automated Charger Failover)** | Khi một cổng sạc chuyển sang `Faulty`:<br/>- Với phiên đang sạc (`Active`): Tự động chuyển sang cổng trống khác tại Hub; nếu hết cổng trống, chuyển về trạng thái `Queued` với cờ `is_critical = true` để đứng đầu hàng đợi.<br/>- Với lịch đặt trước (`Scheduled`): Tự động chuyển sang cổng sạc khả dụng tương đương tại Hub trong cùng khung giờ; nếu hết cổng thì gửi cảnh báo đổi giờ cho sinh viên. |
| **NIFR-CHG-04** | Phân hệ 3 | **Tự động kích hoạt sạc khi trả xe pin yếu** | Khi sinh viên hoàn tất trả xe dùng chung mà mức pin xe ≤ 25%, hệ thống tự động khởi tạo yêu cầu sạc cho xe đó và đẩy vào bộ lập lịch thông minh mà không cần thao tác thủ công. |
| **NIFR-CHG-05** | Phân hệ 3 | **Tự động ngắt sạc khi pin đạt 100%** | Trong quá trình sạc vận hành, khi mức pin phương tiện đạt 100% (hoặc chạm mốc kết thúc ca đặt trước), hệ thống tự động hoàn tất phiên (`Completed`), nhả cổng sạc về `Available` và đưa xe dùng chung về trạng thái `Available` sẵn sàng cho thuê. |
| **NIFR-P4-01** | Phân hệ 4 | **Tự động gộp trùng sự cố (Incident Deduplication & Auto-Escalation)** | Khi có nhiều tín hiệu cảnh báo phát sinh từ cùng một thực thể tài nguyên đang bị lỗi (cùng Hub, cùng xe, cùng mã lỗi), hệ thống tự động gộp vào Incident hiện có thay vì tạo rác bản ghi mới, đồng thời tự động leo thang mức độ nghiêm trọng nếu sự cố kéo dài quá 30 phút. |
| **NIFR-P4-02** | Phân hệ 4 | **Bảo toàn bất biến trạng thái vận hành khi mô phỏng What-if** | Quá trình chạy mô phỏng chỉ được phép đọc bản chụp dữ liệu (Snapshot SHA-256) và tính toán trên bản sao bộ nhớ; hệ thống tự động áp đặt cơ chế khóa ghi (Read-Only Enforcement) đối với cơ sở dữ liệu vận hành thật. |

---

# PHẦN 3: SƠ ĐỒ VÀ ĐẶC TẢ CHI TIẾT CA SỬ DỤNG TỪNG PHÂN HỆ (USE-CASE DIAGRAMS & DETAILED SCENARIOS)

---

## 3.1. Phân hệ 1: Quản lý Trạm Hub & Phương tiện (Chủ trì: Thành viên P1)

### 3.1.1. Sơ đồ Ca sử dụng Phân hệ 1 (Mobility Hub & Vehicle Fleet)

```mermaid
flowchart LR
    %% Primary Actors
    subgraph P1_PRIMARY ["Tác nhân chính (Primary)"]
        Student["fa:fa-user Sinh viên (Student)"]
        Operator["fa:fa-user-tie Điều hành viên (Operator)"]
    end

    %% Subsystem Box
    subgraph P1_SUBSYSTEM ["Phân hệ 1: Quản lý Trạm Hub & Phương tiện"]
        UC_P1_01(["Tra cứu danh sách & thông số Hub"])
        UC_P1_02(["Giám sát danh mục xe & Mức pin"])
        UC_P1_03(["Xem tình trạng & Sơ đồ chỗ đỗ"])
        UC_P1_04(["Lọc xe khả dụng cho thuê"])
        UC_P1_05(["Tính toán sức chứa & Cảnh báo quá tải"])
        UC_P1_06(["Cập nhật trạng thái bảo trì xe/chỗ đỗ"])
    end

    %% Secondary Actors
    subgraph P1_SECONDARY ["Tác nhân phụ tự động hóa (Secondary)"]
        IoTSim["fa:fa-microchip Cảm biến & Giả lập IoT"]
        DB[("fa:fa-database CSDL PostgreSQL")]
    end

    Student --- UC_P1_01
    Student --- UC_P1_03
    Student --- UC_P1_04

    Operator --- UC_P1_01
    Operator --- UC_P1_02
    Operator --- UC_P1_03
    Operator --- UC_P1_05
    Operator --- UC_P1_06

    UC_P1_02 --- IoTSim
    UC_P1_04 --- DB
    UC_P1_05 --- DB
    UC_P1_06 --- DB

    UC_P1_05 -.->|<<include>>| UC_P1_01
```

### 3.1.2. Kịch bản chi tiết: UC-P1-04 — Lọc xe khả dụng cho thuê (Search and Filter Available Vehicles)
- **Mã Use Case:** `UC-P1-04`
- **Tác nhân chính (Primary Actor):** Sinh viên (`Student`).
- **Tác nhân phụ / Hệ thống hỗ trợ (Secondary Actors):**
  - *Hệ thống Cơ sở dữ liệu (`Database System — PostgreSQL`):* Thực thi truy vấn danh mục xe và áp đặt bộ lọc trạng thái.
  - *Cảm biến & Giả lập IoT (`IoT Telemetry Simulator`):* Liên tục cập nhật mức pin thực tế (%) và vị trí neo đậu của xe.
- **Mô tả ngắn gọn:** Sinh viên tìm kiếm danh sách các phương tiện điện tại một Mobility Hub cụ thể để chuẩn bị thuê xe. Hệ thống áp dụng quy tắc nghiệp vụ kép để lọc ra các xe thực sự sẵn sàng hoạt động.
- **Tiền điều kiện:** Sinh viên đã đăng nhập và truy cập giao diện Khám phá; dữ liệu trạm và xe đã sẵn sàng.
- **Hậu điều kiện:** Hệ thống trả về danh sách xe khả dụng (trạng thái `Available` và pin > 25%); không có xe hỏng, xe đang sạc hoặc xe pin yếu xuất hiện trong danh sách có thể thuê.
- **Luồng sự kiện chính:**
  1. Sinh viên chọn một Mobility Hub trên bản đồ hoặc danh sách trạm.
  2. Sinh viên tùy chọn lọc theo loại phương tiện (Xe đạp điện hoặc Xe máy điện).
  3. Hệ thống gửi truy vấn đến CSDL để lấy danh sách toàn bộ phương tiện thuộc Hub đã chọn.
  4. Hệ thống áp dụng bộ lọc nghiệp vụ: chỉ giữ lại các xe có `Status == Available` VÀ `Battery > 25%`.
  5. Hệ thống hiển thị danh sách kết quả gồm: Mã xe, Loại xe, Vị trí chỗ đỗ, Mức pin (%), và Nút bấm "Chọn đặt xe".
- **Luồng rẽ nhánh / Ngoại lệ:**
  - **4a. Hub không còn xe nào đủ chuẩn khả dụng:** Hệ thống hiển thị thông báo trạm hết xe và gợi ý danh sách các Hub lân cận còn xe khả dụng kèm cự ly di chuyển ước tính.

### 3.1.3. Kịch bản chi tiết: UC-P1-06 — Cập nhật trạng thái bảo trì tài nguyên (Update Resource Maintenance Status)
- **Mã Use Case:** `UC-P1-06`
- **Tác nhân chính (Primary Actor):** Điều hành viên (`Operator`).
- **Tác nhân phụ / Hệ thống hỗ trợ (Secondary Actors):**
  - *Hệ thống Cơ sở dữ liệu (`Database System`):* Ghi nhận trạng thái bảo trì và cập nhật bảng kiểm toán (`audit_logs`).
- **Mô tả ngắn gọn:** Operator chuyển đổi trạng thái bảo trì logic cho phương tiện hỏng hóc hoặc chỗ đỗ bị lỗi kỹ thuật để loại trừ tài nguyên khỏi mạng lưới vận hành.
- **Tiền điều kiện:** Operator đã đăng nhập với quyền vận hành; tài nguyên mục tiêu đang ở trạng thái `Available`.
- **Hậu điều kiện:** Phương tiện chuyển sang `Maintenance` (hoặc chỗ đỗ sang `Unavailable`); sức chứa khả dụng của Hub được tính toán lại tự động.
- **Luồng sự kiện chính:**
  1. Operator mở màn hình quản lý tài nguyên chi tiết tại Hub.
  2. Operator chọn một phương tiện hoặc chỗ đỗ đang ở trạng thái `Available`.
  3. Operator nhấn nút "Chuyển sang bảo trì", nhập lý do hư hỏng kỹ thuật và xác nhận.
  4. Hệ thống kiểm tra tài nguyên hiện không bị khóa bởi bất kỳ đơn đặt chỗ `RESERVED` nào.
  5. Hệ thống cập nhật trạng thái tài nguyên trong CSDL và lưu vết kiểm toán.
  6. Hệ thống tự động tính toán lại chỉ số Physical Occupancy và Effective Utilization của Hub (loại trừ chỗ bảo trì khỏi mẫu số).

---

## 3.2. Phân hệ 2: Đặt chỗ & Hành trình Sinh viên (Chủ trì: Thành viên P2)

### 3.2.1. Sơ đồ Ca sử dụng Phân hệ 2 (Student Journey & Reservation)

```mermaid
flowchart LR
    %% Primary Actors
    subgraph P2_PRIMARY ["Tác nhân chính (Primary)"]
        SharedStudent["fa:fa-bicycle Sinh viên đi xe dùng chung"]
        PrivateStudent["fa:fa-motorcycle Sinh viên đi xe cá nhân"]
    end

    %% Subsystem Box
    subgraph P2_SUBSYSTEM ["Phân hệ 2: Đặt chỗ & Hành trình Sinh viên"]
        UC_P2_01(["Tìm & Chọn xe theo khung giờ"])
        UC_P2_02(["Đặt xe dùng chung (Hạn 15p)"])
        UC_P2_03(["Xem chi tiết & Hủy đơn đặt"])
        UC_P2_04(["Nhận xe tại Hub (Pickup)"])
        UC_P2_05(["Trả xe tại Hub (Return)"])
        UC_P2_06(["Đặt trước vị trí đỗ xe cá nhân"])
        UC_P2_Check(["Kiểm tra xe khả dụng"])
    end

    %% Secondary Actors
    subgraph P2_SECONDARY ["Tác nhân phụ tự động hóa (Secondary)"]
        DB[("fa:fa-database CSDL PostgreSQL")]
        AutoWorker["fa:fa-clock Dịch vụ Tự động Background<br/>(Quét quá hạn 15p & Auto-Charge)"]
    end

    SharedStudent --- UC_P2_01
    SharedStudent --- UC_P2_02
    SharedStudent --- UC_P2_03
    SharedStudent --- UC_P2_04
    SharedStudent --- UC_P2_05
    PrivateStudent --- UC_P2_06

    UC_P2_02 --- DB
    UC_P2_02 --- AutoWorker
    UC_P2_04 --- DB
    UC_P2_05 --- DB
    UC_P2_05 --- AutoWorker
    UC_P2_06 --- DB

    %% Quan hệ include
    UC_P2_02 -.->|<<include>>| UC_P2_Check
    UC_P2_02 -.->|<<include>>| UC_P2_01
```

### 3.2.2. Kịch bản chi tiết: UC-P2-02 — Đặt xe dùng chung (Reserve Shared Electric Vehicle)
- **Mã Use Case:** `UC-P2-02`
- **Tác nhân chính (Primary Actor):** Sinh viên đi xe dùng chung (`Shared-Vehicle Student`).
- **Tác nhân phụ / Hệ thống hỗ trợ (Secondary Actors):**
  - *Hệ thống Cơ sở dữ liệu (`Database System`):* Thực thi giao dịch nguyên tử (Atomic Transaction) kèm khóa dòng chống đặt trùng.
  - *Dịch vụ Tự động Background (`Automated Background Worker`):* Kích hoạt bộ đếm thời gian ân hạn 15 phút (`T_grace = 15 phút`) để tự động thu hồi xe nếu sinh viên không đến nhận.
- **Mô tả ngắn gọn:** Sinh viên đặt giữ chỗ một xe điện dùng chung tại Hub trong khung giờ mong muốn; hệ thống bắt buộc kiểm tra tính khả dụng và khóa tài nguyên nguyên tử.
- **Tiền điều kiện:** Sinh viên đã đăng nhập và không có đơn đặt nào khác đang chờ nhận hoặc đang đi.
- **Hậu điều kiện:** Đơn đặt được tạo ở trạng thái `RESERVED`; xe chuyển sang `Reserved`; hạn chót nhận xe được ấn định là `start_time + 15 phút`.
- **Quan hệ Use Case:** `<<include>>` Tìm & Chọn xe theo khung giờ (`UC-P2-01`); `<<include>>` Kiểm tra xe khả dụng.
- **Luồng sự kiện chính:**
  1. Sinh viên chọn xe và nhấn "Đặt xe".
  2. Sinh viên chọn thời điểm nhận dự kiến (`start_time`) và trả dự kiến (`end_time`).
  3. Hệ thống thực thi `<<include>>` Kiểm tra xe khả dụng: gọi CSDL kiểm tra xe không có lịch đặt trùng lặp.
  4. Hệ thống bắt đầu giao dịch nguyên tử: tạo bản ghi `Reservation` ở trạng thái `RESERVED`, chuyển trạng thái xe sang `Reserved`.
  5. Hệ thống đăng ký tác vụ đếm ngược 15 phút vào Dịch vụ Tự động Background.
  6. Hệ thống phản hồi mã xác nhận đặt chỗ và đồng hồ đếm ngược 15 phút cho sinh viên.
- **Luồng rẽ nhánh / Ngoại lệ:**
  - **3a. Xe vừa bị người khác đặt trước (Race Condition):** Giao dịch Rollback; hệ thống trả về lỗi `409 Conflict` và hướng dẫn chọn xe khác.

### 3.2.3. Kịch bản chi tiết: UC-P2-05 — Trả xe tại Hub (Return Vehicle at Destination Hub)
- **Mã Use Case:** `UC-P2-05`
- **Tác nhân chính (Primary Actor):** Sinh viên đi xe dùng chung (`Shared-Vehicle Student`).
- **Tác nhân phụ / Hệ thống hỗ trợ (Secondary Actors):**
  - *Hệ thống Cơ sở dữ liệu (`Database System`):* Cập nhật chuyến đi hoàn tất (`COMPLETED`) và gán vị trí đỗ mới cho xe.
  - *Dịch vụ Tự động Background (`Automated Background Worker`):* Tự động kiểm tra mức pin và kích hoạt luồng sạc nếu pin ≤ 25% (`NIFR-CHG-04`).
- **Mô tả ngắn gọn:** Sinh viên đưa xe về trạm đích để kết thúc hành trình; hệ thống tự động kiểm tra chỗ đỗ, ghi nhận mức pin và tự động kích hoạt sạc nếu pin chạm ngưỡng cảnh báo.
- **Tiền điều kiện:** Sinh viên có đơn đặt đang ở trạng thái `PICKED_UP`.
- **Hậu điều kiện:** Đơn chuyển sang `COMPLETED`; xe gắn vào chỗ đỗ mới; nếu pin ≤ 25%, xe tự động chuyển sang luồng sạc.
- **Luồng sự kiện chính:**
  1. Sinh viên chọn "Trả xe" trên ứng dụng khi đến Hub đích.
  2. Hệ thống kiểm tra Hub đích còn chỗ trống để tiếp nhận xe hay không (`spaces_available_for_return > 0`).
  3. Sinh viên xác nhận chốt vị trí đỗ.
  4. Hệ thống cập nhật trạng thái đơn thành `COMPLETED`, chuyển xe sang vị trí đỗ mới ở trạng thái `Occupied`.
  5. Hệ thống ghi nhận mức pin xe thực tế từ cảm biến IoT.
  6. Hệ thống kiểm tra pin:
     - Nếu `Battery ≤ 25%`: Dịch vụ Tự động Background kích hoạt sạc ưu tiên (`NIFR-CHG-04`).
     - Nếu `Battery > 25%`: Hệ thống đưa xe về trạng thái `Available` sẵn sàng cho lượt thuê mới (trừ khi xe có lịch đặt sắp tới hoặc được Operator chủ động bấm sạc bổ sung).
  7. Hiển thị thông báo hoàn tất chuyến đi cho sinh viên.

---

## 3.3. Phân hệ 3: Quản lý & Điều phối Sạc thông minh (Chủ trì: Thành viên P3)

### 3.3.1. Sơ đồ Ca sử dụng Phân hệ 3 

```mermaid
flowchart LR
    %% Primary Actors
    subgraph P3_PRIMARY ["Tác nhân chính (Primary Actors)"]
        Student["fa:fa-user Sinh viên"]
        SharedStudent["fa:fa-bicycle Sinh viên đi xe dùng chung"]
        PrivateStudent["fa:fa-motorcycle Sinh viên đi xe cá nhân"]
        Operator["fa:fa-user-tie Người vận hành (Operator)"]
    end

    SharedStudent -->|Kế thừa| Student
    PrivateStudent -->|Kế thừa| Student

    %% Subsystem Box
    subgraph P3_SUBSYSTEM ["Phân hệ 3: Quản lý & Điều phối Sạc thông minh"]
        UC_CHG_02(["Đặt lịch sạc và chỗ đỗ cho xe điện cá nhân"])
        UC_CHG_Check(["Kiểm tra chỗ đỗ và cổng sạc khả dụng"])
        UC_CHG_Lookup(["Tra cứu trạng thái cổng sạc tại Mobility Hub"])
        UC_CHG_01(["Gửi yêu cầu sạc phương tiện"])
        UC_CHG_Queue(["Xếp yêu cầu vào hàng đợi ưu tiên"])
        UC_CHG_Schedule(["Lập lịch và phân bổ cổng sạc thông minh"])
        UC_CHG_Track(["Theo dõi phiên sạc và vị trí hàng đợi"])
        UC_CHG_Cancel(["Hủy yêu cầu sạc / Kết thúc phiên sạc"])
        UC_CHG_03(["Quản lý hàng đợi và điều chỉnh độ ưu tiên sạc"])
        UC_CHG_04(["Cập nhật trạng thái cổng sạc hỏng (Faulty)"])
        UC_CHG_Failover(["Tái phân bổ phiên sạc khi cổng sạc gặp sự cố"])
        UC_CHG_Monitor(["Giám sát tổng quan trạng thái trạm sạc"])
    end

    %% Secondary Actors
    subgraph P3_SECONDARY ["Tác nhân phụ tự động hóa (Secondary Actors)"]
        IoTSim["fa:fa-microchip Cảm biến / Giả lập IoT Telemetry"]
        DB[("fa:fa-database CSDL PostgreSQL")]
        AutoWorker["fa:fa-clock Dịch vụ Tự động Background<br/>(Lập lịch thông minh & Failover)"]
    end

    PrivateStudent --- UC_CHG_02
    Student --- UC_CHG_Lookup
    Student --- UC_CHG_01
    Student --- UC_CHG_Track
    Student --- UC_CHG_Cancel

    Operator --- UC_CHG_03
    Operator --- UC_CHG_04
    Operator --- UC_CHG_Monitor

    IoTSim --- UC_CHG_04
    IoTSim --- UC_CHG_01
    IoTSim --- UC_CHG_Monitor

    UC_CHG_02 --- DB
    UC_CHG_01 --- DB
    UC_CHG_03 --- DB
    UC_CHG_04 --- DB

    UC_CHG_Schedule --- AutoWorker
    UC_CHG_Failover --- AutoWorker
    UC_CHG_02 --- AutoWorker

    %% Ký hiệu quan hệ UML
    UC_CHG_02 -.->|<<include>>| UC_CHG_Check
    UC_CHG_01 -.->|<<extend>>| UC_CHG_Queue
    UC_CHG_01 -.->|<<include>>| UC_CHG_Schedule
    UC_CHG_03 -.->|<<include>>| UC_CHG_Schedule
    UC_CHG_04 -.->|<<extend>>| UC_CHG_Failover
```

### 3.3.2. Kịch bản chi tiết: UC-CHG-01 — Gửi yêu cầu sạc phương tiện (Submit Charging Request)
- **Mã Use Case:** `UC-CHG-01`
- **Tác nhân chính (Primary Actor):** Sinh viên (`Student` — kế thừa chung cho cả Sinh viên đi xe cá nhân và Sinh viên đi xe dùng chung).
- **Tác nhân phụ / Hệ thống hỗ trợ (Secondary Actors):**
  - *Dịch vụ Tự động Background (`Automated Background Worker`):* Thực thi thuật toán lập lịch sạc thông minh `SortKey` theo chu kỳ 1 phút (`NIFR-CHG-01`).
  - *Cảm biến IoT (`IoT Telemetry Simulator`):* Đo và truyền mức pin thực tế của phương tiện.
  - *Hệ thống CSDL (`Database System`):* Lưu trữ trạng thái phiên sạc (`Active` hoặc `Queued`) và trạng thái cổng sạc.
- **Mô tả ngắn gọn:** Sinh viên chủ động gửi yêu cầu sạc điện tức thời cho phương tiện đang đỗ tại một Mobility Hub (xe điện cá nhân cần sạc trực tiếp không đặt lịch trước, hoặc xe dùng chung đang được sinh viên tạm dừng giữa hành trình để nạp thêm pin); hệ thống kiểm tra bể cổng sạc khả dụng (Available Pool) và thực thi lập lịch thông minh để cấp cổng sạc ngay hoặc mở rộng (`<<extend>>`) xếp vào Hàng đợi ưu tiên (Priority Queue).
- **Tiền điều kiện:**
  1. Sinh viên đã đăng nhập vào hệ thống.
  2. Phương tiện đang đỗ tại Mobility Hub và không ở trạng thái `Maintenance`.
  3. Mức pin hiện tại của phương tiện `< 100%` (áp dụng cho mọi mức pin dưới 100%, không giới hạn ở ngưỡng 25%).
- **Hậu điều kiện:**
  - *Thành công:* Yêu cầu sạc được ghi nhận. Nếu Hub còn cổng trong Available Pool và hàng đợi trống, phiên sạc chuyển sang `Active` và cổng sạc chuyển sang `In use`. Nếu hết cổng trống, yêu cầu chuyển sang `Queued` tại đúng vị trí ưu tiên trong Priority Queue.
  - *Thất bại:* Hệ thống giữ nguyên trạng thái ban đầu và thông báo lỗi.
- **Quan hệ Use Case:** `<<include>>` Lập lịch và phân bổ cổng sạc thông minh; `<<extend>>` Xếp yêu cầu vào hàng đợi ưu tiên.
- **Luồng sự kiện chính:**
  1. Sinh viên chọn Mobility Hub hiện tại và chọn phương tiện cần sạc (xe điện cá nhân đang đỗ tại Hub, hoặc xe dùng chung đang được sinh viên giữ và tạm dừng giữa hành trình).
  2. Hệ thống kiểm tra trạng thái các cổng sạc tại Hub và hiển thị mức pin hiện tại (`Battery %`) của phương tiện cùng số lượng cổng sạc đang sẵn sàng trong Available Pool.
  3. Sinh viên nhấn xác nhận "Gửi yêu cầu sạc".
  4. Hệ thống kiểm tra tính hợp lệ của yêu cầu (đảm bảo phương tiện có `Battery < 100%` và chưa có phiên sạc nào khác đang ở trạng thái `Active` hoặc `Queued`).
  5. Hệ thống thực thi `<<include>>` Lập lịch và phân bổ cổng sạc thông minh: xác định tại Hub đang có cổng sạc thuộc Available Pool (không bị khóa bởi lịch đặt trước `Scheduled` sắp bắt đầu) và Hàng đợi ưu tiên hiện đang trống.
  6. Hệ thống gán cổng sạc `Available` cho phương tiện, cập nhật trạng thái cổng sạc thành `In use` và kích hoạt phiên sạc (`Active`). (Nếu là xe dùng chung đang rảnh tại bãi, cập nhật trạng thái xe thành `Charging`; nếu là xe thuê giữa hành trình hoặc xe cá nhân, giữ nguyên quyền sở hữu phiên hiện tại của sinh viên).
  7. Hệ thống hiển thị thông báo cấp cổng sạc thành công (mã cổng sạc, mức pin hiện tại, thời gian dự kiến sạc đầy) cho Sinh viên.
- **Luồng rẽ nhánh / Mở rộng:**
  - **5a. Tất cả cổng sạc khả dụng tại Hub đều đang bận (`In use`) hoặc đã có xe chờ (`<<extend>>` Xếp yêu cầu vào hàng đợi ưu tiên):**
    - *5a.1.* Hệ thống xác định hiện không có cổng sạc trống tức thời trong Available Pool tại Hub.
    - *5a.2.* Hệ thống tính toán khóa ưu tiên `SortKey(v, t_now)` của phương tiện theo quy tắc 4 tầng của `NIFR-CHG-01`: (1) Cờ khôi phục sự cố/điều phối khẩn cấp (`is_critical`), (2) Lịch đặt thuê sắp khởi hành trong 60 phút (`has_upcoming_booking`), (3) Bậc pin hiệu dụng 10% kết hợp ngưỡng chống đói 45 phút (`EffectiveBucket`), và (4) Thời điểm gửi yêu cầu (`t_submit`).
    - *5a.3.* Hệ thống chèn yêu cầu vào đúng vị trí trong Hàng đợi ưu tiên (Priority Queue) của Hub ở trạng thái `Queued` (thay vì xếp cuối như hàng đợi FIFO thông thường).
    - *5a.4.* Hệ thống thông báo vị trí hiện tại trong hàng đợi ưu tiên, nhãn lý do xếp hạng và thời gian chờ dự kiến cho Sinh viên.
- **Luồng ngoại lệ:**
  - **2a. Toàn bộ cổng sạc tại Hub đều đang gặp sự cố (`Faulty`):**
    - *2a.1.* Hệ thống thông báo trạm sạc tại Hub hiện đang ngừng hoạt động để bảo trì, từ chối nhận yêu cầu sạc mới tại Hub này và gợi ý các Mobility Hub lân cận có cổng sạc `Available`.
  - **4a. Phương tiện đã đầy pin (`Battery = 100%`) hoặc đã có yêu cầu sạc đang hoạt động/chờ:**
    - *4a.1.* Hệ thống từ chối tạo yêu cầu mới và hiển thị thông báo lỗi tương ứng.

### 3.3.3. Kịch bản chi tiết: UC-CHG-02 — Đặt lịch sạc và chỗ đỗ cho xe điện cá nhân (Schedule Private EV Charging & Parking)
- **Mã Use Case:** `UC-CHG-02`
- **Tác nhân chính (Primary Actor):** Sinh viên đi xe cá nhân (`Private EV Student`).
- **Tác nhân phụ / Hệ thống hỗ trợ (Secondary Actors):**
  - *Dịch vụ Tự động Background (`Automated Background Worker`):* Quản lý bộ đếm thời gian ân hạn 15 phút (`T_grace = 15 phút`) để tự động thu hồi lịch đặt quá hạn nếu sinh viên không đến trạm (`NIFR-CHG-02`).
  - *Hệ thống Cơ sở dữ liệu (`Database System`):* Thực thi giao dịch nguyên tử ghép cặp (khóa đồng thời theo thứ tự `Parking Space → Charging Point`).
- **Mô tả ngắn gọn:** Sinh viên sử dụng phương tiện điện cá nhân đặt trước một vị trí đỗ xe kết hợp đăng ký khung giờ sạc tại một Mobility Hub xác định (ví dụ đặt trước theo ca học tại trường hoặc tại ký túc xá).
- **Tiền điều kiện:** Sinh viên đã đăng nhập vào hệ thống và khai báo thông tin phương tiện điện cá nhân.
- **Hậu điều kiện:**
  - *Thành công:* Một chỗ đỗ xe (`Parking Space`) bên phân hệ Đặt chỗ (P2) và một khung giờ trên cổng sạc (`Charging Point`) tại Hub được giữ chỗ nguyên tử ở trạng thái `Scheduled` (kèm thời gian ân hạn nhận chỗ `T_grace = 15 phút`).
  - *Thất bại:* Không có tài nguyên nào bị khóa giữ chỗ (tránh giữ chỗ đỗ mà không có cổng sạc hoặc ngược lại).
- **Quan hệ Use Case:** `<<include>>` Kiểm tra chỗ đỗ và cổng sạc khả dụng.
- **Luồng sự kiện chính:**
  1. Sinh viên đi xe cá nhân chọn chức năng "Đặt lịch sạc và chỗ đỗ xe cá nhân".
  2. Sinh viên chọn Mobility Hub điểm đến, chọn khung thời gian dự kiến (`Start Time`, `End Time`) và nhập mức pin dự kiến khi đến Hub (`Battery % < 100%`).
  3. Hệ thống kiểm tra tính hợp lệ của khung giờ (`Start Time < End Time`, thời lượng nằm trong giới hạn cho phép) và thực thi `<<include>>` Kiểm tra chỗ đỗ và cổng sạc khả dụng tại Hub trong khung thời gian đã chọn.
  4. Hệ thống phối hợp với phân hệ Đặt chỗ (P2) xác nhận có ít nhất 01 chỗ đỗ xe (`Parking Space`) và 01 cổng sạc (`Charging Point`) khả dụng đồng thời (không ở trạng thái `Faulty` và không có lịch `Scheduled` trùng lặp thỏa `StartA < EndB AND EndA > StartB`).
  5. Hệ thống hiển thị thông tin xác nhận gồm: Tên Hub, Mã vị trí đỗ, Mã cổng sạc dự kiến, Khung giờ sạc và quy định thời gian ân hạn nhận chỗ (15 phút đầu kể từ `Start Time`).
  6. Sinh viên nhấn "Xác nhận đặt lịch".
  7. Hệ thống thực hiện giao dịch nguyên tử (atomic transaction) khóa bản ghi đặt chỗ đỗ và lưu lịch sạc ở trạng thái `Scheduled`, đồng thời hiển thị mã đặt lịch thành công cho Sinh viên.
- **Luồng rẽ nhánh / Ngoại lệ:**
  - **4a. Hub đã hết chỗ đỗ xe khả dụng trong khung giờ yêu cầu:**
    - *4a.1.* Hệ thống từ chối và hoàn tác toàn bộ yêu cầu vì không đảm bảo điều kiện đỗ xe tại Hub, thông báo hết chỗ đỗ và đề xuất khung giờ khác hoặc Hub lân cận.
  - **4b. Hub còn chỗ đỗ xe nhưng tất cả cổng sạc đã kín lịch đặt trước trong khung giờ đó:**
    - *4b.1.* Hệ thống thông báo cổng sạc đã kín lịch đặt trước trong khung giờ chọn và cho phép sinh viên lựa chọn: (1) Đổi sang khung giờ sạc khác còn trống, hoặc (2) Chỉ đặt trước chỗ đỗ xe (qua phân hệ Đặt chỗ — `UC-P2-06`) và gửi yêu cầu vào Hàng đợi ưu tiên (`Queued` — `UC-CHG-01`) khi mang xe đến Hub.
  - **7a. Sinh viên không mang xe đến nhận cổng sạc đúng hạn (No-show sau `Start Time + 15 phút`):**
    - *7a.1.* Hệ thống thực thi `NIFR-CHG-02`, tự động chuyển lịch đặt từ `Scheduled` sang `Cancelled`, giải phóng đồng thời chỗ đỗ và cổng sạc về Available Pool cho các phương tiện trong Hàng đợi ưu tiên.

### 3.3.4. Kịch bản chi tiết: UC-CHG-03 — Quản lý hàng đợi và điều chỉnh độ ưu tiên sạc (Manage Smart Charging Schedule & Queue)
- **Mã Use Case:** `UC-CHG-03`
- **Tác nhân chính (Primary Actor):** Người vận hành (`Operator`).
- **Tác nhân phụ / Hệ thống hỗ trợ (Secondary Actors):**
  - *Dịch vụ Tự động Background (`Automated Background Worker`):* Thực thi đánh giá khóa động `SortKey(v, t_now)` và tự động cấp phát cổng sạc (`NIFR-CHG-01`, `NIFR-CHG-02`).
  - *Hệ thống Cơ sở dữ liệu (`Database System`):* Lưu trữ thứ tự Hàng đợi ưu tiên, cờ `operator_override` và nhật ký kiểm toán.
- **Mô tả ngắn gọn:** Operator xem danh sách Hàng đợi ưu tiên (Priority Queue) và lịch phân bổ cổng sạc thông minh tại các Mobility Hub, chủ động kích hoạt sạc bổ sung cho xe dùng chung hoặc bật cờ ưu tiên điều phối khẩn cấp.
- **Tiền điều kiện:** Operator đã đăng nhập vào bảng điều khiển vận hành (Operator Dashboard).
- **Hậu điều kiện:** Lịch sạc và thứ tự Hàng đợi ưu tiên tại Hub được cập nhật (giữ nguyên cờ `operator_override` qua các chu kỳ đánh giá động) và áp dụng phân bổ cổng sạc theo đúng thứ tự ưu tiên mới nhất.
- **Quan hệ Use Case:** `<<include>>` Lập lịch và phân bổ cổng sạc thông minh.
- **Luồng sự kiện chính:**
  1. Operator chọn một Mobility Hub trên Dashboard và mở chức năng "Quản lý hàng đợi & Lịch sạc thông minh".
  2. Hệ thống thực thi `<<include>>` Lập lịch và phân bổ cổng sạc thông minh:
     - Tổng hợp các cổng sạc tại Hub, các phiên sạc `Active`, các lịch đặt trước `Scheduled`, các yêu cầu đang `Queued` (bao gồm cả các yêu cầu tự động sinh ra từ `NIFR-CHG-04` khi xe dùng chung trả về có `Battery ≤ 25%`) và danh sách xe có lịch khách đặt thuê sắp tới (`Upcoming Bookings ≤ 60 phút`).
     - Tính toán khóa động và sắp xếp Hàng đợi ưu tiên (Priority Queue) theo đúng 4 tiêu chí của `NIFR-CHG-01`: (1) Khôi phục sự cố / Điều phối khẩn cấp (`is_critical`) → (2) Xe có lịch đặt thuê sắp khởi hành (`has_upcoming_booking`) → (3) Bậc pin hiệu dụng 10% kết hợp chống đói quá hạn chờ 45 phút (`EffectiveBucket`) → (4) Thời gian gửi yêu cầu sớm hơn (`t_submit`).
  3. Hệ thống hiển thị cho Operator bảng lịch sạc hiện tại, danh sách Hàng đợi ưu tiên kèm nhãn giải thích lý do xếp hạng của từng phương tiện.
  4. Operator kiểm tra danh sách đề xuất, hoặc chọn một phương tiện cần ưu tiên khẩn cấp để bật cờ điều phối (`operator_override = true`), hoặc chọn thêm một xe dùng chung đang đỗ tại Hub có `Battery < 100%` đưa vào diện sạc rồi nhấn "Áp dụng điều phối".
  5. Hệ thống cập nhật lại Hàng đợi ưu tiên (đảm bảo cờ `operator_override` được bảo toàn trong khóa `SortKey`) và tự động cấp cổng sạc thuộc Available Pool (nếu có) cho phương tiện đứng đầu danh sách.
- **Luồng rẽ nhánh:**
  - **3a. Hàng đợi ưu tiên tại Hub đang trống (Queue Empty) và còn cổng sạc `Available`:**
    - *3a.1.* Hệ thống hiển thị trạng thái hàng đợi trống và liệt kê danh sách các xe dùng chung đang đỗ tại Hub có mức pin `< 100%` (sắp xếp theo bậc pin từ thấp nhất lên cao nhất, đánh dấu nổi bật các xe `≤ 25%`) để Operator có thể bấm kích hoạt sạc dự phòng trước giờ cao điểm.

### 3.3.5. Kịch bản chi tiết: UC-CHG-04 — Cập nhật cổng sạc hỏng và Tái phân bổ (Handle Faulty Charger)
- **Mã Use Case:** `UC-CHG-04`
- **Tác nhân chính (Primary Actor):** Người vận hành (`Operator`).
- **Tác nhân phụ / Hệ thống hỗ trợ (Secondary Actors):**
  - *Hệ thống Cảm biến / Mô phỏng (`IoT/Sim`):* Phát tín hiệu sự cố thiết bị cổng sạc.
  - *Dịch vụ Tự động Background (`Automated Background Worker`):* Tự động thực thi chuyển đổi phiên sạc khẩn cấp (`NIFR-CHG-03`) và cấp phát lại khi khôi phục (`NIFR-CHG-02`).
  - *Hệ thống CSDL (`Database System`):* Cập nhật trạng thái cổng sạc sang `Faulty` và ghi nhận sự kiện sự cố vận hành.
- **Mô tả ngắn gọn:** Operator (hoặc tín hiệu sự cố từ hệ thống cảm biến/mô phỏng) cập nhật trạng thái một cổng sạc thành hỏng (`Faulty`); hệ thống khóa cổng sạc đó và tự động mở rộng (`<<extend>>`) cơ chế Failover tái phân bổ phiên sạc `Active` hoặc lịch đặt `Scheduled` bị ảnh hưởng.
- **Tiền điều kiện:** Operator đã đăng nhập vào Dashboard; cổng sạc mục tiêu đang ở trạng thái `Available` hoặc `In use`.
- **Hậu điều kiện:** Cổng sạc chuyển sang trạng thái `Faulty` và ngừng nhận lịch mới; phiên sạc `Active` trên cổng đó (nếu có) được chuyển sang cổng `Available` khác hoặc đưa lên đỉnh Hàng đợi ưu tiên (`is_interrupted = true`); các lịch `Scheduled` tương lai được gán sang cổng tương đương hoặc thông báo sớm cho Sinh viên.
- **Quan hệ Use Case:** `<<extend>>` Tái phân bổ phiên sạc khi cổng sạc gặp sự cố.
- **Luồng sự kiện chính:**
  1. Operator chọn một cổng sạc trên bảng điều khiển của Mobility Hub và chọn thao tác "Đánh dấu cổng sạc hỏng (`Faulty`)" (hoặc hệ thống nhận tín hiệu lỗi từ Cảm biến/Mô phỏng).
  2. Hệ thống cập nhật trạng thái cổng sạc sang `Faulty` và loại cổng sạc này khỏi tập tài nguyên khả dụng (Available Pool) của Hub trong CSDL.
  3. Hệ thống kiểm tra thấy cổng sạc vừa báo hỏng không có phiên sạc `Active` nào đang diễn ra và không có lịch đặt `Scheduled` nào trong tương lai.
  4. Hệ thống cập nhật lại số lượng cổng sạc khả dụng của Hub trên giao diện Sinh viên và Operator Dashboard.
- **Luồng rẽ nhánh / Mở rộng:**
  - **3a. Cổng sạc bị hỏng đang có phiên sạc `Active` hoặc lịch đặt `Scheduled` (`<<extend>>` Tái phân bổ phiên sạc khi cổng sạc gặp sự cố):**
    - *3a.1. Đối với phiên sạc đang diễn ra (`Active`):* Hệ thống tạm dừng phiên sạc trên cổng bị hỏng và tìm kiếm cổng sạc khác trong Available Pool tại cùng Mobility Hub:
      - Nếu còn cổng `Available`: Hệ thống tự động chuyển phiên sạc sang cổng sạc mới, cập nhật cổng mới thành `In use` và thông báo mã cổng sạc thay thế cho Sinh viên.
      - Nếu hết cổng `Available`: Hệ thống chuyển phiên sạc về trạng thái `Queued` kèm cờ khẩn cấp `is_interrupted = true` (`is_critical = true`) để đặt ở vị trí ưu tiên cao nhất của Hàng đợi ưu tiên (Priority Queue) tại Hub và gửi cảnh báo cho Sinh viên cùng Operator.
    - *3a.2. Đối với lịch đặt trước trong tương lai (`Scheduled`):* Hệ thống tự động tìm một cổng sạc hoạt động khác tại cùng Hub còn trống trong khung giờ `[Start Time, End Time]` để chuyển đổi ngầm (seamless reassignment). Nếu tất cả cổng sạc khác tại Hub đều đã kín lịch trong khung giờ đó, hệ thống đánh dấu lịch đặt bị ảnh hưởng bởi sự cố và gửi thông báo ngay cho Sinh viên để đổi khung giờ hoặc chuyển sang Hub lân cận.
  - **1a. Khôi phục cổng sạc sau khi sửa chữa (`Faulty → Available`):**
    - *1a.1.* Operator chọn cổng sạc đang `Faulty` và nhấn "Khôi phục hoạt động (`Available`)".
    - *1a.2.* Hệ thống chuyển cổng sạc về `Available` và tự động kích hoạt `NIFR-CHG-02` để trích xuất phương tiện đang đứng đầu Hàng đợi ưu tiên (nếu có) vào sạc ngay trên cổng vừa khôi phục.

---

## 3.4. Phân hệ 4: Giám sát Vận hành & Mô phỏng What-if (Chủ trì: Thành viên P4)

### 3.4.1. Sơ đồ Ca sử dụng Phân hệ 4 (Operations & What-if Simulation)

```mermaid
flowchart LR
    %% Primary Actors
    subgraph P4_PRIMARY ["Tác nhân chính (Primary)"]
        Operator["fa:fa-user-tie Điều hành viên (Operator)"]
        Supervisor["fa:fa-user-shield Giám sát viên (Supervisor)"]
    end

    %% Subsystem Box
    subgraph P4_SUBSYSTEM ["Phân hệ 4: Giám sát, Điều phối & Mô phỏng What-if"]
        UC_P4_01(["Giám sát Dashboard vận hành toàn mạng"])
        UC_P4_02(["Quản lý & Xử lý sự cố (Incident Lifecycle)"])
        UC_P4_03(["Lập kế hoạch điều chuyển xe (Redistribution)"])
        UC_P4_04(["Phê duyệt & Theo dõi điều chuyển xe"])
        UC_P4_05(["Thiết lập & Chạy mô phỏng What-if"])
        UC_P4_06(["Đánh giá kết quả mô phỏng & Ra quyết định"])
    end

    %% Secondary Actors
    subgraph P4_SECONDARY ["Tác nhân phụ tự động hóa (Secondary)"]
        IoTSim["fa:fa-microchip Cảm biến IoT & Domain Events"]
        DB[("fa:fa-database CSDL PostgreSQL (Audit Log)")]
        SimEngine["fa:fa-cogs Động cơ Mô phỏng Rời rạc (What-if Engine)"]
    end

    Operator --- UC_P4_01
    Operator --- UC_P4_02
    Operator --- UC_P4_03
    Operator --- UC_P4_05
    Operator --- UC_P4_06

    Supervisor --- UC_P4_01
    Supervisor --- UC_P4_04
    Supervisor --- UC_P4_06

    UC_P4_01 --- IoTSim
    UC_P4_01 --- DB
    UC_P4_02 --- IoTSim
    UC_P4_02 --- DB
    UC_P4_04 --- DB
    UC_P4_05 --- SimEngine
    UC_P4_05 --- DB
    UC_P4_06 --- DB

    %% Include relationships
    UC_P4_04 -.->|<<include>>| UC_P4_03
    UC_P4_06 -.->|<<include>>| UC_P4_05
```

### 3.4.2. Kịch bản chi tiết: UC-P4-02 — Quản lý và Xử lý sự cố vận hành (Operational Incident Management)
- **Mã Use Case:** `UC-P4-02`
- **Tác nhân chính (Primary Actor):** Điều hành viên (`Operator`).
- **Tác nhân phụ / Hệ thống hỗ trợ (Secondary Actors):**
  - *Cảm biến & Giả lập sự kiện (`IoT & Domain Events Simulator`):* Tự động phát hiện bất thường (xe cạn pin, cổng sạc mất tín hiệu) và đẩy vào hệ thống.
  - *Hệ thống Cơ sở dữ liệu (`Database System`):* Lưu trữ chu trình trạng thái sự cố và timeline sự kiện.
- **Mô tả ngắn gọn:** Tiếp nhận, phân loại mức độ nghiêm trọng, gộp trùng tự động và theo dõi chu trình xử lý sự cố vận hành: `NEW → ACKNOWLEDGED → INVESTIGATING → RESOLVED → CLOSED`.
- **Tiền điều kiện:** Operator đã đăng nhập vào Dashboard vận hành.
- **Hậu điều kiện:** Sự cố được ghi nhận, xử lý và đóng; toàn bộ tiến trình được lưu vào nhật ký kiểm toán bất biến.
- **Luồng sự kiện chính:**
  1. Hệ thống tiếp nhận sự cố tự động từ cảm biến IoT hoặc do Operator ghi nhận thủ công.
  2. Hệ thống kiểm tra gộp trùng tự động (`NIFR-P4-01`): Nếu sự cố trên cùng tài nguyên chưa đóng, cập nhật tăng số lần xuất hiện thay vì tạo mới.
  3. Hệ thống phân loại mức độ nghiêm trọng (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`).
  4. Operator tiếp nhận sự cố, chuyển trạng thái sang `ACKNOWLEDGED`.
  5. Hệ thống kích hoạt kiểm tra chẩn đoán phần mềm, chuyển sang `INVESTIGATING`.
  6. Sau khi sự cố phần mềm được khắc phục (ví dụ khôi phục cổng sạc), trạng thái chuyển sang `RESOLVED`.
  7. Xác nhận hoàn tất, Operator đóng sự cố sang `CLOSED`.

### 3.4.3. Kịch bản chi tiết: UC-P4-05 — Thiết lập và Chạy mô phỏng giả định What-if (Run What-if Simulation)
- **Mã Use Case:** `UC-P4-05`
- **Tác nhân chính (Primary Actor):** Điều hành viên (`Operator`).
- **Tác nhân phụ / Hệ thống hỗ trợ (Secondary Actors):**
  - *Động cơ Mô phỏng Rời rạc (`Discrete-Time Simulation Engine`):* Chạy tiến trình mô phỏng trên không gian bộ nhớ giả định.
  - *Hệ thống Cơ sở dữ liệu (`Database System`):* Khóa ghi (Read-Only) để đảm bảo không làm biến đổi dữ liệu vận hành thật.
- **Mô tả ngắn gọn:** Operator chọn kịch bản giả định căng thẳng (ga Metro giờ cao điểm, trạm sạc ngừng hoạt động...), hệ thống chụp Snapshot bất biến và chạy mô phỏng dự báo tác động.
- **Tiền điều kiện:** Operator có quyền chạy mô phỏng; hệ thống vận hành đang hoạt động ổn định.
- **Hậu điều kiện:** Tạo bản ghi kết quả mô phỏng; dự báo các chỉ số KPI; trạng thái dữ liệu vận hành thật được bảo toàn bất biến 100% (`S_operational_after ≡ S_operational_before`).
- **Luồng sự kiện chính:**
  1. Operator mở không gian làm việc mô phỏng (Simulation Workspace).
  2. Chọn 1 trong 5 kịch bản chuẩn: (1) Metro giờ cao điểm, (2) Hub đầy chỗ đỗ, (3) Nhu cầu sạc tăng vọt, (4) Hàng loạt cổng sạc hỏng, (5) Xe tập trung lệch.
  3. Thiết lập các tham số thời gian mô phỏng (ví dụ: 120 phút tới, bước nhảy 5 phút).
  4. Hệ thống chụp bản chụp Snapshot dữ liệu hiện tại, tính mã băm SHA-256.
  5. Động cơ mô phỏng nạp Snapshot vào không gian bộ nhớ giả định độc lập.
  6. Động cơ tính toán diễn tiến qua từng bước thời gian: dòng xe ra/vào, khả năng đáp ứng của trạm sạc và điểm nghẽn.
  7. Hệ thống xuất ra bảng so sánh Baseline vs Scenario và khuyến nghị điều phối.

---

# PHẦN 4: YÊU CẦU PHI CHỨC NĂNG TOÀN HỆ THỐNG (GENERAL NON-FUNCTIONAL REQUIREMENTS — GROUP WORK)

## 4.1. Hiệu năng và độ trễ phản hồi (Performance & Latency)
- **NFR-SYS-01 (Thời gian đáp ứng truy vấn gần thời gian thực):** Mọi API tra cứu trạng thái Hub, danh mục phương tiện, chỗ đỗ và cổng sạc khả dụng có thời gian phản hồi trung bình ≤ 500 ms ở mức tải MVP (hỗ trợ tối thiểu 50 người dùng đồng thời trên 10 Mobility Hub).
- **NFR-SYS-02 (Tốc độ tính toán thuật toán lập lịch sạc):** Thuật toán sắp xếp Hàng đợi ưu tiên động đa tầng (`NIFR-CHG-01`) thực thi trong thời gian ≤ 100 ms cho quy mô tối đa 100 phương tiện trong hàng đợi tại một Hub, bảo đảm tính tất định và không làm nghẽn API.

## 4.2. Tính nhất quán giao dịch và chống xung đột (ACID & Concurrency Control)
- **NFR-SYS-03 (Chống xung đột đặt chỗ đồng thời - Anti Double-Allocation):** Khi có nhiều sinh viên cùng bấm đặt một xe hoặc chỗ đỗ trong cùng khoảng thời gian microsecond, hệ thống sử dụng khóa dòng CSDL (`SELECT ... FOR UPDATE` hoặc Serializable Isolation) để bảo đảm chính xác 1 yêu cầu thành công, các yêu cầu còn lại nhận lỗi xung đột `409 Conflict`.
- **NFR-SYS-04 (Nguyên tử hóa giao dịch ghép cặp Chỗ đỗ & Cổng sạc):** Nghiệp vụ đặt lịch sạc xe cá nhân (`UC-CHG-02`) tác động đồng thời lên bảng chỗ đỗ và cổng sạc được gói trong 1 Transaction duy nhất theo thứ tự khóa cố định: `Parking Space` → `Charging Point` để ngăn ngừa hoàn toàn Deadlock. Nếu một tài nguyên thất bại, toàn bộ giao dịch được Rollback ngay lập tức.

## 4.3. Tính cô lập trạng thái mô phỏng (Simulation State Isolation)
- **NFR-SYS-05 (Bảo đảm tính cô lập 100% của Mô phỏng What-if):** Không gian chạy mô phỏng What-if độc lập hoàn toàn với CSDL vận hành. Trạng thái cơ sở dữ liệu vận hành sau khi thực thi mô phỏng hoàn toàn đồng nhất với trước khi mô phỏng (`S_operational_after ≡ S_operational_before`).

## 4.4. Tính module hóa và khả năng bảo trì (Maintainability & Modularity)
- **NFR-SYS-06 (Kiến trúc Modular Monolith chuẩn hóa):** Mã nguồn backend (Python FastAPI) và frontend (React + TypeScript) được phân tách thành các thư mục domain riêng biệt (`mobility/`, `reservation/`, `charging/`, `operations/`, `simulation/`, `shared/`), giao tiếp qua Service Interface / Adapter chuẩn hóa.

## 4.5. Tính khả dụng và an toàn thao tác (Usability & Safety)
- **NFR-SYS-07 (Phân định giao diện trực quan theo vai trò):** Sinh viên tối ưu trên thiết bị di động (tìm xe, mã nhận xe to rõ, theo dõi pin/thời gian chờ); Operator tối ưu trên màn hình máy tính (Dashboard tổng quan, cảnh báo màu sắc theo mức độ nghiêm trọng, sơ đồ trạm trực quan).
- **NFR-SYS-08 (Nhật ký kiểm toán bất biến - Append-only Audit Trail):** Mọi thao tác làm thay đổi dữ liệu vận hành (bảo trì xe, duyệt điều chuyển, đóng sự cố, can thiệp ưu tiên sạc) phải được ghi vào bảng kiểm toán (`audit_logs`) với thông tin: Thời điểm, Mã nhân viên, Hành động, Giá trị trước và sau khi đổi; bản ghi chỉ được phép thêm (`Append-only`), không thể sửa hoặc xóa.

---

# PHẦN 5: MA TRẬN TRUY VẾT YÊU CẦU (TRACEABILITY MATRIX)

| Yêu cầu đề bài (Assignment Topic) | Phân hệ chủ trì | Mã Yêu cầu chức năng | Ca sử dụng tương ứng (Use Cases) | Tiêu chí nghiệm thu (Acceptance Criteria) |
|---|---|---|---|---|
| **Mô hình hóa các Mobility Hub, xe, chỗ đỗ, cổng sạc tại ĐHQG-HCM** | Phân hệ 1 | FR-P1-01, FR-P1-02, FR-P1-04 | UC-P1-01, UC-P1-03 | Hiển thị đầy đủ danh mục Hub, chỗ đỗ, sức chứa và vị trí địa lý. |
| **Cập nhật trạng thái xe, pin, chỗ đỗ, trạm sạc gần thời gian thực** | Phân hệ 1, 3 | FR-P1-03, FR-P3-01 | UC-P1-02, UC-P3-01 | Telemetry hiển thị pin %, trạng thái vận hành; có cờ cảnh báo pin yếu ≤ 25%. |
| **Sinh viên tìm xe/Hub, xem pin, đặt xe, nhận (pickup) và trả (return) xe** | Phân hệ 1, 2 | FR-P1-05, FR-P2-01 → FR-P2-05, NIFR-P2-01 | UC-P1-04, UC-P2-01 → UC-P2-05 | Lọc xe khả dụng (>25% pin); đặt xe có hạn 15 phút; nhận/trả xe cập nhật trạng thái chuẩn xác. |
| **Sinh viên đặt chỗ đỗ trước & lên lịch sạc cho xe điện cá nhân** | Phân hệ 2, 3 | FR-P2-06, FR-P3-03 | UC-P2-06, UC-CHG-02 | Giao dịch nguyên tử: đặt thành công cả chỗ đỗ và cổng sạc trong khung giờ; từ chối nếu trùng lịch. |
| **Giám sát mạng lưới, nhận diện Hub quá tải ≥ 80%, xử lý sự cố** | Phân hệ 1, 4 | FR-P1-02, NIFR-P1-01, FR-P4-01, FR-P4-02, NIFR-P4-01 | UC-P1-05, UC-P4-01, UC-P4-02 | Dashboard cảnh báo quá tải ≥ 80%; chu trình quản lý sự cố đầy đủ từ NEW đến CLOSED. |
| **Điều phối phương tiện giữa các Hub (Redistribution)** | Phân hệ 4 | FR-P4-03, FR-P4-04 | UC-P4-03, UC-P4-04 | Tự động tính toán số xe cần chuyển giữa Hub thừa và Hub thiếu; Supervisor phê duyệt kế hoạch. |
| **Lập lịch sạc thông minh: ưu tiên pin thấp, xe có lịch đặt, giảm chờ đợi** | Phân hệ 3 | FR-P3-02, FR-P3-06, FR-P3-07, NIFR-CHG-01 → 05 | UC-CHG-01, UC-CHG-03, UC-CHG-04 | Hàng đợi ưu tiên động 4 tầng; chống đói sau 45 phút; tự sạc khi trả xe pin yếu ≤ 25%; tự động Failover. |
| **Mô phỏng kịch bản giả định What-if (Ga Metro giờ cao điểm, hỏng sạc...)** | Phân hệ 4 | FR-P4-05, FR-P4-06, NIFR-P4-02 | UC-P4-05, UC-P4-06 | Chạy 5 kịch bản giả định trên Snapshot bất biến; so sánh Baseline vs Scenario; không đổi dữ liệu thật. |

---

### KẾ HOẠCH NỐI TIẾP CHO CÁC SUBMISSION TIẾP THEO:
- **Submission #2 (UI Mockup, Sequence & Activity Diagrams):** Xây dựng sơ đồ tuần tự và sơ đồ hoạt động cho từng Use Case chi tiết của 4 phân hệ cùng thiết kế giao diện Figma/Vite hoàn chỉnh.
- **Submission #3 (Class Diagram & Architecture Design):** Đặc tả chi tiết Class Diagram, toàn bộ thuộc tính và phương thức (methods) của các thực thể, cùng Deployment View và Development View.
- **Submission #Final:** Tích hợp thành 1 file PDF duy nhất, kịch bản demo chạy thực tế (Screen Sequence) và Bản tuyên bố sử dụng Generative AI minh bạch.
