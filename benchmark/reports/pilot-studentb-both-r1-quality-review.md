# Đánh giá sơ bộ pilot `pilot-studentb-both-r1`

Ngày đánh giá: 2026-10-24  
Phạm vi: 16 response của `qwen2.5:3b` và `llama3.2:3b`, hai điều kiện `rag`/`no-rag`, bốn câu hỏi thuộc INT1339 và INT2001.

> **Lưu ý:** toàn bộ điểm dưới đây là **điểm gợi ý do máy đánh giá**, không phải điểm chính thức của giảng viên. Cần hai người chấm độc lập và bước adjudication theo protocol trước khi dùng trong luận văn.

## Cách đọc điểm

- `FC/R/C/CP`: factual correctness, relevance, clarity, completeness; mỗi mục 0–2.
- `Chung`: tổng bốn mục, tối đa 8.
- `G/Cit`: groundedness và citation correctness, chỉ áp dụng cho RAG; mỗi mục 0–2.
- Citation được chấm thận trọng: artifact chỉ lưu source metadata và chunk ID, không lưu nguyên văn từng retrieved chunk. Vì vậy một citation đúng cú pháp và đúng tài liệu vẫn cần người chấm mở snapshot/chunk để xác nhận quan hệ chính xác giữa claim và chunk.
- Chấm nội dung dựa trên `raw_response`. `displayed_answer` chỉ được dùng để kiểm tra hành vi hiển thị/fallback.

## Kiểm tra provenance trước khi chấm

- Event cuối của cả 8 comparison group trong bốn file `.groups.jsonl` đều là `status=valid`; mỗi file hiện có đúng một event cho mỗi câu. Không có group stale bị đưa vào bảng.
- Cả 16 record có `status=success`; đây chỉ là trạng thái provider, không phải độ đúng ngữ nghĩa.
- Trong từng group RAG, hai model nhận cùng `prompt_hash`, `snapshot_hash`, thứ tự `chunk_ids` và `document_version_ids`.
- INT1339 dùng version `0e07529e8463445cba3b461a34306974`; INT2001 dùng version `0a3bf817937244658bd845ce8b951697`. Source metadata của từng record đều thuộc đúng khóa học/câu hỏi tương ứng.
- Bốn câu trong pilot đều có `reference_answer_status=VERIFIED_ACTIVE`; không có câu `NEEDS_MANUAL_REVIEW` trong pilot này.

## Bảng 16 kết quả

