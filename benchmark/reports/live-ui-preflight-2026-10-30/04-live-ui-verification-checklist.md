# Live UI verification checklist

Complete only after the operator confirms the isolated environment and starts the approved services.

## Identity and isolation

- [ ] Invalid token shows a sanitized login failure; no authenticated sidebar/course data appears.
- [ ] Student A login succeeds and `/auth/me` exposes only operator-confirmed allowed courses.
- [ ] Select an allowed course; record only non-sensitive course label/ID in evidence.
- [ ] Switch to a second allowed course or a second student; verify no prior `work_*`, `quiz_answer_*`, or `card_review_*` presentation remains.
- [ ] Logout clears authenticated UI and returns to the login form.

## Documents and publication truth

- [ ] Documents header shows the selected course and count derived from the backend response.
- [ ] Each ACTIVE badge, version, hash/metadata, and filename agrees with the backend-supplied publication/resource data; do not infer counts manually.
- [ ] Student view contains only authorized publications and resources.
- [ ] A designated empty test course shows the existing empty state without fabricated records.
- [ ] During a normal documents refresh, capture the genuine loading spinner if timing allows; do not add artificial delay or mock responses.
- [ ] Use invalid login or an operator-approved denied account to capture the existing sanitized error state; do not alter backend state.

## Sync/delete authorization

- [ ] Student account: sync and retire/delete controls are absent because `can_sync` is false.
- [ ] Designated sync-capable test account: controls may be visible only when backend `can_sync` is true; do not click any mutating control.
- [ ] Record conditional visibility. The current UI uses conditional rendering rather than a disabled button for unauthorized users; do not mislabel an absent control as disabled.

## Boundaries

- [ ] Do not open Tutor, generate Quiz/Flashcards, submit attempts, record reviews, sync, or retire documents.
- [ ] Do not expose tokens, account-secret file paths, database connection strings, or provider configuration in screenshots/logs.
