# 09. PowerPoint slide redline

## Deck reviewed

The supplied deck contains 29 slides. It was opened read-only, exported to PDF and representative slides were visually inspected. Design is coherent: navy/white base, teal/orange/blue accents, strong contrast and generally readable hierarchy [FR-003](12-final-evidence-index.md#fr-003--slide-hiện-tại).

## Slide-by-slide corrections

| Slide | Current message | Evidence issue | Required correction | Priority |
|---:|---|---|---|---|
| 1 | title/date 27/10 | draft date | update submission/defense date and final identifiers | P1 |
| 5 | six upstream layers | correct; rendered “LlamaIndex” typo/spacing visible | correct spelling; keep “not all used” | P1 |
| 7 | contribution boundary | `MoodleAdapter` wording broad | name trust/publication/active source, not generic legacy adapter | P1 |
| 8 | Moodle data | good | add current Moodle 4.5.15 and REST—not DB—note | P2 |
| 9 | upload/sync | good but actor timing vague | state teacher/operator sync, not every student query download | P1 |
| 10 | PDF/CID | historical audit claim | retain only with “historical/not source-SHA matched” label | P1 |
| 11 | architecture | visually clear but hides publication layers | insert version/hash/manifest gate between Moodle and KB | P1 |
| 12–14 | provenance | technically strong | add “semantic correctness requires review” remains | keep |
| 16 | Quiz fixes | “16 PASS + 2 PASS” historical selected tests | date/version label; do not imply current full suite | P1 |
| 17 | 6/6 HTTP 200 | raw log not available | title: “6 historical user-supplied successful requests”; keep n=6 caveat | P1 |
| 18 | latency chart | values user supplied | label raw unavailable; no SLA/general mean | P1 |
| 19 | 6 ACTIVE | valid metadata | distinguish current publication metadata from historical CID claim | P2 |
| 20 | “Pilot 80” | wrong lineage | rename “Balanced official subset: 80 records” | P1 |
| 21 | Pilot vs Official bars | compares nested 80 and 40 as separate studies | replace with funnel/nested lineage; do not compare Δ bars as independent | P1 |
| 22 | limitations | good | change “RAG pilot” to “official narrowed subset” | P1 |
| 23 | source map | points to `MoodleAdapter`/old launcher | use `moodle_trust.py`, `MoodlePublicationAdapter`, `start_lms_groq.ps1` | P1 |
| 24 | member contribution | self-reported allocation | add tiny footer “Git/test + member confirmation required” | keep |
| 25 | demo | good | add exact LMS-01…10 checkpoints/one offline fallback | P2 |
| 26 | conclusion | “6/6 Quiz E2E” sounds verified raw | qualify historical user-supplied and avoid headline overreach | P1 |
| 27 | source list | calls benchmark pilot | rename narrowed official subset; label raw log unavailable | P1 |
| 28 | embedding/top_k unknown | now verified | fill nomic 768, chunk 512/50, vector top5; keep role/human-review gaps | P1 |
| 29 | timeline | calls 24–27/10 Pilot | rename official subset evaluation and distinguish post-experiment fixes | P1 |

## Recommended 18-slide defense version

1. Title/team.
2. Problem and three correctness levels.
3. DeepTutor upstream architecture.
4. Upstream vs used subset.
5. Group contributions vs reused technologies.
6. Moodle 4.5.15/API/course/resource truth.
7. Moodle→publication→KB timeline.
8. Cache truth: bytes vs artifact vs KB reuse.
9. Verified retrieval/provenance gates.
10. AI Tutor/Quiz/Flashcard deterministic vs generative roles.
11. Candidate-first Quiz.
12. Testing evidence: current vs historical vs blocked.
13. Six historical Quiz E2E executions with disclaimer.
14. Official benchmark funnel 280→130→80→69→32.
15. Paired quality/reliability and limitations.
16. Team contribution evidence.
17. Live demo plan/fallback.
18. Conclusion and open limitations.

Appendices can retain source map, configs, timeline and individual defense questions. This reduces density without losing technical depth.

## Visual recommendations

- Preserve current navy/teal/orange system; it already has good contrast.
- Replace large text-card grids with one flow/diagram where relationships matter.
- Use a nested funnel for benchmark lineage, not two independent bars.
- Add real Moodle/Streamlit screenshots only after capture; never use mockups as runtime evidence.
- For charts, show denominator/source/date in a small footer.
- Keep body text at least 17 pt and cut prose before shrinking.

## Screenshot list

Moodle course/resource; A/B/L allow-lists; empty course; 403; ACTIVE document/version; Tutor citation line; Quiz generation/submit/review; Flashcard progress; safe 429; test report; official subset funnel. Hide tokens, URLs with credentials, emails and private content.

