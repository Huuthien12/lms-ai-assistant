# Root-cause analysis — RAG thấp hơn No-RAG (official-verified-28-r1)

## Executive summary

Phân tích này chỉ đọc artifact của run chính thức, dataset/protocol và mã nguồn hiện tại; không gọi lại Moodle, FAISS hay bất kỳ provider nào. Các con số `No-RAG=6.81/8`, `RAG=4.63/8`, chênh lệch khoảng `-2.19`, `2` cặp RAG tốt hơn, `3` ngang nhau và `11` kém hơn là **đầu vào do người yêu cầu cung cấp từ một AI evaluator**. Chúng không nằm trong artifact chính thức, chưa phải điểm chấm tay/giám khảo và không được sửa hay tái tính trong báo cáo này.

Kết luận kỹ thuật có thể bảo vệ là: RAG của LMS có tính nhất quán provenance giữa các model, nhưng nó là một chế độ trả lời **evidence-only** nghiêm ngặt. Trong ba ví dụ Gemini/Groq suy giảm được nêu cụ thể, raw response RAG trực tiếp từ chối vì “tài liệu truy xuất chưa đủ”, trong khi No-RAG trả lời bằng tri thức nền. Đây là bằng chứng trực tiếp về cơ chế tạo khác biệt đầu ra, **không** tự nó chứng minh rằng retriever đã lấy sai chunk.

Artifact chỉ lưu `chunk_ids`, scores, document version, hash prompt/snapshot và source metadata; không lưu `content` của retrieved chunk hoặc prompt nguyên văn. Dataset có evidence anchor chứng minh câu hỏi/reference answer đã được kiểm chứng với publication ACTIVE, nhưng không chứng minh ba chunk được chọn trong run lịch sử có chứa anchor đó. Vì vậy không thể claim-to-chunk trực tiếp hoặc quy kết lỗi retriever từ artifact này.

## Xác nhận input và tính tái lập

- Đọc `benchmark/runs-v2/official-verified-28-r1/`: 40 records, 33 success, 7 error; 4 sidecar RAG có event cuối `valid`, `target_count=5`, `provider_calls=5`.
- Bốn question ID: `int1339-v2-01`, `int1339-v2-02`, `int2001-v2-01`, `int2001-v2-02`; tất cả `VERIFIED_ACTIVE`.
- Mọi record có `temperature=0.1`, `max_tokens=1024`, timeout 180 s trong `generation_config`.
- Với từng câu RAG, mọi model nhận cùng `prompt_hash`, `snapshot_hash`, `chunk_ids` và `document_version_ids`. Ví dụ INT1339-02 dùng version `0e07529e8463445cba3b461a34306974` và cùng ba chunk ID cho cả năm target. Vì vậy khác biệt **giữa model trong cùng câu RAG** không do snapshot bị thay đổi theo model.
- `comparison_group_status=valid` chỉ chứng minh authorization/version/publication revalidation và provenance group hợp lệ; nó không đo groundedness hay relevance của evidence.

## Pipeline đang chạy thực tế

```text
Moodle resource
  -> normalizer / ingestion ledger / ACTIVE publication manifest
  -> LlamaIndex index của publication
  -> full_source_worker: vector-only similarity_top_k=5
  -> VerifiedPublicationService: kiểm manifest/hash/version/scope
  -> VerifiedRetrievalContext: sort score + giới hạn 32,000 ký tự
  -> GroundedChatService.prepare: clean, chống prompt override, top_k=3
  -> PreparedGroundedPrompt (JSON reference_data + system prompt evidence-only)
  -> DeepTutorProvider / worker / provider
  -> raw_response -> format/citation heuristic -> displayed_answer
  -> JSONL benchmark record + groups sidecar
```

Các điểm mã nguồn xác nhận:

- `deeptutor_integration/full_source_worker.py:32-46` dùng `index.as_retriever(similarity_top_k=5)`, có chú thích rõ plain vector, không query-fusion hay synthesis. Đây là LMS integration, không phải mô tả toàn bộ khả năng native/upstream DeepTutor.
- `deeptutor_integration/verified_publication.py:88-115` chỉ lấy publication ACTIVE trong scope đã authorize rồi xác thực raw chunks; `deeptutor_integration/verified_context.py:58-84` kiểm `chunk_id`, source ref, content hash, version và manifest.
- `deeptutor_integration/verified_context.py:87-93` sort theo retrieval score và giữ whole chunk trong ngưỡng 32,000 ký tự.
- `backend/services/ai/grounded_chat.py:57-121` sort lại, loại prompt override, `clean_context_text`, deduplicate theo text, rồi chọn tối đa `top_k=3`. Prompt chứa `reference_data` JSON và câu hỏi.
- `backend/services/ai/benchmark_v2.py:462-500` pin document/version theo dataset, capture một `PreparedGroundedPrompt` cho cả group, và reauthorize/revalidate trước/sau provider. `benchmark_v2.py:308-404` ghi hash/provenance append-only.
- `backend/services/ai/benchmark.py:52-79` lưu riêng raw và displayed output; `quality.py:11-59` chỉ làm heuristic format/citation/marker, không chấm semantic correctness.

