# Smart E-Mobility Hub

Hệ thống MVP điều phối mạng lưới Mobility Hub trong Khu đô thị ĐHQG-HCM, tích hợp theo kiến trúc **Modular Monolith** gồm phân hệ **P1 – Mobility Hub & Vehicle** và **P4 – Operations & What-if Simulation**, kết nối qua Adapter chuẩn hóa với dữ liệu giả lập có cấu trúc cho **P2 – Reservation & Demand** và **P3 – Smart Charging**.

Tài liệu đặc tả và thiết kế chi tiết trong [`docs/`](./docs/):
- **P1 Mobility**: [Requirements](./docs/requirements/P1_REQUIREMENTS_SPECIFICATION.md) · [Use Cases](./docs/use-cases/P1_MOBILITY_HUB_VEHICLE.md)
- **P4 Operations & Simulation**: [Requirements](./docs/requirements/P4_REQUIREMENTS_SPECIFICATION.md) · [Use Cases](./docs/use-cases/P4_OPERATOR_SIMULATION.md) · [Architecture & Integration](./docs/architecture/P4_ARCHITECTURE_INTEGRATION.md) · [Detailed Design & Statecharts](./docs/design/P4_DETAILED_DESIGN.md)

---

## 1. Trạng thái triển khai hiện tại

### P1 – Mobility Hub & Vehicle (`backend/mobility/`)
- Danh mục Hub, tìm kiếm, chi tiết và tính toán Capacity Metrics (`usable_capacity`, `physical_occupancy_percent`, `effective_utilization_percent`, `spaces_available_for_return`, `capacity_warning >= 80%`).
- Danh sách phương tiện, kiểm tra điều kiện khả dụng (`Available` và `battery > 25%`, `low_battery <= 25%`).
- Quản lý bảo trì phương tiện (`Available` ↔ `Maintenance`) và chỗ đỗ (`Available` ↔ `Unavailable`).

### P4 – Operations & What-if Simulation (`backend/operations/`, `backend/simulation/`)
- **UC-P4-01 – Network Operations Overview & Hub Operational Detail**: Tổng hợp telemetry đa nguồn (P1 Live Module, P2/P3 Seeded Adapters, P4 Incidents), kiểm tra độ tươi dữ liệu (`FRESH` / `STALE` / `UNAVAILABLE`) và tuyệt đối không hiển thị số `0` giả khi nguồn lỗi.
- **UC-P4-02 – Operational Incident Management**: Tạo sự cố thủ công, tiếp nhận domain events từ P1/P2/P3/IoT, tự động gộp trùng (`deduplication` theo `hub_id + resource_type + resource_id + incident_type` khi chưa `CLOSED`), tự động leo thang mức độ nghiêm trọng (`escalation`), quản lý vòng đời `NEW → ACKNOWLEDGED → INVESTIGATING → MITIGATED/RESOLVED → CLOSED` (hỗ trợ `Reopen` từ `RESOLVED`), lưu `IncidentEvent` timeline và không tự ý đổi trạng thái gốc của P1/P2/P3.
- **UC-P4-03 – Generate Vehicle Redistribution Plan**: Phân tích mất cân bằng cung–cầu theo công thức chuẩn (`TargetFleet`, `Surplus`, `Shortage`, `TransferQuantity`), chỉ chọn xe `Available` có `battery > 25%`, kiểm tra dự trữ an toàn tại Hub nguồn và sức chứa trả xe tại Hub đích.
- **UC-P4-04 – Approve & Track Redistribution**: Quản lý vòng đời `DRAFT → PROPOSED → APPROVED → IN_PROGRESS → COMPLETED` (kèm `Reject` / `Cancel`, đánh số `version`), kiểm tra quyền phê duyệt `SUPERVISOR` (`redistribution:approve`), theo dõi từng xe qua `TransferItem` (không tự ý thêm trạng thái `In Transit` vào P1) và giữ `p1_sync_status = PENDING` khi P1 chưa có API cập nhật vị trí xe (không báo `COMPLETED` giả).
- **UC-P4-05 – Configure & Run What-if Simulation**: Hỗ trợ 5 kịch bản chuẩn (`DEMAND_SURGE`, `HUB_CAPACITY_STRESS`, `CHARGING_DEMAND_SURGE`, `CHARGER_FAILURE`, `VEHICLE_CLUSTERING`) + `CUSTOM`; chụp `OperationalSnapshot` bất biến kèm mã băm SHA-256, chạy mô phỏng bước thời gian rời rạc trên `HypotheticalWorkspace` cô lập 100% (`0` ghi đè vào dữ liệu vận hành thật).
- **UC-P4-06 – Review Simulation Results & Decide**: So sánh KPI toàn mạng & từng Hub (`Baseline` vs `Scenario` vs `Delta`), chuỗi thời gian, khuyến nghị có giải thích (`rationale`, `constraint_checks`, `expected_impact`), lưu `SimulationDecision`, xuất báo cáo (`JSON` / `CSV` / `Markdown`) và khởi tạo `RedistributionPlan` ở trạng thái `DRAFT` (trên Snapshot thực tế mới nhất, không tự động thi hành).
- **Append-only Audit Log & Notifications**: Lưu vết bất biến mọi thao tác vận hành quan trọng kèm bộ lọc tra cứu trên giao diện.

