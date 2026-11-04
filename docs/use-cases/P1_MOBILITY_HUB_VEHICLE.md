# SMART E-MOBILITY HUB
## P1 – PHÂN HỆ MOBILITY HUB & VEHICLE (TÀI LIỆU ĐẶC TẢ CHI TIẾT)

---

### 1. KẾT LUẬN PHẠM VI USE CASE CỦA P1 (SCOPE & SYSTEM BOUNDARY)

#### 1.1 Trách nhiệm cốt lõi của P1
Phân hệ **P1 – Mobility Hub & Vehicle** phụ trách quản lý thực thể và vòng đời dữ liệu của 3 tài nguyên trung tâm:
1. **Mobility Hub:** Thông tin vị trí, thông số danh mục, trạng thái hoạt động (Active/Inactive), cấu hình sức chứa tối đa.
2. **Vehicle (Phương tiện):** Mã định danh, phân loại phương tiện (Electric Bike / Electric Motorbike), mức pin (%), trạng thái pin, Hub neo đậu hiện tại và trạng thái vận hành.
3. **Parking Space (Chỗ đỗ):** Mã vị trí đỗ, phân loại chỗ đỗ, trạng thái chiếm dụng.
4. **Availability & Capacity Computation:** Tính toán tính khả dụng phương tiện theo thời gian thực (trạng thái `Available` và pin $> 25\%$), tính toán chỉ số lấp đầy thực tế (`Physical Occupancy`), chỉ số sử dụng hiệu dụng (`Effective Utilization`), số chỗ đỗ còn có thể tiếp nhận và gắn cờ cảnh báo quá tải ($\ge 80\%$) tại cấp Hub.
5. **Resource Status Maintenance (Quyền vận hành của Operator):** Cho phép Operator chuyển đổi trạng thái bảo trì/hỏng hóc (`Maintenance` đối với xe, `Unavailable` đối với chỗ đỗ) khi phát sinh hư hỏng vật lý ngoài thực địa.

#### 1.2 Ranh giới nghiệp vụ (Separation of Concerns)
* **Không thuộc P1:** P1 **không** sở hữu nghiệp vụ đặt giữ chỗ (Reservation), hủy đặt chỗ, tính tiền cọc, xác thực người dùng mượn xe, sự kiện Pickup/Return (thuộc **P2 – Reservation & Student**).
* **Không thuộc P1:** P1 **không** điều phối phiên sạc, không quản lý hàng đợi sạc, không lên lịch smart charging (thuộc **P3 – Charging**).
* **Không thuộc P1:** P1 **không** sở hữu dashboard điều phối toàn mạng (Network-wide Redistribution), không quản lý sự cố vận hành tổng thể (Incidents) và không chạy mô phỏng giả định (thuộc **P4 – Operations & Simulation**). P1 chỉ đóng vai trò là **nhà cung cấp dữ liệu nền (Resource & Metrics Data Provider)** cho P2, P3 và P4.

#### 1.3 Danh sách Use Case chuẩn hóa của P1
Để đảm bảo tính cân đối giữa chức năng tra cứu của người dùng cuối (Student) và chức năng quản trị vận hành của nhân viên (Operator), P1 chốt **6 Use Case** ở cấp độ User Goal:

| Mã UC | Tên Use Case | Actor chính | Mục tiêu người dùng |
|---|---|---|---|
| **UC-P1-01** | View Mobility Hub Information | Student, Operator | Tra cứu danh sách và xem chi tiết thông tin địa lý, trạng thái, sức chứa của Hub. |
| **UC-P1-02** | Track Vehicle Inventory and Status | Operator | Giám sát toàn bộ danh mục phương tiện tại Hub, theo dõi trạng thái vận hành và thông số pin. |
| **UC-P1-03** | View Parking Space Availability | Student, Operator | Xem sơ đồ/danh sách chỗ đỗ, nhận biết chỗ trống có thể sử dụng và tình trạng chiếm dụng. |
| **UC-P1-04** | Search and Check Available Vehicles | Student | Tìm kiếm và lọc phương tiện đủ điều kiện vận hành (Available, pin $> 25\%$) để sẵn sàng đặt xe. |
| **UC-P1-05** | Monitor Hub Capacity and Utilization | Operator | Theo dõi các chỉ số lấp đầy, hiệu dụng của Hub và nhận diện Hub có nguy cơ quá tải ($\ge 80\%$). |
| **UC-P1-06** | Update Resource Maintenance Status | Operator | Cập nhật chuyển trạng thái bảo trì/hỏng hóc hoặc khôi phục hoạt động cho xe và chỗ đỗ. |

---

### 2. SƠ ĐỒ USE CASE CHI TIẾT CỦA P1

