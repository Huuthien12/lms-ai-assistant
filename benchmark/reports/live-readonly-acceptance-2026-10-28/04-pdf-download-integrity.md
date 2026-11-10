# 04. PDF download integrity

Git HEAD: `e14a45a471b317ce998d44a7833982764e7ea353`. No PDF bytes were downloaded or persisted in this acceptance run.

| Testcase | PRECONDITION | ACTION | EXPECTED | ACTUAL | Status | Evidence |
|---|---|---|---|---|---|---|
| LMS-04 | Moodle 8088 and authorized demo profile | application download of one authorized PDF | byte count, MIME/header verdict, SHA-256 and elapsed time | Moodle unavailable; action not attempted | **BLOCKED** | `deeptutor_integration/moodle_trust.py` download guard |

The existing ledger contains historical source and artifact hashes, but it is not a current end-to-end download proof. When Moodle returns, capture only size, MIME verdict, SHA-256 and elapsed time; do not retain the PDF, signed URL, or token in this report.
