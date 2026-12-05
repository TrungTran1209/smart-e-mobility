# Phụ lục quy tắc nghiệp vụ và tích hợp

Ngày cập nhật: 28/11/2026. Nhánh: `mvp_demo`. Phạm vi được nhóm chấp thuận: SQLite persistent, đăng nhập thật, đăng ký Student, đủ P1–P4, Demo Lab, What-if A/B và Smart Hub Redirect. Phụ lục này là quy tắc hiện hành dùng để đối chiếu yêu cầu, code và demo.

## 1. Kiến trúc và ownership

| Phần | Chủ trì | Backend | Frontend |
|---|---|---|---|
| P1 | Người 1 | mobility/ | student/Explore.tsx, shared/CampusMap.tsx |
| P2 và auth | Người 2 | reservation/ | student/Login.tsx, student/Journeys.tsx |
| P3 | Người 3 | charging/ | student/Charging.tsx, dùng chung với staff |
| P4 | Người 4 | operations/, simulation/ | operator/, simulation/ |
| Tích hợp | Cả nhóm | app.py, shared/ | App.tsx, shared/ |

Kiến trúc là modular monolith, một tiến trình backend trong demo. Các tệp service/models/rules không import SQLAlchemy, sqlite3 hoặc FastAPI; router/schema chịu trách nhiệm HTTP, shared/persistence.py chịu trách nhiệm DB. `TransactionManager`, `Transaction`, `Repository` và `Passwords` là các port. Composition root `backend/app.py` chọn adapter. Một request ghi có một transaction ngoài cùng; service con không commit. Các đối tượng nghiệp vụ là dataclass, không phải SQLAlchemy ORM model.

SQLite mặc định: `database/campus.sqlite`; dữ liệu tồn tại sau khi đóng trình duyệt, dừng server và khởi động lại. Seed chỉ thêm fixture khi trống, không ghi đè dữ liệu đã có. Reset là thao tác riêng có xác nhận trên UI. Sao lưu khi server đã dừng; khi còn chạy phải dùng SQLite backup API, không chép riêng tệp `.sqlite` bỏ qua WAL.

`DATABASE_URL` được đọc khi tạo app. Chuyển PostgreSQL đòi hỏi driver, migration dữ liệu/schema, kiểm tra khóa dòng, ràng buộc, backup và chạy lại integration/concurrency tests. Phần cần thay chủ yếu nằm trong `shared/persistence.py` và triển khai; không hứa chỉ đổi URL là được.

## 2. HTTP, phiên và thời gian

- Tiền tố `/api/v1`. Thành công: `{ "data": ... }`. Lỗi: `{ "error": { "code": "...", "message": "...", "details": {} } }`.
- Dữ liệu không hợp lệ `422`, chưa đăng nhập `401`, thiếu quyền / sai chủ sở hữu `403`, không tìm thấy `404`, xung đột trạng thái/tài nguyên `409`, Demo Lab bận hoặc nguồn không đọc được `503`.
- Cấu trúc request không chấp nhận trường thừa. Mọi số từ client phải hữu hạn và nằm trong miền cho phép. Không gửi stack trace hoặc SQL ra UI.
- Đăng ký chỉ tạo Student; Operator và Supervisor được seed. Email/MSSV duy nhất. Mật khẩu dùng PBKDF2-HMAC-SHA256 600.000 vòng, salt ngẫu nhiên 16 byte, so sánh hằng thời gian. Không lưu mật khẩu rõ.
- Phiên là token ngẫu nhiên; DB giữ SHA-256 token. Cookie HttpOnly, SameSite=Lax; `COOKIE_SECURE=true` khi phục vụ HTTPS. Logout thu hồi phiên trong DB. API bỏ qua header giả `X-Actor-*`. Student chỉ đọc và thao tác dữ liệu của mình; dữ liệu hàng chờ/lịch của người khác được ẩn danh.
- Thời gian gửi theo ISO 8601 có múi giờ và chuẩn hóa UTC. Hiển thị theo múi giờ trình duyệt. Lịch nửa mở `[start,end)`, hai lịch chạm biên không xung đột. Không nhận khoảng đã hết hạn hoặc `end <= start`.
- Campus clock = giờ máy chủ UTC + offset demo persistent. Expiry phiên đăng nhập dùng giờ UTC thật, không bị tua bởi Demo Lab. Worker xử lý mốc nghiệp vụ mỗi 5 giây, UI tải lại tối đa mỗi 20 giây hoặc sau thao tác; không tuyên bố đồng bộ cảm biến thật.

