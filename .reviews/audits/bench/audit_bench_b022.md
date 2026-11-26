# Audit B-022 (tiếng Đức, bộ kiểm, de→vi, cờ tắt và cờ bật), 26/11/2026

**Kết luận: PASS về cách chạy.** Chưa kết luận khóa; S-029 sẽ chấm.

## Đã kiểm, theo lời khai và bảng số trong báo cáo

**D5 đủ ở cả hai lượt:**
- có `source_ended`;
- `error_code` null;
- `chunks_dropped` 0;
- lượt cờ bật có `pack_loaded` của gói `punct`, 2585 lần `punct_applied` (p95 32 ms) và 62 lần chốt theo V2.

**Số tham khảo** (mức thời gian, chưa phải số của cổng):

| | Cờ tắt | Cờ bật |
|---|---|---|
| F1 | 0,387 | 0,512 |
| Cắt vụn | 0,048 | 0,035 |
| Độ trễ chốt p95 | 1,5 s | 3,9 s |

**RAM đỉnh:** working set 827 MB khi tắt, 1170 MB khi bật.

**Test bench:** 247 ×3 và 906 + 8 ×3.

## Lỗi của Orchestrator
- **Khóa ghi một làn có hai đích en và vi**, nhưng `replay_order` chỉ nhận một hướng mỗi lượt. Hai lượt đã chạy là de→vi, và nhật ký không có chữ en trung gian, nên D3 de→en chưa đo được.
- **Sửa:** viết phần bổ sung ngày 26/11 vào khóa, **trước** khi chấm bất kỳ số mức chữ nào. Thêm B-022b: hai lượt de→en, chỉ dùng cho D3 de→en và D5.

## Ghi chú
- Lượt cờ bật chạy dưới tải nền 20 %, lên 28 % sau 5 phút chờ. Chủ dự án cho rằng nguồn tải là Claude.exe, AVG và RAV, nhưng chưa có số đo theo từng tiến trình. Vì vậy B-022b ghi thêm 5 tiến trình dùng CPU nhiều nhất khi tải nền trên 15 %.
- Nếu D4 trượt sát ngưỡng, phải xét lại trên lượt có máy yên trước khi kết luận.
