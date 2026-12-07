# Smart E-Mobility Hub

Hệ thống MVP điều phối mạng lưới Mobility Hub trong Khu đô thị ĐHQG-HCM, gồm **P1 – Mobility Hub & Vehicle**, **P2 – Reservation & Parking**, **P3 – Smart Charging** và **P4 – Operations & What-if Simulation**. Backend FastAPI chia theo module nghiệp vụ, frontend React/TypeScript responsive, dữ liệu lưu bền vững bằng **SQLite + SQLAlchemy Core**.

Đặc tả và báo cáo: [Báo cáo Tổng hợp (PDF)](submissions/report.pdf) · [Submission #1](submissions/Submission1.md) · [Submission #2](submissions/Submission2.md) · [Submission #3](submissions/Submission3.md). Hướng dẫn đầy đủ: [RUN_AND_DEMO.md](RUN_AND_DEMO.md).

---

## 1. Trạng thái triển khai hiện tại

### P1 – Mobility Hub & Vehicle (`backend/mobility/`)

- Danh mục Hub (ĐHQG-HCM & Quận 10), bản đồ tương tác Leaflet/OpenStreetMap (zoom, pop-up, định vị vị trí hiện tại, fallback SVG), tìm kiếm, thanh chuyển nhanh Hub theo khu vực và capacity metrics; cảnh báo mức sử dụng từ 80%.
- Khả dụng xét loại xe, pin >25%, khoảng giờ (kèm chọn nhanh thời lượng & gợi ý xe pin cao nhất), booking/rental/sạc và hold điều chuyển.
- Bảo trì tài nguyên, giao diện Dark/Light mode, tìm nhanh `Ctrl+K`, biểu đồ so sánh sử dụng/xuất CSV cho điều hành và gợi ý tối đa hai Hub thay thế cho pickup/return/charging.

### P2 – Reservation & Parking (`backend/reservation/`)

- Đăng nhập/đăng ký Student, session cookie, quyền sở hữu kiểm tra ở backend; Operator/Supervisor được seed.
- Đặt/hủy/nhận/trả xe, no-show, đỗ cá nhân và resume sau sạc giữa chuyến.
- Recheck/version và transaction chống cấp trùng khi hai người tranh cùng xe.

### P3 – Smart Charging (`backend/charging/`)

- Sạc FLEET/RENTAL/PRIVATE, đặt cặp chỗ đỗ+cổng sạc nguyên tử, lịch và hàng chờ.
- Ưu tiên critical/lịch gần/pin/FIFO, chống chờ lâu, ETA và tiến độ pin giả lập.
- Fault/failover giữ request và SoC; xe cá nhân sạc đầy vẫn chiếm chỗ đến khi checkout.

### P4 – Operations & What-if Simulation (`backend/operations/`, `backend/simulation/`)

- Dashboard (kèm biểu đồ so sánh sức chứa, lọc xe, xuất CSV), tra cứu người dùng read-only (`/operations/user-directory`), incident dedup/escalation/lifecycle (hỗ trợ sinh viên báo sự cố nhanh qua `/operations/student-incidents`), audit và kế hoạch điều chuyển.
- Supervisor duyệt → giữ tài nguyên → dispatch → xác nhận từng xe đến đích.
- Năm kịch bản What-if trên snapshot riêng, KPI, A/B cùng đầu vào, export JSON và draft chờ review.

### Cấu trúc mã nguồn

```text
backend/
  mobility/       # Người 1
  reservation/    # Người 2, gồm auth
  charging/       # Người 3
  operations/    # Người 4
  simulation/    # Người 4
  shared/         # Transaction/DB adapter, HTTP helpers, clock, seed
  app.py          # Ghép các router, lifespan/worker và frontend build
  main.py         # Entry point Uvicorn
frontend/src/
  student/        # Login, Explore, Journeys, Charging
  operator/       # Dashboard, Incidents, Plans
  simulation/     # What-if
  shared/         # API/DTO, hooks, UI và styles
tests/
  mobility/ reservation/ charging/ operations/ simulation/ integration/
submissions/      # Markdown, PDF/DOCX, diagram sources, hình và kết quả
```

Trong mỗi module backend: `router.py` nhận request → `schemas.py` kiểm tra input → `service.py` xử lý nghiệp vụ → `models.py` mô tả dữ liệu. Luật thuần đặt cạnh module. Service gọi repository/transaction ports; SQL và cơ chế khóa nằm trong `shared/persistence.py` để có thể thay DBMS mà không rải SQL trong nghiệp vụ. PostgreSQL chưa được chạy kiểm chứng.

---

## 2. Khởi chạy hệ thống

### 2.1. Backend API

Từ gốc repo, dùng Python 3.13. Ví dụ Bash/Zsh trên Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
export DISABLE_SQLALCHEMY_CEXT=1
python -m pip install --no-binary=sqlalchemy -r backend/requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

SQLite tự khởi tạo tại `database/campus.sqlite`, không cần cài dịch vụ DB riêng. Dữ liệu tồn tại qua các lần dừng/chạy. Mỗi lần ghi dùng một transaction ngoài cùng; SQLite dùng `BEGIN IMMEDIATE` trong adapter. Chỉ chạy một backend worker khi demo.

### 2.2. Frontend Web Application

Ở terminal khác, từ gốc repo:

```bash
cd frontend
npm ci --ignore-scripts --no-audit --no-fund
npm run build
```

Mở **http://127.0.0.1:8000** để dùng cả UI/API. Khi phát triển có thể chạy `npm run dev` trong `frontend`, mở cổng5173; Vite proxy API về8000. Với Windows PowerShell/CMD, dùng các lệnh tương đương trong [RUN_AND_DEMO.md](RUN_AND_DEMO.md).

Tài khoản seed (cùng mật khẩu **Campus@123**):

| Vai trò | Email |
|---|---|
| Student | student@campus.demo |
| Operator | operator@campus.demo |
| Supervisor | supervisor@campus.demo |

### 2.3. Kiểm thử và build kiểm chứng

```bash
python -m pip install --no-binary=sqlalchemy -r tests/requirements.txt
python -m pytest -q
npm --prefix frontend run build
```

Tests dùng DB file riêng; không sửa DB demo. Kết quả và giới hạn đo được ghi trong [VALIDATION.md](submissions/VALIDATION.md). Đo tải tùy chọn: `python tests/integration/benchmark.py`; script tự tạo tài khoản/phiên và tải HTTP trên DB riêng.

---

## 3. Danh mục REST API

OpenAPI đầy đủ khi backend chạy: **http://127.0.0.1:8000/docs**. Nghiệp vụ yêu cầu session cookie; quyền và ownership được kiểm tra ở server.

| Nhóm | Endpoint tiêu biểu | Chức năng |
|---|---|---|
| Auth | POST `/api/v1/auth/login` | Đăng nhập; cùng nhóm có register/me/logout |
| P1 | GET `/api/v1/mobility/hubs` | Tìm Hub và capacity |
| P1 | GET `/api/v1/mobility/hubs/{id}/vehicles` | Xe khả dụng; endpoint alternatives cung cấp gợi ý Hub |
| P2 | POST `/api/v1/reservations/vehicles` | Đặt xe |
| P2 | POST `/api/v1/reservations/vehicles/{id}/pickup` | Nhận xe, tạo Rental |
| P2 | POST `/api/v1/rental-sessions/{id}/return` | Trả xe/kết thúc chuyến |
| P3 | POST `/api/v1/charging/requests`, `/api/v1/charging/scheduled-requests` | Sạc ngay hoặc đặt lịch ghép |
| P3 | GET `/api/v1/charging/hubs/{id}/queue` | Queue, lý do ưu tiên và ETA |
| P4 | GET `/api/v1/operations/network/overview` | Dashboard mạng lưới |
| P4 | POST `/api/v1/operations/incidents` | Tạo/gộp sự cố |
| P4 | POST `/api/v1/operations/redistribution-plans` | Lập kế hoạch điều chuyển |
| What-if | POST `/api/v1/simulations`, GET `/api/v1/simulations/compare` | Chạy kịch bản và so sánh A/B |
| Demo | POST `/api/v1/demo/clock/advance`, `/api/v1/demo/reset` | Tăng campus clock, reset fixture |

---

## 4. Kịch bản Demo MVP 10 bước

1. Build frontend, chạy backend; đăng nhập Operator và reset dữ liệu trong Demo Lab.
2. Mở cửa sổ/profile khác, đăng nhập Student có sẵn.
3. Tìm Metro, xem xe/pin/capacity và giữ EV-001.
4. Mở Chuyến đi, nhận xe; chỉ ra Rental ACTIVE và chỗ nguồn được nhả.
5. Đỗ tạm để sạc rồi trả/resume; giải thích khác nhau giữa chuyến đi và phiên sạc.
6. Đặt cặp đỗ+sạc cho xe cá nhân, check-in pin99; tăng1 phút, thấy đầy pin nhưng vẫn chiếm chỗ, rồi checkout.
7. Operator chạy thử tranh chấp: một200, một409; tăng15 phút để thấy no-show.
8. Báo cổng hỏng, xem failover và Incident; xử lý lifecycle, không nhầm đóng incident với sửa cổng.
9. Operator tạo kế hoạch; Supervisor duyệt; dispatch và xác nhận từng xe đến đích.
10. Chạy What-if A/B cùng snapshot, đọc KPI và tạo draft; giải thích draft chưa giữ tài nguyên.

Chi tiết thao tác và reset giữa các lượt: [RUN_AND_DEMO.md](RUN_AND_DEMO.md).

## 5. Báo cáo và sơ đồ

- [Báo cáo Tổng hợp Chính thức (PDF)](submissions/report.pdf): bản LaTeX gộp đủ 4 phần (#1–#3, Working Demo P1–P4, Khai báo AI và Tài liệu tham khảo).
- [Submission #1](submissions/Submission1.md): context, requirements, use cases và [quy tắc nghiệp vụ](submissions/APPENDIX_RULES.md).
- [Submission #2](submissions/Submission2.md): UI, sequence/activity/state diagrams.
- [Submission #3](submissions/Submission3.md): architecture, class diagrams, [method descriptions](submissions/METHOD_CATALOG.md) và kiểm thử.
- [Submission #final (Markdown)](submissions/Submission4_Final.md).
- [Danh mục diagram](submissions/diagrams/README.md): mỗi hình có `.puml`/`.mmd` và PNG tương ứng.
- [Báo cáo gặp thầy mẫu](submissions/BAO_CAO_GAP_THAY_MAU.md).

Các file `.sample` là bản nhóm cần biên tập, điền thông tin thật, đọc/check code và tự chạy/chụp ảnh trước khi nộp. Thiết bị và demand là giả lập; mức hỗ trợ AI được khai báo trong báo cáo final.
