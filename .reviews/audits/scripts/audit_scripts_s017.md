# Audit S-017 — đo ứng viên ASR tiếng Anh và ngưỡng chốt câu (v4, nhóm A)

Ngày: 15/11/2026. Người audit: Orchestrator. Làn: `wave43`. Kết luận: **Pass có điều kiện** (số đo đúng; một số kết luận chưa được phép rút ra).

## Đã tự kiểm (trên máy, không dựa lời khai)
- **WER tính lại từ tệp thô**, dùng `normalize_text` và `count_errors` của S-002 với `reference_text` trong manifest: E0@250 30,38; E0@450 23,65; E0@800 19,37; E1@450 21,51; E1@800 17,73; E2@450 30,75; E3@450 40,32; E0+hotwords 22,96; E1+hotwords 21,22. **Khớp `s017_summary.csv` và báo cáo ở mọi số** (3733 từ tham chiếu, 0 clip thiếu).
- **Cấm dùng bộ test:** 0 clip `split = test` trong 9 tệp thô đã kiểm; `test_clips_loaded = 0` ở tệp thô; test của agent có từ chối `v3test-*`.
- **Phạm vi ghi:** `git status` chỉ có `scripts/asr_survey/` và `results/survey/s017_*`, không tệp nào khác.
- Bảng trong báo cáo khớp CSV (E0..E3 ở 450 ms, ma trận ngưỡng, hotwords).

## Chưa tự kiểm được (chạy trên Windows)
- `pytest scripts/asr_survey/tests` (25 test) và `check_scope.py ... check`: VM audit không có pytest/tomllib. Lời khai agent: 25 passed ×3, 3 phép cắn, `ok: true`. Báo cáo ghi 26 tệp, tin nhắn ghi 27 (lệch nhỏ, chưa giải thích).
- Chưa chạy lại một cấu hình trên máy yên (agent đã ghi CPU nền 25%, chỉ `E0@800ms` bị cờ `noisy_baseline`).

## Phép đo bổ sung của Orchestrator (bootstrap theo clip, 2000 vòng, hạt 20261115)
| So sánh | Δ WER (điểm %) | KTC 95% |
|---|---|---|
| E1 − E0 @450 | −2,15 | [−3,34; −1,08] |
| E0@600 − E0@450 | −3,29 | [−4,47; −2,11] |
| E1@600 − E1@450 | −2,15 | [−3,13; −1,19] |
| E0+hotwords − E0 @450 | −0,70 | [−1,59; +0,08] |
| E2 − E0 @450 | +7,09 | [+5,32; +8,86] |

Giới hạn: các bộ `ds-*` dùng lại 24 câu của `ds-clean` và cùng một giọng, nên các clip **không độc lập**; KTC trên **hẹp hơn thực tế**. Chỉ trên 42 lượt `v3dev-t1..t4` (câu khác nhau): E0 23,17 / E1 22,26, tức E1 hơn khoảng 0,9 điểm, không phải 2,15.

## Phát hiện
1. **Đòn bẩy lớn nhất là ngưỡng im lặng, không phải mô hình.** E0: 450→800 ms giảm WER 23,6→19,4, nhưng độ trễ chốt câu ước p95 tăng 1,3→3,1 s. 250 ms cho trễ 0,88 s nhưng WER 30,4 và 20% đoạn < 1 s (dễ cắt giữa câu). Đây là đánh đổi, chưa có điểm "đúng".
2. **E1 (Unified) tốt hơn E0 nhưng không chắc là 2 điểm.** Cùng độ trễ, cùng RAM (~1,3 GB đỉnh một làn), cần cả giấy phép NVIDIA Open Model License.
3. **E2 (v3) loại:** WER cao hơn rõ (+7 điểm), không nhận nhầm sang chữ không Latin (kiểm theo bảng chữ cái, chỉ là kiểm thô).
4. **E3 (Moonshine v2) nhanh hơn nhiều** (decode p95 256 ms, RTF 0,04, RAM đỉnh 489 MB) **nhưng WER 40,3**: không thay thế được E0; chỉ đáng nhớ như cách cắt trễ nếu sau này chất lượng đạt.
5. **Hotwords không chứng minh được lợi ích:** −0,7 điểm WER (KTC chạm 0), E1 thuật ngữ đúng 41→39, đoạn rỗng 4→12. Đơn vị mã hóa (`modeling_unit`/`bpe_vocab`) chưa kiểm, nên **chưa kết luận hỏng hay vô dụng**.
6. **Không so thẳng trễ với S5:** S-017 dùng `num_threads = 1`, không có cắt cưỡng bức 9 s, giải mã từng đoạn VAD; p95 decode của E0 ở đây 871 ms so với khoảng 593 ms ở S5. Chốt câu ước chỉ dùng để so cấu hình với nhau.

## Điều kiện trước Khóa A-v4
- Đo trễ **đầu-cuối qua engine** (`engine replay`) ở các ngưỡng ứng viên, vì S-017 chưa có.
- Chạy lại một cấu hình trên máy yên để xác nhận số đo thời gian.
- Chưa khóa số nào dựa trên KTC của S-017; một giọng, các câu lặp.
