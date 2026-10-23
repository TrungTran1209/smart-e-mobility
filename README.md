# smart-e-mobility

Project structure:

```text
smart-e-mobility/
│
├── backend/
│   ├── mobility/         # Người 1
│   ├── reservation/      # Người 2
│   ├── charging/         # Người 3
│   ├── operations/       # Người 4
│   ├── simulation/       # Người 4
│   └── shared/
│
├── frontend/
│   ├── student/
│   ├── operator/
│   ├── simulation/
│   └── shared/
│
├── tests/
│   ├── mobility/
│   ├── reservation/
│   ├── charging/
│   ├── operations/
│   ├── simulation/
│   └── integration/
│
├── docs/
│   ├── requirements/
│   ├── use-cases/
│   ├── diagrams/
│   │   ├── use-case/
│   │   ├── sequence/
│   │   ├── activity/
│   │   └── class/
│   ├── design/
│   └── architecture/
│
├── database/
│   ├── migrations/
│   └── seeds/
│
├── config/
│
└── README.md
```
## Mục tiêu sản phẩm

Xây dựng MVP web điều phối mạng Mobility Hub trong Khu đô thị ĐHQG-HCM. Hệ thống quản lý Hub, xe điện, chỗ đỗ, điểm sạc, tình trạng/pin/sức chứa; hỗ trợ sinh viên tìm và đặt tài nguyên; giúp operator giám sát mạng, xử lý sự cố, điều phối và đánh giá kịch bản giả định.

### Luồng demo xuyên suốt

1. Operator xem dữ liệu mô phỏng của các Hub, xe, chỗ đỗ, điểm sạc, pin và mức sử dụng.
2. Sinh viên tìm xe/Hub phù hợp, xem availability/pin, đặt xe, pickup và return.
3. Sinh viên gửi yêu cầu sạc; thể hiện đặt chỗ và lên lịch sạc cho xe điện cá nhân.
4. Operator nhận biết Hub gần đầy/điểm sạc hỏng, xem incident và đề xuất điều phối.
5. Operator chạy what-if, xem impact và recommendation. Simulation dùng trạng thái giả định riêng; trạng thái vận hành không thay đổi.

Dữ liệu MVP dùng seed/simulation. Smart charging có thể dùng rule-based logic. Không làm IoT thật, hardware, bản đồ 3D, AI/ML, microservices hoặc optimization phức tạp trừ khi rubric yêu cầu. Database backend không bắt buộc theo giảng viên; nhóm chọn PostgreSQL nên giữ schema/seed tối thiểu.

## Đặc tả và deliverables bắt buộc

Đã đọc PDF BTL_SoftwareEngineering_HK261.pdf. PDF không ghi ngày nộp; LMS là nguồn deadline chính thức.

| Mốc | Nội dung phải hoàn thành cuối tuần | Chia phần |
|---|---|---|
| **Submission #1 — Thứ Sáu 30/10** | Project context; stakeholders/roles/expectations; objectives/scope/boundary; functional requirements; use-case diagram toàn hệ thống; detailed use-case scenario mỗi người; general NFR | Context, scope, system use-case, NFR làm chung. FR/scenario theo P1–P4. Non-interactive FR là bonus. |
| **Submission #2 — Thứ Sáu 06/11** | UI mockup; sequence diagram và activity diagram | UI mockup làm chung; sequence/activity mỗi người cho use case mình phụ trách. State-chart là bonus. |
| **Submission #3 — Thứ Sáu 13/11** | Deployment view; development/implementation view; class diagram; mô tả class và **mọi method** có trong class diagram | Mỗi người đóng góp architecture/detail design domain mình; cả nhóm chốt bản tích hợp. Test case là bonus. |
| **Submission #4 / Final — Thứ Năm 19/11** | **Một PDF duy nhất** gồm #1–#3; working demonstration thể hiện bằng sequence of screens; AI statement nêu tools, scope, mức đóng góp | Nhóm tích hợp/review; mỗi người hiểu và trình bày phần mình. Có slide, demo được diễn tập nhiều lần, trình bày ngắn gọn và lessons learned. |

Guideline nói mỗi thành viên làm requirements, architectural design và detail design; nội dung #1–#3 có phần cá nhân và phần nhóm. Giữ artifact nhóm thành một bản thống nhất, đồng thời lưu evidence cá nhân cho cả bốn thành viên. Kiểm tra LMS để xác minh cách đóng gói/nộp riêng #1–#3.

