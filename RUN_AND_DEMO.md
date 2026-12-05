# Hướng dẫn chạy và demo VeloHub

> **VeloHub — Smart E-Mobility Hub**: Hệ thống điều phối xe điện, chỗ đỗ và cổng sạc trong khuôn viên (bộ nhận diện Electric Cobalt & Ice-Cyan Blue, hỗ trợ Light/Dark mode, favicon SVG tại `frontend/public/favicon.svg`, phím tắt tìm nhanh `Ctrl+K` và bản đồ Leaflet tương tác).

## 1. Chuẩn bị và mở repo

Clone repo từ GitHub, vào thư mục vừa clone rồi chọn nhánh triển khai:

```bash
cd smart-e-mobility
git switch feature/p1-mobility
```

Nếu clone với tên thư mục khác, thay tên trong lệnh `cd`. **Mọi đường dẫn/lệnh bên dưới tính từ gốc repo** (thư mục chứa README.md), trừ chỗ có ghi rõ `cd frontend`. Không cần có cấu trúc thư mục của tác giả.

Cần Git, Python 3.13 và Node.js kèm npm. Môi trường đã chạy kiểm chứng: Python 3.13.7, Node 25.8.1, npm 11.11.0 trên Windows. Hướng dẫn có lệnh Linux/macOS và Windows; chưa có kết quả chạy thực trên Linux/macOS. `.venv`, `frontend/node_modules`, `.cache` và `.tools` là dữ liệu cục bộ, được ignore Git, không đi kèm khi clone. Không cần PostgreSQL.

## 2. Cài dependencies lần đầu

### Linux/macOS — Bash hoặc Zsh

```bash
python3 -m venv .venv
source .venv/bin/activate
export PIP_CACHE_DIR="$PWD/.cache/pip"
export DISABLE_SQLALCHEMY_CEXT=1
python -m pip install --no-binary=sqlalchemy -r backend/requirements.txt
cd frontend
npm ci --no-audit --no-fund --cache ../.cache/npm
cd ..
```

Giữ venv được kích hoạt trong terminal này; khi mở terminal mới, chạy lại `source .venv/bin/activate`. SQLAlchemy được build thuần Python; không cần biên dịch phần mở rộng C của SQLAlchemy.

### Windows — PowerShell

```powershell
python -m venv .venv
$env:PIP_CACHE_DIR = Join-Path (Get-Location) '.cache\pip'
$env:DISABLE_SQLALCHEMY_CEXT = '1'
.\.venv\Scripts\python.exe -m pip install --no-binary=sqlalchemy -r backend\requirements.txt
cd frontend
npm.cmd ci --no-audit --no-fund --cache ..\.cache\npm
cd ..
```

PowerShell có thể dùng trực tiếp `./.venv/Scripts/python.exe` thay cho `python` trong các bước sau, không cần activate hay đổi ExecutionPolicy. Dùng `npm.cmd` thay cho `npm` nếu PowerShell chặn `npm.ps1`.

### Windows — CMD

```bat
python -m venv .venv
call .venv\Scripts\activate.bat
set "PIP_CACHE_DIR=%CD%\.cache\pip"
set "DISABLE_SQLALCHEMY_CEXT=1"
python -m pip install --no-binary=sqlalchemy -r backend/requirements.txt
cd frontend
npm ci --no-audit --no-fund --cache ../.cache/npm
cd ..
```

Các bước cài dùng môi trường trong repo. Nếu dependencies đã được cài thì bỏ qua bước này.

## 3. Chạy bản demo một cổng

```bash
cd frontend
npm run build
cd ..
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Trên PowerShell, lệnh tương đương:

```powershell
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Mở **http://127.0.0.1:8000**. Giữ terminal backend đang chạy; Ctrl+C để dừng. OpenAPI: **http://127.0.0.1:8000/docs**; health: **http://127.0.0.1:8000/health**.

Khi sửa frontend phải build lại để backend phục vụ dist mới. Trong lúc phát triển có thể mở hai terminal: backend như trên, frontend `cd frontend` rồi `npm run dev`; mở `http://127.0.0.1:5173`. Vite proxy `/api` và `/health` về backend. Dùng nhất quán `127.0.0.1`, tránh đổi giữa localhost và IP trong một phiên cookie.

