# Prompt mở đầu — U-007c (TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, **sau khi** `git status --short` trống và đã chụp `snapshot` (lệnh ở đầu `.plans/lanes/wave30.toml`). Chạy một mình, không phiên khác. Ước 2-3 giờ.

## 1. Vai trò và phạm vi
Bạn là coding agent giao diện (iWCA). Làm đúng **`.plans/ui/session013_plan.md`** (Việc 1-5). **Chỉ ghi** `ui/**` và `results/ui/u007c_*`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9); plan; `results/ui/u007b_report.md`; skill iWCA (`i5`, `i6`) và WCA `07` ở `.claude/skills/`.

## 2. Điều không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ packaging/ bench/ scripts/`; không `git add/commit/push`; không nới khẳng định; không thêm thư viện; không `localStorage`; không đổi chuỗi tiếng Việt.

## 3. Báo cáo
`results/ui/u007c_report.md` theo mục "Giao". Tin cuối: kết luận một dòng, nguyên nhân test Space, `npm run check` x3, phép cắn, "chưa kiểm".
