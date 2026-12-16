# Chat animation and smart scrolling acceptance

## Changes

The Tutor conversation now scrolls its own viewport to the latest exchange on submission, follows pending and newly rendered response content while the learner remains near the bottom, and tracks answer reveal and citation layout changes with a `ResizeObserver`. The near-bottom threshold is 100px. Scrolling upward suspends follow; the reserved control row exposes a floating downward-arrow button with accessible label “Cuộn đến tin nhắn mới nhất” until the learner returns to the latest content. Programmatic motion is smooth for new exchanges, while progressive resize-follow uses immediate container scrolling to avoid stacking overlapping smooth animations.

New answer text reveals in short visual chunks, with code fences and formatted tokens kept intact, and a control to reveal the full answer immediately. A live loading indicator appears during requests. Historical responses loaded from the backend render complete and do not replay. Citations appear after a new answer finishes revealing. Reduced-motion preference disables the reveal and decorative animation. The existing authenticated document viewer is used for citations. No backend, Tutor routing, Knowledge Bank, database, model, retrieval, or authentication code was changed for this work.

## Live acceptance

Verified in the authenticated isolated React app at `127.0.0.1:3001`, Moodle ID 6 (Student A, INT1339 / Lập trình Python), against the running test backend:

- Submitted the Functions question while scrolled above the latest exchange. The submitted exchange was brought into view. The curated response appeared with the distinction between built-in/library functions and user-defined functions, and clarified that parameters are a separate classification. The citation showed `Chuong 1.pdf · trang 2, 3`; activating it opened the authenticated PDF viewer as a `blob:` document with `#page=2`.
- Submitted a longer source-grounded Tutor question and observed the loading indicator and disabled submit controls while the existing request ran. That response ended in the existing safe fallback (“Tôi chưa thể tạo câu trả lời…”), not a substantive long answer.
- While the second request was pending, manually scrolled upward. The viewport stayed on prior messages and the “Cuộn đến tin nhắn mới nhất” control appeared. Activating the control returned the viewport to the bottom and hid the control.
- Submitted an out-of-scope question (“Thủ đô của Nhật Bản là gì?”). The rendered response safely declined; no fabricated material citation appeared.
- Reloaded the app and reopened Tutor history. The latest exchange was restored at the bottom, with historical responses fully rendered rather than replaying the reveal animation.
- Student A’s only authorized course selector was disabled, so a live course switch during an in-flight request could not be exercised in this account.

## Responsive and behavior limits

- Desktop behavior was visually checked in the authenticated Chrome session. The citation and input remained accessible; the scroll button occupied a reserved row between the conversation and input rather than covering message content.
- The native Chrome automation surface in this session did not expose responsive-device emulation. A 390 × 844 viewport, mobile horizontal overflow, and mobile PDF citation visibility were therefore not visually verified. Mobile-specific CSS is present but is not a substitute for that live check.
- A substantive long generated Tutor answer was not produced by the isolated backend for the two source-grounded probes, which returned the existing safe fallback. Long-answer visual behavior and multi-block code content were not demonstrated live.
- Reduced-motion handling is implemented with `prefers-reduced-motion`; the operating-system preference was not toggled during the authenticated UI run.
- No frontend automated component-test harness is configured in this app, so no new test dependencies or test suite were added.

## Checks

- `lms-next-frontend/node_modules/.bin/tsc.cmd --noEmit` — passed (exit code 0).
- `git diff --check` — passed. Git emitted existing line-ending normalization warnings; no whitespace errors were reported.

The isolated demo runtime and authenticated learner data were used read-only. No Quiz was submitted, no services were restarted, and no production environment was accessed.