## 3. Transaction và chống tranh chấp

`WritePolicy.begin()` dùng `BEGIN IMMEDIATE` với SQLite: một writer, recheck điều kiện và version sau khi bắt đầu transaction, rollback toàn bộ khi thất bại; WAL cho phép đọc đồng thời tốt hơn. `busy_timeout` 15 giây. Đây là khóa ghi DB, không giả làm khóa dòng SQLite. Adapter khác dùng transaction và `SELECT ... FOR UPDATE` theo ID được sắp thứ tự; tương thích đầy đủ cần kiểm thử riêng.

Một lệnh ghép đỗ+sạc, pickup, return hoặc arrival phải cập nhật tất cả bản ghi và audit cùng transaction. `Vehicle.version` hỗ trợ phát hiện giao diện cũ. DB có khóa ngoại, unique, check trạng thái/pin; audit có trigger cấm update/delete. JSON snapshot và audit chỉ thêm qua repository. Phạm vi kiểm soát là ứng dụng demo, không chống quản trị viên sửa file DB trực tiếp.

Read transaction có cache riêng trong phạm vi transaction cho các lần list cùng bảng, trả bản sao để caller không mutate cache; get theo ID vẫn dùng khóa chính khi chưa có bulk read. Cache không sống qua request/transaction, nên không cần cơ chế invalidation toàn cục. Repository từ chối mọi add/save/remove/reset trên read transaction. Ghi vẫn đọc lại dữ liệu từ DB, không dùng cache để quyết định cấp tài nguyên.

## 4. Tài nguyên và đặt chỗ

- Xe: `Available`, `Reserved`, `In Use`, `Charging`, `Maintenance`; pin `0..100`, chỉ thuê khi `>25`.
- `Reserved` có thể biểu diễn các lịch tương lai: khả dụng theo khoảng dựa vào lịch, không chỉ so sánh nhãn trạng thái. Nhiều Student có thể giữ cùng xe ở các khoảng không giao nhau. Mỗi Student tối đa một đơn `RESERVED` hoặc `PICKED_UP`.
- Xe `QUEUED/FLEET` vẫn cho thuê nếu đủ pin và các guard khác. Khi đặt, bảo trì hoặc duyệt điều chuyển, hủy lượt chờ FLEET nguyên tử. Phiên sạc ACTIVE ngăn đặt xe ngay.
- Booking: `RESERVED -> PICKED_UP -> COMPLETED`; `RESERVED -> CANCELLED/EXPIRED`. Pickup trong `[start,min(start+15 phút,end))`. No-show tại `now >= min(start+15,end)`.
- Rental: `ACTIVE -> COMPLETED`. Pickup nhả chỗ, xe không còn Hub. Return cần chỗ nhận và khóa/cập nhật xe–chỗ–rental–booking; pin yếu tự tạo yêu cầu sạc.
- Space: `Available`, `Reserved`, `Occupied`, `Unavailable`. Giữ chỗ tương lai thể hiện Reserved; các lịch không giao nhau được dùng chung chỗ nếu hiện không có xe chiếm. Return bảo thủ, không cấp chỗ đã cam kết cho lịch tương lai.
- ParkingBooking: `RESERVED -> CHECKED_IN -> COMPLETED`, hoặc `CANCELLED/EXPIRED` trước check-in. Xe cá nhân thuộc Student; không được có lịch chồng hoặc đang đỗ nơi khác. Dừng/đầy sạc nhả cổng; chỗ chỉ nhả khi check-out.
- Utilization = `(Occupied + Reserved)/(Total - Unavailable)*100`, nếu usable=0 thì null. Physical occupancy chỉ dùng Occupied. Cảnh báo tại `>=80%`. Available-for-return dùng guard lịch/quyền giữ, không lấy số Available đơn thuần. Hub inactive không nhận nghiệp vụ mới.

## 5. Sạc và hàng chờ

