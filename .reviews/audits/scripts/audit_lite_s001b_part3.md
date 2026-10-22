# Audit nhẹ — S-001b-3 (phiên 004, scripts)

Ngày: 21/10/2026 · Người kiểm: Orchestrator · Phạm vi: toàn vẹn dữ liệu, đối chiếu chéo, đọc mã đo và báo cáo; **chưa** chạy lại phép đo (rerun là bước kế, `audit_s001b_rerun.bat`).

**Kết luận: Đạt có điều kiện, chờ rerun.** Dữ liệu và báo cáo nhất quán; điều kiện là rerun tập con (≥ 3 lần mỗi ô) và một bổ sung phương pháp ở mục 3.

## 1. Đã kiểm

| Hạng mục | Kết quả |
|---|---|
| `s001b_concurrent_threads.jsonl` | 30 dòng (24 cấu hình `default` + 6 lượt lặp (3,2)), 30 `ok`, 0 `torch_imported`, 0 `noisy_baseline`, cùng bộ khóa; 9 dòng `low_sample` |
| Tính lại | `total_threads = asr + mt`; số phần tử chuỗi = số câu/giải mã; trung vị khớp; `cpu_over_wall = cpu/wall`; dòng dưới 10 câu có `p95: null` và `median: null`, cờ `low_sample` đúng ngưỡng |
| Số trong báo cáo | các ô lấy mẫu (c:8, c:16-18, c:20, c:25-30, mt:19, mt:22, asr:10-13) khớp dữ liệu; tham chiếu `tệp:dòng` đúng (1-based); max các ô suy biến (17,5 s, 33,0 s, 60,7-61,3 s) khớp |
| Phạm vi ghi | tệp mới và tệp bổ sung đúng danh sách; tệp S-001 và tệp phiên 002, 003 không đổi (mtime cũ) |
| Đối chiếu S-001 (cùng máy) | (2,1) E4 0,3455 vs 0,34 (rerun S-001) / 0,41 (gốc); (3,1) P4 0,3537 vs 0,35 / 0,43; ô quá tải (3,2) E4 suy biến cả hai lần đo; (3,2) P4 21 câu trong cả hai đợt. Nhất quán với errata S-001 |

## 2. Nhận định

- Kết quả chính tin được: ASR 1 luồng cho đồng thời tốt nhất; (2,1) và (3,1) chậm hơn 2-3 lần; (2,2) suy biến ở P4/E4; ô (3,2) bất ổn (P4: 1,8 / 3,7 / 3,2 s; E4 suy biến 3/3).
- Quy tắc tạm của audit S-001 ("tổng luồng ≤ nhân vật lý − 1") đúng là quá chặt: (1,3) tổng 4 trên P4 chạy tốt nhất. Cập nhật CLAUDE.md và doc kỹ thuật theo R1-R6 sau rerun.

## 3. Bổ sung bắt buộc cho báo cáo (phương pháp)

Bài đo đồng thời là **tải bão hòa**: vòng ASR giải mã liên tục các cửa sổ 1-8 s (hàng trăm lần mỗi phút, chiếm ~90% thời gian của luồng ASR) và vòng dịch dịch liên tục. Trong sản phẩm thật nhận dạng chỉ bận bằng RTF của nó (vài %-vài chục % với cửa sổ giải mã lại) và dịch chỉ chạy khi có câu hoàn chỉnh. Hệ quả: các cấu hình suy biến là **trường hợp xấu nhất**; R1 ("ASR 1 luồng khi chạy cùng dịch") là quy tắc an toàn đã được chứng minh dưới tải xấu nhất, **chưa** được chứng minh là cần thiết dưới tải theo nhịp thời gian thực, và R2 tương tự. Báo cáo S-001b không nêu giới hạn này; yêu cầu bổ sung vào mục 7 "Chưa kết luận được" (việc của phiên chỉnh sửa nhỏ hoặc ghi vào doc kỹ thuật khi cập nhật). Việc đo lại theo nhịp thời gian thực để E-001..E-003 kiểm trong bài thử tích hợp, không mở S-001c.

## 4. Điểm lưu ý (không chặn)

- Phát biểu "số luồng tốt nhất của Zipformer-vi là 2 ở mọi bộ nhân" trong mục 2 báo cáo mâu thuẫn dòng P2 (1 luồng) ngay bảng trên; đọc theo bảng.
- Ba hạn chế đã nêu trong báo cáo (một lượt mỗi ô, không có máy thật 4-6 nhân, không chứng minh nguyên nhân chờ bận) giữ nguyên.

## 5. Bước kế

Chủ dự án chạy `.reviews\audits\scripts\audit_s001b_rerun.bat` (khoảng 45-55 phút, máy yên), gửi lại thư mục `s001b_rerun_out` (tối thiểu `summary.txt`, `env_check.txt`, `git_status.txt`, `pip_check.txt`, `verify_models.txt`, `line_counts.txt`). Orchestrator ra phán quyết cuối và cập nhật CLAUDE.md, roadmap (Cổng chặng 0), doc kỹ thuật 02. Sau phán quyết, chủ dự án commit `CAC:` một lần cho toàn bộ S-001b.
