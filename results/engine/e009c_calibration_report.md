# Báo cáo phép đo máy bền (E-009c, Việc 2)

Máy: 12th Gen Intel(R) Core(TM) i5-12450HX, 12 luồng logic, nguồn điện `ac`; Windows-10-10.0.26300-SP0; Python 3.11.9; sherpa-onnx 1.13.8, ctranslate2 4.8.3, numpy 1.26.4.
Dữ liệu: `results/engine/e009c_calibration_runs.jsonl`. Ngưỡng Bảng 7.2 giữ nguyên (đọc từ `assess_machine/configs.toml`).
**Các điều kiện `affinity4*` là GIẢ LẬP** (giới hạn 4 luồng logic đầu): chỉ là số tham khảo, không dùng để chọn.

## Bảng chính

| Điều kiện | Phân bố mức (engine) | Mức chuẩn | S (decode en) | Khớp G0 | Khớp G1 | Khớp G2 | Thời gian mỗi lượt (s) |
|---|---|---|---|---|---|---|---|
| default | recommended 7, minimum 1 | recommended | 1.15 | 88% | 71% | 100% | 28.1 |
| no_throttling | recommended 7, minimum 1 | recommended | 1.11 | 100% | 100% | 100% | 28.0 |
| high_priority | recommended 4, minimum 2, below_minimum 2 | below_minimum | 5.00 | 25% | 43% | 33% | 28.9 |
| affinity4 (giả lập) | recommended 8 | recommended | 1.10 | 100% | 100% | 100% | 28.0 |
| no_throttling_affinity4 (giả lập) | recommended 8 | recommended | 1.10 | 100% | 100% | 100% | 28.0 |

## Theo từng lần đo

### default

| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây |
|---|---|---|---|---|---|---|---|
| 0 | recommended | 532 | 922 | 329 | 94 | 0.568 | 34.3 |
| 1 | recommended | 531 | 812 | 312 | 94 | 0.535 | 27.2 |
| 2 | recommended | 547 | 907 | 343 | 93 | 0.552 | 27.3 |
| 3 | recommended | 531 | 844 | 313 | 78 | 0.528 | 27.2 |
| 4 | recommended | 547 | 890 | 297 | 79 | 0.541 | 27.2 |
| 5 | recommended | 531 | 891 | 313 | 93 | 0.512 | 27.2 |
| 6 | minimum | 547 | 1016 | 297 | 93 | 0.538 | 27.2 |
| 7 | recommended | 547 | 969 | 312 | 94 | 0.560 | 27.2 |

### no_throttling

| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây |
|---|---|---|---|---|---|---|---|
| 0 | recommended | 547 | 953 | 297 | 94 | 0.533 | 33.9 |
| 1 | recommended | 547 | 922 | 312 | 78 | 0.539 | 27.2 |
| 2 | recommended | 531 | 829 | 297 | 93 | 0.509 | 27.2 |
| 3 | recommended | 547 | 922 | 328 | 94 | 0.509 | 27.2 |
| 4 | recommended | 547 | 953 | 328 | 94 | 0.509 | 27.2 |
| 5 | recommended | 531 | 937 | 313 | 94 | 0.528 | 27.2 |
| 6 | recommended | 516 | 922 | 328 | 94 | 0.541 | 27.2 |
| 7 | minimum | 547 | 985 | 329 | 94 | 0.546 | 27.2 |

### high_priority

| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây |
|---|---|---|---|---|---|---|---|
| 0 | recommended | 531 | 953 | 312 | 93 | 0.518 | 33.8 |
| 1 | recommended | 547 | 875 | 313 | 94 | 0.493 | 27.2 |
| 2 | recommended | 531 | 953 | 313 | 94 | 0.534 | 27.2 |
| 3 | below_minimum | 515 | 2094 | 1094 | 188 | 1.088 | 28.8 |
| 4 | below_minimum | 688 | 4391 | 1484 | 297 | 1.340 | 31.8 |
| 5 | minimum | 688 | 1094 | 297 | 172 | 0.563 | 27.7 |
| 6 | minimum | 531 | 984 | 297 | 94 | 0.550 | 27.2 |
| 7 | recommended | 531 | 922 | 313 | 94 | 0.544 | 27.2 |

### affinity4 (giả lập)

| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây |
|---|---|---|---|---|---|---|---|
| 0 | recommended | 531 | 813 | 312 | 94 | 0.530 | 33.7 |
| 1 | recommended | 531 | 875 | 313 | 94 | 0.536 | 27.1 |
| 2 | recommended | 531 | 812 | 297 | 94 | 0.539 | 27.2 |
| 3 | recommended | 547 | 907 | 328 | 79 | 0.556 | 27.2 |
| 4 | recommended | 531 | 938 | 313 | 93 | 0.526 | 27.2 |
| 5 | recommended | 531 | 813 | 297 | 94 | 0.528 | 27.2 |
| 6 | recommended | 531 | 875 | 313 | 94 | 0.550 | 27.1 |
| 7 | recommended | 531 | 828 | 312 | 94 | 0.547 | 27.3 |

### no_throttling_affinity4 (giả lập)

| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây |
|---|---|---|---|---|---|---|---|
| 0 | recommended | 532 | 906 | 328 | 79 | 0.544 | 33.8 |
| 1 | recommended | 531 | 891 | 312 | 94 | 0.540 | 27.4 |
| 2 | recommended | 562 | 906 | 312 | 94 | 0.506 | 27.2 |
| 3 | recommended | 531 | 906 | 297 | 94 | 0.548 | 27.2 |
| 4 | recommended | 531 | 937 | 313 | 94 | 0.517 | 27.1 |
| 5 | recommended | 532 | 844 | 312 | 94 | 0.552 | 27.2 |
| 6 | recommended | 531 | 906 | 313 | 94 | 0.528 | 27.2 |
| 7 | recommended | 532 | 890 | 312 | 94 | 0.542 | 27.2 |

## Lựa chọn (đúng thứ tự L1-L3 của plan)

- L1 no_throttling: S=1.11 (≤1.5: True); S(default)=1.15 (≥2.0: False); 8 lượt cùng mức: False -> không đạt
- L1 high_priority: S=5.00 (≤1.5: False); S(default)=1.15 (≥2.0: False); 8 lượt cùng mức: False -> không đạt
- L2/L3 G0 trên default: khớp 88% (≥90%: False); thời gian ước tính 28 s (≤90: True)
- L2/L3 G1 trên default: khớp 71% (≥90%: False); thời gian ước tính 56 s (≤90: True)
- L2/L3 G2 trên default: khớp 100% (≥90%: True); thời gian ước tính 84 s (≤90: True)

## Kết luận

- L1 (thiết lập tiến trình): **không áp thiết lập nào**.
- L2/L3 (phép gộp, trên `default`): **G2**.
