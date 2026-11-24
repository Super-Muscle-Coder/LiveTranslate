# Audit S-027 (chấm cổng A2 trên bộ test, một lần), 24/11/2026

**Kết luận: PASS. Bộ test đạt cả 5 cổng: G1, G2, G4, G5, G7.**

## Đã kiểm
- **Thứ tự thời gian (mtime):**

  | Mốc | mtime |
  |---|---|
  | `.py` sửa lần cuối (`s027_tables.py`) | 1795510286656 |
  | log test lượt 1 | 1795510446265 |
  | log test lượt 3 | 1795510691887 |
  | số thô của lượt chấm | 1795510705070 |

  Mã không sửa sau khi test, và chấm đúng một lần, sau test.
- **Test:** 125 passed ×3, không đặt cờ mở bộ test.
- **Cờ mở bộ test (`LT_S025_ALLOW_TEST=1`):** không có cờ thì vẫn chặn. Test của cờ chỉ dùng dữ liệu giả.
- **Kiểm sạch (bước 0b):** 6 lượt đều `source_ended`, `chunks_dropped` 0, đủ 40 clip. Lượt en cờ bật có 59 lần V2.

## Kết quả

| Cổng | Ngưỡng | Bộ test | Bộ dev (S-025b) |
|---|---|---|---|
| G1 F1 gộp | ≥ 0,58 | 0,630 (tắt 0,411) | 0,654 |
| G2 F1 vi | ≥ 0,45 | 0,522 (tắt 0,320) | |
| G4 nói liền | ≤ 2,6 / 6,5 s | 1,96 / 5,86 s | 2,04 / 5,59 s |
| G5 có lặng | ≤ 1,2 / 4,5 s | 0,96 / 3,69 s | 0,82 / 3,68 s |
| G7 chrF++ | không giảm | +2,20 | |

- Bộ test thấp hơn bộ dev khoảng 0,02 F1, trong biên an toàn. Mức chênh này không cho thấy dấu hiệu khớp quá mức vào bộ dev.
- **G8 vi trên bộ test:** 0,804 khi bật so với 0,408 khi tắt. Hiện tượng giống bộ dev: dấu câu và chữ hoa chỉ xuất hiện lúc chốt câu. Theo khóa, G8 không phải cổng của bộ test. Chủ dự án vẫn phải quyết G8 từ kết quả bộ dev.

## Hệ quả
- **Tham số ghép câu chốt cho 5.0.0:** K = 2, θ = 0,7, `Y_max` = 3000 ms, N = 60, W = 64, V2 bật, M = 4.
- **Bộ test đã dùng.** Không được dùng lại để chỉnh tham số.
- **Còn mở trước khi phát hành:**
  - quyết G8 (bật mặc định, hay để sau cờ);
  - G10 (RAM 3 làn) và D-7;
  - G11 (test tích hợp ba layer).