| # | Câu | Điều kiện | Model | Tóm tắt raw response | FC/R/C/CP | Chung | G/Cit | Nhận xét sơ bộ |
|---:|---|---|---|---|---|---:|---|---|
| 1 | INT1339-01 | No-RAG | Qwen | Đồng nhất khái niệm hàm với `docstring` | 0/1/2/0 | 3 | NA/NA | Sai trọng tâm định nghĩa; heuristic `passed` nhưng nội dung sai. |
| 2 | INT1339-01 | No-RAG | Llama | Hàm thực hiện hành động, có tham số/giá trị trả về | 1/2/2/1 | 6 | NA/NA | Đúng một phần, thiếu đặc điểm được đặt tên và gọi nhiều lần. |
| 3 | INT1339-01 | RAG | Qwen | Khối lệnh hoàn chỉnh, được đặt tên, gọi nhiều lần; `[Nguồn 2]` | 2/2/2/2 | 8 | 2/1 | Khớp reference/evidence. Citation hợp lệ về cú pháp và source ordinal; cần mở chunk 2 để xác nhận claim-to-chunk. |
| 4 | INT1339-01 | RAG | Llama | Định nghĩa gần đúng nhưng gọi hàm là “module”; `[Nguồn n]` | 1/2/2/2 | 7 | 1/0 | Có grounding cho ý chính; `module` là thuật ngữ sai và placeholder không trỏ tới nguồn thật. |
| 5 | INT1339-02 | No-RAG | Qwen | Phân loại `def` và lambda | 0/2/2/0 | 4 | NA/NA | Không khớp hai loại trong tài liệu: thư viện có sẵn và người dùng định nghĩa. |
| 6 | INT1339-02 | No-RAG | Llama | Phân loại hàm thủ tục và phương thức đối tượng | 0/2/2/0 | 4 | NA/NA | Trả lời trực tiếp nhưng sai theo reference. |
| 7 | INT1339-02 | RAG | Qwen | “hàm cục bộ/toàn cục”, có `reference_data`, `[Nguồn 1]` | 0/2/1/0 | 3 | 0/0 | Nhầm hàm với phạm vi biến; claim trái evidence. Raw bị bộ hiển thị thay bằng fallback vì rò rỉ marker nội bộ. |
| 8 | INT1339-02 | RAG | Llama | “hàm toàn cục/cục bộ (global/local variable)”; `[Nguồn n]` | 0/2/1/0 | 3 | 0/0 | Nhầm hàm với biến và citation placeholder. |
| 9 | INT2001-01 | No-RAG | Qwen | Tổ chức/cấu trúc thành phần, dữ liệu và tương tác | 2/2/2/1 | 7 | NA/NA | Đúng định nghĩa cốt lõi; thiếu các quyết định mức cao về trách nhiệm/giao tiếp/triển khai. |
| 10 | INT2001-01 | No-RAG | Llama | Mô hình tổng quan về thành phần, giao tiếp và tương tác | 2/2/2/1 | 7 | NA/NA | Đúng cốt lõi, còn khái quát so với reference. |
| 11 | INT2001-01 | RAG | Qwen | Nhấn mạnh linh hoạt/bảo trì; liệt kê Clean Architecture, SOA và lặp Clean Architecture | 1/1/1/0 | 3 | 0/0 | Không nêu đúng định nghĩa evidence; phân loại/use case thêm vào chưa được evidence excerpt chứng minh. |
| 12 | INT2001-01 | RAG | Llama | Phân chia thành phần rồi mở rộng Read/Write Model, Event Sourcing, Clean Architecture, Microservices | 1/1/1/1 | 4 | 0/0 | Có ý tổ chức thành phần nhưng dài và thêm nhiều phân loại không có căn cứ trong evidence đã lưu; không citation. |
| 13 | INT2001-02 | No-RAG | Qwen | SoC tách mối quan tâm; SRP mỗi lớp/hàm có một trách nhiệm | 1/2/2/1 | 6 | NA/NA | Cơ bản đúng, nhưng chưa nêu chuẩn “một lý do để thay đổi”. |
| 14 | INT2001-02 | No-RAG | Llama | Gọi SoC là SOA; mô tả SRP dài | 1/1/1/1 | 4 | NA/NA | Ý chính một phần đúng; nhầm viết tắt và có nhiều diễn giải thừa/tuyệt đối. |
| 15 | INT2001-02 | RAG | Qwen | SoC đúng ý; đổi SRP thành `SRO`; dùng `[Nguồn 1]` | 1/2/2/1 | 6 | 1/1 | Ý chính gần evidence nhưng sai thuật ngữ lặp lại; citation đúng cú pháp, cần xác nhận chunk 1. |
| 16 | INT2001-02 | RAG | Llama | Gọi SoC là SOA, SRP thành SR; gắn vào Clean Architecture; `[Nguồn n]` | 1/1/1/1 | 4 | 1/0 | Ý cốt lõi có phần phù hợp; nhãn thuật ngữ và attribution kiến trúc chưa được excerpt chứng minh; placeholder vô hiệu. |

## So sánh cặp RAG/No-RAG

Mỗi so sánh dưới đây giữ nguyên `question_id` và model. Chênh lệch là điểm chung 0–8, không cộng điểm evidence riêng của RAG.

