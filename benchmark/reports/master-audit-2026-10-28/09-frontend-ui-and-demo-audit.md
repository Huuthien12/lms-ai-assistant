# 09. Frontend/UI và demo audit

## Active UI

`lms-dlu-demo/app.py` gọi `render_verified_learning` rồi `st.stop()`; phần UI cũ phía sau là dead path [E-004](15-evidence-index.md#e-004--entrypoint-ui-thật-và-code-legacy). Active UI có:

- personal token login và `/auth/me` identity;
- optional DPAPI quick-login cho trusted local demo;
- course selector, document/status/sync view;
- AI Tutor, Quiz, Flashcards/progress;
- account/course switch clears relevant state;
- loading/empty/error messages;
- citation presentation là một dòng các tên PDF duy nhất, không lộ chunk/hash/preview.

## UI → backend map

```mermaid
flowchart LR
  U[Verified Streamlit UI] --> I[/auth/me + courses]
  U --> D[/documents + sync]
  U --> C[/verified chat]
  U --> Q[/quiz generate/attempt/submit/review]
  U --> F[/flashcard generate/review/progress]
  I & D & C & Q & F --> A[Backend authorization]
```

UI có hiển thị không đồng nghĩa backend đã chạy. Backend routes/repositories/authorization tồn tại, nhưng API/UI không listen tại audit [E-005](15-evidence-index.md#e-005--launcher-và-runtime-ports).

## UX findings

| Area | State | Finding |
|---|---|---|
| Login | IMPLEMENTED | token flow rõ; quick-login disabled default |
| Course/doc | IMPLEMENTED | tách context/course; document state shown |
| Lecturer sync | IMPLEMENTED/PARTIAL | cần capability/service config; role live unknown |
| Tutor | IMPLEMENTED | source names concise; no fake source when invalid |
| Quiz | IMPLEMENTED | error reasons/count telemetry; all-or-nothing may feel strict nhưng đúng integrity |
| Flashcard | IMPLEMENTED | review/progress flow; live acceptance missing |
| Provider errors | IMPLEMENTED | mapped messages; stale successful UI must remain cleared/tested |
| Accessibility/responsive | UNKNOWN | no browser accessibility audit |

## Demo 5–7 phút

1. **0:00–0:45:** mở Moodle local, chỉ course/resource đã chuẩn bị; nêu Moodle local.
2. **0:45–1:30:** login Student A, `/auth/me`, enrolled course list.
3. **1:30–2:15:** INT1339 document/version ACTIVE, giải thích immutable KB/provenance.
4. **2:15–3:15:** AI Tutor một câu đã rehearsal; chỉ ra answer + PDF name và provider actual/latency metadata nếu UI cho phép.
5. **3:15–4:30:** Quiz 2 câu từ một ACTIVE document; submit/review.
6. **4:30–5:15:** Flashcard review/progress hoặc prerecorded screenshot nếu cloud rate-limit.
7. **5:15–6:00:** đổi account/course, chứng minh state clear và unauthorized request 403.
8. **6:00–7:00:** benchmark slide + giới hạn/full DeepTutor distinction.

### Fallback khi cloud lỗi

- Không retry hàng loạt. Cho xem sanitized 429/502 message và provider actual.
- Có thể dùng Ollama fallback cho Chat nếu launcher cấu hình; Quiz/Flashcard không silent fallback.
- Chuẩn bị screenshots/video của một successful lifecycle; nói rõ prerecorded, không giả live.

## Shot list

1. Docker Moodle/MariaDB healthy (không lộ secrets).
2. `/auth/me` identity + course allow-list cho từng role.
3. Moodle resource và app ACTIVE publication/version metadata an toàn.
4. Tutor answer + one-line unique PDF references.
5. Quiz generation, attempt, submission, review.
6. Flashcard + review/progress.
7. Unauthorized cross-course 403.
8. Account switch cleared state.
9. Provider failure safe message.
10. Architecture and benchmark charts.

## Readiness

**CONDITIONAL GO.** UI/core flow đầy đủ, nhưng current runtime down, profiles missing và role matrix chưa accepted [E-044](15-evidence-index.md#e-044--demo-acceptance-lịch-sử). Không cần redesign; chỉ cần release/preflight/E2E evidence.

