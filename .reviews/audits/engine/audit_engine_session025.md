# Audit E-014b-G1 (trên máy) — Orchestrator, 06/11/2026

Kết luận: **Phiên Đạt (đo trung thực, dừng đúng chỗ). Cổng G1 KHÔNG ĐẠT.**

## Đã tự đối chiếu (từ `g1.jsonl` thô; không chạy lại được phép đo vì cần gói thật)
- `evaluation`: ok 84, degraded 0, lost 3, lost_translation 0, wrong_lane 3, wrong_lang 0, stray_finals 0 — ở cả `full` và `sim4`, cùng ba câu (lượt 15, 39, 45, đều en câu 1). 66 yêu cầu đổi làn, 66 phản hồi 200, 66 thông báo `lane_switched`, 66 sự kiện nhật ký. (a) p95 43,25 ms (full) / 31,75 ms (sim4); (b) luôn 0,0 ms; đỉnh commit 3774/3736 MB; thời gian dừng max 343/375 ms. Khớp báo cáo.
- Nghi thức dừng đúng plan: không sửa mã sản phẩm, không ghi đè số đo, tự nêu chỗ plan lệch hợp đồng (`POST /session/start`).

## Nhận định
1. Mất câu có tính xác định (cùng ba lượt hai cấu hình), chỉ ở nhóm đổi ≤ ~50 ms sau cuối tiếng nói, trái luật "làn tạm dừng phải chốt nốt câu dở". Câu không được engine chốt. Giả thuyết của tôi (chưa chứng minh): `_settle` bỏ qua đoạn nói còn chờ trong VAD khi `is_speech()` đã False; xem `session026_plan.md`. Sửa ở E-016, không nới ngưỡng.
2. Chỉ số (b) `lane_switched.value_ms` = 0 ms mọi lần vì `set_lane_gate` chỉ xếp hàng: đạt tầm thường, không có sức phân biệt. **Quyết định:** số chặn của G1 là (a) p95 client gửi → 200 ≤ 300 ms (hiện 43 ms); (b) giữ làm thông tin. Cập nhật roadmap.
3. "Lẫn làn" = 3 bằng số câu mất: phải kiểm trùng ở E-016 (chưa kết luận).
4. Phần còn lại đạt: đếm đầu-cuối (87 = 87 = 87), `segment_id` duy nhất, 0 sai ngôn ngữ, bộ nhớ (đỉnh < 4,1 GB, xu hướng +10-13 MB sau 8,5 phút), dừng phiên ≤ 0,4 s (ui giả định 60 s).
5. Giữ cảnh báo: `sim4` thấy `Exception in callback _ProactorBasePipeTransport._call_connection_lost` ở stderr khi tắt (nhiễu asyncio/Windows của harness hay engine? chưa rõ); không ảnh hưởng số đo, nhưng kiểm lại ở E-016.

## Lỗi của Orchestrator
Plan ghi `POST /session` (đúng là `/session/start`) và tên tệp giao `g1.jsonl` không khớp mẫu `g1_*` của làn (check_scope báo ngoài làn). Đã sửa `wave28.toml` (thêm `results/engine/g1.jsonl`); kiểm phạm vi thực: chỉ `engine/tests/g1/**` và hai tệp `results/engine/g1*`.

## Chưa kiểm
Micro thật; người thật; máy yếu thật; mẫu đổi giữa lúc đang nói; câu "giảm" (0 degraded ở 87 câu).
