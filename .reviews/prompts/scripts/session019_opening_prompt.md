# Prompt mở đầu — phiên 019 scripts (S-019, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave47.toml snapshot`). Chạy một mình. Ước 1-2 giờ.

Bạn là coding agent khảo sát. Làm đúng **`.plans/scripts/session019_plan.md`**. **Chỉ ghi** `scripts/l2arctic_t7/**`, `results/survey/s019_*` và hai thư mục bộ dữ liệu ngoài kho mà plan nêu.

**Đây là bộ kiểm tra dùng một lần: tuyệt đối không in, không trích, không dán chữ của `transcript/`, `annotation/`, `textgrid/`** (kể cả một từ, kể cả khi gỡ lỗi). Mọi kiểm tra chữ chỉ in số đếm. Test dùng chữ giả.

Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9), plan, `.plans/v4/lock_a_v4.md`, `.plans/v4/test_set_l2arctic.md`, kiểu `dataset_manifest`/`dataset_clip` trong hợp đồng, `bench/workflows/validate_dataset/configs.toml`. Quy tắc: không sửa thư mục nguồn, không chạy `bench run`, không cài gì, không `git add/commit/push`. Dừng ở bước kiểm đầu tiên không đạt. Tin cuối: kết luận một dòng; bảng số đoạn và thời lượng; kết quả validate; băm; test và phép cắn; chưa kiểm; xác nhận không in chữ.
