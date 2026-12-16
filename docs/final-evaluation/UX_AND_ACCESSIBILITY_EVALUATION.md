# Trải nghiệm học tập và khả năng tiếp cận

Ngày 16/12/2026 · Chromium qua Playwright · máy tính 1440 × 1000 · mô phỏng khung nhìn 390 × 844. Hai vai dùng tài khoản thử đã có lịch sử. Đánh giá dựa trên màn hình và sự kiện của sáu phiên, chưa có người học thật đánh giá mức dễ dùng.

## Hành trình của người học

| Khâu | Điều làm được | Vướng mắc và bằng chứng |
|---|---|---|
| Đăng nhập, chọn môn | Quick Login vào đúng danh mục, đăng xuất sau cả sáu lượt. A chỉ thấy Python. B đổi được giữa Web và Python. | Chưa thử tự nhập thông tin Moodle, hết hạn đăng nhập hoặc mất mạng. [B3](evidence/B3.jsonl) |
| Điều hướng và học liệu | Tên học phần và danh sách tài liệu giúp xác nhận phạm vi. Mở đủ 6 PDF, chuyển trang và quay lại học. | [Trích dẫn có trang](evidence/A1-cite3.png) đi thẳng tới bài. [Chỉ có tên tệp](evidence/A2-cite3.png) mở từ đầu. Từ kế hoạch có hai nút đọc báo không khả dụng. |
| Tutor | Hộp nhập và bộ chọn nguồn cạnh cuộc trò chuyện. Trạng thái chờ, phản hồi và nút nguồn phân biệt được. | Bảng bị vỡ cột, mã mất thụt dòng. [A1](evidence/A1-chat6.png) và [B1](evidence/B1-chat1.png). Lời từ chối khó giúp người học sửa cách hỏi khi câu đã cụ thể. |
| Quiz | Tạo và nộp được sáu bài. Điểm tổng dễ thấy. [Kết quả A2](evidence/A2-result.png) | [Đề A2](evidence/A2-items.png) chỉ có ba câu nhưng lựa chọn nhỏ nhất là năm. [Giải thích A2](evidence/A2-review.png) đánh số lệch, có chỗ thiếu lời giải hoặc dùng tiếng Anh. |
| Thẻ | Lật, tự chấm và nhận biết thẻ cần ôn được. [Ôn lại A3](evidence/A3-revisit.png) | Mở từ kế hoạch vẫn thấy bộ trước. Cần bấm bắt đầu lần nữa. “Đã đánh giá” và “Cần ôn” cùng xuất hiện mà chưa giải thích hai trạng thái. |
| Agent và tiến độ | Nêu được lý do chọn việc tiếp theo, phân biệt giả thuyết và quan sát. | Nhiệm vụ giống nhau, các nhãn “practice”, “mastery”, “insufficient” và mức ưu tiên nội bộ gây nhiễu. [B3](evidence/B3-agent.png) và [Tiến độ](evidence/B3-progress.png) khó đối chiếu. |

## Kiểm chứng hoạt ảnh và cuộn thông minh

Trong các tệp JSONL, sự kiện `tutor` có `before` gồm khoảng cách đáy và vị trí cuộn trang. Mỗi phần tử `samples` ghi thời gian tương đối theo ms, đang chờ, đang hiện dần, số đoạn, có nguồn, khoảng cách đáy và vị trí cuộn trang. Bộ ghi lấy mẫu khi trạng thái thay đổi và thêm một mốc sau 700 ms nếu còn chờ. `after` đo lại sau khoảng 430 ms với hai số cuối là độ tràn ngang trang và khung chat. Không suy diễn chuyển động giữa hai mẫu.

