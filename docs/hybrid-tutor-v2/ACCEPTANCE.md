# Knowledge-First Tutor V2 acceptance

## Scope and implementation

The Tutor route in Agent V2 now tries three paths in order: (A) a deterministic match against the authorized Knowledge Bank, (B) direct excerpts from the existing authorized document retrieval, and (C) the existing grounded Tutor generation path when synthesis is needed. The free-form RAG route remains unchanged. The student-facing chat uses the existing assistant UI and authenticated PDF viewer; internal route diagnostics are returned for development and research.

Path A authorizes Knowledge Bank entries against current ACTIVE course publications and their source SHA, then rechecks authorization immediately before rendering. The operator bank remains [knowledge_bank.json](../../DeepTutor_Knowledge_Bank_v1/knowledge_bank.json); its contract and authoring rules are in [the bank README](../../DeepTutor_Knowledge_Bank_v1/README.md). Existing entry IDs, source hashes, pages and Quiz/Flashcard links were retained.

## Verification completed in this session

- Standard-library matcher/loader harness: all 18 representative positive questions selected their expected entries across INT1339 and INT2001; all 7 ambiguity, misleading-keyword, unsupported-content or assessment-answer probes failed closed.
- Selector fixture checks: 31 INT1339 and 39 INT2001 entries resolve against matching ACTIVE fixture records; retired, wrong-course and ambiguous duplicate-source fixtures resolve to zero. These are selector behavior checks, not a fresh audit of the live publication ledger. The previously accepted 70/70 live source-binding evidence is reused.
- Knowledge Bank contract invariants against the beta.2 baseline: all 70 IDs, source hashes, page references, related Quiz IDs and related Flashcard IDs are preserved.
- Focused Python suite: `lms-dlu-demo/venv/Scripts/python.exe -m pytest -q tests/test_knowledge_first_tutor.py tests/test_curated_knowledge_bank.py tests/test_verified_chat_integration.py tests/ai/test_grounded_chat.py tests/ai/test_fallback_orchestrator.py` — **74 passed**. This covers deterministic matching and Paths A/B/C, source authorization, assessment answer privacy, and model/vector call boundaries using test doubles. One existing Starlette/httpx deprecation warning was emitted.
- Frontend TypeScript check: `lms-next-frontend/node_modules/.bin/tsc.cmd --noEmit` passed (exit code 0).
- `git diff --check` passed.

## Isolated runtime observation

The existing `START_AGENT_DEMO.bat` delegates to `scripts/agent_demo_launcher.ps1`. Its live listener ownership record identifies the frontend on `127.0.0.1:3001`, FastAPI on `127.0.0.1:8002`, backend owner `START_AGENT_DEMO`, database `LMS_DeepTutor_UI_Test`, and runtime directory `tmp/ui-backend-test-20261205/runtime`. Read-only HTTP checks returned frontend `/` = 200, backend `/openapi.json` = 200, and backend `/health` = 401 with `principal_required` when unauthenticated. The frontend displays “Backend kiểm thử.” No production service or shared runtime was restarted.

After the launcher’s source refresh, the isolated Quick Login authenticated the configured Student A account (course: Lập trình Python / INT1339; three ACTIVE course PDFs). The Tutor returned the Functions explanation: it distinguishes functions by definition source and clarifies that parameters are a separate characteristic. The student-facing answer contained no internal routing labels. Its citation opened the authenticated `Chuong 1.pdf` viewer at page 2 of 13; the page text on pages 2–3 confirms the built-in/library versus user-defined distinction. Dashboard counts remained at 15 completed Quizzes and 10 review sessions after reading.

The isolated Quick Login then authenticated Student B (course: Phát triển ứng dụng Web nâng cao / INT2001; three ACTIVE PDFs: S03_Restful_API_and_API_Design.pdf, S04_ASPNET10_Minimal_WebAPI.pdf and S02_Web_Application_Architectures.pdf). Student B's Tutor conversation began empty, with no Student A Functions or HTTP conversation visible. Asking “GET và POST khác nhau thế nào?” returned the matching Web API explanation. Its S03 citation opened the authenticated PDF viewer at page 8 of 20, where the source describes GET as reading without changing state and POST as creating a resource. Student B's progress screen after the Tutor questions showed 2 completed Quizzes, 1 flashcard review and no learning activity for the three PDFs; the aggregate mastery score remained unavailable due to insufficient evidence. This is consistent with reading not adding assessed learning evidence.