**Yêu cầu teamwork trong PDF:** họp hàng tuần và ghi minutes; buổi đầu tập trung giao tiếp, cam kết, rủi ro chung và cách giải quyết. Không lập lịch họp trong bảng task theo yêu cầu của nhóm, nhưng đây vẫn là yêu cầu môn học cần tuân thủ.

## Stack và kiến trúc

| Lớp | Chốt dùng | Ranh giới |
|---|---|---|
| Frontend | React + TypeScript + Vite | Một web app, chia student / operator / simulation / shared |
| Backend | Python + FastAPI | REST API/JSON, modular monolith |
| Database | PostgreSQL | Một database, schema và migration/seed tối thiểu |
| Dữ liệu | Seed/simulated data | Không phụ thuộc IoT |
| Kiến trúc | Modules theo business domain | Không tách microservices; shared chỉ giữ contract/types/helpers thật sự dùng chung |

- backend/mobility/: Hub, Vehicle, Parking Space, trạng thái/pin/availability/capacity/utilization.
- backend/reservation/: tìm/đặt xe/chỗ, pickup/return, cancel/expire/conflict.
- backend/charging/: Charging Point, request/session/queue/schedule/priority.
- backend/operations/: network overview, capacity alert, incident, redistribution.
- backend/simulation/: scenario input, hypothetical state, evolution, impact, recommendation.
- backend/shared/: API/error contracts và types dùng chung.
- frontend/student/: discovery, reservation, pickup/return, charging.
- frontend/operator/: dashboard, incident, redistribution.
- frontend/simulation/: nhập scenario và xem kết quả.
- frontend/shared/: API client, types, UI components dùng chung.

### Rule nghiệp vụ nhóm sẽ dùng cho MVP

Đây là giá trị đề xuất để thống nhất implementation; không phải con số được giảng viên quy định:

- Cảnh báo Hub sắp đầy khi occupancy đạt **80%**.
- Xe pin thấp khi battery **≤25%**.
- Reservation xe được giữ **15 phút** nếu chưa pickup, sau đó expire.
- Ưu tiên charging theo thứ tự: xe có booking sắp đến trước; nếu ngang nhau, xe pin thấp hơn trước.
- Trạng thái Vehicle: Available → Reserved → In use → Available; trường hợp khác: Charging, Maintenance.
- Parking Space: Available, Reserved, Occupied, Unavailable.
- Charging Point: Available, In use, Faulty.
- Reservation trùng tài nguyên/thời gian bị từ chối; pickup/return chỉ hợp lệ theo trạng thái hiện tại.
- What-if hỗ trợ arrivals tăng, Hub đầy, charging demand tăng, charging points hỏng, xe tập trung lệch. Demo sâu hai scenario: arrivals tăng tại Metro và charging points hỏng.
- Simulation đọc snapshot, tạo hypothetical copy, không gọi luồng ghi operational state. Test phải chứng minh state vận hành trước/sau không đổi.

## Phân công đã thống nhất

| Owner | Requirements & design cá nhân | MVP/UI và code ownership | Primary tests |
|---|---|---|---|
| **P1 — Mobility Hub & Vehicle** | FR + scenario; sequence/activity; architecture contribution; class/method cho Hub, xe, resource state/capacity | backend/mobility; student discovery và resource-status UI; seed resource data | tests/mobility |
| **P2 — Reservation & Student** | FR + scenario tìm/đặt, pickup/return; sequence/activity; architecture contribution; reservation class/method | backend/reservation; student search/reservation/pickup/return UI; tích hợp use-case/class diagram | tests/reservation |
| **P3 — Charging** | FR + scenario request/point/session/queue/scheduling; sequence/activity; architecture contribution; charging class/method | backend/charging; charging request/status/schedule UI; cung cấp charging status cho operator | tests/charging |
| **P4 — Operator & Simulation** | FR + scenario monitoring/overload/incident/redistribution/what-if; sequence/activity; architecture contribution; ops/simulation class/method | backend/operations + simulation; operator/simulation UI; điều phối demo | tests/operations, tests/simulation |

**Cả bốn cùng làm:** project context, stakeholders, objectives/scope; system-wide use-case và NFR; kiến trúc tổng thể; review contract/schema; integration/regression; final PDF, slide/demo, lessons learned và đánh giá đóng góp. Owner tích hợp không thay phần cá nhân của domain owners.

**Cân bằng P4:** P4 giữ ownership và quyết định nghiệp vụ Operations/Simulation. P1 cung cấp resource/capacity data và review isolation; P3 cung cấp charging API/status và kiểm thử hiển thị charging tại operator; P2 tích hợp use-case/class và contract các luồng liên domain. P4 review/accept đầu ra hỗ trợ.