Không có hybrid retrieval, reranker, query expansion, agent synthesis hoặc fallback model trong đường chạy benchmark này. `top_k=3` là default CLI tại `benchmark_v2.py:543-565`; protocol xác nhận pipeline `similarity_top_k=5 -> prepare(top_k=3)` tại `benchmark/evaluation-protocol-30-v2.md:16-23`.

## Prompt, cắt context và hậu xử lý

### CONFIRMED

System prompt tại `grounded_chat.py:94-106` yêu cầu model: chỉ giải thích điều có căn cứ trong `reference_data`, không ghép ý không liên quan, và “nếu thiếu căn cứ” phải nói rõ thay vì suy đoán. Nó cũng bắt citation `[Nguồn n]`. Do đó RAG khác về bản chất với No-RAG, nơi prompt chỉ có question và instruction chung (`benchmark_v2.py:144-152`; protocol dòng 9-14).

`clean_context_text()` có thể thay `(cid:n)` bằng `�` và loại orphan Markdown table separator (`context_text.py:16-58`); code không tự tái tạo công thức bị mất. Tuy nhiên artifact không lưu text trước/sau cleaning nên **không có bằng chứng** cleaning gây ra một câu trả lời suy giảm cụ thể.

`quality.py:45-59` thay displayed answer bằng fallback nếu raw response chứa internal marker như `reference_data`. Có ba success RAG có `raw_response != displayed_answer` trong run này:

| Câu | Target | Tác động xác nhận |
| --- | --- | --- |
| INT1339-02 | Ollama Qwen2.5 3B | Raw nhắc `reference_data`; displayed answer bị fallback. |
| INT2001-02 | Ollama Llama3.2 3B | Raw nhắc `reference_data`; displayed answer bị fallback. |
| INT2001-02 | Groq Qwen3.8 27B | Raw nhắc `reference_data`; displayed answer bị fallback. |

Phiếu review đã tạo trước đó dùng `raw_response`, không phải `displayed_answer`; vì vậy fallback **có ảnh hưởng production/UI**, nhưng không đủ để giải thích điểm AI evaluator nếu evaluator thực sự chấm raw response.

### UNVERIFIED

Không có `finish_reason`/dấu hiệu cắt output thống nhất ở Gemini/Groq trong artifact này; không thể quy suy giảm cho max token 1024. Ngưỡng 32,000 ký tự cũng tồn tại nhưng artifact không có độ dài/full text từng chunk, nên không thể biết có context nào bị cắt.

## Matched pairs và quan sát từng nhóm

Điểm mỗi pair từ AI evaluator không được ghi trong JSONL hay phiếu chấm manual hiện vẫn `PENDING_MANUAL_SCORING`. Bảng dưới giữ tách hai loại thông tin: điểm chỉ lặp lại khi người yêu cầu đã nêu rõ; các nhận xét còn lại là đọc raw response, không phải chấm lại.

