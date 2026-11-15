# Prompt mở đầu — P-005 (TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi B-010 đã audit và commit, `git status --short` trống, đã chụp snapshot (`.plans/lanes/wave42.toml`), không có Live Translate cài thật. Chạy một mình, máy yên. Ước 2-4 giờ. **Phiên có một điểm dừng giữa chừng** (sau việc 2) để chủ dự án commit.

Bạn là coding agent đóng gói. Làm đúng **`.plans/packaging/p005_plan.md`**. **Chỉ ghi** `packaging/**`, `results/packaging/p005_*` và dòng `app_version` của `engine/configs/engine.toml`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9), plan, `.plans/packaging/p004_plan.md`, `results/packaging/p004_report.md`, `results/bench/b010_report.md`.

Quy tắc: không `git add/commit/push`; không sửa ngoài làn; cấm `taskkill /IM`; không ký số; không xóa ngoài `build_guard.safe_remove`. Làm việc 1-2, rồi **dừng và báo "đã xong việc 1-2, chờ commit"**, nói rõ danh sách tệp đã sửa; chủ dự án sẽ commit và báo bạn tiếp tục từ việc 4. Lưu nhật ký thô (unittest, smoke x3) vào `results/packaging/p005_*`. Báo cáo `results/packaging/p005_report.md`; tin cuối: kết luận một dòng, đường dẫn + SHA-256 + kích thước bộ cài, smoke app/installer (x3), cài đè từ 2.0.0, kiểm bộ thuật ngữ, unittest x3, chưa kiểm.
