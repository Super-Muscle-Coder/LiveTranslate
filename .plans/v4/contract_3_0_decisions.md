# Hợp đồng 3.0.0 — ngưỡng im lặng chốt câu theo gói nhận dạng (đề xuất, chờ chủ dự án duyệt)

> **KHÔNG DÙNG (16/11/2026).** Chủ dự án chọn giữ 450 ms cho mọi ngôn ngữ (`.plans/v4/lock_a_v4.md`), nên không cần ngưỡng theo gói. Giữ để truy vết; bản hợp đồng nháp ở `contract_3_0_draft/` cũng không dùng.

Soạn: Orchestrator, 16/11/2026 · Bản 0.1 (đề xuất) · Nền 2.2.0 · Căn cứ: Khóa A-v4 (`.plans/v4/lock_a_v4.md`), chủ dự án chọn phương án (a) ngày 16/11.

## Vì sao là 3.0.0, không phải 2.3.0
Hợp đồng không có trường tùy chọn (quy ước 4). Thêm một trường vào `pack_manifest`, `pack_runtime_info` và `pack_build_order` đổi hình dạng của ba kiểu đang dùng: **thay đổi phá vỡ**, số chính tăng (tiền lệ 2.0.0). Phần tiếng Nga (nếu B0 "làm") sẽ là 3.1.0 nếu chỉ mở rộng.

## Thay đổi
1. **[Clause A, SỬA] `pack_manifest`:** thêm `endpoint_silence_ms: integer|null`. Gói nhận dạng: số mili giây im lặng để VAD chốt câu cho ngôn ngữ của gói. Gói VAD/dịch: `null`. Gói nhận dạng có thể để `null` = dùng mặc định của engine. `manifest_version` lên **2**.
2. **[Clause A, THÊM] luật tương thích:** engine nạp được `manifest_version` 1 và 2; bản 1 không có trường này và được coi như `endpoint_silence_ms = null`. Gói `manifest_version` lớn hơn 2 bị từ chối (`ERR_PACK_INVALID`, như nay). Gói đã cài từ trước vẫn chạy, không phải cài lại.
3. **[Clause A, SỬA] `pack_runtime_info`:** thêm `endpoint_silence_ms: integer|null` (chép từ manifest) để `recognize_speech` nhận qua `recognition_begin.asr_pack`, không đọc tệp gói.
4. **[Clause A, THÊM] `shared_values`:** `endpoint_silence_ms_min = 200`, `endpoint_silence_ms_max = 1500`. Ngoài khoảng: `build_pack` từ chối đơn (422), engine từ chối gói (`ERR_PACK_INVALID`).
5. **[Clause B, SỬA] mô tả `recognize_speech`:** mỗi làn dùng `endpoint_silence_ms` của gói nhận dạng của làn, hoặc `vad_min_silence_ms` của engine (450) khi `null`. Im lặng nội bộ khi đóng cổng làn (`pause_settle_silence_ms`) = ngưỡng của làn + 250 ms (hiện 450 + 250 = 700, không đổi hành vi cũ).
6. **[Clause C, SỬA] `pack_build_order`:** thêm `endpoint_silence_ms: integer|null`; `build_pack` chép vào manifest và ghi `manifest_version` 2.

## Không đổi
Điểm giao tiếp, mã lỗi, `session_tuning`, giao diện, tiếng Việt (gói `asr-vi-zipformer` giữ bản 1.0.0 → `null` → 450 ms).

## Phiên kéo theo
- **E-022 (engine):** đọc hai bản manifest; truyền ngưỡng theo làn; test "bản 1 → mặc định", "hai làn hai ngưỡng", ngưỡng ngoài khoảng.
- **B-012 (bench):** trường mới trong `build_pack`; dựng `asr-en-parakeet-unified` 1.0.0 với `endpoint_silence_ms = 600`, kèm văn bản NVIDIA Open Model License.
- Hai phiên chạy song song được (tập ghi riêng: `engine/` và `bench/`), sau khi hợp đồng duyệt.
