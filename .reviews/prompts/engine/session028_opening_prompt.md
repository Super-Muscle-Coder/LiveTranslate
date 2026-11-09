# Prompt mở đầu — E-018 (TRÊN MÁY, song song với U-011)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal), sau khi `git status --short` trống và đã chụp snapshot (`.plans/lanes/wave36.toml`). Đặt `LT_PACKS_DIR=E:\LiveTranslate_models\packs` và `LT_MODELS_DIR=E:\LiveTranslate_models` trước khi chạy test. Ước 3-5 giờ.

Bạn là coding agent engine. Làm đúng **`.plans/engine/session028_plan.md`**. **Chỉ ghi** `engine/**` và `results/engine/e018_*`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9), skill `wca-implementation` (`SKILL.md`, `07`, `08`), `.plans/lanes.md` mục 2, plan, mục v2.1.0 ở đầu hai tệp hợp đồng và chú thích "Dịch văn bản" trong `data_schema.yaml`, `engine/main.py` (lệnh `replay`, `replay-web`, `import-pack`), `engine/workflows/translate_live/`, `engine/workflows/translate_text/`.

Quy tắc: hợp đồng 2.1.0 là nguồn sự thật, bạn không sửa nó; không thêm trường, mã lỗi hay thư viện; không nới test (chỉ thêm/đổi tập kỳ vọng đúng với hợp đồng mới, kèm lý do); không đọc hay sửa gì của phiên U-011 (ui); không `git add/commit/push`. **Việc 0 là chạy baseline pytest trước khi sửa mã.** Báo "xong" chỉ khi đã tự chạy lệnh kiểm trong plan và dán kết quả thật; không có bằng chứng thì ghi "chưa kiểm". Gặp điều kiện "Dừng và báo" thì dừng.
