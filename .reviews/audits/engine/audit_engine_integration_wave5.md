# Audit tích hợp đợt 5 — E-008 ∥ U-001

Orchestrator · 24/10/2026 · **Kết luận: Đạt.** Lần đầu toàn chuỗi chạy từ đầu đến cuối qua giao diện thật: engine web, hiệu chuẩn, phiên dịch thật, WebSocket, trang giao diện đã biên dịch trong Chromium thật.

## 1. Phạm vi và cách làm

- **Cây gộp:** engine sau E-008, cộng `ui/dist` do Orchestrator tự build từ mã U-001.
- **Engine:** `--mode web` thật (`--no-browser`). Probe phần cứng Windows được thay bằng probe Linux trong kịch bản của Orchestrator (`/tmp/audit/probe/run_web.py`); còn lại là mã thật.
- **Đầu vào thật:** bốn gói thật. Đoạn hiệu chuẩn và tệp phiên ghép từ `test_wavs` của nhà phát hành, không tạo âm thanh.
- **Trình duyệt:** Chromium thật (Playwright) mở đúng URL engine in ra, kèm fragment.

## 2. Kết quả

| Kiểm | Kết quả |
|---|---|
| Thanh địa chỉ sau khi tải | không còn fragment, không còn token |
| Lưu trữ trình duyệt | `localStorage` rỗng; `sessionStorage` = `lt.api`, `lt.client_id`, `lt.token` |
| Trạng thái trang | "Đã kết nối"; độ lệch đồng hồ −4 ms, khứ hồi 6 ms |
| Trình tự máy | start 503 → assess không có đoạn mẫu 404 → assess 200 (47 s, `minimum`) → assess lần hai 0,0 s → start 200 → assess `force` khi đang chạy 409 |
| Phiên vi→en (14,7 s, theo thời gian thực) | giao diện nhận **23 khung** (`seq` cuối 23, 0 khung sai hợp đồng); nhật ký engine có đúng **23 `ui_rendered`** và 3 `clock_offset_estimated` |
| Bảo mật | token không có trong nhật ký engine, không có trong console (0 dòng console) |
| Tắt engine | mã thoát 0 |
| `check_scope.py --lanes-file wave5.toml check` (agent chạy trên Windows) | 61 tệp U-001 đều trong `allow`; một tệp E-008 ngoài `allow`: `test_translate_live_contract.py` (lỗi plan, F5 audit E-008) |

## 3. Hai làn không chạm nhau

- U-001 không đọc `engine/workflows/**`.
- E-008 không ghi `ui/`.
- Giao diện gọi đúng các điểm hợp đồng mà engine phục vụ; mọi khung WebSocket qua được bộ kiểm hình dạng của giao diện.

## 4. Chuyển tiếp

- E-008 F1 (gộp số đo hiệu chuẩn) là điều kiện cho E-009.
- U-001 F1-F3 và N1-N2 cho U-002.
- Đợt kế: **E-009 ∥ U-002** (`.plans/lanes/wave6.toml`).