```
+-----------------------------------------------------------------------------------+
|                            P1 - Mobility Hub & Vehicle                            |
|                                                                                   |
|            +-------------------------------------------+                          |
|            | UC-P1-01: View Mobility Hub Information   |<----------------+        |
|            +-------------------------------------------+                 |        |
|                                                                          |        |
|            +-------------------------------------------+                 |        |
|            | UC-P1-02: Track Vehicle Inventory & Status|<------------+   |        |
|            +-------------------------------------------+             |   |        |
|                                                                      |   |        |
|            +-------------------------------------------+             |   |        |
|   +------->| UC-P1-03: View Parking Space Availability |<--------+   |   |        |
|   |        +-------------------------------------------+         |   |   |        |
|   |                                                              |   |   |        |
|   |        +-------------------------------------------+         |   |   |        |
|   +------->| UC-P1-04: Search & Check Available Veh.   |         |   |   |        |
|   |        +-------------------------------------------+         |   |   |        |
|   |                                                              |   |   |        |
|   |        +-------------------------------------------+         |   |   |        |
|   |        | UC-P1-05: Monitor Hub Capacity & Utiliz.  |<----+   |   |   |        |
|   |        +-------------------------------------------+     |   |   |   |        |
|   |                                                          |   |   |   |        |
|   |        +-------------------------------------------+     |   |   |   |        |
|   |        | UC-P1-06: Update Resource Maint. Status   |<--+ |   |   |   |        |
|   |        +-------------------------------------------+   | |   |   |   |        |
+---|--------------------------------------------------------|-|---|-協力|--+
    |                                                        | |   |   |   |
<<Actor>>                                                <<Actor>> |   |   |
 Student                                                  Operator-+---+---+
```

*Quy ước sơ đồ:*
* **Student:** Chỉ tương tác với các use case phục vụ tìm kiếm, khảo sát thông tin để di chuyển (UC-01, UC-03, UC-04).
* **Operator:** Có quyền xem tất cả thông tin quản trị tài sản (UC-01, UC-02, UC-03), giám sát chỉ số cảnh báo (UC-05) và quyền cập nhật trạng thái bảo trì tài nguyên (UC-06).
* Các use case UC-01 đến UC-05 là luồng thuần đọc/tính toán (Read-only/Query), không làm thay đổi trạng thái vận hành. UC-06 là luồng ghi/cập nhật trạng thái trực tiếp của Operator.

---

### 3. YÊU CẦU CHỨC NĂNG (FUNCTIONAL REQUIREMENTS - FR)

#### 3.1 Interactive Functional Requirements (Yêu cầu chức năng tương tác)

| Mã FR | Yêu cầu chức năng chi tiết | Use Case liên quan |
|---|---|---|
| **FR-MOB-01** | Hệ thống cho phép hiển thị danh mục các Mobility Hub gồm: Mã định danh, tên Hub, tọa độ/địa chỉ vị trí và trạng thái hoạt động (Active/Inactive). | UC-P1-01 |
| **FR-MOB-02** | Hệ thống cho phép xem thông tin chi tiết một Hub: Tổng sức chứa chỗ đỗ, sức chứa khả dụng, số chỗ Occupied, số chỗ Reserved, số chỗ trống có thể đỗ, Physical Occupancy (%) và Effective Utilization (%). | UC-P1-01 |
| **FR-MOB-03** | Hệ thống cung cấp công cụ lọc và tìm kiếm Hub theo tên hoặc khu vực trong khuôn viên ĐHQG-HCM. | UC-P1-01 |
| **FR-VEH-01** | Hệ thống cho phép Operator tra cứu toàn bộ danh mục phương tiện thuộc một Hub được chọn, bao gồm cả phương tiện đang vận hành, đặt chỗ, sạc hoặc bảo trì. | UC-P1-02 |
| **FR-VEH-02** | Hệ thống hiển thị chi tiết phương tiện: Mã định danh (Vehicle ID), Loại xe (e-bike/e-motorbike), Hub hiện tại, Vị trí chỗ đỗ, Mức pin (%), Trạng thái pin (Bình thường / Pin yếu), Trạng thái vận hành (`Available`, `Reserved`, `In Use`, `Charging`, `Maintenance`). | UC-P1-02 |
| **FR-PARK-01** | Hệ thống cho phép xem danh sách và trạng thái chi tiết của từng chỗ đỗ thuộc Hub: Mã chỗ đỗ, loại chỗ đỗ, và trạng thái hiện thời (`Available`, `Reserved`, `Occupied`, `Unavailable`). | UC-P1-03 |
| **FR-PARK-02** | Hệ thống tổng hợp và hiển thị trực quan số lượng chỗ đỗ theo từng nhóm trạng thái, tính toán số chỗ thực sự còn trống để người dùng tiếp nhận trả xe. | UC-P1-03 |
| **FR-AVL-01** | Hệ thống cho phép Student tìm kiếm và lọc danh sách phương tiện khả dụng tại một Hub cụ thể, hỗ trợ lọc theo loại phương tiện. | UC-P1-04 |
| **FR-AVL-02** | Hệ thống chỉ hiển thị các phương tiện thỏa mãn đồng thời: Trạng thái vận hành là `Available` và Mức pin $> 25\%$. | UC-P1-04 |
| **FR-CAP-01** | Hệ thống cung cấp màn hình giám sát cho Operator hiển thị bảng chỉ số sức chứa (Physical Occupancy, Effective Utilization) cho tất cả các Hub trong mạng lưới. | UC-P1-05 |
| **FR-CAP-02** | Hệ thống tự động đánh dấu cảnh báo trực quan (Warning Flag) đối với các Hub có Effective Utilization $\ge 80\%$. | UC-P1-05 |
| **FR-CAP-03** | Hệ thống cho phép Operator sắp xếp/lọc danh sách Hub theo tỷ lệ sử dụng giảm dần để nhận diện ngay các Hub sắp quá tải. | UC-P1-05 |
| **FR-MNT-01** | Hệ thống cho phép Operator chuyển trạng thái của một xe sang `Maintenance` (kèm lý do bảo trì) hoặc đưa xe bảo trì trở lại trạng thái `Available` (nếu pin $> 25\%$). | UC-P1-06 |
| **FR-MNT-02** | Hệ thống cho phép Operator chuyển trạng thái của một chỗ đỗ sang `Unavailable` (khi hư hỏng hạ tầng) hoặc đưa chỗ đỗ trở lại trạng thái `Available`. | UC-P1-06 |

