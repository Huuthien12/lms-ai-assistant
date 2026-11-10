# 10. Ma trận đóng góp nhóm

## Nguyên tắc

Git author, planned assignment và actual effort là ba nguồn khác nhau. Bảng dưới chỉ gán khi commit/source/test tương thích; pair work, review, prompt/AI assistance và uncommitted edits cần thành viên xác nhận [E-060](15-evidence-index.md#e-060--git-authorship), [E-061](15-evidence-index.md#e-061--vai-tròcommit-trọng-yếu).

## Tổng quan Git

Shortlog HEAD: Huuthien12 85; Soriki 30; Hoang Binh Quan 15; Phuc Tho 9; Huu Thien 3; Nguyen Van Teo 3. Đây không phải điểm đóng góp. Identity aliases có thể cùng một người và current dirty changes chưa quy attribution.

## Requirement contribution matrix

| Requirement | Person (evidence) | Module | Commit/diff | Test/evidence | Confidence | Confirmation |
|---|---|---|---|---|---|---|
| AI providers/generation | Hoàng Bình Quân | `backend/services/ai` | `ef426c35`, provider commits | AI/Quiz tests | HIGH | AI-assisted portions |
| Quiz/Flashcard grounding | Quân | quiz/flashcard services, learning routes | `99522c07`, `ef426c35` | regression reports/tests | HIGH | later dirty fixes authorship |
| Experimental harness | Quân + integration reviewers | `benchmark/`, AI services | selected benchmark commits | locked reports | MEDIUM | evaluator/coordinator labor |
| Moodle Docker/REST/trust | Nguyễn Hồng Phúc Thọ | `docker/moodle`, `moodle_trust.py` | `40623b9b`, auth commits | 19 trust tests | HIGH | production config ownership |
| Enrollment/resource/download | Thọ | trust/publication adapter | same family | source/tests | HIGH | live account preparation |
| DeepTutor adapter/KB | Lương Hữu Thiện/aliases | `deeptutor_integration` | `16c97743`, `83e8b6bc` | publication/retrieval tests | MEDIUM-HIGH | alias mapping/pairing |
| Verified publication/provenance | Thiện + integration work | ledger/context/full source | same family | 30/30 validator | HIGH for module, MEDIUM person |
| FastAPI/Streamlit integration | Thiện + team | `lms-dlu-demo` | vertical integration/UI commits | UI/router tests | MEDIUM | specific files/reviews |
| Docs/security/demo fixes | Team/aliases | reports, launcher, DPAPI/UI | post-benchmark dirty diff | historical acceptance | LOW-MEDIUM | must confirm |

## Mỗi thành viên phải bảo vệ được

### Hoàng Bình Quân

- **Kỹ thuật:** provider abstraction, bounded retries/error mapping, deterministic vs generative validation, candidate-first Quiz, all-or-nothing persistence, benchmark pairing.
- **Files/functions:** `quiz_service.py:generate_quiz`, `learning_generation.py`, `flashcard_service.py`, provider orchestrators.
- **Lỗi thực tế:** `answer_span_mismatch/answer_not_unique/empty_cloze` hoặc 429/413 separation.
- **Decision:** không nới grounding bằng semantic similarity; backend binds canonical answer.
- **Test:** mixed structural/semantic batch counters + no-invalid-persistence.

### Nguyễn Hồng Phúc Thọ

- **Kỹ thuật:** Moodle REST functions/capabilities, personal vs service token, enrollment authorization, same-origin download hardening, Docker/MariaDB.
- **Files/functions:** `moodle_trust.py:MoodleRest.call/download`, `course_query_auth.py`, compose.
- **Lỗi thực tế:** redirect/HTML login/non-PDF/unauthorized resource handling.
- **Decision:** backend live reauthorization thay vì tin frontend/cache.
- **Test:** `test_moodle_trust.py` và live cross-course 403.

### Lương Hữu Thiện

- **Kỹ thuật:** DeepTutor upstream vs used subset, CLI/worker boundary, immutable publication, hashes/manifest, retrieval/vector config, integration/release.
- **Files/functions:** `VerifiedPublicationService.publish/context`, `DeepTutorFullSourceAdapter`, `full_source_worker.execute`, `verified_context.build_context`.
- **Lỗi thực tế:** failed publication/orphan KB hoặc evidence snapshot/version traceability.
- **Decision:** physical KB per version + atomic activation/rollback.
- **Test:** publication lifecycle/context isolation/historical validator.

## Needs confirmation

Trước bảo vệ, nhóm ký một bảng một trang: alias Git ↔ thành viên; commits chính; reviewer/pair work; AI-assisted coding; uncommitted post-benchmark changes. Không sửa Git history để “làm đẹp”; bổ sung provenance document.

