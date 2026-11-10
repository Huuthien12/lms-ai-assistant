# 01. Runtime and operator readiness

## Execution environment

| Field | Actual | Status | Evidence |
|---|---|---|---|
| Date / scope | 2026-10-29; continuation of 2026-10-28 P1 evidence | observed | this acceptance run |
| Git HEAD | `e14a45a471b317ce998d44a7833982764e7ea353` | observed | `git rev-parse HEAD` from the preceding P1 run |
| Windows user | `ACER\\sorik`; SID ends `-1001` | observed | current Windows identity probe |
| DPAPI profile ACL | profile root exists; inheritance disabled; ACL principals are current user, Administrators, SYSTEM | PASS | read-only ACL metadata probe |
| Expected profile blobs | `student-a.dpapi`, `student-b.dpapi`, `teacher-l.dpapi` | PASS | read-only directory metadata probe |
| Moodle / MariaDB | Docker API unavailable; port 8088 down | BLOCKED | `docker ps` and port probe |
| Ollama | port 11434 listening | PASS | port probe |
| FastAPI / Streamlit | ports 8001 / 8502 down | BLOCKED | port probe |

## DPAPI result

The current Windows user matches the protected profile ACL. The loader interface intentionally returns a secret on standard output, not a status-only protocol. To avoid disclosing it, this run does not retain or print any decrypt result and does not attempt a credential workaround. Profile usability for authenticated Moodle requests therefore remains **BLOCKED until Moodle is running**; no credential was copied, regenerated, exported, or substituted.

## Official launcher review

`lms-dlu-demo/start_lms.bat` checks Moodle, requires a configured Groq key, checks Ollama, and starts FastAPI/Streamlit. It contains no command to sync, publish, re-index, or mutate a Moodle document at startup. It nevertheless creates runtime processes and configures Groq for learning/chat features. Per instruction, it was **not started without operator approval**.

## Decision

Live read-only acceptance cannot begin until Moodle/Docker returns on port 8088. Starting FastAPI/Streamlit is a separate operator-authorized runtime action; it was not inferred from this request.
