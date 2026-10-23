# Khung sườn v2 — Prompt mở đầu phiên (có hỗ trợ chạy song song)

> Vị trí: `.reviews/prompts/<layer>/session<NNN>_opening_prompt.md`. Bản 2 (23/10/2026). Hai phiên song song dùng **hai prompt**, mỗi cửa sổ Windows Terminal dán một.

# Prompt mở đầu — phiên <NNN>, <layer> (<mã>: <tên>)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ, không phải phiên đám mây**). Phiên này chạy **song song** với phiên <mã kia> (<tên>): hai phiên ghi hai nhóm đường dẫn khác nhau.

## 1. Vai trò và bối cảnh
## 2. Mục tiêu phiên
> Việc nào của plan; "chỉ ghi trong: <allow>".
## 3. Việc đọc đầu tiên
> Thứ tự đọc; có `.plans/lanes.md` mục 2 và `.plans/ownership.md` mục 2-3.
## 4. Không hỏi người vận hành — mọi thứ đã có trong plan
## 5. Các điểm dễ sai
## 6. Điều không làm
> Gồm: không đọc/sửa thư mục của làn kia; không ghi ngoài `allow`; pytest chỉ trên thư mục test của làn mình; không `pip` nếu không là chủ `requirements`; không dọn dẹp cả kho; không `git add/commit/push`; **không tự đẩy mã lên nhánh khác hay mở cloud**: mọi thay đổi phải nằm trong cây làm việc cục bộ để người vận hành chạy `check_scope.py`.
## 7. Ghi chú bàn giao
## 8. Báo cáo cuối phiên
> Theo mục "Báo cáo" của plan, kèm danh sách tệp và mục "Cần từ làn khác".
