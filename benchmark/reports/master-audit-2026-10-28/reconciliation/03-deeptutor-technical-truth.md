# 03. DeepTutor technical truth

## Ba lớp phải tách

| Lớp | Nội dung | Quyền tác giả/đóng góp |
|---|---|---|
| DeepTutor upstream | agent-native runtime, tools/capabilities, Knowledge Center, Static Knowledge Grounding, Dynamic Personal Memory, CLI/API/web, multi-engine RAG | upstream/open-source |
| Fork/submodule | revision `a6731a4...`, local settings/patch history | nhóm tùy biến theo commit evidence; dirty state chưa xác minh |
| Ứng dụng nhóm | Moodle trust/scope, immutable publication, adapter/worker, provenance, AI/Quiz/Flashcard, FastAPI/Streamlit/storage | đóng góp tích hợp chính |

## DeepTutor upstream

Source/docs trong revision mô tả agent loop: message/context → LLM decision → tool call → observation → tiếp tục hữu hạn → final answer. Knowledge Center quản lý knowledge bases và hỗ trợ các engine LlamaIndex, PageIndex, GraphRAG, LightRAG và các nguồn khác. Static Knowledge Grounding và Dynamic Personal Memory là ý tưởng/capability upstream; CLI/API/backend/frontend/workspace/provider catalog cũng là framework có sẵn.

Không có bằng chứng active demo chạy full TutorBot/Deep Solve/native Quiz agent, native web, multi-agent loop hoặc Dynamic Personal Memory.

## Actual integration path

```text
versioned Markdown
  → DeepTutorFullSourceAdapter
  → DeepTutor CLI create KB
  → persisted LlamaIndex/docstore
  → full_source_worker
  → vector retriever similarity_top_k=5
  → manifest/hash/version verification
  → VerifiedContext
  → application Groq/Ollama provider
```

Config actual [FR-020/021](12-final-evidence-index.md#fr-020--deeptutor-revision-and-config):

| Parameter | Actual evidence | Interpretation |
|---|---|---|
| embedding | `nomic-embed-text:latest` | Ollama embedding endpoint |
| dimension | 768 | model catalog |
| chunk size/overlap | 512/50 | LlamaIndex settings snapshot |
| top_k | 5 | config and worker call |
| retrieval profile config | `hybrid` | capability/config only |
| worker behavior | vector-only | actual active integration |

Báo cáo phải viết: **“Worker integration hiện truy xuất vector top-5; profile DeepTutor có cấu hình hybrid nhưng native hybrid query pipeline không được gọi trong đường demo này.”**

## Course/KB/publication mapping

- Moodle course resolves canonical application course/KB.
- Mỗi immutable document version được publish thành physical `vl-*` KB.
- `VerifiedPublicationService` giữ ledger PENDING/ACTIVE/FAILED/SUPERSEDED/DELETED.
- Retrieval chỉ lấy ACTIVE versions trong authorized course/document scope.
- Raw nodes phải khớp manifest membership, source ref, source/artifact/content hashes và index version.

KB create/list/info/search là capability CLI; active retrieval dùng worker load index trực tiếp để lấy node/score/metadata. Không gọi filename là strong identifier.

## Làm sao chứng minh đúng file upload

1. **Đúng quyền:** personal Moodle identity + live enrollment/course/capability decision.
2. **Đúng tài liệu/phiên bản:** resource/document ID, source bytes SHA-256, normalized artifact SHA-256, immutable publication version, physical KB, chunk manifest/hash.
3. **Đúng nội dung câu trả lời:** chưa tự động được chứng minh bởi hai lớp trên; cần claim-to-evidence review/human expertise.

Hash không chứng minh PDF→Markdown fidelity 100%; manifest không chứng minh retrieved chunk đủ cho câu hỏi; filename citation không chứng minh mọi claim đúng.

## Tại sao kiến trúc này hợp lý

- Giữ Moodle là source of truth về người dùng/course/resource.
- Reuse DeepTutor KB/index thay vì viết vector stack mới.
- Thêm policy/provenance bên ngoài LLM để fail closed và hỗ trợ rollback.
- Dùng deterministic workflow cho demo thay vì agent loop khó tái lập và khó khóa scope.
- Đổi lại, không có full personalization/agent autonomy/native hybrid; storage theo version tăng và cần lifecycle policy.

## Patch/đóng góp nhóm

Git history cũ ghi các patch Windows/CLI, Vietnamese handling và provenance metadata; repository root bổ sung trust/publication/worker/context. Submodule internal dirty state chưa đọc được nên không khẳng định toàn bộ patch hiện hành. Mọi bảng contribution phải kèm commit/test/member confirmation [FR-060](12-final-evidence-index.md#fr-060--git-evidence).

## Trạng thái

**IMPLEMENTED:** CLI/KB, LlamaIndex persistence, vector retrieval, course/version/manifest verification.  
**PARTIAL:** fork provenance/reproducibility, semantic claim validation, operational cleanup.  
**NOT IMPLEMENTED in demo:** full native agent loop, Dynamic Personal Memory, native multi-engine hybrid/GraphRAG/PageIndex flow.  
**OUT OF SCOPE before defense:** xây lại full DeepTutor.

