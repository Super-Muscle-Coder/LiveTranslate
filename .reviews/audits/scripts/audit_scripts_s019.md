# Audit S-019 — manifest bộ kiểm tra t7 (L2-ARCTIC)

Ngày: 16/11/2026. Người audit: Orchestrator. Làn `wave47`. Kết luận: **Pass**. Orchestrator kiểm bằng script, **không in chữ** của bộ kiểm tra.

## Đã tự kiểm
- Phạm vi: `git status` chỉ có `scripts/l2arctic_t7/`, `results/survey/s019_*`.
- SHA-256 hai manifest khớp báo cáo (read `efa5ea69…10c5`, suitcase `c5c2528b…b76e`).
- `v4test-l2vi-read`: `scripted_speech`, 400 đoạn, 100 mỗi người (hqtv, pnv, thv, tlv), mọi `split` = `test`, 12 khóa mỗi đoạn, `clip_id` đúng `formats.id`, mọi `reference_text` khác rỗng, `duration_ms` lệch WAV ≤ 50 ms ở 400/400.
- **Chọn câu tái tạo được:** `random.Random(20261116).sample(sorted(tên tệp), 100)` cho ra đúng tập `clip_id` ở cả 4 người nói.
- `reference_text` trùng tệp `transcript` gốc (sau `strip`) ở 400/400 đoạn đọc (so bằng mã, không in).
- `v4test-l2vi-suitcase`: `natural_speech`, 4 đoạn, mọi kiểm tra như trên đạt.
- `consent_ref` ghi giấy phép CC BY-NC 4.0 và nguồn.

## Ghi nhận
- Agent lỡ in hai trường không phải chữ (`audio_file`, `split`) của manifest mẫu `v3dev-t1` (bộ phát triển); không lộ chữ t7. Chấp nhận.
- Âm thanh 44,1 kHz, không đổi tần số; bench chấp nhận (`validate-dataset` 0 vấn đề, lời khai; chưa tự chạy lại trên Windows).
- Test 5 passed ×3 và 2 phép cắn: lời khai.
