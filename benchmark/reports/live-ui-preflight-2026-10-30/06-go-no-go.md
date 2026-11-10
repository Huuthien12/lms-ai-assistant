# GO / BLOCKED decision

## Decision: BLOCKED

The completed offline regression gate is sufficient for code confidence but not authorization to start a live stack. The current host lacks a running Docker daemon, the required Moodle compose environment file, local demo-account blobs, and proof that configured Moodle/database endpoints are non-production. FastAPI startup also runs schema-creation DDL.

## To obtain a conditional live GO

The operator must explicitly approve startup and attest that Moodle, MariaDB, SQL Server, credentials, course IDs, and any DeepTutor storage are isolated/non-production. They must also approve the read-only checklist and prohibit all generation, sync, retirement/delete, and review/attempt actions.

After those conditions are met, run only the commands in `03-operator-approved-launch-runbook.md`, capture the planned screenshots, and stop. Do not advance to Phase 4 automatically.
