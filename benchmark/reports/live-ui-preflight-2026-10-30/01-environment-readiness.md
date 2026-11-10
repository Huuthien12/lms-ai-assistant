# Environment readiness assessment

## Decision

**BLOCKED — operator preparation and explicit approval required before any service starts.**

## Current read-only observations

- No listener was found on local ports 8001 (FastAPI), 8502 (Streamlit), 8088 (Moodle), or 11434 (Ollama).
- Docker Desktop's Linux engine is unavailable, so the Moodle compose environment is not running.
- `docker/moodle/compose.yml` exists, but its required repository-root `.moodle.env` is absent.
- No local DPAPI demo-account directory or `student-a`, `student-b`, or `teacher-l` secret blobs exists under the current Windows user's LocalAppData profile.
- The environment has Moodle/provider variables present, but their values were deliberately not read or displayed. Their target cannot be assumed non-production.
- The offline gate `local-run-20261030-100136-5428beb8` is complete: five individual cases and the 16-test UI module passed with JUnit `failures=0`, `errors=0`, and `skipped=0`.

## Required operator-provided isolation

1. A disposable Moodle + MariaDB environment from a dedicated non-production `.moodle.env`.
2. A separate, disposable SQL Server database for LMS learning artifacts; FastAPI startup runs DDL.
3. Non-production Moodle tokens for at least two students with different allowed courses and, only if authorization UI is in scope, one designated teacher/sync-capable account.
4. Confirmed non-production course IDs and one course with no accessible resources/publications for the empty-state check.
5. Written approval for service startup and a statement that no sync, delete, Tutor, Quiz, or Flashcard action is permitted during visual verification.

Offline aliases `student-a`, `student-b`, and `teacher-l` are only optional DPAPI-backed demo account names. The test fixture's `INT1339` and `OTHER` are not evidence of live course identities and must not be used until the operator confirms the isolated Moodle mapping.
