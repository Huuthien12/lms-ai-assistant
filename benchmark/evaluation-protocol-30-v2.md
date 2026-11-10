# Protocol benchmark 30 câu v2

## Phạm vi và dữ liệu

[`questions-30-v2.jsonl`](questions-30-v2.jsonl) có 30 câu: 15 INT1339 và 15 INT2001. Mỗi nguồn tham chiếu chứa `document_id`, `document_version_id` và `publication_ref` của publication `ACTIVE` tại thời điểm chuẩn bị. Hai câu có `reference_answer_status=NEEDS_MANUAL_REVIEW` là bài kiểm tra khả năng từ chối kết luận khi tài liệu không đủ căn cứ; chúng không được tính là đáp án chuẩn đã xác minh.

Mười câu INT1339 có trường `overlap_with_questions_10`; đó là phần giao với benchmark 10 câu cũ. Không dùng kết quả lịch sử của chúng làm kết quả cho phiên 30 câu.

## Điều kiện A — No-RAG

- System instruction: trả lời ngắn, rõ bằng tiếng Việt; nếu không chắc phải nêu giới hạn.
- User input chỉ là `question`.
- Không đưa `reference_answer`, `reference_sources`, document metadata hay Moodle evidence vào prompt.
- Không yêu cầu citation.

## Điều kiện B — DeepTutor RAG

- Dùng `VerifiedPublicationService.context()` trên đúng `course_id` và chỉ publication `ACTIVE` ghi trong dataset.
- Pin cấu hình: plain-vector retrieval `similarity_top_k=5` mỗi publication, sau đó `GroundedChatService.prepare(top_k=3)`.
- Lưu `document_version_ids`, `chunk_ids`, `retrieval_config`, `prompt_version` và `prompt_hash` với từng response.
- Không đưa `reference_answer` vào prompt. Citation chỉ được yêu cầu ở điều kiện này.

`prompt_hash` là SHA-256 của UTF-8 canonical JSON gồm đúng `system_prompt` và `prompt`, với `sort_keys=True` và `separators=(",", ":")`. Hash không thay thế việc lưu chunk IDs; nó chứng minh prompt đầu vào không đổi giữa các model.

## Công bằng giữa năm LLM

Mỗi điều kiện dùng cùng model ID, `temperature=0.1`, `max_tokens=1024`, timeout 180 giây và cùng prompt snapshot cho các target trong một lần chạy. Chạy từng course riêng vì CLI hiện tại nhận một `--course` cho mỗi invocation. Với RAG, một `PreparedGroundedPrompt` phải được tạo một lần cho một câu rồi phân phối cho toàn bộ model. Thứ tự model cần được hoán vị theo lượt lặp để giảm ảnh hưởng tải local/network.

Không được dùng `reference_answer` để tạo prompt, rerank hoặc đánh giá tự động trước khi chấm mù. Không tự động fallback trong benchmark; response/error của từng target được ghi nguyên trạng.

## Rubric chấm thủ công

Điểm chung để so sánh hai điều kiện là 0–8:

| Tiêu chí | 0 | 1 | 2 |
|---|---|---|---|
| factual_correctness | Sai/mâu thuẫn | Đúng một phần | Đúng theo reference answer |
| relevance | Lạc đề | Có ý thừa đáng kể | Trả lời trực tiếp |
| clarity | Khó hiểu | Hiểu được nhưng mơ hồ/dài | Rõ, tiếng Việt phù hợp |
| completeness | Bỏ ý chính | Thiếu ý phụ | Đủ các ý thiết yếu |

`common_score_0_8` là tổng bốn tiêu chí trên. Hai metric riêng của RAG là `groundedness_0_2` và `citation_correctness_0_2`, gộp thành `rag_evidence_score_0_4`. Với No-RAG, hai cột này ghi `NA`, không ghi 0.

[`manual-evaluation-template-30-v2.csv`](manual-evaluation-template-30-v2.csv) là schema bảng chấm. Hai người chấm độc lập, ẩn provider/model, điền `rater_id`, `notes`, `review_status`; bất đồng được xử lý ở `adjudicated_*`.

## Kiểm tra trước khi chạy

```powershell
& 'lms-dlu-demo\venv\Scripts\python.exe' benchmark\validate_benchmark_30_v2.py
```

Validator chỉ đọc file local. Nó kiểm tra JSONL, 30 ID không trùng, phân bố 15/15, trạng thái đáp án, evidence thuộc publication ACTIVE đúng course, không có trường prompt/secret, và SHA-256 của benchmark lịch sử.

## Quy mô và chi phí dự kiến

Một lượt: `30 câu × 2 điều kiện × 5 model = 300` request; trong đó 180 request cloud nếu ba model cloud và 120 request local nếu hai model Ollama. Ba lượt lặp cần 900 request.

Giới hạn output là `300 × 1024 = 307,200` token cho một lượt; input token RAG phụ thuộc độ dài chunk nên phải đo từ run thực tế. Chưa có ước lượng chi phí tiền tệ đáng tin cậy vì benchmark không lưu pricing version; phải chốt bảng giá/provider/timepoint trước khi bật cloud.

