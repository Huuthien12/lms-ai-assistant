# Agent V2 · Cá nhân hóa đến đâu?

**Có giá trị thực trong lựa chọn bước ôn.** Minh chứng mạnh nhất là từ một lỗi của A đến lời sửa đúng trên trang 12, và từ tự đánh giá của B đến thẻ DELETE cần ôn. Mắt xích yếu nhất là từ nhận diện lỗi đến nút thực hiện nhiệm vụ. Không nên gọi hệ thống là bộ chẩn đoán trình độ.

## Theo dõi qua sáu lượt

| Mốc | Phản hồi quan sát được | Đã làm và kết quả |
|---|---|---|
| A trước học | 6 sai trên 16 câu, 10 lượt thẻ. Giai thừa từng sai cùng câu 3 lần. Kế hoạch 2/7 | Lời giải thích tách quan sát và giả thuyết bằng “Có thể”. Đây là lịch sử cũ. |
| A1 | Nhầm mốc dừng, nhận ưu tiên “Điều kiện dừng đệ quy”, nêu rõ chỉ có 1 mục tin cậy | Mở gợi ý Functions, tạo bộ tương ứng, xem hướng dẫn Tutor. Cuối lượt 4/7, hai mục hoàn thành cũ còn đủ. |
| A2 | Kế hoạch trở lại 4/7. Sau sai append có mục đọc và Tutor đúng chủ đề | Nút đọc báo không khả dụng. Tutor điền đúng câu và hai lựa chọn sau nộp, nhưng gửi lời nhắc không có lời giải. Tự đọc lại trang 11. Cuối lượt 4/10. |
| A3 | Trở lại 4/10. Thêm while/else. Ưu tiên List và Dictionary nêu AGAIN, HARD | Nút đọc while/else cũng lỗi. Mở bộ List, lật lại thẻ sort và append. Sau chấm bộ Chương 3, còn 5/10 hoàn tất. Lịch sử sai có giải thích while/else và hai thẻ trang 12. |
| B trước học và B1 | 1 sai trên 6 câu, một lượt AGAIN. Đề 5/5 không tạo tín hiệu đánh giá chính thức | Theo gợi ý Architecture principles, học ba thẻ rồi hai thẻ khác. Kế hoạch 0/1 → 1/1. |
| B2 | Mở lại vẫn 1/1. Lỗi DELETE ghi đúng, không có mục Tutor riêng. Yêu cầu tạo kế hoạch mới | Hai nhiệm vụ cùng nhãn kiến trúc. Mở lại bộ ba thẻ, đã chấm 3/3. Sau lượt REST có thêm Idempotency và Error handling, thành 0/4. |
| B3 | Trở lại 0/4. Lỗi WithTags được lưu. Hai tác vụ kiến trúc giống nhau còn thấy trên màn hình | Chọn nhiệm vụ Idempotency, bộ hai thẻ có DELETE. Sau chấm HARD cho MapToApiVersion xuất hiện mục API versioning, trang 15. Cuối lượt còn 0/3. Kế hoạch trước vẫn lưu ở trạng thái hoàn tất. |

[Đầu A](evidence/baseA-plan.png) · [Sau A2](evidence/A2-agent.png) · [Lịch sử A](evidence/auditA-mistakes.png) · [Kế hoạch mới B](evidence/B2-explicit.png) · [Sai của B](evidence/B3-mistakes.png) · [Cuối B](evidence/B3-end.png)

## Độ tin cậy của gợi ý

