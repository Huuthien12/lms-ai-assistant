# 11. Final prioritized acceptance plan

## Priority conclusion

No P0 software/security blocker is currently proven. P1 items are needed before meeting the supervisor/defense because they close evidence, documentation and release gaps. P2 items improve production quality but are not required to demonstrate the thesis scope.

## P0

None confirmed. If live testing reveals cross-course data exposure, token leakage or inability to start the core path, that finding is promoted to P0 immediately.

## P1 acceptance plan

| ID | Gap type | Owner | Code change? | Required action | Acceptance criteria |
|---|---|---|---|---|---|
| P1-01 | documentation error | team | no | correct LMS mapping and A–E matrix | Word/slide match report 02 exactly |
| P1-02 | benchmark labeling | Quân/coordinator | no | replace Pilot 80 and independent-40 narrative | lineage shows 280→130→80→69→32; 40 nested |
| P1-03 | runtime config text | Thiện | no | update embedding/chunk/top_k/vector-only claims | config paths/revision cited; no unproven hybrid/FAISS |
| P1-04 | E2E evidence | Quân/team | no unless bug found | archive raw log if recoverable; otherwise preserve historical label | six IDs/times labeled source class; no stable-rate claim |
| P1-05 | Moodle acceptance | Thọ | no unless bug found | run LMS-01…10 bounded evidence matrix | PASS/FAIL/NOT VERIFIED with sanitized artifacts |
| P1-06 | role/security acceptance | Thọ/Thiện | no unless bug found | Student A/B/Teacher L `/auth/me`, allow-list, 403, switch clear | backend authorization proven, no secrets |
| P1-07 | cache/performance truth | Thiện | no | measure first/repeat sync phase timings | download/normalize/index/reuse actions and bytes recorded; no fake hit |
| P1-08 | feature acceptance | Quân | no unless bug found | one Tutor, Quiz 2 questions, Flashcard per scoped course | safe response/source, persistence/review; failures retained |
| P1-09 | current tests | all | environment config only | full offline run with writable temp and bounded timeout | machine-readable report; every failure triaged |
| P1-10 | release reproducibility | Thiện | source management | classify dirty files; lock root/submodule/dependency/config manifest | clean release commit/tag or immutable archive; no secrets/runtime data |
| P1-11 | thesis form | coordinator | Word edit later | actual TOC/lists/numbering/citations/screenshots | school formatting checklist PASS |
| P1-12 | contribution evidence | all | no | sign alias/commit/test/AI-assisted work matrix | each member demonstrates one path/test/bug |

## Safe LMS evidence sequence

1. Read-only API connection and course list.
2. INT1339 and INT2001 resource lists; empty site course display if UI supports it.
3. Download one authorized PDF and record size/SHA; attempt one unauthorized document.
4. First single-document sync, repeat sync, then safe controlled changed-version test with backup/rollback.
5. Trace selected file to physical KB and verified context.
6. Switch A→B and account A→B; verify old state cleared and scope isolated.
7. Optional non-PDF test only in disposable course/resource; otherwise record NOT VERIFIED.

Do not alter ACTIVE demo data without a recoverable test plan. Do not delete physical KB directories.

## P2 backlog

| Item | Why not P1/P0 |
|---|---|
| HTTP byte cache/TTL/LRU | current architecture works; teacher asks measurement/design, not necessarily implementation |
| scheduled sync/webhook | current manual/on-demand model is defensible |
| native hybrid/agent/memory | outside implemented demo scope |
| KB reconciliation/cleanup tool | useful, but unsafe to rush before defense |
| lock contention optimization | measure first |
| Flashcard concurrency uniqueness | fix if reproduced under accepted workload |
| larger/human benchmark | research extension, not artifact repair |

## Defense gate

Move **CONDITIONAL GO → GO** when P1-01 through P1-12 are either PASS or explicitly accepted by the supervisor as documented limitations. A failed P1 test does not get relabeled as documentation-only; triage and fix the proven root cause.

