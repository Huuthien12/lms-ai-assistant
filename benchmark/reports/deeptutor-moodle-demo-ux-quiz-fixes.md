# DeepTutor–Moodle: UX, Quiz Grounding và đăng nhập demo

Ngày cập nhật: 2026-10-27. Đây là thay đổi bản demo hậu thực nghiệm; không thay đổi benchmark, dataset, snapshot hay kết quả đánh giá đã khóa.

## Kết luận

**CONDITIONAL GO** cho demo sau khi operator cấu hình secret DPAPI và chạy lại integration test trên thư mục tạm có quyền đổi tên tệp. Không có cloud provider, Moodle, retrieval thật hoặc benchmark nào được gọi trong lần kiểm tra này.

## Quiz grounding

Log được cung cấp xác nhận authorization, retrieval và Groq đều đã hoàn tất trước khi validator từ chối. Vì vậy, lỗi HTTP 502 cũ đã phân loại sai một lỗi nghiệp vụ/grounding là lỗi provider.

Trong `QuizService`, `answer_span_not_in_evidence` chỉ phát sinh khi `answer_span_id` của model không trỏ đến đúng một span đã cấp cho `evidence_id` đã chọn. Nó **không** tự chứng minh FAISS/retrieval sai, và khác với `answer_span_mismatch` (đáp án không khớp span). Validator đã có kiểm tra presentation-only cho khác biệt Unicode/hoa-thường/khoảng trắng.

Sửa áp dụng:

- span ứng viên nay nhận diện từ Unicode, gồm thuật ngữ tiếng Việt;
- nếu ID span bị sai nhưng text của đáp án khớp *duy nhất* một span của cùng evidence, server phục hồi ID từ evidence đó; không suy ra đáp án mới;
- span không tồn tại hoặc đáp án không khớp vẫn bị từ chối, không có câu hỏi nào được lưu;
- grounding failure trả `422` với `QUIZ_GROUNDING_FAILED` (hoặc `QUIZ_ANSWER_SPAN_MISMATCH`) và chỉ hai số đếm an toàn `validated_count`/`requested_count`;
- UI chỉ hiển thị “Chỉ xác minh được x/y…” khi backend thực sự gửi hai số đếm; chính sách persistence vẫn all-or-nothing.

Scope chương được xử lý tại `VerifiedPublicationService.context`: chỉ ACTIVE records khớp `document_id` được đưa vào `adapter.retrieve`; yêu cầu chapter không ACTIVE bị từ chối trước retrieval. Mỗi raw chunk phải khớp manifest, document version, source reference và content hash trước khi vào context. Không có bằng chứng offline trực tiếp cho rằng INT1339 đã lẫn Chương 2/3 hoặc thiếu span trong lần chạy đã nêu, vì snapshot của lần đó không được đọc/chạy lại.

## Độ trễ retrieval

`VerifiedPublicationService.context` gọi `adapter.retrieve` tuần tự cho từng ACTIVE document trong scope. `DeepTutorFullSourceAdapter.retrieve` khởi động subprocess `full_source_worker.py`; worker này bao gồm khởi động runtime, tải KB và vector search. Log `retrieval_context = 7.593s` vì thế là thời gian gộp của các bước trên cùng lọc/verify nguồn, không phải thời gian Groq. Chưa tối ưu index/model để bảo toàn baseline; E2E profiling cần đo riêng mỗi subprocess/KB ở demo build.

## Quick account login

Thêm expander **“Đăng nhập nhanh — Tài khoản demo”**, nhưng nó disabled mặc định (`DEMO_QUICK_LOGIN_ENABLED=false`). Khi operator bật, alias/nhãn/tên blob lấy từ `DEMO_QUICK_LOGIN_ACCOUNTS`; token không có trong source/config/public JSON. Ba profile mặc định chỉ là tên `student-a`, `student-b`, `teacher-l` và tên file DPAPI, không chứa credential.

