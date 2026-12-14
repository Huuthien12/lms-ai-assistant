# Personalized Learning Prototype

## Current implementation

The agent reads the authenticated student's completed Quiz answers and Flashcard reviews for an authorized Moodle course. The backend builds a shortlist of activities from that evidence and current ACTIVE sources. Local Ollama can propose an ordering through one structured request with a 20-second deadline. The backend checks that the result is a permutation of the approved activities and keeps review ahead of practice for each topic. Invalid or unavailable model output leaves the deterministic order in place. Moodle supplies the owner and course scope. Plans are stored in the existing `VerifiedLearningArtifacts` table.

Backend implementation: `personalized_learning.py`, connected by `verified_learning_router.py`. React adds **Kế hoạch cá nhân** to the existing app. Tasks open existing Tutor, Quiz, and Flashcard flows; generation still goes through the existing grounded services and source authorization.

The profile includes Quiz response history, selected/correct options, repeated mistakes, recent activity, Flashcard self-ratings, stored legacy `TopicMastery` values, and separately calculated assessed mastery. For INT1339, explicit aliases map labels to stable course-scoped topic IDs with parent links; document titles are not topics, and unknown labels receive course-local IDs. The assessment evidence policy is intentionally a pilot: three known unsuitable INT1339 item fingerprints are invalid; one recursion/factorial item is reliable only when its verified source hash matches; other questions remain unverified. Source binding or model agreement alone does not make an item reliable. Only the latest answer per distinct reliable item contributes to Agent assessed mastery. Invalid and unverified items remain visible in history but do not affect mastery. Flashcard ratings are displayed as practice and do not affect Agent assessed mastery. `MasteryService` remains the legacy 80% Quiz / 20% Flashcard formula used by the existing learning-evidence persistence path; the Agent calls it with filtered reliable Quiz items only, so the Agent score is based on their Quiz accuracy. The Agent UI withholds topic scores at LOW confidence and overall mastery until topics have at least five reliable distinct items; weak-topic planning also requires at least five items and a score below 50%. Stored `TopicMastery` values are shown separately and are not overwritten by this profile calculation.

## API

All routes are under `/learning/courses/{course_id}/agent/` and use the same verified Moodle authorization boundary as other learning routes:

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `profile` | Current student's course-scoped profile |
| GET | `wrong-answers` | Incorrect answers and provenance |
| GET | `weak-topics` | Weak and under-assessed topics |
| GET | `materials` | Authorized ACTIVE course materials |
| GET | `plan` | Latest persisted plan |
| POST | `plan` | Create a cold-start or personalized plan; reuse an active plan |
| POST | `plans/{plan_id}/evaluate` | Re-read persisted learning evidence and update task status |
| POST | `plans/{plan_id}/tasks/{task_id}/reviewed` | Acknowledge a material-review task without changing mastery |

Targeted Quiz and Flashcard tasks open the existing screens with one item requested, and preselect the recorded source when it remains ACTIVE. A failed generation offers the official materials screen and the source-scoped Tutor as alternatives. A Quiz submission or Flashcard review triggers reassessment. A matching new activity completes its task and a changed mastery signal can replace obsolete recommendations. Material review uses the student's explicit acknowledgment. Plan updates check the owner, course, and last stored version before writing.

## Lecturer and student workflow

- **Lecturer:** sign in through Moodle, choose a course where the account has lecturer capability, and inspect its material list and publication status. Use the existing material controls only for that authorized course; the Agent does not grant lecturer capability or sync materials automatically.
- **Student:** sign in through Moodle, select an enrolled course, and open **Kế hoạch cá nhân**. Review the displayed mistakes and evidence coverage, then follow the recommended official material, Tutor, Quiz, or Flashcard task. Tutor and practice tasks stay pinned to an authorized ACTIVE source when one is available. If Quiz or Flashcard generation is unavailable or rejected, use the offered official materials/Tutor path. Submit only the learner's own answer or practice review; return to the Agent plan to see persisted results and evaluation.
- **Interpretation:** a Flashcard rating is practice feedback. The Agent withholds assessed topic mastery when reliable distinct Quiz evidence is below its threshold; do not interpret an under-assessed topic or a cold-start plan as demonstrated mastery.

## Local setup and verification

Use the isolated runtime on the demo machine after SQL Server and the existing test Moodle instance are reachable. For ordinary demo use, double-click `START_AGENT_DEMO.bat` at the repository root. It runs the read-only SQL identity/schema preflight and checks the existing isolated `runtime`, `retrieval`, and `uploads` directories, then starts or identity-checks FastAPI `127.0.0.1:8002` and the Agent React app `127.0.0.1:3001`. It opens the React URL after readiness. Run `CHECK_AGENT_DEMO.bat` to inspect service and database status without starting services; run `STOP_AGENT_DEMO.bat` to stop only backend/frontend processes recorded and verified as owned by this Agent launcher. It does not stop Moodle, MariaDB, SQL Server or Ollama. If SQL identity is not exactly `LMS_DeepTutor_UI_Test`, startup stops before application launch. Unknown processes occupying 8002/3001 are not terminated.

