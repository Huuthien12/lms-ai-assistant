# DeepTutor LMS AI Assistant

This university project integrates the DeepTutor framework with a Dalat University LMS demonstration application. It provides a FastAPI backend, a legacy Streamlit interface, a React interface with the Personalized Learning Agent, course-scoped knowledge bases, and SRS documentation for the intended system.

## Architecture

```text
LMS / Streamlit or React UI -> FastAPI backend -> DeepTutor knowledge base and RAG -> AI response
```

Course identifiers are mapped to dedicated DeepTutor knowledge bases so material from one course is not retrieved for another course.

## Repository layout

```text
DeepTutor/       DeepTutor framework pinned as a Git submodule
lms-dlu-demo/    University LMS application and integration
docs/            SRS and supporting project documentation
```

The current requirements source of truth is [`docs/SRS.md`](docs/SRS.md) together with the topic files under [`docs/srs/`](docs/srs/).

The stable DeepTutor runtime and knowledge-base boundary is documented in [`docs/deeptutor-integration.md`](docs/deeptutor-integration.md).

## Clone and initialize

Clone with the DeepTutor submodule:

```powershell
git clone --recurse-submodules https://github.com/Huuthien12/lms-ai-assistant.git
```

For an existing clone:

```powershell
git submodule update --init --recursive
```

## Local setup

1. Install a supported Python version.
2. Create a virtual environment for the LMS application.
3. Install `lms-dlu-demo/requirements.txt`.
4. Install and configure the DeepTutor submodule according to its README.
5. Copy `.env.example` to `.env` and set local values. Never commit `.env`.
6. Ensure SQL Server and the configured ODBC driver are available.

Example LMS environment setup:

```powershell
python -m venv lms-dlu-demo\venv
lms-dlu-demo\venv\Scripts\python.exe -m pip install -r lms-dlu-demo\requirements.txt
```

## Tests

Use Python 3.11 and the LMS development requirements. Do not use the DeepTutor
submodule environment for LMS tests.

```powershell
lms-dlu-demo\venv\Scripts\python.exe -m pip install -r lms-dlu-demo\requirements-dev.txt
lms-dlu-demo\venv\Scripts\python.exe -m pytest -q
```

## Run the LMS demo

For the current Personalized Learning Agent demo on the verified isolated test database, double-click [`START_AGENT_DEMO.bat`](START_AGENT_DEMO.bat). The matching check and stop entry points are `CHECK_AGENT_DEMO.bat` and `STOP_AGENT_DEMO.bat`; see [`DEMO_GUIDE.md`](DEMO_GUIDE.md). These launchers use ports 8002/3001 and `LMS_DeepTutor_UI_Test`.

For the Agent's evidence policy, API, course scoping, evaluation plan, and current limitations, see [`lms-dlu-demo/PERSONALIZED_LEARNING_AGENT.md`](lms-dlu-demo/PERSONALIZED_LEARNING_AGENT.md). It also links the final acceptance and the current known retrieval and launcher constraints. The demo guide covers startup and operator-led sign-in; lecturer material actions and student learning flows remain subject to Moodle course permissions.

The legacy Streamlit LMS demo below uses ports 8001/8502 and its configured database. It is a separate application path; do not use it to launch the Agent demo.

From Windows, run:

```powershell
lms-dlu-demo\start_lms.bat
```

The launcher starts the FastAPI backend on `http://127.0.0.1:8001` and the Streamlit interface on `http://127.0.0.1:8502`. Both bind only to the local machine.

### Local demo accounts

The launcher enables the demo-account chooser, but it never ships a Moodle token or a password. Each Windows user must provision their own Moodle personal token into a per-user DPAPI blob before the chooser can log in:

```powershell
cd lms-dlu-demo
.\provision_demo_accounts.ps1
```

The script prompts for each token without echoing it and writes encrypted `*.dpapi` files below `%LOCALAPPDATA%\DeepTutor\demo-accounts`; those files are not part of this repository. The chooser verifies the selected token through `/auth/me` before creating a session. A missing, unreadable, or invalid blob fails closed, and all course actions continue to use the verified Moodle identity and course authorization.

## Runtime data

Uploads, virtual environments, logs, local databases, DeepTutor runtime data, and generated knowledge-base/vector indexes are deliberately excluded from Git.
