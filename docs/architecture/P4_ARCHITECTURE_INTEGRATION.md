# P4 ARCHITECTURE & SUBSYSTEM INTEGRATION SPECIFICATION

**Project:** Smart E-Mobility Hub – VNU-HCM  
**Sub-system:** P4 – Operations & What-if Simulation  
**Full Specification:** [P4_OPERATOR_SIMULATION.md](../use-cases/P4_OPERATOR_SIMULATION.md)

---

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
