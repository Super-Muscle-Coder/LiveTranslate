# Khóa A2 (v5): cổng bật ghép câu theo nghĩa. Khóa 22/11/2026, trước khi viết mã

Soạn: Orchestrator. Chủ dự án chọn điểm **"Cân bằng"** ngày 22/11.

## Căn cứ

- Phương án A của `results/engine/e025_design.md`.
- Mô phỏng `results/survey/s024b_report.md`.
- Audit `.reviews/audits/scripts/audit_wave68.md`.

## Tham số khởi đầu

Lấy từ mô phỏng. Giá trị đặt trong `recognize_speech/configs.toml`, không nằm trong hợp đồng.

| Tham số | Giá trị |
|---|---|
| Nguồn chữ | S: chữ tạm đã ổn định, cộng câu đã chốt |
| K (số từ phải có phía sau một dấu kết câu) | 2 |
| θ (xác suất kết câu tối thiểu khi chốt ở chỗ lặng) | 0,7 |
| `Y_max` (lặng tối đa trước khi buộc chốt) | 3000 ms |
| N (số từ tối đa trong sổ trước khi buộc chốt) | 60 |
| W (cửa sổ chạy mô hình) | 64 |

Được chỉnh tham số trên **bộ dev** trước khi chạy bộ test. Mọi lần chỉnh phải ghi lại.

## Cách đo

- **Engine thật**, có cờ `sentence_assembly`, so **tắt** với **bật**.
- Chạy trên 4 bộ dev `v5dev-*-longform-v3`, mỗi bộ 1 lượt, máy yên. Ghi tải nền. Tiến trình engine **không bị ghim vào lõi E**.
- Hai cách tính F1 ranh giới:
  - **F1 mức chữ**: tính từ nhật ký engine bằng mã của S-024 (`scripts/punct_survey`);
  - **F1 mức thời gian**: bằng `bench longform-score`, chỉ để tham khảo.
- **Bộ test `v5test-*-v3` chạy một lần duy nhất**, sau khi đã khóa tham số trên dev.

## Ngưỡng trên bộ dev

Mỗi ngưỡng lấy số mô phỏng trừ đi một khoảng an toàn.

| # | Chỉ số | Mô phỏng | Đạt khi |
|---|---|---|---|
| G1 | F1 ranh giới mức chữ, gộp vi+en+ru | 0,669 | ≥ 0,62 |
| G2 | F1 mức chữ, vi | 0,572 | ≥ 0,50 |
| G3 | F1 mức chữ, mỗi ngôn ngữ (vi, en, ru, en-l2vi) | — | ≥ số nền engine của chính ngôn ngữ đó + 0,10 |
| G4 | Độ trễ chốt câu sau từ cuối, nói liền (lặng < 450 ms) | 2,07 / 5,60 s | p50 ≤ 2,6 s; p95 ≤ 6,5 s |
| G5 | Độ trễ chốt câu sau từ cuối, có lặng (lặng ≥ 450 ms) | 0,86 / 3,92 s | p50 ≤ 1,2 s; p95 ≤ 4,5 s |
| G6 | Tỉ lệ cắt vụn | — | không cao hơn số nền của từng ngôn ngữ |
| G7 | Chất lượng dịch: chrF++ mức clip so với FLORES (khớp theo chữ), bật so với tắt | — | gộp không giảm; mỗi chiều dịch giảm không quá 1 điểm |
| G8 | Nhấp nháy (`flicker_ratio`), bật so với tắt | — | tăng không quá 0,05 |
| G9 | Thời gian chạy mô hình (`punct_applied`), p95, máy yên | 110 ms | ≤ 200 ms |
| G10 | RAM đỉnh khi chạy 3 làn, bật so với tắt | +353 MB | tăng ≤ 500 MB |
| G11 | Test | — | toàn bộ engine 0 failed; ui và bench đúng mốc |

## Bộ test (một lần)

- **Đạt:** G1 ≥ 0,58, G2 ≥ 0,45, G4 và G5 như trên bộ dev, G7 không giảm.
- **Trượt:** cờ giữ mặc định **tắt** trong 5.0.0. Ghi kết quả, không chỉnh tham số theo bộ test.

## Kết luận

- **Bật mặc định trong 5.0.0:** đạt cả G1 đến G11 trên dev **và** đạt ngưỡng bộ test.
- **Phát hành sau cờ, mặc định tắt:** trượt một ngưỡng chất lượng trong khoảng 20 %. Chủ dự án quyết.
- **Không phát hành:** trượt G9, G10 hoặc G11.
- Không đổi ngưỡng sau khi đã thấy số.

## Ghi nhớ

Trên CPU lai (lõi P và lõi E), khi engine chạy trên lõi E thì mô hình chậm khoảng 2,6×. Việc kiểm `process_qos` là nợ **D-7**, làm trước khi phát hành 5.0.0.
