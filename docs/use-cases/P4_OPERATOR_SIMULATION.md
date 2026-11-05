# SMART E-MOBILITY HUB

## P4 - OPERATIONS & WHAT-IF SIMULATION

**ĐẶC TẢ YÊU CẦU, USE CASE VÀ THIẾT KẾ CHI TIẾT**



> **Phiên bản:** 1.0 - Bản đặc tả đề xuất cho BTL  
> **Ngày:** 05/11/2026  
> **Nguồn chuyển đổi:** `P4_Operator_Simulation_Specification_v1.0(1).docx`



> **Ghi chú chuyển đổi:** Nội dung, mã định danh, bảng và cấu trúc mục được lấy từ tài liệu Word. Các sơ đồ/mockup được xuất thành ảnh trong thư mục `P4_Operator_Simulation_Specification_v1.0_assets/` và liên kết bằng đường dẫn tương đối. Header/footer lặp lại, số trang vật lý và định dạng dàn trang Word không được chuyển thành nội dung Markdown.



![Sơ đồ hoặc hình minh họa P4](../architecture/P4_concept_banner.png)

# THÔNG TIN TÀI LIỆU

| **Mục** | **Nội dung** |
| --- | --- |
| Tên tài liệu | P4 - Operations & What-if Simulation: Requirement Specification and Detailed Design |
| Phân hệ | P4 - Operator & Simulation |
| Phiên bản | 1.0 - Bản đặc tả đề xuất cho BTL |
| Phạm vi submission | Tổng hợp #1 Requirements, #2 Diagrams & UI, #3 Design, định hướng #Final |
| Tài liệu đầu vào | Đề BTL Software Engineering HK261; P1_MOBILITY_HUB_VEHICLE_v2.1; đặc tả P3 Charging v2 |
| Trạng thái | Bản làm việc để nhóm rà soát và thống nhất các điểm tích hợp P1/P2/P3 |

## LỊCH SỬ PHIÊN BẢN

| **Phiên bản** | **Ngày** | **Nội dung** | **Người thực hiện** |
| --- | --- | --- | --- |
| 1.0 | 05/11/2026 | Tạo đặc tả P4, use cases, diagrams, UI mockups, architecture và class/method design. | Võ Lưu Thiên Phú |

# MỤC LỤC

1. Tổng quan và phạm vi phân hệ P4

2. Tác nhân hệ thống

3. Tổng quan Use Case P4

4. Yêu cầu chức năng

5. Yêu cầu phi chức năng

6. Quy tắc nghiệp vụ và mô hình trạng thái

7. Đặc tả chi tiết Use Case (Cockburn Full-Dress)

8. Sequence Diagrams

9. Activity Diagrams

10. State-chart Diagrams

11. Thiết kế giao diện (UI Mockups)

12. Kiến trúc và tích hợp hệ thống

13. Class Diagram và mô tả Class/Method

14. Mô hình dữ liệu logic

15. Ma trận truy vết và kiểm thử

16. Giả định, rủi ro và vấn đề cần thống nhất

17. Hướng dẫn hoàn thiện các Submission

18. Tài liệu tham chiếu và khai báo sử dụng AI

> **Lưu ý về tính nhất quán**<br>P4 sở hữu dữ liệu nghiệp vụ của Incident, Redistribution Plan, Simulation Scenario/Run/Result và Audit Log. P4 không sở hữu trạng thái gốc của Hub/Vehicle/Parking Space (P1), Reservation/Trip (P2), Charging Point/Charging Session/Priority Queue (P3). Các thay đổi tài nguyên phải được xác nhận bởi phân hệ sở hữu dữ liệu.

# 1. TỔNG QUAN VÀ PHẠM VI PHÂN HỆ P4

## 1.1. Bối cảnh dự án

Smart E-Mobility Hub là hệ thống điều phối mạng lưới phương tiện điện trong Khu đô thị ĐHQG-HCM. Mạng lưới gồm nhiều Mobility Hub đặt tại ga Metro, ký túc xá, khuôn viên trường và khu dịch vụ. Mỗi Hub có phương tiện điện, chỗ đỗ và cổng sạc; dữ liệu trạng thái được cập nhật gần thời gian thực bằng cảm biến hoặc dữ liệu mô phỏng.

Ở góc độ vận hành, hệ thống cần một phân hệ có thể tổng hợp trạng thái toàn mạng, nhận diện Hub có nguy cơ quá tải, theo dõi sự cố phương tiện/hạ tầng, phân tích mất cân bằng phương tiện và hỗ trợ người vận hành thử nghiệm các kịch bản trước khi đưa ra quyết định thực tế.

## 1.2. Mục tiêu của P4

- Cung cấp Network Operations Dashboard thể hiện tình trạng vận hành của toàn bộ Mobility Hub theo một góc nhìn thống nhất.

- Phát hiện, phân loại, phân công và theo dõi các Operational Incident ảnh hưởng tới chất lượng dịch vụ hoặc an toàn vận hành.

- Phân tích cung - cầu phương tiện giữa các Hub, đề xuất kế hoạch Redistribution có xét đến nguồn xe, nhu cầu, sức chứa đích và ràng buộc vận hành.

- Cho phép Operator xây dựng và chạy What-if Simulation trên bản chụp dữ liệu, so sánh kết quả với baseline và xem khuyến nghị trước khi quyết định.

- Lưu vết các hành động vận hành quan trọng để truy xuất trách nhiệm, thời điểm và lý do ra quyết định.

## 1.3. Phạm vi và ranh giới nghiệp vụ

| **Nghiệp vụ** | **P4 phụ trách** | **Phân hệ sở hữu dữ liệu / trách nhiệm** |
| --- | --- | --- |
| Network Overview | Tổng hợp, tính chỉ số vận hành, hiển thị cảnh báo toàn mạng. | P1 cung cấp Hub/Vehicle/Parking/Capacity; P2 cung cấp booking/return signals; P3 cung cấp charger/session/queue. |
| Operational Incident | Tạo/nhận incident, phân loại mức độ, phân công, theo dõi xử lý, đóng incident và audit. | P1/P2/P3 cập nhật trạng thái tài nguyên và phát sự kiện thuộc phạm vi của mình. |
| Redistribution | Phân tích mất cân bằng, tạo đề xuất, lập kế hoạch, phê duyệt và theo dõi nhiệm vụ điều chuyển. | P1 xác nhận danh sách xe/chỗ đỗ và ghi nhận vị trí/trạng thái tài nguyên khi nhóm thống nhất API tích hợp. |
| What-if Simulation | Cấu hình kịch bản, chụp snapshot, chạy mô phỏng, tính tác động và khuyến nghị. | P4 chỉ đọc snapshot từ P1/P2/P3; không ghi ngược trạng thái giả định vào hệ thống vận hành. |
| Charging session / Smart Queue | Không thực hiện lập lịch sạc, không tự gán cổng sạc, không thay đổi thứ tự queue. | P3 Charging. |
| Reservation / Pickup / Return | Không tạo/hủy reservation, không xử lý pickup/return. | P2 Reservation & Student. |
| Hub/Vehicle/Parking master data | Không tạo/sửa dữ liệu gốc và không tự chuyển trạng thái bảo trì. | P1 Mobility Hub & Vehicle. |

## 1.4. Phạm vi MVP đề xuất

MVP tập trung vào dữ liệu mẫu hoặc dữ liệu mô phỏng, không yêu cầu tích hợp phần cứng IoT thực tế. Các màn hình cần chứng minh được dashboard, incident workflow, redistribution recommendation/approval và một kịch bản What-if chạy được. Dữ liệu có thể hard-code hoặc lưu trong cơ sở dữ liệu tùy kiến trúc của nhóm; điều quan trọng là luồng nghiệp vụ và tính cô lập của simulation được minh họa rõ.

## 1.5. Thuật ngữ và chỉ số

| **Thuật ngữ** | **Định nghĩa dùng trong P4** |
| --- | --- |
| Network Overview | Màn hình tổng hợp nhiều Hub và tình trạng vận hành toàn mạng. |
| Effective Utilization | Tỷ lệ sử dụng hiệu dụng của Hub = (Occupied + Reserved) / Usable Capacity × 100% theo P1. |
| Capacity Warning | Cờ cảnh báo của P1 khi Effective Utilization ≥ 80%; P4 tiêu thụ và hiển thị lại. |
| Low Battery | Phương tiện có Battery ≤ 25% theo ngưỡng thống nhất của P1/P3. |
| Operational Incident | Bản ghi theo dõi sự kiện bất thường ảnh hưởng dịch vụ/tài nguyên; không thay thế trạng thái tài nguyên. |
| Redistribution | Điều chuyển phương tiện giữa hai hoặc nhiều Hub để giảm thiếu hụt/dư thừa. |
| Snapshot | Bản chụp dữ liệu vận hành tại một thời điểm, dùng làm đầu vào bất biến cho một lần mô phỏng. |
| Baseline | Kết quả dự kiến nếu không áp dụng sự kiện giả định; dùng để so sánh với Scenario. |
| What-if Scenario | Tập tham số giả định về nhu cầu, sự cố hoặc biến động tài nguyên trong khoảng thời gian mô phỏng. |

# 2. TÁC NHÂN HỆ THỐNG (ACTORS)

## 2.1. Primary Actor

| **Actor** | **Vai trò** | **Tương tác** |
| --- | --- | --- |
| Operator (Người vận hành) | Theo dõi mạng lưới, xử lý cảnh báo/sự cố, xem khuyến nghị điều phối, phê duyệt kế hoạch và chạy mô phỏng. | UC-P4-01 đến UC-P4-06. |

## 2.2. Secondary Actors / External Systems

| **Actor / System** | **Vai trò trong P4** | **Tương tác** |
| --- | --- | --- |
| P1 - Mobility Hub & Vehicle | Nguồn dữ liệu Hub, Vehicle, Parking Space, trạng thái và capacity metrics. | P4 đọc Hub overview, capacity, vehicle inventory; phối hợp xác nhận các thay đổi vị trí/trạng thái khi điều chuyển. |
| P2 - Reservation & Student | Nguồn tín hiệu reservation, pickup/return và nhu cầu sử dụng sắp tới. | P4 đọc hoặc nhận event để đánh giá demand forecast, incident tác động tới chuyến thuê. |
| P3 - Charging | Nguồn tình trạng charging point, charging session, queue, fault và smart schedule. | P4 đọc số liệu sạc; nhận fault/event; gửi khuyến nghị điều chỉnh tới P3 nếu cần. |
| IoT / Data Simulator | Sinh dữ liệu hoặc sự kiện thiết bị: xe lỗi, cổng sạc lỗi, pin, biến động nhu cầu. | Gửi event đến Event Gateway; P4 không phụ thuộc vào phần cứng vật lý. |
| Database System | Lưu Incident, IncidentEvent, RedistributionPlan, TransferItem, Scenario, Run, Result, AuditLog. | P4 đọc/ghi dữ liệu do P4 sở hữu. |
| Notification Service | Phân phối cảnh báo đến Operator hoặc nhóm vận hành. | Nhận thông báo incident mới, severity escalation, plan cần phê duyệt. |

## 2.3. Phân quyền

- Operator: xem dashboard; xem/lọc incident; tạo incident thủ công; acknowledge, assign, investigate, mitigate, resolve, close; tạo và phê duyệt plan theo quyền; chạy và xem simulation.

- Operator có quyền phê duyệt (Operations Supervisor): approve/cancel redistribution plan; thay đổi ngưỡng vận hành cấu hình; xem audit log đầy đủ.

- External modules (P1/P2/P3/IoT): chỉ truy cập API hoặc event contract được cấp; không đăng nhập UI Operator và không sử dụng quyền của Operator.