| Kịch bản | Kết quả trong mẫu |
|---|---|
| 1. Gửi từ lịch sử cũ | [A1.1](evidence/A1.jsonl) cách đáy 1.080 px trước gửi, mẫu chờ đầu tiên đã về 0. |
| 2. Phản hồi nhanh | A1.3–5 từ Path A hiển thị đầy đủ. A1.3 và A1.5 ở đáy. A1.4 hoàn tất trước thao tác cuộn tay. [Ví dụ](evidence/A1-cite4.png) |
| 3. Hiện dần | A1.1 tăng đến 51 đoạn, quan sát được khung tự bám nội dung. 32/32 lượt không can thiệp có khoảng cách cuối bằng 0. Đây là vị trí ổn định, có độ trễ một số khung hình. |
| 4. Chờ lâu | Có trạng thái chờ trong 35/35 chuỗi mẫu, gồm cả Path C. [A3.3](evidence/A3-pending.png) cho thấy “Đang xử lý câu hỏi…”. Tên ảnh A1-pending không đủ xác định trạng thái vì phản hồi nhanh đã có thể xong. |
| 5. Nội dung dài | [B3.5](evidence/B3.jsonl) có 1.726 ký tự cả nhãn và nguồn, 1.662 ký tự nội dung, 87 đoạn, tự về đáy. A3.3 có 1.486 ký tự nội dung, thử dừng theo dõi. Đây là trích đoạn thực có mã và bảng bị trộn. **NOT VERIFIED** với câu tổng hợp dài chất lượng tốt hoặc khối mã định dạng chuẩn rất rộng. |
| 6. Đọc ngược | Cuộn khi còn đợi ở A1.6 và A3.3 giữ khoảng cách cuối 1.623 và 1.903 px. A1.4 cuộn sau khi hiện xong, giữ 610 px. Không bị kéo xuống. [Ảnh A3](evidence/A3-paused.png) |
| 7. Về tin mới | [Nút mũi tên](evidence/A1-paused.png) trên vùng nhập, tên truy cập “Cuộn đến tin nhắn mới nhất”. Ba lần bấm đều về 0, các câu sau được theo dõi. Chưa tách riêng trường hợp tự lăn chuột về sát ngưỡng 100 px. |
| 8. Xuất hiện nguồn và từ chối | 25 phản hồi có vùng nguồn, gồm một câu kiểm tra sai tài liệu. Các lượt không cuộn tay đều về đáy kể cả khi từ chối. Không xác minh lỗi đường truyền bằng cách gây lỗi. |
| 9. Tải lại | A3 và B3 giữ nguyên văn bản cuối, cách đáy 0 và không hiện nút bỏ qua quá trình hiện dần tại thời điểm đo. Số đối tượng hoạt ảnh 602 và 592 có thể gồm hiệu ứng đã xong. Không chứng minh mọi hiệu ứng CSS đều không chạy lại. |
| 10. Đổi học phần | [B3](evidence/B3.jsonl) Web → Python → Web. Cả hai lần về 0, thay đúng PDF và lịch sử sau khi ổn định. B có quyền cả hai môn. A chỉ có một môn. **NOT VERIFIED** với chuyển môn hoặc đăng xuất giữa một yêu cầu. |