- Lỗi mới của A có chủ đề cụ thể và ngôn ngữ thận trọng. Câu giai thừa lặp lại được mô tả đúng là ba lần trên cùng một câu. Mẫu suy đoán có điều kiện riêng cho giai thừa trong personalized_learning.py, không đủ cơ sở khái quát sang mọi sai lầm.
- Mục đọc append và while/else có danh sách nguồn rỗng trong [kế hoạch lưu](evidence/reconciliation.json). Frontend từ chối khi thiếu nguồn. Hai PDF vẫn ACTIVE. Có thể tự mở PDF chính thức nhưng thao tác do Agent đề xuất không đi đến nguồn. Riêng lịch sử sai while/else nêu đúng điều kiện và nguồn. Việc có nguồn trong lịch sử không bảo đảm nhiệm vụ có nguồn.
- B có hướng ôn Low Coupling cũ đúng S02 trang 5. Hai lỗi mới có câu, lựa chọn và đáp án lưu, nhưng chỉ ghi “Ngân hàng câu hỏi · Chưa xác minh”. Gợi ý tương ứng xuất hiện sau tự chấm thẻ khó. Chưa chứng minh lỗi Quiz tự nó tạo ra các nhiệm vụ này.
- Việc chuyển sang ôn thẻ điền đúng phạm vi và chủ đề. Cần bấm bắt đầu lần nữa để thay bộ cũ. Thử nghiệm đã chọn 5 thẻ, không kiểm chứng mọi tham số mặc định. Các mã liên quan được hiển thị trong lịch sử. Không có nhiệm vụ Quiz mới khả dụng để bấm trong các kế hoạch đã quan sát. **NOT VERIFIED** với toàn bộ luồng Quiz xuất phát trực tiếp từ Agent.
- Cùng số liệu ở ranh giới đăng xuất và đăng nhập lại giữ số hoàn tất và trọng tâm. Đã thấy hai hàng Architecture principles cùng lý do HARD, cùng trang 5 ở B3. Có thể liên quan hai thẻ khác nhau, giao diện không giúp phân biệt. Không kết luận là ghi đúp SQL. Không ép cập nhật lặp khi dữ liệu giữ nguyên.

## Từ câu sai đến giải thích có sẵn

Đọc riêng năm lỗi mới trên [màn hình sau cùng A](evidence/auditA.jsonl) và [B](evidence/B3.jsonl), sự kiện `wrong`. **5/5** có câu, lựa chọn và đáp án đã lưu. **1/5** có thêm giải thích Knowledge Bank ngay dưới lỗi. Đây là phép đếm theo từng khối trong lịch sử, không gộp lời giải của Quiz, gợi ý kế hoạch hoặc kiến thức đã có từ trước.

| Lỗi mới | Kiến thức hoặc căn cứ có sẵn | Điều người học thực sự nhận |
|---|---|---|
| A1 · Chọn 0 thay vì 1 | Chương 1 trang 8–9. Mục Recursion nói về dừng và bước đệ quy. Chủ đề được duyệt của câu là recursion-base-case. | Có ưu tiên ôn đúng, chưa có đoạn phân biệt điều kiện n = 0 với kết quả trả về 1 ngay dưới lỗi. |
| A2 · append danh sách con | Mục List về append và insert ở trang 6–7. Ví dụ cụ thể cần trang 11. Chủ đề câu là list-append. | Không có giải thích riêng ở đây. Nút đọc lỗi, lời nhắc Tutor bị từ chối. Chỉ dựa vào tiêu đề mục rộng sẽ thiếu bằng chứng về danh sách con. |
| A3 · else sau break | Mục while/else, Chương 3 trang 12. | Giải thích đúng rằng break bỏ qua else, có ví dụ và hai mã thẻ. Nút đọc trong kế hoạch vẫn lỗi riêng. |
| B2 · DELETE trả mã khác nhau | Câu luyện có nhãn HTTP, được mục Idempotency ở S03 trang 10 tham chiếu. | Lịch sử ghi nhãn chung. Có thể ôn qua thẻ DELETE sau gợi ý từ tự đánh giá. |
| B3 · WithTags hay MapToApiVersion | Câu luyện có nhãn Versioning, được mục API versioning ở S04 trang 15 tham chiếu. | Lịch sử ghi nhãn chung. Sau đánh giá HARD mới thấy tác vụ API versioning. |

