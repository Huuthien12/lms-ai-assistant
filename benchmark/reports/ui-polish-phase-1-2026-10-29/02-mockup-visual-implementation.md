# Mockup visual implementation

Phase 1 uses the visual direction from mockups `00`, `02`, `03`, `09`, `10`, and `17`: bright neutral surface, consistent blue/indigo hierarchy, dark branded sidebar, generous card spacing, and a compact responsive dashboard header.

Implemented presentation:

- authenticated sidebar brand in `verified_learning_ui.py:205`, reusing the existing `.sidebar-brand` treatment;
- `render_verified_dashboard` in `ui/components.py:64-85`, which shows a dashboard heading, the real authorized course count, and one card per returned course;
- `.verified-dashboard-header` and `.verified-course-card` styles in `ui/theme.py:79-94`, including a narrow-layout stack rule at `:133`.

Cards show only real verified payload fields: `course_key` and the backend-supplied `can_sync` capability. They do not invent names, progress, document counts, people, events, or learning metrics. Course selection remains the existing verified sidebar selector; cards are intentionally non-interactive in Phase 1 so they cannot introduce an alternate navigation/session path.

The implementation reuses presentation patterns from the existing shared theme/component system, not legacy handlers. No real screenshot was captured because Streamlit/FastAPI/Moodle were not started under this task. **LIVE UI NOT VERIFIED.**
