# Personalized Learning Agent V2 acceptance

Baseline: `v0.2.0-beta.1` on `feature/personalized-learning-agent-v2`.

## Implemented

- Reuses the scoped learning profile and five-distinct-item trusted assessment threshold. Practice evidence, recency, sufficiency, and mistake signals remain separate from assessed mastery.
- Adds a source-bound course topic map and deterministic task priorities. Catalog relationships are navigation links, not asserted prerequisites.
- Preserves completed tasks while adapting recommendations when evidence changes; unchanged evidence does not trigger redundant writes.
- Dashboard explains priorities and evidence sufficiency. Tutor navigation uses canonical topics and the existing free-form Tutor/RAG path remains available.
- Knowledge Bank V1 provides deterministic, ACTIVE-publication-bound explanations in INT1339 and INT2001. It uses submitted evidence, existing authorization and selectors, and does not write assessed mastery when content is read.

## Verification evidence

- Previously accepted focused Agent V2 backend integration slice: 309 passed, 88 warnings. It included planner adaptation, timeout/malformed-output fallback, and the existing V2 pathways.
- Knowledge Bank focused Python suite: 37 passed, covering loading, source binding, course isolation, retired source rejection, and hash mismatch. It is reused for this release checkpoint.
- Frontend `tsc --noEmit` passed after the final citation fix and is reused for this checkpoint.
- Authenticated isolated dashboard acceptance passed for the two authorized course accounts. The INT1339 Functions explanation opened its authorized `Chuong 1.pdf` citation at pages 2–3. The INT2001 Architecture explanation opened its authorized S02 PDF citation at page 5. Learner-specific details are intentionally omitted from this repository report.
- One operator-authorized INT2001 practice submission exercised remediation through the normal UI. Its answer key was hidden until submission. The practice action and reading the explanation did not qualify assessed mastery. Cross-course views did not expose the other account's private learning evidence.
- Curated remediation follows deterministic topic/source selectors and makes no LLM, embedding, or vector retrieval call. Available log evidence is limited and does not provide dedicated per-request model/vector telemetry.
- Agent demo launcher lifecycle checks were accepted in the isolated Windows environment. Launcher source changes are limited to the existing PowerShell 5.1 UTF-8 BOM compatibility fix; no production service or database was modified.

## Limitations

- The local Tutor/RAG path remains generative and its prior personalized-response checks were inconsistent: citation validation safely suppressed unsupported answers, but semantic relevance for ambiguous questions is not guaranteed. This release does not change or optimize that pipeline.
- The Knowledge Bank is pending instructor review. Topic/source matching does not diagnose the cause of an individual mistake; related activities are recommendations only. There is no measured educational effectiveness claim.
- INT2001 has no verified canonical assessed-mastery topic hierarchy. Cold-start live behavior was not established using an account with no history.
- Runtime logs do not provide complete per-request Ollama/vector telemetry.

## Changed scope

The checkpoint covers Agent V2 and Knowledge Bank V1 backend/frontend code, curated runtime data, focused tests, documentation, and the Agent demo launcher. Private learner records, credentials, runtime databases, indexes, models, logs, source PDFs, and temporary artifacts are excluded.