## 4. Tài khoản và dữ liệu mẫu

Mật khẩu của các tài khoản seed: **Campus@123**.

| Vai trò         | Email                    | MSSV / mã nhân sự |
| --------------- | ------------------------ | ----------------- |
| Student chính   | student@campus.demo      | 2210001           |
| Student thứ hai | student2@campus.demo     | 2210002           |
| Student thứ ba  | student3@campus.demo     | 2210003           |
| Operator 1–3    | operator[2,3]@campus.demo | OP001–OP003      |
| Supervisor 1–3  | supervisor[2,3]@campus.demo | SUP001–SUP003  |

Seed tạo tài khoản khi chưa tồn tại; đăng nhập bằng email hoặc MSSV/mã nhân sự (không có nút tự đăng nhập demo ở màn hình đăng nhập). Student mới có thể tự đăng ký; tài khoản Operator/Supervisor được cấp sẵn trong hệ thống. Khi đặt chỗ đỗ/sạc cho xe cá nhân, sinh viên điền trực tiếp biển số/tên xe và mức pin hiện tại ngay trong hộp thoại “Đặt chỗ đỗ / sạc” (hoặc chọn nhanh xe đã dùng gần đây). Muốn đăng nhập đồng thời nhiều role, dùng cửa sổ ẩn danh hoặc browser profile khác; tab trong cùng profile chia sẻ cookie.

Fixture: 12 Hub (11 active gồm 7 Hub khu vực ĐHQG-HCM + 4 Hub Quận 10, 1 Trạm dịch vụ tạm ngưng), 28 xe chung, 67 chỗ đỗ, 11 cổng sạc (`CP-LIB-01` Faulty), 2 xe cá nhân. EV-002 pin 20 tự sạc tại Metro, `CP-MET-02` còn rảnh; Library có EV-004 pin 90 nhưng cổng đang lỗi; Dorm/East và các Hub mới có nguồn xe để điều chuyển.

## 5. Persistence, reset và cấu hình

DB mặc định **database/campus.sqlite**. Đóng trình duyệt/dừng server không làm mất dữ liệu; lần sau seed không ghi đè. Đăng ký/tài khoản và booking persist; session còn phụ thuộc cookie và hạn 12 giờ thật. DB, WAL/SHM không đưa vào Git.

Reset qua **Operator → Demo Lab → Reset dữ liệu → Xác nhận reset**. Lệnh này xóa đơn/chuyến/đỗ/sạc/sự cố/kế hoạch/snapshot/run rồi seed lại; giữ tài khoản, session và append-only audit. Không dùng xóa file DB như bước demo thường lệ.

Ứng dụng chạy được với cấu hình mặc định; `.env.example` chỉ là bảng tham khảo, app **không tự load** file `.env`. Khi cần đổi cấu hình, đặt biến trước khi khởi động. Bash/Zsh:

```bash
export DATABASE_URL='sqlite:///database/campus.sqlite'
export DEMO_LAB_ENABLED=true
export CAMPUS_WORKER_ENABLED=true
```

PowerShell:

```powershell
$env:DATABASE_URL = 'sqlite:///database/campus.sqlite'
$env:DEMO_LAB_ENABLED = 'true'
$env:CAMPUS_WORKER_ENABLED = 'true'
```

CMD:

```bat
set "DATABASE_URL=sqlite:///database/campus.sqlite"
set "DEMO_LAB_ENABLED=true"
set "CAMPUS_WORKER_ENABLED=true"
```

Mặc định các giá trị tương đương bên trên. Tắt Demo Lab bằng `DEMO_LAB_ENABLED=false`; khi đó API demo bị ẩn qua 404. Worker xử lý mỗi 5 giây, UI tự refresh mỗi 20 giây hoặc sau thao tác. Chỉ dùng **một Uvicorn worker** với gate Demo Lab. Nếu clock đã tăng thì form giờ cần lấy theo giờ hệ thống trên giao diện, không theo đồng hồ thật trên máy.

