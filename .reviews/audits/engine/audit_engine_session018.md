# Audit E-011 (phiên engine 018) — 01/11/2026

**Kết luận: Đạt có điều kiện → ĐẠT (điều kiện đã đóng 01/11 lúc 13:30).** Điều kiện là một lượt bộ test engine đầy đủ sạch (mục 4).

## 1. Đối chiếu plan
- Mã `capture_audio/services.py` đúng Việc 1: `_track_digital_silence` phát `mic_recovered` một lần khi có mẫu khác 0 sau `mic_silent`; `_on_device_lost` đặt lại `_zero_run_ms`/`_silent_notified`. Orchestrator đọc trực tiếp (dòng 321-338).
- Không thêm mã notice, tên sự kiện, ngưỡng; test T1-T6 đúng bảng plan; không sửa test cũ (theo báo cáo; chưa tự đối chiếu git diff).

## 2. Tự chạy lại (Orchestrator, môi trường Linux của Orchestrator, bản sao đúng tệp trên máy chủ dự án)
- `tests/capture_audio`: **81 passed, 1 skipped** — khớp báo cáo.
- Phép cắn tự làm lại, bản gốc được khôi phục sau mỗi phép:
  | Phép | Kết quả |
  |---|---|
  | a bỏ phát | 2 đỏ (T1, T3) |
  | b phát ở mọi khối có tiếng | 7 đỏ (T1-T5 + 2 test cũ) |
  | c bỏ đặt lại ở device_lost | 1 đỏ (T4) |
  | d phát khi chưa có mic_silent | 1 đỏ (T2) |
  | đối chứng bản gốc | 81 passed |
  Khớp báo cáo (b: báo cáo ghi 7 đỏ, đúng).

## 3. Chưa tự kiểm được
- Bộ engine đầy đủ (2156 passed) và `check_scope`: Orchestrator không có môi trường Windows đầy đủ; số này vẫn là lời khai.
- Máy ngủ/thức thật: chủ dự án kiểm tay sau U-006.

## 4. Điều kiện
Báo cáo có 1 error teardown ở `tests/web/test_ws_subtitles.py::test_a_replaced_connection_finishing_does_not_free_the_slot_of_its_replacement` ("tests changed the real data root"), cả 3 lượt. Giải thích (ứng dụng đã cài đang chạy ghi vào `webview2\...`) hợp lý và E-011 chỉ chạm `capture_audio`, nhưng chưa có lượt sạch. Đóng điều kiện: tắt Live Translate đã cài, chạy lại bộ engine đầy đủ một lần, dán dòng tổng kết (kỳ vọng 2156 passed + 37 skipped, 0 error).

## 5. Chuyển tiếp
- Câu "Micro đã kết nối lại." lệch nghĩa với trường hợp im lặng → U-006 (nên đổi chữ, ví dụ "Micro đã có tiếng trở lại.", cần xem `guide:null` và hợp đồng chỉ cho đổi chữ ở ui).

## 6. Đóng điều kiện
Chủ dự án tắt ứng dụng đã cài và chạy `pytest engine -q` với `PYTHONUTF8=1`: **2156 passed, 37 skipped, 1 warning (httpx/starlette), 0 error, 111,08 s** (dán nguyên văn trong phiên Orchestrator). Khớp báo cáo agent; error teardown cũ quả là do ứng dụng cài đặt đang chạy. Kết luận cuối: **Đạt**.
