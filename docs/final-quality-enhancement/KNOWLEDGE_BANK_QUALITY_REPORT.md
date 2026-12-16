# Chất lượng Knowledge Bank

Ứng dụng đọc [knowledge_bank.json](../../DeepTutor_Knowledge_Bank_v1/knowledge_bank.json) qua [curated_knowledge_bank.py](../../lms-dlu-demo/curated_knowledge_bank.py). Thư mục v1 chứa cả nội dung mở rộng, schema 1.0, bank_id deeptutor_knowledge_v1. Không lấy tập ứng viên 142 mục trong thư mục v2 làm số liệu triển khai. Mốc đầu là 128, gồm 48 Python và 80 Web. Sau sửa là **136**, gồm 54 và 82.

| PDF ACTIVE | Trang vật lý | Mục sau | Nội dung thêm |
|---|---:|---:|---|
| Chuong 1.pdf, cùng SHA-256 với 5.pdf | 13 | 17 | 01-019 hàm và chương trình con, 01-020 căn bậc hai |
| Chuong 2.pdf | 17 | 22 | 02-024 append và extend, 02-025 list và tuple |
| Chuong 3.pdf | 16 | 15 | 03-019 giới hạn, 03-020 chọn while hoặc for |
| S02 Web Application Architectures | 38 | 32 | 04-032 MVC và MVVM |
| S03 Restful API and API Design | 20 | 26 | 05-027 PUT và PATCH |
| S04 ASPNET10 Minimal WebAPI | 20 | 24 | Sửa các mục sẵn có về DI, filter, kết quả và phiên bản |

[Danh mục và đối chiếu từng liên kết](audit.json) ghi tiêu đề, mã mục, mã chủ đề, cụm nhận dạng, PDF, trang, ví dụ và các ID liên quan. Mã mục là định danh chi tiết. Chủ đề ngoài danh mục dùng mã cục bộ từ nhãn, có thể đổi khi đổi tên, chưa có hệ phân loại Web được giảng viên xác nhận. 36 mục có cụm nhận dạng trực tiếp. Các mục khác dùng tiêu đề, từ khóa và bí danh.

## Đối chiếu nội dung

- Chương 1 trang 2–3 có ví dụ GiaiPTB1. Bản Markdown và docstore đã đặt hai khai báo def cùng dòng trước khi hiển thị. Không thể khôi phục thụt dòng đáng tin cậy chỉ bằng CSS. 01-002 dùng lời gọi ngắn, giải thích tham số và điều kiện tránh chia cho 0. 01-008 phân biệt định nghĩa trên số nguyên dương ở trang 8 và mã bao gồm 0 trang 9.
- Chương 2 trang 7 xác nhận chèn cuối. Ví dụ bằng hình ở trang 11 cho thấy append giữ nguyên đối số và extend tách từng phần tử. 02-001, 009, 011, 023 bổ sung thay chuỗi, tra khóa, đổi hoa và sắp theo khóa. Câu chữ về remove ở trang 7 dễ gây nhầm nên không dùng làm định nghĩa.
- Chương 3 trang 11 có điều kiện sai ở cận trên. Mẫu xuất 80 mâu thuẫn với điều kiện in. 03-019 ghi rõ đính chính, đối chiếu điều kiện nhập lại trang 8. 03-005, 007, 009, 011 và 018 tách vòng vô hạn, break, continue, else và đếm ô.
- S02 trang 5 tách coupling khỏi SoC, trang 25–26 phân biệt Aggregate và Bounded Context, trang 33 cho phép CQRS chung DB. S03 trang 6–10 tách phương thức, đường dẫn, trạng thái, tính lũy đẳng. S04 trang 8–9 phân biệt query với DI, trang 11 kiểu trả về, 12 và 15 nhãn với phiên bản, 16 filter.
- Sáu cặp khác trang ban đầu có căn cứ bổ sung. Đã đưa vào cả trang định nghĩa và minh họa cho 01-002, 03-005 (hai liên kết), 06-003, 04-017, 02-023. Liên kết mở trang đầu của nhóm. Chưa có nút riêng cho từng trang.

## Kiểm định

[Trình kiểm](checks/audit.py) dùng sáu bản ACTIVE, băm gốc, phiên bản, danh sách chunk, bộ chọn thật và đối chiếu bản biên soạn. 0 lỗi, 0 cờ sau rà soát. Không có tiêu đề, câu hỏi hay mặt trước trùng theo chuẩn hóa của script, không còn cặp vượt ngưỡng giống văn bản 0,89. Có giao thoa khái niệm giữa mục tổng quát và mục con. Heuristic từ khóa kiểm tra sâu năm đường trọng điểm, chưa chứng minh tính đúng ngữ nghĩa mọi cặp. Ca âm thay bản sao trong bộ nhớ bắt thiếu ID, sai môn, trang, metadata, nội dung trùng, thiếu giải thích, nguồn mất hiệu lực, nhãn, gán tin cậy sai và liên kết đáng ngờ.

12 mục chỉ có nội dung để đọc/hỏi, gồm logarit, đổi góc, sleep, các giới hạn kiến trúc 04-024 đến 031 và 06-025. Không tự tạo nhiệm vụ luyện khi không có đích. Chưa có chứng nhận học thuật cho nội dung mới. [Bằng chứng toàn vẹn](reconciliation.json) đối chiếu cả sáu PDF gốc. Không sửa file, chỉ mục hoặc bản công bố.
