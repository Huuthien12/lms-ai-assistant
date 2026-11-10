# All mockups mapping

Visual review identifies a shared modern academic shell across the set: pale neutral canvas, blue/indigo accent, left navigation, white cards, compact tables/forms, status badges, and consistent loading/empty/error illustrations. `00-08` form one design family; `09-17` are a later/alternate refinement emphasizing Moodle selection, sync, profile and collapsed navigation. They are design references, not proof of implemented screens.

| Mockup | Current/old component mapping | Verified backend/state | Reuse |
|---|---|---|---|
| 00 master overview | old app shell/components | none as a single screen | STYLE/COMPONENT |
| 01 login | old login; verified login | `/auth/me`, `verified_session` | layout only; preserve verified form |
| 02, 09 dashboard | old dashboard/cards; verified progress | progress endpoint / scope | cards only |
| 03, 10 courses | old course cards; verified sidebar picker | identity course allow-list, `verified_course` | component only |
| 04, 11 course detail | old workspace | verified course scope | shell only |
| 05 documents | old document rows; verified documents | ACTIVE publications | component plus active contract |
| 06 AI tutor | old chat/citations; active chat | verified context/citations, `work_messages` | visual only unless active handler retained |
| 07 quiz | old placeholder; active quiz | quiz/attempt IDs, `work_*` | active behavior required |
| 08 flashcard | old placeholder; active flashcards | card/review IDs, `work_review_ids` | active behavior required |
| 12 documents sync | old sync concepts; active documents | capability + publication lifecycle | active contract only |
| 13 settings/profile | old settings | identity response | MOCKUP_ONLY behaviorally |
| 14 loading | Streamlit spinner | request deadlines | STYLE only |
| 15 empty | `render_placeholder`, active `st.info` | scoped empty lists | STYLE/COMPONENT |
| 16 error | `render_error_state`, `show_error` | sanitized HTTP/code mapping | STYLE/COMPONENT |
| 17 collapsed sidebar | old sidebar | verified course selection/logout | COMPONENT only |

Do not reuse old API handlers or hard-coded data. The mapping deliberately prioritizes style and components; behavior is reusable only where it calls the verified routes below.
