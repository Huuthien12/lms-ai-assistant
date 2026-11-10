# Điều tra Quiz E2E: `answer_span_mismatch` và bộ đếm batch

Ngày: 2026-10-27. Điều tra chỉ đọc; không gọi Groq, Moodle, retrieval hoặc benchmark.

## Kết luận

**LIKELY — backend phục vụ hai request E2E chưa nạp bản batch-validation mới.**

Hai request được cung cấp có pattern:

| Correlation | Requested | Validated | Rejected | Structural | Reason |
|---|---:|---:|---:|---|---|
| `d36a0f9d56f1481b966e22cc7acb8757` | 3 | 0 | 1 | partial | `answer_span_mismatch` |
| `535dead4a59041e48fd298053e72dab8` | 2 | 0 | 1 | partial | `answer_span_mismatch` |

`structural_validation=partial` means JSON/schema parsing reached a question and the semantic grounding phase then rejected it. It is **not** a per-question count, and it does not mean only a subset of the returned JSON was structurally malformed.

Current workspace code records every semantic error in `semantic_errors`, continues to later structurally-valid questions, then emits `rejected_count=len(semantic_errors)`. Therefore, if a new-code batch has `validated_count=0` and `structural_validation=partial`, all structurally valid questions were semantic-invalid and `rejected_count` must equal `generated_count` (2 or 3). `0 validated / 1 rejected / partial` matches the prior fail-fast implementation, which stopped at the first semantic failure.

At the time of this check port 8001 is **not listening**, so no running PID/module import path can be identified retrospectively. Current source has `semantic_errors`, `rejected_count=len(semantic_errors)` and the distinct-span prompt instruction. The launcher refuses a new backend when port 8001 is occupied, so it does not intentionally start multiple FastAPI processes; an old process can nevertheless remain until explicitly stopped/restarted.

## Meaning of the counters

- `generated_count`: size of model `questions` list after JSON parsing.
- `validated_count`: questions that passed structural and semantic validation before the final all-or-nothing decision.
- `rejected_count`: semantic grounding failures only.
- `structural_validation=partial`: structural work completed up to a semantic failure; it is a stage outcome, not a batch counter.

The current schema does not expose `structural_rejected_count` or `not_evaluated_count`. Structural validation remains intentionally fail-fast: a malformed question makes output untrustworthy and prevents later per-question semantic classification. Thus `validated + semantic_rejected` is not guaranteed to equal `generated` when structural rejection occurs. No schema change was made because the supplied E2E evidence is sufficient to diagnose stale batch code, not a current count-calculation defect.

## `answer_span_mismatch`

This reason occurs only after a valid `evidence_id`, a matching source, and a valid `answer_span_id` have been selected. The correct option text differs from that selected span beyond NFC/case/whitespace normalization. It can mean unsupported answer text or a Groq paraphrase; it cannot be disambiguated retrospectively because the old request has no private evidence snapshot or option/span diagnostic. It is not an ID mapping failure: that would be `answer_span_not_in_evidence`.

The prior bad-ID recovery does not cover this case by design. The current prompt already directs Groq to copy `answer_span_id` and exact span text, with a distinct span per multi-question output. No validator relaxation or prompt change is justified without an E2E request served by the confirmed current backend.

## Scope

The S03 document is an ACTIVE `INT2001` publication. Chapter mode passes its `document_id` into `VerifiedPublicationService.context`, which filters ACTIVE records before `adapter.retrieve`; verified chunks must match that publication's manifest/version/hash. No stored request snapshot/log exists for either supplied correlation ID, so actual chunk IDs, `evidence_id`, `answer_span_id`, expected text and Groq option text are **UNVERIFIABLE**. There is no evidence of cross-document contamination or retrieval failure.

## Tests and files

No production source was changed in this investigation. Existing offline regression command:

```powershell
& 'lms-dlu-demo\venv\Scripts\python.exe' -m pytest -q tests\ai\test_quiz_semantic_grounding.py -k 'three_evidence_first or batch_semantic or answer_span_first'
```

Result: **6 passed**. It covers two/three semantic-valid questions, valid+invalid, two invalid, ID recovery and exact-span mismatch. The complete router integration suite remains NOT TESTED in this sandbox because its file-backed ledger fixture stalls; this is unrelated to provider/retrieval E2E.

## Minimal next E2E

1. Confirm no old listener: `Get-NetTCPConnection -LocalPort 8001 -State Listen` must return none before restart.
2. Start only `lms-dlu-demo\start_lms.bat`; verify listener PID and command line are the expected `lms-dlu-demo\venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001`.
3. Request exactly two questions for S03 once. Read only safe correlation telemetry: source scope, generated/validated/rejected counts, `evidence_id`, `answer_span_id`, persistence stage and provider/model/latency.
4. Interpret: new-code `0/2 + partial` must report `rejected=2`; `1/2 + partial` must report `rejected=1`; a structural rejection is a distinct stage result. Do not retry automatically.

Status: **CONDITIONAL GO** pending this one post-restart E2E request.
