# Nghiệm thu mở rộng nội dung

**Đủ điều kiện trình diễn tốt nghiệp trong môi trường demo cô lập.** Chỉ dùng phần mới để luyện tập. Chưa có phê duyệt học thuật, chưa đo hiệu quả giáo dục và chưa đánh giá sẵn sàng sản xuất.

| Học liệu | Quiz trước → sau | Thẻ trước → sau | Bằng chứng giao diện |
|---|---:|---:|---|
| Chuong 1.pdf |15 → 25|20 → 30|[Quiz](1-review.png) · [Thẻ](1-deck.png)|
| Chuong 2.pdf |16 → 25|21 → 30|[Quiz](2-review.png) · [Thẻ](2-deck.png)|
| Chuong 3.pdf |14 → 25|20 → 30|[Quiz](3-review.png) · [Thẻ](3-deck.png)|
| S02 Web Application Architectures |15 → 25|20 → 30|[Quiz](4-review.png) · [Thẻ](4-deck.png)|
| S03 Restful API and API Design |15 → 25|20 → 30|[Quiz](5-review.png) · [Thẻ](5-deck.png)|
| S04 ASPNET10 Minimal WebAPI |15 → 25|21 → 30|[Quiz](6-review.png) · [Thẻ](6-deck.png)|
| Tổng |90 → 150|122 → 180|60 câu và 58 thẻ mới|

Xem [phạm vi và khoảng trống](CONTENT_COVERAGE_BEFORE_AFTER.md), [kiểm tra Quiz](QUIZ_EXPANSION_REPORT.md), [thẻ](FLASHCARD_EXPANSION_REPORT.md), [liên kết, Agent và hướng dẫn demo](CROSS_BANK_VALIDATION.md).

## Kết quả

- 212 đạt, 0 trượt trước và sau, 64 cảnh báo mỗi lượt. Lần giữa có 211 đạt, 1 trượt do kỳ vọng cũ 20 thẻ, thực tế 30. Cập nhật kỳ vọng số lượng và phân bố, giữ kiểm tra cách ly và tính ổn định. pyreadline3 báo lỗi thu dọn console trên Windows sau khi pytest hoàn tất, mã thoát 0. TestClient có cảnh báo deprecation. git diff --check trả 0.
- Các bộ pytest trong tests gồm test_curated_knowledge_bank.py, test_curated_flashcard_bank.py, test_curated_question_bank.py, test_knowledge_first_tutor.py, test_quality_remediation.py, test_personalized_learning.py, test_agent_knowledge_map.py, test_verified_learning_integration.py và test_verified_chat_integration.py. Dùng Python trong lms-dlu-demo/venv, tùy chọn -B -m pytest -q --disable-warnings --tb=short -o pythonpath=lms-dlu-demo.
- Bốn P1 theo [báo cáo cũ](../final-quality-enhancement/DEFECT_CLOSURE_REPORT.md) không tái hiện trong các kiểm thử tương ứng về thứ tự lời giải, nguồn kế hoạch, biên 1–100 và mã bị dính cột. Kiểm tra bổ sung bằng 5/5 hành trình cũ và 6/6 hành trình mới. Không lặp phiên học thật. 118/118 mục mới có thể chọn từ API. 6/6 PDF đạt kiểm thử Chrome cho cả hai loại hoạt động.
- Demo ACER, LMS_DeepTutor_UI_Test. Đã nạp lại FastAPI 8002 và React 3001 do launcher quản lý vì router nạp ngân hàng khi khởi tạo. Launcher xác nhận quyền sở hữu, phiên bản mã và tình trạng dịch vụ. Giữ Moodle, Ollama và SQL Server đang chạy. [SQL trước](sql-start.json) và [sau](sql-end.json) có cùng số hàng và băm ở cả 10 bảng, gồm 23 lượt làm, 44 câu trả lời, 72 thẻ và 41 lượt đánh giá. Chỉ lưu tổng hợp. Không có thao tác ghi lên dữ liệu học viên thật.
- Mọi mục mới đều pending_instructor_review, assessment_eligible=false. Không thay 136 bài kiến thức, chỉ thêm ID và ánh xạ nhãn. 17 câu đánh giá Python giữ nguyên, chưa có câu Web đã duyệt. Ngưỡng năm câu tin cậy khác nhau vẫn áp dụng. Ưu tiên tiếp theo là giảng viên duyệt nội dung, xem lại các đích ôn rộng và thử với người học. Không cần đổi kiến trúc cho đợt mở rộng này.

## Phạm vi tệp

[Git trước](git-before.txt) và [sau](git-after.txt) giống nhau do cây làm việc đã có thay đổi và thư mục bằng chứng đã tạo khi ghi mốc. Dùng [băm trước](hashes-before.json), [băm sau](hashes-after.json) và [bản đối chiếu](verified.json) để xác định chênh lệch. Trong 361 tệp theo dõi bằng băm, 353 giữ nguyên, gồm sáu PDF và bằng chứng đánh giá trước. Tám tệp thay đổi trong phạm vi đợt này gồm

- DeepTutor_Quiz_Bank_v1/question_bank.json
- DeepTutor_Flashcard_Bank_v1/flashcard_bank.json
- DeepTutor_Knowledge_Bank_v1/knowledge_bank.json
- lms-dlu-demo/curated_question_bank_v1.json
- lms-dlu-demo/curated_flashcard_bank_v1.json
- tests/test_curated_question_bank.py
- tests/test_curated_flashcard_bank.py
- tests/test_verified_learning_integration.py

Tệp mới dưới docs/final-content-expansion gồm năm báo cáo Markdown liên kết ở trên và tệp này tính trong năm, inventory.py, snapshot.py, verify.py, verify-dotnet.ps1, api.py, journey.py, new-journey.py, ui.cjs, các cặp git-before/after.txt, hashes-before/after.json, inventory-before/after.json, audit-before/after.json, sql-start/end.json, verified.json, api.json, journey.json, new-journey.json, browser.json và 12 ảnh đánh số 1–6 với đuôi -review.png hoặc -deck.png.

Thư mục tạm tmp/bank-expansion chứa bản sao trước 0–4 dùng bởi verify.py, dữ liệu soạn từng đợt 1–6.txt, build.py dùng một lần, đầu ra pytest baseline.txt và tests.txt, dự án netcheck và bộ nhớ tạm SDK. Không chạy lại build.py hay bước before trên dữ liệu đã mở rộng. JSON hiện hành là bản cuối sau hiệu đính. Không cần các tệp tạm để chạy ứng dụng. SDK báo tạo chứng chỉ HTTPS phát triển khi khởi tạo thư mục CLI riêng, không chạy lệnh trust. Không thêm gói, không sửa mã ứng dụng, không commit hoặc push.
