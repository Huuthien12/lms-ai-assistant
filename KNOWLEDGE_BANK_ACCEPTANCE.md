# Knowledge Bank V1 integration acceptance

## Implementation and contract

- `lms-dlu-demo/curated_knowledge_bank.py` loads the standard-library JSON bank and validates schema version, unique IDs, course/document consistency, PDF SHA, page bounds, and related Quiz/Flashcard IDs.
- Agent remediation uses only server-side submitted Quiz answers. It selects by the existing resolved topic and source document, then requires an exact match to one current ACTIVE publication in the learner's authorized course. Existing authorized Quiz and Flashcard selectors filter related activities.
- The dashboard renders the explanation, general common-mistake note, correction, optional example, and citation through the existing authenticated PDF route. Reading an entry does not write assessed mastery or learning events. The free-form Tutor/RAG route is unchanged.
- The operator contract is `DeepTutor_Knowledge_Bank_v1/knowledge_bank.json`, schema version `1.0`, bank ID `deeptutor_knowledge_v1`, with `documents[]` and `entries[]`. See `DeepTutor_Knowledge_Bank_v1/README.md` for field definitions and authoring limits.

## Source binding

- All 70 entries bind to one unique current ACTIVE publication by authorized course and exact source SHA: INT1339 has 31 entries over three PDFs; INT2001 has 39 over three PDFs. Related activity IDs are resolved through the existing source/topic-scoped selectors.
- The original `5.pdf` SHA256 is `ca8c653f984996165c0e2991e68877b9a3ece8f2dc7054ca8f1e01a28597546f`; it is the same source displayed in Moodle as `Chuong 1.pdf` (INT1339), 13 pages. Publication names are display metadata; source identity is determined by course and SHA, with ACTIVE status checked at request time.
- Retired, failed, ambiguous, wrong-course, or hash-mismatched publications do not authorize an entry. The bank does not pin a publication version as a substitute for current authorization.

## Focused verification evidence

- Existing focused Python suite: 37 passed. Evidence covers 70-entry loading, source binding and page references, course isolation, retired-source rejection, and hash mismatch. Reused for this checkpoint; not rerun.
- Existing TypeScript check: `npx tsc --noEmit` passed after the stable-course-key citation fix; reused for this checkpoint.
- Authenticated isolated UI acceptance passed for both authorized test learners. In INT1339, the Functions remediation distinguishes built-in/library functions from user-defined functions and cites `Chuong 1.pdf`, pages 2–3. The citation opened the authenticated PDF viewer at page 2 of 13.
- In INT2001, one operator-authorized practice-only wrong answer triggered the matching Architecture principles explanation from ACTIVE `S02_Web_Application_Architectures.pdf`, page 5. Its citation opened the authenticated viewer at page 5 of 38. Related Quiz and Flashcard activities resolved through the existing selectors.
- The unsubmitted Quiz did not expose its answer key; feedback appeared only after submission. The two course views did not disclose the other learner's private learning evidence. Reading remediation did not increase assessed mastery; practice remained ineligible for assessed mastery.
- The route and authenticated UI evidence show curated remediation uses the deterministic profile/bank path, not Tutor, embedding, or vector search. The free-form Tutor remains available. Existing logs provide limited stage evidence, not a dedicated per-request Ollama/vector audit trail.
- PDF access reuses the existing authorized course document route, which checks the current ACTIVE publication. The citation passes the stable course key through the existing Next.js proxy and retains its page fragment.

## Limitations

- Instructor review is pending; no educational effectiveness or mastery-improvement claim is made.
- Matching is by resolved topic and source document. `related_quiz_ids` are recommendations, not proof that a particular item caused a learner's mistake. `common_mistake` is general guidance, not a diagnosis.
- Examples are source-based illustrations and have not been executed. Topic coverage is limited to the six curated PDFs. Related activity links are candidates filtered by existing selectors, not instructor endorsement.
- Per-request model/vector telemetry is limited; no dedicated service audit log exists for proving a negative at runtime. Curated selection is deterministic by code path and uses no generation or retrieval call.

## Acceptance status

**Accepted for the isolated pilot** in INT1339 and INT2001. The existing focused test and TypeScript evidence were reused. No source PDFs, publication records, indexes, Moodle records, production services, or database schema were changed for this integration.
