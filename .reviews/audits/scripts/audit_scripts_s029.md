# Audit S-029 (chấm khóa tiếng Đức), 26/11/2026

**Kết luận: PASS. Khóa tiếng Đức đạt cả 5 cổng. `de` giữ trong gói `punct`; ghép câu bật cho tiếng Đức như các ngôn ngữ khác.**

## Thứ tự thời gian (Orchestrator tự kiểm mtime)

| Tệp | mtime |
|---|---|
| `data_prep.py` | 1795667723645 |
| `test_s029.py` | 1795667723851 |
| `s029_run.py` | 1795667884917 |
| `s029_tables.py` (tệp `.py` sửa cuối) | 1795667955673 |
| `s029_pytest_final_1` | 1795668078943 |
| `s029_pytest_final_3` | 1795668175250 |
| `s029_raw` (lượt chấm) | 1795668183632 |

Test chạy sau lần sửa mã cuối; chấm đúng một lần, sau test. Hai log `s029_pytest_1/2` là lượt thử trước khi có `s029_run.py`, agent đã tự khai, không dùng làm bằng chứng.

## Kết quả, đúng phần bổ sung ngày 26/11 của khóa

| Cổng | Số đo | Ngưỡng | Kết luận |
|---|---|---|---|
| D1 | F1 0,684 so với 0,453 (+0,232) | ≥ tắt + 0,10 | đạt |
| D2 | cắt vụn 0,035 so với 0,048 | bật ≤ tắt | đạt |
| D3 | de→vi +1,98 chrF++, de→en +1,27 | mỗi chiều ≥ −1,0 | đạt |
| D4 | nói liền 2,12 / 5,01 s; có lặng 0,71 / 3,39 s | ≤ 2,6 / 6,5 s; ≤ 1,2 / 4,5 s | đạt |
| D5 | cả 4 lượt sạch; 2585 và 2607 lần `punct_applied` | — | đạt |

- D4 đo trên lượt B-022 có tải nền 20–28 %, nên là số bất lợi. Vẫn đạt.
- Thay đổi bộ bảo vệ: chỉ nhận thêm tiền tố `v5chk-`; `v5test-` vẫn bị chặn khi không có cờ. Có test cho cả hai.

## Giới hạn, đưa vào ghi chú phát hành
- Tiếng Đức chỉ kiểm trên giọng nam.
- Mỗi bên chỉ 1 lượt.
