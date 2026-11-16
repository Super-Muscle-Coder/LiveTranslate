# Prompt mở đầu — phiên 012 bench (B-012, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave46.toml snapshot`). Chạy một mình; cần mạng ở bước 2; máy yên ở bước 5. Ước 1-2 giờ.

Bạn là coding agent bench. Làm đúng **`.plans/bench/session012_plan.md`**. **Chỉ ghi** `bench/orders/asr-en-parakeet-2.0.0.json`, `results/bench/b012_*`, `results/survey/licenses/parakeet-unified-en-0.6b/**` và các thư mục ngoài kho plan nêu. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 8, 9), plan, `bench/README_dev.md`, `bench/orders/asr-en-parakeet.json`, `.plans/v4/lock_a_v4.md`.

Quy tắc: không sửa mã hay hợp đồng; giấy phép chỉ lấy từ hai nguồn plan nêu, hai nguồn khác nhau thì dừng và báo; không nạp `v3test-*`, `split = test` hay L2-ARCTIC; không `git add/commit/push`. Dừng ở bước kiểm đầu tiên không đạt. Tin cuối: kết luận một dòng; SHA-256 nguồn và gói; giấy phép; kết quả nhập; bảng thử khói; chưa kiểm.
