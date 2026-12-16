# Quiz và thẻ ôn

| Ngân hàng | Mốc đầu | Sau | Chính sách |
|---|---:|---:|---|
| Quiz luyện Python / Web | 44 / 45 | 45 / 45 | 30 cơ bản, 31 trung bình, 29 nâng cao, chờ duyệt |
| Flashcard Python / Web | 60 / 60 | 61 / 61 | 48 cơ bản, 44 trung bình, 30 nâng cao, tự đánh giá |
| Câu Python đã duyệt riêng | 17 | 17 | 15 chủ đề, chỉ trong phạm vi đã duyệt |

## Liên kết và chất lượng

[31 liên kết ban đầu](links-before.json) bị loại khi so nhãn. Trong [reconciliation của audit](audit.json), 27 giữ mục đích ban đầu qua nhãn theo ID, 4 chuyển sang mục cụ thể hơn. Câu 03-015 về sai số, 05-003 về cập nhật một phần, 05-011 về DELETE và 06-002 về MapGet. Các cặp vốn qua lọc cũng được rà lại, như Bounded Context, CQRS dùng chung DB, cursor và NotFound. Trước có 58/89 liên kết câu và 169/169 liên kết thẻ đi qua bộ lọc. Sau có 90 liên kết câu, 170 liên kết tới 122 thẻ phân biệt và 17 tham chiếu câu đã duyệt. Không bỏ kiểm tra môn, tài liệu và nhãn.

- [Bản câu hỏi](../../DeepTutor_Quiz_Bank_v1/question_bank.json) và [manifest chạy](../../lms-dlu-demo/curated_question_bank_v1.json) thêm 02-016 dự đoán list lồng. Chỉnh câu 03-007 để không dạy chuỗi lệnh while viết sai cú pháp. Rà phương án nhiễu và giải thích ở 01-005, 04-014, 05-011/012 và 06-014/015. Các phương án giờ so sánh nhầm lẫn thực tế như offset với cursor, đăng ký interface với lớp cụ thể. 03-011 vẫn loại. Kiểm cấu trúc bốn ID, bốn lựa chọn khác nhau và một khóa. Không có giảng viên chấm độc lập toàn bộ phương án.
- [Thẻ gốc](../../DeepTutor_Flashcard_Bank_v1/flashcard_bank.json) và [manifest](../../lms-dlu-demo/curated_flashcard_bank_v1.json) thêm 02-021 về độ dài sau append, 06-021 về nhãn và phiên bản. Mã riêng tránh thay nội dung đã gắn lịch sử. Giữ thẻ định nghĩa, so sánh, dự đoán mã, quy tắc và tình huống. Mã băm đầu vào được cập nhật.
- Chọn câu đã duyệt cần đúng chủ đề, độ khó, nguồn đang hoạt động và định nghĩa đã có. Kho luyện không tự bù vào đề đã duyệt. Với 17 định nghĩa đã nạp trong fixture, Chương 1 cơ bản nhận 4/5, hiển thị đúng và [nộp được cả bốn](A-1-order.png). Lần đầu kiểm thử trình duyệt dự kiến 2 như dữ liệu cũ nên thất bại. Đã đối chiếu 4 câu A01–A04 cơ bản, A05 trung bình, sửa kỳ vọng fixture. Không khẳng định dữ liệu thật đã có đủ 4. Ba đề cũ 2/3/2 không bị sửa. Đề theo chủ đề hẹp có thể chỉ có một câu.
- Câu luyện chưa làm được ưu tiên trong tập phù hợp, câu lặp có nhãn ôn lại. Lịch sử đúng sai bám mã câu và đề đã lưu. 22/22 câu trước đây được chấm đúng theo [đánh giá cũ](../final-evaluation/QUIZ_QUALITY_EVALUATION.csv). Kiểm thử mới đảo hàng, lọc một phần, hai lượt, thiếu lời giải và nguồn bị gỡ. [Fixture](journey.json) đối chiếu kết quả sau nộp của 10 lượt mới. Không dùng khóa để chọn trước khi nộp.
- Khi chỉnh bộ lọc hoặc đi từ kế hoạch, thẻ cũ biến mất. Nhấn **Bắt đầu ôn tập** để nạp bộ mới. Chấm đủ bộ vẫn có thể còn thẻ cần ôn. Trạng thái gần nhất AGAIN/HARD được ưu tiên trước chưa ôn rồi GOOD/EASY trong nhóm. Ôn HARD rồi GOOD đọc lại đúng ở năm luồng. Không có phép đo khoảng cách nhiều ngày, độ ghi nhớ hay hiệu quả học lâu dài.

## Quy trình duyệt tiếp theo

Giảng viên đối chiếu từng ID, phiên bản, trang, mục tiêu, cách hiểu từng phương án và mã ví dụ. Ghi nhận chấp nhận, yêu cầu sửa hay loại với người duyệt, ngày, phạm vi và phiên bản. Tạo phiên bản riêng nếu thay ngữ nghĩa, kiểm lại fingerprint và đường nạp đề đã duyệt trong môi trường cô lập. Không bật cờ tin cậy trên kho luyện. Bộ nạp hiện khóa vào danh mục đã duyệt cụ thể, cần rà hợp đồng trước khi mở rộng. Không thêm câu chỉ để đạt ngưỡng.