[Phần xử lý cuộn](../../lms-next-frontend/app/page.tsx#L300) có ngưỡng 100 px, hủy khung chờ cũ, quan sát thay đổi kích thước và xét tùy chọn giảm chuyển động. Đây là đối chiếu mã. Chưa định lượng độ mượt hoặc số lần trình duyệt ngắt chuyển động.

**Bố cục.** Cả 35 mẫu cuối không tràn ngang khung chat hoặc trang. 34/35 giữ nguyên tọa độ cuộn trang. Riêng A1.7 tăng từ 102 lên 130 px. Có thể do trình điều khiển đưa nút gửi vào vùng nhìn. Chưa tách được nguyên nhân. [A2.2 và A2.3](evidence/A2.jsonl) dùng 390 × 844 và bật giảm chuyển động. Đáy ô nhập ở khoảng 679 px, không có hoạt ảnh đang chạy lúc đo, khung trở về đáy cả hai lần. A2.2 có khoảng cách tạm thời 1.763 px khi vừa dựng 73 đoạn, sau đó về 0. [Ảnh di động](evidence/A2-mobile.png) thấy nguồn, ô nhập và nút gửi. **NOT VERIFIED** với bàn phím ảo thật, màn hình cảm ứng, luồng khác trên di động, đổi tùy chọn giữa chừng, chỉ dùng bàn phím, trình đọc màn hình, độ tương phản và toàn bộ tiêu chí WCAG.

## Thời gian quan sát

Trung vị tính bằng ms. Mỗi ô ghi **số mẫu / trung vị**. Dấu gạch là không có số đo phù hợp. [442 phép đo](PERFORMANCE_MEASUREMENTS.csv) theo nhiều lớp có trùng thao tác, [thống kê](evidence/metrics.json) theo thứ tự số mẫu, trung vị, nhỏ nhất, lớn nhất. [Định tuyến](evidence/telemetry.json) do ứng dụng báo về. Không cộng các trung vị.

| Tác vụ | Giao diện | Bộ định tuyến | Hiện dần trong DOM | Proxy Next.js |
|---|---:|---:|---:|---:|
| Tutor Path A | 12 / 718 | 12 / 179,5 | 12 / 249 | — |
| Tutor Path B | 12 / 8.971 | 12 / 7.742 | 12 / 901 | — |
| Tutor Path C | 11 / 17.678 | 11 / 17.000 | 11 / 327 | — |
| Tutor chung | — | — | — | 35 / 7.900 |
| Tạo đề | 5 / 6.942 | — | — | 6 / 3.598 |
| Mở lượt làm bài | — | — | — | 6 / 196 |
| Nộp bài | — | — | — | 6 / 261 |
| Xem giải thích | — | — | — | 6 / 3.400 |
| Tạo hoặc chọn bộ thẻ | 10 / 330,5 | — | — | 10 / 206 |
| Đánh giá thẻ | 30 / 1.376 | — | — | 30 / 202,5 |
| Mở PDF | 17 / 555 | — | — | — |
| Hồ sơ Agent | — | — | — | 90 / 291,5 |
| Đọc kế hoạch | — | — | — | 54 / 203,5 |
| Tạo kế hoạch | — | — | — | 1 / 1.767 |
| Đánh giá lại kế hoạch | — | — | — | 31 / 310 |

- Tutor tính từ bấm gửi đến khi thấy hết nội dung theo trạng thái DOM. Ba lượt có can thiệp cuộn gồm thời gian thao tác và chờ quan sát. Thời gian hiện dần chỉ đo từ mẫu đầu thấy nút hiện toàn bộ tới khi nút biến mất, kể cả hai lần giảm chuyển động. Path C chậm nhất 29.930 ms trên giao diện. Chênh lệch giữa các đường xử lý lớn hơn thời gian hiện dần.
- Tạo Quiz tính tới nút nộp. Loại A1 vì 39 ms chỉ mới thấy trạng thái tải. Sáu mốc bấm nộp 39–55 ms quá sớm, không đo tới khi có kết quả. **NOT VERIFIED** với thời gian giao diện nộp xong và tải toàn bộ dashboard. Nhiều lần đọc hồ sơ và kế hoạch có thể phát sinh trong một lần chuyển trang. Xem giải thích có lần mất 14.000 ms tại proxy.
- Bộ thẻ có chờ ổn định tối thiểu 280 ms. Đánh giá đo tới khi ẩn nút. PDF đo đến URL blob, chưa tính lúc vẽ trang. Các mốc proxy gồm thời gian trung gian và có làm tròn. Không dùng chúng thay thời gian người học cảm nhận.
- Không nhóm cùng loại nào đủ 100 mẫu theo đề cương để công bố p95. Một máy, hai vai chạy nối tiếp, không đánh giá tải, độ ổn định dài hạn hoặc năng lực triển khai đồng thời.
