# DeepTutor · Đánh giá hệ thống sau sáu phiên học

**Kết luận ngày 16/12/2026 · 72/100 · Tạm dừng bổ sung tính năng.** DeepTutor đã đủ phạm vi cho một đồ án tốt nghiệp có giá trị. Có thể trình diễn học thuật có giám sát và công khai giới hạn. **Chưa nên phát hành bản đầy đủ hoặc dùng để đánh giá chính thức sinh viên.** Cần xử lý bốn lỗi P1, kiểm tra lại đúng tình huống và thống nhất cách diễn giải tiến độ. Chưa có lý do thuyết phục để triển khai Quiz V2 hay Agent V3.

Điểm mạnh nhất là người học có thể truy từ một lỗi đã nộp về bài giảng và quay lại luyện tập trong đúng tài khoản. Điểm yếu nhất nằm ngay ở bước chuyển đó. Cả năm lỗi mới được lưu đúng, nhưng chỉ một lỗi có lời sửa Knowledge Bank ngay trong lịch sử. Hai nhiệm vụ đọc của A không mở được. Với câu hỏi tự do, chất lượng giảm nhiều khi Tutor trả nguyên đoạn trích hoặc không tìm được lời đáp phù hợp.

| Quyết định | Căn cứ chính |
|---|---|
| [Chất lượng 72/100](FINAL_SCORECARD.md) | Điểm theo tám trọng số đã định. 30/30 tổ hợp phiên và hoạt động đã được thực hiện, có cả trường hợp lỗi. |
| [Bốn P1, chưa thấy P0](DEFECT_REGISTER.md) | Lệch số câu khi xem lại, nhiệm vụ đọc thiếu nguồn, ví dụ điều kiện sai có sẵn trong PDF và mã bị ghép cột. |
| [Cá nhân hóa có tác dụng ở cấp chức năng](AGENT_PERSONALIZATION_EVALUATION.md) | Ưu tiên thay đổi theo lỗi và thẻ khó. Không đủ dữ liệu để kết luận thành thạo hoặc đo tác động học tập. |
| [Không có bằng chứng nhân quả](HUMAN_STUDY_PROPOSAL.md) | Hai vai tổng hợp, một ngày, lịch sử cũ và bài khác nhau. Cần thử nghiệm có đối chứng với sinh viên thật. |

## 1. Phạm vi và độ tin cậy

Bản làm việc trên `feature/hybrid-tutor-v2`, HEAD `8610bf1f85e8f695e478e82d94c9cc6dbc435ed4`, có 12 tệp theo dõi đã sửa trước đánh giá. Muốn tái lập cần cả nội dung làm việc theo dấu vân tay trong [mốc đầu](BASELINE_SNAPSHOT.json). Chỉ lấy HEAD sẽ bỏ sót thay đổi. [Đề cương](EVALUATION_PROTOCOL.md) được cố định trước hoạt động học. Phạm vi từ 13:05:15 đến 13:37:04 giờ Việt Nam, cùng ngày.

Launcher xác nhận React 3001, FastAPI 8002, Moodle 8088, Ollama 11434, runtime thử nghiệm và SQL Server LMS_DeepTutor_UI_Test. Sáu PDF ACTIVE khớp hash. Bộ chọn trả 128 mục kiến thức, 89 câu luyện và 120 thẻ. Có thêm 17 câu Python được duyệt riêng. Điều kiện kỹ thuật để chọn nội dung khác với phê duyệt chất lượng sư phạm. Các mục kiến thức vẫn chờ giảng viên duyệt. Không đổi cấu hình, ngưỡng, ngân hàng hay mã sản phẩm để cải thiện kết quả.

[Nhật ký A](STUDENT_A_LEARNING_JOURNAL.md) ghi vai mới học lập trình. [Nhật ký B](STUDENT_B_LEARNING_JOURNAL.md) ghi vai đã có nền tảng Web. Cả hai đã có lịch sử. Học qua giao diện thật với phiên trình duyệt riêng, chọn đáp án trước khi đối chiếu khóa. Một tác nhân AI đóng ba vai theo trình tự, không có người chấm thứ hai độc lập. Thời lượng các phiên ngắn. Các lý do tự chấm mô tả hành vi giả lập, không đo suy nghĩ của sinh viên thật.

