# Ổn định Quiz INT1339/INT2001 bằng candidate-first binding

Ngày: 2026-10-27. Thay đổi post-experiment demo; không sửa official benchmark, historical results hay scoring. Không gọi Groq E2E trong lượt này.

## Cơ chế lỗi và cải thiện

Trước đây backend gửi toàn bộ `verified_answer_spans`, để Groq tự chọn `evidence_id`/`answer_span_id` cho từng question. Khi model chọn sai ID, tái dùng span hoặc copy option không exact, output bị 422 dù retrieval/provider thành công.

Cơ chế mới chọn trước **N candidate verified, distinct** cho N câu. Nó ưu tiên candidate từ evidence units khác nhau rồi mới dùng candidate tiếp theo cùng evidence. Prompt gửi `quiz_candidates[i]`; `questions[i]` phải dùng exact `evidence_id`, `answer_span_id`, text của candidate đó. Backend truyền chỉ candidate bound vào validator và kiểm tra position binding.

| Model output | Xử lý |
|---|---|
| ID/evidence sai hoặc đổi vị trí candidate | `answer_span_binding_mismatch`, HTTP 422 |
| ID đúng, correct option text khác span | `answer_span_mismatch`, HTTP 422 |
| ID thiếu/không thuộc candidate | `evidence_id_not_in_snapshot` hoặc `answer_span_not_in_evidence`, HTTP 422 |
| tất cả candidate bound/option exact | tiếp tục grounding/persistence bình thường |

Điều này giảm không gian lựa chọn ID của Groq, nhưng không tự chấp nhận output sai và không sửa correct answer phía backend. Stem/distractor vẫn do Groq sinh; exact evidence/span binding không tự chứng minh stem diễn đạt đúng hoặc distractor duy nhất đúng.

## Bất biến giữ nguyên

- ACTIVE publication, chapter authorization, course isolation, document/version/hash/source provenance;
- fail-closed grounding và all-or-nothing persistence;
- no auto retry for grounding/binding errors; 429 and 413 remain provider outcomes;
- model cannot introduce an ID outside the backend candidate list.

## Tests offline

| Test | Kết quả |
|---|---|
| Candidate selected distinct span IDs | PASS |
| Candidate selection spreads across evidence IDs when available | PASS |
| Valid span assigned to wrong question position | PASS: binding mismatch / 0 valid / 2 rejected |
| Evidence/span ID sai | PASS (existing grounding regressions) |
| Exact option mismatch | PASS |
| Batch 1/2/3 and mixed semantic outcomes | PASS (existing selected regressions) |
| Cross-course isolation and persistence integration | NOT TESTED: sandbox ledger fixture stalls |
| Provider calls | NOT RUN |

Command: `pytest -q tests/ai/test_quiz_semantic_grounding.py -k 'candidate or batch_semantic or answer_span_first or evidence_first'` → **14 passed**. `py_compile` PASS.

## Điều cần E2E/human review

Sau restart backend, thử **một** request 2-question INT1339 hoặc INT2001 chapter. Đọc telemetry an toàn: candidate count, source scope, bound evidence/span IDs, generated/validated/rejected counts, reason, provider/model/fallback/latency and persistence. Không auto retry.

Human review phải xác nhận stem khớp candidate và chỉ một option đúng. Đây là phần chưa thể chứng minh chỉ bằng exact text/provenance; backend cố ý không auto-canonicalize option vào một stem có thể sai nghĩa.

## Status

**CONDITIONAL GO.** Offline chứng minh binding error được chặn và candidates không còn để Groq tự do chọn toàn bộ span. Không tuyên bố đã loại bỏ mọi lỗi Quiz cho đến khi E2E và human review xác nhận.
