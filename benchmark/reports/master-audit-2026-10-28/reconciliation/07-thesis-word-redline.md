# 07. Thesis Word redline

## Document reviewed

The supplied Word file was opened read-only and rendered by Microsoft Word as 53 pages. It has 11 chapters, appendices and references. No DOCX edit was made [FR-002](12-final-evidence-index.md#fr-002--báo-cáo-word-hiện-tại).

## Page-level redline

| Page | Chapter/section | Current content | Technical truth | Problem | Proposed replacement | Priority |
|---:|---|---|---|---|---|---|
| 5 | Scope declaration | says E2E logs and old audits are sources | raw E2E log is unavailable | evidence class unclear | add “Quiz values are historical user-supplied; raw FastAPI file unavailable” | P1 |
| 7 | Structural TOC | manual chapter list | no actual Word TOC/list of figures/tables observed | submission form incomplete | generate automatic TOC, figure list and table list after final numbering | P1 |
| 9 | 2.2 Moodle API | uses `core_course_get_contents` examples | active path uses `mod_resource_get_resources_by_courses` | source mismatch | distinguish checklist reference from active function; add service/permission table | P1 |
| 10 | 2.5 chunk/embedding | calls 512/50/top5 old defaults and embedding unknown | actual config verified: 512/50, top5, nomic 768; worker vector-only | outdated uncertainty | state revision/config path and vector-only caveat | P1 |
| 11 | Table 2.x | responsibility table | technically sound | placeholder numbering | assign final table number and source references | P1 |
| 14 | 3.6–3.7 | old snapshot CLI calls and patch counts | active integration uses adapter + worker; submodule dirty state unknown | may overstate current fork patch | retain historical patch as dated; add current gitlink and limitation | P1 |
| 17 | 3.11 | says embedding/dimension/top_k unknown | now directly verified | outdated | replace with actual config table and config-vs-worker distinction | P1 |
| 18–23 | Ch.4 requirements/use cases/data | summary UCs and conceptual ERD | checklist now available; exact LMS-01..10 differs | traceability incomplete | add A–E + exact LMS matrix; add sequence diagrams for sync/query/Quiz/switch | P1 |
| 22 | Figure 4.x | placeholder caption | final report cannot keep `x` | form issue | number figure and cross-reference it | P1 |
| 24 | 5.1 | token service statement | active personal credential + separate capability service | conflates identity/service token | rewrite trust roles and restricted service grants | P1 |
| 25–27 | 5.3/5.8 | `MoodleAdapter`, `core_course_get_contents`, `core_enrol_get_enrolled_users` | verified path is `moodle_trust.py`, personal token, resource API, capability evidence | active/legacy confusion | replace API table with report 02 table and exact lines | P1 |
| 25 | 5.4 | MarkItDown 0.1.8 and six ACTIVE | confirmed | mostly correct | add formats supported vs formats E2E verified; active data are PDF | P2 |
| 25–29 | 5.5–5.9 | dedup/version described | sync still downloads/normalizes before dedup | may imply download cache | add explicit “no HTTP byte cache; artifact/KB reuse only” and first/repeat gap | P1 |
| 27 | API table | shows generic functions | runtime services/function grants now known | insufficient evidence | include Moodle 4.5.15, prefix, restricted service/download flags | P1 |
| 28 | Figure 5.x | placeholder | form issue | unnumbered diagram | final number, cite source functions | P1 |
| 29 | 6.1 | embedding actual unknown | nomic 768 confirmed | outdated | replace paragraph; preserve note that model change can require re-index | P1 |
| 29–30 | 6.2 | describes adapter/CLI search generally | active worker vector-only top5 | ambiguous hybrid | explicitly name `full_source_worker.py` and vector-only behavior | P1 |
| 30–32 | 6.3–6.7 | provenance and three correctness levels | consistent with source | strong but lacks direct trace | add one metadata-only resource→version→KB→chunk trace | P1 |
| 32 | Table/Figure 6.x | negative cases | several are policy/tests, not all live | evidence status mixed | add CURRENT/HISTORICAL/NOT VERIFIED column | P1 |
| 38 | 8.2 config table | embedding unknown, “FAISS if compatible” | actual embedding known; FAISS backend not proven in active report | outdated/speculative | use exact config; say persisted LlamaIndex/vector, no unproven FAISS claim | P1 |
| 39–42 | 8.4–8.7 | presents raw log language and six timings | values user supplied; IDs/raw file absent | evidence overstated | label historical user-supplied/raw unavailable; keep n=6 limitation | P1 |
| 40–41 | testcase matrix | custom TC codes, no exact LMS matrix | checklist now available | teacher trace missing | add exact LMS-01…10 separately; keep AUTH/RAG/QUIZ codes outside LMS | P1 |
| 42–45 | Ch.9 | calls 80 “Pilot” and 40 a separate official source | 80 is official subset; 40 is nested within it | major lineage error | replace with nested lineage diagram/table from report 06 | P1 |
| 43 | 9.3 | 40 data said “nguồn riêng khác” | same run/same records subset | false separation | rename “intermediate 40-record slice of the same official run” | P1 |
| 45 | Table 9.x | rows imply independent Pilot vs Official | nested data | misleading comparison | show one funnel 280→130→80→69→32; 40 as historical intermediate view | P1 |
| 46 | 9.8 | embedding dimension unknown | now known | outdated | set nomic/768 with config path; keep semantic/citation limits | P1 |
| 47–49 | Ch.10 | responsibility by member | Git evidence aligns but not complete | attribution needs confirmation | add commit/test evidence and signed member confirmation | P1 |
| 50 | limitations | good high-level limits | misses byte-cache and raw-log issue | incomplete | add both explicitly | P1 |
| 51 | Appendix table | visible word wrapping breaks identifiers | layout issue | readability | widen columns or move source paths to landscape appendix | P1 |
| 52 | Appendix C | placeholders | valid draft status | not submission-ready | resolve identity, SHAs, configs, screenshots, test results | P1 |
| 53 | references | useful URLs/reports | citations need standardized bibliography | scholarly form | normalize citation style, access dates, revision/commit, inline references | P1 |

## Required additions by chapter

- **Ch.2:** actual Moodle/API and actual embedding/retrieval parameters.
- **Ch.3:** current gitlink, upstream/fork/app table, vector-only active path.
- **Ch.4:** exact A–E/LMS traceability and detailed UC exceptions.
- **Ch.5:** DB prefix/tables, resource API, byte-download vs artifact reuse.
- **Ch.6:** one end-to-end provenance trace and semantic correctness boundary.
- **Ch.7:** current status table for Tutor/Quiz/Flashcard, including mixed Flashcard evidence.
- **Ch.8:** current test classes vs historical E2E; measured/not measured matrix.
- **Ch.9:** corrected official lineage and nested diagrams.
- **Ch.10:** commit/test/member confirmation.
- **Ch.11:** minimum acceptance plan and explicit out-of-scope items.

## Submission formatting plan

Use Times New Roman 13, black text, no colored table fills, no repeated table header across pages as requested. Replace every `Bảng x.x`/`Hình x.x` placeholder with actual numbering; create automatic TOC, list of figures and list of tables; keep captions with objects; standardize references/citations. Do not include secrets or raw private evidence.

