# E-034 báo cáo (hoàn tất sau quyết định Orchestrator 28/11; phần dừng cũ giữ lại bên dưới)

## Trạng thái
Mã F1 xong, `pre_roll_ms = 600` trong `configs.toml`. Toàn bộ `engine\tests` ×3: **3 failed, 2779 passed, 6 skipped** ở cả ba lần (39:37, 33:34, 33:27; log `e034_pytest_run1..3.log`). Theo plan "có test cũ đỏ" là điều kiện dừng; **không sửa test cũ**.

## Thiết kế
Bộ đệm vòng nằm trong `_Run` (services.py), chỉ luồng nền chạm tới: khối âm thanh và mục cổng đã tuần tự trong hàng đợi của làn nên không cần khóa mới (`accept` và `set_gate` chỉ đưa mục vào hàng dưới `order_lock`). Làn đóng cổng: `_process` cất khối nguyên (seq, stream_ms, pcm, arrival) vào deque, bỏ khối cũ nhất khi tổng mẫu > `pre_roll_ms` (0 = tắt, như cũ); không vào VAD/mô hình, không ghi đĩa. Cổng mở: `_replay_pre_roll` chạy từng khối qua `_process` theo thứ tự, trước khối mới; gốc `stream_ms` là khối đầu của bộ đệm nên không âm, không đệm số 0. Cổng đóng: xóa bộ đệm rồi `_settle` như E-016. Đóng mở liên tục: bộ đệm xóa khi nạp nên không nạp trùng. Dừng phiên: bộ đệm bị bỏ, `_flush` chỉ xả VAD.

## Test mới (`test_pre_roll.py`, 10 test, đều qua)
giới hạn vòng (khối và mẫu), `pre_roll_ms=0` như đường cũ, thứ tự + `stream_ms`, bắt đầu giữa dòng (không đệm 15 s), đóng mở liên tục, cổng null, dừng với bộ đệm đầy (không câu), không ghi đĩa, phép cắn (tắt nạp: kỳ vọng giới hạn/thứ tự sai).

## Quét (results/engine/e034_d19_preroll.json), trung vị phần từ mất
| pre_roll | vi Δ100/300/500/800/1200 | en Δ100/300/500/800/1200 |
|---|---|---|
| 0 | 0 / .154 / .375 / .308 / .462 | 0 / 0 / 0 / .087 / .167 |
| 600 | 0 / 0 / 0 / .077 / .25 | 0 / 0 / 0 / 0 / .056 |
| 800 | 0 / 0 / 0 / 0 / .375 | 0 / 0 / 0 / 0 / 0 |
| 1000 | 0 / 0 / 0 / 0 / .077 | 0 / 0 / 0 / 0 / 0 |
Chọn **600** (nhỏ nhất; Δ ≤ 600 đều ≤ 5 % ở cả hai ngôn ngữ).

## G1 (66 lần đổi; log `e034_g1_*`)
| | mất | lẫn làn | p95 đổi làn A | đỉnh commit |
|---|---|---|---|---|
| full, 0 | 0 | 0 | 16 ms | 3293,7 MB |
| full, 600 | 0 | 0 | 31 ms | 3296,4 MB |
| sim4, 0 | 0 | 0 | 31 ms | 3288,1 MB |
| sim4, 600 | 0 | 0 | 27 ms | 3291,0 MB |
RAM chênh +2,7 / +2,9 MB (vượt kỳ vọng < 1 MB; nằm trong dao động giữa hai lần chạy, chưa tách được).

## Làn cũ (e034_d19_oldlane.json)
Số từ làn A chốt sau lệnh A→B giống hệt ở mọi `pre_roll_ms` (vi Δ500: 3/0/2; Δ800: 2/3/3; en Δ800: 0/2/1/2/1). F1 không đụng làn A. UNSOLVED ghi vào checkpoint.

## Ba test cũ đỏ (test_lanes.py), cần quyết định
Cả ba ghim hành vi CŨ "làn đóng bỏ âm thanh", nay đổi có chủ ý theo hợp đồng 2.8.0:
- `test_pause_closes_the_open_sentence_through_the_vad_not_cut`: câu sau khi mở lại bắt đầu 1800 thay vì 2400 (sớm hơn lệnh đúng bộ đệm).
- `test_resume_rebases_the_origin_and_does_not_pad_the_paused_span`: 7200 thay vì 7800.
- `test_chunks_queued_before_the_gate_change_...`: VAD làn 2 nhận 600 ms bộ đệm + sau lệnh, không chỉ sau lệnh.
Với `pre_roll_ms = 0` cả ba qua (cùng đường cũ) — `test_pre_roll.py` chứng minh đường 0 giống cũ. Cách xử lý (cập nhật kỳ vọng hoặc ghim `pre_roll_ms=0` trong test) là sửa test cũ nên chờ Orchestrator.