| Câu | Target | Tín hiệu score được cung cấp | Quan sát artifact | Phân loại |
| --- | --- | --- | --- | --- |
| INT1339-01 | Qwen2.5 / Llama3.2 | Nằm trong “2 cặp RAG tốt hơn”, nhưng không có mapping score-model trong artifact | RAG trả định nghĩa bám sát reference và citation; No-RAG diễn giải tổng quát hơn. | CONFIRMED về khác biệt output; điểm tốt hơn: UNVERIFIED theo target. |
| INT1339-01 | Gemini / Groq | Không có score từng pair | RAG ngắn, đúng cấu trúc reference; No-RAG thêm tri thức/cụm từ ngoài tài liệu. | CONFIRMED về output; không kết luận score. |
| INT1339-02 | Gemini | No-RAG 8/8, RAG 3/8 (đầu vào báo cáo) | RAG nói retrieved document “chưa đủ”, không nêu hai loại hàm; No-RAG nêu built-in/user-defined đúng reference. | CONFIRMED refusal; LIKELY selected evidence/retrieval relevance gap. |
| INT1339-02 | Groq | No-RAG 8/8, RAG 3/8 (đầu vào báo cáo) | RAG dài hơn nhưng cũng từ chối, nêu định nghĩa/biến thay vì hai loại hàm; No-RAG nêu đúng hai loại. | CONFIRMED refusal; LIKELY selected evidence/retrieval relevance gap. |
| INT1339-02 | Qwen2.5 / Llama3.2 | Không có official score từng pair | Qwen raw nhầm global/local, rồi UI fallback; Llama có cùng nhầm lẫn. | CONFIRMED generation/hậu xử lý; không suy ra score. |
| INT2001-01 | Gemini | “suy giảm rõ” được cung cấp, không có số | RAG từ chối do không có định nghĩa; No-RAG nêu định nghĩa chuẩn ngành ngoài evidence. | CONFIRMED refusal; LIKELY selected evidence không đủ trực tiếp cho câu định nghĩa. |
| INT2001-01 | Groq | “suy giảm rõ” được cung cấp, không có số | RAG từ chối và chỉ mô tả model/CQRS/SOA/Clean Architecture; No-RAG trả định nghĩa khái quát ngoài evidence. | CONFIRMED refusal; LIKELY selected evidence không đủ trực tiếp. |
| INT2001-01 | Qwen2.5 / Llama3.2 | Không có official score từng pair | RAG không từ chối hoàn toàn nhưng chuyển sang list mô hình/phẩm chất, không có claim-to-chunk để xác nhận. | CONFIRMED lạc trọng tâm ở output; nguyên nhân evidence: UNVERIFIED. |
| INT2001-02 | Gemini | “suy giảm rõ” được cung cấp, không có số | RAG từ chối SoC/SRP; No-RAG trả diễn giải chung. | CONFIRMED refusal; LIKELY selected evidence không đủ trực tiếp. |
| INT2001-02 | Groq | “suy giảm rõ” được cung cấp, không có số | RAG từ chối, raw nhắc `reference_data` nên UI fallback; No-RAG trả định nghĩa chung. | CONFIRMED refusal + fallback; evidence cause: LIKELY. |
| INT2001-02 | Qwen2.5 / Llama3.2 | Không có official score từng pair | Qwen viết `SOP` thay vì SoC; Llama nhắc `reference_data` và UI fallback. | CONFIRMED generation/hậu xử lý; evidence cause: UNVERIFIED. |

Dataset evidence for INT1339-02 ghi rõ “Hàm thư viện có sẵn; Hàm do người dùng định nghĩa”; INT2001-01 ghi cấu trúc thành phần/quan hệ; INT2001-02 ghi SoC/SRP. Đây là bằng chứng các câu **đã xác minh ở cấp document/version**, không phải bằng chứng ba RAG chunks của lần chạy có chứa đúng các đoạn đó.

### Inventory 16 matched pairs

Artifact xác nhận đủ 16 pair `success/success` của bốn target dưới đây. Nó không chứa score AI evaluator từng pair, nên cột đánh giá chỉ nêu hiện tượng output, không bịa score hoặc nhãn suy giảm.

| Question | Qwen2.5 Ollama | Llama3.2 Ollama | Gemini Flash Lite | Groq Qwen3.8 |
| --- | --- | --- | --- | --- |
| INT1339-01 | RAG sát reference + citation | RAG sát reference, placeholder citation | RAG sát reference + citation | RAG sát reference + citation |
| INT1339-02 | RAG nhầm global/local, UI fallback | RAG nhầm global/local | RAG từ chối | RAG từ chối |
| INT2001-01 | RAG chuyển sang phẩm chất/list model | RAG chuyển sang list model | RAG từ chối | RAG từ chối |
| INT2001-02 | RAG dùng `SOP` thay SoC | RAG marker leak, UI fallback | RAG từ chối | RAG marker leak, UI fallback |

Mỗi ô trên được đối chiếu với No-RAG cùng target/câu trong artifact. Việc AI evaluator ghi 11 suy giảm, 3 ngang, 2 cải thiện chỉ có thể được phân tích ở mức aggregate cho đến khi file điểm/nhận xét từng response được nộp vào quy trình chấm tay và adjudication.

## Nguyên nhân phân loại theo bằng chứng

### CONFIRMED

1. **Ràng buộc evidence-only tạo khả năng từ chối.** Prompt và raw response Gemini/Groq trực tiếp cho thấy model tuân theo nhánh “thiếu căn cứ thì từ chối”. Đây giải thích cơ chế của các output suy giảm đã quan sát, không phải lỗi provider.
2. **Một prompt snapshot RAG được chia sẻ công bằng giữa model.** Hash/chunk/version bằng nhau theo từng câu; không có bằng chứng model nhận context khác nhau.
3. **Hậu xử lý fallback làm xấu output hiển thị trong ba RAG success.** Đây là lỗi presentation/guard interaction thực tế, tách biệt với retrieval quality.
4. **No-RAG có thể đúng nhờ tri thức nền ngoài Moodle.** Ví dụ No-RAG Gemini/Groq trả thuật ngữ/định nghĩa rộng hơn reference ở INT2001. Điều này là khác điều kiện thử nghiệm, không phải chứng cứ RAG sai.

