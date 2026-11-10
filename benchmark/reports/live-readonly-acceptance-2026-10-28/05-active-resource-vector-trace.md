# 05. ACTIVE resource vector trace

Git HEAD: `e14a45a471b317ce998d44a7833982764e7ea353`. This test used only local resources and did not call Groq.

## Prior persisted-chain evidence retained

INT2001 Moodle resource 19 maps to an ACTIVE document version and physical LlamaIndex publication. The prior P1 manifest check confirmed the ledger and engine manifest contain 9 chunks with exactly matching ordered IDs and content hashes. The logical LF-normalized staging artifact hash matches the ledger; raw Windows staging bytes use CRLF.

## Current local vector retrieval

| PRECONDITION | ACTION | EXPECTED | ACTUAL | Status | Evidence |
|---|---|---|---|---|---|
| Ollama 11434 listening; resource 19 ACTIVE; local engine available | one `full_source_worker.py search` invocation against the known physical publication, metadata-only, bounded to 20 seconds | returned chunks whose IDs/hashes can be compared with ACTIVE manifest | process exceeded 20 seconds and was terminated as `TimeoutExpired`; no retry; no chunk text/prompt persisted | **BLOCKED** | `deeptutor_integration/full_source_worker.py`; P1 report 05 |

This is an execution-time timeout, not proof of retrieval corruption. The manifest chain remains PASS; the live vector-return portion remains unverified until a single bounded retry can run in a stable local runtime.
