# DeepTuTor v1.0.0 · Bản trình diễn đồ án tốt nghiệp

Đây là phiên bản cuối cho trình diễn học thuật có giám sát. Phạm vi này không bao hàm cam kết sẵn sàng thương mại hay hiệu quả giáo dục đã được chứng minh độc lập.

## Phạm vi đã xác minh

| Học phần | PDF ACTIVE | Kiến thức | Quiz luyện tập | Thẻ | Câu đánh giá riêng |
|---|---|---:|---:|---:|---:|
| INT1339 | Chuong 1.pdf (gốc 5.pdf), Chuong 2.pdf, Chuong 3.pdf | 54 | 75 | 90 | 17 |
| INT2001 | S02_Web_Application_Architectures.pdf, S03_Restful_API_and_API_Design.pdf, S04_ASPNET10_Minimal_WebAPI.pdf | 82 | 75 | 90 | 0 |
| Tổng | 6 | 136 | 150 | 180 | 17 |

Giao diện Next.js gọi FastAPI qua proxy. Moodle xác thực và giới hạn học phần. SQL Server lưu lịch sử. Hybrid Tutor V2 ưu tiên kiến thức đã biên soạn, sau đó trích nguồn được phép hoặc tổng hợp có căn cứ qua RAG. Agent V2 dùng lỗi đã nộp để đề xuất tài liệu, Tutor, thẻ và Quiz. Bản phát hành giữ kiểm tra phiên bản ACTIVE, SHA256 và quyền truy cập. Đối chiếu bộ chọn cho 150/150 liên kết Quiz và 228 liên kết thẻ, không có lỗi. Một câu cũ ở Chương 3 vẫn bị loại.

Bộ luyện tập chờ giảng viên duyệt. Không coi đọc bài, thẻ hay Quiz luyện tập là bằng chứng đánh giá. Giữ ngưỡng năm câu đánh giá tin cậy khác nhau theo chủ đề để xác định điểm yếu. Kho Python được duyệt còn mỏng, Web chưa có câu đánh giá riêng. Hoạt động ôn có thể khớp cùng chủ đề rộng. Phần trích dẫn tự do và đo đếm mô hình từng yêu cầu còn giới hạn.

## Kiểm chứng phát hành

- [Đánh giá sáu phiên](final-evaluation/FINAL_SYSTEM_EVALUATION.md) mô tả trạng thái trước sửa. [Báo cáo sau cải tiến](final-quality-enhancement/FINAL_IMPLEMENTATION_REPORT.md) ghi 85/100 là ước lượng kỹ thuật trước đây. Không chấm lại. [Bốn lỗi P1](final-quality-enhancement/DEFECT_CLOSURE_REPORT.md) đã được kiểm chứng về thứ tự lời giải, nguồn kế hoạch, điều kiện biên 1–100 và đoạn mã ghép cột.
- [Nghiệm thu nội dung](final-content-expansion/FINAL_CONTENT_ACCEPTANCE.md) và [đối chiếu liên kết](final-content-expansion/CROSS_BANK_VALIDATION.md) ghi 5 + 6 hành trình trong bộ nhớ. Đã kiểm lại kết quả 11/11, băm sáu PDF và 10 bảng học tập so với cuối đợt mở rộng. Không chạy lại sáu phiên. [Kịch bản bảo vệ](final-quality-enhancement/FINAL_DEMO_GUIDE.md). Các báo cáo lịch sử giữ nguyên mốc và liên kết minh chứng. Nhật ký phiên, ảnh tài khoản, dữ liệu SQL, bản sao làm việc và một số tệp kiểm chứng riêng chỉ có tại máy đánh giá.
- Chạy lại 212 kiểm thử Python chính, 212 đạt. TypeScript trong lms-next-frontend đạt với `node_modules\.bin\tsc.cmd --noEmit --incremental false`. Hai launcher PowerShell phân tích cú pháp thành công.
- Kiểm tra bổ sung 80 đạt, 6 trượt. Bộ 73 ca grounded chat và thứ tự khởi tạo schema đạt 67 cả trên bản này và v0.2.0-beta.2. Sáu lỗi giống nhau trong tests/test_grounded_chat_router.py liên quan phản hồi công khai, lỗi provider, ngoại lệ, trích dẫn và hai biến thể chọn KB. Fixture bỏ qua publication_service và dùng câu hỏi “Question” với trích đoạn thiếu liên hệ. Bộ lọc query_has_evidence_anchor loại cả bốn mẫu văn bản trước khi gọi provider. Demo dùng verified_chat với dịch vụ phát hành. Đây là hạn chế có trước, không sửa kiểm thử hoặc nới bộ lọc khi đóng băng. 13 ca fallback và launcher còn lại đạt. Không tuyên bố toàn bộ kho kiểm thử đều xanh.

