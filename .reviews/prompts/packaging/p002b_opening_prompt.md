# Prompt mở đầu — P-002b (sửa C1, C2 của audit P-002)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate` (máy cục bộ). Có thể dán tiếp vào phiên P-002 cũ nếu còn mở. **Không chụp snapshot mới**: dùng snapshot đợt 16 đã có, làn `P-002`.

Bạn là coding agent đóng gói của Live Translate. Làm Việc 1-3 của `.plans/packaging/p002b_plan.md` (đọc toàn bộ trước). Chỉ ghi trong `packaging/**` và `results/packaging/p002_*`. `engine/**`, `ui/**` chỉ đọc (làn E-009g còn đang sửa engine). Mọi luật, điều cấm, điểm dễ sai của prompt P-002 (`.reviews/prompts/packaging/p002_opening_prompt.md`) vẫn áp dụng, đặc biệt: **không bao giờ** cài/gỡ thử với `data_root` mặc định thật của máy này; mọi xóa qua hàm xóa an toàn; không giết tiến trình theo tên; không `git add/commit/push`. Không hỏi; dừng và báo chỉ ở mục "Dừng và báo" của plan. Cuối phiên chạy và dán:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave16.toml check
```