- MVP có thể dùng một role Operator duy nhất, nhưng thiết kế vẫn tách quyền `operations:read`, `incident:write`, `redistribution:approve`, `simulation:run`, `audit:read` để có thể mở rộng.

# 3. SƠ ĐỒ USE CASE TỔNG QUAN

![Hình 3.1 - Use-case diagram tổng quan phân hệ P4.](../diagrams/use-case/P4_overview_use_case.png)

*Hình 3.1 - Use-case diagram tổng quan phân hệ P4.*

## 3.1. Danh sách Use Case cấp User Goal

| **Mã UC** | **Tên Use Case** | **Actor chính** | **Mục tiêu** | **Loại luồng** |
| --- | --- | --- | --- | --- |
| UC-P4-01 | Monitor Network Operations Overview | Operator | Quan sát trạng thái toàn mạng, chỉ số và cảnh báo. | Read-only |
| UC-P4-02 | Manage Operational Incident | Operator; IoT/P1/P2/P3 là nguồn sự kiện | Theo dõi và điều phối xử lý sự cố vận hành. | Read / Write |
| UC-P4-03 | Generate Vehicle Redistribution Plan | Operator | Phân tích cung - cầu và sinh phương án điều chuyển. | Read / Generate |
| UC-P4-04 | Approve and Track Redistribution | Operator / Supervisor | Phê duyệt, giao nhiệm vụ, cập nhật tiến độ điều chuyển. | Write / Workflow |
| UC-P4-05 | Configure and Run What-if Simulation | Operator | Thiết lập kịch bản và chạy mô phỏng cô lập. | Read / Compute |
| UC-P4-06 | Review Simulation Results and Decide | Operator | So sánh kết quả, xem khuyến nghị, lưu quyết định. | Read / Write decision |

## 3.2. Quy ước sơ đồ

| **Ký hiệu** | **Ý nghĩa** |
| --- | --- |
| Hình người / hộp actor | Vai trò người dùng hoặc hệ thống bên ngoài. |
| Oval xanh | Use Case chính hoặc xử lý truy vấn/tính toán. |
| Oval cam | Use Case có thao tác cập nhật workflow hoặc phê duyệt. |
| Đường liền | Association giữa actor và Use Case. |
| Đường đứt <<include>> | Xử lý luôn được gọi trong use case gốc. |
| Đường đứt <<extend>> | Luồng mở rộng chỉ xảy ra khi điều kiện được thỏa mãn. |

## 3.3. Sơ đồ Use Case chi tiết và quan hệ include / extend

![Hình 02.1 - Use-case diagram: Monitor Network Operations Overview.](../diagrams/use-case/P4_UC01_monitor_network_overview.png)

*Hình 02.1 - Use-case diagram: Monitor Network Operations Overview.*

![Hình 03.1 - Use-case diagram: Manage Operational Incident.](../diagrams/use-case/P4_UC02_manage_operational_incident.png)

*Hình 03.1 - Use-case diagram: Manage Operational Incident.*

![Hình 04.1 - Use-case diagram: Generate Vehicle Redistribution Plan.](../diagrams/use-case/P4_UC03_generate_redistribution_plan.png)

*Hình 04.1 - Use-case diagram: Generate Vehicle Redistribution Plan.*

![Hình 05.1 - Use-case diagram: Approve and Track Redistribution.](../diagrams/use-case/P4_UC04_approve_track_redistribution.png)

*Hình 05.1 - Use-case diagram: Approve and Track Redistribution.*

![Hình 06.1 - Use-case diagram: Configure and Run What-if Simulation.](../diagrams/use-case/P4_UC05_configure_run_simulation.png)

*Hình 06.1 - Use-case diagram: Configure and Run What-if Simulation.*

![Hình 07.1 - Use-case diagram: Review Simulation Results and Decide.](../diagrams/use-case/P4_UC06_review_simulation_decide.png)

*Hình 07.1 - Use-case diagram: Review Simulation Results and Decide.*

# 4. YÊU CẦU CHỨC NĂNG (FUNCTIONAL REQUIREMENTS)

## 4.1. Interactive Functional Requirements

| **Mã FR** | **Nhóm** | **Mô tả yêu cầu** | **UC liên quan** |
| --- | --- | --- | --- |
| FR-OPS-01 | Network overview | Cho phép Operator xem tổng quan toàn mạng: tổng Hub Active/Inactive, tổng phương tiện theo trạng thái, tổng chỗ đỗ, tổng cổng sạc theo trạng thái, phiên sạc đang hoạt động và số incident đang mở. | UC-P4-01 |
| FR-OPS-02 | Hub operational detail | Cho phép chọn một Hub để xem chi tiết capacity metrics, số xe Available/Reserved/In Use/Charging/Maintenance, chỗ đỗ và charging-point status. | UC-P4-01 |
| FR-OPS-03 | Filter and refresh | Cho phép lọc dashboard theo Hub/zone/status/severity và cập nhật dữ liệu gần thời gian thực; hiển thị thời điểm cập nhật gần nhất. | UC-P4-01 |
| FR-OPS-04 | Operational alerts | Hiển thị/cảnh báo Hub có Capacity Warning, Hub gần đầy, xe pin thấp, xe/hạ tầng lỗi và sự kiện ảnh hưởng dịch vụ. | UC-P4-01, 02 |
| FR-OPS-05 | Incident intake | Cho phép tạo incident thủ công hoặc tiếp nhận sự kiện từ P1/P2/P3/IoT; lưu nguồn, thời gian, Hub, resource reference và mô tả. | UC-P4-02 |
| FR-OPS-06 | Incident classification | Tự động hoặc cho phép Operator xác nhận incident type, severity, impact scope và mức độ ưu tiên. | UC-P4-02 |
| FR-OPS-07 | Incident workflow | Cho phép acknowledge, assign owner, cập nhật ghi chú, mitigation, resolve, close hoặc reopen incident theo state transition hợp lệ. | UC-P4-02 |
| FR-OPS-08 | Incident history | Hiển thị timeline sự kiện, người phụ trách, thời điểm, hành động đã thực hiện và bằng chứng xử lý. | UC-P4-02 |
| FR-OPS-09 | Imbalance analysis | Phân tích chênh lệch giữa số xe sẵn sàng và nhu cầu dự kiến ở từng Hub; nhận diện nguồn dư và Hub thiếu phương tiện. | UC-P4-03 |
| FR-OPS-10 | Redistribution recommendation | Sinh và xếp hạng phương án điều chuyển theo số xe có thể chuyển, sức chứa Hub đích, nhu cầu dự kiến, ưu tiên dịch vụ và thời gian điều chuyển ước lượng. | UC-P4-03 |
| FR-OPS-11 | Plan editing and approval | Cho phép Operator chỉnh số lượng xe/Hub nguồn/đích, ghi lý do, gửi phê duyệt; Supervisor approve/reject/cancel theo quyền. | UC-P4-04 |
| FR-OPS-12 | Dispatch tracking | Cho phép ghi nhận nhiệm vụ điều chuyển, người phụ trách, thời điểm xuất phát, tiến độ, xác nhận đến Hub đích và lý do thất bại. | UC-P4-04 |
| FR-OPS-13 | Scenario configuration | Cho phép chọn template What-if và thiết lập Hub, thời điểm, thời lượng, mức tăng nhu cầu, số lượng xe/cổng sạc lỗi hoặc biến động phân bố. | UC-P4-05 |
| FR-OPS-14 | Simulation execution | Cho phép chạy mô phỏng trên snapshot bất biến, hiển thị trạng thái run và không cập nhật dữ liệu vận hành thật. | UC-P4-05 |
| FR-OPS-15 | Result comparison | So sánh baseline và scenario theo Hub/whole network, gồm unmet demand, utilization, available vehicles, charger availability, queue/wait indicators và số lượng điều chuyển cần thiết. | UC-P4-06 |
| FR-OPS-16 | Recommendations and decision | Hiển thị khuyến nghị có lý do, tác động dự kiến và mức ưu tiên; cho phép lưu quyết định hoặc chuyển khuyến nghị điều chuyển thành bản nháp plan. | UC-P4-06 |
| FR-OPS-17 | Audit and export | Cho phép tra cứu lịch sử thao tác và xuất báo cáo dashboard/incident/plan/simulation result theo khoảng thời gian. | UC-P4-02, 04, 06 |

## 4.2. Non-interactive Functional Requirements (Bonus)

| **Mã** | **Tên** | **Quy tắc xử lý tự động** | **FR liên quan** |
| --- | --- | --- | --- |
| NIFR-OPS-01 | Near-real-time aggregation | Khi nhận event hoặc đến chu kỳ refresh, hệ thống đồng bộ dữ liệu từ P1/P2/P3, cập nhật Operational Snapshot và các chỉ số dashboard. Không thay thế dữ liệu gốc do module nguồn sở hữu. | FR-OPS-01..04 |
| NIFR-OPS-02 | Incident deduplication | Các event cùng loại, cùng resource và cùng khoảng thời gian khi incident chưa đóng được gộp vào một Incident; event mới được append vào IncidentEvent. | FR-OPS-05..08 |
| NIFR-OPS-03 | Automatic severity escalation | Khi impact tăng (nhiều tài nguyên bị ảnh hưởng, Hub ngừng phục vụ, chuyến sắp khởi hành bị đe dọa), severity được tính lại và cảnh báo owner. | FR-OPS-06..08 |
| NIFR-OPS-04 | Redistribution feasibility guard | Chỉ đề xuất xe đủ điều kiện từ Hub nguồn; kiểm tra sức chứa còn lại Hub đích, Hub Active, số lượng xe dự phòng tối thiểu và không có xung đột resource. | FR-OPS-09..12 |
| NIFR-OPS-05 | Simulation isolation | Mỗi run lấy snapshot bất biến và clone sang hypothetical workspace. Mọi event giả định chỉ tác động lên bản sao; trạng thái vận hành thật trước và sau run phải tương đương. | FR-OPS-13..16 |
| NIFR-OPS-06 | Deterministic simulation | Với cùng snapshot version, scenario parameters và engine version, kết quả mô phỏng phải lặp lại được; lưu lại nguồn dữ liệu, tham số và phiên bản thuật toán. | FR-OPS-14..16 |
| NIFR-OPS-07 | Recommendation explainability | Mỗi khuyến nghị phải kèm lý do, nguồn chỉ số, ràng buộc đã kiểm tra và tác động dự kiến; không hiển thị khuyến nghị như một lệnh đã thi hành. | FR-OPS-10, 16 |
| NIFR-OPS-08 | Audit on critical changes | Các hành động acknowledge/assign/resolve/close incident, approve/dispatch/cancel plan và save simulation decision phải được ghi audit. | FR-OPS-07, 11, 12, 16, 17 |

# 5. YÊU CẦU PHI CHỨC NĂNG (NON-FUNCTIONAL REQUIREMENTS)

## 5.1. NFR chung áp dụng cho P4