## Chưa kiểm
Giọng thật qua micro; chỉ 3 câu vi + 5 câu en; điều kiện "≤ 2772 + test mới passed" chưa đạt do 3 test đỏ; `git status` còn `engine/tests/g1/_g1_work/` (thư mục tạm của harness G1, cần xóa).


## Decision on test_lanes.py (28/11)
Orchestrator duyệt: thay đổi hành vi có chủ ý theo làm rõ hợp đồng 28/11, không phải nới test.
**Ba test ghim `pre_roll_ms = 0`** (giữ nguyên mọi assert, thêm comment "pre-roll off: tests the gate mechanism itself (E-034, contract clarification 28/11)"):
`test_pause_closes_the_open_sentence_through_the_vad_not_cut`, `test_resume_rebases_the_origin_and_does_not_pad_the_paused_span`, `test_chunks_queued_before_the_gate_change_are_processed_by_the_old_lane_in_order`.
**Ba test đối chiếu `pre_roll_ms = 600`, kỳ vọng chính xác:**
- `test_pause_close_with_pre_roll_reopened_sentence_starts_600_ms_earlier`: câu mở lại bắt đầu 1800 (2400 - 600), kết thúc 2700; làn 1 vẫn (300, 1200).
- `test_resume_rebase_with_pre_roll_starts_600_ms_earlier_without_padding`: (7200, 8100) (resume 7500), đệm số 0 quãng tạm dừng = 0 (VAD nhận đúng 600 ms đệm + 2400 ms sau lệnh).
- `test_queued_chunks_with_pre_roll_old_lane_in_order_new_lane_gets_exactly_600_ms_first`: VAD làn cũ nhận khối 0..39 đúng thứ tự, 0 khối sau lệnh; VAD làn mới nhận khối 20..39 (đúng 600 ms đệm) rồi 40..59, không mẫu trùng.
**Ba phép cắn** (`test_bite_*_counterpart_fails_with_pre_roll_zero`): chạy lại kịch bản với 0 → quan sát (2400, 3300), (7800, 8700), VAD mới chỉ nhận 40..59; đều khác kỳ vọng của bản đối chiếu, nên bản đối chiếu sẽ đỏ. Cả sáu test qua.
Thêm: `RecordingVad`, `const_chunk` của `test_pre_roll.py` được import vào `test_lanes.py`.

## Ba lần chạy cuối (sau lần sửa cuối, kể cả checkpoint), env như cũ
| lần | log | mtime | kết quả |
|---|---|---|---|
| 1 | e034_final_run1_20261128_203758.log | 21:11:31 | 2788 passed, 6 skipped, 0 failed (33:32) |
| 2 | e034_final_run2_20261128_211132.log | 21:44:53 | 2788 passed, 6 skipped, 0 failed (33:20) |
| 3 | e034_final_run3_20261128_214454.log | 22:18:37 | 2788 passed, 6 skipped, 0 failed (33:42) |
2788 = 2772 + 10 (`test_pre_roll`) + 6 (đối chiếu/cắn). Log dở `e034_final_aborted_before_checkpoint.log` (dừng vì chưa cập nhật checkpoint) giữ lại, không xóa.

## Vì sao 6 skipped thay vì 4 (`-rs`)
Baseline 4 = 3 cũ (phần cứng/cửa sổ) + 1 test D19 opt-in. Nay thêm 2 test opt-in của E-034 cùng cổng `LT_D19_MEASURE=1`:
1. `test_capture_audio_hardware.py:25` cần micro thật (`LT_HARDWARE_TESTS=1`)
2. `test_e2e_desktop.py:83` cần `LT_DESKTOP_E2E=1` (mở cửa sổ thật)
3. `test_inspect_audio_input_hardware.py:14` cần micro thật (`LT_HARDWARE_TESTS=1`)
4. `test_d19_late_gate_real.py:108` D19 E-033 (opt-in `LT_D19_MEASURE=1`)
5. `test_d19_late_gate_real.py:181` `test_pre_roll_sweep` (mới, cùng opt-in)
6. `test_d19_late_gate_real.py:232` `test_old_lane_words_after_switch` (mới, cùng opt-in)
Cả hai test mới đã chạy thật bằng `LT_D19_MEASURE=1` (kết quả ở trên), nên không phải test chưa chạy.

## Dọn
`engine/tests/g1/_g1_work/` đã chuyển (không xóa) tới `E:\LiveTranslate_work\e034_g1_work\`; `git status` không còn nó.
