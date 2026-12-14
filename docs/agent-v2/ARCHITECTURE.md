# Agent V2 architecture assessment (M1)

Baseline: `v0.2.0-beta.1`, commit `5028a1d990314baf04aa98730a77e36b55ab347a`; development branch `feature/personalized-learning-agent-v2`.

## Existing architecture

`PersonalizedLearningService.profile()` reads quiz answers joined to quiz definitions, attempts, verified learning artifacts, and flashcard review records under the requested `LearningScope`. `build_learning_profile()` deterministically aggregates those rows. It resolves topics through the explicit catalog/alias layer in `agent_evidence_policy.py`, calls the existing `MasteryService` only with reliable assessment items, deduplicates assessment coverage by item identity, retains unknown mastery when evidence is insufficient, and separately exposes wrong answers, repeated mistakes, practice reviews, and recent activities. The current minimum reliable distinct-item threshold is five.

The saved-plan snapshot crosses two existing scope contracts: profile SQL reads use `LearningScope(owner_id, course_id)`, while artifact lookup uses `owner_ref/course_key`, and publication filtering requires the authenticated `AuthorizedCourseScope`. The profile path now translates only the repository lookup keys and passes the full authorized scope separately for ACTIVE-source filtering. When no authorized publication scope is supplied, the profile projection omits stored source references.

Plan generation and adaptation are in `personalized_learning.py`; persistence and learner scoping use existing SQL repositories and artifact bindings. Curated Quiz and Flashcard selectors are deterministic and require current ACTIVE publication bindings. Quiz practice and Flashcard ratings remain practice evidence, not assessed mastery. Tutor grounding reuses verified source contexts; the React Agent view consumes authenticated course-scoped APIs.

## M1 profile findings

The current profile builder already provides scope identifiers, topic-level assessed mastery/status, quiz accuracy and answer counts, distinct trusted evidence counts, weak and under-assessed topics, wrong-answer details, repeated-item mistake summaries, Flashcard rating counts, recent activities, topic catalog coverage, and overall mastery status. It performs deterministic calculations and does not infer time spent or learner psychology. M1 should extend these contracts only where tests demonstrate a missing field, rather than duplicate the builder.

## Initial gaps and current boundaries

- Mistake categories use deterministic stem/topic signals. They are provisional, and repeated same-item evidence supports only a hypothesis, not a diagnosis.
- The INT1339 map supports source-bound related-concept recommendations; it does not claim official prerequisite relationships. INT2001 has no verified canonical mastery hierarchy, so recommendations remain source-bound and topic-level.
- Practice performance and activity recency are separate from trusted assessed mastery. No study duration or learner trait is inferred.
- Plan evaluation uses evidence fingerprints to avoid unnecessary rewrites and preserves completed tasks when evidence changes.

## M1/M2 implementation increment

The profile now reports per-topic performance for unverified Quiz practice separately from assessed accuracy/mastery, plus last activity time, recency in whole days, and explicit assessment/practice/activity sufficiency. A regression verifies that this practice score cannot create assessed mastery. Mistake analysis exposes structured evidence and citations; a single wrong response is labeled insufficient evidence, while repeated errors on the same question receive only a tentative hypothesis. Heuristic categories use transparent stem/topic keywords and are not treated as diagnoses.

The scoped profile service also projects task lifecycle counts and current tasks from the latest study-plan artifact. Superseded tasks are omitted; completed and pending status comes from persisted plan state, not navigation. Existing `visible_plan` filtering limits attached source links to current authorized bindings.

Saved plans include a deterministic fingerprint of observed evidence. A repeated evaluation with the same evidence returns the current plan without persisting a new timestamp or changing task identities. A changed fingerprint proceeds through the existing adaptation lifecycle and retains completed tasks.

`agent_knowledge_map.py` derives INT1339 related-concept links from the existing canonical catalog and attaches page/document/version/hash/source-ID references from the curated banks. Catalog parent links are explicitly not formal prerequisites. INT2001 exposes source-bound bank topics but no invented hierarchy. Current ACTIVE publication authorization remains the responsibility of the existing plan/source resolver before a recommendation is actionable.

The planner now annotates each existing task with a transparent priority, reason code, explanation, supporting evidence, and source references. Deterministic provisional priorities distinguish repeated same-item mistakes (90), trusted low mastery (85), low practice performance with at least two distinct items and <60% practice accuracy (70), a single observed wrong answer (60), insufficient assessment evidence (50), and cold-start curriculum progression (30). These are engineering ordering heuristics, not validated learning weights. The five-item trusted assessment threshold remains unchanged.

Focused tests for the initial profile, mistake, mapping, priority and adaptation work passed (**34 passed**). The final relevant backend integration slice passed (**309 passed, 88 warnings** across eight modules); frontend `tsc --noEmit` and final `git diff --check` passed. Authenticated desktop/mobile acceptance covered both courses. A live plan-recommended Tutor task used the authorized mistake context and `Chuong 1.pdf`; the local-model response corrected the mistake with a PDF citation, but omitted a worked example. A source-conditioned example instruction has since been added to the Tutor prompt; live verification of that prompt awaits a fresh authenticated browser session. The final launcher CHECK verified SQL identity, shared services, owned app processes, and current backend/frontend fingerprints. See `ACCEPTANCE.md` for the detailed evidence and limitations.

## Decisions

Reuse the current SQL schema, evidence repositories, explicit topic catalog, source-bound bank selectors, local model provider and authorized Tutor context. Do not add a second mastery model or infer missing activity data. Add profile/intelligence behavior as deterministic pure functions with synthetic tests; keep live learner writes to the minimum required for acceptance. No schema or dependency change is justified by the M1 inspection.