Sao lưu đơn giản: dừng backend rồi chép database/campus.sqlite. Nếu đang chạy cần SQLite backup API; không chép riêng file chính trong khi còn WAL hoạt động. Quy tắc DB/transaction xem submissions/APPENDIX_RULES.md.

## 6. Kịch bản demo 12–15 phút

### Chuẩn bị

Build, chạy backend, đăng nhập Operator và reset fixture. Mở Student ở cửa sổ khác. Điền thông tin nhóm vào báo cáo; mở sẵn diagram/class và nguồn code cần giải thích. Không hứa dữ liệu IoT thật.

### A. Đặt/nhận/trả và sạc giữa chuyến — Người 1 + 2

Student chọn **Ga Metro ĐHQG** (hoặc chuyển nhanh giữa khu vực ĐHQG-HCM / Quận 10, dùng bản đồ Leaflet để zoom/pop-up/định vị vị trí hiện tại), xem EV-001 pin 80 / EV-002 đang sạc. Chọn giữ EV-001 (hoặc dùng nút Đặt nhanh), xem thanh đếm ngược hạn nhận trên topbar, mở **Chuyến đi của tôi** và **Nhận xe**. Giải thích chỗ nguồn được nhả, xe In Use không còn Hub.

Chọn **Đỗ tạm để sạc**, Hub Metro, cập nhật pin 40 và gửi. Rental vẫn ACTIVE, xe vẫn In Use nhưng có occupant thật. Trở lại **Chuyến đi của tôi** (tab *Đang diễn ra*), có thể thử nút **Báo sự cố** gửi nhanh về Operator hoặc chọn **Trả xe & kết thúc** tại Metro: cùng request chuyển RENTAL→FLEET, session tiếp tục, rental hoàn tất và KPI **CO₂ tiết kiệm** tăng lên. Một demo khác có thể trả xe pin 20 tại Metro để thấy auto-charge; reset trước khi lặp.

### B. Xe cá nhân và failover — Người 3

Student **Đỗ xe & sạc** → Đặt chỗ đỗ/sạc, xe PEV-001, Hub Metro, chọn nhanh thời lượng (hoặc giờ đến +5 phút), tick kèm cổng. Operator Demo Lab tăng 5 phút; Student làm mới, Check-in & sạc, nhập pin 99. Operator tăng 1 phút; Student thấy lượt sạc hoàn tất nhưng parking vẫn đang đỗ. Check-out mới nhả chỗ.

Operator **Điều phối sạc** → mở tab **Cổng sạc & Hàng chờ** tại Metro → báo CP-MET-01 hỏng. Xem request/SoC giữ lại, phiên cũ INTERRUPTED và chuyển cổng hoặc queue critical. Repair là thao tác riêng. Muốn chứng minh atomic: dùng Swagger/API với tài khoản Student thử đặt đỗ+sạc ở Library khi cổng Faulty, rồi đọc danh sách parking để xác nhận không có đơn dở dang. UI chặn sẵn trường hợp preflight đã biết thiếu cổng.

### C. Race/no-show — cả nhóm hiểu, Người 2 trình bày

Reset trước để Student mẫu không bận. Demo Lab chọn EV-001 → Chạy thử tranh chấp. Có đúng một 200, một 409, một booking và version+1; đây là hai kết nối độc lập chứ không phải hai kết quả hardcode. Tăng 15 phút để thấy đơn chưa pickup EXPIRED và xe mở lại. Giải thích BEGIN IMMEDIATE/recheck nằm trong adapter, không phải khóa dòng SQLite.

### D. Vận hành và điều chuyển — Người 4

Reset; từ báo cổng hỏng có Incident. Tiếp nhận → phân công → điều tra → nhập summary → resolve → close. Đóng incident không sửa cổng.

Tạo kế hoạch chuyển EV-009 từ Campus phía Đông sang Library; Operator chưa được approve. Supervisor duyệt và giữ xe/chỗ; Operator dispatch, xe rời nguồn; xác nhận từng item ARRIVED, khi đủ mới COMPLETED. Chỉ vào Hub đích sau khi vị trí/occupant cập nhật thành công.

### E. What-if A/B — Người 4

