# Plan phiên 026 — engine, TRÊN MÁY (E-016: sửa mất câu khi đóng cổng sát cuối tiếng nói, rồi chạy lại G1)

Soạn: Orchestrator, 06/11/2026 · Bản 1.0 · Hợp đồng 2.0.0 · Làn E-016 (`.plans/lanes/wave29.toml`) · Ước 3-5 giờ. **Trên máy** (cần VAD và mô hình nhận dạng thật). **Điều kiện mở:** `git status --short` trống; chụp `snapshot` (lệnh trong tệp làn).
Nguồn: `results/engine/g1_report.md` + `g1.jsonl` (G1 KHÔNG ĐẠT: 3 câu mất ở nhóm đổi sát 0-100 ms, tái hiện y hệt ở `full` và `sim4`); `audit_engine_session025.md`; mã `engine/workflows/recognize_speech/services.py` (`_Run._on_gate`, `_settle`, `_process`).

## Sự kiện
Cả 3 câu mất đều là câu cuối của lượt en (làn 2) khi lệnh đổi làn đến ≤ ~50 ms sau cuối tiếng nói. `final_emitted` không có câu đó: engine không bao giờ chốt (không phải mất ở đường phát). Hợp đồng: làn tạm dừng PHẢI chốt nốt câu dở. Ở nhóm ≥ 100 ms im lặng thì không mất (44 lần đổi, 0 mất).

## Giả thuyết cần kiểm (của Orchestrator, chưa chứng minh)
`_settle` chỉ cấp im lặng nội bộ khi `self._open is not None or self._vad.is_speech()`. Sau khi người nói dứt tiếng nhưng trước khi VAD hết `vad_min_silence_ms`, có thể `is_speech()` đã trả False trong khi đoạn nói vẫn nằm chờ trong VAD (chưa vào `pop_completed`) và `_open` còn None; khi đó vòng không chạy, `self._vad = self._new_vad()` bỏ đoạn đó: câu mất. Cửa sổ mất dự kiến khoảng 0 tới ~100 ms sau cuối tiếng nói, đúng với nhóm hỏng và không hỏng. Nếu giả thuyết sai thì tìm nguyên nhân thật; đừng sửa theo giả thuyết nếu số đo không ủng hộ.

## Việc
1. **Tái hiện ở mức nhỏ, xác định:** `engine/tests/recognize_speech/` (hoặc công cụ trong `engine/tests/g1/`), VAD và nhận dạng THẬT (mô hình ở `LT_MODELS_DIR`): đưa một câu thật vào một lần chạy, rồi d ms im lặng (d = 0, 10, 20, ..., 300 ms), rồi `set_gate(False)` (qua đúng đường `_Gate`). Ghi với mỗi d: câu có được chốt không, và chốt bởi đường nào. Xác định cửa sổ mất [d1, d2] và nguyên nhân (trạng thái VAD lúc đó). Dùng nhiều câu (≥ 5 tệp en và ≥ 3 tệp vi).
2. **Sửa** trong `engine/workflows/recognize_speech/**` sao cho: đoạn nói dở ở mọi d đều được chốt đúng một lần trước khi làn tạm dừng, không nhân đôi câu, không rơi khối, không mở đoạn mới, giữ `pause_settle_silence_ms` làm hạn trên. Không đổi hợp đồng, Config có tên cho mọi hằng mới.
3. **Test khóa:** quét d như mục 1 bằng VAD thật (đánh dấu test cần mô hình thật, bỏ qua khi thiếu `LT_MODELS_DIR` như các test thật khác) **và** một test bằng bộ giả mô phỏng đúng trạng thái VAD "đang chờ im lặng, `is_speech()` đã False, đoạn chưa hoàn tất", để chạy được ở mọi nơi. Phép cắn: đưa lỗi về lại → cả hai đỏ.
4. **Chạy lại G1 đầy đủ** bằng harness `engine/tests/g1/g1_lanes_http.py` (thêm tham số `--out` hoặc tương đương để ghi `results/engine/e016_g1_rerun.jsonl`; **không ghi đè `g1.jsonl`**): `full` rồi `sim4`, các tiêu chí như `session025_plan.md`, **với tiêu chí chuyển làn lấy chỉ số (a) p95 client gửi → 200 ≤ 300 ms làm số chặn** (chỉ số (b) `lane_switched.value_ms` luôn 0 ms vì `set_lane_gate` trả ngay; giữ làm thông tin) và nhóm im lặng 0-100 ms thêm lần lặp (≥ 44 lần đổi trong nhóm này để tăng sức phân biệt). Tiêu chí mất câu: nhóm ≥ 300 ms: 0; nhóm 0-300 ms: ≤ 1 trên toàn nhóm.
5. **"Lẫn làn" = 3** ở G1: kiểm xem có trùng đúng ba câu mất không (đếm theo băm/chỉ số lượt, không ghi chữ ra đĩa). Giải thích bằng số liệu. Nếu không trùng thì đó là lỗi riêng: báo, đừng bỏ qua.
6. **pytest toàn bộ ×3** trên Windows với gói thật, tuần tự, máy yên (mục tiêu 0 đỏ, 3 skip như E-015) sau khi sửa.

## Giao
`results/engine/e016_report.md`: kết luận một dòng; cửa sổ mất trước/sau (bảng d → chốt/không); nguyên nhân (giả thuyết đúng hay sai, bằng chứng); mô tả sửa; kết quả G1 chạy lại từng tiêu chí; trùng/không trùng "lẫn làn"; pytest ×3; phép cắn; `check_scope check`; chưa kiểm. Khối checkpoint ở mỗi tệp mã sửa. Không `git add/commit/push`.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md ui/ bench/ packaging/ scripts/`, tệp `results/` cũ (kể cả `g1.jsonl`), ngưỡng. Không `taskkill /IM`; không tiến trình nền ngoài repo; không chạy hai phép đo/pytest cùng lúc; không ghi chữ nhận dạng/bản dịch ra đĩa.

## Dừng và báo khi
Nguyên nhân không nằm trong `recognize_speech` (ví dụ ở thứ tự đưa khối hay ở `translate_live`); sửa buộc đổi hợp đồng; G1 chạy lại vẫn hỏng sau sửa.
