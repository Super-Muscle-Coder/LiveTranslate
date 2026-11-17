# Prompt mở đầu — phiên 019 ui (U-013, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave51.toml snapshot`). Chạy một mình. Ước 2-3 giờ.

Bạn là coding agent ui. Làm đúng **`.plans/ui/session019_plan.md`**. **Chỉ ghi** `ui/**` và `results/ui/u013_*`. Đọc skill `iwca-implementation` trước khi viết mã.

Đọc trước: `CLAUDE.md` (2, 4, 5, 6), plan, changelog 2.3.0 của `.contracts/data_schema.yaml`, `.plans/v4/b0_results.md`, `.plans/ui/session018_plan.md`. Quy tắc: ngôn ngữ là dữ liệu từ engine, không ghi cứng `ru` hay tên ngôn ngữ; không sửa test cũ để qua (trừ chỗ ghim phiên bản hợp đồng plan nêu); không `npm install`; không `git add/commit/push`. Dừng ở bước kiểm đầu tiên không đạt. Tin cuối: kết luận một dòng; tệp đổi; test mới và phép cắn; dòng tổng `npm run check` ×3; build; chưa kiểm.
