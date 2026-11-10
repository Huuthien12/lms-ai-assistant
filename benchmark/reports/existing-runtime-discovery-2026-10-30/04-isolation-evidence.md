# Test/non-production isolation evidence

## Evidence found

- Offline tests use fakes and local fixtures; their `INT1339` and `OTHER` identifiers are not live-environment proof.
- Demo-account code supports aliases `student-a`, `student-b`, and `teacher-l`, backed by current-user DPAPI blobs.

## Missing proof

- No DPAPI demo-account blobs exist for the current Windows user.
- No `.moodle.env` exists for the repository compose setup.
- No running Moodle, SQL Server, or MySQL listener was found.
- No course, account, database, or database-name evidence establishes a dedicated test environment.

No credential, token, password, account blob, or database was opened during discovery.
