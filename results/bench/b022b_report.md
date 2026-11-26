# B-022b: tiếng Đức de→en, `v5chk-de-longform-v3`, cờ tắt và cờ bật (wave 88b)

Ngày 26/11/2026 · bench · Hợp đồng 2.8.0 · máy chủ dự án (CPU, không giới hạn nhân, không ghim lõi). **Không chấm, không kết luận đạt/trượt.** Mỗi bên 1 lượt, không chạy lại.

## 1. Order và diff
- `b022b_orders/order_de_{off,on}.json`. Diff so với order B-022: `b022b_order_diff_vs_b022_{off,on}.txt`; chỉ khác `target_lang` vi→en, `engine_data_root`, `out_dir`, `label` (tiền tố `b022b`). Diff tắt/bật: `b022b_order_diff_off_on.txt` (chỉ thêm gói `punct-horizon-small-1.0.0` và đường dẫn).
- Cờ tắt `LT_SENTENCE_ASSEMBLY=0`, cờ bật `=1` (đặt trong `b022b_run_one.sh`). Gói từ `packs_release_v5`.
- Lưu ý: de→en chỉ cần gói `mt-opus-de-en`; `pack_loaded` ghi 2 (tắt) và 3 (bật), không có `mt-envit5` (không cần cho đích en).

## 2. Tải nền (5 mẫu × 1 s, `Get-Counter` không lỗi)
| lượt | chạy | trước | trung bình |
|---|---|---|---|
| tắt | 09:57:25-10:41:22 | 9,7 10 12,4 10,3 10 | 10,48 % |
| bật | 10:41:22-11:25:21 | 2,1 5,2 3 13,4 15 | 7,74 % |
Cả hai dưới 15 %: không chờ, không cần ghi 5 tiến trình tải (bước đó có trong script nhưng không kích hoạt). Chưa đo tải trong lúc chạy.

## 3. RAM và ưu tiên (sampler 1 s)
| lượt | working set đỉnh MB | commit đỉnh MB | PriorityClass |
|---|---|---|---|
| tắt | 515,2 | 1300,2 | Normal |
| bật | 861,0 | 1637,7 | Normal |
Chỉ tiến trình engine con (launcher 4,8/0,9 MB). Chưa kiểm có chạy lõi E không.

## 4. D5 trên nhật ký (không phán)
| mục | tắt | bật |
|---|---|---|
| `source_ended` / `session_end` | có, `ended_reason=source_ended` | như trái |
| `error_code` | không có | không có |
| `chunks_dropped` | 0 | 0 |
| stderr | rỗng | rỗng |
| `pack_loaded` | 2 (opus-de-en, asr-de), không punct | 3, gồm `punct-horizon-small@1.0.0` |
| `punct_applied` | 0 | 2607 (p50 16 ms, p95 32 ms) |
| `sentence_committed` | 0 | 429 (`pause` 292, `model` 137) |
| `forced_cut` | 139 | 139 |
| chốt theo V2 (như B-022) | 0 | 62 |
`translate_done`: 434 (tắt), 429 (bật).

## 5. Chữ dịch en trong nhật ký
Có. `translate_done.text` là tiếng Anh, ví dụ bật: "Children are accommodated in foster families for a variety of reasons, ranging from neglect to blackmail." Đủ để chấm D3 de→en.

## 6. Test bench (không đặt `LT_PACKS_DIR`/`LT_MODELS_DIR`)
- contract + build_pack ×3: **247 passed** mỗi lần (`b022b_tests_prefix_{1,2,3}.txt`).
- toàn bộ ×3: **906 passed + 8 skipped** mỗi lần (`b022b_tests_clean_{1,2,3}.txt`).

## 7. Đường dẫn nhật ký
Chỉ mục `b022b_log_index.json`. Nhật ký: `E:/LiveTranslate_work/out_b022b_{off,on}/b022b-de_{off,on}-r0-*/log_events.jsonl`; `bench run`: `b022b_runs_de_*.json`; stderr: `b022b_stderr_de_*.txt`; RAM: `b022b_mem_de_*.csv`; log: `b022b_run_all.log`.

## 8. Chưa kiểm
- D3 chrF++ (chưa chấm, thuộc S-029); D1, D2, D4 không tính lại từ hai lượt này (theo phần bổ sung 26/11).
- Mỗi bên 1 lượt: chưa có độ biến thiên. Không đo tải trong lúc chạy; `PriorityClass` không nói về lõi E.

## Checkpoint
- Ghi trong `results/bench/b022b_*` và `E:/LiveTranslate_work/*b022b*`. Không sửa `bench/` (code), `engine/`, gói, hợp đồng; không git add/commit/push; không git worktree; không ghi đè log.
- Việc kế: S-029 chấm D3 de→en từ `b022b_log_index.json`.
