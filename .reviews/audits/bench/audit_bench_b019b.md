# Audit B-019b (đo lại cổng A2 sau E-029, bộ dev, cờ bật), 23/11/2026

**Kết luận: PASS, mở được S-025b.**

## Đã kiểm
- **4 lượt chạy sạch:** đều `source_ended`, không mã lỗi, `chunks_dropped` 0.
- **Test bench:** 247 ×3 và 906 + 11 skipped ×3, đúng mốc.
- **V2 chạy trên engine thật:** đếm theo `stream_ms` có vi 5, en 55, ru 70, en-l2vi 33 lần; ở B-019 cả bốn bộ đều 0. Đây là bằng chứng trực tiếp rằng giá trị mặc định trong `configs.toml` có hiệu lực, đúng điểm audit E-029 còn để ngỏ.
- **Đếm theo `stream_ms` là đúng.**
  - Agent viết "engine chậm hơn thời gian thực", câu này dễ hiểu sai. Thực tế là quyết định chốt đến khoảng 1 s theo đồng hồ tường sau `forced_cut`, vì phải chờ ASR giải mã xong đoạn khoảng 8 s.
  - Engine không tụt sau dòng âm thanh: `chunks_dropped` 0, và độ trễ chốt p50 không tăng.
- **Hướng thay đổi khớp dự đoán S-026** (số mức thời gian; S-025b tính số mức chữ):

| Bộ | Cắt vụn (B-019 → B-019b) | F1 thời gian | `finalize_ms` p95 |
|---|---|---|---|
| vi | 0,163 → 0,156 | | 4407 → 3969 ms |
| en | 0,054 → **0,036** (nền 0,045) | | 5578 → 5375 ms |
| ru | 0,040 → 0,021 | 0,591 → 0,562 | 5140 → 4703 ms |
| en-l2vi | 0,079 → 0,067 | | 6531 → 6266 ms |

  F1 thời gian của ru giảm, đúng chiều mô phỏng (−0,04).

## Ghi chú
1. **Máy vẫn không yên.** Tải nền trên 15 % lúc bắt đầu cả 4 lượt, và lượt en-l2vi có thể trùng lúc chủ dự án dùng máy. Độ trễ đo được ở đây là số bất lợi. Nếu G4/G5 trượt sát ngưỡng ở S-025b thì phải đo lại trên máy yên.
2. **Hai bộ tệp chỉ mục.** Tệp `_stream` là bản chuẩn; tệp không hậu tố chỉ có số V2 theo đồng hồ tường. S-025b phải dùng tệp `b019b_log_index_stream.json`.
3. **RAM một làn** gần như không đổi so với B-019: đỉnh working set 1,03–1,67 GB. G10 ba làn vẫn chưa kiểm.
