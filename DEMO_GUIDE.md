# Hướng dẫn chạy demo DeepTutor

## Personalized Learning Agent (demo hiện tại)

Từ thư mục `D:\DeepTuTor-verified`, nhấp đúp `START_AGENT_DEMO.bat`. Launcher kiểm tra SQL test `ACER / LMS_DeepTutor_UI_Test`, Moodle `8088`, Ollama `11434`, FastAPI `8002`, và React Agent `3001`. Nó tự mở `http://127.0.0.1:3001/` khi các kiểm tra thành công.

Đăng nhập bằng Quick Login Student A hoặc Student B. Nếu DPAPI chưa được cấu hình trên tài khoản Windows này, dùng quy trình đăng nhập Moodle hiện có. `CHECK_AGENT_DEMO.bat` chỉ kiểm tra trạng thái và xác nhận danh tính cơ sở dữ liệu. `STOP_AGENT_DEMO.bat` chỉ dừng FastAPI/React do chính Agent launcher khởi chạy và xác minh quyền sở hữu; Moodle, MariaDB, SQL Server, Ollama, dữ liệu, uploads và chỉ mục dùng chung không bị dừng hoặc xóa.

Launcher yêu cầu các phụ thuộc đã cài sẵn. Nó không cài package, tải model, chạy đồng bộ tài liệu, tạo Quiz/Flashcard hoặc ghi hoạt động học. Nếu SQL không trả đúng `LMS_DeepTutor_UI_Test`, app không khởi động. Cổng 8002/3001 có tiến trình không xác minh được thì launcher báo lỗi và không tự kết thúc tiến trình đó. Log và trạng thái owner được lưu dưới `logs\agent-demo`.

Demo phụ thuộc vào máy Windows có quyền truy cập đúng máy chủ SQL `ACER` và vào các dịch vụ Moodle/Ollama hiện có. DPAPI Quick Login được mã hóa theo tài khoản Windows; cấu hình cho một tài khoản không tự dùng được cho tài khoản Windows khác. Nếu DB hoặc cổng cần thiết không khả dụng, khởi động dừng an toàn để operator kiểm tra dịch vụ và quyền truy cập.

## Defense demo cũ (nếu cần tái hiện video)

Các launcher defense cũ bên dưới dùng React cổng 3000 để tái hiện bản demo trước đó. Không dùng `lms-dlu-demo/start_lms.bat`: script cũ trỏ 8001/Streamlit 8502 và mặc định database `LMS_DeepTutor`.

URL: React http://127.0.0.1:3000; Moodle login http://127.0.0.1:8088/login/index.php; FastAPI http://127.0.0.1:8002; Swagger http://127.0.0.1:8002/docs.
SQL localhost/LMS_DeepTutor_UI_Test.
Uploads tmp/ui-backend-test-20261205/uploads.
Publication ledger tmp/ui-backend-test-20261205/runtime.
DeepTutor/FAISS home tmp/ui-backend-test-20261205/retrieval.
Ollama local qwen2.5:3b and embeddinggemma:latest already installed.

Double-click START_DEMO.bat. It checks Docker/Moodle, SQL by SELECT, ACTIVE publication/index and Ollama tags, then starts FastAPI and Next dev at loopback. DB/runtime/provider overrides are process-scoped; .env is not edited. Startup schema hooks are conditional; launcher checks existing test schema first.
Use React and sign in manually with the assigned Moodle test token. Launcher never reads or stores it. Select an authorized course. INT1339 has ACTIVE Chuong 3.pdf and final-demo-md.md. React has no Quick Login; DPAPI Quick Login belongs to legacy Streamlit.

CHECK_DEMO.bat is check-only. START_DEMO.bat opens the defense demo's React, Moodle login, INT1339 search and Swagger pages after its readiness checks. STOP_DEMO.bat stops only FastAPI/React with matching PID, executable, start time and port. It never stops Docker, Moodle/MariaDB, SQL Server or Ollama; it never deletes data.
DEMO READY means required checks pass. READY WITH WARNINGS means a limitation such as degraded readiness, manual login or inference remains unverified. NOT READY means a required dependency/port failed. Logs/status are under logs/demo.

Docker reuses exact named test containers and validates Compose labels; may start an existing stopped container, never creates/pulls/builds/recreates. SQL checks exact test DB only. Ollama may use installed ollama serve if stopped; no model pull or inference.
Moodle HTTP 200 verifies only public login page, not REST/token auth. If port 3000/8002 is occupied by unknown process, launcher refuses to kill it. Provider error: inspect logs and /health/ready; no cloud fallback.
Checklist: CHECK, START, manually login, confirm INT1339, demo prepared data, STOP.
