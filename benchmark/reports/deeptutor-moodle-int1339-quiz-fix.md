# Điều tra và sửa Quiz INT1339 Python

Ngày: 2026-10-27. Chỉ chạy offline fixtures; không gọi Groq, Moodle, retrieval mới hay benchmark.

## Root cause được xác nhận

### `answer_span_mismatch`

Khi provider trả JSON thành công và grounding trả 422, provider/retrieval không phải failure. `answer_span_mismatch` phát sinh sau khi `evidence_id` và `answer_span_id` đã trỏ vào verified evidence, nhưng option đúng không copy đúng canonical span (ngoại trừ NFC/case/whitespace). Điều này phù hợp với Groq paraphrase/sửa đáp án hoặc span cũ quá ngắn; JSON parsing chỉ trim whitespace, không cắt option text.

Candidate extraction cũ cũng cho mọi token đơn vào span list. Với Python, điều này vừa dẫn đến fragment natural-language, vừa không phân biệt keyword/builtin hợp lệ. Sửa mới chọn natural-language phrase 2–4 từ và chỉ giữ token đơn có cấu trúc kỹ thuật hoặc là Python keyword/builtin được Python runtime nhận diện. Tất cả vẫn phải xuất hiện nguyên văn trong evidence.

### `answer_not_unique`, count 0, evidence exact

Trong nhánh evidence-first đúng, correct option khác canonical span sẽ bị `answer_span_mismatch` **trước** `_validated_grounding`; canonical span hợp lệ lại bắt buộc thuộc evidence, nên count 0 không thể phát sinh từ một question có đầy đủ `evidence_id` và `answer_span_id` mới.

Nguyên nhân hợp lý được mã nguồn xác nhận là legacy fallback: model có thể thiếu `evidence_id`, khiến code cũ dùng `grounding_evidence` model-supplied. Sửa mới coi mọi request có evidence snapshot là evidence-first bắt buộc; thiếu ID bị từ chối `evidence_id_not_in_snapshot`, không còn fallback sang branch có thể tạo count mơ hồ.

Không có raw request snapshot cho các correlation ID E2E, nên không thể phân loại riêng từng đáp án là paraphrase hay unsupported. Không in raw evidence/prompt/token.

## HTTP 429 và 413

- `HTTP_429` vẫn map thành `LEARNING_RATE_LIMITED`/429: provider failure riêng, không retry tự động.
- `HTTP_413` nay map thành `LEARNING_PROVIDER_REQUEST_TOO_LARGE`/413 với thông báo UI giảm số câu hoặc thu hẹp chapter. Không có raw provider body trong telemetry.
- Generation 422 có provider/retrieval PASS là semantic grounding failure, không phải provider failure.

Prompt có evidence context + up to 12 evidence units + up to 40 answer spans; 413 cần được đo qua sanitized provider metadata sau E2E. Không tăng token budget/call count trong sửa này. Retrieval 7–22s là thời gian context lifecycle/DeepTutor subprocess tổng hợp, không chứng minh Groq bottleneck.

## Files sửa

- `backend/services/ai/quiz_service.py`
- `lms-dlu-demo/verified_learning_router.py`
- `lms-dlu-demo/deeptutor_client.py`
- `lms-dlu-demo/verified_learning_ui.py`
- `tests/ai/test_quiz_semantic_grounding.py`

## Offline tests

| Nhóm | Result |
|---|---|
| Python keywords/builtins: `def`, `return`, `continue`, `len`, `range` | PASS |
| Python expression/code punctuation | PASS |
| Vietnamese phrase / no token fragments | PASS |
| Technical one-token identifiers | PASS |
| Exact/presentation mismatch, ID mismatch | PASS |
| Missing evidence ID cannot use legacy fallback | PASS |
| 1/2/3 batch semantic fixtures | PASS (existing selected regression) |
| Provider 429/413 through complete FastAPI integration | NOT TESTED; sandbox ledger fixture stalls |
| No-invalid-persistence through complete integration | NOT TESTED; same fixture restriction |

Selected offline suite: **15 passed**, `py_compile` and `git diff --check` PASS.

## INT1339 vs INT2001

INT2001 success shows the general verified lifecycle can persist a quiz. INT1339 contains Python code terms that should remain valid one-token answers; the new source-driven Python term inventory handles them without re-allowing ordinary language fragments. It does not establish that every INT1339 evidence chunk has enough diverse candidates; insufficient candidates must remain a 422 rather than degrade quality.

## E2E tối thiểu

After backend restart, run one INT1339 chapter request with two questions. Verify safe telemetry only: provider/model/fallback, source scope, generated/validated/rejected count, reason, `evidence_id`, `answer_span_id`, persistence status and HTTP code. Then manually review stems/options. Run a separate small batch only after the first result; do not retry 429 automatically. Confirm 413 displays the new bounded-request message.

## Status

**CONDITIONAL GO.** The confirmed extraction and legacy-fallback flaws are fixed. Question–answer semantic relation and distractor uniqueness still require controlled human review; backend must not auto-canonicalize an answer into an unrelated stem.
