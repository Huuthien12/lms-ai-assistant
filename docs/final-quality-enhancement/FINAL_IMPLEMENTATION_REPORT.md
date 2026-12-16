# DeepTutor · đánh giá sau cải tiến

**Có thể trình diễn học thuật trong phạm vi hai học phần và sáu PDF đã xác minh.** Bốn lỗi P1 đã có bằng chứng hồi quy. Không phát hiện P0 hoặc P1 mới trong mẫu. Chưa đủ căn cứ triển khai sản xuất, cấp chứng nhận năng lực hoặc tuyên bố tăng hiệu quả học tập.

## Quyết định kỹ thuật

Giữ kiến trúc Hybrid Tutor, Agent V2 và các kho hiện có. Dùng mã câu đã nộp, mã mục, phiên bản, SHA-256 và trang vật lý để nối từ sai lầm đến nguồn. Không thay SQL, xác thực, mô hình, chỉ mục hoặc PDF. Chỉ dùng dữ liệu mô phỏng cho thao tác học có ghi. Đã giữ nguyên [144 tệp bằng chứng và mười bảng](reconciliation.json). Không commit, gắn thẻ hoặc đẩy nhánh.

- **Tutor** nhận cụm khái niệm, ưu tiên cặp cụ thể, giới hạn theo học liệu, hỗ trợ một số câu hỏi tiếp và trả lời phần có căn cứ. Loại đoạn sai đã biết trước khi dùng B/C. Giữ tìm kiếm và tổng hợp khi bộ chọn chưa đủ chắc. [So sánh chất lượng](TUTOR_BENCHMARK_COMPARISON.md).
- **Nội dung** tăng từ 128 lên 136 mục, 89 lên 90 câu luyện và 120 lên 122 thẻ. 17 câu đã duyệt không đổi. [Danh mục](KNOWLEDGE_BANK_QUALITY_REPORT.md) và [Quiz, thẻ](QUIZ_FLASHCARD_QUALITY_REPORT.md).
- **Giao diện và Agent** giữ thứ tự đề, hiện lời giải có căn cứ, ẩn bộ thẻ trước khi nạp theo phạm vi mới. [Năm lỗi đã lưu](AGENT_PERSONALIZATION_REPORT.md) đều có hoạt động liên quan. Không dùng việc đọc để nâng mức thành thạo.
- [Sổ đóng lỗi](DEFECT_CLOSURE_REPORT.md), [kiểm chứng](FINAL_ACCEPTANCE_CHECKLIST.md), [nhật ký](PROGRESS.md) và [kịch bản](FINAL_DEMO_GUIDE.md) phân biệt kiểm thử tự động, phiên thật và mô phỏng.

## Đánh giá thận trọng theo thang cũ

Đây là **ước lượng chuyên môn 85/100** theo trọng số [72/100 ban đầu](../final-evaluation/FINAL_SCORECARD.md). Không phải phép đo lại mù trên sáu phiên mới. Không chạy lại 30 nhóm hoạt động để tạo dữ liệu trùng.

| Hạng mục | Trước | Sau | Lý do và phần giữ lại |
|---|---:|---:|---|
| Hoàn chỉnh | 13/15 | 14/15 | Đích tài liệu và thẻ đã hoạt động. Thao tác ghi mới chỉ xác nhận bằng kho thử. |
| Tutor | 8/15 | 12/15 | 161 lên 233/240 trên 24 câu so cặp, khắc phục tám từ chối. Chưa đo rộng đường B/C, nhận dạng và hội thoại còn giới hạn. |
| Quiz | 7/10 | 9/10 | Thứ tự ổn định và lời giải bám đề. Ít câu đã duyệt và còn nhiễu chưa kiểm độc lập. |
| Thẻ | 8/10 | 9/10 | Bộ cũ bị ẩn khi đổi phạm vi, giữ đánh giá. Chưa đo dài hạn. |
| Agent | 13/20 | 17/20 | 1/5 lên 5/5, đường luyện cụ thể, giữ nhiệm vụ đã hoàn thành. Ít bằng chứng độc lập, ưu tiên theo quy tắc, chưa bao phủ mọi lộ trình dài. |
| Xác thực và cách ly | 9/10 | 9/10 | Hai tài khoản, đối chiếu PDF, kiểm âm trên fixture. Chưa có kiểm toán bảo mật toàn diện. |
| Trải nghiệm | 7/10 | 8/10 | Số câu thật và nhãn rõ hơn. Còn thao tác xác nhận bộ, thuật ngữ kỹ thuật và khoảng trống kiểm thử tiếp cận. |
| Tin cậy và hiệu năng | 7/10 | 7/10 | Dữ liệu giữ nguyên. Không thưởng điểm tốc độ từ TestClient. |

## Ưu tiên tiếp theo

1. **Trước buổi bảo vệ**, xác nhận launcher, tài khoản và đúng sáu mã băm. Dùng [kịch bản](FINAL_DEMO_GUIDE.md) và bộ thử riêng. Nêu rõ đính chính Chương 3, trạng thái chờ duyệt và giới hạn mức thành thạo.
2. **Trước khi đánh giá người học**, cần giảng viên thẩm định câu, giải thích và dẫn chứng. Tăng số câu độc lập theo mục tiêu, kiểm lại định nghĩa đã được nạp và thử thêm cách hỏi không được báo trước. Không hạ ngưỡng năm câu.
3. **Nếu tiếp tục phát triển**, đo thời gian qua proxy cùng điều kiện, bổ sung kiểm nhãn nguồn cho C, định danh hoạt động theo tài liệu, kiểm thẻ nhiều ngày và trải nghiệm di động. Chỉ mở rộng truy xuất khi có lỗi được ghi nhận và có phép đo thích hợp.

**Chưa cần Quiz V2 hoặc Agent V3.** Nguyên nhân chính nằm ở thứ tự hiển thị, liên kết dữ liệu, trích xuất và độ phủ học liệu. Kiến trúc hiện có đã thực hiện được chuỗi học cần trình diễn. Viết lại RAG, huấn luyện mô hình mới hay thêm tầng điều phối không giải quyết thiếu thẩm định học thuật.
