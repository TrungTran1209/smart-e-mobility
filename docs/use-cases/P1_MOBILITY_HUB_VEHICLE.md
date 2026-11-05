# SMART E-MOBILITY HUB — PHÂN HỆ P1
# ĐẶC TẢ YÊU CẦU & USE CASE CHI TIẾT: MOBILITY HUB & VEHICLE MANAGEMENT

**Dự án:** Smart E-Mobility Hub – Khu đô thị ĐHQG-HCM  
**Phân hệ:** P1 – Mobility Hub & Vehicle  
**Tác giả:** P1 Owner  
**Phiên bản:** 2.0 — Cập nhật 04/11/2026  
**Tiêu chuẩn:** IEEE 830 / Cockburn Full-Dress Use Case  

---

## MỤC LỤC

1. [Phạm vi & Ranh giới hệ thống](#1-phạm-vi--ranh-giới-hệ-thống)
2. [Tác nhân hệ thống (Actors)](#2-tác-nhân-hệ-thống-actors)
3. [Sơ đồ Use Case tổng quan](#3-sơ-đồ-use-case-tổng-quan)
4. [Sơ đồ Use Case chi tiết từng UC](#4-sơ-đồ-use-case-chi-tiết-từng-uc)
5. [Yêu cầu chức năng (Functional Requirements)](#5-yêu-cầu-chức-năng-functional-requirements)
6. [Quy tắc nghiệp vụ (Business Rules)](#6-quy-tắc-nghiệp-vụ-business-rules)
7. [Máy trạng thái (State Diagrams)](#7-máy-trạng-thái-state-diagrams)
8. [Kịch bản Use Case chi tiết (Cockburn Full-Dress)](#8-kịch-bản-use-case-chi-tiết-cockburn-full-dress)
9. [Ma trận truy vết yêu cầu (Traceability Matrix)](#9-ma-trận-truy-vết-yêu-cầu-traceability-matrix)
10. [Ánh xạ Use Case → API Endpoint](#10-ánh-xạ-use-case--api-endpoint)
11. [Hướng dẫn tích hợp các giai đoạn tiếp theo](#11-hướng-dẫn-tích-hợp-các-giai-đoạn-tiếp-theo)

---

## 1. PHẠM VI & RANH GIỚI HỆ THỐNG

### 1.1 Trách nhiệm cốt lõi của P1

Phân hệ **P1 – Mobility Hub & Vehicle** phụ trách quản lý toàn bộ vòng đời dữ liệu của 3 thực thể tài nguyên trung tâm:

1. **Mobility Hub** — Thông tin vị trí, thông số danh mục, trạng thái hoạt động (Active/Inactive), cấu hình sức chứa tối đa.
2. **Vehicle (Phương tiện điện)** — Mã định danh, phân loại (Electric Bike / Electric Motorbike), mức pin (%), trạng thái pin, Hub neo đậu hiện tại và trạng thái vận hành.
3. **Parking Space (Chỗ đỗ)** — Mã vị trí đỗ, phân loại chỗ đỗ, trạng thái chiếm dụng.

Ngoài ra, P1 chịu trách nhiệm:

4. **Availability & Capacity Computation** — Tính toán tính khả dụng phương tiện theo thời gian thực (trạng thái `Available` và pin > 25%), tính toán chỉ số lấp đầy (`Physical Occupancy`), chỉ số sử dụng hiệu dụng (`Effective Utilization`), số chỗ đỗ còn có thể tiếp nhận và gắn cờ cảnh báo quá tải (≥ 80%) tại cấp Hub.
5. **Resource Status Maintenance** — Cho phép Operator chuyển đổi trạng thái bảo trì/hỏng hóc (`Maintenance` đối với xe, `Unavailable` đối với chỗ đỗ) khi phát sinh hư hỏng vật lý ngoài thực địa.

### 1.2 Ranh giới nghiệp vụ (Separation of Concerns)

| Nghiệp vụ | Không thuộc P1 | Thuộc phân hệ |
|---|---|---|
| Đặt giữ chỗ, hủy đặt, pickup/return xe | ✗ | **P2** – Reservation & Student |
| Phiên sạc, hàng đợi sạc, smart charging | ✗ | **P3** – Charging |
| Dashboard toàn mạng, Incident, Redistribution, What-if | ✗ | **P4** – Operations & Simulation |

> **Vai trò của P1:** Nhà cung cấp dữ liệu nền (Resource & Metrics Data Provider) cho P2, P3 và P4. P1 cung cấp API kiểm tra khả dụng cho P2 gọi khi tạo Reservation, và cung cấp capacity metrics cho P4 hiển thị trên dashboard toàn mạng.

### 1.3 Tổng quan Use Case của P1

P1 chốt **6 Use Case** ở cấp độ User Goal:

| Mã UC | Tên Use Case | Actor chính | Loại luồng | Mục tiêu |
|---|---|---|---|---|
| **UC-P1-01** | View Mobility Hub Information | Student, Operator | Read-only | Tra cứu danh sách và xem chi tiết thông tin Hub |
| **UC-P1-02** | Track Vehicle Inventory and Status | Operator | Read-only | Giám sát toàn bộ danh mục xe và thông số pin |
| **UC-P1-03** | View Parking Space Availability | Student, Operator | Read-only | Xem tình trạng chỗ đỗ, nhận biết chỗ trống |
| **UC-P1-04** | Search and Check Available Vehicles | Student | Read-only | Tìm xe đủ điều kiện (Available, pin > 25%) |
| **UC-P1-05** | Monitor Hub Capacity and Utilization | Operator | Read-only | Theo dõi chỉ số lấp đầy, nhận diện Hub quá tải |
| **UC-P1-06** | Update Resource Maintenance Status | Operator | **Write** | Cập nhật trạng thái bảo trì xe và chỗ đỗ |

---

## 2. TÁC NHÂN HỆ THỐNG (ACTORS)

### 2.1 Primary Actors

| Actor | Vai trò | Tương tác với Use Case |
|---|---|---|
| **Student** (Sinh viên) | Người sử dụng mạng lưới xe điện trong khuôn viên ĐHQG-HCM. Tra cứu Hub, tìm xe khả dụng, xem chỗ đỗ để chuẩn bị thuê xe hoặc trả xe. | UC-P1-01, UC-P1-03, UC-P1-04 |
| **Operator** (Nhân viên vận hành) | Người chịu trách nhiệm giám sát hạ tầng trạm và xe. Theo dõi tài sản, kiểm tra pin, giám sát sức chứa, cập nhật trạng thái bảo trì. | UC-P1-01, UC-P1-02, UC-P1-03, UC-P1-05, UC-P1-06 |

### 2.2 Secondary Actors

| Actor | Vai trò |
|---|---|
| **Database System** (PostgreSQL) | Tác nhân thứ cấp lưu trữ và phản hồi dữ liệu Hub, xe, chỗ đỗ |
| **P2 – Reservation Service** | Gọi API kiểm tra khả dụng của P1 khi cần xác nhận tạo Reservation |
| **P4 – Operations Service** | Tiêu thụ capacity metrics từ P1 để hiển thị trên dashboard toàn mạng |

---

## 3. SƠ ĐỒ USE CASE TỔNG QUAN

### 3.1 Sơ đồ tổng quan toàn phân hệ P1

> **File PlantUML:** [`docs/diagrams/use-case/P1_overview_use_case.puml`](../diagrams/use-case/P1_overview_use_case.puml)  
> **Cách render:** Truy cập [plantuml.com/plantuml](http://www.plantuml.com/plantuml/uml/) → dán nội dung file `.puml` → nhấn Submit.

```plantuml
@startuml P1_UseCase_Overview
!theme plain
skinparam backgroundColor white
skinparam handwritten false
skinparam defaultFontName "Segoe UI"
skinparam defaultFontSize 13
skinparam actorStyle stickman
skinparam packageStyle rectangle
skinparam roundcorner 10
skinparam shadowing false

skinparam usecase {
    BackgroundColor #E3F2FD
    BorderColor #1565C0
    BorderThickness 2
    FontSize 12
    StereotypeFontSize 10
}

skinparam rectangle {
    BackgroundColor #FAFAFA
    BorderColor #37474F
    BorderThickness 2
    FontSize 14
    FontStyle bold
}

skinparam actor {
    BackgroundColor #FFFFFF
    BorderColor #212121
    BorderThickness 1.5
    FontSize 13
    FontColor #212121
}

skinparam note {
    BackgroundColor #FFF9C4
    BorderColor #F9A825
    FontSize 11
}

left to right direction

actor "Student\n(Sinh viên)" as Student
actor "Operator\n(Nhân viên vận hành)" as Operator

rectangle "<<subsystem>>\nP1 – Mobility Hub & Vehicle Management" as P1 {
    usecase "**UC-P1-01**\nView Mobility Hub\nInformation" as UC01
    usecase "**UC-P1-02**\nTrack Vehicle Inventory\nand Status" as UC02
    usecase "**UC-P1-03**\nView Parking Space\nAvailability" as UC03
    usecase "**UC-P1-04**\nSearch and Check\nAvailable Vehicles" as UC04
    usecase "**UC-P1-05**\nMonitor Hub Capacity\nand Utilization" as UC05
    usecase "**UC-P1-06**\nUpdate Resource\nMaintenance Status" as UC06 #FFF3E0;line:E65100
}

Student -- UC01
Student -- UC03
Student -- UC04

Operator -- UC01
Operator -- UC02
Operator -- UC03
Operator -- UC05
Operator -- UC06

usecase "**P2:** Reserve Vehicle\n<<external>>" as P2_EXT #F5F5F5;line:9E9E9E
usecase "**P4:** Monitor Network\n<<external>>" as P4_EXT #F5F5F5;line:9E9E9E

UC04 ..> P2_EXT : <<triggers>>
UC05 ..> P4_EXT : <<provides data>>
@enduml
```

### 3.2 Mô tả quy ước sơ đồ

| Ký hiệu | Ý nghĩa |
|---|---|
| Đường liền (──) | Association: Actor trực tiếp tương tác với Use Case |
| Đường đứt (···>) với `<<include>>` | Use Case luôn bao gồm một use case con |
| Đường đứt (···>) với `<<extend>>` | Use Case mở rộng khi điều kiện cụ thể xảy ra |
| Đường đứt (···>) với `<<triggers>>` | Kết thúc UC này kích hoạt UC thuộc phân hệ khác |
| Đường đứt (···>) với `<<provides data>>` | Cung cấp dữ liệu cho phân hệ khác tiêu thụ |
| Hình bầu dục nền cam (#FFF3E0) | Use Case có thao tác **ghi/cập nhật** trạng thái |
| Hình bầu dục nền xanh (#E3F2FD) | Use Case thuần **đọc/truy vấn** (read-only) |
| Hình bầu dục nền xám (#F5F5F5) | Use Case thuộc phân hệ ngoài (external) |

---

## 4. SƠ ĐỒ USE CASE CHI TIẾT TỪNG UC

### 4.1 UC-P1-01: View Mobility Hub Information

> **File:** [`P1_UC01_view_hub_info.puml`](../diagrams/use-case/P1_UC01_view_hub_info.puml)

```plantuml
@startuml P1_UC01
!theme plain
skinparam backgroundColor white
skinparam defaultFontName "Segoe UI"
skinparam defaultFontSize 12
skinparam actorStyle stickman
skinparam packageStyle rectangle
skinparam roundcorner 10
skinparam shadowing false

skinparam actor {
    BackgroundColor #FFFFFF
    BorderColor #212121
    BorderThickness 1.5
    FontSize 12
}

skinparam usecase {
    BackgroundColor #E3F2FD
    BorderColor #1565C0
    BorderThickness 2
    FontSize 11
}

left to right direction

actor "Student" as S
actor "Operator" as O

rectangle "UC-P1-01: View Mobility Hub Information" {
    usecase "Xem danh sách Hub\n(Hub list + search)" as UC01_LIST
    usecase "Xem chi tiết Hub\n(Location, Capacity,\nOccupancy %, Utilization %)" as UC01_DETAIL
    usecase "Tính toán Capacity\nMetrics" as UC01_CALC

    UC01_LIST ..> UC01_DETAIL : <<include>>
    UC01_DETAIL ..> UC01_CALC : <<include>>
}

S -- UC01_LIST
O -- UC01_LIST
@enduml
```

**Phân rã logic:**
- **Xem danh sách Hub:** Người dùng truy cập, hệ thống hiển thị tất cả Hub kèm tìm kiếm theo tên/vị trí (FR-MOB-01, FR-MOB-03).
- **Xem chi tiết Hub:** Khi chọn Hub cụ thể, hệ thống `<<include>>` truy xuất thông tin chi tiết (FR-MOB-02).
- **Tính toán Capacity Metrics:** Luôn được `<<include>>` khi hiển thị chi tiết — tính Usable Capacity, Physical Occupancy, Effective Utilization (FR-SYS-03 → FR-SYS-06).

---

### 4.2 UC-P1-02: Track Vehicle Inventory and Status

> **File:** [`P1_UC02_track_vehicle.puml`](../diagrams/use-case/P1_UC02_track_vehicle.puml)

```plantuml
@startuml P1_UC02
!theme plain
skinparam backgroundColor white
skinparam defaultFontName "Segoe UI"
skinparam defaultFontSize 12
skinparam actorStyle stickman
skinparam packageStyle rectangle
skinparam roundcorner 10
skinparam shadowing false

skinparam actor {
    BackgroundColor #FFFFFF
    BorderColor #212121
    BorderThickness 1.5
    FontSize 12
}

skinparam usecase {
    BackgroundColor #E3F2FD
    BorderColor #1565C0
    BorderThickness 2
    FontSize 11
}

left to right direction

actor "Operator" as O

rectangle "UC-P1-02: Track Vehicle Inventory and Status" {
    usecase "Tra cứu danh mục xe\ntại Hub" as UC02_LIST
    usecase "Lọc xe theo trạng thái\nhoặc loại phương tiện" as UC02_FILTER
    usecase "Tự động gán nhãn\nLow Battery\n(pin ≤ 25%)" as UC02_BATTERY

    UC02_LIST ..> UC02_BATTERY : <<include>>
    UC02_LIST <.. UC02_FILTER : <<extend>>\n[Operator chọn bộ lọc]
}

O -- UC02_LIST
@enduml
```

**Phân rã logic:**
- **Tra cứu danh mục:** Operator chọn Hub, hệ thống hiển thị **toàn bộ** xe (kể cả Reserved, In Use, Charging, Maintenance) — khác UC-P1-04 chỉ hiển thị xe khả dụng (FR-VEH-01, FR-VEH-02).
- **Tự động gán nhãn Low Battery:** `<<include>>` — Luôn thực hiện; xe có pin ≤ 25% được đánh dấu cảnh báo (FR-SYS-02, BR-BAT-01).
- **Lọc nâng cao:** `<<extend>>` — Chỉ kích hoạt khi Operator chọn bộ lọc theo trạng thái hoặc loại xe.

---

### 4.3 UC-P1-03: View Parking Space Availability

> **File:** [`P1_UC03_view_parking.puml`](../diagrams/use-case/P1_UC03_view_parking.puml)

```plantuml
@startuml P1_UC03
!theme plain
skinparam backgroundColor white
skinparam defaultFontName "Segoe UI"
skinparam defaultFontSize 12
skinparam actorStyle stickman
skinparam packageStyle rectangle
skinparam roundcorner 10
skinparam shadowing false

skinparam actor {
    BackgroundColor #FFFFFF
    BorderColor #212121
    BorderThickness 1.5
    FontSize 12
}

skinparam usecase {
    BackgroundColor #E3F2FD
    BorderColor #1565C0
    BorderThickness 2
    FontSize 11
}

left to right direction

actor "Student" as S
actor "Operator" as O

rectangle "UC-P1-03: View Parking Space Availability" {
    usecase "Xem danh sách/sơ đồ\nchỗ đỗ tại Hub" as UC03_LIST
    usecase "Tổng hợp số lượng\ntheo trạng thái" as UC03_COUNT
    usecase "Hiển thị cảnh báo\nHub kín chỗ" as UC03_WARN

    UC03_LIST ..> UC03_COUNT : <<include>>
    UC03_LIST <.. UC03_WARN : <<extend>>\n[spaces_available = 0]
}

S -- UC03_LIST
O -- UC03_LIST
@enduml
```

**Phân rã logic:**
- **Xem danh sách chỗ đỗ:** Trạng thái từng chỗ: `Available`, `Reserved`, `Occupied`, `Unavailable` (FR-PARK-01).
- **Tổng hợp số lượng:** `<<include>>` — Đếm theo nhóm trạng thái, tính số chỗ thực sự còn trống để tiếp nhận xe (FR-PARK-02).
- **Cảnh báo kín chỗ:** `<<extend>>` — Chỉ hiển thị khi không còn chỗ nào tiếp nhận xe trả về, kèm gợi ý Hub lân cận.

---

### 4.4 UC-P1-04: Search and Check Available Vehicles

> **File:** [`P1_UC04_check_available.puml`](../diagrams/use-case/P1_UC04_check_available.puml)

```plantuml
@startuml P1_UC04
!theme plain
skinparam backgroundColor white
skinparam defaultFontName "Segoe UI"
skinparam defaultFontSize 12
skinparam actorStyle stickman
skinparam packageStyle rectangle
skinparam roundcorner 10
skinparam shadowing false

skinparam actor {
    BackgroundColor #FFFFFF
    BorderColor #212121
    BorderThickness 1.5
    FontSize 12
}

skinparam usecase {
    BackgroundColor #E3F2FD
    BorderColor #1565C0
    BorderThickness 2
    FontSize 11
}

left to right direction

actor "Student" as S

rectangle "UC-P1-04: Search and Check Available Vehicles" {
    usecase "Chọn Hub và\nlọc loại xe" as UC04_SELECT
    usecase "Lọc nghiệp vụ:\nStatus = Available\nAND Battery > 25%" as UC04_FILTER
    usecase "Hiển thị danh sách\nxe khả dụng" as UC04_RESULT
    usecase "Gợi ý Hub lân cận\nnếu không có xe" as UC04_SUGGEST

    UC04_SELECT ..> UC04_FILTER : <<include>>
    UC04_FILTER ..> UC04_RESULT : <<include>>
    UC04_SELECT <.. UC04_SUGGEST : <<extend>>\n[0 xe thỏa điều kiện]
}

S -- UC04_SELECT

usecase "P2: Reserve Vehicle\n<<external>>" as P2
UC04_RESULT ..> P2 : <<triggers>>
@enduml
```

**Phân rã logic:**
- **Lọc nghiệp vụ khả dụng:** `<<include>>` — Luôn áp dụng bộ lọc kép: `Status == Available` **VÀ** `Battery > 25%` (BR-AVL-01). Loại bỏ mọi xe Reserved, In Use, Charging, Maintenance (BR-AVL-02).
- **Gợi ý Hub lân cận:** `<<extend>>` — Chỉ kích hoạt khi không có xe nào thỏa điều kiện tại Hub hiện tại.
- **Chuyển tiếp sang P2:** `<<triggers>>` — Khi Student chọn một xe, luồng chuyển sang module P2 để tạo Reservation. P1 không tạo reservation.

---

### 4.5 UC-P1-05: Monitor Hub Capacity and Utilization

> **File:** [`P1_UC05_monitor_capacity.puml`](../diagrams/use-case/P1_UC05_monitor_capacity.puml)

```plantuml
@startuml P1_UC05
!theme plain
skinparam backgroundColor white
skinparam defaultFontName "Segoe UI"
skinparam defaultFontSize 12
skinparam actorStyle stickman
skinparam packageStyle rectangle
skinparam roundcorner 10
skinparam shadowing false

skinparam actor {
    BackgroundColor #FFFFFF
    BorderColor #212121
    BorderThickness 1.5
    FontSize 12
}

skinparam usecase {
    BackgroundColor #E3F2FD
    BorderColor #1565C0
    BorderThickness 2
    FontSize 11
}

left to right direction

actor "Operator" as O

rectangle "UC-P1-05: Monitor Hub Capacity and Utilization" {
    usecase "Truy xuất dữ liệu\nsức chứa toàn mạng" as UC05_FETCH
    usecase "Tính Physical Occupancy\nvà Effective Utilization" as UC05_CALC
    usecase "Đánh dấu Capacity\nWarning Flag" as UC05_FLAG
    usecase "Sắp xếp Hub theo\nUtilization giảm dần" as UC05_SORT

    UC05_FETCH ..> UC05_CALC : <<include>>
    UC05_CALC ..> UC05_FLAG : <<include>>
    UC05_FETCH <.. UC05_SORT : <<extend>>\n[Operator chọn sắp xếp]
}

O -- UC05_FETCH

usecase "P4: Network Overview\n<<external>>" as P4
UC05_FLAG ..> P4 : <<provides data>>
@enduml
```

**Phân rã logic:**
- **Tính toán metrics:** `<<include>>` — Với từng Hub: Physical Occupancy = Occupied / Usable × 100%; Effective Utilization = (Occupied + Reserved) / Usable × 100%.
- **Đánh dấu cảnh báo:** `<<include>>` — Nếu Effective Utilization ≥ 80%, tự động gắn cờ "Capacity Warning" (BR-CAP-01). Nếu Usable = 0, trả N/A (FR-CAP-04).
- **Sắp xếp:** `<<extend>>` — Operator tùy chọn sắp xếp danh sách theo Utilization giảm dần (FR-CAP-03).
- **Cung cấp dữ liệu cho P4:** `<<provides data>>` — P4 tiêu thụ metrics này để hiển thị trên Network Overview Dashboard.

---

### 4.6 UC-P1-06: Update Resource Maintenance Status

> **File:** [`P1_UC06_maintenance.puml`](../diagrams/use-case/P1_UC06_maintenance.puml)

```plantuml
@startuml P1_UC06
!theme plain
skinparam backgroundColor white
skinparam defaultFontName "Segoe UI"
skinparam defaultFontSize 12
skinparam actorStyle stickman
skinparam packageStyle rectangle
skinparam roundcorner 10
skinparam shadowing false

skinparam actor {
    BackgroundColor #FFFFFF
    BorderColor #212121
    BorderThickness 1.5
    FontSize 12
}

skinparam usecase {
    BackgroundColor #FFF3E0
    BorderColor #E65100
    BorderThickness 2
    FontSize 11
}

left to right direction

actor "Operator" as O

rectangle "UC-P1-06: Update Resource Maintenance Status" #FFF3E0 {
    usecase "Chọn xe hoặc\nchỗ đỗ cần cập nhật" as UC06_SELECT
    usecase "Chuyển xe:\nAvailable → Maintenance" as UC06_VEH_M
    usecase "Khôi phục xe:\nMaintenance → Available" as UC06_VEH_R
    usecase "Chuyển chỗ đỗ:\nAvailable → Unavailable" as UC06_PARK_M
    usecase "Khôi phục chỗ đỗ:\nUnavailable → Available" as UC06_PARK_R
    usecase "Tính lại\nCapacity Metrics" as UC06_RECALC
    usecase "Cảnh báo pin thấp\nsau bảo trì" as UC06_WARN

    UC06_SELECT <|-- UC06_VEH_M
    UC06_SELECT <|-- UC06_VEH_R
    UC06_SELECT <|-- UC06_PARK_M
    UC06_SELECT <|-- UC06_PARK_R

    UC06_VEH_M ..> UC06_RECALC : <<include>>
    UC06_VEH_R ..> UC06_RECALC : <<include>>
    UC06_PARK_M ..> UC06_RECALC : <<include>>
    UC06_PARK_R ..> UC06_RECALC : <<include>>

    UC06_VEH_R <.. UC06_WARN : <<extend>>\n[pin ≤ 25%]
}

O -- UC06_SELECT
@enduml
```

**Phân rã logic — Đây là UC phức tạp nhất của P1:**
- **4 thao tác con (generalization):** Xe → Maintenance, Xe → Available, Chỗ đỗ → Unavailable, Chỗ đỗ → Available.
- **Kiểm tra điều kiện tiên quyết:**
  - *Xe:* Chỉ xe đang `Available` mới được chuyển sang `Maintenance` (BR-MNT-01). Xe `Reserved`/`In Use` bị từ chối (HTTP 409).
  - *Chỗ đỗ:* Chỉ chỗ đỗ trống (không có xe) mới được đánh dấu `Unavailable`.
- **Tính lại Capacity:** `<<include>>` — Sau mỗi thao tác bảo trì, hệ thống tự động tính lại Physical Occupancy, Effective Utilization và cập nhật cờ cảnh báo.
- **Cảnh báo pin thấp:** `<<extend>>` — Khi xe bảo trì xong được khôi phục về `Available` nhưng pin ≤ 25%, hệ thống cảnh báo: xe chưa đủ điều kiện cho thuê (BR-MNT-02).

---

## 5. YÊU CẦU CHỨC NĂNG (FUNCTIONAL REQUIREMENTS)

### 5.1 Interactive Functional Requirements

| Mã FR | Yêu cầu chức năng | UC liên quan |
|---|---|---|
| **FR-MOB-01** | Hiển thị danh mục Hub gồm: Hub ID, Tên, Địa chỉ, Trạng thái (Active/Inactive) | UC-P1-01 |
| **FR-MOB-02** | Hiển thị chi tiết Hub: Sức chứa khả dụng, Occupied, Reserved, chỗ trống, Physical Occupancy (%), Effective Utilization (%) | UC-P1-01 |
| **FR-MOB-03** | Tìm kiếm và lọc Hub theo tên hoặc vị trí | UC-P1-01 |
| **FR-VEH-01** | Cho phép Operator tra cứu toàn bộ danh mục xe tại Hub (mọi trạng thái) | UC-P1-02 |
| **FR-VEH-02** | Hiển thị chi tiết xe: Vehicle ID, Loại, Hub, Chỗ đỗ, Pin (%), Trạng thái pin, Trạng thái vận hành | UC-P1-02 |
| **FR-PARK-01** | Hiển thị danh sách và trạng thái từng chỗ đỗ thuộc Hub | UC-P1-03 |
| **FR-PARK-02** | Tổng hợp số lượng chỗ đỗ theo nhóm trạng thái, tính số chỗ trống thực tế | UC-P1-03 |
| **FR-AVL-01** | Cho phép Student tìm kiếm và lọc xe khả dụng tại Hub, hỗ trợ lọc theo loại xe | UC-P1-04 |
| **FR-AVL-02** | Chỉ hiển thị xe thỏa đồng thời: Status = `Available` VÀ Pin > 25% | UC-P1-04 |
| **FR-CAP-01** | Hiển thị bảng chỉ số sức chứa (Physical Occupancy, Effective Utilization) cho tất cả Hub | UC-P1-05 |
| **FR-CAP-02** | Tự động đánh dấu cảnh báo (Warning Flag) khi Effective Utilization ≥ 80% | UC-P1-05 |
| **FR-CAP-03** | Cho phép Operator sắp xếp Hub theo tỷ lệ sử dụng giảm dần | UC-P1-05 |
| **FR-MNT-01** | Cho phép Operator chuyển xe sang `Maintenance` (kèm lý do) hoặc khôi phục về `Available` | UC-P1-06 |
| **FR-MNT-02** | Cho phép Operator chuyển chỗ đỗ sang `Unavailable` hoặc khôi phục về `Available` | UC-P1-06 |

### 5.2 Non-interactive Functional Requirements (Ràng buộc logic hệ thống)

| Mã FR | Yêu cầu | Công thức / Quy tắc |
|---|---|---|
| **FR-SYS-01** | Xác thực dữ liệu pin | Từ chối hoặc gắn cờ lỗi khi pin ngoài [0%, 100%] |
| **FR-SYS-02** | Tự động gắn nhãn pin thấp | Pin ≤ 25% → nhãn `Low Battery` |
| **FR-SYS-03** | Sức chứa khả dụng | `Usable Capacity = Total Spaces − Unavailable Spaces` |
| **FR-SYS-04** | Tỷ lệ chiếm dụng vật lý | `Physical Occupancy (%) = Occupied / Usable Capacity × 100%` |
| **FR-SYS-05** | Tỷ lệ sử dụng hiệu dụng | `Effective Utilization (%) = (Occupied + Reserved) / Usable Capacity × 100%` |
| **FR-SYS-06** | Số chỗ có thể tiếp nhận xe | `Available for Return = Usable Capacity − Occupied − Reserved` |
| **FR-SYS-07** | Đồng bộ sự kiện từ P2, P3 | Duy trì nhất quán khi nhận sự kiện chuyển trạng thái hợp lệ |
| **FR-SYS-08** | API kiểm tra khả dụng cho P2 | Endpoint read-only để P2 gọi Final Conflict Check trước khi tạo Reservation |

---

## 6. QUY TẮC NGHIỆP VỤ (BUSINESS RULES)

| Mã BR | Quy tắc | Ảnh hưởng |
|---|---|---|
| **BR-MOB-01** | Mỗi Hub có mã định danh duy nhất và thuộc một khu vực xác định | Data integrity |
| **BR-VEH-01** | Mỗi xe có mã duy nhất, chỉ gán cho 1 Hub/Chỗ đỗ tại một thời điểm | Data integrity |
| **BR-PARK-01** | Mỗi chỗ đỗ có mã duy nhất trong phạm vi Hub, chỉ 1 trạng thái tại một thời điểm | Data integrity |
| **BR-PARK-02** | Tổng Occupied không vượt quá Usable Capacity | Ràng buộc sức chứa |
| **BR-BAT-01** | Pin ≤ 25% → được xác định là **Low Battery** | UC-P1-02, UC-P1-04 |
| **BR-AVL-01** | Xe khả dụng ⇔ Status = `Available` **AND** Battery > 25% | UC-P1-04 |
| **BR-AVL-02** | Xe `Reserved`/`In Use`/`Charging`/`Maintenance` không xuất hiện trong danh sách khả dụng | UC-P1-04 |
| **BR-CAP-01** | Cảnh báo quá tải khi Effective Utilization ≥ 80% | UC-P1-05 |
| **BR-CAP-02** | Chỗ đỗ `Unavailable` bị loại khỏi mẫu số Usable Capacity; `Reserved` tính vào Effective Utilization nhưng không phải chỗ trống | UC-P1-01, UC-P1-05 |
| **BR-MNT-01** | Chỉ xe đang `Available` mới được chuyển sang `Maintenance` | UC-P1-06 |
| **BR-MNT-02** | Xe khôi phục từ `Maintenance` → `Available` nhưng pin ≤ 25%: hệ thống cảnh báo chưa đủ điều kiện cho thuê | UC-P1-06 |

---

## 7. MÁY TRẠNG THÁI (STATE DIAGRAMS)

### 7.1 Vehicle State Lifecycle

> **File:** [`P1_vehicle_state_diagram.puml`](../diagrams/use-case/P1_vehicle_state_diagram.puml)

```plantuml
@startuml VehicleState
[*] --> Available : Khởi tạo / Seed

state Available #C8E6C9
state Reserved #FFF9C4
state "In Use" as InUse #FFCCBC
state Charging #BBDEFB
state Maintenance #FFCDD2

Available --> Reserved : P2: Tạo Reservation
Reserved --> Available : P2: Hủy / Hết hạn 15p
Reserved --> InUse : P2: Pickup
InUse --> Available : P2: Return
InUse --> Charging : P3: Bắt đầu sạc
Charging --> Available : P3: Sạc xong
Available --> Maintenance : P1: Operator đánh dấu hỏng (BR-MNT-01)
Maintenance --> Available : P1: Hoàn tất bảo trì (BR-MNT-02)
@enduml
```

| Trạng thái | Module kích hoạt | Khả dụng để đặt? | Ghi chú |
|---|---|---|---|
| `Available` | Seed / P2 Return / P3 Sạc xong / P1 Hoàn tất bảo trì | **CÓ** (nếu pin > 25%) | Trạng thái nghỉ mặc định |
| `Reserved` | P2 tạo Reservation | KHÔNG | Giữ chỗ tối đa 15 phút |
| `In Use` | P2 Pickup | KHÔNG | Sinh viên đang sử dụng |
| `Charging` | P3 bắt đầu phiên sạc | KHÔNG | Xe đang cắm sạc |
| `Maintenance` | **P1** Operator cập nhật (UC-P1-06) | KHÔNG | Hỏng hóc / Bảo dưỡng |

### 7.2 Parking Space State Lifecycle

> **File:** [`P1_parking_state_diagram.puml`](../diagrams/use-case/P1_parking_state_diagram.puml)

```plantuml
@startuml ParkingState
[*] --> Available : Khởi tạo / Seed

state Available #C8E6C9
state Reserved #FFF9C4
state Occupied #FFCCBC
state Unavailable #FFCDD2

Available --> Reserved : P2/P3: Giữ chỗ đỗ
Reserved --> Occupied : P2: Xe tiến vào
Occupied --> Available : P2: Xe rời chỗ
Reserved --> Available : P2: Hủy giữ chỗ
Available --> Unavailable : P1: Operator đánh dấu hỏng
Unavailable --> Available : P1: Hoàn tất sửa chữa
@enduml
```

| Trạng thái | Tính vào Usable Capacity? | Tính vào Effective Utilization? | Chỗ trống nhận xe? |
|---|---|---|---|
| `Available` | ✔ | ✗ | ✔ |
| `Reserved` | ✔ | ✔ | ✗ |
| `Occupied` | ✔ | ✔ (Physical Occupancy) | ✗ |
| `Unavailable` | **✗** (bị loại khỏi mẫu số) | ✗ | ✗ |

---

## 8. KỊCH BẢN USE CASE CHI TIẾT (COCKBURN FULL-DRESS)

### UC-P1-01: View Mobility Hub Information

| Trường | Nội dung |
|---|---|
| **Mã UC** | UC-P1-01 |
| **Tên** | View Mobility Hub Information (Xem thông tin Mobility Hub) |
| **Primary Actors** | Student, Operator |
| **Secondary Actors** | Database System |
| **Scope** | Phân hệ P1 – Mobility Hub & Vehicle |
| **Level** | User Goal |
| **Stakeholders** | *Student:* Cần biết danh sách Hub, vị trí và tình trạng để lên kế hoạch di chuyển. *Operator:* Cần tra cứu nhanh hiện trạng hạ tầng từng Hub. |
| **Preconditions** | Hệ thống hoạt động bình thường, CSDL Hub có thể truy xuất |
| **Postconditions** | Thông tin Hub được hiển thị đầy đủ. **Không** thay đổi trạng thái vận hành |
| **Trigger** | Người dùng mở màn hình danh sách Hub hoặc chọn một Hub trên danh mục |

**Main Success Scenario:**
1. Người dùng truy cập chức năng danh sách Mobility Hub.
2. Hệ thống truy xuất CSDL và hiển thị danh sách Hub (Mã Hub, tên, địa chỉ, trạng thái hoạt động).
3. Người dùng chọn một Hub cụ thể để xem chi tiết.
4. Hệ thống truy xuất và hiển thị chi tiết Hub:
   - Tên và tọa độ vị trí Hub.
   - Sức chứa chỗ đỗ khả dụng (Usable Capacity).
   - Số chỗ Occupied, Reserved, số chỗ còn trống có thể đỗ.
   - Physical Occupancy (%) và Effective Utilization (%).
5. Người dùng xem thông tin. Use case kết thúc.

**Alternative / Exception Flows:**
- **2a. Không có dữ liệu Hub:** 2a1. Hiển thị *"Chưa có dữ liệu Mobility Hub trong hệ thống"*. 2a2. Use case kết thúc.
- **2b. Lỗi kết nối CSDL:** 2b1. Hiển thị lỗi *"Không thể tải danh sách Hub. Vui lòng thử lại"*. 2b2. Người dùng nhấn "Tải lại" → quay lại Bước 2. Nếu thoát → use case kết thúc.
- **3a. Hub không tồn tại hoặc bị vô hiệu hóa:** 3a1. Hiển thị *"Hub không tồn tại hoặc tạm ngưng"*. 3a2. Điều hướng về danh sách Hub (Bước 2).

---

### UC-P1-02: Track Vehicle Inventory and Status

| Trường | Nội dung |
|---|---|
| **Mã UC** | UC-P1-02 |
| **Tên** | Track Vehicle Inventory and Status (Giám sát danh mục và trạng thái phương tiện) |
| **Primary Actor** | Operator |
| **Secondary Actors** | Database System |
| **Scope** | Phân hệ P1 – Mobility Hub & Vehicle |
| **Level** | User Goal |
| **Stakeholders** | *Operator:* Cần kiểm soát chi tiết toàn bộ tài sản xe tại Hub — phát hiện xe hết pin, xe bảo trì, xe đang sử dụng. |
| **Preconditions** | Hub tồn tại, Operator đã được cấp quyền truy cập quản trị |
| **Postconditions** | Danh mục xe và tình trạng pin được hiển thị. **Không** thay đổi dữ liệu |
| **Trigger** | Operator chọn Hub và truy cập tab "Quản lý Phương tiện" |

**Main Success Scenario:**
1. Operator chọn Hub cần kiểm tra.
2. Hệ thống truy xuất các phương tiện được gán cho Hub.
3. Hệ thống hiển thị bảng danh mục: Mã xe, Loại, Chỗ đỗ, Pin (%), Trạng thái pin, Trạng thái vận hành.
4. Phương tiện có pin ≤ 25% được tự động đánh dấu **"Pin thấp"** (BR-BAT-01).
5. Operator có thể lọc theo trạng thái vận hành hoặc loại xe.
6. Operator hoàn tất kiểm tra. Use case kết thúc.

**Alternative / Exception Flows:**
- **2a. Hub chưa có xe:** 2a1. Hiển thị *"Chưa có phương tiện nào tại Hub này"*. 2a2. Use case kết thúc.
- **3a. Dữ liệu pin bất thường (ngoài 0–100%):** 3a1. Hiển thị giá trị kèm cờ *"Invalid Sensor Data"*. 3a2. Không sử dụng cho tính toán khả dụng. 3a3. Tiếp tục Bước 4.

---

### UC-P1-03: View Parking Space Availability

| Trường | Nội dung |
|---|---|
| **Mã UC** | UC-P1-03 |
| **Tên** | View Parking Space Availability (Xem tình trạng chỗ đỗ) |
| **Primary Actors** | Student, Operator |
| **Secondary Actors** | Database System |
| **Scope** | Phân hệ P1 – Mobility Hub & Vehicle |
| **Level** | User Goal |
| **Stakeholders** | *Student:* Cần biết Hub còn chỗ trống để trả xe. *Operator:* Theo dõi tỷ lệ lấp đầy và chỗ đỗ hỏng. |
| **Preconditions** | Hub tồn tại trong hệ thống |
| **Postconditions** | Sơ đồ chỗ đỗ và thống kê được hiển thị. **Không** tạo reservation |
| **Trigger** | Người dùng mở xem mục chỗ đỗ của Hub |

**Main Success Scenario:**
1. Người dùng chọn Hub cần xem tình trạng chỗ đỗ.
2. Hệ thống truy xuất danh sách toàn bộ chỗ đỗ thuộc Hub.
3. Hệ thống hiển thị danh sách/sơ đồ chỗ đỗ kèm trạng thái trực quan: `Available`, `Reserved`, `Occupied`, `Unavailable`.
4. Hệ thống tổng hợp số liệu:
   - Tổng số chỗ đỗ khả dụng (Usable Capacity).
   - Số chỗ có thể tiếp nhận xe mới (Usable − Occupied − Reserved).
   - Số chỗ đang bị hỏng/rào chắn (Unavailable).
5. Người dùng xem thông tin. Use case kết thúc.

**Alternative / Exception Flows:**
- **2a. Hub chưa có cấu hình chỗ đỗ:** 2a1. Hiển thị *"Dữ liệu chỗ đỗ đang được cập nhật"*. 2a2. Use case kết thúc.
- **4a. Hub đã kín chỗ (Available for Return = 0):** 4a1. Cảnh báo *"Hub đã kín chỗ — Không thể tiếp nhận thêm xe"*. 4a2. Gợi ý Hub lân cận (đối với Student). Use case tiếp tục Bước 5.

---

### UC-P1-04: Search and Check Available Vehicles

| Trường | Nội dung |
|---|---|
| **Mã UC** | UC-P1-04 |
| **Tên** | Search and Check Available Vehicles (Tìm kiếm và kiểm tra xe khả dụng) |
| **Primary Actor** | Student |
| **Secondary Actors** | Database System, P2 (Reservation Service — consumer) |
| **Scope** | Phân hệ P1 – Mobility Hub & Vehicle |
| **Level** | User Goal |
| **Stakeholders** | *Student:* Muốn tìm nhanh xe rảnh, pin đủ để thuê. |
| **Preconditions** | Hub tồn tại và đang hoạt động |
| **Postconditions** | Danh sách xe sẵn sàng được hiển thị. **Không** tạo reservation hay khóa xe |
| **Trigger** | Student truy cập màn hình tìm xe tại Hub |

**Main Success Scenario:**
1. Student chọn Hub; tùy chọn lọc theo loại xe (Electric Bike / Electric Motorbike).
2. Hệ thống truy xuất các phương tiện tại Hub.
3. Hệ thống áp dụng bộ lọc nghiệp vụ khả dụng:
   - Chỉ giữ xe có Status = `Available`. Loại bỏ `Reserved`, `In Use`, `Charging`, `Maintenance`.
   - Chỉ giữ xe có Battery > 25%. Loại bỏ xe pin ≤ 25%.
   - Khớp bộ lọc loại xe (nếu có).
4. Hệ thống hiển thị danh sách xe khả dụng: Mã xe, Loại, Chỗ đỗ, Pin (%).
5. Student chọn xe để chuyển sang luồng Đặt xe (P2). Use case kết thúc.

**Alternative / Exception Flows:**
- **3a. Không có xe thỏa điều kiện:** 3a1. Thông báo *"Hiện tại không có xe khả dụng tại Hub này"*. 3a2. Gợi ý *"Tìm xe tại Hub gần nhất"*. 3a3. Student chọn Hub khác → quay lại Bước 1. Nếu không → use case kết thúc.
- **3b. Tất cả xe pin ≤ 25%:** 3b1. Thông báo *"Tất cả xe tại Hub đang cần sạc, tạm thời không phục vụ"*. 3b2. Use case kết thúc.

---

### UC-P1-05: Monitor Hub Capacity and Utilization

| Trường | Nội dung |
|---|---|
| **Mã UC** | UC-P1-05 |
| **Tên** | Monitor Hub Capacity and Utilization (Giám sát sức chứa và mức sử dụng Hub) |
| **Primary Actor** | Operator |
| **Secondary Actors** | Database System |
| **Scope** | Phân hệ P1 – Mobility Hub & Vehicle |
| **Level** | User Goal |
| **Stakeholders** | *Operator:* Cần cái nhìn bao quát về tải sử dụng từng Hub để phát hiện nguy cơ quá tải kịp thời. |
| **Preconditions** | Operator đã đăng nhập, có quyền giám sát vận hành |
| **Postconditions** | Chỉ số sức chứa và danh sách Hub cảnh báo được hiển thị chính xác |
| **Trigger** | Operator mở Dashboard giám sát sức chứa |

**Main Success Scenario:**
1. Operator mở chức năng Giám sát sức chứa Hub.
2. Hệ thống truy xuất dữ liệu sức chứa của tất cả Hub đang hoạt động.
3. Với từng Hub, hệ thống tính toán:
   - Physical Occupancy (%) = Occupied / Usable Capacity × 100%
   - Effective Utilization (%) = (Occupied + Reserved) / Usable Capacity × 100%
4. So sánh Effective Utilization với ngưỡng 80%:
   - Nếu ≥ 80% → tự động đánh dấu **"Capacity Warning"** (BR-CAP-01).
5. Hiển thị bảng Hub trực quan, làm nổi bật Hub vượt ngưỡng.
6. Operator có thể sắp xếp theo Utilization giảm dần và chọn Hub xem chi tiết. Use case kết thúc.

**Alternative / Exception Flows:**
- **3a. Hub có Usable Capacity = 0 (toàn bộ chỗ đỗ Unavailable):** 3a1. Physical Occupancy và Effective Utilization hiển thị `N/A`. 3a2. Nhãn cảnh báo *"Hub đang ngưng tiếp nhận (0 usable capacity)"*. Tiếp tục Bước 5.
- **4a. Không có Hub nào vượt ngưỡng:** 4a1. Hiển thị trạng thái bình thường (Normal). Tiếp tục Bước 5.

---

### UC-P1-06: Update Resource Maintenance Status

| Trường | Nội dung |
|---|---|
| **Mã UC** | UC-P1-06 |
| **Tên** | Update Resource Maintenance Status (Cập nhật trạng thái bảo trì tài nguyên) |
| **Primary Actor** | Operator |
| **Secondary Actors** | Database System |
| **Scope** | Phân hệ P1 – Mobility Hub & Vehicle |
| **Level** | User Goal |
| **Stakeholders** | *Operator:* Cần chủ động đưa xe hỏng vào bảo trì để ngăn sinh viên đặt nhầm, hoặc khóa chỗ đỗ hỏng mặt bằng. |
| **Preconditions** | Operator đã xác thực quyền quản trị. Xe hoặc chỗ đỗ cần cập nhật tồn tại trong hệ thống |
| **Postconditions** | Trạng thái xe/chỗ đỗ được cập nhật. Capacity metrics được **tự động tính lại** |
| **Trigger** | Operator phát hiện sự cố vật lý thực tế và thực hiện cập nhật trên hệ thống |

**Main Success Scenario:**
1. Operator tìm kiếm và chọn Phương tiện hoặc Chỗ đỗ cần cập nhật.
2. Operator chọn thao tác: "Bắt đầu bảo trì" hoặc "Hoàn tất bảo trì".
3. Operator nhập ghi chú lý do bảo trì/khắc phục.
4. Hệ thống kiểm tra điều kiện chuyển đổi hợp lệ:
   - *Xe:* Chỉ xe đang `Available` mới được chuyển sang `Maintenance` (BR-MNT-01).
   - *Chỗ đỗ:* Chỉ chỗ trống (không có xe đỗ) mới được chuyển sang `Unavailable`.
5. Hệ thống cập nhật trạng thái mới vào CSDL và ghi log lịch sử.
6. Hệ thống tự động tính lại Physical Occupancy, Effective Utilization và cập nhật cờ cảnh báo.
7. Hiển thị *"Cập nhật trạng thái tài nguyên thành công"*. Use case kết thúc.

**Alternative / Exception Flows:**
- **4a. Xe đang Reserved hoặc In Use:** 4a1. Từ chối (HTTP 409): *"Không thể đưa xe vào bảo trì vì xe đang Reserved hoặc In Use"*. 4a2. Trạng thái giữ nguyên. Use case kết thúc.
- **4b. Xe bảo trì xong nhưng pin ≤ 25%:** 4b1. Cập nhật về `Available` nhưng cảnh báo: *"Xe đã rời bảo trì nhưng pin yếu (≤ 25%), chưa sẵn sàng cho thuê"* (BR-MNT-02). 4b2. Tiếp tục Bước 6.
- **4c. Chỗ đỗ đang có xe (Occupied hoặc Reserved):** 4c1. Từ chối: *"Chỉ chỗ đỗ trống mới được đánh dấu Unavailable"*. 4c2. Use case kết thúc.
- **1a. Xe/chỗ đỗ không tồn tại:** 1a1. Hiển thị lỗi (HTTP 404): *"Tài nguyên không tìm thấy"*. 1a2. Use case kết thúc.

---

## 9. MA TRẬN TRUY VẾT YÊU CẦU (TRACEABILITY MATRIX)

| Mã UC | Tên Use Case | FR liên quan | BR liên quan | API Endpoint |
|---|---|---|---|---|
| **UC-P1-01** | View Mobility Hub Information | FR-MOB-01, FR-MOB-02, FR-MOB-03, FR-SYS-03→06 | BR-MOB-01, BR-PARK-02, BR-CAP-02 | `GET /hubs`, `GET /hubs/{id}` |
| **UC-P1-02** | Track Vehicle Inventory and Status | FR-VEH-01, FR-VEH-02, FR-SYS-01, FR-SYS-02 | BR-VEH-01, BR-BAT-01 | `GET /hubs/{id}/vehicles` |
| **UC-P1-03** | View Parking Space Availability | FR-PARK-01, FR-PARK-02, FR-SYS-03, FR-SYS-06 | BR-PARK-01, BR-PARK-02, BR-CAP-02 | `GET /hubs/{id}/parking-spaces` |
| **UC-P1-04** | Search and Check Available Vehicles | FR-AVL-01, FR-AVL-02, FR-VEH-02, FR-SYS-02, FR-SYS-08 | BR-AVL-01, BR-AVL-02, BR-BAT-01 | `GET /hubs/{id}/vehicles?available_only=true`, `GET /vehicles/{id}/availability` |
| **UC-P1-05** | Monitor Hub Capacity and Utilization | FR-CAP-01→03, FR-SYS-03→06 | BR-CAP-01, BR-CAP-02, BR-PARK-02 | `GET /hubs?sort_by_utilization=true`, `GET /hubs/{id}/capacity` |
| **UC-P1-06** | Update Resource Maintenance Status | FR-MNT-01, FR-MNT-02, FR-SYS-03, FR-SYS-07 | BR-MNT-01, BR-MNT-02, BR-VEH-01, BR-PARK-01 | `PATCH /vehicles/{id}/status`, `PATCH /parking-spaces/{id}/status` |

---

## 10. ÁNH XẠ USE CASE → API ENDPOINT

| Method | Endpoint | UC liên quan | Mô tả |
|---|---|---|---|
| `GET` | `/api/v1/mobility/hubs` | UC-P1-01, UC-P1-05 | Liệt kê Hub; hỗ trợ `search` và `sort_by_utilization` |
| `GET` | `/api/v1/mobility/hubs/{hub_id}` | UC-P1-01 | Chi tiết Hub kèm capacity metrics |
| `GET` | `/api/v1/mobility/hubs/{hub_id}/vehicles` | UC-P1-02, UC-P1-04 | Danh mục xe; `available_only`, `vehicle_type`, `status` |
| `GET` | `/api/v1/mobility/vehicles/{vehicle_id}/availability` | UC-P1-04 | Kiểm tra khả dụng (cho P2 gọi); read-only |
| `GET` | `/api/v1/mobility/hubs/{hub_id}/parking-spaces` | UC-P1-03 | Danh sách chỗ đỗ, đếm theo trạng thái |
| `GET` | `/api/v1/mobility/hubs/{hub_id}/capacity` | UC-P1-05 | Capacity metrics của Hub |
| `PATCH` | `/api/v1/mobility/vehicles/{vehicle_id}/status` | UC-P1-06 | Cập nhật bảo trì xe |
| `PATCH` | `/api/v1/mobility/parking-spaces/{space_id}/status` | UC-P1-06 | Cập nhật bảo trì chỗ đỗ |

---

## 11. HƯỚNG DẪN TÍCH HỢP CÁC GIAI ĐOẠN TIẾP THEO

### Submission #2 (Diagrams & Mockups)
- **Sequence Diagrams:** Vẽ cho UC-P1-04 (Tìm xe khả dụng) và UC-P1-06 (Cập nhật bảo trì).
- **Activity Diagrams:** Vẽ cho luồng tính Effective Utilization và kích hoạt cờ cảnh báo ≥ 80%.
- **UI Mockups:** Màn hình Student discovery (Hub list, xe khả dụng) và Operator dashboard (capacity monitoring, maintenance).

### Submission #3 (Class Diagram & Architecture)
- **Classes:** `MobilityHub`, `Vehicle`, `ParkingSpace`, `CapacityMetrics`
- **Enumerations:** `VehicleType`, `VehicleStatus`, `ParkingSpaceStatus`
- **Services:** `MobilityService` (capacity calculation, availability filter, maintenance logic)

### Danh sách các file sơ đồ PlantUML đã tạo

| File | Mô tả |
|---|---|
| [`P1_overview_use_case.puml`](../diagrams/use-case/P1_overview_use_case.puml) | Sơ đồ Use Case tổng quan toàn phân hệ P1 |
| [`P1_UC01_view_hub_info.puml`](../diagrams/use-case/P1_UC01_view_hub_info.puml) | UC-P1-01 chi tiết với include/extend |
| [`P1_UC02_track_vehicle.puml`](../diagrams/use-case/P1_UC02_track_vehicle.puml) | UC-P1-02 chi tiết |
| [`P1_UC03_view_parking.puml`](../diagrams/use-case/P1_UC03_view_parking.puml) | UC-P1-03 chi tiết |
| [`P1_UC04_check_available.puml`](../diagrams/use-case/P1_UC04_check_available.puml) | UC-P1-04 chi tiết với trigger sang P2 |
| [`P1_UC05_monitor_capacity.puml`](../diagrams/use-case/P1_UC05_monitor_capacity.puml) | UC-P1-05 chi tiết với provides data cho P4 |
| [`P1_UC06_maintenance.puml`](../diagrams/use-case/P1_UC06_maintenance.puml) | UC-P1-06 chi tiết (UC phức tạp nhất) |
| [`P1_vehicle_state_diagram.puml`](../diagrams/use-case/P1_vehicle_state_diagram.puml) | State diagram vòng đời Vehicle |
| [`P1_parking_state_diagram.puml`](../diagrams/use-case/P1_parking_state_diagram.puml) | State diagram vòng đời Parking Space |
