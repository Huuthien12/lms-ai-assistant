# Biên bản kiểm chứng cuối

## Điều kiện chạy

Nhánh feature/hybrid-tutor-v2, HEAD 8610bf1f85e8f695e478e82d94c9cc6dbc435ed4, có thay đổi chưa commit từ trước. [Mốc ban đầu](baseline.json) và [đối soát cuối](reconciliation.json). Thư mục runtime tmp/ui-backend-test-20261205/runtime. Launcher xác nhận tiến trình thuộc demo và dấu vân tay khớp mã sau nạp lại, React 3001 và FastAPI 8002 trả 200, Moodle 8088 và Ollama 11434 trả 200, SQL ACER / LMS_DeepTutor_UI_Test. Chỉ nạp lại tiến trình của launcher khi mã thay đổi. Check của launcher kiểm chỉ mục Python, bộ kiểm riêng và phiên đăng nhập xác nhận cả Web.

| Cổng kiểm | Kết quả và giới hạn |
|---|---|
| 1–3. P1, chấm và thứ tự | Đạt bốn ca P1 theo [sổ lỗi](DEFECT_CLOSURE_REPORT.md). Điểm, ID, đảo hàng SQL, phần thiếu, câu sau nộp và bài đã lưu có kiểm thử. [Bốn câu](A-1-order.png) cùng thứ tự đề. |
| 4–5. Thẻ và liên kết Agent | Đạt trong fixture. Năm chuỗi HARD/GOOD, ba lần đổi bộ trên Chrome. [Kế hoạch thật](auth-final.json) mở while/else trang 12. |
| 6–9. Tutor và giới hạn phạm vi | Đạt trên mẫu. [64 yêu cầu](responses.json) qua FastAPI TestClient, trong đó 35 câu gốc, 25 mới, 4 bổ sung. Chặn khóa, sai PDF và ngoài môn. B/C có kiểm thử riêng, không đo lại chất lượng toàn bộ RAG. |
| 10–12. Cá nhân hóa, hành động, mức thành thạo | [Năm luồng](journey.json) khớp câu, nguồn, thẻ và Quiz. Tổng hợp vẫn null. Kiểm người khác không đọc được lượt làm, hoạt động không tự hoàn thành, lịch sử được giữ. |
| 13. Liên kết | [Kiểm định](audit.json) 136 mục, 90 câu luyện, 122 thẻ, 17 câu duyệt. 0 lỗi, 0 cờ sau rà. Kiểm âm bằng bản sao dữ liệu. |
| 14. Toàn vẹn | [Trước](sql-start.json) và [sau](sql-end.json) cùng số hàng và digest cả 10 bảng, gồm 23 lượt làm, 44 câu trả lời, 66 thẻ, 41 lượt chấm, 62 sự kiện. 144 tệp đánh giá và 6 PDF gốc khớp. Không có bằng chứng ghi ngoài ý muốn vào các bảng này. |
| 15. Hồi quy | Không phát hiện P0/P1 mới trong mẫu. Chưa kiểm mọi thiết bị, mất kết nối giữa giao dịch, vận hành dài hạn hay mọi kiểu yêu cầu ngoài phạm vi. |

## Tách các nguồn bằng chứng

- **Thật, chỉ đọc**. Quick Login A thấy một học phần. B thấy hai học phần, chọn Web. [live.cjs](checks/live.cjs) chặn ghi học tập. Đọc thông tin từ FastAPI thật qua proxy, đối chiếu 5 href, phiên bản và mã băm byte tải về, mở thêm nút trong kế hoạch cũ. Không lưu token, đáp án riêng hay bản sao SQL trong gói.
- **Trình duyệt có kho thử**. [ui.cjs](checks/ui.cjs) dùng Chrome 1440 × 1000, giảm chuyển động. Đăng nhập, danh mục và PDF đi qua Next và backend thật. Các thao tác học được chặn ở trình duyệt và gửi tới [fixture.py](checks/fixture.py) qua stdin. Fixture gắn danh tính thử, FastAPI thật, kho trong bộ nhớ, manifest đọc từ docstore cô lập và kiểm hash. Không dùng TestClient để chứng minh đăng nhập Moodle. [Kết quả](browser.json) gồm 4 bài, 7 câu, 3 lượt thẻ, 9 lần mở PDF đối chiếu SHA-256 và fragment trang. Không dùng fragment để khẳng định mọi trình xem cuộn đúng tọa độ. Ảnh [append](A-2-plan.png), [while/else](A-3-plan.png), [Web](B-4-deck.png).
- **Mô phỏng API độc lập**. [journey.py](checks/journey.py) ghi riêng 10 bài một câu và 10 lượt chấm vào bộ nhớ. [negative.py](checks/negative.py) kiểm thiếu nguồn/đích, lỗi lặp, đáp án đúng sau sai và cách ly môn. Không cộng các số này vào sáu phiên cũ. Kiểm cách ly chủ sở hữu với hai người cùng môn có trong bộ pytest. Không thử truy cập trái phép trên máy chủ thật.
- **Kiểm định thủ công**. Đọc trang và ảnh, đối chiếu phản hồi theo [phiếu](rubric.csv). Chưa có đánh giá độc lập từ giảng viên. Không có ghi nhận thống kê hiệu quả học.

