# Phạm vi học liệu trước và sau

Số liệu lấy từ bộ chọn theo mã môn, document_id và phiên bản ACTIVE. [Trước](inventory-before.json) và [sau](inventory-after.json) có SHA256, ID, phiên bản, chủ đề, câu hỏi và trang vật lý của từng mục. [Đối chiếu theo khái niệm](audit-before.json) ghi cả liên kết đã duyệt. Tệp 5.pdf trong kho gốc được phát hành dưới tên Chuong 1.pdf, SHA256 ca8c653f984996165c0e2991e68877b9a3ece8f2dc7054ca8f1e01a28597546f.

| PDF theo thứ tự kiểm tra | Quiz | Thẻ | Nhãn chủ đề khác nhau | Mục kiến thức | Liên kết thẻ | Câu đã duyệt riêng |
|---|---:|---:|---:|---:|---:|---:|
| INT1339 · Chuong 1.pdf |15 → 25|20 → 30|6 → 19|17|21 → 31|5|
| INT1339 · Chuong 2.pdf |16 → 25|21 → 30|6 → 15|22|34 → 43|7|
| INT1339 · Chuong 3.pdf |14 → 25|20 → 30|15 → 26|15|24 → 34|5|
| INT2001 · S02_Web_Application_Architectures.pdf |15 → 25|20 → 30|14 → 27|32|28 → 38|0|
| INT2001 · S03_Restful_API_and_API_Design.pdf |15 → 25|20 → 30|18 → 28|26|31 → 41|0|
| INT2001 · S04_ASPNET10_Minimal_WebAPI.pdf |15 → 25|21 → 30|15 → 26|24|32 → 41|0|
| Tổng |90 → 150|122 → 180|—|136|170 → 228|17|

Mỗi câu luyện tập có một liên kết kiến thức. Nhãn là chuỗi khác nhau trong từng PDF, gồm cả chủ đề hẹp. Số nhãn không đo số kỹ năng độc lập. Thứ tự độ khó là cơ bản / trung bình / nâng cao. Quiz trước là 5/5/5 trừ tài liệu 2 có 5/6/5 và 3 có 5/5/4. Thẻ trước là 8/7/5 trừ tài liệu 2 và 6 có 8/8/5. Sau mở rộng mỗi tài liệu có Quiz 8/10/7 và thẻ 11/11/8.

## Lý do chọn nội dung

1. **Hàm**. Kho đã hỏi phân loại, đệ quy, LIFO, lambda, mặc định, làm tròn và biên ngẫu nhiên. Tránh thêm biến thể tính giai thừa hoặc nhân hai số. Bổ sung phân biệt mô tả với hành vi, chờ và trả quyền điều khiển, gán toàn cục, đơn vị góc, logarit, căn và ghép kết quả. Không dạy lại clock cũ.
2. **Kiểu dữ liệu**. Kho đã phân biệt append, insert, tham chiếu, slicing, tuple, dictionary và set. Câu và thẻ đã cùng hỏi upper, giao tập và loại trùng đã có ví dụ. Bổ sung kiểm tra tiền tố/hậu tố, đọc và cập nhật theo khóa, đảo so với sắp, chọn khóa theo năm và tạo hàng độc lập. Tránh chỉ đổi số trong ví dụ ma trận dùng chung hàng.
3. **Điều khiển**. Kho đã có thụt dòng, so sánh, sai số, range, break, continue và else. Đã có cả câu và thẻ về điểm 7 và while sai từ đầu. Bổ sung nhánh đầu đúng, pass so với bỏ lượt, hướng bước, đầu vào tại biên, dãy rỗng và số lượt bên trong thay đổi. Giữ nguyên loại trừ 03-011. Dùng điều kiện trang 8, không lấy lỗi in trang 11 làm đáp án. Đây là đối chiếu kỹ thuật, chưa có phê duyệt đính chính của giảng viên.
4. **Kiến trúc**. Kho có SoC, SRP, MVC/MVP/MVVM, SOA, CQRS, Entity và Value Object. Đã có bài đọc cache hit/miss, dễ lặp định nghĩa. Bổ sung đường ghi, giới hạn mở rộng, kiểm thử View, điểm nghẽn, Aggregate, vị trí adapter và tác dụng phụ trong Query.
5. **REST**. Kho có stateless, URI, GET/POST/PATCH, DELETE lặp, phân trang, phiên bản và HATEOAS. Không lặp tình huống DELETE hoặc cursor. Bổ sung mức thấp Richardson, mã 204/503, trường phản hồi, phối hợp bộ lọc, số mục và lựa chọn dạng URI.
6. **Minimal API**. Kho đã hỏi MapGet, DI, route int, validation khi Qty=0, nhóm, phiên bản, filter và SSE. Bổ sung PUT, nguồn dữ liệu, thứ tự Build, chọn dịch vụ theo khóa, biên 1000, thành công có kiểu, ghép tiền tố, YAML và hướng truyền.

Đã kiểm tra mỗi đợt bằng bộ kiểm tra hiện có rồi mới chuyển tài liệu. Không có trùng văn bản chuẩn hóa trong cùng loại hay cảnh báo tương tự từ 0,89. Có chủ đích ôn cùng khái niệm giữa hai loại học liệu. Độ giống câu chữ không loại trừ mọi trùng nghĩa. Dừng ở các trường hợp trên vì thêm nhiều câu cùng mẫu sẽ chủ yếu thay dữ kiện. Các phần ngoài sáu PDF và độ khó thực nghiệm chưa được đánh giá.
