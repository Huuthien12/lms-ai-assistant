# Agent V2 và lộ trình sau lỗi

## Kết quả kiểm tra

[Trước](auth-start.json) có 1/5 lỗi mới có giải thích. [Sau](auth-final.json) cả năm lỗi có mục phù hợp, liên kết trả đúng byte theo SHA-256 và phiên bản ACTIVE. Hai câu Web trước mang nhãn chung của đề. Hiện dùng nhãn của câu và tên mục chi tiết. Trang của chunk Web vẫn có thể null. Trang trong bảng đến từ mục đã đối chiếu PDF.

| Lỗi | Mục | Học liệu và trang mở | Thẻ thử | Câu luyện thử |
|---|---|---|---|---|
| A04-r1, điều kiện dừng | 01-008 | Chương 1, 9 | 01-008 | 01-005 |
| B03-r1, append | 02-024 | Chương 2, 11 | 02-004 | 02-002 |
| C05-r1, while/else | 03-009 | Chương 3, 12 | 03-014 | 03-010 |
| Web 05-011, DELETE | 05-020 | S03, 10 | 05-012 | 05-011 |
| Web 06-014, nhãn và phiên bản | 06-010 | S04, 15 | 06-015 | 06-014 |

Bảng dùng đuôi mã. [Kết quả từng lượt](journey.json) lưu ID đầy đủ. Hai câu Web chỉ có một lựa chọn luyện cùng mục nên có thể gặp lại câu đã làm. Đó là ôn lại. Không tính hai lần thành hai quan sát độc lập.

## Từ bằng chứng đến hành động

1. Lấy bài đã nộp theo người và học phần. Xác định câu, phương án đã chọn và chất lượng bằng chứng. Với câu đã duyệt, yêu cầu đúng mã và kiểm tra fingerprint, phiên bản, nguồn. Với câu luyện, yêu cầu mã được bộ chọn chấp nhận cùng tài liệu, phiên bản và hash. Không gán hàng loạt các mục cùng tên. Nếu thiếu bằng chứng thì chỉ dẫn đối chiếu học liệu.
2. Chọn danh sách phẳng hoặc riêng phần tử cuối của đối số trong hai câu append là dấu hiệu *có thể* nhầm extend. Không kết luận yếu Python. [Ảnh gợi ý](A-2-plan.png) cho thấy cả phát biểu quan sát và giới hạn của suy luận. Với DELETE, nêu sự khác nhau giữa mã phản hồi và hiệu ứng cuối. [Với phiên bản](B-4-plan.png), lời giải tách nhóm nhãn và ánh xạ phiên bản.
3. Trong các lỗi gần nhất còn phù hợp, lấy tối đa ba mục khác nhau có đích cụ thể. Mức 84, 83, 82 ưu tiên theo thứ tự, không phải xác suất. Giữ quy tắc cũ cho lỗi lặp, kết quả đủ bằng chứng và tự đánh giá. Câu đúng mới hơn cùng ID làm mất ưu tiên ôn riêng cho lỗi cũ. Giới hạn lịch sử gần là 50 hoạt động. Không suy rộng từ việc làm đúng lại cùng câu.
4. Đọc và hỏi dùng nguồn ghi trong nhiệm vụ. Bấm **Đánh dấu đã ôn** mới ghi hoàn thành thủ công. Thẻ cần GOOD/EASY, câu luyện cần lượt nộp phù hợp sau khi tạo, cùng tài liệu và thuộc tập ID. Hoàn thành hoạt động không có nghĩa đã hiểu. Kế hoạch đang lưu giữ các mục đã hoàn tất qua đánh giá lại. Tạo nhiệm vụ không tự đánh dấu.
5. Kiểm tra lại đích khi đọc kế hoạch và khi nạp bài. Nếu tài liệu bị gỡ, không hiện nút thực thi. Chỉ khôi phục nhiệm vụ đọc cũ rỗng khi có đúng một mục được duyệt và xác minh được nguồn. Đã bấm trực tiếp nhiệm vụ while/else cũ. append cũ không được khôi phục bằng cách sửa SQL, đường này được thử trên kế hoạch mới trong bộ nhớ.

## Mức tin cậy

[Kiểm thử chuỗi](checks/journey.py) xác minh lưu lỗi, chủ đề, nội dung, trang, đường hỏi, lựa chọn thẻ và đề, đánh giá lại, đọc kế hoạch đã lưu và từ chối người khác. [Ca âm](checks/negative.py) gồm thiếu mục, thiếu từng loại hoạt động, nguồn bị thu hồi, hai lỗi lặp và tín hiệu đúng sau sai. [Trình duyệt](browser.json) đi qua ba chuỗi. Hai chuỗi còn lại dùng FastAPI và kiểm tra đường dẫn qua phiên thật. Không ghi vào SQL để diễn lại lỗi.

Điểm luyện, số lượt thẻ và số câu tin cậy tách biệt. Cần **5 câu tin cậy khác nhau trong một chủ đề** để tổng hợp. Danh mục đã duyệt có nhiều nhất hai câu mỗi chủ đề, Web chưa có câu loại này. Hai hồ sơ thật và năm luồng thử đều chưa có điểm tổng hợp. Chỉ số lịch sử theo tài liệu thuộc cơ chế cũ và có nhãn riêng. Kiểm tra đủ năm câu dùng dữ liệu tổng hợp. Muốn hiển thị mức đánh giá có ý nghĩa cần thêm câu được thẩm định, chưa có lý do thay Agent V2.
