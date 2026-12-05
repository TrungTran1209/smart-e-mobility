# Submission #final — Báo cáo tổng hợp mẫu

**Smart E-Mobility Hub — VeloHub**  
CO3001 · HK261 · Lớp **TN01** · Giảng viên: **TS. Nguyễn Thành Công**  
Thành viên: **Võ Lưu Thiên Phú (2412693), Trần Minh Thuật (2413393), Trần Quốc Trung (2413715), Hoàng Minh Hải (2410898)** · Ngày **[ngày nộp thật]**.

Đây là phần mở đầu, minh chứng demo và khai báo AI của báo cáo final mẫu. Bản PDF/DOCX final đính kèm chứa toàn bộ Submission #1, #2, #3, phụ lục sơ đồ, quy tắc nghiệp vụ và method catalog cùng phần này. Nhóm cần biên tập thông tin, rà nội dung và xuất lại bản nộp chính thức.

## 1. Tóm tắt sản phẩm

VeloHub điều phối tài nguyên Hub, xe điện, chỗ đỗ và cổng sạc trong bối cảnh ĐHQG-HCM. MVP có bốn phân hệ nghiệp vụ chạy xuyên suốt, đăng nhập/đăng ký Student, SQLite persistent và giao diện responsive. Nghiệp vụ ghi dùng transaction ngoài cùng; DB/khóa được tách khỏi service để có thể thay adapter sau này.

Sinh viên tìm/giữ/nhận/trả xe, đỗ và sạc xe cá nhân; vận hành theo dõi mạng lưới/sự cố, duyệt và thực hiện điều chuyển. What-if thử năm kịch bản trên snapshot, so sánh A/B cùng cấu hình nền và tạo draft để review. Demo Lab giúp tái hiện no-show, pin, tranh chấp và reset bằng dữ liệu thật trong DB demo.

## 2. Nội dung Submission #1–#3

Bản final cần giữ đầy đủ đặc tả context/stakeholder/scope/FR/NFR/UC, UI mockups, sequence/activity/state, deployment/development view, class diagrams và mô tả mọi phương thức trên hình. Các phần đó nằm trong các chương được ghép sau phần final này; không chỉ nộp một trang tóm tắt có liên kết thay cho nội dung.

Mọi diagram có hai nguồn PlantUML và Mermaid. Bản PDF mẫu dùng hình PlantUML để tránh lặp cùng nội dung hai lần; mã nguồn và hình Mermaid đầy đủ được bàn giao trong submissions/diagrams để nhóm đối chiếu/chỉnh sửa. Bản nộp có thể chọn một phong cách hình nhất quán, giữ cả hai bản nguồn theo yêu cầu nhóm.

## 3. Minh chứng vận hành theo chuỗi màn hình (Working Demonstration)

Nhóm trình diễn trực tiếp trên ứng dụng **VeloHub** (chi tiết bước chạy xem [RUN_AND_DEMO.md](../RUN_AND_DEMO.md)), kết hợp chuỗi ảnh chụp màn hình thực tế cho cả **Phân hệ P4 (Operations & What-if Simulation)** và **Phân hệ P1–P3 (Hành trình Sinh viên)**:

### 3.1. Chuỗi minh chứng Phân hệ P4 — Giám sát, Sự cố, Điều chuyển & What-if

1. **Giám sát toàn mạng (UC-P4-01):** Dashboard hiển thị 12 Hub (11 active), biểu đồ mức sử dụng, bản đồ Leaflet 2D, lọc tài nguyên và chế độ Sáng/Tối Electric Blue.  
   ![Dashboard mạng lưới — Light Mode](assets/screens/13-network-overview.png)
   ![Dashboard mạng lưới — Dark Mode](assets/screens/13b-network-overview-dark.png)
2. **Xử lý sự cố cổng sạc & Vòng đời Incident (UC-P4-02):** Đánh dấu `CP-MET-01` Faulty tự động failover và sinh Incident; Operator/Supervisor xử lý xuyên suốt `NEW → ACKNOWLEDGED → INVESTIGATING → RESOLVED → CLOSED` (đóng sự cố không tự repair cổng).  
   ![Failover cổng sạc lỗi](assets/screens/14-charger-failover.png)
   ![Danh sách sự cố vận hành](assets/screens/15-incidents.png)
   ![Hồ sơ đóng sự cố và timeline](assets/screens/16-incident-timeline.png)
