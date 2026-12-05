# Submission #3 — Kiến trúc, thiết kế lớp và kiểm thử

**Smart E-Mobility Hub — VeloHub** · Lớp **TN01** · Giảng viên: **TS. Nguyễn Thành Công**  
Thành viên: **Võ Lưu Thiên Phú (2412693), Trần Minh Thuật (2413393), Trần Quốc Trung (2413715), Hoàng Minh Hải (2410898)** · Cập nhật ngày 03/12/2026 (đồng bộ mã nguồn VeloHub & hoàn thiện sơ đồ lớp P4).

## 1. Các quyết định kiến trúc

Chọn modular monolith để bốn phân hệ dùng chung transaction và có thể trình bày/kiểm thử trên một máy. Các domain không gọi HTTP vòng lại chính ứng dụng và không commit lồng nhau. FastAPI là HTTP boundary; React là client; SQLAlchemy Core là adapter persistence; SQLite file cung cấp lưu trữ qua các lần chạy. Dữ liệu seed phục vụ khởi tạo, không phải database giả trong bộ nhớ.

| Quyết định | Lý do | Đánh đổi và giới hạn |
|---|---|---|
| Một backend, bốn service nghiệp vụ | Đơn giản tích hợp, cập nhật nhiều tài nguyên nguyên tử | Chưa có triển khai phân tán/HA |
| Dataclass + repository/transaction ports | Nghiệp vụ không phụ thuộc framework/DBMS | Cần adapter/migration và kiểm thử riêng khi đổi DB |
| SQLite WAL + BEGIN IMMEDIATE | Có một writer, recheck sau khóa, không double allocation | Ghi bị tuần tự hóa ở DB, không phù hợp mục tiêu nhiều writer quy mô lớn |
| Session cookie và server-side authorization | Quyền không do frontend tự chọn; logout có hiệu lực | Scope demo chưa có reset mật khẩu/SSO/email xác minh |
| Worker và persisted campus clock | Tái hiện expiry, sạc và escalation đúng mốc | DemoCoordinator là gate một process, không điều phối nhiều worker |
| Engine What-if thuần trên deep copy | Không truyền DB handle, kiểm chứng isolation và danh tính xe | Mô hình tất định với giả định đơn giản, chưa hiệu chuẩn dữ liệu thật |
| DRAFT sau mô phỏng | Con người review trạng thái live và phê duyệt | Lợi ích mô phỏng không tự bảo đảm live còn đủ xe/chỗ |

## 2. Deployment view

![Deployment view](diagrams/plantuml/DEPLOYMENT.png)

PlantUML và Mermaid: [DEPLOYMENT.puml](diagrams/plantuml/DEPLOYMENT.puml), [DEPLOYMENT.mmd](diagrams/mermaid/DEPLOYMENT.mmd).

Demo build: trình duyệt truy cập `127.0.0.1:8000`; FastAPI phục vụ React dist cùng origin và API. Dev: Vite `127.0.0.1:5173` proxy `/api` và `/health` sang backend. Cookie không chứa role hay mật khẩu; DB lưu hash token. Tệp SQLite/WAL nằm ở thư mục database. Chỉ dùng một backend worker với Demo Lab.

Khi triển khai ngoài máy cá nhân cần cấu hình HTTPS, COOKIE_SECURE, origin phù hợp, thông tin kết nối/secrets, backup và giám sát; đó là hướng triển khai tiếp, không giả là những hạng mục đã vận hành ở MVP.

## 3. Development / Implementation view

![Implementation view](diagrams/plantuml/DEVELOPMENT.png)

Nguồn cặp: [DEVELOPMENT.puml](diagrams/plantuml/DEVELOPMENT.puml), [DEVELOPMENT.mmd](diagrams/mermaid/DEVELOPMENT.mmd).

