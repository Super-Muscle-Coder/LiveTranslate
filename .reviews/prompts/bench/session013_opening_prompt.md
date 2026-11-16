# Prompt mở đầu — phiên 013 bench (B-013 = đo cuối S5-A, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave48.toml snapshot`). Chạy một mình, **máy yên, cắm điện, tắt chế độ ngủ**. Ước 3-4 giờ.

Bạn là coding agent bench. Làm đúng **`.plans/bench/session013_plan.md`**. **Chỉ ghi** `results/bench/b013_*` và các thư mục ngoài kho plan nêu.

Đây là **đo cuối trên bộ kiểm tra dùng một lần** (L2-ARCTIC, t7): không in, không trích chữ tham chiếu hay chữ nhận dạng/bản dịch của t7; chỉ số và số đếm. Bạn không kết luận đạt/trượt.

**Theo dõi bắt buộc:** chạy mỗi `bench run` ở nền, ghi PID; cứ **10 phút** kiểm tra một lần và ghi một dòng vào `results/bench/b013_progress.log` (giờ, nhãn, PID sống/chết, số lần lặp xong, dòng cuối nhật ký, ổ trống). Chết hoặc 30 phút không có dòng mới → dừng đúng PID đó, dời lần lặp dở sang `out_b013_failed`, chạy lại lần lặp đó; tối đa 2 lần mỗi nhãn, quá thì dừng và báo.

Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 8, 11), plan, `.plans/v4/lock_a_v4.md`, `bench/README_dev.md`, `results/bench/b011_report.md`. Quy tắc: không sửa mã/cấu hình/gói/dữ liệu; không chạy thêm cấu hình; không giết tiến trình theo tên; không `git add/commit/push`. Tin cuối: kết luận một dòng; bảng số theo cấu hình × đơn; WER theo người nói; số trùng D-vi; sự cố và lần chạy lại; chưa kiểm.