#### 3.2 Non-interactive Functional Requirements (Yêu cầu chức năng nền / Ràng buộc logic hệ thống)

| Mã FR | Yêu cầu chức năng chi tiết |
|---|---|
| **FR-SYS-01** | **Xác thực dữ liệu pin:** Hệ thống tự động từ chối hoặc gắn cờ lỗi đối với bất kỳ bản ghi mức pin nào nằm ngoài biên $0\% - 100\%$. |
| **FR-SYS-02** | **Tự động gắn nhãn pin thấp:** Hệ thống tự động gán nhãn `Low Battery` cho bất kỳ phương tiện nào có mức pin $\le 25\%$. |
| **FR-SYS-03** | **Công thức tính toán sức chứa khả dụng (Usable Capacity):** $Sức\ chứa\ khả\ dụng = Tổng\ số\ chỗ\ đỗ - Số\ chỗ\ đỗ\ Unavailable$. Chỗ đỗ bị hỏng/bảo trì (`Unavailable`) bắt buộc phải loại khỏi mẫu số. |
| **FR-SYS-04** | **Công thức tính tỷ lệ chiếm dụng vật lý (Physical Occupancy):** $Physical\ Occupancy\ (\%) = \frac{Số\ chỗ\ Occupied}{Sức\ chứa\ khả\ dụng} \times 100\%$. Nếu sức chứa khả dụng $= 0$, hệ thống trả về giá trị `N/A`. |
| **FR-SYS-05** | **Công thức tính tỷ lệ sử dụng hiệu dụng (Effective Utilization):** $Effective\ Utilization\ (\%) = \frac{Số\ chỗ\ Occupied + Số\ chỗ\ Reserved}{Sức\ chứa\ khả\ dụng} \times 100\%$. Nếu sức chứa khả dụng $= 0$, hệ thống trả về giá trị `N/A`. |
| **FR-SYS-06** | **Tính số chỗ trống thực tế có thể tiếp nhận xe:** $Số\ chỗ\ có\ thể\ đỗ = Sức\ chứa\ khả\ dụng - Số\ chỗ\ Occupied - Số\ chỗ\ Reserved$. |
| **FR-SYS-07** | **Đồng bộ sự kiện từ module nghiệp vụ:** Hệ thống duy trì tính nhất quán khi nhận sự kiện hợp lệ từ P2 (xe chuyển sang `Reserved`/`In Use`/`Available`; chỗ đỗ chuyển sang `Reserved`/`Occupied`/`Available`) và P3 (xe/chỗ sạc chuyển sang `Charging`). |
| **FR-SYS-08** | **Cung cấp API kiểm tra khả dụng cho P2:** Hệ thống cung cấp endpoint dữ liệu trạng thái để P2 thực hiện bước kiểm tra xung đột cuối cùng (Final Conflict Check) ngay trước khi xác nhận tạo Reservation. |

---

### 4. QUY TẮC NGHIỆP VỤ VÀ MÁY TRẠNG THÁI (BUSINESS RULES & STATE LIFECYCLES)

#### 4.1 Quy tắc nghiệp vụ (Business Rules)

