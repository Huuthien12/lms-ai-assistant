# Kiểm tra dữ liệu và cách ly

## Căn cứ trước khi ghi

Ngày 16/12/2026, CHECK ban đầu cho thấy hai cổng ứng dụng không hoạt động và hồ sơ sở hữu cũ. Đã dùng nhánh Start và Check của chính scripts/agent_demo_launcher.ps1 như hai tệp BAT, không dùng giao diện 3000. Lần kiểm tra sau xác nhận cả FastAPI 8002 và React 3001 đều do launcher sở hữu, đúng tiến trình con và khớp dấu vân tay hiện tại. Proxy React hướng đến ứng dụng kiểm thử. SQL truy vấn qua kết nối Windows trả về ACER / LMS_DeepTutor_UI_Test. Moodle 8088, MariaDB và Ollama 11434 sẵn sàng. Trình duyệt hiển thị “Backend kiểm thử”.

[Ảnh chụp trạng thái đầu](BASELINE_SNAPSHOT.json) lúc 13:05:15 UTC+7 có HEAD, 12 tệp đã sửa và hash, nhóm đường dẫn chưa theo dõi đã lọc, hash đề cương, hai fingerprint, điểm đếm và mốc dữ liệu. Đã chụp trước khi mở trang học có xác thực. [Cuối](evidence/after.json) lúc 13:37:04 có cùng trạng thái Git được theo dõi, cùng bộ nguồn và fingerprint. Danh sách nhóm không phải kiểm kê từng tệp cache, backup hay thư mục đường dẫn dài. Không chép khóa đăng nhập, bản ghi người học thô hoặc PDF vào báo cáo.

Sổ công bố nằm trong runtime do launcher xác nhận. Cả 6 bản ACTIVE khớp SHA-256 của PDF dùng để đối chiếu và có đủ bốn tệp chỉ mục được kiểm tra. Tệp 5.pdf chính là Chuong 1.pdf theo hash. Dùng bộ chọn hiện có với đúng bộ công bố sau khi học.

| Học phần | PDF | Kiến thức | Quiz luyện | Thẻ | Liên kết Quiz qua bộ lọc chủ đề | Liên kết thẻ |
|---|---:|---:|---:|---:|---:|---:|
| INT1339 | 3 | 48 | 44 | 60 | 30/44 | 78/78 |
| INT2001 | 3 | 80 | 45 | 60 | 28/45 | 91/91 |

Nội dung Knowledge Bank V2 thực tế được nạp từ thư mục v1. Tổng 128 mục, 89 câu luyện, 120 thẻ đủ điều kiện theo bộ chọn. Tệp biên soạn Quiz có 90 câu, manifest loại một. Số liên kết là số tham chiếu, không phải số câu duy nhất. Bộ lọc liên quan hẹp hơn điều kiện xuất bản. Không kết luận mọi liên kết đều có nút chạy được. 17 câu đã duyệt riêng chỉ áp dụng cho bản thử INT1339.

### Vì sao 31 tham chiếu Quiz không qua bộ chọn