## Lệnh từ thư mục dự án, PowerShell

Các lệnh sinh báo cáo ghi vào thư mục này. Giữ bản chứng cứ trước mỗi lần đo mới. snapshot.py dùng chế độ tạo mới, không ghi đè. start và end đã chạy từ tmp/quality-check/snapshot.py, có [bản kiểm tra tham số](checks/snapshot.py) để tái lập. Chỉ dùng Restart sau khi xác định dịch vụ cũ cần nạp mã.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/agent_demo_launcher.ps1 -Action Check
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/agent_demo_launcher.ps1 -Action Restart
& 'lms-dlu-demo/venv/Scripts/python.exe' -B -m pytest -q --disable-warnings --tb=short -o pythonpath=lms-dlu-demo tests/test_curated_knowledge_bank.py tests/test_curated_flashcard_bank.py tests/test_curated_question_bank.py tests/test_knowledge_first_tutor.py tests/test_quality_remediation.py tests/test_personalized_learning.py tests/test_agent_knowledge_map.py tests/test_verified_learning_integration.py tests/test_verified_chat_integration.py
& 'lms-dlu-demo/venv/Scripts/python.exe' -B -m pytest -q --disable-warnings --tb=short -o pythonpath=lms-dlu-demo tests/test_knowledge_first_tutor.py tests/test_curated_knowledge_bank.py tests/test_quality_remediation.py
& lms-next-frontend/node_modules/.bin/tsc.cmd --project lms-next-frontend/tsconfig.json --noEmit --incremental false
& ./docs/final-quality-enhancement/checks/syntax.ps1
& 'lms-dlu-demo/venv/Scripts/python.exe' -B -X utf8 docs/final-quality-enhancement/checks/audit.py
& 'lms-dlu-demo/venv/Scripts/python.exe' -B -X utf8 docs/final-quality-enhancement/checks/benchmark.py
& 'lms-dlu-demo/venv/Scripts/python.exe' -B -X utf8 docs/final-quality-enhancement/checks/challenge.py
& 'lms-dlu-demo/venv/Scripts/python.exe' -B -X utf8 docs/final-quality-enhancement/checks/journey.py
& 'lms-dlu-demo/venv/Scripts/python.exe' -B -X utf8 docs/final-quality-enhancement/checks/negative.py
node docs/final-quality-enhancement/checks/ui.cjs
node docs/final-quality-enhancement/checks/live.cjs
& 'lms-dlu-demo/venv/Scripts/python.exe' -B tmp/quality-check/snapshot.py end
python -B docs/final-quality-enhancement/checks/reconcile.py
git diff --check
```

## Kết quả và lỗi đã gặp

- 212 pytest đạt, 0 thất bại, 0 bỏ qua, 64 cảnh báo trong lần chạy tập trung cuối của mã. Sau tinh chỉnh cụm từ và đệ quy, 57 kiểm thử liên quan đạt lại, không cộng dồn. TypeScript, diff, năm khối Python AST và một khối C# Roslyn 5.0 đạt. Roslyn chỉ phân tích cú pháp. Chưa biên dịch ứng dụng C# có các kiểu IRepo, Repo.
- Lần đầu thiếu pythonpath, một kỳ vọng cụm từ, hai fixture cũ, ba ca thẻ tái sử dụng và một lần đo follow-up đã thất bại. Đã sửa nội dung, hướng sắp xếp giả lập và dữ liệu dựng ca. Chrome kỳ vọng 2 câu nhưng fixture có 4, đã kiểm kho rồi sửa. Ba cờ từ khóa ban đầu trong audit được kiểm theo ngữ nghĩa, bổ sung nhận dạng công thức, lời giải và break/else. Sáu cờ khác trang được đối chiếu lại. Không còn lỗi kiểm thử chưa xử lý. [Hai câu khó từng trượt](challenge-first.json) được lưu riêng.
- Cảnh báo Starlette TestClient và lỗi dọn console pyreadline3 WinError sau pytest không đổi mã thoát 0. Nạp Roslyn từ SDK riêng xung đột assembly, dùng bản có trong PowerShell Core. Git báo chuyển LF/CRLF và đường dẫn dài trong thư mục benchmark cũ. Không dọn dữ liệu của người dùng.
- Hiệu năng hệ thống thật sau sửa, thẻ dài hạn, trình đọc màn hình và mobile sau sửa chưa được xác minh lại. Không có chặn kỹ thuật cho kịch bản minh họa đã kiểm.