| Mã BR | Quy tắc nghiệp vụ |
|---|---|
| **BR-MOB-01** | Mỗi Mobility Hub có một mã định danh duy nhất (Hub ID) và phải thuộc một khu vực địa lý xác định. |
| **BR-VEH-01** | Mỗi phương tiện có một mã định danh duy nhất (Vehicle ID) và chỉ được gán cho một Hub/Chỗ đỗ duy nhất tại một thời điểm. |
| **BR-PARK-01** | Mỗi chỗ đỗ có mã định danh duy nhất (Parking Space ID) trong phạm vi Hub và chỉ có một trạng thái duy nhất tại một thời điểm. |
| **BR-PARK-02** | Tổng số chỗ `Occupied` thực tế tại Hub không bao giờ được vượt quá sức chứa chỗ đỗ khả dụng. |
| **BR-BAT-01** | Phương tiện được xác định là **Pin thấp (Low Battery)** khi mức pin $\le 25\%$. |
| **BR-AVL-01** | Phương tiện chỉ được xem là khả dụng cho sinh viên đặt mới khi thỏa mãn đồng thời: Trạng thái hiện tại là `Available` **VÀ** Mức pin $> 25\%$. |
| **BR-AVL-02** | Phương tiện ở các trạng thái `Reserved`, `In Use`, `Charging`, `Maintenance` tuyệt đối không được đưa vào danh sách khả dụng cho lượt đặt mới. |
| **BR-CAP-01** | Hệ thống kích hoạt trạng thái **Cảnh báo đầy Hub (Capacity Warning)** khi $Effective\ Utilization \ge 80\%$. |
| **BR-CAP-02** | Chỗ đỗ có trạng thái `Unavailable` không được tính vào sức chứa khả dụng (bị trừ ra khỏi mẫu số). Chỗ đỗ `Reserved` được tính vào tải sử dụng hiệu dụng nhưng không được xem là chỗ trống để tiếp nhận xe mới. |
| **BR-MNT-01** | Operator chỉ được chuyển trạng thái xe sang `Maintenance` khi xe đang ở trạng thái `Available` (không được chuyển khi xe đang có sinh viên thuê `In Use` hoặc đang giữ chỗ `Reserved`). |
| **BR-MNT-02** | Khi chuyển xe từ `Maintenance` trở lại `Available`, hệ thống bắt buộc kiểm tra mức pin; nếu pin $\le 25\%$, hệ thống ghi nhận trạng thái `Available` nhưng gắn cờ pin thấp (chưa đủ điều kiện cho thuê). |

#### 4.2 Máy trạng thái phương tiện (Vehicle State Lifecycle)

```
             [Khởi tạo / Nhập xe]
                      |
                      v
      +--------> (Available) <---------+
      |               |                |
      | (Hết hạn/Hủy) | (P2: Đặt xe)   | (P1: Hoàn tất bảo trì)
      |               v                |
      |          (Reserved)            |
      |               |                |
      |               | (P2: Pickup)   |
      |               v                |
      |           (In Use)             |
      |               |                |
      |               | (P2: Return)   |
      | (P3: Sạc xong)|                |
      |      +--------+                |
      |      |                         |
      |      v                         |
      |  (Charging)                    |
      |                                |
      +------------------------+       |
                               | (P1: Phát hiện hỏng)
                               v       |
                         (Maintenance)-+
```

#### 4.3 Máy trạng thái chỗ đỗ (Parking Space State Lifecycle)

| Trạng thái | Ý nghĩa | Trạng thái có tính vào Usable Capacity? | Sự kiện thay đổi |
|---|---|---|---|
| `Available` | Chỗ đỗ hoàn toàn trống, sẵn sàng cho xe vào đỗ hoặc trả xe | **CÓ** | Xe rời chỗ, hoàn tất bảo trì chỗ đỗ |
| `Reserved` | Chỗ đỗ đang được hệ thống giữ chỗ cho một phiên trả xe/sạc | **CÓ** | P2/P3 kích hoạt giữ chỗ đỗ |
| `Occupied` | Chỗ đỗ đang có phương tiện chiếm giữ trên thực tế | **CÓ** | Xe tiến vào đỗ, xe hoàn tất trả xe |
| `Unavailable` | Chỗ đỗ bị hư hỏng mặt bằng, rào chắn bảo trì | **KHÔNG** (bị trừ khỏi sức chứa khả dụng) | Operator kích hoạt chuyển sang bảo trì (UC-P1-06) |

---

### 5. KỊCH BẢN USE CASE CHI TIẾT (USE CASE SCENARIOS - CHUẨN COCKBURN)

#### UC-P1-01: View Mobility Hub Information
* **Mã Use Case:** UC-P1-01
* **Tên Use Case:** View Mobility Hub Information (Xem thông tin Mobility Hub)
* **Primary Actors:** Student, Operator
* **Secondary Actors:** Database System
* **Scope:** Phân hệ P1 – Mobility Hub & Vehicle
* **Level:** User Goal
* **Stakeholders and Interests:**
  * *Student:* Cần biết danh sách Hub, vị trí chính xác và tình trạng mở cửa để lên kế hoạch di chuyển.
  * *Operator:* Cần tra cứu nhanh hiện trạng hạ tầng từng Hub.
* **Preconditions:** Hệ thống hoạt động bình thường và cơ sở dữ liệu Hub có thể truy xuất.
* **Postconditions:** Thông tin Hub được hiển thị đầy đủ trên giao diện. Trạng thái vận hành của hệ thống không bị thay đổi.
* **Trigger:** Người dùng mở màn hình danh sách Hub hoặc chọn một Hub trên bản đồ/danh mục.
* **Main Success Scenario:**
  1. Người dùng truy cập chức năng danh sách Mobility Hub.
  2. Hệ thống truy xuất cơ sở dữ liệu và hiển thị danh sách Hub (Mã Hub, tên Hub, địa chỉ vị trí, trạng thái hoạt động).
  3. Người dùng chọn một Hub cụ thể để xem chi tiết.
  4. Hệ thống truy xuất và hiển thị màn hình chi tiết Hub bao gồm:
     * Tên và tọa độ vị trí Hub.
     * Sức chứa chỗ đỗ khả dụng.
     * Số chỗ đang có xe đỗ (`Occupied`), số chỗ đang được giữ (`Reserved`), số chỗ còn trống có thể đỗ.
     * Tỷ lệ chiếm dụng vật lý (`Physical Occupancy` %) và tỷ lệ sử dụng hiệu dụng (`Effective Utilization` %).
  5. Người dùng xem thông tin và hoàn tất use case.
