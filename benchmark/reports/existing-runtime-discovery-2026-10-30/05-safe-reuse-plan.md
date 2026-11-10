# Safe reuse plan

Existing native SQL Server and MySQL installations may be reusable only after the operator supplies written isolation proof. Do not start either service merely for UI verification.

## Required approval gates

1. Operator confirms the exact SQL database is disposable/non-production and authorizes FastAPI's startup DDL.
2. Operator confirms a local Moodle site is disposable/non-production, identifies its web port, and supplies non-production account/course mapping without placing secrets in reports.
3. Operator confirms that the intended Moodle and SQL targets are not shared with production workloads.
4. Operator confirms that the visual pass excludes sync, delete/retire, Tutor, Quiz, Flashcard, attempts, reviews, indexing, and provider use.

## After approval

Use manually scoped process environment variables for the confirmed isolated targets, start FastAPI only against that approved database, then start Streamlit on loopback. Do not use `start_lms.bat`. Follow the existing live UI checklist and screenshot plan in `benchmark/reports/live-ui-preflight-2026-10-30/`.
