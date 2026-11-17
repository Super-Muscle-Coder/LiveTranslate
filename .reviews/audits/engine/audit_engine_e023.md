# Audit E-023 — ba làn, thuật ngữ theo chặng (hợp đồng 2.3.0)

Ngày: 17/11/2026. Người audit: Orchestrator. Làn `wave50` (song song B-014). Kết luận: **Pass**.

## Đã tự kiểm
- Phạm vi: `engine/configs/shared_values.toml` (dòng `max_lanes` và chú thích), `engine/workflows/translate_text/{entities,services}.py`, `engine/tests/translate_text/` (một tệp mới, một tệp sửa), `engine/tests/translate_live/test_translate_live_lanes.py`. Không chạm Main, hợp đồng, workflow khác.
- Diff test cũ: (1) case "vượt max_lanes" đổi từ 3 sang 4 làn; (2) test "đường hai chặng chỉ dùng bộ người dùng" đổi kỳ vọng theo mô tả `translate_text` 2.3.0. Cả hai do hợp đồng đổi có duyệt, không phải sửa để cho qua.
- 7 test ba làn (khởi động 3 làn, 4 làn → 400, nguồn trùng → 400, đổi qua cả ba làn, …) và 8 test thuật ngữ hai chặng có mặt.

## Lời khai (agent, Windows)
- `translate_text`, `translate_live`, `contract`: 639 passed, 8 skipped, ×3. Phép cắn: bỏ áp theo chặng 7 đỏ; `max_lanes` 2: 6 đỏ; bộ mặc định thắng người dùng (đảo thứ tự che): 3 đỏ.
- Toàn bộ `engine\tests` (`LT_PACKS_DIR=packs_v3`): 2532 passed, 11 skipped, 27 errors — cả 27 ở `e2e` do sai thư mục gói (test cần zip `-1.0.0`). Chạy lại `e2e` với `packs`: 25 passed, 1 skipped, 2 failed, 3 errors khi máy chạy song song B-014; chạy lại riêng 5 test khi máy yên: 3 qua, 2 lỗi.
- **Hai lỗi còn lại có từ trước E-023**: chạy trên cây tạm ở HEAD `426747d` (không có thay đổi E-023) lỗi y hệt.
  - `test_e2e_calibration::test_assess_machine_end_to_end_…`: hiệu chuẩn ra `below_minimum` (`asr_rtf` ≈ 1,0-1,2), nên lần kiểm thứ hai đo lại (luật 1.3.0) thay vì dùng lại hồ sơ.
  - `test_e2e_web::test_session_start_is_503_until_assess_…`: `POST /machine/assess` mất ~120 s, rồi luồng nhận dạng không dừng kịp `end_join_timeout_ms`, máy chủ thử không tắt trong 15 s.

## Việc D mới
Điều tra vì sao hiệu chuẩn `assess_machine` xếp máy chuẩn (i5-12450HX) vào `below_minimum` với `asr_rtf` > 1 và mất ~2 phút; luồng nhận dạng không dừng kịp sau đó. Chưa rõ có từ khi nào (chưa thử trước E-020; hai tệp `engine/calibration/*.wav` vừa đưa vào git 16/11 nhưng nội dung không đổi).
