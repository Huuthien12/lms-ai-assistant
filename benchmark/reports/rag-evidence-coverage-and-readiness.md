# Evidence coverage và readiness — RAG diagnostic ablation

## Phạm vi

Audit này chỉ đọc dataset, ledger/publication metadata, hai private snapshots, diagnostic records và versioned local source files. Không có retrieval, Moodle hoặc LLM request mới. Snapshot historical không bị sửa.

## Evidence coverage

| Câu | Ý bắt buộc theo reference answer | Selected evidence | Kết luận |
| --- | --- | --- | --- |
| INT1339-02 | Phân biệt hàm thư viện có sẵn và hàm do người dùng định nghĩa. | Một chunk selected có phrase về hàm có sẵn; không chunk selected nào có nguyên văn cả hai nhãn của reference answer. | **Không đủ trực tiếp** cho answer đầy đủ. Strict refusal có căn cứ theo selected snapshot. |
| INT2001-01 | Kiến trúc là tổ chức thành phần, quan hệ giữa chúng, cùng quyết định cấp cao về trách nhiệm/giao tiếp/triển khai. | Ba chunk selected nói về SOA/Clean Architecture/DDD; không chunk selected nào có wording về tổ chức thành phần và quan hệ giữa chúng. | **Không đủ trực tiếp** cho definition đầy đủ. Strict refusal có căn cứ theo selected snapshot. |

Mỗi row selected được pin bởi order, chunk ID, source identifier và model-sent content hash trong private snapshot. Cùng IDs/order/hashes được dùng cho strict và flexible trong từng B/C pair.

## Kiểm tra source cùng version

Versioned local source file của INT2001 có exact phrases tương ứng với phần definition ở line 31–32, trong khi ba chunk selected không có chúng. Đây là **bằng chứng trực tiếp** rằng information tồn tại ở phần khác của cùng document version nhưng không nằm trong selected evidence. Nó chưa phân biệt được lỗi vector ranking, candidate cutoff 5→3, cleaning/deduplication hay retrieval configuration khác.

Với INT1339, full source version có phrase về hàm có sẵn, nhưng audit string matching không tìm thấy exact wording của cặp nhãn reference answer. Không có manual semantic review toàn bộ source trong audit này; vì thế không được kết luận document thật sự thiếu information tương đương, cũng không được quy retriever bỏ sót.

## Traceability document version

Snapshot cũ có:

- chunk ID, source identifier, order, model-sent `content_hash` và shared `evidence_snapshot_hash`;
- version được encode trong source identifier và được pin ở diagnostic record;
- thiếu `document_version` explicit trong từng chunk;
- không có `source_content_hash` verified tách khỏi hash của text đã clean/gửi model.

Schema diagnostic tương lai hiện fail-closed: private snapshot chỉ được tạo khi captured source có `document_version_id` explicit và `source_content_hash` SHA-256 verified. Nó lưu cả `content_hash` của text gửi model lẫn `source_content_hash` của verified chunk. Snapshot cũ không được backfill hoặc diễn giải như có field mới.

Khác nhau giữa `content_hash` và `source_content_hash` là có thể xảy ra khi cleaning thay text gửi model; đây là provenance cần giữ, không phải bằng chứng content bị thay đổi trái phép.

## Postprocessing audit

Hai Groq records bị guard fallback:

| Câu / condition | Raw | Displayed | Trigger | Tác động |
| --- | --- | --- | --- | --- |
| INT1339-02 / flexible | 915 ký tự | Fallback 124 ký tự | Raw chứa marker `reference_data` | Người học không thấy phần flexible được đánh dấu kiến thức nền. |
| INT2001-01 / strict | 513 ký tự | Fallback 124 ký tự | Raw chứa marker `reference_data` | Người học thấy generic fallback thay vì refusal có giải thích. |

Đây là ảnh hưởng presentation độc lập. Audit không thay đổi guard; human evaluation phải xác định rõ chấm raw hay displayed output.

## Readiness

### CONFIRMED

- Strictness làm thay đổi refusal behavior khi B/C dùng cùng evidence.
- Selected evidence của cả hai câu không đủ trực tiếp cho reference answer.
- Với INT2001, answer span tồn tại ở phần khác của cùng document version nhưng không nằm trong selected evidence.
- Official baseline integrity không bị ảnh hưởng: historical validator tiếp tục xác nhận 30/30 hashes.

### UNVERIFIED

- Root cause là FAISS/vector ranking, 5→3 selection, cleaning/deduplication hay một configuration khác.
- INT1339 source version có/không có semantic equivalent đầy đủ của reference answer.
- Flexible cải thiện common correctness score hoặc làm groundedness xấu đi ở quy mô lớn.

### GO / NO-GO

**GO có điều kiện** để tiếp tục baseline 28 câu theo protocol hiện hữu, không đổi prompt/retrieval: provenance, authorization và historical integrity không có lỗi làm invalid official benchmark. Báo cáo baseline phải giữ tách refusal, raw/displayed behavior, correctness human-score và groundedness.

**NO-GO** cho việc dùng ablation này để tuyên bố retriever sai hoặc để thay prompt/retrieval trong official baseline. Các thay đổi như tăng candidate/selected count, reranking, sửa guard hoặc flexible prompt chỉ được thử trong experiment riêng, với snapshot schema mới và human evaluation mù.