| Câu | Model | No-RAG | RAG | Chênh lệch | Kết luận sơ bộ |
|---|---|---:|---:|---:|---|
| INT1339-01 | Qwen | 3 | 8 | +5 | RAG tốt hơn rõ rệt; đưa câu trả lời về đúng định nghĩa trong tài liệu. |
| INT1339-01 | Llama | 6 | 7 | +1 | RAG đầy đủ hơn nhưng sinh lỗi thuật ngữ `module` và citation placeholder. |
| INT1339-02 | Qwen | 4 | 3 | -1 | RAG kém hơn; model không dùng đúng evidence và nhầm hàm với biến. |
| INT1339-02 | Llama | 4 | 3 | -1 | RAG kém hơn; cùng lỗi nhầm hàm với biến. |
| INT2001-01 | Qwen | 7 | 3 | -4 | RAG kém hơn rõ rệt; câu trả lời chuyển sang phẩm chất/phân loại kiến trúc không trả lời đúng định nghĩa. |
| INT2001-01 | Llama | 7 | 4 | -3 | RAG kém hơn; mở rộng danh sách kiến trúc thiếu bằng chứng và quá dài. |
| INT2001-02 | Qwen | 6 | 6 | 0 | Chưa thể kết luận cải thiện; RAG thêm citation nhưng sinh `SRO`. |
| INT2001-02 | Llama | 4 | 4 | 0 | Chưa thể kết luận; RAG vẫn nhầm viết tắt và thêm attribution chưa kiểm chứng. |

Điểm chung trung bình gợi ý: Qwen No-RAG `5.00`, Qwen RAG `5.00`; Llama No-RAG `5.25`, Llama RAG `4.50`. Mẫu chỉ có bốn câu, nên các số này không đủ để suy rộng hiệu quả RAG hoặc xếp hạng model.

Điểm evidence RAG gợi ý: Qwen `5/16` (trung bình `1.25/4`), Llama `2/16` (trung bình `0.50/4`). Điểm citation hiện mang tính bảo thủ vì artifact không chứa nguyên văn từng retrieved chunk.

## Phân tích lỗi và nguyên nhân khả dĩ

### Citation placeholder `[Nguồn n]`

Xuất hiện ở ba raw response RAG: Llama INT1339-01, Llama INT1339-02 và Llama INT2001-02. Đây là lỗi **model generation/tuân thủ định dạng** có bằng chứng trực tiếp: model chép placeholder thay vì thay `n` bằng số nguồn. Evaluator hiện phát hiện đúng là `citation_status=missing`; không có bằng chứng đây là lỗi retrieval.

Qwen INT1339-02 dùng `[Nguồn 1]` đúng cú pháp nhưng claim sai và có marker `reference_data`. Citation validator chỉ kiểm tra hình thức/ordinal, nên không thể coi `citations_valid=true` là citation đúng về ngữ nghĩa. Đây là giới hạn của **evaluation heuristic**; việc hiển thị fallback là đúng theo rule chống rò rỉ marker, nhưng câu fallback nói “từ các đoạn trích này” dễ bị hiểu nhầm thành thiếu evidence.

### Nhầm hàm với biến

Cả hai model ở RAG INT1339-02 trả lời local/global function/variable, trong khi evidence chuẩn ghi rõ “hàm thư viện có sẵn; hàm do người dùng định nghĩa”. Vì cùng snapshot tạo được câu đúng ở INT1339-01 nhưng cả hai model cùng sai ở câu 02, có hai khả năng cần kiểm chứng: retrieved top-3 chứa đoạn về phạm vi biến lấn át đoạn đúng (**retrieval/context ranking**) hoặc prompt/context khiến model chọn sai đoạn (**model generation**). Artifact không lưu text từng chunk nên chưa thể phân tách hai nguyên nhân này.

### Nhầm SRP thành SRO/SR và SoC thành SOA

Qwen RAG INT2001-02 đổi `SRP` thành `SRO`; Llama RAG dùng `SR`, còn Llama No-RAG/RAG gọi Separation of Concerns là `SOA`. Reference/evidence không chứa các biến thể đó. Đây chủ yếu là lỗi **model generation/thuật ngữ**, nhưng cần xem raw chunk để loại trừ nhiễu OCR/extraction trước khi kết luận chính thức.

### Phân loại kiến trúc không có bằng chứng

