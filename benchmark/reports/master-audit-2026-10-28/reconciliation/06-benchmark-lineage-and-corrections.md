# 06. Benchmark lineage and corrections

## Correct lineage

```text
official-verified-28-r1 planned matrix: 280 calls
  └─ actually recorded: 130 records (111 success, 19 error)
      ├─ early/technical 40-record view: q01–02 per course (33 success, 7 error, 16 pairs)
      │    └─ all 40 records are contained in the balanced 80 below
      └─ balanced analysis subset: q01–04 per course × 5 models × 2 conditions
           = 80 records (69 success, 11 error)
           └─ semantic reviewed successful records: 69
                └─ matched success-success: 32 pairs
                     └─ adjudicated mean paired RAG−No-RAG = −1.000/8
```

The 80 set is **not an independent pilot**. It is a deterministic narrowed subset of `official-verified-28-r1` [FR-040/041](12-final-evidence-index.md#fr-040--official-run-và-balanced-subset).

## Run table

| Run/artifact | Records | Conditions/models | Evaluated subset | Pairs/metric | Correct label |
|---|---:|---|---|---|---|
| `official-verified-28-r1` | 130/280 planned | RAG/No-RAG, five targets | stopped official run | 111 success/19 error | partial official run |
| technical summary of same run | 40 | q01–02/course, both conditions, five models | first/early slice | 16 pairs; historical AI-only Δ −2.1875/8 | 40-record official slice, not separate study |
| narrowed official subset | 80 | q01–04/course, both, five models | balanced deterministic subset | 69 success, 32 pairs | primary balanced official subset |
| final AI-assisted evaluation | 69 responses | successful records from the 80 | criterion review + adjudication | mean final 5.420/8; paired Δ −1.000/8 | final quality analysis of narrowed official subset |
| strictness ablation diagnostic | 8 responses/4 pairs | strict/flexible, same evidence per pair | two questions/two models | refusal diagnostic | separate diagnostic run |
| `pilot-studentb-both-r1` | 16 | target tuples overlap official | separate run ID/artifacts | no merge | independent pilot artifact |
| other `pilot-*` runs | 1–20 each | smoke/config/provider subsets | separate run IDs | no merge | pilots/smokes |

## Record identity and overlap

Official schema has no `record_id` field. Reconciliation used `(run_id, course/question, condition, provider, model)` plus exact JSON line hash when checking identity.

- Balanced subset: 80 unique target tuples.
- Technical 40: 40/40 targets included in balanced 80 and same run.
- Pilot target-space overlap exists (for example `pilot-studentb-both-r1` 16 targets), but exact JSON line hash overlap between all pilot records and official records is zero.
- Therefore target overlap does not permit copying scores/responses across runs.

## Subset selection

`build_official_subset_scoring.py` selects question IDs `int1339-v2-01..04` and `int2001-v2-01..04` from the official run, both conditions, all targets. It verifies exactly 80 unique targets. Selection is ordered/intentional, not random; external validity is limited.

## Metrics safe to report

- Official availability: 130 recorded, 111 success, 19 errors.
- Narrowed quality analysis: 80 records; 69 responses reviewed; 32 matched pairs; −1.000/8.
- Reviewer agreement/kappa and adjudicated mean, clearly labeled AI-assisted/procedural.
- 40-record slice can be presented as historical intermediate analysis, but not compared as an independent sample or averaged with the 80.
- Provider errors are availability outcomes, not zero correctness.

## Metrics not safe to claim

- Completed 280-call benchmark.
- Random/general population effect of RAG.
- Causal effect of retrieval alone: prompt strictness/evidence coverage are confounded.
- Official groundedness/citation correctness: selected evidence was not retained.
- Two independent human evaluators.
- Stable demo latency or model ranking from heterogeneous providers/environments.

## Required corrections

- Word pages 42–45: replace “Pilot 80” with “balanced subset of the stopped official run”; remove language saying the 40 and 80 are separate studies.
- Slides 20–21: same rename; show nested flow instead of side-by-side bars suggesting independence.
- Slide 27/29: replace “pilot AI-assisted” timeline wording with “narrowed official subset evaluation.”
- Keep strictness ablation separate and label n=4 pairs.

