# Plan phiên 018 — engine (E-011: cảnh báo "micro im lặng" phải tự gỡ khi tiếng trở lại)

Mã trong roadmap: E-011 · Soạn: Orchestrator, 01/11/2026 · Bản 1.0 · Trạng thái: chính thức

> **Đợt 17 (01/11):** đợt vá lỗi sau kiểm tay bản giao `70147a1`. Một làn (E-011). Ước 1-2 giờ.

**Căn cứ:** `audit_release_candidate_20261101.md` phát hiện **F-1**; chẩn đoán thật của chủ dự án 01/11 (Orchestrator đã đọc); hợp đồng **1.2.0, không đổi**; `CLAUDE.md` quy ước 2, 4, 6, 11; điều cấm 3, 11.

## Bối cảnh (đã xác minh, không cần điều tra lại)

Chủ dự án cho máy ngủ giữa phiên rồi đánh thức: tab Phụ đề hiện cảnh báo "Micro đang im lặng… quyền micro của Windows" kèm hướng dẫn cấp quyền, **dù micro và quyền vẫn tốt và phụ đề vẫn ra**. Tái hiện 2/2 lần.

Bằng chứng trong nhật ký phiên `s20261101T020549-3de6` (sự kiện `publish.message_sent`, detail `notice:<mã>`):
- 09:05:55 câu cuối trước khi ngủ; 09:07:12 máy thức (lượt `clock_offset_estimated` đầu tiên sau 77 s); `stream_ms` chỉ tăng ~9 s trong 77 s đồng hồ: luồng âm thanh dừng lúc ngủ.
- **09:07:14.719 `notice:mic_silent`** (seq 5), 1,8 s sau khi thức.
- 09:07:22 và 09:07:33 hai câu nói được nhận dạng và dịch bình thường. **Không có thông báo nào sau `mic_silent`**, nên giao diện giữ cảnh báo mãi.

Nguyên nhân trong mã `engine/workflows/capture_audio/services.py`:
- `_track_digital_silence` phát `mic_silent` khi thiết bị trả **toàn số 0** liên tục ≥ `digital_silence_notice_ms` (2000). Sau khi máy thức, Windows trả vài giây toàn 0 trong lúc làm mới thiết bị: điều kiện đúng, cảnh báo đúng lúc đó.
- Khi khối có tiếng trở lại, hàm chỉ đặt lại `_zero_run_ms` và `_silent_notified`, **không báo gì**. Đây là lỗi.
- Giao diện (không sửa trong phiên này, Orchestrator đã đọc `ui/src/logic/workflows/show_subtitles/`): mỗi notice mới thay notice cũ; `mic_recovered` có `guide: null`, chữ "Micro đã kết nối lại." Vậy chỉ cần engine phát `mic_recovered` là cảnh báo và hướng dẫn quyền tự biến mất. **Không cần sửa ui.**

`mic_recovered` đã có trong `notice_code` của hợp đồng 1.2.0: không thêm mã, trường hay tên sự kiện nhật ký nào.

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave17.toml`, làn `E-011`. **Được ghi:** `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và tệp **mới** `results/engine/e011_*`.
- Thực tế chỉ cần sửa `engine/workflows/capture_audio/services.py` (và khối checkpoint của nó) cùng test trong `engine/tests/`. Sửa tệp khác phải ghi lý do trong báo cáo.

## Ràng buộc

- Không đổi: hợp đồng, `digital_silence_notice_ms`, mọi ngưỡng, hành vi với nguồn tệp WAV, đường mất/mở lại thiết bị (trừ điểm nêu ở Việc 1.3).
- Không thêm `log_event_names` mới (thêm tên là thay đổi hợp đồng). Thông báo đã được ghi qua `publish.message_sent` sẵn.
- Không sửa test cũ hay ngưỡng cho qua. Không `pip`. Không `git add/commit/push/stash/checkout/reset/clean`.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan này; `.plans/lanes.md` mục 2.
2. Skill WCA `SKILL.md`, `04`, `06`, `07`.
3. `engine/workflows/capture_audio/` (cả 5 tệp, khối checkpoint đầu `services.py`), `configs.toml`; test hiện có của `capture_audio` trong `engine/tests/`.

## Việc 1 — Phát `mic_recovered` khi tiếng trở lại sau `mic_silent`

1. Trong `_track_digital_silence`: nếu `_silent_notified` đang `True` và khối hiện tại có mẫu khác 0, phát **đúng một** `mic_recovered` (detail `None`), rồi đặt lại trạng thái như hiện nay.
2. Không phát gì khi không có `mic_silent` trước đó (khoảng toàn 0 ngắn hơn ngưỡng rồi có tiếng: im lặng như cũ).
3. Mất thiết bị (`_on_device_lost`): đặt lại `_zero_run_ms = 0` và `_silent_notified = False`, để sau khi mở lại chỉ có **một** `mic_recovered` (của đường mở lại hiện có), không phát thêm lần thứ hai từ đường im lặng.
4. Cập nhật khối checkpoint đầu `services.py` (mục quyết định: lý do, căn cứ F-1).

## Việc 2 — Test và phép cắn

Test mới (dùng backend giả và đồng hồ giả có sẵn trong test `capture_audio`, không cần micro thật):

| # | Kịch bản | Kỳ vọng |
|---|---|---|
| T1 | Toàn 0 ≥ 2000 ms rồi một khối có tiếng | Thứ tự notice: `mic_silent`, `mic_recovered`, mỗi cái đúng một lần |
| T2 | Toàn 0 < 2000 ms rồi có tiếng | Không notice nào |
| T3 | Hai đợt im lặng dài cách nhau bằng tiếng | `mic_silent`, `mic_recovered`, `mic_silent`, `mic_recovered` |
| T4 | Im lặng dài (`mic_silent`) → mất thiết bị → mở lại → có tiếng | `mic_silent`, `mic_lost`, `mic_recovered`, **không** có `mic_recovered` thứ hai |
| T5 | Tiếng liên tục | Không `mic_silent`, không `mic_recovered` |
| T6 | Nguồn tệp WAV có đoạn toàn 0 dài | Hành vi như trước (không đổi) |

Phép cắn (sửa tạm, chạy test, hoàn lại; ghi kết quả từng phép): (a) bỏ lệnh phát `mic_recovered`; (b) phát `mic_recovered` ở mọi khối có tiếng; (c) bỏ đặt lại trạng thái ở `_on_device_lost`; (d) phát khi chưa có `mic_silent`. Mỗi phép phải làm ít nhất một test đỏ.

## Kiểm và báo cáo

1. Bộ test engine đầy đủ **3 lần**, `PYTHONUTF8=1`: dán dòng tổng kết từng lần (trước phiên: 2150 passed + 37 skipped).
2. Bảng phép cắn (a)-(d).
3. `check_scope --lanes-file .plans\lanes\wave17.toml check`.
4. Báo cáo ngắn `results/engine/e011_report.md`: đã sửa gì, số test, phép cắn, chưa kiểm.
5. **Chưa kiểm** (ghi đúng như vậy): máy ngủ/thức thật (chủ dự án kiểm tay trên bản dựng sau U-006); câu "Micro đã kết nối lại." hơi lệch nghĩa với trường hợp im lặng (thuộc ui, U-006 xử lý).

## Dừng và báo khi

- Cần sửa ngoài `engine/**` hoặc cần thêm mã notice, trường, tên sự kiện.
- Test cũ của `capture_audio` mâu thuẫn với Việc 1 (ví dụ có test khẳng định không phát gì sau im lặng): dừng, dán test đó.
