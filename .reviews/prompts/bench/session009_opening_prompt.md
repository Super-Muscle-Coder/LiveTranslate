# Prompt mở đầu — B-009 (TRÊN MÁY, song song với U-012)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi hợp đồng 2.2.0 đã commit, `git status --short` trống và đã chụp snapshot (`.plans/lanes/wave38.toml`). Đặt `LT_MODELS_DIR=E:\LiveTranslate_models`, `LT_COMET_DIR=E:\LiveTranslate_models\comet`, `LT_PACK_ARCHIVES_DIR=E:\LiveTranslate_models\packs` (bench dùng `LT_PACK_ARCHIVES_DIR`, **không** đặt `LT_PACKS_DIR`). Ước 4-5 giờ. Khi chạy toàn bộ test hoặc e2e (COMET nặng CPU): máy yên.

Bạn là coding agent bench. Làm đúng **`.plans/bench/session009_plan.md`**. **Chỉ ghi** `bench/**` và `results/bench/b009_*`. Đọc trước những gì plan liệt kê, nhất là `bench/workflows/score_run/` làm mẫu chấm điểm và hợp đồng 2.2.0 (`score_text_eval`).

Quy tắc: hợp đồng 2.2.0 là nguồn sự thật, bạn không sửa nó; không thêm trường, mã lỗi hay thư viện; không gọi mạng; không đọc hay sửa `ui/` (phiên U-012 song song); không nới test; không `git add/commit/push`. **Việc 0 là baseline pytest trước khi sửa.** Báo "xong" chỉ khi đã tự chạy lệnh kiểm và dán kết quả thật; không có bằng chứng thì ghi "chưa kiểm". Gặp điều kiện "Dừng và báo" thì dừng.
