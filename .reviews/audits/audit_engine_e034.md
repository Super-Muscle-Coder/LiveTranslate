# Audit E-034 (wave 97b): bộ đệm trước cho làn đóng cổng (D19)

> Orchestrator, 28/11/2026. Plan: `.plans/engine/session044_plan.md`. Hợp đồng 2.8.0, bản làm rõ 28/11.

## 1. Kiểm lại

- **Tệp đổi.** Chỉ nằm trong `recognize_speech`: `configs.toml` (`pre_roll_ms = 600`), `entities.py`, `services.py`, cùng các test. Không đụng workflow khác, không sửa hợp đồng.
- **Mtime.** Tệp sửa cuối là `services.py` lúc 13:37:57,9 UTC (cập nhật checkpoint). Lần chạy cuối thứ 1 bắt đầu lúc 13:37:58 UTC (20:37:58 giờ VN), sau lần sửa. Lần chạy bị bỏ dở trước khi cập nhật checkpoint vẫn được giữ, đặt tên `e034_final_aborted_before_checkpoint.log`. Hợp lệ.
- **Đuôi log.** Ba lần chạy đều `2788 passed, 6 skipped`, mỗi lần khoảng 33 phút. 6 skip gồm 3 test cần phần cứng hoặc cửa sổ thật, và 3 test đo chỉ chạy khi bật `LT_D19_MEASURE=1`: D19 của E-033, phép quét bộ đệm và phép đo làn cũ của E-034.
- **Thư mục tạm `_g1_work`:** đã chuyển ra `E:\LiveTranslate_work\e034_g1_work\`, không còn trong kho.

## 2. Kết quả

| Mục | Kết quả |
|---|---|
| Mặc định | `pre_roll_ms = 600`, là giá trị nhỏ nhất đạt quy tắc "trung vị từ mất ≤ 5 % với mọi Δ ≤ giá trị, ở cả vi và en" |
| Hiệu quả | vi, Δ = 500 ms: số từ mất giảm từ 37,5 % xuống 0 % |
| G1 | `full` và `sim4`, mỗi cấu hình chạy với bộ đệm 0 và 600 ms: 0 câu mất, 0 câu lẫn làn. p95 chuyển làn tối đa 31 ms (mốc 32–47 ms) |
| Làn cũ | Số từ làn A chốt sau lệnh chuyển giữa câu giữ nguyên ở mọi giá trị bộ đệm, đúng như dự kiến vì F1 không đụng làn A. Ghi vào UNSOLVED của checkpoint và là giới hạn L4 của 5.0.0 |
| RAM | Đỉnh commit tăng khoảng 2,7–2,9 MB, vượt kỳ vọng < 1 MB nhưng nằm trong dao động 12–18 MB giữa các lần chạy. **Chấp nhận**: không đáng kể so với đỉnh khoảng 4,9 GB |
| Test mới | 10 test trong `test_pre_roll.py`: giới hạn vòng đệm, giá trị 0 cho kết quả giống hệt cũ, thứ tự và `stream_ms`, bắt đầu giữa dòng, cổng đóng mở liên tục, cổng null, dừng phiên, không ghi ra đĩa. Có phép cắn |

## 3. Quyết định về ba test cũ trong `test_lanes.py`

- **Hiện tượng:** ba test kiểm hành vi cũ "làn đóng cổng bỏ âm thanh" bị đỏ. Hai test lệch đúng 600 ms; test thứ ba thấy VAD làn mới nhận thêm đúng 600 ms âm thanh.
- **Quyết định:** đây là thay đổi hành vi có chủ ý theo bản làm rõ hợp đồng ngày 28/11, **không phải nới test**. Với `pre_roll_ms = 0` cả ba vẫn qua.
- **Cách sửa:**
  - Ghim `pre_roll_ms = 0` cho ba test cũ, giữ nguyên mọi assert.
  - Thêm ba bản đối chiếu với 600 ms, kỳ vọng chính xác:
    - câu mở lại bắt đầu ở 1800 ms;
    - phiên tiếp tục bắt đầu ở 7200 ms, phần đệm số 0 bằng 0;
    - VAD làn mới nhận các khối 20..39 (phần đệm) rồi 40..59, không trùng mẫu; làn cũ nhận 0..39 đúng thứ tự.
  - Phép cắn: chạy bản đối chiếu với 0 ms thì ra 2400, 7800 và 40..59, đều sai kỳ vọng.

## 4. Kết luận

**E-034 đạt.** D19 đã xử lý trong 5.0.0. Còn L4 (làn cũ chốt các từ đầu câu thành chữ sai ngôn ngữ) là giới hạn đã biết.
