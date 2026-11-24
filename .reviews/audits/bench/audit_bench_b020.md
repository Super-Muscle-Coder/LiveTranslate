# Audit B-020 (chạy bộ test A2 một lần), 24/11/2026

**Kết luận: PASS, mở được S-027.**

## Đã kiểm
- **6 lượt** (vi, en, ru × cờ tắt, cờ bật), mỗi order chạy đúng một lần, không chạy lại. Cả 6 thoát mã 0, stderr rỗng.
- **Tải nền:** chỉ `vi_off` trên 15 % lúc đầu; đợi 5 phút xong đo lại còn 9,0 % rồi mới chạy. Các lượt còn lại dưới 15 %. Đây là lần đo yên nhất từ đầu v5.
- **Test bench:** 247 ×3 và 906 + 11 skipped ×3, đúng mốc.
- **Chỉ mục nhật ký:** ghi đường dẫn tệp thật; agent đã kiểm các tệp tồn tại.

## Lỗi của Orchestrator
- **Plan ghi 4 bộ,** nhưng chưa từng có bộ test en-l2vi. Không cổng nào của bộ test cần bộ này. Plan đã sửa còn 6 lượt.
- **Plan yêu cầu chấm bằng `longform-score`,** trong khi chốt chặn `forbidden_dataset_id_prefixes` của bench cố ý từ chối bộ test. Agent dừng lại là đúng. Đã quyết **không gỡ chốt chặn**: điểm mức thời gian chỉ để tham khảo, còn mọi chỉ số cổng do S-027 chấm, sau một cờ tường minh. 6 tệp `b020_scores_*.json` chứa lỗi được giữ nguyên.
- **Lần ghi plan sửa đầu tiên không vào được máy.** Đã ghi lại và kiểm kích thước tệp.

## Chưa kiểm, chuyển sang S-027 (bước 0b)
Chuyển sang S-027 vì các điểm này chỉ cần đọc nhật ký, không cần đáp án:
- `source_ended`;
- `chunks_dropped` = 0;
- đủ 40 clip;
- V2 có chạy ở lượt en cờ bật.
