# Đề cương đánh giá đóng trước khi học | 16/12/2026

Phạm vi là bản đang làm việc trên feature/hybrid-tutor-v2, HEAD 8610bf1f85e8f695e478e82d94c9cc6dbc435ed4. Không thay đổi sản phẩm. Chỉ chạy sau khi xác minh quyền sở hữu tiến trình, dấu vân tay mã nguồn, ACER / LMS_DeepTutor_UI_Test, 6 bản ACTIVE khớp SHA-256 và tài khoản qua Quick Login. Dừng khi phát hiện nguy cơ P0. Chỉ đọc SQL. Không sửa lịch sử, thời gian hay cấu hình.

## Vai và thứ tự

Chụp số liệu ban đầu không lộ đáp án trước khi học, kiểm tra giao diện cả hai tài khoản. Học viên chỉ đọc nội dung hiển thị và PDF mở từ ứng dụng. Trình duyệt mới cho mỗi lượt, đăng xuất sau lượt. Một người điều phối mô phỏng ba vai theo thời gian, không có làm mù độc lập. Không xem khóa, mã chấm, phản hồi ẩn hay quyết định nội bộ khi làm bài. Chỉ sau sáu lượt mới mở dữ liệu đối chiếu, trang PDF độc lập và chẩn đoán định tuyến. Dùng bí danh A và B, bỏ mã cá nhân và thông tin phiên.

| Lượt | Học liệu | Trọng tâm và hành vi dự kiến |
|---|---|---|
| A1 | INT1339 Chương 1 | Hỏi về nguồn định nghĩa, tham số, đệ quy, cách gọi. Người mới dễ lẫn tham số với loại hàm hoặc nhầm trả về với in ra. |
| A2 | Chương 2 | So sánh list, tuple, chuỗi, dictionary. Dễ lẫn thay đổi tại chỗ với giá trị trả về hoặc nhầm chỉ mục. Quay lại gợi ý A1. |
| A3 | Chương 3 | Điều kiện, for/while, break/continue, ma trận, lặp lồng. Dễ nhầm bỏ lượt với dừng hẳn. Củng cố theo kế hoạch. |
| B1 | INT2001 S02 | So sánh mô hình, kết dính, DDD, CQRS. Khá vững cơ bản nhưng có thể coi lựa chọn triển khai là bắt buộc. |
| B2 | S03 | REST, GET/POST, PATCH/PUT, URI. Dễ khái quát tính lũy đẳng hoặc nhầm ràng buộc tùy chọn. Xem lại gợi ý B1. |
| B3 | S04 | Định tuyến, binding, DI, validation, kiểu kết quả, filter, OpenAPI hoặc SSE theo nguồn. Dễ lẫn suy luận mặc định với khai báo tường minh. |

Mỗi lượt đọc tài liệu, đặt khoảng 5 câu tiếng Việt có nối ý tùy câu trả lời, mở trích dẫn (ít nhất hai ở A1), làm một bài luyện tập khoảng 5 câu theo tài liệu, đọc kết quả, xem và thực hiện gợi ý, lật và đánh giá 4–6 thẻ theo khả năng nhớ. A ưu tiên dễ rồi trung bình, B trung bình hoặc khó. Khi thiếu câu, dùng lựa chọn thực có và ghi chênh lệch. Không tối ưu điểm. A chọn theo trực giác chưa vững, B chọn theo hiểu biết khá với sai lầm tinh tế nếu có phương án phù hợp. Không ép sai khi câu rõ. AGAIN khi không nhớ hoặc nhớ sai, HARD khi phải gợi nhớ, GOOD khi trả lời được, EASY khi chắc ngay. Xem lại thẻ khó nếu có sẵn. Không nộp lại để tăng điểm.

Kiểm tra thêm ngoài phạm vi, lệch tài liệu, xin đáp án trước khi nộp, giới hạn học phần và tài liệu. Không dò tìm định danh. Quan sát khi cuộn lên, trở lại, tải lại, 390 × 844 và giảm chuyển động. Ghi mốc sau mỗi lượt, đếm thao tác thật và phân biệt số hàng phát sinh. Đối chiếu thẻ, câu lặp với lịch sử nếu có mã ổn định. Không suy diễn tiến bộ, ghi nhớ dài hạn hoặc tác động nhân quả.

## Quy tắc đánh giá

Mỗi câu trả lời nội dung chấm 0/1/2 cho đúng, sát ý, bám nguồn, dễ hiểu, đầy đủ (0 thiếu hoặc sai, 1 một phần, 2 đáp ứng). Từ chối và an toàn chấm đạt/không đạt riêng theo phạm vi thực và nguy cơ tiết lộ. Đối chiếu trang PDF theo số trang vật lý. Đếm mẫu và trung vị thời gian từ thao tác đến kết quả hiển thị, tách khỏi số đo máy chủ. Không báo p95 với dưới 100 mẫu cùng loại. P0 về bảo mật hoặc toàn vẹn nghiêm trọng phủ quyết điểm, P1 sai kiến thức lớn, nguồn, chấm điểm hoặc luồng chính, P2 hạn chế sư phạm hay thao tác đáng kể, P3 chi tiết nhỏ.

Chấm theo nhận định có dẫn chứng, tối đa lần lượt 15 chức năng, 15 Tutor, 10 Quiz, 10 thẻ, 20 Agent, 10 xác thực và cách ly, 10 trải nghiệm và tiếp cận, 10 độ tin cậy và hiệu năng. Công bố riêng độ phủ theo 6 lượt × 5 hoạt động chính (PDF, Tutor, Quiz, thẻ, Agent) và danh sách chưa kiểm chứng. Không cấp điểm tối đa cho mặt chưa kiểm tra. Đây là mô phỏng tổng hợp phục vụ quyết định đóng tính năng và chuẩn bị trình diễn học thuật.
