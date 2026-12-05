# Submission #2 — UI, Sequence, Activity và State

**Smart E-Mobility Hub — VeloHub** · Lớp **TN01** · Giảng viên: **TS. Nguyễn Thành Công**  
Thành viên: **Võ Lưu Thiên Phú (2412693), Trần Minh Thuật (2413393), Trần Quốc Trung (2413715), Hoàng Minh Hải (2410898)** · Cập nhật ngày 05/12/2026 (đồng bộ giao diện VeloHub & hoàn thiện đầy đủ minh chứng 4 phân hệ P1–P4).

## 1. Nguyên tắc thiết kế giao diện

Giao diện dùng nền sáng, màu xanh cho hành động chính, amber cho chờ/cảnh báo và màu nâu đỏ cho lỗi. Màu luôn đi cùng nhãn trạng thái/lý do; không chỉ dùng màu để truyền đạt kết quả. Tên và thứ tự thao tác phản ánh nghiệp vụ: “Giữ xe” tạo booking, “Nhận xe” mới tạo rental, “Trả xe & kết thúc” mới hoàn tất chuyến. Sạc giữa chuyến là đỗ tạm; sạc đầy PRIVATE không đồng nghĩa rời bãi.

Desktop dùng sidebar, thanh chuyển Hub ngang theo khu vực, ưu tiên khung đặt xe lên đầu trang, phân tab gọn ở màn Chuyến đi và Đỗ xe & sạc, thanh đếm ngược chuyến đi/hạn nhận xe trên topbar, tìm nhanh `Ctrl+K`, chuyển đổi Dark/Light mode và bảng vận hành; mobile có menu/bottom navigation cho Student, form co một cột và bảng cuộn trong panel. Hub dùng bản đồ tương tác Leaflet/OpenStreetMap (marker gọn không hiện `%`, zoom, pop-up chi tiết, định vị vị trí hiện tại + gợi ý Hub gần nhất, fallback SVG khi offline); không dùng làm bản đồ dẫn đường. Dữ liệu không phải hardcode phía React; UI gọi API có session cookie, hiển thị loading/error/empty và thông báo kết quả thật. Backend luôn xác thực lại quyền, version và tài nguyên.

Login/registration không tự tạo role staff; tab Đăng nhập chỉ dùng form email/MSSV và mật khẩu, tab Đăng ký chỉ cho phép tạo tài khoản Sinh viên (tài khoản Điều phối/Giám sát do quản trị cấp). Modal dùng native dialog, có nút đóng/Escape; form có nhãn accessible và focus; kiểm tra lỗi input cả client và server. Các thao tác hủy booking, đánh dấu cổng hỏng và reset demo có nội dung giải thích/xác nhận phù hợp.

## 2. Danh mục màn hình và tương tác

| Màn hình | Vai trò | Input / hành động | Kết quả và lỗi quan trọng |
|---|---|---|---|
| Đăng nhập / đăng ký | Guest | Email/MSSV, password; đăng ký thêm tên/MSSV | Phiên cookie; sai thông tin401, email/MSSV trùng409, role thừa422 |
| Khám phá Hub | Student/staff | Hub, loại xe, giờ nhận/kết thúc | Xe/SoC/khả dụng theo lịch, lý do chặn; stale version409 |
| Xác nhận giữ xe | Student | Chọn xe | Hub, xe, hạn nhận; chưa tạo Rental |
| Chuyến đi | Student | Hủy/nhận xe, trả xe, đỗ tạm sạc/resume, báo sự cố, xem thống kê CO₂ | Booking/rental/xe nhất quán; sai chủ 403, đầy Hub 409; báo sự cố gửi về Operator |
| Đỗ xe & sạc | Student | Xe cá nhân, lịch (chọn nhanh thời lượng), pin, check-in/out, stop/cancel | Cặp parking+point; queue/reason/ETA; đầy sạc vẫn đang đỗ |
| Tổng quan mạng | Staff | Chọn Hub, biểu đồ sử dụng, lọc xe, xuất CSV | Đếm xe/capacity/sạc/sự cố; có xe đang đi không thuộc Hub |
| Điều phối sạc | Staff | Hub, request FLEET, override, fault/repair | Failover giữ request/SoC, lịch có cảnh báo, audit |
| Sự cố / hồ sơ | Staff | Tạo/gộp, assign, note, lifecycle | Timeline và resolution summary; không tự repair tài nguyên |
| Điều chuyển | Staff/Supervisor | Tạo/sửa, duyệt, dispatch, cập nhật item | Giữ tài nguyên khi approve; arrival nguyên tử; quyền approve chỉ Supervisor |
| Tra cứu người dùng | Staff | Tìm theo tên/email/MSSV, lọc vai trò | Xem hoạt động hiện tại (giữ/đi/đỗ/sạc) chỉ đọc để hỗ trợ vận hành |
| What-if | Staff | A: kịch bản/Hub/horizon/step; B: pre-transfers | KPI/timeline, fair comparison, export JSON, tạo DRAFT |
| Demo Lab | Staff | Advance, race, reset | Mốc phát sinh thật, một winner, reset whitelist; thông báo DEMO_BUSY |
| Nhật ký | Staff | Loại/mã đối tượng | Before/after, actor, timestamp; chỉ đọc |

