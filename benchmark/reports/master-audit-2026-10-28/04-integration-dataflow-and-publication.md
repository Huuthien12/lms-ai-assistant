# 04. Integration dataflow và publication

## End-to-end dataflow

```mermaid
flowchart LR
  A[Moodle REST resource] --> B[Authorized bytes]
  B --> C[DocumentNormalizer / MarkItDown]
  C --> D[Versioned Markdown + SHA-256]
  D --> E[PENDING ledger]
  E --> F[DeepTutor CLI creates physical KB]
  F --> G[Chunk manifest]
  G --> H[ACTIVE publication]
  H --> I[Vector retrieve top 5]
  I --> J[Manifest/hash/scope verification]
  J --> K[Verified context receipt]
  K --> L[LLM]
  L --> M[Guarded UI/persistence]
```

## Lớp xử lý

| Lớp | Input → processing → output | Storage | Failure/rollback | Test/evidence |
|---|---|---|---|---|
| Moodle trust | personal token + resource → authorized `SourceDocument` | none | reject auth/origin/MIME/size | [E-010](15-evidence-index.md#e-010--personal-token-trust-boundary) |
| Normalizer | PDF bytes → MarkItDown Markdown + source/artifact hashes | versioned `.md` | fail before KB publish | [E-012](15-evidence-index.md#e-012--normalization-thực-tế) |
| Ledger | canonical course/document/version → PENDING/ACTIVE/FAILED | JSON + lock | old ACTIVE retained on failure | [E-013](15-evidence-index.md#e-013--publication-lifecycleprovenance) |
| DeepTutor adapter | immutable Markdown → physical `vl-*` KB + manifest | KB/index files | failed physical KB may remain orphan | [E-014](15-evidence-index.md#e-014--runtime-publication-inventory) |
| Retrieval | question + physical KB → top-5 nodes | read-only index | timeout/invalid node rejects | [E-015](15-evidence-index.md#e-015--deeptutor-kb-adapter-và-retrieval) |
| Verification | nodes → ordered verified chunks | in-memory receipt | source/version/hash mismatch rejects | source path above |
| Context | verified chunks → 32k-char bounded context | ephemeral | insufficient evidence handled by feature | `verified_context.py:87` |

## MarkItDown và parser provenance

MarkItDown không chỉ được cài: `DocumentNormalizer` gọi parser PDF và ledger của cả 6 ACTIVE publications ghi `markitdown-pdf-v1` [E-012](15-evidence-index.md#e-012--normalization-thực-tế). Audit không đối chiếu raw PDF/text vì ràng buộc tối thiểu dữ liệu; các báo cáo Quiz trước xác định lỗi `answer_not_unique/empty_cloze` chủ yếu ở generation/option assembly/validation, không đủ bằng chứng quy cho MarkItDown.

## Version, provenance và isolation

Các invariant chính:

- canonical course scope + Moodle namespace + document ID;
- source bytes SHA-256, normalized artifact SHA-256, normalizer fingerprint;
- immutable document version/physical KB;
- ordered chunk source_ref/content hash/index version;
- issued receipt revalidated trước provider/persistence;
- only ACTIVE publication tham gia retrieval;
- optional chapter/document filter được áp dụng trước context.

Nhờ vậy hệ thống chứng minh “đúng course/document/version” bằng chuỗi định danh/hash, không chỉ filename/citation text.

## Lifecycle

```mermaid
stateDiagram-v2
  [*] --> PENDING
  PENDING --> ACTIVE: KB + manifest verified
  PENDING --> FAILED: normalize/index/activate failure
  ACTIVE --> SUPERSEDED: replacement activated
  ACTIVE --> DELETED: authorized delete
  SUPERSEDED --> [*]
  FAILED --> [*]
```

Atomic replacement giữ old ACTIVE nếu publish mới fail. Tuy nhiên adapter publish thành công rồi ledger activation fail có thể để physical KB orphan; metadata hiện có 8 KB dirs nhưng 6 ACTIVE [E-014](15-evidence-index.md#e-014--runtime-publication-inventory).

## Cache/dedup/index reuse

Không có answer cache hoặc retrieval result cache. Reuse nằm ở content-addressed publication và persisted KB. Đây đáp ứng yêu cầu “không tải/index lại khi tài liệu không đổi” bằng kiến trúc version/dedup, dù không mang tên cache TTL.

## Concurrency/race

- Ledger dùng OS lock + atomic file replacement.
- Context giữ lock trong critical path đủ để tránh retirement khi đang dùng, nhưng có thể kéo dài contention qua provider call.
- SQL repository có transaction/owner checks; flashcard concurrent duplicate race là known shortcut.
- Publication cleanup không được làm thủ công vì có rollback/provenance coupling.

## Findings

| ID | Gap | Status | Priority | Acceptance |
|---|---|---|---|---|
| INT-01 | physical KB orphan after partial failure | CONFIRMED metadata | P2 | dry-run reconciler, quarantine/retention, tests |
| INT-02 | lock scope có thể bao provider latency | LIKELY from source | P2 | measure contention; redesign only if proven |
| INT-03 | PDF→text fidelity chưa được sample-audit trong master run | UNKNOWN | P1 report evidence | private sampled comparison, no re-index |
| INT-04 | auto Moodle change propagation absent | CONFIRMED | P2 | document manual/on-demand semantics |
| INT-05 | version/provenance chain | IMPLEMENTED | — | preserve; do not simplify for demo |