---

## 2. Khởi chạy hệ thống

### 2.1. Backend API (Unified P1 + P4 Modular Monolith)

Từ thư mục gốc `smart-e-mobility`:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
```

- Unified API chạy tại: `http://127.0.0.1:8000`
- OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`
- *(Tùy chọn)* Chạy riêng P1 độc lập như trước: `uvicorn backend.mobility.main:app --reload`

#### Cấu hình Cơ sở dữ liệu (PostgreSQL / SQLite Fallback)
- Mặc định khi chạy local không cấu hình biến môi trường, P4 tự động khởi tạo SQLite tại `database/smart_emobility_p4.db` và nạp dữ liệu mẫu ban đầu.
- P1 lưu trạng thái Hub / xe / chỗ đỗ trong SQLite tại `database/p1_mobility.db`; có thể đổi vị trí bằng biến `P1_DATABASE_PATH`. Seed P1 chỉ được nạp khi database này chưa có dữ liệu.
- Để kết nối **PostgreSQL**, đặt biến `DATABASE_URL` và chạy script DDL tại [`database/migrations/001_p4_operations_simulation.sql`](./database/migrations/001_p4_operations_simulation.sql):

```powershell
$env:DATABASE_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/smart_emobility"
uvicorn backend.main:app --reload
```

### 2.2. Frontend Web Application (Student + Operator + Simulation)

Mở terminal thứ hai tại `smart-e-mobility/frontend`:

```powershell
npm install
npm run dev
```

- Giao diện chạy tại `http://localhost:5173` (có thể đổi địa chỉ API qua `VITE_API_BASE_URL`).
- Trên thanh bên trái (**Vai trò hiện tại – RBAC**), có thể chuyển nhanh giữa:
  - `Operator (OP-01)`: Giám sát, xử lý sự cố, lập kế hoạch, chạy mô phỏng.
  - `Supervisor (SUP-01)`: Có thêm quyền `redistribution:approve` để phê duyệt / từ chối kế hoạch điều phối.
  - `Sinh viên (SV)`: Giao diện khám phá Hub, xe khả dụng và sơ đồ chỗ đỗ P1.

### 2.3. Chạy Kiểm thử tự động & Build kiểm chứng

```powershell
# Chạy toàn bộ 37 bài test tự động (17 test P1 + 20 test đơn vị & tích hợp P4)
python -m pytest tests -v

# Kiểm tra TypeScript & build bundle giao diện
cd frontend
npm run build
```

---

## 3. Danh mục REST API

