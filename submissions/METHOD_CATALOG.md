# Thiết kế các phương thức xuất hiện trong class diagram

Tên phương thức được đối chiếu AST của mã hiện hành; chữ ký đầy đủ dưới đây bổ sung cho sơ đồ rút gọn `method()`. Mọi phương thức trên 5 sơ đồ lớp đều có mô tả. Dataclass dữ liệu không khai báo phương thức nghiệp vụ; constructor do Python sinh không được liệt kê như ca sử dụng.

## CampusApplication

Nguồn: `backend/shared/campus.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `command(self, function, internal=False)` | Mở command gate, transaction và reconcile trước khi gọi nghiệp vụ; commit hoặc rollback toàn bộ. |
| `reconcile(self, tx, until)` | Xử lý các mốc lịch, pin, no-show, starvation và escalation theo thứ tự đến until; lưu watermark. |
| `advance(self, actor, minutes)` | Staff tăng campus clock trong gate độc quyền, trả summary/events thực sự phát sinh. |
| `race(self, actor, vehicle_id)` | Hai Student dùng hai kết nối và barrier; đo winner, conflict, version và số booking sau commit. |
| `reset(self, actor)` | Xóa whitelist dữ liệu nghiệp vụ rồi seed lại trong một transaction; giữ tài khoản, phiên và audit. |

## TransactionManager

Nguồn: `backend/shared/ports.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `read(self) -> AbstractContextManager[Transaction]` | Cấp read transaction theo context manager. |
| `write(self) -> AbstractContextManager[Transaction]` | Cấp write transaction, commit thành công và rollback khi có exception. |

## Transaction

Nguồn: `backend/shared/ports.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `repo(self, entity_type: type[T]) -> Repository[T]` | Cấp repository cho dataclass được yêu cầu trong cùng transaction. |
| `lock(self, entity_type: type, *ids: str) -> None` | Yêu cầu khóa tài nguyên qua chính sách adapter; SQLite đã giữ write lock. |
| `clear_business_data(self) -> None` | Xóa danh sách bảng nghiệp vụ theo thứ tự phụ thuộc cho reset demo. |

## Repository

Nguồn: `backend/shared/ports.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `get(self, entity_id: str) -> T \| None` | Tìm bản ghi theo ID, trả None nếu chưa tồn tại. |
| `list(self, **filters: Any) -> list[T]` | Trả các bản ghi thỏa bộ lọc bằng nhau với thứ tự ổn định. |
| `add(self, entity: T) -> None` | Chèn bản ghi mới trong transaction hiện tại. |
| `save(self, entity: T) -> None` | Lưu thay đổi; từ chối sửa Audit/Snapshot. |
| `remove(self, entity_id: str) -> None` | Xóa bản ghi theo ID; từ chối xóa Audit/Snapshot qua port. |

## Passwords

Nguồn: `backend/shared/ports.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `hash(self, password: str) -> str` | Tạo salted password hash; không lưu mật khẩu rõ. |
| `verify(self, encoded: str, password: str) -> bool` | Kiểm tra mật khẩu đã nhập so với encoded hash. |

## SQLAlchemyTransactionManager

Nguồn: `backend/shared/persistence.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `initialize(self) -> None` | Tạo schema phiên bản đầu và trigger append-only cho SQLite. |
| `read(self)` | Mở transaction đọc với kết nối riêng. |
| `write(self)` | Mở transaction ghi; áp WritePolicy và ánh xạ xung đột thành DomainError. |

## WritePolicy

