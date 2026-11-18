# Audit D-1 — hiệu chuẩn `assess_machine` và `below_minimum`

Ngày: 18/11/2026. Người audit: Orchestrator. Làn `wave52` (song song D-2). Kết luận: **Pass** (không có lỗi mã sản phẩm; nguyên nhân là test e2e).

## Đã tự kiểm
- Phạm vi: `engine/workflows/assess_machine/services.py` chỉ thêm khối checkpoint (chú thích, không đổi mã); `engine/tests/e2e/test_e2e_calibration.py` sửa có giải thích; `results/engine/d1_*`.
- Lập luận khớp hợp đồng: lần assess thứ hai đo lại khi lần đầu là `below_minimum` là luật 1.3.0 (E-012); test cũ giả định luôn dùng lại hồ sơ là sai.

## Kết luận được chấp nhận (lời khai có số thô trong `d1_probe_*.json`)
- `asr_rtf` (CPU cả tiến trình / giây âm thanh, gồm chữ tạm và dịch) 0,16-0,55 ở 9 lần đo; **không tái hiện > 1**. Số 1,0-1,2 của E-023 là lúc máy chạy song song B-014.
- `below_minimum` ở e2e do `finalize_ms` của câu đầu đoạn en **ghép từ test_wavs** dao động 1000-1560 ms quanh ngưỡng 1500. Đoạn hiệu chuẩn của sản phẩm (`engine/calibration/`) cho 820-1273 ms → `minimum`.
- Máy chuẩn ổn định ở **`minimum`**, không lên `recommended` (finalize en trung vị > 1000 ms), kéo theo lời khuyên `use_light_mode`. Chữ tạm vẫn bật ở `minimum`.

## Ghi nhận / việc D mới
- `test_e2e_web.py` và `machine_support.py` dễ vỡ khi máy bận (đoạn ghép sát ngưỡng; `timeout=15` không chịu được lần đo lại ~99 s): việc D cho một phiên engine sau.
- Ngưỡng chọn mức dùng Bảng 7.2 chung (chốt câu ≤ 1 s cho `recommended`), chưa theo mức riêng tiếng Anh giọng Việt 16/11; máy chuẩn vì thế không bao giờ `recommended`. Đổi là quyết định của chủ dự án (không đổi trong D-1).
- Phép cắn chưa làm (không có mã sản phẩm đổi). Máy yên < 5 % CPU nền chưa có.
