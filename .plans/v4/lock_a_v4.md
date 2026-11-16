# Khóa A-v4 — ngưỡng kết luận nhóm A (ASR tiếng Anh, giọng Việt)

> **NHÁP — chờ rà soát nhất quán (wave45).** Soạn khi chưa đối chiếu Bảng 7.2 (`.docs/02`); không dùng làm bản chính cho tới khi chủ dự án chốt ngưỡng im lặng.

Soạn: Orchestrator, 16/11/2026 · Bản 1.0 · Khóa **trước khi** có bộ kiểm tra · Căn cứ: S-017 (`results/survey/s017_report.md`, audit `audit_scripts_s017.md`), B-011 (`results/bench/b011_report.md`, audit `audit_bench_b011.md`).

## Quyết định của chủ dự án (16/11)
1. Ngưỡng im lặng chốt câu **tiếng Anh lên 600 ms** (chấp nhận chậm thêm khoảng 0,4-0,8 s).
2. **Đổi mô hình tiếng Anh sang E1** (`sherpa-onnx-nemo-parakeet-unified-en-0.6b-int8-non-streaming`), cần B-012 dựng gói và ghi giấy phép.
3. **Không tự thu bộ kiểm tra.** Bộ kiểm tra t7 lấy từ dữ liệu công khai nhiều giọng.

## Hai cấu hình so sánh
- **v3:** gói `asr-en-parakeet` 1.0.0 (E0), `vad_min_silence_ms = 450`.
- **v4:** gói tiếng Anh E1 (B-012), `vad_min_silence_ms = 600` cho tiếng Anh (E-022). Mọi thứ khác giữ nguyên (VAD 0,5, `pause_settle` theo E-022, envit5 1.1.0, `asr_threads 1`, `mt_threads 2`, partial như S5).

## Bộ kiểm tra t7 (thay cho thu âm)
- **L2-ARCTIC v5.0**, 4 người nói tiếng Việt: HQTV (nam), TLV (nam), PNV (nữ), THV (nữ). Giấy phép **CC BY-NC 4.0** (dự án phi thương mại, không phát dữ liệu theo bộ cài; ghi lại trong báo cáo).
- Phần đọc (ARCTIC): mỗi người lấy mẫu cố định 100 câu, hạt `20261116`, ghép thành lượt như bench (2000 ms im lặng giữa câu). Phần nói tự do ("suitcase", 4 bản kể chuyện, ~1 phút mỗi người): dùng toàn bộ.
- Chủ dự án tải bằng biểu mẫu chính thức (`psi.engr.tamu.edu/l2-arctic-corpus/`, cần tên và email của chủ dự án). Không dùng bản chuyển đổi của bên thứ ba. Dữ liệu nằm ngoài git (`E:\LiveTranslateData\datasets\v4test-l2arctic-vi\`).
- Chưa có ai nghe hay mở chữ của bộ này. Dùng **một lần**, sau khi B-012 và E-022 đã audit.
- Giới hạn đã biết: phần đọc là câu ngắn, đọc rõ, không phải tình huống dùng app; L2-ARCTIC có thể đã nằm trong dữ liệu huấn luyện của Parakeet (chưa kiểm) — nếu có, cả v3 và v4 đều hưởng lợi, nhưng mức lợi có thể khác nhau.

## Ngưỡng (đo trên t7, qua engine, `bench run` + `summarize`, 2 lần lặp)
| # | Chỉ số | Ngưỡng đạt |
|---|---|---|
| A1 | WER gộp tiếng Anh (tổng lỗi / tổng từ, cả t7) | v4 thấp hơn v3 **ít nhất 1,0 điểm**, và cận trên KTC 95 % (bootstrap theo câu, 2000 vòng, hạt `20261116`) < 0 |
| A2 | WER theo người nói | v4 không tệ hơn v3 quá 0,5 điểm ở **cả 4** người nói |
| A3 | WER phần nói tự do | v4 không tệ hơn v3 quá 0,5 điểm (báo cáo riêng, không gộp) |
| A4 | `finalize_ms` tiếng Anh, mốc engine | p95 **≤ 3,0 s**, trung vị **≤ 1,7 s** |
| A5 | Tiếng Việt không đổi | trên bộ phát triển tiếng Việt `v3dev-t1..t4`, chữ chốt của v4 **trùng** v3 (cùng mô hình, cùng ngưỡng 450 ms) |
| A6 | RAM đỉnh một phiên hai làn vi+en | tăng không quá **300 MB** so với v3 |

- **Kết luận:** đạt cả A1-A6 → "A cải thiện, phát hành". A1 không đạt nhưng A2, A4-A6 đạt → "không kém, không chứng minh được cải thiện", vẫn phát hành nếu chủ dự án đồng ý. A4, A5 hoặc A6 không đạt → không phát hành cấu hình v4, quay lại.
- Không đổi ngưỡng sau khi thấy số của t7.

## Việc kế tiếp
B-012 (gói E1 + giấy phép) ‖ E-022 (ngưỡng im lặng theo ngôn ngữ) → D-t7 (chủ dự án tải L2-ARCTIC; Orchestrator soạn manifest, không mở chữ) → S5-A.