Nguồn: `backend/shared/persistence.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `begin(self, connection, write: bool) -> None` | BEGIN IMMEDIATE khi SQLite ghi, BEGIN khi đọc; adapter khác mở transaction thông thường. |
| `lock(self, connection, entity_type: type, ids: tuple[str, ...]) -> None` | SQLite dựa write lock; dialect khác SELECT FOR UPDATE theo ID đã sắp. |

## MobilityService

Nguồn: `backend/mobility/service.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `catalog(self, tx, actor, search='')` | Tìm Hub theo tên/địa chỉ, ẩn Hub inactive với Student và gắn capacity. |
| `rentable(self, tx, vehicle, start=None, end=None, ignore_plan=None)` | Đánh giá pin, trạng thái, Hub, interval, rental, charge và hold để trả boolean. |
| `capacity(self, tx, hub_id)` | Tính các bộ đếm chỗ, utilization và số chỗ nhận theo lịch/hold. |
| `maintenance(self, tx, actor, kind, entity_id, status, reason)` | Staff đổi trạng thái hợp lệ, kiểm tra quyền giữ, hủy queue nếu cần và ghi audit. |
| `alternatives(self, tx, hub_id, intent, vehicle_type=None)` | Chuyển trạng thái live thành đầu vào cho hàm rank_alternatives dùng chung. |
| `park_shared(self, tx, vehicle, hub_id, space_id=None, plan_id=None)` | Chọn/khóa chỗ hợp lệ hoặc dùng chỗ tạm cùng Hub, cập nhật occupant và vị trí xe. |

## AuthService

Nguồn: `backend/reservation/auth.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `register(self, tx, email, student_number, name, password)` | Chuẩn hóa email/MSSV/tên, kiểm tra unique, hash mật khẩu và tạo Student. |
| `login(self, tx, identifier, password)` | Kiểm tra password, tạo token ngẫu nhiên và lưu SHA-256 token có expiry giờ thật. |
| `authenticate(self, token)` | Đọc cookie token, xác nhận phiên chưa hết hạn và User active. |
| `logout(self, tx, actor, token)` | Thu hồi AuthSession trong DB và ghi audit. |

## ReservationService

Nguồn: `backend/reservation/service.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `create(self, tx, actor, vehicle_id, end_time, start_time=None, expected_vehicle_version=None)` | Khóa Student/xe, kiểm tra version và interval, hủy queue FLEET rồi tạo Booking. |
| `pickup(self, tx, actor, booking_id)` | Đúng chủ/giờ/Hub, tạo Rental ACTIVE, nhả chỗ và đổi Booking PICKED_UP. |
| `return_vehicle(self, tx, actor, rental_id, hub_id, parking_space_id=None, battery_percent=None)` | Đổi vị trí xe/chỗ và hoàn tất booking/rental; chuyển RENTAL charge sang FLEET hoặc auto-charge pin yếu. |
| `reserve_parking(self, tx, actor, private_vehicle_id, hub_id, end_time, start_time=None, parking_space_id=None)` | Giữ chỗ PRIVATE theo lịch, kiểm tra chủ sở hữu/interval/occupant và tạo ParkingBooking. |
| `check_in(self, tx, actor, parking_id, internal=False)` | Xác nhận xe cá nhân đến trong deadline và đặt occupant vào chỗ; linked schedule dùng cùng transaction. |
| `check_out(self, tx, actor, parking_id)` | Dừng/hủy sạc và nhả occupant, hoàn tất ParkingBooking. |
| `resume(self, tx, actor, rental_id)` | Kết thúc sạc/chờ giữa chuyến, nhả chỗ tạm; giữ Rental ACTIVE. |
| `cancel(self, tx, actor, booking_id, expired=False)` | Hủy/expire Booking RESERVED và tính lại trạng thái xe không ảnh hưởng lịch khác. |

## ChargingService

