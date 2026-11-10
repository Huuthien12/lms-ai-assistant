# Final acceptance decision

| Acceptance area | Decision | Evidence / condition |
| --- | --- | --- |
| P4–P8 merged baseline | VERIFIED | `origin/project-main` merge `6b3b7eb5`; P8 ancestry verified |
| Automated regression | PASS | Fresh 279 + 437 tests, zero failures/errors/skips |
| Security audit | PASS (automated/source scope) | Fresh negative/security tests; clean-database defect fixed; final staged scan pending publication |
| Windows launcher | PARTIAL | Static/automated policy tests pass; direct isolated startup used because launcher enforces protected DB |
| SQL environment | PASS (isolated schema scope) | Approved isolated DB created, initialized, restarted, verified zero-row, then safely dropped |
| Moodle integration | PENDING APPROVAL | Loopback login page healthy, but configured credentials lack site-info administration access |
| Real AI provider | PARTIAL | One approved synthetic `qwen2.5:3b` request returned `OK`; no grounded workflow request possible |
| Live browser UI | PENDING APPROVAL | Streamlit health/restart pass; browser target could not be safely isolated from user interaction |
| End-to-end learning flow | PARTIAL | Fixture-backed vertical workflow and live isolated startup pass; Moodle workflow not executable |
| Persistence and restart | PARTIAL | Real application restart and zero-row schema persistence pass; no learner evidence authorized |
| Demo readiness | READY | Safe operator procedure and automated evidence complete |
| Final live acceptance | PENDING APPROVAL | Mandatory real-environment stages remain unexecuted |
| Production deployment | NOT REQUESTED | Separate explicit approval required |

**Decision: CONDITIONAL GO for an operator-reviewed isolated demo; NO-GO for production deployment and FINAL LIVE ACCEPTANCE: PASS.** The remaining blocker is Moodle administration/user service authorization, required to create the approved synthetic accounts/course/documents and complete the real learning journey without bypassing normal access control.

## Superseding decision — resumed approved run

**FINAL LIVE ACCEPTANCE: PARTIAL.** The new live evidence passes real Student/Lecturer Moodle authentication and course permissions, source synchronization/ACTIVE publication, cited Tutor response, student-vs-lecturer denial, isolated SQL startup, and restart persistence. The mandatory Quiz-dependent chain is not accepted: one request timed out and one was safely rejected for invalid grounding, leaving no partial data. Browser/logout acceptance is pending because separate browser automation is unavailable. Production deployment remains **NO-GO**.

Cleanup is complete and verified. No source release, merge, deployment, or publication action was taken from this partial live-acceptance result.

## Final superseding decision — 2026-11-01

**FINAL LIVE ACCEPTANCE: PARTIAL / NO-GO for production.** The actual isolated browser workflow now passes authentication, course/document visibility, cited Tutor output, public-safe Quiz failure display, empty Flashcard/Progress states, and logout. The two-model, bounded-requests Quiz generation path still cannot produce a semantically valid evidence-first question; the server correctly persisted nothing. Therefore the mandatory Quiz → grading → explanation → wrong-answer Flashcards → ratings → mastery → recommendation chain was not executed and cannot be accepted. Cleanup was rechecked and completed: named database removed, ports released, and only acceptance-created runtime/browser/upload paths removed.