Hai response RAG INT2001-01 thêm Clean Architecture, SOA, Read/Write Model, Event Sourcing và Microservices. Evidence excerpt của câu chỉ chứng minh định nghĩa “cách tổ chức các thành phần ... và quan hệ giữa chúng”. Các phân loại/use case này vì vậy không grounded theo evidence lưu trong dataset. Chưa thể nói retrieval sai vì ba retrieved chunks không được lưu text trong artifact; có thể chunk chứa nội dung gần đó nhưng câu trả lời vẫn thiếu định nghĩa được hỏi.

### “Từ chối vì thiếu evidence”

Không raw response nào trong 16 record từ chối trả lời. Chỉ Qwen RAG INT1339-02 có `displayed_answer` dạng từ chối; hệ thống tạo fallback sau khi phát hiện `internal_marker_leak=true`, còn `raw_response` vẫn là một câu trả lời khẳng định. Do đó trường hợp này phải phân loại là **display/evaluation behavior**, không phải khả năng abstain của model và không phải bằng chứng retrieval thiếu dữ liệu.

## Đề xuất có căn cứ từ pilot

1. Lưu snapshot text hoặc content hash kèm ánh xạ ordinal → chunk trong artifact đánh giá bảo mật phù hợp. Hiện chỉ có IDs/source metadata nên người chấm không thể hậu kiểm citation claim-to-chunk hoàn toàn offline.
2. Làm rõ prompt citation bằng một ví dụ literal hợp lệ như `[Nguồn 1]` và cấm xuất `[Nguồn n]`. Dữ liệu cho thấy riêng Llama lặp placeholder ở 3/4 câu RAG.
3. Thêm chỉ dẫn ngắn “trả lời đúng loại khái niệm được hỏi; không đổi hàm thành biến; giữ nguyên tên/viết tắt trong nguồn”. Đây là lỗi lặp ở cả hai model hoặc lỗi thuật ngữ lặp, nhưng cần A/B test sau này mới kết luận hiệu quả.
4. Trước khi sửa retrieval, kiểm tra nội dung ba chunk của INT1339-02 và INT2001-01. Nếu đoạn reference không nằm trong top-3, điều chỉnh retrieval/reranking có căn cứ; nếu đoạn đã có, ưu tiên sửa prompt và đánh giá khả năng model nhỏ bỏ qua evidence.
5. Tách báo cáo `provider_success`, heuristic định dạng/citation và điểm ngữ nghĩa thủ công. Pilot cho thấy 8/8 No-RAG được heuristic đánh `passed`, dù ba response sai rõ theo reference.

## Những điểm người chấm cần xác nhận

- Mức điểm 1 hay 2 cho các định nghĩa đúng ý nhưng không dùng đúng câu chữ reference, đặc biệt INT2001-01 No-RAG.
- `module` trong Llama RAG INT1339-01 có bị coi là lỗi kiến thức nghiêm trọng hay chỉ là ý thừa.
- Mức phạt cho SOA/SRO/SR khi phần diễn giải vẫn gần đúng.
- Citation `[Nguồn 1]`/`[Nguồn 2]` có thực sự trỏ tới chunk chứa claim; cần snapshot text tương ứng để xác nhận.
- Các phân loại kiến trúc ở INT2001-01 có xuất hiện trong retrieved chunks hay là kiến thức model tự thêm.
- Cách chấm `displayed_answer` fallback: rubric nội dung nên chấm raw response để đo model, còn đánh giá UX nên ghi một metric riêng.

## Artifact đã đọc

- `benchmark/questions-30-v2.jsonl`
- `benchmark/evaluation-protocol-30-v2.md`
- `benchmark/manual-evaluation-template-30-v2.csv`
- `benchmark/runs-v2/pilot-studentb-both-r1/INT1339/{rag,no-rag}.jsonl`
- `benchmark/runs-v2/pilot-studentb-both-r1/INT1339/{rag,no-rag}.groups.jsonl`
- `benchmark/runs-v2/pilot-studentb-both-r1/INT2001/{rag,no-rag}.jsonl`
- `benchmark/runs-v2/pilot-studentb-both-r1/INT2001/{rag,no-rag}.groups.jsonl`

Không gọi model, Moodle API hoặc dịch vụ mạng; không sửa dataset, benchmark output hay source production.
