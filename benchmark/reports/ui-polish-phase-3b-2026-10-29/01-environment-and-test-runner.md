# Environment and test runner

## Observed environment

- Python `3.11.9`, pytest `9.1.1`, Streamlit `1.66.0` were already installed.
- Workspace-local pytest temporary storage avoids the earlier system-temp `WinError 5` during Ledger V2 atomic replacement.
- The current command wrapper enforces an approximately 30-second lifetime and terminates child processes when the wrapper returns. A detached `Start-Process` smoke process did not survive the wrapper boundary; therefore it is not a durable/supervised test runner here.
- Computer-use cannot automate terminal applications, so it is not a compliant alternative for running pytest.

## Runtime status

No listeners were observed on 8001 (FastAPI), 8502 (Streamlit), or 8088 (Moodle). Launch authorization was not supplied. The standard `start_lms.bat` checks Groq configuration and starts FastAPI/Streamlit, so it is not an approved read-only Documents-verification command.

Runtime status: **BLOCKED — APPROVAL REQUIRED**.

## Protected hashes

| File | SHA-256 |
|---|---|
| `lms-dlu-demo/app.py` | `457EF63943799434D322EEDC5A342AF21100E6AF5653F18AA5C75F9F969670A7` |
| `lms-dlu-demo/verified_learning_ui.py` | `EFAE4DACB3C04743C53E7746369DFAC7A25387AC678181E57DD8B9C296F0980E` |
| `lms-dlu-demo/ui/components.py` | `2A9F992EEA9ECBFFD951CE7322736A1EE1F4DA9DDF9E389C10B3393CD6FCD7CC` |
| `lms-dlu-demo/ui/theme.py` | `57ED7248CE20E58D6762F6F8E29049481E96E020D45836DC23C80F7F3084A2F8` |