## 3. Giao diện UI Mockups & Minh chứng màn hình VeloHub

> **Phân công minh chứng UI:** Toàn bộ màn hình của **Phân hệ P4** (*Operations, Incidents, Plans, User Directory, What-if A/B, Demo Lab, Audit Log & Mobile P4*) và **Phân hệ P1–P3** (*Đăng nhập, Khám phá Hub + Leaflet Map, Đặt xe, Chuyến đi, Đỗ xe & Sạc cá nhân — cả desktop và mobile*) đã được chụp thực tế trên bản dựng **VeloHub**.

### 3.1. Bộ màn hình Phân hệ P4 — Giám sát Vận hành & Mô phỏng What-if

- **P4-UI-01 — Dashboard tổng quan mạng lưới (Light Mode):**  
  ![Dashboard mạng lưới — Light Mode](assets/screens/13-network-overview.png)
- **P4-UI-02 — Dashboard tổng quan mạng lưới (Dark Mode — Electric Blue):**  
  ![Dashboard mạng lưới — Dark Mode](assets/screens/13b-network-overview-dark.png)
- **P4-UI-03 — Điều phối sạc & Xử lý cổng lỗi Failover (`CP-MET-01` Faulty):**  
  ![Điều phối sạc và failover](assets/screens/14-charger-failover.png)
- **P4-UI-04 — Trung tâm Sự cố vận hành (`UC-P4-02`):**  
  ![Danh sách sự cố vận hành](assets/screens/15-incidents.png)
- **P4-UI-05 — Hồ sơ xử lý & đóng sự cố (`NEW → CLOSED`):**  
  ![Hồ sơ và timeline sự cố](assets/screens/16-incident-timeline.png)
- **P4-UI-06 — Điều chuyển xe: Supervisor phê duyệt (`APPROVED`):**  
  ![Kế hoạch điều chuyển được Supervisor duyệt](assets/screens/17-plan-approved.png)
- **P4-UI-07 — Điều chuyển xe: Đang vận chuyển (`IN_PROGRESS`):**  
  ![Kế hoạch điều chuyển đang thực hiện](assets/screens/18-plan-in-transit.png)
- **P4-UI-08 — Điều chuyển xe: Arrival cập nhật vị trí nguyên tử (`COMPLETED`):**  
  ![Kế hoạch điều chuyển hoàn tất](assets/screens/19-plan-completed.png)
- **P4-UI-09 — Tra cứu danh bạ người dùng chỉ đọc (`UC-P4-09`):**  
  ![Tra cứu danh bạ người dùng](assets/screens/19b-user-directory.png)
- **P4-UI-10 — Phòng mô phỏng What-if A/B (`UC-P4-05`):**  
  ![Phòng mô phỏng What-if A/B](assets/screens/20-simulation-ab.png)
- **P4-UI-11 — So sánh A/B cùng Snapshot, biểu đồ chuỗi thời gian & bảng Delta KPI (`UC-P4-06`):**  
  ![So sánh What-if A/B — Biểu đồ và bảng Delta KPI](assets/screens/simulation_ab_desktop.png)
- **P4-UI-12 — Kế hoạch `DRAFT` tạo từ kịch bản B (chưa giữ tài nguyên):**  
  ![Bản nháp kế hoạch từ mô phỏng B](assets/screens/21-simulation-draft.png)
- **P4-UI-13 — Demo Lab: Kiểm chứng tranh chấp đồng thời (`200 OK` vs `409 Conflict`):**  
  ![Demo Lab kiểm chứng tranh chấp đồng thời](assets/screens/12-demo-race.png)
- **P4-UI-14 — Nhật ký kiểm toán bất biến (Append-only Audit Log):**  
  ![Nhật ký kiểm toán bất biến](assets/screens/22-audit.png)
- **P4-UI-15 — Giao diện vận hành P4 trên di động (`390px`):**  
  ![Giao diện vận hành P4 trên mobile 390px](assets/screens/23-operator-mobile.png)

### 3.2. Bộ màn hình Phân hệ P1–P3 — Student Portal (Desktop & Mobile)

