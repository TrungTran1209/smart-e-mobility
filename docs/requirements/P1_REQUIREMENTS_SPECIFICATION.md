# SOFTWARE REQUIREMENTS SPECIFICATION (SRS)
## SUB-SYSTEM P1: MOBILITY HUB & VEHICLE MANAGEMENT
**Project:** Smart E-Mobility Hub – VNU-HCM  
**Author:** P1 Owner (Mobility Hub & Vehicle Sub-system)  
**Standard:** IEEE 830 / ISO-IEC-IEEE 29148 Adapted for Software Engineering Course (HK261)

---

### 1. GIỚI THIỆU VÀ PHẠM VI (INTRODUCTION & SCOPE)

#### 1.1 Mục tiêu phân hệ
Phân hệ **P1 – Mobility Hub & Vehicle** chịu trách nhiệm quản lý toàn bộ các thực thể vật lý cốt lõi của mạng lưới di chuyển xanh, bao gồm các Trạm trung chuyển (Mobility Hub), Đội phương tiện điện (Electric Vehicles - E-Bikes và E-Motorbikes), và Hạ tầng chỗ đỗ (Parking Spaces). Phân hệ đảm bảo cung cấp dữ liệu tức thời, chính xác về trạng thái tài nguyên, mức pin và các chỉ số sức chứa phục vụ cho các phân hệ nghiệp vụ đặt chỗ (P2), sạc thông minh (P3) và giám sát toàn mạng (P4).

#### 1.2 Ranh giới hệ thống (System Boundaries)
* **P1 sở hữu (In-Scope):**
  * Danh mục và thuộc tính Hub (Tên, địa điểm, sức chứa tối đa, trạng thái hoạt động).
  * Danh mục và thuộc tính Phương tiện (ID, loại xe, Hub neo đậu, mức pin %, trạng thái vận hành).
  * Danh mục và thuộc tính Chỗ đỗ (ID, loại chỗ, trạng thái chiếm dụng).
  * Logic tính toán khả dụng của phương tiện (Available + Pin > 25%).
  * Logic tính toán các chỉ số sức chứa Hub: Physical Occupancy, Effective Utilization và ngưỡng cảnh báo quá tải ($\ge 80\%$).
  * Quyền cập nhật trạng thái bảo trì kỹ thuật cho xe và chỗ đỗ bởi Operator.
* **P1 không sở hữu (Out-of-Scope):**
  * Nghiệp vụ đặt trước xe, hủy đặt chỗ, mở khóa xe (Pickup), trả xe (Return) $\rightarrow$ thuộc **P2 (Reservation & Student)**.
  * Nghiệp vụ điều phối trụ sạc, phiên sạc, hàng đợi sạc $\rightarrow$ thuộc **P3 (Charging)**.
  * Nghiệp vụ điều phối xe giữa các Hub (Redistribution), quản lý sự cố mạng lưới (Incidents) và mô phỏng What-if $\rightarrow$ thuộc **P4 (Operations & Simulation)**.

---

### 2. TÁC NHÂN HỆ THỐNG (ACTORS)

1. **Student (Sinh viên / Người dùng di chuyển):**
   * Người sử dụng mạng lưới xe điện trong khuôn viên ĐHQG-HCM.
   * Hành vi tương tác với P1: Xem danh sách Hub, xem tình trạng chỗ đỗ của Hub, tìm kiếm và kiểm tra xe khả dụng trước khi đặt chỗ.
2. **Operator (Nhân viên vận hành trạm / Kỹ thuật viên):**
   * Người chịu trách nhiệm giám sát, đảm bảo hạ tầng trạm và xe luôn sẵn sàng hoạt động.
   * Hành vi tương tác với P1: Tra cứu toàn bộ danh mục xe (kể cả xe hỏng, xe sạc), theo dõi sức chứa và tỷ lệ sử dụng của các Hub, nhận diện Hub quá tải, chủ động chuyển trạng thái xe/chỗ đỗ sang diện bảo trì khi phát hiện sự cố.
3. **Database System (Hệ thống dữ liệu / PostgreSQL):**
   * Tác nhân thứ cấp lưu trữ và phản hồi dữ liệu truy vấn về Hub, xe và chỗ đỗ.