The backend launcher is `tmp/ui-backend-test-20261205/launch_root_api_test_20261208.py`, with the documented interpreter `lms-dlu-demo/venv/Scripts/python.exe`. React uses a dedicated `.next-agent-test` output directory and an 8002-only proxy. The separate defense launcher uses React port 3000; `START_REACT_PRODUCTION.bat` targets production SQL and port 8001 and is not part of Agent demo startup.

Read-only launcher/dashboard snapshot (2026-12-13): SQL preflight confirmed `ACER / LMS_DeepTutor_UI_Test`, and Start/Check verified FastAPI 8002, React 3001, Moodle HTTP 200, and the local Qwen/embedding model tags. Start opened `http://127.0.0.1:3001/`. Student A (Moodle ID 6) and Student B (ID 5) both opened their INT1339 plans; their personalized versus cold-start recommendations differed. No learning writes were made during this read-only snapshot. A later authenticated INT1339 loop on the same date submitted a Quiz answer and Flashcard review; see the [final acceptance report](../experiments/document_intelligence/outputs/DEEPTUTOR_FINAL_ACCEPTANCE.md).

```powershell
# Backend terminal, from D:\DeepTuTor-verified, after read-only SQL preflight
$env:LEARNING_GENERATION_PROVIDER = 'ollama'
$env:LEARNING_GENERATION_MODEL = 'qwen2.5:3b'
$env:DEMO_CHAT_PROVIDER = 'ollama'
$env:DEMO_CHAT_MODEL = 'qwen2.5:3b'
$env:DEMO_CHAT_FALLBACK = 'none'
.\lms-dlu-demo\venv\Scripts\python.exe .\tmp\ui-backend-test-20261205\launch_root_api_test_20261208.py

# Frontend terminal, from D:\DeepTuTor-verified
$env:LMS_FASTAPI_URL = 'http://127.0.0.1:8002'
$env:DEEPTUTOR_AGENT_TEST = 'true'
$env:DEMO_QUICK_LOGIN_ENABLED = 'true'
$env:DEMO_QUICK_LOGIN_MODULE_DIR = (Resolve-Path .\lms-dlu-demo).Path
$env:DEMO_QUICK_LOGIN_PYTHON = (Resolve-Path .\lms-dlu-demo\venv\Scripts\python.exe).Path
$env:TEMP = (Resolve-Path .\tmp\ui-backend-test-20261205\temp).Path
$env:TMP = $env:TEMP
Set-Location lms-next-frontend
npm run dev -- --webpack --port 3001
```

Focused checks from the repository root:

```powershell
.\lms-dlu-demo\venv\Scripts\python.exe -m pytest -q --basetemp tmp/agent-acceptance-pytest tests/test_personalized_learning.py tests/test_verified_learning_integration.py tests/test_learning_generation_retry.py
cd lms-next-frontend
npx tsc --noEmit
```

The automated backend integration tests use a DB-API fake. Live acceptance requires verified synthetic Student A/B accounts with shared enrollment plus a course that one account cannot access. Use React on port 3001 to verify different plans, Quiz submission, Flashcard review, source selection, completion, adaptation, and the alternative shown after a generation refusal. Check QuizAttempts, QuizAnswers, LearningEvents, TopicMastery, FlashcardReviews, and study-plan records in the named test database. Reload each dashboard and verify that a foreign plan ID and an unauthorized course are rejected.

## Reliable learning tools pilot

Explicit Quiz requests for a catalog topic look up existing course Quiz definitions before calling the model. Reuse requires an exact topic and difficulty match, the requested number of distinct items, an approved fingerprint under the existing evidence policy, and the same document, version and evidence hash in freshly verified retrieval. The workflow issues a new Quiz for the requesting learner and binds the questions to that learner's current context. Historical attempt data and answer keys are excluded from the public selection response. When reviewed coverage is insufficient, the existing generation and safe materials alternatives still apply. Newly generated questions are labeled practice and do not update Agent assessed mastery, even if a generated question reproduces a known fingerprint.

The [INT1339 candidate bank](../experiments/document_intelligence/outputs/INT1339_QUESTION_BANK_REVIEW.md) is the independent review queue. See the [tool acceptance report](../experiments/document_intelligence/outputs/RELIABLE_TOOLS_ACCEPTANCE.md) for measured coverage and the approval boundary.

## Evaluation plan

Compare the same course and learner tasks with personalization disabled and enabled. Use an approved synthetic test cohort or consented study participants, balanced across conditions. Record a baseline pre-test, topic-level post-test, repeated-error rate, completion of recommended tasks, mastery score/confidence changes, and a short student satisfaction survey. Report sample size, attrition, topic coverage, and confidence intervals. Do not claim the agent outperforms general chat tools without a controlled comparison.

