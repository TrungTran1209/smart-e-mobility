# Báo cáo tiến độ mẫu khi làm việc với giảng viên

Lớp **TN01** · Giảng viên: **TS. Nguyễn Thành Công** · Ngày gặp **[ngày thật]** · Người trình bày **[điền tên]**. Đây là nội dung chuẩn bị, không phải biên bản cuộc gặp đã diễn ra.

## 1. Phần trình bày 3–5 phút

“Nhóm xây dựng VeloHub để quản lý xe, chỗ đỗ và cổng sạc tại các Hub trong khuôn viên. Nhóm chọn modular monolith với FastAPI/React và SQLite persistent để demo trên một máy. Đăng nhập và tự đăng ký Student là phần nhóm bổ sung; backend kiểm tra vai trò và chủ sở hữu, có Student mẫu để mở demo nhanh.

“Bốn phân hệ đã được nối thành nghiệp vụ xuyên suốt: Student giữ/nhận/trả xe; parking và scheduled charging giữ cả cặp tài nguyên; Operator xử lý sạc/sự cố; Supervisor duyệt điều chuyển. Khi xe tới đích mới cập nhật vị trí và hoàn tất kế hoạch. Nhóm chú ý các ca lỗi như booking tranh chấp, rollback khi thiếu cổng, pin đầy nhưng xe cá nhân vẫn chiếm chỗ.

“What-if đóng băng snapshot và chạy engine trên bản sao không có DB handle. A/B dùng cùng cấu hình nền, chỉ khác điều chuyển giả định. Kết quả được xuất JSON hoặc tạo draft để review, chưa tự thi hành. Demo Lab có tua thời gian, hai Student tranh chấp cùng xe và reset dữ liệu mẫu.

“AI hỗ trợ tạo phần lớn code và bản nháp tài liệu. Trách nhiệm tiếp theo của nhóm là đọc theo phân công, tự kiểm thử, chỉnh báo cáo và chụp minh chứng; nhóm khai báo mức hỗ trợ này trong final. Các con số kiểm thử/hiệu năng lấy từ evidence thực, không tự điền kết quả đạt.”

Thay câu “đã đọc/đã kiểm thử” bằng tình trạng thật của thành viên. Trước cuộc gặp, xem VALIDATION.md để có số liệu hiện hành và giới hạn đo.

## 2. Demo ngắn đề xuất 5–7 phút

| Thời lượng | Người | Nội dung | Điều cần giải thích |
|---|---|---|---|
| 1 phút | Người1 | Hub/SoC/khả dụng | Status khác calendar, pin>25, gợi ý không giữ tài nguyên |
| 1–2 phút | Người2 | Giữ→pickup→return, hoặc race/no-show | Một transaction và một winner; SQLite không có row lock |
| 1 phút | Người3 | PRIVATE pin99→full→checkout | Nhả cổng khác nhả chỗ; failover không mất SoC |
| 1–2 phút | Người4 | A/B cùng snapshot→draft | B chỉ khác pre-transfer; draft chưa approve; giả định mô hình |

Nếu thầy muốn xem điều chuyển, thay phần race bằng Supervisor approve → dispatch → arrival, chỉ rõ vị trí xe/chỗ đổi trong DB. Chuẩn bị reset trước, tránh vừa ghi booking lại dùng cùng Student cho race.

## 3. Câu hỏi dự kiến và ý trả lời

- **Vì sao SQLite?** Đề không bắt buộc DB; nhóm chọn file persistent và transaction thật để demo gọn. Một writer dùng BEGIN IMMEDIATE và recheck; không giả SELECT FOR UPDATE của SQLite.
- **Mai đổi DBMS có viết lại không?** Service dùng ports, SQL/WritePolicy nằm ở shared/persistence.py. Cần driver, migration/constraints, kiểm tra row locking/isolation và chạy lại tests; không hứa đổi URL là xong.
- **Có đăng nhập cần thiết không?** Đề không yêu cầu, nhóm bổ sung để có role/ownership và dấu ấn riêng; phạm vi Student đăng ký, staff seed, chưa SSO/quên mật khẩu.
- **A/B có công bằng không?** Kiểm tra snapshot ID/checksum, model/horizon/step/scenario/Hub/tham số nền. Chỉ khác pre-transfers; khác đầu vào báo fair=false. Không tự kết luận B tốt hơn khi KPI không cải thiện.
- **Dữ liệu có thật không?** Tài nguyên/profile là fixture, tiến độ pin/clock và demand được mô phỏng. Chưa có cảm biến và hiệu chuẩn thực tế.
- **AI làm bao nhiêu?** AI sinh phần lớn triển khai/bản nháp/test; nhóm chỉ nhận là hiểu/đã kiểm tra phần thực sự đã đọc và làm, có bảng đóng góp và khai báo rõ.

## 4. Nội dung cần ghi nhận trong buổi gặp

| Vấn đề cần thầy góp ý | Ghi nhận thực tế | Người theo dõi | Hạn |
|---|---|---|---|
| Độ chi tiết các scenario/sequence/activity và chia phần cá nhân | [điền sau khi gặp] | [tên] | [ngày] |
| Mô hình What-if/giới hạn giả định có phù hợp MVP | [điền] | [tên] | [ngày] |
| Định dạng báo cáo final/độ dài/phụ lục diagram | [điền] | [tên] | [ngày] |
| Kỳ vọng kiểm thử và minh chứng trong demo | [điền] | [tên] | [ngày] |

Không điền ý kiến/phê duyệt của giảng viên khi chưa nhận được. Nhóm tự ghi biên bản cuộc gặp với nội dung và thời điểm thực tế.