* **Alternative / Exception Flows:**
  * **2a. Cơ sở dữ liệu chưa có dữ liệu Hub:**
    * 2a1. Hệ thống hiển thị thông báo: *"Chưa có dữ liệu Mobility Hub trong hệ thống"*.
    * 2a2. Use case kết thúc.
  * **2b. Lỗi kết nối truy xuất cơ sở dữ liệu:**
    * 2b1. Hệ thống hiển thị thông báo lỗi: *"Không thể tải danh sách Hub do lỗi đường truyền. Vui lòng thử lại sau"*.
    * 2b2. Người dùng nhấn nút "Tải lại"; hệ thống quay lại Bước 2. Nếu người dùng thoát, use case kết thúc.
  * **3a. Hub được chọn không tồn tại hoặc đã bị vô hiệu hóa:**
    * 3a1. Hệ thống hiển thị cảnh báo: *"Hub không tồn tại hoặc tạm ngưng hoạt động"*.
    * 3a2. Hệ thống điều hướng người dùng quay lại danh sách Hub ở Bước 2.

---

#### UC-P1-02: Track Vehicle Inventory and Status
* **Mã Use Case:** UC-P1-02
* **Tên Use Case:** Track Vehicle Inventory and Status (Giám sát danh mục và trạng thái phương tiện)
* **Primary Actor:** Operator
* **Secondary Actors:** Database System
* **Scope:** Phân hệ P1 – Mobility Hub & Vehicle
* **Level:** User Goal
* **Stakeholders and Interests:**
  * *Operator:* Cần kiểm soát chi tiết toàn bộ tài sản xe tại Hub, nhận biết ngay các xe hết pin, xe đang bảo trì hoặc xe đang được sử dụng để điều hành kỹ thuật.
* **Preconditions:** Hub tồn tại trên hệ thống và Operator đã được cấp quyền truy cập màn hình quản trị.
* **Postconditions:** Danh mục phương tiện và tình trạng pin được hiển thị đầy đủ, minh bạch. Không thay đổi dữ liệu phương tiện.
* **Trigger:** Operator chọn một Hub và truy cập vào tab "Quản lý Phương tiện".
* **Main Success Scenario:**
  1. Operator chọn Hub cần kiểm tra danh mục xe.
  2. Hệ thống truy xuất cơ sở dữ liệu các phương tiện đang neo đậu hoặc được gán cho Hub này.
  3. Hệ thống hiển thị bảng danh mục phương tiện gồm: Mã xe, Loại xe, Vị trí chỗ đỗ, Mức pin (%), Trạng thái pin và Trạng thái vận hành (`Available`, `Reserved`, `In Use`, `Charging`, `Maintenance`).
  4. Hệ thống kiểm tra điều kiện pin: Phương tiện có pin $\le 25\%$ được tự động đánh dấu nhãn cảnh báo **"Pin thấp"**.
  5. Operator có thể lọc danh sách theo trạng thái vận hành hoặc loại phương tiện.
  6. Operator hoàn tất việc kiểm tra thông tin. Use case kết thúc.
* **Alternative / Exception Flows:**
  * **2a. Hub chưa có phương tiện nào được gán:**
    * 2a1. Hệ thống hiển thị thông báo: *"Hiện tại chưa có phương tiện nào tại Hub này"*.
    * 2a2. Use case kết thúc.
  * **3a. Dữ liệu mức pin bị lỗi (ngoài khoảng 0% - 100%):**
    * 3a1. Hệ thống hiển thị giá trị pin kèm cờ cảnh báo: *"Dữ liệu pin bất thường (Invalid Sensor Data)"*.
    * 3a2. Hệ thống không sử dụng dữ liệu này để tính toán khả dụng và ghi nhận log để kỹ thuật kiểm tra.
    * 3a3. Luồng tiếp tục tại Bước 4.

---

#### UC-P1-03: View Parking Space Availability
* **Mã Use Case:** UC-P1-03
* **Tên Use Case:** View Parking Space Availability (Xem tình trạng chỗ đỗ tại Hub)
* **Primary Actors:** Student, Operator
* **Secondary Actors:** Database System
* **Scope:** Phân hệ P1 – Mobility Hub & Vehicle
* **Level:** User Goal
* **Stakeholders and Interests:**
  * *Student:* Cần biết Hub còn chỗ trống để trả xe hay không trước khi di chuyển đến.
  * *Operator:* Cần theo dõi tỷ lệ lấp đầy chỗ đỗ và các chỗ đỗ bị hỏng cần sửa chữa.
