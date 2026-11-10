# Documents mockup implementation

The presentation adopts the requested mockup cues: an indigo selected-course header, compact white document rows/cards, visible ACTIVE status, restrained metadata, consistent spacing, and narrow-screen wrapping.

`render_document_workspace_header` displays only the selected verified course key, the actual number of returned ACTIVE publications, and capability text derived from the existing backend `can_sync` value. `render_document_card` displays only fields supplied by resources/publications:

- resource `document_id`, `filename`, and optional `mime_type`;
- publication `status`, `document_version_id`, and `source_sha256` when present.

The card does not fabricate a title, description, file count, version, checksum, or progress. Resource actions are unchanged: existing buttons retain their keys and existing guarded requests; rendering a card never starts sync, download, delete, or navigation.

The existing `BackendRequestError` path still uses `show_error`; empty state remains a truthful no-resource/no-ACTIVE-publication message. A spinner now signals the existing documents request. No real runtime screenshot was captured: **LIVE UI NOT VERIFIED**.
