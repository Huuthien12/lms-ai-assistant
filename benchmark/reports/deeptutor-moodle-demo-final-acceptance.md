# Final demo acceptance — DeepTutor–Moodle

Ngày kiểm tra: 2026-10-27. Phạm vi là demo hậu thực nghiệm; benchmark, scoring, dataset và historical artifacts không bị sửa.

## Kết luận: CONDITIONAL GO

Không thể cấp **GO** thực chứng trong lượt này vì ba credential Moodle demo chưa được provision dưới Windows user chạy demo. Không có token, Moodle, FastAPI, Streamlit, retrieval hay Groq nào được gọi để giả lập PASS.

## A. DPAPI quick-login

| Profile | Alias | Blob DPAPI | Trạng thái |
|---|---|---|---|
| Sinh viên A | `student-a` | `student-a.dpapi` | MISSING CONFIG |
| Sinh viên B | `student-b` | `student-b.dpapi` | MISSING CONFIG |
| Giảng viên L | `teacher-l` | `teacher-l.dpapi` | MISSING CONFIG |

Contract thực tế trong `demo_quick_login.py`:

- quick-login chỉ hiển thị khi `DEMO_QUICK_LOGIN_ENABLED=true`; mặc định là disabled;
- danh sách có thể thay bằng `DEMO_QUICK_LOGIN_ACCOUNTS` theo format `alias|label|file.dpapi;...`;
- root mặc định: `%LOCALAPPDATA%\DeepTutor\demo-accounts`; có thể override bằng `DEMO_DPAPI_SECRET_DIR`;
- blob là output DPAPI của `ConvertFrom-SecureString`, được helper giải mã bởi đúng Windows user bằng `ConvertTo-SecureString`;
- token chỉ truyền từ process helper vào Streamlit session memory, không được render/log/API listing/browser storage.

Thêm [provision_demo_accounts.ps1](../../lms-dlu-demo/provision_demo_accounts.ps1). Script nhận secure prompt cho `student-a`, `student-b`, `teacher-l`, không echo token, không ghi plaintext, không overwrite blob có sẵn trừ `-Force`. Nó tắt ACL inheritance trên đúng thư mục secret và chỉ cấp Full Control cho current Windows user, SYSTEM và Administrators. Script chưa chạy vì không được cung cấp ba token thật.

Profile selector xác thực key nhận từ widget đối chiếu với cấu hình server-side; alias tùy ý không tạo được token. Khi profile được chấp nhận, UI gọi `/auth/me`, rồi xóa toàn bộ `st.session_state` trước khi lưu session mới. Backend vẫn dùng token cá nhân để xác minh course authorization; selector không tạo quyền mới. Đây là chức năng chỉ dành cho process demo được operator bật rõ ràng, không được bật ở deployment public.

## B. Integration environment

| Kiểm tra | Kết quả | Bằng chứng |
|---|---|---|
| Pytest collection | PASS | 48 test quiz/learning được collect |
| Ledger lock trên `D:\DeepTuTor-verified\.test-tmp-acceptance` | PASS | lock acquire/release thành công |
| Lỗi sandbox temp gốc | CONFIRMED | `WinError 5` tại `temporary.replace(self.path)` |
| Integration fixture với `--basetemp` trên D | NOT TESTED | treo ở fixture, không còn kết quả filesystem rõ ràng trong giới hạn bounded run |
| Auth/course/KB isolation runtime tests | NOT TESTED | phụ thuộc fixture bị treo |

Kết quả cho thấy lỗi rename ban đầu thuộc filesystem sandbox, không phải assertion test hay Moodle/KB logic. Tuy nhiên hiện chưa có bằng chứng đủ để gán nguyên nhân treo thứ hai cho production code; không sửa ledger, không tắt lock và không đổi production runtime directory.

## C. Quiz, authorization và citations

- `answer_span_not_in_evidence` được phân loại là grounding/business failure 422, không còn báo 502 provider failure.
- Validator vẫn từ chối đáp án không thuộc evidence; chỉ khôi phục ID span sai khi text đáp án khớp duy nhất với span cùng evidence.
- Chapter scope lọc ACTIVE publication theo `document_id` trước `adapter.retrieve`; raw chunks phải khớp manifest/content hash/version.
- Citation UI gộp chunk cùng document/version, giữ marker gốc `[Nguồn 1, Nguồn 2]`, không render preview/document ID/version/chunk ID.

Các nội dung trên mới được kiểm tra offline; E2E quiz chapter, 422 count, course allow-list A/B/L, cross-course 403, account switching và provider/latency đều **NOT TESTED** do MISSING CONFIG.

## D. Test đã chạy

| Lệnh/nhóm | Kết quả |
|---|---|
| `pytest -q tests/test_demo_quick_login.py tests/test_streamlit_citations.py` | PASS, 5 tests |
| Hai regression semantic span chọn lọc | PASS, 2 tests |
| `py_compile` quick-login/provision/quiz/router/UI | PASS |
| `git diff --check` cho các tệp scope | PASS |

Pytest in cảnh báo hậu xử lý `pyreadline3` (`WinError 0xc0000008`) sau khi test hoàn tất; không có test failure.

## E. Điều kiện để chuyển GO

1. Trên **đúng Windows account sẽ chạy Streamlit**, chạy `provision_demo_accounts.ps1` với ba token cá nhân khác nhau; xác minh ACL của root DPAPI, nhưng không in blob/token.
2. Bật `DEMO_QUICK_LOGIN_ENABLED=true` chỉ trong terminal/launcher demo local; giữ Streamlit bind `127.0.0.1`.
3. Chạy lại fixture integration trên non-sandbox local Windows environment; nếu vẫn treo, lấy thread dump bounded trước khi sửa code.
4. Sau đó khởi động FastAPI/Streamlit và thực hiện đúng một acceptance pass cho A/B/L: `/auth/me`, course allow-list, cross-course 403, logout/switch state reset, quiz chapter, 422 count, citation UI và telemetry provider/latency không có prompt/evidence/token.
5. Chỉ khi mọi mục trên PASS mới đổi trạng thái thành GO.
