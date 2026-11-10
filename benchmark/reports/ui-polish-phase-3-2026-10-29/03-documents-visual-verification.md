# Documents visual verification

## Observed offline rendering

The data-only renderer smoke check passed for: selected course header; backend-supplied ACTIVE status; optional version/checksum metadata; long filename markup; and resource-only state without an ACTIVE publication. `render_document_card` displays source fields only and does not issue HTTP requests or mutations.

Source review confirms: the documents header is rendered only after verified identity/course selection; the publication count is `len(published)` from `GET /learning/courses/{course}/documents`; resource cards use returned `document_id`, `filename`, optional `mime_type`; and publication metadata appears only when supplied.

## Not observed in runtime

No approved runtime exists and no service was started. Consequently, desktop/narrow viewport screenshots, real loading display, actual empty/error state, live course switching, and live ACTIVE cards are **NOT RUN**. No screenshot path exists. This report does not claim visual acceptance from source inspection alone.