- **P1-UI-01 — Đăng nhập / Đăng ký Student (Desktop & Mobile):**  
  ![Đăng nhập desktop](assets/screens/login_desktop.png)
  ![Đăng nhập mobile](assets/screens/login_mobile.png)
- **P1-UI-02 — Khám phá Hub, Bản đồ Leaflet 2D & Trạng thái tài nguyên (Desktop & Mobile):**  
  ![Khám phá Hub desktop](assets/screens/hub_desktop.png)
  ![Khám phá Hub mobile](assets/screens/hub_mobile.png)
- **P2-UI-01 — Chọn xe đủ pin & Đặt xe theo giờ (Desktop & Mobile):**  
  ![Đặt xe desktop](assets/screens/book_bike_desktop.png)
  ![Đặt xe mobile](assets/screens/book_bike_mobile.png)
- **P2-UI-02 — Chuyến đi của tôi (đang giữ xe & đếm ngược hạn nhận trên topbar):**  
  ![Chuyến đi của tôi desktop](assets/screens/journeys_desktop.png)
- **P3-UI-01 — Đỗ xe & Sạc điện cho xe cá nhân (Desktop & Mobile):**  
  ![Đỗ xe và sạc desktop](assets/screens/park_charged_desktop.png)
  ![Đỗ xe và sạc mobile](assets/screens/park_charged_mobile.png)

## 4. Sơ đồ Sequence và Activity theo cá nhân

Mỗi UC chi tiết trong Submission #1 có một cặp sequence/activity; mỗi hình có cả PlantUML và Mermaid. Danh mục và nguồn: [diagrams/README](diagrams/README.md). Bản PDF mẫu ghép phụ lục hình tương ứng.

| Chủ trì | Use case | Sequence | Activity |
|---|---|---|---|
| Người 1 | UC-P1-04 lọc xe | SEQ-P1-04 | ACT-P1-04 |
| Người 1 | UC-P1-06 bảo trì | SEQ-P1-06 | ACT-P1-06 |
| Người 2 | UC-P2-02 đặt xe | SEQ-P2-02 | ACT-P2-02 |
| Người 2 | UC-P2-05 trả xe | SEQ-P2-05 | ACT-P2-05 |
| Người 3 | UC-CHG-01 sạc tức thời | SEQ-CHG-01 | ACT-CHG-01 |
| Người 3 | UC-CHG-02 lịch đỗ+sạc | SEQ-CHG-02 | ACT-CHG-02 |
| Người 3 | UC-CHG-03 hàng chờ/override | SEQ-CHG-03 | ACT-CHG-03 |
| Người 3 | UC-CHG-04 fault/failover | SEQ-CHG-04 | ACT-CHG-04 |
| Người 4 | UC-P4-02 sự cố | SEQ-P4-02 | ACT-P4-02 |
| Người 4 | UC-P4-05 mô phỏng | SEQ-P4-05 | ACT-P4-05 |

Sequence mô tả cookie/auth tại HTTP boundary và việc ghi audit/commit ở transaction ngoài cùng. Với UC-P4-05 có nhiều transaction ngắn: capture snapshot, đọc hash và lưu report; engine chạy ở giữa không giữ DB handle. Lỗi engine được lưu FAILED; không giả rollback mọi snapshot/report đã ghi hợp lệ.

Activity mô tả nhánh thành công và thất bại có guard. Những điều kiện “không còn cổng rảnh” và “không có chỗ đỗ” cần phân biệt: hết cổng rảnh có thể vào QUEUED, nhưng không thể nhận xe vào Hub nếu thiếu chỗ phù hợp. Lỗi sau một bước của giao dịch ghép phải rollback cả giao dịch.

### Sơ đồ Sequence & Activity — Phân hệ P4 (Trọng tâm Người 4)

![SEQ-P4-02 — Vòng đời sự cố vận hành](diagrams/plantuml/SEQ-P4-02.png)

![ACT-P4-02 — Quy trình xử lý sự cố vận hành](diagrams/plantuml/ACT-P4-02.png)

![SEQ-P4-05 — Mô phỏng What-if và so sánh A/B độc lập](diagrams/plantuml/SEQ-P4-05.png)

![ACT-P4-05 — Quy trình chạy What-if và tạo Draft](diagrams/plantuml/ACT-P4-05.png)

### Sơ đồ Sequence & Activity — Phân hệ P1, P2, P3

![SEQ-P1-04 — Lọc xe khả dụng](diagrams/plantuml/SEQ-P1-04.png)

![ACT-P1-04 — Lọc xe khả dụng](diagrams/plantuml/ACT-P1-04.png)

