# Plan phiên 010 — scripts (S-007: công cụ cho B-005, chạy liên tục 3 giờ)

Mã trong roadmap: S-007 (phục vụ B-005) · Soạn: Orchestrator, 31/10/2026 · Bản 1.0 · Trạng thái: chính thức

**Căn cứ:** tài liệu 03 Bảng 6.1 số 11 ("Phát bản ghi 3 giờ trên máy mức tối thiểu. Đạt khi: không lỗi dừng; độ trễ cuối phiên không tăng quá 20% so với đầu; bộ nhớ không tăng quá 10%; không mất âm thanh"); tài liệu 02 Bảng 7.2 hàng "Chạy liên tục 3 giờ"; hợp đồng 1.2.0 (**không đổi**: `replay_order`, `run_manifest`, `resource_sample`, `log_event`, `session_summary`); quyết định của chủ dự án 31/10: (1) chạy trên máy phát triển, giới hạn 4 nhân giả lập, máy công ty ghi "chưa kiểm"; (2) cách A: không đổi hợp đồng, dựng bộ dữ liệu dài bằng cách lặp nội dung, phân tích bằng công cụ ở `scripts/`. `CLAUDE.md` quy ước 6, 7, 8; điều cấm 4, 10, 11.

## Bối cảnh và phạm vi

`bench run` từ chối `clip_ids` trùng; `repeat_count` chạy nhiều phiên riêng (khởi động lại engine), nên không thử được một phiên liên tục. Âm thanh tiếng Việt ngoài phần `test` chỉ khoảng 14 phút. Bench chỉ cho bộ nhớ đỉnh/cuối và độ trễ gộp cả phiên, không so đầu với cuối.

Phiên này viết **hai công cụ chỉ dùng thư viện chuẩn** ở `scripts/soak/`, chạy thử ngắn, và viết hướng dẫn để **chủ dự án** chạy lượt 3 giờ:
1. `build_soak_dataset.py`: dựng bộ dữ liệu dài từ các đoạn `selection` tiếng Việt, lặp N lần dưới mã đoạn khác nhau, và một `replay_order` cho `bench run`.
2. `analyze_soak.py`: đọc thư mục lần chạy của bench (`run_manifest.json`, `log_events.jsonl`, `resource_samples.jsonl`), so đầu phiên với cuối phiên theo quy tắc chốt trước (mục "Quy tắc chốt trước").

