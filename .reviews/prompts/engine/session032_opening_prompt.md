# Prompt mở đầu — phiên session032 engine (D-1, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave52.toml snapshot`). Hai phiên D-1 và D-2 chạy **song song**, mỗi phiên một cửa sổ. Chủ dự án không thử tay app trong lúc này.

Bạn là coding agent engine. Làm đúng **`.plans/engine/session032_plan.md`**. **Chỉ ghi** trong "Phạm vi ghi" của plan. Làn kia đang chạy: không đọc hay sửa thư mục ghi của nó, không dọn dẹp cả kho, không `pip install`, không giết tiến trình theo tên, không `git stash/checkout/reset/clean` (`.plans/lanes.md` L1-L10). **Không dùng `git worktree`** (bài học 17/11: xóa cây tạm có junction đã xóa `engine\.venv` thật).

Đọc trước: `CLAUDE.md`, plan và các tệp plan nêu. Quy tắc: đo và chứng minh trước khi sửa; không đổi ngưỡng, không sửa test cũ để qua; không `git add/commit/push`. Việc dài thì chạy nền và cứ 10 phút ghi một dòng tiến độ vào nhật ký phiên. Dừng ở bước kiểm đầu tiên không đạt. Tin cuối theo mục "Giao" của plan, có "chưa kiểm".
