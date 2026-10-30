# Audit phiên 012 — engine (E-009c: phép đo máy bền, dọn sau đợt 8)

Orchestrator · 30/10/2026 · Plan: `.plans/engine/session012_plan.md` · Đợt 9

**Kết luận: Đạt có điều kiện.** Quy trình và lựa chọn L1-L3 đúng bảng, số tôi tính lại trùng. Nhưng thí nghiệm **không tái hiện được hiện tượng gốc** (R2), nên chưa chứng minh phép sửa chữa được bệnh. Điều kiện C1-C2 ở mục 5.

## 1. Cách audit

Làm trên số đo thô và mã đã chép từ máy chủ dự án (`results/engine/e009c_*`, `translate_live/services.py`, `configs.toml`, `entities.py`, `calibration_analysis.py`). **Chưa chạy** bộ test engine (2029 passed ×3 là lời khai của agent) và phép cắn: cần cây engine đầy đủ trên Windows, lần audit này chưa dựng.

## 2. Tự kiểm lại số liệu

| Phép kiểm | Agent khai | Orchestrator |
|---|---|---|
| Số dòng `runs.jsonl` | 40 (5 điều kiện × 8) | 40, 8 mỗi điều kiện |
| `S` (decode en) | 1,15 / 1,11 / 5,00 / 1,10 / 1,10 | trùng cả năm |
| Số lần `recommended` | 7 / 7 / 4 / 8 / 8 | trùng |
| Khớp G0, G2 trên `default` | 88 % / 100 % | 88 % / 100 % |
| Khớp G1 trên `default` | 71 % | 71 % khi tính p95 **theo từng ngôn ngữ rồi lấy lớn nhất** (cách engine tính mức). Gộp chung hai ngôn ngữ ra 100 %: khác định nghĩa, ghi nhận |
| Token / chữ trong jsonl | không có | 0 dòng khớp `token` hoặc `"text"` |
| Đo xác nhận (Việc 4) | 8/8 `recommended`, ~80 s | trùng: 8 dòng, 80,2-87,1 s |
| Mã G2 (`_merge_passes`) | trung vị của giá trị lớn nhất từng lượt | đúng; lượt hai trở đi bỏ khởi động dịch; `calibration_min_sentences` áp từng lượt (`_clip_result`) |

## 3. Phát hiện

| # | Mức | Nội dung |
|---|---|---|
| F1 | **Quan trọng** | Trên `default`, thí nghiệm cho `S = 1,15` và 7/8 `recommended`, không có dao động 5-8 lần của ngày 28/10 (7 lần đo: đủ ba mức). Hiện tượng gốc **không xảy ra** trong 40 lần đo, nên không biết thiết lập tiến trình có chữa được không (L1 "không áp gì" là do không thấy bệnh, không phải do đã loại H1), và đo xác nhận 8/8 cùng mức không chứng minh phép gộp G2 hữu ích. Dao động mạnh chỉ hiện ở `high_priority` (hai lần `below_minimum`, `S = 5,00`): đó là bằng chứng hiện tượng còn, và nó ngẫu nhiên |
| F2 | Quan trọng | Lựa chọn G2 thay G0/G1 dựa trên **một** lần đo: lần 6 của `default` có `finalize` en 1016 ms so với ngưỡng 1000 ms (vượt 1,6 %). Với 8 lần, một lần vượt là 88 % < 90 %. Quy tắc đúng bảng, nhưng kết quả mong manh |
| F3 | Quan trọng | Biên an toàn mỏng: 8 lần xác nhận cho `finalize` 852-962 ms, ngưỡng `recommended` 1000 ms (cách 4-15 %). Máy mạnh i5-12450HX chỉ "vừa" mức khuyến nghị; một máy phổ thông thật chắc chắn thấp hơn, và sẽ nằm ngay trên ngưỡng nơi G2 ít có tác dụng nhất |
| F4 | Vừa | Thời gian đo máy từ ~28 s lên ~80 s, vượt chữ "20-60 giây" trên giao diện. Chưa ai kiểm giao diện/ máy khách có hết hạn yêu cầu HTTP trước 80 s hay không (tool đo của agent gọi trực tiếp, không qua giao diện) |
| F5 | Nhẹ | `affinity4` (giả lập) không khác `default`: không có hiện tượng giả lập "máy yếu" cho phép chọn gì. Đúng với plan (không dùng để chọn); chỉ ghi nhận rằng cách (b) chưa cho số nào về máy yếu thật |

Việc 5: D1 (bước phần cứng chỉ chạy trên win32) và D3 (README) agent khai xong, D2 không đổi: **chưa kiểm** ở mục này.

## 4. Đánh giá

- Agent làm đúng plan, không tự bịa quy tắc, báo trung thực việc không tái hiện được hiện tượng và F4.
- Tác dụng thật của G2 là giảm nhiễu **một lần đo đơn** (3 lượt, trung vị). Nó **không** chống được một đợt chậm kéo dài hơn ~80 s, đúng dạng lần 2-3 ngày 28/10 (cả đoạn en chậm). Nếu hiện tượng là đợt chậm dài, G2 không đủ.

## 5. Điều kiện

- **C1 (trước Cổng chặng 2):** có thêm số đo `default` ở nhiều thời điểm trong ngày (≥ 15 lần đo rải 2-3 giờ, khác lúc), hoặc gặp lại hiện tượng thì chạy lại `calibration_experiment.py` ngay lúc đó. Hồ sơ lần 28/10 cho thấy hiện tượng mang tính theo thời điểm. Việc này làm cùng B-005, không cần phiên riêng.
- **C2 (trước đợt 10):** chủ dự án bấm "Đo lại máy" trên giao diện một lần (mất ~80 s) để xem không có lỗi hết hạn / treo. Dán kết quả cho tôi. Nếu lỗi, mở phiên ui nhỏ (ngoại lệ cho giao diện đóng băng).
- Chưa đóng R2: ghi "một phần" vào hiện trạng. Ngưỡng Bảng 7.2 giữ nguyên.

## 6. Chưa kiểm

Bộ test engine ×3 (2029/32), e2e 21/21, ba phép cắn của agent, `check_scope` (13 tệp), D1 trên Linux, Windows 10.
