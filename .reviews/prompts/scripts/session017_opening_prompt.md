# Prompt mở đầu — phiên 017 scripts (S-017, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave43.toml snapshot`). Chạy một mình. Cần mạng để tải mô hình; phần đo thời gian cần máy yên (đóng Edge, cắm điện). Ước 4-6 giờ.

Bạn là coding agent khảo sát. Làm đúng **`.plans/scripts/session017_plan.md`**. **Chỉ ghi** `scripts/asr_survey/**`, `results/survey/s017_*` và các thư mục mô hình mới dưới `E:\LiveTranslate_models\`. Đọc trước: `CLAUDE.md` (4, 5, 6, 9), plan, `.plans/v4_scope.md` (mục 2-3), `.plans/v4/research/asr_ru_survey_v4.md` (phần tiếng Anh), `scripts/survey/README_s002.md`, `scripts/survey/bench_asr.py`, `engine/workflows/recognize_speech/configs.toml`.

Quy tắc: dùng venv `scripts\survey`, không `pip install`; không sửa ngoài làn; không `git add/commit/push`; không nạp `v3test-*` hay phần `test`; tên tệp phát hành sai thì dừng và báo, không đoán. Không xếp hạng, không kết luận: Orchestrator làm việc đó. Tin cuối: kết luận một dòng; bảng tóm tắt (mô hình × WER, CER, decode p95, độ trễ chốt câu ước p95, tỉ lệ đoạn < 1 s, đỉnh RAM); ma trận ngưỡng im lặng; hotwords; nhận nhầm ngôn ngữ của E2; giấy phép ghi lại; test x3; phép cắn; chưa kiểm.
