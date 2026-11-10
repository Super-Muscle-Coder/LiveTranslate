# Prompt mở đầu — B-008 (TRÊN MÁY, song song với E-019)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`.plans/lanes/wave37.toml`). Đặt `LT_PACKS_DIR=E:\LiveTranslate_models\packs`, `LT_MODELS_DIR=E:\LiveTranslate_models`. Ước 3-4 giờ. Khi chạy toàn bộ test hoặc e2e: máy yên.

Bạn là coding agent bench. Làm đúng **`.plans/bench/session008_plan.md`**. **Chỉ ghi** `bench/**` và `results/bench/b008_*`. Đọc trước những gì plan liệt kê, nhất là `bench/workflows/run_replay/` làm mẫu và hợp đồng 2.1.0 (`run_text_eval`).

Quy tắc: hợp đồng 2.1.0 là nguồn sự thật, bạn không sửa nó; không thêm trường, mã lỗi hay thư viện; không gọi mạng; không chấm điểm (phiên sau); không nới test; không đọc hay sửa `engine/` (phiên E-019 song song); không `git add/commit/push`. **Việc 0 là baseline pytest trước khi sửa.** Báo "xong" chỉ khi đã tự chạy lệnh kiểm và dán kết quả thật; không có bằng chứng thì ghi "chưa kiểm". Gặp điều kiện "Dừng và báo" thì dừng.
