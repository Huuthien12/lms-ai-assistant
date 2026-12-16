# Đề xuất nghiên cứu với sinh viên thật

**Câu hỏi chính.** Với cùng học liệu, Tutor, Quiz và thẻ, việc được cung cấp gợi ý cá nhân hóa của Agent V2 có giúp sinh viên vận dụng kiến thức vào tình huống mới sau hai tuần tốt hơn so với tự chọn hoạt động không?

Đây là đề xuất cho giai đoạn sau. Chưa tuyển sinh viên, chưa triển khai thử nghiệm và chưa có kết quả ở người. Sáu phiên mô phỏng chỉ giúp nhận diện vấn đề cần sửa và chọn kịch bản.

## Điều kiện trước khi tuyển

1. Xử lý [P1](DEFECT_REGISTER.md), kiểm tra lại bằng cùng trường hợp, thống nhất nghĩa của chỉ số tiến độ. Giảng viên duyệt tính đúng, căn cứ nguồn và độ khó của bài đo. Tách hoàn toàn câu đo khỏi ngân hàng luyện, lời giải và gợi ý.
2. Xin phê duyệt phù hợp tại cơ sở đào tạo, giải thích và lấy đồng thuận tự nguyện. Không gắn tham gia với điểm môn học. Cho phép rút lui, có lựa chọn học tương đương và mở lại hỗ trợ cá nhân hóa cho nhóm đối chứng khi nghiên cứu kết thúc.
3. Đăng ký trước giả thuyết, tiêu chí chọn mẫu, thời điểm đo, thước đo chính, mức chênh lệch có ý nghĩa giáo dục, cỡ mẫu, cách xử lý thiếu dữ liệu, tiêu chí dừng và kế hoạch phân tích. Khóa phiên bản phần mềm và học liệu trong đợt đo.

## Thiết kế khả thi

| Thành phần | Đề xuất |
|---|---|
| Đối tượng | Sinh viên đang học một trong hai môn. Mỗi người chỉ tham gia một môn. Ghi nhận kiến thức ban đầu và mức từng dùng DeepTutor. Dùng không gian nghiên cứu riêng để tránh lịch sử cũ không cân bằng. |
| Phân bổ | Ngẫu nhiên 1:1 trong từng môn và nhóm trình độ đầu vào, che phân bổ đến sau tiền kiểm. Nếu học cùng lớp dễ chia sẻ gợi ý, cân nhắc ngẫu nhiên theo lớp trước khi tuyển, tăng cỡ mẫu và phân tích theo cụm. |
| Nhóm can thiệp | Nhận kế hoạch và gợi ý ưu tiên theo lỗi đã nộp, hoạt động đã thực hiện và tự đánh giá thẻ. Được quyền bỏ qua. |
| Nhóm đối chứng | Cùng quyền dùng PDF, Tutor, câu luyện, lời giải sau nộp, thẻ và lịch sử cá nhân. Có cùng danh mục hoạt động theo thứ tự cố định, không hiện xếp hạng hay lời nhắc cá nhân của Agent. Giữ quy tắc chọn thẻ trong bộ như nhau. |
| Liều học | Ba buổi có cùng thời lượng, cùng đề cương và hướng dẫn, trên ba ngày riêng trong một tuần. Bài luyện mở đầu tương đương để cả hai nhóm có cơ hội tạo bằng chứng. Không ép người học mắc lỗi. |
| Hạn chế nhiễu | Giữ cùng điều kiện thiết bị và hỗ trợ giảng viên. Ghi nhận việc học thêm, chia sẻ gợi ý và dùng công cụ ngoài. Không cho xem lời giải bài đo trước khi hoàn tất lần đo cuối. Người chấm không biết nhóm. |

## Đo gì và khi nào