ChargeRequest: `SCHEDULED`, `QUEUED`, `ACTIVE`, `COMPLETED`, `CANCELLED`, `STOPPED`. ChargeSession: `ACTIVE`, `COMPLETED`, `TERMINATED`, `INTERRUPTED`. Point: `Available`, `In use`, `Faulty`. Một xe tối đa một yêu cầu QUEUED/ACTIVE; một cổng tối đa một phiên ACTIVE qua transaction.

Context FLEET cho xe của Hub; RENTAL cho xe đang trong chuyến; PRIVATE cho xe cá nhân đã check-in đỗ. Lượt RENTAL giữ Rental ACTIVE và xe In Use; đỗ tạm có occupant thật. Resume dừng/hủy sạc, nhả chỗ rồi đi tiếp. Return tại Hub đang đỗ chuyển cùng request RENTAL sang FLEET, không tạo phiên trùng.

Lịch PRIVATE tạo ParkingBooking và ChargeRequest trong một transaction; thiếu cổng phải rollback cả chỗ và audit. Check-in cần đúng giờ, đúng chủ, đúng xe; lỗi sau cập nhật chỗ phải rollback. Hủy/no-show trước check-in nhả cặp tài nguyên. Lịch đã active kết thúc theo giờ hoặc pin; chỗ vẫn Occupied.

Khóa sắp xếp tăng dần: `(not critical, not upcoming_booking, effective_bucket, queued_at, request_id)`. Critical = interrupted hoặc operator_override. Upcoming = lịch nhận trong 60 phút. Bucket = floor(pin/10); chờ từ 45 phút dùng -1 trong tầng ưu tiên tương ứng. FIFO theo queued_at rồi ID. Không tuyên bố starvation vượt ưu tiên khẩn cấp/lịch gần.

Pin tăng 1 điểm phần trăm/phút thực sự sạc, chặn tại 100; lưu `progressed_at` để không cộng hai lần. Reconciler xử lý mốc bắt đầu/kết thúc lịch, 15/45 phút và thời điểm đầy theo thứ tự thời gian. Lịch bắt đầu được giữ cổng; phiên tức thời có thể tạm ngắt và requeue.

Khi Point Faulty: kết thúc phiên INTERRUPTED, giữ pin đã nạp và cùng request, gắn ưu tiên khôi phục rồi cấp lại nếu có cổng; lịch chưa check-in được chuyển sang cổng thay thế cùng khoảng hoặc bỏ point_id và có thông báo. Repair cấp lại lịch/hàng chờ phù hợp. Sự cố thiết bị được ghi riêng; đóng incident không tự repair.

## 6. Sự cố và điều chuyển

Incident: `NEW -> ACKNOWLEDGED -> INVESTIGATING -> RESOLVED -> CLOSED`; phân công chỉ cho staff; resolve cần summary. Gộp cùng Hub/resource/type khi chưa CLOSED; báo cáo không có resource không tự gộp. Sau mỗi 30 phút chưa RESOLVED/CLOSED, tăng một mức đến CRITICAL; không dựa vào số tín hiệu lặp.

Phân tích điều chuyển dùng profile fixture; mỗi nguồn giữ `ceil(demand_per_hour*horizon/60)+1` xe. Tạo/duyệt/dispatch kiểm tra theo horizon60 phút, pin, bảo trì, phiên sạc và các hold; loại xe đang có Booking RESERVED, kể cả lịch tương lai, để không chuyển mất xe đã cam kết pickup. Không phải dự báo ML.

Plan `PROPOSED` hoặc `DRAFT` chưa giữ tài nguyên. Supervisor approve tạo TransferItem giữ xe và chỗ đích; `APPROVED -> IN_PROGRESS` khi dispatch recheck rồi nhả chỗ nguồn. Mỗi item `PENDING -> DISPATCHED <-> BLOCKED -> ARRIVED`. Arrival đổi xe/chỗ/item nguyên tử; tất cả item ARRIVED mới COMPLETED. Chỉ hủy/reject trước dispatch. Không đồng bộ trạng thái giả qua API riêng để lách nghiệp vụ P1.

## 7. What-if và chuyển Hub

