# Audit nhẹ — S-001b-2 (phiên 003, scripts)

Ngày: 21/10/2026 · Người kiểm: Orchestrator · Phạm vi: toàn vẹn dữ liệu và đối chiếu chéo; **không** chạy lại phép đo (rerun ở audit cuối sau phần 3).

**Kết luận: Đạt (cho phép mở phiên 004).**

## 1. Đã kiểm

| Hạng mục | Kết quả |
|---|---|
| `s001b_mt_threads.jsonl` | 33 dòng (15 `default` + 9 `OMP_WAIT_POLICY=PASSIVE` + 9 `KMP_BLOCKTIME=0`), 33 `ok`, 0 `torch_imported`, 0 `noisy_baseline`, 0 lỗi, 0 câu rỗng, cùng bộ khóa |
| Tính lại | 300 giá trị/dòng; trung vị và max khớp ở mức làm tròn 4 chữ số; `cpu_over_wall = cpu/wall`; tổng 10 lượt khớp `wall_seconds_total` (< 3%); tổng câu/10 khớp trung bình lượt |
| Biến môi trường | `env_seen_by_child` đúng từng biến thể (`PASSIVE`, `0`), `default` không có biến |
| `s001b_best_variant.json` | đúng quy tắc (p95 thấp nhất ở 2 luồng); cả ba bộ nhân là `default`, kèm dòng nguồn |
| `s001b_os_threads.json` | 8 cấu hình; số luồng HĐH sherpa = 15 + 3(t-1), xác nhận giả thuyết của audit phần 1 (là số đo, chưa là nguyên nhân) |
| Phạm vi ghi | tệp mới `s001b_os_threads.py`, `s001b_mt_threads.py` + 3 tệp kết quả; tệp phiên 002 và S-001 không đổi (mtime cũ) |

## 2. Đối chiếu chéo với S-001 (envit5 vi-en, greedy, trung vị/p95 mỗi câu)

Tái lập rất tốt: E4 1 luồng 0,2568 vs 0,2495; E4 2 luồng 0,1625 vs 0,1618; P4 1 luồng 0,1541 vs 0,1485; P4 2 luồng 0,0940 vs 0,0894 (chênh ≤ 5%). Dữ liệu dịch trong khoảng 1-2 luồng là loại số liệu đáng tin nhất của S-001b cho đến nay.

## 3. Phát hiện cần ghi cho phần 3 và quy tắc chia luồng

1. **Dịch riêng lẻ tốt nhất ở 4 luồng trên 4 CPU** (P4 0,0718, P2HT 0,0864, E4 0,138 giây/câu), hơn 2 luồng 11-20%; xấu đi từ 6 luồng (+70% ở P4). Dịch **không** bị phạt chờ bận như nhận dạng: `cpu_over_wall` ≈ số luồng.
2. **Tắt chờ bận làm chậm dịch** 35% (P4) đến 80% (E4, 2 luồng: 0,162 → 0,289) dù hạ `cpu_over_wall`. Kết luận tạm: với CT2 để mặc định; tắt chờ bận chỉ đáng thử khi chạy đồng thời để nhường CPU cho nhận dạng (phần 3 có thể kiểm nếu cần, hiện không có cơ sở).
3. **Nhận dạng 1 luồng không chờ bận** (`cpu_over_wall` ≈ 1,0) trong khi 2 luồng chiếm gần cả bộ 4 CPU (tới 3,9). Do đó cặp (ASR 1 luồng, MT 3-4 luồng) là ứng viên chia luồng mạnh nhất mà lưới phiên 004 cũ bỏ sót. **Đã thêm** ba cặp (1,1), (1,2), (1,3) vào plan 004 (24 cấu hình `default`), và bỏ bước `best_variant` (đều `default`). Thời gian đo phần 3: 45-60 phút.

## 4. Điểm lưu ý (không chặn)

- Trường `session` ghi `S-001b-1` ở dòng phiên 003 (hằng số trong `s001b_common.py`). Báo cáo phần 3 gán phiên theo `recorded_at`, không theo trường này.
- Phiên đo dài 16:02-18:48 thay vì 75 phút: có khoảng nghỉ 16:04-17:53 giữa hai đợt (dừng và chạy tiếp, không để lại dòng hỏng). Hai dòng đầu đo lúc Edge, Visual Studio, OneDrive còn mở (nền 9,5% và 7,6%); P2HT 1 luồng chưa có đối chứng S-001 nên khoanh là "chưa kiểm". Dòng 3 (P2HT 4 luồng) có nền 9,9%, sát ngưỡng.
- Khoảng 1 giờ 49 phút giữa hai đợt chưa rõ nguyên nhân (nghi QuickEdit hay chủ dự án dừng); không ảnh hưởng dữ liệu.

## 5. Bước kế

Mở phiên 004 (`session004_opening_prompt.md`, đã sửa). Sau phiên 004 là audit cuối S-001b có rerun một tập con.
