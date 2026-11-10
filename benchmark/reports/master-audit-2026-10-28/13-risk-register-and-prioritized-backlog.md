# 13. Risk register và backlog ưu tiên

## Tổng quan

Không có P0 được chứng minh. P1 tập trung vào evidence/release/acceptance; không yêu cầu xây lại ingestion hay đổi benchmark. Mỗi action dưới đây là thay đổi nhỏ nhất đủ đóng gap.

## P1 — Trước bảo vệ

| ID | Requirement | Actual/evidence | Gap/impact | Owner | Acceptance criteria | Required action | Complexity |
|---|---|---|---|---|---|---|---|
| R-01 | Reproducible release | 75 dirty entries [E-001](15-evidence-index.md#e-001--git-snapshot-và-trạng-thái-working-tree) | Không tái lập đúng audit/demo | Thiện/integration | clean commit/tag, submodule SHA, dependency/config manifest | khóa snapshot, không rewrite history | LOW-MEDIUM |
| R-02 | Live identity/course isolation | code mạnh; profiles missing [E-044](15-evidence-index.md#e-044--demo-acceptance-lịch-sử) | Không đủ bằng chứng phân quyền | Thọ + team | A/B/L `/auth/me`, allow-list, cross-course 403, switch clear | provision tokens an toàn, bounded E2E | MEDIUM |
| R-03 | Current test confidence | broad suites BLOCKED [E-042](15-evidence-index.md#e-042--current-blocked-groups) | Không thể tuyên bố regression-free | all owners | full offline suite finishes; failures triaged | writable D: temp, bounded CI run, save report | MEDIUM |
| R-04 | Demo lifecycle | API/UI down at audit [E-005](15-evidence-index.md#e-005--launcher-và-runtime-ports) | Live demo risk | Thiện + Quân | preflight green; Tutor, Quiz, Flashcard + failure plan | rehearsal once, no mass cloud calls | LOW |
| R-05 | Thesis accuracy | no DOCX/PPTX; claims risk | Hội đồng hiểu sai upstream/baseline | team | chapters/slides incorporate file 12 | edit narrative/figures/citations | MEDIUM |
| R-06 | Teacher checklist provenance | original file absent | Traceability may omit teacher item | Thọ/coordinator | signed/confirmed LMS mapping | obtain checklist/meeting notes; map deltas | LOW |
| R-07 | PDF/index fidelity evidence | active parser known, sampled fidelity not in this master run | Hard to defend extraction quality | Thiện | private sample table code/terms/line breaks, no reindex | read-only sample audit | LOW |
| R-08 | Current submodule state | git worktree permission blocked [E-003](15-evidence-index.md#e-003--deeptutor-gitlink-và-hướng-dẫn-kiến-trúc) | Fork changes not fully attributable | Thiện | submodule commit/remote/dirty/patch exported | run from owner shell, attach metadata | LOW |

## P2 — Chất lượng/future work

| ID | Requirement | Gap/impact | Owner | Acceptance criteria | Action | Complexity |
|---|---|---|---|---|---|---|
| R-20 | Storage lifecycle | 2 non-ACTIVE physical KB dirs | Thiện | dry-run reconciliation; safe retention/rollback | add admin inventory/cleanup procedure | MEDIUM |
| R-21 | Performance evidence | conversion/index/E2E unmeasured | team | first/repeat phase timings, no sensitive logs | metadata-only instrumentation run | LOW-MEDIUM |
| R-22 | Automatic Moodle changes | manual/on-demand sync only | Thọ | documented SLA or safe scheduled poll | experiment after defense | MEDIUM |
| R-23 | Flashcard concurrency | duplicate race known | Quân | concurrent idempotency test + DB constraint if needed | defer unless reproduced | MEDIUM |
| R-24 | Prompt injection | heuristic coverage limited | Quân | adversarial test corpus; no cross-scope exposure | strengthen guard experimentally | MEDIUM |
| R-25 | Legacy surface | dead UI/legacy routes/schema | Thiện | usage proof then deprecation | document first; remove later | MEDIUM |
| R-26 | Lock contention | ledger lock may span provider | Thiện | measured contention and safe redesign test | no change without measurement | HIGH |
| R-27 | Native hybrid/agent study | demo vector-only | research team | separate experiment, no baseline mutation | future work | HIGH |
| R-28 | Human evaluation | AI-assisted only | research team | independent human ratings if resources permit | future study | HIGH |

## Risks accepted/documented

- Cloud provider availability/rate limit: demo fallback/message plan, no infinite retry.
- Strict grounding increases refusals when evidence insufficient: disclose ablation, do not silently loosen.
- Reduced benchmark scope: present denominators and threats; do not rerun solely to improve result.
- Trusted-local quick login: disabled outside controlled demo.

## GO gate

Nâng CONDITIONAL GO → GO khi R-01 đến R-06 đóng; R-07/R-08 có thể được accepted-as-known-limit nếu defense packet nêu rõ. P2 không chặn bảo vệ.

