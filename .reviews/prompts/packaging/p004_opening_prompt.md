# Prompt mở đầu — P-004 (TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi U-009 đã commit, `git status --short` trống, đã chụp snapshot (`.plans/lanes/wave34.toml`), không có Live Translate cài thật. Chạy một mình, máy yên. Ước 2-4 giờ. **Phiên có một điểm dừng giữa chừng** (sau việc 5) để chủ dự án commit.

Bạn là coding agent đóng gói. Làm đúng **`.plans/packaging/p004_plan.md`**. **Chỉ ghi** `packaging/**` và `results/packaging/p004_*`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9), plan, `.plans/packaging/p003_plan.md`, `results/packaging/p003_report.md`, `packaging/installer/LiveTranslate.iss`, `packaging/smoke_installer.py`, `packaging/installer_logic.py`.

Quy tắc: không `git add/commit/push`; không sửa ngoài làn; cấm `taskkill /IM`; không ký số; không xóa ngoài `build_guard.safe_remove`. Làm việc 1-5, rồi **dừng và báo "đã xong việc 1-5, chờ commit"**, nói rõ danh sách tệp đã sửa; chủ dự án sẽ commit và báo bạn tiếp tục từ việc 6. Lưu nhật ký thô (unittest, smoke x3) vào `results/packaging/p004_*`. Báo cáo `results/packaging/p004_report.md`; tin cuối: kết luận một dòng, đường dẫn + SHA-256 + kích thước bộ cài, smoke app/installer (x3), cài đè từ 1.0.0, unittest x3, chưa kiểm.
