# SOFTWARE REQUIREMENTS SPECIFICATION (SRS)
## SUB-SYSTEM P4: OPERATIONS & WHAT-IF SIMULATION
**Project:** Smart E-Mobility Hub – VNU-HCM  
**Author:** Võ Lưu Thiên Phú (P4 Owner)  
**Version:** 1.0 (05/11/2026)  
**Full Specification & Use Cases:** [P4_OPERATOR_SIMULATION.md](../use-cases/P4_OPERATOR_SIMULATION.md)

---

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
