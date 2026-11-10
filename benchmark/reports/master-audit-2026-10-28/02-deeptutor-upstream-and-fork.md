# 02. DeepTutor upstream, fork và phần dùng trong đồ án

## DeepTutor trong revision này

Source submodule mô tả một framework **agent-native** có orchestrator/agent loop, tool/capability registry, static knowledge grounding, dynamic personal memory, workspace, CLI/API/SDK và nhiều backend RAG. Đây là năng lực của framework/fork tại gitlink `a6731a4...`, không đồng nghĩa demo dùng tất cả [E-003](15-evidence-index.md#e-003--deeptutor-gitlink-và-hướng-dẫn-kiến-trúc).

```mermaid
flowchart LR
  UI[CLI / API / frontend] --> O[Chat orchestrator / agent loop]
  O --> T[Tools & capabilities]
  O --> K[Static Knowledge Grounding]
  O --> M[Dynamic Personal Memory]
  K --> R[LlamaIndex / LightRAG / GraphRAG / PageIndex]
  O --> P[LLM / search / media providers]
```

Các tính năng TutorBot/Chat/Deep Solve/Quiz và provider abstractions có trong source upstream/fork. Audit không chạy full runtime nên trạng thái của từng upstream feature là SOURCE PRESENT, không phải demo VERIFIED PASS.

## Phần đồ án thực sự sử dụng

```mermaid
flowchart LR
  MD[Verified Markdown version] --> A[DeepTutorFullSourceAdapter]
  A --> CLI[DeepTutor CLI create KB]
  CLI --> IDX[Persisted LlamaIndex KB]
  Q[Course-scoped question] --> W[full_source_worker]
  W --> V[Vector retriever top_k=5]
  IDX --> V
  V --> H[Manifest/hash verification]
  H --> C[Verified context]
```

Demo tái sử dụng:

- CLI/knowledge-base creation và persisted LlamaIndex/docstore.
- KB directories và settings/model catalog.
- Node retrieval/metadata qua worker chạy trong DeepTutor environment.

Demo **không** dùng trong active request path:

- Native ChatOrchestrator/agent loop/tool calling.
- Dynamic Personal Memory.
- Native hybrid query orchestration, reranker, graph RAG hoặc Deep Solve.
- Upstream frontend/API làm giao diện demo.

Đây là “DeepTutor-backed verified vector RAG integration”, không phải full native DeepTutor agent pipeline [E-015](15-evidence-index.md#e-015--deeptutor-kb-adapter-và-retrieval).

## Cấu hình thực tế

| Thuộc tính | Config | Behavior active |
|---|---:|---|
| Retrieval profile | `hybrid` | Worker gọi vector retriever trực tiếp |
| top_k | 5 | `similarity_top_k=5` |
| chunk size/overlap | 512 / 50 | Dùng khi xây KB theo settings |
| Embedding | `nomic-embed-text:latest` | Ollama endpoint |
| Dimension | 768 | model catalog |
| App context | budget 32.000 chars | verified whole chunks; chat thường giới hạn subset |

Do config nói hybrid nhưng worker active là vector-only, luận văn phải tách “capability/config của framework” khỏi “runtime integration behavior” [E-016](15-evidence-index.md#e-016--cấu-hình-kbembedding).

## Search request path

1. Backend reauthorize course/document.
2. Ledger lấy ACTIVE publication đúng course/version.
3. Adapter gọi worker với physical KB bất biến.
4. Worker load persisted index và retrieve top 5.
5. Backend đối chiếu source_ref/chunk/content hash/manifest.
6. `build_context` sắp xếp, áp character budget, phát receipt.
7. Trước provider/persistence, receipt/context được revalidate.

## Upstream – fork – nhóm

| Lớp | Nguồn | Đóng góp nhóm | Cách nói khi bảo vệ |
|---|---|---|---|
| Moodle/DeepTutor/MarkItDown/LlamaIndex/Groq | Third-party | Cài đặt/cấu hình/tích hợp | Không nhận là code tự viết |
| DeepTutor fork | Gitlink riêng | Có commit/fork history nhưng dirty state UNKNOWN | Nêu revision, patch có bằng chứng |
| Verified publication/trust/provenance | Repo root | Nhóm thiết kế/triển khai | Đóng góp kỹ thuật chính |
| FastAPI/Streamlit learning workflows | Repo root | Nhóm xây | Demo application |
| Benchmark/evaluation harness | Repo root | Nhóm xây/tùy biến | Research contribution, reduced scope |

## Ưu điểm và giới hạn

**Ưu điểm:** reuse ecosystem KB; immutable per-version KB; manifest verification; tách retrieval process; embedding local.  
**Giới hạn:** vector-only active path; KB-per-version tạo storage/orphan; no native agent/personalization; index build/runtime exact resource telemetry chưa đo; framework submodule state chưa tái lập đầy đủ.

## Findings

| ID | Gap | Verification | Priority | Acceptance |
|---|---|---|---|---|
| DT-01 | Báo cáo dễ gọi nhầm full DeepTutor agent | CONFIRMED risk | P1 | sơ đồ nêu rõ subset used/unused |
| DT-02 | Config hybrid ≠ worker vector-only | CONFIRMED | P1 | document exact runtime path |
| DT-03 | Submodule provenance chưa hoàn chỉnh | BLOCKED | P1 | record commit + patch/dirty status từ host |
| DT-04 | KB orphan/lifecycle cleanup | CONFIRMED | P2 | dry-run inventory, retention/rollback policy |
| DT-05 | Native agent/memory không dùng | NOT IMPLEMENTED in demo | P2 | không cần xây trước bảo vệ; nêu future work |

