# Smart E-Mobility Hub

MVP điều phối mạng Mobility Hub trong Khu đô thị ĐHQG-HCM. Sản phẩm hướng tới luồng tìm Hub/xe, đặt và trả xe, yêu cầu sạc, giám sát vận hành và chạy mô phỏng what-if. Phạm vi nghiệp vụ tổng thể được mô tả trong [P1 requirements](./docs/requirements/P1_REQUIREMENTS_SPECIFICATION.md) và [P1 use cases](./docs/use-cases/P1_MOBILITY_HUB_VEHICLE.md).

## Trạng thái hiện tại

Đang triển khai API trước. Backend P1 hiện có REST API FastAPI với dữ liệu seed lưu trong bộ nhớ:

- Hub: danh sách/tìm kiếm, chi tiết và capacity metrics.
- Vehicle: danh sách theo Hub, lọc theo loại/trạng thái, lọc xe khả dụng và kiểm tra availability cho P2.
- Parking space: danh sách, thống kê trạng thái và cập nhật bảo trì.
- Capacity: usable capacity, occupied/reserved/available, physical occupancy, effective utilization và cờ cảnh báo.
- Maintenance: chuyển xe `Available` ↔ `Maintenance`; chuyển chỗ đỗ `Available` → `Unavailable` → `Available`.

Frontend P1 đã có giao diện Student và Operator kết nối REST API. Chưa triển khai trong code hiện tại: PostgreSQL persistence/migrations, authentication/authorization, Reservation (P2), Charging (P3), Operations/Simulation (P4). Test API P1 đã được viết nhưng chưa xác nhận chạy trong môi trường hiện tại. Những domain còn lại mới là khung dự án, không đồng nghĩa chức năng đã hoàn thành.

## Công nghệ và kiến trúc mục tiêu

- Frontend mục tiêu: React, TypeScript, Vite.
- Backend: Python, FastAPI, modular monolith với REST/JSON.
- Database mục tiêu: PostgreSQL; schema và seed tối thiểu sau khi API/data contract được review.
- MVP dùng seed/simulation; không phụ thuộc IoT hay phần cứng.

Các domain dự kiến: `mobility`, `reservation`, `charging`, `operations`, `simulation`, và `shared`. Đây là ranh giới kiến trúc dự án; hiện chỉ API P1 trong `backend/mobility` có implementation.

## Chạy Mobility API (P1)

Từ thư mục `smart-e-mobility`:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
uvicorn backend.mobility.main:app --reload
```

API chạy tại `http://127.0.0.1:8000`; OpenAPI UI tại `http://127.0.0.1:8000/docs`; health check tại `http://127.0.0.1:8000/health`.

## Chạy giao diện P1

Mở terminal thứ hai từ `smart-e-mobility/frontend`:

```powershell
npm install
npm run dev
```

Vite phục vụ giao diện tại `http://localhost:5173`. Backend cần chạy đồng thời. Có thể đổi URL API bằng biến `VITE_API_BASE_URL`.

## P1 API hiện có

| Method | Endpoint | Mục đích |
|---|---|---|
| `GET` | `/api/v1/mobility/hubs` | Liệt kê Hub; hỗ trợ `search` và `sort_by_utilization`. |
| `GET` | `/api/v1/mobility/hubs/{hub_id}` | Chi tiết Hub kèm capacity metrics. |
| `GET` | `/api/v1/mobility/hubs/{hub_id}/vehicles` | Danh mục xe; hỗ trợ `available_only`, `vehicle_type`, `status`. |
| `GET` | `/api/v1/mobility/vehicles/{vehicle_id}/availability` | Kiểm tra xe có đủ điều kiện khả dụng hay không; không tạo reservation. |
| `GET` | `/api/v1/mobility/hubs/{hub_id}/parking-spaces` | Danh sách chỗ đỗ, số lượng theo trạng thái và capacity metrics. |
| `GET` | `/api/v1/mobility/hubs/{hub_id}/capacity` | Capacity metrics của một Hub. |
| `PATCH` | `/api/v1/mobility/vehicles/{vehicle_id}/status` | Cập nhật trạng thái bảo trì xe. |
| `PATCH` | `/api/v1/mobility/parking-spaces/{space_id}/status` | Cập nhật trạng thái bảo trì chỗ đỗ. |

Hai API cập nhật trạng thái nhận JSON dạng `{ "status": "Maintenance", "note": "..." }` cho xe hoặc `{ "status": "Unavailable", "note": "..." }` cho chỗ đỗ. Các giá trị trạng thái khác được mô tả trong OpenAPI schema.

## Quy tắc capacity và availability

- `usable_capacity = total_spaces - unavailable_spaces`.
- `physical_occupancy_percent = occupied / usable_capacity × 100`.
- `effective_utilization_percent = (occupied + reserved) / usable_capacity × 100`.
- `spaces_available_for_return = max(0, usable_capacity - occupied - reserved)`.
- Khi `usable_capacity = 0`, hai phần trăm trả về `null`, `capacity_status` trả về `N/A` và cảnh báo quá tải là `false`.
- Hub được đánh dấu `Capacity Warning` khi effective utilization đạt ít nhất 80%.
- Xe khả dụng khi trạng thái là `Available` và pin lớn hơn 25%; pin ≤25% có nhãn `Low Battery`.
- Chỗ `Unavailable` bị loại khỏi mẫu số capacity; chỗ `Reserved` vẫn chiếm capacity và không được tính là chỗ nhận xe trống.

## Dữ liệu demo

Seed P1 nằm trong [p1_seed.json](./database/seeds/p1_seed.json), gồm hai Hub (`HUB_METRO`, `HUB_LIBRARY`), chỗ đỗ và xe ở các trạng thái khác nhau. API nạp tệp này vào bộ nhớ khi khởi động; thay đổi qua `PATCH` không được lưu sau khi server khởi động lại. Đây chưa phải cơ chế lưu trữ production hoặc PostgreSQL seed.

## Cấu trúc repository

```text
backend/       FastAPI và các domain backend
frontend/      React + TypeScript + Vite; hiện có giao diện P1 Student/Operator
database/      Seed P1 dạng JSON; migration/PostgreSQL chưa triển khai
tests/         Test API P1; test các domain khác chưa triển khai
docs/          Requirements, use cases, diagrams và thiết kế
config/        Cấu hình dự án
```

## Kế hoạch môn học

Lịch nội bộ được ghi trong tài liệu nhóm: Submission #1 ngày 30/10, #2 ngày 06/11, #3 ngày 13/11 và final ngày 19/11/2026. Đây là lịch kế hoạch của nhóm; kiểm tra LMS để xác nhận deadline chính thức và yêu cầu nộp. README này không khẳng định deliverables đó đã hoàn thành.
