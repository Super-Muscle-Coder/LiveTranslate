# Prompt mở đầu — phiên 018 scripts (S-018 = cổng B0 tiếng Nga, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave49.toml snapshot`). Chạy một mình; cần mạng; bước đo thời gian cần máy yên. Ước 4-6 giờ.

Bạn là coding agent khảo sát. Làm đúng **`.plans/scripts/session018_plan.md`**. **Chỉ ghi** `scripts/ru_survey/**`, `results/survey/s018_*`, `results/survey/licenses/**` (thư mục mới của phiên) và các thư mục ngoài kho plan nêu. Chỉ tải từ các nguồn plan liệt kê.

Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 8, 9), plan, `.plans/v4/lock_b0.md`, `.plans/v4/research/asr_ru_survey_v4.md`, `scripts/asr_survey/`, `scripts/survey/s002_common.py`.

Quy tắc: không sửa engine/bench/hợp đồng; không import torch trong tiến trình đo; chỉ được cài `sacrebleu` vào `scripts\survey\.venv` nếu thiếu; không dùng `v3test-*`/`v4test-*`; không kết luận làm/không làm; không `git add/commit/push`. Việc dài thì chạy nền và cứ 10 phút ghi một dòng tiến độ vào `results/survey/s018_progress.log`; tiến trình chết thì chạy lại phần đó (tối đa 2 lần). Dừng ở bước kiểm đầu tiên không đạt. Tin cuối: kết luận một dòng; bảng ASR; bảng dịch 6 chiều và hai đường vi↔ru; dấu câu; RAM; giấy phép; chưa kiểm.
