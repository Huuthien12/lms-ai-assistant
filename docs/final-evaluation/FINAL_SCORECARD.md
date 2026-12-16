# Bảng điểm cuối · 72/100

**Khuyến nghị đóng tính năng và sửa lỗi trước phát hành.** Không phát hiện P0 trong phạm vi đã kiểm. Bốn vấn đề P1 khiến bản này chưa đạt điều kiện phát hành đầy đủ. Điểm số không thay thế điều kiện an toàn, đánh giá của hội đồng hay chứng nhận triển khai.

## Điểm chất lượng

Dùng trọng số của [đề cương trước mô phỏng](EVALUATION_PROTOCOL.md). Các khoản trừ là nhận định của người đánh giá dựa trên mẫu quan sát. Riêng Tutor có phép quy đổi công khai bên dưới. Không có ngưỡng đỗ học thuật được đặt trước.

| Tiêu chí | Điểm | Căn cứ cho điểm và phần còn thiếu |
|---|---:|---|
| Hoàn chỉnh chức năng | 13/15 | Hai vai đi qua năm hoạt động ở cả sáu lượt, đăng nhập lại có kết quả. Trừ 2 vì đường đọc theo kế hoạch bị chặn và phải chọn lại bộ thẻ. [A](STUDENT_A_LEARNING_JOURNAL.md) · [B](STUDENT_B_LEARNING_JOURNAL.md) |
| Chất lượng giáo dục của Tutor | 8/15 | [24 câu có nội dung](TUTOR_QUALITY_EVALUATION.csv) đạt 161/240. Tám yêu cầu có căn cứ bị từ chối. Đoạn mã vỡ, một ví dụ sai ngay trong nguồn, 13 câu thiếu vị trí trang. |
| Quiz | 7/10 | [22/22](QUIZ_QUALITY_EVALUATION.csv) lựa chọn và kết quả khớp. Trừ 2 vì 6 nhãn câu sai vị trí, trừ 1 vì thiếu hai lời giải, đề Python ngắn và một số phương án nhiễu yếu. |
| Thẻ ôn | 8/10 | [30/30](FLASHCARD_QUALITY_EVALUATION.csv) lượt khớp, có tái sử dụng thẻ. Trừ 1 vì báo hoàn tất dễ nhầm với hết nhu cầu ôn, 1 vì phạm vi nội dung và hiệu quả phân bố theo thời gian chưa được xác nhận đầy đủ. |
| Agent cá nhân hóa | 13/20 | [Agent](AGENT_PERSONALIZATION_EVALUATION.md) ghi đúng lỗi và điều chỉnh ưu tiên, giữ kết luận thận trọng. Trừ 3 vì hai nhiệm vụ mất nguồn và lời nhắc ôn không giúp sửa append, 2 vì hỗ trợ trực tiếp hai lỗi Web còn yếu, 1 vì gợi ý khó phân biệt, 1 vì chưa xác minh nhánh đủ bằng chứng và đường làm Quiz trực tiếp. Không trừ vì trả về “Chưa đủ dữ liệu” đúng chính sách. |
| Xác thực và cách ly | 9/10 | [Kiểm tra giới hạn](DATA_INTEGRITY_AND_ISOLATION.md) có từ chối 403, đúng phạm vi PDF, lịch sử tách biệt và không thấy khóa trước nộp. Giữ lại 1 điểm do phạm vi tài khoản và đường truy cập hẹp. |
| Trải nghiệm và khả năng tiếp cận | 7/10 | [Chat và điều hướng](UX_AND_ACCESSIBILITY_EVALUATION.md) tự theo dõi, tôn trọng cuộn tay, qua hai mẫu di động. Trừ 1 vì thông điệp khó thực hiện, 1 vì nhãn tiến độ và thuật ngữ lẫn lộn, 1 vì chưa kiểm đủ khả năng tiếp cận. |
| Độ tin cậy và thời gian đáp ứng | 7/10 | [Đối soát](evidence/integrity.json) không thấy hụt bài hoặc lượt ôn. Trừ 2 vì độ trễ Tutor B/C và giải thích, 1 vì thiếu số đo hoàn chỉnh của một số thao tác và chưa kiểm độ bền khi có sự cố. [Số đo](PERFORMANCE_MEASUREMENTS.csv) |
| **Tổng** | **72/100** | **13 + 8 + 7 + 8 + 13 + 9 + 7 + 7 = 72** |

