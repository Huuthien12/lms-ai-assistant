# DeepTutor question bank — draft v1
90 câu, 6 PDF, mỗi PDF 5 basic + 5 intermediate + 5 advanced. Mixed là bộ lọc, không lưu như độ khó. JSON tổng hoặc 6 JSON riêng, không nhập cả hai. Trang PDF bắt đầu từ 1. SHA256 tính từ PDF gốc. Ví dụ code/tình huống mới do ChatGPT biên soạn dựa trên nội dung trang, không phải trích nguyên văn. Không phải ngân hàng đã được giảng viên duyệt.

## Codex integration
1. Đọc schema hiện tại, ánh xạ course_code, topic và difficulty sang catalog/enum thật (không giả định basic=easy nếu chưa kiểm tra). Giữ ID ổn định, không ghi đè ngân hàng cũ.
2. Dry-run đối chiếu từng SHA256 với publication ACTIVE đúng course, lấy document/version/page binding thực. Không khớp thì bỏ qua và báo lỗi. Không tự tạo publication hoặc dùng tên file làm bằng chứng duy nhất.
3. Chỉ nhập vào môi trường test sau xác nhận. Upsert idempotent theo ID; không xóa lịch sử. Giữ pending_instructor_review và assessment_eligible=false; nếu schema không hỗ trợ practice-only, chưa đưa vào luồng mastery. Giảng viên duyệt từng câu trước khi kích hoạt đánh giá.
4. Chọn theo course, tài liệu ACTIVE, topic, độ khó, không lặp ID; mixed phân bổ gần đều, không tự đổi mức nếu thiếu. Trả số lượng thật. Không gửi đáp án/giải thích trước khi nộp; chấm server-side.
5. Kiểm thử cả hai học phần, ba độ khó và mixed, lọc tài liệu, phân quyền, retired source, submit và Agent. Không chạy code sinh viên, không sửa production, không thay schema nếu chưa được duyệt.

## Lưu ý nội dung
Chương 2 trang 7 mô tả remove chưa chính xác; không dùng câu hỏi remove. Chương 3 trang 11 có lỗi điều kiện break; câu hỏi sửa lỗi nêu rõ. Chương 3 trang 13 có đoạn nhầm while/for; dùng trang 14 cho ví dụ for/else. Không dùng time.clock cũ hoặc eval đầu vào. Câu C# chưa compile; câu Python chưa chạy kiểm thử tự động. Độ khó là phân loại biên soạn, chưa hiệu chỉnh thực nghiệm. Không có dữ liệu sinh viên. Không có Flashcard trong gói này.
