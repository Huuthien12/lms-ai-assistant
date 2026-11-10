# 13. Audit limitations and missing inputs

## Input status

| Input | Status | Verification |
|---|---|---|
| 17 Master Audit reports | FOUND | all filenames present |
| `Moodle_CongViec_CanLam.md` | FOUND | exact LMS meanings and A–E read |
| Word report | FOUND | 53 pages exported read-only and page text reviewed |
| PowerPoint | FOUND | 29 slides exported read-only; content and representative visuals reviewed |
| Reconciliation note | FOUND | six required corrections read |
| University sample PDF | FOUND | 106 pages, page structure extracted/reviewed |
| Raw FastAPI log PID 35124 | **MISSING INPUT** | six correlation IDs not found anywhere in repository |

No required A–E document is missing. The important missing evidence is the raw E2E log, not the Word/PPTX/checklist/template.

## Technical limitations

- DeepTutor submodule Git worktree metadata remains permission-blocked; gitlink/config/source are readable, dirty state inside submodule is not.
- Current FastAPI/Streamlit were not started; reconciliation did not call Groq, retrieve/re-index, mutate Moodle or DB.
- Moodle metadata was queried read-only from the healthy local container. No user identity, token, file content or personal data was exported.
- Exact plugin inventory was limited: no custom directory under `local/`, but all plugin types were not exhaustively classified.
- Course/resource counts are current runtime aggregates, not enrollment allow-lists for Student A/B/Teacher L.
- Non-PDF capability is proven at downloader/normalizer source level; actual Moodle→DOCX/PPTX→ACTIVE publication was not tested.
- Word page mapping came from a read-only Microsoft Word PDF export; no original DOCX change was made. PPTX was similarly exported read-only.
- University sample is a presentation-depth reference, not a technical requirement or authoritative template for this project.

## Data not inspected by design

- Raw Moodle PDFs, raw benchmark responses, private evaluation content, vector/index payload and secrets were not copied into reconciliation reports.
- No semantic correctness score was invented for AI Tutor/Quiz/Flashcard.
- No latency was generated beyond verified historical/current metadata. Moodle download/normalize/index first-vs-repeat remains NOT MEASURED.

## Interpretive limits

- Six Quiz successes show six successful executions, not a stable success probability.
- Hash/manifest/ACTIVE status prove scope and provenance, not every AI claim's correctness.
- Git author/commit ownership is evidence, not a complete labor accounting; AI-assisted or pair work requires member confirmation.
- 80 balanced records are selected from the stopped official run, not an independent randomized pilot and not the completed 280-call benchmark.
- Two KB directories not referenced by ACTIVE state may be failed/staging/retention artifacts; deletion is prohibited without lifecycle reconciliation.

## Read-only compliance

Only Markdown reconciliation reports and temporary review outputs were created under the reconciliation directory. Production code, DOCX/PPTX, Moodle, KB, ledger, benchmark artifacts, Git HEAD and submodule were not changed.

