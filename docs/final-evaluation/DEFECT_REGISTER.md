# Danh mục lỗi theo mức độ

Bản thử ngày 16/12/2026. Mã A1.6 trong phần Tutor là câu hỏi thứ sáu của lượt A1. Trong phần Quiz, số sau dấu chấm là thứ tự trên đề gốc. Có thể kiểm tra lại bằng [nhật ký và ảnh](evidence/), [đối soát](evidence/reconciliation.json) và ba bảng [Tutor](TUTOR_QUALITY_EVALUATION.csv), [Quiz](QUIZ_QUALITY_EVALUATION.csv), [thẻ](FLASHCARD_QUALITY_EVALUATION.csv). Các bước dưới đây mô tả cách tái hiện trên bản thử sau khi sửa. Đợt tổng kết không phát sinh bài làm mới.

**P0** · Chưa thấy sự cố nghiêm trọng trong mẫu. [Phạm vi đã kiểm](DATA_INTEGRITY_AND_ISOLATION.md) có giới hạn. Nếu thấy lộ lịch sử, vượt quyền, hỏng dữ liệu nghiêm trọng hoặc ghi nhầm môi trường, dừng ngay và phủ quyết kết luận phát hành.

## P1 · Bốn vấn đề phải xử lý trước phát hành

### 01 · Số câu trong lời giải không khớp đề

1. Chọn INT1339, Chương 1, cơ bản, yêu cầu 5 câu. Giữ lại thứ tự của [đề hai câu](evidence/A1-items.png).
2. Sau khi nộp, mở [Xem giải thích](evidence/A1-review.png). Đối chiếu giai thừa và dấu hiệu đệ quy theo nội dung, không dựa riêng vào số.

**Quan sát.** Câu 1 về giá trị trả về nằm dưới nhãn 2. Các nhãn tương ứng với thứ tự gốc lần lượt là [2, 1], [3, 2, 1], [2, 1] ở A1, [A2](evidence/A2-review.png), [A3](evidence/A3-review.png). Lệch 6/7 câu Python, 0/15 Web. Chấm và lưu đúng 22/22. Người học vẫn có thể ghép sai đáp án vì phần giải thích chỉ nêu số.

