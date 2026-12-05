# Kết quả kiểm chứng MVP

Backend test sau khi đồng bộ **VeloHub** (nhánh `feature/p1-mobility`, commit `fced1be`) được ghi lúc **03/12/2026 19:24 UTC+7**. Các kết quả dưới đây được tổng hợp từ kết quả chạy thật.

## 1. Chức năng và lưu trữ

**35 tests passed**, 0 failures, 0 errors, 0 skipped; thời gian **263.95 giây** trên Python 3.13.7, Windows 11. Frontend build (`npm --prefix frontend run build`) đạt **50 modules**, 0 lỗi TypeScript/Vite trong **1.95 giây**.

Các nhóm: authentication/ownership/session, persistent restart, read-only snapshot/cache, audit/reset, journey/interval/race/no-show, paired rollback/occupancy, fault và lịch gián đoạn, incident lifecycle, approve/dispatch/arrival/rollback, năm kịch bản, A/B/drafts/engine failure, snapshot khi Rental đang sạc, parity adapter redirect và luật thuần.

Race dùng hai kết nối DB file riêng biệt và barrier; kiểm tra đúng một winner/409 và version. Test suite không dùng dữ liệu demo chính. Không đo code coverage và không tuyên bố đã kiểm thử mọi input. Một deprecation warning của Starlette TestClient về HTTPX được ghi trong lần chạy; không có test thất bại vì cảnh báo này.

Nguồn: assets/test-results/backend-tests-summary.json. Chạy lại từ gốc repo: `python -m pytest -q` bằng Python trong venv.

## 2. Giao diện và luồng demo (Đầy đủ 4 phân hệ P1–P4)

Kiểm chứng giao diện thực tế (cập nhật ngày **05/12/2026**) trên bản dựng **VeloHub** đạt **24 ảnh minh chứng chính thức** (trong tổng số 31 tệp ảnh tại `submissions/assets/screens/`), phủ kín **cả 4 phân hệ P1, P2, P3, P4** trên desktop `1440px` (Light & Dark Mode) và mobile `390px`, **0 lỗi JavaScript**, **0 lỗi tràn khung (`body_overflow=false`)**.

- **Phân hệ P1–P3 (Student Portal — 9 ảnh):** Đăng nhập (Desktop/Mobile), Khám phá Hub & khu vực ĐHQG-HCM/Quận 10 (Desktop/Mobile), Đặt xe `RESERVED` + thanh đếm ngược 15 phút (Desktop/Mobile), Chuyến đi của tôi, Đỗ xe & Sạc cá nhân nguyên tử (Desktop/Mobile).
- **Phân hệ P4 (Operations & What-if — 15 ảnh):** Dashboard mạng lưới (Light & Dark), Demo Lab Concurrency Race (`200 OK` vs `409 Conflict`), Charger Failover (`CP-MET-01`), Incident Center & Timeline (`NEW → CLOSED`), Redistribution Plans (`APPROVED → IN_PROGRESS → COMPLETED`), Staff User Directory (`UC-P4-09`), What-if Simulation A/B + Biểu đồ đường cong & bảng Delta KPI + Plan Draft, Append-only Audit Log và giao diện P4 trên mobile `390px`.

Nguồn: `assets/test-results/browser-validation.json`, 15 tệp ảnh P4 và 16 ảnh chụp giao diện thực tế tại `submissions/assets/screens/`.

## 3. Hiệu năng đọc HTTP

Profile: 50 tài khoản Student, 10 Hub active, 50 client độc lập đồng thời, 3 vòng/endpoint, tổng 750 lượt GET qua HTTP localhost. Một Uvicorn process; background worker tắt trong phép đo; DB benchmark riêng. Không bao gồm chi phí đăng nhập/hashing và không có mixed read/write.

| API | Số mẫu | Mean (ms) | p95 (ms) | Max (ms) | Không200 | Mean<=500ms |
|---|---|---|---|---|---|---|
| /mobility/hubs | 150 | 488.62 | 773.68 | 855.57 | 0 | Đạt |
| /mobility/hubs/HUB_METRO/capacity | 150 | 201.57 | 292.99 | 313.50 | 0 | Đạt |
| /mobility/hubs/HUB_METRO/vehicles | 150 | 179.64 | 309.98 | 322.59 | 0 | Đạt |
| /mobility/hubs/HUB_METRO/parking-spaces | 150 | 166.07 | 318.20 | 338.56 | 0 | Đạt |
| /charging/hubs/HUB_METRO/points | 150 | 143.67 | 234.90 | 240.03 | 0 | Đạt |

Mean tổng 235.92ms, p95 tổng 667.15ms. **Kết luận chỉ cho profile đã đo**: trung bình từng API đạt mục tiêu. p95/max của danh mục Hub vẫn vượt500ms; không diễn giải mean thành mọi request đều dưới500ms.

Read transaction dùng cache có thời hạn đúng transaction và trả bản sao; get theo ID giữ truy vấn khóa chính. Không có cache toàn cục có thể stale qua request.

## 4. Priority sorting

100 request, 200 mẫu: mean 0.0905ms, p95 0.1480ms, max 0.2655ms; đạt ngưỡng100ms cho phần sắp khóa ưu tiên thuần. Không bao gồm SQL, tính ETA toàn lịch, allocate hay render UI; chưa xác nhận tổng scheduler end-to-end100ms.

Môi trường đo:

- python: 3.13.7
- platform: Windows-11-10.0.26200-SP0
- processor: Intel64 Family 6 Model 170 Stepping 4, GenuineIntel
- logical_cpus: 18
- sqlite: 3.50.4
- sqlalchemy: 2.0.44

Nguồn: assets/test-results/performance.json. Chạy lại: `python tests/integration/benchmark.py` bằng Python trong venv. Phép đo phụ thuộc môi trường và profile; cần đo lại khi thay workload hoặc máy chạy. Số liệu trên được giữ từ phép đo trước khi sắp xếp module, chưa đo lại hiệu năng sau lần sắp xếp này.

## 5. Sơ đồ và giới hạn còn lại

38 nguồn PlantUML có PNG tương ứng; 38 nguồn Mermaid được render, 0 lỗi. Có đủ chữ ký/mô tả mọi phương thức xuất hiện trong class diagrams, được đối chiếu AST.

Chưa kiểm chứng PostgreSQL/migration thật, IoT, Internet/HTTPS, đa worker, HA, mất điện giữa giao dịch, tải ghi hỗn hợp hoặc khảo sát người dùng. Tài liệu và ảnh automation là mẫu để nhóm tiếp tục tự làm; không phải xác nhận phần việc cá nhân đã hoàn thành.
