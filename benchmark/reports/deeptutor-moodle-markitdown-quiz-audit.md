# Audit MarkItDown và Quiz (offline)

## Kết luận

**CONFIRMED — MarkItDown được gọi thật trong Moodle PDF ingestion và đã tạo các publication ACTIVE hiện tại.** Đây không chỉ là dependency: `DocumentNormalizer` ghi `markitdown-pdf-v1` cho PDF và ledger có sáu publication ACTIVE cùng normalizer version đó (ba INT1339, ba INT2001).

Tuy vậy, **chưa có bằng chứng rằng MarkItDown là nguyên nhân trực tiếp của các lỗi Quiz `answer_not_unique` hoặc `empty_cloze` đã quan sát**. Các lỗi này được phát hiện ở tầng semantic validation, sau provider và sau option assembly. Chất lượng text đầu vào có thể làm giảm số candidate tốt, nhưng không thể suy ra quan hệ nhân quả từ các lỗi đó.

## Luồng thực tế

1. `MoodleAdapter.get_source_document` tải bytes PDF, kiểm tra header `%PDF-`, rồi tạo `SourceDocument`.
2. `moodle_ingestion_router.ingest_moodle_resource` gọi `DocumentNormalizer.normalize`.
3. Với PDF, `DocumentNormalizer._normalize_binary` ghi bytes vào temporary file và gọi `MarkItDown().convert(...).text_content`; Markdown nhận version `markitdown-pdf-v1`.
4. `VerifiedPublicationService.publish` hash artifact Markdown, materialize một file `.md` riêng theo document version, và gọi `DeepTutorFullSourceAdapter.publish`.
5. `full_source_worker` dùng index LlamaIndex tồn tại để lập manifest raw chunks. Khi phục vụ, nó vector-retrieve top 5; `verify_raw_chunks` chỉ nhận chunk khớp manifest/hash/version ACTIVE và `build_context` giữ whole verified chunks trong giới hạn 32,000 ký tự.
6. Quiz nhận `VerifiedLearningContext`; `_evidence_snapshot` tách evidence, `_answer_span_snapshot` chọn spans verbatim, rồi `generate_grounded_quiz` gửi candidate đã bind cho từng câu. Semantic validator kiểm tra evidence/span/option trước persistence.

## Bằng chứng ACTIVE và artifact cục bộ

Ledger ACTIVE ghi `normalizer_version=markitdown-pdf-v1`, `index_provider=llamaindex`, source/artifact hashes, index version và chunk manifest cho cả sáu publication. INT1339 có:

| Tài liệu | Chunk manifest | Markdown artifact khớp hash ledger | Quan sát riêng tư |
| --- | ---: | --- | --- |
| Chuong 1.pdf | 19 | Có | 32 token `CID`; không có replacement character |
| Chuong 2.pdf | 8 | Có | Không có `CID` hay replacement character |
| Chuong 3.pdf | 22 | Có | Không có `CID` hay replacement character |

Kiểm tra không xuất nội dung tài liệu: các token Python đại diện (`def`, `return`, `break`, `continue`, `len`, `print`, `range`) vẫn xuất hiện ở những chapter có liên quan. Điều này không chứng minh đầy đủ fidelity của PDF, nhưng phủ định một lỗi mất toàn bộ code/thuật ngữ ở các artifact đã kiểm tra.

Runtime hiện chỉ lưu Markdown, ledger và locks; không có PDF gốc cục bộ. Vì quy trình này không gọi Moodle, không thể đối chiếu chữ-by-chữ PDF nguồn với Markdown để kết luận token `CID` là mất glyph hay nội dung vốn có. `CID` là rủi ro chất lượng evidence cần kiểm tra bằng một bản PDF nguồn được cấp riêng trong một audit có kiểm soát, không phải lý do để re-index ACTIVE ngay bây giờ.

## Phân loại lỗi Quiz

| Lỗi | Tầng phát hiện | Diễn giải |
| --- | --- | --- |
| `answer_span_mismatch` | Provider output / semantic validation | Correct option Groq khác canonical span ngoài khác biệt presentation vô hại. Không phải lỗi FAISS hay MarkItDown theo bằng chứng hiện có. |
| `answer_not_unique` | `_validated_grounding` | Validator đếm occurrence của correct option trong selected evidence. Lỗi historical có thể do option/provider output hoặc assembly/span selection; không có chứng cứ nó do PDF extraction. Candidate-first hiện buộc correct option khớp span đã verified. |
| `empty_cloze` | `_validated_grounding` | Correct answer phủ hết evidence unit, làm cloze rỗng. Đây là lỗi shape của span/evidence và validator; hiện extraction bỏ candidate bằng toàn evidence unit. |

Không có bước nào trong retrieval hoặc Quiz gọi MarkItDown lại: nó chỉ chạy lúc normalize trước publication/indexing. Do đó một lỗi đã xảy ra trong generation/validation không thể được gán cho MarkItDown nếu không có đối chiếu source PDF cụ thể.

## Kiểm thử offline

- `tests/test_document_normalizer.py`: **PASS** — 9 tests, 3 subtests. Xác nhận conversion PDF/DOCX/PPTX qua MarkItDown, hash source và normalizer version.
- Focused Quiz semantic regression (`answer_not_unique`, `empty_cloze`, span/binding): **PASS một phần** — 2 test được lọc chạy xong. Chạy nguyên `tests/ai/test_quiz_semantic_grounding.py` bị treo trong môi trường hiện tại sau 60 giây, không có failure output; vì vậy không ghi PASS cho toàn suite.

Không có re-index, thay parser, Moodle call, retrieval mới, Groq call hay thay đổi benchmark trong audit này.

## Quyết định

**NO CHANGE.** Giữ publication ACTIVE. Chỉ cân nhắc experiment parser/re-index riêng sau khi có PDF nguồn được phép dùng, baseline conversion snapshot, và rollback bằng publication version mới; không ghi đè index ACTIVE.
