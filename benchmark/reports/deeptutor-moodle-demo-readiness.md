# Demo readiness — DeepTutor tích hợp Moodle

## Kết luận: NO-GO cho demo local-only theo launcher hiện tại

Audit chỉ đọc mã và chạy kiểm thử offline; không gọi Moodle, Ollama, FastAPI, Streamlit, DeepTutor CLI hay cloud provider. Không có thay đổi nào ở official benchmark/artifact. Demo có thể chuyển thành **GO có điều kiện** sau khi có launcher local-only không yêu cầu Groq và chạy được bộ test security bằng môi trường dev đầy đủ.

## Kiến trúc thực tế

```text
Streamlit (8502, token trong session memory)
  -> Authorization header -> FastAPI (8001)
      -> Moodle capability/scope authorizer -> course scope / ACTIVE publication
      -> VerifiedPublicationService.context(question)
          -> DeepTutor CLI adapter -> KB theo course -> vector retrieval
          -> GroundedChatService -> Ollama (hoặc DeepSeek primary + Ollama fallback)
      -> answer + application-owned citations -> Streamlit source expanders

Moodle (8088) -- PDF bytes --> MoodleAdapter --> normalizer/staging --> DeepTutor KB
```

DeepTutor thực sự được tái sử dụng: CLI adapter/KB lifecycle, ingest/search, runtime health, và retrieval integration. Ứng dụng minh họa tự xây: Moodle REST/capability authorization, publication ledger/context, FastAPI routes, Streamlit UI, prompt shaping, response guard, learning workflow/SQL repositories.

Retriever hiện là vector RAG: worker dùng `similarity_top_k=5`; `GroundedChatService` sort candidate score và chọn tối đa `top_k=3`. Không có bằng chứng trong code về native DeepTutor hybrid retrieval, reranker, agent planning hay synthesis pipeline đầy đủ.

## Luồng và kiểm soát

| Hạng mục | Bằng chứng code | Trạng thái |
| --- | --- | --- |
| Moodle login / identity | UI gọi `/auth/me`; `create_moodle_query_authorizer` tạo access scope | NOT TESTED với Moodle thật |
| Course allow-list backend | query authorizer, `scope`, reauthorize trước/sau retrieval | COVERED BY TEST CODE; test không chạy |
| Course → KB binding | `DeepTutorService.kb_name` từ chối KB không khớp course | COVERED BY TEST CODE; test không chạy |
| PDF fetch/stage/cleanup | `MoodleAdapter.get_source_document`, `ingest_moodle_document` stage bytes và finally unlink | COVERED BY TEST CODE; không gọi Moodle |
| Evidence/prompt | `verified_chat` dùng ACTIVE context; prompt JSON `reference_data` + question | STATIC PASS |
| Citation/UI | response dùng application-owned citation; UI render source/title/preview | STATIC PASS |
| Thiếu evidence | context rỗng trả safe fallback, không gọi provider | COVERED BY TEST CODE; test không chạy |
| Provider/retrieval lỗi | route trả mã lỗi sanitize 502/503/504; UI có error map | STATIC PASS; không E2E |
| Internal marker leak | `quality.py` fallback khi có `reference_data/system_prompt/prompt_version` | STATIC PASS; test không chạy |
| Chuyển INT1339 ↔ INT2001 | UI reset work session theo `(owner_ref, course)`; backend scope required | COVERED BY TEST CODE; không E2E |

## Bảo mật

| Kiểm tra | Trạng thái | Nhận định |
| --- | --- | --- |
| Backend course authorization | NOT TESTED runtime | Có route-level scope/re-authorization trong code; cần hai account Moodle để chứng minh thật. |
| Cross-course KB/evidence | NOT TESTED runtime | Có KB/course and source-scope validation; chưa chạy DeepTutor retrieval thật. |
| Token/API secret leakage | STATIC PARTIAL | UI password field/session token `repr=False`; ingest lọc token/auth/url/password/secret metadata; cần log scan runtime. |
| CORS | **MAJOR** | `main.py` dùng `allow_origins=["*"]` cùng `allow_credentials=True`; không phù hợp credentialed browser CORS và cần thu hẹp origin trước demo. |
| Citation metadata | REVIEW REQUIRED | UI hiển thị document ID, version, chunk ID. Phải xác nhận các định danh này được phép hiển thị cho sinh viên. |

