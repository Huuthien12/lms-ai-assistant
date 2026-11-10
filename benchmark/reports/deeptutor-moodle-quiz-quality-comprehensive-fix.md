# Cải thiện chất lượng Quiz DeepTutor–Moodle

Ngày: 2026-10-27. Đây là cải tiến demo hậu thực nghiệm; official benchmark, snapshots, dataset và AI-assisted scores không bị thay đổi.

## Root cause đã xác nhận

Fragment như `Danh`, `phân`, `lọc`, `sắp` được tạo tại **answer-span extraction**, không phải do Streamlit cắt text. Hàm cũ tách mọi evidence thành từng token và đưa token đó vào `verified_answer_spans`. Khi Groq copy chính xác một token đã được phép, grounding validator phải chấp nhận nó.

Không có artifact riêng tư cho các request đã nêu, nên không thể kết luận câu `ProblemDetails` dùng “công cụ” là lỗi extraction, Groq paraphrase hay một lỗi quan hệ question–answer. Đây là REVIEW_REQUIRED, không được tự sửa theo kiến thức ngoài evidence.

## Thiết kế sau sửa

`QuizService._answer_span_snapshot` nay:

- giữ token kỹ thuật một từ có cấu trúc: acronym, hyphenated identifier, Pascal/camel case (`REST`, `GET`, `ProblemDetails`, `client-server`);
- chỉ tạo natural-language candidates từ cụm 2–4 từ có biên stopword an toàn;
- không đưa plain single-word natural-language token vào danh sách candidates;
- giữ toàn bộ text candidate nguyên văn từ verified evidence, cùng evidence/source/span IDs.

Vì vậy backend không tự đổi `Danh` thành `Danh từ`; nó chỉ đưa cụm có sẵn trong evidence cho Groq chọn. Exact-answer grounding, ACTIVE document/version/hash/source checks, course authorization và all-or-nothing persistence giữ nguyên.

Prompt đa câu tiếp tục yêu cầu mỗi câu copy exact span text + ID và dùng span khác nhau. Backend không tự thay correct option từ canonical span vì điều đó có thể làm câu hỏi sai nghĩa mà vẫn qua validation.

## Quality validation và giới hạn

Quality gate mới nằm ở candidate-selection boundary: fragment rõ ràng không thể trở thành canonical correct answer. Structural validator vẫn chặn option/question trống, duplicate options/IDs và không đúng A–D; semantic validator chặn source/evidence/span sai, answer mismatch và evidence không exact.

Không có heuristic offline đáng tin cậy để chứng minh một distractor “cũng đúng” hoặc stem dùng sai loại khái niệm (`framework`/`API`/`tool`) với mọi PDF. Các trường hợp đó vẫn cần human review hoặc một evaluator được thiết kế riêng với evidence/rubric; không dùng LLM self-evaluation hoặc semantic similarity để tự cấp PASS. Đây là giới hạn còn lại, không phải tính năng đã hoàn thành.

## Batch và telemetry

Batch semantic validation đã quét hết structurally-valid questions trước khi trả 422. `validated_count` là số qua structural+semantic; `rejected_count` là semantic failures; malformed structural item vẫn fail-fast nên không có tổng `structural_rejected_count`. Không question invalid nào được persist.

## Coverage offline

Ledger local có 3 ACTIVE documents INT1339 và 3 ACTIVE documents INT2001. Không in raw Moodle content. Fixture coverage:

| Nhóm | Trạng thái |
|---|---|
| Vietnamese multi-word terms: `Danh từ`, `phân trang`, `lọc dữ liệu`, `sắp xếp` | PASS |
| Technical one-token identifiers: REST, GET, ProblemDetails | PASS |
| Hyphenated technical term, presentation-only difference | PASS |
| Exact span mismatch / unsupported span ID | PASS |
| Batch 2/3 valid; valid+invalid; two invalid | PASS |
| Chapter ACTIVE filtering/cross-course isolation | Existing regression; NOT RERUN (sandbox integration fixture stalls) |
| Table/OCR/line-wrap corpus-wide behavior | NOT TESTED against real retrieval; no E2E/retrieval was run |
| Distractor uniqueness and professional semantics across all PDFs | REVIEW_REQUIRED |

## Files changed

- `backend/services/ai/quiz_service.py`
- `tests/ai/test_quiz_semantic_grounding.py`
- `benchmark/reports/deeptutor-moodle-quiz-quality-comprehensive-fix.md`

## Tests

`pytest -q tests/ai/test_quiz_semantic_grounding.py -k 'answer_span_snapshot or answer_span_first or three_evidence_first or batch_semantic'` → **12 passed**.

`py_compile` and `git diff --check` are required before merge. The full file-backed integration fixture remains NOT TESTED in this sandbox; no provider call was made.

## Minimal E2E after backend restart

1. Restart FastAPI so `quiz_service.py` is re-imported.
2. Select each of one INT1339 chapter and S03 INT2001 chapter; request two questions once per chapter.
3. Inspect only safe telemetry: source document scope, candidate count, generated/validated/rejected counts, evidence/span IDs, provider/model/latency and persistence status.
4. Human-review each displayed stem/options for uniqueness and terminology. Keep HTTP 422 when candidates are insufficient; do not retry automatically.

## Status

**CONDITIONAL GO** for the improved candidate selection. It directly prevents the confirmed fragment class without claiming to solve all semantic/distractor ambiguity; those require controlled E2E and human review.
