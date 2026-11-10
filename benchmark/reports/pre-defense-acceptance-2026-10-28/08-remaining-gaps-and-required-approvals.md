# 08. Remaining gaps and required approvals

## Exact blockers before GO

| Priority | Gap | Why it remains | Required next action | Authority |
|---|---|---|---|---|
| P1 | AUTH-01/02 and SEC-01 | current process cannot decrypt A/B/L DPAPI profiles; services 8001/8502 are down | run sanitized `/auth/me`, course-list, backend 403 and A→B clear-session matrix in the provisioning Windows user context | READ-ONLY API; starting app services needs operator approval for runtime state |
| P1 | LMS-01–06 and LMS-10 live rows | depend on AUTH-01 | record only status/course/resource counts and HTTP codes | READ-ONLY |
| P1 | LMS-04 | no current authorized byte download | download one authorized PDF, record byte count and SHA only | READ-ONLY |
| P1 | LMS-07/08 performance/version evidence | sync/update can change lifecycle and data | use a disposable course/resource plus approved backup/rollback and post-cleanup ledger comparison | **REQUIRES APPROVAL** |
| P1 | LMS-09 final context return | manifest is proven, but vector-search result was inconclusive here | rerun a single local retrieval from stable operator shell; compare returned chunk IDs/hashes to ledger without showing text | READ-ONLY local service |
| P1 | RAG-02 / QUIZ-01 / FLASH-01 | require an authenticated running app; Quiz/Flash may write and provider calls cost money | approve bounded one-call-per-feature E2E with isolated/preserved data plan and no automatic retry | **REQUIRES APPROVAL** (cloud/cost and writes) |
| P1 | full offline test result | one symlink test needs Windows link privilege; larger selection did not yield a reliable result | run from a suitable Windows test runner with writable temporary root; do not disable protection assertions | environment action |
| P1 | release lock | dirty tree lacks reproducible release state | classify changes, exclude secrets/runtime, then tag/immutable archive | source-management action |
| P1 | thesis/slide corrections | Word/PPT must use reconciled wording | apply report 02 / reconciliation corrections only after runtime evidence is accepted | document-edit action |

## Safe operator checklist

1. Start FastAPI and Streamlit using the documented local launcher, after confirming it does not perform sync/publication on startup.
2. Run profile tests as the Windows user that provisioned the DPAPI blobs; never move/copy/decrypt blobs manually.
3. Capture a sanitized table: alias, `/auth/me` success, allowed course IDs/shortnames, resource counts, denied-course HTTP status, switch-clear result.
4. Download one authorized resource read-only and record only length, MIME verdict, source hash and elapsed milliseconds.
5. Obtain explicit approval before any sync/update or cloud-backed generation. Use an isolated target, bounded timeout/call count, and verify cleanup and ACTIVE-ledger preservation.
6. Re-run the release snapshot check before editing the Word/PowerPoint artifacts.

## Gate

**CONDITIONAL GO remains.** A change to **GO** requires each P1 row above to be PASS or an explicitly accepted, documented supervisor limitation. No code change is proposed by this report set.
