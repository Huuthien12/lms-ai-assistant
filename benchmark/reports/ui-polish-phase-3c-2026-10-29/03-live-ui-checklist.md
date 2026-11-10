# Live UI checklist

Do this only in an explicitly approved, isolated runtime. Do not invoke sync, retire/delete, re-index, provider generation, or any other mutation.

## Authentication and isolation

- [ ] Valid login reaches verified UI via `/auth/me`.
- [ ] Invalid login exposes no course content.
- [ ] Course options equal backend-authorized courses.
- [ ] Switch Course A to Course B; Documents refresh with B data only.
- [ ] Confirm no visible A document data or stale `work_*`, `quiz_answer_*`, `card_review_*` state survives.

## Documents

- [ ] Selected-course indigo header is the authorized selected course.
- [ ] ACTIVE count equals returned ACTIVE publications.
- [ ] Filename/document ID/status match response.
- [ ] MIME/version/checksum display only when returned.
- [ ] Resource-only document state is truthful.
- [ ] Empty, loading, and safe backend-error states are readable.
- [ ] `can_sync=false` shows no privileged sync/retire controls.
- [ ] Cards themselves do not mutate, navigate, download, or trigger a request.

## Responsive screenshots

- [ ] Desktop 1366x768: cards, metadata, status, and controls align without overflow.
- [ ] Narrow 390x844: long filenames wrap, header stacks, status remains visible, no horizontal scrolling.

Save sanitized captures using the naming convention in `04-evidence-collection-guide.md`. Do not substitute mockups for runtime evidence.