Snapshot đóng băng Hub/xe/chỗ/lịch/chuyến/sạc/sự cố/plan/item, clock capture, profile và tham số mô hình; SHA-256 trên payload chuẩn hóa. Engine chỉ nhận dict sao chép, không có DB handle. Bảo toàn ID xe chung; mỗi xe di chuyển/đỗ nhất quán; lượt trả giả định phải gắn chuyến. Không sinh xe chung từ nhu cầu hoặc trả xe cá nhân.

Năm kịch bản: tăng nhu cầu, giảm sức chứa, tăng nhu cầu sạc, hỏng cổng, xe tập trung lệch. Hai workspace baseline/scenario dùng cùng snapshot và quy tắc nền. Chuyến giả lập 18 phút, tiêu hao 0.6 điểm pin/phút, chọn đích tất định từ returns profile; giả định cần được trình bày khi báo cáo. Pin/thiết bị là dữ liệu mô phỏng.

A/B hợp lệ khi cùng snapshot ID/checksum, horizon, step, loại/Hub kịch bản, mô hình và tham số nền; khác duy nhất `pre_transfers`. Pre-transfer có nguồn, đích, số xe nguyên dương, phút `0..horizon`; áp dụng một lần và all-or-nothing, có outcome. API compare trả `fair_comparison` và cảnh báo; baseline lệch làm so sánh không hợp lệ. Tỷ lệ sử dụng dùng điểm %, relative change dùng `(B-A)/abs(A)*100`; A=0,B!=0 thì null.

Trong Demo Lab, gate một tiến trình giữ trạng thái ổn định lúc đo hash trước/sau; race nội bộ vẫn dùng hai kết nối thật. Ngoài chế độ demo, hash live có thể đổi bởi nghiệp vụ khác; phân biệt input không bị mutate với live_state_changed_during_run. Save report/audit/snapshot không nằm trong hash nghiệp vụ.

B tạo DRAFT chỉ khi mọi can thiệp APPLIED; khóa origin `(run_id,index)` chống tạo trùng. Chọn xe live, giữ requested_quantity, thiếu xe có warning; không tự approve/hold/dispatch. Lần gọi sau trả lại cùng draft, không ghi đè sửa tay.

Smart Hub Redirect dùng một hàm thuần cho live và simulation: Haversine R=6.371.000m; `D=100*max(0,1-distance/2000)`; `R=100*min(resource/denominator,1)` với denominator=5 xe/5 chỗ/2 cổng; `C=100-utilization` hoặc `100*max(0,1-ETA/60)` khi sạc; score=`0.50D+0.35R+0.15C`. Chọn top 2 theo score thô giảm, distance thô tăng, ID tăng. Walk minutes làm tròn half-up distance/75, ít nhất 1. Khoảng cách đường chim bay; gợi ý không giữ tài nguyên.

## 8. Demo và giới hạn được công bố

Seed: 12 Hub (11 active gồm 7 Hub ĐHQG-HCM + 4 Hub Quận 10, 1 Hub dịch vụ), 28 xe chung, 67 chỗ đỗ, 11 cổng sạc (1 Faulty), 2 xe cá nhân, 3 Student / 3 Operator / 3 Supervisor. Student mẫu `student@campus.demo` / `Campus@123`. Xem các tài khoản còn lại trong RUN_AND_DEMO.md.

Demo Lab dành staff, bật/tắt qua `DEMO_LAB_ENABLED`; clock advance tối đa 1440 phút/lệnh; race phải có 2 Student mẫu chưa bận và xe trống đủ 60 phút. Reset whitelist nghiệp vụ, giữ accounts/auth_sessions/audit. Không chạy nhiều worker khi dùng gate demo một tiến trình.

MVP không triển khai IoT, thanh toán, bản đồ dẫn đường, email xác minh/quên mật khẩu, quản trị tài khoản, distributed event bus, ML, ứng dụng di động native hoặc HA. DB outage làm API trả lỗi nguồn; dashboard hiện đọc một DB nhất quán, không giả lập ba dịch vụ độc lập/nguồn STALE.

Yêu cầu hiệu năng là mục tiêu cần đo: đọc trung bình <=500ms với 50 client/10 Hub; sắp xếp 100 yêu cầu <=100ms. Chỉ báo cáo đạt khi có kết quả đo, cấu hình máy và script tái hiện. Test suite, bằng chứng giao diện và những khoảng chưa kiểm thử phải ghi rõ trong Submission #3/final.