## Khôi phục mã và chạy tại máy demo

Dùng PowerShell trên máy khôi phục, tại ổ D: khi chưa có thư mục đích. Không ghi đè máy đang dùng.

```powershell
git clone https://github.com/Huuthien12/lms-ai-assistant.git DeepTuTor-verified
Set-Location DeepTuTor-verified
git checkout v1.0.0
git submodule update --init --recursive
git rev-parse HEAD
git rev-parse 'v1.0.0^{}'
```

Hai mã commit phải trùng. Checkout tag đưa Git vào detached HEAD. Nếu phát triển lại, tạo nhánh mới bằng `git switch -c codex/after-v1`. Cần quyền đọc cả submodule DeepTutor tại a6731a4e1ab018a24fcb99e358676a66d91540ee.

### Danh sách sao lưu riêng

1. Sao lưu có kiểm soát và kiểm tra khôi phục SQL Server LMS_DeepTutor_UI_Test cùng lịch sử và quyền, Moodle/MariaDB, các volume Docker và tệp Moodle tương ứng. Giữ ID học phần, tài khoản và tài nguyên. Launcher kiểm tra SQL trên máy ACER bằng ODBC Driver 17. Mã khởi tạo bảng học tập ở lms-dlu-demo/quiz_lifecycle.py, learning_evidence.py và verified_learning_repository.py không phục hồi dữ liệu đã học.
2. Giữ riêng sáu PDF có quyền sử dụng trong DeepTutor_Quiz_Bank_v1/source_pdfs và bản sao đồng bộ của tmp/ui-backend-test-20261205 gồm runtime, ledger, retrieval, chỉ mục, uploads và temp. Chưa xác nhận quyền phân phối PDF. Đối chiếu [danh mục và băm](final-content-expansion/inventory-after.json) trước khi trình diễn.
3. Lưu cấu hình môi trường, quyền dịch vụ, tài khoản và khóa bằng phương tiện bảo mật. Dùng .env.example và .moodle.env.example làm mẫu. Cấp lại DPAPI cho đúng tài khoản Windows khi chuyển máy. Không đưa bí mật vào Git.
4. Ghi lại môi trường Python của lms-dlu-demo/venv và DeepTutor/.venv, phiên bản Node/npm, mô hình Ollama và cấu hình máy. Khôi phục phụ thuộc theo requirements và package-lock, không nâng cấp trong đợt phát hành. Giữ cấu trúc D:\DeepTuTor-verified vì wrapper thử nghiệm ghim đường dẫn này.

Sau khi khôi phục môi trường, nếu thiếu wrapper, dùng bản sao mã đi kèm. Kiểm tra kết quả CHECK trước khi thao tác với tài khoản.

```powershell
$wrapper = 'tmp\ui-backend-test-20261205\launch_root_api_test_20261208.py'
if (!(Test-Path -LiteralPath $wrapper)) {
    Copy-Item -LiteralPath scripts\launch_root_api_test_20261208.py -Destination $wrapper
}
.\START_AGENT_DEMO.bat
.\CHECK_AGENT_DEMO.bat
```

Dùng [giao diện demo](http://127.0.0.1:3001) với FastAPI 8002, Moodle 8088 và Ollama 11434. Chỉ dùng tài khoản thử đã cấp quyền. Khi xong chạy `.\STOP_AGENT_DEMO.bat`. Git chỉ bảo đảm khôi phục mã và tài liệu đã đóng gói.
