# Kết quả kiểm chứng MVP

Backend test sau khi chia module được ghi lúc **28/11/2026 18:38 UTC+7**. Các kết quả dưới đây được tổng hợp từ kết quả chạy thật.

## 1. Chức năng và lưu trữ

**35 tests passed**, 0 failures, 0 errors, 0 skipped; thời gian khoảng 96.82 giây. Python 3.13.7, Windows-11-10.0.26200-SP0.

Các nhóm: authentication/ownership/session, persistent restart, read-only snapshot/cache, audit/reset, journey/interval/race/no-show, paired rollback/occupancy, fault và lịch gián đoạn, incident lifecycle, approve/dispatch/arrival/rollback, năm kịch bản, A/B/drafts/engine failure, snapshot khi Rental đang sạc, parity adapter redirect và luật thuần.

Race dùng hai kết nối DB file riêng biệt và barrier; kiểm tra đúng một winner/409 và version. Test suite không dùng dữ liệu demo chính. Không đo code coverage và không tuyên bố đã kiểm thử mọi input. Một deprecation warning của Starlette TestClient về HTTPX được ghi trong lần chạy; không có test thất bại vì cảnh báo này.

Nguồn: assets/test-results/backend-tests-summary.json. Chạy lại từ gốc repo: `python -m pytest -q` bằng Python trong venv.

## 2. Giao diện và luồng demo

Browser automation đạt: **25 ảnh**, 0 lỗi JavaScript/overflow được ghi nhận; desktop1440px, mobile390px và320px. Cookie của ba vai trò được tách bằng browser context. Có reset fixture cuối chạy: True.

Đã chạy: login, tìm/giữ/nhận xe, sạc giữa chuyến và return, lịch PRIVATE/check-in/full/checkout, race, fault/incident, Supervisor approve/dispatch/arrival, A/B/draft, audit và màn hình hẹp. Đây là automation, chưa phải usability study hay kiểm thử thủ công do các thành viên thực hiện.

Nguồn: assets/test-results/browser-validation.json và assets/screens/*.png. Đây là bằng chứng automation của bản mẫu; nhóm thực hiện lại các thao tác UI trong RUN_AND_DEMO.md để kiểm tra và tự chụp ảnh.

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
