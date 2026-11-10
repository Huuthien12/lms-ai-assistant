# Evidence collection guide

Store approved runtime evidence under `benchmark/reports/ui-polish-phase-3c-2026-10-29/evidence/<run-id>/`.

Suggested filenames:

- `01-valid-login-desktop.png`
- `02-invalid-login-desktop.png`
- `03-course-a-documents-desktop.png`
- `04-course-b-after-switch-desktop.png`
- `05-documents-empty-desktop.png`
- `06-documents-error-desktop.png`
- `07-documents-narrow-390x844.png`
- `08-authorized-controls-comparison.png`

Before returning files to Codex, redact or crop Moodle tokens, credentials, user identifiers, personal names, URLs containing tokens, document text, and unrelated browser content. Keep a short companion note with viewport, timestamp, identity alias (not real identity), selected course key, expected condition, and whether an action was only observed or clicked.

For test output, return the complete `<run-id>/summary.json`, `<run-id>/summary.md`, and relevant stdout/stderr logs from the local runner. Codex can then distinguish completed PASS/FAIL from timeout BLOCKED. Do not delete earlier run directories merely to retry; each run ID is evidence.
