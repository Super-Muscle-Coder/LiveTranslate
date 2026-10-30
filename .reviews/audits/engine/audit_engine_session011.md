# Audit phiên 011 — engine (E-009b: engine lên hợp đồng 1.2.0, `engine replay-web`, dọn đợt 6)

Orchestrator · 30/10/2026 · Plan: `.plans/engine/session011_plan.md` · Đợt 8 (E-009b ∥ U-004 ∥ B-004), `.plans/lanes/wave8.toml`

**Kết luận: Đạt.** Hai phát hiện nhỏ (F1, F2) chuyển phiên engine kế tiếp; không chặn commit.

## 1. Cách audit

- Cây audit dựng độc lập: `git archive e2f870e` (commit `OAC:` của hợp đồng 1.2.0, đúng gốc ảnh chụp đợt 8) phủ đúng 202 tệp ba làn lấy từ máy chủ dự án. Kích thước từng tệp khớp số byte lúc lấy. `check_scope` chạy lại trên cây này: `ok`, E-009b 67 tệp, U-004 104, B-004 31, không tệp ngoài làn, không tệp cấm. Kết quả trên máy chủ dự án (28/10) cùng số.
- Máy audit: Linux, 2 nhân Xeon 2,8 GHz, 8 GB RAM, Python 3.11.17, cùng thư viện đã ghim của `engine/requirements.txt` (tệp không đổi trong phiên).
- Mô hình thật: bốn gói `*-1.0.0.zip` (vad-silero, asr-vi-zipformer, asr-en-parakeet, mt-envit5).
- Linux không có API phần cứng của Windows nên `POST /machine/assess` trả 500. Để chạy được các test đầu-cuối cần hồ sơ máy, tôi dùng một lớp vá **chỉ cho audit** (một tệp `.pth` trong venv của audit, gỡ ngay sau đó): `WindowsHardwareProbe` trả số đọc từ `/proc`. Mọi mã khác là mã thật của engine.

## 2. Tự chạy lại

| Phép kiểm | Agent khai (Windows) | Orchestrator (Linux) |
|---|---|---|
| Cả bộ test engine ×3 | 2024 passed, 32 skipped | 2021 passed, 34 skipped, 1 failed (cả 3 lần; 80/74/76 s). Tổng 2056 = 2056 |
| Test đỏ | — | `test_web_engine_process_end_to_end`: chỉ Linux (F1) |
| Hợp đồng | — | `check_contract.py`: 0 lỗi, 18 workflow, 57 điểm, 102 kiểu |
| Đầu-cuối mô hình thật | e2e 6 passed (replay-web) | **21/21**: replay_web 6, subtitles_ws 3, web 6, calibration 2, replay 4 (chạy từng tệp; chạy cả thư mục một lượt bị hết RAM 8 GB, không phải lỗi engine) |
| Phép cắn | 18/18 bị bắt | Bộ riêng 18 phép: 17 bị bắt, 1 tương đương (mục 3) |

## 3. Phép cắn của Orchestrator

| # | Đổi | Kết quả |
|---|---|---|
| X01 | `_refuse_if_in_use` không bao giờ 409 | bắt (`test_removing_a_pack_in_use_is_409_and_nothing_changes`) |
| X02 | Bỏ lần hỏi cuối trước khi đổi tên thư mục | bắt |
| X03 | `get_packs_in_use` quên gói của lần hiệu chuẩn | bắt |
| X04 | `get_packs_in_use` quên gói của phiên | bắt |
| X05 | Không phát `session_stopped` | bắt |
| X06 | Phát `session_stopped` trước khi xả bản dịch | bắt |
| X07 | `wait_for_subscriber` không đòi đã hỏi giờ | bắt |
| X08 | Dải cỡ chữ nới lên 3,5 | bắt |
| X09 | Bỏ qua `glossary_enabled` | bắt |
| X10 | 422 của kiểm tra máy lại thành 500 | bắt |
| X11 | Không lọc tên thiết bị bắt đầu bằng `@` | bắt |
| X12 | Đóng `replaced` bằng mã `engine_stopping` | bắt |
| X13 | `session_started.log_text` luôn false | bắt |
| X14 | In `ui_url` (có token) ra stderr | bắt |
| X15 | Không xóa tệp sẵn sàng | bắt |
| X16 | `start()` bỏ kiểm `_reserved` | **sống, tương đương**: `_open()` kiểm lại `_reserved` nên `start` vẫn 409 |
| X17 | Ghi đè `--ready-file` đã có | bắt |
| X18 | Đổi tên sự kiện `diagnostics_exported` | bắt |

