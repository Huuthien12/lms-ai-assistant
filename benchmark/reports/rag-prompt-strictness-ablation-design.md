# Thiết kế ablation — evidence so với độ nghiêm ngặt prompt RAG

## Quyết định

Tạo diagnostic run mới, tách khỏi `benchmark/runs-v2/official-verified-28-r1`. Mỗi câu chạy ba điều kiện:

| Điều kiện | Evidence gửi model | Instruction |
| --- | --- | --- |
| `no-rag` | Không | Giữ nguyên `NO_RAG_SYSTEM_PROMPT` hiện tại |
| `rag-strict` | Snapshot retrieved cố định | Prompt `GroundedChatService` hiện tại, evidence-only/refusal |
| `rag-flexible` | Đúng snapshot của `rag-strict` | Ưu tiên evidence; phần kiến thức nền bắt buộc ghi `Kiến thức nền (không được tài liệu cung cấp hỗ trợ)` và không được citation |

`rag-strict` và `rag-flexible` là đối chứng duy nhất cho strictness. `no-rag` chỉ là tham chiếu, vì khác cả evidence lẫn instruction.

## Thiết kế chạy

- Target: `gemini:gemini-3.5-flash-lite` và `groq:qwen/qwen3.8-27b`. Tên Gemini trong official artifact hiện là `gemini-3.5-flash-lite`; cần xác nhận lại nếu `gemini.5-flash-lite` trong yêu cầu là một model ID khác.
- Câu: `int1339-v2-01`, `int1339-v2-02`, `int2001-v2-01`, `int2001-v2-02`.
- Pin `temperature=0.1`, `max_tokens=1024`, timeout 180 giây, `top_k=3`, candidate count của retrieval hiện có, publication/version đã verified.
- Với từng câu, capture retrieval đúng **một lần**, rồi xây cặp B/C trong bộ nhớ. Harness không gọi retrieval giữa B và C và không có `--resume`.
- `prompt_hash` được ghi riêng cho strict/flexible. `evidence_snapshot_hash` là SHA-256 canonical của ordered chunk ID, document version, source identifier, content hash và nguyên văn content; nó phải giống nhau giữa B/C. `snapshot_hash` cũ vẫn khác hợp lệ vì nó bao gồm prompt hash.
- Không đưa `reference_answer` vào prompt; harness/test kiểm tra điều này. Không dùng heuristic correctness để chấm.

## Evidence audit cục bộ

Sau capture, `private-evidence/<course>/<question>.json` ghi: `order`, `chunk_id`, `document_version`, `source_identifier`, `content_hash`, và `content`. File được tạo độc quyền (`O_EXCL`), tránh ghi đè, với permission mode `0600` nơi hệ điều hành hỗ trợ. Nó không nằm trong artifact official hay output report, không có token/API key, và không được gửi tới dịch vụ ngoài.

Trước real run, chủ sở hữu Moodle phải xác nhận việc sao chép các chunk được chọn vào local diagnostic storage là nằm trong quyền sử dụng dữ liệu. Trên Windows, `0600` không tự thay thế ACL: đặt thư mục output trong vùng chỉ owner/admin truy cập và xác nhận ACL bằng `icacls` trước khi chạy. Chỉ reviewer đã được Moodle authorize mới được đọc file này; báo cáo công khai chỉ dùng hash/ID, không dùng content.

## Phân tích sau chạy

1. Chạy validator hash historical trước và sau; diagnostic output ở `benchmark/diagnostic-runs/<run-id>` nên không thể ghi đè baseline.
2. Xác minh B/C theo từng câu: `evidence_snapshot_hash`, ordered chunk IDs, versions, source identifiers và content hashes phải giống; `prompt_hash` phải khác.
3. Hai người chấm mù độc lập chấm `raw_response` (không dùng reference answer trong model prompt):
   - correctness 0–8 theo rubric đã định trước;
   - refusal: `none`, `partial`, `full`, kèm lý do trích từ response;
   - groundedness B/C: từng claim được evidence hỗ trợ, unsupported-but-marked, unsupported-unmarked, và citation đúng/sai; no-rag không bị phạt vì không có citation;
   - adjudication cho bất đồng trước khi so aggregate.
4. Báo cáo paired difference `flexible - strict` theo model/câu, refusal-rate difference và groundedness. Không gộp thành một “accuracy RAG” duy nhất.

## Cách tách nguyên nhân

| Quan sát | Kết luận được phép |
| --- | --- |
| B/C cùng evidence, flexible tăng correctness và giảm refusal | strict prompt là nguyên nhân trực tiếp của phần chênh lệch đó |
| B/C cùng evidence, cả hai thiếu/lạc claim cần thiết | evidence selection/retrieval hoặc giới hạn content là giả thuyết cần thí nghiệm retrieval riêng |
| B/C cùng evidence, raw tốt nhưng displayed xấu | output postprocessing là tác động độc lập; chấm raw/displayed song song |
| Snapshot evidence khác hoặc hash không khớp | invalid comparison, loại pair; không diễn giải quality |

Không thể kết luận FAISS/retriever sai từ ablation này: vì B/C cố định retrieval, nó chỉ cô lập prompt strictness. Để đo retrieval cần study riêng thay top-k/candidate/reranker, một biến mỗi lần, không so như cùng điều kiện với official baseline.

## Files và tests

- `backend/services/ai/ablation_prompt_strictness.py`: xây flexible prompt từ đúng `reference_data`, hash và private snapshot.
- `benchmark/run_prompt_strictness_ablation.py`: harness mới, mock mặc định; real run cần double opt-in tương tự benchmark v2.
- `backend/services/ai/benchmark_v2.py`: thêm nhãn diagnostic condition và trường `evidence_snapshot_hash`; không sửa prompt baseline hay historical artifacts.
- `tests/ai/test_ablation_prompt_strictness.py`: kiểm B/C evidence bằng nhau, hash chung, prompt hash khác, không reference answer, private snapshot có trường audit và không overwrite.

## Pilot command (chưa chạy)

Chạy mock offline trước (không Moodle/retrieval/provider):

```powershell
D:\DeepTuTor\.venv\Scripts\python.exe benchmark\run_prompt_strictness_ablation.py --run-id rag-prompt-ablation-pilot-r1 --course INT1339
```

Sau khi đã được cấp quyền cho real retrieval/cloud content và đã kiểm ACL thư mục evidence, chạy pilot mới cho mỗi course:

```powershell
$env:BENCHMARK_V2_ALLOW_REAL='YES'
D:\DeepTuTor\.venv\Scripts\python.exe benchmark\run_prompt_strictness_ablation.py --run-id rag-prompt-ablation-pilot-r1 --course INT1339 --execute-real --allow-cloud --allow-cloud-document-content
```

Lần `INT2001` phải dùng run ID khác, ví dụ `rag-prompt-ablation-pilot-int2001-r1`. Lệnh không tự lấy/công bố secret; token chỉ được đọc qua tên biến môi trường đã cấu hình.