3. **Điều chuyển phương tiện nguyên tử (UC-P4-03 & UC-P4-04):** Tạo kế hoạch `HUB_CAMPUS_EAST → HUB_LIBRARY` (`EV-009`), Supervisor phê duyệt (`APPROVED`), Operator xuất phát (`IN_PROGRESS`) và xác nhận `ARRIVED` cập nhật vị trí/occupant hoàn tất (`COMPLETED`).  
   ![Kế hoạch điều chuyển APPROVED](assets/screens/17-plan-approved.png)
   ![Kế hoạch điều chuyển IN_PROGRESS](assets/screens/18-plan-in-transit.png)
   ![Kế hoạch điều chuyển COMPLETED](assets/screens/19-plan-completed.png)
4. **Tra cứu danh bạ người dùng hỗ trợ vận hành (UC-P4-09):** Xem chỉ đọc 9 tài khoản và hoạt động hiện tại (đặt xe/chuyến đi/đỗ/sạc) để hỗ trợ xử lý sự cố.  
   ![Tra cứu danh bạ người dùng](assets/screens/19b-user-directory.png)
5. **Mô phỏng What-if A/B cô lập & Tạo Plan Draft (UC-P4-05 & UC-P4-06):** Chạy kịch bản `DEMAND_SURGE` tại Metro (Run A), tái sử dụng cùng `snapshot_id` kèm `pre_transfers` (Run B), đối chiếu công bằng và sinh bản nháp `DRAFT` chưa giữ tài nguyên live.  
   ![Phòng mô phỏng What-if A/B](assets/screens/20-simulation-ab.png)
   ![So sánh A/B — Biểu đồ chuỗi thời gian và Delta KPI](assets/screens/simulation_ab_desktop.png)
   ![Bản nháp DRAFT từ kịch bản B](assets/screens/21-simulation-draft.png)
6. **Demo Lab (Concurrency Race) & Nhật ký kiểm toán bất biến (Append-only Audit Log) + Mobile P4:**  
   ![Demo Lab tranh chấp đồng thời](assets/screens/12-demo-race.png)
   ![Nhật ký kiểm toán bất biến](assets/screens/22-audit.png)
   ![Giao diện vận hành P4 trên mobile 390px](assets/screens/23-operator-mobile.png)

### 3.2. Chuỗi minh chứng Phân hệ P1–P3 — Hành trình Sinh viên (Desktop & Mobile)

1. **Đăng nhập & Khám phá Hub (UC-P1):** Đăng nhập tài khoản Student/Staff, khám phá 12 Hub trên bản đồ Leaflet 2D và kiểm tra sức chứa/xe khả dụng (desktop & mobile).  
   ![Đăng nhập desktop](assets/screens/login_desktop.png)
   ![Đăng nhập mobile](assets/screens/login_mobile.png)
   ![Khám phá Hub desktop](assets/screens/hub_desktop.png)
   ![Khám phá Hub mobile](assets/screens/hub_mobile.png)
2. **Đặt xe & Chuyến đi (UC-P2):** Chọn xe đủ pin, tạo Booking (`RESERVED` + thanh đếm ngược hạn nhận trên topbar), chuyển sang tab Chuyến đi để nhận xe/trả xe.  
   ![Đặt xe desktop](assets/screens/book_bike_desktop.png)
   ![Đặt xe mobile](assets/screens/book_bike_mobile.png)
   ![Chuyến đi đang giữ xe và hạn nhận](assets/screens/journeys_desktop.png)
3. **Đỗ xe & Sạc điện cho xe cá nhân (UC-P3):** Nhập thông tin xe cá nhân và mức pin trực tiếp khi đặt cặp chỗ đỗ + cổng sạc, theo dõi trạng thái sạc và check-out.  
   ![Đỗ xe và sạc desktop](assets/screens/park_charged_desktop.png)
   ![Đỗ xe và sạc mobile](assets/screens/park_charged_mobile.png)

## 4. Kết quả và giới hạn kiểm thử

Kết quả thực tế được ghép từ submissions/VALIDATION.md, backend-tests-summary.json, performance.json và browser-validation.json. Phân biệt mean với p95/max; benchmark đọc không phải chứng minh hiệu năng mixed read/write hay triển khai Internet. Các assert về dữ liệu DB, rollback, chính xác một winner và hash là cơ sở cho kết luận, không chỉ ảnh giao diện.