* **Preconditions:** Hub tồn tại trong hệ thống.
* **Postconditions:** Sơ đồ/danh sách chỗ đỗ và số liệu thống kê chỗ trống được hiển thị. Không tạo reservation và không chiếm dụng chỗ đỗ.
* **Trigger:** Người dùng mở xem mục chỗ đỗ của một Hub.
* **Main Success Scenario:**
  1. Người dùng chọn Hub cần xem tình trạng chỗ đỗ.
  2. Hệ thống truy xuất danh sách toàn bộ chỗ đỗ thuộc Hub.
  3. Hệ thống hiển thị danh sách/sơ đồ chỗ đỗ kèm trạng thái trực quan của từng chỗ: `Available`, `Reserved`, `Occupied`, hoặc `Unavailable`.
  4. Hệ thống tổng hợp số liệu và hiển thị:
     * Tổng số chỗ đỗ khả dụng.
     * Số chỗ có thể tiếp nhận xe mới ($Sức\ chứa\ khả\ dụng - Occupied - Reserved$).
     * Số chỗ đang bị hỏng/rào chắn (`Unavailable`).
  5. Người dùng xem thông tin và hoàn tất use case.
* **Alternative / Exception Flows:**
  * **2a. Hub chưa có cấu hình chỗ đỗ:**
    * 2a1. Hệ thống hiển thị thông báo: *"Dữ liệu chỗ đỗ của Hub đang được cập nhật"*.
    * 2a2. Use case kết thúc.
  * **4a. Hub đã hết hoàn toàn chỗ trống khả dụng (Số chỗ có thể đỗ = 0):**
    * 4a1. Hệ thống hiển thị cảnh báo màu đỏ: *"Hub đã kín chỗ - Không thể tiếp nhận thêm xe trả về"*.
    * 4a2. Đối với Student: Hệ thống gợi ý xem chỗ đỗ tại các Hub lân cận. Use case tiếp tục ở Bước 5.

---

#### UC-P1-04: Search and Check Available Vehicles
* **Mã Use Case:** UC-P1-04
* **Tên Use Case:** Search and Check Available Vehicles (Tìm kiếm và kiểm tra xe khả dụng)
* **Primary Actor:** Student
* **Secondary Actors:** Database System, P2 (Reservation Service - consumer)
* **Scope:** Phân hệ P1 – Mobility Hub & Vehicle
* **Level:** User Goal
* **Stakeholders and Interests:**
  * *Student:* Muốn tìm nhanh xe đang rảnh, pin đủ tốt tại Hub để chuẩn bị thực hiện đặt xe (chuyển tiếp sang P2).
* **Preconditions:** Hub tồn tại và đang hoạt động bình thường.
* **Postconditions:** Danh sách các xe sẵn sàng sử dụng được hiển thị. Chưa có lệnh giữ chỗ hay khóa xe nào được tạo ra.
* **Trigger:** Student truy cập màn hình tìm xe tại Hub.
* **Main Success Scenario:**
  1. Student chọn Hub cần tìm xe; có thể tùy chọn lọc theo loại xe (Electric Bike / Electric Motorbike).
  2. Hệ thống truy xuất cơ sở dữ liệu các phương tiện tại Hub.
  3. Hệ thống thực hiện bộ lọc nghiệp vụ khả dụng:
     * Chỉ giữ lại các xe có trạng thái vận hành là `Available`. Loại bỏ các xe `Reserved`, `In Use`, `Charging`, `Maintenance`.
     * Chỉ giữ lại các xe có mức pin $> 25\%$. Loại bỏ các xe có pin thấp $\le 25\%$.
     * Khớp với bộ lọc loại xe mà Student đã chọn (nếu có).
  4. Hệ thống hiển thị danh sách các phương tiện thỏa mãn điều kiện khả dụng gồm: Mã xe, Loại xe, Vị trí chỗ đỗ hiện tại và Mức pin (%).
  5. Student có thể bấm chọn một phương tiện để chuyển sang luồng Đặt xe (thuộc module P2). Use case kết thúc.
* **Alternative / Exception Flows:**
  * **3a. Không có phương tiện nào thỏa mãn điều kiện khả dụng tại Hub:**
    * 3a1. Hệ thống hiển thị thông báo thân thiện: *"Hiện tại không có xe khả dụng tại Hub này (hết xe hoặc xe đang sạc/pin yếu)"*.
    * 3a2. Hệ thống hiển thị nút bấm gợi ý: *"Tìm xe tại Hub gần nhất"*.
    * 3a3. Nếu Student chọn tìm Hub khác, hệ thống quay lại Bước 1 với Hub mới. Nếu không, use case kết thúc.
  * **3b. Tất cả xe tại Hub đều có mức pin $\le 25\%$:**
    * 3b1. Hệ thống thông báo: *"Tất cả xe tại Hub đang cần sạc pin, tạm thời không thể phục vụ chuyến đi mới"*.
    * 3b2. Use case kết thúc.

---

