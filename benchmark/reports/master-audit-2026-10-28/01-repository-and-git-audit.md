# 01. Repository và Git audit

## Snapshot

- Root: `D:\DeepTuTor-verified`.
- Detached HEAD `e14a45a...`; DeepTutor gitlink `a6731a4...` [E-001](15-evidence-index.md#e-001--git-snapshot-và-trạng-thái-working-tree), [E-003](15-evidence-index.md#e-003--deeptutor-gitlink-và-hướng-dẫn-kiến-trúc).
- Working tree không sạch: 37 modified + 38 untracked. Đây là rủi ro release P1, không phải bằng chứng code hỏng.

## Bản đồ module

| Khu vực | Vai trò | Active/legacy |
|---|---|---|
| `deeptutor_integration/` | Moodle trust, normalize, ledger, publication, DeepTutor adapter/worker | ACTIVE |
| `backend/services/ai/` | providers, grounded chat, Quiz/Flashcard validation, benchmark harness | ACTIVE; có provider legacy |
| `lms-dlu-demo/` | FastAPI, Streamlit verified UI, repositories/workflows, launcher | ACTIVE + legacy routes/UI |
| `DeepTutor/` | fork/submodule framework upstream | ACTIVE subset (CLI/KB); phần lớn source unused |
| `docker/moodle/` | Moodle/MariaDB local deployment | ACTIVE |
| `.deeptutor-runtime/` | ledger, locks, normalized artifacts | ACTIVE data; không phải source |
| `benchmark/` | datasets, runs, validators, reports | HISTORICAL/RESEARCH |
| `tests/` | unit/integration/security/regression | ACTIVE tests |
| `private-evaluation/` | protected evaluation artifacts | PRIVATE/HISTORICAL |
| `deeptutor-venv-backup/`, temp pytest dirs | backup/temp | UNTRACKED/cleanup candidate |

## Entrypoints và dependencies

- Streamlit: `lms-dlu-demo/app.py`; đường active dừng sau `render_verified_learning` [E-004](15-evidence-index.md#e-004--entrypoint-ui-thật-và-code-legacy).
- FastAPI: `lms-dlu-demo/main.py`; verified identity/learning/chat và legacy routers.
- Launch: `start_lms_groq.ps1`/batch wrappers; Groq primary, Ollama fallback cho chat.
- Moodle: Docker Compose; FastAPI talks Moodle REST, không đọc MariaDB trực tiếp.
- App DB: SQL Server/pyodbc; Moodle DB: MariaDB.
- DeepTutor: CLI executable + subprocess worker in its venv.

## Active vs dead/legacy

`app.py:52 st.stop()` làm UI phía sau không thể chạy trong flow hiện hành. Legacy routes vẫn được include và có guards, nhưng tăng bề mặt bảo trì. Các class/material/chat legacy không nên dùng làm sơ đồ kiến trúc chính. Không xóa trong audit; cần deprecation decision riêng.

## Git history và thay đổi hậu benchmark

Git authorship/selected commits được ghi ở [E-060](15-evidence-index.md#e-060--git-authorship), [E-061](15-evidence-index.md#e-061--vai-tròcommit-trọng-yếu). Các thay đổi UI citation, Groq demo, Quiz candidate-first, DPAPI/ACL và telemetry diễn ra sau khi official benchmark khóa. Vì vậy:

- Không mô tả chúng như behavior của baseline đã chấm.
- Demo implementation và research baseline cần version labels khác nhau.
- Không thể gán chính xác toàn bộ 75 dirty changes cho cá nhân chỉ từ Git.

## TODO/shortcut và duplication

- `backend/services/ai/context_text.py`: prompt-injection override detection có giới hạn.
- `verified_learning_router.py`: concurrent flashcard duplicate race.
- Legacy UI sau `st.stop()` và legacy DB routes là debt rõ nhất.
- Hai physical KB không ACTIVE cho thấy cleanup lifecycle chưa khép kín [E-014](15-evidence-index.md#e-014--runtime-publication-inventory).

## Build/runtime status

Moodle/MariaDB healthy, Ollama/SQL Server ports listen; API/UI không chạy [E-005](15-evidence-index.md#e-005--launcher-và-runtime-ports). Không có bằng chứng current startup failure; chỉ là trạng thái chưa khởi động.

## Findings

| ID | Finding | Status | Priority | Action tối thiểu |
|---|---|---|---|---|
| REP-01 | Working tree không khóa/reproducible | CONFIRMED | P1 | commit/tag + release manifest, không rewrite history |
| REP-02 | Submodule dirty state UNKNOWN | BLOCKED | P1 | kiểm tra từ host có quyền Git worktree |
| REP-03 | UI legacy dead path | CONFIRMED | P2 | document/deprecate; chưa cần refactor trước bảo vệ |
| REP-04 | Backup/temp/untracked clutter | CONFIRMED | P2 | inventory + ignore/archive an toàn |
| REP-05 | Post-experiment demo changes dễ bị nhầm baseline | CONFIRMED | P1 | version table trong luận văn/slide |