### 3.1. P1 – Mobility API (`/api/v1/mobility`)
| Method | Endpoint | Mục đích |
|---|---|---|
| `GET` | `/api/v1/mobility/hubs` | Danh sách Hub kèm Capacity Metrics |
| `GET` | `/api/v1/mobility/hubs/{hub_id}` | Chi tiết một Hub |
| `GET` | `/api/v1/mobility/hubs/{hub_id}/vehicles` | Danh sách xe tại Hub |
| `GET` | `/api/v1/mobility/vehicles/{vehicle_id}/availability` | Kiểm tra xe đủ điều kiện cho thuê |
| `GET` | `/api/v1/mobility/hubs/{hub_id}/parking-spaces` | Danh sách chỗ đỗ và thống kê trạng thái |
| `GET` | `/api/v1/mobility/hubs/{hub_id}/capacity` | Capacity Metrics của Hub |
| `PATCH` | `/api/v1/mobility/vehicles/{vehicle_id}/status` | Chuyển trạng thái bảo trì xe (`Available` ↔ `Maintenance`) |
| `PATCH` | `/api/v1/mobility/parking-spaces/{space_id}/status` | Khóa/mở bảo trì chỗ đỗ (`Available` ↔ `Unavailable`) |

### 3.2. P4 – Operations API (`/api/v1/operations`)
| Method | Endpoint | Mục đích |
|---|---|---|
| `GET` | `/api/v1/operations/network/overview` | Dashboard tổng quan mạng lưới, bộ lọc & độ tươi nguồn dữ liệu |
| `GET` | `/api/v1/operations/hubs/{hub_id}/status` | Chi tiết vận hành đa nguồn của một Hub |
| `GET` | `/api/v1/operations/incidents` | Danh sách và tìm kiếm Incident |
| `POST` | `/api/v1/operations/incidents` | Tạo Incident thủ công (kèm deduplication) |
| `POST` | `/api/v1/operations/incidents/events` | Tiếp nhận sự kiện từ P1/P2/P3/IoT (deduplication & auto-escalation) |
| `GET` | `/api/v1/operations/incidents/{incident_id}` | Chi tiết Incident và Timeline `IncidentEvent` |
| `PATCH` | `/api/v1/operations/incidents/{incident_id}` | Chuyển trạng thái / phân công / leo thang / đóng / mở lại Incident |
| `POST` | `/api/v1/operations/redistribution/recommendations` | Phân tích mất cân bằng đội xe và sinh đề xuất điều chuyển |
| `GET` | `/api/v1/operations/redistribution-plans` | Danh sách kế hoạch điều phối |
| `POST` | `/api/v1/operations/redistribution-plans` | Tạo kế hoạch điều phối (`DRAFT` hoặc `PROPOSED`) |
| `GET` | `/api/v1/operations/redistribution-plans/{plan_id}` | Chi tiết kế hoạch và các `TransferItem` |
| `PUT` | `/api/v1/operations/redistribution-plans/{plan_id}` | Chỉnh sửa kế hoạch (tăng `version`, reset phê duyệt nếu cần) |
| `PATCH` | `/api/v1/operations/redistribution-plans/{plan_id}/status` | Gửi duyệt, phê duyệt (`SUPERVISOR`), từ chối, xuất phát, hoàn tất, hủy |
| `PATCH` | `/api/v1/operations/redistribution-plans/{plan_id}/items/{item_id}` | Cập nhật tiến độ từng xe (`DISPATCHED`, `IN_PROGRESS`, `ARRIVED`, `BLOCKED`) |
| `GET` | `/api/v1/operations/audit-logs` | Tra cứu nhật ký kiểm toán bất biến |
| `GET` | `/api/v1/operations/notifications` | Danh sách thông báo cảnh báo vận hành |

### 3.3. P4 – What-if Simulation API (`/api/v1/simulations`)
| Method | Endpoint | Mục đích |
|---|---|---|
| `GET` | `/api/v1/simulations/templates` | Lấy danh sách 5 mẫu kịch bản What-if chuẩn |
| `GET` | `/api/v1/simulations` | Lịch sử các lượt chạy mô phỏng |
| `POST` | `/api/v1/simulations` | Chụp Snapshot bất biến và chạy kịch bản What-if cô lập |
| `GET` | `/api/v1/simulations/{run_id}` | Trạng thái và thông tin kiểm chứng cô lập của lượt chạy |
| `GET` | `/api/v1/simulations/{run_id}/results` | Kết quả KPI `Baseline` vs `Scenario`, chuỗi thời gian & khuyến nghị |
| `POST` | `/api/v1/simulations/{run_id}/cancel` | Hủy lượt chạy đang ở trạng thái `QUEUED` / `RUNNING` |
| `POST` | `/api/v1/simulations/{run_id}/decisions` | Lưu quyết định đánh giá của Operator |
| `POST` | `/api/v1/simulations/{run_id}/recommendations/{rec_id}/create-plan-draft` | Tạo `RedistributionPlan` nháp (`DRAFT`) từ khuyến nghị mô phỏng |
| `GET` | `/api/v1/simulations/{run_id}/export` | Xuất báo cáo so sánh (`format=json\|csv\|markdown`) |

