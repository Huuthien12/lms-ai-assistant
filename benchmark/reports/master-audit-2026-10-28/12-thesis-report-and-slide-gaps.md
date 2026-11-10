# 12. Gap của báo cáo đồ án và slide

## Artifact status

Không tìm thấy DOCX/PPTX/PDF báo cáo/slide trong phạm vi source audit và không có `Moodle_CongViec_CanLam.md` [E-062](15-evidence-index.md#e-062--thiếu-artifact-luận-vănslidechecklist). Vì vậy không thể redline theo trang. Đánh giá dưới đây là outline nội dung bắt buộc dựa trên code/reports hiện có.

## Nội dung cần có trong luận văn

### Chương 1 — Bài toán và phạm vi

- Tên đề tài, đối tượng hai học phần, local Moodle demo.
- Phân biệt mục tiêu “tìm hiểu DeepTutor” với “xây ứng dụng minh họa”.
- Scope exclusions: không full agent runtime, không Moodle trường production, không full 280-call benchmark.

### Chương 2 — DeepTutor và công nghệ nền

- DeepTutor upstream: agent-native architecture, static knowledge, dynamic memory, provider/tool framework.
- **Bắt buộc:** bảng upstream capability vs actual used subset [E-015](15-evidence-index.md#e-015--deeptutor-kb-adapter-và-retrieval).
- Moodle REST/capability, MarkItDown, LlamaIndex, embeddings, Groq/Ollama; trích dẫn nguồn chính thức tương ứng.
- Không gọi FAISS nếu runtime evidence chỉ chứng minh persisted LlamaIndex/vector retriever; backend index implementation cụ thể phải cite source/config.

### Chương 3 — Kiến trúc/thiết kế

- Trust boundary Moodle và personal/service token.
- Moodle→normalize→immutable publication→KB→verified context→LLM→UI.
- Document/Quiz lifecycles, conceptual ERD, authorization matrix.
- Cấu hình exact: vector top5, chunk 512/overlap50, nomic 768; làm rõ config hybrid nhưng active worker vector-only [E-016](15-evidence-index.md#e-016--cấu-hình-kbembedding).

### Chương 4 — Triển khai

- Module/source map; active vs legacy UI.
- Deterministic verification vs generative AI.
- Provider/fallback/error semantics; secret handling.
- Post-experiment demo changes phải version-label, không hồi tố baseline.

### Chương 5 — Kiểm thử

- 1.269 tests collection không được trình bày là 1.269 PASS.
- Current focused PASS, BLOCKED groups và historical PASS tách riêng [E-041](15-evidence-index.md#e-041--current-focused-passes), [E-042](15-evidence-index.md#e-042--current-blocked-groups).
- LMS-01..10 matrix và live acceptance evidence.

### Chương 6 — Thực nghiệm

- Flow 280 planned → 130 recorded → 80 balanced → 69 scored → 32 pairs.
- AI-assisted procedural blinding, κ/agreement, adjudication.
- RAG−No-RAG −1.000/8 và strictness/evidence limitations.
- Không tuyên bố RAG/retriever universally worse.

### Chương 7 — Kết luận/giới hạn

- Không full native DeepTutor agents/memory.
- Moodle trường, performance, human evaluation và selected-evidence official grounding chưa xác minh.
- Future work: acceptance, observability/cache measurement, hybrid/agent experiments tách riêng.

## Phát biểu sai/lỗi thời cần tránh

| Không nên viết | Viết chính xác |
|---|---|
| “Ứng dụng dùng toàn bộ DeepTutor” | “Dùng DeepTutor CLI/KB và LlamaIndex vector retrieval; app tự xây verified orchestration” |
| “Hybrid RAG đang chạy” | “Settings có hybrid; integration worker hiện vector top-5” |
| “Official benchmark 280 hoàn thành” | “130 recorded; primary balanced subset 80/32 pairs” |
| “Hai giám khảo độc lập” | “Hai lượt AI review với procedural blinding, không OS/human independence” |
| “RAG làm giảm accuracy 1 điểm” | “Trong 32 matched pairs của subset, quality delta mean −1.000/8” |
| “Groundedness đã chấm” | “Official groundedness/citation UNVERIFIABLE” |
| “Tất cả tests PASS” | “Focused current tests PASS; broad suites BLOCKED” |
| “Demo sẵn sàng hoàn toàn” | “CONDITIONAL GO pending live acceptance” |

## Slide deck đề xuất (12–14 slides)

1. Bài toán/phạm vi.
2. DeepTutor upstream architecture.
3. Used vs unused comparison.
4. Moodle trust/API/data flow.
5. Immutable publication/provenance.
6. Verified RAG pipeline.
7. Quiz candidate-first + deterministic validation.
8. UI/demo screenshots.
9. Test status matrix.
10. Benchmark sample flow.
11. Paired result + agreement.
12. Contributions by team.
13. Limitations/risks.
14. Conclusion/future work.

## Số liệu nên đưa vào slide

- 6 ACTIVE publications, 88 manifest chunks (snapshot audit).
- 1.269 tests collected; chỉ ghi current PASS counts riêng.
- 130/280, 80 balanced, 69 scored, 32 pairs.
- adjudicated mean 5.420/8; paired delta −1.000/8.
- strict refusal 4/4 vs flexible 0/4, label diagnostic n=4.

## Nguồn cần trích dẫn

DeepTutor repository/revision; Moodle Web Service docs/version; MarkItDown; LlamaIndex; Ollama/nomic; Groq/model docs; evaluation rubric/Cohen's kappa methodology. Source URLs phải được xác minh khi biên soạn luận văn; master audit offline không web-check các citations.

