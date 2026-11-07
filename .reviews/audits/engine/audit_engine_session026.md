# Audit E-016 (trên máy) — Orchestrator, 07/11/2026

Kết luận: **Đạt có điều kiện. Cổng G1 ĐẠT** (trên tệp âm thanh thật, một giọng, chưa có micro thật). Giả thuyết của Orchestrator trong plan là **SAI**; agent kiểm bằng số đo rồi bác bỏ đúng cách.

## Đã tự đối chiếu (từ `e016_g1_rerun.jsonl` thô và mã)
- G1 chạy lại, 132 lần đổi (3 nhóm x 44): `full` ok 173 / mất 0 / giảm 0 / lẫn làn 0 / sai ngôn ngữ 0; `sim4` y hệt. (a) p95 client gửi → 200: 32 ms (full), 47 ms (sim4) ≤ 300. Đỉnh commit 3772 / 3738 MB < 4,1 GB; xu hướng commit +19 / +12 MB sau 207 mẫu. `POST /session/stop` max 375 / 344 ms. Khớp báo cáo.
- Nguyên nhân thật: `_settle` chốt câu dở bằng im lặng nội bộ nên câu chốt mang `end_stream_ms` ~0,75 s sau âm thanh thật; harness gán câu vào lượt kế → vừa "mất" vừa "lẫn làn" (cùng 4 mục). Mức Router quét d = 0..300 ms bằng VAD và nhận dạng thật không mất câu nào: khớp với việc engine không hề mất câu. Mã sửa (diff đã đọc): `_real_end` chỉ khác None trong `_settle`, chỉ kẹp VỊ TRÍ BÁO RA (`end = max(min(end, real_end), segment.start)`), giải mã không đổi. Lần thử đầu kẹp cả vùng giải mã làm một câu giảm (0,857): agent bỏ cách đó và giữ số đo cũ ở `e016_g1_rerun_v1_clamp_decode.jsonl` (trung thực).
- Test khóa: `test_gate_close_end.py` (VAD giả, 6 case, chạy mọi nơi) và `test_gate_close_real.py` (quét thật). Bỏ dòng kẹp → 7 đỏ (theo báo cáo).
- Phạm vi: `engine/workflows/recognize_speech/services.py`, hai test mới, `engine/tests/g1/g1_lanes_http.py` (thêm `--out`), `results/engine/e016_*`; `check_scope check` ok, 7 tệp.

## Điều kiện
1. **Nhật ký pytest ×3 không có trong `results/`** (các phiên trước đều lưu `*_pytest_run*.txt`; báo cáo khai 2431 passed + 3 skipped ba lần, 31-33 phút). Chủ dự án chạy lại pytest toàn bộ trên Windows trước khi commit (bước độc lập thay cho nhật ký thiếu); lần sau agent phải lưu nhật ký.
2. Lỗi sai thật được sửa là **dấu thời gian** (`end_stream_ms` của câu chốt khi làn bị tạm dừng): ảnh hưởng thứ tự/ghép phụ đề theo thời gian ở ui. Dòng thời gian của ui sắp theo thời điểm câu BẮT ĐẦU nên không bị đảo, nhưng kiểm lại bằng mắt ở D-2 khi đổi làn.

## Quyết định
- Sửa của Orchestrator ở G1: đổi mốc "mất câu" thành "câu chốt có mặt đúng lượt và đúng làn" là đúng; G1 coi là đạt. Ghi vào roadmap và `CLAUDE.md`.
- Bài học: giả thuyết của Orchestrator không được dùng làm lý do sửa trước khi có số đo (plan đã ghi điều này, và đã cứu phiên khỏi sửa sai).

## Chưa kiểm (G1 vẫn còn các mục này, chuyển D-2)
Micro thật và người thật; máy yếu thật; một giọng; lệnh đổi làn đến giữa lúc đang nói; câu "giảm" (0 ở 173 câu); dòng `_ProactorBasePipeTransport` ở stderr khi tắt (harness hay engine, chưa rõ, không ảnh hưởng số đo).
