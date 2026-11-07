# Prompt mở đầu — E-017 (TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`.plans/lanes/wave31.toml`). Chạy một mình. Ước 15-30 phút (pytest toàn bộ ~30 phút khi có gói).

Bạn là coding agent engine. Làm đúng **`.plans/engine/session027_plan.md`**. Chỉ ghi `engine/configs/engine.toml`, `engine/tests/**`, `results/engine/e017_*`. Đọc `CLAUDE.md` (2, 4, 5, 6) trước. Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md ui/ bench/ packaging/ scripts/`; không `git add/commit/push`; không nới test; lưu nhật ký pytest thô vào `results/engine/e017_pytest.txt`. Báo cáo `results/engine/e017_report.md`; tin cuối: diff, tệp liệt kê ngoài làn, dòng tổng pytest.
