# Personalized Learning Agent

## Purpose and data flow

The Agent is an opt-in layer over existing learning tools. The authenticated Moodle identity and course authorization define the data scope. The profile reads Quiz answers, Flashcard review activity, source provenance, and legacy stored mastery. Adaptive plans are persisted as owner/course-scoped artifacts in the existing learning-artifact store. Existing Tutor, Quiz, and Flashcard services remain responsible for their own retrieval, authorization, and generation behavior.

## Topics and evidence

For INT1339, `agent_evidence_policy.py` maps explicit English/Vietnamese aliases to stable course-scoped topic IDs and parent relationships. Document names are rejected as topics. Unrecognized labels receive course-local IDs; this is not a Moodle-wide ontology.

Assessment quality is a limited pilot policy: three known unsuitable INT1339 item fingerprints are invalid; one reviewed recursion/factorial item is reliable only when the verified source hash matches; all other items are unverified. Source binding or model agreement alone does not establish question quality. Invalid and unverified answers remain in history but do not affect Agent assessed mastery. The latest response per distinct reliable item is used, so retakes do not inflate evidence counts. Flashcard self-ratings remain visible as practice and do not contribute to Agent assessed mastery.

The legacy `MasteryService` still supports its existing 80% Quiz / 20% Flashcard formula for the learning-evidence persistence path. The Agent reuses that calculation with only filtered reliable Quiz evidence, so its assessed score reflects Quiz accuracy. The dashboard hides LOW-confidence topic scores and whole-course assessed mastery until evidence is sufficient. This is assessed coverage, not a claim of complete course mastery. Stored legacy `TopicMastery` is read separately and is not rewritten by the Agent profile.

## Mistakes and planning

Repeated errors are grouped by question/item. The UI distinguishes observed responses from a possible misconception inferred from repeated reviewed evidence. Sparse or unverified evidence leads to official-material review and Tutor activities rather than repeated diagnostic quizzes. Local Qwen may order server-approved tasks within a deadline; invalid output or timeout preserves deterministic ordering. Failed generation offers the existing official-material/Tutor alternatives.

## Security and runtime

The React server stores Moodle tokens in an HttpOnly session cookie and forwards only allowlisted learning routes. Backend Moodle authorization remains authoritative. Local demo quick login requires explicit test configuration and reads credentials from the existing OS-protected store; credentials are not part of this repository. Run only against an isolated test database and isolated runtime/retrieval/upload paths. Do not expose the local demo server publicly.

## Acceptance limits

Fresh Quiz generation is not accepted, targeted Flashcard educational quality is unverified, and the item/topic policy is an INT1339 pilot. The project has not established educational effectiveness or production readiness. See `docs/releases/v0.2.0-alpha.1.md` for the release summary.