[Hồ sơ](../../lms-dlu-demo/personalized_learning.py#L438) lấy chủ đề của đề hoặc tên từ danh mục đánh giá. [Gắn giải thích](../../lms-dlu-demo/personalized_learning.py#L474) so mã chủ đề đã quy đổi, trong phạm vi môn và tài liệu khi có đúng một nguồn. Không dùng trực tiếp mã câu để chọn riêng mục. [Danh mục](../../lms-dlu-demo/agent_evidence_policy.py#L41) tách chủ đề cha và con Python, còn Web so theo nhãn chuẩn hóa cục bộ. Hai dòng Web hiển thị “Ngân hàng câu hỏi” không mang nhãn của câu riêng. Cơ chế này giải thích vì sao mục gần nghĩa có thể bị bỏ qua và vì sao lỗi Low Coupling cũ nhận cả SoC, SRP và High Cohesion với vài nhãn trống.

**Ưu tiên sửa nhỏ.** Khi đã nộp, kiểm tra quan hệ câu–mục được biên soạn trong đúng tài liệu còn quyền, xác minh trang và nghĩa với giảng viên. Nếu không có mục đủ sát, dẫn tới đúng học liệu thay vì gán mọi mục cùng chủ đề. Không mở rộng quyền, không tự chuyển câu luyện thành câu đánh giá. Việc lọc hoạt động gợi ý bên dưới một mục là bước riêng, xem [đối soát liên kết](DATA_INTEGRITY_AND_ISOLATION.md).

## Thành thạo và giới hạn

[Đối chiếu chỉ đọc](evidence/integrity.json) áp dụng lại chính sách đánh giá trên các câu đã nộp. A từ 9 lên 16 lượt tin cậy, giữ 4 chưa xác minh và 3 không hợp lệ. B từ 6 lên 21 lượt chưa xác minh, 0 tin cậy. Các khóa chủ đề thô trong tệp đối chiếu có cả tên cũ và mã. Dùng bản đồ Agent sau chuẩn hóa để đọc số mục phân biệt.

Agent giữ kết quả gần nhất theo mục tin cậy, gộp điểm các chủ đề có ít nhất 5 mục phân biệt. Tự đánh giá thẻ đi vào tín hiệu luyện tập. Xem [cách chọn bằng chứng](../../lms-dlu-demo/personalized_learning.py#L177) và [điều kiện tổng hợp](../../lms-dlu-demo/personalized_learning.py#L312). Bản đồ A ghi nhiều nhất 2 mục cho một chủ đề, độ phủ hiển thị 1/12 → 6/12. B ghi chưa có danh mục. Cả hai đều 0 chủ đề đủ điều kiện. Không có sự kiện mới do đọc PDF hoặc hỏi Tutor trong 37 sự kiện. Không có lần vượt ngưỡng để kiểm chứng nhánh dương.

Ngân hàng được duyệt riêng có 17 câu trên 15 chủ đề, tối đa 2 câu/chủ đề. Tự nó chưa thể đưa một chủ đề lên ngưỡng 5. Không hạ ngưỡng để tạo số đẹp. Trong buổi bảo vệ nên trình bày việc hệ thống chủ động giữ kết luận ở trạng thái chưa biết.

**Cần phân biệt hai màn hình.** Bảng TopicMastery lưu cả chỉ số suy ra từ thẻ, ví dụ một lần EASY có thể tạo số 100 với độ tin cậy thấp. Đây không phải điểm đánh giá của Agent. Trang Tiến độ còn dùng phép tính theo tài liệu riêng, có thể hiện phần trăm với nhiều lượt dù chưa đủ câu khác nhau. A có 58% và 40% ở hai tài liệu nhưng không có điểm tổng hợp. B có 5 Quiz và 16 lượt thẻ nhưng từng PDF báo chưa có hoạt động. Cần thống nhất nhãn và cách giải thích trước phát hành. [Tiến độ A](evidence/auditA-progress.png) · [Tiến độ B](evidence/B3-progress.png)