![SEQ-P1-06 — Bảo trì tài nguyên](diagrams/plantuml/SEQ-P1-06.png)

![ACT-P1-06 — Bảo trì tài nguyên](diagrams/plantuml/ACT-P1-06.png)

![SEQ-P2-02 — Đặt xe nguyên tử](diagrams/plantuml/SEQ-P2-02.png)

![ACT-P2-02 — Đặt xe nguyên tử](diagrams/plantuml/ACT-P2-02.png)

![SEQ-P2-05 — Trả xe và bàn giao sạc](diagrams/plantuml/SEQ-P2-05.png)

![ACT-P2-05 — Trả xe và bàn giao sạc](diagrams/plantuml/ACT-P2-05.png)

![SEQ-CHG-01 — Gửi yêu cầu sạc tức thời](diagrams/plantuml/SEQ-CHG-01.png)

![ACT-CHG-01 — Gửi yêu cầu sạc tức thời](diagrams/plantuml/ACT-CHG-01.png)

![SEQ-CHG-02 — Đặt cặp chỗ đỗ và cổng sạc](diagrams/plantuml/SEQ-CHG-02.png)

![ACT-CHG-02 — Đặt cặp chỗ đỗ và cổng sạc](diagrams/plantuml/ACT-CHG-02.png)

![SEQ-CHG-03 — Can thiệp thứ tự hàng sạc](diagrams/plantuml/SEQ-CHG-03.png)

![ACT-CHG-03 — Can thiệp thứ tự hàng sạc](diagrams/plantuml/ACT-CHG-03.png)

![SEQ-CHG-04 — Sự cố cổng sạc và failover](diagrams/plantuml/SEQ-CHG-04.png)

![ACT-CHG-04 — Sự cố cổng sạc và failover](diagrams/plantuml/ACT-CHG-04.png)

## 5. State-chart bổ sung

| Sơ đồ | Nội dung / điểm cần giải thích |
|---|---|
| STATE-VEHICLE | Reserved có lịch; InUse là tên hình cho giá trị `In Use`; sạc RENTAL không đổi sang Charging |
| STATE-BOOKING | RESERVED/PICKED_UP/COMPLETED và nhánh CANCELLED/EXPIRED tại biên deadline |
| STATE-PARKING | CHECKED_IN giữ occupant sau sạc; check-out mới COMPLETED |
| STATE-CHARGING | Request khác Session; ACTIVE có thể QUEUED lại khi fault/preemption, giữ pin |
| STATE-INCIDENT | Trạng thái xử lý khác severity; escalation không tự đóng/repair |
| STATE-PLAN | DRAFT/PROPOSED chưa giữ; APPROVED có hold; IN_PROGRESS đã xuất phát; đủ item mới COMPLETED |

Không thêm trạng thái “In Transit” vào Vehicle để làm tắt điều chuyển: vị trí null và TransferItem mô tả vận chuyển. Không thêm `CHECKED_OUT` vào enum ParkingBooking: bản lưu dùng COMPLETED. Phân biệt nhãn UI với giá trị dữ liệu theo Contract.

![STATE-INCIDENT — Vòng đời Incident (P4)](diagrams/plantuml/STATE-INCIDENT.png)

![STATE-PLAN — Vòng đời RedistributionPlan (P4)](diagrams/plantuml/STATE-PLAN.png)

![STATE-VEHICLE — Trạng thái xe chung (P1)](diagrams/plantuml/STATE-VEHICLE.png)

![STATE-BOOKING — Vòng đời Booking (P2)](diagrams/plantuml/STATE-BOOKING.png)

![STATE-PARKING — Vòng đời chỗ đỗ cá nhân (P2)](diagrams/plantuml/STATE-PARKING.png)

![STATE-CHARGING — Vòng đời ChargeRequest (P3)](diagrams/plantuml/STATE-CHARGING.png)

## 6. Đánh giá UI cần nhóm tự hoàn thiện

Checklist kiểm tra thủ công: tab bằng bàn phím, đóng/mở modal, form sai giờ/trùng lịch, mạng mất kết nối, 390px/320px, zoom trình duyệt, bảng rộng, dữ liệu hàng chờ dài, người dùng mới chưa có xe cá nhân, hai cửa sổ Student. Không đưa số đo SUS hay mức hài lòng khi chưa có người dùng tham gia khảo sát.

Thiết kế tham khảo cách tổ chức màn hình và độ phủ chức năng của bài khác, nhưng source UI/SVG, screenshot và dữ liệu thử của bản này được tạo trên repo của nhóm. Không sử dụng ảnh, logo hay thông tin thành viên nhóm tham khảo làm minh chứng của nhóm mình.