## Lịch công việc và deadline nội bộ

### Tuần 1 — 26/10 đến 30/10 · Chốt yêu cầu và nộp #1

**Mục tiêu:** mọi yêu cầu trong PDF được chuyển thành requirement/use case có owner; nộp nội bộ #1 vào cuối tuần.

- **Cả nhóm:** context, stakeholders/roles, objectives, scope/boundary, general NFR, system-wide use-case diagram, glossary và demo story.
- **P1:** FR/scenario cho Hub, Vehicle, Parking, battery, availability, capacity/utilization.
- **P2:** FR/scenario cho tìm kiếm, vehicle/parking reservation, conflict/cancel/expiry, pickup/return.
- **P3:** FR/scenario cho charging request, charging point/session/queue, smart scheduling, private-EV parking + charging.
- **P4:** FR/scenario cho monitoring, overload, incidents, redistribution và năm loại what-if; nêu rõ simulation không đổi operational state.
- **P2 tích hợp** bản #1; từng domain owner review yêu cầu liên quan.

**Task order:** 26/10 chốt actors/scope/rules; 27/10 hoàn thành FR/scenario cá nhân; 28/10 tích hợp use-case/NFR và kiểm tra thiếu requirement; 29/10 peer review; **30/10 freeze/nộp nội bộ #1**.  
**Gate #1:** mọi capability nêu trong spec có requirement ID, actor/use case và owner; bốn người đều có scenario cá nhân; scope/NFR/use-case nhất quán.

### Tuần 2 — 02/11 đến 06/11 · Nộp #2 và chốt contract

**Mục tiêu:** mockup và diagrams thể hiện đúng luồng; chốt API/state/schema đủ để code song song.

- **Cả nhóm:** mockup cho student/operator/simulation và screen flow demo; review usability/edge states.
- **P1:** sequence/activity discovery và xem resource; resource API fields/states.
- **P2:** sequence/activity reservation/pickup/return; API contract reservation; tích hợp mockup.
- **P3:** sequence/activity charging; API contract queue/session/scheduling.
- **P4:** sequence/activity operator/what-if; contract incident/recommendation; guardrail hypothetical-state.
- **P2 duy trì API catalog**; mỗi domain owner định nghĩa contract module mình. **P1 điều phối schema/migration**, từng owner duyệt data model domain mình.
- Bắt đầu skeleton và domain slices sau khi contract được review; chưa mở rộng ngoài MVP.

**Task order:** 02/11 mockup và diagram draft; 03/11 API/state/schema review; 04/11 hoàn tất interaction/edge cases; 05/11 peer review; **06/11 freeze/nộp nội bộ #2**.  
**Gate #2:** có UI mockup nhóm, sequence + activity của từng người; request/response/error, enums và state transitions không mâu thuẫn; testable acceptance criteria cho code.

### Tuần 3 — 09/11 đến 13/11 · Nộp #3 và tích hợp MVP

**Mục tiêu:** hoàn tất design bắt buộc #3; các module kết nối được thành luồng end-to-end đầu tiên.

- **Cả nhóm:** deployment view + development/implementation view; integrated class diagram; review architecture modular monolith.
- **P1:** class/method mobility; hoàn thiện resource API, seed, capacity/status tests.
- **P2:** class/method reservation; hoàn thiện student search→reserve→pickup/return và conflict handling.
- **P3:** class/method charging; hoàn thiện request→queue/schedule/status và priority tests.
- **P4:** class/method operations/simulation; operator overview, incident, recommendation, hai scenario demo.
- **P2 tích hợp** class diagram; mọi người mô tả tất cả method trong class diagram, reviewer chéo domain.
- Tích hợp frontend→FastAPI→PostgreSQL/seed; tạo integration test cho reservation conflict, charging priority, capacity alert và simulation isolation.

**Task order:** 09/11 architecture/deployment draft + API integration; 10/11 class/method review và end-to-end candidate; 11/11 sửa gaps; 12/11 rubric review; **13/11 freeze/nộp nội bộ #3**.  
**Gate #3:** hai architecture views đầy đủ; integrated class diagram khớp code/design; không thiếu method description; demo flow qua UI/API; defects có owner và mức độ.

### Tuần 4 — 16/11 đến 19/11 · Hoàn thiện MVP và Final #4

**Mục tiêu:** ổn định demo, ghép một PDF đúng rubric, diễn tập và freeze trước 20/11.

