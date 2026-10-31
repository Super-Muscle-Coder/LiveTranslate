# S-005 — đối chiếu `latency_from_log.py` với bench (31/10/2026)

**Kết luận: khớp.** Trên ba lượt B-004 (hai lượt có giao diện, một lượt chỉ engine), ở cả hai kiểu đầu vào, mọi đại lượng có **hiệu 0,000 ms** (median và p95) và **cùng số mẫu**. Ngưỡng của plan là ≤ 1 ms.

## Cách đối chiếu

- Dữ liệu: `E:\LiveTranslateData\b004_functional\` (chỉ đọc). Ba lượt: `ui-vi-en-r0-20261027t035821`, `ui-vi-en-4core-r0-20261027t040149`, `engine-vi-en-r0-20261027t040032`.
- **Số của công cụ:** `latency_from_log.analyze` trên (a) `engine_data\<lượt>\logs` (đúng bố cục `data\logs` sẽ mang về từ máy thử: `engine-*.jsonl` của tiến trình + `s<phiên>.jsonl`), (b) thư mục `runs\<lượt>` (`engine-*.jsonl` + `log_events.jsonl`, bỏ `resource_samples.jsonl` không phải nhật ký sự kiện).
- **Số của bench:** chạy lại **trong bộ nhớ, chỉ đọc**, bằng chính mã bench (`bench\.venv`, `RunLogFiles`, `group_segments`, `ScoreRunService._latency_ui` / `_latency` với `run_manifest.json` của lượt). Không ghi gì vào kho hay vào thư mục dữ liệu; script đối chiếu nằm ngoài kho. Cùng lúc, số làm tròn khớp bảng `report\findings_20261027T040622.md` (ví dụ `ui-vi-en`: chữ đầu 384 / 727, chốt câu 759 / 1169, bản dịch 1211 / 2823, dịch một câu 360 / 1656, giải mã 266 / 641; `engine-vi-en`: 359 / 735, 844 / 1265, 1234 / 1734, 344 / 469, 328 / 453).
- Ở lượt có giao diện, bench ghi đè ba số đầu bằng mốc giao diện, nên "chốt câu trong engine" của lượt đó lấy từ `_latency` gọi riêng (cùng hàm bench dùng làm nền); `translate_only` và `finalize_decode` là số trong engine ở cả hai.
- Cột "đầu vào công cụ" ghi nguồn đọc (`engine_data` = bố cục `data\logs`; `runs` = thư mục lần chạy).

## Kết quả

### engine-vi-en-r0-20261027t040032 — đầu vào công cụ: `engine_data\<lượt>\logs`

| Đại lượng | median công cụ | median bench | hiệu | p95 công cụ | p95 bench | hiệu | n công cụ / bench | khớp |
|---|---|---|---|---|---|---|---|---|
| engine first_text_ms | 359.500 | 359.500 | +0.000 | 735.000 | 735.000 | +0.000 | 10 / 10 | có |
| engine finalize_ms | 844.000 | 844.000 | +0.000 | 1265.000 | 1265.000 | +0.000 | 10 / 10 | có |
| engine translation_ms | 1234.000 | 1234.000 | +0.000 | 1734.000 | 1734.000 | +0.000 | 10 / 10 | có |
| engine translate_only_ms | 343.500 | 343.500 | +0.000 | 469.000 | 469.000 | +0.000 | 10 / 10 | có |
| engine finalize_decode_ms | 328.500 | 328.500 | +0.000 | 453.000 | 453.000 | +0.000 | 10 / 10 | có |

### engine-vi-en-r0-20261027t040032 — đầu vào công cụ: `runs\<lượt>`

| Đại lượng | median công cụ | median bench | hiệu | p95 công cụ | p95 bench | hiệu | n công cụ / bench | khớp |
|---|---|---|---|---|---|---|---|---|
| engine first_text_ms | 359.500 | 359.500 | +0.000 | 735.000 | 735.000 | +0.000 | 10 / 10 | có |
| engine finalize_ms | 844.000 | 844.000 | +0.000 | 1265.000 | 1265.000 | +0.000 | 10 / 10 | có |
| engine translation_ms | 1234.000 | 1234.000 | +0.000 | 1734.000 | 1734.000 | +0.000 | 10 / 10 | có |
| engine translate_only_ms | 343.500 | 343.500 | +0.000 | 469.000 | 469.000 | +0.000 | 10 / 10 | có |
| engine finalize_decode_ms | 328.500 | 328.500 | +0.000 | 453.000 | 453.000 | +0.000 | 10 / 10 | có |

### ui-vi-en-4core-r0-20261027t040149 — đầu vào công cụ: `engine_data\<lượt>\logs`

| Đại lượng | median công cụ | median bench | hiệu | p95 công cụ | p95 bench | hiệu | n công cụ / bench | khớp |
|---|---|---|---|---|---|---|---|---|
| UI first_text_ms | 355.000 | 355.000 | +0.000 | 673.000 | 673.000 | +0.000 | 10 / 10 | có |
| UI finalize_ms | 599.500 | 599.500 | +0.000 | 648.000 | 648.000 | +0.000 | 10 / 10 | có |
| UI translation_ms | 738.500 | 738.500 | +0.000 | 852.000 | 852.000 | +0.000 | 10 / 10 | có |
| engine finalize_ms | 578.000 | 578.000 | +0.000 | 625.000 | 625.000 | +0.000 | 10 / 10 | có |
| engine translate_only_ms | 148.500 | 148.500 | +0.000 | 234.000 | 234.000 | +0.000 | 10 / 10 | có |
| engine finalize_decode_ms | 94.000 | 94.000 | +0.000 | 140.000 | 140.000 | +0.000 | 10 / 10 | có |

### ui-vi-en-4core-r0-20261027t040149 — đầu vào công cụ: `runs\<lượt>`

| Đại lượng | median công cụ | median bench | hiệu | p95 công cụ | p95 bench | hiệu | n công cụ / bench | khớp |
|---|---|---|---|---|---|---|---|---|
| UI first_text_ms | 355.000 | 355.000 | +0.000 | 673.000 | 673.000 | +0.000 | 10 / 10 | có |
| UI finalize_ms | 599.500 | 599.500 | +0.000 | 648.000 | 648.000 | +0.000 | 10 / 10 | có |
| UI translation_ms | 738.500 | 738.500 | +0.000 | 852.000 | 852.000 | +0.000 | 10 / 10 | có |
| engine finalize_ms | 578.000 | 578.000 | +0.000 | 625.000 | 625.000 | +0.000 | 10 / 10 | có |
| engine translate_only_ms | 148.500 | 148.500 | +0.000 | 234.000 | 234.000 | +0.000 | 10 / 10 | có |
| engine finalize_decode_ms | 94.000 | 94.000 | +0.000 | 140.000 | 140.000 | +0.000 | 10 / 10 | có |

### ui-vi-en-r0-20261027t035821 — đầu vào công cụ: `engine_data\<lượt>\logs`

| Đại lượng | median công cụ | median bench | hiệu | p95 công cụ | p95 bench | hiệu | n công cụ / bench | khớp |
|---|---|---|---|---|---|---|---|---|
| UI first_text_ms | 383.500 | 383.500 | +0.000 | 727.000 | 727.000 | +0.000 | 10 / 10 | có |
| UI finalize_ms | 759.000 | 759.000 | +0.000 | 1169.000 | 1169.000 | +0.000 | 10 / 10 | có |
| UI translation_ms | 1211.000 | 1211.000 | +0.000 | 2823.000 | 2823.000 | +0.000 | 10 / 10 | có |
| engine finalize_ms | 734.000 | 734.000 | +0.000 | 1125.000 | 1125.000 | +0.000 | 10 / 10 | có |
| engine translate_only_ms | 359.500 | 359.500 | +0.000 | 1656.000 | 1656.000 | +0.000 | 10 / 10 | có |
| engine finalize_decode_ms | 266.000 | 266.000 | +0.000 | 641.000 | 641.000 | +0.000 | 10 / 10 | có |

### ui-vi-en-r0-20261027t035821 — đầu vào công cụ: `runs\<lượt>`

| Đại lượng | median công cụ | median bench | hiệu | p95 công cụ | p95 bench | hiệu | n công cụ / bench | khớp |
|---|---|---|---|---|---|---|---|---|
| UI first_text_ms | 383.500 | 383.500 | +0.000 | 727.000 | 727.000 | +0.000 | 10 / 10 | có |
| UI finalize_ms | 759.000 | 759.000 | +0.000 | 1169.000 | 1169.000 | +0.000 | 10 / 10 | có |
| UI translation_ms | 1211.000 | 1211.000 | +0.000 | 2823.000 | 2823.000 | +0.000 | 10 / 10 | có |
| engine finalize_ms | 734.000 | 734.000 | +0.000 | 1125.000 | 1125.000 | +0.000 | 10 / 10 | có |
| engine translate_only_ms | 359.500 | 359.500 | +0.000 | 1656.000 | 1656.000 | +0.000 | 10 / 10 | có |
| engine finalize_decode_ms | 266.000 | 266.000 | +0.000 | 641.000 | 641.000 | +0.000 | 10 / 10 | có |

## Ghi chú

- Hiệu đúng 0 vì công cụ chép nguyên thuật toán (mỗi hàm có dòng "nguồn:"); đây là bằng chứng chép đúng, không phải hai phép tính độc lập. Phép tính độc lập là test tay trong `scripts\log_tools\tests` (đáp án tính tay).
- Cả ba lượt chỉ có **một** giao diện, 10 câu; p95 với n = 10 là giá trị lớn nhất.
- Lượt B-004 chạy bằng Edge headless trên máy phát triển; không phải số đo máy mục tiêu.