| **Mã** | **Thuộc tính** | **Tiêu chí chấp nhận** |
| --- | --- | --- |
| NFR-OPS-01 | Performance | Dashboard overview trả kết quả trong ≤ 2 giây ở quy mô MVP (10 Hub, 1.000 xe, 50 người dùng đồng thời) khi dữ liệu nguồn sẵn sàng; truy vấn chi tiết Hub ≤ 2 giây. |
| NFR-OPS-02 | Freshness | Dashboard hiển thị timestamp dữ liệu; mục tiêu cập nhật ≤ 5 giây khi dùng simulator/event stream, hoặc ghi rõ stale-data khi nguồn chậm. |
| NFR-OPS-03 | Availability / fault tolerance | Lỗi một nguồn P1/P2/P3 không làm sập toàn bộ dashboard; hiển thị phần dữ liệu chưa cập nhật và trạng thái nguồn lỗi. |
| NFR-OPS-04 | Security / authorization | Chỉ Operator đã xác thực mới truy cập P4; thao tác phê duyệt/đóng incident cần kiểm tra quyền server-side. |
| NFR-OPS-05 | Auditability | Lưu actor, action, entity, timestamp, reason và before/after values cho thao tác thay đổi có ý nghĩa vận hành. |
| NFR-OPS-06 | Usability | Dashboard dùng màu và nhãn nhất quán Normal/Warning/Critical; mọi chỉ số có đơn vị, thời điểm và định nghĩa. |
| NFR-OPS-07 | Maintainability | P4 phân tách Dashboard, Incident, Redistribution, Simulation và Integration Adapter; giao tiếp qua service/data contract chuẩn hóa. |
| NFR-OPS-08 | Data consistency | Không ghi đè trực tiếp resource state của P1/P2/P3; cập nhật có idempotency key hoặc expected version khi API nguồn hỗ trợ. |
| NFR-OPS-09 | Scalability | Có thể tăng số Hub, xe, event và lịch sử simulation bằng phân trang, lọc server-side, snapshot và xử lý theo batch. |
| NFR-OPS-10 | Explainability | Khuyến nghị điều phối và kết quả simulation phải chỉ rõ dữ liệu đầu vào, quy tắc/giả định, công thức và giới hạn dự báo. |

## 5.2. NFR chuyên biệt cho Simulation

| **Mã** | **Yêu cầu** | **Tiêu chí** |
| --- | --- | --- |
| NFR-SIM-01 | Isolation | S_operational_after ≡ S_operational_before. Kiểm thử bằng hash/version các bản ghi nguồn trước và sau khi chạy simulation. |
| NFR-SIM-02 | Repeatability | Cùng snapshot + tham số + engine version tạo cùng kết quả KPI và cùng thứ tự recommendation. |
| NFR-SIM-03 | Execution time | Với MVP 10 Hub / 1.000 xe / horizon 120 phút / bước 1 phút, một run hoàn tất trong ≤ 5 giây mục tiêu; ghi nhận thực tế nếu vượt. |
| NFR-SIM-04 | Traceability | Mỗi run lưu snapshotId, capturedAt, sourceVersions, scenario parameters, engineVersion, startedAt, completedAt và error log. |
| NFR-SIM-05 | Safe cancellation | Chỉ hủy run khi chưa hoàn tất; hủy không để lại thay đổi trên dữ liệu vận hành và phải lưu trạng thái Cancelled. |

# 6. QUY TẮC NGHIỆP VỤ (BUSINESS RULES)

| **Mã BR** | **Tên quy tắc** | **Nội dung** |
| --- | --- | --- |
| BR-OPS-01 | Nguồn dữ liệu có thẩm quyền | P1 là nguồn chuẩn của Hub/Vehicle/Parking/Capacity; P2 là nguồn chuẩn Reservation/Trip; P3 là nguồn chuẩn Charging Point/Session/Queue. P4 chỉ tổng hợp và điều phối. |
| BR-OPS-02 | Capacity warning | Khi P1 trả capacity_warning = true hoặc Effective Utilization ≥ 80%, P4 phải hiển thị cảnh báo Hub. Không tự tính khác quy tắc P1 nếu thiếu dữ liệu. |
| BR-OPS-03 | Hub unavailable | Hub Inactive hoặc không có usable capacity không được chọn làm Hub đích điều chuyển; phải cảnh báo hoặc loại khỏi recommendation. |
| BR-OPS-04 | Incident deduplication | Incident chưa Closed có cùng resourceRef + incidentType + cùng phạm vi sự cố sẽ được cập nhật timeline thay vì tạo bản ghi trùng. |
| BR-OPS-05 | Incident state guard | Chỉ cho phép New→Acknowledged→Investigating→Mitigated/Resolved→Closed; Resolved có thể Reopen nếu sự cố tái diễn. |
| BR-OPS-06 | Vehicle eligible for redistribution | MVP chỉ đưa xe có Status = Available, pin hợp lệ và Battery > 25% vào danh sách xe điều chuyển; loại Reserved, In Use, Charging, Maintenance. |
| BR-OPS-07 | Source reserve | Hub nguồn phải giữ lại số xe dự phòng tối thiểu (minReserve) hoặc không thấp hơn nhu cầu forecast trong horizon; minReserve là cấu hình. |
| BR-OPS-08 | Destination capacity | Số xe đề xuất đến Hub đích không được vượt Available for Return / sức chứa tiếp nhận còn lại tại Hub đó. |
| BR-OPS-09 | Plan approval | Không điều phối thực tế khi kế hoạch chưa ở Approved; mọi sửa đổi sau phê duyệt phải tạo phiên bản mới hoặc đưa về Proposed để duyệt lại. |
| BR-OPS-10 | No automatic execution from simulation | Recommendation từ What-if chỉ là giả định; không tự động tạo task/đổi trạng thái vận hành nếu Operator chưa chủ động xác nhận. |
| BR-OPS-11 | Simulation isolation | Simulation không gọi các API ghi dữ liệu của P1/P2/P3; chỉ dùng snapshot read-only và hypothetical copy. |
| BR-OPS-12 | Stale source data | Nếu dữ liệu nguồn cũ hơn freshness threshold, P4 gắn cờ stale và không cho approve plan dựa trên snapshot quá hạn. |
| BR-OPS-13 | Audit | Mọi thao tác phê duyệt, dispatch, resolve/close incident và lưu quyết định simulation phải có actor, timestamp và reason. |
| BR-OPS-14 | Recommendation explanation | Mỗi plan/recommendation phải có rationale và danh sách constraint check; không chỉ đưa ra số lượng xe mà không giải thích. |

## 6.1. Quy tắc phân loại mức độ Incident đề xuất

| **Severity** | **Điều kiện minh họa** | **Hướng xử lý** |
| --- | --- | --- |
| Critical | Hub ngừng phục vụ; sự cố an toàn; xe hỏng khi đang In Use; hoặc mất nhiều tài nguyên khiến dịch vụ thiết yếu không thể đáp ứng. | Cảnh báo nổi bật; Operator acknowledge ngay; ưu tiên điều phối nguồn lực và cập nhật tiến độ. |
| High | Hub utilization ≥ 95%; nhiều cổng sạc lỗi; xe/hạ tầng lỗi ảnh hưởng lịch thuê gần; nguy cơ thiếu xe rõ rệt. | Giao owner; đánh giá phương án thay thế/redistribution; theo dõi đến khi mitigated. |
| Medium | Capacity Warning ≥ 80%; một cổng sạc lỗi nhưng còn cổng thay thế; cảm biến dữ liệu bất thường ảnh hưởng một phần. | Theo dõi và xử lý theo kế hoạch; nếu impact tăng thì escalate. |
| Low | Cảnh báo dữ liệu, lỗi không gây gián đoạn ngay hoặc sự kiện cần kiểm tra. | Ghi nhận, phân công hoặc đưa vào danh sách bảo trì/kiểm tra. |

Quy tắc severity là đề xuất cho P4; không thay thế các ngưỡng/chính sách nội bộ của P1/P3. Có thể cấu hình ngưỡng theo khu vực và thời gian cao điểm.

## 6.2. Công thức phân tích mất cân bằng phương tiện

Với mỗi Hub h trong horizon H, hệ thống lấy AvailableVehicles(h) từ P1 và ForecastDemand(h,H) từ thống kê/đầu vào giả lập của P2 hoặc do Operator nhập. TargetFleet(h) = ForecastDemand(h,H) + SafetyReserve(h).

| **Chỉ số** | **Công thức** | **Ý nghĩa** |
| --- | --- | --- |
| Target Fleet | ForecastDemand + SafetyReserve | Số xe mong muốn sẵn sàng để đáp ứng nhu cầu và dự phòng. |
| Surplus | max(0, AvailableVehicles - TargetFleet) | Số xe có thể cân nhắc điều chuyển từ Hub nguồn. |
| Shortage | max(0, TargetFleet - AvailableVehicles) | Số xe Hub đích cần bổ sung. |
| Transfer Quantity | min(Surplus_source, Shortage_target, DestinationCapacity, DispatchCapacity) | Số xe tối đa đề xuất trong một phương án. |
| Projected Utilization | (Occupied + Reserved + IncomingVehicles) / UsableCapacity × 100% | Tỷ lệ dự kiến sau khi nhận xe; không vượt 100%. |

> **Lưu ý quan trọng**<br>P1 hiện mô tả các trạng thái Vehicle gồm Available, Reserved, In Use, Charging, Maintenance và chưa nêu In Transit. Vì vậy P4 không tự thêm trạng thái mới. Cách theo dõi xe trong lúc điều chuyển phải được nhóm thống nhất: (A) bổ sung trạng thái/endpoint điều chuyển ở P1; hoặc (B) P4 quản lý TransferItem và P1 chỉ cập nhật Hub/vehicle assignment khi xác nhận đến nơi, đồng thời có cơ chế khóa xe khỏi thuê trong thời gian dispatch. Phần thiết kế bên dưới chọn phương án B cho MVP và đánh dấu đây là điểm tích hợp cần xác nhận.

# 7. ĐẶC TẢ CHI TIẾT CA SỬ DỤNG (COCKBURN FULL-DRESS)

## UC-P4-01: Monitor Network Operations Overview

| **Thuộc tính** | **Nội dung đặc tả** |
| --- | --- |
| Mã Use Case | UC-P4-01 |
| Tên | Monitor Network Operations Overview |
| Primary Actor | Operator |
| Secondary Actors | P1, P2, P3, Database System |
| Scope / Level | P4 - Operations & Simulation / User Goal |
| Mô tả | Operator xem bức tranh vận hành toàn mạng gồm tình trạng Hub, phương tiện, chỗ đỗ, cổng sạc, queue, capacity và các cảnh báo đang mở. Use Case chỉ đọc và tổng hợp dữ liệu, không thay đổi trạng thái tài nguyên. |
| Preconditions | Operator đã đăng nhập và có quyền operations:read; các nguồn dữ liệu P1/P2/P3 có endpoint hoặc event snapshot khả dụng. |
| Postconditions | Dashboard được hiển thị với timestamp và trạng thái từng nguồn dữ liệu; không có dữ liệu nghiệp vụ nguồn nào bị thay đổi. |
| Trigger | Operator mở trang Network Operations Overview hoặc yêu cầu refresh. |
| Quyền truy cập | Operator đã xác thực và có quyền operations phù hợp. |
| Yêu cầu liên quan | FR-OPS-01..04; NIFR-OPS-01; NFR-OPS-01..03; BR-OPS-01..03, BR-OPS-12 |
| Business Rules | BR-OPS-01, BR-OPS-02, BR-OPS-03, BR-OPS-12 |
| Quan hệ Use Case | <<include>> Aggregate Operational Metrics; <<include>> Read Source Freshness. |

**Main Success Scenario**

1. Operator mở dashboard.

2. P4 xác thực quyền và đọc bộ lọc (zone, Hub, thời gian).

3. P4 gọi P1 để lấy danh sách Hub, inventory và capacity metrics.

4. P4 gọi P2 để lấy reservation/return demand signals trong horizon vận hành.

5. P4 gọi P3 để lấy charging points, active sessions, scheduled sessions và queue summary.

6. P4 chuẩn hóa dữ liệu về cùng định danh Hub và timestamp; tính các aggregate metrics.

7. P4 lấy danh sách incident đang mở và đánh giá cảnh báo từ nguồn.

8. P4 trả dashboard DTO: KPI cards, Hub table, alert list, source freshness.

9. UI hiển thị dữ liệu, cho phép lọc/sắp xếp và chọn một Hub để xem chi tiết.

**Alternative Flows**

- 3a. Một nguồn (P1/P2/P3) tạm thời không phản hồi: P4 hiển thị dữ liệu còn lại, đánh dấu source = Stale/Unavailable, không hiển thị số 0 gây hiểu nhầm.