SQLite chỉ có một writer. Adapter đã cô lập WritePolicy và SQL; PostgreSQL chưa được chạy/migrate trong bản này. Gate Demo Lab chỉ một process. Thiết bị/profile/demand là giả lập; mô hình18 phút và tiêu hao pin không phải dữ liệu đã hiệu chuẩn. Khả dụng/lịch tương lai vẫn được recheck tại pickup, không dự báo được người thuê trước trả muộn. Chưa có IoT thật, payment, email verification/reset password, SSO hoặc HA.

## 5. Khai báo sử dụng Generative AI — bắt buộc

**Công cụ sử dụng thực tế:**
- **Google Antigravity (mô hình Gemini / Claude):** hỗ trợ rà soát kiến trúc và mã nguồn giữa các nhánh, đặc tả chi tiết phân hệ P4, tự động hóa kiểm thử/chụp ảnh minh chứng giao diện VeloHub trên Chrome Headless, đồng bộ tài liệu Markdown và biên dịch bản xuất DOCX/PDF.
- **OpenAI ChatGPT / Codex:** hỗ trợ sinh khung mã nguồn ban đầu cho các module backend/frontend, bản nháp ban đầu của các tài liệu Submission và bộ kiểm thử tự động.
- **Công cụ dựng sơ đồ:** PlantUML và Mermaid để biên dịch 38 cặp mã nguồn `.puml`/`.mmd` sang ảnh PNG (không thay thế bước kiểm tra ngữ nghĩa nghiệp vụ của thành viên).

**Phạm vi và mức đóng góp:**
- AI đóng vai trò hỗ trợ mức cao trong việc sinh mã nguồn triển khai, bản nháp đặc tả kỹ thuật, kiểm thử tự động và công cụ đóng gói tài liệu.
- Nhóm giữ vai trò xác định yêu cầu nghiệp vụ theo đề bài CO3001, chọn kiến trúc Modular Monolith + SQLite persistent, rà soát quy tắc ranh giới phân hệ (đặc biệt là cô lập mô phỏng P4, khóa giao dịch, không thêm trạng thái `In Transit` sai hợp đồng), tự kiểm chứng trên ứng dụng chạy thật và biên tập nội dung cuối cùng trước khi nộp.

**Phần con người xác nhận trước khi nộp (giữ nguyên khung để 4 thành viên điền đúng phần việc thực tế):**

| Thành viên | Phần đã đọc/giải thích | Kiểm thử/chỉnh sửa đã tự thực hiện | Bằng chứng / ngày |
|---|---|---|---|
| Võ Lưu Thiên Phú — 2412693 | [điền thật] | [điền thật] | [điền thật] |
| Trần Minh Thuật — 2413393 | [điền thật] | [điền thật] | [điền thật] |
| Trần Quốc Trung — 2413715 | [điền thật] | [điền thật] | [điền thật] |
| Hoàng Minh Hải — 2410898 | [điền thật] | [điền thật] | [điền thật] |

**Nguồn bài khác:** các tài liệu tham khảo đầu vào chỉ dùng để đối chiếu cấu trúc trình bày; không sử dụng mã nguồn, thông tin tác giả, kết quả đo hay ảnh chụp màn hình của nhóm khác làm minh chứng của nhóm mình. Mọi thay đổi mã nguồn và tài liệu đều có lịch sử đối chiếu minh bạch trong Git.

## 6. Bài học và kế hoạch hoàn thiện — nhóm viết lại bằng trải nghiệm thật

Các ý để thảo luận: một nhãn status không thay cho calendar; transaction cần bao trọn nghiệp vụ ghép; session cookie không thay authorization; SQLite vẫn cần xử lý race; mô phỏng cần bảo toàn danh tính và không tạo xe từ bộ đếm; benchmark cần định nghĩa phạm vi; mã AI phải được đọc và kiểm chứng. Chỉ ghi thành “bài học nhóm đã rút ra” sau khi các thành viên thực sự thực hiện và thảo luận.

Phần tiếp theo nếu phát triển sản phẩm: kiểm nghiệm với người dùng, xác minh danh tính/khôi phục tài khoản, IoT adapter, hiệu chuẩn profile/mô hình, migration PostgreSQL, quan sát hệ thống và backup/restore được kiểm thử. Không mô tả những hạng mục này như đã hoàn thành.
