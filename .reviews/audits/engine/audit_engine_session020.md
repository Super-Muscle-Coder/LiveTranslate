# Audit E-013 (spike: hai làn trong một phiên) — engine session 020

Ngày: 04/11/2026 · Người audit: Orchestrator · Kết luận: **Đạt** (điều kiện đã đóng 04/11: check_scope ok, 6 tệp trong làn E-013, 0 ngoài làn; pytest 2197 passed, 38 skipped; chủ dự án chọn P2)

## 1. Phạm vi
- Spike, không sửa mã sản phẩm. Tệp mới: `engine/tests/spikes/{lane_spike.py, spike_env.py, e013_summary.py}`, `results/engine/e013_report.md`, `e013_runs.jsonl` (38 dòng), `e013_runs_aborted_not_quiet.jsonl` (3 dòng, đo hỏng vì máy không yên, báo cáo đã loại).
- Cần chủ dự án xác nhận: `py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave23.toml check` và pytest 2197 passed / 38 skipped. Báo cáo của agent là lời khai tới khi có hai kết quả này.

## 2. Số tự tính lại từ `e013_runs.jsonl` (switch_suite, M3 = `m3_first_chunk_ms`, 11 lần chuyển mỗi ô)
| Cấu hình | p50 | p95 (≈max) | Câu mất |
|---|---|---|---|
| P1 (chuyển tại chỗ, bỏ chunk) full, im lặng 0/300/800/1500 ms | 157-266 ms | 1594-1813 ms | 2/2/2/0 |
| P1 sim4 | 219-282 ms | 1656-2062 ms | 2/2/1/0 |
| P1b (đệm + phát lại) full | 235-250 ms | 1656-1844 ms | 0 |
| P1b sim4 | 235-344 ms | 1703-1907 ms | 0 |
| P2 (hai run, chia sẻ mô hình) full | 31 ms | 32 ms | 0 |
| P2 sim4 | 31 ms | 32/609/47/62 ms (im lặng 0/300/800/1500) | 0 |
- 50 lần chuyển: P1 mất 7 câu và bỏ 1007 chunk (full); P2 mất 0, bỏ 0. Khớp báo cáo.
- Mã khớp mô tả: `recognize_speech._process` đệm số 0 cả quãng `position - fed` khi nhận dạng bắt đầu giữa luồng.

## 3. Nhận xét
- **P1 loại.** Mất câu ở im lặng ≤800 ms và còn phát `audio_dropped`: vi phạm yêu cầu "làn tạm dừng vẫn chốt nốt câu đang dở".
- **P1b** không mất chữ nhưng p95 chuyển ≈1,6-1,9 s do `translate_text` chỉ cho một run; vượt xa mốc ≤300 ms.
- **P2** là phương án duy nhất đạt mốc, với một ngoại lệ sim4/300 ms (p95 609 ms): run dự phòng chưa dựng lại kịp. Đây là rủi ro máy yếu, cần đo lại trên máy thật.
- Phát hiện độc lập: **lỗi tiềm ẩn đệm số 0** ở `recognize_speech` (0,14 s ở 30 s, 0,48 s ở 2 phút, 2,3 s ở 10 phút, kèm tràn đệm vòng VAD). v1 không dính vì luôn bắt đầu nhận dạng tại stream_ms≈0; mọi thiết kế làn đều phải trừ gốc stream_ms theo từng run.

## 4. Giới hạn của spike (không được suy rộng)
n=11 mỗi ô; nguồn là tệp, không phải micro thật; 4 nhân là giả lập bằng affinity; một giọng; chưa kiểm an toàn luồng khi hai run dùng chung một mô hình CTranslate2; "giảm" ở 1500 ms (P1b và P2 giống nhau) chưa rõ nguyên nhân; RAM đo trên tiến trình công cụ; 50 lần chuyển +15-17 MB chưa chứng minh phẳng; chưa kiểm bản đóng gói.

## 5. Việc kế tiếp
1. Chủ dự án chạy pytest + check_scope (wave23) và dán kết quả.
2. Chọn P2. Pha đầu của E-014 phải kiểm an toàn luồng hai run trên một mô hình CT2 và bài đo micro thật (WASAPI) trước khi khóa thiết kế.
3. Soạn hợp đồng 1.4.0 (làn, đổi làn, trường lane, lỗi làn chưa sẵn sàng, gói đang dùng của cả hai làn).