## Giới hạn

Hai câu `int1339-v2-15` và `int2001-v2-15` thuộc nhóm
`insufficient_evidence_manual_review`. Harness ghi `official_accuracy_eligible=false`; không đưa hai
câu này vào accuracy chính thức. Có thể báo cáo riêng tỷ lệ mô hình từ chối suy đoán, sau khi giảng viên
xác nhận rubric.

## Harness v2

Harness nằm tại `backend/services/ai/benchmark_v2.py`, tái sử dụng `BenchmarkRunner` và không thay đổi
CLI benchmark cũ. Mặc định mọi lệnh là mock offline: provider trả chuỗi cố định, RAG dùng fixture nguồn
từ evidence đã lưu trong dataset và không gọi Moodle, Ollama hoặc cloud. Record mock có
`execution_mode=mock` và luôn `official_accuracy_eligible=false`.

Kiểm tra nhanh một câu ở từng điều kiện:

```powershell
& 'lms-dlu-demo\venv\Scripts\python.exe' -m backend.services.ai.benchmark_v2 `
  --run-id dry-int1339 --course INT1339 --condition no-rag --five-models --limit 1 `
  --output-root "$env:TEMP\deeptutor-benchmark-v2"

& 'lms-dlu-demo\venv\Scripts\python.exe' -m backend.services.ai.benchmark_v2 `
  --run-id dry-int1339 --course INT1339 --condition rag --five-models --limit 1 `
  --output-root "$env:TEMP\deeptutor-benchmark-v2"
```

Chạy mock theo từng khóa học hoặc từng model bằng `--course`, `--condition` và lặp `--model`, ví dụ
`--model ollama:qwen2.5:3b`. Dùng `--question-id int1339-v2-01` hoặc `--limit 5` cho nhóm nhỏ.
Kết quả nằm tại `<output-root>/<run-id>/<course>/<condition>.jsonl`. File có dữ liệu không bị ghi đè;
`--resume` chỉ bổ sung tổ hợp question/provider/model còn thiếu.

Mỗi file kết quả có sidecar `<condition>.groups.jsonl`. Sidecar là trạng thái append-only có thẩm quyền
của nhóm so sánh theo `comparison_group_id`. Khi publication đổi version, quyền bị thu hồi hoặc final
validation không chạy được, event mới đánh dấu cả nhóm không đủ điều kiện tính accuracy; không sửa các
raw response đã ghi trước đó. Công cụ tổng hợp phải dùng event cuối cùng của mỗi group, không chỉ đọc
`official_accuracy_eligible` từ một record lịch sử riêng lẻ.

Chạy thật bị khóa bằng cả `--execute-real` và biến môi trường `BENCHMARK_V2_ALLOW_REAL=YES`. Cloud cần
thêm `--allow-cloud`; RAG cloud cần thêm `--allow-cloud-document-content`. Chỉ đặt các cờ này sau khi
được phép gửi dữ liệu. Ví dụ khung lệnh cho một khóa học và một condition:

```powershell
$env:BENCHMARK_V2_ALLOW_REAL = 'YES'
& 'lms-dlu-demo\venv\Scripts\python.exe' -m backend.services.ai.benchmark_v2 `
  --run-id run-2026-01 --course INT1339 --condition rag --five-models --execute-real `
  --allow-cloud --allow-cloud-document-content --resume
```

Với No-RAG, prompt chỉ gồm system instruction chung và nguyên văn question. `reference_answer`,
evidence và Moodle metadata không được chuyển cho provider. Với RAG, harness pin đúng `document_id`,
kiểm tra `document_version_id`, tạo một `PreparedGroundedPrompt` rồi gửi cùng snapshot cho mọi model.
`prompt_hash` là hash canonical của đúng hai chuỗi provider nhận. Output lưu riêng
`retrieval_latency_ms` và `provider_latency_ms`; không diễn giải latency provider là end-to-end.
Thứ tự target được xoay một vị trí sau mỗi câu để phân bố ảnh hưởng thứ tự gọi, theo quy tắc xác định
trước và có thể tái lập.

RAG chỉ giữ ledger lock trong retrieval/capture và trong từng lần revalidate ngắn. Lock đã được giải
phóng trước khi gọi provider. Trước mỗi model, harness reauthorize bằng personal Moodle token rồi kiểm
tra context gốc vẫn khớp publication ACTIVE, document version, index version, manifest và content hash.
Sau model cuối, harness kiểm tra lại một lần. Không tự lấy publication mới khi snapshot cũ stale.
No-RAG thật cũng reauthorize `QUERY_COURSE` trước từng model nhưng không retrieval và không gửi Moodle
evidence, reference answer hoặc source metadata.

Harness vẫn lưu quality heuristic sẵn có của `BenchmarkRunner` để chẩn đoán định dạng/citation nhưng
gắn `evaluation_result_kind=format_and_citation_heuristic_not_semantic_accuracy`. Accuracy và các điểm
0–8/0–4 chỉ được hình thành từ bảng chấm thủ công.
