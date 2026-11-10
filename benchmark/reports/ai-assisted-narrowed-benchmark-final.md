# AI-assisted evaluation — narrowed benchmark

## Status: PENDING semantic review; NO-GO cho kết luận accuracy

Đây chưa phải báo cáo paired-results cuối. File A lịch sử không có trail chứng minh semantic review record-by-record, còn packet B chưa được phép chia sẻ; vì vậy không unblind, không join blind key, không tính agreement hay RAG–No-RAG deltas.

## Locked input

- Run: `official-verified-28-r1`; narrowed scope gồm 80 records, 69 success, 11 provider errors và 32 matched success/success pairs.
- Evaluator A score file SHA-256: `4b1c01509b72273307fed8ede645aa958b15e6defc4cc8bec233ee204d3f8667`.
- Evaluator A score là **PROVISIONAL**: script lịch sử dùng dictionary hard-coded, không được dùng cho accuracy/agreement/delta.
- Selected evidence text không được retained trong official artifacts. Groundedness/citation của A được ghi `UNVERIFIABLE`, không chấm 0 thay thế.

## Evaluator B packet

Packet được chia thành 6 phần, đủ 69 blind IDs, có per-record hash và manifest/rubric/return schema. Trạng thái `SHARING_REVIEW_REQUIRED`: chưa xác minh quyền gửi Moodle-derived raw responses/reference answers sang ChatGPT. Packet không chứa model, provider, condition, key hoặc A scores.

## Điều kiện để tiếp tục

1. Xác minh quyền chia sẻ packet; Codex cloud và ChatGPT cloud đều là external AI disclosure.
2. Tạo packet review mới với `semantic-review-v1` (không sửa packet lịch sử), rồi validate A/B cùng input hash/rationale/review trail.
3. Khóa hash hai score files, adjudicate bất đồng, rồi mới coordinator đọc key và tính paired analysis.
4. Blind key lịch sử thiếu `question_id`; không dùng nó để pairing. Packet mới phải có field này ở coordinator-only key.

## Giới hạn phương pháp

- Đây là AI-assisted evaluation, không phải human evaluation; không có OS-level evaluator isolation. Procedural blinding không phải độc lập tuyệt đối.
- Không tự diễn giải provider errors là knowledge errors.
- Không suy rộng 8 câu được chọn theo thứ tự thành toàn bộ Moodle benchmark.
- Four display-guard fallbacks phải được phân tích raw/displayed riêng.
