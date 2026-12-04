# Submission #2 — UI, Sequence, Activity và State

**Smart E-Mobility Hub — VeloHub** · Nhóm **[mã nhóm]**  
Thành viên **[điền 4 họ tên/MSSV]** · Bản mẫu ngày 28/11/2026.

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

## 3. Giao diện và ảnh chụp màn hình báo cáo

Giao diện web **VeloHub** (desktop và mobile) dùng làm minh họa trong báo cáo và trình diễn trực tiếp theo [RUN_AND_DEMO.md](../RUN_AND_DEMO.md):

![Đăng nhập desktop](assets/screens/login_desktop.png)

![Đăng nhập mobile](assets/screens/login_mobile.png)

![Khám phá Hub desktop](assets/screens/hub_desktop.png)

![Khám phá Hub mobile](assets/screens/hub_mobile.png)

![Đặt xe desktop](assets/screens/book_bike_desktop.png)

![Đặt xe mobile](assets/screens/book_bike_mobile.png)

![Đỗ xe và sạc desktop](assets/screens/park_charged_desktop.png)

![Đỗ xe và sạc mobile](assets/screens/park_charged_mobile.png)

![Chuyến đi của tôi desktop](assets/screens/journeys_desktop.png)

![Tổng quan mạng lưới vận hành](assets/screens/operator_overview_desktop.png)

![Điều phối sạc và hàng chờ](assets/screens/operator_charging_desktop.png)

![Quản lý sự cố vận hành](assets/screens/operator_incidents_desktop.png)

![Điều chuyển xe](assets/screens/operator_plans_desktop.png)

![Tra cứu người dùng](assets/screens/operator_users_desktop.png)

![Mô phỏng What-if A/B](assets/screens/simulation_ab_desktop.png)

![Nhật ký hệ thống](assets/screens/audit_desktop.png)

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

## 6. Đánh giá UI cần nhóm tự hoàn thiện

Checklist kiểm tra thủ công: tab bằng bàn phím, đóng/mở modal, form sai giờ/trùng lịch, mạng mất kết nối, 390px/320px, zoom trình duyệt, bảng rộng, dữ liệu hàng chờ dài, người dùng mới chưa có xe cá nhân, hai cửa sổ Student. Không đưa số đo SUS hay mức hài lòng khi chưa có người dùng tham gia khảo sát.

Thiết kế tham khảo cách tổ chức màn hình và độ phủ chức năng của bài khác, nhưng source UI/SVG, screenshot và dữ liệu thử của bản này được tạo trên repo của nhóm. Không sử dụng ảnh, logo hay thông tin thành viên nhóm tham khảo làm minh chứng của nhóm mình.
