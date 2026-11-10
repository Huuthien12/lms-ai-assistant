# 07. Offline tests and release readiness

## Tests run in an isolated temporary root

| Command scope | Result | Status | Notes |
|---|---:|---|---|
| `test_demo_quick_login`, `test_moodle_trust`, `test_document_normalizer`, `test_verified_publication` excluding junction test | 51 passed, 1 deselected, 3 subtests passed | PASS | mocks/fixtures; no Moodle/Groq calls; dedicated basetemp removed |
| same group including `test_symlink_staging_parent_escape_is_rejected` | 46 passed, then one setup/environment failure | BLOCKED | Windows refused symlink and fallback junction creation: `WinError 1314`; not an application assertion failure |
| `benchmark/validate_benchmark_30_v2.py` | 30 questions, 30 historical artifacts verified, 0 providers called | PASS | data-integrity validation only |
| authorization/quiz additional selection | no reliable completion result in this desktop shell | BLOCKED | do not infer a pass from collection/source |

## Release readiness

| Gate | Actual | Status |
|---|---|---|
| Official benchmark/artifacts | untouched in this pass | PASS |
| Source and runtime changes for P1 | none made | PASS |
| Services needed for demo | Moodle/Ollama up; FastAPI/Streamlit down | BLOCKED |
| Git release state | detached/known HEAD but dirty working tree | BLOCKED |
| Secrets and runtime data | not printed; protected DPAPI storage observed | PASS for this pass |
| Reproducible release manifest/tag | not created | BLOCKED |

## Required release conclusion

Do not call the repository release-ready until the team classifies the dirty tree, creates a clean immutable commit/tag or archive, records runtime/dependency/config metadata without secrets, and repeats the live acceptance rows that are currently blocked. No benchmark rerun is needed for this.
