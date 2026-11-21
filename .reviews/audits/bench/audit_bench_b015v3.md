# Audit B-015 re-run trên bộ `-v3` (wave 64), 21/11/2026

**Kết luận: PASS. Số nền A0 dùng được, kèm ghi chú.**

## Đã làm

- 4 bộ dev, mỗi bộ chạy 1 lượt, chấm bằng `longform-score` với tham số như lần đầu.
- Test bench 894 + 11 skipped, chạy 3 lần.
- Không chạy `v5test-*`. Không ghi đè kết quả cũ.

## Số liệu

| Bộ | F1 ranh giới (cũ → mới) | Câu chốt / câu gốc | Đọc |
|---|---|---|---|
| ru | 0,114 → 0,357 | 401 / 239 | Lặng ≥ 600 ms: F1 0,50 / 0,68. Lặng ngắn thì không ngắt |
| en | 0,286 → 0,435 | 424 / 273 | Lặng 600 / 900 ms: F1 0,70 / 0,66 |
| en-l2vi | 0,664 → 0,501 | 544 / 586 | Lặng 150 / 250 / 350 ms: F1 0,10 / 0,08 / 0,23. Lặng 600 / 900 ms: 0,82–0,84 |
| vi | 0,322 → 0,245 | 716 / 215 | **Ngắt quá nhiều**: tỉ lệ cắt vụn 0,292 |

## Cách đọc của Orchestrator

1. **Dữ liệu `-v3` đã đúng kịch bản.**
   - Lặng < 450 ms: engine không ngắt, F1 rơi xuống 0,08–0,23. Đây đúng là hiện tượng "nói liền, không ngắt ý" mà chủ dự án mô tả.
   - Lặng ≥ 600 ms: engine ngắt đúng chỗ.
   - Như vậy lần đầu F1 en-l2vi cao hơn là do dữ liệu cũ có lặng thừa, không phải engine tốt hơn.
2. **Vấn đề thứ hai: cắt cưỡng bức khoảng mỗi 8 s.** Không câu chốt nào dài quá 9 s.
3. **vi ngắt quá nhiều** (gấp 3,3 lần số câu gốc). Có hai giả thuyết, **chưa kiểm**:
   - giọng nam FLEURS vi đọc có nhiều quãng nghỉ ≥ 450 ms ngay giữa câu;
   - khuếch đại tới +33,8 dB làm tạp âm vượt ngưỡng VAD.

   Cần kiểm trước khi đặt cổng A2 cho tiếng Việt.
4. **Độ trễ chỉ để tham khảo**, vì tải nền CPU lúc chạy là 20–35 %. Số đo tải nền của lượt ru bị lỗi.

## Cổng A0

Số nền đã có. Chủ dự án xác nhận số khớp với cảm nhận khi dùng thật: ưu tiên **tách câu theo nghĩa** (21/11).
