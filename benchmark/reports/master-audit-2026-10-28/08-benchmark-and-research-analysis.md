# 08. Benchmark và nghiên cứu thực nghiệm

## Dòng thời gian/phạm vi

| Tập | Quy mô | Mục đích | Trạng thái |
|---|---:|---|---|
| Kế hoạch official | 280 calls | full matrix | DỪNG, không hoàn thành |
| Artifact đã ghi | 130 records | partial official run | 111 success, 19 provider errors |
| Balanced primary subset | 80 records | 8 câu × 2 condition × 5 model | 69 success, 11 errors |
| Paired quality set | 32 pairs | RAG vs No-RAG success-success | final paired analysis |
| Strictness ablation | 8 responses/4 pairs | strict vs flexible cùng evidence | diagnostic only |

[E-050](15-evidence-index.md#e-050--phạm-vi-official-và-subset-cân-bằng)

## Thiết kế và tính toàn vẹn

- Hai học phần, bốn câu đầu mỗi học phần, năm model, RAG/No-RAG.
- Config baseline: temperature 0.1, max_tokens 1024, timeout 180.
- Provider errors không bị tính thành knowledge-wrong answers.
- Dataset/historical artifacts validator hiện PASS 30/30 [E-043](15-evidence-index.md#e-043--historical-data-validator).
- Balanced subset được chọn theo thứ tự, không phải random representative sample.

## AI-assisted evaluation

69 successful responses được hai lượt AI review A/B theo procedural blinding, input hashes và criterion rationales; không có OS-level identity isolation và không phải hai human evaluators. B được second-pass rationale validation, điểm legacy giữ nguyên. 29 cases được adjudicate [E-051](15-evidence-index.md#e-051--ai-assisted-evaluation).

| Metric | Value |
|---|---:|
| Mean A | 5.609/8 |
| Mean B | 5.435/8 |
| Adjudicated mean | 5.420/8 |
| Correctness agreement / weighted κ | 62/69 / 0.927 |
| Relevance agreement / weighted κ | 64/69 / 0.845 |
| Clarity agreement / weighted κ | 61/69 / 0.626 |
| Completeness agreement / weighted κ | 55/69 / 0.855 |

## Paired RAG result

Trên 32 success-success pairs, mean paired **RAG − No-RAG = −1.000/8** [E-052](15-evidence-index.md#e-052--paired-rag-result). Đây là kết quả mô tả của subset nhỏ; không kết luận RAG nói chung làm giảm chất lượng.

Theo model/courses, các báo cáo final cho thấy tác động không đồng nhất: Gemini/Groq giảm mạnh hơn, Llama/Qwen gần trung tính/tăng nhẹ; OpenRouter thiếu pairs. INT1339 và INT2001 cũng khác. Cỡ mẫu mỗi strata quá nhỏ để causal/general claims.

## Root-cause/ablation

Official RAG thay đổi đồng thời evidence và strict prompt nên không cô lập causal effect. Diagnostic strictness ablation giữ cùng evidence cho B/C:

- Strict: 4/4 full refusal.
- Flexible: 0/4 full refusal, nhưng không phải mọi câu đúng/đủ.
- Selected evidence của hai câu audit không đủ đáp án.

Kết luận hợp lệ: strict prompt có thể khuếch đại refusal khi evidence thiếu. Chưa đủ bằng chứng FAISS/retriever sai hoặc flexible prompt tốt hơn về correctness [E-053](15-evidence-index.md#e-053--strictness-ablationevidence-coverage).

## Câu hỏi nghiên cứu được hỗ trợ

- **Có:** operational success/error by model/condition; quality difference trong verified subset; strictness/refusal observation trong 4 pairs; integrity/reproducibility của artifacts đã khóa.
- **Không:** population-wide superiority; causal retrieval-vs-prompt split ngoài tiny ablation; groundedness/citation correctness official; human inter-rater reliability; full 280 performance; current demo quality.

## Threats to validity

1. Reduced/stopped run; eight ordered questions.
2. Provider error missingness và unequal pairs.
3. AI evaluators, procedural—not independent humans.
4. Official RAG selected evidence không retained; groundedness UNVERIFIABLE.
5. Multiple models/providers, local/cloud latency not comparable.
6. Post-benchmark code differs from baseline.
7. Small ablation and only two evidence snapshots audited.

## Bảng/biểu đồ dùng được

- CONSORT-like flow: 280 planned → 130 recorded → 80 balanced → 69 scored → 32 pairs.
- Model × condition success/error (n shown).
- Paired delta plot for 32 pairs, with mean −1.000/8.
- A/B agreement and weighted κ table.
- Strict vs flexible refusal 4/4 vs 0/4, prominently label n=4.

Mọi slide phải ghi denominator và “AI-assisted evaluation”. Không đưa groundedness/citation score giả.