- **P1:** regression Hub/Vehicle/Parking/battery/capacity; kiểm tra seed và chuẩn bị phần demo discovery.
- **P2:** regression reservation/pickup/return/conflict; tích hợp #1–#3 vào final PDF; kiểm tra thứ tự/format.
- **P3:** regression charging request/queue/schedule/priority; tự ghi phần AI use của mình và review AI statement chung.
- **P4:** regression operator/incidents/redistribution/simulation; xác minh live-state isolation; điều phối demo rehearsal.
- **Cả nhóm:** sửa lỗi blocker; test luồng hoàn chỉnh; slide ngắn gọn có lessons learned; diễn tập nhiều lần; mỗi người trình bày phần mình.
- Nếu còn thiếu thời gian, bỏ bonus/polish trước; không bỏ deliverable bắt buộc hoặc luồng demo cốt lõi.

**Task order:** 16/11 MVP candidate và code freeze; 17/11 regression + sửa blocker; 18/11 ghép PDF/review/rehearsal; **19/11 freeze hoàn tất nội bộ #4**.  
**Gate Final:** đúng một PDF chứa #1–#3, screen sequence của working demo và AI statement (tools, scope, level); demo chạy được; tất cả requirement bắt buộc có evidence hoặc deviation được nhóm ghi nhận; không có blocker chưa nêu.

## Cách nghiệm thu công việc

- Task được xem là xong khi đạt tiêu chí nghiệm thu của tuần, tài liệu/implementation liên quan đã được review, và evidence được lưu trong phần submission tương ứng.
- Code task cần có test phù hợp và ghi kết quả; tài liệu phải đúng đặc tả, nhất quán với các phần liên quan và nêu rõ đóng góp cá nhân.
- Chạy được trên máy cá nhân chưa đủ để coi là hoàn tất; các luồng cần demo phải được kiểm tra end-to-end.
## Ownership shared resources

- **API/domain contract:** mỗi domain owner chịu contract của module; P2 duy trì danh mục tích hợp. Thay đổi endpoint/state/error phải có affected owner review và cập nhật tests/docs.
- **Database schema/migrations:** P1 điều phối tích hợp; từng domain owner đề xuất/duyệt phần schema domain mình; migration thay đổi cần review từ affected owners.
- **backend/shared:** P2 duy trì quy ước API/types; thay đổi cần domain owner liên quan review.
- **frontend/shared:** P2 điều phối API client/types; P1 và P4 review theo consumer.
- **Architecture/class diagram tích hợp:** P2 biên tập/tích hợp, cả bốn duyệt; không thành viên nào có quyền đơn phương đổi kiến trúc.
- **Tài liệu chung:** một editor tích hợp mỗi artifact/cycle; domain owner gửi phần riêng để tránh sửa trùng và merge conflict.

## Rủi ro cần theo dõi

| Risk | Owner | Cách xử lý |
|---|---|---|
| Deadline LMS sớm hơn lịch nội bộ | P2 | Kiểm tra LMS 26/10; điều chỉnh ngay nếu có ngày chính thức sớm hơn. |
| P4 quá tải operations + simulation + UI | Cả nhóm | Chia resource data cho P1, charging status cho P3, tài liệu/contract integration cho P2; P4 vẫn giữ domain ownership. |
| Contract/schema đổi muộn gây rework | P2 + P1 | Chốt API/state/schema tuần 2; breaking change cần affected owners review. |
| Simulation vô tình ghi trạng thái thật | P4; P1 review | Hypothetical copy riêng; invariant integration test là điều kiện merge. |
| Database/setup làm trễ demo | P1 | Schema/seed tối thiểu; nếu PostgreSQL blocker, nhóm quyết định fallback vì database không bắt buộc theo spec. |
| AI không khai báo hoặc member không hiểu nội dung | Từng member | Ghi tool/scope/mức đóng góp; người dùng review nội dung mình nộp; final statement minh bạch. |

## Quyết định đã chốt / còn cần nhóm cung cấp

- Đã chốt: bắt đầu từ tuần 26/10; mỗi cuối tuần hoàn tất một submission; #1 30/10, #2 06/11, #3 13/11, final nội bộ 19/11; owners P1–P4; stack React/TypeScript/Vite + FastAPI + PostgreSQL + REST/JSON; scope MVP theo đặc tả; dùng các rule mặc định ở trên.

**Thứ tự thực thi:** tuần 1 hoàn thành #1 → tuần 2 hoàn thành #2 và freeze contracts → tuần 3 hoàn thành #3 và tích hợp MVP → tuần 4 harden demo, hoàn tất #4 trước 20/11.
