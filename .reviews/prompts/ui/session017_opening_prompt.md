# Prompt mở đầu — U-011 (TRÊN MÁY, song song với E-018)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal), sau khi `git status --short` trống và đã chụp snapshot (`.plans/lanes/wave36.toml`). Chạy song song với phiên E-018 (engine). Ước 20-40 phút.

Bạn là coding agent ui. Làm đúng **`.plans/ui/session017_plan.md`**. **Chỉ ghi** `ui/**` và `results/ui/u011_*`; thực tế chỉ ba tệp test ghim phiên bản. Đọc trước: `CLAUDE.md` (4, 5, 6), `.plans/lanes.md` mục 2, plan, và phần changelog đầu `.contracts/api_contract.yaml`, `.contracts/data_schema.yaml` (mục v2.1.0).

Quy tắc: không sửa hợp đồng; không nới test; không đọc hay sửa gì của phiên E-018 (engine); không `git add/commit/push`. Báo "xong" chỉ khi đã tự chạy `npm run check` x3 và dán dòng tổng thật; không có bằng chứng thì ghi "chưa kiểm". Nếu có test đỏ ngoài bảy test đã nêu, hoặc nơi khác ghim `2.0.0`, dừng và báo.