- **Trước học.** Làm bài nền theo môn, gồm đọc hiểu mã hoặc suy luận tình huống và giải thích ngắn. Thử trước các phiên bản tương đương với nhóm riêng để phát hiện câu mơ hồ, hiệu ứng trần và chênh độ khó.
- **Ngay sau buổi thứ ba.** Bài mới cùng chuẩn đầu ra, đo vận dụng tức thời, thời gian làm bài và độ tự tin. Ghi riêng phản hồi về tính rõ ràng, độ tin cậy, việc tìm nguồn và lý do bỏ qua gợi ý.
- **Sau 14 ngày kể từ buổi cuối.** Kết quả chính là điểm 0–100 của một bài chuyển giao chưa gặp, không trợ giúp. Ví dụ cho Python là giải thích biến đổi danh sách lồng trong dữ liệu khác và dự đoán vòng lặp dừng ở đâu. Với Web, phân tích trạng thái tài nguyên khi yêu cầu được gửi lại hoặc chọn cách gắn phiên bản cho một API khác. Đảo thứ tự hai đề tương đương cân bằng giữa hai nhóm.
- **Phụ.** Điểm nhớ khái niệm ở lần đo trễ, thay đổi từ bài ngay sau học, thời gian tìm đúng nguồn, tỷ lệ sửa được cùng loại lỗi bằng câu mới và sự phù hợp giữa tự tin với kết quả. Chấm phần giải thích theo đáp án và tiêu chí đã khóa. Hai giám khảo chấm độc lập một phần đã định trước, báo độ nhất trí và xử lý bất đồng theo quy tắc chung.

Không dùng số lần đăng nhập, hoàn thành kế hoạch, tự chấm EASY hay điểm luyện lặp làm thước đo chính. Ghi riêng việc gợi ý có thật sự được hiển thị, có đúng môn và mở được, số lần chọn, số lần lỗi. Đây là dữ liệu để biết can thiệp đã được cung cấp đến đâu.

## Cỡ mẫu và phân tích

**Ước lượng để lập kế hoạch.** Nếu giảng viên coi chênh 5 điểm là đáng kể và độ lệch chuẩn dự kiến 12,5 điểm, hiệu ứng chuẩn hóa là 0,4. Với hai nhóm độc lập, kiểm định hai phía, mức 0,05 và lực kiểm định 80%, xấp xỉ chuẩn cho mỗi nhóm là 2 × (1,96 + 0,84)² / 0,4² = 98 người hoàn tất. Dự phòng mất 15% cho khoảng 116 người mỗi nhóm, 232 người tổng cộng cho một so sánh gộp. Đây là giả định minh họa, chưa ước lượng từ hai vai mô phỏng. Tính lại sau thử nhỏ, kiểm tra khác biệt giữa môn và hiệu ứng cụm nếu có. Nếu chỉ tuyển được một lớp nhỏ, báo nghiên cứu khả thi cùng khoảng bất định, không kết luận hai phương pháp tương đương.

- Phân tích chính theo nhóm được phân ban đầu, kể cả khi không bấm gợi ý. Ước lượng chênh điểm trễ có điều chỉnh điểm nền, môn và biến phân tầng. Báo số người từng bước, chênh tuyệt đối, khoảng tin cậy 95% và hiệu ứng chuẩn hóa. Chỉ gộp nếu tiêu chí chấm và thang điểm có thể so sánh. Nếu không, chọn trước một môn làm phân tích chính và tính lại cỡ mẫu.
- Báo riêng hai môn, mức dùng thực tế và kết quả phụ theo kế hoạch đã đăng ký. Không dùng phân nhóm sau khi biết điểm để rút kết luận chính. Thời gian học thực tế và số lần bấm có thể chịu ảnh hưởng của can thiệp, chỉ phân tích bổ sung.
- Ghi tỷ lệ và lý do mất theo dõi từng nhóm. Quy định trước phương pháp bù dữ liệu thiếu phù hợp với giả định và phân tích độ nhạy nếu nhóm bỏ cuộc có điểm kém hơn dự kiến. Không thay điểm thiếu bằng 0 hoặc chỉ giữ sinh viên tích cực.

## Bảo vệ dữ liệu và diễn giải

Dùng mã nghiên cứu ngẫu nhiên, tách bảng liên hệ khỏi kết quả, giới hạn quyền truy cập, đặt thời hạn xóa và chỉ giữ dữ liệu cần phân tích. Không thu mật khẩu, token hay toàn văn hội thoại khi chỉ cần loại sự kiện. Tạm dừng khi có nguy cơ lộ dữ liệu hoặc nội dung sai nghiêm trọng. Ghi nhận sai lệch quy trình và thông báo cách xử lý cho người tham gia.

Chỉ kết luận về tác động của việc **cung cấp gợi ý** trong điều kiện, môn học và khoảng thời gian đã thử. Đối chiếu khoảng tin cậy với mức ý nghĩa giáo dục đặt trước. Kết quả thiếu chính xác hoặc bất lợi cũng phải công bố. Thiết kế này không so sánh DeepTutor với ChatGPT hoặc NotebookLM.
