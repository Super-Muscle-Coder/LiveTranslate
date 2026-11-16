# Prompt mở đầu — rà soát R-004 (scripts, CHỈ ĐỌC)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave45.toml snapshot`). Năm phiên R-001..R-005 chạy cùng lúc, mỗi phiên một prompt riêng. Ước 2-4 giờ.

Bạn là coding agent rà soát layer **scripts**. Làm đúng **`.plans/review_v4/review_plan.md`**, dòng của làn R-004. Đây là phiên **chỉ đọc**: không viết code, không sửa tài liệu.

**Chỉ ghi hai tệp:** `results/consistency/r004_findings.md` và `results/consistency/r004_findings.csv`. Mọi thứ khác (kể cả `.contracts/`, `.docs/`, `.plans/`, `CLAUDE.md`, mã) là chỉ đọc.

Phạm vi mã của bạn: 9 thư mục con của `scripts/` (`asr_survey`, `baseline`, `context_survey`, `core_survey`, `dataset_tools`, `log_tools`, `soak`, `survey`, `survey_review`) và cấu trúc `results/` (chỉ đọc); đối chiếu với CLAUDE.md mục 4 (chỉ nêu `survey/` và `dataset_tools/`), các phiên S-xxx và B-xxx trong roadmap, tệp `results/*` mà tài liệu viện dẫn.

Đọc trước: `CLAUDE.md`, plan, hợp đồng (cả hai tệp), roadmap v1-v4, scope v2-v4, các phần liên quan của `.docs/`, plan các phiên của layer.

Quy tắc: làm đủ danh sách kiểm C1-C9 và ghi số mục đã kiểm; ghi tệp từng phần; mỗi phát hiện có `tệp:dòng` cho **cả hai bên**; khi mã mâu thuẫn hợp đồng thì ghi `CẦN_QUYẾT`, không tự phán; không chạy test (chỉ đếm tĩnh số hàm `test_` bằng grep; không chạy pytest); không cài gì; không `git add/commit/push`; không giết tiến trình. Gặp điều kiện dừng thì dừng và báo. Tin cuối: kết luận ba dòng; bảng độ phủ; 10 phát hiện nặng nhất; câu hỏi; chưa kiểm.
