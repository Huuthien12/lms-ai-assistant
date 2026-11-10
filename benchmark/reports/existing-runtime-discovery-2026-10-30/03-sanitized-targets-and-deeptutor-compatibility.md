# Sanitized targets and DeepTutor compatibility

| Component | Observed/intended target | Status |
|---|---|---|
| Moodle | `http://127.0.0.1:8088` | No listener; target unavailable |
| SQL Server | default instance, TCP configured 1433 | No listener; purpose unknown |
| LMS SQL configuration | `localhost` / `LMS_DeepTutor` defaults, Trusted Connection, ODBC Driver 17 | No process-level override found; no connection attempted |
| MySQL | native MySQL80, configured 3306 | No listener; relation to Moodle unproven |
| Docker Moodle | compose maps loopback 8088 and named volumes | Docker engine and `.moodle.env` unavailable |

DeepTutor's current Moodle target is compatible in shape with the repository compose configuration, but it cannot be used until a Moodle service is running and confirmed isolated. FastAPI is not safe to point at the default SQL target until the operator confirms it is disposable: startup calls schema-initialization methods with DDL.

The launcher `start_lms.bat` must not be used for this verification because it forces Groq settings and starts/polls multiple services.
