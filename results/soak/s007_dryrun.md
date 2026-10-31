# S-007 — lượt chạy thử ngắn (chỉ để kiểm đường chạy)

Ngày 31/10/2026, máy phát triển của chủ dự án, Windows 11. **Giả lập 4 nhân trên máy phát triển; máy mức tối thiểu thật: chưa kiểm.** Không phải kết quả B-005: hai lần lặp, mỗi lần 10 đoạn, nên không có số liệu để so đầu với cuối (lần lặp 1 ngắn hơn 120 s khởi động). Không có chữ nhận dạng hay bản dịch trong tệp này.

## Lệnh và mã thoát

| Bước | Lệnh | Kết quả |
|---|---|---|
| Dựng | `py -3.11 scripts\soak\build_soak_dataset.py --datasets E:\LiveTranslateData\datasets --out E:\LiveTranslateData\soak_dry --clips-limit 10 --label b005dry --dataset-id soak-dry` | N = 2, 10 đoạn mỗi khối, 20 đoạn; 0,026 giờ âm thanh; 0,037 giờ tường dự kiến |
| Kiểm | `bench\.venv\Scripts\python bench\main.py validate-dataset --input E:\LiveTranslateData\soak_dry\check_order.json` | `ok: true`, 20 đoạn, 1 người nói, 0 vấn đề |
| Chạy | `bench\.venv\Scripts\python bench\main.py run --input E:\LiveTranslateData\soak_dry\order_b005dry.json` | **mã thoát 0**; `cpu_core_limit` 4; giả lập `cpu_affinity [0, 1, 2, 3]` |
| Phân tích | `py -3.11 scripts\soak\analyze_soak.py --run-dir E:\LiveTranslateData\soak_dry\runs\b005dry-r0-20261031t072815 --layout E:\LiveTranslateData\soak_dry\soak_layout.json --bench-exit-code 0` | in đủ các mục |

## Số câu mỗi lần lặp

| Lần lặp | Câu chốt | Bản dịch | p95 chốt câu (ms) | p95 dịch từ dứt câu (ms) | median rss (MB) |
|---|---|---|---|---|---|
| 1 | 10 | 10 | 656 | 969 | 593,0 |
| 2 | 10 | 10 | 609 | 765 | 597,5 |

Hai lần lặp cùng số câu chốt (10 và 10). Thời lượng âm thanh 133 440 ms; đoạn cuối kết thúc ở 131 426 ms (công thức giờ tường dự kiến dừng ở đây), bench thêm khoảng 2 s im lặng cuối. Ranh giới lần lặp lấy từ `clip_offsets` của `run_manifest`; lệch so với layout: 0 ms.

## Các dòng phán quyết (lượt thử ngắn)

```
R1 không lỗi dừng: đạt
R2 độ trễ (p95 cuối <= 120% đầu): không đủ dữ liệu
R3 bộ nhớ (median rss cuối <= 110% đầu): không đủ dữ liệu
R4 không mất âm thanh: đạt
TỔNG: không đủ dữ liệu
```

R2 và R3 "không đủ dữ liệu" là đúng thiết kế: mốc đầu bỏ 120 s âm thanh đầu, mà lần lặp 1 của lượt thử chỉ dài 67 s.

## Bộ dữ liệu thật (không chạy)

`py -3.11 scripts\soak\build_soak_dataset.py --datasets E:\LiveTranslateData\datasets --out E:\LiveTranslateData\soak --target-hours 3`: **N = 9**, 150 đoạn mỗi khối (147 đoạn nói + 3 đoạn im lặng), 1350 đoạn, **2,391 giờ âm thanh, 3,141 giờ tường dự kiến**, 728 MB. `bench validate-dataset`: `ok: true`, 1350 đoạn, 0 vấn đề. Tuning: `asr_threads` 1, `mt_threads` 2, `partials_enabled` true, khoảng 500-1500 ms; `cpu_core_limit` 4.
