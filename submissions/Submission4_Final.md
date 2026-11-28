# Submission #final — Báo cáo tổng hợp mẫu

**Smart E-Mobility Hub — Campus Move**  
CO3001 · HK261 · Nhóm **[mã nhóm/lớp]** · Giảng viên **[điền tên]**  
Thành viên **[4 họ tên/MSSV]** · Ngày **[ngày nộp thật]**.

Đây là phần mở đầu, minh chứng demo và khai báo AI của báo cáo final mẫu. Bản PDF/DOCX final đính kèm chứa toàn bộ Submission #1, #2, #3, phụ lục sơ đồ, quy tắc nghiệp vụ và method catalog cùng phần này. Nhóm cần biên tập thông tin, rà nội dung và xuất lại bản nộp chính thức.

## 1. Tóm tắt sản phẩm

Campus Move điều phối tài nguyên Hub, xe điện, chỗ đỗ và cổng sạc trong bối cảnh ĐHQG-HCM. MVP có bốn phân hệ nghiệp vụ chạy xuyên suốt, đăng nhập/đăng ký Student, SQLite persistent và giao diện responsive. Nghiệp vụ ghi dùng transaction ngoài cùng; DB/khóa được tách khỏi service để có thể thay adapter sau này.

Sinh viên tìm/giữ/nhận/trả xe, đỗ và sạc xe cá nhân; vận hành theo dõi mạng lưới/sự cố, duyệt và thực hiện điều chuyển. What-if thử năm kịch bản trên snapshot, so sánh A/B cùng cấu hình nền và tạo draft để review. Demo Lab giúp tái hiện no-show, pin, tranh chấp và reset bằng dữ liệu thật trong DB demo.

## 2. Nội dung Submission #1–#3

Bản final cần giữ đầy đủ đặc tả context/stakeholder/scope/FR/NFR/UC, UI mockups, sequence/activity/state, deployment/development view, class diagrams và mô tả mọi phương thức trên hình. Các phần đó nằm trong các chương được ghép sau phần final này; không chỉ nộp một trang tóm tắt có liên kết thay cho nội dung.

Mọi diagram có hai nguồn PlantUML và Mermaid. Bản PDF mẫu dùng hình PlantUML để tránh lặp cùng nội dung hai lần; mã nguồn và hình Mermaid đầy đủ được bàn giao trong submissions/diagrams để nhóm đối chiếu/chỉnh sửa. Bản nộp có thể chọn một phong cách hình nhất quán, giữ cả hai bản nguồn theo yêu cầu nhóm.

## 3. Minh chứng demo bằng chuỗi màn hình

Các ảnh mẫu sau được công cụ automation chụp trên mã hiện hành. Nhóm cần tự tái hiện, bổ sung ảnh của nhóm và mô tả kết quả đã quan sát. Không gán kết quả automation thành khảo sát/thử nghiệm thủ công chưa diễn ra.

1. Đăng nhập Student mẫu; backend xác định role và tạo phiên.

![Đăng nhập Student](assets/screens/01-login-desktop.png)

2. Chọn Metro và xe đủ pin; tạo booking, hiển thị hạn nhận. Đây chưa phải Rental.

![Booking đã giữ](assets/screens/05-booking-receipt.png)

3. Pickup tạo Rental ACTIVE và nhả chỗ nguồn; xe In Use không còn Hub.

![Chuyến đi đang hoạt động](assets/screens/06-rental-active.png)

4. Đỗ tạm để sạc giữ chuyến ACTIVE; return tại Hub đang đỗ chuyển cùng request sang FLEET và hoàn tất chuyến.

![Sạc giữa chuyến](assets/screens/07-rental-charge.png)

![Trả xe hoàn tất](assets/screens/08-return-completed.png)

5. Đặt cặp chỗ/cổng cho PRIVATE, check-in; pin đầy vẫn chiếm chỗ đến checkout.

![Đặt cặp tài nguyên](assets/screens/09-paired-schedule.png)

![Sạc đầy, parking vẫn CHECKED_IN](assets/screens/10-private-full-occupied.png)

6. Hai Student cùng giữ một xe, đúng một winner và một409; phiên bản tăng đúng một.

![Race hai kết nối](assets/screens/12-demo-race.png)

7. Supervisor approve kế hoạch, Operator dispatch; arrival cập nhật vị trí/occupant rồi mới hoàn tất.

![Kế hoạch được duyệt](assets/screens/17-plan-approved.png)

![Kế hoạch đã tới đích](assets/screens/19-plan-completed.png)

