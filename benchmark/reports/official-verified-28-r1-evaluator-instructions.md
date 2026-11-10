# Hướng dẫn chấm mù — official-verified-28-r1

Mỗi người chấm chỉ nhận **một** phiếu CSV (`evaluator-a` hoặc `evaluator-b`) và không nhận file `blind-mapping-private`. Không trao đổi điểm trước khi cả hai hoàn tất.

## Cách chấm

- Chấm độc lập từng `response_code` theo `question`, `response_verbatim`, `reference_answer` và (nếu có) `evidence_excerpt_for_verification`.
- Điền `factual_correctness_0_2`, `relevance_0_2`, `clarity_0_2`, `completeness_0_2`; sau đó cộng vào `common_score_0_8`.
- Khi phiếu có evidence, chấm thêm `groundedness_0_2` và `citation_correctness_0_2`, rồi cộng vào `rag_evidence_score_0_4`. Khi ô hiển thị `NA`, giữ nguyên `NA`, không điền 0.
- Ghi lỗi kiến thức quan sát được vào `specific_knowledge_errors`, và lý do/điểm chưa chắc chắn vào `reviewer_notes`. Đặt `review_status` là `COMPLETE` hoặc `NEEDS_ADJUDICATION`.
- Không suy ra hay ghi model/provider/condition trong phiếu. Evidence xuất hiện chỉ để kiểm chứng các response có căn cứ nguồn; không dùng việc có/không có evidence làm điểm phạt cho tiêu chí chung.

## Sau khi chấm

Khoá hai phiếu, đối chiếu theo `response_code`, rồi mới mở `blind-mapping-private`. Với mỗi tiêu chí, tính mức đồng thuận (tỷ lệ trùng điểm và/hoặc weighted kappa). Chênh lệch từ 1 điểm trở lên hoặc ghi chú mâu thuẫn được đưa vào adjudication bởi người thứ ba/giảng viên; lưu cả hai điểm gốc, quyết định cuối và lý do. Nếu chỉ có một người chấm thực tế, báo cáo đây là hạn chế phương pháp; không tạo điểm của người chấm thứ hai.
