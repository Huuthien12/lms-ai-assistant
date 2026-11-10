# 08. University template comparison

## Reference use

The 106-page mini-supermarket report is a structural/depth reference, not a mandatory page count and not technical evidence for DeepTutor [FR-005](12-final-evidence-index.md#fr-005--mẫu-đồ-án-trường).

## Structure comparison

| Template element | Sample pages | Current DeepTutor report | Gap/action |
|---|---:|---|---|
| cover | 1 | present | finalize identifiers/date |
| supervisor comments | 2 | present | preserve official form |
| execution proposal | 3–5 | present, shorter | add milestones/signatures if school requires |
| acknowledgements | 6 | present | adequate |
| table of contents | 7–8 | manual structural list | generate automatic TOC |
| list of figures | 9–10 | absent as formal list | add after final numbering |
| list of tables | 11–13 | absent as formal list | add after final numbering |
| introduction/theory | 14–25 | Ch.1–3 present | correct actual config/upstream scope |
| requirements/use cases | 26–49 | summarized in Ch.4 | add detailed alternate/error flows and traceability |
| database/entity tables | 50–63 | conceptual model only | add Moodle conceptual tables + app SQL schema, not one fake ERD |
| source structure/build | 64–69 | module appendix, little code explanation | add active source map and selected algorithms |
| real UI screenshots | 70–103 | mostly conceptual figures/placeholders | major evidence gap: capture real Moodle/Streamlit/API states |
| conclusion/references | 104–105 | present | normalize citations/claims |
| appendix/team allocation | 106 | present | add commit/test confirmation |

## Use-case depth

Current report summarizes UC01–UC06 and responsibility tables, but the sample includes preconditions, main flow, alternate flow and exception details per use case. Add detailed specifications only for defense-critical flows:

1. Authenticate/list courses.
2. Discover/sync a document.
3. Ask AI Tutor with/without evidence.
4. Generate/submit/review Quiz.
5. Generate/review Flashcard.
6. Update/delete document version.
7. Switch account/course and reject unauthorized access.

Do not inflate the report with dozens of trivial UCs.

## Diagrams to add

- Sequence: personal token → site info → enrollment → course/resource list.
- Sequence: single-document sync → download → normalize → publish → activate.
- Sequence: query → authorize → retrieve → verify manifest → provider → UI.
- Activity/state: publication lifecycle including failure rollback.
- Sequence: candidate-first Quiz and all-or-nothing persistence.
- Activity: account/course switch and state clearing.

## Data diagrams

Add two separate views:

- Moodle conceptual relation: course → enrol → user_enrolments/user; course_modules → resource; files metadata → Moodle filedir content.
- Application storage: publication ledger/version/KB/chunk manifest; Quiz definitions/attempts/answers; Flashcards/reviews/events/mastery.

Do not draw a single physical ERD that implies Moodle, JSON ledger, index files and SQL Server share one database.

## Real images and evidence

Current Word has only eight media objects and several conceptual figure placeholders. It does not provide the screenshot depth of the sample. Required real captures:

- Moodle course/resource upload and resource list.
- Student A/B/Teacher identity/allow-list with PII hidden.
- Empty course and unauthorized 403.
- ACTIVE publication/document version metadata.
- Tutor answer and PDF reference.
- Quiz generate/submit/review.
- Flashcard review/progress.
- Error/rate-limit message and safe fallback.
- Test report and benchmark funnel/chart.

## Theory vs implementation balance

Chapters 2–3 are appropriately deep for the title, but become excessive if not linked to actual used subset. Compress generic LLM/RAG material and spend the saved space on actual runtime config, Moodle/cache semantics, source paths, tests and trace diagrams.

## Code/algorithm excerpts

Use short, annotated excerpts—not screenshots of large files—for:

- URL/origin and enrollment authorization.
- publication dedup/atomic activation.
- vector worker `top_k=5`.
- chunk manifest verification.
- candidate binding/all-or-nothing validation.

Each excerpt needs file/function/revision and explanation; avoid presenting generated boilerplate as contribution.

## Data visualizations

Add: official funnel 280→130→80→69→32; model×condition availability; paired delta distribution; six historical Quiz E2E timings with source disclaimer; current publication/resource counts; first/repeat sync timing only after measurement.

