# Pre-sharing security và evaluator-A integrity check

## Verdict

**NO-GO** cho việc coi Evaluator A là independent/locked và **NO-GO** cho việc gửi packet sang ChatGPT ở thời điểm này.

## Evaluator A: PROVISIONAL

File score A hiện giữ nguyên, SHA-256 `4b1c01509b72273307fed8ede645aa958b15e6defc4cc8bec233ee204d3f8667`. Code scorer chỉ đọc `scores-template.jsonl` để lấy blind ID, sau đó copy score/rationale từ dictionary `SCORES` hard-coded. Nó không đọc raw response, reference answer, selected evidence, blind key, model, provider, condition hay score lịch sử tại execution time.

Điều này không chứng minh 69 score được tạo từ semantic review record-by-record: code không có audit trail liên kết rationale với input text/reference answer. Một số rationale mô tả semantic judgment, nhưng provenance của judgment nằm ngoài file/code. Vì vậy scores A phải được ghi là **PROVISIONAL AI-assisted scoring**, không dùng cho agreement/final conclusion cho tới khi có review trail có thể kiểm tra hoặc re-score trong workspace độc lập.

## Blind key và independence

`blind-key.jsonl` hiện nằm trong `private-evaluation/evaluator-a/`, cùng ACL với score template. Score script không đọc file này. Tuy vậy, ACL cho evaluator-a và evaluator-b đều cấp Full Control cho cùng Windows identity `ACER\sorik`, Administrators và SYSTEM. Do đó filesystem không ngăn evaluator A (hoặc B khi chạy cùng account) mở blind key trước lock.

SHA-256 blind key hiện tại: `4395a651f745d1056a8d7b781a167669d81c839c1531b4b06b675a9e0639518a`. File không bị sửa/di chuyển trong audit này.

Thiết kế coordinator-only cần dùng `private-evaluation/coordinator/` với một Windows account/group riêng cho coordinator; evaluator A/B chạy dưới identities khác, không có read permission vào thư mục đó. Cùng một Windows user không thể tạo separation đáng tin cậy chỉ bằng folder names hay inherited ACL. Trước khi rescore/re-share, hash key hiện tại, copy vào coordinator store do account riêng quản lý, rồi cấp evaluator workspace chỉ blind packet/template.

## Packet B: technical scan

- 6 packet parts, 69 records, 69 unique blind IDs.
- Không có key names `model`, `provider`, `condition`, `blind_key`, `api_key`, `token`, `password` hoặc `secret`.
- Không có pattern API-key/token thông dụng hoặc email trong scan kỹ thuật.
- Có 69 `question_text`, 69 `reference_answer`, 69 `raw_response`.
- Không có selected evidence text/chunk identifiers; mọi record ghi `UNVERIFIABLE` cho evidence verification.
- Packet manifest SHA-256: `36f75eeedcc1a938f1cce2250ea2e68aeb4e9f5684a688b08feefc51213a8707`.

Packet vẫn chứa nội dung có thể bắt nguồn từ Moodle: question, reference answer và raw model response. Scan kỹ thuật không thay thế review quyền sử dụng dữ liệu, PII review hoặc authorization chia sẻ với ChatGPT. Vì chưa có bằng chứng quyền chia sẻ, trạng thái đúng là **`SHARING_REVIEW_REQUIRED`**.

## Local-only option

Không chia sẻ packet. Gắn scores A là provisional, không unblind/paired analysis. Có thể tạo review trail lại trong một evaluator workspace không có blind key và dùng evaluator AI local được tổ chức phê duyệt; chỉ sau đó mới khóa score/hash và thực hiện coordinator join theo procedure.

## Security state

`private-evaluation/` được Git-ignore. ACL root chỉ có current user, Administrators và SYSTEM; child evaluator directories inherit cùng ACL. Điều này bảo vệ khỏi Users/Authenticated Users rộng, nhưng không tách độc lập evaluator khi cùng current user.
