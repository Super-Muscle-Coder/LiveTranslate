# Audit B-011 — độ trễ chốt câu và WER tiếng Anh qua engine theo `vad_min_silence_ms`

Ngày: 15/11/2026. Người audit: Orchestrator. Làn: `wave44`. Kết luận: **Pass** (CPU nền do Windows, không đổi chiều kết quả).

## Đã tự kiểm
- **Độ trễ và số câu chốt tính lại từ `log_events.jsonl` của 30 lần chạy trong `out_b011`**, phân vị theo thứ hạng gần nhất: 350: 726 câu, `finalize_ms` trung vị 782, p95 1469, giải mã 344 / 859; 450: 564, 1078 / 2141, 500 / 1078; 600: 444, 1515 / 2953, 656 / 1250. **Khớp báo cáo.**
- **Đơn chạy:** 15 đơn, mọi clip `split = selection`, `language = en`, không có tập `v3test-*`.
- **Cây tạm:** `vad_min_silence_ms = 450` đã trả về; không còn sửa đổi (tệp `b011_gitdiff_sil*.txt` mỗi tệp một dòng).
- **Phạm vi ghi:** `git status` chỉ có `results/bench/b011_*`.

## Chưa tự kiểm
- WER/CER từng bộ: lấy từ `summarize` của bench (công cụ đã audit ở B-003); chưa tính lại.
- Test 5 passed ×3 và 2 phép cắn: lời khai.
- `check_scope ... check`: chưa chạy (chủ dự án chạy trên Windows).

## Lưu ý
- CPU nền p95 20-25 % ở cả ba cấu hình (trung bình đạt ≤ 15 %), do tiến trình Windows (MRT.exe, svchost, WmiPrvSE) và chính Claude app; chủ dự án không chạy ứng dụng nào khác, AVG đã tắt. Không do code dự án (đo trước khi engine chạy). Agent đo lại quá 3 lần đợi theo lời chủ dự án; ghi nhận, không phạt. Số độ trễ có thể lạc quan hoặc bi quan vài chục ms, không đổi chiều.
- WER gộp là trung bình trọng số theo từ của các bộ, không phải tổng lỗi/tổng từ; xấp xỉ, đủ để so chiều.

## Đọc số (Orchestrator)
| Ngưỡng | WER gộp | `finalize_ms` trung vị / p95 | Δ so với 450 |
|---|---|---|---|
| 350 | ≈23,3 % | 782 / 1469 | WER +2,4 điểm; trễ −296 / −672 ms |
| 450 | ≈20,9 % | 1078 / 2141 | — |
| 600 | ≈19,0 % | 1515 / 2953 | WER −1,9 điểm; trễ +437 / +812 ms |

- Qua engine, hướng của S-017 được xác nhận: mỗi bậc ngưỡng đổi khoảng 2 điểm WER lấy khoảng 0,3-0,4 s trễ trung vị và 0,7-0,8 s trễ p95.
- Trễ p95 qua engine **cao hơn** ước của S-017 (2141 so với 1321 ms ở 450): phần dư nằm ở giải mã khi CPU dùng chung với partial và dịch, và ở cắt cưỡng bức 9 s.
- Lợi ích WER ở 600 nhỏ dần trên `ds-clean` (16,2 → 15,9) và `v3dev-t4` (17,9 → 17,7); lớn ở câu dài, nói ngập ngừng (`v3dev-t2` 24,3 → 18,2).