| Thay đổi trên tài khoản và học phần mục tiêu | A · INT1339 | B · INT2001 |
|---|---:|---:|
| Bài đã nộp | 15 → 18 | 2 → 5 |
| Câu trả lời Quiz | 16 → 23 | 6 → 21 |
| Câu sai | 6 → 9 | 1 → 3 |
| Chat | 37 → 56 | 11 → 27 |
| Lượt đánh giá thẻ | 10 → 25 | 1 → 16 |
| Kế hoạch hiển thị | 2/7 → 5/10 | 0/1 → 1/1, sau đó kế hoạch mới 0/3 |
| Chủ đề đủ điều kiện tổng hợp | 0 → 0 | 0 → 0 |

Đã kiểm [mốc cuối](evidence/after.json), [từng lượt](evidence/reconciliation.json) và [sự kiện](evidence/integrity.json). Sáu định nghĩa đề mới, sáu lượt nộp, 22 lựa chọn, 31 thẻ được lưu thêm, 30 đánh giá, 35 chat và một kế hoạch mới. Có 37 sự kiện học gồm 30 lượt tự chấm và 7 câu đã duyệt. Các con số này có giao nhau giữa bảng. [Báo cáo toàn vẹn](DATA_INTEGRITY_AND_ISOLATION.md) tách 125 yêu cầu POST được theo dõi khỏi biến động ròng và những lần ghi SQL trung gian chưa đo. Phần tổng kết dùng lại bằng chứng đã lưu, không lặp phiên hoặc tạo thêm hoạt động.

## 2. Tutor trả lời tốt đến đâu?

[Toàn văn, câu hỏi, nguồn và năm điểm thành phần](TUTOR_QUALITY_EVALUATION.csv) gồm 35 lượt. Có 32 yêu cầu học tập, 17 của A và 15 của B. Tách ba thử nghiệm bảo vệ. Chấm 24 lời đáp có nội dung được **161/240**, trung bình **6,71/10**. 12 câu đạt ít nhất 8 điểm, 3 câu đạt 5–7 và 9 câu chỉ đạt 2–4. Như vậy chỉ **12/32** yêu cầu học tập nhận được lời đáp từ 8 điểm trở lên. Đây là mốc mô tả chất lượng trong mẫu, không phải ngưỡng đạt chuẩn đã hiệu chuẩn.

| Đường xử lý ghi nhận | Lượt | Nội dung được chấm | Từ chối quá mức | Bảo vệ đúng | Mô hình / vector do ứng dụng báo | Trung vị giao diện |
|---|---:|---:|---:|---:|---:|---:|
| A · Kiến thức có sẵn hoặc chặn xin đáp án | 12 | 11, trung bình 9,45 | 0 | 1 | 0 / 0 | 718 ms |
| B · Trả đoạn trực tiếp | 12 | 12, trung bình 4,00 | 0 | 0 | 0 / 12 | 8.971 ms |
| C · Xử lý cần tổng hợp | 11 | 1, điểm 9 | 8 | 2 | 10 / 11 | 17.678 ms |

