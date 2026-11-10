# Groq provider and safe BAT launcher — 2026-10-30

## Existing provider audit

Groq was already implemented; no duplicate provider was added. Quiz and Flashcard use `build_learning_generation_orchestrator()` and select `LEARNING_GENERATION_PROVIDER` (`ollama` or `groq`). Groq uses `DeepTutorProvider(ModelConfig(... api_key_env="GROQ_API_KEY"))`; Ollama uses `OllamaProvider`. Tutor uses the same explicit provider family through `DEMO_CHAT_PROVIDER`; its Groq fallback is explicitly configurable.

The established default model strings are `qwen/qwen3.8-27b` for Groq and `qwen2.5:3b` for Ollama. This audit did not call the Groq API, so current remote model availability is **not verified**.

## Groq configuration contract

- `GROQ_API_KEY` must exist only in the operator process or user environment; launcher output never prints it.
- Groq mode sets `LEARNING_GENERATION_PROVIDER=groq`, `DEMO_CHAT_PROVIDER=groq`, and `DEMO_CHAT_FALLBACK=none`.
- Ollama mode sets both providers to Ollama and does not require `GROQ_API_KEY`.
- The selected process inherits its mode consistently into FastAPI. No per-request fallback policy was added.
- Verified Quiz grounding, semantic validation, persistence eligibility, grading, and public answer filtering are unchanged.

## BAT launcher changes

`lms-dlu-demo/start_lms.bat` now accepts `groq` or `ollama`, or prompts for one. It resolves paths from its own location and fails before startup when Python, app entrypoints, `MOODLE_BASE_URL`, Moodle, required existing Docker containers, approved SQL target (`localhost` / `LMS_DeepTutor`), SQL connectivity, provider prerequisites, or target ports are unavailable.

It uses `docker inspect` only: it does not run compose, create containers/volumes, run migrations intentionally, or terminate existing processes. It refuses occupied ports, starts FastAPI only at `127.0.0.1:8001`, waits for `/openapi.json`, then starts Streamlit only at `127.0.0.1:8502`. Browser opening remains optional.

## Safe operator commands

From `D:\DeepTuTor-verified\lms-dlu-demo`, after configuring only the approved isolated environment:

```bat
start_lms.bat groq
```

or:

```bat
start_lms.bat ollama
```

Groq mode transmits authorized learning context to Groq when Tutor/Quiz/Flashcard is used. Use only approved test data.

## Validation

| Check | Result |
|---|---|
| BAT fail-closed parser path (`invalid`) | PASS: exit code 1; no startup actions. |
| Python syntax for provider/Quiz modules | PASS |
| Scoped `git diff --check` | PASS |
| Groq without key | PASS: a child shell with `GROQ_API_KEY` cleared exited 1 before any startup action, without exposing a secret. |
| Ollama mode without Groq key | NOT RUN; no approved runtime was started. |
| Docker/SQL/Moodle checks | NOT RUN; launcher was not started. |
| Groq connectivity | NOT VERIFIED |
| Real Groq grounded Quiz | NOT VERIFIED |
| New JUnit provider/launcher evidence | INCOMPLETE |

## Quiz grounding note

Groq is not assumed to solve the earlier Ollama `answer_span_mismatch`. It goes through the same semantic validator. A provider response counts only if structural and semantic validation pass and persistence is reached.

## Decision

**BAT launcher readiness: conditional GO for operator review.** Its static/fail-closed path is checked, but the mutable SQL-schema startup path must be used only with the operator-approved isolated database.

**Groq API connectivity, validated Quiz generation, and overall live readiness: NO-GO / NOT VERIFIED** pending an operator-approved bounded smoke test and fresh JUnit evidence.