## Current limits and acceptance status

- The local Qwen2.5:3b planner returned a valid order in 8.48 seconds on the running Ollama instance. Cold-start smoke calls reached the deadline and verified deterministic fallback.
- Weakness inference requires at least five distinct reliable Quiz items; sparse histories remain under-assessed. The current reliability allowlist/denylist is a small INT1339 pilot, not a general educational-quality proof. Most historical Quiz items remain unverified until independently reviewed.
- Topic matching uses explicit INT1339 aliases plus course-local fallback IDs, not a Moodle-wide ontology. Legacy `TopicMastery` and `MasteryService` retain their existing persistence/formula semantics. Agent assessed mastery is derived from `QuizAnswers` filtered through the evidence policy; FlashcardReviews are practice-only for this calculation. The Agent reads but does not rewrite legacy `TopicMastery`.
- Task matching uses topic, activity timing, and any pinned source document. An explicit task-to-attempt key would be needed to distinguish two exercises on the same topic and document.
- The integration fixture now follows the locked-answer generation/review contract. Saved live Quiz probes still contain educational defects, especially for Chapter 3. Unsupported topics can use material review and Tutor.
- Chapter 2 PDF Tutor correctly explained `append` with a verified citation. Its fresh Flashcard described mixed list element types, which surfaced the need to check for an explicitly named method before saving a targeted card. The new regression covers that rejection. The DOCX spot check returned `kb_not_ready` in the isolated runtime.
- Live SQL and signed-in React acceptance passed for saved Quiz grading, lesson history, Flashcard review, plan adaptation, logout/login persistence, different Student A/B plans and access denial. The existing recursion Quiz supplied the assessed question. Fresh Quiz generation safely refused on the sampled topics across all three PDFs. See the [latest acceptance checkpoint](../experiments/document_intelligence/outputs/AGENT_ACCEPTANCE_CHECKPOINT.md).
- INT2001's three ACTIVE publication indexes record `embeddinggemma`, while the current shared embedding setting is `nomic-embed-text:latest`. The full-source worker now tries the active signature first, then uses an existing version's recorded local Ollama model only when its signature is valid and endpoint is loopback. This is confined to the one retrieval worker, does not change shared settings, and does not rebuild indexes. Authenticated read-only Student B retrieval now returns HTTP 200 from KB `lms-int2001`, with source chunks from all three authorized INT2001 PDFs. Keep the existing `embeddinggemma:latest` model installed; unsupported or nonlocal metadata still fails closed.
- Current launcher check (2026-12-13): the outside-sandbox read-only CHECK verified ACER / `LMS_DeepTutor_UI_Test`, schema, Moodle 8088, Ollama 11434, FastAPI 8002, React 3001 and isolated configuration. The services were operator-started and reused. The ownership manifest remains null for both app processes, so no stop or restart was attempted. See the [latest acceptance checkpoint](../experiments/document_intelligence/outputs/AGENT_ACCEPTANCE_CHECKPOINT.md).


## Dashboard acceptance — 2026-12-12

The test-only SQL identity was reconfirmed with the documented venv and a read-only query (`ACER`, `LMS_DeepTutor_UI_Test`). FastAPI 8002 and React 3001 were reused after their isolated launcher configuration and HTTP 200 responses were verified. The FastAPI listener itself runs under `D:\python\python.exe`; launching the venv instance passed preflight but could not bind the occupied port. This runtime detail is recorded for operator review.

Read-only browser checks used Student A (Moodle ID 6) and Student B (ID 5) on INT1339. A showed history-based recursion activities, 1/12 assessment coverage and unknown assessed mastery where evidence was insufficient. B showed a different persisted cold-start plan with three official-material tasks, zero Quiz answers and 0/12 assessment coverage; its mastery remained “Chưa đủ dữ liệu.” The initial B session defaulted to INT2001, so INT1339 was selected before comparing. A’s Tutor activity opened the existing Tutor page with its topic prompt and pinned source. The previous live Quiz-refusal check (409 followed by official materials) is retained from `agent-resume-browser.json`; it was not repeated.

At 390×844, both mobile screenshots show the navigation drawer closed and no horizontal overflow. Screenshots are in `tmp/ui-backend-test-20261205/agent-intelligence-review/`: reuse `student-a-desktop.png`; new `student-a-mobile-closed.png`, `student-b-desktop.png`, and `student-b-mobile.png`. The temporary browser test assertion now scopes its repeated cold-start text under `.agent-plan`.

No learning writes or product-code changes occurred. The browser logged a pre-login auth probe 401 and a missing favicon 404, with no warnings. Fresh Quiz generation and targeted Flashcard educational quality remain open; these checks do not constitute full learning-tool acceptance. See the [latest acceptance checkpoint](../experiments/document_intelligence/outputs/AGENT_ACCEPTANCE_CHECKPOINT.md) and `tmp/ui-backend-test-20261205/agent-dashboard-final-acceptance-20261212.txt`.