---

### 3. ĐẶC TẢ YÊU CẦU CHỨC NĂNG (FUNCTIONAL REQUIREMENTS)

#### 3.1 Nhóm yêu cầu quản lý Mobility Hub (MOB)
* **FR-MOB-01:** Hệ thống phải hiển thị danh sách các Mobility Hub gồm: Hub ID, Tên Hub, Địa chỉ/Vị trí, Trạng thái (Active/Inactive).
* **FR-MOB-02:** Hệ thống phải hiển thị thông tin chi tiết một Hub: Sức chứa chỗ đỗ khả dụng, Số chỗ Occupied, Số chỗ Reserved, Số chỗ còn trống có thể đỗ, Physical Occupancy (%) và Effective Utilization (%).
* **FR-MOB-03:** Hệ thống phải cung cấp chức năng tìm kiếm và lọc Hub theo từ khóa tên hoặc vị trí.

#### 3.2 Nhóm yêu cầu quản lý Phương tiện (VEH)
* **FR-VEH-01:** Hệ thống phải cho phép Operator tra cứu danh mục tất cả phương tiện được gán cho một Hub cụ thể.
* **FR-VEH-02:** Hệ thống phải hiển thị thông tin chi tiết từng xe: Vehicle ID, Loại xe (e-bike / e-motorbike), Hub hiện tại, Vị trí chỗ đỗ, Mức pin (%), Trạng thái pin và Trạng thái vận hành (`Available`, `Reserved`, `In Use`, `Charging`, `Maintenance`).
* **FR-VEH-03:** Hệ thống phải duy trì tính toàn vẹn trạng thái phương tiện khi nhận các sự kiện chuyển đổi hợp lệ từ P2 và P3.

#### 3.3 Nhóm yêu cầu quản lý Chỗ đỗ (PARK)
* **FR-PARK-01:** Hệ thống phải hiển thị danh sách và sơ đồ trạng thái chỗ đỗ thuộc Hub: Space ID, Loại chỗ, Trạng thái (`Available`, `Reserved`, `Occupied`, `Unavailable`).
* **FR-PARK-02:** Hệ thống phải tổng hợp số lượng chỗ đỗ theo từng nhóm trạng thái và tính toán số chỗ thực sự còn trống để tiếp nhận xe trả về.

#### 3.4 Nhóm yêu cầu kiểm tra khả dụng (AVL)
* **FR-AVL-01:** Hệ thống phải cho phép Student tìm kiếm và lọc danh sách xe khả dụng tại một Hub được chọn.
* **FR-AVL-02:** Hệ thống phải xác định một xe là khả dụng khi và chỉ khi thỏa mãn đồng thời: Trạng thái là `Available` **VÀ** Mức pin $> 25\%$.
* **FR-AVL-03:** Hệ thống phải cung cấp API kiểm tra khả dụng cho P2 thực hiện xác thực xung đột cuối cùng tại thời điểm tạo Reservation.

#### 3.5 Nhóm yêu cầu tính toán sức chứa & cảnh báo (CAP)
* **FR-CAP-01:** Hệ thống phải tính toán Physical Occupancy theo công thức:
  $$\text{Physical Occupancy} = \frac{\text{Số chỗ Occupied}}{\text{Sức chứa khả dụng}} \times 100\%$$
* **FR-CAP-02:** Hệ thống phải tính toán Effective Utilization theo công thức:
  $$\text{Effective Utilization} = \frac{\text{Số chỗ Occupied} + \text{Số chỗ Reserved}}{\text{Sức chứa khả dụng}} \times 100\%$$
* **FR-CAP-03:** Hệ thống phải tự động kích hoạt cờ cảnh báo (Capacity Warning Flag) đối với bất kỳ Hub nào có $\text{Effective Utilization} \ge 80\%$.
* **FR-CAP-04:** Hệ thống phải hiển thị giá trị `N/A` nếu sức chứa khả dụng của Hub bằng 0.

