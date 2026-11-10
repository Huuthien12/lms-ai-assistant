# Phase 2 preflight and files changed

## Preflight

The repository was already dirty before this phase; all existing changes were preserved. The Phase 1 reports and the recovery plan were reviewed. The verified Streamlit entrypoint remains `lms-dlu-demo/app.py:50-52`, including `render_verified_learning(FASTAPI_URL)` and `st.stop()`.

| File | SHA-256 before Phase 2 | Phase 2 change |
|---|---|---|
| `lms-dlu-demo/verified_learning_ui.py` | `BE9A56DCA34AC5D458690047D1157FB4DE9391B93DE5FFC12E8D653375AAAA97` | Documents-tab presentation only: imports helpers, spinner around existing document GET, header/card rendering. |
| `lms-dlu-demo/ui/components.py` | `0F7E4A511DE05EA631EDDF21202FBA8C9D60163BBAB3E5ED8FDE01CABF04390D` | Added data-only document workspace/card renderers. |
| `lms-dlu-demo/ui/theme.py` | `56A0E005D50716B5D76276EB49AAB6599210E735FEE500F66E6DE356A6D27486` | Added responsive documents/publication presentation styles. |
| `lms-dlu-demo/app.py` | `457EF63943799434D322EEDC5A342AF21100E6AF5653F18AA5C75F9F969670A7` | Not modified. |

The router contracts remain `GET /learning/courses/{course_id}/documents`, conditional `GET .../resources`, and existing guarded sync/delete endpoints (`verified_learning_router.py:237-257`). No contract or backend file was changed.

## Test-environment investigation

The former `WinError 5` is caused by pytest using system temporary storage where `temporary.replace(ledger.json)` is denied. A workspace-local pytest base temp allowed the Ledger V2 file to be created, confirming this is an environment-location problem rather than a production ledger implementation defect. Production ledger code and assertions were not changed. Streamlit AppTest/fixture runs exceeded this environment's 30-second command window and are reported as BLOCKED.
