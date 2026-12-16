# Đối chiếu ngân hàng và Agent

[Trước](audit-before.json) và [sau](audit-after.json) đều có 136 mục kiến thức. Quiz hợp lệ tăng từ 90/90 lên 150/150. Liên kết thẻ tăng từ 170 lên 228 cho 180 thẻ. 17 liên kết câu đánh giá giữ nguyên. Không có lỗi hoặc cờ nghi vấn của bộ kiểm tra hiện hành.

| Tài liệu | Quiz / thẻ trước → sau | Câu sai thử | Mục kiến thức | Trang đã mở trong Chrome cho cả câu và thẻ |
|---|---|---|---|---:|
| Chương 1 |15/20 → 25/30|01-018|01-018 Tạm dừng bằng sleep|11|
| Chương 2 |16/21 → 25/30|02-017|02-001 Phương thức chuỗi|1|
| Chương 3 |14/20 → 25/30|03-016|03-003 Rẽ nhánh|3|
| S02 |15/20 → 25/30|04-017|04-012 Dependency Rule|28|
| S03 |15/20 → 25/30|05-016|05-006 Mã trạng thái|9|
| S04 |15/21 → 25/30|06-016|06-003 Route và constraint|7|

## Phương pháp

- [inventory.py](inventory.py) gọi loader và validator hiện có với ledger demo. Mỗi đợt thêm một tài liệu. Kiểm tra khóa định danh, bốn lựa chọn, siêu dữ liệu, SHA256 tệp gốc, trang vật lý, ID chunk thuộc bản phát hành, quan hệ theo nhãn cụ thể và khả năng chọn lại theo mục kiến thức. [verify.py](verify.py) còn thử sai môn, phiên bản cũ, băm sai và RETIRED cho cả hai ngân hàng trên từng tài liệu. Các trường hợp này đều bị loại.
- Ràng buộc mới kế thừa phiên bản và tập tham chiếu đã có của chính tài liệu. Ưu tiên băm văn bản đúng trang đã có trong cùng ngân hàng. Với 15 câu ở trang chưa có mẫu Quiz, dùng dấu vân tay trang từ bảng pdfplumber của manifest thẻ cùng tệp. Băm văn bản phụ thuộc bộ trích xuất. Danh sách chunk ở mức tài liệu không chứng minh từng chunk nằm trên trang dẫn. Trang được đối chiếu riêng. Không đổi PDF, ledger hoặc chỉ mục.
- [api.py](api.py) gọi router thật qua TestClient, chọn đúng PDF, nhãn và mức của từng mục mới. Nộp lựa chọn A cho 60 câu để kiểm tra chấm đúng và sai. 14 đúng, 46 sai là dữ liệu kiểm thử. 24/24 lỗi Python và 22/22 lỗi Web có mục kiến thức mong đợi trong hồ sơ. API tạo đề không có khóa hoặc lời giải. Đọc trước khi nộp trả 409, tài khoản còn lại đọc sau khi nộp trả 403. Sau nộp so sánh số đúng, khóa, trình tự, lời giải và nguồn. 58 thẻ trả đúng hai mặt và đọc lại được đánh giá. Không gọi model qua bộ giả lập, truy xuất vector ngoài dự kiến sẽ làm kiểm thử lỗi.
- [5 ca cũ](journey.json) và [6 ca mới](new-journey.json) chạy riêng trong RAM. Mỗi ca có bốn đích đọc, Tutor, thẻ và Quiz. Kiểm tra nguồn theo mục kiến thức, câu hỏi Tutor, ID hoạt động, đánh giá và trạng thái sau khi tải lại kế hoạch. Không tăng mastery. Kế hoạch chứa cả ID mới ở sáu ca. Khi chỉ xin một mục, bộ chọn có thể trả mục cũ cùng khái niệm. Ví dụ 03-016 ôn lại bằng 03-006 và 04-017 bằng 04-011. Mức khớp theo chủ đề có thể rộng hơn lỗi cụ thể. Trang đầu của mục kiến thức nhiều trang có thể khác trang của câu.
- [ui.cjs](ui.cjs) dùng Chrome 1440 × 1000, đăng nhập demo A/B tại 3001, đọc danh sách phát hành và tệp thật qua proxy. Các thao tác học chuyển vào fixture cũ dùng FastAPI, ledger và docstore cô lập, lưu RAM. [Kết quả](browser.json) có 6 đề, 6 lượt trả lời, 6 lượt đánh giá và 12 lần mở HTTP 200 với SHA256 và fragment đúng. Mỗi lần yêu cầu 5 mục ở nhãn hẹp, nhận đúng 1 mục cơ bản. Đây là kiểm thử giao diện tích hợp cô lập. Không ghi thử vào SQL hoặc xác nhận mọi đường dẫn sản xuất.

## Cách tìm trong demo

Chọn đúng môn và PDF ở Luyện tập hoặc Thẻ ôn tập. Nhập nhãn tương ứng theo thứ tự bảng trên **Tạm dừng**, **Kiểm tra chuỗi**, **Chuỗi điều kiện**, **Các lớp Clean Architecture**, **Mã phản hồi**, **Ánh xạ HTTP** và chọn Cơ bản. Các nhãn khác có trong [danh mục bổ sung](verified.json). Bộ chọn có thể ưu tiên câu đã duyệt nếu dùng nhãn đánh giá Python. Không thay đổi thứ tự ưu tiên hay ngưỡng năm câu đã duyệt phân biệt.