## 4. Chạy thật (ngoài bộ test)

Engine thật, `ui/dist` thật, Chromium thật (Playwright 1.56), dữ liệu tạm ngoài kho:

- **`replay-web`** (tệp 58,8 s, vi→en): tệp sẵn sàng sau 0,81 s, đúng một khóa `ui_url`. Trong lúc chờ giao diện: `GET /session/current` = `{active: true, current: null}`, `POST /session/start` = 409. Giao diện mở, phiên chạy: 12 câu chốt, 12 bản dịch, `chunks_dropped` 0, mã thoát 0, stdout đúng một dòng. Token không có trong stdout, stderr, nhật ký phiên.
- **409 gói đang dùng:** `POST /packs/remove vad-silero` khi phiên chạy → `409 ERR_CONFLICT`, `details` = `vad-silero`. Gỡ `mt-envit5` qua trang Gói của giao diện → câu 409, cả bốn gói còn nguyên. Lỗi tôi bắt ở audit U-003 (gỡ được gói đang dùng) **đã đóng**.
- **`session_stopped`:** phiên tệp ở chế độ web, bấm "Dừng" trên giao diện: bản tin cuối `seq 10 = notice:session_stopped`, sau bản dịch `seq 9`. Test e2e: `seq 12` sau `seq 11`.
- **Đoạn mẫu 44,1 kHz của chủ dự án (C3):** `cal_vi.wav`, `cal_en.wav` thu bằng `rec_cal.py` (44 100 Hz, mono, 13 s) hiệu chuẩn được ngay, không cần đổi tay. Hai lần liên tiếp trên cùng máy: lần 1 `minimum` (`finalize_ms` 1234), lần 2 `below_minimum` (1566). Xem phát hiện hiệu chuẩn ở audit tích hợp.
- **Tắt máy chủ:** WebSocket đóng 1001, giao diện báo "Engine đã tắt".
- **Chẩn đoán:** đúng một sự kiện `diagnostics_exported` mỗi lần xuất. Gói tải về không có âm thanh, 0 sự kiện có chữ, không có token.

## 5. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | Nhẹ | C1 chưa xong hẳn: `test_web_engine_process_end_to_end` vẫn đỏ trên Linux, vì `POST /machine/assess` cũng đọc phần cứng Windows (500 thay cho 404). Sản phẩm chỉ chạy Windows; đây là tính dễ chạy của test | Phiên engine kế tiếp: bước assess của test cũng chỉ chạy trên `win32`, hoặc dùng probe giả |
| F2 | Nhẹ, lệch chú thích hợp đồng | Quá số kết nối WebSocket: engine `close()` trước `accept()`, nên trên dây là HTTP 403. Chú thích `subtitle_stream_close_codes` ghi 1013 `try_later`. Giao diện không phân biệt được với "sai token" | Đã quyết 27/10: sửa chú thích ở 1.2.1 (quá số kết nối = từ chối bắt tay 403). Phương án khác (nhận rồi đóng 1013) để mở cho E-010 nếu giao diện cần phân biệt |
| N1 | Ghi chú | Phiên của `replay-web` không có `session_started` (tier `none` không thuộc `tier_name`), nên `GET /session/current` là `active: true, current: null` suốt phiên, không chỉ lúc chờ. Giao diện không dừng được phiên đó. Đúng kiểu hợp đồng; bench không cần | README ghi một dòng ở phiên sau |
| N2 | Ghi chú | C3 đổi tần số ở `capture_audio` thay vì ở adapter đoạn mẫu như plan ghi. Hiệu quả tương đương, đã kiểm bằng tệp 44,1 kHz thật | Chấp nhận |

## 6. Chưa kiểm

Edge thật trên Windows (agent và chủ dự án đã chạy); số đo thời gian khởi động trên Windows (agent khai 1,31-2,11 s; sandbox 0,81 s); micro thật (chủ dự án kiểm M2 a-c ngày 28/10: "thấy" cả ba).