- 6a. Dữ liệu Hub thiếu trường bắt buộc: đánh dấu incomplete; không tính các tỷ lệ cần trường thiếu và ghi cảnh báo data quality.

- 9a. Operator chọn Hub: điều hướng sang trang chi tiết Hub với cùng bộ lọc.

**Exception Flows**

- 1a. Operator chưa đăng nhập/không có quyền: trả 401/403 và không hiển thị dữ liệu.

- 3b. API nguồn trả dữ liệu không hợp lệ: ghi log, bỏ phần dữ liệu lỗi, hiển thị cảnh báo chất lượng dữ liệu.

- 8a. Lỗi tổng hợp P4: trả thông báo không thể tải dashboard, giữ bộ lọc và cho phép retry.

![Hình 02.1 - Use-case diagram: Monitor Network Operations Overview.](../diagrams/use-case/P4_UC01_monitor_network_overview.png)

*Hình 7.1 - Phân rã UC-P4-01.*

## UC-P4-02: Manage Operational Incident

| **Thuộc tính** | **Nội dung đặc tả** |
| --- | --- |
| Mã Use Case | UC-P4-02 |
| Tên | Manage Operational Incident |
| Primary Actor | Operator |
| Secondary Actors | IoT/Data Simulator, P1, P2, P3, Notification Service, Database |
| Scope / Level | P4 - Operations & Simulation / User Goal |
| Mô tả | P4 ghi nhận và quản lý vòng đời Incident khi có hỏng hóc phương tiện, cổng sạc lỗi, Hub quá tải, mất dữ liệu hoặc sự cố ảnh hưởng dịch vụ. P4 điều phối xử lý và lưu timeline; việc thay đổi trạng thái tài nguyên do phân hệ sở hữu tài nguyên thực hiện. |
| Preconditions | Operator có quyền incident:write hoặc event được gửi qua integration gateway có chữ ký/nguồn hợp lệ; resource reference có thể được xác định. |
| Postconditions | Incident được tạo mới hoặc cập nhật bản ghi đang mở; owner, severity, status, timeline và audit được lưu. |
| Trigger | P4 nhận event từ module/IoT hoặc Operator nhập báo cáo sự cố. |
| Quyền truy cập | Operator đã xác thực và có quyền operations phù hợp. |
| Yêu cầu liên quan | FR-OPS-05..08; NIFR-OPS-02,03,08; BR-OPS-01,04,05,13 |
| Business Rules | BR-OPS-01, BR-OPS-04, BR-OPS-05, BR-OPS-13 |
| Quan hệ Use Case | <<include>> Deduplicate Incident; <<include>> Record Audit Trail; <<extend>> Escalate Severity [impact increases]. |

**Main Success Scenario**

1. Event Gateway nhận event hoặc Operator chọn Create Incident.

2. P4 xác thực nguồn, loại sự cố, resourceRef, Hub, timestamp và nội dung mô tả.

3. Incident Service tìm incident chưa Closed có cùng resourceRef và incidentType.

4. Nếu tìm thấy incident phù hợp, hệ thống append IncidentEvent; nếu không, tạo Incident mới.

5. Rules Engine phân loại severity theo mức ảnh hưởng và trạng thái dịch vụ; hệ thống gửi thông báo.

6. Operator mở incident, kiểm tra chi tiết và nhấn Acknowledge.

7. Operator gán owner, ghi nhận hướng điều tra và cập nhật status Investigating.

8. Operator phối hợp P1/P2/P3 để xử lý tài nguyên; ghi lại action, evidence và kết quả xác nhận.

9. Khi đã có workaround, Operator chuyển Mitigated; khi nguyên nhân được khắc phục và xác minh, chuyển Resolved.

10. Operator kiểm tra timeline, nhập root cause/summary, nhấn Close; P4 ghi audit và đóng incident.

**Alternative Flows**

- 4a. Sự kiện trùng: không tạo incident thứ hai; append event và cập nhật lastSeenAt / occurrenceCount.

- 5a. Severity tăng: hệ thống cập nhật severity, gửi escalation notification và giữ audit cũ.

- 8a. Sự cố xe đang Reserved/In Use/Charging: P4 ghi incident và phối hợp P2/P1; không gọi P1 đưa trực tiếp sang Maintenance nếu vi phạm BR-MNT-03.

- 9a. Sự cố tái diễn sau Resolved: cho phép Reopen hoặc tạo incident liên kết theo cấu hình.

**Exception Flows**

- 2a. Thiếu resourceRef: tạo incident mức Low/Medium với nhãn Unlinked, yêu cầu Operator bổ sung thông tin.

- 6a. Operator không đủ quyền: từ chối thao tác và ghi security log.

- 8b. Module sở hữu tài nguyên chưa xác nhận hành động: incident vẫn ở Investigating/Mitigated; không tự đánh dấu Resolved.

- 10a. Thiếu root cause hoặc resolution note: không cho Close, hiển thị trường bắt buộc.

![Hình 03.1 - Use-case diagram: Manage Operational Incident.](../diagrams/use-case/P4_UC02_manage_operational_incident.png)

*Hình 7.2 - Phân rã UC-P4-02.*

## UC-P4-03: Generate Vehicle Redistribution Plan

| **Thuộc tính** | **Nội dung đặc tả** |
| --- | --- |
| Mã Use Case | UC-P4-03 |
| Tên | Generate Vehicle Redistribution Plan |
| Primary Actor | Operator |
| Secondary Actors | P1, P2, Database, Recommendation Engine |
| Scope / Level | P4 - Operations & Simulation / User Goal |
| Mô tả | P4 phân tích số xe có thể sử dụng tại từng Hub so với nhu cầu dự kiến, phát hiện Hub dư/thiếu và sinh các phương án điều chuyển xe. Kết quả là recommendation/plan draft, chưa phải lệnh điều chuyển thực tế. |
| Preconditions | Operator có quyền operations:read và redistribution:write; P1 trả inventory/capacity; P2 hoặc input Operator cung cấp demand forecast; dữ liệu nguồn nằm trong freshness threshold. |
| Postconditions | P4 tạo danh sách phương án có source Hub, target Hub, quantity, vehicle eligibility, projected impact, rationale và constraint check. |
| Trigger | Operator chọn Generate Recommendations hoặc dashboard phát hiện mất cân bằng. |
| Quyền truy cập | Operator đã xác thực và có quyền operations phù hợp. |
| Yêu cầu liên quan | FR-OPS-09,10; NIFR-OPS-04,07; NFR-OPS-08,10; BR-OPS-03,06,07,08,12,14 |
| Business Rules | BR-OPS-03, BR-OPS-06, BR-OPS-07, BR-OPS-08, BR-OPS-12, BR-OPS-14 |
| Quan hệ Use Case | <<include>> Capture Operational Snapshot; <<include>> Validate Redistribution Constraints. |

**Main Success Scenario**

1. Operator chọn horizon (ví dụ 30/60/120 phút) và phạm vi Hub.

2. P4 lấy snapshot inventory, AvailableVehicles và capacity của P1.

3. P4 lấy UpcomingBookings / return demand từ P2 hoặc dùng demand profile đã cấu hình cho MVP.

4. P4 tính TargetFleet, Surplus và Shortage cho từng Hub.

5. P4 tạo các cặp source-target có Surplus > 0 và Shortage > 0.

6. P4 lọc xe nguồn: chỉ xe Available, pin hợp lệ, Battery > 25%; loại xe đang Reserved, In Use, Charging hoặc Maintenance.

7. P4 kiểm tra Hub đích Active, Available for Return đủ chỗ, không vượt reserve của Hub nguồn và không vượt dispatch capacity.

8. P4 tính Transfer Quantity, projected utilization, estimated transfer duration và expected shortage reduction.

9. P4 xếp hạng các phương án theo mức giảm shortage, tác động tới source, thời gian và số xe điều chuyển.

10. P4 hiển thị recommendation cùng rationale và các constraint đã kiểm tra.

**Alternative Flows**

- 3a. P2 chưa có forecast: Operator nhập demand estimate thủ công hoặc dùng profile mẫu có gắn nhãn Assumed.

- 6a. Không có xe đạt điều kiện: không đề xuất source đó; giải thích số xe bị loại theo trạng thái/pin.

- 7a. Hub đích không còn chỗ: loại candidate; có thể gợi ý Hub khác cùng zone.

- 10a. Có nhiều phương án tương đương: hiển thị top alternatives để Operator lựa chọn.

**Exception Flows**

- 2a. Dữ liệu P1 quá cũ hoặc không nhất quán: ngăn tạo plan có thể phê duyệt; yêu cầu refresh.

- 4a. Không có surplus/shortage: hiển thị không cần điều chuyển trong horizon đã chọn.

- 7b. Tất cả Hub đích đều Inactive/đầy: không sinh phương án và ghi rõ nguyên nhân.

![Hình 04.1 - Use-case diagram: Generate Vehicle Redistribution Plan.](../diagrams/use-case/P4_UC03_generate_redistribution_plan.png)

*Hình 7.3 - Phân rã UC-P4-03.*

## UC-P4-04: Approve and Track Redistribution

| **Thuộc tính** | **Nội dung đặc tả** |
| --- | --- |
| Mã Use Case | UC-P4-04 |
| Tên | Approve and Track Redistribution |
| Primary Actor | Operator / Operations Supervisor |
| Secondary Actors | P1, Dispatch Staff, Database, Audit Service |
| Scope / Level | P4 - Operations & Simulation / User Goal |
| Mô tả | Operator xem lại phương án, hiệu chỉnh phạm vi/khối lượng, gửi duyệt, phê duyệt và theo dõi nhiệm vụ điều chuyển xe giữa Hub nguồn và Hub đích. P4 quản lý kế hoạch và trạng thái nhiệm vụ; cập nhật vị trí xe cuối cùng cần được xác nhận bởi P1 theo cơ chế nhóm thống nhất. |
| Preconditions | Plan ở trạng thái Proposed; Operator đã xác thực; người phê duyệt có quyền redistribution:approve; snapshot nguồn không quá hạn. |
| Postconditions | Plan chuyển sang Approved rồi In Progress và Completed/Cancelled; TransferItem có lịch sử tiến độ; P1 được đồng bộ khi xác nhận xe đến Hub đích theo hợp đồng tích hợp. |
| Trigger | Operator chọn một recommendation và nhấn Review Plan. |
| Quyền truy cập | Operator đã xác thực và có quyền operations phù hợp. |
| Yêu cầu liên quan | FR-OPS-11,12,17; NIFR-OPS-08; NFR-OPS-04,05,08; BR-OPS-06..09,12,13 |
| Business Rules | BR-OPS-06, BR-OPS-07, BR-OPS-08, BR-OPS-09, BR-OPS-12, BR-OPS-13 |
| Quan hệ Use Case | <<include>> Validate Plan; <<include>> Record Audit Trail; <<extend>> Handle Transfer Exception [item blocked]. |

**Main Success Scenario**

1. Operator mở plan Proposed và kiểm tra Hub nguồn/đích, danh sách xe, số lượng, thời gian, lý do.

2. Operator có thể sửa quantity/route hoặc loại xe không còn đủ điều kiện; hệ thống chạy lại validation.

3. Operator gửi plan để phê duyệt; P4 lưu phiên bản và trạng thái Proposed.

4. Operations Supervisor xem impact summary và kiểm tra source reserve / destination capacity.

5. Supervisor chọn Approve; P4 ghi actor, timestamp, reason và chuyển plan sang Approved.

6. Operator tạo dispatch task, phân công người/đội vận chuyển và đặt thời gian dự kiến.

7. Người phụ trách cập nhật Dispatched / In Progress, ghi thời gian và các TransferItem đang xử lý.

