# Prompt mở đầu — phiên 020 ui (U-014, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave53.toml snapshot`). Chạy một mình. Ước 3-5 giờ.

Bạn là coding agent ui. Làm đúng **`.plans/ui/session020_plan.md`**. **Chỉ ghi** `ui/**` và `results/ui/u014_*`. Đọc skill `iwca-implementation` trước khi viết mã.

Thiết kế ở mục "Thiết kế đã chốt" do chủ dự án duyệt: làm đúng, không tự đổi; chỗ nào không làm được thì dừng và báo. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9), plan, `ui/src/screens/pages/session/`, `ui/src/screens/layouts/main_layout/`, `ui/docs/i1_decomposition.md`.

Quy tắc: trạng thái thu gọn lấy từ `session_state` của engine, không `localStorage`; ngôn ngữ là dữ liệu, không ghi cứng; không sửa test cũ để qua; không `npm install`; không `git add/commit/push`; không dùng `git worktree`. Việc dài thì chạy nền và cứ 10 phút ghi một dòng tiến độ. Dừng ở bước kiểm đầu tiên không đạt. Tin cuối theo mục "Giao" của plan, có "chưa kiểm".
