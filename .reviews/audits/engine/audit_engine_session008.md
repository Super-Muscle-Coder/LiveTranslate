# Audit phiên 008 — engine (E-007b: WebSocket phụ đề, `render_ack`, `clock_probe`, ghim thư viện)

Orchestrator · 24/10/2026 · Bản cuối · **Kết luận: Đạt** (hai phát hiện nhẹ F1, F2 chuyển E-008; không điều kiện chặn).

Nguyên tắc: lời báo cáo của agent là lời khai; mọi số dưới đây do Orchestrator tự chạy lại trên Linux (Python 3.11, 2 nhân logic) với 39 tệp agent gửi, đặt trên cây E-007a đã audit.

## 1. Phạm vi đã đối chiếu

`cross_cutting/web_server/{subtitles_ws.py, app.py, launcher.py, config.py, routes.py}`, `workflows/publish_subtitles/{routers,services,entities}.py`, `main.py`, `configs/engine.toml`, `requirements*.txt`, `README_dev.md`, 12 tệp test. `check_scope` trên Windows do agent chạy (không tái hiện được ở đây: chưa kiểm).

## 2. Số tự chạy lại

| Phép đo | Kết quả |
|---|---|
| Làn E-007b (web, publish_subtitles, main, contract) | **768 passed ×3** |
| Cả bộ engine | **1475 passed + 21 skipped ×3** |
| `check_contract.py` (chạy trong `.contracts/`) | 0 lỗi |
| Venv sạch từ `requirements.txt` | khớp từng ghim; `wsproto 1.3.2` chỉ kéo `h11`; không `websockets` |

## 3. Thăm dò thật (không qua test của agent)

- Máy chủ thật + client WebSocket thật: bắt tay đúng; thiếu/sai/trùng khóa truy vấn → HTTP 400 `ERR_VALIDATION` trước `accept`; sai token/Host/Origin → 403 trước `accept`, không đăng ký; đủ 16 giao diện, giao diện thứ 17 bị từ chối; đăng ký lại cùng `client_id` đóng kết nối cũ (1000); khung > 4096 B → 1009; `render_ack` đúng → đúng một `ui_rendered` (`count=seq`); `render_ack` sai hình/sai `client_id` bị bỏ, kết nối giữ; tắt máy chủ đóng mọi kết nối 1001 rồi mới dừng; `POST /clock/probe` đúng dấu `client − engine`.
- Chromium thật: trang từ origin lạ mở `WebSocket` tới cổng engine kèm token đúng → **bị chặn** (Origin); không token → 403.
- Giả thuyết "`pump.join` làm treo tắt máy khi người nhận kẹt": bác bỏ (người nhận kẹt bị đóng 1013 sau `ws_send_timeout_s`, tắt máy không chờ).

## 4. F4 (khóa toàn cục khi ghi nhật ký) — đo lại, chỉ so tương đối (Linux, 2 nhân)

2000 câu chốt, `EventLog` thật trên đĩa, người nhận chậm ngủ 5 ms/tin:

| Cấu hình | p50 | p99 | max |
|---|---|---|---|
| trong tiến trình, 1 người nhận | 0,053 | 0,119 | 0,418 ms |
| trong tiến trình, 8 (4 chậm) | 0,084 | 0,276 | 1,268 ms |
| WebSocket uvicorn+wsproto, 8 (4 chậm) | 0,046 | 3,105 | 8,990 ms |
| đối chứng 8 không chậm (WS) | 0,070 | 0,562 | 2,246 ms |
| đối chứng 0 người nhận | 0,067 | 0,131 | 0,809 ms |

Kết luận: người nhận chậm **không** kéo thời gian phát; đuôi (p99 vài ms) đến từ vòng sự kiện Python và lịch luồng trên 2 nhân, cùng bậc với đối chứng. Khớp tuyên bố của agent về xu hướng; số tuyệt đối khác (máy khác). Cái "120 ms ngoại lệ" agent nêu không tái hiện (max 9 ms trong 3 lần chạy).

## 5. Phép cắn (Orchestrator tự viết, 26 + 1 ghép)

22/26 bị bắt. 4 sống:

| Mã | Phép cắn | Phân loại |
|---|---|---|
| W02 | `last_seq` cho phép số âm ở lớp WS | **Tương đương**: `Router.subscribe` cũng từ chối số âm (hai lớp) |
| W06 | bỏ kiểm cỡ khung ở `subtitles_ws.py` | **Dư thừa có chủ đích**: uvicorn `ws_max_size` đóng 1009 trước |
| L03 | bỏ `ws_max_size` ở launcher | Như trên (lớp ứng dụng bắt thay) |
| W06+L03 ghép | bỏ cả hai | **Bị bắt** (`test_a_frame_over_ws_max_message_bytes…`): hai lớp đều được khóa chung |
| L04 | bật `ws_per_message_deflate` | **Sống thật**: không test nào khóa việc tắt nén (F2) |

## 6. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | Nhẹ | `README_dev.md` dòng 12-14 hỏng (lệnh cài đặt bị cắt/nối sai) | E-008 Việc 6 sửa |
| F2 | Nhẹ | Không test khóa `ws_per_message_deflate=False` (nén tin có thể làm tăng bề mặt tấn công; hiện bị chặn bởi giới hạn cỡ) | E-008 thêm một test hình thức tối thiểu trên cấu hình uvicorn |
| N1 | Ghi chú | Cảnh báo `StarletteDeprecationWarning` (httpx) chỉ ở test/dev | Chấp nhận; theo dõi khi nâng bản |
| N2 | Ghi chú | `colorama` ghim vô điều kiện trong `requirements.txt` (chỉ cần trên Windows) | Chấp nhận (vô hại); dùng marker `; sys_platform == "win32"` khi dọn |
| N3 | Lỗi của Orchestrator | Plan E-007b tự mâu thuẫn: Việc 4.6 ("bỏ, giữ kết nối") và X5 ("đóng 1009") cho khung quá lớn | Agent theo X5; chấp nhận, ghi nhận |

## 7. Chưa kiểm (Windows hoặc mô hình thật)

e2e mô hình thật của agent (23 tin, 3 câu chốt, 3 bản dịch) — chưa tái hiện; `SO_EXCLUSIVEADDRUSE` với cổng bận, mở trình duyệt thật, Ctrl+Break. Phần cuối nằm trong danh sách kiểm tay của chủ dự án trên Windows.

## 8. Ghi nhận

`POST /session/start` vẫn 503 `ERR_NOT_READY` cho tới E-008 (đúng thiết kế); phụ đề thật đã được khóa bằng phiên trong tiến trình. Đợt kế tiếp: **E-008 ∥ U-001** (`.plans/lanes/wave5.toml`).
