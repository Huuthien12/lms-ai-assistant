# 04. Moodle download, cache and synchronization truth

## Runtime truth

- Moodle 4.5.15 local, branch 405, MariaDB, prefix `mdl_` [FR-010](12-final-evidence-index.md#fr-010--moodle-version-prefix-và-bảng).
- Three course rows: site course 0 resources, INT1339 15, INT2001 4 [FR-011](12-final-evidence-index.md#fr-011--moodle-inventory-tổng-hợp).
- App uses REST, not direct Moodle DB access. DB table audit was read-only reconciliation only.
- External Services restricted; upload disabled, download enabled where needed [FR-012](12-final-evidence-index.md#fr-012--external-servicesplugins).

## Actual download/sync flow

### Full course sync

`MoodlePublicationAdapter.sync` authorizes course → `scan_course` discovers resources → downloads **all resource bytes** → normalizes all → computes lifecycle signals → publishes changed/new sources → tombstones only after successful complete scan.

### Single document sync

`sync_document` discovers metadata → matches exactly one stable document/resource → downloads selected bytes → normalizes → reauthorizes → publishes/deduplicates.

### Student query

Student query does not download Moodle bytes per question. It reads ACTIVE persisted publication/KB after authorization. Who may trigger sync depends on `SYNC_COURSE_RESOURCE` capability; the expected “student selects file and triggers download” UX is not identical to current teacher/operator-controlled publication flow.

## Cache truth

| Layer | Exists? | What is reused | What is not reused |
|---|---|---|---|
| HTTP/download byte cache | **No evidence / effectively absent in sync path** | none | Moodle bytes are re-downloaded to recompute source hash |
| Normalized Markdown reuse | yes after hash comparison | existing ACTIVE artifact/version | normalization occurs before full-course lifecycle comparison |
| Publication dedup | yes | same source+artifact+normalizer ACTIVE record | cannot avoid download needed to know source hash |
| KB/index reuse | yes | persisted physical KB for deduplicated ACTIVE version | changed bytes create new version/index |
| Retrieval answer cache | no generic cache | none | each query retrieves/provider-calls |
| TTL/LRU/eviction | no | lifecycle-driven only | no expiry/hit-rate policy |

Do not call KB reuse “download cache.” Correct phrase: **“On-demand/manual synchronization with content-addressed publication deduplication and persisted KB reuse; current sync still downloads bytes before deciding reuse.”**

## Three strategies

| Strategy | Cost/consistency | Current choice |
|---|---|---|
| pre-download all | fast queries, high storage/staleness | no automatic global preload; full-course sync is explicit |
| download every query | freshest, slow/expensive | not used for student AI query |
| on-demand sync + reuse | controlled permissions, stable queries, explicit refresh | **current architecture** |

This architecture satisfies the business goal through a more controlled publication gate, even though it differs from literal “student click causes immediate download.” It should not be rewritten solely to match wording; the report must explain actor/timing and demonstrate LMS-09.

## File formats

Moodle can return arbitrary resource bytes. Downloader guards HTML/size and validates `%PDF-` for `.pdf`. `DocumentNormalizer` supports `.pdf`, `.docx`, `.pptx`, `.md`; therefore source-level capability exists beyond PDF. However all audited ACTIVE records use `markitdown-pdf-v1`; non-PDF Moodle→ACTIVE E2E remains NOT VERIFIED. Do not infer production DOCX support from either Moodle download or MarkItDown alone.

## Version/update/delete

- Stable resource/document identity; filename is display only.
- Source hash changes → new document version/physical KB.
- Activation supersedes old version only after new publish succeeds.
- Complete stable scan can issue tombstones; partial scan cannot imply deletion.
- Old physical data may remain for rollback/retention; two non-ACTIVE-referenced dirs must not be deleted without reconciliation.

## Missing measurements

NOT MEASURED: PDF download ms/bytes; MarkItDown ms; index build/reuse ms; first/repeat delta; hit/miss rate; network/token-expiry behavior; safe cache retention/eviction. Required experiment should record phase timings and content hashes without raw document/token.

## Minimum teacher evidence

1. Screenshot/API metadata for INT1339/INT2001 course/resource lists.
2. One PDF size+SHA before/after download.
3. First sync and repeat sync event showing bytes downloaded but publication action `deduplicated` on repeat.
4. One changed-file safe test showing new ACTIVE version and old preserved/superseded.
5. Empty course and unauthorized file outcomes.
6. One read-only non-PDF or explicitly documented blocker.

