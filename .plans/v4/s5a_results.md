# S5-A — kết luận nhóm A (ASR tiếng Anh, giọng Việt) trên bộ kiểm tra t7

Soạn: Orchestrator, 17/11/2026 · Căn cứ: `.plans/v4/lock_a_v4.md` (khóa 16/11, không đổi sau khi thấy số), `results/bench/b013_report.md`, audit `.reviews/audits/bench/audit_bench_b013.md`. Số WER, WER theo người nói, A1 và độ trễ chốt câu do Orchestrator **tự tính lại** từ nhật ký thô (khớp báo cáo agent đến hai chữ số lẻ).

## Kết quả theo khóa
| # | Chỉ số | v3 (Parakeet TDT v2) | v4 (Parakeet Unified) | Ngưỡng | Kết quả |
|---|---|---|---|---|---|
| A1 | WER gộp T-read (7322 từ) | 22,53 % | 23,38 % | v4 thấp hơn, cận trên KTC < 0 | **Trượt**: Δ = +0,86 điểm, KTC 95 % [−0,16; +1,88] |
| A2 | WER theo người nói, T-read | hqtv 25,90 · pnv 9,95 · thv 21,97 · tlv 32,31 | hqtv 28,96 · pnv 8,85 · thv 23,83 · tlv 31,88 | không tệ hơn quá 0,5 ở cả 4 | **Trượt**: hqtv +3,06, thv +1,86 |
| A3 | WER T-suit (726 từ, 4 đoạn) | 17,91 % | 19,56 % | không tệ hơn quá 0,5 | **Trượt**: +1,65 |
| A4 | Mức tối thiểu Bảng 7.2 (giọng Việt), cấu hình v4 | — | WER 23,38 %; chốt câu p95 1,45 s; bản dịch hiện p95 1,59 s | ≤ 25 %; ≤ 2,5 s; ≤ 3,5 s | Đạt |
| A5 | Tiếng Việt không đổi (D-vi, 126 câu chốt) | — | 126/126 trùng | trùng | Đạt |
| A6 | RAM đỉnh T-read | 1674,9 MB | 1681,7 MB | ≤ +300 MB | Đạt (+6,8 MB) |

Hai lần lặp cho cùng một chữ ở mọi cấu hình (chạy xác định). CPU nền trước T-read v3 không đạt (≈23 %); chỉ ảnh hưởng độ trễ, không ảnh hưởng WER.

## Kết luận
- **E1 (Parakeet Unified) không tốt hơn E0 trên bộ kiểm tra, và tệ hơn ở hai người nói và phần nói tự do.** Lợi ích đo được ở bộ phát triển (S-017: −2,15 điểm; một giọng là chủ dự án) không lặp lại trên bốn giọng khác.
- Khóa A-v4 không ghi rõ trường hợp "A4-A6 đạt nhưng A2/A3 trượt". Đọc theo ý của khóa: A2, A3 là kiểm không kém; trượt nghĩa là cấu hình v4 kém hơn ở một phần người dùng → **không phát hành cấu hình v4 (E1)**; giữ gói `asr-en-parakeet` 1.0.0.
- Cấu hình đang giao (v3, E0, 450 ms) trên t7: WER 22,53 %, chốt câu p95 1,45 s: **đạt mức tối thiểu mới** của Bảng 7.2 cho tiếng Anh giọng Việt.
- Bài học: một giọng ở bộ phát triển chọn sai mô hình; WER giữa hai người nói tiếng Việt chênh tới 3 lần (pnv 9-10 %, tlv 32 %).

## Nhóm A sau S5-A
Không đổi mô hình tiếng Anh ở v4. Gói 2.0.0 giữ ở `packs_v4\` để truy vết, không đưa vào bộ cài. t7 đã dùng, không dùng lại để chọn.