#### UC-P1-05: Monitor Hub Capacity and Utilization
* **Mã Use Case:** UC-P1-05
* **Tên Use Case:** Monitor Hub Capacity and Utilization (Giám sát sức chứa và mức sử dụng Hub)
* **Primary Actor:** Operator
* **Secondary Actors:** Database System
* **Scope:** Phân hệ P1 – Mobility Hub & Vehicle
* **Level:** User Goal
* **Stakeholders and Interests:**
  * *Operator:* Cần cái nhìn bao quát về tải sử dụng của từng Hub để phát hiện nguy cơ quá tải hoặc thiếu hụt chỗ đỗ kịp thời.
* **Preconditions:** Operator đã đăng nhập vào hệ thống quản trị và có quyền giám sát vận hành.
* **Postconditions:** Các chỉ số đo lường hiệu dụng và danh sách Hub cần cảnh báo được hiển thị chính xác.
* **Trigger:** Operator mở màn hình Dashboard giám sát sức chứa của mạng lưới Hub.
* **Main Success Scenario:**
  1. Operator mở chức năng Giám sát sức chứa Hub.
  2. Hệ thống truy xuất dữ liệu sức chứa khả dụng, số lượng chỗ đỗ theo từng trạng thái của tất cả các Hub đang hoạt động.
  3. Với từng Hub, hệ thống tự động tính toán:
     * $Physical\ Occupancy\ (\%) = \frac{Occupied}{Sức\ chứa\ khả\ dụng} \times 100\%$
     * $Effective\ Utilization\ (\%) = \frac{Occupied + Reserved}{Sức\ chứa\ khả\ dụng} \times 100\%$
  4. Hệ thống so sánh $Effective\ Utilization$ với ngưỡng quy định ($80\%$):
     * Nếu $Effective\ Utilization \ge 80\%$, hệ thống tự động đánh dấu Hub với trạng thái **"Cảnh báo quá tải (Capacity Warning)"**.
  5. Hệ thống hiển thị bảng danh sách Hub trực quan, làm nổi bật các Hub vượt ngưỡng cảnh báo.
  6. Operator có thể sắp xếp danh sách theo $Effective\ Utilization$ giảm dần và bấm chọn Hub để xem chi tiết tình trạng xe/chỗ đỗ. Use case kết thúc.
* **Alternative / Exception Flows:**
  * **3a. Hub có sức chứa khả dụng bằng 0 (do toàn bộ chỗ đỗ bị hỏng/Unavailable):**
    * 3a1. Hệ thống hiển thị chỉ số Physical Occupancy và Effective Utilization là `N/A`.
    * 3a2. Hệ thống hiển thị nhãn cảnh báo: *"Hub đang ngưng tiếp nhận (0 usable capacity)"*. Luồng tiếp tục tại Bước 5.
  * **4a. Không có Hub nào vượt ngưỡng cảnh báo:**
    * 4a1. Hệ thống hiển thị trạng thái bình thường của toàn mạng lưới (Màu xanh - Normal).
    * 4a2. Luồng tiếp tục tại Bước 5.

---

#### UC-P1-06: Update Resource Maintenance Status
* **Mã Use Case:** UC-P1-06
* **Tên Use Case:** Update Resource Maintenance Status (Cập nhật trạng thái bảo trì tài nguyên)
* **Primary Actor:** Operator
* **Secondary Actors:** Database System
* **Scope:** Phân hệ P1 – Mobility Hub & Vehicle
* **Level:** User Goal
* **Stakeholders and Interests:**
  * *Operator:* Cần chủ động đưa phương tiện hư hỏng vào diện bảo trì để ngăn sinh viên đặt nhầm, hoặc khóa các chỗ đỗ bị hỏng mặt bằng.
* **Preconditions:** Operator đã xác thực quyền quản trị. Xe hoặc chỗ đỗ cần cập nhật tồn tại trong hệ thống.
* **Postconditions:** Trạng thái của xe hoặc chỗ đỗ được cập nhật vào cơ sở dữ liệu. Số liệu sức chứa/khả dụng của Hub được tự động tính toán lại.
* **Trigger:** Operator phát hiện sự cố vật lý thực tế của xe hoặc chỗ đỗ tại Hub và thực hiện cập nhật trên hệ thống.
* **Main Success Scenario:**
  1. Operator tìm kiếm và chọn Phương tiện hoặc Chỗ đỗ cần cập nhật.
  2. Operator chọn thao tác: "Bắt đầu bảo trì" hoặc "Hoàn tất bảo trì".
  3. Operator nhập ghi chú lý do bảo trì/khắc phục sự cố.
  4. Hệ thống kiểm tra điều kiện chuyển đổi trạng thái hợp lệ:
     * *Đối với xe:* Xe đang ở trạng thái `Available` mới được chuyển sang `Maintenance`.
     * *Đối với chỗ đỗ:* Chỗ đỗ không có xe đang đỗ thực tế mới được chuyển sang `Unavailable`.
  5. Hệ thống cập nhật trạng thái mới vào cơ sở dữ liệu và ghi log lịch sử can thiệp của Operator.
  6. Hệ thống tự động tính toán lại các chỉ số sức chứa (Physical Occupancy, Effective Utilization) và cập nhật số lượng xe khả dụng tại Hub.
  7. Hệ thống hiển thị thông báo: *"Cập nhật trạng thái tài nguyên thành công"*. Use case kết thúc.
