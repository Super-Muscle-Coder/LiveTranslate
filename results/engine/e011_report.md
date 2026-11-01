# E-011 — báo cáo (01/11/2026)

## Đã sửa
`engine/workflows/capture_audio/services.py`:
- `_track_digital_silence`: khi khối có mẫu khác 0 đến sau một `mic_silent`, phát đúng một `mic_recovered` (detail `None`), rồi đặt lại trạng thái. Không có `mic_silent` trước đó thì không phát gì.
- `_on_device_lost`: đặt lại `_zero_run_ms` và `_silent_notified`, để sau khi mở lại chỉ có một `mic_recovered` (của `_try_reopen`).
- Khối checkpoint: thêm EXP-004, `last_updated_by: coding-agent@2026-11-01#E011`.

Không đổi hợp đồng, ngưỡng, mã notice hay tên sự kiện nhật ký. Không sửa test cũ. Không sửa ngoài `engine/`.

## Test
Tệp mới `engine/tests/capture_audio/test_capture_audio_silence_recovery.py` (T1-T6). `capture_audio`: 81 passed + 1 skipped (2 lần).

Cả bộ engine ×3, `PYTHONUTF8=1`:
```
2156 passed, 37 skipped, 1 warning, 1 error in 114.57s
2156 passed, 37 skipped, 1 warning, 1 error in 114.04s
2156 passed, 37 skipped, 1 warning, 1 error in 114.40s
```
(trước phiên 2150 + 37 skipped; +6 test mới.)

**1 error, không do E-011:** `engine/tests/web/test_ws_subtitles.py::test_a_replaced_connection_finishing_does_not_free_the_slot_of_its_replacement` lỗi ở teardown của `conftest.py:28` ("tests changed the real data root C:\Users\A\AppData\Local\LiveTranslate"): các tệp `webview2\EBWebView\...` đổi giờ vì ứng dụng LiveTranslate đã cài đang chạy trên máy. Test chính của nó qua (63 passed ở lần chạy riêng). Cần chạy lại khi đã tắt ứng dụng đã cài; tôi chưa làm.

## Phép cắn
| # | Sửa tạm | Kết quả |
|---|---|---|
| a | bỏ lệnh phát `mic_recovered` | bị bắt: T1, T3 đỏ (+1 error teardown) |
| b | phát ở mọi khối có tiếng | bị bắt: 7 test đỏ (T1-T5 và khác) |
| c | bỏ đặt lại ở `_on_device_lost` | bị bắt: T4 đỏ |
| d | phát khi chưa có `mic_silent` | bị bắt: T2 đỏ |

Đã hoàn lại `services.py` sau mỗi phép (diff với bản gốc trống).

## check_scope (`wave17.toml`)
`ok: true`, làn E-011: 2 tệp (M services.py, A test mới); không ngoài làn, không cấm. (Tệp báo cáo này được tạo sau lần chạy đó.)

## Chưa kiểm
- Máy ngủ/thức thật (chủ dự án kiểm tay trên bản dựng sau U-006).
- Câu "Micro đã kết nối lại." hơi lệch nghĩa với trường hợp im lặng (thuộc ui, U-006).
- Bộ engine sạch hoàn toàn (không error teardown), vì ứng dụng đã cài đang chạy.
