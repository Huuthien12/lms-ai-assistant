# 05. Resource to verified-context trace

## Selected read-only trace

The trace used the existing ACTIVE INT2001 record for Moodle resource **19**. It did not download Moodle content, create a publication, mutate a KB, call a cloud provider, or display document/chunk text.

| Link | Actual verification | Status | Evidence path |
|---|---|---|---|
| Moodle identity | stable ledger document identity has Moodle course 3/resource 19 and namespace `http://127.0.0.1:8088` | metadata verified | `.deeptutor-runtime/moodle-ingestion-ledger-v2.json` |
| Normalized artifact | staged file exists; raw bytes are CRLF on Windows, while LF-normalized content matches ledger `artifact_sha256` | PASS 6/6 ACTIVE records | same ledger + `.deeptutor-runtime/documents/` |
| Immutable publication | selected document version `fc11f7231ffe416daa8d157e4a9a31ec`, physical ref `vl-fc11f7231ffe416daa8d157e4a9a31ec`, index version `version-1` | PASS | same ledger |
| Manifest | `full_source_worker manifest` opened the persisted LlamaIndex publication; provider `llamaindex`, 9 chunks | PASS | `deeptutor_integration/full_source_worker.py` |
| Provenance | engine manifest and ledger both have 9 chunks; ordered chunk IDs and SHA-256 content hashes match exactly | PASS | current read-only manifest comparison |
| Verified query context | bounded local vector-search attempt produced no observable result in the execution shell | **BLOCKED** | `VerifiedPublicationService.context`; no inference from manifest alone |

## Hash note

The initial byte-for-byte comparison looked mismatched because Python writes `\n` as CRLF in the Windows staging file. All six ACTIVE records match once the staged text is normalized back to LF, the exact representation used when `artifact_sha256` is calculated. This is a representation difference, not evidence of document drift. The engine-manifest comparison independently confirms the selected version's chunk sequence and hashes.

## What this proves and does not prove

It proves that a persisted ACTIVE publication metadata record, staged normalized artifact, physical KB reference and engine manifest form a consistent chain for the selected resource. It does **not** prove current Moodle download authorization or an end-user Tutor response; those require AUTH-01 and the still-blocked local retrieval/UI acceptance steps.
