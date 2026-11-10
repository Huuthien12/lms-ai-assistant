# Publication and retrieval compatibility

Verified documents are listed through `GET /learning/courses/{course}/documents` (`verified_learning_router.py:237-241`). Resource discovery/sync and delete are separate, capability-controlled routes (`:243-257`). The UI identifies ACTIVE status from backend publications (`verified_learning_ui.py:229-257`), rather than selecting a physical KB.

Tutor, Quiz and Flashcard routes all call `access.scope` and derive verified learning context through `publications` (`verified_learning_router.py:259-262`, `275-315`, `381-417`). Generation validates context again before persistence (`:187-206`). Review reauthorizes and revalidates the ACTIVE publication before explanation (`:334-379`). Thus an old visual shell can be reused only if its controls delegate to these routes unchanged.

Historical evidence: `live-readonly-acceptance-2026-10-28/05-active-resource-vector-trace.md` records INT2001 resource 19 as ACTIVE with a matching nine-chunk ordered manifest/hash check, but a bounded local vector search timed out. It is not a current retrieval PASS. Sync/re-index, provider calls, and live retrieval were not run in this audit.

Required invariants: backend-owned course-to-KB mapping; document/version/source hashes; ACTIVE ledger selection; physical publication reference; verified chunk/manifest validation; backend authorization before retrieval; citations from verified context. A UI must never submit or select a physical KB as authority.