8. Khi xe đến Hub đích, người phụ trách xác nhận arrival; P4 gọi hợp đồng tích hợp P1 để cập nhật Hub assignment hoặc yêu cầu Operator xác nhận qua P1.

9. P4 cập nhật item Completed; khi tất cả item hoàn tất, plan chuyển Completed và lưu audit.

**Alternative Flows**

- 2a. Operator chỉnh sửa plan: tạo version mới, chạy lại constraint check và quay lại bước 3.

- 4a. Supervisor yêu cầu sửa: trả plan về Draft/Proposed kèm comment; Operator điều chỉnh và gửi lại.

- 7a. Một phần xe bị thiếu/hỏng: đánh dấu item Blocked, ghi lý do; các item khác vẫn có thể tiếp tục nếu không vi phạm constraints.

- 8a. P1 chưa hỗ trợ endpoint movement: MVP ghi nhận arrival trong P4 và tạo tác vụ cập nhật Hub ở P1; đánh dấu trạng thái sync = Pending.

**Exception Flows**

- 1a. Snapshot đã cũ: chặn approve và yêu cầu Generate/Validate lại.

- 5a. Người dùng không có quyền approve: trả 403; plan giữ Proposed.

- 8b. P1 từ chối cập nhật do version conflict hoặc xe đã đổi trạng thái: đánh dấu Sync Conflict, không tự ghi đè; Operator phải refresh và xử lý lại.

- 9a. Operator hủy trước khi dispatch: chỉ cho Cancelled khi chưa có item In Progress; nếu đã dispatch phải tạo incident/exception workflow.

![Hình 05.1 - Use-case diagram: Approve and Track Redistribution.](../diagrams/use-case/P4_UC04_approve_track_redistribution.png)

*Hình 7.4 - Phân rã UC-P4-04.*

## UC-P4-05: Configure and Run What-if Simulation

| **Thuộc tính** | **Nội dung đặc tả** |
| --- | --- |
| Mã Use Case | UC-P4-05 |
| Tên | Configure and Run What-if Simulation |
| Primary Actor | Operator |
| Secondary Actors | P1, P2, P3, Snapshot Service, Simulation Engine, Database |
| Scope / Level | P4 - Operations & Simulation / User Goal |
| Mô tả | Operator chọn template kịch bản, nhập tham số và chạy mô phỏng sự thay đổi của mạng lưới. Hệ thống sử dụng snapshot bất biến và hypothetical copy để đánh giá tác động mà không làm thay đổi dữ liệu thật. |
| Preconditions | Operator có quyền simulation:run; có ít nhất một snapshot hợp lệ từ các nguồn cần thiết; tham số nằm trong giới hạn cấu hình. |
| Postconditions | Một SimulationRun được tạo và chuyển Completed/Failed/Cancelled; kết quả được lưu kèm snapshot, tham số và engine version; dữ liệu vận hành gốc không đổi. |
| Trigger | Operator chọn What-if Simulation và chọn Run Scenario. |
| Quyền truy cập | Operator đã xác thực và có quyền operations phù hợp. |
| Yêu cầu liên quan | FR-OPS-13,14; NIFR-OPS-05,06; NFR-SIM-01..05; BR-OPS-10,11,12 |
| Business Rules | BR-OPS-10, BR-OPS-11, BR-OPS-12 |
| Quan hệ Use Case | <<include>> Capture Immutable Snapshot; <<include>> Calculate Baseline; <<include>> Persist Simulation Result. |

**Main Success Scenario**

1. Operator chọn template (Demand Surge, Hub Capacity Stress, Charging Demand Surge, Charger Failure, Vehicle Clustering).

2. Operator nhập phạm vi Hub, thời điểm bắt đầu, thời lượng, mức tăng/giảm nhu cầu, số tài nguyên lỗi và horizon.

3. P4 kiểm tra kiểu dữ liệu, giới hạn tham số, quyền truy cập và tính hợp lệ của Hub.

4. Snapshot Service lấy dữ liệu read-only từ P1/P2/P3, ghi snapshotId, capturedAt và sourceVersions.

5. Simulation Engine clone snapshot vào vùng dữ liệu giả định; baseline được tính từ snapshot không có event giả định.

6. Engine tiến hành từng time step, áp dụng event theo scenario và cập nhật hypothetical state.

7. Engine tính KPI sau mô phỏng, so sánh baseline và scenario, tạo recommendation theo rule set.

8. P4 lưu result, execution log, engine version và chuyển run sang Completed.

9. UI hiển thị trạng thái và đường dẫn mở kết quả.

**Alternative Flows**

- 1a. Operator chọn template tùy chỉnh: cho phép nhập nhiều event theo timeline nếu nằm trong giới hạn.

- 4a. Một nguồn dữ liệu không sẵn sàng: hiển thị phần snapshot thiếu; cho phép hủy hoặc chạy với phạm vi giảm nếu các trường bắt buộc còn đủ.

- 6a. Scenario có nhiều sự kiện cùng thời điểm: áp dụng thứ tự ưu tiên cố định theo loại event và lưu thứ tự đó trong log.

- 8a. Operator hủy run khi còn Queued/Running và engine hỗ trợ cancel: chuyển Cancelled, giải phóng tài nguyên tính toán.

**Exception Flows**

- 3a. Tham số ngoài miền hợp lệ: hiển thị field lỗi và không tạo SimulationRun.

- 4b. Snapshot không nhất quán/expired: từ chối run, yêu cầu capture snapshot mới.

- 7a. Simulation Engine lỗi: đánh dấu Failed, lưu error summary; không thay đổi operational state.

- 9a. Operator không đủ quyền: trả 403.

![Hình 06.1 - Use-case diagram: Configure and Run What-if Simulation.](../diagrams/use-case/P4_UC05_configure_run_simulation.png)

*Hình 7.5 - Phân rã UC-P4-05.*

## UC-P4-06: Review Simulation Results and Decide

| **Thuộc tính** | **Nội dung đặc tả** |
| --- | --- |
| Mã Use Case | UC-P4-06 |
| Tên | Review Simulation Results and Decide |
| Primary Actor | Operator |
| Secondary Actors | Simulation Store, Recommendation Engine, Redistribution Service, Audit Service |
| Scope / Level | P4 - Operations & Simulation / User Goal |
| Mô tả | Operator xem kết quả, so sánh baseline với scenario, phân tích tác động tại từng Hub và xem khuyến nghị. Operator có thể lưu quyết định, xuất báo cáo hoặc chuyển một khuyến nghị điều chuyển thành Redistribution Plan nháp; không tự động thi hành. |
| Preconditions | Có SimulationRun trạng thái Completed; Operator có quyền simulation:read; kết quả gắn snapshot và tham số hợp lệ. |
| Postconditions | Operator hiểu tác động định lượng của scenario; quyết định được lưu/audit; nếu chọn điều chuyển thì tạo plan Draft/Proposed để tiếp tục UC-P4-04. |
| Trigger | Operator mở một SimulationRun đã hoàn tất. |
| Quyền truy cập | Operator đã xác thực và có quyền operations phù hợp. |
| Yêu cầu liên quan | FR-OPS-15..17; NIFR-OPS-07,08; NFR-OPS-05,06,10; BR-OPS-10,13,14 |
| Business Rules | BR-OPS-10, BR-OPS-13, BR-OPS-14 |
| Quan hệ Use Case | <<include>> Compare Baseline and Scenario; <<include>> Explain Recommendations; <<extend>> Create Redistribution Draft [recommendation type = redistribution]. |

**Main Success Scenario**

1. P4 hiển thị thông tin run: scenario, snapshot timestamp, horizon, engine version và trạng thái.

2. P4 hiển thị KPI baseline và scenario ở cấp toàn mạng.

3. Operator chọn một Hub để xem biến động fleet, capacity, charging và unmet demand theo thời gian.

4. Operator mở recommendation để xem rationale, mức ưu tiên, dữ liệu nguồn và constraint check.

5. Operator chọn Save Decision và nhập nhận xét/kết luận vận hành.

6. P4 lưu decision note và audit log.

7. Nếu khuyến nghị là redistribution, Operator chọn Create Plan Draft; P4 tạo plan nháp liên kết runId và recommendationId.

8. Operator có thể export báo cáo so sánh để trình bày hoặc họp vận hành.

**Alternative Flows**

- 3a. Không có dữ liệu theo Hub: hiển thị aggregate toàn mạng và nêu rõ mức chi tiết không khả dụng.

- 4a. Recommendation không còn phù hợp vì operational state đã thay đổi: gắn nhãn Historical / Revalidate before approval.

- 7a. Operator tạo plan từ recommendation: hệ thống lấy snapshot hiện tại mới, chạy lại validation và không dùng thẳng trạng thái cũ của simulation.

**Exception Flows**

- 1a. Run chưa Completed: không cho xem KPI cuối cùng; hiển thị trạng thái Queued/Running/Failed.

- 5a. Save Decision thiếu nội dung bắt buộc: yêu cầu nhập nhận xét.

- 7b. Không có quyền tạo redistribution plan: chỉ cho lưu/export recommendation.

![Hình 07.1 - Use-case diagram: Review Simulation Results and Decide.](../diagrams/use-case/P4_UC06_review_simulation_decide.png)

*Hình 7.6 - Phân rã UC-P4-06.*

# 8. SEQUENCE DIAGRAMS

Các sequence diagrams mô tả tương tác ở mức logical API/service. Tên endpoint và event contract là đề xuất để nhóm thống nhất; các endpoint P1 đã được nêu trong tài liệu P1 được xem là nguồn tham chiếu, còn API P2/P3 cần chốt với người phụ trách các phân hệ đó.

![Hình 8.1 - Sequence Diagram: Refresh Network Operations Dashboard.](../diagrams/sequence/P4_seq_01_refresh_dashboard.png)

*Hình 8.1 - Sequence Diagram: Refresh Network Operations Dashboard.*

![Hình 8.2 - Sequence Diagram: Detect and Handle Operational Incident.](../diagrams/sequence/P4_seq_02_handle_incident.png)

*Hình 8.2 - Sequence Diagram: Detect and Handle Operational Incident.*

![Hình 8.3 - Sequence Diagram: Recommend, Approve and Track Redistribution.](../diagrams/sequence/P4_seq_03_redistribution.png)

*Hình 8.3 - Sequence Diagram: Recommend, Approve and Track Redistribution.*

![Hình 8.4 - Sequence Diagram: Run an Isolated What-if Simulation.](../diagrams/sequence/P4_seq_04_isolated_simulation.png)

*Hình 8.4 - Sequence Diagram: Run an Isolated What-if Simulation.*

# 9. ACTIVITY DIAGRAMS

![Hình 9.1 - Activity Diagram: Incident lifecycle.](../diagrams/activity/P4_act_01_incident_lifecycle.png)

*Hình 9.1 - Activity Diagram: Incident lifecycle.*

![Hình 9.2 - Activity Diagram: Vehicle redistribution.](../diagrams/activity/P4_act_02_vehicle_redistribution.png)

*Hình 9.2 - Activity Diagram: Vehicle redistribution.*

![Hình 9.3 - Activity Diagram: What-if simulation.](../diagrams/activity/P4_act_03_whatif_simulation.png)

*Hình 9.3 - Activity Diagram: What-if simulation.*

# 10. STATE-CHART DIAGRAMS (BONUS)

State-chart được dùng để kiểm tra các chuyển trạng thái hợp lệ, không cho phép người dùng nhảy trực tiếp từ trạng thái mới sang đóng/hoàn tất khi chưa có bước xử lý và xác minh.

![Hình 10.1 - Incident state lifecycle.](../design/statecharts/P4_state_01_incident_lifecycle.png)

*Hình 10.1 - Incident state lifecycle.*

