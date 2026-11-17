# Plan phiên 032 — engine (D-1: hiệu chuẩn `assess_machine` xếp máy chuẩn vào `below_minimum`)

Mã: D-1 (v4, nhóm D) · Soạn: Orchestrator, 17/11/2026 · Bản 1.0 · Hợp đồng **2.3.0** (không đổi) · Làn D-1 (`.plans/lanes/wave52.toml`), song song D-2 (bench) · Ước 3-4 giờ · Trên máy (Windows); bước đo cần máy yên (chủ dự án không thử tay lúc này).
**Điều kiện mở:** `git status --short` trống; snapshot wave52. `LT_PACKS_DIR=E:\LiveTranslate_models\packs`, `LT_MODELS_DIR=E:\LiveTranslate_models`. Đọc trước: `CLAUDE.md`, skill `wca-implementation` (`SKILL.md`, `04`, `07`, `08`), mô tả `assess_machine` và luật đo lại `below_minimum` (1.3.0) trong `.contracts/data_schema.yaml`, Bảng 7.2 và mục 2.2 của `.docs/LiveTranslate_02_KyThuat.md`, `engine/workflows/assess_machine/` (mọi tệp, khối checkpoint), `engine/workflows/translate_live/` phần `run_calibration` (chỉ đọc), `engine/cross_cutting/process_qos.py` (chỉ đọc), `.reviews/audits/engine/audit_engine_e023.md` (mục "Việc D mới").

## Nguồn gốc
E-023 phát hiện: trên máy chuẩn i5-12450HX (32 GB), hai test e2e lỗi vì hiệu chuẩn trả `below_minimum` với `asr_rtf` khoảng 1,0-1,2 và mất khoảng 2 phút; lỗi có cả ở mốc trước E-023. Trong khi đó số đo thật (B-011, B-013) cho RTF giải mã khoảng 0,13-0,15 và chốt câu p95 dưới 1,5 s trên cùng máy. Máy người dùng bị xếp nhầm sẽ tắt chữ tạm (`tiers.below_minimum.partials_enabled = false`). Phải sửa trước khi đóng gói 4.0.0.

## Phạm vi ghi
`engine/workflows/assess_machine/**`, `engine/tests/assess_machine/**`, `engine/tests/e2e/test_e2e_calibration.py`, `results/engine/d1_*`. Không gì khác. Nếu nguyên nhân nằm ở `translate_live` (`run_calibration`), `recognize_speech` hay Main: **dừng sửa**, ghi "Cần từ làn khác" kèm bằng chứng.

## Việc
1. **Tái hiện.** Chạy `test_e2e_calibration` riêng, máy yên; ghi hồ sơ trả về (mọi trường) và thời gian. Ghi CPU nền 60 s trước.
2. **Truy nguyên** (đo, không đoán). Tách thời gian của một lần hiệu chuẩn theo khâu: nạp mô hình, VAD, giải mã câu chốt, giải mã chữ tạm, dịch. Xác định `asr_rtf` được tính từ những gì (mã nguồn, dòng): chỉ giải mã câu chốt, hay gồm cả các lần giải mã lại cho chữ tạm, thời gian nạp mô hình, chờ thời gian thực của tệp WAV. So với cách tính RTF của bench (`score_run`). Kiểm số luồng thật mà hiệu chuẩn dùng (`calibration_tier = minimum` → `asr_threads`), QoS tiến trình, và tệp hiệu chuẩn nào (`engine/calibration/cal_en.wav`, `cal_vi.wav`: độ dài, tần số) với gói nào (Parakeet v2 cho en).
3. **Kết luận nguyên nhân** bằng một bảng: giả thuyết → bằng chứng → đúng/sai. Nếu `asr_rtf` đang đo sai đại lượng so với ý nghĩa ghi trong configs ("nhận dạng phải nhanh hơn thời gian thực để theo kịp"), sửa **cách tính** trong `assess_machine` cho đúng ý nghĩa đó, không đổi ngưỡng `rtf_*_max`, `finalize_*`, `translate_*` (điều cấm 11). Nếu đo đúng mà máy thật sự chậm ở hiệu chuẩn, không sửa; báo.
4. **Test.** Test đơn vị cho cách tính mới (khung giả thời gian; đại lượng lẫn vào phải không còn làm tăng RTF); phép cắn: khôi phục cách tính cũ → test mới đỏ. `test_e2e_calibration` trên máy yên phải ra mức `recommended` hoặc `minimum` và lần thứ hai dùng lại hồ sơ; nếu test e2e có giả định sai (không phải mã), sửa test có giải thích trong báo cáo.
5. **Kiểm.** `engine\tests\assess_machine` và `engine\tests\contract` ×3; `engine\tests\e2e\test_e2e_calibration.py` và `test_e2e_web.py` một lần, máy yên.

## Giao
`results/engine/d1_report.md`: kết luận một dòng; bảng tách thời gian; bảng giả thuyết; thay đổi mã (nếu có) và lý do; hồ sơ trước/sau; test, phép cắn, e2e; **chưa kiểm** (máy tối thiểu thật). Khối checkpoint ở `assess_machine/services.py`.

## Không làm
Không đổi ngưỡng, không đổi hợp đồng, không sửa ngoài phạm vi ghi, không `pip install`, không `git add/commit/push`, không giết tiến trình theo tên. Không đọc/sửa `bench/` (làn D-2).

## Dừng và báo khi
Nguyên nhân ngoài `assess_machine`; cần đổi ngưỡng hay hợp đồng; không tái hiện được trên máy yên (báo số đo, đó cũng là kết quả).