---

## 4. Kịch bản Demo MVP 10 Bước

1. **Mở Dashboard tổng quan (`Tổng quan Mạng lưới`)**: Quan sát 4 Hub Active / 1 Hub Inactive (`HUB_SERVICE`), số lượng xe theo trạng thái, chỗ đỗ, trụ sạc P3, hàng đợi ưu tiên, cờ độ tươi dữ liệu (`FRESH`) và nhấn vào `HUB_METRO` để mở chi tiết vận hành Hub.
2. **Tạo hoặc tiếp nhận Incident (`Quản lý Sự cố`)**: Nhấn **+ Tạo Incident thủ công** hoặc **⚡ Nhận Event P1/P3/IoT** cho trụ sạc `CP-MET-03`; gửi lặp lại cùng tài nguyên để thấy cơ chế **Deduplication** tăng `occurrence_count` và tự động nâng mức độ nghiêm trọng.
3. **Xử lý vòng đời Incident**: Thực hiện lần lượt `Acknowledge` → `Bắt đầu Investigating` → `Đánh dấu Resolved` (nhập `Evidence Note` + `Resolution Summary`) → `Đóng Incident (Close)` (nhập `Root Cause`). Kiểm tra dữ liệu P1 không bị ghi đè trái phép.
4. **Sinh đề xuất điều phối xe (`Điều phối Đội xe`)**: Nhấn **Phân tích mất cân bằng** với Horizon `60 phút` để xem bảng tính `TargetFleet`, `Surplus`, `Shortage` và đề xuất chuyển xe đủ điều kiện (`Available`, pin `> 25%`) từ Hub dư xe sang Hub thiếu xe.
5. **Tạo và gửi phê duyệt kế hoạch**: Nhấn **Tạo & Gửi phê duyệt (Proposed)** trên thẻ đề xuất để sinh `RedistributionPlan` kèm các `TransferItem`.
6. **Phê duyệt và theo dõi điều chuyển**: Chuyển vai trò ở thanh bên trái sang **Supervisor (SUP-01)** → nhấn **Phê duyệt (Approve)** → nhấn **Xuất phát điều chuyển (Dispatch)** → xác nhận **Xác nhận đến đích** cho từng xe và quan sát cảnh báo **P1 Sync = PENDING** (không báo `COMPLETED` giả khi P1 chưa xác nhận đổi Hub).
7. **Cấu hình và chạy kịch bản What-if (`Mô phỏng What-if`)**: Chọn mẫu **Demand Surge** hoặc **Charger Failure**, điều chỉnh tham số và nhấn **Chạy mô phỏng What-if ngay**.
8. **Phân tích kết quả Baseline vs Scenario**: Xem huy hiệu chứng nhận cô lập (`SHA-256 Pre == Post`), bảng đối chiếu KPI toàn mạng, tác động từng Hub, diễn biến theo bước thời gian và nhấn **Export Markdown / CSV / JSON**.
9. **Lưu quyết định & tạo Plan Draft từ Simulation**: Lưu `SimulationDecision`, sau đó nhấn **+ Tạo Redistribution Plan Draft** trên khuyến nghị `REDISTRIBUTION` để sinh kế hoạch ở trạng thái `DRAFT` trên Snapshot thực tế mới nhất.
10. **Kiểm tra Nhật ký Kiểm toán (`Nhật ký Kiểm toán`)**: Tra cứu toàn bộ bản ghi bất biến (`INCIDENT_*`, `PLAN_*`, `SIMULATION_*`) kèm JSON `old_value → new_value`.
