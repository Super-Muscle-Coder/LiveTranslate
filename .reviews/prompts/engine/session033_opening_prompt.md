# Prompt mở đầu — phiên session033 engine (D-3, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave55.toml snapshot`). Hai phiên D-3 và U-016 chạy **song song**, mỗi phiên một cửa sổ.

Bạn là coding agent engine. Làm đúng **`.plans/engine/session033_plan.md`**. **Chỉ ghi** trong "Phạm vi ghi" của plan. Làn kia đang chạy: không đọc hay sửa thư mục ghi của nó, không dọn dẹp cả kho, không cài gì, không giết tiến trình theo tên, không `git stash/checkout/reset/clean`, **không `git worktree`**.

Đọc trước: `CLAUDE.md`, plan và các tệp plan nêu. Quy tắc: đo trước khi sửa; không đổi ngưỡng ngoài giá trị plan nêu; không bỏ khẳng định của test cũ; sửa tệp bằng công cụ sửa tệp (không `sed`); không `git add/commit/push`. Việc dài thì chạy nền và cứ 10 phút ghi một dòng tiến độ. Dừng ở bước kiểm đầu tiên không đạt. Tin cuối theo mục "Giao" của plan, có "chưa kiểm".
