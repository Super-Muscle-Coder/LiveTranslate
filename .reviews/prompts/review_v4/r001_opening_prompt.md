# Prompt mở đầu — rà soát R-001 (engine, CHỈ ĐỌC)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave45.toml snapshot`). Năm phiên R-001..R-005 chạy cùng lúc, mỗi phiên một prompt riêng. Ước 2-4 giờ.

Bạn là coding agent rà soát layer **engine**. Làm đúng **`.plans/review_v4/review_plan.md`**, dòng của làn R-001. Đây là phiên **chỉ đọc**: không viết code, không sửa tài liệu.

**Chỉ ghi hai tệp:** `results/consistency/r001_findings.md` và `results/consistency/r001_findings.csv`. Mọi thứ khác (kể cả `.contracts/`, `.docs/`, `.plans/`, `CLAUDE.md`, mã) là chỉ đọc.

Phạm vi mã của bạn: 13 workflow engine của hợp đồng: prepare_runtime, inspect_hardware, inspect_audio_input, assess_machine, manage_packs, manage_settings, manage_glossary, export_diagnostics, capture_audio, recognize_speech, translate_text, translate_live, publish_subtitles; `engine/main.py`, `engine/configs/` (kể cả `shared_values.toml`), `engine/cross_cutting/`, `engine/tests/`, `engine/requirements*.txt`.

Đọc trước: `CLAUDE.md`, plan, hợp đồng (cả hai tệp), roadmap v1-v4, scope v2-v4, các phần liên quan của `.docs/`, plan các phiên của layer.

Quy tắc: làm đủ danh sách kiểm C1-C9 và ghi số mục đã kiểm; ghi tệp từng phần; mỗi phát hiện có `tệp:dòng` cho **cả hai bên**; khi mã mâu thuẫn hợp đồng thì ghi `CẦN_QUYẾT`, không tự phán; không chạy test (chỉ `engine\.venv\Scripts\python -m pytest engine\tests --collect-only -q`); không cài gì; không `git add/commit/push`; không giết tiến trình. Gặp điều kiện dừng thì dừng và báo. Tin cuối: kết luận ba dòng; bảng độ phủ; 10 phát hiện nặng nhất; câu hỏi; chưa kiểm.
