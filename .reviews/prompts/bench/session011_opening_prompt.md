# Prompt mở đầu — phiên 011 bench (B-011, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống, đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave44.toml snapshot`) và đã dựng cây tạm `E:\LiveTranslate_work\wt_b011` (plan, mục "Cây tạm"). Chạy một mình, máy yên. Ước 2-3 giờ.

Bạn là coding agent bench. Làm đúng **`.plans/bench/session011_plan.md`**. **Chỉ ghi** `results/bench/b011_*` và các thư mục ngoài kho plan nêu (cây tạm, `E:\LiveTranslate_work\out_b011\`, `E:\LiveTranslate_work\engine_data_b011_*`). Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 8, 9), plan, `bench/README_dev.md`, `results/survey/s017_report.md`.

Quy tắc: không sửa mã, hợp đồng hay cấu hình cây chính; chỉ một dòng `vad_min_silence_ms` ở cây tạm; không nạp `v3test-*` hay `split = test`; không `git add/commit/push`; không tải gì. Đo chỉ bằng CPU, ghi máy và CPU nền. Dừng ở bước kiểm đầu tiên không đạt. Không xếp hạng, không kết luận ngưỡng. Tin cuối: kết luận một dòng; bảng ba cấu hình; bảng đối chiếu S-017; test và phép cắn; chưa kiểm.