Reset; What-if chọn Demand Surge, Metro, 120 phút, step 5. Chạy A để đóng băng snapshot. Thêm pre-transfer East→Metro, 1 xe, phút 0; chạy B. Xem cùng snapshot/cấu hình nền, KPI và delta. Chỉ diễn giải mức cải thiện thật, có thể bằng 0 hoặc xấu hơn. Export JSON; tạo draft; mở Điều chuyển để review, chưa giữ tài nguyên. Không bấm approve tự động.

Nhóm phải giải thích mô hình tất định/giả định 18 phút, pin mô phỏng, không biến KPI thành kết luận thực tế về giao thông ĐHQG.

## 7. Chạy kiểm thử

Các lệnh sau dùng Python trong venv đã activate; trên PowerShell thay `python` bằng `./.venv/Scripts/python.exe`:

```bash
python -m pip install --no-binary=sqlalchemy -r tests/requirements.txt
python -m pytest -q
```

Tests chia theo `tests/mobility`, `reservation`, `charging`, `operations`, `simulation`, `integration`. Ví dụ chỉ chạy phần sạc: `python -m pytest tests/charging -q`. Mỗi fixture tạo DB riêng; không sử dụng DB demo.

Đo tải tùy chọn:

```bash
python tests/integration/benchmark.py
```

Script tự tạo 50 tài khoản/phiên và gửi request đồng thời trong DB benchmark riêng; không cần thao tác tay 50 tài khoản. Kết quả ghi vào `submissions/assets/test-results/performance.json`. Demo nghiệp vụ trên lớp chỉ cần ba tài khoản mẫu. Giới hạn phép đo được giải thích trong [VALIDATION.md](submissions/VALIDATION.md).

## 8. Sửa báo cáo và sơ đồ

`submissions/` chứa Markdown, bản PDF/DOCX mẫu và hình dùng trong báo cáo. Chỉnh nội dung báo cáo bằng Markdown hoặc DOCX, điền họ tên/MSSV/nhóm, xác nhận kết quả và thay/bổ sung ảnh nhóm tự chạy. Bản final để nộp cần chứa đủ nội dung #1–#3 và khai báo AI; không thay nội dung bằng các liên kết.

Mỗi diagram có nguồn và ảnh đặt cạnh nhau trong `submissions/diagrams/plantuml` (`.puml`, `.png`) và `submissions/diagrams/mermaid` (`.mmd`, `.png`). Có thể sửa bằng editor/extension hỗ trợ ngôn ngữ tương ứng, render lại rồi thay hình trong báo cáo. Các tệp này không cần thiết để chạy app.

## 9. Lỗi thường gặp

- UI báo chưa build, chưa thấy giao diện xanh dương/favicon VeloHub mới hoặc bản đồ sau khi `git pull`: chạy `cd frontend && npm ci && npm run build`, rồi nhấn `Ctrl + Shift + R` trên trình duyệt để xóa cache (vì `frontend/dist/` không nằm trên Git).
- Bản đồ nền đường phố không tải: kiểm tra kết nối internet để tải tile từ `tile.openstreetmap.org` (Leaflet đã được đóng gói sẵn trong bundle).
- PowerShell chặn `npm.ps1`: dùng `npm.cmd`; dùng Python trực tiếp từ venv, không cần đổi ExecutionPolicy.
- Smart App Control chặn SQLAlchemy `.pyd`: cài bản thuần Python theo bước 2, giữ bảo vệ Windows.
- Đăng nhập mất khi đổi host: dùng nhất quán `127.0.0.1`; Vite dev proxy hoặc bản build cùng cổng 8000.
- Port 8000 đang dùng: dừng backend cũ; chỉ chạy một worker với Demo Lab.
- Xe không đặt được: xem pin, lịch/phiên/hold và Student có đơn/chuyến khác không; backend có thể trả 409 khi tài nguyên vừa bị giữ.
- Sau tăng campus clock: chọn giờ theo đồng hồ trên UI hoặc reset fixture.
- Không coi mean dưới 500ms là mọi request/p95 đều đạt 500ms; ghi đúng profile đo trong báo cáo.
