# P4 DETAILED DESIGN, DIAGRAMS, UI MOCKUPS & TEST MATRIX

**Project:** Smart E-Mobility Hub – VNU-HCM  
**Sub-system:** P4 – Operations & What-if Simulation  
**Full Specification:** [P4_OPERATOR_SIMULATION.md](../use-cases/P4_OPERATOR_SIMULATION.md)

---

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
