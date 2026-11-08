# Prompt mở đầu — U-008 (TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`.plans/lanes/wave32.toml`). Chạy một mình. Ước 4-6 giờ.

Bạn là coding agent ui. Làm đúng **`.plans/ui/session014_plan.md`**. **Chỉ ghi** `ui/**` và `results/ui/u008_*`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9), skill `iwca-implementation`, plan, `.plans/ui/session013_plan.md` (mẫu báo cáo), và các tệp plan nêu: `ui/src/screens/pages/session/*`, `ui/src/screens/shared/SubtitleBoard.tsx`, `ui/src/logic/workflows/show_subtitles/*`, `ui/src/kit/components/Disclosure`, `ui/src/screens/pages/session/listen_keys.ts`.

Quy tắc: làm theo ba bước, mỗi bước `npm run check` xanh rồi mới sang bước sau; hợp đồng 2.0.0 không đổi; tìm nguyên nhân gốc lỗi nút Bắt đầu bằng test tái hiện **trước** khi sửa; chế độ Một chiều không đổi; không `git add/commit/push`; không nới test. **Lưu nhật ký thô** `npm run check` x3 và `npm run build` vào `results/ui/u008_*.txt` (hai phiên trước thiếu việc này). Gặp điều trong mục "Dừng và báo" thì dừng. Báo cáo `results/ui/u008_report.md`; tin cuối: kết luận một dòng, nguyên nhân nút Bắt đầu, `npm run check` x3 (dòng tổng), phép cắn, `check_scope`, chưa kiểm.
