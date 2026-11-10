# 10. Team contribution and defense preparation

## Attribution rule

The allocation below combines the team’s declaration, selected Git commits, active modules and tests. Git author is not complete proof of labor; AI-assisted coding, review, debugging and dirty working-tree changes require member confirmation [FR-060](12-final-evidence-index.md#fr-060--git-evidence).

## Contribution matrix

| Member | Work | Module/file | Techniques | Git/test evidence | Result | Verification | Needs confirmation |
|---|---|---|---|---|---|---|---|
| Hoàng Bình Quân | provider orchestration, grounded generation | `backend/services/ai/*provider*`, `grounded_chat.py`, `learning_generation.py` | async provider, bounded retry, error taxonomy, prompt/evidence contract | provider/AI tests; selected commits | Groq/Ollama path, safe errors | HIGH module / MEDIUM authorship | post-benchmark dirty changes |
| Quân | Quiz/Flashcard | `quiz_service.py`, `flashcard_service.py`, learning routers/repos | candidate-first binding, structural/semantic validation, all-or-nothing, deterministic grading | `ef426c35`, `99522c07`, regression reports | successful historical Quiz runs; Flash mixed | HIGH | exact AI-assisted/pair work |
| Quân | AI evaluation | benchmark/evaluation scripts/reports | paired targets, blinding, rubric, kappa, adjudication | locked A/B hashes/reports | 69 reviews/32 pairs | MEDIUM-HIGH | coordinator/evaluator division |
| Nguyễn Hồng Phúc Thọ | Moodle deployment/data | `docker/moodle`, `moodle_trust.py`, adapter/policy | Docker/MariaDB, External Services, token/capability, course/enrollment/resource | `40623b9b`, 19 trust tests | Moodle 4.5.15 and verified API path | HIGH | production/demo account setup |
| Thọ | secure download/scope | `MoodleRest`, `download`, `course_query_auth.py` | same-origin, no redirect, MIME/size, fail closed | auth/download tests | backend authorization | HIGH module | live A/B/L E2E |
| Thọ | upload/sync UX | Moodle resource workflow, discovery UI | lecturer workflow, manual sync, permission evidence | source/docs | implemented pathway | MEDIUM | exact UI/config commits |
| Lương Hữu Thiện | DeepTutor research/fork | submodule, configs, CLI adapter | upstream architecture, KB CLI, model/embedding config | gitlink/config, integration commits | actual DeepTutor subset documented | MEDIUM-HIGH | alias mapping/submodule dirty state |
| Thiện | verified publication/retrieval | `verified_publication.py`, `full_source_adapter.py`, `full_source_worker.py`, `verified_context.py` | immutable versions, ledger, SHA-256, manifest, vector retrieval | `16c97743`, `83e8b6bc`, validator | 6 ACTIVE publications/verified context | HIGH module / MEDIUM person | pair/review history |
| Thiện | system integration/UI/release | FastAPI/Streamlit/launcher/reports | orchestration, course→KB, provenance UI, runtime integration | integration/UI commits, reports | end-to-end architecture | MEDIUM | dirty snapshot ownership |

## Hoàng Bình Quân

### Must explain

- deterministic vs LLM responsibilities;
- candidate-first answer binding and why backend cannot “repair” a semantically wrong stem;
- structural vs semantic rejection and all-or-nothing persistence;
- 422 vs 413/429/502 and bounded retry;
- paired benchmark target matching, AI-assisted review and missing evidence.

### Classes/functions

`QuizService.generate_quiz`, answer candidate extraction/binding/validators, `LearningGenerationService.generate_quiz/generate_flashcards`, provider orchestrators, `QuizRepository.submit`.

### Design decision/error/test

- Decision: canonical backend answer + model-generated stem/distractors.
- Error: `answer_span_mismatch`, `answer_not_unique` or `empty_cloze`; explain root cause and fail-closed fix.
- Test: mixed structural/semantic batch with no-invalid-persistence.

### Likely defense questions

Why exact match is not semantic correctness; why no infinite retry; why 6/6 does not prove quality; how provider failure is excluded from accuracy; why RAG delta is not causal.

### Proof of understanding

Open one validator and one failing fixture, predict output/status/counters before running it, and explain one historical telemetry row without exposing prompt/evidence.

## Nguyễn Hồng Phúc Thọ

### Must explain

- Moodle 4.5.15 deployment, DB metadata vs filedir;
- personal token vs restricted capability service;
- exact active functions and permissions;
- course/resource/document identity and backend reauthorization;
- bytes download and absence of byte-cache;
- upload/update/delete and manual/on-demand sync.

### Classes/functions

`MoodleRest.call`, `_identity`, `_courses`, `discover`, `download/_download_resource`, `scan_course`, `MoodlePublicationAdapter.sync/sync_document`.

### Design decision/error/test

- Decision: REST authorization rather than direct Moodle DB access.
- Error: redirect/HTML login/non-PDF/oversize/unauthorized file handling.
- Test: Moodle trust focused suite plus live cross-course 403.

### Likely defense questions

Why CORS is not authorization; how file metadata differs from content; why `core_course_get_contents` is not active resource call; what happens on token expiry; how Moodle school deployment differs.

### Proof of understanding

Demonstrate sanitized site info/course list/resource metadata, then explain the exact source lines that reject a forged course/document and the expected safe status.

## Lương Hữu Thiện

### Must explain

- upstream agent architecture vs actual used subset;
- why config hybrid but worker vector-only;
- embedding/chunk/top_k actual values;
- source/artifact/chunk hashes and immutable version lifecycle;
- physical KB publication/manifest verification and rollback;
- byte download vs artifact/KB reuse.

### Classes/functions

`DeepTutorFullSourceAdapter.publish/retrieve`, `full_source_worker.execute`, `VerifiedPublicationService.publish/context/validate_learning_context`, `build_context`, `DocumentNormalizer.normalize`.

### Design decision/error/test

- Decision: physical KB per immutable document version + atomic activation.
- Error: publication failure leaving non-ACTIVE-referenced KB or evidence/version traceability.
- Test: publish replacement failure preserves old ACTIVE; cross-course chunk rejection.

### Likely defense questions

Why not full agent loop; how exact file/version is proven; what two non-ACTIVE KB dirs mean; whether FAISS/hybrid is really active; why a valid hash does not prove an answer.

### Proof of understanding

Trace one metadata-only resource through source hash, artifact hash, document version, physical KB, manifest and verified context, then explain where semantic human review remains necessary.

## Member confirmation artifact

Before submission, create and sign a one-page table mapping Git aliases, commits, files, tests, review/debug work and AI assistance. Do not rewrite history or assign authorship merely to balance workload.

