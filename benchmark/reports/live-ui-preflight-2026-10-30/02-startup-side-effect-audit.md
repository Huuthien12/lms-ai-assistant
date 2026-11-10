# Startup side-effect audit

## `lms-dlu-demo/start_lms.bat`

Do **not** use this batch launcher for the controlled live verification.

It changes the process configuration to Groq generation/chat mode, checks Moodle with HTTP requests, requires `GROQ_API_KEY`, probes Ollama, starts FastAPI and Streamlit in persistent command windows, polls `/openapi.json` and Streamlit health, and opens a browser. It is not a read-only preflight command.

## Application startup

Import/build steps configure Moodle, DeepTutor, Ollama, and generation-provider clients. The reviewed factories create provider clients but do not themselves issue a provider request. Provider calls can occur when Tutor, Quiz, Flashcard, review-generation, sync, or indexing workflows are invoked; those actions are out of scope.

FastAPI startup is nevertheless mutating: router startup hooks invoke `ensure_schema()` for the verified-learning repository, Quiz repository, and learning-evidence repository. Their implementation contains `CREATE TABLE`, `CREATE INDEX`, and `ALTER TABLE IF NOT EXISTS` statements against SQL Server. Starting FastAPI is therefore allowed only against an operator-confirmed disposable database.

## Other write paths excluded from visual verification

- Sync and document sync routes can retrieve, ingest, publish, and index material.
- Document delete/retire routes mutate publication state.
- Quiz, attempt submission, Flashcard review, chat history, and progress operations write artifacts or learning evidence.
- Moodle compose startup creates/uses named Docker volumes.

No startup, schema, migration, sync, indexing, provider, or database operation was executed during this audit.
