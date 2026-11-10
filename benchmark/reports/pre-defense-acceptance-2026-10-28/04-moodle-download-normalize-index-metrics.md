# 04. Moodle download, normalize and index metrics

## Measured in this pass

| Metric | Actual | Status | Evidence path |
|---|---:|---|---|
| Moodle courses/resources | 3 course rows; 19 resources | prior direct runtime, retained | reconciliation FR-011 |
| ACTIVE publications / manifest entries | 6 / 88 | metadata calculation | reconciliation FR-022 |
| Selected resource 19 manifest chunks | 9 ledger / 9 engine | current read-only check | [05-resource-to-verified-context-trace.md](05-resource-to-verified-context-trace.md) |
| Engine manifest operation | completed in about 9 seconds including process startup | informational, not end-user latency | current command evidence in report 05 |
| Cloud requests | 0 | PASS | execution summary |

## Not measured

| Required phase metric | Status | Why |
|---|---|---|
| Moodle API / authorized PDF download duration and bytes | BLOCKED | active DPAPI profiles unavailable in this process |
| normalization duration | NOT MEASURED | would require a controlled sync or instrumentation; neither was added |
| first/repeat index and dedup duration | REQUIRES APPROVAL | sync writes lifecycle data and can touch demo publications |
| full verified vector-search duration | INCONCLUSIVE | one bounded local search invocation did not return an observable result in this shell; no error payload was retained |
| Tutor/Quiz/Flash generation duration | NOT RUN | requires a cloud call and, for learning features, writes/persistence |

## Cache truth

The implementation downloads source bytes on each sync. It has no HTTP byte cache, TTL or LRU. Any repeat benefit is publication/artifact/index reuse after hashing, not a claimed download-cache hit. Do not present a cache-hit percentage before an approved first/repeat measurement.

## Safe measurement plan (no implementation change made)

Use a disposable course/resource or an approved copy, capture only operation labels, milliseconds, byte count and SHA prefixes, then remove only the isolated test record after verifying the original ACTIVE ledger state is unchanged. The required phases are `download`, `normalize`, `publish/deduplicated`, and `manifest/context`; never record tokens, URLs with tokens, text or prompts.