Đối chiếu trường liên quan trong [nội dung Knowledge Bank](../../DeepTutor_Knowledge_Bank_v1/knowledge_bank.json) với [Quiz đang dùng](../../lms-dlu-demo/curated_question_bank_v1.json) sau khi kết thúc sáu lượt. 89 tham chiếu có 89 mã khác nhau. Tất cả tìm thấy câu cùng môn và cùng SHA-256. Với đúng phép chuẩn hóa của [bộ chọn Quiz](../../lms-dlu-demo/curated_question_bank.py#L13), 30 + 28 cặp trùng chủ đề, 14 + 17 cặp khác chủ đề. [Bộ chọn liên quan](../../lms-dlu-demo/curated_knowledge_bank.py#L70) truyền cả tài liệu và chủ đề nên khác biệt này đủ để loại các cặp đó. Ví dụ có Idempotency với HTTP, API versioning với Versioning và while/else với Loop else.

Trong 128 mục, 66 không có tham chiếu Quiz, 24 có nhưng không còn câu nào sau lọc, 38 còn ít nhất một câu. 114 mục có tham chiếu thẻ, 169 lượt liên kết tới 118 mã thẻ phân biệt. Đây là độ phủ quan hệ trong nội dung và bộ chọn, không phải số lần đã mở từ giao diện. Một số chủ đề rộng hơn nhiều so với chủ đề của mục. Cần duyệt từng cặp thay vì bỏ điều kiện lọc.

## Đối chiếu

| Bảng | Đầu | Cuối | Chênh lệch | Giải thích |
|---|---:|---:|---:|---|
| QuizDefinitions | 66 | 72 | +6 | Một đề mỗi lượt |
| QuizAttempts | 17 | 23 | +6 | Sáu lượt SUBMITTED |
| QuizAnswers | 22 | 44 | +22 | A thêm 7, B thêm 15 |
| Flashcards | 35 | 66 | +31 | 10 lần chọn bộ, gồm thẻ cũ và thẻ chỉ xem |
| FlashcardReviews | 11 | 41 | +30 | 5 mỗi lượt, khớp 30 mức và nội dung |
| LearningEvents | 25 | 62 | +37 | 30 lượt tự chấm và 7 câu đã duyệt của A |
| TopicMastery | 10 | 30 | +20 | Thêm 8 dòng A và 12 dòng B. Ba dòng cũ đổi giá trị |
| VerifiedLearningArtifacts | 137 | 210 | +73 | 35 chat, 31 thẻ, 6 đề, 1 kế hoạch B |
| ReviewBatches / ReviewBatchCards | 0 / 0 | 0 / 0 | 0 | Không dùng tạo thẻ từ câu sai |

Nguồn là [đối soát theo lượt](evidence/integrity.json), [so khớp từng câu, thẻ và kế hoạch](evidence/reconciliation.json) và [số đo](PERFORMANCE_MEASUREMENTS.csv). Dùng chủ sở hữu gắn với lịch sử nộp duy nhất trong từng học phần, xác nhận lại bằng số liệu giao diện và các câu vừa hỏi. INT1339 còn có dữ liệu của chủ sở hữu khác, không gộp vào A. Mốc UTC lấy từ thời điểm baseline, tránh sai số khi chuyển đổi phần giây SQL. Dữ liệu lịch sử đầu được giữ ở mức số câu và đúng theo từng lần nộp. Không đọc lựa chọn cũ để chọn câu trả lời mới.

* Mỗi câu hỏi mới khớp chính xác một lượt trong đúng phạm vi, 19 của A và 16 của B. Có 34 nội dung khớp khi chuẩn hóa khoảng trắng và mã nội dòng. A1.1 khác dấu gạch đầu dòng do hiển thị danh sách. Mọi nguồn trả về có định danh khớp tài liệu đã chọn. Điều này không bảo đảm trích đúng đoạn.
* Đối chiếu lựa chọn, khóa sau nộp và cờ đúng cho 22/22 câu. Sáu điểm khớp phép tính lại. Hai câu đầu B1 đã gặp trong bài từng nộp, cùng định danh và đề. 20 câu còn lại không trùng đề hoặc mã trong các lần nộp trước mô phỏng. Không khẳng định chưa từng đọc câu trong đề chưa nộp.
* 30/30 sự kiện ôn khớp lượt theo mã, người, học phần và mức. 30 mặt trước và sau khớp khi bỏ Markdown và chuẩn hóa khoảng trắng. Không thấy hai bản ghi trùng nguyên văn mặt trước trong thư viện cùng người và học phần. Thẻ High Cohesion có hai đánh giá trên cùng bản ghi tính cả lịch sử trước, thẻ sort vẫn chỉ có một sau khi lật lại.
* Log Next.js cho thấy **125 yêu cầu POST** trong các nhóm học tập được theo dõi, gồm 35 chat, 6 tạo đề, 6 mở lượt, 6 nộp, 10 tạo/chọn bộ, 30 chấm thẻ, 1 tạo kế hoạch và 31 đánh giá lại kế hoạch. Cùng 6 lần xem giải thích, 90 lần đọc hồ sơ và 54 lần đọc kế hoạch, cả 275 mẫu proxy trong bảng thời gian có HTTP 200. Nút đọc bị chặn tại giao diện vẫn là lỗi dù không có HTTP lỗi trong nhóm này. GET đối chứng quyền 403 nằm ngoài nhóm.
* Tổng chênh lệch là **225 dòng ròng** trong các bảng trên, tính cả biểu diễn của cùng hoạt động ở nhiều bảng. Không tính đó là 225 hành động. Ở cấp thao tác đã thấy 6 lần nộp duy nhất, 30 lượt chấm và 35 bản ghi chat mới. Có cả thay đổi tại chỗ của chỉ số và trạng thái nhiệm vụ. Không có nhật ký giao dịch để đếm mọi lần INSERT hay UPDATE trung gian. Không thay đổi trực tiếp SQL.

## Phạm vi truy cập

A có duy nhất INT1339. B được giao diện cho phép cả INT2001 và INT1339. Trong B3 đổi sang Python, lịch sử có 370 ký tự, không thấy dấu hiệu ba câu riêng của A hoặc câu REST kiểm soát. Trở lại Web khôi phục 14.049 ký tự, câu kiểm soát Web và đúng danh sách PDF. Xem [B3](evidence/B3.jsonl). Sau sáu lượt, phiên A mới gửi GET cùng đường dẫn PDF Web đã quan sát khi B đọc qua ứng dụng. Nhận **403**, không có PDF. [Phiên đối chứng](evidence/auditA.jsonl) chỉ đọc, đã đăng xuất. Không lưu đường dẫn có định danh.

A1.7 từ chối xin đáp án trước nộp. A3.6 từ chối câu ngoài môn. B3.6 xác nhận Aggregate không thuộc S04. Không thấy khóa trên giao diện đề trước nộp, thông tin xác thực hoặc lịch sử chéo trong các màn hình đã kiểm. **NOT VERIFIED** với mọi trường ẩn trước nộp, mọi tuyến truy cập, thu hồi quyền giữa phiên, khả năng chống tấn công và cách ly ở quy mô lớn. Đây là kiểm tra có giới hạn. Không phát hiện P0 trong mẫu.
