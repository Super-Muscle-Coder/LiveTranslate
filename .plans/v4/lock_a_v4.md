# Khóa A-v4 — ngưỡng kết luận nhóm A (ASR tiếng Anh, giọng Việt)

Soạn: Orchestrator, 16/11/2026 · **Bản 1.0 (khóa)** · Khóa **trước khi** có bộ kiểm tra · Căn cứ: S-017 (`results/survey/s017_report.md`, audit `.reviews/audits/scripts/audit_scripts_s017.md`), B-011 (`results/bench/b011_report.md`, audit `.reviews/audits/bench/audit_bench_b011.md`), rà soát wave 45 (`.reviews/audits/review_v4/audit_wave45.md`). Thay bản nháp sáng 16/11 (E1 + 600 ms), bản nháp đó không dùng.

## Quyết định của chủ dự án (16/11)
1. **Đổi mô hình tiếng Anh sang E1** (`sherpa-onnx-nemo-parakeet-unified-en-0.6b-int8-non-streaming`); B-012 dựng gói và ghi giấy phép NVIDIA Open Model License.
2. **Giữ ngưỡng im lặng 450 ms** cho mọi ngôn ngữ. Lý do: ở 600 ms, chốt câu tiếng Anh p95 qua engine là 2,95 s (B-011), vượt mức tối thiểu mới của Bảng 7.2. Không cần thay đổi hợp đồng (bản nháp 3.0.0 bỏ).
3. **Bảng 7.2 có mức riêng cho tiếng Anh giọng Việt** (sửa `.docs/02` 16/11): WER ≤ 25 %, chốt câu p95 ≤ 2,5 s, bản dịch hiện p95 ≤ 3,5 s. Mức cũ (12 %, 1,5 s, 3 s) giữ làm mục tiêu dài hạn (cần mô hình streaming hoặc tinh chỉnh theo giọng; xét ở v5).
4. **Không tự thu bộ kiểm tra.** Bộ kiểm tra t7 lấy từ dữ liệu công khai nhiều giọng.

## Hai cấu hình so sánh
- **v3:** gói `asr-en-parakeet` 1.0.0 (E0).
- **v4:** gói tiếng Anh E1 (B-012).
- Giống nhau: `vad_min_silence_ms = 450`, VAD 0,5, `pause_settle_silence_ms = 700`, `mt-envit5` 1.1.0, `asr_threads 1`, `mt_threads 2`, partial bật 500-1500 ms, hướng en→vi.

## Bộ kiểm tra t7
- **L2-ARCTIC v5.0**, 4 người nói tiếng Việt: HQTV (nam), TLV (nam), PNV (nữ), THV (nữ). Giấy phép **CC BY-NC 4.0** (dự án phi thương mại; dữ liệu không vào bộ cài, không vào git; ghi trong báo cáo).
- Phần đọc (ARCTIC): mỗi người lấy mẫu cố định 100 câu, hạt `20261116`, ghép lượt như bench (2000 ms im lặng giữa câu). Phần nói tự do ("suitcase", ~1 phút mỗi người): dùng toàn bộ, báo cáo riêng.
- Chủ dự án tải bằng biểu mẫu chính thức (`psi.engr.tamu.edu/l2-arctic-corpus/`); không dùng bản chuyển đổi của bên thứ ba. Dữ liệu ở `E:\LiveTranslateData\datasets\v4test-l2arctic-vi\`. Chưa ai nghe hay mở chữ. Dùng **một lần**, sau khi B-012 đã audit.
- Giới hạn: phần đọc là câu ngắn, đọc rõ, không phải tình huống dùng app; L2-ARCTIC có thể đã ở trong dữ liệu huấn luyện của Parakeet (chưa kiểm).

## Ngưỡng (đo trên t7, qua engine, `bench run` + `summarize`, 2 lần lặp)
| # | Chỉ số | Ngưỡng đạt |
|---|---|---|
| A1 | WER gộp tiếng Anh, phần đọc (tổng lỗi / tổng từ) | v4 thấp hơn v3, cận trên KTC 95 % của (v4 − v3) < 0 (bootstrap theo câu, 2000 vòng, hạt `20261116`) |
| A2 | WER theo người nói, phần đọc | v4 không tệ hơn v3 quá 0,5 điểm ở **cả 4** người nói |
| A3 | WER phần nói tự do | v4 không tệ hơn v3 quá 0,5 điểm |
| A4 | Mức tối thiểu Bảng 7.2 tiếng Anh giọng Việt, cấu hình v4 | WER gộp ≤ 25 %; chốt câu p95 ≤ 2,5 s; bản dịch hiện p95 ≤ 3,5 s (mốc engine) |
| A5 | Tiếng Việt không đổi | bộ phát triển tiếng Việt `v3dev-t1..t4` (38 đoạn `selection`): chữ chốt của v4 **trùng** v3 |
| A6 | RAM đỉnh engine khi chạy T-read (một làn tiếng Anh; làm rõ 16/11 trước khi đo: `bench run` chỉ phát một chiều, và hai cấu hình chỉ khác gói tiếng Anh nên chênh RAM là của gói này) | v4 tăng không quá **300 MB** so với v3 |

- **Kết luận:** đạt A1-A6 → "A cải thiện". A1 không đạt nhưng A2-A6 đạt → "không kém, chưa chứng minh cải thiện"; phát hành nếu chủ dự án đồng ý. A4, A5 hoặc A6 không đạt → không phát hành cấu hình v4.
- Không đổi ngưỡng sau khi thấy số của t7.

## Việc kế tiếp
B-012 xong (gói 2.0.0); S-019 xong (manifest t7: `v4test-l2vi-read` 400 đoạn, `v4test-l2vi-suitcase` 4 đoạn); S5-A chạy bằng phiên bench B-013 (`.plans/bench/session013_plan.md`), Orchestrator tính A1-A6.