Phiên **không** chạy lượt 3 giờ (chủ dự án chạy sau khi phiên xong, máy để yên).

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave14.toml`, làn `S-007` (một làn). **Được ghi:** `scripts/soak/**` (thư mục mới) và tệp **mới** `results/soak/s007_*`.
- **Ngoài kho:** bộ dữ liệu dựng ra và kết quả chạy ở `E:\LiveTranslateData\soak\` (không vào git).
- **Chỉ đọc:** `E:\LiveTranslateData\datasets\*` (bộ dữ liệu gốc), `E:\LiveTranslateData\b004_functional\order_engine.json` (mẫu `replay_order`), `bench/workflows/run_replay/` và `bench/workflows/validate_dataset/` (để hiểu định dạng, kể cả `audio_file` phải là đường dẫn tương đối không `..`), `engine/workflows/assess_machine/configs.toml`, `.contracts/data_schema.yaml`.
- Được **gọi** (không sửa) `bench\.venv\Scripts\python bench\main.py validate ...` và `... run ...` cho lượt chạy thử, đầu ra đặt trong `E:\LiveTranslateData\soak\`.
- Luật L1-L9 của `.plans/lanes.md` mục 2. Không `pip`, không venv mới: công cụ và test chạy bằng `py -3.11`.

## Ràng buộc

- **Không đổi hợp đồng, bench, engine.** Nếu bench không chạy được một phiên ≥ 3 giờ (giới hạn, hết hạn, định dạng) mà phải sửa bench → **dừng và báo**.
- **Không dùng phần `test`** và không dùng `ds-calibration` (phần kiểm tra chỉ dùng một lần, bài học dự án). Chỉ `split = selection`, ngôn ngữ `vi`, cộng các đoạn im lặng của `ds-silence` (`split = none`, `expect_silence`).
- Âm thanh **chép nguyên** (không cắt, không đổi mẫu, không sinh âm thanh mới): điều cấm 4. Mỗi lần lặp là bản chép của cùng tệp.
- Không ghi chữ nhận dạng hay bản dịch vào `results/` (quy ước 6); báo cáo chỉ có số.
- Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan này; `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2m.
2. `.contracts/data_schema.yaml`: `replay_order`, `session_tuning`, `run_manifest`, `resource_sample`, `log_event`, `session_summary`, `dataset_manifest` và kiểu đoạn.
3. `bench/workflows/run_replay/` (cách ghép đoạn, `gap_ms`, `realtime_factor = 1.0`, hết hạn = độ dài × 3 + 120 s, lấy mẫu cả cây tiến trình mỗi giây, `cpu_core_limit`); `bench/workflows/validate_dataset/`.
4. `scripts/log_tools/latency_from_log.py` (cách tính `value_ms`, mốc dứt câu; **chép** hàm cần dùng, ghi nguồn; không import).

## Việc 1 — `scripts/soak/build_soak_dataset.py`

`py -3.11 scripts\soak\build_soak_dataset.py --datasets E:\LiveTranslateData\datasets --out E:\LiveTranslateData\soak --target-hours 3 [--clips-limit K]`

- Khối B (một lần lặp) = mọi đoạn `selection` tiếng Việt của `ds-clean, ds-disfluent, ds-fast, ds-loud, ds-mispron, ds-quiet, ds-slow, ds-terms` theo thứ tự cố định (bộ, rồi `clip_id`), cộng 3 đoạn `ds-silence` đặt cuối khối. Danh sách bộ đọc từ `scripts/soak/configs.toml`.
- Số lần lặp N = số nhỏ nhất để tổng thời gian **tường** của phiên (âm thanh + `gap_ms` giữa các đoạn, lấy `gap_ms` từ `bench/workflows/run_replay/configs.toml`) ≥ `target_hours`. In N, số đoạn, giờ âm thanh, giờ tường dự kiến.
- Mã đoạn mới: `r<NN>-<bộ gốc>-<mã gốc>` (đúng `formats.id` của hợp đồng). Tệp âm thanh chép vào `soak\dataset\audio\`; `audio_file` tương đối. Giữ nguyên `reference_text`, `language`, `expect_silence`... của đoạn gốc; `split` giữ như gốc.
- Ghi `soak\dataset\dataset_manifest.json`, `soak\order_b005.json` (`replay_order`: `direction` vi→en; `tuning` = mức `minimum` với 4 nhân theo `assess_machine/configs.toml`: `asr_threads` 1, `mt_threads` 2, `partials_enabled` true, `partial_interval_min_ms` 500, `partial_interval_max_ms` 1500 — công cụ **đọc** từ tệp đó và ghi rõ nguồn; `cpu_core_limit` 4; `repeat_count` 1; `pack_archives` và `engine_data_root` theo mẫu `order_engine.json` nhưng `engine_data_root`/`out_dir` trỏ vào `soak\`; `label` `b005`), và `soak\soak_layout.json` (N, danh sách mã theo lần lặp, độ dài) để công cụ phân tích dùng.
- `--clips-limit K`: chỉ lấy K đoạn đầu của khối và N = 2 (cho lượt chạy thử).

## Việc 2 — `scripts/soak/analyze_soak.py`

`py -3.11 scripts\soak\analyze_soak.py --run-dir <thư mục lần chạy> --layout E:\LiveTranslateData\soak\soak_layout.json [--json OUT]`

Tính và in (chỉ số, không chữ):
- Theo **từng lần lặp k**: số câu chốt, số bản dịch, median/p95 của `finalize_ms` (`final_emitted.value_ms`), `translation_ms` (từ dứt câu tới `message_sent` bản dịch, mốc engine, đúng cách `latency_from_log`), `translate_only_ms`; median `rss_mb`; p95 `cpu_percent`.
- Toàn phiên: mã thoát, `chunks_dropped` (từ `session_summary`), số sự kiện lỗi, đỉnh `rss_mb`, độ dốc `rss_mb` theo giờ (hồi quy tuyến tính), số khoảng trống lấy mẫu > 5 s.
- Phán quyết theo **Quy tắc chốt trước**, mỗi tiêu chí một dòng "đạt / không đạt / không đủ dữ liệu", và một dòng tổng.
- Gán câu và mẫu vào lần lặp theo `stream_ms` và độ dài các đoạn trong `soak_layout.json` (cộng `gap_ms`), không đoán theo giờ tường.

## Quy tắc chốt trước (không đổi sau khi thấy số)

Hằng số đặt trong `scripts/soak/configs.toml`, mỗi dòng ghi nguồn:
- **Mốc đầu** = lần lặp 1, bỏ các câu và mẫu trong 120 s âm thanh đầu (khởi động). **Mốc cuối** = lần lặp N (lần lặp đủ cuối cùng).
- **R1 không lỗi dừng:** mã thoát `bench run` = 0, phiên kết thúc bình thường, 0 sự kiện lỗi.
- **R2 độ trễ:** p95 `finalize_ms` cuối ≤ 1,20 × p95 đầu **và** p95 `translation_ms` cuối ≤ 1,20 × p95 đầu (Bảng 6.1 số 11: "không tăng quá 20%").
- **R3 bộ nhớ:** median `rss_mb` cuối ≤ 1,10 × median `rss_mb` đầu (Bảng 6.1 số 11: "không tăng quá 10%").
- **R4 không mất âm thanh:** `chunks_dropped` = 0.
- **Báo kèm, không phải tiêu chí:** đỉnh `rss_mb` so với 2048 MB (Bảng 7.2, mức tối thiểu); p95 CPU so với 60%; số câu chốt mỗi lần lặp lệch quá 10% so với lần lặp 1; kết quả R2 khi lấy lần lặp 2 làm mốc đầu (độ nhạy).
- Nhãn kết quả luôn kèm "giả lập 4 nhân trên máy phát triển; máy mức tối thiểu thật: chưa kiểm".

## Việc 3 — Test (`scripts/soak/tests/`, `unittest`, dữ liệu tổng hợp viết tay)

1. Dựng khối: chỉ `selection` + `vi` + `ds-silence`; không có `test`, không có `ds-calibration`; thứ tự cố định.
2. N đủ để giờ tường ≥ mục tiêu (tính tay với vài độ dài và `gap_ms`).
3. Mã đoạn mới không trùng, đúng mẫu; `audio_file` tương đối, không `..`; tệp được chép nguyên (cùng byte).
4. Gán câu vào lần lặp theo `stream_ms` (biên giữa hai lần lặp).
5. R2 và R3: các ca sát ngưỡng (1,19 / 1,20 / 1,21; 1,09 / 1,10 / 1,11); bỏ 120 s đầu.
6. R1, R4: mã thoát khác 0, `chunks_dropped` > 0 → không đạt.
7. Ít câu (một lần lặp rỗng) → "không đủ dữ liệu", không chia cho 0.
8. Không in chữ (`reference_text`, `text`) ra màn hình hay JSON.

Phép cắn (mỗi phép một test đỏ): (1) dùng lần lặp 2 làm mốc đầu; (2) không bỏ 120 s đầu; (3) so median thay vì p95 ở R2; (4) lấy cả phần `test`; (5) gán lần lặp theo giờ tường.

## Việc 4 — Chạy thử ngắn (bắt buộc)

1. `build_soak_dataset.py --clips-limit 10` vào `E:\LiveTranslateData\soak_dry\` (thư mục riêng).
2. `bench validate` bộ dữ liệu đó: không lỗi.
3. `bench run --input <order thử>`: mã thoát 0.
4. `analyze_soak.py` trên thư mục lần chạy: in đủ các mục; hai lần lặp có cùng số câu chốt (±1).
5. Ghi `results/soak/s007_dryrun.md` (tệp mới): lệnh, mã thoát, số câu mỗi lần lặp, các dòng phán quyết (lượt thử ngắn, chỉ để kiểm đường chạy).
6. Dựng bộ dữ liệu **thật** (`--target-hours 3`) vào `E:\LiveTranslateData\soak\` và `bench validate` nó (không chạy).

## Việc 5 — Hướng dẫn `scripts/soak/README.md`

Lệnh chạy lượt 3 giờ (đúng từng dòng cmd), điều kiện máy (cắm sạc, không ngủ, không việc nặng, dùng nhẹ được), cách theo dõi, cách chạy `analyze_soak.py` sau đó và dán gì cho Orchestrator; giới hạn (nội dung lặp lại; giả lập 4 nhân; chỉ chiều vi→en; không có giao diện).

## Điểm dễ sai

1. Phần `test` tuyệt đối không vào bộ dữ liệu dài.
2. Gán lần lặp theo `stream_ms`, không theo giờ tường.
3. `resource_samples` là tổng cả cây tiến trình; đó đúng là "bộ nhớ ứng dụng dùng".
4. Không chạy lượt 3 giờ trong phiên; không để agent khác cùng chạy khi chủ dự án chạy.

## Dừng và báo khi

- Bench cần sửa để chạy được phiên ≥ 3 giờ, hoặc `bench validate` từ chối bộ dữ liệu dài mà không sửa được trong phạm vi công cụ.
- Sự kiện hay trường hợp đồng hứa nhưng không có trong đầu ra của bench.
- Lượt chạy thử mã thoát khác 0.
- Cần ghi ngoài vùng cho phép.

## Tiêu chí hoàn tất

1. `py -3.11 -m unittest discover -s scripts\soak\tests` xanh 3 lần; dán số. Năm phép cắn đều đỏ.
2. `s007_dryrun.md` có đủ; lượt thử mã thoát 0; bộ dữ liệu 3 giờ đã dựng và `validate` sạch (dán N, giờ âm thanh, giờ tường dự kiến).
3. `py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave14.toml check`: phần của làn chỉ trong `scripts/soak/**`, `results/soak/s007_*`.

## Ghi chú bàn giao

Khối checkpoint ở đầu `analyze_soak.py`, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#010`.

## Báo cáo

Kết luận một dòng; tệp tạo; lệnh và kết quả thật; phép cắn; kết quả chạy thử; N và giờ dự kiến; lệnh chủ dự án sẽ chạy; "Cần Orchestrator biết"; điều chưa kiểm.