Nguồn: `backend/charging/service.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `create_instant(self, tx, actor, vehicle_type, vehicle_id, hub_id, rental_session_id=None, parking_reservation_id=None, parking_space_id=None, battery_percent=None, automatic=False)` | Kiểm tra context FLEET/RENTAL/PRIVATE, tạo QUEUED và thử allocate. |
| `scheduled(self, tx, actor, private_vehicle_id, hub_id, end_time, expected_battery_percent, start_time=None, parking_space_id=None, charging_point_id=None)` | Ghép giữ chỗ PRIVATE và cổng theo interval; thiếu cổng rollback toàn bộ. |
| `check_in(self, tx, actor, request_id, battery_percent=None)` | Xác nhận parking và pin thực tế, cấp cổng hợp lệ; lỗi hoàn tác cả check-in. |
| `ordered_queue(self, tx, hub_id)` | Sắp request QUEUED theo critical, lịch gần, bucket/FIFO và ID. |
| `allocate(self, tx, hub_id, events=None)` | Lấy lượt hợp lệ theo thứ tự, bỏ request lỗi ngữ cảnh và khởi tạo phiên ở cổng rảnh. |
| `point_status(self, tx, actor, point_id, status)` | Fault/repair cổng, giữ pin/cùng request, failover lịch/phiên và ghi incident/audit. |
| `tick(self, tx, events)` | Cộng pin từ progressed_at, xử lý đầy/hết giờ/preemption/no-show/starvation rồi allocate. |
| `stop(self, tx, actor, request_id)` | Người có quyền kết thúc ACTIVE sớm, nhả cổng và allocate lượt tiếp; không nhả chỗ PRIVATE. |
| `cancel(self, tx, actor, request_id, expired=False)` | Hủy QUEUED/SCHEDULED; lịch chưa check-in hủy cả ParkingBooking liên kết. |

## OperationsService

Nguồn: `backend/operations/service.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `dashboard(self, tx, actor)` | Đọc trạng thái cùng transaction và tổng hợp toàn mạng, gồm xe không ở Hub. |
| `report_incident(self, tx, actor, payload)` | Kiểm tra resource và gộp cùng resource/type chưa CLOSED hoặc tạo NEW với timeline. |
| `incident_action(self, tx, actor, incident_id, action, owner_id=None, resolution_summary=None, note=None)` | Kiểm tra thứ tự lifecycle, phân công staff, ghi note/summary và audit. |
| `analyze(self, tx, actor, horizon_minutes=60)` | Tính supply/demand/safety/slots và đề xuất cặp điều chuyển không dùng trùng xe. |
| `create_plan(self, tx, actor, source_hub_id, target_hub_id, vehicle_ids)` | Validate nguồn/đích/xe/dự trữ/chỗ và tạo PROPOSED chưa giữ tài nguyên. |
| `plan_action(self, tx, actor, plan_id, action)` | Supervisor approve giữ tài nguyên; dispatch recheck; cancel/reject chỉ trước xuất phát. |
| `transfer_action(self, tx, actor, plan_id, item_id, status, note=None)` | Đổi trạng thái item; arrival park xe/chỗ nguyên tử và hoàn tất plan khi mọi item ARRIVED. |
| `user_directory(self, tx, actor, search="", role=None)` | Tra cứu danh sách người dùng và hoạt động hiện tại (booking/rental/parking/charging) chỉ đọc cho staff. |

## SimulationService

Nguồn: `backend/simulation/service.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `capture(self, tx, horizon)` | Đóng băng business payload, clock capture và model parameters rồi tạo checksum snapshot. |
| `create(self, actor, input)` | Chuẩn hóa input, chạy engine thuần, xác minh isolation/source hashes, lưu COMPLETED hoặc FAILED. |
| `comparison(self, tx, actor, run_a, run_b)` | So sánh hai completed run, xác nhận cùng snapshot/nền, tính delta/count/minute/điểm phần trăm và warnings. |
| `drafts(self, tx, actor, run_id)` | Tạo/lấy lại DRAFT theo run:index; chọn xe live, giữ requested_quantity, không tự hold/approve. |

## Workspace

Nguồn: `backend/simulation/engine.py`.

| Phương thức / chữ ký | Thiết kế và kết quả |
|---|---|
| `step(self, minute, input=None)` | Tiến thời gian giả định, xử lý chuyến/đỗ/phiên/lịch/nhu cầu và xếp sạc. |
| `transfer(self, entry, index)` | Áp một điều chuyển giả định all-or-nothing, lưu outcome; không có DB handle. |
| `verify(self)` | Kiểm tra tập ID xe chung, tính duy nhất occupant, vị trí xe và cổng ACTIVE. |