* **Alternative / Exception Flows:**
  * **4a. Vi phạm quy tắc chuyển đổi trạng thái xe (Xe đang được giữ chỗ hoặc đang có người thuê):**
    * 4a1. Hệ thống từ chối cập nhật và hiển thị thông báo lỗi: *"Không thể đưa xe vào diện bảo trì vì xe đang ở trạng thái Reserved hoặc In Use. Vui lòng liên hệ bộ phận hỗ trợ khách hàng"*.
    * 4a2. Trạng thái xe được giữ nguyên. Use case kết thúc.
  * **4b. Xe bảo trì xong nhưng pin vẫn $\le 25\%$:**
    * 4b1. Hệ thống cập nhật trạng thái xe về `Available` nhưng hiển thị cảnh báo: *"Xe đã rời diện bảo trì nhưng pin yếu ($\le 25\%$), chưa sẵn sàng cho sinh viên đặt"*.
    * 4b2. Luồng tiếp tục tại Bước 6.

---

### 6. MA TRẬN TRUY VẾT YÊU CẦU (TRACEABILITY MATRIX)

Ma trận dưới đây chứng minh tính liên kết chặt chẽ và không có khoảng trống giữa **Mục tiêu người dùng (Use Case)**, **Yêu cầu chức năng (FR)** và **Quy tắc nghiệp vụ (BR)**:

| Mã Use Case | Tên Use Case | Functional Requirements (FR) | Business Rules (BR) |
|---|---|---|---|
| **UC-P1-01** | View Mobility Hub Information | FR-MOB-01, FR-MOB-02, FR-MOB-03, FR-SYS-03, FR-SYS-04, FR-SYS-05, FR-SYS-06 | BR-MOB-01, BR-PARK-02, BR-CAP-02 |
| **UC-P1-02** | Track Vehicle Inventory and Status | FR-VEH-01, FR-VEH-02, FR-SYS-01, FR-SYS-02 | BR-VEH-01, BR-BAT-01 |
| **UC-P1-03** | View Parking Space Availability | FR-PARK-01, FR-PARK-02, FR-SYS-03, FR-SYS-06 | BR-PARK-01, BR-PARK-02, BR-CAP-02 |
| **UC-P1-04** | Search and Check Available Vehicles | FR-AVL-01, FR-AVL-02, FR-VEH-02, FR-SYS-02, FR-SYS-08 | BR-VEH-01, BR-BAT-01, BR-AVL-01, BR-AVL-02 |
| **UC-P1-05** | Monitor Hub Capacity and Utilization | FR-CAP-01, FR-CAP-02, FR-CAP-03, FR-SYS-03, FR-SYS-04, FR-SYS-05, FR-SYS-06 | BR-PARK-02, BR-CAP-01, BR-CAP-02 |
| **UC-P1-06** | Update Resource Maintenance Status | FR-MNT-01, FR-MNT-02, FR-SYS-03, FR-SYS-07 | BR-VEH-01, BR-PARK-01, BR-MNT-01, BR-MNT-02 |

---

### 7. HƯỚNG DẪN TÍCH HỢP CHO CÁC GIAI ĐOẠN TIẾP THEO

1. **Giai đoạn Submission #2 (Diagrams & Mockups):**
   * *Sequence Diagrams:* Vẽ 2 Sequence Diagrams cho P1 gồm:
     1. Luồng tra cứu và kiểm tra xe khả dụng (`UC-P1-04`).
     2. Luồng cập nhật trạng thái bảo trì tài nguyên và tính toán lại sức chứa (`UC-P1-06`).
   * *Activity Diagrams:* Vẽ sơ đồ hoạt động cho luồng tính toán Effective Utilization và kích hoạt cờ cảnh báo $\ge 80\%$.
2. **Giai đoạn Submission #3 (Class Diagram & Data Modeling):**
   * Các Class trọng tâm của P1: `MobilityHub`, `Vehicle`, `ParkingSpace`, `CapacityMetrics`.
   * Enumerations: `VehicleType` (BIKE, MOTORBIKE), `VehicleStatus` (AVAILABLE, RESERVED, IN_USE, CHARGING, MAINTENANCE), `ParkingStatus` (AVAILABLE, RESERVED, OCCUPIED, UNAVAILABLE).
3. **Giai đoạn Coding (Backend FastAPI):**
   * Cung cấp các RESTful API sạch:
     * `GET /api/v1/mobility/hubs`
     * `GET /api/v1/mobility/hubs/{id}`
     * `GET /api/v1/mobility/hubs/{id}/vehicles?available_only=true`
     * `GET /api/v1/mobility/hubs/{id}/parking-spaces`
     * `GET /api/v1/mobility/hubs/{id}/capacity`
     * `PATCH /api/v1/mobility/vehicles/{id}/status`
     * `PATCH /api/v1/mobility/parking-spaces/{id}/status`

