# Plan phiên 020: bench, TRÊN MÁY (B-019: đo cổng A2 trên engine thật, bộ dev, cờ `sentence_assembly` tắt và bật)

Mã: B-019 (v5, A2, đo cổng) · Soạn: Orchestrator, 22/11/2026 · Hợp đồng **2.7.0** · Làn B-019 (`.plans/lanes/wave74.toml`).

Chạy trên máy với gói thật. **Cần máy yên** trong khoảng 3 giờ: 4 lượt cờ bật, mỗi lượt khoảng 45 phút (phát lại theo thời gian thực). Không chạy khi có phiên khác đang sửa `engine/` hay đang đo.

## Đọc trước

- `CLAUDE.md`;
- skill `wca-implementation` (`07`, `08`);
- `.plans/v5/lock_a2_v5.md`: tham số, cổng, cách đo. Ngưỡng **đã khóa**, không đổi;
- hợp đồng 2.7.0: `run_replay`, `score_longform`, `environment_config` (`sentence_assembly`), `punct_pack`, các sự kiện `commit.sentence_committed`, `commit.punct_applied`;
- `results/bench/b015v3_report.md`, `b015v3_run_all.sh` và `b015_orders/v3_order_*.json` (mẫu chạy lần trước);
- `results/engine/e027_report.md`, mục cách bật cờ và các gói cần có;
- `results/bench/b018_report.md` (gói `punct-horizon-small-1.0.0`).

## Việc

### 0. Ghim hợp đồng 2.7.0 trong bench

- Đổi 3 test ghim phiên bản (`bench/tests/contract/test_b008_contract.py`, `test_b009_contract.py`, `test_b015_contract.py`) và dòng đầu của `bench/configs/shared_values.toml` sang 2.7.0.
- Tìm thêm chỗ ghim khác trong `bench/` rồi liệt kê.
- 2.7.0 chỉ thêm `ui_theme` vào `user_settings`, nên bench không phải đổi gì khác. Nếu thấy phải đổi thì dừng và báo.

### 1. Kiểm đường đi trước khi chạy (dừng và báo)

Xác định cách chạy `bench run` với **cờ bật** và gói `punct`, **không đổi hợp đồng, không sửa `engine/`**:
- cách bật `sentence_assembly` cho tiến trình `engine replay` do bench gọi, ví dụ biến môi trường mà E-027 đã dùng;
- cách đưa `punct-horizon-small-1.0.0` (`E:\LiveTranslate_models\packs_v5`) vào cùng bộ gói `packs_release_v4`.

Chạy thử **một clip ngắn** của bộ dev vi, cờ bật. Nhật ký phải có `sentence_committed` và `punct_applied`, và `session_start` phải cho thấy gói `punct` đã nạp.

Nếu cách duy nhất là thêm trường vào order của `run_replay` hoặc sửa engine: **dừng và báo**, kèm đề xuất.

### 2. Chạy đo

- **Số nền cờ tắt không chạy lại.** Dùng 4 lượt B-015v3 (`results/bench/b015v3_runs_*.json`): cùng dữ liệu, cùng gói, và E-027 đã chứng minh đường cờ tắt cho ra y hệt 4.0.x. Tải nền cao của B-015v3 chỉ ảnh hưởng độ trễ, mà các cổng độ trễ (G4, G5, G9) là ngưỡng tuyệt đối, chỉ đo trên lượt cờ bật.
- **Kiểm nhanh cờ tắt** (khoảng 10 phút): chạy cờ tắt **2 clip đầu** của bộ dev vi, so số đoạn chốt và chữ của từng đoạn với chính 2 clip đó trong nhật ký B-015v3. Ghi số đoạn trùng/lệch. Lệch nhiều hơn vài đoạn thì dừng và báo, vì khi đó phải chạy lại cả 4 lượt cờ tắt.
- **4 lượt cờ bật:** 4 bộ dev `v5dev-{vi,en,ru,en-l2vi}-longform-v3`, mỗi bộ 1 lượt.
- **Giữ nguyên mọi thứ như B-015v3:** cùng order, cùng chiều dịch, cùng gói `packs_release_v4`, `log_text` bật. Chỉ khác cờ và gói `punct`.
- **Tham số ghép câu:** giữ đúng giá trị đã khóa trong `recognize_speech/configs.toml` (K = 2, θ = 0,7, `Y_max` = 3000 ms, N = 60, W = 64). Ghi giá trị đọc được vào báo cáo.
- **Trước mỗi lượt:**
  - ghi tải nền CPU, 5 mẫu × 1 s. Nếu `Get-Counter` lỗi thì thử lại một lần, rồi ghi "không đọc được";
  - nếu tải nền trung bình trên 15 %, đợi 5 phút rồi đo lại. Vẫn cao thì chạy và ghi rõ.
- **Không ghim tiến trình vào lõi E.** Ghi `process_qos`/độ ưu tiên mà Windows cấp cho tiến trình engine, nếu đọc được (nợ D-7).
- **RAM:** ghi đỉnh working set và đỉnh commit của tiến trình engine ở từng lượt (lấy mẫu mỗi giây bằng PowerShell). Đây là số **một làn**. G10 (3 làn) chưa đo ở phiên này; ghi "chưa kiểm".
- **Chấm** bằng `bench longform-score` với cùng tham số như B-015v3 (±500 ms, 15 s, 30 từ, 1,5 s). Đây là F1 mức thời gian, chỉ để tham khảo.
- **Không chạy `v5test-*`.** Không đọc, không in chữ của bộ test.

### 3. Test

Chạy contract + build_pack ×3, rồi toàn bộ bench ×3. Mốc: 906 passed + 11 skipped, cộng hoặc trừ số test đổi ghim.

## Giao

`results/bench/b019_report.md`, gồm:
- cách bật cờ và nạp gói (bước 1);
- bảng 4 lượt cờ bật, đặt cạnh số B-015v3: thời lượng, tải nền, số đoạn hoặc câu chốt, F1 mức thời gian, độ trễ chốt p50/p95, tỉ lệ cắt vụn, RAM đỉnh;
- kết quả kiểm nhanh cờ tắt;
- **đường dẫn nhật ký của từng lượt**, ghi trong `results/bench/b019_runs_<bộ>_on.json`; lượt cờ tắt trỏ về tệp B-015v3, để S-025 đọc;
- mục **chưa kiểm**.

**Không kết luận đạt/trượt cổng:** F1 mức chữ, G7 và G8 do S-025 tính. Kèm khối checkpoint.

## Không làm

- Chỉ ghi `bench/**` và `results/bench/b019_*`.
- Không sửa `engine/` hay hợp đồng.
- Không chỉnh tham số ghép câu.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

- Bước 1 cần đổi hợp đồng hoặc sửa engine.
- Lượt cờ bật không có `sentence_committed`, gói `punct` không nạp được, hoặc engine crash. Lưu log, không tự sửa.
- Kiểm nhanh cờ tắt lệch xa B-015v3.
