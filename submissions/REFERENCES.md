# Nguồn và công cụ tham khảo

## 1. Tài liệu môn học và nguồn nhóm cung cấp

| Nguồn | Cách sử dụng |
|---|---|
| `BTL_SoftwareEngineering_HK261 (1).pdf`, 6 trang, do nhóm cung cấp | Đề tài và yêu cầu giao nộp: trang1–3 mô tả nghiệp vụ; trang4 yêu cầu teamwork/MVP/DB không bắt buộc; trang5 chi tiết submission/final; trang6 khai báo AI |
| Submission #1 cũ của nhóm | Giữ bối cảnh, cấu trúc P1–P4, FR/UC/NFR; sửa những chỗ không khớp triển khai hoặc quyết định mới. Bản hiện hành ở Submission1.md |
| contract.md cũ, phiên bản1.2 | Nguồn quy tắc tích hợp và ba điểm mở rộng; quy tắc hiện hành ở APPENDIX_RULES.md |
| `Phase2_L03_18 (2).pdf`, 97 trang, do nhóm cung cấp | Đối chiếu cách tổ chức yêu cầu/thiết kế/UI và mức độ trình bày của nhóm tham khảo |
| `L03_18 (5).pdf`, 132 trang, do nhóm cung cấp | Đối chiếu độ phủ nội dung, sơ đồ và báo cáo của nhóm tham khảo |
| `smart-e-mobility-hub-main (3).zip`, do nhóm cung cấp | Xem cách tổ chức UI/chức năng để tham khảo; không dùng code, tác giả hay kết quả của họ làm minh chứng cho nhóm mình |

Các file tham khảo là tài liệu đầu vào, được nhóm cung cấp riêng, không phải dependencies hoặc đường dẫn cần có khi clone repo. Quy tắc triển khai hiện hành nằm trong submissions/APPENDIX_RULES.md.

## 2. Nguồn kỹ thuật chính thức

- [SQLite transaction](https://www.sqlite.org/lang_transaction.html): nhiều reader, một writer; BEGIN/COMMIT/ROLLBACK và IMMEDIATE.
- [SQLite WAL](https://www.sqlite.org/wal.html): cơ chế WAL, concurrency và các file liên quan; không xem WAL là nhiều writer đồng thời.
- [SQLAlchemy 2.0 installation / Cython extensions](https://docs.sqlalchemy.org/en/20/intro.html#building-the-cython-extensions): tùy chọn build không dùng C extensions bằng DISABLE_SQLALCHEMY_CEXT.
- [Python 3.13 hashlib / PBKDF2](https://docs.python.org/3.13/library/hashlib.html#hashlib.pbkdf2_hmac): API password derivation của standard library. Số600.000 vòng và salt16byte là cấu hình của ứng dụng mẫu, không tuyên bố đã đạt chứng nhận bảo mật.
- [PlantUML Smetana](https://plantuml.com/smetana02): dùng layout Java tích hợp, không cần cài dot.exe/Graphviz cho các sơ đồ đang dùng.
- [PlantUML release 1.2026.10](https://github.com/plantuml/plantuml/releases/tag/v1.2026.10): nguồn JAR render cục bộ.
- [Mermaid usage](https://mermaid.js.org/config/usage.html): API render diagram. Bộ công cụ này pin10.9.3, dùng flowchart/sequence/class/state tương thích; không phụ thuộc cú pháp beta của phiên bản mới.

Nguồn sơ đồ và ảnh được bàn giao trực tiếp trong `submissions/diagrams/plantuml` và `submissions/diagrams/mermaid`. Người biên tập có thể dùng editor hỗ trợ PlantUML/Mermaid để sửa; không cần bộ công cụ xuất hình để chạy ứng dụng.
