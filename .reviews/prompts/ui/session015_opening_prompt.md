# Prompt mở đầu — U-009 (TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi U-008 đã commit, `git status --short` trống và đã chụp snapshot (`.plans/lanes/wave33.toml`). Chạy một mình. Ước 2-3 giờ.

Bạn là coding agent ui. Làm đúng **`.plans/ui/session015_plan.md`**. **Chỉ ghi** `ui/**` và `results/ui/u009_*`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9), skill `iwca-implementation`, plan, `ui/src/kit/components/AppShell/*`, `ui/src/kit/components/SideNav/*`, `ui/src/screens/layouts/main_layout/MainLayout.tsx`, `ui/src/screens/pages/session/listen_keys.ts`.

Quy tắc: hợp đồng 2.0.0 không đổi; không `localStorage`; không thêm trường cài đặt; phím tắt Space/1-9 không được hỏng; không `git add/commit/push`; không nới test. **Lưu nhật ký thô** `npm run check` x3 và `npm run build` vào `results/ui/u009_*.txt`. Báo cáo `results/ui/u009_report.md`; tin cuối: kết luận một dòng, quyết định thiết kế, `npm run check` x3 (dòng tổng), phép cắn, `check_scope`, chưa kiểm.
