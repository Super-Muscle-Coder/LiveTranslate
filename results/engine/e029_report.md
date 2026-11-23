# E-029: V2 + V4 (M = 4) trong ghép câu của `recognize_speech`

Phiên 039, wave 77, làn E-029, 23/11/2026. Hợp đồng 2.7.0 (không sửa). Windows, Python 3.11, venv `engine\.venv`, CPU. Không `git add/commit/push`, không `git worktree`, không ghi đè log.

## 1. Thay đổi

| Tệp | Thay đổi |
|---|---|
| `recognize_speech/configs.toml` | `assembly_forced_cut_confirm = true` (V2), `assembly_min_meaning_words = 4` (V4, 0 = tắt). K, θ, `Y_max`, N, W giữ nguyên |
| `entities.py` | `AssemblyParams` thêm `forced_cut_confirm`, `min_meaning_words` (mặc định false, 0); `RecognizeSpeechConfig` thêm hai khóa (kiểm M >= 0); `SentenceAssembler.add_final(closed_by_forced_cut)`; quy tắc nghĩa bỏ qua dấu khi câu < M từ |
| `services.py` | `_commit(forced=True)` truyền `by_forced_cut` tới `_assembled_final`; `closed_by_forced_cut = by_forced_cut and not by_vad`; checkpoint cập nhật |

- **V2:** đoạn ASR dứt vì cắt cưỡng bức hẹn phép kiểm tại `t`: p_end của từ cuối >= θ thì chốt hết và thêm dấu kết câu. **Không hẹn `Y_max`**; không thỏa θ thì đợi từ mới hoặc các quy tắc khác.
- **V4:** dấu kết câu của quy tắc nghĩa bị bỏ qua khi câu từ đầu sổ tới dấu có < M từ; từ ở lại sổ, nhập vào câu sau (đúng `s026_sim`). Lặng, V2, độ dài, xả không bị M chặn.
- Cờ tắt (`punct_pack = null`): không đi qua mã mới; golden cờ tắt vẫn xanh.

## 2. Giá trị `reason` của V2

`pause`. Hợp đồng chỉ có `model|pause|cap|flush`, không thêm giá trị. Lý do: V2 là phép kiểm "chốt khi mô hình xác nhận kết câu" như quy tắc lặng; `s026` gọi là `forcedconf` nhưng đếm cùng nhóm với `vadconf`. Quy tắc nghĩa giữ `model`.

## 3. Test và phép cắn

- Mới: `test_assembler_v2_v4.py` (10 test đơn vị: θ biên, dưới θ, không `Y_max`, V2 tắt, VAD vẫn có `Y_max`, từ mới huỷ phép kiểm, M chặn nghĩa, M không chặn lặng/V2/độ dài/xả, M = 0); 4 test router trong `test_sentence_assembly.py`; `test_assembler_vs_simulation_s026.py` (2 test, `-m models`).
- Helper `make` của `test_sentence_assembly.py` đặt V2 tắt và M = 0 để các test E-027 cũ vẫn kiểm đúng bốn quy tắc gốc (câu ngắn trong test cũ sẽ bị M = 4 chặn). Không đổi ngưỡng hay kỳ vọng nào của test cũ.
- Phép cắn (5, đều bị bắt): V2 bỏ kiểm θ; V4 chặn cả quy tắc lặng; V2 đi nhánh `Y_max`; M lệch một (`<=`); V4 chặn cả xả. Mỗi mutant đỏ ở test E-029; đã khôi phục.

## 4. Đối chiếu với `s026` (V2 + V4, M = 4)

Cùng dữ liệu (`s026_data.load_set26`, chỉ bộ dev) và cùng mô hình dấu câu thật của engine cho hai bên.

| Clip | Ranh giới mô phỏng | Engine | Khác | Lệch thời điểm | Lần V2 |
|---|---|---|---|---|---|
| vi `vi-dev-001` | 14 | 14 | 0 | 0 ms | 0 |
| en clip đầu | 8 | 8 | 0 | 0 ms | 1 |

Giới hạn: kiểm logic quy tắc và adapter, không kiểm đường thời gian thật của `_Run` (đồng hồ dòng, VAD thật). Phép kiểm V2 hẹn tại `t` của engine, mô phỏng hẹn tại `max(forced_event_t, t)`; trên hai clip không gây lệch.

## 5. Kết quả chạy (`LT_PACKS_DIR=...\packs`, `LT_MODELS_DIR=E:\LiveTranslate_models`)

- `recognize_speech`: 197 passed, 12 skipped (trước khi chạy nhóm).
- Nhóm `recognize_speech` + `translate_live` + `contract` + `main`, ba lượt: **805 passed, 3 skipped, 0 failed** mỗi lượt (43, 46, 33 phút).
- Toàn bộ `engine/tests`: **2752 passed, 8 skipped, 0 failed** (33 phút 51 giây).
- Log: `results/engine/e029_pytest_20261123_142544_run{1,2,3}.log`, `..._full.log`.

## 6. Chưa kiểm

- Số đo cổng A2 (việc của B-019b).
- en, ru, en-l2vi với engine thật (en chỉ qua mô phỏng); `vi-dev-001` không có lần V2 nào, nên V2 chỉ được kiểm bằng test đơn vị, router và một lần trên clip en.
- Đường thời gian thật của V2 (`replay` thật có cắt cưỡng bức) chưa chạy.
- Phiên nhiều làn với gói punct thật; RAM; chạy trên lõi E.
- Ba lượt nhóm và lượt toàn bộ dùng `packs` (1.0.0) theo plan, không dùng `packs_v5`; test cần gói punct có thể skip (8 skip, chưa tách nguyên nhân từng test).