8. A/B cùng snapshot, có biểu đồ/delta đúng đơn vị; tạo DRAFT chưa giữ tài nguyên live.

![Biểu đồ nhu cầu chưa đáp ứng theo phút và bảng delta A/B](assets/screens/25-simulation-comparison.png)

![Draft từ mô phỏng](assets/screens/21-simulation-draft.png)

## 4. Kết quả và giới hạn kiểm thử

Kết quả thực tế được ghép từ submissions/VALIDATION.md, backend-tests-summary.json, performance.json và browser-validation.json. Phân biệt mean với p95/max; benchmark đọc không phải chứng minh hiệu năng mixed read/write hay triển khai Internet. Các assert về dữ liệu DB, rollback, chính xác một winner và hash là cơ sở cho kết luận, không chỉ ảnh giao diện.

SQLite chỉ có một writer. Adapter đã cô lập WritePolicy và SQL; PostgreSQL chưa được chạy/migrate trong bản này. Gate Demo Lab chỉ một process. Thiết bị/profile/demand là giả lập; mô hình18 phút và tiêu hao pin không phải dữ liệu đã hiệu chuẩn. Khả dụng/lịch tương lai vẫn được recheck tại pickup, không dự báo được người thuê trước trả muộn. Chưa có IoT thật, payment, email verification/reset password, SSO hoặc HA.

## 5. Khai báo sử dụng Generative AI — bắt buộc

**Công cụ:** Codex trong môi trường ChatGPT Work, cùng các công cụ đọc file, thực thi cục bộ và tra tài liệu kỹ thuật chính thức. Công cụ render diagram: PlantUML/Mermaid; không phải khảo sát người dùng.

**Phạm vi và mức đóng góp:** AI đã tạo phần lớn mã triển khai mới cho backend/frontend, các bản nháp Submission #1–#final, nguồn sơ đồ, test/benchmark/automation và hướng dẫn. AI cũng tham khảo code/Submission #1/contract cũ của nhóm và xem ba file tham khảo do nhóm cung cấp. Đây là mức hỗ trợ lớn trong việc triển khai và soạn tài liệu, không chỉ sửa chính tả hay gợi ý ý tưởng.

**Phần con người phải xác nhận trước nộp:** nhóm đọc và giải thích được code theo phân công; tự chạy các luồng, rà kết quả và giới hạn; sửa nội dung chưa hợp lý bằng hiểu biết của nhóm; viết phần báo cáo/lesson learned của từng người; bổ sung ảnh và biên bản thật; chịu trách nhiệm về nội dung nộp. Điền bảng dưới theo việc đã thực hiện, không đánh dấu hoàn thành trước.

| Thành viên | Phần đã đọc/giải thích | Kiểm thử/chỉnh sửa đã tự thực hiện | Bằng chứng / ngày |
|---|---|---|---|
| Người1 — [họ tên/MSSV] | [điền thật] | [điền thật] | [điền thật] |
| Người2 — [họ tên/MSSV] | [điền thật] | [điền thật] | [điền thật] |
| Người3 — [họ tên/MSSV] | [điền thật] | [điền thật] | [điền thật] |
| Người4 — [họ tên/MSSV] | [điền thật] | [điền thật] | [điền thật] |

**Nguồn bài khác:** hai PDF và ZIP của nhóm tham khảo chỉ dùng để đối chiếu cấu trúc báo cáo/độ phủ UI/chức năng. Không đưa tên thành viên, kết quả đo hay screenshot của nhóm đó thành kết quả của nhóm mình. Yêu cầu, quy tắc và thiết kế trong bộ submission này được cập nhật theo mã đang bàn giao; lịch sử thay đổi mã có thể đối chiếu trong Git.

## 6. Bài học và kế hoạch hoàn thiện — nhóm viết lại bằng trải nghiệm thật

Các ý để thảo luận: một nhãn status không thay cho calendar; transaction cần bao trọn nghiệp vụ ghép; session cookie không thay authorization; SQLite vẫn cần xử lý race; mô phỏng cần bảo toàn danh tính và không tạo xe từ bộ đếm; benchmark cần định nghĩa phạm vi; mã AI phải được đọc và kiểm chứng. Chỉ ghi thành “bài học nhóm đã rút ra” sau khi các thành viên thực sự thực hiện và thảo luận.

Phần tiếp theo nếu phát triển sản phẩm: kiểm nghiệm với người dùng, xác minh danh tính/khôi phục tài khoản, IoT adapter, hiệu chuẩn profile/mô hình, migration PostgreSQL, quan sát hệ thống và backup/restore được kiểm thử. Không mô tả những hạng mục này như đã hoàn thành.
