# B-022: bộ kiểm an toàn tiếng Đức `v5chk-de-longform-v3`, cờ tắt và cờ bật (wave 88)

Ngày 26/11/2026 · bench · Hợp đồng 2.8.0 · máy chủ dự án (CPU, không giới hạn nhân, không ghim lõi). **Không kết luận đạt/trượt; S-029 chấm.** Tham số ghép câu không chỉnh (theo `lock_de_v5.md`). Mỗi bên 1 lượt, không chạy lại.

## 1. Order và diff
- `b022_orders/order_de_{off,on}.json`; diff: `b022_order_diff_off_on.txt` (chỉ khác `engine_data_root`, `out_dir`, `label` và gói `punct`), `b022_order_diff_vs_b019b_{off,on}.txt`.
- Gói từ `E:\LiveTranslate_models\packs_release_v5`: vad-silero, asr-de-fastconformer, mt-opus-de-en, mt-envit5 1.1.0; cờ bật thêm punct-horizon-small-1.0.0.
- Cờ tắt `LT_SENTENCE_ASSEMBLY=0`, cờ bật `=1` (đặt tường minh trong `b022_run_one.sh`).
- **Hạn chế của order:** `replay_order` chỉ có một `direction` mỗi lượt, nên mỗi lượt là **de→vi** (vi qua en, đường bản phát hành). Không phải hai đích song song trong một làn. Không chạy lượt de→en riêng vì plan chỉ cho 2 lượt.

## 2. Tải nền (5 mẫu × 1 s; `Get-Counter` không lỗi)
| lượt | bắt đầu-xong | trước | sau chờ 5 phút |
|---|---|---|---|
| tắt | 08:11:53-08:55:54 | 27,9 16,2 0,3 18,4 10,5 (tb 14,66; dưới 15 %, không chờ) | không cần |
| bật | 08:55:54-09:45:01 | 34,8 13,7 24,8 23,6 3,4 (tb 20,06) | 33,5 31,1 30,9 40,2 4,3 (tb 28,0) |

Lượt bật vẫn trên 15 % sau khi chờ, chạy và ghi lại: máy **chưa yên** ở lượt bật; độ trễ chốt của lượt bật bất lợi hơn máy yên. Chủ dự án (lời khai, chưa kiểm chứng bằng số đo theo tiến trình) nói ngoài Claude.exe chỉ có thể là AVG và RAV chạy nền; không có số đo tải trong lúc chạy.

## 3. RAM và ưu tiên (sampler 1 s, `b022_mem_de_*.csv`)
| lượt | working set đỉnh MB | commit đỉnh MB | PriorityClass |
|---|---|---|---|
| tắt | 826,7 | 3491,4 | Normal |
| bật | 1170,2 | 3809,3 | Normal |
Chỉ tiến trình engine con tính; tiến trình launcher chỉ 4,9/0,9 MB. Nợ D-7: chỉ đọc `PriorityClass`, không biết có chạy lõi E.

## 4. Kiểm D5 trên nhật ký (không phán đạt/trượt)
| mục | tắt | bật |
|---|---|---|
| `source_ended` / `session_end` | có, `ended_reason=source_ended` | như trái |
| `error_code` | null | null |
| `chunks_dropped` | 0 | 0 |
| stderr | rỗng | rỗng |
| `pack_loaded` | 3 (opus-de-en, envit5, asr-de), không có punct | 4, gồm `punct-horizon-small@1.0.0` |
| `punct_applied` | 0 | 2585 (p50 16 ms, p95 32 ms) |
| `sentence_committed` | 0 (không có sự kiện này khi cờ tắt) | 429: `pause` 292, `model` 137 |
| `forced_cut` | 139 | 139 |
| chốt theo V2 (`pause` ≤ 200 ms sau `forced_cut`, không `speech_end` xen giữa, theo `stream_ms`) | 0 | 62 |
Số lần chốt theo V2 đếm bằng đồng hồ `stream_ms`, như B-019b.

## 5. Số tham khảo (`bench longform-score`, tham số như B-015v3; F1 là mức thời gian ±500 ms, **không phải F1 mức chữ của D1**)
| | đoạn | F1 | P/R | chốt p50/p95 ms | cắt vụn | >30 từ |
|---|---|---|---|---|---|---|
| tắt | 434 | 0,387 | 0,30/0,55 | 641/1547 | 0,048 | 0,002 |
| bật | 429 | 0,512 | 0,40/0,72 | 859/3875 | 0,035 | 0,014 |
`fragmented_ratio` nằm trong tệp điểm; D2 dùng định nghĩa B-015 và do S-029 tính. Điểm: `b022_scores_de_{off,on}.json`, thư mục `b022_scores/`.

## 6. Test bench (không đặt `LT_PACKS_DIR`/`LT_MODELS_DIR`)
- contract + build_pack ×3: **247 passed** mỗi lần (`b022_tests_prefix_{1,2,3}.txt`).
- toàn bộ ×3: **906 passed + 8 skipped** mỗi lần (`b022_tests_clean_{1,2,3}.txt`), đúng mốc.

## 7. Đường dẫn nhật ký
Chỉ mục: `b022_log_index.json`. Nhật ký: `E:/LiveTranslate_work/out_b022_{off,on}/b022-de_{off,on}-r0-*/log_events.jsonl`; `bench run`: `b022_runs_de_{off,on}.json`; stderr: `b022_stderr_de_*.txt`; RAM: `b022_mem_de_*.csv`; log chạy: `b022_run_all.log`.

## 8. Chưa kiểm
- D1 (F1 mức chữ, mã S-025b), D2 (cắt vụn theo B-015), D4 (độ trễ tách nói liền/có lặng): chưa tính, chờ S-029.
- **D3 chrF++:** nhật ký chỉ có chữ dịch vi (`translate_done`); không có chữ en trung gian, nên chiều de→en không đo được từ hai lượt này; chiều de→vi cũng chưa chấm (S-029).
- Tải nền lượt bật 20-28 %, nên độ trễ chốt bật có thể bị phóng đại; mỗi bên 1 lượt, chưa có độ biến thiên.
- Không kiểm `PriorityClass` có chạy lõi E hay không.

## Checkpoint
- Ghi trong: `results/bench/b022_*` và `E:/LiveTranslate_work/*b022*`. Không sửa `bench/` (code), `engine/`, gói, hợp đồng; không `git add/commit/push`; không `git worktree`; không ghi đè log.
- Việc kế: S-029 tính D1-D5 từ `b022_log_index.json`.