| **Từ trạng thái** | **Sang trạng thái** | **Điều kiện** |
| --- | --- | --- |
| New | Acknowledged | Operator nhận xử lý hoặc hệ thống phân công owner. |
| Acknowledged | Investigating | Owner bắt đầu điều tra. |
| Investigating | Mitigated | Đã có workaround giảm ảnh hưởng nhưng chưa xác nhận sửa triệt để. |
| Investigating / Mitigated | Resolved | Nguyên nhân được khắc phục và có bằng chứng xác minh. |
| Resolved | Closed | Có resolution summary, root cause và audit. |
| Resolved | Investigating | Sự cố tái diễn hoặc xác minh không đạt; reopen. |

![Hình 10.2 - Redistribution plan lifecycle.](../design/statecharts/P4_state_02_redistribution_plan.png)

*Hình 10.2 - Redistribution plan lifecycle.*

| **Từ trạng thái** | **Sang trạng thái** | **Điều kiện** |
| --- | --- | --- |
| Draft | Proposed | Đã validate và gửi phê duyệt. |
| Proposed | Approved | Người có quyền phê duyệt xác nhận. |
| Proposed | Draft | Yêu cầu chỉnh sửa; plan phải validate lại. |
| Proposed | Cancelled | Bị từ chối/hủy trước khi dispatch. |
| Approved | In Progress | Nhiệm vụ điều chuyển bắt đầu. |
| In Progress | Completed | Tất cả TransferItem đã xác nhận đến Hub đích. |
| In Progress | Cancelled | Dừng kế hoạch do exception; phải lưu lý do và trạng thái từng item. |

![Hình 10.3 - Simulation run lifecycle.](../design/statecharts/P4_state_03_simulation_run.png)

*Hình 10.3 - Simulation run lifecycle.*

| **Từ trạng thái** | **Sang trạng thái** | **Điều kiện** |
| --- | --- | --- |
| Draft | Queued | Tham số hợp lệ, snapshot được chụp. |
| Queued | Running | Simulation worker nhận run. |
| Queued | Cancelled | Operator hủy trước khi chạy. |
| Running | Completed | Tính xong KPI và recommendation. |
| Running | Failed | Lỗi xử lý; lưu error summary. |
| Running | Cancelled | Engine hỗ trợ dừng an toàn; không để lại write nào sang nguồn. |

Quy tắc vận hành của SimulationRun: tham số của một run được cố định sau khi chuyển sang Queued; muốn thử bộ tham số khác phải tạo run mới. Retry sau Failed cũng phải tạo run mới để giữ nguyên dấu vết kiểm thử. Run Completed là kết quả bất biến; Operator có thể tạo quyết định hoặc plan nháp dựa trên kết quả nhưng phải kiểm tra lại snapshot hiện tại trước khi áp dụng vào vận hành thực tế.

# 11. THIẾT KẾ GIAO DIỆN (UI MOCKUPS)

Các mockup dưới đây là thiết kế chức năng ở mức wireframe fidelity trung bình, dùng để thống nhất nội dung và vị trí thành phần. Màu sắc/typography có thể điều chỉnh theo design system chung; nội dung và quy tắc cảnh báo cần được giữ nhất quán.

![Hình 11.1 - Operator Network Operations Dashboard.](../design/mockups/P4_ui_01_network_dashboard.png)

*Hình 11.1 - Operator Network Operations Dashboard.*

- KPI cards: Active Hubs, Vehicles Available, Capacity Warnings, Open Incidents.

- Hub table: Available vehicles, Effective Utilization, Chargers, Operational State; hỗ trợ lọc theo zone và sắp xếp mức độ rủi ro.

- Priority Alerts: severity, Hub/resource, mô tả ngắn; nhấn vào alert mở incident/detail.

- Luôn hiển thị timestamp dữ liệu và trạng thái đồng bộ P1/P2/P3.

![Hình 11.2 - Incident Center.](../design/mockups/P4_ui_02_incident_center.png)

*Hình 11.2 - Incident Center.*

- Bộ lọc Severity/Status/Hub, ô tìm kiếm theo incident ID hoặc resource ID.

- Danh sách incident hiển thị severity, ID, Hub/resource, thời điểm mở, owner và status.

- Trang detail cần có event timeline, evidence/attachments, owner, status transition, resolution note và nút thao tác tùy quyền.

![Hình 11.3 - What-if Simulation Workspace.](../design/mockups/P4_ui_03_simulation_workspace.png)

*Hình 11.3 - What-if Simulation Workspace.*

- Panel Scenario Configuration: template, Hub, arrival increase, duration, simulation horizon, charging demand và charger failures.

- Panel Result Preview: KPI baseline/scenario/delta, có đơn vị và dấu tăng/giảm.

- Recommendation panel: hành động đề xuất, mức ưu tiên, rationale và nút lưu quyết định/tạo plan draft.

## 11.1. Thành phần UI tối thiểu của MVP

| **Màn hình** | **Thành phần bắt buộc** | **Hành động demo** |
| --- | --- | --- |
| Network Overview | KPI cards, Hub status table, alerts, source freshness | Refresh, filter Hub, open Hub detail, open alert. |
| Incident Center | Incident list, severity/status filter, detail timeline, owner, notes | Acknowledge, assign, move to Investigating, resolve/close. |
| Redistribution Planner | Source/target Hub, available vehicles, shortage/surplus, suggested quantity, constraint result | Generate, edit quantity, validate, approve, mark dispatch/arrival. |
| Simulation Workspace | Scenario template, parameter form, run status, baseline/scenario chart/table, recommendation | Run demand surge, inspect results, save decision, create plan draft. |

# 12. KIẾN TRÚC VÀ TÍCH HỢP HỆ THỐNG

## 12.1. Kiến trúc logic

![Hình 12.1 - Kiến trúc logic và ranh giới tích hợp của P4.](../architecture/P4_logical_architecture.png)

*Hình 12.1 - Kiến trúc logic và ranh giới tích hợp của P4.*

Theo định hướng Modular Monolith của đề bài và tài liệu P3, P4 có thể triển khai chung backend FastAPI và frontend React + TypeScript nhưng tách package/service theo domain. Các service giao tiếp nội bộ qua interface rõ ràng; P4 Integration Adapter chịu trách nhiệm gọi P1/P2/P3 hoặc nhận event chuẩn hóa.

## 12.2. Ranh giới dữ liệu và trách nhiệm tích hợp

| **Nguồn** | **P4 đọc/nhận** | **P4 không được tự làm** |
| --- | --- | --- |
| P1 | Hub ID/name/zone/status; Vehicle inventory/status/battery/hub; capacity metrics (usable, occupied, reserved, available_for_return, effective_utilization, warning). | Không tự sửa Hub/Vehicle/Parking Space; không tự đổi xe đang Reserved/In Use/Charging sang Maintenance. |
| P2 | Booking gần đến giờ, rental demand, pickup/return events, Hub đích/sự kiện trả xe. | Không tạo, hủy hoặc xác nhận Reservation/Pickup/Return thay P2. |
| P3 | Charging Point status, Active/Scheduled/Queued sessions, queue metrics, charger fault/restoration events. | Không tự đổi Charging Point Faulty/Available, không cấp cổng, không reorder Priority Queue. |
| IoT / Simulator | Event về pin, fault, demand surge, sensor outage; event timestamp và source id. | Không xem sensor payload chưa xác thực là nguồn chuẩn; không ghi đè master data. |

## 12.3. API đề xuất cho P4

| **Method** | **Endpoint đề xuất** | **Mục đích / Quyền** |
| --- | --- | --- |
| GET | /api/v1/operations/network/overview | Dashboard aggregate. operations:read. |
| GET | /api/v1/operations/hubs/{hub_id}/status | Chi tiết vận hành một Hub. operations:read. |
| GET | /api/v1/operations/incidents | Danh sách incident, lọc status/severity/hub/time. incident:read. |
| POST | /api/v1/operations/incidents | Tạo incident thủ công. incident:write. |
| PATCH | /api/v1/operations/incidents/{incident_id} | Acknowledge/assign/update/resolve/close. incident:write. |
| POST | /api/v1/operations/redistribution/recommendations | Sinh recommendation theo horizon. redistribution:write. |
| POST | /api/v1/operations/redistribution-plans | Tạo plan Draft/Proposed. redistribution:write. |
| PATCH | /api/v1/operations/redistribution-plans/{plan_id}/status | Approve/dispatch/complete/cancel theo quyền. redistribution:approve/write. |
| POST | /api/v1/simulations | Tạo SimulationRun. simulation:run. |
| GET | /api/v1/simulations/{run_id} | Trạng thái và metadata của run. simulation:read. |
| GET | /api/v1/simulations/{run_id}/results | KPI baseline/scenario/recommendations. simulation:read. |
| GET | /api/v1/operations/audit-logs | Tra cứu audit theo entity/actor/time. audit:read. |

## 12.4. Event contract đề xuất

| **Event Type** | **Producer** | **Các trường tối thiểu** | **P4 xử lý** |
| --- | --- | --- | --- |
| VehicleFaultReported | P1 / IoT Simulator | eventId, vehicleId, hubId, occurredAt, severityHint, description | Tạo/cập nhật incident; đánh giá ảnh hưởng tới trip/availability. |
| ChargerFaultReported | P3 / IoT Simulator | eventId, chargingPointId, hubId, occurredAt, activeSessionId? | Tạo/cập nhật incident; theo dõi tác động tới capacity sạc. |
| HubCapacityChanged | P1 | eventId, hubId, capacity metrics, timestamp | Cập nhật dashboard và đánh giá Capacity Warning. |
| ReservationDemandChanged | P2 | eventId, hubId, upcomingCount, timeWindow, timestamp | Cập nhật nhu cầu dự kiến phục vụ redistribution. |
| VehicleReturned | P2 | eventId, vehicleId, hubId, batteryPct, timestamp | Cập nhật snapshot; không tự kích hoạt sạc (P3 sở hữu logic đó). |
| ChargingQueueChanged | P3 | eventId, hubId, queuedCount, activeCount, availableChargers, timestamp | Cập nhật dashboard và cảnh báo vận hành. |

## 12.5. Ví dụ API response - Network Overview

```http
GET /api/v1/operations/network/overview?zone=ALL
```

```json
{
  "generated_at": "2026-11-05T09:00:00+07:00",
  "source_freshness": {
    "P1": {"status": "FRESH", "updated_at": "2026-11-05T08:59:57+07:00"},
    "P2": {"status": "FRESH", "updated_at": "2026-11-05T08:59:55+07:00"},
    "P3": {"status": "STALE", "updated_at": "2026-11-05T08:58:40+07:00"}
  },
  "summary": {
    "active_hubs": 10, "available_vehicles": 286,
    "capacity_warnings": 3, "open_incidents": 5
  },
  "hubs": [
    {"hub_id": "HUB-METRO", "effective_utilization_pct": 92.0,
     "available_vehicles": 58, "capacity_warning": true,
     "operational_state": "WARNING"}
  ]
}
```

## 12.6. Ví dụ API - What-if Simulation

```http
POST /api/v1/simulations
{
  "name": "Metro peak-hour demand surge",
  "scenario_type": "DEMAND_SURGE",
  "target_hub_ids": ["HUB-METRO"],
  "start_offset_minutes": 0,
  "duration_minutes": 60,
  "horizon_minutes": 120,
  "parameters": {"arrival_increase_pct": 40},
  "step_minutes": 1
}

202 Accepted
{
  "run_id": "SIM-2026-00021",
  "status": "QUEUED",
  "snapshot_id": "SNP-2026-00045",
  "message": "Simulation accepted; operational data is read-only."
}
```

# 13. CLASS DIAGRAM VÀ MÔ TẢ CLASS/METHOD

![Hình 13.1 - Class Diagram cho P4.](../diagrams/class/P4_class_diagram.png)

*Hình 13.1 - Class Diagram cho P4.*

