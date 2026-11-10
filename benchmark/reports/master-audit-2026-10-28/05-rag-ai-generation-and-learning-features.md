# 05. RAG, AI generation và learning features

## AI Tutor

Đường active: personal-token authorization → course/document-scoped `VerifiedPublicationService.context` → verified chunks → strict grounded system prompt → configured provider → guard/fallback → UI answer + unique PDF names [E-021](15-evidence-index.md#e-021--grounded-ai-tutor).

Backend deterministic chịu trách nhiệm scope/hash/citation projection; LLM chỉ sinh ngôn ngữ. Không có evidence thì fail/decline thay vì dùng knowledge nền trong demo strict flow. Presentation bỏ marker/chunk metadata nhưng không xóa provenance backend.

**Trust level:** IMPLEMENTED; focused component evidence có, current cloud/E2E NOT TESTED. Prompt-injection detection là rule-limited, không phải bảo đảm tuyệt đối.

## Quiz

### Candidate-first flow

1. Verified chunks tạo canonical answer spans.
2. Backend chọn candidate cố định theo question slot, kèm evidence/span ID và source scope.
3. Groq sinh stem/distractors theo candidate; không được tự chọn ID ngoài danh sách.
4. Parser/structural validator kiểm schema, 4 options, correct option, cloze/distractor uniqueness.
5. Grounding validator kiểm ID binding, exact/presentation canonical answer, evidence membership và relation checks.
6. Chỉ khi đủ requested count mới persist Quiz; invalid batch trả 422, không lưu partial.
7. Attempt/submit/review dùng answer key server-side và owner/course authorization [E-022](15-evidence-index.md#e-022--quiz-candidate-first-và-lifecycle).

`answer_span_mismatch`, `answer_not_unique`, `empty_cloze` là rejection reason có nghĩa; không nên “nới semantic similarity” để tăng success. Candidate-first giảm sai ID/copy nhưng không chứng minh model luôn sinh câu hỏi hợp nghĩa.

**Trust level:** IMPLEMENTED; focused current regressions PASS; có một historical/user-observed successful INT1339 lifecycle, nhưng batch stability/course/account matrix chưa current E2E.

## Flashcard và progress

Verified context → schema-constrained generation → grounded validation/dedup → SQL storage → review event → topic mastery/recommendation [E-023](15-evidence-index.md#e-023--flashcard-và-tiến-độ). Có source/test coverage, nhưng không có current live E2E acceptance. Concurrent duplicate race có thể tạo duplication trong requests đồng thời; integrity/security không được chứng minh bị phá.

## Providers

| Context | Primary | Fallback | Retry | Status |
|---|---|---|---|---|
| Demo chat launcher | Groq `qwen/qwen3.8-27b` | Ollama optional | bounded retryable | IMPLEMENTED; live unavailable unknown |
| Quiz/Flashcard | Groq hoặc Ollama config | không silent cloud fallback | tối đa one schema repair | IMPLEMENTED |
| Official benchmark | Gemini, Groq, Llama/Ollama, Qwen/Ollama, OpenRouter | fixed per record | historical harness | LOCKED/HISTORICAL |
| DeepSeek provider | source tồn tại | không automatic demo fallback | N/A | LEGACY/UNUSED in demo |

Provider actual, fallback flag và latency được trả/log metadata an toàn; prompt/evidence/token không log. 422/413/429/502 được phân biệt [E-024](15-evidence-index.md#e-024--provider-error-semantics). Không tự tuyên bố Groq nhanh hơn Ollama từ benchmark khác môi trường.

## Grounding vs quality

- Hash/ID/exact span checks chứng minh provenance, không tự chứng minh pedagogy/correctness của stem/distractors.
- Semantic relation validator giảm obvious mismatch nhưng human review vẫn cần cho chất lượng.
- Benchmark official đo rubric response quality trên subset; không phải acceptance của current Quiz/Flashcard.
- Ablation cho thấy strictness làm tăng refusal khi evidence thiếu; không chứng minh retriever sai [E-053](15-evidence-index.md#e-053--strictness-ablationevidence-coverage).

## Findings

| ID | Gap | Status | Priority | Required action |
|---|---|---|---|---|
| AI-01 | live provider/model availability | UNKNOWN | P1 demo | one bounded smoke only when authorized |
| AI-02 | Quiz systematic E2E stability | PARTIAL | P1 | 1/2/3-question matrix, two courses, save/submit/review |
| AI-03 | Flashcard live lifecycle | NOT TESTED current | P1 | generate/review/mastery acceptance |
| AI-04 | prompt-injection defense limited | CONFIRMED shortcut | P2 | threat tests; keep strict trust boundary |
| AI-05 | flashcard concurrent duplicate race | CONFIRMED shortcut | P2 | DB uniqueness/idempotency if observed |