#### 3.6 Nhóm yêu cầu quản lý bảo trì tài nguyên (MNT)
* **FR-MNT-01:** Hệ thống phải cho phép Operator chuyển trạng thái của một xe sang `Maintenance` (kèm ghi chú lý do) khi xe đang ở trạng thái `Available`.
* **FR-MNT-02:** Hệ thống phải cho phép Operator chuyển xe từ `Maintenance` trở lại `Available`. Nếu mức pin $\le 25\%$, hệ thống phải cảnh báo pin yếu.
* **FR-MNT-03:** Hệ thống phải cho phép Operator chuyển chỗ đỗ sang `Unavailable` và khôi phục về `Available`.

---

### 4. QUY TẮC NGHIỆP VỤ (BUSINESS RULES)

1. **BR-MOB-01 (Mã Hub duy nhất):** Mỗi Hub sở hữu một mã định danh duy nhất (UUID hoặc Mã chuẩn hóa như HUB_01).
2. **BR-VEH-01 (Mã xe duy nhất):** Mỗi phương tiện có một định danh duy nhất trong toàn hệ thống.
3. **BR-PARK-01 (Tính nhất quán chỗ đỗ):** Mỗi chỗ đỗ chỉ được gán tối đa 1 phương tiện tại một thời điểm.
4. **BR-PARK-02 (Giới hạn sức chứa):** Số lượng xe đỗ (`Occupied`) không vượt quá sức chứa khả dụng của Hub.
5. **BR-BAT-01 (Ngưỡng pin thấp):** Mức pin $\le 25\%$ được định nghĩa là pin thấp (`Low Battery`).
6. **BR-BAT-02 (Miền giá trị pin):** Mức pin hợp lệ bắt buộc nằm trong khoảng $[0\%, 100\%]$.
7. **BR-AVL-01 (Điều kiện khả dụng):** Xe khả dụng $\Leftrightarrow (\text{Status} == \text{Available}) \land (\text{Battery} > 25\%)$.
8. **BR-AVL-02 (Không cho thuê xe không đủ chuẩn):** Các xe đang ở trạng thái `Reserved`, `In Use`, `Charging`, `Maintenance` hoặc pin $\le 25\%$ không được xuất hiện trong danh sách khả dụng cho thuê.
9. **BR-CAP-01 (Ngưỡng cảnh báo Hub):** Hub cảnh báo quá tải khi $\text{Effective Utilization} \ge 80\%$.
10. **BR-CAP-02 (Loại trừ chỗ bảo trì):** Chỗ đỗ có trạng thái `Unavailable` bị loại khỏi mẫu số sức chứa khả dụng.

---

### 5. DANH MỤC USE CASE & MA TRẬN TRUY VẾT (TRACEABILITY MATRIX)

| Use Case ID | Tên Use Case | Actor chính | FR liên quan | BR liên quan |
|---|---|---|---|---|
| **UC-P1-01** | View Mobility Hub Information | Student, Operator | FR-MOB-01, FR-MOB-02, FR-MOB-03, FR-CAP-01, FR-CAP-02 | BR-MOB-01, BR-PARK-02, BR-CAP-02 |
| **UC-P1-02** | Track Vehicle Inventory and Status | Operator | FR-VEH-01, FR-VEH-02, FR-VEH-03 | BR-VEH-01, BR-BAT-01, BR-BAT-02 |
| **UC-P1-03** | View Parking Space Availability | Student, Operator | FR-PARK-01, FR-PARK-02 | BR-PARK-01, BR-PARK-02, BR-CAP-02 |
| **UC-P1-04** | Search and Check Available Vehicles | Student | FR-AVL-01, FR-AVL-02, FR-AVL-03, FR-VEH-02 | BR-VEH-01, BR-BAT-01, BR-AVL-01, BR-AVL-02 |
| **UC-P1-05** | Monitor Hub Capacity and Utilization | Operator | FR-CAP-01, FR-CAP-02, FR-CAP-03, FR-CAP-04 | BR-PARK-02, BR-CAP-01, BR-CAP-02 |
| **UC-P1-06** | Update Resource Maintenance Status | Operator | FR-MNT-01, FR-MNT-02, FR-MNT-03 | BR-VEH-01, BR-PARK-01, BR-MNT-01, BR-MNT-02 |

