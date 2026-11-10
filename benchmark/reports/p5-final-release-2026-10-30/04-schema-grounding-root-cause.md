# P5 schema and grounding root-cause — 2026-10-30

## Scope and evidence

This investigation covers only the three focused failures in
`tests/test_verified_learning_integration.py`. The prior focused JUnit,
`regression/focused-three-fix.junit.xml`, records two `502 / INVALID_QUIZ_SCHEMA`
responses and one `422 / QUIZ_GROUNDING_FAILED` response. No production source,
provider configuration, database, or authorization code was changed.

## Exact causes

| Focused test | Observed public result | Exact internal contract failure | Evidence |
|---|---:|---|---|
| `test_three_question_review_is_mapped_by_question_id` | 502 `INVALID_QUIZ_SCHEMA` | `category=duplicate`, `field=question` | The deterministic fake generated three identical normalized question strings. `QuizService.validate_and_parse_quiz` rejects a duplicate before semantic validation. |
| `test_review_can_request_only_unavailable_question_without_reordering` | 502 `INVALID_QUIZ_SCHEMA` | `category=duplicate`, `field=question` | Same count=3 fake and same structural guard. |
| `test_learning_update_delete_never_sends_old_context_to_provider[quizzes]` | 422 `QUIZ_GROUNDING_FAILED` | `grounding_failure_reason=answer_not_unique` | The synthetic replacement text repeated `NEW_VERSION_ONLY` forty times. Its selected answer span therefore occurred more than once in the selected evidence; the evidence-first validator correctly failed closed. |

The router maps an `INVALID_QUIZ_SCHEMA` structural `ValueError` to 502 and a
semantic rejection such as `answer_not_unique` to 422 `QUIZ_GROUNDING_FAILED`.
The public error response does not reveal evidence text, answer spans, or
answer keys.

## Provider-to-persistence path

1. The fake provider returns JSON containing `questions`.
2. `QuizService.validate_and_parse_quiz` first validates JSON shape, unique
   question text, four A–D options, option IDs, and the answer-key reference.
3. With evidence-first inputs it validates the question's `evidence_id`,
   `answer_span_id`, exact candidate binding, exact correct-option text, and
   unique answer occurrence in the selected evidence.
4. Only a fully validated result reaches the repository persistence path.

Thus neither failed response persisted an artifact, attempt, or answer.

## Passing-versus-failing fixture comparison

The established passing validator fixture,
`test_three_evidence_first_questions_are_accepted_only_with_matching_spans` in
`tests/ai/test_quiz_semantic_grounding.py`, has this relevant shape:

| Field / property | Passing validator fixture | Old focused fake | Corrected focused fake |
|---|---|---|---|
| Question text | Unique per item | Same natural Vietnamese sentence for every item | Natural Vietnamese sentence with a one-based item suffix |
| Question count | Three | Three | Three |
| Options | Exactly A–D, distinct | Exactly A–D, distinct | Unchanged |
| Correct option | Exact selected span | Exact prompt candidate | Unchanged |
| Evidence/span IDs | Bound to each item | Bound to each prompt candidate | Unchanged |
| Answer occurrence in selected evidence | Exactly once | Initial source is valid; replacement source repeated its candidate 40 times | Replacement source has a single occurrence |

The fake receives `quiz_candidates` from the real production prompt at request
time. Consequently its IDs and correct option continue to be bound to the
current publication, rather than a hard-coded or retired document value.

## Minimal fix

Changed only `tests/test_verified_learning_integration.py` in this corrective
slice:

- The fake provider now makes each count=3 question text unique with its
  existing loop index. This preserves its question-ID/review-order objectives
  while satisfying the structural uniqueness rule.
- The updated-document test now publishes one safe synthetic sentence in which
  `NEW_VERSION_ONLY` appears once. It still proves that the provider prompt
  contains the new marker and excludes the retired marker.

The existing assertions that responses are successful before accessing
`quiz_id`, that the batch contains exactly three questions, and that the
provider prompt does not contain old context remain in place.

## Static validation

| Check | Result |
|---|---|
| Exact three-item fake payload through `validate_and_parse_quiz` | PASS: 3 validated questions |
| Exact replacement-document fake payload through `validate_and_parse_quiz` | PASS: 1 validated question |
| Python syntax for changed test file | PASS |
| Scoped `git diff --check` | PASS |

The static probes used only synthetic fixture strings and emitted counts and
sanitized validation reasons; no credential or document content was read.

## Focused JUnit result

`focused-three-schema-grounding.junit.xml` was reserved as a new filename.
The restricted Codex executor stopped the pytest subprocess after 30 seconds
without an exit code or creating that JUnit file. It is therefore **NOT RUN / NOT
PASS**, not a passing result. Run the following from unrestricted Windows
PowerShell at `D:\DeepTuTor-verified`:

```powershell
$report = Resolve-Path .\benchmark\reports\p5-final-release-2026-10-30\regression
$temp = Join-Path $report 'pytest-temp-schema-grounding-windows'
New-Item -ItemType Directory -Force -Path $temp | Out-Null
$env:TEMP = $temp
$env:TMP = $temp
& .\lms-dlu-demo\venv\Scripts\python.exe -m pytest `
  'tests/test_verified_learning_integration.py::test_three_question_review_is_mapped_by_question_id' `
  'tests/test_verified_learning_integration.py::test_review_can_request_only_unavailable_question_without_reordering' `
  'tests/test_verified_learning_integration.py::test_learning_update_delete_never_sends_old_context_to_provider[quizzes]' `
  --basetemp $temp `
  --junitxml (Join-Path $report 'focused-three-schema-grounding.junit.xml') `
  -q
exit $LASTEXITCODE
```

Only if all three tests pass with zero JUnit failures and errors should the
full P5 suite be rerun.

## Remaining blocker

Fresh focused JUnit evidence is required. Publication remains blocked; nothing
was staged, committed, or pushed.
