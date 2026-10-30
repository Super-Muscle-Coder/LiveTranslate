# Báo cáo che cửa sổ (E-009d)

Máy: 12th Gen Intel(R) Core(TM) i5-12450HX, 12 luồng logic, nguồn điện `ac`; Windows-10-10.0.26300-SP0; Python 3.11.9; sherpa-onnx 1.13.8, ctranslate2 4.8.3, numpy 1.26.4.

## Pha A — tái hiện

| Điều kiện | Phân bố mức | Trung vị decode en (ms) | Tỷ lệ so chuẩn | S | Khác mức chuẩn | finalize en trung vị (ms) | Phần bận trên nhân E | Giây/lần |
|---|---|---|---|---|---|---|---|---|
| W-V | recommended 5 | 312 | 1.00 | 1.05 | 0/5 | 953 | 0.40 | 81.7 |
| W-O | recommended 5 | 312 | 1.00 | 1.10 | 0/5 | 1016 | 0.41 | 81.5 |
| W-M | recommended 5 | 313 | 1.00 | 1.00 | 0/5 | 953 | 0.39 | 81.5 |
| C-V | recommended 5 | 312 | 1.00 | 1.10 | 0/5 | 891 | 0.40 | 81.8 |
| C-O | recommended 3, minimum 2 | 313 | 1.00 | 1.10 | 2/5 | 1000 | 0.48 | 81.8 |
| N | recommended 5 | 312 | - | 1.10 | -/5 | 938 | 0.44 | 81.7 |

## Điều kiện dừng Pha A

**Không điều kiện nào tái hiện được -> dừng và báo.**

### W-V

| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây | điều tiết (StateMask) |
|---|---|---|---|---|---|---|---|---|
| 0 | recommended | 531 | 953 | 297 | 94 | 0.552 | 87.7 | 0 |
| 1 | recommended | 578 | 859 | 312 | 94 | 0.537 | 80.2 | 0 |
| 2 | recommended | 532 | 1078 | 297 | 94 | 0.565 | 80.2 | 0 |
| 3 | recommended | 547 | 1094 | 313 | 109 | 0.580 | 80.2 | 0 |
| 4 | recommended | 547 | 922 | 313 | 94 | 0.556 | 80.2 | 0 |

### W-O

| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây | điều tiết (StateMask) |
|---|---|---|---|---|---|---|---|---|
| 0 | recommended | 547 | 1016 | 313 | 94 | 0.556 | 87.0 | 0 |
| 1 | recommended | 547 | 1046 | 312 | 94 | 0.569 | 80.1 | 0 |
| 2 | recommended | 532 | 1031 | 328 | 94 | 0.553 | 80.2 | 0 |
| 3 | recommended | 547 | 860 | 312 | 94 | 0.541 | 80.2 | 0 |
| 4 | recommended | 547 | 844 | 297 | 109 | 0.550 | 80.2 | 0 |

### W-M

| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây | điều tiết (StateMask) |
|---|---|---|---|---|---|---|---|---|
| 0 | recommended | 547 | 1047 | 312 | 93 | 0.543 | 86.6 | 0 |
| 1 | recommended | 547 | 953 | 312 | 94 | 0.545 | 80.3 | 0 |
| 2 | recommended | 547 | 1109 | 313 | 93 | 0.542 | 80.3 | 0 |
| 3 | recommended | 546 | 938 | 313 | 94 | 0.562 | 80.2 | 0 |
| 4 | recommended | 532 | 890 | 313 | 94 | 0.547 | 80.3 | 0 |

### C-V

| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây | điều tiết (StateMask) |
|---|---|---|---|---|---|---|---|---|
| 0 | recommended | 547 | 890 | 312 | 94 | 0.562 | 86.6 | 0 |
| 1 | recommended | 547 | 891 | 313 | 109 | 0.559 | 80.3 | 0 |
| 2 | recommended | 531 | 891 | 297 | 110 | 0.547 | 80.5 | 0 |
| 3 | recommended | 547 | 969 | 312 | 109 | 0.554 | 81.1 | 0 |
| 4 | recommended | 578 | 1265 | 328 | 110 | 0.563 | 80.5 | 0 |

### C-O

| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây | điều tiết (StateMask) |
|---|---|---|---|---|---|---|---|---|
| 0 | recommended | 532 | 1000 | 312 | 94 | 0.550 | 87.0 | 0 |
| 1 | minimum | 563 | 1047 | 312 | 94 | 0.560 | 80.5 | 0 |
| 2 | minimum | 547 | 1141 | 343 | 110 | 0.596 | 80.4 | 0 |
| 3 | recommended | 547 | 875 | 313 | 94 | 0.540 | 80.5 | 0 |
| 4 | recommended | 531 | 906 | 313 | 94 | 0.525 | 80.4 | 0 |

### N

| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây | điều tiết (StateMask) |
|---|---|---|---|---|---|---|---|---|
| 0 | recommended | 547 | 891 | 297 | 94 | 0.542 | 86.7 | 0 |
| 1 | recommended | 563 | 938 | 312 | 109 | 0.549 | 80.4 | 0 |
| 2 | recommended | 547 | 922 | 313 | 109 | 0.545 | 80.4 | 0 |
| 3 | recommended | 547 | 1156 | 312 | 109 | 0.587 | 80.9 | 0 |
| 4 | recommended | 547 | 1172 | 328 | 109 | 0.576 | 80.2 | 0 |

## Kết luận Pha A (E-009d) — KHÔNG tái hiện được -> dừng và báo

Dữ liệu: `results/engine/e009d_runs.jsonl` (nhãn `phaseA`, 6 điều kiện x 5 lần đo, 80-88 s mỗi lần, cắm sạc, ~64 phút, không lần nào hủy).

- Trung vị `decode_ms` đoạn en là **312-313 ms ở cả 6 điều kiện** (W-V, W-O, W-M, C-V, C-O, N); tỷ lệ so chuẩn 1,00; S 1,00-1,10. Lỗi của chủ dự án là 1000-1780 ms (x3-x6).
- Phân bố mức: 5/5 `recommended` ở W-V, W-O, W-M, C-V, N. Riêng C-O có 2/5 `minimum` (finalize 1040 và 1118 ms, `decode` vẫn ~313 ms): là nhiễu gần ngưỡng của finalize (như lần 5 của chủ dự án và F3 của E-009c), không phải hạ tốc độ. Tiêu chí tái hiện cần cả tỷ lệ >= 1,5 lẫn khác mức ở >= 3/5 lần: không điều kiện nào qua. **R không tồn tại; Pha B (M1-M4) không chạy** (plan: không tự thêm điều kiện).
- Trạng thái điều tiết đọc trực tiếp từ tiến trình thông dịch viên thật (không phải bộ chuyển tiếp của venv): `ControlMask = 0`, `StateMask = 0` ở mọi lần đo, kể cả W-O và W-M. Không có dấu hiệu Windows đặt điều tiết tường minh.
- `core_share` (H-B): phần bận trên 4 nhân E (hệ thống) dao động 0,18-0,59 ở MỌI điều kiện, kể cả chuẩn W-V và N, mà `decode` không đổi. Không có liên hệ giữa nhân E và độ chậm trong dữ liệu này.
- W-M: cửa sổ thật sự thu nhỏ (`iconic = true`). W-O: `visible = true, iconic = false` (cửa sổ chủ vẫn "hiện" theo API; công cụ không có cách đọc trạng thái bị che của DWM, nên việc cửa sổ phủ che kín chỉ được bảo đảm bằng thiết kế: topmost, đen, toàn màn hình chính).

Về giả thuyết: **H-A** (EcoQoS do cửa sổ bị che/thu nhỏ) và **H-C** (phụ thuộc kiểu cửa sổ chủ) — bằng chứng CHỐNG trong điều kiện này (W-O, W-M, C-O không chậm). **H-B** (nhân E) — chống, như trên. **H-D** — chưa kết luận. Điểm khác giữa phép thử tay của chủ dự án và công cụ, mà plan không cho thêm điều kiện: (1) ở phép thử tay, `assess` do **giao diện web trong trình duyệt** gọi, trình duyệt phóng to ở trước (đang vẽ trang, giữ WebSocket) chứ không phải một cửa sổ phủ đen; (2) công cụ gọi `assess` bằng HTTP trực tiếp; (3) chủ dự án có các ứng dụng khác chạy. Nếu lỗi do tải của trình duyệt/ứng dụng ở trước cạnh tranh CPU với luồng nhận dạng `asr_threads = 1` thì cửa sổ phủ đen không dựng lại được. Orchestrator và chủ dự án cần quyết có thêm điều kiện (trình duyệt thật ở trước chạy giao diện) hay không.