Các lớp bên dưới là mô hình logic để triển khai. Các lớp dữ liệu tham chiếu P1/P2/P3 là DTO hoặc snapshot data, không phải entity do P4 sở hữu.

| **Class** | **Trách nhiệm** | **Method chính** |
| --- | --- | --- |
| OperationsService | Điều phối truy vấn dashboard và metrics. | getNetworkOverview(filters): NetworkOverviewDTO; getHubDetail(hubId): HubOperationsDTO; refreshMetrics(): void. |
| OperationalSnapshot | Bản chụp bất biến tổng hợp dữ liệu từ P1/P2/P3. | freeze(): void; validateFreshness(maxAge): bool; getSourceVersion(module): string. |
| Incident | Entity lưu một sự cố vận hành. | acknowledge(actorId); assignOwner(actorId, ownerId); addEvent(event); resolve(summary, rootCause); close(actorId); reopen(reason). |
| IncidentEvent | Một sự kiện/tác động trong timeline incident. | append(description, source, timestamp); toDTO(): IncidentEventDTO. |
| IncidentService | Tiếp nhận event, phân loại, deduplicate, điều phối vòng đời incident. | ingestEvent(event): Incident; deduplicate(event): Incident?; classifySeverity(impact): Severity; updateIncident(id, command): Incident. |
| RedistributionPlan | Kế hoạch điều chuyển do Operator tạo/phê duyệt. | validate(snapshot): ValidationResult; submit(); approve(actor); cancel(reason); complete(). |
| TransferItem | Một nhiệm vụ chuyển xe từ source Hub sang target Hub. | markDispatched(operator, time); updateProgress(status, note); confirmArrival(hub, time); markBlocked(reason). |
| RedistributionService | Phân tích mất cân bằng và quản lý kế hoạch. | analyzeImbalance(snapshot, horizon): GapReport; generateCandidates(gap): List<Recommendation>; approvePlan(planId, actor); trackTransfer(itemId, update). |
| SimulationScenario | Mẫu kịch bản và tham số giả định. | validateParameters(): ValidationResult; clone(newName): SimulationScenario. |
| SimulationRun | Một lần chạy cụ thể gắn snapshot và engine version. | start(); complete(result); fail(error); cancel(reason). |
| SimulationResult | KPI baseline, KPI scenario, delta và recommendations. | compare(): KPIComparison; getHubImpact(hubId); export(format). |
| Recommendation | Một đề xuất hành động có thể giải thích. | rank(); explain(): RationaleDTO; toPlanDraft(): RedistributionPlan. |
| SimulationEngine | Mô phỏng các event theo discrete time step. | captureSnapshot(): OperationalSnapshot; runScenario(snapshot, scenario): SimulationResult; applyScenarioEvent(state, event); calculateKPIs(state): KPISet. |
| AuditLog | Ghi lại lịch sử thao tác quan trọng. | record(actor, action, entity, before, after, reason); query(filters): List<AuditLog>. |

## 13.1. Enumeration đề xuất

| **Enumeration** | **Giá trị** |
| --- | --- |
| IncidentType | VEHICLE_FAILURE, CHARGER_FAILURE, HUB_OVER_CAPACITY, VEHICLE_SHORTAGE, SENSOR_DATA_ISSUE, SERVICE_OUTAGE, OTHER |
| Severity | LOW, MEDIUM, HIGH, CRITICAL |
| IncidentStatus | NEW, ACKNOWLEDGED, INVESTIGATING, MITIGATED, RESOLVED, CLOSED |
| PlanStatus | DRAFT, PROPOSED, APPROVED, IN_PROGRESS, COMPLETED, CANCELLED |
| TransferItemStatus | PENDING, DISPATCHED, IN_PROGRESS, ARRIVED, BLOCKED, CANCELLED |
| ScenarioType | DEMAND_SURGE, HUB_CAPACITY_STRESS, CHARGING_DEMAND_SURGE, CHARGER_FAILURE, VEHICLE_CLUSTERING, CUSTOM |
| SimulationRunStatus | DRAFT, QUEUED, RUNNING, COMPLETED, FAILED, CANCELLED |

## 13.2. Nguyên tắc thiết kế class

- Entity P4 chỉ lưu các nghiệp vụ do P4 sở hữu. Dữ liệu P1/P2/P3 được lưu dưới dạng snapshot hoặc external reference, tránh tạo bản sao có thẩm quyền thứ hai.

- SimulationScenario là cấu hình có thể tái sử dụng; SimulationRun là mỗi lần thực thi độc lập, do đó một Scenario có thể sinh nhiều Run.

- Recommendation là kết quả phân tích; RedistributionPlan là quyết định có workflow phê duyệt. Hai khái niệm không nên gộp làm một.

- AuditLog chỉ append, không chỉnh sửa nội dung cũ; nếu cần sửa quyết định phải ghi thêm event mới.

# 14. MÔ HÌNH DỮ LIỆU LOGIC

| **Entity** | **Attributes / Constraints** |
| --- | --- |
| Incident | incident_id PK; type; severity; status; title; description; hub_id; resource_type; resource_id; source; opened_at; last_seen_at; acknowledged_at; resolved_at; closed_at; owner_id FK; root_cause; resolution_summary; version. |
| IncidentEvent | event_id PK; incident_id FK; source; event_type; description; payload JSON; occurred_at; received_at; actor_id nullable. |
| RedistributionPlan | plan_id PK; name; status; horizon_minutes; snapshot_id; created_by FK; approved_by FK nullable; created_at; approved_at; reason; version; sync_status. |
| TransferItem | item_id PK; plan_id FK; vehicle_id external ref; source_hub_id; target_hub_id; status; assigned_to; planned_departure; actual_departure; actual_arrival; exception_reason. |
| SimulationScenario | scenario_id PK; name; type; description; target_hub_ids JSON; parameters JSON; horizon_minutes; step_minutes; created_by FK; created_at; is_template. |
| SimulationRun | run_id PK; scenario_id FK; snapshot_id FK; status; engine_version; started_at; completed_at; execution_ms; error_summary; created_by FK. |
| OperationalSnapshot | snapshot_id PK; captured_at; source_versions JSON; source_freshness JSON; payload JSON; checksum; is_immutable. |
| SimulationResult | result_id PK; run_id FK; baseline_kpis JSON; scenario_kpis JSON; deltas JSON; hub_impacts JSON; recommendations JSON; generated_at. |
| Recommendation | recommendation_id PK; result_id FK nullable; plan_id FK nullable; type; priority; rationale; action_payload JSON; constraint_checks JSON; status. |
| AuditLog | audit_id PK; actor_id; action; entity_type; entity_id; old_value JSON; new_value JSON; reason; created_at; correlation_id. |

## 14.1. Quan hệ logic

- Incident 1 - N IncidentEvent: một incident có nhiều event trong timeline.

- RedistributionPlan 1 - N TransferItem: một plan gồm một hoặc nhiều xe/nhiệm vụ điều chuyển.

- SimulationScenario 1 - N SimulationRun: một scenario có thể chạy nhiều lần trên snapshot khác nhau.

- OperationalSnapshot 1 - N SimulationRun: snapshot có thể dùng cho nhiều run nếu người dùng muốn so sánh các scenario trên cùng baseline.

- SimulationRun 1 - 0..1 SimulationResult; SimulationResult 1 - N Recommendation.

- AuditLog tham chiếu entityType/entityId theo polymorphic reference; không cascade delete lịch sử audit.

## 14.2. Chỉ mục và ràng buộc dữ liệu đề xuất

- Index Incident(status, severity, opened_at), Incident(resource_type, resource_id, status), IncidentEvent(incident_id, occurred_at).

- Index RedistributionPlan(status, created_at), TransferItem(plan_id, status), SimulationRun(status, created_at), SimulationResult(run_id).

- IncidentEvent và AuditLog append-only; hạn chế xóa cứng trừ quy trình retention được nhóm xác nhận.

- JSON parameters/payload cần validate bằng schema theo ScenarioType; không chấp nhận field tùy ý làm thay đổi logic engine.

# 15. MA TRẬN TRUY VẾT VÀ KIỂM THỬ

| **FR/NFR** | **Use Case** | **Diagram / UI** | **Test Case** |
| --- | --- | --- | --- |
| FR-OPS-01..04 | UC-P4-01 | Sequence 8.1; Mockup 11.1 | TC-OPS-01..04 |
| FR-OPS-05..08 | UC-P4-02 | Sequence 8.2; Activity 9.1; State 10.1; Mockup 11.2 | TC-OPS-05..09 |
| FR-OPS-09..10 | UC-P4-03 | Activity 9.2; Class 13.1 | TC-OPS-10..12 |
| FR-OPS-11..12 | UC-P4-04 | Sequence 8.3; Activity 9.2; State 10.2 | TC-OPS-13..16 |
| FR-OPS-13..14 | UC-P4-05 | Sequence 8.4; Activity 9.3; State 10.3; Mockup 11.3 | TC-SIM-01..06 |
| FR-OPS-15..17 | UC-P4-06 | Mockup 11.3; Class 13.1 | TC-SIM-07..10 |
| NIFR-OPS-05 / NFR-SIM-01 | UC-P4-05 | Sequence 8.4; Activity 9.3 | TC-SIM-04, TC-SIM-06 |

## 15.1. Test cases đề xuất