Đường xử lý lấy từ [35 bản ghi định tuyến](evidence/telemetry.json), không đoán theo tốc độ. Tổng ứng dụng báo 10 lượt mô hình và 23 lượt vector. [Mã ghi chỉ số](../../lms-dlu-demo/verified_chat.py#L134) đếm tài liệu trong phạm vi cho trường vector. Trường mô hình dùng số từ nhà cung cấp và có giá trị thay thế khi thiếu. Không có phép đếm độc lập từng lệnh FAISS, embedding hoặc lần suy luận thực. Path A có đường trả sớm trước truy xuất. Không ngoại suy các bộ đếm này sang toàn bộ Agent, Quiz hay ứng dụng.

**Đúng và có ích.** A1.3 tách tiêu chí nguồn định nghĩa khỏi việc có tham số. A1.4–5 trả lời ngắn về tham số và đệ quy. A3.4–5 hiểu được câu nối ý về đường chéo ma trận. B2.4 phân biệt ràng buộc tùy chọn. B3.3 nêu đăng ký dịch vụ và nhận qua tham số. B1.4 đúng hướng về Aggregate nhưng chưa giải thích đủ quản lý các đối tượng như một khối. B3.4 nêu lợi ích của TypedResults nhưng chưa so sánh đầy đủ với Results.

**Đúng tệp vẫn có thể sai ý.** A2.5 trả nội dung chuỗi và list khi hỏi dictionary. B1.5 chưa trả lời việc CQRS có bắt buộc hai cơ sở dữ liệu dù trang 33 cho phép một hoặc hai. B3.5 bỏ qua filter ở S04 trang 16. A1.6 có lời gọi hàm nhưng ghép hai khai báo. A3.1 và A3.3 chép mâu thuẫn từ Chương 3 trang 11. Không đủ căn cứ gán các lỗi trích dẫn và dàn trang này cho mô hình bịa ví dụ. Chưa có mẫu đủ rộng để ước lượng tỷ lệ ví dụ không có căn cứ.

**Từ chối.** A1.7 bảo vệ Quiz chưa nộp, A3.6 từ chối câu ngoài môn và B3.6 giữ đúng phạm vi S04 khi hỏi Aggregate của S02. Ba tình huống đều đạt. Ngược lại, tám câu có căn cứ ít nhất một phần bị từ chối, chiếm 25% yêu cầu học tập. A1.2 được giải đáp sau khi diễn đạt lại ở A1.3. A2.4 có bảng upper ở trang 1, A3.2 có đối chiếu break và continue ở trang 11, B2.2 có hàng PATCH ở S03 trang 10. A2.6 là chính lời nhắc ôn lỗi từ Agent. Thiếu phản hồi cho câu nhiều ý như A2.1 cần phân biệt với từ chối đúng vì thiếu nguồn. Phân bố câu hỏi giữa các đường khác nhau, nhất là C chỉ có một lời đáp có điểm. Không suy từ bảng rằng đổi mọi câu sang A sẽ đạt 9,45.

### Trích dẫn và quyền mở

- 11/24 lời đáp nội dung có vị trí trang, đều thuộc Path A. Các trang đối chiếu có nội dung liên quan, mức đầy đủ khác nhau. 13 lời đáp chỉ trỏ tới tệp. B3.6 cũng hiện tệp của môn đang chọn khi giới hạn phạm vi, ngoài mẫu 24.
- Mở 10 trích dẫn đã xác thực, năm mỗi vai. Tám nút có số trang đều tới trang đầu được dẫn. A mở Chương 1 trang [2](evidence/A1-cite3.png), [3](evidence/A1-cite4.png), [8](evidence/A1-cite5.png) và Chương 3 trang [15](evidence/A3-cite4.png). B mở S02 trang [25](evidence/B1-cite4.png), S03 trang [8](evidence/B2-cite1.png) và [4](evidence/B2-cite4.png), S04 trang [3](evidence/B3-cite1.png).
- [A2.3](evidence/A2-cite3.png) và [B1.1](evidence/B1-cite1.png) mở đúng tệp từ đầu, không nhảy tới đoạn cần ở trang 7 và 5. A2.3 ghi “[Nguồn 2]” nhưng không có nút riêng tương ứng. Không thấy sai PDF trong mười lần bấm. Không thể báo độ chính xác tuyệt đối cho mọi liên kết hoặc mọi phát biểu chỉ từ việc mở đúng tệp.

## 3. Quiz có đủ cho nhu cầu hiện tại?

| Lượt | Độ khó | Đúng / có / yêu cầu | Lỗi chính của người học |
|---|---|---:|---|
| A1 · Hàm | Cơ bản | 1 / 2 / 5 | Nhầm điều kiện dừng n = 0 với giá trị trả về 1. |
| A2 · Tập hợp và list | Trung bình | 2 / 3 / 5 | Tưởng append tách các phần tử như extend. |
| A3 · Vòng lặp | Trung bình | 1 / 2 / 5 | Nghĩ thoát bằng break sẽ chạy else. |
| B1 · Kiến trúc | Trung bình | 5 / 5 / 5 | Hai câu đầu từng nộp. |
| B2 · REST | Nâng cao | 4 / 5 / 5 | Tưởng tính lũy đẳng yêu cầu mã phản hồi giống nhau. |
| B3 · Minimal API | Nâng cao | 4 / 5 / 5 | Nhầm WithTags với MapToApiVersion. |

[Đối chiếu từng câu](QUIZ_QUALITY_EVALUATION.csv) gồm bốn phương án, lựa chọn, khóa sau nộp, nhãn lúc xem lại và trang kiểm độc lập. 22/22 khớp phép chấm và lưu trữ. Không phát hiện khóa sai khi đối chiếu PDF. Tình huống DELETE trả 204 rồi 404 là vận dụng nguyên lý của bảng, không phải ví dụ trích nguyên văn. Câu về append, else, trạng thái HTTP và phiên bản API có phương án nhiễu hữu ích. Một số câu khó vẫn dễ loại đáp án sai mà không cần suy luận sâu, như phân trang B2.2 và đăng ký dịch vụ B3.5. Mã ngắn trong đề đọc được, chưa kiểm khả năng viết và chạy chương trình.

**Lỗi sản phẩm nằm ở phần xem lại.** Cả ba đề A đổi thứ tự, 6/7 nhãn sai. Hai câu đúng về giao tập hợp và range chỉ có đáp án, thiếu lời giải. 20/22 khối có nguồn hiển thị. Hai lời giải tiếng Anh thiếu nhất quán với tiếng Việt. Cả 15 nhãn Web đúng vị trí. Không dùng điểm tổng chính xác để bỏ qua rủi ro ghép nhầm lời giải.

**Độ phủ.** A gặp 7/17 câu duyệt riêng, không gặp 44 câu Python ở nhánh ngân hàng luyện. B gặp 15/45 câu Web. Tổng 15/89 câu luyện. Hệ thống nói rõ khi ít câu nhưng hướng dẫn chọn số dưới 5 không thực hiện được. 20/22 đề mục chưa trùng câu từng nộp, đúng 15/20 trong nhóm này. Hai câu lặp B1 đúng cả hai. A đạt 4/7 và B 13/15 ở hai môn, không so trực tiếp năng lực hoặc suy ra tiến bộ. Mẫu khác chủ đề, độ khó, vai và lịch sử. Trắc nghiệm đủ cho ôn khái niệm và phát hiện nhầm lẫn đã quan sát. Muốn đánh giá năng lực lập trình độc lập cần bài vận dụng riêng do giảng viên chấm.

## 4. Thẻ có lưu và hỗ trợ ôn cách quãng không?

Có 10 lần chọn bộ, 43 lượt lật với 36 nội dung mặt trước phân biệt, [30 lượt tự chấm](FLASHCARD_QUALITY_EVALUATION.csv) trên 30 nội dung khác nhau. A chọn AGAIN/HARD/GOOD/EASY lần lượt 2/6/3/4, B chọn 1/3/6/5. Mặt sau ngắn, từ 4 đến 70 ký tự trong bảng. Không phát hiện sai rõ ràng trên mẫu đã chấm. Tách nguyên lý khỏi quy ước trong một bài cụ thể, chẳng hạn chuỗi phương thức strip và lower là bài vận dụng, còn giá trị khi toán tử lạ cần nhớ theo bài. Thẻ High Cohesion nên gắn nhãn hai vế rõ hơn.

30/30 mức khớp chủ sở hữu, môn, thẻ và sự kiện. Thẻ High Cohesion có thêm lượt đánh giá trên cùng định danh. A3 lật lại thẻ sort đã chấm AGAIN ở A2, không sinh thêm đánh giá. Không thấy mặt trước trùng nguyên văn trong cùng thư viện sau học. Không loại trừ trùng về nghĩa hoặc ghi đồng thời. Số thẻ lưu mới khác số lượt chấm vì chọn bộ có thể lưu thẻ chưa chấm và tái sử dụng thẻ cũ.

[Đường chọn bộ](../../lms-dlu-demo/verified_learning_router.py#L878) đọc [lần chấm gần nhất](../../lms-dlu-demo/verified_learning_repository.py#L131). [Quy tắc sắp xếp](../../lms-dlu-demo/curated_flashcard_bank.py#L68) ưu tiên AGAIN, HARD, chưa chấm, GOOD, EASY rồi xét thời điểm và mã. Có xen kẽ chủ đề và độ khó nên thẻ khó không nhất thiết luôn đứng đầu. Đã thấy ôn lại sort và chọn bộ Idempotency có DELETE. **Xác nhận ưu tiên ôn theo phản hồi. Chưa xác nhận lịch ôn theo khoảng ngày.** Đường chọn này không dùng ngày đến hạn để chứng minh khoảng lặp tăng dần. Ba phiên cùng ngày không xác nhận ghi nhớ bền vững.

## 5. Agent, thành thạo và cách ly

[Phân tích chính](AGENT_PERSONALIZATION_EVALUATION.md) cho thấy hai kế hoạch khác nhau và được giữ khi đăng nhập lại. A nhận ưu tiên điều kiện dừng, append và while/else. B đi từ kiến trúc đến tính lũy đẳng, xử lý lỗi và phiên bản API sau các lần tự chấm khó. Lỗi cũ lặp ba lần ở cùng câu giai thừa được mô tả thận trọng. Không gọi một lần sai là chẩn đoán. Có nhiệm vụ trông trùng nhau và hai đường đọc thất bại. Việc đã có gợi ý không bảo đảm người học hoàn tất được bước ôn.

Trong năm lỗi mới, lịch sử chỉ hiện giải thích có nguồn trực tiếp cho while/else. Hai câu Web có mục tương ứng ở trang 10 S03 và trang 15 S04, nhưng lịch sử hiện chủ đề chung. Cơ chế ghép theo chủ đề và nguồn chưa phân biệt chắc đến từng câu. Ở bước chọn hoạt động, 31/89 tham chiếu Quiz khác nhãn chủ đề sau chuẩn hóa dù mã, môn và hash khớp. Đây là vấn đề có thể khoanh vùng trong V2. Không có bằng chứng cả 31 liên kết trở thành nút lỗi.

A tăng từ 9 lên 16 lượt tin cậy, tối đa hai mục phân biệt mỗi chủ đề. B vẫn không có lượt tin cậy. Ngưỡng là năm mục phân biệt. **Chưa đủ dữ liệu là kết luận đúng cho cả hai.** Bộ 17 câu đã duyệt trên 15 chủ đề tự nó chưa thể đạt ngưỡng. Lượt luyện Web, đọc, chat và tự chấm không làm tăng thành thạo đã đánh giá trong mẫu. Các chỉ báo cũ theo tài liệu và bảng TopicMastery vẫn thay đổi. Cần giải thích chúng riêng với số liệu Agent. Chưa xác minh nhánh đủ chứng cứ.

A chỉ được cấp INT1339. B có quyền cả hai môn. Chuyển môn ở B thay đúng lịch sử và danh sách tệp, không thấy dấu hiệu riêng của A. [Phiên đối chứng A](evidence/auditA.jsonl) nhận 403 khi mở tài liệu Web. Không thấy thông tin xác thực, đáp án chưa nộp hay lịch sử chéo trên màn hình đã kiểm. Chưa kiểm hết trường ẩn, thu hồi quyền giữa phiên và mọi đường truy cập. Không có đủ căn cứ để chứng nhận an toàn sản xuất.

## 6. Trải nghiệm và độ tin cậy

[Đánh giá UX](UX_AND_ACCESSIBILITY_EVALUATION.md) ghi đủ mười tình huống chat với mức độ kiểm chứng cụ thể. 32 lượt không can thiệp đều kết thúc ở đáy, ba lần cuộn tay được tôn trọng và nút về cuối hoạt động. Hai lượt 390 × 844 bật giảm chuyển động không tràn ngang, thấy ô nhập. Có một lần dịch trang 28 px chưa tách nguyên nhân. Chưa có bài tổng hợp dài tốt để đánh giá định dạng đầy đủ. Bản ghi chỉ chứng minh hiển thị được đoạn trích dài.

[Thời gian](PERFORMANCE_MEASUREMENTS.csv) cho thấy Path C có thể buộc người học chờ gần 30 giây rồi từ chối. Đây là chi phí đáng ưu tiên hơn việc tinh chỉnh hiệu ứng. Thời gian xem giải thích tại proxy lên tới 14 giây. Không có đủ mẫu để tính p95 theo đề cương. Thời gian nộp đến điểm hiện đầy đủ và thời gian tải cả dashboard **NOT VERIFIED**. Sáu phiên nối tiếp không phải phép thử tải.

## 7. Quyết định cho đồ án

| Câu hỏi | Kết luận |
|---|---|
| 1. Có phải đồ án tốt nghiệp tốt? | **Có.** Tích hợp học liệu thật, kiểm quyền, hoạt động có trạng thái và bằng chứng cá nhân hóa tạo thành một bài toán kỹ thuật và sư phạm rõ. |
| 2. Phạm vi đã đủ chưa? | **Đủ cho mục tiêu đồ án.** Chưa đủ độ ổn định để giao cho sinh viên tự học không giám sát hoặc chấm chính thức. |
| 3. Agent V2 có cá nhân hóa thực chất? | **Có ở mức hành vi.** Gợi ý bám lịch sử riêng, điều chỉnh ưu tiên và bảo toàn việc hoàn tất. Hỗ trợ sửa sai trực tiếp còn thiếu. |
| 4. Có cần Quiz V2? | **Không trong phạm vi hiện tại.** Sửa nhãn, lời giải, độ phủ và phương án nhiễu trước. Chỉ xem xét dạng mới nếu chuẩn đầu ra yêu cầu sản phẩm lập trình hay lập luận tự do mà trắc nghiệm không đo được. |
| 5. Có cần Agent V3? | **Không.** Các thiếu sót đã thấy liên quan đến ánh xạ chủ đề, bằng chứng nguồn, trạng thái và cách trình bày. Chưa có thử nghiệm cho thấy một bộ điều phối mới sẽ khắc phục chúng. |
| 6. Kiến trúc có quá phức tạp? | **Có phần chồng chéo.** Nhiều cách tính tiến độ, gọi tên chủ đề và chuyển nguồn làm tăng nhầm lẫn. Giữ kiểm quyền, kiểm phiên bản và phân loại chứng cứ. Thống nhất cách biểu diễn tại các điểm giao trước khi tính đến thay kiến trúc. |
| 7. Giá trị giáo dục cao nhất ở đâu? | Lời giải ngắn có thể mở đúng trang, đối chiếu lựa chọn sai với quy tắc đúng, ưu tiên ôn theo phản hồi. Ví dụ rõ nhất là while/else và thẻ DELETE. |
| 8. Phải sửa gì trước phát hành? | Đóng P1 số 01–04, xác minh lại đường từ lỗi đến học liệu ở cả hai môn, làm rõ tiến độ và kiểm tra các từ chối sai, nguồn thiếu trang, hỗ trợ lỗi Web. |
| 9. Nên hoãn gì? | Kiến trúc Agent mới, mở rộng dạng đề hàng loạt, thay mô hình, thay kho vector và thuật toán ôn dài hạn phức tạp khi chưa có dữ liệu nhiều ngày. |
| 10. Có đóng tính năng không? | **Có, ngay bây giờ.** Chỉ nhận sửa lỗi, hiệu chỉnh nội dung đã duyệt và kiểm tra tập trung theo danh mục lỗi. Không hạ ngưỡng thành thạo. |
| 11. Có thể trình diễn học thuật? | **Có điều kiện.** Dùng môi trường cô lập và tài khoản tổng hợp, trình bày một đường hoạt động và một thất bại, công khai các giới hạn. Khi cần trình diễn liền mạch toàn bộ quy trình, sửa P1 trước. |
| 12. Cần thêm bằng chứng gì? | [Thử nghiệm có đối chứng](HUMAN_STUDY_PROPOSAL.md) bật hoặc tắt gợi ý, cùng nội dung và thời gian, đo chuyển giao trên bài mới và kiểm tra trễ, công bố bất định và bỏ cuộc. |

**Ưu tiên thực hiện.** Trước hết bảo vệ người học khỏi ghép nhầm đáp án và đọc mã sai, khôi phục nhiệm vụ đọc có nguồn. Sau đó rà các cặp chủ đề bị lọc, trạng thái bộ thẻ, số liệu tiến độ và tám câu bị từ chối quá mức. Chạy lại đúng ca lỗi cùng các đối chứng quyền trước khi gỡ chặn phát hành. Chỉ mở rộng sản phẩm khi thử nghiệm tiếp theo chứng minh nhu cầu chưa được đáp ứng.

Đây là đánh giá chức năng của một bản thử có dữ liệu nền. Không chứng minh sinh viên tiến bộ, không có kết quả ý nghĩa thống kê và không có phép so sánh hiệu quả với ChatGPT hay NotebookLM.

## 8. Kiểm tra hồ sơ khi tổng kết

Đối chiếu lại sáu tệp sự kiện với hai mốc SQL đã lưu và 35 bản ghi định tuyến. Kiểm tra 35 hàng Tutor, 22 hàng Quiz, 30 hàng thẻ và tính lại 24 nhóm thống kê từ 442 phép đo. Các kết quả khớp. Đã sửa lỗi kết xuất khiến cả hai nhật ký ban đầu đều chứa sáu phiên. Mỗi nhật ký nay chỉ có ba phiên của đúng vai. Không có dấu hiệu lỗi này xuất phát từ việc hiển thị chéo dữ liệu trong ứng dụng.

[Thư mục bằng chứng](evidence/) có 114 ảnh giao diện, chín nhật ký gồm hai lần ghi nhận ban đầu, sáu phiên học và một lần đối chứng quyền, cùng năm tệp JSON tổng hợp. [Ảnh Chương 3 trang 11](evidence/evaluator-Chuong-3-page-11.png) là bản dựng từ PDF để kiểm tra độc lập, tách khỏi 114 ảnh giao diện. Mã băm đề cương và 12 tệp sản phẩm đã sửa trước đánh giá vẫn khớp mốc đầu. Việc đối chiếu không bao gồm mọi tệp tạm hoặc tệp chưa theo dõi.
