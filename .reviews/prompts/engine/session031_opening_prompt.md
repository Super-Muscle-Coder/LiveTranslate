# Prompt mở đầu — phiên session031 engine (E-023, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave50.toml snapshot`). Hai phiên E-023 và B-014 chạy **song song**, mỗi phiên một cửa sổ.

Bạn là coding agent engine. Làm đúng **`.plans/engine/session031_plan.md`**. **Chỉ ghi** trong "Phạm vi ghi" của plan; mọi thứ khác chỉ đọc. Làn kia đang chạy song song: không đọc hay sửa thư mục ghi của nó, không chạy lệnh dọn dẹp cả kho, không `pip install`, không giết tiến trình theo tên (`.plans/lanes.md` L1-L10).

Đọc trước: `CLAUDE.md`, plan, changelog 2.3.0 của `.contracts/data_schema.yaml`, `.plans/v4/b0_results.md`. Quy tắc: dựa hợp đồng viết mã; không sửa test cũ để qua; không `git add/commit/push`. Việc dài thì chạy nền và cứ 10 phút ghi một dòng tiến độ vào nhật ký của phiên. Dừng ở bước kiểm đầu tiên không đạt. Tin cuối theo mục "Giao" của plan, có "chưa kiểm".