| **Test ID** | **Tên test** | **Input / Preconditions** | **Expected Result** | **Acceptance** |
| --- | --- | --- | --- | --- |
| TC-OPS-01 | Dashboard load all sources | P1/P2/P3 trả dữ liệu hợp lệ | Màn hình hiển thị đủ KPI, Hub table và timestamp từng nguồn. | Pass nếu số liệu aggregate khớp input. |
| TC-OPS-02 | Source P3 unavailable | P3 timeout; P1/P2 bình thường | Dashboard vẫn render; khu vực Charging hiển thị stale/unavailable, không hiển thị 0 giả. | Pass nếu dữ liệu còn lại không bị mất. |
| TC-OPS-03 | Capacity warning at 80% | P1 trả Effective Utilization = 80.0%, warning=true | Hub được gắn Warning. | Pass nếu đúng ngưỡng ≥ 80%. |
| TC-OPS-04 | Zero usable capacity | Hub có usable_capacity = 0 | P4 hiển thị N/A và nhãn không tiếp nhận; không chia cho 0. | Pass nếu không phát sinh NaN/Infinity. |
| TC-OPS-05 | Create incident from fault event | Event charger fault hợp lệ | Tạo incident liên kết Hub/ChargingPoint và gửi notification. | Pass nếu lưu đúng source/event. |
| TC-OPS-06 | Deduplicate same resource fault | Hai event cùng type/resource khi incident đang mở | Append event vào incident cũ, occurrenceCount tăng. | Pass nếu không có incident trùng. |
| TC-OPS-07 | Invalid incident transition | Đổi New trực tiếp sang Closed | Hệ thống từ chối transition và giữ state. | Pass nếu trả 409/validation error. |
| TC-OPS-08 | Incident resolve without evidence | Operator resolve nhưng thiếu resolution summary | Hệ thống yêu cầu bổ sung summary/evidence. | Pass nếu không chuyển Resolved. |
| TC-OPS-09 | Reopen recurring incident | Incident Resolved nhận event mới cùng resource/type | Cho phép reopen hoặc link incident theo policy. | Pass nếu timeline giữ lịch sử cũ. |
| TC-OPS-10 | Generate redistribution candidates | Source surplus=8; target shortage=5; destination slots=4 | Transfer quantity ≤ 4; không đề xuất vượt capacity. | Pass nếu constraint guard đúng. |
| TC-OPS-11 | Exclude low-battery vehicle | Xe Available nhưng battery=20% | Xe không được đưa vào redistribution candidate. | Pass theo BR-OPS-06. |
| TC-OPS-12 | Protect source reserve | Source available=10; targetFleet+reserve requires 7 | Số xe đề xuất không làm source thấp hơn reserve. | Pass nếu remaining ≥ reserve. |
| TC-OPS-13 | Approve plan with stale snapshot | Snapshot quá freshness threshold | Approve bị chặn và yêu cầu regenerate/validate. | Pass nếu plan không chuyển Approved. |
| TC-OPS-14 | Reject plan without permission | Operator không có redistribution:approve | Trả 403; plan giữ Proposed. | Pass nếu không thay đổi status. |
| TC-OPS-15 | Partial transfer exception | Một TransferItem bị Blocked, item khác Arrived | Plan giữ In Progress hoặc chuyển exception state theo policy; không Completed sớm. | Pass nếu trạng thái phản ánh đúng. |
| TC-OPS-16 | Complete plan | Tất cả TransferItem Arrived và P1 sync successful | Plan chuyển Completed, audit được ghi. | Pass nếu mọi item và plan nhất quán. |
| TC-SIM-01 | Demand surge simulation | Scenario tăng arrivals 40% tại Metro trong 60 phút | Run Completed, kết quả có baseline, scenario và delta. | Pass nếu KPI có thể truy xuất. |
| TC-SIM-02 | Invalid parameter | arrival_increase_pct = -150 hoặc horizon <= 0 | Từ chối trước khi tạo run. | Pass nếu có lỗi field cụ thể. |
| TC-SIM-03 | Charger failure simulation | Giả lập 2/10 charger unavailable | Hypothetical charger availability giảm; không đổi P3. | Pass nếu chỉ hypothetical copy thay đổi. |
| TC-SIM-04 | Operational isolation | Chụp hash/version dữ liệu P1/P2/P3 trước và sau run | Tất cả nguồn không thay đổi bởi simulation. | Pass nếu source hashes/versions giữ nguyên. |
| TC-SIM-05 | Repeatability | Chạy 2 lần cùng snapshot/parameters/engine version | KPI và recommendation order giống nhau. | Pass nếu kết quả deterministic. |
| TC-SIM-06 | Engine failure | Inject lỗi trong time-step | Run Failed, lưu error summary; operational state không đổi. | Pass nếu không có write sang nguồn. |
| TC-SIM-07 | Review result | Run Completed | Hiển thị baseline/scenario/delta và Hub impact. | Pass nếu metric label/unit rõ. |
| TC-SIM-08 | Create plan from recommendation | Recommendation loại redistribution | Tạo Draft plan liên kết runId; phải revalidate snapshot hiện tại. | Pass nếu không auto-approve. |
| TC-SIM-09 | Save decision audit | Operator lưu decision note | Decision và audit log được lưu. | Pass nếu actor/time/reason đầy đủ. |
| TC-SIM-10 | Cancel queued run | Run đang Queued | Chuyển Cancelled; không chạy engine. | Pass nếu trạng thái và audit đúng. |

# 16. GIẢ ĐỊNH, RỦI RO VÀ VẤN ĐỀ CẦN THỐNG NHẤT

| **Mã** | **Chủ đề** | **Giả định / Quyết định tạm** | **Cần thống nhất với** |
| --- | --- | --- | --- |
| A-01 | Demand forecast | P2 chưa cung cấp endpoint cụ thể trong tài liệu hiện có; MVP có thể dùng count booking giả lập hoặc Operator nhập forecast. | P2 |
| A-02 | Vehicle movement state | P1 hiện chưa định nghĩa In Transit; P4 giữ TransferItem state, đồng bộ Hub assignment khi xác nhận đến. Cần chốt cách khóa xe trong lúc điều chuyển. | P1 + nhóm |
| A-03 | Charger data contract | P3 có UC giám sát queue và xử lý Faulty nhưng endpoint cụ thể chưa có trong phần tài liệu trích xuất. P4 cần contract read-only và event chuẩn hóa. | P3 |
| A-04 | Incident ownership | P4 quản lý incident; P1/P2/P3 vẫn chịu trách nhiệm trạng thái gốc và remediation chuyên môn của tài nguyên/nghiệp vụ. | P1/P2/P3 |
| A-05 | Severity thresholds | Capacity Warning ≥80% là ngưỡng P1; Critical ≥95% trong P4 chỉ là đề xuất có thể cấu hình. | Nhóm |
| A-06 | Simulation model | MVP dùng rule-based discrete time step; không cam kết dự đoán chính xác hành vi người dùng ngoài thực tế. | Nhóm |
| A-07 | Simulation time horizon | MVP đề xuất 30/60/120 phút và step 1 phút; điều chỉnh theo hiệu năng. | Nhóm |
| A-08 | Travel time | Thời gian điều chuyển là ước lượng từ cấu hình tuyến/zone; nếu không có dữ liệu thì UI phải gắn nhãn estimated, không khẳng định ETA thực tế. | Nhóm |

## 16.1. Rủi ro và giảm thiểu

| **Rủi ro** | **Ảnh hưởng** | **Giảm thiểu** |
| --- | --- | --- |
| Dữ liệu P1/P2/P3 không đồng bộ timestamp | Dashboard tổng hợp sai hoặc recommendation dựa trên snapshot cũ. | Lưu sourceFreshness; hiển thị stale; chặn approve khi snapshot hết hạn. |
| Điều chuyển xe làm xe bị đặt thuê đồng thời | Double allocation hoặc xe không có mặt tại Hub nguồn. | Khóa/đánh dấu transfer eligibility ở P1 theo contract; revalidate trước dispatch; dùng expected version. |
| Incident trùng lặp quá nhiều | Dashboard nhiễu, khó phân công. | Deduplicate theo resource/type/time window; lưu occurrence event. |
| Mô phỏng ghi nhầm dữ liệu thật | Lỗi nghiêm trọng ảnh hưởng vận hành. | Simulation read-only adapter; hypothetical copy riêng; test hash/version nguồn trước-sau. |
| Recommendation khó giải thích | Operator không tin hoặc không thể kiểm tra. | Lưu rationale, input metrics, constraints, engine version; cho phép xem chi tiết. |
| Phạm vi P4 chồng P1/P3 | Trùng logic và xung đột trạng thái. | Giữ rõ source-of-truth; P4 điều phối workflow, không tự đổi trạng thái nguồn. |

# 17. HƯỚNG DẪN HOÀN THIỆN CÁC SUBMISSION

## 17.1. Submission #1 - Requirement Document

- Dùng Chương 1-6 cho project context, scope, actors, FR/NFR và business rules.

- Dùng Hình 3.1 làm Use-case diagram tổng thể P4; 6 sơ đồ phân rã ở Chương 3/7 làm hình chi tiết nếu giảng viên yêu cầu.

- Dùng Chương 7 làm Use-case detail/scenario cho các UC được phân công.

## 17.2. Submission #2 - Sequence, Activity và UI

- Ưu tiên Sequence Diagram cho UC-P4-02 Incident, UC-P4-04 Redistribution và UC-P4-05 Simulation; UC-P4-01 dashboard là luồng đọc dữ liệu bổ sung.

- Activity Diagram gồm incident lifecycle, redistribution và simulation; các nhánh lỗi/dữ liệu stale cần được giữ lại.

- UI mockup gồm Dashboard, Incident Center, Simulation Workspace; nhóm cần đồng bộ layout với giao diện chung.

## 17.3. Submission #3 - Architecture, Class và Method

- Dùng Hình 12.1 làm logical architecture; khi triển khai cần bổ sung deployment view (browser, API, DB, simulator worker).

- Dùng Hình 13.1 làm Class Diagram và bảng Chương 13 làm cơ sở viết method descriptions cho từng method.

- Mô hình dữ liệu Chương 14 là logical model; kiểu dữ liệu/ORM có thể thay đổi theo stack mà nhóm chọn.

## 17.4. Final Submission và demo MVP

Một kịch bản demo gợi ý: (1) mở dashboard, chỉ ra Hub đạt 92% capacity và một charger fault; (2) mở Incident Center, acknowledge và assign incident; (3) chạy Generate Redistribution Recommendation từ Hub dư sang Hub thiếu; (4) approve và đánh dấu dispatch/arrival; (5) chạy What-if Demand Surge tại Metro +40% trong 60 phút; (6) so sánh baseline/scenario, mở recommendation và lưu quyết định. Cần chứng minh Simulation không làm thay đổi số liệu vận hành gốc.

## 17.5. Checklist trước khi nộp

- ☐ Đã thống nhất mã Hub, Vehicle, Charging Point và event contract giữa P1/P2/P3/P4.

- ☐ Đã kiểm tra các ngưỡng 80%, 25%, 95% (nếu dùng) và cách phân loại severity.

- ☐ Đã thống nhất cách khóa xe trong lúc điều chuyển do P1 chưa định nghĩa In Transit.

- ☐ Đã thống nhất dữ liệu demand forecast lấy từ P2 hay input giả lập.

- ☐ Đã test snapshot isolation bằng hash/version trước và sau simulation.

- ☐ Đã có ít nhất một test case cho từng use case và các nhánh lỗi quan trọng.

- ☐ Đã đồng bộ UI mockup với UI chung, có timestamp và trạng thái stale-data.

- ☐ Đã khai báo trung thực việc sử dụng Generative AI theo quy định đề bài.

# 18. TÀI LIỆU THAM CHIẾU VÀ KHAI BÁO SỬ DỤNG AI

## 18.1. Tài liệu tham chiếu nội bộ

- BTL_SoftwareEngineering_HK261.pdf - mô tả đề tài Smart E-Mobility Hub, yêu cầu 4 submissions, demo MVP và quy định khai báo Generative AI.

- P1_MOBILITY_HUB_VEHICLE_v2.1.docx - ranh giới P1, trạng thái Hub/Vehicle/Parking Space, Capacity Metrics, API cung cấp dữ liệu cho P4 và quy tắc xử lý xe hỏng.

- dac_ta_yeu_cau_phan_he_sac_p3_charging_v2.docx - FR Operator của P3, queue/smart charging, trạng thái cổng sạc và xử lý Faulty/restore.

## 18.2. Khai báo sử dụng Generative AI - mẫu cần nhóm tự xác nhận

> **Mẫu khai báo minh bạch**<br>Generative AI được sử dụng như công cụ hỗ trợ phân tích đề bài, đề xuất cấu trúc tài liệu P4, rà soát ranh giới nghiệp vụ với P1/P2/P3, gợi ý nội dung yêu cầu/use case và hỗ trợ tạo bản nháp diagrams/UI mockups. Người thực hiện cần tự kiểm tra, chỉnh sửa các giả định, xác nhận API và quy tắc với các thành viên phụ trách phân hệ liên quan, đồng thời tự hiểu và chịu trách nhiệm về nội dung trước khi nộp.

Không nên giữ nguyên mẫu khai báo nếu phạm vi sử dụng AI thực tế khác với nội dung trên. Hãy sửa cho đúng công cụ, phạm vi hỗ trợ và mức độ đóng góp thực tế của cá nhân.

## PHỤ LỤC A - TÓM TẮT KỊCH BẢN DEMO

| **Bước** | **Thao tác** | **Kết quả cần chứng minh** |
| --- | --- | --- |
| 1 | Mở Network Overview | Có KPI toàn mạng, Hub Warning và nguồn dữ liệu. |
| 2 | Mở incident charger/vehicle fault | Có severity, timeline, owner và thao tác acknowledge/resolve. |
| 3 | Generate redistribution | Có Hub nguồn dư, Hub đích thiếu, constraint check và số xe đề xuất. |
| 4 | Approve và track plan | Có workflow Proposed → Approved → In Progress → Completed. |
| 5 | Chạy Demand Surge Simulation | Có snapshotId, run status và kết quả baseline/scenario. |
| 6 | Review recommendation | Có rationale, decision note và chứng minh operational data không đổi. |
