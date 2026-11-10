# Sửa Quiz: answer-not-unique, empty-cloze và schema retry

Ngày: 2026-10-27. Không gọi Groq/Moodle/retrieval mới và không thay đổi official benchmark hoặc historical artifacts.

## Root causes

### `answer_not_unique`, occurrence 0

**CONFIRMED:** phrase candidate implementation trước sửa ghép token liên tiếp mà không kiểm tra dấu câu giữa chúng. Một candidate có thể trở thành text mới như `GET POST` trong khi evidence thật là `GET. POST ...`; candidate binding/option exact vẫn đúng candidate đó, nhưng `_validated_grounding` tìm candidate trong evidence và trả occurrence 0.

Sửa: phrase candidate hiện lấy substring nguyên văn giữa token đầu/cuối và chỉ cho phép khoảng trắng giữa các token. Nó không bắc qua `.`/`,`/code punctuation. Candidate cũng phải xuất hiện trong normalized evidence.

**CONFIRMED:** evidence unit là đúng toàn bộ candidate tạo `empty_cloze`: không có text trước/sau blank. Sửa: candidate bằng toàn bộ evidence unit không còn được đưa vào candidate list. Điều này fail-closed trước provider nếu không còn đủ candidates.

`evidence_exact_match=true` chỉ xác nhận evidence block thuộc context; nó không chứng minh correct option tồn tại trong block. Bốn options được normalize bằng trim/whitespace; parser không cắt option. Candidate-first binding vẫn kiểm tra evidence/span/text, vì vậy option không chứa canonical text là provider output or invalid candidate, không được tự chấp nhận.

### `empty_cloze`

`_validated_grounding` từ chối khi canonical answer chiếm toàn bộ evidence (`before` và `after` đều trống), nên cloze không thể tạo. Prompt hiện yêu cầu câu hỏi tự nhiên evidence-first, nhưng validator vẫn giữ invariant legacy cloze để chống stem không gắn đáp án. Candidate exclusion giải quyết nguyên nhân input thay vì bỏ cloze validation.

### Unexpected schema retry

Code cũ chỉ liệt kê một số grounding reason là no-retry. `empty_cloze`/`cloze_mismatch` không nằm trong list nên `_generate_with_schema_retry` gọi provider lần hai; nếu quota đã thấp, request hai có thể 429. Sửa: mọi exception có `grounding_failure_reason` không retry. Non-grounding schema error vẫn có đúng một retry bounded. 429 không retry tự động.

## Pipeline sau sửa

1. Backend chọn candidate exact, non-fragment, non-entire-evidence.
2. Candidate-first binding gán one candidate per question position.
3. Groq sinh stem/options; correct option phải exact canonical candidate.
4. Structural, binding, grounding và cloze checks chạy fail-closed.
5. Semantic failure → HTTP 422, no persistence, no hidden retry.
6. 429 → 429; 413 → sanitized provider-request-too-large response; provider failures không bị trình bày là grounding.

Backend không auto-replace correct option: stem có thể không hỏi candidate, nên tự điền đáp án sẽ tạo false acceptance. Quan hệ stem–answer và distractor uniqueness vẫn cần human review.

## Files changed

- `backend/services/ai/quiz_service.py`
- `lms-dlu-demo/learning_generation.py`
- `tests/ai/test_quiz_semantic_grounding.py`
- `tests/test_learning_generation_retry.py`

## Tests

| Group | Result |
|---|---|
| Candidate exact punctuation/no token crossing | PASS |
| Candidate not equal full evidence / empty-cloze prevention | PASS |
| Python keyword/function + multiword span | PASS |
| Correct option occurrence / evidence-first ID requirements | PASS |
| Candidate binding 1/2/3 and semantic mismatch | Existing selected PASS |
| Semantic retry disabled; bounded schema retry policy | PASS, 2 tests |
| Provider 429/413 full router integration | NOT TESTED: sandbox ledger fixture stalls |
| All-or-nothing persistence full integration | NOT TESTED: same limitation |

Selected fixture run: **16 passed**; retry policy: **2 passed**. `py_compile` and `git diff --check` were run after the final change.

## Runtime

At inspection port 8001 was not listening; no active backend module path could be verified. Restart FastAPI before E2E so it imports candidate-first and no-semantic-retry code.

## One E2E scenario

INT1339 → one ACTIVE chapter → request 2 questions once. Require HTTP 200, two questions, persistence PASS, and manual review confirming clear stems/one correct answer. If HTTP 422, inspect only safe correlation metadata (candidate scope, evidence/span IDs, counts and reason); no automatic retry. If 429, display rate limit and stop.

## Status

**CONDITIONAL GO.** The confirmed candidate normalization, empty-cloze source, and semantic retry bug are fixed offline. No claim of complete E2E or semantic/distractor correctness is made.
