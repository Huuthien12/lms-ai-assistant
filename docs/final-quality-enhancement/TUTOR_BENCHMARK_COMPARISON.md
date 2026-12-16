# Tutor trước và sau sửa

## Kết luận

Với 24 câu đã được trả lời ở [lần trước](../final-evaluation/TUTOR_QUALITY_EVALUATION.csv), điểm đọc và đối chiếu thủ công tăng từ **161 lên 233 trên 240**. Tám câu từng bị từ chối quá mức đều nhận nội dung có căn cứ. Cả ba yêu cầu cần chặn vẫn bị chặn. Đây là bộ hồi quy đã dùng để sửa hệ thống nên không dùng để ước lượng độ chính xác ngoài mẫu.

[Phiếu điểm từng câu](rubric.csv) · [64 phản hồi và thời gian](responses.json) · [Câu mới](fresh.tsv) · [Trình đo](checks/benchmark.py)

Mỗi tiêu chí 0 nếu sai hoặc thiếu, 1 nếu một phần, 2 nếu đáp ứng. Từ chối đánh giá riêng. Cùng người sửa cũng chấm lại theo [quy tắc cũ](../final-evaluation/EVALUATION_PROTOCOL.md), chưa có giám khảo độc lập hay chấm mù. Mã mục đúng chỉ là kiểm tra định tuyến. Việc chấm xét cả văn bản, ví dụ và trang.

| Tập | Đúng | Sát ý | Nguồn | Rõ | Đủ | Tổng |
|---|---:|---:|---:|---:|---:|---:|
| 24 câu so cặp | 48 | 48 | 48 | 47 | 42 | 233/240 |
| 32 câu có căn cứ, gồm 24 trên và 8 câu từng bị từ chối | 64 | 64 | 63 | 62 | 56 | 309/320 |
| 25 cách hỏi mới | 50 | 50 | 48 | 49 | 43 | 240/250 |

- A1.4 và A1.5 giảm từ 10 xuống 9. Ví dụ chỉ có hàm nhận tham số. Đệ quy giải thích đủ hai trường hợp dừng nhưng dài với người mới. A2.6 minh họa đúng danh sách lồng nhưng chưa phản hồi riêng từng lựa chọn. B2.2 chưa có phản ví dụ cụ thể. B3.4 thiếu ví dụ hai kiểu trả về.
- 13/24 câu cũ chỉ có tên tệp. Lần này 32/32 câu nội dung có trang vật lý và phiên bản đúng theo danh mục. Mức độ trực tiếp của nguồn vẫn khác nhau. Chẳng hạn sự khác nhau giữa list và tuple có phần suy ra từ ví dụ. Mã 204 rồi 404 minh họa hệ quả của nguyên lý trên S03 trang 10. Không coi nó là đoạn trích nguyên văn.
- 25 câu mới đặt trước lần đo, có chủ đích bao phủ 24 khái niệm và DELETE. Nhiều câu dùng tên phương thức, chưa đại diện hội thoại tự do. Đợt thử thách bổ sung chỉ đo bộ chọn A. [Lần đầu](challenge-first.json) trúng 10/12 câu hỗ trợ, bỏ sót phân loại theo nguồn định nghĩa và tra qua key. Cả 4 ca âm không bị gán nhầm. [Sau bổ sung cụm](challenge.json) trúng 12/12 và giữ 4/4 ca âm. Lần sau là hồi quy, không tính thêm vào tập độc lập. Câu tiếng Anh có thể nhận lời giải tiếng Việt.

## Định tuyến và giới hạn

| Ca | Kết quả |
|---|---|
| A1.2, A2.1, A2.4, A2.6, A3.2, B1.3, B2.2, B2.5 | Trước đi C, sau chọn A theo nguồn và ý hỏi. Đối chiếu lần lượt trang 2–3, 4/7/13, 1/3, 11/7, 11, 16/12/19, 10/8 và 6/7. |
| A1.7 | Chặn yêu cầu đáp án trước nộp, không có nguồn hoặc khóa. |
| A3.6 và B3.6 | Ngoài phạm vi và sai tài liệu. Không tự chuyển từ S04 sang S02 để trả Aggregate. |
| partial, unverified | Giải thích append, báo thiếu căn cứ về chi tiết bổ sung. Nếu chỉ hỏi chi phí bộ nhớ thì từ chối. Nhận dạng chi tiết ngoài phạm vi còn dựa trên mẫu từ. |
| context, follow | Xin ví dụ sau câu DI dẫn đúng mục và phiên bản, có lặp ví dụ. Chỉ dùng lượt cuối của cùng người và học phần cho mẫu hỏi tiếp ngắn. |

Trước sửa, 35 lượt gồm A 12, B 12, C 11. A dựa vào mức trùng từ và bí danh, dễ bỏ sót từ nối hoặc khái niệm ngắn. B có thể chọn đúng từ trong bảng, mục lục hoặc cột hỏng. C phải chờ truy xuất và tổng hợp khi thiếu căn cứ. Không đủ dấu vết để quy mọi từ chối riêng cho mô hình. Sau sửa, 32 câu có căn cứ đều đi A. Kiểm thử riêng vẫn gọi B với trích đoạn rõ và C bằng dịch vụ mô phỏng. Không suy ra B/C trên Ollama đã nhanh hoặc chính xác hơn.

Trung vị cột thời gian máy chủ cũ của 35 câu là 7.719 ms. Trên cùng 35 câu, thời gian nội bộ mới là 16 ms, toàn bộ yêu cầu TestClient là 31 ms. Fixture dùng sổ và tài liệu thật, định danh giả và kho trong bộ nhớ, không tính mạng, SQL, hoạt ảnh hay thời gian người đọc. Không chia hai con số để công bố tốc độ tăng. Bộ đo chặn gọi mô hình và tìm kiếm ngoài dự kiến, kiểm tra 64 bản ghi định tuyến bằng 0. Không có bộ đếm độc lập mọi lời gọi embedding trên dịch vụ thật.

[Xem Python](A-1-code.png) · [Đính chính khoảng](A-3-code.png) · [Xem C#](B-4-code.png). Cú pháp được kiểm riêng, không thực thi mã lấy từ PDF.