`demo_dpapi_secret_loader.ps1` đọc blob `ConvertFrom-SecureString` của **current Windows user** và trả token qua pipe nội bộ cho Streamlit process. Giá trị không render, không ghi log, không đưa vào API listing hay browser storage. File blob mặc định ở `%LOCALAPPDATA%\DeepTutor\demo-accounts`, ngoài repository; `.gitignore` cũng chặn thư mục `lms-dlu-demo/demo-accounts/` nếu operator đổi vị trí cục bộ. Blob thiếu/không giải mã được chỉ hiện “Chưa cấu hình.”

Launcher hiện bind Streamlit ở `127.0.0.1`; quick login vẫn không được bật cho public deployment. Đây là kiểm soát theo Windows account + local operator, không phải cơ chế identity isolation cấp hệ điều hành giữa các evaluator. Backend tiếp tục gọi `/auth/me` bằng token profile rồi áp Moodle authorization cho mọi course/request. Alias nhận từ widget luôn được đối chiếu với danh sách server-side đã cấu hình, nên sửa alias phía client không tạo được profile tùy ý. Đổi account qua logout/xác thực mới xóa toàn bộ Streamlit session state trước khi lưu session mới.

Ví dụ setup cục bộ (không ghi token vào terminal/history):

```powershell
$secretRoot = Join-Path $env:LOCALAPPDATA 'DeepTutor\demo-accounts'
New-Item -ItemType Directory -Force -Path $secretRoot | Out-Null
Read-Host 'Moodle token for student-a' -AsSecureString |
  ConvertFrom-SecureString | Set-Content -NoNewline (Join-Path $secretRoot 'student-a.dpapi')
$env:DEMO_QUICK_LOGIN_ENABLED = 'true'
```

Lặp lại bằng blob riêng cho `student-b.dpapi` và `teacher-l.dpapi`; không dùng token giảng viên cho sinh viên.

## Citations

`render_citations` nay gộp chunk cùng `(document_id, document_version_id)` ở presentation. Nội dung trả lời vẫn giữ marker gốc: document gộp hiển thị `[Nguồn 1, Nguồn 2]`, nên không remap marker bằng regex hoặc đánh tráo provenance. Không còn expander per-chunk, preview raw hay document ID/version/chunk ID trong AI Tutor UI. Metadata đầy đủ vẫn ở backend response/audit. URL Moodle không được tạo vì route chưa có URL resource đã được reauthorize.

## Kiểm thử

| Nhóm | Trạng thái | Bằng chứng |
|---|---|---|
| Quick-login config/blob missing fail-closed | PASS | `tests/test_demo_quick_login.py` |
| Citation dedup + không lộ metadata | PASS | `tests/test_streamlit_citations.py` |
| Recovery bad span ID và span Unicode | PASS | 2 test chọn lọc trong `tests/ai/test_quiz_semantic_grounding.py` |
| Python syntax | PASS | `py_compile` cho các tệp sửa |
| Quiz service full regression | NOT TESTED | runner treo ở test async đầu tiên; không gọi provider |
| Learning router integration | NOT TESTED | fixture ledger bị `WinError 5` khi replace temp file; rerun với workdir khác treo ở fixture |
| Moodle/Groq/retrieval E2E | NOT TESTED | bị cấm trong nhiệm vụ |

## Tệp thay đổi

- `backend/services/ai/quiz_service.py`
- `lms-dlu-demo/verified_learning_router.py`
- `lms-dlu-demo/deeptutor_client.py`
- `lms-dlu-demo/verified_learning_ui.py`
- `lms-dlu-demo/ui/components.py`
- `lms-dlu-demo/demo_quick_login.py`
- `lms-dlu-demo/demo_dpapi_secret_loader.ps1`
- `.gitignore` và các test offline tương ứng.

## Điều kiện trước E2E demo

1. Tạo ba blob DPAPI bởi đúng Windows account vận hành demo và bật `DEMO_QUICK_LOGIN_ENABLED` chỉ trong launcher local.
2. Chạy lại router/integration suite trên volume cho phép atomic rename/ledger lock.
3. Kiểm thử một quiz Chapter 1 với log an toàn để xác nhận source IDs đều thuộc document ACTIVE đã chọn, sau đó kiểm tra UI 422 khi provider trả span không hợp lệ.
4. Đo E2E một lần với cả course và chapter scope trước khi công bố số liệu latency; không trộn vào benchmark chính thức.
