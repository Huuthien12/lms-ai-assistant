# DeepTutor Verified UI skills setup & polish preparation

Date: 2026-11-01. Scope: developer tooling and design preparation only. No Streamlit application source, backend contract, Moodle data, SQL production database, Docker data, or deployment was changed.

## Final Acceptance closure

| Check | Result |
| --- | --- |
| Acceptance FastAPI / Streamlit | PASS — no listeners on `8001` or `8502` |
| Dedicated acceptance browser | PASS — no acceptance-profile window remained; operator Chrome windows were untouched |
| Isolated database | PASS — `codex_final_acceptance_20261031_a249d036f0ed` was found still present, verified distinct from `LMS_DeepTutor`, then dropped after repeat identity checks |
| Acceptance runtime/uploads/profile | PASS — only the exact named acceptance runtime tree was removed |
| Final Acceptance reports | Updated to **PARTIAL / production NO-GO** |
| Existing source changes | Preserved — the Quiz option-A prompt experiment remains an unproven, separate change |

## Toolchain preflight

| Item | Result |
| --- | --- |
| Node.js | `v24.19.0` — meets the Skills CLI 22.20+ requirement |
| npm / npx | `11.17.0` / `11.17.0` |
| Git | `2.53.0.windows.1` |
| Codex CLI | `0.166.0-alpha.5.1` |
| Existing global Playwright command | Not present before setup |
| Official Playwright CLI | Installed: `@playwright/cli` `0.1.23`, global root `C:\Users\sorik\AppData\Roaming\npm\node_modules` |
| Existing browser support | Chrome was available; Playwright launched a fresh named Chrome session, not an attached operator session |

## Installed Codex skills

All are user-scoped under `C:\Users\sorik\.codex\skills`; no third-party repository was committed to DeepTutor.

| Skill | Source & reviewed pin | Installation | Notes |
| --- | --- | --- |
| `playwright-cli` | `microsoft/playwright-cli` `0a808078d96496cf2a8fa725143c870354f63cda` | `C:\Users\sorik\.codex\skills\playwright-cli` | Official CLI companion; use named in-memory sessions only. |
| `design-taste-frontend` | `Leonxlnx/taste-skill` `12af471f627f866411b4bd785b19646d3672784c` | `C:\Users\sorik\.codex\skills\design-taste-frontend` | Use its app-screen guidance, not its image-first marketing-site workflow. |
| `web-design-guidelines` | `vercel-labs/agent-skills` `1a2c79d4e6c4a2283dc2c614b6538cbe1ed5ca62` | `C:\Users\sorik\.codex\skills\web-design-guidelines` | Its upstream rules URL is pinned to reviewed `web-interface-guidelines` commit `434b7f91364665f2f733b310ec54809bf8f37937`. |

The filesystem confirms each manifest is installed. Codex discovers newly installed user skills on a subsequent turn/session; restart only if the next session does not list them.

## Browser isolation verification

`playwright-cli 0.1.23` opened session `deeptutor-ui-polish-preflight` with a fresh Chrome process, used `about:blank`, rendered a synthetic heading/button with `page.setContent`, snapped it, captured `deeptutor-ui-preflight.png`, clicked the synthetic button, and closed the session. `playwright-cli list` subsequently reported no browsers. No cookie, local-storage, token, storage-state export, or attachment was created. The screenshot lives outside the repository in the Codex visualization scratch area.

## Dependency and security assessment

- Playwright can export cookies/storage state and attach to running Chrome. DeepTutor regression commands must use `open`, named sessions, and in-memory/default profiles; do not use `attach`, `state-save`, cookie commands, or persistent profiles unless a separate approved test identity exists.
- Taste Skill requires Node 22+ and a local browser. Its asset-research helper uses the network, so it is unnecessary for this authenticated learning-app polish; do not run it against private course content.
- Web Design Guidelines is React-oriented in places. Apply only technology-neutral accessibility, focus, content, and motion rules to Streamlit CSS/controls.
- `Awesome DESIGN.md` was treated as reference only. Airtable’s tokenized system and Intercom’s calm single-accent hierarchy informed the structure, not copied styling. The original project-specific system is [`DESIGN.md`](../../../DESIGN.md).
- `Abhinav1004/Image2Code` requires TensorFlow, Keras, OpenCV, and a separate Python environment. It was not installed. `Leonxlnx/imagegen-skills` can work only where image generation is available; its mandatory image-first marketing-site approach is unsuitable as a default for this Streamlit learning workspace, so it was not installed.

## Current UI assessment

The verified UI is already isolated behind `app.py:50–52` and implemented chiefly in `verified_learning_ui.py`, `ui/components.py`, and `ui/theme.py`. The current visual language is a light blue-white canvas, dark indigo rail, compact white cards, and truthful ACTIVE/status cues. The prior redesign correctly preserves raw course keys for scope/API calls while presenting verified learner names.

Primary polish opportunities are consistency rather than a framework rewrite: reduce stacked card treatment, make task states visually distinct, give citations and post-grade feedback a stronger reading order, standardize loading/error/empty states, and make review-ratings equally prominent. Do not touch the legacy UI below `st.stop()`.

## Recommended UI Polish scope

1. **Foundation:** align existing CSS selectors with `DESIGN.md` tokens; preserve current sidebar, mobile breakpoint, and visible focus.
2. **Learning shell:** refine login, dashboard/course switcher, ACTIVE-document row, and evidence status hierarchy.
3. **Tutor & Quiz:** improve conversational citation placement, scope/count controls, question/option readability, loading, public-safe failure, and post-grade feedback states.
4. **Flashcards & Progress:** apply a single-card review surface, equal rating controls, clear review-batch unavailable/pending/ready states, and truthful progress/mastery/recommendation hierarchy.
5. **Verification:** run AppTest plus Playwright browser checks against a disposable/local fixture; audit screenshots before retaining them.

Each package must remain presentation-only unless an existing behavioral defect is independently demonstrated. No new frontend framework, API endpoint, client-held authorization state, or synthetic learning metric is in scope.

## Browser regression checklist

- Launch a named fresh Playwright session; assert no attach/persistent/storage-state option is present.
- At desktop and 390px widths, cover login, demo chooser presence/absence, authorized course selection, dashboard, ACTIVE document, Tutor citation, Quiz pre-submit, Quiz submitted feedback, Flashcard READY/PENDING/unavailable, AGAIN/HARD/GOOD/EASY, Progress, mastery/recommendations, and logout.
- Assert public learner pages never contain `correct_option_id`, answer keys, tokens, source hashes, or private IDs.
- Verify long course/document titles, no-data, loading, inaccessible course/source, provider error, and revoked-session states.
- Confirm keyboard focus visibility and native accessible labels for actionable controls.
- Screenshot only synthetic fixture content; keep artifacts outside Git and remove browser profile/state after the run.

## Readiness

**GO for a separate reviewed UI Polish branch.** Tooling, isolation rules, and a Streamlit-compatible design system are ready. **NO-GO for claiming a verified live Quiz improvement:** the option-A prompt experiment has regression coverage but still failed the live answer-span contract and must remain distinct from UI work.