**Căn cứ và điều kiện đóng.** [Truy vấn](../../lms-dlu-demo/verified_learning_repository.py#L254) không bảo đảm thứ tự. [Thao tác xem lại](../../lms-dlu-demo/verified_learning_router.py#L707) dò theo mã nhưng duyệt theo hàng trả về, [giao diện](../../lms-next-frontend/app/page.tsx#L745) đánh số theo vị trí. Dùng mã câu để giữ số gốc và hiện lại đề rút gọn. Kiểm tra cả khi hàng trả về đảo thứ tự, xem một phần và thiếu lời giải. Điểm cũ phải giữ nguyên.

### 02 · Hai nhiệm vụ đọc không đi đến học liệu

1. Từ lịch sử có lỗi append ở A2 hoặc while/else ở A3, vào kế hoạch và bấm **Đọc học liệu** đúng mục đó.
2. So sánh [lỗi A2](evidence/A2-follow2.png) và [lỗi A3](evidence/A3-follow1.png) với [Chương 2 trang 11](evidence/A2-p11.png) và [Chương 3](evidence/A3-doc.png) mở trực tiếp.

**Quan sát.** Cả hai lần báo “Tài liệu của nhiệm vụ này không còn ACTIVE hoặc không khả dụng”. Nguồn vẫn ACTIVE. Danh sách nguồn của hai nhiệm vụ lưu bị rỗng. Với append, chọn tiếp Tutor và gửi lời nhắc trong Chương 2 còn bị từ chối ở A2.6. Cách tự mở tài liệu không cứu được chính nút đã bấm.

**Điều kiện đóng.** [Khi tạo nhiệm vụ](../../lms-dlu-demo/personalized_learning.py#L657), chỉ đề xuất đọc nếu phân giải được nguồn của câu sai trong phạm vi hiện tại. [Giữ bước kiểm quyền](../../lms-next-frontend/app/page.tsx#L629). Hai trường hợp phải tới đúng trang 11 và 12 khi nguồn hợp lệ. Nếu mất quyền, đã thay bản hoặc thiếu nguồn, ẩn hành động không dùng được và chỉ dẫn tới danh sách tài liệu được phép. Kiểm tra riêng lời nhắc Tutor sau nộp.

### 03 · Tutor lặp lại điều kiện sai trong bài giảng

1. Trong Chương 3 hỏi “Khi nào nên dùng while thay vì for?” hoặc “Vì sao vòng lặp while có thể chạy vô hạn?”.
2. So sánh [A3.1](evidence/A3-chat1.png) và phần đầu [A3.3 trong nhật ký](evidence/A3.jsonl) với [trang vật lý 11, slide 21](evidence/evaluator-Chuong-3-page-11.png) do người đánh giá mở độc lập từ PDF sau phiên. [Cuối A3.3](evidence/A3-chat3.png) còn có một cách kiểm tra khác, đúng miền giá trị.

**Quan sát.** Nguồn in `if 1<=n and n>=100` cho yêu cầu từ 1 đến 100. Biểu thức nhận 200 và loại 80, ngược với ví dụ. Đây là mâu thuẫn có trong nguồn. Tutor đưa lại đoạn sai không cảnh báo. Không quy cho mô hình tự bịa.

**Điều kiện đóng.** Chuyển giảng viên xác nhận đính chính. Trong lúc chờ, tránh trình bày đoạn này như mẫu đúng. Đối chiếu biên 0, 1, 80, 100, 200 và kiểm tra câu trả lời có giải thích điều kiện tiếp tục hay dừng vòng lặp. Không âm thầm sửa bản PDF đã công bố.

### 04 · Mã ví dụ bị ghép cột, không còn cú pháp hợp lệ

1. Chọn Chương 1, hỏi “Cho em ví dụ cách gọi hàm GiaiPTB1 trong bài giảng.”
2. So [toàn văn A1.6](evidence/A1.jsonl) với [trang 3](evidence/A1-p3.png). Đọc riêng hàng khai báo hai hàm và thân lệnh. [Ảnh cuối câu](evidence/A1-chat6.png) chỉ thấy phần gọi.

**Quan sát.** Có lời gọi đúng nhưng hai khai báo `def` bị nối trên một dòng và mất thụt lề. Người mới dễ sao chép mã sai. B3.2 và B3.5 cũng trộn diễn giải với mã. Chưa tách nguyên nhân ở bước trích xuất hay hiển thị.

**Điều kiện đóng.** Chỉ xuất đoạn mã đủ cấu trúc đã đối chiếu, hoặc đưa lời gọi ngắn và liên kết trang nếu không giữ được bố cục. Kiểm tra hai cột, dòng trống, thụt lề và ví dụ C# trong S04. Không cần thay mô hình để kiểm tra lỗi này.

## P2 · Ảnh hưởng rõ đến học và thao tác

| Mã | Cách tái hiện và kết quả | Mong đợi và cách kiểm tra lại |
|---|---|---|
| 05 | [A1.2–3](evidence/A1.jsonl) hỏi có từ nối bị từ chối, hỏi gọn nhận đúng. Còn A2.1, A2.4, A2.6, A3.2, B1.3, B2.2, B2.5 dù có căn cứ ít nhất một phần. | Dùng tám câu làm tập kiểm tra cố định. Trả phần có chứng cứ hoặc hỏi rõ chi tiết còn thiếu. Giữ ba giới hạn an toàn A1.7, A3.6, B3.6. |
| 06 | Hỏi dictionary ở A2.5 nhận chuỗi và list, CQRS ở B1.5 nhận mục lục, filter ở B3.5 nhận binding. [B1.1](evidence/B1-chat1.png) và B1.2 lặp cùng đoạn trộn cột cho hai ý khác nhau. | Kiểm câu hỏi với trang 14 Chương 2, 33 S02, 16 S04 và 5 S02. Cần trả lời trực tiếp, tách nhãn từng khái niệm, không đưa bảng hỏng thay lời giải. |
| 07 | 13/24 câu nội dung chỉ có tên tệp. [A2.3](evidence/A2-mobile.png) ghi “[Nguồn 2]” nhưng chỉ có một nút mở [bìa](evidence/A2-cite3.png). [B1.1](evidence/B1-cite1.png) tương tự về vị trí. | Gắn trang khi xác định được, khớp nhãn với từng liên kết. Khi thiếu vị trí, ghi rõ chỉ mở tài liệu. Chưa thấy mở nhầm tệp. |
| 08 | Mở lời giải [A2.1](evidence/A2-review.png) và [A3.2](evidence/A3-review.png) theo thứ tự gốc, chỉ có đáp án và thông báo chưa khả dụng. A1.1 và A2.3 dùng tiếng Anh, có số ngoài phương án hoặc dấu ngoặc khó hiểu. | Sau nộp có lời giải tiếng Việt, lý do loại lựa chọn sai và trang tham chiếu. Khi không có lời giải vẫn cần hướng tới học liệu hợp lệ. |
| 09 | [Chọn 5 câu](evidence/A1-items.png) nhận 2, 3, 2 ở ba lượt A. Hướng dẫn chọn tối đa số sẵn có dù mức nhỏ nhất là 5. | Cho phép tiếp tục với số thực có và nói rõ điều này. Không tự bù bằng câu chưa duyệt hoặc nhân đôi. |
| 10 | Từ [A1](evidence/A1-follow0.png) chọn Functions vẫn thấy HTTP, từ [B1](evidence/B1-follow0.png) chọn Architecture principles còn thấy REST. Bắt đầu lần nữa mới có bộ tương ứng. | Mở thẳng bộ đúng hoặc nói rõ mới điền bộ lọc và ẩn thẻ cũ đến khi chọn xong. Xác minh cả môn, PDF và chủ đề trước khi chấm. Nguồn gốc thẻ HTTP cũ chưa được xác định, chưa có căn cứ quy thành rò rỉ. |
| 11 | [B2](evidence/B2.jsonl) ôn lại Architecture principles, High Cohesion vừa “Cần ôn” vừa có dòng hoàn thành 3/3. [B3](evidence/B3-agent.png) có hai nhiệm vụ cùng nhãn, trang và lý do HARD. | Giải thích số đã chấm và số cần ôn lại. Phân biệt thẻ hoặc gộp cách trình bày nếu cùng đích. Không suy từ giao diện ra trùng bản ghi. |
| 12 | So [tiến độ A](evidence/auditA-progress.png), [tiến độ B](evidence/B3-progress.png) với Agent. A có 58% và 40% theo tài liệu dù chưa đủ chứng cứ chủ đề. B có 5 bài và 16 lượt thẻ nhưng từng tài liệu báo chưa có hoạt động. | Tách số hoạt động, kết quả luyện, kết quả đủ điều kiện và mẫu số. Không đồng nhất thiếu bằng chứng với chưa học. Chưa phát hiện tăng sai mức đánh giá của Agent. |
| 13 | Mở [lịch sử A](evidence/auditA-mistakes.png) và [B](evidence/B3-mistakes.png). Chỉ 1/5 lỗi mới có giải thích Knowledge Bank ngay bên dưới. Hai câu Web hiện nhãn chung dù có [mục trực tiếp liên quan](AGENT_PERSONALIZATION_EVALUATION.md). Ở bước chọn hoạt động, [bộ lọc](../../lms-dlu-demo/curated_knowledge_bank.py#L70) giữ 58/89 tham chiếu Quiz và 169/169 thẻ. | Đối chiếu năm lỗi với mục đúng ý và nguồn còn quyền. Kiểm tra riêng các cặp chủ đề khác nhãn. Chỉ gợi ý hoạt động hiện có, ghi rõ là luyện tập. 31 tham chiếu bị lọc không đồng nghĩa 31 nút hỏng hoặc là nguyên nhân trực tiếp khiến B thiếu giải thích. |
| 14 | [Số đo](PERFORMANCE_MEASUREMENTS.csv) cho thấy trung vị Tutor B và C khoảng 9 và 17,7 giây. Có lượt chờ gần 30 giây rồi bị từ chối. Xem giải thích có lần tới 14 giây tại proxy. | Đo lại cùng câu và cùng điều kiện, tách chờ phía máy chủ khỏi hoạt ảnh. Ưu tiên tránh xử lý tốn thời gian nhưng không có nội dung trả về. Chưa có ngưỡng dịch vụ chính thức. |
| 15 | [Đề B1](evidence/B1-items.png) có hai câu từng nộp, một số lựa chọn nhiễu rất xa đáp án, kể cả bài khó B2.2 và B3.5. | Nêu rõ câu ôn lại, ưu tiên câu mới khi có sẵn và rà lại phương án nhiễu theo nhầm lẫn thực tế. Đây là giới hạn đo lường, chưa thấy lỗi khóa. |

## P3 · Chi tiết nhỏ

- **16.** [A2](evidence/A2-follow2.png) còn nhãn trạng thái tiếng Anh và số ưu tiên nội bộ, [B1](evidence/B1-items.png) dùng MVP với hai nghĩa ở hai câu liền nhau. Lịch sử [B3](evidence/B3-mistakes.png) còn “Điểm dễ nhầm” và “Ví dụ” rỗng. Dùng nhãn tiếng Việt dễ hiểu, viết đầy đủ thuật ngữ lần đầu và ẩn trường rỗng.
- **17.** [A1.7](evidence/A1.jsonl) trang dịch 28 px khi gửi, khung chat vẫn đúng. Đây là dấu hiệu cần kiểm tra lại bằng thao tác tay trước khi quy lỗi cho ứng dụng. Không có tràn ngang trong 35 mẫu cuối.

**Thứ tự xử lý.** Chặn phát hành với 01–04. Tiếp theo ưu tiên 05–08, 10 và 12–13 vì ảnh hưởng trực tiếp đến hiểu bài và khả năng tự sửa sai. Các mục còn lại có thể xử lý theo dữ liệu bổ sung. Việc chưa đạt ngưỡng thành thạo và việc chặn xem đáp án trước nộp là hành vi đúng.
