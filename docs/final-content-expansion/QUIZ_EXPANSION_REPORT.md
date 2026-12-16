# Quiz luyện tập

60 câu mới. Mỗi câu có bốn phương án khác nhau, một khóa, giải thích đáp án và lý do loại nhiễu. [Danh sách ID, cấp độ, trang và liên kết](verified.json) đi cùng [kết quả chấm](api.json). Kho biên soạn có 151 câu, bộ chọn nhận 150. Câu DT-INT1339-03-011 vẫn bị loại. Không gộp 17 câu đánh giá đã duyệt vào tổng luyện tập.

| Tài liệu | Trước → sau | Hậu tố mới | Trang theo thứ tự ID | Khóa đối chiếu cùng thứ tự |
|---|---:|---|---|---|
| Chương 1 |15 → 25|016–025|4,9,11,9,4,6,9,5,12,7|ABACDBBBDC|
| Chương 2 |16 → 25|017–025|1,5,14,8,2,15,16,9,10|ACCBACDDC|
| Chương 3 |14 → 25|016–026|3,2,9,4,5,8,10,3,14,15,11|DCDDCADABCB|
| S02 |15 → 25|016–025|24,28,25,7,18,20,11,5,33,9|ACDDCADCDD|
| S03 |15 → 25|016–025|9,4,5,11,14,10,15,13,12,7|ACDBACDCDD|
| S04 |15 → 25|016–025|7,8,13,6,11,9,17,16,12,10|BCBAADDBAA|

Các khóa chỉ phục vụ QA trong kho nội bộ. Không đưa báo cáo vào tài liệu phát cho người làm bài. Giao diện và API chỉ cung cấp lời giải sau khi nộp.

## Đối chiếu nội dung độc lập với bước chấm

- Chương 1, 025 trang 7. Áp dụng hai lần t ↦ 2t+1 cho 4x+3. Ba lựa chọn kia sai về hệ số hoặc phần bù. Câu 024 trang 12 chỉ gọi phép tính với đầu vào khác 0, kể cả nhánh toán tử lạ.
- Chương 2, 024 trang 9. Cần khóa year đầy đủ và thứ tự giảm. Đảo đưa 2020 lên đầu, xét hàng đơn vị hoặc sắp tăng đều đưa 2018 lên đầu. Đã thay phương án tương đương mặc định của sort.
- Chương 3, 020 trang 5. Số nhỏ hơn phụ thuộc quan hệ giữa hai số. Đổi nhánh chọn số lớn hơn, kiểm tra dấu riêng của a sai với ít nhất một cặp. 025 trang 15 biến đổi ví dụ vòng lồng thành cận trong tăng dần, tổng 0+1+2+3.
- S02, 024 trang 33. Đổi cờ đã đọc là thao tác ghi dù không đổi giá hoặc chuyển bảng. Tách Command là phương án duy nhất giữ Query không có tác dụng phụ và vẫn lưu dấu.
- S03, 024 trang 12. status=done và search=hoc nối bằng & trên cùng đường dẫn. Đổi giá trị, thêm phân đoạn hoặc dùng hai dấu hỏi đều sai theo hợp đồng đã cho.
- S04, 024 trang 12. Chỉ gọi MapGet trên nhóm với phần còn lại của route mới có cả đúng đường dẫn và cấu hình nhóm. Gọi trên app có thể khớp URI nhưng thiếu kế thừa.

Rà soát khóa và nhiễu theo từng trang, sau đó chạy [các ví dụ Python viết riêng](verify.py) và [mẫu .NET 10](verify-dotnet.ps1). Bộ kiểm tra Python không chạy mã lấy từ JSON. SDK 10.0.401 biên dịch với nguồn NuGet trống, 0 lỗi, 0 cảnh báo biên dịch. Đã kiểm tra metadata GET/PUT, nhóm, Ok, ProblemDetails, bốn tổ hợp Required/Range trên tham số record. Chưa khởi động máy chủ mẫu để kiểm thử HTTP thật, chưa kiểm thử dịch vụ có khóa, OpenAPI hay luồng SSE qua mạng. Kiểm tra khóa cố định phát hiện thay đổi về sau, không thay thế đánh giá chuyên môn.

Tổng 48/60/42 theo ba độ khó, tương ứng 32%/40%/28%. Nhận biết, giải thích và vận dụng có giao nhau. Độ khó là chỉ báo biên soạn gần đúng, chưa đo cấp độ nhận thức hay phân tích đáp án theo dữ liệu sinh viên. Mọi câu mới chờ giảng viên duyệt.
