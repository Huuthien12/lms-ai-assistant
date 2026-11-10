# Groq demo readiness — post-experiment implementation

## Kết luận: CONDITIONAL GO

Không thay đổi benchmark, dataset, prompt snapshot hay score artifact. Thay đổi dưới đây chỉ phục vụ demo hậu thực nghiệm.

## Provider thực tế

Trước thay đổi, Chat dùng Ollama khi không có `DEEPSEEK_API_KEY`, hoặc DeepSeek primary/Ollama fallback khi key tồn tại; Groq chỉ dùng trong Quiz/Flashcards qua `DeepTutorProvider`. Sau thay đổi, đặt:

```powershell
$env:DEMO_CHAT_PROVIDER = 'groq'
$env:DEMO_CHAT_MODEL = 'qwen/qwen3.8-27b'
$env:DEMO_CHAT_FALLBACK = 'ollama'
```

để Chat dùng Groq primary và Ollama fallback. Không có fallback DeepSeek/cloud khác. Provider/model/fallback thực tế vẫn xuất hiện trong response `ai`. Retrieval, ACTIVE publication context, Moodle authorization và grounded prompt không đổi trước khi content gửi tới Groq.

`DeepTutorProvider`/worker hiện có được tái sử dụng: Groq OpenAI-compatible, bounded timeout 60 giây, errors sanitized (`HTTP_429`, timeout/network, provider failures); không retry vô hạn.

## Thay đổi

- `backend/services/ai/demo_chat_provider.py`: factory Chat Groq/Ollama tường minh.
- `lms-dlu-demo/main.py`: dùng factory trên; CORS explicit allow-list từ `LMS_CORS_ORIGINS`.
- `lms-dlu-demo/start_lms.bat`: chọn Groq cho Chat, kiểm tra Moodle 8088, không in secret.
- Timing log local-only: `verified_chat_timing` (retrieval/total) và `grounded_chat_generation` (provider/model/generation/fallback), không prompt/evidence/key.

## Kiểm thử

| Check | Result |
| --- | --- |
| Groq primary + Ollama-only fallback mock | PASS (3 new tests) |
| Provider configuration tests before local runtime test | PASS (14) |
| CORS wildcard rejection | PASS |
| pytest installation in project venv | PASS |
| Existing local DeepTutor provider test | NOT COMPLETED: hangs at local runtime call |
| Auth/course/cross-course fixture suite | NOT COMPLETED: hangs at first identity test under current pytest environment |
| Moodle/Ollama/Groq E2E | NOT TESTED by request |

## Preflight / launch

```powershell
Set-Location D:\DeepTuTor-verified\lms-dlu-demo
.\start_lms.bat
```

Prerequisites: Moodle `8088`, Groq secret loaded as `GROQ_API_KEY`, Ollama `11434` if fallback enabled, DeepTutor runtime and ACTIVE publication, SQL settings. Launcher starts FastAPI `8001` and Streamlit `8502`; it performs no cloud API call in preflight.

## GO conditions before presenting

1. Resolve/hard-limit the two hanging test paths, then rerun auth/course isolation/guard mocks.
2. Confirm the Groq model ID with a single authorized demo request; do not claim it is faster before timing output exists.
3. With two Moodle test accounts, prove 403 cross-course denial and separate INT1339/INT2001 evidence.
4. Exercise one evidence-backed question, one insufficient-evidence question, and one Groq-unavailable/fallback case. Capture sanitized UI errors and provider/fallback telemetry.

The demo remains AI-assisted vector RAG around DeepTutor CLI integration, not full native hybrid/agent DeepTutor. Cloud sharing authorization is recorded as user-provided confirmation, not an independent legal determination.