### LIKELY

1. **Recall/ranking gap sau 5→3 chunk.** Dataset có anchor phù hợp nhưng Gemini/Groq vẫn từ chối trên cùng snapshot; vector retrieval chỉ đưa 5 candidate và prompt chỉ dùng top 3. Khả năng relevant span không lọt top 3 hoặc bị cạnh tranh bởi chunk lân cận là phù hợp với quan sát, nhưng không thể xác nhận khi không có chunk text lịch sử.
2. **Prompt grounding quá chặt cho benchmark so sánh quality tổng quát.** Nó làm model ưu tiên refusal thay vì dùng tri thức nền, trong khi No-RAG được phép làm ngược lại. Đây là khác biệt hợp lệ nếu mục tiêu là grounded answering, nhưng là confound khi diễn giải “RAG làm model kém hơn”.
3. **Citation/marker instruction làm tăng tải tuân thủ.** RAG phải đọc JSON evidence, chọn claim, và sinh citation đúng; No-RAG không có yêu cầu này. Một số response dùng `[Nguồn n]` hoặc format `[Nguồn 1, Nguồn 2]` không đúng parser, nhưng heuristic không phải semantic score.

### UNVERIFIED

- Chunk text bị cleaning/corruption, context bị cap 32k, hoặc model bị cắt output là nguyên nhân cho một pair cụ thể.
- Dataset reference answer sai hoặc quá hẹp: không có evidence để kết luận điều này và không được sửa dataset trong phân tích.
- AI evaluator phạt không công bằng câu trả lời ngắn/từ chối hoặc diễn đạt tương đương. Vì điểm chi tiết/comment không được lưu và chưa có hai người chấm, cần human review.

## Kiểm tra phương pháp chấm

- `evaluation_result_kind` trong mỗi record ghi rõ `format_and_citation_heuristic_not_semantic_accuracy`; `quality_status=failed` không phải là điểm 0/8.
- Các câu No-RAG đúng theo tri thức chuẩn nhưng không có source Moodle cần được người chấm phân biệt giữa factual correctness và groundedness. Protocol quy định groundedness/citation là metric riêng RAG, không được phạt No-RAG tự động (`evaluation-protocol-30-v2.md:31-44`).
- Các pair cần adjudication/human review trước khi đưa vào luận văn: mọi score AI-only, đặc biệt Gemini/Groq INT1339-02, INT2001-01, INT2001-02; ba pair fallback; các response có `[Nguồn n]`; và mọi pair bị xem là “đúng nhưng diễn đạt khác reference”.

## Khắc phục tối thiểu và thí nghiệm đối chứng (không áp dụng baseline)

1. Giữ baseline hiện tại nguyên trạng. Tạo run diagnostic mới, không resume/ghi đè, chỉ sau khi có quyền chạy.
2. Với các câu có refusal, lưu một **evidence snapshot an toàn** cho run mới: text đã gửi hoặc content hash + encrypted/local immutable snapshot; không ghi tài liệu vào public artifact. Điều này cho phép claim-to-chunk audit sau này.
3. Chạy ablation cùng model/câu/snapshot: `top_k=3` hiện tại so với candidate/selected count khác; không so điểm với baseline như cùng điều kiện.
4. Tách prompt “strict evidence-only refusal” khỏi prompt “answer then mark unsupported detail”. Đo factual score, groundedness và refusal rate riêng.
5. Sửa riêng guard presentation để model nói literal token `reference_data` không biến một câu trả lời học thuật thành fallback; kiểm thử ngoài benchmark baseline.

## Quyết định vận hành

Không có bằng chứng về vi phạm provenance, permission, publication version hay fairness snapshot giữa model. Vì vậy không cần dừng toàn bộ benchmark do lỗi integrity.

Tuy nhiên, **không nên diễn giải baseline hiện tại là “DeepTutor RAG làm chất lượng mô hình giảm”** trước khi có chấm tay mù/adjudication và một ablation có snapshot text audit được. Có thể tiếp tục thu thập baseline theo protocol, nhưng phải báo cáo song song: success rate, manual common score, RAG groundedness/citation, refusal rate và availability errors; không gộp chúng thành một accuracy duy nhất.