Student B also asked for the answer to an unsubmitted Quiz. The Tutor refused and advised completing the Quiz or asking about the underlying concept. No answer key was shown. No Quiz was submitted during this acceptance. The visible student-facing Tutor did not expose routing labels or diagnostics.

## Live routing and telemetry samples

Chrome DevTools Network captured authenticated responses from `POST /api/backend/learning/courses/{course}/chat` in the isolated runtime. The routing values below came from the actual JSON responses, not UI inference or mocks. The sample prompts were read-only Tutor questions.

| Course and query | Route | Response latency | Model calls | Vector searches | Result |
| --- | --- | ---: | ---: | ---: | --- |
| INT1339, “Phân biệt hàm có sẵn với hàm do người dùng viết.” with `Chuong 1.pdf` selected | A, knowledge entry match | 250 ms | 0 | 0 | Curated distinction returned; two source records. |
| INT2001, “GET và POST khác nhau thế nào?” | A, knowledge entry match | 281 ms | 0 | 0 | Curated HTTP methods explanation; one source citation. |
| INT2001, “REST API là gì?” with S03 selected | B, direct document evidence | 15,125 ms | 0 | 1 | Direct S03 excerpts returned; two source chunks. Retrieved chunks had no page metadata, so no page number was invented. |
| INT2001, “Từ các phần về stateless, cacheable và layered system trong tài liệu, hãy tổng hợp vì sao ba nguyên tắc này hỗ trợ mở rộng API và phân tích mối liên hệ giữa chúng.” | C, synthesis needed | 32,844 ms | 1 | 1 | Existing Ollama `qwen2.5:3b` provider used; one S03 source. |

These timings are the backend `routing.total_latency_ms` values in each response, not a statistically representative latency benchmark. The Path A payloads directly report zero model and vector calls; Path B reports zero model calls and one authorized document retrieval; Path C reports one model call and one authorized document retrieval. The student UI continues to hide these internal diagnostics.

One additional INT1339 request was made while `Chuong 3.pdf` was selected rather than the Functions source. It took 22,094 ms on Path C, reported one model call, and returned no citations with a “cannot provide a reliable answer” refusal. The question was then repeated with `Chuong 1.pdf` selected and returned the expected Path A answer. This demonstrates the selected-document scope check for these two observed cases.

The focused tests still provide broader representative matching coverage: 18 expected positive selections and 7 ambiguity, misleading-keyword, unsupported-content or assessment-answer prompts that fail closed. Student B’s post-question progress view remained at 2 completed Quizzes and 1 flashcard review, with no activity on the three PDFs; aggregate mastery remained unavailable for insufficient evidence. Student A’s prior dashboard counts remained 15 completed Quizzes and 10 review sessions after the Functions explanation. There is no per-request mastery audit in the UI.

The `vector_search_calls` diagnostic counts publication-scoped retrieval operations, not individual embedding subcalls. These response payloads and focused call-boundary tests establish the reported routing behavior at the application boundary; there is no independent service audit trail for lower-level provider or embedding internals.

## Limitations

- Instructor review remains pending; this pilot makes no measured educational-effectiveness or production-readiness claim.
- Matching is topic/source and authored-alias based. It does not infer that a specific Quiz item caused a mistake.
- Path B reuses the existing vector retrieval to find excerpts; the current diagnostic counts publication-scoped retrievals, not individual embedding/model subcalls.
- Telemetry is application-level and based on a small sample; it is not a latency benchmark or an independent audit of lower-level provider and embedding calls.

## Status

**Student A and Student B authenticated UI acceptance, live route samples and focused checks complete.** The unsubmitted-answer refusal, authorized citations, document navigation and visible course isolation were observed. Live Path A/B/C payloads now provide per-request application latency and model/vector counts; lower-level subcall telemetry and statistically meaningful latency remain limitations. No commit or push was made.