**Cách quy đổi Tutor.** Chấm 0–2 từng mặt, tổng lần lượt 40/48 đúng, 36/48 sát ý, 35/48 bám nguồn, 26/48 dễ hiểu, 24/48 đầy đủ. Trung bình có điều kiện là 161/24 = 6,71 trên 10. Trong 32 câu học tập chỉ 24 câu có lời đáp nội dung. Nhân 15 × (161/240) × (24/32) = 7,55, làm tròn thành 8. Đây là cách tổng hợp sau khi có số liệu. Tám từ chối quá mức tính vào mức đáp ứng, không có điểm nội dung giả cho các hàng từ chối. Ba tình huống bảo vệ đúng đều đạt riêng và loại khỏi mẫu 32.

Một vấn đề có thể ảnh hưởng cả tính liền mạch lẫn giá trị sư phạm. Các chiều đo không độc lập. Không dùng điểm này để suy ra tỷ lệ người học hài lòng hoặc tỷ lệ lỗi khi vận hành thật.

## Độ phủ kiểm chứng riêng

Đơn vị theo đề cương là một vai thực hiện một loại hoạt động trong một lượt, kể cả trường hợp thao tác thất bại. Cột PDF ghi tổng lượt mở, trong ngoặc là số lần bấm nguồn Tutor. Cột Agent đếm sự kiện `follow`, không đếm lại sự kiện `action` của cùng thao tác.

| Lượt | PDF | Tutor | Quiz đã nộp | Thẻ đã chấm | Agent | Hoạt động đã thử |
|---|---:|---:|---:|---:|---:|---:|
| [A1](evidence/A1.jsonl) | 4 (3) | 7 | 1 | 5 | 2 | 5/5 |
| [A2](evidence/A2.jsonl) | 3 (1) | 6 | 1 | 5 | 2 | 5/5 |
| [A3](evidence/A3.jsonl) | 2 (1) | 6 | 1 | 5 | 2 | 5/5 |
| [B1](evidence/B1.jsonl) | 3 (2) | 5 | 1 | 5 | 1 | 5/5 |
| [B2](evidence/B2.jsonl) | 3 (2) | 5 | 1 | 5 | 1 | 5/5 |
| [B3](evidence/B3.jsonl) | 2 (1) | 6 | 1 | 5 | 1 | 5/5 |
| **Tổng** | **17 (10)** | **35** | **6** | **30** | **9** | **30/30** |

- **Đã thực hiện 30/30 hoạt động theo đề cương.** Đây là độ phủ thao tác. Có lỗi P1 và P2 ngay trong các ô đã thực hiện. Không có tỷ lệ đạt chung cho mọi nhánh của sản phẩm.
- **Độ phủ nội dung.** Đã mở 6/6 PDF. Gặp 7/17 câu được duyệt riêng và 15/89 câu luyện. Đã chấm 30 mặt trước khác nhau, tương ứng 30/120 theo quy mô ngân hàng thẻ. 128 mục kiến thức đủ điều kiện chọn không đồng nghĩa đã độc lập chấm cả 128. Lượt Path A có cả một lần chặn xin đáp án.
- **NOT VERIFIED.** Mức thành thạo khi đạt ngưỡng, độ ổn định kế hoạch qua nhiều ngày, lịch ôn theo khoảng cách thời gian, hiệu quả ghi nhớ, mọi liên kết hoạt động, toàn bộ trường dữ liệu ẩn, thu hồi quyền giữa phiên, tải đồng thời, thời gian tải trọn dashboard, bàn phím ảo, trình đọc màn hình và chuyển môn giữa lúc sinh câu trả lời.

Xem [mức độ lỗi](DEFECT_REGISTER.md) và [kết luận phát hành](FINAL_SYSTEM_EVALUATION.md).