## Lỗi / việc cần sửa

| Severity | Finding | Bằng chứng / đề xuất |
| --- | --- | --- |
| BLOCKER (local-only) | `start_lms.bat` dừng nếu thiếu `GROQ_API_KEY`, và cố cấu hình Groq cho Quiz/Flashcard. | Tạo launcher local-only riêng hoặc cho phép rõ cloud provider; không dùng launcher hiện tại khi demo không-cloud. |
| MAJOR | Dev test environment thiếu `pytest` dù `requirements-dev.txt` yêu cầu nó. | Cài dependency dev trong môi trường test rồi chạy nhóm test security; không coi import error là PASS. |
| MAJOR | Wildcard CORS + credentials. | Restrict `allow_origins` về Streamlit localhost/approved origin; thêm regression test CORS. |
| MINOR | Guard thay raw có marker nội bộ bằng fallback generic. | Không lộ marker nhưng có thể khiến người học hiểu sai là thiếu evidence; đánh giá UX ngoài baseline. |
| ENHANCEMENT | UI hiển thị model selection không thấy trong verified student flow hiện tại. | Nếu cần demo chọn LLM, bổ sung như thay đổi hậu thực nghiệm và kiểm soát allow-list. |

Không sửa lỗi trong audit này: chưa có reproduction test runtime và mọi thay đổi sau benchmark phải được ghi là post-experiment implementation.

## Khởi động an toàn bằng PowerShell

Không chạy các lệnh sau trong audit. Với demo cloud-enabled, launcher hiện tại là:

```powershell
Set-Location D:\DeepTuTor-verified\lms-dlu-demo
.\start_lms.bat
```

Điều kiện trước khi chạy: Moodle `127.0.0.1:8088`, SQL configuration, DeepTutor runtime/ACTIVE publication, Ollama `11434`, Python virtualenv; launcher hiện tại còn yêu cầu `GROQ_API_KEY`. Với demo local-only, không chạy launcher này cho đến khi có launcher thay thế không gọi Groq/DeepSeek.

## Kịch bản demo 5–7 phút sau khi readiness PASS

1. Mở Streamlit, đăng nhập token Moodle test student.
2. Hiển thị course allow-list; chọn INT1339 và Documents/ACTIVE state.
3. Hỏi câu Python có evidence; chỉ citation/source preview.
4. Hỏi câu thiếu evidence; cho thấy safe abstention, không có citation giả.
5. Chuyển INT2001; xác nhận history/context reset và documents riêng.
6. Thử account/course trái quyền trong môi trường test; hiển thị 403 từ backend.
7. Tắt Ollama hoặc dùng mock fault; hiển thị sanitized service error, không secret/internal marker.

## Màn hình nên chụp

1. Moodle course/resource source; 2. Streamlit login; 3. course list; 4. INT1339 documents ACTIVE; 5. grounded response + citation; 6. insufficient-evidence response; 7. INT2001 isolated context; 8. 403 authorization case; 9. sanitized provider error; 10. readiness/health page.

## Kiểm thử đã chạy

- `pytest` và các module pytest-based: **NOT RUN** — `pytest` không có trong `lms-dlu-demo\venv`.
- `unittest` subset: import errors ở các module pytest-based; 15 test unittest khác chạy PASS. Đây không xác minh E2E.
- Historical benchmark validator: PASS 30/30 từ lượt audit trước; không liên quan readiness runtime.

Demo phải được mô tả trung thực là Moodle-integrated vector-RAG illustration built around DeepTutor CLI integration, không phải minh chứng full native DeepTutor hybrid/agent functionality.