| Thư mục | Trách nhiệm | Người phụ trách đọc |
|---|---|---|
| backend/mobility | Hub/Vehicle/Space, capacity, availability, maintenance, redirect | Người 1 |
| backend/reservation | User/session, auth, booking/rental/parking và quyền sở hữu | Người 2 |
| backend/charging | Cổng, request/session, lịch, queue, priority/ETA, failover | Người 3 |
| backend/operations | Dashboard, incident, kế hoạch và tiến độ điều chuyển | Người 4 |
| backend/simulation | Snapshot, engine thuần, kịch bản, KPI, A/B và draft | Người 4, review luật cùng Người 1–3 |
| backend/shared | HTTP helpers, ports, persistence/WritePolicy, hash mật khẩu, seed, clock/transaction | Cả nhóm |
| backend/app.py, backend/main.py | Chọn adapter, gắn router, lifespan/worker, CORS/error mapping và static frontend | Cả nhóm |
| frontend/src/student | Login, Explore, Journeys, Charging; màn hình sạc dùng lại cho staff | Người 1–3 |
| frontend/src/operator | Dashboard, Incidents, Plans và AuditPage | Người 4 |
| frontend/src/simulation | What-if và A/B | Người 4 |
| frontend/src/shared | API/DTO, hooks, UI, map, DemoLab và styles | Cả nhóm |
| tests/mobility, reservation, charging, operations, simulation, integration | Kiểm thử tương ứng module và các hành trình xuyên phân hệ | Theo module |

Mỗi module backend đặt `models.py`, `schemas.py`, `router.py` và `service.py` cạnh nhau. Đọc từ router → schema → service → models/rules; phần DB được gọi qua transaction/repository ports trong shared. Models là dataclass; service không chứa SQL hay phụ thuộc FastAPI. Các module vẫn có thể phối hợp trong cùng một transaction qua CampusApplication.

Entry point: `backend.main:app`. Không tạo DB tại thời điểm import; lifespan initialize schema, seed tài khoản/tài nguyên nếu trống rồi khởi động worker. Khi shutdown dừng worker và dispose engine.

## 4. Thiết kế dữ liệu và transaction

User liên kết AuthSession; User/Vehicle/Hub liên kết Booking; một Booking pickup tạo một Rental. PrivateVehicle thuộc Student, ParkingBooking giữ Space. ChargeRequest có context và link rental/parking tùy loại; nhiều ChargeSession có thể thuộc cùng request do failover, mỗi thời điểm tối đa một phiên ACTIVE cho một xe/cổng. Plan gồm TransferItem giữ xe và chỗ đích. Snapshot đóng băng payload/model/checksum; SimulationRun lưu input/result/hash/isolation; Audit chỉ thêm.

FK và unique/check ràng buộc dữ liệu cơ bản trong DB. Ràng buộc lịch chồng và cross-table được recheck bên trong write transaction. Ví dụ, đặt cặp đỗ+sạc không gọi hai API riêng từ frontend; một API gọi hai service trong cùng transaction. Khi tìm cổng thất bại sau khi tạo parking, exception rollback parking và audit trước đó. Arrival cũng đổi xe/chỗ/item cùng transaction trước khi có thể hoàn tất plan.

`WritePolicy` chứa nhánh SQLite và khóa dòng DBMS khác; service chỉ gọi `tx.lock`. Thứ tự khóa và serialization phải được rà lại khi dùng PostgreSQL: driver, kiểu dữ liệu JSON/text, migration, unique/exclusion cho lịch nếu bổ sung, mức isolation, retry serialization/deadlock, seed và concurrency suite. `metadata.create_all` tạo schema ban đầu, không phải công cụ migrate schema đã chạy; version đầu lưu trong `schema_versions`.

## 5. Class diagram và thiết kế phương thức

| Hình | Trách nhiệm |
|---|---|
| CLASS-CORE | CampusApplication, transaction/repository/password ports, SQLAlchemyTransactionManager và WritePolicy |
| CLASS-P1 | MobilityService, Hub, Vehicle, Space |
| CLASS-P2 | AuthService, ReservationService, User/AuthSession, Booking/Rental/ParkingBooking/PrivateVehicle |
| CLASS-P3 | ChargingService, Request/Session/Point và các liên kết ngữ cảnh |
| CLASS-P4 | Operations/Simulation services, Workspace, Incident/Plan/TransferItem/Snapshot/Run |

Mỗi hình có PlantUML/Mermaid trong [danh mục sơ đồ](diagrams/README.md). Phương thức trong hình rút gọn `name()` cho dễ đọc; **chữ ký đầy đủ và mô tả của tất cả phương thức trong hình** nằm trong [METHOD_CATALOG.md](METHOD_CATALOG.md), được ghép vào PDF mẫu Submission #3/final. Chữ ký và tên phương thức được đối chiếu với mã hiện hành.

Repository/Transaction là Protocol Python (structural typing), không bắt buộc các adapter phải kế thừa trực tiếp. Mối realization trong sơ đồ diễn tả việc thỏa giao diện. Các dataclass chỉ mô tả dữ liệu; không gán cho chúng nghiệp vụ chưa được implement.

