# Prompt mở đầu — phiên 021 ui (U-015, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave54.toml snapshot`). Chạy một mình; micro thật cắm sẵn; máy yên khi đo khung hình. Ước 4-6 giờ.

Bạn là coding agent ui. Làm đúng **`.plans/ui/session021_plan.md`**. **Chỉ ghi** `ui/**` và `results/ui/u015_*`. Đọc skill `iwca-implementation` trước khi viết mã.

Mục "Thiết kế đã chốt" (A-H) do chủ dự án duyệt: làm đúng, không tự đổi; thời lượng chỉ được chỉnh ±20 % và phải ghi lý do. Bằng chứng thị giác ở việc 5 (ảnh, đoạn quay, đo khung hình bằng Playwright với Edge cài sẵn, chạy từ `bench\.venv`) là **bắt buộc**: không có thì không báo xong.

Quy tắc: không `npm install`, không `playwright install`; không `localStorage`; ngôn ngữ là dữ liệu; không sửa test cũ để qua (chỉ sửa/gỡ test bị đổi bởi B, C và ghi bảng lý do); không `git add/commit/push`; không `git worktree`. Việc dài thì chạy nền và cứ 10 phút ghi một dòng tiến độ. Dừng ở bước kiểm đầu tiên không đạt. Tin cuối theo mục "Giao" của plan, có "chưa kiểm".
