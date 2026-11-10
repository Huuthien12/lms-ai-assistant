# Screenshot evidence plan

## Capture protocol

Use a clean browser profile/window at `http://127.0.0.1:8502`. Remove or crop browser chrome that could reveal local paths, tokens, extensions, account emails, or terminal content. Do not capture password/token entry text.

| Viewport | Capture method | Required frames |
|---|---|---|
| Desktop 1366x768 | Browser responsive/device tools or a desktop window sized to exactly 1366x768 | Login failure, authenticated selected course/Documents header, ACTIVE document card/list, empty state, sanitized error state, student authorization state |
| Mobile 390x844 | Browser responsive/device tools set to exactly 390x844 | Login, selected-course/Documents header, a document card/list, sidebar collapsed/usable navigation, empty or error state |

## Evidence naming

Save sanitized files outside operational data, for example:

```text
benchmark/reports/live-ui-preflight-2026-10-30/evidence/
  desktop-1366x768-documents-active.png
  desktop-1366x768-documents-empty.png
  mobile-390x844-documents-active.png
  mobile-390x844-login-error.png
```

Before retaining each capture, verify the selected course is the operator-designated test course, no token is visible, no mutating action was clicked, and all document counts/statuses are visibly backend-derived rather than manually annotated.

This preflight creates no screenshots; it only defines their capture and sanitization plan.
