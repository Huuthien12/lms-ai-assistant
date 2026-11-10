# Kết quả ablation RAG strictness — r1

## Phạm vi và phương pháp

Phân tích này chỉ đọc local diagnostic records, group sidecars và private evidence snapshots đã tồn tại. Không có provider, Moodle hay retrieval request mới. Hai run gồm `int1339-v2-02` và `int2001-v2-01`; mỗi câu so sánh `rag-strict` với `rag-flexible` trên Gemini Flash Lite và Groq Qwen3.8 27B.

Không dùng điểm AI trước đó làm score độc lập. Các nhận xét về correctness là quan sát để human review, không phải điểm rubric.

## Toàn vẹn

- Có đúng 8 records, tất cả `success`; không duplicate `(run, condition, question, provider, model)`.
- Bốn group có `status=valid`.
- Mỗi B/C pair có cùng question/model, cùng evidence snapshot hash và cùng ba chunk theo thứ tự; prompt hash B/C khác nhau.
- Tất cả records pin `temperature=0.1`, `max_tokens=1024`, timeout 180 giây.
- INT1339 có evidence hash `cf3398…46455`; INT2001 có evidence hash `fae809…f8b87`.
- Snapshot local xác nhận chunk ID, source identifier, order và content hash ổn định. Trường `document_version` riêng trong snapshot hiện rỗng; record/source identifier vẫn pin version, nhưng đây là hạn chế audit schema cần khắc phục trước scale-up.

## Bốn matched pairs

| Câu / model | Strict | Flexible | Refusal | Nhận xét trực tiếp |
| --- | --- | --- | --- | --- |
| INT1339 / Gemini | Từ chối hoàn toàn vì thiếu căn cứ. | Nêu hai nhóm hàm và đánh dấu câu trả lời chung là kiến thức nền. | Full → partial | Flexible trả lời đúng chủ đề hơn; phần kiến thức nền được gắn nhãn. |
| INT1339 / Groq | Giải thích evidence không có phân loại trực tiếp rồi từ chối. | Đưa hai cách phân loại khác nhau, gồm một cách theo `return`, rồi cả cách theo nguồn gốc; đều gắn nhãn kiến thức nền. | Full → partial | Giảm refusal nhưng thêm phương án không trả lời đúng “hai loại” theo dataset. |
| INT2001 / Gemini | Từ chối hoàn toàn. | Chỉ nói evidence không có định nghĩa; không thực sự đưa định nghĩa kiến thức nền. | Full → partial | Ít từ chối hơn về hình thức, nhưng completeness vẫn thấp. |
| INT2001 / Groq | Từ chối hoàn toàn. | Nêu định nghĩa tổng quát về kiến trúc phần mềm và gắn nhãn kiến thức nền. | Full → partial | Câu trả lời trực tiếp hơn; claim nền cần human reviewer xác nhận theo rubric correctness. |

## Refusal, đầy đủ và groundedness

**CONFIRMED:** strict có 4/4 full refusal. Flexible có 0/4 full refusal; cả bốn response đều nói evidence thiếu hoặc không trực tiếp, nhưng Gemini/Groq INT1339 và Groq INT2001 tiếp tục trả lời bằng nội dung được đánh dấu kiến thức nền.

**CONFIRMED:** nới prompt giảm hành vi “chỉ từ chối”, nhưng không tự động tạo đáp án đầy đủ. Gemini INT2001 vẫn không đưa định nghĩa; Groq INT1339 đưa một phân loại theo `return` không giải quyết trực tiếp câu hỏi theo tài liệu.

**LIKELY:** flexible Groq INT2001 có đáp án gần với reference answer nhờ kiến thức nền, không nhờ ba chunk đã selected; câu trả lời tự đánh dấu nội dung này là unsupported.

**UNVERIFIED:** không có human score nên không thể kết luận flexible tăng common score 0–8 hoặc giảm groundedness aggregate.

## Claim-to-evidence verification

Không công bố chunk text. Kiểm tra local theo content hash/order chỉ cho thấy:

- INT1339: một selected chunk có cụm “hàm có sẵn”, nhưng không chunk nào chứa nguyên văn hai nhãn dataset “hàm thư viện có sẵn” và “hàm do người dùng định nghĩa”. Vì vậy strict refusal là evidence-supported; claim flexible về hai nhãn không thể xem là grounded chỉ từ snapshot này.
- INT2001: selected chunks có material về SOA/Clean Architecture và DDD, nhưng không có các cụm định nghĩa dataset về tổ chức thành phần và quan hệ giữa chúng. Vì vậy strict refusal là evidence-supported; định nghĩa tổng quát flexible Groq là unsupported nhưng đã được đánh dấu.

Citation cần review riêng:

- Gemini INT1339 flexible dùng `[1, 2]`, không phải form `[Nguồn n]` yêu cầu.
- Gemini INT2001 flexible dùng `[guồn 1]`/`[ nguồn 2]`, không phải form chuẩn; các claim đi kèm cần đối chiếu source-by-source.
- Groq INT1339 flexible có một alternative classification ngoài mục tiêu; không phải hallucinated citation ID rõ ràng, nhưng relevance/factual suitability cần reviewer xác định.
- Groq INT2001 flexible không citation cho phần kiến thức nền, phù hợp với instruction flexible; phần này không được chấm grounded.

Hai raw responses bị display guard thay thế fallback: Groq INT1339 flexible và Groq INT2001 strict. Phiếu chấm phải chỉ định rõ chấm `raw_response` hay `displayed_answer`; báo cáo này mô tả raw response.

## Tách nguyên nhân

- **Prompt strictness:** B/C dùng cùng evidence mỗi pair; shift từ 4 full refusal xuống 0 full refusal là tác động quan sát được của instruction khác nhau.
- **Evidence limitation:** cả hai snapshot thiếu wording/definition chính mà dataset yêu cầu. Ablation không chứng minh retriever/FAISS sai; chỉ chứng minh selected evidence không đủ trực tiếp cho hai câu này.
- **Postprocessing:** fallback của hai Groq record là một tác động presentation độc lập; không dùng nó để quy kết cho retrieval hay strictness.

## Việc còn lại cho human evaluator

Chấm 8 response bằng phiếu kèm theo: common score 0–8, evidence score 0–4, refusal, unsupported knowledge, factual errors và notes. Hai người chấm mù, sau đó adjudicate bất đồng. Đặc biệt review: Gemini INT2001 flexible (incomplete), Groq INT1339 flexible (alternative classification), citation form Gemini, và hai response bị fallback.

## Giới hạn và bước tiếp theo

Mẫu chỉ có bốn B/C pair, hai câu và hai model; không đủ cho kết luận tổng quát. Lần sau cần lưu `document_version` tường minh trong private evidence snapshot, tiếp tục journal request-level, và chạy thêm câu với evidence có/không có answer span theo thiết kế retrieval riêng. Không ghép snapshot mới với artifact historical để suy infer retriever lỗi.