![CLASS-P4 — Phân hệ P4: Operations & What-if Simulation](diagrams/plantuml/CLASS-P4.png)

![CLASS-CORE — Kiến trúc Ports, Transaction và Composition](diagrams/plantuml/CLASS-CORE.png)

![CLASS-P1 — Phân hệ P1: Tài nguyên Hub, Xe và Khả dụng](diagrams/plantuml/CLASS-P1.png)

![CLASS-P2 — Phân hệ P2: Identity, Booking và Rental](diagrams/plantuml/CLASS-P2.png)

![CLASS-P3 — Phân hệ P3: Lịch, Hàng chờ và Phiên sạc](diagrams/plantuml/CLASS-P3.png)

## 6. Thuật toán và bất biến cần trình bày

Sạc: priority tuple xét critical, upcoming booking, bucket pin/anti-starvation, FIFO và ID. ETA dùng mô phỏng phân bổ trên pool/các lịch, không lấy queue length chia số cổng một cách tùy ý. Reconcile dùng watermark và các thời điểm sự kiện để tiến pin đúng thời gian ACTIVE; stop/fault không hoàn tác pin đã nạp.

Điều chuyển: supply đủ điều kiện, demand từ profile, reserve=1; lựa chọn không lặp xe; approve giữ cả nguồn/đích, dispatch kiểm tra lại, arrival nhất quán vị trí và occupant. Tổng đội xe bao gồm cả xe ngoài Hub khi đang đi/chuyển.

What-if: snapshot và hai workspace độc lập; nhu cầu chỉ tiêu thụ xe thực trong workspace, không tạo thêm ID xe chung. Existing rental có một lượt trả giả định; xe cá nhân không biến thành xe chung. A/B cùng snapshot/model/config; apply pre-transfer một lần theo phút; giữ outcome khi không áp dụng được. Hash nghiệp vụ loại report/audit/clock để kiểm tra đúng đối tượng. Gate demo ngăn lệnh ghi khác trong lúc đo; ngoài demo có thể có live changes hợp lệ từ tác vụ khác.

Smart redirect dùng Haversine và công thức 50% distance, 35% resource, 15% low congestion. Chỉ làm tròn khi trả DTO; sắp theo giá trị thô để tránh đổi thứ hạng do làm tròn. API live và mô phỏng dùng chung hàm thuần, chỉ khác adapter trạng thái đầu vào.

## 7. Chiến lược kiểm thử và bằng chứng

Integration tests dùng SQLite file riêng cho từng case, không dùng chung StaticPool memory để giả lập concurrency. TestClient có cookie riêng cho Student/Operator/Supervisor. Test restart dùng cùng file qua hai lifespan. Race dùng barrier và hai kết nối; đọc lại DB để kiểm chứng đúng một booking và version. Các test rollback kiểm tra dữ liệu sau exception, không chỉ kiểm tra HTTP status.

| Nhóm case | Trường hợp đại diện | Thư mục |
|---|---|---|
| P1 và luật thuần | Canonical checksum và điều kiện tài nguyên được đối chiếu qua các hành trình | tests/mobility, tests/integration |
| Auth/P2 | Không giả role/owner, cookie/Origin/logout, salted hash, lịch chạm biên, race/no-show | tests/reservation |
| P3 | Paired rollback, pin đầy giữ chỗ, failover, lịch hết giờ, queued rentable, priority | tests/charging |
| P4 operations | Incident dedup/escalation/lifecycle, approve/dispatch/arrival/rollback | tests/operations |
| What-if | 5 kịch bản, A/B/draft, engine failure, snapshot và live/simulation parity | tests/simulation |
| Tích hợp/storage | Journey, RENTAL→FLEET, restart, audit/reset, transaction/cache | tests/integration |

Kết quả thực tế và môi trường chạy: [VALIDATION.md](VALIDATION.md), JSON trong `submissions/assets/test-results`. Browser automation kiểm tra chuỗi thao tác và body overflow; không thay thế toàn bộ usability test thủ công. Chỉ tuyên bố đạt các case đã chạy. PostgreSQL, IoT, nhiều worker, mất điện giữa giao dịch và triển khai Internet chưa nằm trong bằng chứng của bản MVP.

Hai mục tiêu hiệu năng gốc cần kết quả benchmark riêng; fixture chức năng không tự chứng minh tải 50 client/10 Hub. Tài liệu đo phải ghi rõ cách tạo tải, môi trường, số mẫu, mean/p95 và phần đo của scheduler; khi không đạt phải công bố, không sửa số liệu.
